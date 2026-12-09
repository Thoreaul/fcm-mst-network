"""Cleaning the FCM panel and building market shares and monthly growth series.

Design notes (each point fixes or makes explicit a choice in the original
exploratory notebook):

* Market shares are computed on the **full cleaned cross-section** of each
  month. The growth-rate filters (first month of an FCM, reporting gaps) must
  not remove FCMs from the denominator of the shares, otherwise CR_k and HHI are
  biased upward in months with entries or re-entries.
* A growth rate between t-1 and t is kept only if the FCM reports in *both*
  calendar months. A record following a gap is not a monthly growth rate.
* A growth rate from a zero (or negative) base is undefined and stored as NaN,
  rather than produced as +inf and cleaned afterwards.
* Duplicate (FCM, month) records are detected explicitly.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from fcm_network.config import Config

log = logging.getLogger(__name__)


def share_col(segment: str) -> str:
    return f"share {segment}"


def growth_col(value_type: str, segment: str) -> str:
    return f"growth {value_type} {segment}"


@dataclass
class CleaningReport:
    n_raw: int = 0
    n_missing_id: int = 0
    n_before_sample: int = 0
    n_zero_domestic: int = 0
    n_exact_duplicates: int = 0
    n_conflicting_duplicates: int = 0
    n_clean: int = 0
    n_fcms: int = 0
    first_month: str = ""
    last_month: str = ""
    n_gap_breaks: int = 0
    n_successions_linked: int = 0
    n_mergers_masked: int = 0
    notes: list[str] = field(default_factory=list)
    links: pd.DataFrame | None = None
    mergers: pd.DataFrame | None = None

    def as_series(self) -> pd.Series:
        d = {k: v for k, v in self.__dict__.items() if k not in ("notes", "links", "mergers")}
        return pd.Series(d)


def clean_panel(raw: pd.DataFrame, cfg: Config) -> tuple[pd.DataFrame, CleaningReport]:
    """Apply the sample filters and return one row per (FCM, month)."""
    rep = CleaningReport(n_raw=len(raw))
    df = raw.copy()

    miss = df["ID_For"].isna()
    rep.n_missing_id = int(miss.sum())
    df = df.loc[~miss]

    early = df["Date"] < pd.Timestamp(cfg.sample_start)
    rep.n_before_sample = int(early.sum())
    df = df.loc[~early]

    if cfg.drop_zero_domestic:
        zero = df["O"].eq(0)
        rep.n_zero_domestic = int(zero.sum())
        df = df.loc[~zero]

    # Duplicates: identical rows are harmless; conflicting ones are reported
    # and resolved by keeping the last record (the sheet is appended over time).
    exact = df.duplicated(subset=["ID_For", "Date", "O", "S"], keep="first")
    rep.n_exact_duplicates = int(exact.sum())
    df = df.loc[~exact]
    conflict = df.duplicated(subset=["ID_For", "Date"], keep="last")
    rep.n_conflicting_duplicates = int(conflict.sum())
    if rep.n_conflicting_duplicates:
        log.warning(
            "%d conflicting (FCM, month) duplicates; keeping the last record",
            rep.n_conflicting_duplicates,
        )
    df = df.loc[~conflict]

    df = df.assign(ID_For=df["ID_For"].astype(int))
    df["O + S"] = df["O"] + df["S"]
    df = df.sort_values(["ID_For", "Date"]).reset_index(drop=True)

    rep.n_clean = len(df)
    rep.n_fcms = int(df["ID_For"].nunique())
    rep.first_month = df["Date"].min().strftime("%Y-%m")
    rep.last_month = df["Date"].max().strftime("%Y-%m")
    return df, rep


def detect_successions(df: pd.DataFrame, ratio: tuple[float, float]) -> pd.DataFrame:
    """One-to-one exit/entry pairs that look like a business transfer.

    FCM A's last month is t, FCM B's first month is t + 1, and B's first
    domestic balance is within ``ratio`` of A's last one. A pair is kept only if
    it is the unique match in both directions: an exit with two candidate
    successors, or an entry with two candidate predecessors, is not linked.
    """
    end = df["Date"].max()
    g = df.sort_values("Date").groupby("ID_For")
    first, last = g.first(), g.last()
    rows = []
    for a in last.index[last["Date"] < end]:
        nxt = last.at[a, "Date"] + pd.DateOffset(months=1)
        o_a = float(last.at[a, "O"])
        if not o_a > 0:
            continue
        for b in first.index[(first["Date"] == nxt) & (first.index != a)]:
            r = float(first.at[b, "O"]) / o_a
            if ratio[0] <= r <= ratio[1]:
                rows.append(
                    {
                        "from_id": int(a),
                        "to_id": int(b),
                        "from_last": last.at[a, "Date"],
                        "to_first": first.at[b, "Date"],
                        "balance_ratio": r,
                    }
                )
    c = pd.DataFrame(rows, columns=["from_id", "to_id", "from_last", "to_first", "balance_ratio"])
    if c.empty:
        return c
    c = c[~c["from_id"].duplicated(keep=False) & ~c["to_id"].duplicated(keep=False)]
    return c.reset_index(drop=True)


def link_successions(df: pd.DataFrame, links: pd.DataFrame) -> pd.DataFrame:
    """Relabel each predecessor with the ID that its chain of successors ends in."""
    if links.empty:
        return df
    nxt = dict(zip(links["from_id"], links["to_id"], strict=True))

    def final(i):
        seen = set()
        while i in nxt and i not in seen:
            seen.add(i)
            i = nxt[i]
        return i

    out = df.copy()
    out["ID_For"] = out["ID_For"].map(lambda i: final(int(i)))
    return out


def detect_mergers(
    df: pd.DataFrame,
    ratio: tuple[float, float] = (2 / 3, 3 / 2),
    jump_mult: float = 3.0,
    lookback: int = 12,
    balance: str = "O + S",
) -> pd.DataFrame:
    """Exits absorbed by an FCM that already exists.

    For each FCM a whose last report is month t (before the panel's last
    month), look at the existing FCMs' balance changes from t to t+1. The
    largest increase is attributed to a merger with a if it lies within
    ``ratio`` times a's balance at t and exceeds ``jump_mult`` times the
    receiver's median absolute monthly change over the previous ``lookback``
    months. One-to-one transfers to a *new* ID are handled by
    :func:`detect_successions`; this catches transfers into an existing ID,
    which leave a spurious jump in the receiver's growth series.
    """
    cols = ["from_id", "to_id", "month", "balance_ratio"]
    if balance not in df.columns:
        balance = "O"
    bal = df.pivot_table(index="Date", columns="ID_For", values=balance, aggfunc="first").sort_index()
    full = pd.date_range(bal.index.min(), bal.index.max(), freq="MS")
    bal = bal.reindex(full)
    last = bal.apply(lambda c: c.last_valid_index())
    rows = []
    for a, t in last.items():
        if t is None or t >= full[-1]:
            continue
        t1 = t + pd.DateOffset(months=1)
        b_a = bal.at[t, a]
        if not np.isfinite(b_a) or b_a <= 0:
            continue
        dj = (bal.loc[t1] - bal.loc[t]).drop(index=a).dropna()
        if dj.empty:
            continue
        j = dj.idxmax()
        r = float(dj[j] / b_a)
        hist = bal[j].loc[t - pd.DateOffset(months=lookback) : t].diff().abs().dropna()
        typical = float(hist.median()) if len(hist) else 0.0
        if ratio[0] <= r <= ratio[1] and dj[j] > jump_mult * typical:
            rows.append({"from_id": int(a), "to_id": int(j), "month": t1, "balance_ratio": r})
    return pd.DataFrame(rows, columns=cols)


def mask_merger_months(df: pd.DataFrame, mergers: pd.DataFrame) -> pd.DataFrame:
    """Set every growth column of the receiving FCM to NaN in the merger month."""
    if mergers is None or mergers.empty:
        return df
    out = df.copy()
    gcols = [c for c in out.columns if c.startswith("growth ")]
    key = set(zip(mergers["to_id"].astype(int), pd.to_datetime(mergers["month"]), strict=True))
    hit = [(int(i), d) in key for i, d in zip(out["ID_For"], out["Date"], strict=True)]
    out.loc[hit, gcols] = np.nan
    return out


def add_market_shares(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Share of each FCM in the monthly segment total (NaN amounts excluded)."""
    out = df.copy()
    for seg in cfg.segments:
        total = out.groupby("Date")[seg].transform("sum")
        out[share_col(seg)] = out[seg] / total.where(total > 0)
    return out


def add_growth_rates(df: pd.DataFrame, cfg: Config, rep: CleaningReport | None = None) -> pd.DataFrame:
    """Month-over-month growth of balances and of market shares.

    ``g_t = x_t / x_{t-1} - 1`` is defined only if the FCM reports in month t-1
    (continuity check) and ``x_{t-1} > 0``.
    """
    out = df.sort_values(["ID_For", "Date"]).copy()
    prev_date = out.groupby("ID_For")["Date"].shift(1)
    consecutive = out["Date"].eq(prev_date + pd.DateOffset(months=1))
    if rep is not None:
        rep.n_gap_breaks = int((prev_date.notna() & ~consecutive).sum())

    sources = {"Absolute Value": lambda s: s, "Market Share": share_col}
    for vt in cfg.value_types:
        for seg in cfg.segments:
            x = out[sources[vt](seg)]
            x_prev = out.groupby("ID_For")[sources[vt](seg)].shift(1)
            valid = consecutive & (x_prev > 0) & x.notna()
            g = (x / x_prev - 1.0).where(valid)
            out[growth_col(vt, seg)] = g.astype(float)
    return out


def build_panel(raw: pd.DataFrame, cfg: Config) -> tuple[pd.DataFrame, CleaningReport]:
    """Full preprocessing: clean, shares, growth rates."""
    df, rep = clean_panel(raw, cfg)
    if cfg.link_successions:
        links = detect_successions(df, cfg.succession_ratio)
        rep.links = links
        rep.n_successions_linked = len(links)
        df = link_successions(df, links).sort_values(["ID_For", "Date"]).reset_index(drop=True)
        rep.n_fcms = int(df["ID_For"].nunique())
    df = add_market_shares(df, cfg)
    df = add_growth_rates(df, cfg, rep)
    if getattr(cfg, "mask_mergers", False):
        mergers = detect_mergers(df, cfg.merger_ratio, cfg.merger_jump_mult)
        rep.mergers = mergers
        rep.n_mergers_masked = len(mergers)
        df = mask_merger_months(df, mergers)
    n_inf = int(np.isinf(df.select_dtypes("number")).sum().sum())
    if n_inf:  # should be impossible given the guards above
        raise AssertionError(f"{n_inf} infinite values in the panel")
    return df, rep


def wide_growth(panel: pd.DataFrame, value_type: str, segment: str) -> pd.DataFrame:
    """Dates x FCMs matrix of one growth series (NaN where undefined)."""
    col = growth_col(value_type, segment)
    w = panel.pivot(index="Date", columns="ID_For", values=col)
    full = pd.date_range(w.index.min(), w.index.max(), freq="MS")
    return w.reindex(full)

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

from .config import Config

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
    notes: list[str] = field(default_factory=list)

    def as_series(self) -> pd.Series:
        d = {k: v for k, v in self.__dict__.items() if k != "notes"}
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
    df = add_market_shares(df, cfg)
    df = add_growth_rates(df, cfg, rep)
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

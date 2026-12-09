"""Where customer funds go when an FCM exits (docs/plans/analysis_plan_migration.md)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class Event:
    src: int
    t: pd.Timestamp  # last report
    start: pd.Timestamp  # t_peak
    end: pd.Timestamp  # t + post
    L: float
    group: float  # source bank label
    merger: bool


def balances(panel: pd.DataFrame, segment: str = "O") -> pd.DataFrame:
    bal = panel.pivot_table(index="Date", columns="ID_For", values=segment, aggfunc="first").sort_index()
    return bal.reindex(pd.date_range(bal.index.min(), bal.index.max(), freq="MS"))


def find_events(bal: pd.DataFrame, labels: pd.DataFrame, merger_ids: set, min_share: float, pre: int = 5, post: int = 3) -> list[Event]:
    """labels: Date x ID_For bank label (1/0/NaN)."""
    tot = bal.sum(axis=1)
    end = bal.index[-1]
    out = []
    for a in bal.columns:
        b = bal[a].dropna()
        if b.empty:
            continue
        t = b.index[-1]
        if t > end - pd.DateOffset(months=post):
            continue
        w = b.loc[t - pd.DateOffset(months=pre) : t]
        if (w / tot.loc[w.index]).max() < min_share:
            continue
        g = labels.at[t, a] if (t in labels.index and a in labels.columns) else np.nan
        if not np.isfinite(g):
            continue
        tp = w.idxmax()
        out.append(Event(int(a), t, tp, t + pd.DateOffset(months=post), float(w.max()), float(g), int(a) in merger_ids))
    return out


def receivers(bal: pd.DataFrame, start, end, exclude: set) -> np.ndarray:
    ok = bal.loc[start].notna() & bal.loc[end].notna()
    ok &= ~bal.columns.isin(list(exclude))
    return ok.to_numpy()


def absorbed(bal: pd.DataFrame, start, end, same: np.ndarray, rec: np.ndarray) -> float:
    """Inflow to 'same' receivers beyond what the other receivers' growth implies."""
    b0 = bal.loc[start].to_numpy(float)
    b1 = bal.loc[end].to_numpy(float)
    s = rec & same
    o = rec & ~same
    if s.sum() == 0 or o.sum() == 0 or b0[o].sum() <= 0:
        return float("nan")
    g_other = b1[o].sum() / b0[o].sum() - 1
    return float((b1[s].sum() - b0[s].sum()) - b0[s].sum() * g_other)


def merger_receivers_in(mergers: pd.DataFrame, start, end) -> set:
    if mergers is None or mergers.empty:
        return set()
    m = mergers[(pd.to_datetime(mergers["month"]) > start) & (pd.to_datetime(mergers["month"]) <= end)]
    return set(m["to_id"].astype(int))


def same_mask(kind: str, bal: pd.DataFrame, labels: pd.DataFrame, start, group: float, rec: np.ndarray) -> np.ndarray:
    if kind == "group":
        lab = labels.loc[start].reindex(bal.columns).to_numpy(float) if start in labels.index else np.full(bal.shape[1], np.nan)
        return lab == group
    b0 = bal.loc[start].to_numpy(float)
    v = np.where(rec, b0, -np.inf)
    top = np.argsort(v)[::-1][:5]
    m = np.zeros(bal.shape[1], bool)
    m[top] = True
    return m


def event_A(kind: str, bal, labels, mergers, start, end, group: float, src: int | None) -> float:
    excl = merger_receivers_in(mergers, start, end) | ({src} if src is not None else set())
    rec = receivers(bal, start, end, excl)
    if kind == "group":
        lab = labels.loc[start].reindex(bal.columns).to_numpy(float) if start in labels.index else np.full(bal.shape[1], np.nan)
        rec = rec & np.isfinite(lab)
    return absorbed(bal, start, end, same_mask(kind, bal, labels, start, group, rec), rec)


def placebo_pool(bal: pd.DataFrame, events: list[Event], all_windows: list[tuple], vix_tercile: pd.Series) -> dict:
    """For each event, candidate placebo exit months t' (same VIX tercile, no overlap, window inside the panel)."""
    idx = bal.index
    out = {}
    for k, e in enumerate(events):
        pre = (e.t.year - e.start.year) * 12 + e.t.month - e.start.month
        post = (e.end.year - e.t.year) * 12 + e.end.month - e.t.month
        cands = []
        for tp in idx:
            s = tp - pd.DateOffset(months=pre)
            en = tp + pd.DateOffset(months=post)
            if s < idx[0] or en > idx[-1]:
                continue
            if vix_tercile.get(tp, -1) != vix_tercile.get(e.t, -2):
                continue
            if any((en >= a) and (s <= b) for a, b in all_windows):
                continue
            cands.append((s, en))
        out[k] = cands
    return out


def power_curve(obs_null: np.ndarray, phis=(0.1, 0.25, 0.5), alpha: float = 0.05) -> dict:
    v = np.asarray(obs_null, float)
    crit = np.quantile(v, 1 - alpha)
    res = {f"phi_{p}": float(np.mean(v + p > crit)) for p in phis}
    grid = np.linspace(0, 2, 401)
    pw = np.array([np.mean(v + p > crit) for p in grid])
    res["phi_80pct_power"] = float(grid[np.argmax(pw >= 0.8)]) if (pw >= 0.8).any() else float("nan")
    return res

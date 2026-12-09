"""Event study of FCM failures with a placebo-month null (docs/plans/analysis_plan_failures_robustness.md).

For a monthly series y (e.g. the dollar flow of non-bank FCMs) and event
months E, the statistic is the sum of y's residuals over E..E+h after a
regression on a constant and the current and lagged shock, fitted outside all
event windows. The null distribution uses every other start month whose window
does not overlap an event window; several events are pooled by their mean,
with a null drawn from non-overlapping placebo windows.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def month_index(idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    return pd.DatetimeIndex(idx).to_period("M").to_timestamp()


def event_mask(index: pd.DatetimeIndex, events, pre: int = 1, h: int = 3) -> np.ndarray:
    """True for months inside any window [E - pre, E + h]."""
    m = np.zeros(len(index), bool)
    per = index.to_period("M")
    for e in events:
        pe = pd.Timestamp(e).to_period("M")
        m |= (per >= pe - pre) & (per <= pe + h)
    return m


def residualize(y: pd.Series, x: pd.Series | None, fit_mask: np.ndarray) -> pd.Series:
    """Residuals of y on [1, x_t, x_{t-1}], coefficients fitted where ``fit_mask`` is True."""
    if x is None:
        return y - y[fit_mask & y.notna().to_numpy()].mean()
    X = pd.DataFrame({"c": 1.0, "x0": x, "x1": x.shift(1)}, index=y.index)
    ok = X.notna().all(axis=1).to_numpy() & y.notna().to_numpy()
    fit = ok & fit_mask
    beta, *_ = np.linalg.lstsq(X.to_numpy()[fit], y.to_numpy()[fit], rcond=None)
    r = pd.Series(np.nan, index=y.index)
    r[ok] = y.to_numpy()[ok] - X.to_numpy()[ok] @ beta
    return r


def window_sum(r: pd.Series, start, h: int) -> float:
    """Sum of r over months start..start+h; NaN if any month is missing."""
    i = r.index.get_indexer([pd.Timestamp(start)])[0]
    if i < 0 or i + h >= len(r):
        return np.nan
    v = r.iloc[i : i + h + 1].to_numpy()
    return float(v.sum()) if np.isfinite(v).all() else np.nan


def placebo_sums(r: pd.Series, events, h: int, pre: int = 1) -> pd.Series:
    """S(t) for every start t whose window [t, t+h] avoids all event windows."""
    bad = event_mask(r.index, events, pre, h)
    out = {}
    for i in range(len(r) - h):
        if bad[i : i + h + 1].any():
            continue
        s = window_sum(r, r.index[i], h)
        if np.isfinite(s):
            out[r.index[i]] = s
    return pd.Series(out, dtype=float)


def pooled_null(placebo: pd.Series, k: int, rng: np.random.Generator, n_draws: int = 20000, min_gap: int = 4) -> np.ndarray:
    """Means of k placebo sums whose start months are at least ``min_gap`` apart."""
    pos = pd.DatetimeIndex(placebo.index).to_period("M").asi8
    vals = placebo.to_numpy()
    n = len(vals)
    out = np.empty(n_draws)
    j = 0
    while j < n_draws:
        idx = rng.choice(n, size=k, replace=False)
        p = np.sort(pos[idx])
        if k > 1 and np.diff(p).min() < min_gap:
            continue
        out[j] = vals[idx].mean()
        j += 1
    return out


def p_one_sided(obs: float, null: np.ndarray, side: str) -> float:
    null = np.asarray(null)
    hits = (null <= obs).sum() if side == "lower" else (null >= obs).sum()
    return float((1 + hits) / (1 + len(null)))


def event_study(
    y: pd.Series,
    x: pd.Series | None,
    events: dict,
    primary: list,
    h: int = 3,
    pre: int = 1,
    side: str = "lower",
    rng: np.random.Generator | None = None,
    n_draws: int = 20000,
) -> dict:
    """Per-event and pooled placebo tests for one series."""
    rng = np.random.default_rng(0) if rng is None else rng
    y = y.copy()
    y.index = month_index(y.index)
    if x is not None:
        x = x.copy()
        x.index = month_index(x.index)
        x = x.reindex(y.index)
    fit_mask = ~event_mask(y.index, events.values(), pre, h)
    r = residualize(y, x, fit_mask)
    plac = placebo_sums(r, list(events.values()), h, pre)
    per = {}
    for name, e in events.items():
        s = window_sum(r, e, h)
        per[name] = {"S": s, "p": p_one_sided(s, plac.to_numpy(), side) if np.isfinite(s) else np.nan}
    obs = [per[n]["S"] for n in primary]
    pooled = float(np.mean(obs))
    null = pooled_null(plac, len(primary), rng, n_draws, min_gap=h + 1)
    q = 0.05 if side == "lower" else 0.95
    return {
        "per_event": per,
        "pooled": pooled,
        "p_pooled": p_one_sided(pooled, null, side),
        "null_q05": float(np.quantile(null, 0.05)),
        "null_q95": float(np.quantile(null, 0.95)),
        "critical": float(np.quantile(null, q)),
        "n_placebo": int(len(plac)),
        "placebo_sd": float(plac.std()),
    }


FAILED = {  # ID_For -> event month (public records)
    154: ("Refco", "2005-10-01"),
    226: ("MF Global", "2011-10-01"),
    145: ("Peregrine", "2012-07-01"),
    170: ("Sentinel", "2007-08-01"),
    105: ("Lehman", "2008-09-01"),
}


def flows_panel(panel, attrs, drop_failed=True):
    p = panel[["ID_For", "Date", "O", "growth Absolute Value O"]].merge(
        attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    p = p.sort_values(["ID_For", "Date"])
    p["bank_prev"] = p.groupby("ID_For")["bank"].shift(1)
    p = p[p["bank"] == p["bank_prev"]]
    if drop_failed:
        for fid, (_, e) in FAILED.items():
            cut = pd.Timestamp(e) - pd.DateOffset(months=6)
            p = p[~((p["ID_For"] == fid) & (p["Date"] >= cut))]
    return p

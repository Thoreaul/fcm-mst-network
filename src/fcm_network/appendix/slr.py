"""The 2020-21 SLR exclusion as a natural experiment (docs/plans/analysis_plan_slr.md).

All functions work on monthly aggregate series indexed by month start.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from fcm_network.data.panel import growth_col

REGRESSORS = ("dVIX", "dVIX_l1", "dIM5", "dIM5_l1")


def segment_gap(panel: pd.DataFrame, attrs: pd.DataFrame, segment: str = "O", label: str = "bank") -> pd.Series:
    """Value-weighted bank minus non-bank growth of one segment, continuing FCMs with an unchanged label."""
    g = growth_col("Absolute Value", segment)
    p = panel[["ID_For", "Date", segment, g]].merge(
        attrs[["ID_For", "Date", label]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    p = p.sort_values(["ID_For", "Date"])
    p["prev"] = p.groupby("ID_For")[label].shift(1)
    p = p[(p[label] == p["prev"])].dropna(subset=[g, label])
    p = p[np.isfinite(p[g]) & (p[g] > -1)]
    lag = p[segment] / (1 + p[g])
    p = p.assign(lag=lag, d=p[segment] - lag)
    s = p.groupby(["Date", label])[["d", "lag"]].sum()
    r = (s["d"] / s["lag"]).unstack(label)
    return (r[1.0] - r[0.0]).rename("gap").dropna()


def design(gap: pd.Series, dim5: pd.Series, vix: pd.Series) -> pd.DataFrame:
    d = pd.DataFrame({"gap": gap})
    d = d.join(np.log(vix).diff().rename("dVIX")).join(dim5.rename("dIM5"))
    d["dVIX_l1"] = d["dVIX"].shift(1)
    d["dIM5_l1"] = d["dIM5"].shift(1)
    return d.dropna()


def months(pivot: pd.Timestamp, k: int) -> pd.DatetimeIndex:
    """The 2k months pivot-k .. pivot+k-1."""
    return pd.date_range(pivot - pd.DateOffset(months=k), periods=2 * k, freq="MS")


def residuals_without(d: pd.DataFrame, held_out: pd.DatetimeIndex, regressors=REGRESSORS) -> pd.Series:
    """Residual gap for every month, from OLS fitted on all months except held_out."""
    fit = d.loc[~d.index.isin(held_out)]
    A = np.column_stack([np.ones(len(fit)), fit[list(regressors)].to_numpy(float)])
    b, *_ = np.linalg.lstsq(A, fit["gap"].to_numpy(float), rcond=None)
    X = np.column_stack([np.ones(len(d)), d[list(regressors)].to_numpy(float)])
    return pd.Series(d["gap"].to_numpy(float) - X @ b, index=d.index)


def after_minus_before(d: pd.DataFrame, pivot: pd.Timestamp, k: int, residualise: bool = True, regressors=REGRESSORS) -> float:
    """Sum of (residual) gap over pivot..pivot+k-1 minus the sum over pivot-k..pivot-1."""
    w = months(pivot, k)
    if not w.isin(d.index).all():
        return float("nan")
    y = residuals_without(d, w, regressors) if residualise else d["gap"]
    return float(y.loc[w[k:]].sum() - y.loc[w[:k]].sum())


def placebo_pivots(d: pd.DataFrame, k: int, event_span: tuple[str, str]) -> list[pd.Timestamp]:
    lo, hi = pd.Timestamp(event_span[0]), pd.Timestamp(event_span[1])
    out = []
    for p in d.index:
        w = months(p, k)
        if not w.isin(d.index).all():
            continue
        if (w[-1] >= lo) and (w[0] <= hi):
            continue
        out.append(p)
    return out


def p_upper(obs: float, null) -> float:
    v = np.asarray(null, float)
    v = v[np.isfinite(v)]
    return (1 + int((v >= obs).sum())) / (len(v) + 1)


def loo_size(null, alpha: float = 0.05) -> float:
    v = np.asarray(null, float)
    ps = [p_upper(v[i], np.delete(v, i)) for i in range(len(v))]
    return float(np.mean(np.array(ps) < alpha))


def loo_power(null, delta: float, alpha: float = 0.05) -> float:
    v = np.asarray(null, float)
    ps = [p_upper(v[i] + delta, np.delete(v, i)) for i in range(len(v))]
    return float(np.mean(np.array(ps) < alpha))

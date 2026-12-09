"""Margin and valuation channels (docs/plans/analysis_plan_margin_valuation.md).

Monthly time-series regressions of the bank-minus-nonbank growth gap (or the
bank dollar flow) on shocks with lags, with Newey-West errors, a
circular-shift null of the regressor of interest, and a moving-block bootstrap
for the share of the VIX response explained by margin changes.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm


def month_end(daily: pd.Series) -> pd.Series:
    """Last available observation of each calendar month, indexed by month start."""
    s = daily.dropna()
    s.index = pd.DatetimeIndex(s.index)
    m = s.groupby(s.index.to_period("M")).last()
    m.index = m.index.to_timestamp()
    return m


def build(y: pd.Series, regs: dict) -> pd.DataFrame:
    """Data frame of y and lagged regressors; ``regs`` maps name -> (series, n_lags)."""
    cols = {"y": y}
    for name, (s, lags) in regs.items():
        for k in range(lags + 1):
            cols[f"{name}_L{k}"] = s.shift(k)
    return pd.concat(cols, axis=1).dropna()


def fit(d: pd.DataFrame, hac: int = 5):
    X = sm.add_constant(d.drop(columns="y"))
    return sm.OLS(d["y"], X).fit(cov_type="HAC", cov_kwds={"maxlags": hac})


def lag_sum(m, name: str) -> tuple[float, float]:
    idx = [c for c in m.params.index if c.startswith(name + "_L")]
    w = np.array([1.0 if c in idx else 0.0 for c in m.params.index])
    return float(w @ m.params.to_numpy()), float(np.sqrt(w @ m.cov_params().to_numpy() @ w))


def summed(y: pd.Series, regs: dict, name: str, hac: int = 5) -> dict:
    d = build(y, regs)
    m = fit(d, hac)
    est, se = lag_sum(m, name)
    return {"sum": est, "se_hac": se, "t_hac": est / se, "n": int(m.nobs), "coefs": {k: float(v) for k, v in m.params.items()}}


def circular_shift(y: pd.Series, regs: dict, name: str, min_shift: int = 12) -> dict:
    """Null of the lag sum of ``name`` when its series is circularly shifted."""
    obs = summed(y, regs, name)["sum"]
    s, lags = regs[name]
    base = build(y, regs)
    span = s.loc[base.index.min() - pd.DateOffset(months=lags) : base.index.max()].dropna()
    n = len(span)
    null = []
    for k in range(min_shift, n - min_shift + 1):
        sr = pd.Series(np.roll(span.to_numpy(), k), index=span.index)
        null.append(summed(y, {**regs, name: (sr, lags)}, name)["sum"])
    null = np.array(null)
    return {
        "sum": obs,
        "p_upper": float((1 + (null >= obs).sum()) / (1 + len(null))),
        "p_lower": float((1 + (null <= obs).sum()) / (1 + len(null))),
        "n_shifts": int(len(null)),
    }


def _sum_ols(d: pd.DataFrame, name: str) -> float:
    X = np.column_stack([np.ones(len(d)), d.drop(columns="y").to_numpy()])
    b, *_ = np.linalg.lstsq(X, d["y"].to_numpy(), rcond=None)
    cols = ["const", *d.drop(columns="y").columns]
    return float(sum(b[i] for i, c in enumerate(cols) if c.startswith(name + "_L")))


def mediated_share(
    y: pd.Series, base: dict, mediator: dict, focal: str = "dVIX", block: int = 6, n_boot: int = 2000, seed: int = 0
) -> dict:
    """1 - (focal sum with mediator) / (focal sum without), with a moving-block bootstrap."""
    full = build(y, {**base, **mediator})
    keep_without = ["y", *[c for c in full.columns if any(c.startswith(k + "_L") for k in base)]]
    without = full[keep_without]
    b0, b1 = _sum_ols(without, focal), _sum_ols(full, focal)
    share = 1 - b1 / b0
    rng = np.random.default_rng(seed)
    n = len(full)
    starts = np.arange(n - block + 1)
    draws = []
    for _ in range(n_boot):
        idx = np.concatenate([np.arange(s, s + block) for s in rng.choice(starts, size=int(np.ceil(n / block)))])[:n]
        f = full.iloc[idx]
        d0 = _sum_ols(f[keep_without], focal)
        if abs(d0) < 1e-12:
            continue
        draws.append(1 - _sum_ols(f, focal) / d0)
    draws = np.array(draws)
    return {
        "focal_sum_without": b0,
        "focal_sum_with": b1,
        "share": float(share),
        "ci90": (float(np.quantile(draws, 0.05)), float(np.quantile(draws, 0.95))),
        "n": int(n),
    }


def tsmom(returns: pd.DataFrame, lookback: int = 12) -> pd.Series:
    """Time-series momentum P&L proxy: mean over assets of sign(past return) x current return.

    ``returns`` holds monthly log returns, one column per asset; the signal for
    month t uses months t - lookback .. t - 1 only.
    """
    past = returns.rolling(lookback, min_periods=lookback).sum().shift(1)
    pnl = np.sign(past) * returns
    return pnl.mean(axis=1, skipna=False).rename("TSMOM")


def _interaction_fit(y: pd.Series, x: pd.Series, s: pd.Series, hac: int = 5):
    d = pd.concat(
        {"y": y, "x0": x, "x1": x.shift(1), "s1": s.shift(1), "xs0": x * s.shift(1), "xs1": x.shift(1) * s.shift(2)}, axis=1
    ).dropna()
    m = sm.OLS(d["y"], sm.add_constant(d.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": hac})
    w = np.array([1.0 if c in ("xs0", "xs1") else 0.0 for c in m.params.index])
    est = float(w @ m.params.to_numpy())
    se = float(np.sqrt(w @ m.cov_params().to_numpy() @ w))
    return est, se, int(m.nobs)


def interaction_test(y: pd.Series, x: pd.Series, s: pd.Series, min_shift: int = 12) -> dict:
    """Does the response of y to x (lags 0, 1) grow with the lagged state s?

    Statistic: sum of the x(t) s(t-1) and x(t-1) s(t-2) coefficients, with s(t-1)
    and x(t), x(t-1) as controls. Null: s circularly shifted over its own sample.
    """
    est, se, n = _interaction_fit(y, x, s)
    span = s.dropna()
    null = []
    for k in range(min_shift, len(span) - min_shift + 1):
        sr = pd.Series(np.roll(span.to_numpy(), k), index=span.index)
        null.append(_interaction_fit(y, x, sr)[0])
    null = np.array(null)
    return {
        "sum": est,
        "se_hac": se,
        "t_hac": est / se,
        "n": n,
        "p_upper": float((1 + (null >= est).sum()) / (1 + len(null))),
        "p_lower": float((1 + (null <= est).sum()) / (1 + len(null))),
    }


DURATION = 8.0


def load(results: Path, dgs10: str, gold: str):
    gg = pd.read_csv(results / "volatility_response" / "m1_group_growth.csv", index_col=0, parse_dates=True)
    fl = pd.read_csv(results / "flows_capital_timing" / "q1_dollar_flows.csv", index_col=0, parse_dates=True)
    y = pd.read_csv(dgs10, parse_dates=["observation_date"]).set_index("observation_date")["DGS10"]
    y = pd.to_numeric(y, errors="coerce")
    ym = month_end(y) / 100
    rT = (-DURATION * ym.diff()).rename("rT")
    g = pd.read_csv(gold, parse_dates=["observation_date"]).set_index("observation_date").iloc[:, 0]
    rG = np.log(pd.to_numeric(g, errors="coerce")).diff().rename("rG")
    df = pd.concat([gg["gap"], fl["TB"], gg["dVIX"], rT, rG], axis=1).loc["2002-04-01":"2025-10-01"]
    return df

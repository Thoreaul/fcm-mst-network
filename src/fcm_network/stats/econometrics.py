"""Concentration and market volatility (VIX): time-series tests done carefully.

Compared with the exploratory notebook:

* Series are **merged on the month**, not aligned by row position.
* Stationarity is tested (ADF and KPSS) before any regression.
* Levels regressions use **Newey-West (HAC)** standard errors. The residuals
  of HHI-on-VIX regressions are highly autocorrelated (Durbin-Watson ~0.1-0.3),
  so HC3 errors overstate t-statistics. HC3 is still reported for comparison.
* Regressions are also run on **first differences**, which removes the shared
  trend that drives much of the levels correlation.
* Granger causality is run on stationary (differenced) series, with the lag
  order chosen by AIC from a VAR, and reported in both directions.
"""

from __future__ import annotations

import contextlib
import io
import math
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.stattools import durbin_watson
from statsmodels.tsa.api import VAR
from statsmodels.tsa.stattools import adfuller, grangercausalitytests, kpss


def merge_on_month(conc: pd.DataFrame, vix: pd.DataFrame) -> pd.DataFrame:
    df = conc.merge(vix, on="Date", how="inner").sort_values("Date").reset_index(drop=True)
    full = pd.date_range(df["Date"].min(), df["Date"].max(), freq="MS")
    if len(full) != len(df):
        missing = sorted(set(full) - set(df["Date"]))
        raise ValueError(f"merged series has {len(missing)} missing months, e.g. {missing[:3]}")
    df["log_VIX"] = np.log(df["VIX"])
    return df


def newey_west_lags(n: int) -> int:
    """Rule-of-thumb bandwidth floor(4 (n/100)^(2/9))."""
    return int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))


def stationarity_table(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    rows = []
    for c in columns:
        for form, x in (("level", df[c]), ("diff", df[c].diff())):
            x = x.dropna()
            with warnings.catch_warnings():
                # adfuller: FutureWarning about its return type (statsmodels >= 0.15);
                # kpss: p-values are interpolated and truncated to [0.01, 0.10].
                warnings.simplefilter("ignore")
                adf_p = adfuller(x, autolag="AIC")[1]
                kpss_p = kpss(x, regression="c", nlags="auto")[1]
            rows.append({"series": c, "form": form, "n": len(x), "adf_p": adf_p, "kpss_p": kpss_p})
    return pd.DataFrame(rows)


def _ols(y: pd.Series, x: pd.Series, cov: str, maxlags: int | None = None):
    X = sm.add_constant(x.to_numpy(float))
    m = sm.OLS(y.to_numpy(float), X)
    if cov == "HAC":
        return m.fit(cov_type="HAC", cov_kwds={"maxlags": maxlags})
    return m.fit(cov_type=cov)


def regression_table(df: pd.DataFrame, y: str, xs: list[str], x_scale: float = 1.0) -> pd.DataFrame:
    """Regress y on each x separately, in levels and first differences."""
    rows = []
    for x in xs:
        for form in ("level", "diff"):
            yy, xx = df[y], df[x] * x_scale
            if form == "diff":
                yy, xx = yy.diff(), xx.diff()
            d = pd.concat([yy, xx], axis=1).dropna()
            L = newey_west_lags(len(d))
            hac = _ols(d.iloc[:, 0], d.iloc[:, 1], "HAC", L)
            hc3 = _ols(d.iloc[:, 0], d.iloc[:, 1], "HC3")
            rows.append(
                {
                    "y": y,
                    "x": x,
                    "form": form,
                    "n": int(hac.nobs),
                    "coef": hac.params[1],
                    "t_HAC": hac.tvalues[1],
                    "p_HAC": hac.pvalues[1],
                    "t_HC3": hc3.tvalues[1],
                    "p_HC3": hc3.pvalues[1],
                    "r2": hac.rsquared,
                    "durbin_watson": durbin_watson(hac.resid),
                    "nw_lags": L,
                }
            )
    return pd.DataFrame(rows)


def granger_table(df: pd.DataFrame, a: str, b: str, max_lag: int = 6, diff: bool = True) -> pd.DataFrame:
    """Granger tests a -> b and b -> a with VAR(AIC) lag selection."""
    d = df[[a, b]].diff().dropna() if diff else df[[a, b]].dropna()
    sel = VAR(d.to_numpy()).select_order(maxlags=max_lag)
    p = max(1, int(sel.aic))
    rows = []
    for cause, effect in ((a, b), (b, a)):
        # statsmodels < 0.15 prints every test; keep the console clean.
        with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = grangercausalitytests(d[[effect, cause]].to_numpy(), maxlag=[p])
        f, pval, df_d, df_n = res[p][0]["ssr_ftest"]
        rows.append(
            {
                "cause": cause,
                "effect": effect,
                "form": "diff" if diff else "level",
                "lag_aic": p,
                "F": f,
                "p": pval,
                "n": len(d),
            }
        )
    return pd.DataFrame(rows)

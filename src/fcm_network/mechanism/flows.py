"""Reallocation, capital strength and timing tests (docs/plans/analysis_plan_flows_capital_timing.md).

* Dollar-flow conservation: do the bank inflow and the non-bank outflow after
  volatility shocks offset each other? Two one-sided tests (TOST) of
  equivalence for the total response.
* Capital cushion: log(adjusted net capital / net capital requirement), a
  direct measure of an FCM's financial strength, used as the focal FCM-level
  variable in the label-permutation panel test of :mod:`fcm_network.mechanism`.
* Timing: a lead (anticipation) test, a cumulative local projection (Jorda
  2005) and a reverse-predictability test, all with Newey-West errors.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from fcm_network.groups.bankcluster import strata_codes
from fcm_network.mechanism.response import FEDesign

# ---------------------------------------------------------------------------
# dollar flows and equivalence
# ---------------------------------------------------------------------------


def dollar_flows(p: pd.DataFrame, label: str = "bank") -> pd.DataFrame:
    """Dollar changes of label-1 and label-0 FCMs divided by their combined lagged total.

    ``p`` has Date, O, growth (consecutive-month growth of O) and the label;
    rows without a growth rate (gaps, merger months) are left out.
    """
    d = p.dropna(subset=["growth Absolute Value O", label]).copy()
    d["O_lag"] = d["O"] / (1 + d["growth Absolute Value O"])
    d["dO"] = d["O"] - d["O_lag"]
    tot = d.groupby("Date")["O_lag"].sum()
    flows = d.groupby(["Date", label])["dO"].sum().unstack(label)
    out = pd.DataFrame({"TB": flows.get(1.0) / tot, "TN": flows.get(0.0) / tot})
    out["TT"] = out["TB"] + out["TN"]
    return out


def lag_sum(y: pd.Series, x: pd.Series, lags: int = 1, hac: int = 5):
    X = pd.concat({f"L{k}": x.shift(k) for k in range(lags + 1)}, axis=1)
    d = pd.concat([y.rename("y"), X], axis=1).dropna()
    m = sm.OLS(d["y"], sm.add_constant(d[X.columns])).fit(cov_type="HAC", cov_kwds={"maxlags": hac})
    w = np.r_[0.0, np.ones(lags + 1)]
    return float(w @ m.params.to_numpy()), float(np.sqrt(w @ m.cov_params().to_numpy() @ w)), int(m.nobs)


def tost_equivalence(total: float, se_total: float, margin: float) -> dict:
    """Two one-sided tests that ``total`` lies within (-margin, margin)."""
    margin = abs(margin)
    z_low = (total + margin) / se_total
    z_high = (margin - total) / se_total
    p = float(max(1 - stats.norm.cdf(z_low), 1 - stats.norm.cdf(z_high)))
    return {
        "total": total,
        "se": se_total,
        "margin": margin,
        "p_equivalence": p,
        "ci90": (total - 1.645 * se_total, total + 1.645 * se_total),
    }


# ---------------------------------------------------------------------------
# capital cushion
# ---------------------------------------------------------------------------


def cushion_series(md: pd.DataFrame) -> pd.DataFrame:
    """Monthly log capital cushion and its 12-month lagged mean per FCM.

    ``md`` has ID_For, Date, ANC (adjusted net capital), NCR (requirement).
    """
    d = md.copy()
    d["cushion"] = np.log((d["ANC"] / d["NCR"]).where((d["ANC"] > 0) & (d["NCR"] > 0)))
    d = d.sort_values(["ID_For", "Date"])
    d["cushion_lag12"] = d.groupby("ID_For")["cushion"].transform(lambda s: s.shift(1).rolling(12, min_periods=6).mean())
    return d[["ID_For", "Date", "cushion", "cushion_lag12"]]


def firm_level(des: FEDesign, col: str, how: str = "mean") -> np.ndarray:
    g = des.df.groupby("ID_For")[col]
    v = g.mean() if how == "mean" else g.agg(lambda s: s.mode().iloc[0] if s.notna().any() else np.nan)
    return v.reindex(des.firms).to_numpy(float)


def strata_for(des: FEDesign, cols: tuple[str, ...]) -> np.ndarray:
    size = firm_level(des, "size")
    bins = [firm_level(des, c, "mode") for c in cols]
    return strata_codes(size, *bins)


# ---------------------------------------------------------------------------
# timing
# ---------------------------------------------------------------------------


def lead_test(gap: pd.Series, x: pd.Series, leads: int = 3, hac: int = 5) -> dict:
    """Wald test that future shocks do not predict the current gap."""
    X = pd.concat(
        {**{f"F{k}": x.shift(-k) for k in range(1, leads + 1)}, "L0": x, "L1": x.shift(1), "G1": gap.shift(1), "G2": gap.shift(2)},
        axis=1,
    )
    d = pd.concat([gap.rename("y"), X], axis=1).dropna()
    m = sm.OLS(d["y"], sm.add_constant(d[X.columns])).fit(cov_type="HAC", cov_kwds={"maxlags": hac})
    names = [f"F{k}" for k in range(1, leads + 1)]
    R = np.zeros((leads, len(m.params)))
    for i, nm in enumerate(names):
        R[i, list(m.params.index).index(nm)] = 1.0
    w = m.wald_test(R, scalar=True)
    ci = {nm: tuple(m.conf_int().loc[nm]) for nm in names}
    return {"lead_coefs": {nm: float(m.params[nm]) for nm in names}, "wald_p": float(w.pvalue), "ci95": ci, "n": int(m.nobs)}


def local_projection(gap: pd.Series, x: pd.Series, h: int, cumulative: bool = False) -> dict:
    """Coefficient of x_t in gap_{t+h} (or gap_t + ... + gap_{t+h}) with lag controls."""
    if cumulative:
        y = sum(gap.shift(-k) for k in range(h + 1))
    else:
        y = gap.shift(-h)
    X = pd.concat({"X": x, "L1": x.shift(1), "L2": x.shift(2), "G1": gap.shift(1), "G2": gap.shift(2)}, axis=1)
    d = pd.concat([y.rename("y"), X], axis=1).dropna()
    m = sm.OLS(d["y"], sm.add_constant(d[X.columns])).fit(cov_type="HAC", cov_kwds={"maxlags": h + 5})
    return {
        "h": h,
        "coef": float(m.params["X"]),
        "se": float(m.bse["X"]),
        "t": float(m.tvalues["X"]),
        "p": float(m.pvalues["X"]),
        "n": int(m.nobs),
    }


def reverse_test(gap: pd.Series, x: pd.Series) -> dict:
    """Does the gap predict next month's shock? (two-sided)"""
    X = pd.concat({"G0": gap, "G1": gap.shift(1), "L0": x, "L1": x.shift(1)}, axis=1)
    d = pd.concat([x.shift(-1).rename("y"), X], axis=1).dropna()
    m = sm.OLS(d["y"], sm.add_constant(d[X.columns])).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    return {"coef": float(m.params["G0"]), "t": float(m.tvalues["G0"]), "p": float(m.pvalues["G0"]), "ci95": tuple(m.conf_int().loc["G0"])}

"""FCMs' own funds in customer accounts (appendix; docs/plans/analysis_plan_own_funds.md)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from fcm_network.data.inputs import CONTROLS
from fcm_network.data.io import parse_month
from fcm_network.data.panel import link_successions
from fcm_network.mechanism import response as me

START = pd.Timestamp("2012-01-01")


COLS = {
    "R": "Customers' Seg Required 4d(a)(2)",
    "E": "Excess/Deficient Funds in Seg",
    "TRI": "Target Residual Interest in Seg",
    "SW": "Customer Amount Cleared Swap Seg Required",
}


def own_funds(data: str, links: pd.DataFrame) -> pd.DataFrame:
    """FCM-month own-funds variables (successions linked, consecutive months only)."""
    md = pd.read_excel(data, sheet_name="MainData", usecols=["ID_For", "Year", "Month", *COLS.values()])
    md["Date"] = pd.to_datetime(
        {"year": pd.to_numeric(md["Year"], errors="coerce"), "month": md["Month"].map(parse_month), "day": 1}, errors="coerce"
    )
    md = md.dropna(subset=["ID_For", "Date"]).copy()
    md["ID_For"] = md["ID_For"].astype(int)
    return own_funds_frame(link_successions(md, links))


def own_funds_frame(md: pd.DataFrame) -> pd.DataFrame:
    """Own-funds variables from rows with ID_For, Date and the raw COLS columns."""
    md = md.copy()
    for k, c in COLS.items():
        md[k] = pd.to_numeric(md[c], errors="coerce")
    d = md.groupby(["ID_For", "Date"], as_index=False)[list(COLS)].sum(min_count=1)
    d = d.sort_values(["ID_For", "Date"]).reset_index(drop=True)
    g = d.groupby("ID_For")
    prev = g[list(COLS)].shift(1)
    consec = (d["Date"] - pd.DateOffset(months=1)) == g["Date"].shift(1)
    ok = consec & (d["R"] > 0) & (prev["R"] > 0) & d["E"].notna() & prev["E"].notna()
    d["y1"] = np.where(ok, d["E"] / d["R"] - prev["E"] / prev["R"], np.nan)
    d["y2"] = np.where(ok, (d["E"] - prev["E"]) / prev["R"], np.nan)
    d["g_req"] = np.where(ok, d["R"] / prev["R"] - 1, np.nan)
    d["tri_ratio"] = np.where(d["R"] > 0, d["TRI"] / d["R"], np.nan)
    oks = consec & (d["SW"] > 0) & (prev["SW"] > 0)
    d["SW_lag"] = np.where(oks, prev["SW"], np.nan)
    return d


def winsor(s: pd.Series) -> pd.Series:
    lo, hi = s.quantile([0.01, 0.99])
    return s.clip(lo, hi)


def two_sided(r: dict) -> float:
    return min(1.0, 2 * min(r["p_upper"], r["p_lower"]))


def design(df: pd.DataFrame, outcome: str, regs: tuple[str, ...], controls=CONTROLS):
    d = df.dropna(subset=[outcome, *regs]).copy()
    d["y"] = winsor(d[outcome])
    des = me.build_design(d, regs, controls)
    lab, strata = me.firm_strata(des)
    return des, lab, strata


def permute(lab: np.ndarray, groups, rng) -> np.ndarray:
    lp = lab.copy()
    for g in groups:
        if len(g) > 1:
            lp[g] = lab[rng.permutation(g)]
    return lp


def calibrate(des, lab, strata, reg, rng, draws=100, n_perm=199) -> dict:
    """Size with placebo labels; power with an effect planted on the placebo label."""
    groups = [np.flatnonzero(strata == k) for k in np.unique(strata)]
    yv = des.df["y"].to_numpy(float)
    xv = des.df[reg].to_numpy(float)
    unit = np.std(yv) / np.std(xv)
    out = {}
    for name, k in (("size", 0.0), ("power_0.10", 0.10), ("power_0.25", 0.25)):
        rej = 0
        for _ in range(draws):
            lp = permute(lab, groups, rng)
            yy = yv + k * unit * xv * np.nan_to_num(lp[des.fi])
            r = me.permutation_test(des, yy, rng, n_perm, lp, strata)[reg]
            rej += two_sided(r) < 0.05
        out[name] = rej / draws
    return out


def sum_test(des, lab, strata, rng, n_perm=499) -> dict:
    """Sum of the bank x regressor coefficients over all regressors; stratified permutation p."""
    groups = [np.flatnonzero(strata == k) for k in np.unique(strata)]
    yr = me._residual_y(des, des.df["y"].to_numpy(float))
    obs = float(me._focal_t(des, yr, lab)[0].sum())
    null = np.array([me._focal_t(des, yr, permute(lab, groups, rng))[0].sum() for _ in range(n_perm)])
    pu = (1 + int((null >= obs).sum())) / (n_perm + 1)
    pl = (1 + int((null <= obs).sum())) / (n_perm + 1)
    return {"coef_sum": obs, "p": min(1.0, 2 * min(pu, pl))}


def holm(ps: dict) -> dict:
    keys = sorted(ps, key=ps.get)
    m, run, out = len(keys), 0.0, {}
    for i, k in enumerate(keys):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out

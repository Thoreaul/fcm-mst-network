"""FCMs' own funds in customer accounts (docs/analysis_plan_own_funds.md).

    python scripts/run_own_funds.py --data WORKBOOK --macro macro_monthly.csv --out results/own_funds

Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import run_volatility_response as rvr

from fcm_network import mechanism as me
from fcm_network.config import Config
from fcm_network.io import load_main_data, parse_month
from fcm_network.panel import build_panel, link_successions

START = pd.Timestamp("2012-01-01")
COLS = {
    "R": "Customers' Seg Required 4d(a)(2)",
    "E": "Excess/Deficient Funds in Seg",
    "TRI": "Target Residual Interest in Seg",
    "SW": "Customer Amount Cleared Swap Seg Required",
}
TESTS = {"BF1": ("y1", "dVIX"), "BF2": ("y2", "g_req")}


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


def design(df: pd.DataFrame, outcome: str, regs: tuple[str, ...], controls=rvr.CONTROLS):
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


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--macro", required=True)
    ap.add_argument("--out", default="results/own_funds")
    ap.add_argument("--draws", type=int, default=100)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    _, rep = build_panel(load_main_data(a.data), Config())
    _, panel, attrs, _, shocks, df = rvr.load_inputs(a.data, a.macro)
    of = own_funds(a.data, rep.links)
    df = df.merge(of[["ID_For", "Date", "y1", "y2", "g_req", "tri_ratio"]], on=["ID_For", "Date"], how="left")
    df = df[df["Date"] >= START].copy()
    df["dVIX_l1"] = df["Date"].map(shocks["dVIX"].shift(1))
    s: dict = {"sample": [str(df["Date"].min().date()), str(df["Date"].max().date())]}

    # calibration first
    s["calibration"] = {}
    designs = {}
    for i, (name, (yv, xv)) in enumerate(TESTS.items()):
        designs[name] = design(df, yv, (xv,))
        s["calibration"][name] = calibrate(*designs[name], xv, np.random.default_rng(6100 + i), a.draws)
    s["valid"] = {k: bool(v["size"] <= 0.08) for k, v in s["calibration"].items()}

    # tests
    for i, (name, (_, xv)) in enumerate(TESTS.items()):
        des, lab, strata = designs[name]
        r = me.permutation_test(des, None, np.random.default_rng(6200 + i), 999, lab, strata)[xv]
        s[name] = {
            "coef": r["coef"],
            "t": r["t"],
            "p": two_sided(r),
            "n_obs": int(len(des.df)),
            "n_fcms": int(len(des.firms)),
            "n_bank_fcms": int(np.nansum(lab)),
            "sd_outcome": float(des.df["y"].std()),
            "sd_regressor": float(des.df[xv].std()),
        }
    s["holm"] = holm({k: s[k]["p"] for k in TESTS})
    s["significant"] = {k: bool(s["holm"][k] < 0.05 and s["valid"][k]) for k in TESTS}

    # exploratory
    ex: dict = {}
    ex["BF1_lags_0_1"] = sum_test(*design(df, "y1", ("dVIX", "dVIX_l1")), np.random.default_rng(6300))
    d14 = df[(df["Date"] >= "2014-01-01") & df["tri_ratio"].notna()].copy()
    d14["tri_ratio"] = winsor(d14["tri_ratio"])
    for i, (name, (yv, xv)) in enumerate(TESTS.items()):
        des, lab, strata = design(d14, yv, (xv,), (*rvr.CONTROLS, "tri_ratio"))
        r = me.permutation_test(des, None, np.random.default_rng(6400 + i), 499, lab, strata)[xv]
        ex[f"{name}_from2014_tri_control"] = {"coef": r["coef"], "p": two_sided(r), "n_obs": int(len(des.df))}

    w = of[(of["Date"] >= "2014-01-01") & of["SW_lag"].notna()].merge(
        attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    wb = w[w["bank"] == 1]
    agg = wb.groupby("Date")[["SW", "SW_lag"]].sum()
    gsw = (agg["SW"] / agg["SW_lag"] - 1).rename("g_sw")
    v = shocks["dVIX"].reindex(gsw.index)
    hac = me.lagged_sum_regression(gsw, v, 1)
    cs = me.circular_shift_sum(gsw, v, 1, 12)
    ex["swaps_layer_bank_vix"] = {
        "sum": hac["sum"],
        "t_hac": hac["t_hac"],
        "p_shift_upper": cs["p_upper"],
        "p_shift_lower": cs["p_lower"],
        "n_months": hac["n"],
        "n_bank_fcms": int(wb["ID_For"].nunique()),
        "n_nonbank_fcms": int(w.loc[w["bank"] == 0, "ID_For"].nunique()),
    }
    both = (
        wb.assign(g_sw=wb["SW"] / wb["SW_lag"] - 1)
        .merge(panel[["ID_For", "Date", "growth Absolute Value O"]], on=["ID_For", "Date"])
        .dropna(subset=["g_sw", "growth Absolute Value O"])
    )
    cors = [x["g_sw"].corr(x["growth Absolute Value O"], method="spearman") for _, x in both.groupby("ID_For") if len(x) >= 24]
    ex["swaps_vs_futures_within_bank_fcm"] = {"n_fcms": len(cors), "mean_spearman": float(np.nanmean(cors)) if cors else None}
    s["exploratory"] = ex

    # post-hoc (not in the plan): BF2 with the regressor winsorised
    d2 = df.dropna(subset=["y2", "g_req"]).copy()
    d2["g_w"] = winsor(d2["g_req"])
    des, lab, strata = design(d2, "y2", ("g_w",))
    r = me.permutation_test(des, None, np.random.default_rng(6500), 999, lab, strata)["g_w"]
    s["posthoc"] = {
        "BF2_regressor_winsorised": {
            "coef": r["coef"],
            "coef_sd_units": r["coef"] * des.df["g_w"].std() / des.df["y"].std(),
            "p": two_sided(r),
            "calibration": calibrate(des, lab, strata, "g_w", np.random.default_rng(6501), a.draws),
        },
        "BF1_coef_sd_units": s["BF1"]["coef"] * s["BF1"]["sd_regressor"] / s["BF1"]["sd_outcome"],
    }

    with open(out / "own_funds_summary.json", "w") as fh:
        json.dump(s, fh, indent=2)
    print(json.dumps(s, indent=2))
    return s


if __name__ == "__main__":
    main()

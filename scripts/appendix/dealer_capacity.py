"""Dealer balance-sheet capacity and the bank FCMs' volatility response
(docs/plans/analysis_plan_dealer_capacity.md).

    python scripts/appendix/dealer_capacity.py --data WORKBOOK --macro macro_monthly.csv \
        --capacity dealer_capacity_monthly.csv --out results/dealer_capacity

``dealer_capacity_monthly.csv``: Date, pd_tsy_net, pd_tsy_repo_gross, sofr_minus_effr
(monthly means of the New York Fed primary dealer statistics and reference rates).
Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fcm_network.appendix import own_funds as of
from fcm_network.data import inputs as din
from fcm_network.mechanism import response as me
from fcm_network.stats.multitest import holm

TESTS = {"DC1": ("pd_tsy_net", "2013-05-01"), "DC2": ("sofr_minus_effr", "2018-05-01")}
END = "2026-09-01"


def states(path: str) -> pd.DataFrame:
    c = pd.read_csv(path, parse_dates=["Date"]).set_index("Date").sort_index()
    c["sofr_minus_effr"] = 100 * c["sofr_minus_effr"]  # basis points
    return c


def frame(df, cap, col, start, lag=1):
    s = cap[col].shift(lag).rename("S")
    d = df[(df["Date"] >= start) & (df["Date"] <= END)].merge(s, left_on="Date", right_index=True, how="left")
    d = d.dropna(subset=["S", "dVIX"]).copy()
    m = d.drop_duplicates("Date")["S"]
    d["S"] = (d["S"] - m.mean()) / m.std()
    d["dVIXxS"] = d["dVIX"] * d["S"]
    return d


def run_one(d, rng, n_perm):
    des = me.build_design(d, ("dVIX", "S", "dVIXxS"), din.CONTROLS)
    lab, strata = me.firm_strata(des)
    r = me.permutation_test(des, None, rng, n_perm, lab, strata)["dVIXxS"]
    return des, lab, strata, r


def calibrate_lower(des, lab, strata, rng, draws=100, n_perm=199):
    """Size (lower tail) with placebo labels; power with a negative effect planted on the placebo label."""
    groups = [np.flatnonzero(strata == k) for k in np.unique(strata)]
    yv = des.df["y"].to_numpy(float)
    xv = des.df["dVIXxS"].to_numpy(float)
    unit = np.std(yv) / np.std(xv)
    out = {}
    for name, k in (("size", 0.0), ("power_-0.10", -0.10), ("power_-0.25", -0.25)):
        rej = 0
        for _ in range(draws):
            lp = of.permute(lab, groups, rng)
            yy = yv + k * unit * xv * np.nan_to_num(lp[des.fi])
            rej += me.permutation_test(des, yy, rng, n_perm, lp, strata)["dVIXxS"]["p_lower"] < 0.05
        out[name] = rej / draws
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--macro", required=True)
    ap.add_argument("--capacity", required=True)
    ap.add_argument("--out", default="results/dealer_capacity")
    ap.add_argument("--draws", type=int, default=100)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    _, panel, attrs, _, shocks, df = din.load_inputs(a.data, a.macro)
    cap = states(a.capacity)
    s: dict = {"calibration": {}}

    frames = {k: frame(df, cap, col, start) for k, (col, start) in TESTS.items()}
    designs = {}
    for i, (k, d) in enumerate(frames.items()):
        des = me.build_design(d, ("dVIX", "S", "dVIXxS"), din.CONTROLS)
        lab, strata = me.firm_strata(des)
        designs[k] = (des, lab, strata)
        s["calibration"][k] = calibrate_lower(des, lab, strata, np.random.default_rng(9100 + i), a.draws)
    s["valid"] = {k: bool(v["size"] <= 0.08) for k, v in s["calibration"].items()}

    for i, k in enumerate(TESTS):
        des, lab, strata = designs[k]
        r = me.permutation_test(des, None, np.random.default_rng(9200 + i), 999, lab, strata)["dVIXxS"]
        s[k] = {
            "coef": r["coef"],
            "coef_sd_units": r["coef"] * des.df["dVIXxS"].std() / des.df["y"].std(),
            "t": r["t"],
            "p_lower": r["p_lower"],
            "p_upper": r["p_upper"],
            "n_obs": int(len(des.df)),
            "n_fcms": int(len(des.firms)),
            "n_bank_fcms": int(np.nansum(lab)),
            "months": [str(des.df["Date"].min().date()), str(des.df["Date"].max().date())],
        }
    adj = holm(np.array([s[k]["p_lower"] for k in TESTS]))
    s["holm"] = {k: float(v) for k, v in zip(TESTS, adj, strict=True)}
    s["significant"] = {k: bool(s["holm"][k] < 0.05 and s["valid"][k]) for k in TESTS}

    ex: dict = {}
    for i, (k, (col, start)) in enumerate(TESTS.items()):
        _, _, _, r = run_one(frame(df, cap, col, start, lag=0), np.random.default_rng(9300 + i), 499)
        ex[f"{k}_same_month"] = {"coef": r["coef"], "p_lower": r["p_lower"], "p_upper": r["p_upper"]}
    _, _, _, r = run_one(frame(df, cap, "pd_tsy_repo_gross", "2013-05-01"), np.random.default_rng(9400), 499)
    ex["S3_gross_repo"] = {"coef": r["coef"], "p_lower": r["p_lower"], "p_upper": r["p_upper"]}

    p = panel[["ID_For", "Date", "O", "growth Absolute Value O"]].merge(
        attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    p = p.sort_values(["ID_For", "Date"])
    p["bank_prev"] = p.groupby("ID_For")["bank"].shift(1)
    gg = me.group_growth(p[p["bank"] == p["bank_prev"]], "bank").join(shocks["dVIX"], how="left")
    for k, (col, start) in TESTS.items():
        g = gg.loc[start:END].join(cap[col].shift(1).rename("S")).dropna(subset=["gap", "dVIX", "S"])
        g["S"] = (g["S"] - g["S"].mean()) / g["S"].std()
        X = sm.add_constant(pd.DataFrame({"dVIX": g["dVIX"], "S": g["S"], "dVIXxS": g["dVIX"] * g["S"]}))
        f = sm.OLS(g["gap"], X).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
        ex[f"{k}_aggregate_gap"] = {"coef": float(f.params["dVIXxS"]), "t_hac": float(f.tvalues["dVIXxS"]), "n_months": int(f.nobs)}
    s["exploratory"] = ex

    with open(out / "dealer_capacity_summary.json", "w") as fh:
        json.dump(s, fh, indent=2)
    print(json.dumps(s, indent=2))
    return s


if __name__ == "__main__":
    main()

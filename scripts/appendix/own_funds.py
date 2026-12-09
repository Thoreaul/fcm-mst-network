"""FCMs' own funds in customer accounts (docs/plans/analysis_plan_own_funds.md).

    python scripts/appendix/own_funds.py --data WORKBOOK --macro macro_monthly.csv --out results/own_funds

Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from fcm_network.appendix.own_funds import START, calibrate, design, holm, own_funds, sum_test, two_sided, winsor
from fcm_network.config import Config
from fcm_network.data import inputs as din
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel
from fcm_network.mechanism import response as me

TESTS = {"BF1": ("y1", "dVIX"), "BF2": ("y2", "g_req")}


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
    _, panel, attrs, _, shocks, df = din.load_inputs(a.data, a.macro)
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
        des, lab, strata = design(d14, yv, (xv,), (*din.CONTROLS, "tri_ratio"))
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

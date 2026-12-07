"""Mechanism tests (docs/analysis_plan_mechanism.md).

    python scripts/run_volatility_response.py calibrate --data WORKBOOK --macro macro_monthly.csv --out results/volatility_response
    python scripts/run_volatility_response.py run       --data WORKBOOK --macro macro_monthly.csv --out results/volatility_response

``macro_monthly.csv``: Date, VIX, FEDFUNDS, WPU01, OVX, GVZ (FRED monthly means).
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network import bankcluster as bc
from fcm_network import factors as fa
from fcm_network import mechanism as me
from fcm_network import study as st
from fcm_network.config import Config
from fcm_network.io import load_main_data, parse_month
from fcm_network.panel import build_panel, link_successions
from fcm_network.windows import non_overlapping, rolling_windows

CONTROLS = ("bd", "foreign", "size")


def load_inputs(data: str, macro_path: str):
    cfg = Config()
    panel, rep = build_panel(load_main_data(data), cfg)
    attrs = bc.load_attributes(data, rep.links)
    sw = pd.read_excel(data, sheet_name="MainData", usecols=["ID_For", "Year", "Month", "Customer Amount Cleared Swap Seg Required"])
    sw["Date"] = pd.to_datetime(
        {"year": pd.to_numeric(sw["Year"], errors="coerce"), "month": sw["Month"].map(parse_month), "day": 1}, errors="coerce"
    )
    sw = sw.dropna(subset=["ID_For", "Date"]).copy()
    sw["ID_For"] = sw["ID_For"].astype(int)
    sw = link_successions(sw, rep.links)
    sw["swap"] = (pd.to_numeric(sw["Customer Amount Cleared Swap Seg Required"], errors="coerce") > 0).astype(float)
    sw = sw.groupby(["ID_For", "Date"], as_index=False)["swap"].max()
    m = pd.read_csv(macro_path, parse_dates=["Date"]).set_index("Date").sort_index()
    shocks = pd.DataFrame(
        {
            "dVIX": np.log(m["VIX"]).diff(),
            "dOVX": np.log(m["OVX"]).diff(),
            "dGVZ": np.log(m["GVZ"]).diff(),
            "dFF": m["FEDFUNDS"].diff(),
        }
    )
    df = me.firm_month_panel(panel, attrs, shocks, sw)
    return cfg, panel, attrs, sw, shocks, df


def m2_sample(df):
    return df[(df["Date"] >= "2007-07-01")].copy()


def calibrate(df, out: Path, reps=200, n_perm=99, seed=11):
    d = m2_sample(df)
    des = me.build_design(d, ("dVIX", "dOVX"), CONTROLS)
    lab, strata = me.firm_strata(des)
    dd = des.df
    sd_y = float(dd["y"].std())
    _, ti = np.unique(dd["Date"], return_inverse=True)
    rng0 = np.random.default_rng(seed)
    rows = []
    for strength in (1.0, 2.0):
        for r in range(reps):
            rng = np.random.default_rng(seed + 1000 * r + int(strength * 7))
            nT = ti.max() + 1
            month_fx = rng.standard_normal(nT) * sd_y
            v = dd["dVIX"].to_numpy() / dd["dVIX"].std()
            o = dd["dOVX"].to_numpy() / dd["dOVX"].std()
            eff = 0.15 * sd_y * strength
            resp_v = eff * (dd["bd"].fillna(0) + dd["foreign"].fillna(0) - 0.7 * dd["size"]).to_numpy()
            resp_o = eff * (-dd["bd"].fillna(0) + 0.5 * dd["size"]).to_numpy()
            # AR(1) t(5) noise per FCM, in calendar order
            e = np.zeros(len(dd))
            for _fid, idx in dd.groupby("ID_For").indices.items():
                u = rng.standard_t(5, len(idx)) / np.sqrt(5 / 3)
                x = np.zeros(len(idx))
                for k in range(len(idx)):
                    x[k] = (-0.17 * x[k - 1] if k else 0.0) + u[k]
                e[idx] = x * sd_y
            y = month_fx[ti] + resp_v * v + resp_o * o + e
            res = me.permutation_test(des, y, rng, n_perm, lab, strata)
            rows.append(
                {
                    "strength": strength,
                    "rep": r,
                    "M2a_p": res["dVIX"]["p_upper"],
                    "M2b_p": res["dOVX"]["p_lower"],
                }
            )
    _ = rng0
    cal = pd.DataFrame(rows)
    cal.to_csv(out / "calibration_m2.csv", index=False)
    summ = cal.groupby("strength")[["M2a_p", "M2b_p"]].apply(lambda x: (x < 0.05).mean())
    return summ


def run(cfg, panel, attrs, sw, shocks, df, out: Path, n_perm=999, seed=21):
    rng = np.random.default_rng(seed)
    summ = {}

    # ---- M1 aggregate flows -------------------------------------------------
    p = panel[["ID_For", "Date", "O", "growth Absolute Value O"]].merge(
        attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    p = p.sort_values(["ID_For", "Date"])
    p["bank_prev"] = p.groupby("ID_For")["bank"].shift(1)
    p = p[p["bank"] == p["bank_prev"]]
    gg = me.group_growth(p, "bank")
    gg = gg.join(shocks["dVIX"], how="left").loc["2002-04-01":]
    gg.to_csv(out / "m1_group_growth.csv")
    m1 = {}
    for col, name in (("gap", "gap"), ("g_bank1", "bank"), ("g_bank0", "nonbank")):
        hac = me.lagged_sum_regression(gg[col], gg["dVIX"], 1)
        cs = me.circular_shift_sum(gg[col], gg["dVIX"], 1, 12)
        m1[name] = {**hac, "p_shift_upper": cs["p_upper"], "p_shift_lower": cs["p_lower"]}
    total = (gg["g_bank1"] + gg["g_bank0"]) / 2
    m1["mean_of_groups"] = me.lagged_sum_regression(total, gg["dVIX"], 1)
    summ["M1"] = m1

    # ---- M2 differential sensitivity ---------------------------------------
    d2 = m2_sample(df)
    des = me.build_design(d2, ("dVIX", "dOVX"), CONTROLS)
    r2 = me.permutation_test(des, None, rng, n_perm)
    cf = me.clustered_fit(des)
    cf.to_csv(out / "m2_clustered_fit.csv", index=False)
    lab, _ = me.firm_strata(des)
    summ["M2"] = {
        "n_obs": int(len(des.df)),
        "n_fcms": int(len(des.firms)),
        "n_bank_fcms": int(np.nansum(lab)),
        "months": [str(des.df["Date"].min().date()), str(des.df["Date"].max().date())],
        "perm": r2,
        "clustered": cf.set_index("term").loc[["bankxdVIX", "bankxdOVX"]].to_dict("index"),
    }
    # robustness
    rob = {}
    desg = me.build_design(d2, ("dVIX", "dGVZ"), CONTROLS)
    rob["gvz_instead_of_ovx"] = me.permutation_test(desg, None, rng, n_perm)
    des_v = me.build_design(df[df["Date"] >= "2002-04-01"], ("dVIX",), CONTROLS)
    rob["vix_only_2002"] = me.permutation_test(des_v, None, rng, n_perm)
    d_ff = d2.copy()
    des_ff = me.build_design(d_ff, ("dVIX", "dOVX", "dFF"), CONTROLS)
    rob["with_fedfunds"] = me.permutation_test(des_ff, None, rng, n_perm)
    ns = d2.copy()
    ns["y"] = ns.groupby("ID_For")["y"].transform(lambda s: pd.Series(fa.normal_scores(s.to_numpy()[:, None])[:, 0], index=s.index))
    des_ns = me.build_design(ns, ("dVIX", "dOVX"), CONTROLS)
    rob["normal_score_outcome"] = me.permutation_test(des_ns, None, rng, n_perm)
    summ["M2_robustness"] = rob

    # ---- M3 swap clearing -----------------------------------------------------
    d3 = df[df["Date"] >= "2014-01-01"].copy()
    des3a = me.build_design(d3, ("dVIX",), CONTROLS)
    des3b = me.build_design(d3, ("dVIX",), (*CONTROLS, "swap"))
    r3a = me.permutation_test(des3a, None, rng, n_perm)
    r3b = me.permutation_test(des3b, None, rng, n_perm)
    cf3 = me.clustered_fit(des3b)
    cf3.to_csv(out / "m3_clustered_fit.csv", index=False)
    n_swap = int(d3.loc[d3["swap"] == 1, "ID_For"].nunique())
    swap_bank = d3[d3["swap"] == 1].groupby("ID_For")["bank_modal"].first()
    # cluster test without swap-clearing FCMs on post-2014 non-overlapping windows
    wins = [
        w
        for w in non_overlapping(rolling_windows(cfg.first_window_start, panel["Date"].max(), 36, 1))
        if w.start >= pd.Timestamp("2014-01-01")
    ]
    swap_ids = set(d3.loc[d3["swap"] == 1, "ID_For"].unique())
    cl = []
    for i, w in enumerate(wins):
        bw = bc.bank_window(panel, attrs, w, cfg)
        keep = ~np.isin(bw.ids, list(swap_ids))
        sub = replace(bw, x=bw.x[:, keep], ids=bw.ids[keep], size=bw.size[keep], attrs={k: v[keep] for k, v in bw.attrs.items()})
        t = bc.structural_null_test(sub, np.random.default_rng(900 + i), 499)
        cl.append({"window": bw.label, "n": int(keep.sum()), "n_bank": int(np.nansum(sub.attrs["bank"])), **t})
    cl = pd.DataFrame(cl)
    cl.to_csv(out / "m3_cluster_without_swap_fcms.csv", index=False)
    summ["M3"] = {
        "n_swap_fcms": n_swap,
        "share_swap_fcms_bank": float(swap_bank.mean()) if len(swap_bank) else None,
        "bank_dVIX_without_swap_control": r3a["dVIX"],
        "bank_dVIX_with_swap_control": r3b["dVIX"],
        "swap_dVIX_clustered": cf3.set_index("term").loc["swapxdVIX"].to_dict(),
        "cluster_without_swap_fcms_pooled_p": st.fisher(cl["p"]),
        "cluster_without_swap_fcms_excess": cl["excess"].round(4).tolist(),
    }

    # ---- confirmatory family ------------------------------------------------
    fam = {
        "M1a_gap_sum_positive": m1["gap"]["p_shift_upper"],
        "M1b_nonbank_sum_negative": m1["nonbank"]["p_shift_lower"],
        "M2a_bank_dVIX_positive": r2["dVIX"]["p_upper"],
        "M2b_bank_dOVX_negative": r2["dOVX"]["p_lower"],
        "M3a_bank_dVIX_survives_swap": r3b["dVIX"]["p_upper"],
    }
    order = sorted(fam, key=fam.get)
    holm, run_max = {}, 0.0
    for i, k in enumerate(order):
        run_max = max(run_max, min(1.0, (len(order) - i) * fam[k]))
        holm[k] = run_max
    summ["confirmatory_p"] = fam
    summ["holm"] = holm
    with open(out / "mechanism_summary.json", "w") as f:
        json.dump(summ, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return summ


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["calibrate", "run"])
    ap.add_argument("--data", default=os.environ.get("FCM_DATA"))
    ap.add_argument("--macro", required=True)
    ap.add_argument("--out", default="results/volatility_response")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg, panel, attrs, sw, shocks, df = load_inputs(a.data, a.macro)
    if a.mode == "calibrate":
        return calibrate(df, out)
    return run(cfg, panel, attrs, sw, shocks, df, out)


if __name__ == "__main__":
    print(main())

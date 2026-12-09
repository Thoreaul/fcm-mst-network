"""Reallocation, capital strength and timing tests (docs/plans/analysis_plan_flows_capital_timing.md).

python scripts/04_flows_capital_timing.py calibrate --data WORKBOOK --macro macro_monthly.csv --out results/flows_capital_timing
python scripts/04_flows_capital_timing.py run       --data WORKBOOK --macro macro_monthly.csv --out results/flows_capital_timing
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.data.inputs import load_inputs
from fcm_network.data.io import load_main_data, parse_month
from fcm_network.data.panel import build_panel, link_successions
from fcm_network.mechanism import flows as q
from fcm_network.mechanism import response as me

CTRL = ("bank_modal", "bd", "foreign", "size")


def capital(data: str, links: pd.DataFrame) -> pd.DataFrame:
    cols = [
        "ID_For",
        "Year",
        "Month",
        "Adjusted Net Capital",
        "Net Capital  Requirement",
        "Excess/Deficient Funds in Seg",
        "Customers' Seg Required 4d(a)(2)",
    ]
    md = pd.read_excel(data, sheet_name="MainData", usecols=cols)
    md["Date"] = pd.to_datetime(
        {"year": pd.to_numeric(md["Year"], errors="coerce"), "month": md["Month"].map(parse_month), "day": 1}, errors="coerce"
    )
    md = md.dropna(subset=["ID_For", "Date"]).copy()
    md["ID_For"] = md["ID_For"].astype(int)
    md = link_successions(md, links)
    md["ANC"] = pd.to_numeric(md["Adjusted Net Capital"], errors="coerce")
    md["NCR"] = pd.to_numeric(md["Net Capital  Requirement"], errors="coerce")
    seg_req = pd.to_numeric(md["Customers' Seg Required 4d(a)(2)"], errors="coerce")
    seg_ex = pd.to_numeric(md["Excess/Deficient Funds in Seg"], errors="coerce")
    md["excess_seg"] = np.log1p((seg_ex / seg_req).where((seg_req > 0) & (seg_ex > -seg_req)))
    md = md.groupby(["ID_For", "Date"], as_index=False)[["ANC", "NCR", "excess_seg"]].sum(min_count=1)
    cs = q.cushion_series(md)
    return cs.merge(md[["ID_For", "Date", "excess_seg"]], on=["ID_For", "Date"], how="left")


def prepare(data, macro):
    cfg, panel, attrs, sw, shocks, df = load_inputs(data, macro)

    _, rep = build_panel(load_main_data(data), cfg)
    cap = capital(data, rep.links)
    df = df.merge(cap, on=["ID_For", "Date"], how="left")
    df["cushion_firm"] = df.groupby("ID_For")["cushion"].transform("mean")
    df["excess_seg_firm"] = df.groupby("ID_For")["excess_seg"].transform("mean")
    df = df[df["Date"] >= "2002-04-01"].copy()
    return cfg, panel, attrs, shocks, df


def calibrate(df, out: Path, reps=200, n_perm=99, seed=5):
    rows = []
    for name, sub, ctrl, strat in (
        ("Q2a", df, CTRL, ("bank_modal", "bd", "foreign")),
        ("Q2b", df[df["bank_modal"] == 0], ("bd", "foreign", "size"), ("bd", "foreign")),
    ):
        des = me.build_design(sub.dropna(subset=["cushion_firm"]), ("dVIX",), ctrl)
        vals = q.firm_level(des, "cushion_firm")
        strata = q.strata_for(des, strat)
        dd = des.df
        sd_y = float(dd["y"].std())
        _, ti = np.unique(dd["Date"], return_inverse=True)
        v = dd["dVIX"].to_numpy() / dd["dVIX"].std()
        resp = 0.15 * sd_y * (dd["bank_modal"].fillna(0) + dd["bd"].fillna(0) + dd["foreign"].fillna(0) - 0.7 * dd["size"]).to_numpy()
        for r in range(reps):
            rng = np.random.default_rng(seed + 1000 * r + len(name))
            e = np.zeros(len(dd))
            for _fid, idx in dd.groupby("ID_For").indices.items():
                u = rng.standard_t(5, len(idx)) / np.sqrt(5 / 3)
                x = np.zeros(len(idx))
                for k in range(len(idx)):
                    x[k] = (-0.17 * x[k - 1] if k else 0.0) + u[k]
                e[idx] = x * sd_y
            y = rng.standard_normal(ti.max() + 1)[ti] * sd_y + resp * v + e
            res = me.permutation_test(des, y, rng, n_perm, vals, strata)
            rows.append({"test": name, "rep": r, "p_upper": res["dVIX"]["p_upper"]})
    cal = pd.DataFrame(rows)
    cal.to_csv(out / "calibration_q2.csv", index=False)
    return cal.groupby("test")["p_upper"].apply(lambda s: float((s < 0.05).mean())).to_dict()


def lagged_cushion_fit(df):
    d = df.dropna(subset=["y", "dVIX", "cushion_lag12", "bank_modal", "bd", "foreign", "size"]).reset_index(drop=True)
    _, fi = np.unique(d["ID_For"], return_inverse=True)
    _, ti = np.unique(d["Date"], return_inverse=True)
    cols = {
        "cushion_lag12xdVIX": d["cushion_lag12"] * d["dVIX"],
        "cushion_lag12": d["cushion_lag12"],
        **{f"{z}xdVIX": d[z] * d["dVIX"] for z in ("bank_modal", "bd", "foreign", "size")},
    }
    X = np.column_stack([me.twoway_demean(c.to_numpy(float), fi, ti) for c in cols.values()])
    y = me.twoway_demean(d["y"].to_numpy(float), fi, ti)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ beta
    se = me.twoway_cluster_se(X, r, fi, ti)
    return pd.DataFrame({"term": list(cols), "coef": beta, "se_twoway": se, "t_twoway": beta / se}), len(d)


def run(cfg, panel, attrs, shocks, df, out: Path, n_perm=999, seed=31):
    rng = np.random.default_rng(seed)
    s = {}
    # ---- Q1 dollar flows --------------------------------------------------
    p = panel[["ID_For", "Date", "O", "growth Absolute Value O"]].merge(
        attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    p = p.sort_values(["ID_For", "Date"])
    p["bank_prev"] = p.groupby("ID_For")["bank"].shift(1)
    p = p[p["bank"] == p["bank_prev"]]
    fl = q.dollar_flows(p).join(shocks["dVIX"], how="left").loc["2002-04-01":]
    fl.to_csv(out / "q1_dollar_flows.csv")
    q1 = {}
    for c in ("TB", "TN", "TT"):
        est, se, n = q.lag_sum(fl[c], fl["dVIX"])
        cs = me.circular_shift_sum(fl[c], fl["dVIX"], 1, 12)
        q1[c] = {"sum": est, "se_hac": se, "t_hac": est / se, "n": n, "p_shift_upper": cs["p_upper"], "p_shift_lower": cs["p_lower"]}
    q1["equivalence"] = q.tost_equivalence(q1["TT"]["sum"], q1["TT"]["se_hac"], 0.5 * q1["TB"]["sum"])
    s["Q1"] = q1

    # ---- Q2 capital cushion ----------------------------------------------
    d2 = df.dropna(subset=["cushion_firm"])
    des = me.build_design(d2, ("dVIX",), CTRL)
    vals = q.firm_level(des, "cushion_firm")
    r2a = me.permutation_test(des, None, rng, n_perm, vals, q.strata_for(des, ("bank_modal", "bd", "foreign")))
    nb = d2[d2["bank_modal"] == 0]
    desb = me.build_design(nb, ("dVIX",), ("bd", "foreign", "size"))
    valsb = q.firm_level(desb, "cushion_firm")
    r2b = me.permutation_test(desb, None, rng, n_perm, valsb, q.strata_for(desb, ("bd", "foreign")))
    # bank coefficient with and without the cushion interaction (same sample)
    des_nb = me.build_design(d2, ("dVIX",), ("bd", "foreign", "size"))
    des_wc = me.build_design(d2, ("dVIX",), ("bd", "foreign", "size", "cushion_firm"))
    bank_without = me.permutation_test(des_nb, None, rng, n_perm)["dVIX"]
    bank_with = me.permutation_test(des_wc, None, rng, n_perm)["dVIX"]
    lag_fit, n_lag = lagged_cushion_fit(df)
    lag_fit.to_csv(out / "q2_lagged_cushion_fit.csv", index=False)
    d3 = df.dropna(subset=["excess_seg_firm"])
    des3 = me.build_design(d3, ("dVIX",), CTRL)
    r2s = me.permutation_test(
        des3, None, rng, n_perm, q.firm_level(des3, "excess_seg_firm"), q.strata_for(des3, ("bank_modal", "bd", "foreign"))
    )
    firm_c = d2.groupby("ID_For").agg(cushion=("cushion_firm", "first"), bank=("bank_modal", "first"))
    s["Q2"] = {
        "n_obs": int(len(des.df)),
        "n_fcms": int(len(des.firms)),
        "cushion_sd_across_fcms": float(np.nanstd(vals)),
        "median_cushion_bank": float(firm_c.loc[firm_c.bank == 1, "cushion"].median()),
        "median_cushion_nonbank": float(firm_c.loc[firm_c.bank == 0, "cushion"].median()),
        "Q2a_all": r2a["dVIX"],
        "Q2b_nonbank": {**r2b["dVIX"], "n_fcms": int(len(desb.firms))},
        "bank_dVIX_without_cushion": bank_without,
        "bank_dVIX_with_cushion": bank_with,
        "lagged_cushion_clustered": lag_fit.set_index("term").loc["cushion_lag12xdVIX"].to_dict(),
        "lagged_cushion_n_obs": int(n_lag),
        "excess_seg_alternative": {**r2s["dVIX"], "n_fcms": int(len(des3.firms))},
    }

    # ---- Q3 timing --------------------------------------------------------
    gg = pd.read_csv(out.parent / "volatility_response" / "m1_group_growth.csv", index_col=0, parse_dates=True)
    gap, x = gg["gap"], gg["dVIX"]
    s["Q3"] = {
        "Q3a_leads": q.lead_test(gap, x),
        "Q3b_cumulative_h1": q.local_projection(gap, x, 1, cumulative=True),
        "Q3c_reverse": q.reverse_test(gap, x),
        "lp_path": [q.local_projection(gap, x, h) for h in range(0, 7)],
    }

    fam = {
        "Q1a_bank_inflow": q1["TB"]["p_shift_upper"],
        "Q1a_nonbank_outflow": q1["TN"]["p_shift_lower"],
        "Q1b_equivalence": q1["equivalence"]["p_equivalence"],
        "Q2a_cushion": r2a["dVIX"]["p_upper"],
        "Q2b_cushion_nonbank": r2b["dVIX"]["p_upper"],
        "Q3b_response": s["Q3"]["Q3b_cumulative_h1"]["p"] / 2 if s["Q3"]["Q3b_cumulative_h1"]["coef"] > 0 else 1.0,
    }
    order = sorted(fam, key=fam.get)
    holm, run_max = {}, 0.0
    for i, k in enumerate(order):
        run_max = max(run_max, min(1.0, (len(order) - i) * fam[k]))
        holm[k] = run_max
    s["confirmatory_p"], s["holm"] = fam, holm
    s["non_rejection_tests"] = {"Q3a_leads_wald_p": s["Q3"]["Q3a_leads"]["wald_p"], "Q3c_reverse_p": s["Q3"]["Q3c_reverse"]["p"]}
    with open(out / "quality_summary.json", "w") as f:
        json.dump(s, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["calibrate", "run"])
    ap.add_argument("--data", default=os.environ.get("FCM_DATA"))
    ap.add_argument("--macro", required=True)
    ap.add_argument("--out", default="results/flows_capital_timing")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg, panel, attrs, shocks, df = prepare(a.data, a.macro)
    if a.mode == "calibrate":
        return calibrate(df, out)
    return run(cfg, panel, attrs, shocks, df, out)


if __name__ == "__main__":
    print(main())

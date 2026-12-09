"""Out-of-sample replication on 2023-10..2026-09 (docs/analysis_plan_replication.md).

    python scripts/extend_panel.py --data WORKBOOK --new-dir NEW_MONTHS --out EXTENDED.xlsx
    python scripts/run_replication.py --data EXTENDED.xlsx --inputs inputs --out results/replication

Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import run_mst_mechanism as rmm
from scipy import stats

from fcm_network import bankcluster as bc
from fcm_network import communities as cm
from fcm_network import mechanism as me
from fcm_network.config import Config
from fcm_network.io import load_main_data
from fcm_network.multitest import holm
from fcm_network.panel import build_panel
from fcm_network.windows import Window

R = Window(pd.Timestamp("2023-10-01"), pd.Timestamp("2026-09-01"))
FIT_END = pd.Timestamp("2025-10-01")


def _p_upper(obs, null):
    nv = np.asarray(null, float)
    nv = nv[np.isfinite(nv)]
    return (1 + int((nv >= obs).sum())) / (len(nv) + 1)


def gap_series(panel, attrs):
    p = panel[["ID_For", "Date", "O", "growth Absolute Value O"]].merge(
        attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    p = p.sort_values(["ID_For", "Date"])
    p["bank_prev"] = p.groupby("ID_For")["bank"].shift(1)
    p = p[p["bank"] == p["bank_prev"]]
    return me.group_growth(p, "bank").loc["2002-04-01":]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="workbook extended with the new months (scripts/extend_panel.py)")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", default="results/replication")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    inp = Path(a.inputs)

    cfg = Config()
    raw = load_main_data(a.data)
    panel, rep = build_panel(raw, cfg)
    attrs = bc.load_attributes(a.data, rep.links)
    bw = bc.bank_window(panel, attrs, R, cfg)
    lab = bw.attrs["bank"]
    s: dict = {
        "window": bw.label,
        "n_fcms": len(bw.ids),
        "n_bank": int(np.nansum(lab == 1)),
        "n_nonbank": int(np.nansum(lab == 0)),
        "n_unlabelled": int(np.isnan(lab).sum()),
        "new_months": 11,
        "panel_last_month": str(panel["Date"].max().date()),
    }

    # R1: B1 structural null
    t = bc.structural_null_test(bw, np.random.default_rng(2001), 999)
    s["R1"] = {"excess": t["excess"], "s3": t["s3"], "p": t["p"]}
    y, mats, idx = bc.dyadic_design(bw, bc.window_corr(bw.x))
    mats = bc.add_loading_product(bw, mats, idx)
    q = bc.mrqap_dsp(y, mats, "both_bank", np.random.default_rng(2002), 999)
    s["explor_R1_mrqap_loading"] = {"coef": q["coef"], "p": q["p"]}

    # R2: E3 leave-one-out AUC
    obs = cm.e3_stat(bw.x, lab)
    null = [cm.e3_stat(xs, lab) for xs in cm.surrogates(bw, np.random.default_rng(2003), 999)]
    s["R2"] = {"auc": obs, "null_mean": float(np.nanmean(null)), "p": _p_upper(obs, null)}
    s["explor_E1_gains"] = {k: float(v) for k, v in cm.e1_stat(bw.x, cm.partitions(bw)).items()}

    # R3: S1 residual clustering
    fac = rmm.load_factors(inp)
    rows = fac.index.get_indexer(pd.date_range(R.start, R.end, freq="MS"))
    if (rows < 0).any() or R.start - pd.DateOffset(months=1) < fac.index[0]:
        raise SystemExit("factor series do not cover the replication window")
    r3 = rmm.shift_test([rmm.window_prep(bw)], [rows], fac.to_numpy(float))
    s["R3"] = {"d_s3": r3["S1"]["stat"], "null_mean": r3["S1"]["null_mean"], "p": r3["S1"]["p"], "n_shifts": r3["n_shifts"]}
    s["explor_R3_mst_assort_change"] = {"stat": r3["S2"]["stat"], "p": r3["S2"]["p"]}

    # R4: margin -> gap, out of sample
    gg = gap_series(panel, attrs)
    mac = pd.read_csv(inp / "macro_monthly.csv", parse_dates=["Date"]).set_index("Date")
    d = gg[["gap"]].join(fac["dIM5"]).join(np.log(mac["VIX"]).diff().rename("dVIX"))
    d["dIM5_l1"] = d["dIM5"].shift(1)
    d = d.dropna()
    X = ["dIM5", "dIM5_l1", "dVIX"]
    fit = d.loc[:FIT_END]
    oos = d.loc[FIT_END + pd.DateOffset(months=1) :]
    A = np.column_stack([np.ones(len(fit)), fit[X]])
    b, *_ = np.linalg.lstsq(A, fit["gap"], rcond=None)
    pred = np.column_stack([np.ones(len(oos)), oos[X]]) @ b
    rho = float(stats.spearmanr(pred, oos["gap"])[0])
    rng = np.random.default_rng(2004)
    nullr = [stats.spearmanr(pred, rng.permutation(oos["gap"].to_numpy()))[0] for _ in range(9999)]
    s["R4"] = {
        "n_fit": len(fit),
        "n_out_of_sample": len(oos),
        "coef_sum_dIM5": float(b[1] + b[2]),
        "spearman_pred_actual": rho,
        "p": _p_upper(rho, nullr),
        "oos_span": [str(oos.index[0].date()), str(oos.index[-1].date())] if len(oos) else None,
    }

    # exploratory: second layer
    bs = bc.bank_window(panel, attrs, R, cfg, segment="S")
    ts = bc.structural_null_test(bs, np.random.default_rng(2005), 199)
    s["explor_S_layer"] = {"n_fcms": len(bs.ids), "excess": ts["excess"], "p": ts["p"]}

    ps = [s[k]["p"] for k in ("R1", "R2", "R3", "R4")]
    adj = holm(np.array(ps))
    s["holm"] = {k: float(v) for k, v in zip(("R1", "R2", "R3", "R4"), adj, strict=True)}
    s["replicated"] = {k: bool(v < 0.05) for k, v in s["holm"].items()}
    with open(out / "replication_summary.json", "w") as f:
        json.dump(s, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print(json.dumps(s, indent=2, default=str))
    return s


if __name__ == "__main__":
    main()

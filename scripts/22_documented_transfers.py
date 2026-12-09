"""Documented transfers of customer accounts (docs/plans/analysis_plan_transfers.md).

    python scripts/22_documented_transfers.py --data WORKBOOK --macro inputs/macro_monthly.csv \
        --events EVENTS.csv --out results/transfers

EVENTS.csv is the coded event list (FCM-level, not distributed): kind (succession / merger / exit),
src_id, det_receiver, doc_receiver, month, code (transfer / rename / wind-down / undocumented),
level, inter_group, source_title, source_url. Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from fcm_network.config import Config
from fcm_network.data import inputs as din
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel, mask_merger_months
from fcm_network.data.windows import Window
from fcm_network.groups import bankcluster as bc
from fcm_network.mechanism import response as me
from fcm_network.stats.proportions import poisson_binomial_upper, wilson

WINDOWS = [
    ("2002-04-01", "2005-03-01"),
    ("2005-04-01", "2008-03-01"),
    ("2008-04-01", "2011-03-01"),
    ("2011-04-01", "2014-03-01"),
    ("2014-04-01", "2017-03-01"),
    ("2017-04-01", "2020-03-01"),
    ("2020-04-01", "2023-03-01"),
]
DOCUMENTED = ("transfer", "rename")


def core_results(panel, attrs, cfg, macro, seed: int = 5100, reps: int = 499) -> dict:
    out: dict = {"B1": []}
    for i, (s, e) in enumerate(WINDOWS):
        bw = bc.bank_window(panel, attrs, Window(pd.Timestamp(s), pd.Timestamp(e)), cfg)
        t = bc.structural_null_test(bw, np.random.default_rng(seed + i), reps)
        out["B1"].append({"window": bw.label, "excess": float(t["excess"]), "p": float(t["p"])})
    gg = din.gap_series(panel, attrs)
    v = np.log(macro["VIX"]).diff().rename("dVIX")
    d = gg[["gap"]].join(v).dropna()
    hac = me.lagged_sum_regression(d["gap"], d["dVIX"], 1)
    cs = me.circular_shift_sum(d["gap"], d["dVIX"], 1, 12)
    out["M1"] = {"sum": float(hac["sum"]), "p_hac": float(stats.norm.sf(hac["t_hac"])), "p_shift_upper": float(cs["p_upper"])}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--macro", required=True)
    ap.add_argument("--events", required=True)
    ap.add_argument("--out", default="results/transfers")
    ap.add_argument("--reps", type=int, default=499)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cfg = Config()
    panel, rep = build_panel(load_main_data(a.data), cfg)
    attrs = bc.load_attributes(a.data, rep.links)
    labels = attrs.pivot_table(index="Date", columns="ID_For", values="bank", aggfunc="first")
    bal = panel.pivot_table(index="Date", columns="ID_For", values="O", aggfunc="first").sort_index()
    macro = pd.read_csv(a.macro, parse_dates=["Date"]).set_index("Date")
    ev = pd.read_csv(a.events, parse_dates=["month"])
    s: dict = {}

    # V1 precision
    v1 = {}
    for kind in ("succession", "merger"):
        d = ev[ev["kind"] == kind]
        doc = int(d["code"].isin(DOCUMENTED).sum())
        und = int((d["code"] == "undocumented").sum())
        contra = int(len(d) - doc - und)
        v1[kind] = {
            "detected": len(d),
            "documented": doc,
            "documented_level_A": int((d["code"].isin(DOCUMENTED) & (d["level"] == "A")).sum()),
            "undocumented": und,
            "contradicted": contra,
            "precision_excluding_undocumented": doc / (doc + contra) if doc + contra else float("nan"),
            "ci_excluding_undocumented": wilson(doc, doc + contra),
            "precision_undocumented_as_errors": doc / len(d) if len(d) else float("nan"),
            "ci_undocumented_as_errors": wilson(doc, len(d)),
        }
    s["V1"] = v1

    # V2 recall: documented single-receiver transfers to an FCM in the panel
    det_doc = ev[ev["kind"].isin(["succession", "merger"]) & ev["code"].isin(DOCUMENTED)]
    missed = ev[(ev["kind"] == "exit") & ev["code"].isin(DOCUMENTED) & ev["doc_receiver"].notna()].copy()
    missed["doc_receiver"] = missed["doc_receiver"].astype(int)
    in_panel = [
        int(r) in bal.columns and pd.Timestamp(m) in bal.index and np.isfinite(bal.at[pd.Timestamp(m), int(r)])
        for r, m in zip(missed["doc_receiver"], missed["month"], strict=True)
    ]
    missed = missed[np.array(in_panel, bool)]
    n_det, n_miss = len(det_doc), len(missed)
    s["V2"] = {
        "documented_transfers": n_det + n_miss,
        "detected": n_det,
        "missed": n_miss,
        "recall": n_det / (n_det + n_miss),
        "ci": wilson(n_det, n_det + n_miss),
        "missed_by_level": missed["level"].value_counts().to_dict(),
        "exits_by_code": ev[ev["kind"] == "exit"]["code"].value_counts().to_dict(),
    }

    # V3 robustness: mask the receivers of documented but missed transfers
    corr = pd.DataFrame({"to_id": missed["doc_receiver"].astype(int), "month": missed["month"]})
    panel_c = mask_merger_months(panel, corr)
    orig = core_results(panel, attrs, cfg, macro, reps=a.reps)
    corrd = core_results(panel_c, attrs, cfg, macro, reps=a.reps)
    rows = []
    for o, c in zip(orig["B1"], corrd["B1"], strict=True):
        rows.append({"window": o["window"], "excess_orig": o["excess"], "excess_corr": c["excess"], "p_orig": o["p"], "p_corr": c["p"]})
    b1 = pd.DataFrame(rows)
    n_sig_o, n_sig_c = int((b1["p_orig"] < 0.05).sum()), int((b1["p_corr"] < 0.05).sum())
    mean_o, mean_c = float(b1["excess_orig"].mean()), float(b1["excess_corr"].mean())
    m_o, m_c = orig["M1"], corrd["M1"]
    s["V3"] = {
        "n_masked_receiver_months": len(corr),
        "B1_windows": rows,
        "B1_mean_excess": [mean_o, mean_c],
        "B1_windows_p_below_05": [n_sig_o, n_sig_c],
        "M1_orig": m_o,
        "M1_corr": m_c,
        "robust_B1": bool(abs(mean_c - mean_o) < 0.2 * abs(mean_o) and abs(n_sig_c - n_sig_o) <= 1),
        "robust_M1": bool(
            abs(m_c["sum"] - m_o["sum"]) < 0.2 * abs(m_o["sum"])
            and (m_c["p_shift_upper"] < 0.05) == (m_o["p_shift_upper"] < 0.05)
            and (m_c["p_hac"] < 0.05) == (m_o["p_hac"] < 0.05)
        ),
    }

    # T1 transfer homophily
    t = ev[(ev["code"] == "transfer") & ev["inter_group"].astype(bool)].copy()
    recs = []
    for _, r in t.iterrows():
        m = pd.Timestamp(r["month"])
        prev = m - pd.DateOffset(months=1)
        rcv = int(r["doc_receiver"]) if pd.notna(r["doc_receiver"]) else int(r["det_receiver"])
        src_col = int(r["src_id"]) if int(r["src_id"]) in labels.columns else rcv  # successions: history merged into receiver
        g_src = labels.at[prev, src_col] if (prev in labels.index and src_col in labels.columns) else np.nan
        g_rcv = labels.at[m, rcv] if (m in labels.index and rcv in labels.columns) else np.nan
        if not (np.isfinite(g_src) and np.isfinite(g_rcv)):
            continue
        b = bal.loc[prev].drop(index=[c for c in {int(r["src_id"])} if c in bal.columns], errors="ignore")
        lab = labels.loc[prev].reindex(b.index)
        ok = b.notna() & lab.notna()
        p = float(b[ok & (lab == g_src)].sum() / b[ok].sum())
        recs.append(
            {
                "same": int(g_src == g_rcv),
                "p_same": p,
                "src_bank": float(g_src),
                "rcv_bank": float(g_rcv),
                "forced": "court" in str(r["source_title"]).lower(),  # court-approved sales out of insolvency
                "kind": r["kind"],
            }
        )
    td = pd.DataFrame(recs)
    k = int(td["same"].sum())
    s["T1"] = {
        "n_events": len(td),
        "same_group": k,
        "expected_same": float(td["p_same"].sum()),
        "p": poisson_binomial_upper(k, td["p_same"].to_numpy()),
        "by_source": td.groupby("src_bank")["same"].agg(["count", "sum"]).to_dict(),
    }
    ex = {}
    for name, sub in (("forced", td[td["forced"]]), ("voluntary", td[~td["forced"]])):
        kk = int(sub["same"].sum())
        ex[name] = {
            "n": len(sub),
            "same": kk,
            "expected": float(sub["p_same"].sum()),
            "p": poisson_binomial_upper(kk, sub["p_same"].to_numpy()) if len(sub) else None,
        }
    s["exploratory"] = ex

    with open(out / "transfers_summary.json", "w") as fh:
        json.dump(s, fh, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print(json.dumps(s, indent=2, default=str))
    return s


if __name__ == "__main__":
    main()

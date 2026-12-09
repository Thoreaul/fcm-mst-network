"""Run the confirmatory study of docs/plans/analysis_plan.md on the CFTC panel.

Usage (data stay outside the repository):

    python scripts/01_factors_and_networks.py --data "/path/FCM workbook.xls" --vix /path/VIXCLS.csv --out results/study

Writes window-level tables (aggregate statistics only, no FCM names) and
``study_summary.json``. Seeds are fixed per window, so reruns reproduce the
numbers exactly.
"""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fcm_network.config import Config
from fcm_network.data.io import load_main_data, load_vix, parse_month
from fcm_network.data.panel import build_panel, link_successions
from fcm_network.data.windows import non_overlapping, rolling_windows
from fcm_network.networks import factors as fa
from fcm_network.networks import study as st

CRISES = [("2008-09-01", "2009-03-01"), ("2011-10-01", "2012-07-01"), ("2020-03-01", "2020-04-01")]
BREAK = pd.Timestamp("2014-04-01")  # first non-overlapping window after mid-2014 starts here


def load_labels(path: str, links: pd.DataFrame) -> pd.DataFrame:
    md = pd.read_excel(path, sheet_name="MainData", usecols=["ID_For", "Year", "Month", "Bank/Nonbank", "FCM BD"])
    md["Date"] = pd.to_datetime(
        {"year": pd.to_numeric(md["Year"], errors="coerce"), "month": md["Month"].map(parse_month), "day": 1}, errors="coerce"
    )
    md = md.dropna(subset=["ID_For", "Date"]).copy()
    md["ID_For"] = md["ID_For"].astype(int)
    md = link_successions(md, links)
    md["bank"] = md["Bank/Nonbank"].astype(str).str.strip().str.lower().map({"bank": 1.0, "nonbank": 0.0})
    reg = md["FCM BD"].astype(str).str.strip().str.upper()
    md["fcmbd"] = np.where(reg.str.startswith("FCM BD"), 1.0, np.where(reg.isin(["FCM", "FCM SD"]), 0.0, np.nan))
    return md.groupby(["ID_For", "Date"], as_index=False)[["bank", "fcmbd"]].max()


def _job(args):
    wd, seed, reps, iid = args
    row = st.run_window(wd, seed, reps=reps, iid_check=iid)
    return row


def run_windows(panel, labels, windows, cfg, segment, reps, iid, seed0, jobs):
    wds = [st.window_data(panel, labels, w, cfg, segment) for w in windows]
    seeds = np.random.SeedSequence(seed0).generate_state(len(wds))
    args = [(wd, int(s), reps, iid) for wd, s in zip(wds, seeds, strict=True)]
    with ProcessPoolExecutor(jobs) as ex:
        rows = list(ex.map(_job, args))
    return pd.DataFrame(rows)


def exposure(windows) -> np.ndarray:
    months = set()
    for a, b in CRISES:
        months |= set(pd.date_range(a, b, freq="MS"))
    return np.array([len(months & set(pd.date_range(w.start, w.end, freq="MS"))) / w.n_months for w in windows])


def factor_interpretation(panel, vix_path, k_max=6, seed=0):
    g = panel.pivot(index="Date", columns="ID_For", values="growth Absolute Value O").sort_index()
    g = g.loc["2002-04-01":]
    g = g.loc[:, g.notna().sum() >= 120]
    x = g.to_numpy(float)
    k, lam, thr, pv = fa.parallel_analysis_classic(x, np.random.default_rng(seed), k_max=k_max, n_perm=199)
    z = fa.normal_scores(x)
    F, L, _, _ = fa.em_pca(z, max(k, 1))
    fac = pd.DataFrame(F, index=g.index, columns=[f"f{i + 1}" for i in range(F.shape[1])])
    out = {"n_firms": int(x.shape[1]), "T": int(x.shape[0]), "k_pa": int(k), "eigenvalues": lam[: k + 2].round(3).tolist()}
    out["eigen_thresholds"] = thr[: k + 2].round(3).tolist()
    rows = []
    v = load_vix(vix_path).set_index("Date")["VIX"] if vix_path else None
    month = pd.get_dummies(fac.index.month, prefix="m", drop_first=True).astype(float)
    month.index = fac.index
    for c in fac.columns:
        y = fac[c]
        r = {"factor": c, "share_of_firms_loading_positive": float((L[:, int(c[1:]) - 1] > 0).mean())}
        ms = sm.OLS(y, sm.add_constant(month)).fit()
        r["seasonality_r2"], r["seasonality_F_p"] = float(ms.rsquared), float(ms.f_pvalue)
        if v is not None:
            d = pd.concat([y, np.log(v).diff().rename("dlogVIX"), np.log(v).rename("logVIX")], axis=1).dropna()
            for reg in ("dlogVIX", "logVIX"):
                m = sm.OLS(d[c], sm.add_constant(d[[reg]])).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
                r[f"{reg}_coef"], r[f"{reg}_t_hac"], r[f"{reg}_p"], r[f"{reg}_r2"] = (
                    float(m.params[reg]),
                    float(m.tvalues[reg]),
                    float(m.pvalues[reg]),
                    float(m.rsquared),
                )
        rows.append(r)
    return out, pd.DataFrame(rows), L


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.environ.get("FCM_DATA"))
    ap.add_argument("--vix", default=os.environ.get("FCM_VIX"))
    ap.add_argument("--out", default="results/study")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--rolling-reps", type=int, default=99)
    ap.add_argument("--confirm-reps", type=int, default=199)
    ap.add_argument("--skip-rolling", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = Config()
    panel, rep = build_panel(load_main_data(a.data), cfg)
    labels = load_labels(a.data, rep.links)
    summary = {"n_fcms": rep.n_fcms, "links": rep.n_successions_linked, "mergers_masked": rep.n_mergers_masked}

    wins = rolling_windows(cfg.first_window_start, panel["Date"].max(), cfg.window_months, cfg.step_months)
    nov = non_overlapping(wins)

    # confirmatory: 7 non-overlapping windows, 199 surrogates, iid robustness
    conf = run_windows(panel, labels, nov, cfg, "O", a.confirm_reps, True, cfg.seed, a.jobs)
    conf.to_csv(out / "confirmatory_windows_O.csv", index=False)

    tests = {
        "H1_eig2_beyond_one_factor": st.fisher(conf["eig2_p"]),
        "H2_bank_block_stratified": st.fisher(conf["bank_bank_block_p"]),
        "H3_share_degree_vs_kpa_null": st.fisher(conf["kpa_share_degree_p_upper"]),
    }
    pre, post = conf[pd.to_datetime(conf["window_end"]) < BREAK], conf[pd.to_datetime(conf["window_end"]) >= BREAK]
    h4 = {s: st.exact_split_test(pre[s], post[s]) for s in ("bank_bank_block", "k_pa", "k1_tree_length_z", "share_degree")}
    tests["H4_break_bank_block"] = h4["bank_bank_block"]["p_two_sided"]

    if not a.skip_rolling:
        roll = run_windows(panel, labels, wins, cfg, "O", a.rolling_reps, False, cfg.seed + 1, a.jobs)
        roll.to_csv(out / "rolling_windows_O.csv", index=False)
        ex = exposure(wins)
        roll["crisis_exposure"] = ex
        h5 = {c: st.circular_shift_test(ex, roll[c].to_numpy(), 36, "less") for c in ("k1_tree_length_z", "kpa_tree_length_z")}
        tests["H5_crisis_excess_tree_length_k1"] = h5["k1_tree_length_z"]["p"]
        summary["H5"] = h5
        roll.to_csv(out / "rolling_windows_O.csv", index=False)

    order = sorted(tests, key=tests.get)
    holm = {}
    m = len(order)
    running = 0.0
    for i, key in enumerate(order):
        running = max(running, min(1.0, (m - i) * tests[key]))
        holm[key] = running
    summary["confirmatory_p"] = tests
    summary["holm_adjusted_p"] = holm
    summary["H4"] = h4

    # secondary summaries over the 7 windows
    sec = {}
    for col in [c for c in conf.columns if c.endswith(("_p_upper", "_p_lower")) or c.endswith(("join_count_p", "block_p"))]:
        sec[col] = {"fisher": st.fisher(conf[col]), "n_p_below_05": int((conf[col] < 0.05).sum())}
    pd.DataFrame(sec).T.to_csv(out / "secondary_pooled.csv")

    # replication and robustness on non-overlapping windows
    rob = {}
    rob["S"] = run_windows(panel, labels, nov, cfg, "S", a.confirm_reps, False, cfg.seed + 2, a.jobs)
    p2, _ = build_panel(load_main_data(a.data), replace(cfg, mask_mergers=False))
    rob["no_merger_mask"] = run_windows(p2, labels, nov, cfg, "O", a.confirm_reps, False, cfg.seed + 3, a.jobs)
    w48 = non_overlapping(rolling_windows(cfg.first_window_start, panel["Date"].max(), 48, 1))
    rob["window48"] = run_windows(panel, labels, w48, cfg, "O", a.confirm_reps, False, cfg.seed + 4, a.jobs)
    rrows = []
    for name, d in rob.items():
        d.to_csv(out / f"robustness_{name}.csv", index=False)
        rrows.append(
            {
                "variant": name,
                "n_windows": len(d),
                "median_k_pa": float(d["k_pa"].median()),
                "H1_fisher": st.fisher(d["eig2_p"]),
                "H2_fisher": st.fisher(d["bank_bank_block_p"]),
                "H3_fisher": st.fisher(d["kpa_share_degree_p_upper"]),
                "median_bank_block": float(d["bank_bank_block"].median()),
                "median_share_degree": float(d["share_degree"].median()),
            }
        )
    pd.DataFrame(rrows).to_csv(out / "robustness_summary.csv", index=False)

    fi, ftab, _ = factor_interpretation(panel, a.vix)
    summary["factors_full_sample"] = fi
    ftab.to_csv(out / "factor_interpretation.csv", index=False)

    with open(out / "study_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, default=str))

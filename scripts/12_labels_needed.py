"""How many labels make the bank block detectable (docs/plans/analysis_plan_semisup.md).

    python scripts/12_labels_needed.py --data WORKBOOK --out results/semisup

Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.config import Config
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel
from fcm_network.data.windows import Window, non_overlapping, rolling_windows
from fcm_network.groups import bankcluster as bc
from fcm_network.groups import communities as cm
from fcm_network.groups import extensions as ne
from fcm_network.groups import semisup as ss
from fcm_network.stats.multitest import holm

G: dict = {}
TESTS = {"SS1": 0.25, "SS2": 0.10}
N_SURR = 199
DRAWS = 100


def window_job(i: int) -> dict:
    bw = G["wins"][i]
    lab = bw.attrs["bank"]
    rng = np.random.default_rng(8100 + i)
    c = cm.resid_corr(bw.x)
    obs = {k: ss.reveal_auc(c, lab, r, rng, DRAWS) for k, r in TESTS.items()}
    null = {k: [] for k in TESTS}
    for xs in cm.surrogates(bw, np.random.default_rng(8200 + i), N_SURR):
        cs = cm.resid_corr(xs)
        for k, r in TESTS.items():
            null[k].append(ss.reveal_auc(cs, lab, r, rng, DRAWS))
    # exploratory curve and prediction
    a2, T = ss.excess(c, lab), ss.median_overlap(bw.x)
    nb, nn = int(np.nansum(lab == 1)), int(np.nansum(lab == 0))
    curve, pred = {}, {}
    for r in (0.05, 0.10, 0.25, 0.50):
        curve[str(r)] = ss.reveal_auc(c, lab, r, rng, DRAWS)
        pred[str(r)] = ss.predicted_auc(a2, T, max(1, round(r * nb)), max(1, round(r * nn)))
    curve["loo"] = ss.loo_auc(c, lab)
    pred["loo"] = ss.predicted_auc(a2, T, nb - 1, nn - 1)
    need = next((m for m in range(1, nb) if ss.predicted_auc(a2, T, m, max(1, round(m * nn / nb))) >= 0.75), None)
    return {
        "window": bw.label,
        "n": len(lab),
        "n_bank": nb,
        "obs": obs,
        "null": null,
        "a2_hat": a2,
        "T_overlap": T,
        "curve": curve,
        "predicted": pred,
        "banks_needed_for_auc_0.75": need,
    }


def calib_job(seed: int) -> bool:
    bw = G["calib"]
    rng = np.random.default_rng(seed)
    sim = ne.simulate_window(bw, rng, 0.3, 0.0)
    lab = sim.attrs["bank"]
    obs = ss.reveal_auc(cm.resid_corr(sim.x), lab, 0.25, rng, DRAWS)
    null = [ss.reveal_auc(cm.resid_corr(xs), lab, 0.25, rng, DRAWS) for xs in cm.surrogates(sim, rng, 99)]
    p = (1 + sum(v >= obs for v in null)) / 100
    return bool(p < 0.05)


def theory_job(args) -> dict:
    wi, ratio, seed = args
    bw = G["x1"][wi]
    rng = np.random.default_rng(seed)
    lab = bw.attrs["bank"]
    k = int(np.nansum(lab == 1))
    nn = int(np.nansum(lab == 0))
    gamma = bw.x.shape[1] / ne.t_eff(bw.x)
    theta = ratio * np.sqrt(gamma)
    b = np.sqrt(theta / (k + theta))
    sim = ne.simulate_window(bw, rng, 0.0, b)
    c = cm.resid_corr(sim.x)
    a2, T = b**2 / (1 + b**2), ss.median_overlap(bw.x)
    out = {"window": bw.label, "ratio": ratio, "seed": seed, "ari_spectral": ne.spectral_ari(sim.x, lab, gamma)}
    for r in (0.10, 0.25, 0.50):
        out[f"sim_{r}"] = ss.reveal_auc(c, lab, r, rng, 20)
        out[f"pred_{r}"] = ss.predicted_auc(a2, T, max(1, round(r * k)), max(1, round(r * nn)))
    out["sim_loo"] = ss.loo_auc(c, lab)
    out["pred_loo"] = ss.predicted_auc(a2, T, k - 1, nn - 1)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="results/semisup")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cfg = Config()
    panel, rep = build_panel(load_main_data(a.data), cfg)
    attrs = bc.load_attributes(a.data, rep.links)
    last = panel["Date"].max()
    nov = non_overlapping(rolling_windows(cfg.first_window_start, last, cfg.window_months, 1))
    wins = [bc.bank_window(panel, attrs, w, cfg) for w in nov]
    calib = bc.bank_window(panel, attrs, Window(pd.Timestamp("2011-04-01"), pd.Timestamp("2014-03-01")), cfg)
    G.update(wins=wins, calib=calib, x1=[bw for bw in wins if bw.label[:7] in ("2005-04", "2011-04", "2017-04")])
    s: dict = {"windows": [bw.label for bw in wins]}

    with ProcessPoolExecutor(a.jobs) as ex:
        # calibration first
        rej = list(ex.map(calib_job, range(8300, 8400)))
        s["calibration"] = {"fpr_at_0.05": float(np.mean(rej)), "draws": len(rej)}
        s["valid"] = bool(s["calibration"]["fpr_at_0.05"] <= 0.08)

        # prediction check
        grid = [
            (wi, ratio, 8500 + 100 * wi + 10 * j + d)
            for wi in range(len(G["x1"]))
            for j, ratio in enumerate((0.25, 0.5, 1.0))
            for d in range(50)
        ]
        th = pd.DataFrame(list(ex.map(theory_job, grid)))
        th.to_csv(out / "prediction_check.csv", index=False)
        g = th.groupby(["window", "ratio"]).mean(numeric_only=True)
        diffs = {}
        for r in ("0.1", "0.25", "0.5", "loo"):
            diffs[r] = (g[f"sim_{r}"] - g[f"pred_{r}"]).abs().max()
        s["prediction_check"] = {
            "max_abs_diff": float(max(diffs.values())),
            "max_abs_diff_by_fraction": {k: float(v) for k, v in diffs.items()},
            "adequate": bool(max(diffs.values()) <= 0.05),
            "mean_sim_by_ratio": {str(k): float(v) for k, v in th.groupby("ratio")["sim_0.25"].mean().items()},
            "mean_pred_by_ratio": {str(k): float(v) for k, v in th.groupby("ratio")["pred_0.25"].mean().items()},
            "mean_sim_loo_by_ratio": {str(k): float(v) for k, v in th.groupby("ratio")["sim_loo"].mean().items()},
            "mean_ari_spectral_by_ratio": {str(k): float(v) for k, v in th.groupby("ratio")["ari_spectral"].mean().items()},
        }

        # tests
        real = list(ex.map(window_job, range(len(wins))))

    for k in TESTS:
        obs = float(np.nanmean([r["obs"][k] for r in real]))
        nullm = np.nanmean(np.array([r["null"][k] for r in real], float), axis=0)
        s[k] = {"mean_auc": obs, "null_mean": float(np.nanmean(nullm)), "p": float((1 + (nullm >= obs).sum()) / (len(nullm) + 1))}
    adj = holm(np.array([s[k]["p"] for k in TESTS]))
    s["holm"] = {k: float(v) for k, v in zip(TESTS, adj, strict=True)}
    s["significant"] = {k: bool(s["holm"][k] < 0.05 and s["valid"]) for k in TESTS}
    s["per_window"] = [
        {k: v for k, v in r.items() if k != "null"} | {"null_mean": {k: float(np.nanmean(r["null"][k])) for k in TESTS}} for r in real
    ]

    with open(out / "semisup_summary.json", "w") as fh:
        json.dump(s, fh, indent=2, default=float)
    print(json.dumps({k: v for k, v in s.items() if k != "per_window"}, indent=2, default=float))
    for r in s["per_window"]:
        print(
            r["window"],
            r["n_bank"],
            round(r["a2_hat"], 3),
            r["T_overlap"],
            {k: round(v, 3) for k, v in r["curve"].items()},
            {k: round(v, 3) for k, v in r["predicted"].items()},
            r["banks_needed_for_auc_0.75"],
        )
    return s


if __name__ == "__main__":
    main()

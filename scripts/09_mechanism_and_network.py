"""Does the mechanism organise the network? (docs/plans/analysis_plan_mst_mechanism.md)

    python scripts/09_mechanism_and_network.py --data "/path/FCM workbook.xls" --inputs inputs --out results/mst_mechanism

Confirmatory: S1 (residual S3), S2 (residual MST bank assortativity), S3u
(unsupervised MST split vs bank label), S4 (MST closeness vs margin exposure).
Sensitivity: rolling 36-month windows and window lengths 24 / 48 months.
Only aggregate statistics are written.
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

from fcm_network.config import Config
from fcm_network.data.inputs import load_factors
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel
from fcm_network.data.windows import Window, non_overlapping, rolling_windows
from fcm_network.groups import bankcluster as bc
from fcm_network.mechanism import purging as mm
from fcm_network.mechanism.purging import HEDGE_FOCAL, shift_test, window_prep
from fcm_network.networks import study as st
from fcm_network.stats.multitest import calibrated_pooled_p, pooled_power

G: dict = {}  # read-only globals for worker processes (filled before forking)


# ---------------------------------------------------------------------------
# inputs
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# S1, S2, S4 (factor windows, circular shift of the factors)
# ---------------------------------------------------------------------------


def simulate_factor_windows(seed: int, loading: float) -> list[dict]:
    """Simulated windows with the real masks and labels; bank factor unrelated to the mechanism
    factors (loading = 0) or equal to dIM5 for banks and dHedge for non-banks (loading > 0)."""
    rng = np.random.default_rng(seed)
    out = []
    for bw, rw in zip(G["fwin"], G["frows"], strict=True):
        T, n = bw.x.shape
        lab = np.nan_to_num(bw.attrs["bank"])
        s = np.nan_to_num((bw.size - np.nanmean(bw.size)) / np.nanstd(bw.size))
        x = rng.standard_normal((T, 1)) * (0.5 + 0.15 * s) + rng.standard_t(5, size=(T, n)) / np.sqrt(5 / 3)
        if loading == 0:
            b = np.zeros(T)
            e = rng.standard_normal(T)
            for t in range(T):
                b[t] = (0.3 * b[t - 1] if t else 0.0) + e[t]
            x += 0.3 * np.outer(b / b.std(), lab)
        else:
            f = G["F"][rw]
            z = (f - f.mean(axis=0)) / f.std(axis=0)
            x += loading * (np.outer(z[:, 0], lab) + np.outer(z[:, 1], 1 - lab))
        sim = replace(bw, x=np.where(np.isfinite(bw.x), x, np.nan))
        out.append(window_prep(sim))
    return out


def calib_factor_job(args) -> dict:
    seed, loading = args
    t = shift_test(simulate_factor_windows(seed, loading), G["frows"], G["F"])
    return {"seed": seed, "loading": loading, **{f"{k}_p": t[k]["p"] for k in ("S1", "S2", "S4")}}


# ---------------------------------------------------------------------------
# S3u (7 windows, structural null) and sensitivity analyses
# ---------------------------------------------------------------------------


def s3u_window(i: int) -> dict:
    bw = G["nov_bw"][i]
    t = mm.structural_split_test(bw, np.random.default_rng(600 + i), 199)
    split = mm.fiedler_split(bw.x.shape[1], *mm.tree(bc.window_corr(bw.x)))
    return {
        "window": bw.label,
        "ari_bank": t["ari"],
        "null_mean": t["null_mean"],
        "p": t["p"],
        "explor_ari_bd": mm.ari(split, bw.attrs["bd"]),
        "explor_ari_foreign": mm.ari(split, bw.attrs["foreign"]),
    }


def simulate_confounded(bw, seed: int, delta: float, delta_bank: float = 0.0):
    rng = np.random.default_rng(seed)
    T, n = bw.x.shape
    a = bw.attrs
    s = np.nan_to_num((bw.size - np.nanmean(bw.size)) / np.nanstd(bw.size))
    x = rng.standard_normal((T, 1)) * (0.5 + 0.15 * s) + rng.standard_t(5, size=(T, n)) / np.sqrt(5 / 3)
    for key, dl in (("bd", delta), ("foreign", delta), ("bank", delta_bank)):
        x[:, np.nan_to_num(a[key]) == 1] += dl * rng.standard_normal((T, 1))
    return replace(bw, x=np.where(np.isfinite(bw.x), x, np.nan)), rng


def calib_s3u_job(args) -> dict:
    seed, delta, delta_bank = args
    sim, rng = simulate_confounded(G["calib_bw"], seed, delta, delta_bank)
    return {"seed": seed, "delta": delta, "delta_bank": delta_bank, "p": mm.structural_split_test(sim, rng, 199)["p"]}


def rolling_job(i: int) -> dict:
    w = G["roll"][i]
    bw = bc.bank_window(G["panel"], G["attrs"], w, G["cfg"])
    t = bc.structural_null_test(bw, np.random.default_rng(7000 + i), 199)
    return {"window_start": w.start, "window_end": w.end, "n": len(bw.ids), "excess": t["excess"], "p": t["p"]}


def length_job(args) -> dict:
    wl, i = args
    w = G["len_wins"][wl][i]
    bw = bc.bank_window(G["panel"], G["attrs"], w, G["cfg"], min_obs=G["len_min_obs"][wl])
    t = bc.structural_null_test(bw, np.random.default_rng(8000 + 100 * wl + i), 199)
    return {"length": wl, "window_start": w.start, "window_end": w.end, "n": len(bw.ids), "excess": t["excess"], "p": t["p"]}


def length_calib_job(args) -> dict:
    wl, seed = args
    sim, rng = simulate_confounded(G["len_calib"][wl], seed, 0.4)
    return {"length": wl, "seed": seed, "p": bc.structural_null_test(sim, rng, 199)["p"]}


# ---------------------------------------------------------------------------


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.environ.get("FCM_DATA"))
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", default="results/mst_mechanism")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--n-null", type=int, default=200, help="simulations for S1/S2/S4 calibration under the null")
    ap.add_argument("--n-power", type=int, default=100, help="simulations per loading for S1/S2/S4 power")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    inputs = Path(a.inputs)

    cfg = Config()
    raw = load_main_data(a.data)
    panel, rep = build_panel(raw, cfg)
    attrs = bc.load_attributes(a.data, rep.links)
    last = panel["Date"].max()
    roll = rolling_windows(cfg.first_window_start, last, cfg.window_months, 1)
    nov = non_overlapping(roll)
    fac = load_factors(inputs)
    F = fac.to_numpy(float)
    # factor windows: non-overlapping windows whose months and first lag lie inside the factor span
    fwin, frows = [], []
    for w in nov:
        if w.start - pd.DateOffset(months=1) >= fac.index[0] and w.end <= fac.index[-1]:
            fwin.append(bc.bank_window(panel, attrs, w, cfg))
            frows.append(fac.index.get_indexer(pd.date_range(w.start, w.end, freq="MS")))
    G.update(
        cfg=cfg,
        panel=panel,
        attrs=attrs,
        roll=roll,
        F=F,
        fwin=fwin,
        frows=frows,
        nov_bw=[bc.bank_window(panel, attrs, w, cfg) for w in nov],
        calib_bw=bc.bank_window(panel, attrs, Window(pd.Timestamp("2011-04-01"), pd.Timestamp("2014-03-01")), cfg),
    )
    lengths = {24: 16, 48: 32}
    G["len_min_obs"] = lengths
    G["len_wins"] = {wl: non_overlapping(rolling_windows(cfg.first_window_start, last, wl, 1)) for wl in lengths}
    G["len_calib"] = {
        wl: bc.bank_window(
            panel, attrs, Window(pd.Timestamp("2014-03-01") - pd.DateOffset(months=wl - 1), pd.Timestamp("2014-03-01")), cfg, min_obs=mo
        )
        for wl, mo in lengths.items()
    }
    summary: dict = {
        "factor_span": [str(fac.index[0].date()), str(fac.index[-1].date())],
        "factor_windows": [bw.label for bw in fwin],
        "fcms_per_factor_window": [len(bw.ids) for bw in fwin],
    }

    # S1, S2, S4 on the real data
    preps = [window_prep(bw) for bw in fwin]
    real = shift_test(preps, frows, F)
    hedge = shift_test(preps, frows, F, HEDGE_FOCAL)
    pd.DataFrame(real["per_window"], index=[bw.label for bw in fwin]).to_csv(out / "s1_s2_s4_windows.csv")
    summary["S1"], summary["S2"], summary["S4"] = real["S1"], real["S2"], real["S4"]
    summary["n_shifts"] = real["n_shifts"]
    pd.DataFrame(real["null"]).to_csv(out / "s1_s2_s4_shift_null.csv", index=False)
    summary["explor_S4_hedge"] = hedge["S4"]
    # not in the plan (added after the results, labelled as such): March-April 2020 and one window at a time
    unpl = {}
    drop = pd.to_datetime(["2020-03-01", "2020-04-01"])
    variants = {"drop_2020_03_04": ([replace(b, x=np.where(np.isin(b.dates, drop)[:, None], np.nan, b.x)) for b in fwin], frows)}
    for i, b in enumerate(fwin):
        variants[f"without_{b.label}"] = ([w for j, w in enumerate(fwin) if j != i], [r for j, r in enumerate(frows) if j != i])
    for name, (bws, rws) in variants.items():
        t = shift_test([window_prep(b) for b in bws], rws, F)
        unpl[name] = {k: {"stat": t[k]["stat"], "p": t[k]["p"]} for k in ("S1", "S2")}
    summary["unplanned_robustness_S1_S2"] = unpl

    with ProcessPoolExecutor(a.jobs) as ex:
        # S3u
        s3u = pd.DataFrame(list(ex.map(s3u_window, range(len(nov)))))
        s3u.to_csv(out / "s3u_windows.csv", index=False)
        jobs = [(3000 + i, d, 0.0) for d in (0.25, 0.4) for i in range(100)]
        jobs += [(4000 + 60 * j + i, 0.25, db) for j, db in enumerate((0.15, 0.25, 0.35)) for i in range(60)]
        cal3 = pd.DataFrame(list(ex.map(calib_s3u_job, jobs)))
        cal3.to_csv(out / "s3u_calibration.csv", index=False)
        rng = np.random.default_rng(21)
        null40 = cal3.loc[(cal3["delta"] == 0.4) & (cal3["delta_bank"] == 0), "p"]
        null25 = cal3.loc[(cal3["delta"] == 0.25) & (cal3["delta_bank"] == 0), "p"]
        summary["S3u"] = {
            "median_ari": float(s3u["ari_bank"].median()),
            "windows_ari_positive": int((s3u["ari_bank"] > 0).sum()),
            "windows_above_null_mean": int((s3u["ari_bank"] > s3u["null_mean"]).sum()),
            "windows_below_05": int((s3u["p"] < 0.05).sum()),
            "pooled_p": st.fisher(s3u["p"]),
            "calibrated_p_delta025": calibrated_pooled_p(s3u["p"], null25, rng),
            "calibrated_p_delta040": calibrated_pooled_p(s3u["p"], null40, rng),
            "p": calibrated_pooled_p(s3u["p"], null40, rng),
            "single_window_false_positive": {"0.25": float((null25 < 0.05).mean()), "0.4": float((null40 < 0.05).mean())},
            "power": {
                str(db): {
                    "single_window": float((cal3.loc[cal3["delta_bank"] == db, "p"] < 0.05).mean()),
                    "pooled_7_windows": pooled_power(cal3.loc[cal3["delta_bank"] == db, "p"], null40, len(nov), rng),
                }
                for db in (0.15, 0.25, 0.35)
            },
            "explor_median_ari_bd": float(s3u["explor_ari_bd"].median()),
            "explor_median_ari_foreign": float(s3u["explor_ari_foreign"].median()),
        }
        # S1, S2, S4 calibration and power
        cjobs = [(10_000 + i, 0.0) for i in range(a.n_null)]
        cjobs += [(20_000 + 1000 * k + i, ld) for k, ld in enumerate((0.25, 0.4)) for i in range(a.n_power)]
        cal = pd.DataFrame(list(ex.map(calib_factor_job, cjobs)))
        cal.to_csv(out / "s1_s2_s4_calibration.csv", index=False)
        summary["calibration_S1_S2_S4"] = {
            str(ld): {k: float((cal.loc[cal["loading"] == ld, f"{k}_p"] < 0.05).mean()) for k in ("S1", "S2", "S4")}
            for ld in (0.0, 0.25, 0.4)
        }
        # sensitivity: rolling windows and window length
        rl = pd.DataFrame(list(ex.map(rolling_job, range(len(roll)))))
        rl.to_csv(out / "sens_rolling_structural.csv", index=False)
        summary["sens_rolling"] = {
            "n_windows": len(rl),
            "share_excess_positive": float((rl["excess"] > 0).mean()),
            "share_p_below_05": float((rl["p"] < 0.05).mean()),
            "median_excess": float(rl["excess"].median()),
        }
        ljobs = [(wl, i) for wl in lengths for i in range(len(G["len_wins"][wl]))]
        ln = pd.DataFrame(list(ex.map(length_job, ljobs)))
        ln.to_csv(out / "sens_window_length.csv", index=False)
        lc = pd.DataFrame(list(ex.map(length_calib_job, [(wl, 9000 + i) for wl in lengths for i in range(100)])))
        lc.to_csv(out / "sens_window_length_calibration.csv", index=False)
        summary["sens_window_length"] = {
            str(wl): {
                "n_windows": int((ln["length"] == wl).sum()),
                "share_excess_positive": float((ln.loc[ln["length"] == wl, "excess"] > 0).mean()),
                "pooled_p": st.fisher(ln.loc[ln["length"] == wl, "p"]),
                "calibrated_pooled_p": calibrated_pooled_p(ln.loc[ln["length"] == wl, "p"], lc.loc[lc["length"] == wl, "p"], rng),
                "single_window_false_positive_delta040": float((lc.loc[lc["length"] == wl, "p"] < 0.05).mean()),
            }
            for wl in lengths
        }

    valid = {k: summary["calibration_S1_S2_S4"]["0.0"][k] <= 0.075 for k in ("S1", "S2", "S4")}
    valid["S3u"] = True  # its p-value is calibrated on the confounded null (0.4) by construction
    summary["valid"] = valid
    summary["confirmatory_p"] = {k: summary[k]["p"] for k in ("S1", "S2", "S3u", "S4")}
    with open(out / "mst_mechanism_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, default=str))

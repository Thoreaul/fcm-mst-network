"""Community methods for the weak bank / non-bank structure (docs/plans/analysis_plan_communities.md).

    python scripts/11_communities.py --data "/path/FCM workbook.xls" --results results \\
        --out results/communities

Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from fcm_network.config import Config
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel
from fcm_network.data.windows import Window, non_overlapping, rolling_windows
from fcm_network.groups import bankcluster as bc
from fcm_network.groups import communities as cm
from fcm_network.groups import extensions as ne
from fcm_network.mechanism import purging as mm
from fcm_network.networks import factors as fa
from fcm_network.networks import power as pw
from fcm_network.networks import study as st
from fcm_network.stats.multitest import calibrated_pooled_p, pooled_power

G: dict = {}


def _p_upper(obs, null):
    nv = np.asarray(null, float)
    nv = nv[np.isfinite(nv)]
    return (1 + int((nv >= obs).sum())) / (len(nv) + 1)


# ---------------------------------------------------------------------------
# E1, E3, E4, E5 on real windows (with exploratory extras)
# ---------------------------------------------------------------------------


def real_job(i: int) -> dict:
    bw = G["nov_bw"][i]
    rng = np.random.default_rng(1500 + i)
    t = cm.window_tests(bw, rng, 199)
    parts = cm.partitions(bw)
    lab = parts["bank"]
    four = np.where(np.isfinite(lab) & np.isfinite(parts["bd"]), 2 * lab + parts["bd"], np.nan)
    e1x = cm.e1_stat(bw.x, {**parts, "bank_x_bd": four})
    best = cm.stratified_perm_gain(bw.x, parts, np.random.default_rng(1600 + i), 999)
    c = cm.resid_corr(bw.x)
    score = cm.loo_scores(c, lab)
    nb = lab == 0
    top = nb & (score >= np.nanquantile(score[nb], 0.75))
    comp = {}
    for k, g in (("bd", parts["bd"]), ("foreign", parts["foreign"]), ("top_size", (parts["size"] == 2).astype(float))):
        comp[k] = {"top_quartile_nonbanks": float(np.nanmean(g[top])), "all_nonbanks": float(np.nanmean(g[nb]))}
    R = cm.residual_matrix(bw.x, parts)
    vals, vecs = np.linalg.eigh(R)
    v = vecs[:, -1]
    _, L1, _, _ = fa.em_pca(fa.normal_scores(bw.x), 1)
    v = v * np.sign(stats.spearmanr(v, bw.size, nan_policy="omit")[0] or 1)
    e4f = {
        "rho_size": float(stats.spearmanr(v, bw.size, nan_policy="omit")[0]),
        "rho_abs_loading": float(stats.spearmanr(v, np.abs(L1[:, 0]), nan_policy="omit")[0]),
        "mass_top_size_tercile": float((v[parts["size"] == 2] ** 2).sum()),
    }
    sf = cm.stable_forest(bw.x, lab, np.random.default_rng(1700 + i), 100)
    return {
        "window": bw.label,
        "obs": {"E1": t["obs"]["E1"], "E3": t["obs"]["E3"], "E4": t["obs"]["E4"], "E5a": t["obs"]["E5a"]},
        "p": t["p"],
        "explor": {
            "E1_gain_bank_x_bd": e1x["bank_x_bd"],
            "E1_bestest_p": best,
            "E3_composition": comp,
            "E3_scores": dict(zip(bw.ids.tolist(), score.tolist(), strict=True)),
            "E4_follow_up": e4f,
            "E5b_single_linkage_ari": cm.linkage_ari(bc.window_corr(bw.x), lab, "single"),
            "E5c_stable_forest": sf,
        },
    }


def calib_job(args) -> dict:
    seed, delta, bank_load, size_grad, kind = args
    rng = np.random.default_rng(seed)
    sim = cm.simulate(G["calib_bw"], rng, delta, bank_load, size_grad)
    t = cm.window_tests(sim, rng, 199)
    return {
        "seed": seed,
        "kind": kind,
        "delta": delta,
        "bank_load": bank_load,
        "size_grad": size_grad,
        **{f"{k}_p": v for k, v in t["p"].items()},
    }


# ---------------------------------------------------------------------------
# E2 pooling
# ---------------------------------------------------------------------------


def _labels(layer_bw, ids):
    rows = []
    for bw in layer_bw:
        rows.append(pd.Series(bw.attrs["bank"], index=bw.ids))
    m = pd.concat(rows, axis=1).reindex(ids)
    return m.mode(axis=1)[0].to_numpy(float)


def e2_stat(layer_x, layer_bw, ids, lab):
    layers = [(bw.ids, cm.resid_corr(x)) for x, bw in zip(layer_x, layer_bw, strict=True)]
    keep, split = cm.pooled_split(layers, ids, 4)
    return mm.ari(split, lab[keep])


def e2_null_job(args) -> list[float]:
    seed, reps, which = args
    rng = np.random.default_rng(seed)
    fits = G[f"e2_fits_{which}"]
    layer_bw = G["layer_bw"]
    out = []
    for _ in range(reps):
        xs = [fa.factor_surrogate(f, r, rng, "block", 6, 4) for f, r in fits]
        out.append(e2_stat(xs, layer_bw, G["e2_ids"], G["e2_lab"]))
    return out


def e2_calib_job(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    layer_bw = G["layer_bw"]
    xs = [cm.simulate(bw, rng, 0.4).x for bw in layer_bw]
    obs = e2_stat(xs, layer_bw, G["e2_ids"], G["e2_lab"])
    fits = [cm.group_fit(x, [bw.attrs["bd"], bw.attrs["foreign"]]) for x, bw in zip(xs, layer_bw, strict=True)]
    null = []
    for _ in range(99):
        ss = [fa.factor_surrogate(f, r, rng, "block", 6, 4) for f, r in fits]
        null.append(e2_stat(ss, layer_bw, G["e2_ids"], G["e2_lab"]))
    return {"seed": seed, "p": _p_upper(obs, null)}


def e2b_job(args) -> dict:
    ratio, seed = args
    rng = np.random.default_rng(seed)
    bws = G["nov_bw"]
    xs = []
    for bw in bws:
        lab = bw.attrs["bank"]
        k = int(np.nansum(lab == 1))
        gamma = bw.x.shape[1] / ne.t_eff(bw.x)
        theta = ratio * np.sqrt(gamma)
        xs.append(ne.simulate_window(bw, rng, 0.0, np.sqrt(theta / (k + theta))).x)
    out = {"ratio": ratio, "seed": seed}
    for name, sel, ml in (("1", [5], 1), ("3", [3, 4, 5], 2), ("7", list(range(7)), 4)):
        ids = np.unique(np.concatenate([bws[s].ids for s in sel]))
        lab = _labels([bws[s] for s in sel], ids)
        layers = [(bws[s].ids, cm.resid_corr(xs[s])) for s in sel]
        keep, split = cm.pooled_split(layers, ids, ml)
        out[f"ari_{name}_layers"] = mm.ari(split, lab[keep])
    return out


def e2c(layer_bw, ids, lab) -> dict:
    try:
        import igraph as ig
        import leidenalg as la
    except ImportError:
        return {"skipped": "leidenalg not installed"}
    pos = {k: i for i, k in enumerate(ids)}
    graphs = []
    for bw in layer_bw:
        c = cm.resid_corr(bw.x)
        n = len(bw.ids)
        iu, ju = np.triu_indices(n, 1)
        ok = np.isfinite(c[iu, ju])
        g = ig.Graph(n=n, edges=list(zip(iu[ok].tolist(), ju[ok].tolist(), strict=True)))
        g.es["weight"] = ((c[iu, ju][ok] + 1) / 2).tolist()
        g.vs["id"] = [int(pos[k]) for k in bw.ids]
        graphs.append(g)
    out = {}
    for omega in (0.1, 1.0):
        res = np.mean([np.mean(g.es["weight"]) for g in graphs])
        memb, _ = la.find_partition_temporal(
            graphs, la.CPMVertexPartition, interslice_weight=omega, resolution_parameter=float(res), weights="weight", seed=7
        )
        aris = [mm.ari(np.array(m, float), bw.attrs["bank"]) for m, bw in zip(memb, layer_bw, strict=True)]
        out[f"omega_{omega}"] = {"mean_ari": float(np.nanmean(aris)), "n_communities": int(max(max(m) for m in memb) + 1)}
    return out


# ---------------------------------------------------------------------------
# C1, C2
# ---------------------------------------------------------------------------


def c_real_job(i: int) -> dict:
    bw = G["nov_bw"][i]
    k = G["k_use"].get(bw.label, 1)
    rng = np.random.default_rng(1800 + i)
    share = np.exp(bw.size)
    obs = cm.global_centrality(bw.x, share)
    fit, res, tgt = fa.kfactor_null_fit(fa.normal_scores(bw.x), k, "match")
    null = [cm.global_centrality(fa.factor_surrogate(fit, res, rng, "block", 6, k, tgt), share) for _ in range(99)]
    return {
        "window": bw.label,
        "k": k,
        **{f"obs_{s}": obs[s] for s in ("C1", "C2")},
        **{f"{s}_p": _p_upper(obs[s], [d[s] for d in null]) for s in ("C1", "C2")},
    }


def c_calib_job(args) -> dict:
    seed, effect, delta = args
    rng = np.random.default_rng(seed)
    x = pw.simulate(G["dgp"], rng, effect, delta)
    k_pa, *_ = fa.parallel_analysis_classic(x, rng, n_perm=49)
    k = max(k_pa, 1)
    share = G["dgp"].share
    obs = cm.global_centrality(x, share)
    fit, res, tgt = fa.kfactor_null_fit(fa.normal_scores(x), k, "match")
    null = [cm.global_centrality(fa.factor_surrogate(fit, res, rng, "block", 6, k, tgt), share) for _ in range(99)]
    return {"seed": seed, "effect": effect, "delta": delta, **{f"{s}_p": _p_upper(obs[s], [d[s] for d in null]) for s in ("C1", "C2")}}


# ---------------------------------------------------------------------------


def pooled_validity(alt_null_p, null_p, rng, k=7, draws=2000) -> float:
    """Rejection rate at 5% of the calibrated pooled test on pools drawn from ``alt_null_p``."""
    alt = np.asarray(alt_null_p, float)
    return float(np.mean([calibrated_pooled_p(alt[rng.integers(0, len(alt), k)], null_p, rng, 4000) < 0.05 for _ in range(draws)]))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.environ.get("FCM_DATA"))
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", default="results/communities")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = Path(a.results)

    cfg = Config()
    raw = load_main_data(a.data)
    panel, rep = build_panel(raw, cfg)
    attrs = bc.load_attributes(a.data, rep.links)
    last = panel["Date"].max()
    nov = non_overlapping(rolling_windows(cfg.first_window_start, last, cfg.window_months, 1))
    nov_bw = [bc.bank_window(panel, attrs, w, cfg) for w in nov]
    s_bw = []
    for w in nov:
        bw = bc.bank_window(panel, attrs, w, cfg, segment="S")
        if np.nansum(bw.attrs["bank"] == 1) >= 6 and np.nansum(bw.attrs["bank"] == 0) >= 6:
            s_bw.append(bw)
    calib_bw = bc.bank_window(panel, attrs, Window(pd.Timestamp("2011-04-01"), pd.Timestamp("2014-03-01")), cfg)
    layer_bw = nov_bw + s_bw
    e2_ids = np.unique(np.concatenate([bw.ids for bw in layer_bw]))
    e2_lab = _labels(layer_bw, e2_ids)
    conf = pd.read_csv(res / "study" / "confirmatory_windows_O.csv")
    k_use = dict(zip(conf["window"], conf["k_use"].astype(int), strict=True))
    wd = st.WindowData(
        calib_bw.label, calib_bw.end, calib_bw.x, calib_bw.ids, np.exp(calib_bw.size), calib_bw.attrs["bank"], calib_bw.attrs["bd"]
    )
    G.update(
        nov_bw=nov_bw,
        calib_bw=calib_bw,
        layer_bw=layer_bw,
        e2_ids=e2_ids,
        e2_lab=e2_lab,
        e2_fits_real=[cm.group_fit(bw.x, [bw.attrs["bd"], bw.attrs["foreign"]]) for bw in layer_bw],
        k_use=k_use,
        dgp=pw.calibrate(wd, 2),
    )
    summary: dict = {"windows": [bw.label for bw in nov_bw], "layers": len(layer_bw), "e2_fcms_union": int(len(e2_ids))}
    rng = np.random.default_rng(41)

    with ProcessPoolExecutor(a.jobs) as ex:
        real = list(ex.map(real_job, range(len(nov_bw))))
        cj = [(90_000 + i, d, 0.0, 0.0, "null") for d in (0.25, 0.4) for i in range(100)]
        cj += [(91_000 + 100 * j + i, 0.25, bl, 0.0, "power_bank") for j, bl in enumerate((0.25, 0.35)) for i in range(60)]
        cj += [(92_000 + i, 0.25, 0.25, 0.0, "e4_null") for i in range(100)]
        cj += [(93_000 + i, 0.25, 0.25, 0.3, "e4_power") for i in range(60)]
        cal = pd.DataFrame(list(ex.map(calib_job, cj)))
        cal.to_csv(out / "e_calibration.csv", index=False)
        e2_obs = e2_stat([bw.x for bw in layer_bw], layer_bw, e2_ids, e2_lab)
        e2_null = [v for chunk in ex.map(e2_null_job, [(94_000 + s, 25, "real") for s in range(8)]) for v in chunk][:199]
        e2_cal = pd.DataFrame(list(ex.map(e2_calib_job, range(95_000, 95_050))))
        e2_cal.to_csv(out / "e2_calibration.csv", index=False)
        e2b = pd.DataFrame(
            list(ex.map(e2b_job, [(r, 96_000 + 100 * k + s) for k, r in enumerate((0.25, 0.5, 0.75, 1.0, 1.5)) for s in range(30)]))
        )
        e2b.to_csv(out / "e2b_pooled_recovery.csv", index=False)
        creal = pd.DataFrame(list(ex.map(c_real_job, range(len(nov_bw)))))
        creal.to_csv(out / "c_windows.csv", index=False)
        ccj = [(97_000 + i, "none", 0.0) for i in range(100)]
        ccj += [(97_500 + 100 * j + i, "hubs", d) for j, d in enumerate((0.4, 0.6)) for i in range(50)]
        ccj += [(98_000 + 100 * j + i, "leader", d) for j, d in enumerate((0.3, 0.4)) for i in range(50)]
        ccal = pd.DataFrame(list(ex.map(c_calib_job, ccj)))
        ccal.to_csv(out / "c_calibration.csv", index=False)

    # ---- per-window table (aggregate only; FCM scores are used and discarded)
    per = pd.DataFrame(
        [
            {
                "window": r["window"],
                **{f"E1_gain_{k}": v for k, v in r["obs"]["E1"].items()},
                "E3_auc": r["obs"]["E3"],
                "E4_lambda1": r["obs"]["E4"],
                "E5a_mean_ari": r["obs"]["E5a"],
                **{f"{k}_p": v for k, v in r["p"].items()},
                "E1_gain_bank_x_bd": r["explor"]["E1_gain_bank_x_bd"],
                "E1_bestest_p": r["explor"]["E1_bestest_p"],
                "E5b_single_ari": r["explor"]["E5b_single_linkage_ari"],
                **{f"E5c_{k}": v for k, v in r["explor"]["E5c_stable_forest"].items()},
                **{f"E4f_{k}": v for k, v in r["explor"]["E4_follow_up"].items()},
            }
            for r in real
        ]
    )
    per.to_csv(out / "e_windows.csv", index=False)
    persist = []
    for r0, r1 in zip(real[:-1], real[1:], strict=True):
        common = sorted(set(r0["explor"]["E3_scores"]) & set(r1["explor"]["E3_scores"]))
        a0 = np.array([r0["explor"]["E3_scores"][k] for k in common], float)
        a1 = np.array([r1["explor"]["E3_scores"][k] for k in common], float)
        ok = np.isfinite(a0) & np.isfinite(a1)
        persist.append(float(stats.spearmanr(a0[ok], a1[ok])[0]) if ok.sum() > 5 else np.nan)

    nul25 = cal[(cal["kind"] == "null") & (cal["delta"] == 0.25)]
    nul40 = cal[(cal["kind"] == "null") & (cal["delta"] == 0.4)]
    pwr = cal[cal["kind"] == "power_bank"]
    e4n, e4p = cal[cal["kind"] == "e4_null"], cal[cal["kind"] == "e4_power"]
    for key in ("E1", "E3", "E5a"):
        ps = per[f"{key}_p"]
        summary[key] = {
            "per_window_p": ps.round(4).tolist(),
            "pooled_p": st.fisher(ps),
            "p": calibrated_pooled_p(ps, nul40[f"{key}_p"], rng),
            "single_window_false_positive": {
                "0.25": float((nul25[f"{key}_p"] < 0.05).mean()),
                "0.4": float((nul40[f"{key}_p"] < 0.05).mean()),
            },
            "pooled_false_positive_0.25_vs_0.4": pooled_validity(nul25[f"{key}_p"], nul40[f"{key}_p"], rng),
            "power_single_window": {str(b): float((pwr.loc[pwr["bank_load"] == b, f"{key}_p"] < 0.05).mean()) for b in (0.25, 0.35)},
            "power_pooled_7": {
                str(b): pooled_power(pwr.loc[pwr["bank_load"] == b, f"{key}_p"], nul40[f"{key}_p"], 7, rng) for b in (0.25, 0.35)
            },
        }
    summary["E1"]["median_gain"] = {k: float(per[f"E1_gain_{k}"].median()) for k in ("bank", "bd", "foreign", "size", "D")}
    summary["E1"]["windows_bank_largest"] = int((per["E1_gain_D"] > 0).sum())
    summary["E1"]["explor_median_gain_bank_x_bd"] = float(per["E1_gain_bank_x_bd"].median())
    summary["E1"]["explor_bestest_pooled_p"] = st.fisher(per["E1_bestest_p"])
    summary["E3"]["median_auc"] = float(per["E3_auc"].median())
    summary["E3"]["explor_persistence_rho"] = [round(v, 3) for v in persist]
    summary["E3"]["explor_composition"] = [r["explor"]["E3_composition"] for r in real]
    summary["E5a"]["median_mean_ari"] = float(per["E5a_mean_ari"].median())
    summary["E5a"]["explor_single_linkage_median_ari"] = float(per["E5b_single_ari"].median())
    summary["E5a"]["explor_stable_forest"] = {
        "median_stable_edges": float(per["E5c_n_stable_edges"].median()),
        "median_ari_components": float(per["E5c_ari_components"].median()),
        "median_share_same_type": float(per["E5c_share_same_type"].median()),
    }
    ps = per["E4_p"]
    summary["E4"] = {
        "per_window_p": ps.round(4).tolist(),
        "pooled_p": st.fisher(ps),
        "p": calibrated_pooled_p(ps, e4n["E4_p"], rng),
        "single_window_false_positive": float((e4n["E4_p"] < 0.05).mean()),
        "power_single_window_size_gradient_0.3": float((e4p["E4_p"] < 0.05).mean()),
        "power_pooled_7": pooled_power(e4p["E4_p"], e4n["E4_p"], 7, rng),
        "explor_follow_up_median": per[["E4f_rho_size", "E4f_rho_abs_loading", "E4f_mass_top_size_tercile"]].median().round(3).to_dict(),
    }
    summary["E2a"] = {
        "ari": e2_obs,
        "null_mean": float(np.mean(e2_null)),
        "p": _p_upper(e2_obs, e2_null),
        "n_null": len(e2_null),
        "false_positive": float((e2_cal["p"] < 0.05).mean()),
    }
    summary["E2b"] = e2b.groupby("ratio")[["ari_1_layers", "ari_3_layers", "ari_7_layers"]].mean().round(3).to_dict(orient="index")
    summary["E2c"] = e2c(layer_bw, e2_ids, e2_lab)
    cn = ccal[ccal["effect"] == "none"]
    for key, eff, deltas in (("C1", "hubs", (0.4, 0.6)), ("C2", "leader", (0.3, 0.4))):
        ps = creal[f"{key}_p"]
        summary[key] = {
            "per_window_p": ps.round(4).tolist(),
            "median_obs": float(creal[f"obs_{key}"].median()),
            "pooled_p": st.fisher(ps),
            "p": calibrated_pooled_p(ps, cn[f"{key}_p"], rng),
            "single_window_false_positive": float((cn[f"{key}_p"] < 0.05).mean()),
            "power_single_window": {
                str(d): float((ccal.loc[(ccal["effect"] == eff) & (ccal["delta"] == d), f"{key}_p"] < 0.05).mean()) for d in deltas
            },
            "power_pooled_7": {
                str(d): pooled_power(ccal.loc[(ccal["effect"] == eff) & (ccal["delta"] == d), f"{key}_p"], cn[f"{key}_p"], 7, rng)
                for d in deltas
            },
        }

    summary["valid"] = {
        "E1": summary["E1"]["pooled_false_positive_0.25_vs_0.4"] <= 0.075,
        "E3": summary["E3"]["pooled_false_positive_0.25_vs_0.4"] <= 0.075,
        "E5a": summary["E5a"]["pooled_false_positive_0.25_vs_0.4"] <= 0.075,
        "E4": summary["E4"]["single_window_false_positive"] <= 0.075,
        "E2a": summary["E2a"]["false_positive"] <= 0.075,
        "C1": True,  # calibrated pooled p against the same null simulations
        "C2": True,
    }
    summary["confirmatory_p"] = {k: summary[k]["p"] for k in ("E1", "E2a", "E3", "E4", "E5a", "C1", "C2")}
    with open(out / "communities_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, default=str)[-3000:])

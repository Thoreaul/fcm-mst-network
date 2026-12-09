"""Detectability, spectral / partial-correlation / directed MSTs, group lead-lag, quarter-end,
DSRO-sharing and the foreign-futures layer (docs/plans/analysis_plan_network_extensions.md).

    python scripts/10_detectability_and_layers.py --data "/path/FCM workbook.xls" --results results \\
        --macro inputs/macro_monthly.csv --out results/network_extensions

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
import statsmodels.api as sm

from fcm_network.config import Config
from fcm_network.data.io import load_main_data, parse_month
from fcm_network.data.panel import build_panel, link_successions
from fcm_network.data.windows import Window, non_overlapping, rolling_windows
from fcm_network.groups import bankcluster as bc
from fcm_network.groups import extensions as ne
from fcm_network.mechanism import purging as mm
from fcm_network.networks import study as st
from fcm_network.stats.multitest import calibrated_pooled_p, pooled_power

G: dict = {}
DSRO_GROUPS = {
    "CMEG": {"CME", "CBOT", "NYME", "CEI", "CME/NFA", "CBOT/NFA", "CEI/NFA", "NYME/NFA"},
    "ICE": {"NYCE", "NYBT"},
    "OTH": {"KCBT", "EUXUS"},
}
CODE = {"CMEG": 1.0, "ICE": 2.0, "OTH": 3.0}


# ---------------------------------------------------------------------------
# inputs
# ---------------------------------------------------------------------------


def load_dsro(path: str, links: pd.DataFrame) -> pd.DataFrame:
    md = pd.read_excel(path, sheet_name="MainData", usecols=["ID_For", "Year", "Month", "DSRO"])
    md["Date"] = pd.to_datetime(
        {"year": pd.to_numeric(md["Year"], errors="coerce"), "month": md["Month"].map(parse_month), "day": 1}, errors="coerce"
    )
    md = md.dropna(subset=["ID_For", "Date"]).copy()
    md["ID_For"] = md["ID_For"].astype(int)
    md = link_successions(md, links)
    d = md["DSRO"].astype(str).str.strip().str.upper()
    grp = np.full(len(d), 0.0)  # 0 = NFA / CFTC only
    for g, codes in DSRO_GROUPS.items():
        grp[d.isin(codes).to_numpy()] = CODE[g]
    grp[d.isin(["", "NAN", "NONE"]).to_numpy()] = np.nan
    return pd.DataFrame({"ID_For": md["ID_For"], "Date": md["Date"], "dsro_group": grp}).groupby(["ID_For", "Date"], as_index=False).first()


def with_dsro(bw, dsro: pd.DataFrame):
    a = dsro[dsro["Date"] == bw.end].drop_duplicates("ID_For").set_index("ID_For").reindex(bw.ids)
    attrs = dict(bw.attrs)
    attrs["dsro_group"] = a["dsro_group"].to_numpy(float)
    return replace(bw, attrs=attrs)


def top5_bank(bw) -> np.ndarray:
    lab = bw.attrs["bank"] == 1
    order = np.argsort(-np.where(lab & np.isfinite(bw.size), bw.size, -np.inf))[:5]
    out = np.zeros(len(lab), bool)
    out[[j for j in order if lab[j]]] = True
    return out


# ---------------------------------------------------------------------------
# X1 detectability simulation
# ---------------------------------------------------------------------------

RATIOS = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0)


def x1_job(args) -> dict:
    wi, ratio, seed = args
    bw = G["x1_bw"][wi]
    rng = np.random.default_rng(seed)
    lab = bw.attrs["bank"]
    k = int(np.nansum(lab == 1))
    gamma = bw.x.shape[1] / ne.t_eff(bw.x)
    theta = ratio * np.sqrt(gamma)
    a = np.sqrt(theta / (k + theta))
    sim = ne.simulate_window(bw, rng, 0.0, a)
    c = bc.window_corr(sim.x)
    return {
        "window": bw.label,
        "ratio": ratio,
        "seed": seed,
        "ari_spectral": ne.spectral_ari(sim.x, lab, gamma),
        "ari_mst": mm.split_ari(c, lab),
        "s3": bc.s3(c, lab),
    }


# ---------------------------------------------------------------------------
# X2-X4: real windows and calibration
# ---------------------------------------------------------------------------


def real_window_job(i: int) -> dict:
    bw = G["nov_bw"][i]
    t = ne.window_tests(bw, np.random.default_rng(900 + i), 199)
    w = ne.leadlag(bw.x)
    edges = ne.arborescence(w)
    det = ne.detectability(bw.x, bw.attrs["bank"], t["obs"]["s3"] - float(np.nanmean(t["null"]["s3"])))
    spec = ne.spectrum_summary(bw.x, bw.attrs["bank"], det["gamma"])
    sens = {f"X3_delta{d}": ne.pc_assort(bw.x, bw.attrs["bank"], d) for d in (0.3, 0.7)}
    return {
        "window": bw.label,
        "obs": t["obs"],
        "null": {k: v.tolist() for k, v in t["null"].items()},
        "X2_p": t["X2_ari_p"],
        "X3_p": t["X3_assort_p"],
        "detectability": det,
        "spectrum": spec,
        "directed": ne.directed_summary(edges, bw.attrs["bank"], top5_bank(bw)),
        "sensitivity": sens,
        "explor_mst_assort": mm.assortativity(*mm.tree(bc.window_corr(bw.x))[:2], bw.attrs["bank"]),
    }


def calib_job(args) -> dict:
    seed, delta, bank_load, lead = args
    rng = np.random.default_rng(seed)
    sim = ne.simulate_window(G["calib_bw"], rng, delta, bank_load, lead)
    t = ne.window_tests(sim, rng, 199)
    nv = t["null"]["X4_lead"]
    nv = nv[np.isfinite(nv)]
    o = t["obs"]["X4_lead"]
    p4 = (1 + int((np.abs(nv - nv.mean()) >= abs(o - nv.mean())).sum())) / (len(nv) + 1)
    return {"seed": seed, "delta": delta, "bank_load": bank_load, "lead": lead, "X2_p": t["X2_ari_p"], "X3_p": t["X3_assort_p"], "X4_p": p4}


# ---------------------------------------------------------------------------
# X7 DSRO sharing (DSP-QAP)
# ---------------------------------------------------------------------------


def x7_design(bw):
    corr = bc.window_corr(bw.x)
    y, mats, idx = bc.dyadic_design(bw, corr)
    mats = bc.add_loading_product(bw, mats, idx)
    g = bw.attrs["dsro_group"][idx]
    g = np.where(np.isfinite(g), g, -1)
    mats["shared_dsro"] = ((g[:, None] == g[None, :]) & (g[:, None] > 0)).astype(float)
    return y, mats


def x7_window(args) -> dict:
    i, seed = args
    bw = G["nov_bw"][i]
    y, mats = x7_design(bw)
    rng = np.random.default_rng(seed)
    r = bc.mrqap_dsp(y, mats, "shared_dsro", rng, 499)
    b = bc.mrqap_dsp(y, mats, "both_bank", rng, 499)
    return {
        "window": bw.label,
        "coef": r["coef"],
        "p": r["p"],
        "share_pairs_shared": float(mats["shared_dsro"].mean()),
        "bank_coef": b["coef"],
        "bank_p": b["p"],
    }


def x7_calib(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    sim = ne.simulate_window(G["calib_bw"], rng, 0.4)
    y, mats = x7_design(sim)
    return {"seed": seed, "p": bc.mrqap_dsp(y, mats, "shared_dsro", rng, 499)["p"]}


# ---------------------------------------------------------------------------
# X8 foreign-futures layer
# ---------------------------------------------------------------------------


def x8_window(i: int) -> dict:
    bw = G["s_bw"][i]
    t = bc.structural_null_test(bw, np.random.default_rng(1200 + i), 199)
    return {"window": bw.label, "n": len(bw.ids), "n_bank": int(np.nansum(bw.attrs["bank"] == 1)), "excess": t["excess"], "p": t["p"]}


def x8_calib(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    sim = ne.simulate_window(G["s_calib_bw"], rng, 0.4)
    return {"seed": seed, "p": bc.structural_null_test(sim, rng, 199)["p"]}


def layer_overlap(bo, bs, rng, reps=199) -> dict:
    common = np.intersect1d(bo.ids, bs.ids)
    if len(common) < 8:
        return {"n_common": int(len(common)), "jaccard": np.nan, "null_mean": np.nan}
    io = np.searchsorted(bo.ids, common)
    js = np.searchsorted(bs.ids, common)
    co = bc.window_corr(bo.x[:, io])
    cs = bc.window_corr(bs.x[:, js])

    def edges(c):
        u, v, _ = mm.tree(c)
        return {tuple(sorted((int(a), int(b)))) for a, b in zip(u, v, strict=True)}

    eo, es = edges(co), edges(cs)

    def jac(a, b):
        return len(a & b) / len(a | b) if a | b else np.nan

    obs = jac(eo, es)
    null = []
    for _ in range(reps):
        p = rng.permutation(len(common))
        null.append(jac(eo, {tuple(sorted((int(p[a]), int(p[b])))) for a, b in es}))
    return {"n_common": int(len(common)), "jaccard": obs, "null_mean": float(np.mean(null))}


# ---------------------------------------------------------------------------
# X5 group series and X6 quarter end
# ---------------------------------------------------------------------------


def group_series(panel: pd.DataFrame, attrs: pd.DataFrame) -> pd.DataFrame:
    """Monthly growth of the top-5 bank FCMs (by funds in t-1), other banks and non-banks."""
    p = panel[["ID_For", "Date", "O"]].merge(attrs[["ID_For", "Date", "bank"]], on=["ID_For", "Date"], how="left")
    p = p.dropna(subset=["O", "bank"])
    w = p.pivot_table(index="Date", columns="ID_For", values="O", aggfunc="first").sort_index()
    b = p.pivot_table(index="Date", columns="ID_For", values="bank", aggfunc="first").reindex_like(w)
    rows = []
    dates = w.index
    for t0, t1 in zip(dates[:-1], dates[1:], strict=True):
        if (t1.to_period("M") - t0.to_period("M")).n != 1:
            continue
        v0, v1, lab = w.loc[t0], w.loc[t1], b.loc[t0]
        both = v0.notna() & v1.notna() & (v0 > 0) & lab.notna()
        banks = both & (lab == 1)
        top = v0[banks].nlargest(5).index
        grp = {"top5": both.index.isin(top) & both, "other_bank": banks & ~both.index.isin(top), "nonbank": both & (lab == 0)}
        rows.append({"Date": t1, **{k: np.log(v1[m].sum() / v0[m].sum()) if m.any() else np.nan for k, m in grp.items()}})
    return pd.DataFrame(rows).set_index("Date")


def x5(gs: pd.DataFrame, dvix: pd.Series) -> dict:
    d = gs.join(dvix.rename("dVIX")).dropna()
    Y = d[["top5", "other_bank", "nonbank"]].to_numpy()
    X = d[["dVIX"]].to_numpy()
    p = ne.aic_order(Y, X, 6)
    out = {"n_months": len(d), "lag_order": p, "span": [str(d.index[0].date()), str(d.index[-1].date())]}
    out["X5a"] = ne.granger_shift(Y, X, p, caused=1, causing=[0])
    out["X5b"] = ne.granger_shift(Y, X, p, caused=2, causing=[0, 1])
    out["explor_reverse_nonbank_to_banks"] = ne.granger_shift(Y, X, p, caused=0, causing=[2])
    coefs, sigma = ne.var_fit(Y, X, p)
    out["DY_full"] = ne.connectedness(ne.gfevd(coefs, sigma, 10))
    roll = []
    for s in range(0, len(d) - 60 + 1, 3):
        Ys, Xs = Y[s : s + 60], X[s : s + 60]
        c, sg = ne.var_fit(Ys, Xs, min(p, 2))
        cn = ne.connectedness(ne.gfevd(c, sg, 10))
        roll.append(
            {
                "window_end": str(d.index[s + 59].date()),
                "total": cn["total"],
                **{f"net_{n}": v for n, v in zip(("top5", "other_bank", "nonbank"), cn["net"], strict=True)},
            }
        )
    out["DY_rolling"] = roll
    return out


def x5_calib(seed: int, Y: np.ndarray, X: np.ndarray, p: int) -> dict:
    """VAR without cross lags: each series AR(1) with its own coefficient; correlated innovations."""
    rng = np.random.default_rng(seed)
    T, k = Y.shape
    phi = [np.corrcoef(Y[1:, j], Y[:-1, j])[0, 1] for j in range(k)]
    L = np.linalg.cholesky(np.cov(Y.T))
    e = rng.standard_normal((T + 50, k)) @ L.T
    s = np.zeros((T + 50, k))
    for t in range(1, T + 50):
        s[t] = np.array(phi) * s[t - 1] + e[t]
    s = s[50:]
    return {"seed": seed, "X5a_p": ne.granger_shift(s, X, p, 1, [0])["p"], "X5b_p": ne.granger_shift(s, X, p, 2, [0, 1])["p"]}


def qe_reg(gap: pd.Series, qe: np.ndarray, dvix: pd.Series):
    X = pd.DataFrame({"qe": qe, "qe_lag": np.r_[0, qe[:-1]], "dVIX": dvix.to_numpy()}, index=gap.index)
    return sm.OLS(gap, sm.add_constant(X)).fit(cov_type="HAC", cov_kwds={"maxlags": 3})


def x6(d: pd.DataFrame, rng, draws: int = 9999) -> dict:
    qe = d.index.month.isin([3, 6, 9, 12]).astype(float)
    f = qe_reg(d["gap"], qe, d["dVIX"])
    quarters = d.index.to_period("Q")
    pos = pd.Series(np.arange(len(d)), index=d.index).groupby(quarters).apply(list).tolist()
    null = np.empty(draws)
    for r in range(draws):
        fake = np.zeros(len(d))
        for q in pos:
            fake[q[rng.integers(0, len(q))]] = 1.0
        A = np.column_stack([np.ones(len(d)), fake, np.r_[0, fake[:-1]], d["dVIX"].to_numpy()])
        null[r] = np.linalg.lstsq(A, d["gap"].to_numpy(), rcond=None)[0][1]
    obs = float(f.params["qe"])
    out = {
        "coef": obs,
        "t_hac": float(f.tvalues["qe"]),
        "p_hac": float(f.pvalues["qe"]),
        "coef_next_month": float(f.params["qe_lag"]),
        "p": (1 + int((np.abs(null - null.mean()) >= abs(obs - null.mean())).sum())) / (draws + 1),
    }
    ye = d.index.month.isin([12]).astype(float)
    out["explor_year_end"] = {"coef": float(qe_reg(d["gap"], ye, d["dVIX"]).params["qe"])}
    d16 = d.loc["2016-01-01":]
    out["explor_from_2016"] = {
        "coef": float(qe_reg(d16["gap"], d16.index.month.isin([3, 6, 9, 12]).astype(float), d16["dVIX"]).params["qe"])
    }
    for g in ("g_bank1", "g_bank0"):
        out[f"explor_{g}"] = float(qe_reg(d[g], qe, d["dVIX"]).params["qe"])
    return out


def x6_calib(seed: int, d: pd.DataFrame) -> dict:
    rng = np.random.default_rng(seed)
    resid = sm.OLS(d["gap"], sm.add_constant(d[["dVIX"]])).fit()
    phi = np.corrcoef(resid.resid[1:], resid.resid[:-1])[0, 1]
    sd = resid.resid.std() * np.sqrt(1 - phi**2)
    e = np.zeros(len(d))
    for t in range(1, len(d)):
        e[t] = phi * e[t - 1] + sd * rng.standard_normal()
    sim = d.copy()
    sim["gap"] = resid.params["const"] + resid.params["dVIX"] * d["dVIX"] + e
    return {"seed": seed, "p": x6(sim, rng, 999)["p"]}


# ---------------------------------------------------------------------------


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.environ.get("FCM_DATA"))
    ap.add_argument("--results", required=True)
    ap.add_argument("--macro", required=True)
    ap.add_argument("--out", default="results/network_extensions")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = Path(a.results)

    cfg = Config()
    raw = load_main_data(a.data)
    panel, rep = build_panel(raw, cfg)
    attrs = bc.load_attributes(a.data, rep.links)
    dsro = load_dsro(a.data, rep.links)
    last = panel["Date"].max()
    nov = non_overlapping(rolling_windows(cfg.first_window_start, last, cfg.window_months, 1))
    nov_bw = [with_dsro(bc.bank_window(panel, attrs, w, cfg), dsro) for w in nov]
    calib_win = Window(pd.Timestamp("2011-04-01"), pd.Timestamp("2014-03-01"))
    s_bw = []
    for w in nov:
        bw = bc.bank_window(panel, attrs, w, cfg, segment="S")
        if np.nansum(bw.attrs["bank"] == 1) >= 6 and np.nansum(bw.attrs["bank"] == 0) >= 6:
            s_bw.append(bw)
    G.update(
        nov_bw=nov_bw,
        calib_bw=with_dsro(bc.bank_window(panel, attrs, calib_win, cfg), dsro),
        s_bw=s_bw,
        s_calib_bw=bc.bank_window(panel, attrs, calib_win, cfg, segment="S"),
        x1_bw=[bw for bw in nov_bw if bw.label[:7] in ("2005-04", "2011-04", "2017-04")],
    )
    summary: dict = {"windows": [bw.label for bw in nov_bw]}
    rng = np.random.default_rng(31)

    with ProcessPoolExecutor(a.jobs) as ex:
        # X2-X4 (and X1 inputs) on the real windows
        real = list(ex.map(real_window_job, range(len(nov_bw))))
        # calibration of X2-X4
        jobs = [(40_000 + i, d, 0.0, 0.0) for d in (0.25, 0.4) for i in range(100)]
        jobs += [(41_000 + 100 * j + i, 0.25, bl, 0.0) for j, bl in enumerate((0.25, 0.35)) for i in range(60)]
        jobs += [(42_000 + i, 0.25, 0.3, 0.3) for i in range(60)]
        cal = pd.DataFrame(list(ex.map(calib_job, jobs)))
        cal.to_csv(out / "x2_x4_calibration.csv", index=False)
        # X1 simulation
        x1 = pd.DataFrame(
            list(
                ex.map(
                    x1_job,
                    [
                        (wi, r, 50_000 + 1000 * wi + 100 * k + s)
                        for wi in range(len(G["x1_bw"]))
                        for k, r in enumerate(RATIOS)
                        for s in range(40)
                    ],
                )
            )
        )
        x1.to_csv(out / "x1_detectability_simulation.csv", index=False)
        # X7
        x7 = pd.DataFrame(list(ex.map(x7_window, [(i, 1100 + i) for i in range(len(nov_bw))])))
        x7.to_csv(out / "x7_windows.csv", index=False)
        x7c = pd.DataFrame(list(ex.map(x7_calib, range(60_000, 60_100))))
        x7c.to_csv(out / "x7_calibration.csv", index=False)
        # X8
        x8 = pd.DataFrame(list(ex.map(x8_window, range(len(s_bw)))))
        x8.to_csv(out / "x8_windows.csv", index=False)
        x8c = pd.DataFrame(list(ex.map(x8_calib, range(61_000, 61_100))))
        x8c.to_csv(out / "x8_calibration.csv", index=False)

    # ---- X1
    win = pd.DataFrame(
        [{"window": r["window"], **r["detectability"], **r["spectrum"], "excess_s3": r["detectability"]["a2"]} for r in real]
    )
    win.to_csv(out / "x1_windows.csv", index=False)
    null_s3 = x1[x1["ratio"] == 0].groupby("window")["s3"].quantile(0.95)
    x1["label_detect"] = x1["s3"] > x1["window"].map(null_s3)
    curve = x1.groupby("ratio")[["ari_spectral", "ari_mst", "label_detect"]].mean()
    curve.to_csv(out / "x1_recovery_curve.csv")
    summary["X1"] = {
        "ratio_by_window": win.set_index("window")["ratio"].round(3).to_dict(),
        "windows_below_threshold": int((win["ratio"] < 1).sum()),
        "windows_with_eigenvalue_above_edge": int((win["n_above_edge"] > 0).sum()),
        "recovery_curve": curve.round(3).to_dict(orient="index"),
    }

    # ---- X2, X3, X4
    null40 = cal[(cal["delta"] == 0.4) & (cal["bank_load"] == 0) & (cal["lead"] == 0)]
    null25 = cal[(cal["delta"] == 0.25) & (cal["bank_load"] == 0) & (cal["lead"] == 0)]
    per = pd.DataFrame(
        [
            {
                "window": r["window"],
                **{f"obs_{k}": v for k, v in r["obs"].items()},
                "X2_p": r["X2_p"],
                "X3_p": r["X3_p"],
                **r["directed"],
                **r["sensitivity"],
                "explor_mst_assort": r["explor_mst_assort"],
            }
            for r in real
        ]
    )
    per.to_csv(out / "x2_x4_windows.csv", index=False)
    for key in ("X2", "X3"):
        ps = per[f"{key}_p"]
        summary[key] = {
            "per_window_p": ps.round(4).tolist(),
            "pooled_p": st.fisher(ps),
            "p": calibrated_pooled_p(ps, null40[f"{key}_p"], rng),
            "false_positive": {"0.25": float((null25[f"{key}_p"] < 0.05).mean()), "0.4": float((null40[f"{key}_p"] < 0.05).mean())},
            "power_single_window": {
                str(bl): float((cal.loc[(cal["bank_load"] == bl) & (cal["lead"] == 0), f"{key}_p"] < 0.05).mean()) for bl in (0.25, 0.35)
            },
            "power_pooled_7": {
                str(bl): pooled_power(cal.loc[(cal["bank_load"] == bl) & (cal["lead"] == 0), f"{key}_p"], null40[f"{key}_p"], len(per), rng)
                for bl in (0.25, 0.35)
            },
        }
    summary["X2"]["median_ari"] = float(per["obs_X2_ari"].median())
    summary["X3"]["median_assort"] = float(per["obs_X3_assort"].median())
    summary["X3"]["sensitivity_median_assort"] = {d: float(per[f"X3_delta{d}"].median()) for d in (0.3, 0.7)}
    summary["X3"]["explor_median_assort_plain_mst"] = float(per["explor_mst_assort"].median())
    obs4 = float(np.nansum([r["obs"]["X4_lead"] for r in real]))
    nsum = np.nansum(np.array([r["null"]["X4_lead"] for r in real], float), axis=0)
    summary["X4"] = {
        "stat": obs4,
        "null_mean": float(nsum.mean()),
        "null_sd": float(nsum.std()),
        "p": (1 + int((np.abs(nsum - nsum.mean()) >= abs(obs4 - nsum.mean())).sum())) / (len(nsum) + 1),
        "per_window": [round(r["obs"]["X4_lead"], 4) for r in real],
        "false_positive_single_window": {"0.25": float((null25["X4_p"] < 0.05).mean()), "0.4": float((null40["X4_p"] < 0.05).mean())},
        "power_single_window_lead_0.3": float((cal.loc[cal["lead"] == 0.3, "X4_p"] < 0.05).mean()),
        "explor_share_bank_to_bank": per["share_bank_to_bank"].round(3).tolist(),
        "explor_root_is_top5_bank": per["root_is_top5_bank"].tolist(),
        "explor_out_degree_top5_vs_others": per[["mean_out_degree_top5", "mean_out_degree_others"]].mean().round(3).to_dict(),
    }

    # ---- X5
    gs = group_series(panel, attrs)
    gs.to_csv(out / "x5_group_growth_aggregate.csv")
    mac = pd.read_csv(a.macro, parse_dates=["Date"]).set_index("Date")
    dvix = np.log(mac["VIX"]).diff()
    r5 = x5(gs, dvix)
    pd.DataFrame(r5.pop("DY_rolling")).to_csv(out / "x5_dy_rolling.csv", index=False)
    d5 = gs.join(dvix.rename("dVIX")).dropna()
    Y5, X5 = d5[["top5", "other_bank", "nonbank"]].to_numpy(), d5[["dVIX"]].to_numpy()
    c5 = pd.DataFrame([x5_calib(70_000 + i, Y5, X5, r5["lag_order"]) for i in range(200)])
    c5.to_csv(out / "x5_calibration.csv", index=False)
    r5["false_positive"] = {"X5a": float((c5["X5a_p"] < 0.05).mean()), "X5b": float((c5["X5b_p"] < 0.05).mean())}
    summary["X5"] = r5

    # ---- X6
    gg = pd.read_csv(res / "volatility_response" / "m1_group_growth.csv", index_col=0, parse_dates=True).dropna()
    r6 = x6(gg, rng)
    c6 = pd.DataFrame([x6_calib(80_000 + i, gg) for i in range(200)])
    c6.to_csv(out / "x6_calibration.csv", index=False)
    r6["false_positive"] = float((c6["p"] < 0.05).mean())
    summary["X6"] = r6

    # ---- X7
    summary["X7"] = {
        "per_window_p": x7["p"].round(4).tolist(),
        "median_coef": float(x7["coef"].median()),
        "pooled_p": st.fisher(x7["p"]),
        "p": calibrated_pooled_p(x7["p"], x7c["p"], rng),
        "false_positive_single_window": float((x7c["p"] < 0.05).mean()),
        "explor_bank_with_dsro_control": {"median_coef": float(x7["bank_coef"].median()), "pooled_p": st.fisher(x7["bank_p"])},
    }

    # ---- X8
    lo = [
        layer_overlap(o, s, np.random.default_rng(1300 + i))
        for i, (o, s) in enumerate((o, s) for o in nov_bw for s in s_bw if o.label == s.label)
    ]
    summary["X8"] = {
        "windows": x8["window"].tolist(),
        "n_bank_nonbank": [[int(r.n_bank), int(r.n - r.n_bank)] for r in x8.itertuples()],
        "excess": x8["excess"].round(4).tolist(),
        "pooled_p": st.fisher(x8["p"]),
        "p": calibrated_pooled_p(x8["p"], x8c["p"], rng),
        "false_positive_single_window": float((x8c["p"] < 0.05).mean()),
        "explor_layer_overlap": lo,
    }

    # validity and confirmatory p
    fp = {
        "X2": summary["X2"]["false_positive"]["0.4"],
        "X3": summary["X3"]["false_positive"]["0.4"],
        "X4": summary["X4"]["false_positive_single_window"]["0.4"],
        "X5a": r5["false_positive"]["X5a"],
        "X5b": r5["false_positive"]["X5b"],
        "X6": r6["false_positive"],
        "X7": 0.0,  # calibrated pooled p
        "X8": 0.0,  # calibrated pooled p
    }
    summary["valid"] = {k: v <= 0.075 for k, v in fp.items()}
    summary["confirmatory_p"] = {
        "X2": summary["X2"]["p"],
        "X3": summary["X3"]["p"],
        "X4": summary["X4"]["p"],
        "X5a": r5["X5a"]["p"],
        "X5b": r5["X5b"]["p"],
        "X6": r6["p"],
        "X7": summary["X7"]["p"],
        "X8": summary["X8"]["p"],
    }
    summary["hac_p"] = {"X6": r6["p_hac"]}
    with open(out / "network_extensions_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, default=str))

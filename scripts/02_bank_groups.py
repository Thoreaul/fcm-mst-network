"""Bank-cluster robustness and mechanism tests (docs/plans/analysis_plan_bank_clustering.md, with amendment B-1).

    python scripts/02_bank_groups.py --data "/path/FCM workbook.xls" --macro macro_monthly.csv --out results/bank_clustering

``macro_monthly.csv`` has columns Date, VIX, FEDFUNDS, WPU01 (FRED monthly
averages). Outputs are aggregate tables and ``bank_followup_summary.json``.
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from fcm_network.config import Config
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel
from fcm_network.data.windows import Window, non_overlapping, rolling_windows
from fcm_network.groups import bankcluster as bc
from fcm_network.networks import factors as fa
from fcm_network.networks import study as st
from fcm_network.stats.multitest import calibrated_pooled_p, pooled_power

G = {}  # read-only globals for worker processes (filled before forking)
BREAK = pd.Timestamp("2014-04-01")


def full_strata(bw):
    return bc.strata_codes(bw.size, bw.attrs["bd"], bw.attrs["foreign"])


def b1_window(bw, seed, n_perm=999, method="spearman", market=False):
    rng = np.random.default_rng(seed)
    corr = bc.window_corr(bw.x, method, market)
    lab = bw.attrs["bank"]
    out = {"window": bw.label, "n": len(bw.ids), "n_bank": int(np.nansum(lab))}
    out.update({f"block_{k}": v for k, v in bc.block_means(corr, lab).items()})
    t_full = bc.stratified_test(corr, lab, full_strata(bw), rng, n_perm)
    t_size = bc.stratified_test(corr, lab, bc.strata_codes(bw.size), rng, n_perm)
    out.update({f"full_{k}": v for k, v in t_full.items()})
    out.update({f"size_{k}": v for k, v in t_size.items()})
    return out, corr


# ---------------------------------------------------------------------------
# B0 calibration
# ---------------------------------------------------------------------------


def b0_rep(seed, delta_bd=0.25, delta_f=0.25, n_perm=499):
    bw = G["calib"]
    rng = np.random.default_rng(seed)
    T, n = bw.x.shape
    a = bw.attrs
    s = np.nan_to_num((bw.size - np.nanmean(bw.size)) / np.nanstd(bw.size))
    load = 0.5 + 0.15 * s  # larger FCMs load more on the market factor
    x = rng.standard_normal((T, 1)) * load + rng.standard_t(5, size=(T, n)) / np.sqrt(5 / 3)
    x[:, np.nan_to_num(a["bd"]) == 1] += delta_bd * rng.standard_normal((T, 1))
    x[:, np.nan_to_num(a["foreign"]) == 1] += delta_f * rng.standard_normal((T, 1))
    x = np.where(np.isfinite(bw.x), x, np.nan)
    sim = replace(bw, x=x)
    corr = bc.window_corr(sim.x)
    lab = a["bank"]
    out = {"seed": seed}
    out["size_only_p"] = bc.stratified_test(corr, lab, bc.strata_codes(sim.size), rng, n_perm)["p"]
    out["full_p"] = bc.stratified_test(corr, lab, full_strata(sim), rng, n_perm)["p"]
    y, mats, _ = bc.dyadic_design(sim, corr)
    out["mrqap_p"] = bc.mrqap_dsp(y, mats, "both_bank", rng, n_perm)["p"]
    return out


def simulate_confounded(seed, delta_bd, delta_f, delta_bank=0.0):
    """A null window: market factor with size-dependent loadings, bd and foreign blocks, no bank effect."""
    bw = G["calib"]
    rng = np.random.default_rng(seed)
    T, n = bw.x.shape
    a = bw.attrs
    s = np.nan_to_num((bw.size - np.nanmean(bw.size)) / np.nanstd(bw.size))
    load = 0.5 + 0.15 * s
    x = rng.standard_normal((T, 1)) * load + rng.standard_t(5, size=(T, n)) / np.sqrt(5 / 3)
    x[:, np.nan_to_num(a["bd"]) == 1] += delta_bd * rng.standard_normal((T, 1))
    x[:, np.nan_to_num(a["foreign"]) == 1] += delta_f * rng.standard_normal((T, 1))
    x[:, np.nan_to_num(a["bank"]) == 1] += delta_bank * rng.standard_normal((T, 1))
    return replace(bw, x=np.where(np.isfinite(bw.x), x, np.nan)), rng


def b0_rep_structural(seed, delta=0.25, reps=199, delta_bank=0.0):
    sim, rng = simulate_confounded(seed, delta, delta, delta_bank)
    corr = bc.window_corr(sim.x)
    out = {"seed": seed, "delta": delta, "delta_bank": delta_bank}
    out["full_p"] = bc.stratified_test(corr, sim.attrs["bank"], full_strata(sim), rng, 499)["p"]
    out["structural_p"] = bc.structural_null_test(sim, rng, reps, corr)["p"]
    y, mats, idx = bc.dyadic_design(sim, corr)
    out["mrqap_loading_p"] = bc.mrqap_dsp(y, bc.add_loading_product(sim, mats, idx), "both_bank", rng, 499)["p"]
    return out


# ---------------------------------------------------------------------------
# B2 influence
# ---------------------------------------------------------------------------


def pooled_without(excl, seed=7, n_perm=999):
    ps = []
    for i, (bw, corr) in enumerate(G["conf"]):
        keep = ~np.isin(bw.ids, list(excl))
        sub = replace(bw, x=bw.x[:, keep], ids=bw.ids[keep], size=bw.size[keep], attrs={k: v[keep] for k, v in bw.attrs.items()})
        c = corr[np.ix_(keep, keep)]
        ps.append(bc.stratified_test(c, sub.attrs["bank"], full_strata(sub), np.random.default_rng(seed + i), n_perm)["p"])
    return st.fisher(ps)


def loo_job(fid):
    return {"excluded": int(fid), "pooled_p": pooled_without({fid})}


# ---------------------------------------------------------------------------
# B3 specification curve
# ---------------------------------------------------------------------------


def spec_job(spec):
    wl, method, mask, min_obs, seg, market = spec
    panel = G["panel_mask"] if mask else G["panel_nomask"]
    cfg = G["cfg"]
    wins = non_overlapping(rolling_windows(cfg.first_window_start, panel["Date"].max(), wl, 1))
    ps_full, ps_size, ex_full = [], [], []
    for i, w in enumerate(wins):
        bw = bc.bank_window(panel, G["attrs"], w, cfg, seg, min(min_obs, wl - 6))
        if len(bw.ids) < 15:
            continue
        rng = np.random.default_rng(1000 + i)
        corr = bc.window_corr(bw.x, method, market)
        lab = bw.attrs["bank"]
        tf = bc.stratified_test(corr, lab, full_strata(bw), rng, 499)
        ts = bc.stratified_test(corr, lab, bc.strata_codes(bw.size), rng, 499)
        ps_full.append(tf["p"])
        ps_size.append(ts["p"])
        ex_full.append(tf["s3_excess"])
    return {
        "window": wl,
        "method": method,
        "mask_mergers": mask,
        "min_obs": min_obs,
        "segment": seg,
        "market_removed": market,
        "n_windows": len(ps_full),
        "full_pooled_p": st.fisher(ps_full),
        "size_pooled_p": st.fisher(ps_size),
        "median_excess_full": float(np.nanmedian(ex_full)) if ex_full else np.nan,
    }


# ---------------------------------------------------------------------------
# B4 rolling
# ---------------------------------------------------------------------------


def rolling_job(i):
    w = G["wins"][i]
    bw = bc.bank_window(G["panel_mask"], G["attrs"], w, G["cfg"])
    corr = bc.window_corr(bw.x)
    t = bc.stratified_test(corr, bw.attrs["bank"], full_strata(bw), np.random.default_rng(5000 + i), 499)
    return {"window": bw.label, "window_end": w.end, "full_p": t["p"], "full_excess": t["s3_excess"], "s3": t["s3"]}


# ---------------------------------------------------------------------------
# Amendment B-1: tests that model the confounders (structural null, MRQAP with
# the loading product), their calibration and power, and calibrated pooling
# ---------------------------------------------------------------------------


def b1_structural_window(i):
    bw, corr = G["conf"][i]
    rng = np.random.default_rng(300 + i)
    t = bc.structural_null_test(bw, rng, 499, corr)
    y, mats, idx = bc.dyadic_design(bw, corr)
    mats = bc.add_loading_product(bw, mats, idx)
    q = bc.mrqap_dsp(y, mats, "both_bank", np.random.default_rng(400 + i), 999)
    nb = bc.mrqap_dsp(y, mats, "both_nonbank", np.random.default_rng(500 + i), 999)
    return {
        "window": bw.label,
        "structural_s3": t["s3"],
        "structural_null_mean": t["null_mean"],
        "structural_excess": t["excess"],
        "structural_p": t["p"],
        "mrqap_loading_coef": q["coef"],
        "mrqap_loading_p": q["p"],
        "explor_nonbank_coef": nb["coef"],
        "explor_nonbank_p": nb["p"],
    }


def b0_structural_job(args):
    seed, delta, delta_bank = args
    return b0_rep_structural(seed, delta, 199, delta_bank)


def amendment_b1(ex, out: Path) -> dict:
    k = len(G["conf"])
    win = pd.DataFrame(list(ex.map(b1_structural_window, range(k))))
    win.to_csv(out / "b1_structural_windows.csv", index=False)
    calib = pd.DataFrame(list(ex.map(b0_structural_job, [(2000 + i, d, 0.0) for d in (0.25, 0.4) for i in range(100)])))
    calib.to_csv(out / "b0_calibration_structural.csv", index=False)
    power = pd.DataFrame(
        list(ex.map(b0_structural_job, [(5000 + 60 * j + i, 0.25, db) for j, db in enumerate((0.15, 0.25, 0.35)) for i in range(60)]))
    )
    power.to_csv(out / "b0_power_structural.csv", index=False)
    rng = np.random.default_rng(11)
    res = {}
    for col in ("structural_p", "mrqap_loading_p"):
        r = {"pooled_p": st.fisher(win[col])}
        for d in (0.25, 0.4):
            r[f"calibrated_p_delta{int(d * 100):03d}"] = calibrated_pooled_p(win[col], calib.loc[calib["delta"] == d, col], rng)
            r[f"false_positive_rate_single_window_delta{int(d * 100):03d}"] = float((calib.loc[calib["delta"] == d, col] < 0.05).mean())
        r["windows_below_05"] = int((win[col] < 0.05).sum())
        r["median_coef_or_excess"] = float(win["structural_excess" if col == "structural_p" else "mrqap_loading_coef"].median())
        null25 = calib.loc[calib["delta"] == 0.25, col]
        r["power"] = {
            f"bank_factor_{db}": {
                "single_window": float((power.loc[power["delta_bank"] == db, col] < 0.05).mean()),
                f"pooled_{k}_windows": pooled_power(power.loc[power["delta_bank"] == db, col], null25, k, rng),
            }
            for db in (0.15, 0.25, 0.35)
        }
        res[col] = r
    res["explor_nonbank"] = {
        "pooled_p": st.fisher(win["explor_nonbank_p"]),
        "median_coef": float(win["explor_nonbank_coef"].median()),
        "windows_below_05": int((win["explor_nonbank_p"] < 0.05).sum()),
    }
    with open(out / "b1_structural_summary.json", "w") as f:
        json.dump(res, f, indent=2)
    return res


# ---------------------------------------------------------------------------
# B5 mechanism helpers
# ---------------------------------------------------------------------------


def shocks(macro: pd.DataFrame) -> pd.DataFrame:
    m = macro.set_index("Date").sort_index()
    return pd.DataFrame(
        {
            "dlogVIX": np.log(m["VIX"]).diff(),
            "dFF": m["FEDFUNDS"].diff(),
            "farm_growth": np.log(m["WPU01"]).diff(),
        }
    )


def two_sided_shift(x, y, min_shift=36):
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    n = len(x)
    obs = stats.spearmanr(x, y)[0]
    null = np.array([stats.spearmanr(x, np.roll(y, s))[0] for s in range(1, n) if min(s, n - s) >= min_shift])
    return {"rho": float(obs), "p": (1 + int((np.abs(null) >= abs(obs)).sum())) / (len(null) + 1)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.environ.get("FCM_DATA"))
    ap.add_argument("--macro", required=True)
    ap.add_argument("--out", default="results/bank_clustering")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = Config()
    raw = load_main_data(a.data)
    panel, rep = build_panel(raw, cfg)
    panel_nomask, _ = build_panel(raw, replace(cfg, mask_mergers=False))
    attrs = bc.load_attributes(a.data, rep.links)
    macro = pd.read_csv(a.macro, parse_dates=["Date"])
    sh = shocks(macro)
    wins = rolling_windows(cfg.first_window_start, panel["Date"].max(), cfg.window_months, cfg.step_months)
    nov = non_overlapping(wins)
    G.update(cfg=cfg, panel_mask=panel, panel_nomask=panel_nomask, attrs=attrs, wins=wins)
    G["calib"] = bc.bank_window(panel, attrs, Window(pd.Timestamp("2011-04-01"), pd.Timestamp("2014-03-01")), cfg)
    summary = {}

    # B1 on the 7 non-overlapping windows (computed first; B2 needs the matrices)
    rows, conf = [], []
    for i, w in enumerate(nov):
        bw = bc.bank_window(panel, attrs, w, cfg)
        r, corr = b1_window(bw, 100 + i)
        rng = np.random.default_rng(200 + i)
        y, mats, _ = bc.dyadic_design(bw, corr)
        for k, v in bc.mrqap_dsp(y, mats, "both_bank", rng, 999).items():
            r[f"mrqap_{k}"] = v
        r["mrqap_nonbank_coef"] = bc.mrqap_dsp(y, mats, "both_nonbank", rng, 199)["coef"]
        r["mrqap_bd_coef"] = bc.mrqap_dsp(y, mats, "both_bd", rng, 199)["coef"]
        r["mrqap_foreign_coef"] = bc.mrqap_dsp(y, mats, "both_foreign", rng, 199)["coef"]
        y2, mats2, _ = bc.dyadic_design(bw, corr, use_exch=True)
        r2 = bc.mrqap_dsp(y2, mats2, "both_bank", rng, 999)
        r["mrqap_exch_coef"], r["mrqap_exch_p"] = r2["coef"], r2["p"]
        # B5a: residuals on observed shocks (and on shocks plus market mode)
        Z = sh.reindex(bw.dates).to_numpy(float)
        res = bc.residualize(bw.x, Z)
        c_res = bc.window_corr(res)
        t5 = bc.stratified_test(c_res, bw.attrs["bank"], full_strata(bw), rng, 999)
        r["shock_resid_s3"], r["shock_resid_excess"], r["shock_resid_p"] = t5["s3"], t5["s3_excess"], t5["p"]
        c_res_m = bc.window_corr(res, market=True)
        t6 = bc.stratified_test(c_res_m, bw.attrs["bank"], full_strata(bw), rng, 999)
        r["shock_market_resid_excess"], r["shock_market_resid_p"] = t6["s3_excess"], t6["p"]
        # B5e: US banks and foreign banks separately against nonbanks
        b, f = bw.attrs["bank"], bw.attrs["foreign"]
        for name, lab in (
            ("us_bank", np.where(b == 1, np.where(f == 0, 1.0, np.nan), b)),
            ("foreign_bank", np.where(b == 1, np.where(f == 1, 1.0, np.nan), b)),
        ):
            strata = bc.strata_codes(bw.size, bw.attrs["bd"])
            t = bc.stratified_test(corr, lab, strata, rng, 999)
            r[f"{name}_n"] = int(np.nansum(lab == 1))
            r[f"{name}_s3"], r[f"{name}_excess"], r[f"{name}_p"] = t["s3"], t["s3_excess"], t["p"]
        rows.append(r)
        conf.append((bw, corr))
    b1 = pd.DataFrame(rows)
    b1.to_csv(out / "b1_windows.csv", index=False)
    G["conf"] = conf
    summary["B1"] = {
        "full_stratified_pooled_p": st.fisher(b1["full_p"]),
        "size_stratified_pooled_p": st.fisher(b1["size_p"]),
        "mrqap_pooled_p": st.fisher(b1["mrqap_p"]),
        "mrqap_with_exch_pooled_p": st.fisher(b1["mrqap_exch_p"]),
        "windows_full_p_below_05": int((b1["full_p"] < 0.05).sum()),
        "median_full_excess": float(b1["full_s3_excess"].median()),
        "median_mrqap_coef": float(b1["mrqap_coef"].median()),
        "median_mixed_strata": float(b1["full_n_mixed_strata"].median()),
    }
    summary["B5a"] = {
        "shock_resid_pooled_p": st.fisher(b1["shock_resid_p"]),
        "shock_resid_median_excess": float(b1["shock_resid_excess"].median()),
        "shock_market_resid_pooled_p": st.fisher(b1["shock_market_resid_p"]),
        "shock_market_resid_median_excess": float(b1["shock_market_resid_excess"].median()),
    }
    summary["B5e"] = {
        "us_bank_pooled_p": st.fisher(b1["us_bank_p"]),
        "us_bank_median_excess": float(b1["us_bank_excess"].median()),
        "foreign_bank_pooled_p": st.fisher(b1["foreign_bank_p"]),
        "foreign_bank_median_excess": float(b1["foreign_bank_excess"].median()),
    }

    with ProcessPoolExecutor(a.jobs) as ex:
        # B0
        b0 = pd.DataFrame(list(ex.map(b0_rep, range(200))))
        b0.to_csv(out / "b0_calibration.csv", index=False)
        summary["B0_rejection_rate"] = {c: float((b0[c] < 0.05).mean()) for c in ("size_only_p", "full_p", "mrqap_p")}
        crng = np.random.default_rng(12)
        cal = {}
        for name, col, col0 in (("full", "full_p", "full_p"), ("mrqap", "mrqap_p", "mrqap_p"), ("size_only", "size_p", "size_only_p")):
            draws = b0[col0].to_numpy()[crng.integers(0, len(b0), (2000, len(b1)))]
            cal[name] = {
                "observed_pooled_p": st.fisher(b1[col]),
                "calibration_corrected_p": calibrated_pooled_p(b1[col], b0[col0], crng),
                "pooled_false_positive_rate_at_05": float(np.mean([st.fisher(d) < 0.05 for d in draws])),
            }
        pd.DataFrame(cal).T.to_csv(out / "b1_calibration_corrected.csv")
        # amendment B-1 (structural null, MRQAP with loading product; calibration and power)
        summary["B1_amendment"] = amendment_b1(ex, out)
        # B2
        ids = sorted({int(i) for bw, _ in conf for i in bw.ids})
        loo = pd.DataFrame(list(ex.map(loo_job, ids)))
        loo.to_csv(out / "b2_leave_one_out.csv", index=False)
        top5 = set()
        for bw, _ in conf:
            bmask = bw.attrs["bank"] == 1
            order = np.argsort(-np.where(bmask, bw.size, -np.inf))[:5]
            top5 |= {int(bw.ids[j]) for j in order if bmask[j]}
        countries = {}
        for bw, _ in conf:
            for j in np.flatnonzero((bw.attrs["bank"] == 1) & (bw.attrs["foreign"] == 1)):
                countries.setdefault(bw.country[j], set()).add(int(bw.ids[j]))
        country_p = {c: pooled_without(s) for c, s in countries.items() if len(s) >= 3}
        summary["B2"] = {
            "n_fcms_tested": len(ids),
            "max_loo_pooled_p": float(loo["pooled_p"].max()),
            "n_loo_above_05": int((loo["pooled_p"] >= 0.05).sum()),
            "drop_top5_banks_each_window_p": pooled_without(top5),
            "n_top5_banks_dropped": len(top5),
            "drop_country_p": country_p,
        }
        # B3
        grid = list(
            itertools.product((24, 36, 48, 60), ("spearman", "pearson"), (True, False), (18, 24, 30), ("O", "O + S"), (False, True))
        )
        spec = pd.DataFrame(list(ex.map(spec_job, grid)))
        spec.to_csv(out / "b3_spec_curve.csv", index=False)
        summary["B3"] = {
            "n_specs": len(spec),
            "share_full_p_below_05": float((spec["full_pooled_p"] < 0.05).mean()),
            "share_size_p_below_05": float((spec["size_pooled_p"] < 0.05).mean()),
            "median_excess_full": float(spec["median_excess_full"].median()),
            "share_excess_positive": float((spec["median_excess_full"] > 0).mean()),
        }
        # B4 rolling
        roll = pd.DataFrame(list(ex.map(rolling_job, range(len(wins)))))
    roll.to_csv(out / "b4_rolling.csv", index=False)
    pre = b1[pd.to_datetime([w.end for w in nov]) < BREAK]
    post = b1[pd.to_datetime([w.end for w in nov]) >= BREAK]
    summary["B4"] = {
        "pre2014_pooled_p": st.fisher(pre["full_p"]),
        "post2014_pooled_p": st.fisher(post["full_p"]),
        "rolling_share_p_below_05": float((roll["full_p"] < 0.05).mean()),
        "rolling_share_excess_positive": float((roll["full_excess"] > 0).mean()),
    }
    # B5d
    m = macro.set_index("Date")
    ff = [float(m.loc[w.start : w.end, "FEDFUNDS"].mean()) for w in wins]
    vx = [float(m.loc[w.start : w.end, "VIX"].mean()) for w in wins]
    summary["B5d"] = {
        "excess_vs_fedfunds": two_sided_shift(ff, roll["full_excess"]),
        "excess_vs_vix": two_sided_shift(vx, roll["full_excess"]),
    }

    # B5b exposures and B5c latent loadings (full sample)
    g = panel.pivot(index="Date", columns="ID_For", values="growth Absolute Value O").sort_index().loc["2002-04-01":]
    lab_firm = attrs.groupby("ID_For")[["bank", "bd", "foreign"]].agg(lambda s: s.mode().iloc[0] if s.notna().any() else np.nan)
    size_firm = np.log(panel.groupby("ID_For")["share O"].mean())
    g60 = g.loc[:, g.notna().sum() >= 60]
    z = pd.DataFrame(fa.normal_scores(g60.to_numpy(float)), index=g60.index, columns=g60.columns)
    Z = sh.reindex(z.index)
    betas = []
    for fid in z.columns:
        d = pd.concat([z[fid].rename("y"), Z], axis=1).dropna()
        if len(d) < 60:
            continue
        mfit = sm.OLS(d["y"], sm.add_constant(d[["dlogVIX", "dFF", "farm_growth"]])).fit()
        betas.append({"ID_For": fid, **{f"beta_{k}": mfit.params[k] for k in ("dlogVIX", "dFF", "farm_growth")}})
    bt = pd.DataFrame(betas).set_index("ID_For").join(lab_firm).join(size_firm.rename("size")).dropna()
    b5b = {}
    for k in ("dlogVIX", "dFF", "farm_growth"):
        mfit = sm.OLS(bt[f"beta_{k}"], sm.add_constant(bt[["bank", "bd", "foreign", "size"]])).fit(cov_type="HC3")
        b5b[k] = {"bank_coef": float(mfit.params["bank"]), "bank_t": float(mfit.tvalues["bank"]), "bank_p": float(mfit.pvalues["bank"])}
        b5b[k]["mean_beta_bank"] = float(bt.loc[bt["bank"] == 1, f"beta_{k}"].mean())
        b5b[k]["mean_beta_nonbank"] = float(bt.loc[bt["bank"] == 0, f"beta_{k}"].mean())
    summary["B5b"] = {"n_fcms": len(bt), "n_bank": int(bt["bank"].sum()), **b5b}

    g120 = g.loc[:, g.notna().sum() >= 120]
    k, *_ = fa.parallel_analysis_classic(g120.to_numpy(float), np.random.default_rng(0), k_max=6, n_perm=199)
    _, L, _, _ = fa.em_pca(fa.normal_scores(g120.to_numpy(float)), max(k, 1))
    lt = (
        pd.DataFrame(L, index=g120.columns, columns=[f"f{i + 1}" for i in range(L.shape[1])])
        .join(lab_firm)
        .join(size_firm.rename("size"))
        .dropna()
    )
    b5c = {}
    for c in [c for c in lt.columns if c[:1] == "f" and c[1:].isdigit()]:
        u = stats.mannwhitneyu(lt.loc[lt["bank"] == 1, c], lt.loc[lt["bank"] == 0, c])
        mfit = sm.OLS(lt[c], sm.add_constant(lt[["bank", "bd", "foreign", "size"]])).fit(cov_type="HC3")
        b5c[c] = {"mw_p": float(u.pvalue), "bank_coef_adj": float(mfit.params["bank"]), "bank_p_adj": float(mfit.pvalues["bank"])}
    summary["B5c"] = {"n_fcms": len(lt), "n_bank": int(lt["bank"].sum()), "k": int(k), **b5c}

    with open(out / "bank_followup_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, default=str))

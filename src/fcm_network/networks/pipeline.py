"""End-to-end pipeline: raw workbook -> tables, MSTs, validation, figures and a summary."""

from __future__ import annotations

import logging
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.config import Config
from fcm_network.data.io import load_id_lookup, load_main_data, load_vix
from fcm_network.data.panel import CleaningReport, build_panel, wide_growth
from fcm_network.data.windows import Window, non_overlapping, rolling_windows
from fcm_network.networks import plotting
from fcm_network.networks import share_centrality as sc
from fcm_network.networks.centrality import node_centralities
from fcm_network.networks.concentration import concentration_table
from fcm_network.networks.network import build_window_network, tree_edges
from fcm_network.networks.topology import tree_topology
from fcm_network.networks.validation import ValidationSettings, bootstrap_support, null_tests
from fcm_network.stats import econometrics as ec

log = logging.getLogger(__name__)


@dataclass
class NetworkResults:
    nodes: pd.DataFrame  # one row per (spec, window, segment, value type, FCM)
    windows: pd.DataFrame  # one row per (spec, window, segment, value type)
    edges: pd.DataFrame  # MST edge lists
    trees: dict  # (window, segment, value type, spec) -> networkx tree


def build_networks(panel: pd.DataFrame, windows: list[Window], cfg: Config) -> NetworkResults:
    node_rows, win_rows, edge_rows, trees = [], [], [], {}
    for vt in cfg.value_types:
        for seg in cfg.segments:
            wide = wide_growth(panel, vt, seg)
            for spec in cfg.specs:
                for w in windows:
                    net = build_window_network(wide, w, seg, vt, cfg, spec=spec)
                    cen = node_centralities(net.tree)
                    topo = tree_topology(net.tree, cen)
                    meta = {"spec": spec, "window": w.label, "window_start": w.start, "window_end": w.end, "segment": seg, "value_type": vt}
                    win_rows.append(
                        {
                            **meta,
                            **topo,
                            "n_candidates": net.n_candidates,
                            "n_after_filters": net.n_after_filters,
                            "n_missing_pairs": net.n_missing_pairs,
                            "n_dropped_isolated": len(net.dropped_isolated),
                            "n_dropped_disconnected": len(net.dropped_disconnected),
                        }
                    )
                    node_rows.append(cen.assign(**meta))
                    edge_rows.append(tree_edges(net))
                    trees[net.key] = net.tree
    return NetworkResults(
        nodes=pd.concat(node_rows, ignore_index=True),
        windows=pd.DataFrame(win_rows),
        edges=pd.concat(edge_rows, ignore_index=True),
        trees=trees,
    )


# --------------------------------------------------------------------------- validation


def _validate_task(task):
    meta, x, share, ids, settings, seed = task
    rng = np.random.default_rng(seed)
    nulls = [{**meta, **r} for r in null_tests(x, meta["spec"], share, settings, rng)]
    boot, edges = bootstrap_support(x, meta["spec"], settings, rng, node_ids=ids)
    return nulls, {**meta, **boot}, [{**meta, **e} for e in edges]


def run_validation(panel, nodes, res: NetworkResults, windows, cfg: Config):
    """Null-model tests and block bootstrap for every validated MST."""
    settings = ValidationSettings(
        null_methods=cfg.null_methods,
        null_reps=cfg.null_reps,
        bootstrap_reps=cfg.bootstrap_reps,
        block_length=cfg.block_length,
        min_overlap=cfg.min_overlap,
        corr_method=cfg.corr_method,
        one_factor_noise=cfg.one_factor_noise,
    )
    share_lookup = nodes.set_index(["spec", "window", "segment", "value_type", "ID_For"])["share_mean"].sort_index()
    tasks = []
    for vt in cfg.validate_value_types:
        for seg in cfg.segments:
            wide = wide_growth(panel, vt, seg)
            for spec in cfg.specs:
                for w in windows:
                    ids = np.array(sorted(res.trees[(w.label, seg, vt, spec)].nodes()))
                    if len(ids) < 5:
                        continue
                    x = wide.loc[w.start : w.end, ids].to_numpy(float)
                    share = share_lookup.loc[(spec, w.label, seg, vt)].reindex(ids).to_numpy(float)
                    meta = {"spec": spec, "window": w.label, "window_end": w.end, "segment": seg, "value_type": vt}
                    tasks.append((meta, x, share, ids, settings))
    seeds = np.random.SeedSequence(cfg.seed).spawn(len(tasks))
    tasks = [(*t, s) for t, s in zip(tasks, seeds, strict=True)]

    n_jobs = cfg.n_jobs or os.cpu_count() or 1
    log.info(
        "Validating %d MSTs (%d null reps x %d methods, %d bootstrap reps) on %d workers",
        len(tasks),
        cfg.null_reps,
        len(cfg.null_methods),
        cfg.bootstrap_reps,
        n_jobs,
    )
    if n_jobs == 1:
        results = [_validate_task(t) for t in tasks]
    else:
        with ProcessPoolExecutor(max_workers=n_jobs) as ex:
            results = list(ex.map(_validate_task, tasks, chunksize=max(1, len(tasks) // (8 * n_jobs))))
    null_rows = [r for res_ in results for r in res_[0]]
    boot_rows = [res_[1] for res_ in results]
    edge_rows = [e for res_ in results for e in res_[2]]
    return pd.DataFrame(null_rows), pd.DataFrame(boot_rows), pd.DataFrame(edge_rows)


# --------------------------------------------------------------------------- driver


def _fmt(x, nd=3):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"


def run(
    main_data: str | Path,
    out_dir: str | Path,
    vix: str | Path | None = None,
    cfg: Config | None = None,
    make_figures: bool = True,
) -> dict:
    cfg = cfg or Config()
    out = Path(out_dir)
    tdir, fdir = out / "tables", out / "figures"
    tdir.mkdir(parents=True, exist_ok=True)
    fdir.mkdir(parents=True, exist_ok=True)
    cfg.to_yaml(out / "config_used.yaml")
    t0 = time.time()

    # 1. Panel -------------------------------------------------------------
    raw = load_main_data(main_data)
    panel, rep = build_panel(raw, cfg)
    names = load_id_lookup(main_data).set_index("ID_For")["Name"]
    rep.as_series().to_csv(tdir / "cleaning_report.csv", header=["value"])
    if rep.links is not None:
        lk = rep.links.assign(from_name=rep.links["from_id"].map(names), to_name=rep.links["to_id"].map(names))
        lk.to_csv(tdir / "entity_links.csv", index=False)
    log.info("Panel: %d FCM-months, %d FCMs, %s..%s", rep.n_clean, rep.n_fcms, rep.first_month, rep.last_month)

    # 2. Market-share concentration ---------------------------------------
    conc = concentration_table(panel, cfg)
    conc.to_csv(tdir / "concentration_monthly.csv", index=False)

    # 3. Rolling-window MSTs ------------------------------------------------
    windows = rolling_windows(cfg.first_window_start, panel["Date"].max(), cfg.window_months, cfg.step_months)
    log.info("Building %d windows x %d series x %d specs", len(windows), len(cfg.segments) * len(cfg.value_types), len(cfg.specs))
    res = build_networks(panel, windows, cfg)

    shares = sc.window_share_stats(panel, windows, cfg.segments)
    nodes = res.nodes.merge(shares, on=["window", "segment", "ID_For"], how="left")
    nodes["Name"] = nodes["ID_For"].map(names)
    nodes.to_csv(tdir / "node_centrality.csv.gz", index=False)
    res.windows.to_csv(tdir / "window_topology.csv", index=False)
    res.edges.to_csv(tdir / "mst_edges.csv.gz", index=False)

    # 4. Share vs centrality ----------------------------------------------
    rc = sc.within_window_rank_correlations(nodes)
    rc.to_csv(tdir / "share_centrality_rank_corr.csv", index=False)
    rc_sum = sc.summarize_rank_correlations(rc, windows)
    rc_sum.to_csv(tdir / "share_centrality_summary.csv", index=False)
    quart = sc.share_quartile_profile(nodes)
    quart.to_csv(tdir / "share_quartile_profile.csv", index=False)
    hubs = sc.hub_share_rank(nodes)
    hubs.to_csv(tdir / "hub_share_rank.csv", index=False)
    fwd = sc.future_share_partial_correlation(nodes, panel)
    fwd.to_csv(tdir / "centrality_future_share_partial_corr.csv", index=False)

    # 5. Validation: null models and block bootstrap -----------------------
    val = None
    if cfg.validate:
        null_df, boot_df, edge_df = run_validation(panel, nodes, res, windows, cfg)
        null_df.to_csv(tdir / "validation_null_tests.csv", index=False)
        boot_df.to_csv(tdir / "validation_bootstrap.csv", index=False)
        edge_df.to_csv(tdir / "validation_edge_support.csv.gz", index=False)
        val = (null_df, boot_df, edge_df)

    # 6. VIX econometrics ---------------------------------------------------
    econ = {}
    if vix is not None:
        v = load_vix(vix)
        hhi_cols = [f"HHI {s}" for s in cfg.segments]
        merged = ec.merge_on_month(conc[["Date", *hhi_cols]], v)
        merged.to_csv(tdir / "hhi_vix_monthly.csv", index=False)
        econ["stationarity"] = ec.stationarity_table(merged, ["log_VIX", *hhi_cols])
        econ["vix_on_hhi"] = ec.regression_table(merged, "log_VIX", hhi_cols, x_scale=100.0)
        econ["granger"] = pd.concat([ec.granger_table(merged, h, "log_VIX", cfg.granger_max_lag) for h in hhi_cols], ignore_index=True)
        for k, df in econ.items():
            df.to_csv(tdir / f"econ_{k}.csv", index=False)

    # 7. Figures ------------------------------------------------------------
    if make_figures:
        _figures(conc, res, nodes, rc, val, windows, names, cfg, fdir)

    # 8. Summary ------------------------------------------------------------
    summary = _summary(rep, conc, res, rc_sum, fwd, econ, val, windows, cfg, time.time() - t0)
    (out / "summary.md").write_text(summary, encoding="utf-8")
    return {
        "panel": panel,
        "report": rep,
        "concentration": conc,
        "networks": res,
        "nodes": nodes,
        "rank_corr": rc,
        "rank_corr_summary": rc_sum,
        "quartiles": quart,
        "forward": fwd,
        "econ": econ,
        "validation": val,
    }


def _figures(conc, res, nodes, rc, val, windows, names, cfg, fdir):
    plotting.plot_concentration(conc, cfg.segments, fdir / "concentration.png")
    w = res.windows
    for spec in cfg.specs:
        sub = w[w["spec"] == spec]
        plotting.plot_window_metric(
            sub,
            "degree_centralization",
            f"MST degree centralization, {spec} correlations (Freeman; star = 1, chain ~ 0)",
            "C_D",
            fdir / f"degree_centralization_{spec}.png",
        )
        plotting.plot_rank_correlation(
            rc[rc["spec"] == spec],
            {x.label for x in non_overlapping(windows)},
            fdir / f"share_degree_rank_corr_{spec}.png",
        )
    plotting.plot_window_metric(w[w["spec"] == cfg.specs[0]], "n_nodes", "FCMs in each MST", "nodes", fdir / "n_nodes.png")
    if val is not None:
        plotting.plot_null_bands(val[0], cfg.segments[0], fdir / "degree_centralization_vs_null.png")

    top = w[(w["segment"] == cfg.segments[0]) & (w["value_type"] == "Absolute Value") & (w["spec"] == cfg.specs[0])]
    if top["degree_centralization"].notna().any():
        peak = top.loc[top["degree_centralization"].idxmax()]
        key = (peak["window"], peak["segment"], peak["value_type"], peak["spec"])
        s = nodes[(nodes["window"] == key[0]) & (nodes["segment"] == key[1]) & (nodes["value_type"] == key[2]) & (nodes["spec"] == key[3])]
        plotting.plot_mst(
            res.trees[key],
            s.set_index("ID_For")["share_mean"],
            names,
            f"MST with the highest degree centralization: {key[0]}, segment {key[1]} (C_D = {peak['degree_centralization']:.2f})",
            fdir / "mst_peak_centralization.png",
        )


def _summary(rep: CleaningReport, conc, res: NetworkResults, rc_sum, fwd, econ, val, windows, cfg, secs) -> str:
    L = ["# Run summary", ""]
    L += [
        "## Data",
        "",
        f"- Raw records: {rep.n_raw:,}; after cleaning: {rep.n_clean:,} FCM-months, {rep.n_fcms} FCMs, "
        f"{rep.first_month} to {rep.last_month}.",
        f"- Dropped: {rep.n_missing_id:,} without FCM ID, {rep.n_before_sample:,} before {cfg.sample_start[:7]}, "
        f"{rep.n_zero_domestic:,} with zero domestic balance, "
        f"{rep.n_exact_duplicates + rep.n_conflicting_duplicates} duplicates.",
        f"- Reporting gaps that broke a growth series: {rep.n_gap_breaks:,}.",
        f"- Business transfers linked into one series (one-to-one exit at t, entry at t+1, balance ratio "
        f"{cfg.succession_ratio[0]:.2f}-{cfg.succession_ratio[1]:.2f}): {rep.n_successions_linked} "
        f"(see tables/entity_links.csv).",
        f"- Correlation: {cfg.corr_method}; one-factor null noise: {cfg.one_factor_noise}.",
        "",
    ]

    first, last = conc.iloc[0], conc.iloc[-1]
    L += ["## Market-share concentration", "", "| metric | " + f"{first['Date']:%Y-%m} | {last['Date']:%Y-%m} |", "|---|---|---|"]
    for seg in cfg.segments:
        for m in ("CR4", "CR8", "HHI"):
            L.append(f"| {m} {seg} | {_fmt(first[f'{m} {seg}'])} | {_fmt(last[f'{m} {seg}'])} |")
    L.append("")

    w = res.windows
    L += [
        "## Networks",
        "",
        f"- {len(windows)} windows x {len(cfg.segments) * len(cfg.value_types)} series x {len(cfg.specs)} specs "
        f"= {len(w)} MSTs ({len(res.nodes):,} node-window rows).",
        f"- Nodes per MST: median {w['n_nodes'].median():.0f}, range {w['n_nodes'].min()}-{w['n_nodes'].max()}; "
        f"n/T is above 1 in {(w['n_nodes'] > cfg.window_months).mean():.0%} of MSTs.",
        f"- MSTs with pairs lacking {cfg.min_overlap} common months: {(w['n_missing_pairs'] > 0).sum()}; "
        f"MSTs where the distance graph was disconnected: {(w['n_dropped_disconnected'] > 0).sum()}.",
        "",
        "| spec | segment | median C_D | max C_D | window of max | hub degree / n |",
        "|---|---|---|---|---|---|",
    ]
    av = w[w["value_type"] == "Absolute Value"]
    for (spec, seg), g in av.groupby(["spec", "segment"], sort=False):
        i = g["degree_centralization"].idxmax()
        L.append(
            f"| {spec} | {seg} | {_fmt(g['degree_centralization'].median())} | "
            f"{_fmt(g.loc[i, 'degree_centralization'])} | {g.loc[i, 'window']} | "
            f"{g.loc[i, 'hub_degree']} / {g.loc[i, 'n_nodes']} |"
        )
    L.append("")

    if val is not None:
        null_df, boot_df, _ = val
        no = {x.label for x in non_overlapping(windows)}
        L += [
            "## Validation",
            "",
            f"Monte Carlo p-values from {cfg.null_reps} surrogates per window and null; "
            f"{cfg.bootstrap_reps} moving-block bootstrap replicates (block = {cfg.block_length} months).",
            "",
            "Degree centralization against each null (one-sided, observed > null):",
            "",
            "| spec | segment | null | median z | windows with p < 0.05 | non-overlapping windows with p < 0.05 |",
            "|---|---|---|---|---|---|",
        ]
        cd = null_df[null_df["statistic"] == "degree_centralization"]
        for (spec, seg, m), g in cd.groupby(["spec", "segment", "method"], sort=False):
            gn = g[g["window"].isin(no)]
            L.append(
                f"| {spec} | {seg} | {m} | {_fmt(g['z'].median(), 2)} | {(g['p_upper'] < 0.05).mean():.0%} | "
                f"{(gn['p_upper'] < 0.05).sum()}/{len(gn)} |"
            )
        rho = null_df[null_df["statistic"] == "share_degree_rho"]
        if len(rho):
            L += [
                "",
                "Share-degree rank correlation against each null:",
                "",
                "| spec | segment | null | median observed rho | median null rho | non-overlapping windows with p < 0.05 |",
                "|---|---|---|---|---|---|",
            ]
            for (spec, seg, m), g in rho.groupby(["spec", "segment", "method"], sort=False):
                gn = g[g["window"].isin(no)]
                L.append(
                    f"| {spec} | {seg} | {m} | {_fmt(g['observed'].median())} | {_fmt(g['null_mean'].median())} | "
                    f"{(gn['p_upper'] < 0.05).sum()}/{len(gn)} |"
                )
        L += [
            "",
            "Bootstrap reliability and noise floor (medians over windows):",
            "",
            "| spec | segment | n/T | edges below 5% noise floor | mean edge support | edges with support > 0.5 | hub unchanged |",
            "|---|---|---|---|---|---|---|",
        ]
        for (spec, seg), g in boot_df.groupby(["spec", "segment"], sort=False):
            L.append(
                f"| {spec} | {seg} | {_fmt(g['q_ratio'].median(), 2)} | {_fmt(g['share_edges_below_noise_floor'].median(), 2)} | "
                f"{_fmt(g['mean_edge_support'].median(), 2)} | {_fmt(g['share_edges_support_gt_50'].median(), 2)} | "
                f"{_fmt(g['hub_support'].median(), 2)} |"
            )
        L.append("")

    L += [
        "## Market share vs MST centrality (Absolute Value networks)",
        "",
        "| spec | segment | centrality | median rho | share of windows rho > 0 | non-overlapping: mean rho | positive | sign-test p |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for _, r in rc_sum.iterrows():
        L.append(
            f"| {r['spec']} | {r['segment']} | {r['centrality']} | {_fmt(r['median_rho'])} | {_fmt(r['share_positive'], 2)} | "
            f"{_fmt(r['nonoverlap_mean_rho'])} | {r['nonoverlap_positive']}/{r['nonoverlap_windows']} | "
            f"{_fmt(r['sign_test_p'])} |"
        )
    L.append("")
    if len(fwd):
        for spec, g in fwd.groupby("spec", sort=False):
            L.append(
                f"- {spec}: partial correlation of degree centrality with the next-36-month log share change, "
                f"given log share: median {g['partial_corr'].median():.3f} over {len(g)} window-segments."
            )
        L.append("")

    if econ:
        L += [
            "## Concentration and VIX",
            "",
            "Regression of log VIX on 100 x HHI (Newey-West HAC errors).",
            "",
            "| x | form | coef | t (HAC) | p (HAC) | t (HC3) | R2 | DW |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for _, r in econ["vix_on_hhi"].iterrows():
            L.append(
                f"| {r['x']} | {r['form']} | {_fmt(r['coef'], 4)} | {_fmt(r['t_HAC'], 2)} | {_fmt(r['p_HAC'])} | "
                f"{_fmt(r['t_HC3'], 2)} | {_fmt(r['r2'])} | {_fmt(r['durbin_watson'], 2)} |"
            )
        L += [
            "",
            "Granger causality on first differences (lag by VAR AIC).",
            "",
            "| cause | effect | lag | F | p |",
            "|---|---|---|---|---|",
        ]
        for _, r in econ["granger"].iterrows():
            L.append(f"| {r['cause']} | {r['effect']} | {r['lag_aic']} | {_fmt(r['F'], 2)} | {_fmt(r['p'])} |")
        L.append("")
    L += [f"_Runtime: {secs:.0f} s._", ""]
    return "\n".join(L)

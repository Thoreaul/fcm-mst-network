"""End-to-end pipeline: raw workbook -> tables, MSTs, figures and a summary."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import econometrics as ec
from . import plotting
from . import share_centrality as sc
from .centrality import node_centralities
from .concentration import concentration_table
from .config import Config
from .io import load_id_lookup, load_main_data, load_vix
from .network import build_window_network, tree_edges
from .panel import CleaningReport, build_panel, wide_growth
from .topology import tree_topology
from .windows import Window, non_overlapping, rolling_windows

log = logging.getLogger(__name__)


@dataclass
class NetworkResults:
    nodes: pd.DataFrame  # one row per (window, segment, value type, FCM)
    windows: pd.DataFrame  # one row per (window, segment, value type)
    edges: pd.DataFrame  # MST edge lists
    trees: dict  # key -> networkx tree


def build_networks(panel: pd.DataFrame, windows: list[Window], cfg: Config) -> NetworkResults:
    node_rows, win_rows, edge_rows, trees = [], [], [], {}
    for vt in cfg.value_types:
        for seg in cfg.segments:
            wide = wide_growth(panel, vt, seg)
            for w in windows:
                net = build_window_network(wide, w, seg, vt, cfg)
                cen = node_centralities(net.tree)
                topo = tree_topology(net.tree, cen)
                meta = {"window": w.label, "window_start": w.start, "window_end": w.end, "segment": seg, "value_type": vt}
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
    nodes = pd.concat(node_rows, ignore_index=True)
    return NetworkResults(
        nodes=nodes,
        windows=pd.DataFrame(win_rows),
        edges=pd.concat(edge_rows, ignore_index=True),
        trees=trees,
    )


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
    log.info("Panel: %d FCM-months, %d FCMs, %s..%s", rep.n_clean, rep.n_fcms, rep.first_month, rep.last_month)

    # 2. Market-share concentration ---------------------------------------
    conc = concentration_table(panel, cfg)
    conc.to_csv(tdir / "concentration_monthly.csv", index=False)

    # 3. Rolling-window MSTs ------------------------------------------------
    windows = rolling_windows(cfg.first_window_start, panel["Date"].max(), cfg.window_months, cfg.step_months)
    log.info("Building %d windows x %d series", len(windows), len(cfg.segments) * len(cfg.value_types))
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

    # 5. VIX econometrics ---------------------------------------------------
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

    # 6. Figures ------------------------------------------------------------
    if make_figures:
        plotting.plot_concentration(conc, cfg.segments, fdir / "concentration.png")
        plotting.plot_window_metric(
            res.windows,
            "degree_centralization",
            "MST degree centralization (Freeman; star = 1, chain ~ 0)",
            "C_D",
            fdir / "degree_centralization.png",
        )
        plotting.plot_window_metric(
            res.windows,
            "n_nodes",
            "FCMs in each MST",
            "nodes",
            fdir / "n_nodes.png",
        )
        plotting.plot_rank_correlation(rc, {w.label for w in non_overlapping(windows)}, fdir / "share_degree_rank_corr.png")
        top = res.windows[(res.windows["segment"] == cfg.segments[0]) & (res.windows["value_type"] == "Absolute Value")]
        if top["degree_centralization"].notna().any():
            peak = top.loc[top["degree_centralization"].idxmax()]
            key = (peak["window"], peak["segment"], peak["value_type"])
            s = nodes[(nodes["window"] == key[0]) & (nodes["segment"] == key[1]) & (nodes["value_type"] == key[2])]
            plotting.plot_mst(
                res.trees[key],
                s.set_index("ID_For")["share_mean"],
                names,
                f"MST with the highest degree centralization: {key[0]}, segment {key[1]} (C_D = {peak['degree_centralization']:.2f})",
                fdir / "mst_peak_centralization.png",
            )

    # 7. Summary ------------------------------------------------------------
    summary = _summary(rep, conc, res, rc_sum, quart, fwd, econ, windows, cfg, time.time() - t0)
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
    }


def _summary(rep: CleaningReport, conc, res: NetworkResults, rc_sum, quart, fwd, econ, windows, cfg, secs) -> str:
    L = ["# Run summary", ""]
    L += [
        "## Data",
        "",
        f"- Raw records: {rep.n_raw:,}; after cleaning: {rep.n_clean:,} FCM-months, {rep.n_fcms} FCMs, "
        f"{rep.first_month} to {rep.last_month}.",
        f"- Dropped: {rep.n_missing_id:,} without FCM ID, {rep.n_before_sample:,} before {cfg.sample_start[:7]}, "
        f"{rep.n_zero_domestic:,} with zero domestic balance, {rep.n_exact_duplicates + rep.n_conflicting_duplicates} duplicates.",
        f"- Reporting gaps that broke a growth series: {rep.n_gap_breaks:,}.",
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
        f"- {len(windows)} windows x {len(cfg.segments) * len(cfg.value_types)} series = {len(w)} MSTs "
        f"({len(res.nodes):,} node-window rows).",
        f"- Nodes per MST: median {w['n_nodes'].median():.0f}, range {w['n_nodes'].min()}-{w['n_nodes'].max()}.",
        f"- MSTs with pairs lacking {cfg.min_overlap} common months: {(w['n_missing_pairs'] > 0).sum()}; "
        f"MSTs where the distance graph was disconnected: {(w['n_dropped_disconnected'] > 0).sum()}.",
        "",
    ]
    av = w[w["value_type"] == "Absolute Value"]
    L += ["| segment | median C_D | max C_D | window of max | hub degree / n |", "|---|---|---|---|---|"]
    for seg, g in av.groupby("segment", sort=False):
        i = g["degree_centralization"].idxmax()
        L.append(
            f"| {seg} | {_fmt(g['degree_centralization'].median())} | {_fmt(g.loc[i, 'degree_centralization'])} | "
            f"{g.loc[i, 'window']} | {g.loc[i, 'hub_degree']} / {g.loc[i, 'n_nodes']} |"
        )
    L.append("")

    L += [
        "## Market share vs MST centrality (Absolute Value networks)",
        "",
        "| segment | centrality | median rho | share of windows rho > 0 | non-overlapping: mean rho | positive | sign-test p |",
        "|---|---|---|---|---|---|---|",
    ]
    for _, r in rc_sum.iterrows():
        L.append(
            f"| {r['segment']} | {r['centrality']} | {_fmt(r['median_rho'])} | {_fmt(r['share_positive'], 2)} | "
            f"{_fmt(r['nonoverlap_mean_rho'])} | {r['nonoverlap_positive']}/{r['nonoverlap_windows']} | {_fmt(r['sign_test_p'])} |"
        )
    L.append("")
    if len(fwd):
        L += [
            f"- Partial correlation of degree centrality with the next-36-month log share change, given log share: "
            f"median {fwd['partial_corr'].median():.3f} over {len(fwd)} window-segments.",
            "",
        ]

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

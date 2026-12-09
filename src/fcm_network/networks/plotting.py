"""Figures written by the pipeline (static PNGs for the README)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import pandas as pd  # noqa: E402

# Fixed categorical order (validated for colour-vision deficiency); colour
# follows the segment, never its rank.
SEGMENT_COLORS = {"O": "#257de0", "S": "#f47230", "O + S": "#00b894"}
# O + S is mostly O, so its line is dashed to stay visible where they coincide.
SEGMENT_STYLES = {"O": "-", "S": "-", "O + S": (0, (4, 2))}
SEGMENT_LABELS = {"O": "O: domestic (4d(a)(2))", "S": "S: foreign (Part 30)", "O + S": "O + S: total"}
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
EVENTS = {"GFC": ("2008-09-01", "2009-06-01"), "COVID": ("2020-03-01", "2020-09-01")}


def _style(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bdbdbd")
    ax.tick_params(colors=MUTED, labelsize=9)


def _events(ax):
    for name, (a, b) in EVENTS.items():
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color="#bdbdbd", alpha=0.25, lw=0)
        ax.text(pd.Timestamp(a), 1.0, name, transform=ax.get_xaxis_transform(), va="bottom", ha="left", fontsize=8, color=MUTED)


def _label_end(ax, x, y, text, color):
    x, y = pd.Series(x), pd.Series(y)
    ok = y.notna()
    if ok.any():
        ax.annotate(text, (x[ok].iloc[-1], y[ok].iloc[-1]), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8, color=TEXT)


def plot_concentration(conc: pd.DataFrame, segments, path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), sharex=True)
    for ax, metric in zip(axes, ["CR4", "CR8", "HHI"], strict=True):
        for seg in segments:
            c = SEGMENT_COLORS[seg]
            ax.plot(conc["Date"], conc[f"{metric} {seg}"], color=c, lw=2, ls=SEGMENT_STYLES[seg], label=SEGMENT_LABELS[seg])
            _label_end(ax, conc["Date"], conc[f"{metric} {seg}"], seg, c)
        ax.set_title(metric, loc="left", fontsize=11, color=TEXT)
        _style(ax)
        _events(ax)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=9, ncol=3, loc="lower center")
    fig.suptitle("Market-share concentration of U.S. FCMs (monthly)", x=0.01, ha="left", fontsize=12)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_window_metric(topo: pd.DataFrame, metric: str, title: str, ylabel: str, path: Path, value_type: str = "Absolute Value") -> None:
    sub = topo[topo["value_type"] == value_type]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for seg, g in sub.groupby("segment", sort=False):
        c = SEGMENT_COLORS[seg]
        ax.plot(g["window_end"], g[metric], color=c, lw=2, ls=SEGMENT_STYLES[seg], label=SEGMENT_LABELS[seg])
        _label_end(ax, g["window_end"], g[metric], seg, c)
    _style(ax)
    _events(ax)
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.set_xlabel("window end (36-month rolling windows)", color=MUTED, fontsize=9)
    ax.set_title(title, loc="left", fontsize=11, color=TEXT, pad=14)
    ax.legend(frameon=False, fontsize=8, loc="best")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_rank_correlation(rc: pd.DataFrame, nonoverlap_labels: set[str], path: Path, centrality: str = "Degree Centrality") -> None:
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for seg, g in rc.groupby("segment", sort=False):
        c = SEGMENT_COLORS[seg]
        end = pd.to_datetime(g["window"].str.split("..", regex=False).str[1] + "-01")
        ax.plot(end, g[f"rho {centrality}"], color=c, lw=1.6, ls=SEGMENT_STYLES[seg], label=SEGMENT_LABELS[seg])
        m = g["window"].isin(nonoverlap_labels).to_numpy()
        ax.scatter(end[m], g.loc[m, f"rho {centrality}"], s=36, color=c, edgecolor="white", linewidth=1.5, zorder=3)
    ax.axhline(0, color="#9e9e9e", lw=1)
    _style(ax)
    _events(ax)
    ax.set_ylabel("Spearman rho", color=MUTED, fontsize=9)
    ax.set_xlabel("window end; dots mark non-overlapping windows used for tests", color=MUTED, fontsize=9)
    ax.set_title(f"Within-window rank correlation: mean market share vs {centrality.lower()}", loc="left", fontsize=11, color=TEXT, pad=14)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.32))
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_mst(tree: nx.Graph, shares: pd.Series, names: pd.Series, title: str, path: Path, n_labels: int = 5, seed: int = 3) -> None:
    fig, ax = plt.subplots(figsize=(8, 7))
    pos = nx.kamada_kawai_layout(tree)
    s = shares.reindex(list(tree.nodes())).fillna(0).to_numpy()
    size = 15 + 600 * s / max(s.max(), 1e-12)  # area proportional to share
    deg = dict(tree.degree())
    top = sorted(deg, key=deg.get, reverse=True)[:n_labels]
    nx.draw_networkx_edges(tree, pos, ax=ax, edge_color="#bdbdbd", width=1.2)
    nx.draw_networkx_nodes(tree, pos, ax=ax, node_size=size, node_color="#257de0", alpha=0.9, edgecolors="white", linewidths=1.0)
    nx.draw_networkx_nodes(
        tree,
        pos,
        nodelist=top,
        ax=ax,
        node_size=size[[list(tree.nodes()).index(v) for v in top]],
        node_color="#257de0",
        edgecolors=TEXT,
        linewidths=1.6,
    )
    for v in top:
        label = str(names.get(v, v))[:28]
        ax.annotate(
            f"{label} (degree {deg[v]})",
            pos[v],
            xytext=(7, 7),
            textcoords="offset points",
            fontsize=8,
            color=TEXT,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8),
        )
    ax.set_title(title, loc="left", fontsize=11, color=TEXT)
    ax.text(
        0.0,
        -0.02,
        "node area proportional to mean market share in the window; outlined nodes have the highest degree",
        transform=ax.transAxes,
        fontsize=8,
        color=MUTED,
    )
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_null_bands(null_df: pd.DataFrame, segment: str, path: Path, statistic: str = "degree_centralization") -> None:
    """Observed statistic against the 5-95% band of two nulls, one panel per spec."""
    sub = null_df[(null_df["segment"] == segment) & (null_df["statistic"] == statistic)]
    specs = list(dict.fromkeys(sub["spec"]))
    fig, axes = plt.subplots(1, len(specs), figsize=(6.5 * len(specs), 3.8), sharey=True, squeeze=False)
    bands = {"permute": ("#bdbdbd", "no cross-correlation (permutation)"), "one_factor": ("#f47230", "one common factor only")}
    for ax, spec in zip(axes[0], specs, strict=True):
        g = sub[sub["spec"] == spec]
        for m, (c, lab) in bands.items():
            h = g[g["method"] == m].sort_values("window_end")
            if len(h):
                ax.fill_between(
                    pd.to_datetime(h["window_end"]), h["null_q05"], h["null_q95"], color=c, alpha=0.35, lw=0, label=f"null 5-95%: {lab}"
                )
        obs = g.drop_duplicates("window").sort_values("window_end")
        ax.plot(pd.to_datetime(obs["window_end"]), obs["observed"], color="#257de0", lw=2, label="observed")
        ax.set_title(f"{spec.replace('_', ' ')} correlations", loc="left", fontsize=10, color=TEXT, pad=16)
        _style(ax)
        _events(ax)
        ax.set_xlabel("window end", color=MUTED, fontsize=9)
    axes[0][0].set_ylabel(statistic.replace("_", " "), color=MUTED, fontsize=9)
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=8, ncol=3, loc="lower center")
    fig.suptitle(f"Segment {segment}: observed MST {statistic.replace('_', ' ')} vs null models", x=0.01, ha="left", fontsize=12)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(path, dpi=160)
    plt.close(fig)

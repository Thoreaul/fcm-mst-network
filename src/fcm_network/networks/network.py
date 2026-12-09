"""Correlation networks and minimum spanning trees for one rolling window.

Pipeline for a (window, segment, value type) triple:

1. Slice the dates x FCMs growth matrix to the window.
2. Keep FCMs with at least ``min_obs`` non-missing growth rates and, if
   required, a non-missing growth rate in the window's last month.
3. Pearson correlations on pairwise-complete observations, requiring at least
   ``min_overlap`` common months (otherwise the pair has no edge).
4. Mantegna distance ``d_ij = sqrt(2 (1 - rho_ij))``, a metric on the
   standardized series (it is the Euclidean distance between them, scaled).
5. Build the graph **only from pairs with a defined distance**. If that graph
   is disconnected the MST is taken on its largest connected component and the
   dropped FCMs are recorded. (Filling undefined distances with +inf, as the
   exploratory notebook did, makes every graph trivially "connected" and lets
   an undefined pair enter the tree when nothing else connects two parts.)
6. Kruskal minimum spanning tree.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import networkx as nx
import numpy as np
import pandas as pd

from fcm_network.config import Config
from fcm_network.data.windows import Window
from fcm_network.networks.fastnet import remove_market_mode


@dataclass
class WindowNetwork:
    window: Window
    segment: str
    value_type: str
    spec: str
    tree: nx.Graph
    n_candidates: int  # FCMs with any data in the window
    n_after_filters: int  # after min_obs / alive-at-end filters
    n_missing_pairs: int  # pairs with < min_overlap common months
    dropped_isolated: list[int] = field(default_factory=list)
    dropped_disconnected: list[int] = field(default_factory=list)

    @property
    def n_nodes(self) -> int:
        return self.tree.number_of_nodes()

    @property
    def key(self) -> tuple[str, str, str, str]:
        return (self.window.label, self.segment, self.value_type, self.spec)


def filter_nodes(growth: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Apply the min-observation and alive-at-end filters to a window slice."""
    counts = growth.notna().sum(axis=0)
    keep = counts >= cfg.min_obs
    if cfg.require_alive_at_end:
        keep &= growth.iloc[-1].notna()
    return growth.loc[:, keep]


def correlation_matrix(growth: pd.DataFrame, min_overlap: int, method: str = "pearson") -> pd.DataFrame:
    """Pairwise-complete correlations (NaN if overlap < min_overlap).

    ``method="spearman"`` ranks each FCM's observed months within the window and
    takes pairwise-complete Pearson correlations of the ranks. This equals the
    Spearman coefficient whenever the two FCMs are observed in the same months
    (almost every pair after the window filters), and the null models and the
    bootstrap use exactly the same estimator.
    """
    if method == "spearman":
        growth = growth.rank()
    elif method != "pearson":
        raise ValueError(f"unknown correlation method {method!r}")
    corr = growth.corr(method="pearson", min_periods=min_overlap)
    # A constant series over the overlap gives NaN, which is the right answer.
    return corr.clip(lower=-1.0, upper=1.0)


def mantegna_distance(corr: pd.DataFrame) -> pd.DataFrame:
    """d_ij = sqrt(2 (1 - rho_ij)), in [0, 2]."""
    arr = np.sqrt(2.0 * (1.0 - corr.to_numpy(dtype=float, copy=True)))
    np.fill_diagonal(arr, 0.0)
    return pd.DataFrame(arr, index=corr.index, columns=corr.columns)


def distance_graph(dist: pd.DataFrame) -> nx.Graph:
    """Weighted graph with one edge per pair whose distance is finite."""
    g = nx.Graph()
    g.add_nodes_from(dist.index)
    vals = dist.values
    ids = list(dist.index)
    iu, ju = np.triu_indices(len(ids), k=1)
    w = vals[iu, ju]
    ok = np.isfinite(w)
    g.add_weighted_edges_from((ids[i], ids[j], float(x)) for i, j, x in zip(iu[ok], ju[ok], w[ok], strict=True))
    return g


def build_window_network(
    wide: pd.DataFrame,
    window: Window,
    segment: str,
    value_type: str,
    cfg: Config,
    spec: str = "raw",
) -> WindowNetwork:
    sl = wide.loc[window.start : window.end]
    present = sl.columns[sl.notna().any(axis=0)]
    sl = sl[present]
    filt = filter_nodes(sl, cfg)
    if spec == "market_residual":
        filt = pd.DataFrame(remove_market_mode(filt.to_numpy(float)), index=filt.index, columns=filt.columns)
    elif spec != "raw":
        raise ValueError(f"unknown network spec {spec!r}")

    corr = correlation_matrix(filt, cfg.min_overlap, cfg.corr_method)
    off = corr.where(~np.eye(len(corr), dtype=bool))
    isolated = off.index[off.isna().all(axis=1)].tolist()
    corr = corr.drop(index=isolated, columns=isolated)

    n = len(corr)
    n_missing = int(np.isnan(corr.values[np.triu_indices(n, k=1)]).sum()) if n > 1 else 0

    g = distance_graph(mantegna_distance(corr))
    dropped_disc: list[int] = []
    if g.number_of_nodes() > 0 and not nx.is_connected(g):
        comps = sorted(nx.connected_components(g), key=len, reverse=True)
        dropped_disc = sorted(int(v) for c in comps[1:] for v in c)
        g = g.subgraph(comps[0]).copy()

    tree = nx.minimum_spanning_tree(g, weight="weight", algorithm="kruskal")
    return WindowNetwork(
        window=window,
        segment=segment,
        value_type=value_type,
        spec=spec,
        tree=tree,
        n_candidates=len(present),
        n_after_filters=filt.shape[1],
        n_missing_pairs=n_missing,
        dropped_isolated=[int(v) for v in isolated],
        dropped_disconnected=dropped_disc,
    )


def tree_edges(net: WindowNetwork) -> pd.DataFrame:
    """Edge list of an MST with its distance and implied correlation."""
    rows = [(u, v, d["weight"], 1.0 - d["weight"] ** 2 / 2.0) for u, v, d in net.tree.edges(data=True)]
    df = pd.DataFrame(rows, columns=["u", "v", "distance", "correlation"])
    df.insert(0, "spec", net.spec)
    df.insert(0, "value_type", net.value_type)
    df.insert(0, "segment", net.segment)
    df.insert(0, "window", net.window.label)
    return df

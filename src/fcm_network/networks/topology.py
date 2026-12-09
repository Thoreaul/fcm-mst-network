"""Graph-level concentration of an MST.

Each index is scaled so that, among trees with the same number of nodes n,
the **star** (one hub linked to everyone) scores 1, and the **path** (a chain)
is the least centralized tree. For the spectral and Laplacian-energy indices,
whose path values are far from 0, we also report a version rescaled so that the
path scores exactly 0. This
makes values comparable across windows even though n falls from about 84 to
about 44 over the sample; the exploratory notebook's versions were scaled by
factors that depend on n (see docs/methodology.md).

Derivations (T a tree on n >= 3 nodes, d_i degrees, sum_i d_i = 2(n-1)):

* Freeman degree centralization
      C_D = sum_i (d_max - d_i) / ((n-1)(n-2)) = (n d_max - 2(n-1)) / ((n-1)(n-2)).
  Star: d_max = n-1 gives 1. Path: d_max = 2 gives 2/((n-1)(n-2)), about 0.
  So on a tree C_D depends only on (d_max, n): roughly (d_max - 2)/n.
* Freeman betweenness centralization, with normalised betweenness b_i in [0,1]:
      C_B = sum_i (b_max - b_i) / (n-1).  Star: 1. (Path: > 0.)
* Freeman closeness centralization, with normalised closeness c_i = (n-1)/sum_j dist(i,j):
      C_C = sum_i (c_max - c_i) / ((n-1)(n-2)/(2n-3)).
  Star: centre c = 1, leaves c = (n-1)/(2n-3), giving 1.
* Spectral radius lambda_1 of the adjacency matrix. Over trees on n nodes it is
  maximised by the star (sqrt(n-1)) and minimised by the path (2 cos(pi/(n+1))).
* Laplacian energy E_L = sum_k mu_k^2 = sum_i d_i^2 + 2(n-1).
  Path: 6n - 8. Star: (n-1)(n+2). It is increasing in sum d_i^2, i.e. in degree dispersion.
"""

from __future__ import annotations

import math

import networkx as nx
import numpy as np
import pandas as pd

from fcm_network.networks.centrality import tree_spectrum


def _scale(x: float, lo: float, hi: float) -> float:
    return (x - lo) / (hi - lo) if hi > lo else float("nan")


def freeman_degree(degrees: np.ndarray) -> float:
    n = len(degrees)
    if n < 3:
        return float("nan")
    return float((degrees.max() - degrees).sum() / ((n - 1) * (n - 2)))


def freeman_betweenness(b_norm: np.ndarray) -> float:
    n = len(b_norm)
    if n < 3:
        return float("nan")
    return float((b_norm.max() - b_norm).sum() / (n - 1))


def freeman_closeness(c_norm: np.ndarray) -> float:
    n = len(c_norm)
    if n < 3:
        return float("nan")
    return float((c_norm.max() - c_norm).sum() / ((n - 1) * (n - 2) / (2 * n - 3)))


def spectral_bounds(n: int) -> tuple[float, float]:
    """(path, star) spectral radius for trees on n nodes."""
    return 2.0 * math.cos(math.pi / (n + 1)), math.sqrt(n - 1)


def laplacian_energy_bounds(n: int) -> tuple[float, float]:
    """(path, star) Laplacian energy for trees on n nodes."""
    return 6.0 * n - 8.0, (n - 1.0) * (n + 2.0)


def tree_topology(tree: nx.Graph, centralities: pd.DataFrame | None = None) -> dict:
    """Graph-level summary of one MST."""
    n = tree.number_of_nodes()
    out: dict = {"n_nodes": n, "n_edges": tree.number_of_edges()}
    if n < 3:
        return out
    if not nx.is_tree(tree):
        raise ValueError("expected a tree")

    if centralities is None:
        from fcm_network.networks.centrality import node_centralities

        centralities = node_centralities(tree)
    deg = centralities["degree"].to_numpy(float)

    weights = [d["weight"] for *_, d in tree.edges(data=True) if "weight" in d]
    # Normalised tree length (Onnela et al., 2003): mean Mantegna distance of
    # the MST edges; it falls when the FCMs move more closely together.
    out["tree_length"] = float(np.mean(weights)) if len(weights) == n - 1 else float("nan")
    out["max_degree"] = int(deg.max())
    out["mean_degree"] = float(deg.mean())
    out["leaf_share"] = float((deg == 1).mean())
    out["diameter"] = nx.diameter(tree)
    out["avg_path_length"] = nx.average_shortest_path_length(tree)

    hub = centralities.sort_values(["degree", "Betweenness Centrality"], ascending=False).iloc[0]
    out["hub_id"] = int(hub["ID_For"])
    out["hub_degree"] = int(hub["degree"])

    out["degree_centralization"] = freeman_degree(deg)
    out["betweenness_centralization"] = freeman_betweenness(centralities["Betweenness Centrality"].to_numpy(float))
    out["closeness_centralization"] = freeman_closeness(centralities["Closeness Centrality"].to_numpy(float))
    out["mean_closeness"] = float(centralities["Closeness Centrality"].mean())

    adj_eigs, lap_eigs = tree_spectrum(tree)
    lam1 = float(adj_eigs[-1])
    p_lo, p_hi = spectral_bounds(n)
    out["spectral_radius"] = lam1
    out["spectral_ratio_star"] = lam1 / p_hi
    out["spectral_centralization"] = _scale(lam1, p_lo, p_hi)

    energy = float(np.sum(lap_eigs**2))
    e_lo, e_hi = laplacian_energy_bounds(n)
    out["laplacian_energy"] = energy
    out["laplacian_energy_centralization"] = _scale(energy, e_lo, e_hi)
    out["algebraic_connectivity"] = float(lap_eigs[1])
    return out

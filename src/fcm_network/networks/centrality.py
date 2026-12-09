"""Node-level centralities on an MST.

All measures are topological (edge weights ignored): once the MST has been
extracted, the question is how the tree is organised, and on a tree the
weighted and unweighted shortest paths coincide as paths anyway.
"""

from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd


def laplacian_centrality(g: nx.Graph, normalized: bool = True) -> dict:
    """Laplacian centrality of Qi et al. (2012) for an unweighted graph.

    The Laplacian energy of a graph is ``E_L(G) = sum_k lambda_k^2 =
    sum_i d_i^2 + sum_i d_i`` (trace of ``L^2``). Removing node ``v`` lowers it by

        Delta E_L(v) = d_v^2 + d_v + 2 * sum_{u in N(v)} d_u,

    which is the centrality used here. With ``normalized=True`` the values are
    divided by their maximum, so the most central node has value 1. The test
    suite checks this closed form against networkx's eigenvalue-based
    implementation.
    """
    deg = dict(g.degree())
    raw = {v: deg[v] ** 2 + deg[v] + 2 * sum(deg[u] for u in g.neighbors(v)) for v in g}
    if not normalized or not raw:
        return raw
    m = max(raw.values())
    return {v: x / m for v, x in raw.items()} if m > 0 else raw


def node_centralities(tree: nx.Graph) -> pd.DataFrame:
    """Degree, betweenness, closeness, eigenvector and Laplacian centrality.

    Degree, betweenness and closeness use networkx's standard normalisation
    (each lies in [0, 1] and equals 1 for the centre of a star). Eigenvector
    centrality is the unit-norm Perron vector of the adjacency matrix, computed
    by a dense eigensolver: a tree is bipartite, so its adjacency matrix has
    eigenvalues +lambda_1 and -lambda_1 of equal modulus, and plain power
    iteration does not converge.
    """
    n = tree.number_of_nodes()
    cols = [
        "ID_For",
        "degree",
        "Degree Centrality",
        "Betweenness Centrality",
        "Closeness Centrality",
        "Eigenvector Centrality",
        "Laplacian Centrality",
    ]
    if n == 0:
        return pd.DataFrame(columns=cols)
    nodes = list(tree.nodes())
    deg = dict(tree.degree())
    dc = nx.degree_centrality(tree) if n > 1 else {v: 0.0 for v in nodes}
    bc = nx.betweenness_centrality(tree, normalized=True)
    cc = nx.closeness_centrality(tree)
    if n > 1:
        ec = nx.eigenvector_centrality_numpy(tree)
    else:
        ec = {nodes[0]: 1.0}
    lc = laplacian_centrality(tree)
    return pd.DataFrame(
        {
            "ID_For": nodes,
            "degree": [deg[v] for v in nodes],
            "Degree Centrality": [dc[v] for v in nodes],
            "Betweenness Centrality": [bc[v] for v in nodes],
            "Closeness Centrality": [cc[v] for v in nodes],
            "Eigenvector Centrality": [abs(ec[v]) for v in nodes],
            "Laplacian Centrality": [lc[v] for v in nodes],
        }
    )[cols]


CENTRALITY_COLUMNS = [
    "Degree Centrality",
    "Betweenness Centrality",
    "Closeness Centrality",
    "Eigenvector Centrality",
    "Laplacian Centrality",
]


def tree_spectrum(tree: nx.Graph) -> tuple[np.ndarray, np.ndarray]:
    """Eigenvalues of the adjacency and Laplacian matrices (ascending)."""
    a = nx.to_numpy_array(tree, weight=None)
    lap = np.diag(a.sum(axis=1)) - a
    return np.linalg.eigvalsh(a), np.linalg.eigvalsh(lap)

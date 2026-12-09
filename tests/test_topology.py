import math

import networkx as nx
import numpy as np
import pytest
from conftest import random_tree

from fcm_network.networks.centrality import laplacian_centrality, node_centralities, tree_spectrum
from fcm_network.networks.topology import laplacian_energy_bounds, spectral_bounds, tree_topology

CENTRALIZATIONS = [
    "degree_centralization",
    "betweenness_centralization",
    "closeness_centralization",
    "spectral_centralization",
    "laplacian_energy_centralization",
]


@pytest.mark.parametrize("n", [4, 7, 20, 60])
def test_star_scores_one(n):
    t = tree_topology(nx.star_graph(n - 1))
    for k in CENTRALIZATIONS:
        assert t[k] == pytest.approx(1.0), k
    assert t["spectral_ratio_star"] == pytest.approx(1.0)


@pytest.mark.parametrize("n", [4, 7, 20, 60])
def test_path_scores_zero_where_defined(n):
    t = tree_topology(nx.path_graph(n))
    # The path is the least centralized tree; its Freeman degree index is
    # 2 / ((n-1)(n-2)) (the two leaves sit one below d_max = 2), not exactly 0.
    assert t["degree_centralization"] == pytest.approx(2 / ((n - 1) * (n - 2)))
    assert t["spectral_centralization"] == pytest.approx(0.0, abs=1e-12)
    assert t["laplacian_energy_centralization"] == pytest.approx(0.0, abs=1e-12)
    assert t["diameter"] == n - 1


@pytest.mark.parametrize("seed", range(25))
def test_random_trees_lie_between_path_and_star(seed):
    n = 5 + seed * 3
    t = tree_topology(random_tree(n, seed))
    for k in CENTRALIZATIONS:
        assert -1e-12 <= t[k] <= 1 + 1e-12, (k, t[k])


@pytest.mark.parametrize("seed", range(10))
def test_degree_centralization_closed_form(seed):
    n = 10 + seed
    tree = random_tree(n, seed)
    d_max = max(d for _, d in tree.degree())
    expected = (n * d_max - 2 * (n - 1)) / ((n - 1) * (n - 2))
    assert tree_topology(tree)["degree_centralization"] == pytest.approx(expected)


@pytest.mark.parametrize("seed", range(10))
def test_laplacian_energy_equals_degree_identity(seed):
    tree = random_tree(12 + seed, seed)
    deg = np.array([d for _, d in tree.degree()], float)
    _, mu = tree_spectrum(tree)
    assert np.sum(mu**2) == pytest.approx(np.sum(deg**2) + deg.sum())


@pytest.mark.parametrize("n", [4, 9, 30])
def test_bounds(n):
    lo, hi = spectral_bounds(n)
    assert np.linalg.eigvalsh(nx.to_numpy_array(nx.path_graph(n)))[-1] == pytest.approx(lo)
    assert hi == pytest.approx(math.sqrt(n - 1))
    e_lo, e_hi = laplacian_energy_bounds(n)
    assert np.sum(tree_spectrum(nx.path_graph(n))[1] ** 2) == pytest.approx(e_lo)
    assert np.sum(tree_spectrum(nx.star_graph(n - 1))[1] ** 2) == pytest.approx(e_hi)


@pytest.mark.parametrize("seed", range(10))
def test_laplacian_centrality_matches_networkx(seed):
    tree = random_tree(15 + seed, seed)
    ours = laplacian_centrality(tree, normalized=False)
    ref = nx.laplacian_centrality(tree, normalized=False, weight=None)
    for v in tree:
        assert ours[v] == pytest.approx(ref[v])


def test_eigenvector_centrality_on_bipartite_tree():
    # Power iteration oscillates on bipartite graphs; the dense solver must not.
    tree = nx.path_graph(5)
    ec = node_centralities(tree).set_index("ID_For")["Eigenvector Centrality"]
    assert np.linalg.norm(ec) == pytest.approx(1.0)
    assert ec.idxmax() == 2
    assert ec[0] == pytest.approx(ec[4]) and ec[1] == pytest.approx(ec[3])


def test_star_node_centralities():
    c = node_centralities(nx.star_graph(9)).set_index("ID_For")
    assert c.loc[0, "Degree Centrality"] == 1.0
    assert c.loc[0, "Betweenness Centrality"] == 1.0
    assert c.loc[0, "Closeness Centrality"] == 1.0
    assert c.loc[0, "Laplacian Centrality"] == 1.0
    assert (c.loc[1:, "degree"] == 1).all()


def test_small_trees_return_nan_or_counts():
    t = tree_topology(nx.path_graph(2))
    assert t == {"n_nodes": 2, "n_edges": 1}

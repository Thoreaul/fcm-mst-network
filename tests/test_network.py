import networkx as nx
import numpy as np
import pandas as pd
import pytest
from scipy.sparse.csgraph import minimum_spanning_tree as scipy_mst

from fcm_network.config import Config
from fcm_network.data.windows import Window, non_overlapping, rolling_windows
from fcm_network.networks.network import (
    build_window_network,
    correlation_matrix,
    filter_nodes,
    mantegna_distance,
)


def test_window_count_matches_original_study():
    ws = rolling_windows("2002-04-01", "2025-12-01", 36, 1)
    assert len(ws) == 250
    assert ws[0].label == "2002-04..2005-03"
    assert ws[-1].label == "2023-01..2025-12"
    assert all(w.n_months == 36 for w in ws)


def test_non_overlapping_windows():
    ws = rolling_windows("2002-04-01", "2025-12-01", 36, 1)
    no = non_overlapping(ws)
    assert len(no) == 7
    assert all(b.start > a.end for a, b in zip(no[:-1], no[1:], strict=True))


def test_mantegna_distance_is_metric():
    rng = np.random.default_rng(0)
    x = pd.DataFrame(rng.normal(size=(60, 12)))
    d = mantegna_distance(x.corr()).to_numpy()
    assert np.allclose(np.diag(d), 0) and np.allclose(d, d.T)
    assert (d >= 0).all() and (d <= 2 + 1e-12).all()
    n = len(d)
    for i in range(n):
        for j in range(n):
            assert (d[i, j] <= d[i, :] + d[:, j] + 1e-12).all()


def test_mantegna_extremes():
    c = pd.DataFrame([[1.0, 1.0, -1.0], [1.0, 1.0, -1.0], [-1.0, -1.0, 1.0]])
    d = mantegna_distance(c)
    assert d.iloc[0, 1] == 0.0 and d.iloc[0, 2] == pytest.approx(2.0)


def test_filters_count_non_missing_observations():
    idx = pd.date_range("2020-01-01", periods=30, freq="MS")
    g = pd.DataFrame(np.ones((30, 3)), index=idx, columns=[1, 2, 3])
    g.iloc[:10, 0] = np.nan  # 20 non-missing rows -> fails min_obs=24
    g.iloc[-1, 1] = np.nan  # not alive at the end
    kept = filter_nodes(g, Config(min_obs=24))
    assert list(kept.columns) == [3]
    kept = filter_nodes(g, Config(min_obs=24, require_alive_at_end=False))
    assert list(kept.columns) == [2, 3]


def test_min_overlap():
    idx = pd.date_range("2020-01-01", periods=30, freq="MS")
    rng = np.random.default_rng(1)
    g = pd.DataFrame(rng.normal(size=(30, 2)), index=idx)
    g.iloc[:20, 0] = np.nan
    assert np.isnan(correlation_matrix(g, 12).iloc[0, 1])
    assert np.isfinite(correlation_matrix(g, 10).iloc[0, 1])


def _wide(rng, n_months=36, n=8):
    idx = pd.date_range("2020-01-01", periods=n_months, freq="MS")
    f = rng.normal(size=n_months)
    data = {i: 0.7 * f + rng.normal(size=n_months) for i in range(1, n + 1)}
    return pd.DataFrame(data, index=idx)


def test_mst_matches_scipy_total_weight():
    rng = np.random.default_rng(2)
    wide = _wide(rng, n=15)
    w = Window(wide.index[0], wide.index[-1])
    net = build_window_network(wide, w, "O", "Absolute Value", Config(corr_method="pearson"))
    assert nx.is_tree(net.tree) and net.n_nodes == 15
    dist = mantegna_distance(wide.corr()).to_numpy()
    ref = scipy_mst(np.triu(dist)).sum()
    ours = sum(d["weight"] for *_, d in net.tree.edges(data=True))
    assert ours == pytest.approx(ref)


def test_undefined_pairs_never_enter_the_tree():
    rng = np.random.default_rng(3)
    wide = _wide(rng, n=6)
    # FCM 1 reports in months 0-19, FCM 2 in months 14-35: 6 common months,
    # below min_overlap, so the pair has no distance and no edge.
    wide.iloc[20:, 0] = np.nan
    wide.iloc[:14, 1] = np.nan
    cfg = Config(min_obs=15, require_alive_at_end=False)
    w = Window(wide.index[0], wide.index[-1])
    net = build_window_network(wide, w, "O", "Absolute Value", cfg)
    assert net.n_missing_pairs == 1
    assert net.dropped_isolated == [] and set(net.tree.nodes()) == set(range(1, 7))
    assert not net.tree.has_edge(1, 2)


def test_disconnected_distance_graph_keeps_largest_component():
    rng = np.random.default_rng(4)
    wide = _wide(rng, n=6)
    # FCM 6 only reports in the first half, FCM 5 only in the second half,
    # so (5, 6) lacks overlap; making 6 overlap nobody isolates it entirely.
    wide.iloc[18:, 5] = np.nan
    cfg = Config(min_obs=12, require_alive_at_end=False, min_overlap=12)
    for c in range(5):
        wide.iloc[:18, c] = np.nan
    w = Window(wide.index[0], wide.index[-1])
    net = build_window_network(wide, w, "O", "Absolute Value", cfg)
    assert 6 in net.dropped_isolated
    assert nx.is_tree(net.tree) and 6 not in net.tree


def test_block_structure_recovered():
    """Two independent groups should be joined by exactly one MST edge."""
    rng = np.random.default_rng(5)
    idx = pd.date_range("2020-01-01", periods=36, freq="MS")
    fa, fb = rng.normal(size=36), rng.normal(size=36)
    cols = {i: fa + 0.3 * rng.normal(size=36) for i in range(1, 6)}
    cols.update({i: fb + 0.3 * rng.normal(size=36) for i in range(6, 11)})
    wide = pd.DataFrame(cols, index=idx)
    net = build_window_network(wide, Window(idx[0], idx[-1]), "O", "Absolute Value", Config())
    cross = [(u, v) for u, v in net.tree.edges() if (u <= 5) != (v <= 5)]
    assert len(cross) == 1


def test_spearman_network_matches_rank_correlation():
    rng = np.random.default_rng(6)
    wide = _wide(rng, n=12)
    w = Window(wide.index[0], wide.index[-1])
    net = build_window_network(wide, w, "O", "Absolute Value", Config(corr_method="spearman"))
    dist = mantegna_distance(wide.corr(method="spearman")).to_numpy()
    ref = scipy_mst(np.triu(dist)).sum()
    assert sum(d["weight"] for *_, d in net.tree.edges(data=True)) == pytest.approx(ref)


def test_spearman_is_robust_to_one_extreme_month():
    """One huge common month makes Pearson near 1; Spearman barely moves."""
    rng = np.random.default_rng(7)
    x = pd.DataFrame(rng.normal(size=(24, 2)))
    base_s = correlation_matrix(x, 12, "spearman").iloc[0, 1]
    x.iloc[5] = [40.0, 25.0]  # one extreme month in both series
    pear = correlation_matrix(x, 12, "pearson").iloc[0, 1]
    spear = correlation_matrix(x, 12, "spearman").iloc[0, 1]
    assert pear > 0.9
    # a single month moves a rank correlation by at most about 3 / (T - 1) (both ends move)
    assert abs(spear - base_s) <= 2 * 3 / 23 + 1e-9

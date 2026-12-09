import networkx as nx
import numpy as np
import pandas as pd
import pytest

from fcm_network.networks.fastnet import critical_r, mst_edges, pairwise_corr, remove_market_mode, tree_stats
from fcm_network.networks.network import mantegna_distance
from fcm_network.networks.topology import tree_topology
from fcm_network.networks.validation import (
    ValidationSettings,
    block_bootstrap_rows,
    bootstrap_support,
    fit_one_factor,
    null_tests,
    surrogate,
)


def _with_gaps(x, rng, frac=0.15):
    x = x.copy()
    x[rng.random(x.shape) < frac] = np.nan
    return x


def _hub_data(rng, T=36, n=30, strength=1.0):
    """One hub FCM whose own shock drives every other FCM: a star-shaped MST."""
    hub = rng.standard_normal(T)
    x = strength * hub[:, None] + rng.standard_normal((T, n))
    x[:, 0] = hub
    return x


def _factor_data(rng, T=36, n=30):
    """A single common factor and nothing else."""
    f = rng.standard_normal(T)
    b = rng.uniform(0.5, 1.5, n)
    return np.outer(f, b) + rng.standard_normal((T, n))


# ----------------------------------------------------------------- fast core


@pytest.mark.parametrize("seed", range(5))
def test_pairwise_corr_matches_pandas(seed):
    rng = np.random.default_rng(seed)
    x = _with_gaps(_factor_data(rng), rng, 0.3)
    ours, overlap = pairwise_corr(x, 12)
    ref = pd.DataFrame(x).corr(min_periods=12).to_numpy()
    np.testing.assert_allclose(ours, ref, atol=1e-12, equal_nan=True)
    assert (overlap == np.isfinite(x).astype(int).T @ np.isfinite(x).astype(int)).all()


@pytest.mark.parametrize("seed", range(5))
def test_fast_mst_matches_networkx(seed):
    rng = np.random.default_rng(seed)
    corr, _ = pairwise_corr(_factor_data(rng, n=25), 12)
    nodes, u, v, w = mst_edges(corr)
    g = nx.Graph()
    d = mantegna_distance(pd.DataFrame(corr)).to_numpy()
    for i in range(25):
        for j in range(i + 1, 25):
            g.add_edge(i, j, weight=d[i, j])
    t = nx.minimum_spanning_tree(g)
    assert {frozenset(e) for e in t.edges()} == {frozenset((a, b)) for a, b in zip(u, v, strict=True)}
    topo = tree_topology(t)
    st = tree_stats(len(nodes), u, v, w)
    for k in ("degree_centralization", "spectral_centralization", "laplacian_energy_centralization", "tree_length"):
        assert st[k] == pytest.approx(topo[k])


def test_mst_edges_largest_component_only():
    corr = np.full((6, 6), np.nan)
    np.fill_diagonal(corr, 1.0)
    for i, j in [(0, 1), (1, 2), (0, 2), (3, 4)]:
        corr[i, j] = corr[j, i] = 0.5
    nodes, u, v, _ = mst_edges(corr)
    assert set(nodes) == {0, 1, 2} and len(u) == 2


def test_perfect_correlation_is_kept_as_an_edge():
    x = np.random.default_rng(0).standard_normal((30, 3))
    x[:, 1] = x[:, 0]
    nodes, u, v, w = mst_edges(pairwise_corr(x, 12)[0])
    assert frozenset((0, 1)) in {frozenset((a, b)) for a, b in zip(u, v, strict=True)}


def test_market_mode_removal_is_orthogonal_and_keeps_mask():
    rng = np.random.default_rng(1)
    x = _with_gaps(_factor_data(rng), rng)
    r = remove_market_mode(x)
    assert (np.isfinite(r) == np.isfinite(x)).all()
    obs = np.isfinite(x)
    s = np.where(obs, x, 0).sum(1, keepdims=True)
    c = obs.sum(1, keepdims=True)
    f = (s - np.where(obs, x, 0)) / (c - obs)
    for j in range(x.shape[1]):
        m = obs[:, j]
        fc = f[m, j] - f[m, j].mean()
        assert abs(np.dot(r[m, j], fc)) < 1e-8  # OLS residual is orthogonal to the regressor
        assert abs(r[m, j].mean()) < 1e-10


def test_market_mode_removal_kills_one_factor_correlation():
    rng = np.random.default_rng(2)
    x = _factor_data(rng, T=400, n=20)
    raw = pairwise_corr(x, 12)[0][np.triu_indices(20, 1)]
    res = pairwise_corr(remove_market_mode(x), 12)[0][np.triu_indices(20, 1)]
    assert raw.mean() > 0.3
    assert abs(res.mean()) < 0.1  # leave-one-out factor leaves a small negative bias of order 1/n


def test_critical_r():
    assert critical_r(36) == pytest.approx(0.3291, abs=1e-3)
    assert critical_r(24) == pytest.approx(0.4044, abs=1e-3)


# ----------------------------------------------------------------- surrogates


@pytest.mark.parametrize("method", ["permute", "cyclic", "one_factor"])
def test_surrogates_keep_missingness(method):
    rng = np.random.default_rng(3)
    x = _with_gaps(_factor_data(rng), rng)
    s = surrogate(x, method, rng)
    assert (np.isfinite(s) == np.isfinite(x)).all()
    if method != "one_factor":
        for j in range(x.shape[1]):
            a, b = x[:, j], s[:, j]
            assert np.allclose(np.sort(a[np.isfinite(a)]), np.sort(b[np.isfinite(b)]))


def test_cyclic_surrogate_is_a_rotation():
    rng = np.random.default_rng(4)
    x = rng.standard_normal((20, 1))
    s = surrogate(x, "cyclic", rng)[:, 0]
    shifts = [k for k in range(1, 20) if np.allclose(np.roll(x[:, 0], k), s)]
    assert len(shifts) == 1


def test_one_factor_fit_recovers_loadings():
    rng = np.random.default_rng(5)
    T, n = 2000, 10
    f = rng.standard_normal(T)
    b = np.linspace(0.5, 2.0, n)
    x = np.outer(f, b) + 0.5 * rng.standard_normal((T, n))
    _, a, bh, s, _ = fit_one_factor(x)
    # the cross-sectional mean is mean(b) * f + noise, so loadings are identified up to that scale
    np.testing.assert_allclose(bh / bh.mean(), b / b.mean(), rtol=0.05)
    assert np.allclose(a, 0, atol=0.1)


# ----------------------------------------------------------------- tests and bootstrap


def _p(rows, method, stat="degree_centralization"):
    return next(r["p_upper"] for r in rows if r["method"] == method and r["statistic"] == stat)


def test_monte_carlo_p_value_bounds():
    rng = np.random.default_rng(6)
    rows = null_tests(rng.standard_normal((36, 20)), "raw", None, ValidationSettings(null_reps=19), rng)
    for r in rows:
        assert 1 / 20 <= r["p_upper"] <= 1 and 1 / 20 <= r["p_lower"] <= 1


def test_hub_is_detected_against_every_null():
    rng = np.random.default_rng(7)
    x = _with_gaps(_hub_data(rng), rng, 0.05)
    s = ValidationSettings(null_reps=49)
    rows = null_tests(x, "raw", None, s, rng)
    assert _p(rows, "permute") <= 0.04
    assert _p(rows, "cyclic") <= 0.04


def test_pure_factor_is_not_significant_against_one_factor_null():
    """A star produced only by a common factor must not count as concentration."""
    rng = np.random.default_rng(8)
    pvals = []
    for _ in range(8):
        x = _factor_data(rng)
        rows = null_tests(x, "raw", None, ValidationSettings(null_methods=("one_factor",), null_reps=39), rng)
        pvals.append(_p(rows, "one_factor"))
    assert np.median(pvals) > 0.1


def test_pure_noise_is_not_significant_against_permutation():
    rng = np.random.default_rng(9)
    pvals = []
    for _ in range(10):
        rows = null_tests(rng.standard_normal((36, 30)), "raw", None, ValidationSettings(null_methods=("permute",), null_reps=39), rng)
        pvals.append(_p(rows, "permute"))
    assert 0.2 < np.mean(pvals) < 0.8  # roughly uniform under H0


def test_block_bootstrap_rows():
    rng = np.random.default_rng(10)
    rows = block_bootstrap_rows(36, 6, rng)
    assert len(rows) == 36 and rows.min() >= 0 and rows.max() < 36
    # consecutive months inside each block
    assert all(rows[i + 1] - rows[i] == 1 for i in range(0, 36, 6) for _ in [0] if i + 5 < 36 for i in range(i, i + 5))


def test_bootstrap_support_high_for_strong_pairs():
    rng = np.random.default_rng(11)
    T, k = 36, 5
    base = rng.standard_normal((T, k))
    x = np.repeat(base, 2, axis=1) + 0.1 * rng.standard_normal((T, 2 * k))  # five tight pairs
    summary, edges = bootstrap_support(x, "raw", ValidationSettings(bootstrap_reps=50), rng)
    pair_edges = [e for e in edges if e["u"] // 2 == e["v"] // 2]
    assert len(pair_edges) == k
    assert all(e["support"] > 0.9 for e in pair_edges)
    assert summary["share_edges_below_noise_floor"] < 0.5


def test_one_factor_bootstrap_draws_own_residuals():
    rng = np.random.default_rng(12)
    x = _with_gaps(_factor_data(rng), rng)
    f, a, b, s, resid = fit_one_factor(x)
    sim = surrogate(x, "one_factor", rng, (f, a, b, s, resid), noise="bootstrap")
    assert (np.isfinite(sim) == np.isfinite(x)).all()
    for j in range(x.shape[1]):
        rows = np.isfinite(x[:, j])
        e = sim[rows, j] - a[j] - b[j] * f[rows]
        assert np.isin(np.round(e, 10), np.round(resid[j], 10)).all()
        k = rows.sum()
        assert np.allclose(np.sort(resid[j]) / np.sqrt(k / (k - 2)), np.sort(x[rows, j] - a[j] - b[j] * f[rows]))


def test_one_factor_null_calibrated_under_heavy_tails():
    """Heavy-tailed one-factor data must not look like extra structure."""
    rng = np.random.default_rng(13)
    pvals = []
    for _ in range(8):
        T, n = 36, 30
        f = rng.standard_normal(T)
        x = np.outer(f, rng.uniform(0.5, 1.5, n)) + rng.standard_t(2.5, size=(T, n))
        s = ValidationSettings(null_methods=("one_factor",), null_reps=39, corr_method="spearman")
        pvals.append(_p(null_tests(x, "raw", None, s, rng), "one_factor"))
    assert np.median(pvals) > 0.1


def test_rank_columns_matches_pandas_rank():
    rng = np.random.default_rng(14)
    x = _with_gaps(rng.normal(size=(30, 8)), rng, 0.2)
    x[3, 0] = x[4, 0]  # a tie
    from fcm_network.networks.fastnet import rank_columns

    np.testing.assert_allclose(rank_columns(x), pd.DataFrame(x).rank().to_numpy(), equal_nan=True)

import numpy as np
import pytest

from fcm_network.groups import extensions as ne


def test_mp_edge_and_detectability():
    assert ne.mp_edge(1.0) == pytest.approx(4.0)
    x = np.random.default_rng(0).standard_normal((36, 48))
    lab = np.r_[np.ones(20), np.zeros(28)]
    d = ne.detectability(x, lab, 0.03)
    assert d["gamma"] == pytest.approx(48 / 36)
    assert d["theta"] == pytest.approx(20 * 0.03 / 0.97)
    assert d["ratio"] == pytest.approx(d["theta"] / np.sqrt(48 / 36))


def _blocks(load, n=40, T=200, seed=1):
    rng = np.random.default_rng(seed)
    lab = np.r_[np.ones(n // 2), np.zeros(n // 2)]
    x = rng.standard_normal((T, 1)) * 0.5 + rng.standard_normal((T, n))
    x[:, lab == 1] += load * rng.standard_normal((T, 1))
    x[:, lab == 0] += load * rng.standard_normal((T, 1))
    return x, lab


def test_spectral_split_strong_and_null():
    x, lab = _blocks(0.8)
    assert ne.spectral_ari(x, lab, x.shape[1] / x.shape[0]) == pytest.approx(1.0)
    x0, lab0 = _blocks(0.0, T=40)
    # below the edge nothing is kept: ARI 0 by definition
    assert ne.spectral_ari(x0, lab0, x0.shape[1] / x0.shape[0]) == pytest.approx(0.0, abs=0.2)


def test_partial_corr_of_a_chain():
    # x1 -> x2 -> x3: x1 and x3 are correlated but conditionally independent given x2
    rng = np.random.default_rng(2)
    a = rng.standard_normal(5000)
    b = a + rng.standard_normal(5000)
    c = b + rng.standard_normal(5000)
    r = ne.partial_corr(np.corrcoef(np.c_[a, b, c].T), delta=0.0)
    assert abs(r[0, 2]) < 0.05 and r[0, 1] > 0.4


def test_leadlag_and_arborescence_find_a_planted_lead():
    rng = np.random.default_rng(3)
    T, n = 400, 12
    lab = np.r_[np.ones(6), np.zeros(6)]
    f = rng.standard_normal(T + 1)
    x = rng.standard_normal((T, n))
    x[:, lab == 1] += 0.8 * f[1:, None]
    x[:, lab == 0] += 0.8 * f[:-1, None]  # non-banks follow the banks' factor a month later
    w = ne.leadlag(x)
    edges = ne.arborescence(w)
    assert len(edges) == n - 1
    # every non-bank's parent is a bank; banks get noise parents, which the weighting discounts
    assert all(lab[i] == 1 for i, j in edges if lab[j] == 0)
    assert ne.net_bank_lead(edges, lab, w) > 0.05


def test_net_bank_lead_counts():
    lab = np.array([1, 1, 0, 0], float)
    w = np.full((4, 4), 0.1)
    w[0, 2] = 0.5
    assert ne.net_bank_lead([(0, 2), (1, 3), (2, 0)], lab, w) == pytest.approx((0.5 + 0.1 - 0.1) / 3)


def test_granger_detects_planted_lag_and_not_otherwise():
    rng = np.random.default_rng(4)
    T = 280
    a = rng.standard_normal(T)
    b = rng.standard_normal(T)
    b[1:] += 0.5 * a[:-1]
    Y = np.c_[a, b]
    X = np.zeros((T, 1))
    assert ne.granger_shift(Y, X, 1, 1, [0])["p"] < 0.01
    assert ne.granger_shift(Y, X, 1, 0, [1])["p"] > 0.05


def test_gfevd_rows_and_connectedness():
    rng = np.random.default_rng(5)
    Y = rng.standard_normal((300, 3))
    coefs, sigma = ne.var_fit(Y, np.zeros((300, 1)), 1)
    th = ne.gfevd(coefs, sigma, 10)
    assert np.allclose(th.sum(axis=1), 1)
    c = ne.connectedness(th)
    assert 0 <= c["total"] <= 100 and abs(sum(c["net"])) < 1e-8


def test_arborescence_matches_networkx():
    nx = pytest.importorskip("networkx")
    rng = np.random.default_rng(6)
    for t in range(60):
        n = int(rng.integers(3, 25))
        w = rng.uniform(-0.5, 0.9, (n, n))
        if t % 3 == 0:
            w[rng.uniform(size=(n, n)) < 0.3] = np.nan
        np.fill_diagonal(w, np.nan)
        d = np.sqrt(2 * (1 - w))
        g = nx.DiGraph()
        g.add_nodes_from(range(n))
        for i in range(n):
            for j in range(n):
                if i != j and np.isfinite(d[i, j]):
                    g.add_edge(i, j, weight=2 - d[i, j])
        ref = nx.maximum_branching(g, attr="weight")
        mine = ne.arborescence(w)
        assert len(mine) == ref.number_of_edges()
        assert sum(d[i, j] for i, j in mine) == pytest.approx(sum(d[i, j] for i, j in ref.edges()))

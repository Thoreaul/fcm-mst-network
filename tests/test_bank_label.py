import numpy as np

from fcm_network.appendix import bank_label as bl


def test_pair_mean_counts_each_pair_once():
    c = np.array([[1, 0.2, 0.4], [0.2, 1, 0.6], [0.4, 0.6, 1]], float)
    a = np.array([True, True, False])
    b = np.array([False, False, True])
    assert abs(bl.pair_mean(c, a, a) - 0.2) < 1e-12
    assert abs(bl.pair_mean(c, a, b) - 0.5) < 1e-12


def test_g1_detects_gsib_block():
    bank = np.array([1, 1, 1, 1, 0, 0], float)
    gs = np.array([1, 1, 0, 0, np.nan, np.nan])
    c = np.full((6, 6), 0.1)
    c[np.ix_([0, 1], [0, 1])] = 0.5
    np.fill_diagonal(c, 1)
    assert bl.g1(c, bank, gs) > 0.3
    assert abs(bl.g2(c, bank, gs)) < 1e-12


def test_inject_only_targets():
    x = np.zeros((10, 4))
    y = bl.inject(x, np.array([True, False, True, False]), 1.0, np.random.default_rng(0))
    assert np.allclose(y[:, 1], 0) and not np.allclose(y[:, 0], 0)
    assert np.allclose(y[:, 0], y[:, 2])

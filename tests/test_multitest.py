import numpy as np

from fcm_network.stats.multitest import benjamini_hochberg, holm


def test_holm_known_values():
    p = [0.01, 0.04, 0.03, 0.005]
    assert np.allclose(holm(p), [0.03, 0.06, 0.06, 0.02])


def test_bh_known_values():
    p = [0.01, 0.04, 0.03, 0.005]
    assert np.allclose(benjamini_hochberg(p), [0.02, 0.04, 0.04, 0.02])


def test_adjusted_values_bounded_and_monotone():
    rng = np.random.default_rng(0)
    p = rng.uniform(size=50)
    for adj in (holm(p), benjamini_hochberg(p)):
        assert (adj >= p - 1e-12).all() and (adj <= 1).all()
        o = np.argsort(p)
        assert (np.diff(adj[o]) >= -1e-12).all()
    assert (holm(p) >= benjamini_hochberg(p) - 1e-12).all()

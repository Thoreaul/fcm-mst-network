import numpy as np
import pytest
from sklearn.metrics import adjusted_rand_score

from fcm_network.mechanism import purging as mm
from fcm_network.stats.multitest import calibrated_pooled_p, pooled_power


def test_assortativity_extremes():
    lab = np.array([0, 0, 1, 1], float)
    # edges only within groups plus one bridge: positive
    u, v = np.array([0, 2, 1]), np.array([1, 3, 2])
    assert mm.assortativity(u, v, lab) > 0
    # edges only across groups: -1
    u, v = np.array([0, 1]), np.array([2, 3])
    assert mm.assortativity(u, v, lab) == pytest.approx(-1.0)
    # NaN labels are dropped
    lab2 = np.array([0, 0, 1, np.nan])
    assert np.isfinite(mm.assortativity(np.array([0, 1, 2]), np.array([1, 2, 3]), lab2))


def test_ari_matches_sklearn():
    rng = np.random.default_rng(0)
    for _ in range(20):
        a, b = rng.integers(0, 2, 30), rng.integers(0, 3, 30)
        assert mm.ari(a, b) == pytest.approx(adjusted_rand_score(a, b))
    a = rng.integers(0, 2, 30)
    assert mm.ari(a, 1 - a) == pytest.approx(1.0)


def _two_blocks(n=20, rho=0.6, T=400, seed=1):
    rng = np.random.default_rng(seed)
    f1, f2 = rng.standard_normal((T, 1)), rng.standard_normal((T, 1))
    lab = np.r_[np.zeros(n // 2), np.ones(n // 2)]
    x = np.where(lab == 1, f1, f2) * np.sqrt(rho) + rng.standard_normal((T, n)) * np.sqrt(1 - rho)
    return np.corrcoef(x.T), lab


def test_fiedler_split_recovers_two_blocks():
    for seed in range(5):
        c, lab = _two_blocks(seed=seed)
        assert mm.split_ari(c, lab) == pytest.approx(1.0)


def test_fiedler_split_on_noise_is_unrelated():
    rng = np.random.default_rng(3)
    vals = []
    for _ in range(30):
        x = rng.standard_normal((40, 20))
        vals.append(mm.split_ari(np.corrcoef(x.T), np.r_[np.zeros(10), np.ones(10)]))
    assert abs(np.mean(vals)) < 0.05


def test_closeness_on_a_path():
    # path 0-1-2-3-4 with unit distances: the middle node is the most central
    u, v, d = np.arange(4), np.arange(1, 5), np.ones(4)
    c = mm.closeness(5, u, v, d)
    assert np.argmax(c) == 2
    assert c[2] == pytest.approx(4 / 6)
    assert c[0] == pytest.approx(4 / 10)


def test_lagged_and_shift():
    F = np.arange(10, dtype=float).reshape(5, 2)
    L = mm.lagged(F, 1)
    assert np.isnan(L[0, 1]) and L[1, 1] == F[0, 0] and L[3, 3] == F[2, 1]
    Lc = mm.lagged(F, 1, circular=True)
    assert Lc[0, 1] == F[-1, 0]
    S = mm.shift_factors(F, 2)
    assert (S[2] == F[0]).all()
    assert mm.valid_shifts(141, 12) == list(range(12, 130))


def test_partial_spearman_removes_control():
    rng = np.random.default_rng(4)
    c = rng.standard_normal(500)
    y, x = c + 0.3 * rng.standard_normal(500), c + 0.3 * rng.standard_normal(500)
    assert abs(mm.partial_spearman(y, x, c)) < 0.15
    x2 = x + 0.5 * (y - c)
    assert mm.partial_spearman(y, x2, c) > 0.3


def test_residualizing_on_the_true_factor_removes_clustering():
    rng = np.random.default_rng(5)
    T, n = 60, 24
    f = rng.standard_normal(T)
    lab = np.r_[np.ones(12), np.zeros(12)]
    x = 0.8 * np.outer(f, lab) + rng.standard_normal((T, n))
    raw = mm.raw_stats(x, lab)
    res = mm.residual_stats(x, lab, mm.lagged(f[:, None], 1, circular=True))
    assert raw["s3"] > 0.2 and res["s3"] < raw["s3"] - 0.15
    assert res["assort"] < raw["assort"]


def test_calibrated_pooled_p():
    rng = np.random.default_rng(6)
    unif = rng.uniform(size=2000)
    # uniform null: calibrated and nominal agree roughly
    assert calibrated_pooled_p([0.5] * 7, unif, rng, 20_000) > 0.3
    assert calibrated_pooled_p([0.01] * 7, unif, rng, 20_000) < 0.001
    # anti-conservative windows: calibration makes the pooled p larger
    liberal = rng.uniform(size=2000) ** 2
    assert calibrated_pooled_p([0.05] * 7, liberal, rng, 20_000) > calibrated_pooled_p([0.05] * 7, unif, rng, 20_000)
    assert pooled_power(unif, unif, 7, rng) == pytest.approx(0.05, abs=0.02)

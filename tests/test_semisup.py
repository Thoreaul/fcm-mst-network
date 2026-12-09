import numpy as np
import pytest

from fcm_network.groups import semisup as ss


def test_reveal_counts():
    lab = np.r_[np.ones(10), np.zeros(30)]
    m = ss.reveal(lab, 0.2, np.random.default_rng(0))
    assert m[lab == 1].sum() == 2 and m[lab == 0].sum() == 6
    assert ss.reveal(lab, 0.99, np.random.default_rng(0)) is None


def test_predicted_auc_shape():
    assert ss.predicted_auc(0.0, 36, 5, 5) == pytest.approx(0.5)
    a = [ss.predicted_auc(0.05, 36, m, 3 * m) for m in (1, 4, 16, 64)]
    assert all(x < y for x, y in zip(a, a[1:], strict=False))
    # saturation at Phi(sqrt(a2 T / 2))
    from scipy import stats

    assert ss.predicted_auc(0.05, 36, 10**6, 10**6) == pytest.approx(stats.norm.cdf(np.sqrt(0.05 * 36 / 2)), abs=1e-3)


def test_prediction_matches_gaussian_block():
    rng = np.random.default_rng(3)
    n1, n0, T, a2 = 20, 40, 36, 0.08
    lab = np.r_[np.ones(n1), np.zeros(n0)]
    sims = []
    for _ in range(200):
        f = rng.standard_normal((T, 1))
        x = rng.standard_normal((T, n1 + n0)) * np.sqrt(1 - a2 * lab) + np.sqrt(a2) * f * lab
        c = np.corrcoef(x.T)
        sims.append(ss.reveal_auc(c, lab, 0.25, rng, 5))
    pred = ss.predicted_auc(a2, T, 5, 10)
    assert np.mean(sims) == pytest.approx(pred, abs=0.03)


def test_loo_and_excess():
    lab = np.r_[np.ones(3), np.zeros(3)]
    c = np.full((6, 6), 0.0)
    c[:3, :3] = 0.5
    np.fill_diagonal(c, 1.0)
    assert ss.excess(c, lab) == pytest.approx(0.5)
    assert ss.loo_auc(c, lab) == pytest.approx(1.0)

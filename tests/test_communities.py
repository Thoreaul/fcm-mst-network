import types

import numpy as np
import pytest
from sklearn.metrics import roc_auc_score

from fcm_network.groups import bankcluster as bc
from fcm_network.groups import communities as cm


def _window(n=40, T=120, bank_load=0.0, bd_load=0.0, seed=0):
    rng = np.random.default_rng(seed)
    bank = (rng.uniform(size=n) < 0.45).astype(float)
    bd = (rng.uniform(size=n) < 0.5).astype(float)
    foreign = (rng.uniform(size=n) < 0.3).astype(float)
    x = rng.standard_normal((T, 1)) * (0.5 + 0.3 * rng.uniform(size=n)) + rng.standard_normal((T, n))
    x[:, bank == 1] += bank_load * rng.standard_normal((T, 1))
    x[:, bd == 1] += bd_load * rng.standard_normal((T, 1))
    size = rng.standard_normal(n)
    return types.SimpleNamespace(x=x, size=size, attrs={"bank": bank, "bd": bd, "foreign": foreign})


def test_gain_finds_the_planted_partition():
    bw = _window(bank_load=0.8)
    g = cm.e1_stat(bw.x, cm.partitions(bw))
    assert g["bank"] > 0.05 and g["D"] > 0.03
    bw2 = _window(bd_load=0.8)
    g2 = cm.e1_stat(bw2.x, cm.partitions(bw2))
    assert g2["bd"] > g2["bank"] and g2["D"] < 0


def test_node_effects_absorb_loading_heterogeneity():
    rng = np.random.default_rng(1)
    n = 30
    a = rng.uniform(0, 0.5, n)
    z = a[:, None] + a[None, :]
    np.fill_diagonal(z, np.nan)
    dy = cm.dyads(z)
    lab = (rng.uniform(size=n) < 0.5).astype(float)
    assert cm.gain(dy, z[dy.i, dy.j], lab) == pytest.approx(0.0, abs=1e-10)


def test_group_fit_matches_confounder_fit():
    bw = _window(T=36)
    f1, r1 = bc.confounder_fit(bw.x, bw.attrs["bd"], bw.attrs["foreign"])
    f2, r2 = cm.group_fit(bw.x, [bw.attrs["bd"], bw.attrs["foreign"]])
    assert np.allclose(f1, f2) and np.allclose(np.nan_to_num(r1), np.nan_to_num(r2))


def test_auc_matches_sklearn_and_loo_scores():
    rng = np.random.default_rng(2)
    s, y = rng.standard_normal(50), (rng.uniform(size=50) < 0.4).astype(float)
    assert cm.auc(s, y) == pytest.approx(roc_auc_score(y, s))
    bw = _window(bank_load=0.8)
    assert cm.e3_stat(bw.x, bw.attrs["bank"]) > 0.9


def test_residual_eigenvalue_sees_unmodelled_structure():
    bw = _window(bank_load=0.6, seed=3)
    parts = cm.partitions(bw)
    base = cm.e4_stat(bw.x, parts)
    bw2 = _window(bank_load=0.6, seed=3)
    s = np.random.default_rng(4).standard_normal(bw2.x.shape[1])
    bw2.x = bw2.x + 0.8 * np.outer(np.random.default_rng(5).standard_normal(bw2.x.shape[0]), s)
    assert cm.e4_stat(bw2.x, parts) > base


def test_linkage_and_pooled_split_recover_strong_blocks():
    bw = _window(bank_load=1.2, T=200, seed=6)
    assert cm.e5_stat(bw.x, bw.attrs["bank"]) > 0.3
    ids = np.arange(40)
    layers = []
    for s in range(5):
        b = _window(bank_load=0.9, T=60, seed=10 + s)
        b.attrs = bw.attrs
        rng = np.random.default_rng(20 + s)
        x = rng.standard_normal((60, 40))
        x[:, bw.attrs["bank"] == 1] += 0.9 * rng.standard_normal((60, 1))
        layers.append((ids, cm.resid_corr(x)))
    keep, split = cm.pooled_split(layers, ids, 4)
    from fcm_network.mechanism import purging as mm

    assert mm.ari(split, bw.attrs["bank"][keep]) > 0.8


def test_global_centrality_of_a_star_like_panel():
    rng = np.random.default_rng(7)
    T, n = 200, 20
    hub = rng.standard_normal(T)
    x = 0.8 * hub[:, None] + rng.standard_normal((T, n))
    x[:, 0] = hub + 0.1 * rng.standard_normal(T)
    share = np.r_[10.0, np.ones(n - 1)] + rng.uniform(0, 0.1, n)
    out = cm.global_centrality(x, share)
    assert out["C2"] > 0.5 and out["C1"] > 0

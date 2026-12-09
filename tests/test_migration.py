import numpy as np
import pandas as pd

from fcm_network.appendix import migration as mg


def _bal(b0, b1):
    idx = pd.to_datetime(["2020-01-01", "2020-02-01"])
    return pd.DataFrame([b0, b1], index=idx, columns=range(len(b0)))


def test_proportional_migration_is_zero():
    b0 = np.array([100.0, 100.0, 300.0, 500.0])  # 0,1 same group; 2,3 other
    L = 50.0
    b1 = b0 * 1.1 + L * b0 / b0.sum()
    bal = _bal(b0, b1)
    same = np.array([True, True, False, False])
    a = mg.absorbed(bal, bal.index[0], bal.index[1], same, np.ones(4, bool))
    assert abs(a) < 1e-9


def test_full_homophily_is_L():
    b0 = np.array([100.0, 100.0, 300.0, 500.0])
    L = 50.0
    b1 = b0 * 1.1
    b1[:2] += L / 2
    bal = _bal(b0, b1)
    same = np.array([True, True, False, False])
    a = mg.absorbed(bal, bal.index[0], bal.index[1], same, np.ones(4, bool))
    assert abs(a - L) < 1e-9


def test_power_curve_monotone():
    v = np.random.default_rng(0).normal(0, 0.1, 2000)
    pc = mg.power_curve(v)
    assert pc["phi_0.1"] <= pc["phi_0.25"] <= pc["phi_0.5"]

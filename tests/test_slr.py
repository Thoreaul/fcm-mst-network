import numpy as np
import pandas as pd

from fcm_network.appendix import slr


def _design(n=120, seed=0, effect=0.0, pivot="2015-01-01"):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2010-01-01", periods=n, freq="MS")
    vix = pd.Series(np.exp(rng.normal(3, 0.2, n)), index=idx)
    dim5 = pd.Series(rng.normal(0, 0.05, n), index=idx)
    gap = pd.Series(0.3 * np.log(vix).diff().fillna(0) + rng.normal(0, 0.01, n), index=idx)
    gap.loc[pivot:] += effect
    return slr.design(gap, dim5, vix)


def test_months_window():
    w = slr.months(pd.Timestamp("2021-04-01"), 6)
    assert w[0] == pd.Timestamp("2020-10-01") and w[-1] == pd.Timestamp("2021-09-01") and len(w) == 12


def test_step_detected():
    d = _design(effect=0.05)
    stat = slr.after_minus_before(d, pd.Timestamp("2015-01-01"), 6)
    assert abs(stat - 6 * 0.05) < 0.1


def test_placebos_avoid_event():
    d = _design()
    pl = slr.placebo_pivots(d, 6, ("2014-07-01", "2015-06-01"))
    for p in pl:
        w = slr.months(p, 6)
        assert w[-1] < pd.Timestamp("2014-07-01") or w[0] > pd.Timestamp("2015-06-01")


def test_loo_size_and_power():
    null = np.random.default_rng(1).normal(size=400)
    assert abs(slr.loo_size(null) - 0.05) < 0.02
    assert slr.loo_power(null, 4.0) > 0.95

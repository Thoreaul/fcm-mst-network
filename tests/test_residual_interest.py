import numpy as np
import pandas as pd
import pytest

from fcm_network.appendix import residual_interest as ri


def test_window_change_min_months():
    dates = pd.date_range("2012-01-01", periods=48, freq="MS")
    d = pd.concat(
        [
            pd.DataFrame({"ID_For": 1, "Date": dates, "b": np.where(dates < "2014-01-01", 0.1, 0.3)}),
            pd.DataFrame({"ID_For": 2, "Date": dates[:3], "b": 0.5}),  # too few months
        ]
    )
    ch = ri.window_change(d, ("2012-01-01", "2013-12-01"), ("2014-01-01", "2015-12-01"))
    assert list(ch.index) == [1]
    assert ch.loc[1, "D"] == pytest.approx(0.2)


def test_permute_within_keeps_strata_counts():
    rng = np.random.default_rng(0)
    lab = np.array([1, 0, 1, 0, 1, 1.0])
    strata = np.array([0, 0, 1, 1, 2, 2])
    for _ in range(20):
        lp = ri.permute_within(lab, strata, rng)
        for s in range(3):
            assert lp[strata == s].sum() == lab[strata == s].sum()


def test_diff_test_detects_and_is_symmetric():
    rng = np.random.default_rng(1)
    lab = np.r_[np.ones(30), np.zeros(30)]
    strata = np.zeros(60, int)
    D = rng.normal(size=60) + 2.0 * lab
    r = ri.diff_test(D, lab, strata, rng, 999)
    assert r["stat"] > 1 and r["p"] < 0.01
    r0 = ri.diff_test(rng.normal(size=60), lab, strata, rng, 999)
    assert 0 <= r0["p"] <= 1

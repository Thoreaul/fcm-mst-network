"""Tests for the reallocation, capital and timing tools."""

import numpy as np
import pandas as pd
import pytest

from fcm_network.mechanism import flows as q
from fcm_network.mechanism import response as me


def test_dollar_flows_add_up():
    p = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2020-02-01"] * 3),
            "O": [110.0, 190.0, 90.0],
            "growth Absolute Value O": [0.10, -0.05, -0.10],
            "bank": [1.0, 1.0, 0.0],
        }
    )
    f = q.dollar_flows(p)
    # lagged: 100, 200, 100 -> total 400; bank change +10 - 10 = 0; nonbank -10
    assert f["TB"].iloc[0] == pytest.approx(0.0)
    assert f["TN"].iloc[0] == pytest.approx(-10 / 400)
    assert f["TT"].iloc[0] == pytest.approx(-10 / 400)


def test_tost_equivalence():
    assert q.tost_equivalence(0.0, 0.1, 0.5)["p_equivalence"] < 0.001
    assert q.tost_equivalence(0.45, 0.1, 0.5)["p_equivalence"] > 0.3


def test_cushion_series_lag_uses_only_past_months():
    dates = pd.date_range("2010-01-01", periods=20, freq="MS")
    md = pd.DataFrame({"ID_For": 1, "Date": dates, "ANC": np.exp(np.arange(20.0)), "NCR": 1.0})
    c = q.cushion_series(md).set_index("Date")
    assert np.isnan(c.loc["2010-06-01", "cushion_lag12"])  # only 5 past months
    assert c.loc["2010-07-01", "cushion_lag12"] == pytest.approx(np.mean(np.arange(6.0)))
    assert c.loc["2011-08-01", "cushion_lag12"] == pytest.approx(np.mean(np.arange(7.0, 19.0)))


def test_lead_test_and_local_projection():
    rng = np.random.default_rng(0)
    idx = pd.date_range("2000-01-01", periods=300, freq="MS")
    x = pd.Series(rng.standard_normal(300), index=idx)
    gap = 0.5 * x + 0.3 * x.shift(1).fillna(0) + 0.5 * rng.standard_normal(300)
    lt = q.lead_test(gap, x)
    assert lt["wald_p"] > 0.01
    lp = q.local_projection(gap, x, 1, cumulative=True)
    assert lp["coef"] == pytest.approx(0.8, abs=0.2) and lp["p"] < 0.001
    rv = q.reverse_test(gap, x)
    assert rv["p"] > 0.01


def test_lead_test_detects_anticipation():
    rng = np.random.default_rng(1)
    idx = pd.date_range("2000-01-01", periods=300, freq="MS")
    x = pd.Series(rng.standard_normal(300), index=idx)
    gap = 0.6 * x.shift(-1).fillna(0) + 0.3 * rng.standard_normal(300)
    assert q.lead_test(gap, x)["wald_p"] < 0.001


def test_continuous_focal_permutation_detects_cushion_effect():
    rng = np.random.default_rng(2)
    dates = pd.date_range("2010-01-01", periods=100, freq="MS")
    n = 50
    cushion = rng.normal(1.5, 0.6, n)
    bank = (rng.random(n) < 0.4).astype(float)
    shock = rng.standard_normal(100)
    fx = rng.standard_normal(100)
    rows = []
    for i in range(n):
        for t, d in enumerate(dates):
            y = fx[t] + 0.4 * (cushion[i] - 1.5) * shock[t] + rng.standard_normal()
            rows.append((i, d, y, bank[i], 0.0, 0.0, rng.standard_normal(), shock[t], cushion[i]))
    df = pd.DataFrame(rows, columns=["ID_For", "Date", "y", "bank_modal", "bd", "foreign", "size", "dVIX", "cushion_firm"])
    des = me.build_design(df, ("dVIX",), ("bank_modal", "bd", "foreign", "size"))
    vals = q.firm_level(des, "cushion_firm")
    strata = q.strata_for(des, ("bank_modal",))
    r = me.permutation_test(des, None, rng, 199, vals, strata)
    assert r["dVIX"]["coef"] > 0 and r["dVIX"]["p_upper"] < 0.05

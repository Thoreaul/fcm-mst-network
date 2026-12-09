"""Tests for the mechanism tools."""

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from fcm_network.mechanism import response as me


def toy_panel(n_firms=60, n_months=120, seed=0, bank_effect=0.0, bd_effect=0.0, confound=0.85, missing=0.15):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2010-01-01", periods=n_months, freq="MS")
    bd = (rng.random(n_firms) < 0.45).astype(float)
    bank = np.where(rng.random(n_firms) < confound, bd, (rng.random(n_firms) < 0.45).astype(float))
    foreign = np.where(bank == 1, rng.random(n_firms) < 0.6, rng.random(n_firms) < 0.1).astype(float)
    shock = pd.Series(rng.standard_normal(n_months), index=dates, name="dVIX")
    month_fx = rng.standard_normal(n_months)
    rows = []
    for i in range(n_firms):
        for t, d in enumerate(dates):
            if rng.random() < missing:
                continue
            y = month_fx[t] + (bank_effect * bank[i] + bd_effect * bd[i]) * shock.iloc[t] + rng.standard_normal()
            rows.append((i, d, y, bank[i], bd[i], foreign[i], rng.standard_normal(), shock.iloc[t]))
    return pd.DataFrame(rows, columns=["ID_For", "Date", "y", "bank_modal", "bd", "foreign", "size", "dVIX"])


def test_twoway_demean_matches_dummy_regression():
    df = toy_panel(n_firms=15, n_months=20, seed=1)
    _, fi = np.unique(df.ID_For, return_inverse=True)
    _, ti = np.unique(df.Date, return_inverse=True)
    x = df["dVIX"].to_numpy() * df["bank_modal"].to_numpy() + 0.1 * np.arange(len(df))
    xd = me.twoway_demean(x, fi, ti)
    yd = me.twoway_demean(df.y.to_numpy(), fi, ti)
    b_fwl = (xd @ yd) / (xd @ xd)
    D = pd.get_dummies(pd.DataFrame({"f": fi.astype(str), "t": ti.astype(str)}), drop_first=True).astype(float)
    full = sm.OLS(df.y.to_numpy(), sm.add_constant(np.column_stack([x, D.to_numpy()]))).fit()
    assert b_fwl == pytest.approx(full.params[1], rel=1e-6)


def test_permutation_test_detects_bank_effect():
    df = toy_panel(seed=2, bank_effect=0.4, confound=0.5)
    des = me.build_design(df, ("dVIX",), ("bd", "foreign", "size"))
    r = me.permutation_test(des, None, np.random.default_rng(0), 199)
    assert r["dVIX"]["coef"] > 0 and r["dVIX"]["p_upper"] < 0.05


def test_permutation_test_not_fooled_by_bd_effect():
    rej = 0
    for s in range(30):
        df = toy_panel(seed=100 + s, bd_effect=0.4, confound=0.85)
        des = me.build_design(df, ("dVIX",), ("bd", "foreign", "size"))
        rej += me.permutation_test(des, None, np.random.default_rng(s), 99)["dVIX"]["p_upper"] < 0.05
    assert rej / 30 <= 0.15


def test_clustered_fit_reports_bank_interaction():
    df = toy_panel(seed=3, bank_effect=0.4, confound=0.5)
    des = me.build_design(df, ("dVIX",), ("bd",))
    fit = me.clustered_fit(des)
    row = fit.set_index("term").loc["bankxdVIX"]
    assert row.coef == pytest.approx(0.4, abs=0.15) and row.se_twoway > 0


def test_group_growth_value_weighted():
    df = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2020-02-01"] * 3),
            "O": [110.0, 220.0, 90.0],
            "growth Absolute Value O": [0.10, 0.10, -0.10],
            "bank": [1.0, 1.0, 0.0],
        }
    )
    g = me.group_growth(df)
    assert g["g_bank1"].iloc[0] == pytest.approx(0.10)
    assert g["g_bank0"].iloc[0] == pytest.approx(-0.10)
    assert g["gap"].iloc[0] == pytest.approx(0.20)


def test_lagged_sum_and_circular_shift():
    rng = np.random.default_rng(4)
    idx = pd.date_range("2000-01-01", periods=240, freq="MS")
    x = pd.Series(rng.standard_normal(240), index=idx)
    y = 0.5 * x + 0.3 * x.shift(1) + 0.5 * rng.standard_normal(240)
    r = me.lagged_sum_regression(y, x, 1)
    assert r["sum"] == pytest.approx(0.8, abs=0.15)
    c = me.circular_shift_sum(y, x, 1)
    assert c["p_upper"] < 0.02

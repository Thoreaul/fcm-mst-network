"""Tests for the bank-cluster robustness tools."""

import numpy as np
import pandas as pd
import pytest

from fcm_network.groups import bankcluster as bc
from fcm_network.networks.fastnet import pairwise_corr


def make_window(n=60, T=36, seed=0, bank_effect=0.0, bd_effect=0.0, confound=0.9):
    """Synthetic window where bank and bd are strongly associated (like the data)."""
    rng = np.random.default_rng(seed)
    bd = (rng.random(n) < 0.45).astype(float)
    bank = np.where(rng.random(n) < confound, bd, (rng.random(n) < 0.45).astype(float))
    foreign = np.where(bank == 1, (rng.random(n) < 0.6).astype(float), (rng.random(n) < 0.1).astype(float))
    size = rng.normal(-5, 1, n)
    x = rng.standard_normal((T, 1)) @ rng.uniform(0.3, 0.8, (1, n)) + rng.standard_normal((T, n))
    x[:, bd == 1] += bd_effect * rng.standard_normal((T, 1))
    x[:, bank == 1] += bank_effect * rng.standard_normal((T, 1))
    bw = bc.BankWindow(
        "w",
        pd.Timestamp("2010-12-01"),
        pd.date_range("2008-01-01", periods=T, freq="MS"),
        x,
        np.arange(n),
        size,
        {"bank": bank, "bd": bd, "foreign": foreign, "exch": np.ones(n)},
        np.where(foreign == 1, "UK", "USA"),
    )
    return bw


def test_block_means_and_s3():
    corr = np.full((4, 4), 0.1)
    corr[:2, :2] = 0.7
    corr[2:, 2:] = 0.3
    np.fill_diagonal(corr, 1)
    lab = np.array([1, 1, 0, 0.0])
    m = bc.block_means(corr, lab)
    assert m == pytest.approx({"within_1": 0.7, "within_0": 0.3, "across": 0.1})
    assert bc.s3(corr, lab) == pytest.approx(0.6)


def test_strata_codes_separate_every_combination():
    size = np.array([1.0, 2, 3, 4, 5, 6])
    b = np.array([0, 1, 0, 1, 0, np.nan])
    codes = bc.strata_codes(size, b, n_size=3)
    assert len(set(codes)) == 6
    assert codes[0] != codes[1]


def test_fully_stratified_test_is_not_fooled_by_a_bd_cluster():
    """Correlation comes from broker-dealer status only; bank is confounded with it."""
    rej_size_only, rej_full = 0, 0
    for s in range(60):
        bw = make_window(seed=s, bd_effect=0.6)
        corr, _ = pairwise_corr(bw.x, 12, "spearman")
        rng = np.random.default_rng(s)
        a = bw.attrs
        rej_size_only += bc.stratified_test(corr, a["bank"], bc.strata_codes(bw.size), rng, 199)["p"] < 0.05
        full = bc.strata_codes(bw.size, a["bd"], a["foreign"])
        rej_full += bc.stratified_test(corr, a["bank"], full, rng, 199)["p"] < 0.05
    assert rej_size_only / 60 > 0.5  # the naive test confuses bd with bank
    assert rej_full / 60 <= 0.12  # holding bd fixed removes the false signal


def test_fully_stratified_test_detects_a_true_bank_cluster():
    hits = 0
    for s in range(30):
        bw = make_window(seed=100 + s, bank_effect=0.6, confound=0.5)
        corr, _ = pairwise_corr(bw.x, 12, "spearman")
        a = bw.attrs
        full = bc.strata_codes(bw.size, a["bd"], a["foreign"])
        hits += bc.stratified_test(corr, a["bank"], full, np.random.default_rng(s), 199)["p"] < 0.05
    assert hits / 30 > 0.6


def test_mrqap_separates_correlated_pair_attributes():
    bw = make_window(seed=7, bd_effect=0.6, confound=0.8)
    corr, _ = pairwise_corr(bw.x, 12, "spearman")
    y, mats, _ = bc.dyadic_design(bw, corr)
    rng = np.random.default_rng(1)
    r_bd = bc.mrqap_dsp(y, mats, "both_bd", rng, 199)
    assert r_bd["coef"] > 0 and r_bd["p"] < 0.05


def test_mrqap_bank_coefficient_calibrated_when_only_bd_matters():
    rej = 0
    for s in range(40):
        bw = make_window(seed=200 + s, bd_effect=0.6, confound=0.8)
        corr, _ = pairwise_corr(bw.x, 12, "spearman")
        y, mats, _ = bc.dyadic_design(bw, corr)
        rej += bc.mrqap_dsp(y, mats, "both_bank", np.random.default_rng(s), 99)["p"] < 0.05
    assert rej / 40 <= 0.15


def test_residualize_removes_observed_shock():
    rng = np.random.default_rng(3)
    T, n = 60, 20
    z = rng.standard_normal((T, 1))
    x = z @ np.ones((1, n)) * 2 + rng.standard_normal((T, n))
    r = bc.residualize(x, z)
    c, _ = pairwise_corr(r, 12)
    assert abs(np.nanmean(c[np.triu_indices(n, 1)])) < 0.1


def test_structural_null_not_fooled_by_bd_cluster_and_detects_bank_cluster():
    rej_null, rej_alt = 0, 0
    for s in range(20):
        bw = make_window(seed=300 + s, bd_effect=0.6, confound=0.9)
        rej_null += bc.structural_null_test(bw, np.random.default_rng(s), 99)["p"] < 0.05
        bw2 = make_window(seed=400 + s, bank_effect=0.6, confound=0.5)
        rej_alt += bc.structural_null_test(bw2, np.random.default_rng(s), 99)["p"] < 0.05
    assert rej_null / 20 <= 0.15
    assert rej_alt / 20 >= 0.6


def test_loading_product_covariate_is_added():
    bw = make_window(seed=9)
    corr, _ = pairwise_corr(bw.x, 12, "spearman")
    y, mats, idx = bc.dyadic_design(bw, corr)
    m2 = bc.add_loading_product(bw, mats, idx)
    assert "loading_product" in m2 and m2["loading_product"].shape == y.shape

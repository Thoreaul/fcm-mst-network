"""Tests for the factor module, merger masking and the study statistics."""

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from fcm_network.data.panel import detect_mergers, mask_merger_months
from fcm_network.networks import factors as fa
from fcm_network.networks import study as st


def factor_panel(T=36, n=60, k=2, strength=1.0, seed=0, missing=0.0):
    rng = np.random.default_rng(seed)
    F = rng.standard_normal((T, k))
    L = rng.standard_normal((n, k)) * strength
    x = F @ L.T + rng.standard_normal((T, n))
    if missing:
        x[rng.random((T, n)) < missing] = np.nan
    return x, F, L


def test_normal_scores_are_rank_preserving_and_standard():
    rng = np.random.default_rng(1)
    x = rng.standard_t(2, size=(36, 5))
    x[3, 1] = np.nan
    z = fa.normal_scores(x)
    assert np.isnan(z[3, 1])
    for j in range(5):
        ok = np.isfinite(x[:, j])
        assert stats.spearmanr(x[ok, j], z[ok, j])[0] == pytest.approx(1.0)
        assert abs(np.nanmean(z[:, j])) < 1e-12


def test_em_pca_recovers_factor_space_with_missing_values():
    x, F, _ = factor_panel(T=60, n=40, k=2, strength=2.0, missing=0.1)
    Fh, Lh, fit, res = fa.em_pca(x, 2)
    # canonical correlations between true and estimated factor spaces are near 1
    q1, _ = np.linalg.qr(F - F.mean(0))
    q2, _ = np.linalg.qr(Fh - Fh.mean(0))
    s = np.linalg.svd(q1.T @ q2, compute_uv=False)
    assert s.min() > 0.95
    assert np.array_equal(np.isnan(res), np.isnan(x))


@pytest.mark.parametrize("k_true", [0, 1, 2, 3])
def test_parallel_analysis_finds_strong_factors(k_true):
    x, _, _ = factor_panel(T=36, n=60, k=max(k_true, 1), strength=1.0 if k_true else 0.0, seed=k_true, missing=0.1)
    k, lam, thr, _ = fa.parallel_analysis_classic(x, np.random.default_rng(5), n_perm=49)
    assert k == k_true
    assert (lam[:k] > thr[:k]).all()


def test_deflated_parallel_analysis_runs_and_logs_each_step():
    x, _, _ = factor_panel(T=36, n=60, k=1, strength=1.0, seed=1)
    k, log = fa.parallel_analysis(x, np.random.default_rng(5), n_perm=29)
    assert k >= 1 and len(log) == k + 1


def test_eigenvalue_ratio_on_one_strong_factor():
    x, _, _ = factor_panel(T=36, n=60, k=1, strength=1.5, seed=3)
    assert fa.eigenvalue_ratio(x) == 1


@pytest.mark.parametrize("mode", ["iid", "block", "cyclic"])
def test_surrogate_keeps_missingness_and_removes_cross_correlation(mode):
    rng = np.random.default_rng(2)
    T, n = 36, 30
    x = rng.standard_normal((T, n))
    x[:, :15] += rng.standard_normal((T, 1)) * 2  # one block of 15 correlated firms
    x[rng.random((T, n)) < 0.1] = np.nan
    fit = np.zeros((T, n))
    res = fa.standardize(x)
    xs = fa.factor_surrogate(fit, res, rng, mode, 6, n_params=0)
    assert np.array_equal(np.isnan(xs), np.isnan(x))
    c, _ = np.array(st.pairwise_corr(xs, 12))
    off = c[np.triu_indices(15, 1)]
    assert abs(np.nanmean(off)) < 0.1  # block correlation (about 0.8) is gone


def test_block_resampling_keeps_serial_dependence():
    rng = np.random.default_rng(4)
    e = np.zeros(400)
    for t in range(1, 400):
        e[t] = 0.7 * e[t - 1] + rng.standard_normal()
    ac = lambda s: np.corrcoef(s[:-1], s[1:])[0, 1]  # noqa: E731
    blk = np.mean([ac(fa._resample(e, "block", 20, rng)) for _ in range(50)])
    iid = np.mean([ac(fa._resample(e, "iid", 20, rng)) for _ in range(50)])
    assert blk > 0.5 and abs(iid) < 0.1


def test_group_factor_fit_explains_group_block():
    rng = np.random.default_rng(6)
    T, n = 36, 40
    g = np.r_[np.ones(20), np.zeros(20)]
    x = rng.standard_normal((T, n)) + np.outer(rng.standard_normal(T), g) * 2
    fit, res, _ = fa.group_factor_fit(x, g)
    c, _ = st.pairwise_corr(res, 12)
    assert np.nanmean(c[np.triu_indices(20, 1)]) < 0.15


def test_block_difference_and_join_count():
    corr = np.full((4, 4), 0.1)
    corr[:2, :2] = 0.9
    np.fill_diagonal(corr, 1)
    lab = np.array([1, 1, 0, 0.0])
    assert st.block_difference(corr, lab) == pytest.approx(0.8)
    u, v = np.array([0, 1, 2]), np.array([1, 2, 3])
    assert st.join_count(u, v, lab) == pytest.approx(2 / 3)


def test_stratified_permutation_keeps_label_counts_per_stratum():
    rng = np.random.default_rng(7)
    share = rng.random(30)
    lab = (rng.random(30) < 0.4).astype(float)
    lab[0] = np.nan
    grp = st.strata(share)
    lp = st.permute_within(lab, grp, rng)
    for g in np.unique(grp):
        assert np.nansum(lp[grp == g]) == np.nansum(lab[grp == g])
    assert np.isnan(lp[0])


def test_label_test_detects_planted_block():
    rng = np.random.default_rng(8)
    T, n = 36, 40
    lab = np.r_[np.ones(15), np.zeros(25)]
    x = rng.standard_normal((T, n)) + np.outer(rng.standard_normal(T), lab) * 1.2
    share = rng.random(n)
    obs = st.window_statistics(x, share, lab)
    res = st.label_tests(obs, share, lab, rng, n_perm=199)
    assert res["bank_block_p"] < 0.01 and res["join_count_p"] < 0.05


def test_partial_spearman_removes_common_driver():
    rng = np.random.default_rng(9)
    c = rng.standard_normal(500)
    a = c + 0.3 * rng.standard_normal(500)
    b = c + 0.3 * rng.standard_normal(500)
    assert stats.spearmanr(a, b)[0] > 0.8
    assert abs(st.partial_spearman(a, b, c)) < 0.15


def test_exact_split_test_minimum_p():
    r = st.exact_split_test([0, 0, 0, 0], [1, 1, 1])
    assert r["n_splits"] == 35 and r["p_two_sided"] == pytest.approx(1 / 35)


def test_circular_shift_test_detects_aligned_series():
    rng = np.random.default_rng(10)
    s = np.convolve(rng.standard_normal(260), np.ones(12) / 12, "valid")
    r = st.circular_shift_test(s, -s + 0.2 * rng.standard_normal(len(s)), 36, "less")
    assert r["rho"] < -0.8 and r["p"] < 0.05


def test_detect_and_mask_merger():
    dates = pd.date_range("2010-01-01", periods=24, freq="MS")
    rows = []
    for d in dates:
        rows.append((1, d, 100.0 + np.sin(d.month), 0.0))  # receiver, small noise
        if d <= pd.Timestamp("2010-12-01"):
            rows.append((2, d, 50.0, 0.0))  # exits after 2010-12
        rows.append((3, d, 70.0, 0.0))
    df = pd.DataFrame(rows, columns=["ID_For", "Date", "O", "S"])
    df["O + S"] = df["O"] + df["S"]
    jump = (df.ID_For == 1) & (df.Date >= "2011-01-01")
    df.loc[jump, ["O", "O + S"]] += 50.0
    m = detect_mergers(df)
    assert len(m) == 1 and m.iloc[0].from_id == 2 and m.iloc[0].to_id == 1
    assert m.iloc[0].month == pd.Timestamp("2011-01-01")
    df["growth Absolute Value O"] = df.groupby("ID_For")["O"].pct_change()
    out = mask_merger_months(df, m)
    hit = (out.ID_For == 1) & (out.Date == "2011-01-01")
    assert out.loc[hit, "growth Absolute Value O"].isna().all()
    assert out["growth Absolute Value O"].notna().sum() == df["growth Absolute Value O"].notna().sum() - 1


def test_run_window_on_synthetic_window():
    rng = np.random.default_rng(11)
    T, n = 36, 30
    lab = (np.arange(n) < 12).astype(float)
    x = rng.standard_normal((T, n)) + np.outer(rng.standard_normal(T), np.ones(n)) * 0.8
    x[:, lab == 1] += rng.standard_normal((T, 1))
    wd = st.WindowData("w", pd.Timestamp("2010-12-01"), x, np.arange(n), rng.random(n), lab, lab)
    row = st.run_window(wd, 0, reps=19, n_perm_pa=19, n_perm_lab=99, iid_check=True)
    assert row["k_pa"] >= 1
    assert row["bank_bank_block_p"] <= 0.05
    for key in ("kpa_tree_length_z", "grp_share_degree_z", "k4_tree_length_p_lower", "iid_k1_tree_length_z", "share_degree_partial_snr"):
        assert key in row


def test_spiked_shrink_debiases_common_variance_when_n_exceeds_T():
    rng = np.random.default_rng(12)
    T, n, a = 36, 60, 0.5  # true common variance a^2 = 0.25 per firm
    errs_raw, errs_shrunk = [], []
    for _ in range(20):
        x = np.outer(rng.standard_normal(T), np.full(n, a)) + rng.standard_normal((T, n)) * np.sqrt(1 - a**2)
        z = fa.standardize(x)
        _, _, fit, _ = fa.em_pca(z, 1)
        shrunk, target = fa.spiked_shrink(fit, T)
        errs_raw.append(fit.var(axis=0).mean() - a**2)
        errs_shrunk.append(shrunk.var(axis=0).mean() - a**2)
        assert np.allclose(target**2 + shrunk.var(axis=0), 1.0, atol=1e-8)
    assert np.mean(errs_raw) > 0.0  # PCA overstates the common variance
    assert np.mean(errs_shrunk) < np.mean(errs_raw)  # shrinkage lowers it


def test_level_matched_null_reproduces_mean_correlation():
    rng = np.random.default_rng(13)
    T, n = 36, 60
    x = np.outer(rng.standard_normal(T), rng.uniform(0.2, 0.8, n)) + rng.standard_normal((T, n))
    z = fa.normal_scores(x)
    fit, res, tgt = fa.kfactor_null_fit(z, 1, "match")
    c_obs, _ = st.pairwise_corr(z, 12)
    sims = [fa.mean_offdiag(st.pairwise_corr(fa.factor_surrogate(fit, res, rng, "block", 6, 1, tgt), 12)[0]) for _ in range(30)]
    assert np.mean(sims) == pytest.approx(fa.mean_offdiag(c_obs), abs=0.02)

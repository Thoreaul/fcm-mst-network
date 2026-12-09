"""Latent factor models for small-T panels with missing values, and the null
models built from them.

The correlation networks in this project have n of 45-95 FCMs and T = 36
months per window, so n / T > 1. The tools here are chosen for that regime:

* **Normal scores.** Each firm's observations are replaced by the standard
  normal quantiles of their ranks. Pearson correlation of normal scores keeps
  the rank structure of the Spearman networks and makes a Gaussian factor model
  a reasonable working model for heavy-tailed growth rates.
* **EM-PCA** (Stock and Watson 2002) fits a k-factor model to a panel with
  missing entries by alternating PCA and imputation of the missing cells.
* **Parallel analysis with deflation** (Horn 1965; Buja and Eyuboglu 1992;
  Dobriban 2020) chooses k: the (j+1)-th factor is kept if the top eigenvalue of
  the residual correlation matrix after removing j factors exceeds the 95th
  percentile of the same eigenvalue when each residual column is permuted.
  Deflating step by step avoids the "shadowing" of weak factors by strong ones.
* **Ahn and Horenstein (2013)** eigenvalue ratio, reported for comparison.
* **Surrogates.** X* = fitted + E*, where each firm's residuals are resampled
  independently of other firms (i.i.d., moving blocks, or a circular shift), so
  cross-sectional dependence beyond the fitted factors is removed while each
  firm's marginal distribution, its missing months and (for blocks and shifts)
  its serial dependence are kept.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.stats import norm

from fcm_network.networks.fastnet import pairwise_corr, rank_columns


def normal_scores(x: np.ndarray) -> np.ndarray:
    """Rank-based normal scores per column; NaN stays NaN.

    For a column with m finite values the score of rank r is Phi^{-1}((r - 0.5) / m).
    """
    r = rank_columns(np.asarray(x, float))
    m = np.isfinite(x).sum(axis=0).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return norm.ppf((r - 0.5) / m)


def standardize(x: np.ndarray) -> np.ndarray:
    """Centre and scale each column over its observed entries."""
    mu = np.nanmean(x, axis=0)
    sd = np.nanstd(x, axis=0)
    sd = np.where(sd > 0, sd, 1.0)
    return (x - mu) / sd


def em_pca(x: np.ndarray, k: int, max_iter: int = 500, tol: float = 1e-8):
    """k-factor model of a T x n panel with NaNs by EM-PCA.

    The panel is standardized column-wise over observed entries. Returns
    ``(F, L, fitted, resid)``: factors (T x k, unit variance), loadings
    (n x k), the fitted values F L' (T x n, defined everywhere) and residuals
    (NaN where x is missing). ``k = 0`` gives zero fitted values.
    """
    z = standardize(np.asarray(x, float))
    mask = np.isfinite(z)
    T, n = z.shape
    if k <= 0:
        fit = np.zeros_like(z)
        return np.zeros((T, 0)), np.zeros((n, 0)), fit, np.where(mask, z, np.nan)
    filled = np.where(mask, z, 0.0)
    prev = None
    for _ in range(max_iter):
        U, s, Vt = np.linalg.svd(filled, full_matrices=False)
        fit = (U[:, :k] * s[:k]) @ Vt[:k]
        if prev is not None and np.linalg.norm(fit - prev) <= tol * max(1.0, np.linalg.norm(prev)):
            break
        prev = fit
        filled = np.where(mask, z, fit)
    F = U[:, :k] * math.sqrt(T)
    L = Vt[:k].T * s[:k] / math.sqrt(T)
    resid = np.where(mask, z - fit, np.nan)
    return F, L, fit, resid


def spiked_shrink(fit: np.ndarray, n_obs_rows: int) -> tuple[np.ndarray, np.ndarray]:
    """Debias a rank-k PCA fit for n / T > 1 (spiked covariance model).

    With standardized data, unit noise variance and aspect ratio g = n / T, a
    population spike l > 1 + sqrt(g) produces a sample eigenvalue
    lam = l (1 + g / (l - 1)), and the sample eigenvector has squared cosine
    c2 = (1 - g / (l - 1)^2) / (1 + g / (l - 1)) with the true one (Baik and
    Silverstein 2006; Paul 2007). PCA therefore overstates the common variance.
    Each component of ``fit`` is rescaled so that its variance equals the
    recoverable signal (l - 1) c2 (zero for spikes below the detection edge).
    Returns ``(shrunk_fit, target_resid_sd)``, where the second array gives each
    firm the residual s.d. that brings its total variance back to 1.
    """
    T, n = fit.shape
    g = n / max(n_obs_rows, 1)
    U, s, Vt = np.linalg.svd(fit, full_matrices=False)
    k = int((s > 1e-8 * max(s.max(), 1e-12)).sum())
    lam_all = s[:k] ** 2 / T
    sigma2 = 1.0
    # The formulas assume noise variance 1; standardized data have noise
    # variance 1 - (common variance), so iterate on sigma2.
    for _ in range(50):
        new_s = np.zeros(k)
        for i in range(k):
            lam = lam_all[i] / sigma2
            b = lam + 1 - g
            disc = b * b - 4 * lam
            if lam <= (1 + math.sqrt(g)) ** 2 or disc <= 0:
                continue
            ell = (b + math.sqrt(disc)) / 2
            c2 = (1 - g / (ell - 1) ** 2) / (1 + g / (ell - 1))
            new_s[i] = math.sqrt(max(T * sigma2 * (ell - 1) * max(c2, 0.0), 0.0))
        common = float((new_s**2).sum() / (T * n))
        new_sigma2 = max(1.0 - common, 0.05)
        if abs(new_sigma2 - sigma2) < 1e-6:
            break
        sigma2 = new_sigma2
    shrunk = (U[:, :k] * new_s) @ Vt[:k]
    common = shrunk.var(axis=0)
    target = np.sqrt(np.clip(1.0 - common, 0.05, None))
    return shrunk, target


def top_eigenvalue(x: np.ndarray, min_overlap: int = 12) -> float:
    """Largest eigenvalue of the pairwise-complete correlation matrix of x."""
    c, _ = pairwise_corr(x, min_overlap)
    c = np.where(np.isfinite(c), c, 0.0)
    return float(np.linalg.eigvalsh(c)[-1])


def eigenvalues(x: np.ndarray, min_overlap: int = 12) -> np.ndarray:
    """Eigenvalues (descending) of the pairwise-complete correlation matrix."""
    c, _ = pairwise_corr(x, min_overlap)
    c = np.where(np.isfinite(c), c, 0.0)
    return np.linalg.eigvalsh(c)[::-1]


def permute_observed(x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Permute each column's observed values among its observed rows."""
    out = np.full_like(x, np.nan)
    for j in range(x.shape[1]):
        idx = np.flatnonzero(np.isfinite(x[:, j]))
        out[idx, j] = x[rng.permutation(idx), j]
    return out


def parallel_analysis(
    x: np.ndarray,
    rng: np.random.Generator,
    k_max: int = 6,
    n_perm: int = 199,
    quantile: float = 0.95,
    min_overlap: int = 12,
) -> tuple[int, list[dict]]:
    """Number of factors by parallel analysis with deflation.

    Step j (j = 0, 1, ...) removes j factors by EM-PCA and compares the top
    eigenvalue of the residual correlation matrix with the ``quantile`` of the
    same eigenvalue over ``n_perm`` column permutations of the residuals. The
    first step that does not exceed its threshold stops the search; the
    function returns the number of steps that did, and a log of each step.
    """
    log = []
    k = 0
    for j in range(k_max + 1):
        F, _, _, r = em_pca(x, j)
        lam = top_eigenvalue(r, min_overlap)
        # Residuals after removing j factors are orthogonal (in time) to F, so
        # their correlation matrix has rank T - 1 - j and inflated eigenvalues.
        # Permuted residuals are projected on the same complement of F so that
        # the reference distribution has the same rank.
        proj = None
        if j > 0:
            proj = np.eye(len(F)) - F @ np.linalg.pinv(F)
        null = np.empty(n_perm)
        for i in range(n_perm):
            rp = permute_observed(r, rng)
            if proj is not None:
                m = np.isfinite(rp)
                rp = np.where(m, proj @ np.where(m, rp, 0.0), np.nan)
            null[i] = top_eigenvalue(rp, min_overlap)
        thr = float(np.quantile(null, quantile))
        p = (1 + int((null >= lam).sum())) / (n_perm + 1)
        log.append({"step": j, "eigenvalue": lam, "threshold": thr, "p": p})
        if lam > thr and j < k_max:
            k = j + 1
        else:
            break
    return k, log


def parallel_analysis_classic(
    x: np.ndarray,
    rng: np.random.Generator,
    k_max: int = 6,
    n_perm: int = 199,
    quantile: float = 0.95,
    min_overlap: int = 12,
) -> tuple[int, np.ndarray, np.ndarray]:
    """Number of factors by classic parallel analysis (Horn 1965; Buja and Eyuboglu 1992).

    The j-th eigenvalue of the correlation matrix of the standardized panel is
    compared with the ``quantile`` of the j-th eigenvalue over ``n_perm``
    panels in which each column is permuted among its observed months; k is the
    number of leading eigenvalues that exceed their thresholds. Returns
    ``(k, eigenvalues, thresholds, p_values)`` for the first ``k_max + 1``
    eigenvalues (p = share of permuted panels whose eigenvalue of the same rank
    is at least the observed one).
    In simulations matched to the FCM windows (T = 36, n = 60, 10% missing) it
    recovered k = 0..4 in almost every replication, whereas the deflated
    variant above over-selected; it is the primary rule.
    """
    z = standardize(np.asarray(x, float))
    lam = eigenvalues(z, min_overlap)[: k_max + 1]
    null = np.array([eigenvalues(permute_observed(z, rng), min_overlap)[: k_max + 1] for _ in range(n_perm)])
    thr = np.quantile(null, quantile, axis=0)
    k = 0
    while k <= k_max and lam[k] > thr[k]:
        k += 1
    pvals = (1 + (null >= lam).sum(axis=0)) / (n_perm + 1)
    return min(k, k_max), lam, thr, pvals


def eigenvalue_ratio(x: np.ndarray, k_max: int = 6, min_overlap: int = 12) -> int:
    """Ahn-Horenstein (2013) eigenvalue-ratio estimate of the number of factors."""
    lam = eigenvalues(standardize(np.asarray(x, float)), min_overlap)
    lam = np.clip(lam, 1e-12, None)
    er = lam[:k_max] / lam[1 : k_max + 1]
    return int(np.argmax(er) + 1)


def group_factor_fit(x: np.ndarray, groups: np.ndarray):
    """Market factor plus one factor per label group, firm by firm.

    For firm j and month t the market factor is the mean of the other firms'
    standardized values and the group factor the mean over the other firms of
    j's group. Each firm is regressed on both (with intercept) over its observed
    months. Firms without a group label get the market factor only. Returns
    ``(fitted, resid, n_params)`` on the standardized scale.
    """
    z = standardize(np.asarray(x, float))
    mask = np.isfinite(z)
    zz = np.where(mask, z, 0.0)
    cnt = mask.sum(axis=1, keepdims=True).astype(float)
    tot = zz.sum(axis=1, keepdims=True)
    T, n = z.shape
    fitted = np.zeros_like(z)
    resid = np.full_like(z, np.nan)
    for j in range(n):
        obs = mask[:, j]
        m_c = cnt[:, 0] - 1.0
        mk = np.where(m_c > 0, (tot[:, 0] - zz[:, j]) / np.where(m_c > 0, m_c, 1), np.nan)
        cols = [np.ones(T), mk]
        if groups is not None and np.isfinite(groups[j]):
            same = (groups == groups[j]) & (np.arange(n) != j)
            gc = mask[:, same].sum(axis=1).astype(float)
            gs = zz[:, same].sum(axis=1)
            cols.append(np.where(gc > 0, gs / np.where(gc > 0, gc, 1), np.nan))
        A = np.column_stack(cols)
        ok = obs & np.isfinite(A).all(axis=1)
        if ok.sum() <= A.shape[1] + 1:
            resid[obs, j] = z[obs, j]
            continue
        beta, *_ = np.linalg.lstsq(A[ok], z[ok, j], rcond=None)
        fj = np.where(np.isfinite(A).all(axis=1), A @ beta, 0.0)
        fitted[:, j] = fj
        resid[obs, j] = z[obs, j] - fj[obs]
    return fitted, resid, 3


def _resample(e: np.ndarray, mode: str, block: int, rng: np.random.Generator) -> np.ndarray:
    m = len(e)
    if m == 0:
        return e
    if mode == "iid" or m <= block:
        return rng.choice(e, m, replace=True)
    if mode == "block":
        nb = -(-m // block)
        starts = rng.integers(0, m - block + 1, nb)
        return np.concatenate([e[s : s + block] for s in starts])[:m]
    if mode == "cyclic":
        return np.roll(e, int(rng.integers(m)))
    raise ValueError(f"unknown resampling mode {mode!r}")


def factor_surrogate(
    fitted: np.ndarray,
    resid: np.ndarray,
    rng: np.random.Generator,
    mode: str = "block",
    block: int = 6,
    n_params: int = 1,
    target_sd: np.ndarray | None = None,
) -> np.ndarray:
    """One surrogate panel: fitted values plus independently resampled residuals.

    Each firm's observed residuals are resampled on their own (``mode`` =
    ``"iid"``, ``"block"`` for a moving-block bootstrap, or ``"cyclic"``) and
    placed back in the firm's observed months. They are rescaled either to the
    s.d. in ``target_sd`` (used with :func:`spiked_shrink`) or, if it is None, by
    sqrt(m / (m - n_params - 1)) to undo the shrinkage of fitted residuals.
    """
    out = np.full_like(resid, np.nan)
    for j in range(resid.shape[1]):
        obs = np.flatnonzero(np.isfinite(resid[:, j]))
        e = resid[obs, j]
        m = len(e)
        if m == 0:
            continue
        if target_sd is not None:
            sd = e.std()
            scale = target_sd[j] / sd if sd > 0 else 0.0
        else:
            scale = math.sqrt(m / max(m - n_params - 1, 1))
        out[obs, j] = fitted[obs, j] + scale * _resample(e, mode, block, rng)
    return out


def mean_offdiag(c: np.ndarray) -> float:
    iu = np.triu_indices(c.shape[0], 1)
    v = c[iu]
    return float(np.nanmean(v))


def kfactor_null_fit(z: np.ndarray, k: int, shrink: bool | str = "match", min_overlap: int = 12):
    """Fitted part, residuals and residual target s.d. of the k-factor null.

    ``shrink``:
      ``"match"`` (primary): scale the PCA fit by c so that the surrogates'
        mean pairwise correlation equals the observed one. With each firm's
        total variance fixed at 1, the surrogate correlation of i and j is
        c^2 cov_fit(i, j), so c^2 = mean observed rho / mean cov_fit.
      ``"spiked"`` / ``True``: :func:`spiked_shrink`.
      ``"none"`` / ``False``: raw PCA fit, residuals rescaled by degrees of freedom.
    The size calibration showed that tree length reacts strongly to the overall
    correlation level of the null, which ``"match"`` pins to the data.
    """
    _, _, fit, res = em_pca(z, k)
    if shrink in (False, "none") or k == 0:
        return fit, res, None
    if shrink in (True, "spiked"):
        T = np.isfinite(z).sum(axis=0).mean()
        shrunk, target = spiked_shrink(fit, int(round(T)))
        return shrunk, res, target
    if shrink != "match":
        raise ValueError(f"unknown shrink option {shrink!r}")
    c_obs, _ = pairwise_corr(z, min_overlap)
    cov_fit = (fit - fit.mean(0)).T @ (fit - fit.mean(0)) / len(fit)
    m_fit = mean_offdiag(cov_fit)
    m_obs = mean_offdiag(c_obs)
    c2 = m_obs / m_fit if m_fit > 0 else 0.0
    c2 = float(np.clip(c2, 0.0, 1.0 / max(fit.var(axis=0).max(), 1e-12)))
    scaled = fit * np.sqrt(c2)
    target = np.sqrt(np.clip(1.0 - scaled.var(axis=0), 0.05, None))
    return scaled, res, target

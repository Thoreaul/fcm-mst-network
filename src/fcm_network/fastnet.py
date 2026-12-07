"""Fast numerical core for repeated MST construction (null models, bootstrap).

The observed networks are built with pandas/networkx (``network.py``) so that
every node-level centrality is available. Null and bootstrap replicates need
thousands of MSTs per window, so this module works on plain arrays:

* pairwise-complete Pearson correlations for a T x n matrix with NaNs, via
  matrix products over the observation mask (identical to
  ``DataFrame.corr(min_periods=...)``; see the tests);
* market-mode removal by regression on the leave-one-out cross-sectional mean;
* MST by SciPy on the Mantegna distance matrix;
* tree statistics from the edge list, using closed forms where they exist.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.sparse.csgraph import connected_components, minimum_spanning_tree

# SciPy reads zero (and near-zero) entries of a dense matrix as "no edge",
# which would drop pairs with rho = 1. Every spanning tree has exactly n - 1
# edges, so adding the same constant to all edge weights adds (n - 1) * c to
# every tree and leaves the minimum spanning tree unchanged; we shift by 1 and
# subtract it again afterwards.
_SHIFT = 1.0


def rank_columns(x: np.ndarray) -> np.ndarray:
    """Average ranks of each column's finite values; NaN stays NaN."""
    from scipy.stats import rankdata

    try:
        return rankdata(x, axis=0, nan_policy="omit").astype(float)
    except TypeError:  # SciPy < 1.10 has no nan_policy
        out = np.full_like(x, np.nan, dtype=float)
        for j in range(x.shape[1]):
            ok = np.isfinite(x[:, j])
            if ok.any():
                out[ok, j] = rankdata(x[ok, j])
        return out


def pairwise_corr(x: np.ndarray, min_overlap: int, method: str = "pearson") -> tuple[np.ndarray, np.ndarray]:
    """Pairwise-complete correlation of the columns of ``x`` (T x n, NaN = missing).

    ``method="spearman"`` ranks each column first (see
    :func:`fcm_network.network.correlation_matrix`). Returns ``(corr,
    overlap)``; ``corr[i, j]`` is NaN if the pair has fewer than
    ``min_overlap`` common observations or zero variance on the overlap.
    """
    if method == "spearman":
        x = rank_columns(x)
    elif method != "pearson":
        raise ValueError(f"unknown correlation method {method!r}")
    m = np.isfinite(x).astype(float)
    z = np.where(m > 0, x, 0.0)
    n_ij = m.T @ m
    sx = z.T @ m  # sx[i, j] = sum of x_i over the overlap of (i, j)
    sxx = (z * z).T @ m
    sxy = z.T @ z
    with np.errstate(invalid="ignore", divide="ignore"):
        cov = n_ij * sxy - sx * sx.T
        vx = n_ij * sxx - sx**2
        vy = vx.T
        r = cov / np.sqrt(vx * vy)
    r[(n_ij < min_overlap) | ~np.isfinite(r) | (vx <= 0) | (vy <= 0)] = np.nan
    r = np.clip(r, -1.0, 1.0)
    np.fill_diagonal(r, 1.0)
    return r, n_ij


def remove_market_mode(x: np.ndarray) -> np.ndarray:
    """Residuals of each column on the leave-one-out cross-sectional mean.

    For FCM i and month t the factor is the mean growth of the *other* FCMs
    observed in month t; the residual of an OLS fit ``x_it = a_i + b_i f_it + e_it``
    over FCM i's observed months replaces ``x_it``. Missing entries stay
    missing. This is the "centre of mass" subtraction of Borghesi, Marsili and
    Miccichè (2007), done per series so that it works with missing data and
    n > T (no eigen-decomposition of a rank-deficient matrix is needed).
    """
    obs = np.isfinite(x)
    z = np.where(obs, x, 0.0)
    s = z.sum(axis=1, keepdims=True)
    c = obs.sum(axis=1, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        f = (s - z) / (c - obs)  # leave-one-out mean, per (t, i)
    ok = obs & np.isfinite(f)
    k = ok.sum(axis=0)
    fz = np.where(ok, f, 0.0)
    xz = np.where(ok, x, 0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        fm = fz.sum(0) / k
        xm = xz.sum(0) / k
        fc = np.where(ok, f - fm, 0.0)
        xc = np.where(ok, x - xm, 0.0)
        b = (fc * xc).sum(0) / (fc * fc).sum(0)
    b = np.where(np.isfinite(b), b, 0.0)
    resid = np.where(ok, xc - b * fc, np.nan)
    return resid


def mst_edges(corr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """MST of the Mantegna distance on the largest connected component.

    Returns ``(nodes, u, v, w)``: indices of the nodes kept and the edge list
    (indices into the original matrix) with distances.
    """
    d = np.sqrt(np.clip(2.0 * (1.0 - corr), 0.0, None))
    finite = np.isfinite(d)
    np.fill_diagonal(finite, False)
    _, lab = connected_components(finite, directed=False)
    keep = np.flatnonzero(lab == np.bincount(lab).argmax())
    sub = d[np.ix_(keep, keep)]
    sub = np.where(np.isfinite(sub), sub + _SHIFT, 0.0)
    np.fill_diagonal(sub, 0.0)
    t = minimum_spanning_tree(sub).tocoo()
    return keep, keep[t.row], keep[t.col], t.data - _SHIFT


def tree_stats(n: int, u: np.ndarray, v: np.ndarray, w: np.ndarray) -> dict:
    """Size-free shape statistics of a tree on n nodes given its edges.

    Same definitions as :mod:`fcm_network.topology` (tested to agree).
    """
    out = {"n_nodes": n}
    if n < 4 or len(u) != n - 1:
        return out
    idx = {k: i for i, k in enumerate(np.unique(np.concatenate([u, v])))}
    ui = np.array([idx[k] for k in u])
    vi = np.array([idx[k] for k in v])
    deg = np.bincount(np.concatenate([ui, vi]), minlength=n).astype(float)
    dmax = deg.max()
    out["max_degree"] = dmax
    out["degree_centralization"] = (n * dmax - 2 * (n - 1)) / ((n - 1) * (n - 2))
    a = np.zeros((n, n))
    a[ui, vi] = a[vi, ui] = 1.0
    lam1 = float(np.linalg.eigvalsh(a)[-1])
    lo, hi = 2 * math.cos(math.pi / (n + 1)), math.sqrt(n - 1)
    out["spectral_centralization"] = (lam1 - lo) / (hi - lo)
    energy = float((deg**2).sum() + 2 * (n - 1))
    e_lo, e_hi = 6.0 * n - 8.0, (n - 1.0) * (n + 2.0)
    out["laplacian_energy_centralization"] = (energy - e_lo) / (e_hi - e_lo)
    out["tree_length"] = float(np.mean(w))
    return out


def critical_r(n_obs: np.ndarray | float, alpha: float = 0.05) -> np.ndarray:
    """Two-sided critical |r| for H0: rho = 0 with n_obs observations (t test)."""
    from scipy import stats

    df = np.asarray(n_obs, float) - 2
    t = stats.t.ppf(1 - alpha / 2, df)
    return t / np.sqrt(t**2 + df)

"""Multiple-testing adjustments used across the project."""

from __future__ import annotations

import numpy as np


def holm(p) -> np.ndarray:
    """Holm step-down adjusted p-values (family-wise error)."""
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for i, k in enumerate(order):
        running = max(running, min(1.0, (len(p) - i) * p[k]))
        adj[k] = running
    return adj


def benjamini_hochberg(p) -> np.ndarray:
    """Benjamini-Hochberg q-values (false discovery rate)."""
    p = np.asarray(p, float)
    n = len(p)
    order = np.argsort(p)
    q = np.empty_like(p)
    prev = 1.0
    for i in range(n - 1, -1, -1):
        k = order[i]
        prev = min(prev, p[k] * n / (i + 1))
        q[k] = prev
    return q


def fisher_stat(p) -> float:
    """Fisher's pooled statistic -2 sum log p (p clipped at 1e-4, as in study.fisher)."""
    return float(-2 * np.log(np.clip(np.asarray(p, float), 1e-4, 1)).sum())


def calibrated_pooled_p(observed, null_p, rng: np.random.Generator, draws: int = 100_000) -> float:
    """Fisher statistic of ``observed`` single-window p-values against the same statistic
    for as many p-values drawn (with replacement) from simulated null windows.

    This corrects the pooled p-value for single-window tests that are not exactly
    uniform under a realistic null (e.g. under confounding)."""
    obs = fisher_stat(observed)
    null_p = np.clip(np.asarray(null_p, float), 1e-4, 1)
    sims = -2 * np.log(null_p[rng.integers(0, len(null_p), (draws, len(observed)))]).sum(axis=1)
    return (1 + int((sims >= obs).sum())) / (draws + 1)


def pooled_power(alt_p, null_p, k: int, rng: np.random.Generator, draws: int = 10_000, alpha: float = 0.05) -> float:
    """Rejection rate of the calibrated k-window pooled test when windows come from ``alt_p``."""
    null_p = np.clip(np.asarray(null_p, float), 1e-4, 1)
    nsim = -2 * np.log(null_p[rng.integers(0, len(null_p), (100_000, k))]).sum(axis=1)
    crit = np.quantile(nsim, 1 - alpha)
    alt_p = np.clip(np.asarray(alt_p, float), 1e-4, 1)
    asim = -2 * np.log(alt_p[rng.integers(0, len(alt_p), (draws, k))]).sum(axis=1)
    return float((asim > crit).mean())

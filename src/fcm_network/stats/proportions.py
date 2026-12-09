"""Small statistics for the documented-transfer study (docs/plans/analysis_plan_transfers.md)."""

from __future__ import annotations

import numpy as np


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    """Wilson score interval for k successes out of n."""
    if n == 0:
        return [float("nan"), float("nan")]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [float(c - h), float(c + h)]


def poisson_binomial_upper(k: int, ps) -> float:
    """P(X >= k) for X a sum of independent Bernoulli(ps)."""
    dist = np.array([1.0])
    for p in ps:
        dist = np.convolve(dist, [1 - p, p])
    return float(dist[k:].sum())

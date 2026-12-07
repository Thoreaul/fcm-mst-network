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

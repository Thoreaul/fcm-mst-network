"""How many labels make the bank block detectable (docs/plans/analysis_plan_semisup.md)."""

from __future__ import annotations

import numpy as np
from scipy import stats

from fcm_network.groups.communities import auc


def reveal(lab: np.ndarray, r: float | str, rng: np.random.Generator) -> np.ndarray | None:
    """Boolean mask of revealed FCMs: round(r * group size) of each label, at least one each.

    ``r == "loo"`` is handled by :func:`loo_auc`, not here.
    """
    one, zero = np.flatnonzero(lab == 1), np.flatnonzero(lab == 0)
    k1, k0 = max(1, round(r * len(one))), max(1, round(r * len(zero)))
    if k1 >= len(one) or k0 >= len(zero):
        return None
    m = np.zeros(len(lab), bool)
    m[rng.choice(one, k1, replace=False)] = True
    m[rng.choice(zero, k0, replace=False)] = True
    return m


def scores(c: np.ndarray, lab: np.ndarray, revealed: np.ndarray) -> np.ndarray:
    """Mean correlation with revealed banks minus mean with revealed non-banks (NaN for revealed FCMs)."""
    b, nb = revealed & (lab == 1), revealed & (lab == 0)
    with np.errstate(invalid="ignore"):
        s = np.nanmean(c[:, b], axis=1) - np.nanmean(c[:, nb], axis=1)
    s[revealed] = np.nan
    return s


def reveal_auc(c: np.ndarray, lab: np.ndarray, r: float, rng: np.random.Generator, draws: int = 100) -> float:
    """Mean held-out AUC over random reveals of fraction r."""
    c = np.where(np.isfinite(c), c, np.nan)
    np.fill_diagonal(c, np.nan)
    ok = np.isfinite(lab)
    out = []
    for _ in range(draws):
        m = reveal(np.where(ok, lab, -1), r, rng)
        if m is None:
            continue
        out.append(auc(scores(c, lab, m), np.where(m | ~ok, np.nan, lab)))
    return float(np.nanmean(out)) if out else np.nan


def loo_auc(c: np.ndarray, lab: np.ndarray) -> float:
    """AUC when every other FCM's label is revealed."""
    c = np.where(np.isfinite(c), c, np.nan)
    np.fill_diagonal(c, np.nan)
    n = len(lab)
    s = np.full(n, np.nan)
    for i in range(n):
        m = np.isfinite(lab).copy()
        m[i] = False
        s[i] = scores(c, lab, m)[i]
    return auc(s, lab)


def predicted_auc(a2: float, T: float, m_b: float, m_n: float) -> float:
    """Phi(a2 / sqrt(2 V)), V = ((1 + (m_b - 1) a2) / m_b + 1 / m_n) / T."""
    a2 = max(a2, 0.0)
    v = ((1 + (m_b - 1) * a2) / m_b + 1 / m_n) / T
    return float(stats.norm.cdf(a2 / np.sqrt(2 * v)))


def median_overlap(x: np.ndarray) -> float:
    o = np.isfinite(x).astype(float)
    ov = o.T @ o
    return float(np.median(ov[np.triu_indices(len(ov), 1)]))


def excess(c: np.ndarray, lab: np.ndarray) -> float:
    """Within-bank minus across mean correlation."""
    one, zero = lab == 1, lab == 0
    w = c[np.ix_(one, one)][np.triu_indices(int(one.sum()), 1)]
    a = c[np.ix_(one, zero)]
    return float(np.nanmean(w) - np.nanmean(a))

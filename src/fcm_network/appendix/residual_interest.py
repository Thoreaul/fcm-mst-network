"""The 2014 residual interest rule (docs/plans/analysis_plan_residual_interest.md)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def window_change(d: pd.DataFrame, before: tuple[str, str], after: tuple[str, str], col: str = "b", min_months: int = 6) -> pd.DataFrame:
    """Per FCM: mean of ``col`` after minus mean before, for FCMs with at least ``min_months`` in each window."""

    def wmean(lo, hi):
        w = d[(d["Date"] >= lo) & (d["Date"] <= hi)].dropna(subset=[col])
        g = w.groupby("ID_For")[col]
        m, n = g.mean(), g.size()
        return m[n >= min_months]

    pre, post = wmean(*before), wmean(*after)
    ids = pre.index.intersection(post.index)
    return pd.DataFrame({"pre": pre[ids], "post": post[ids], "D": post[ids] - pre[ids]})


def permute_within(lab: np.ndarray, strata: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    lp = lab.copy()
    for s in np.unique(strata):
        g = np.flatnonzero(strata == s)
        if len(g) > 1:
            lp[g] = lab[rng.permutation(g)]
    return lp


def mean_diff(D: np.ndarray, lab: np.ndarray) -> float:
    return float(D[lab == 1].mean() - D[lab == 0].mean())


def diff_test(D: np.ndarray, lab: np.ndarray, strata: np.ndarray, rng: np.random.Generator, n_perm: int = 9999) -> dict:
    """Bank minus non-bank mean of D; two-sided stratified permutation p."""
    obs = mean_diff(D, lab)
    null = np.array([mean_diff(D, permute_within(lab, strata, rng)) for _ in range(n_perm)])
    pu = (1 + int((null >= obs).sum())) / (n_perm + 1)
    pl = (1 + int((null <= obs).sum())) / (n_perm + 1)
    return {"stat": obs, "p": min(1.0, 2 * min(pu, pl)), "null_sd": float(null.std(ddof=1))}


def diff_power(D, lab, strata, shift: float, rng, draws: int = 200, n_perm: int = 999) -> float:
    """Rejection rate at 0.05 when bank FCMs' D is shifted by ``shift``."""
    rej = 0
    for _ in range(draws):
        lp = permute_within(lab, strata, rng)  # planted on a placebo label
        Dy = D + shift * (lp == 1)
        rej += diff_test(Dy, lp, strata, rng, n_perm)["p"] < 0.05
    return rej / draws

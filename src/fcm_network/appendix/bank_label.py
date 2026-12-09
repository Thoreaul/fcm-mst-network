"""What the bank label stands for: G-SIB parents and broker-dealers (docs/plans/analysis_plan_bank_label.md)."""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from fcm_network.groups import bankcluster as bc
from fcm_network.groups import communities as cm


def pair_mean(corr: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    """Mean correlation over unordered pairs (i in a, j in b, i != j)."""
    a = np.asarray(a, bool)
    b = np.asarray(b, bool)
    m = np.outer(a, b) | np.outer(b, a)
    m = np.triu(m, 1)
    v = corr[m]
    v = v[np.isfinite(v)]
    return float(v.mean()) if len(v) else float("nan")


def groups(bank: np.ndarray, gsib: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    G = (bank == 1) & (gsib == 1)
    Ob = (bank == 1) & (gsib == 0)
    N = bank == 0
    return G, Ob, N


def g1(corr, bank, gsib, bd=None) -> float:
    G, Ob, _ = groups(bank, gsib)
    return pair_mean(corr, G, G) - pair_mean(corr, G, Ob)


def g2(corr, bank, gsib, bd=None) -> float:
    G, Ob, N = groups(bank, gsib)
    return pair_mean(corr, Ob, G) - pair_mean(corr, N, G)


def g3(corr, bank, gsib, bd) -> float:
    s = bd == 1
    B = s & (bank == 1)
    N = s & (bank == 0)
    return pair_mean(corr, B, B) - pair_mean(corr, B, N)


STATS = {"G1": (g1, True), "G2": (g2, False), "G3": (g3, False)}  # stat, surrogates keep the bank factor


def window_stat(stat, bw, gsib) -> float:
    return stat(bc.window_corr(bw.x), bw.attrs["bank"], gsib, bw.attrs["bd"])


def null_draws(stat, bw, gsib, with_bank: bool, rng: np.random.Generator, reps: int) -> np.ndarray:
    return np.array([stat(bc.window_corr(xs), bw.attrs["bank"], gsib, bw.attrs["bd"]) for xs in cm.surrogates(bw, rng, reps, with_bank)])


def pooled_test(name: str, wins: list, rng: np.random.Generator, reps: int, two_sided: bool = False) -> dict:
    """wins: list of (BankWindow, gsib array). Mean of window statistics against the mean of per-window surrogates."""
    stat, with_bank = STATS[name]
    obs_w = np.array([window_stat(stat, bw, gs) for bw, gs in wins])
    nulls = np.vstack([null_draws(stat, bw, gs, with_bank, rng, reps) for bw, gs in wins])
    ok = np.isfinite(obs_w)
    obs = float(obs_w[ok].mean())
    null = np.nanmean(nulls[ok], axis=0)
    null = null[np.isfinite(null)]
    up = (1 + int((null >= obs).sum())) / (len(null) + 1)
    lo = (1 + int((null <= obs).sum())) / (len(null) + 1)
    p = min(1.0, 2 * min(up, lo)) if two_sided else up
    return {"stat": obs, "null_mean": float(null.mean()), "excess": obs - float(null.mean()), "p": p, "window_stats": obs_w.tolist()}


def inject(x: np.ndarray, cols: np.ndarray, loading: float, rng: np.random.Generator) -> np.ndarray:
    """Add a common N(0,1) factor with the given loading to the selected columns."""
    if loading == 0:
        return x
    f = rng.standard_normal(x.shape[0])
    y = x.copy()
    y[:, cols] = y[:, cols] + loading * f[:, None]
    return y


def target_cols(name: str, bw, gsib) -> np.ndarray:
    G, Ob, _ = groups(bw.attrs["bank"], gsib)
    if name == "G1":
        return G
    if name == "G2":
        return G | Ob
    return bw.attrs["bank"] == 1


def calibrate(name: str, wins: list, rng: np.random.Generator, n_pseudo: int, reps: int, loading: float, two_sided: bool) -> float:
    """Rejection rate at 0.05 on pseudo-datasets drawn from the test's null surrogates (plus an injected factor)."""
    _, with_bank = STATS[name]
    gens = [list(cm.surrogates(bw, rng, n_pseudo, with_bank)) for bw, _ in wins]
    rej = 0
    for k in range(n_pseudo):
        pw = []
        for (bw, gs), g in zip(wins, gens, strict=True):
            x = inject(g[k], target_cols(name, bw, gs), loading, rng)
            pw.append((replace(bw, x=x), gs))
        rej += pooled_test(name, pw, rng, reps, two_sided)["p"] < 0.05
    return rej / n_pseudo

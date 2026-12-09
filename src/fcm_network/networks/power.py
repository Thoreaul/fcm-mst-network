"""Size calibration and power of the study's tests on simulated windows.

The data-generating process copies one real window: its number of FCMs, its
missing-month mask, the factor loadings and factor series of a k-factor
EM-PCA fit, each firm's residual scale and the median lag-1 autocorrelation of
the residuals. Residual innovations are Student-t(5). On top of that DGP one
kind of extra structure of strength ``delta`` can be added:

``block``   a factor shared only by bank-affiliated FCMs (Noh 2000 block model);
            the alternative of H2 and, if the factor count misses it, of H1.
``hubs``    each FCM outside the top share quartile loads on the residual of
            one randomly chosen top-quartile FCM: large FCMs become local hubs
            (an alternative of H3 that is not a low-rank factor).
``leader``  every FCM loads on the residual of the largest FCM (a single
            leader; equivalent to one extra factor).

``delta = 0`` gives the null used for size calibration.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from fcm_network.networks import factors as fa
from fcm_network.networks import study as st


@dataclass
class DGP:
    F: np.ndarray  # T x k
    L: np.ndarray  # n x k
    resid_sd: np.ndarray  # n
    phi: float
    mask: np.ndarray  # T x n, True = observed
    share: np.ndarray
    bank: np.ndarray


def calibrate(wd: st.WindowData, k: int) -> DGP:
    """Fit the DGP to one real window (normal-score scale)."""
    z = fa.normal_scores(wd.x)
    F, L, _, res = fa.em_pca(z, k)
    sd = np.nanstd(res, axis=0)
    ac = []
    for j in range(res.shape[1]):
        e = res[:, j]
        ok = np.isfinite(e[:-1]) & np.isfinite(e[1:])
        if ok.sum() > 10:
            ac.append(np.corrcoef(e[:-1][ok], e[1:][ok])[0, 1])
    return DGP(F, L, np.where(sd > 0, sd, 1.0), float(np.median(ac)), np.isfinite(wd.x), wd.share, wd.bank)


def _ar_t(T: int, n: int, phi: float, rng: np.random.Generator) -> np.ndarray:
    """AR(1) series with t(5) innovations, unit stationary variance."""
    u = rng.standard_t(5, size=(T + 50, n)) / np.sqrt(5 / 3)
    e = np.zeros_like(u)
    for t in range(1, T + 50):
        e[t] = phi * e[t - 1] + u[t]
    e = e[50:] * np.sqrt(1 - phi**2)
    return e


def simulate(dgp: DGP, rng: np.random.Generator, effect: str = "none", delta: float = 0.0) -> np.ndarray:
    T, n = dgp.mask.shape
    k = dgp.F.shape[1]
    F = dgp.F[rng.permutation(T)] if k else dgp.F  # new factor path, same distribution
    e = _ar_t(T, n, dgp.phi, rng) * dgp.resid_sd
    x = F @ dgp.L.T + e
    if delta:
        if effect == "block":
            b = np.nan_to_num(dgp.bank) == 1
            x[:, b] += delta * rng.standard_normal((T, 1))
        elif effect == "hubs":
            q = np.nanquantile(dgp.share, 0.75)
            hubs = np.flatnonzero(dgp.share >= q)
            for j in np.flatnonzero(dgp.share < q):
                h = rng.choice(hubs)
                x[:, j] += delta * e[:, h] / dgp.resid_sd[h] * dgp.resid_sd[j]
        elif effect == "leader":
            lead = int(np.nanargmax(dgp.share))
            others = np.arange(n) != lead
            x[:, others] += delta * e[:, [lead]] / dgp.resid_sd[lead] * dgp.resid_sd[others]
        else:
            raise ValueError(effect)
    return np.where(dgp.mask, x, np.nan)


def one_replication(
    dgp: DGP,
    seed: int,
    effect: str,
    delta: float,
    reps: int = 49,
    n_perm_pa: int = 49,
    n_perm_lab: int = 499,
    modes: tuple[str, ...] = ("block", "iid"),
    shrink: bool | str = "match",
) -> dict:
    """All study tests on one simulated window; returns their p-values."""
    rng = np.random.default_rng(seed)
    x = simulate(dgp, rng, effect, delta)
    k_pa, _, _, _ = fa.parallel_analysis_classic(x, rng, n_perm=n_perm_pa)
    k_use = max(k_pa, 1)
    out = {"seed": seed, "effect": effect, "delta": delta, "k_pa": k_pa}
    obs = st.window_statistics(x, dgp.share, dgp.bank)
    lab = st.label_tests(obs, dgp.share, dgp.bank, rng, n_perm_lab)
    out["bank_block_perm_p"] = lab["bank_block_p"]
    out["join_count_perm_p"] = lab["join_count_p"]
    z = fa.normal_scores(x)
    for name, k in (("k1", 1), ("kpa", k_use)):
        fit, res, tgt = fa.kfactor_null_fit(z, k, shrink)
        for mode in modes:
            acc = {s: np.empty(reps) for s in st.STATS}
            for b in range(reps):
                stt = st.window_statistics(fa.factor_surrogate(fit, res, rng, mode, 6, k, tgt), dgp.share, dgp.bank)
                for s in st.STATS:
                    acc[s][b] = stt[s]
            tag = f"{name}_{mode}"
            out[f"{tag}_tree_length_p_lower"] = (1 + (acc["tree_length"] <= obs["tree_length"]).sum()) / (reps + 1)
            out[f"{tag}_share_degree_p_upper"] = (1 + (acc["share_degree"] >= obs["share_degree"]).sum()) / (reps + 1)
            out[f"{tag}_degree_centralization_p_upper"] = (1 + (acc["degree_centralization"] >= obs["degree_centralization"]).sum()) / (
                reps + 1
            )
            out[f"{tag}_bank_block_p_upper"] = (1 + (acc["bank_block"] >= obs["bank_block"]).sum()) / (reps + 1)
    return out


def pooled_power(p: np.ndarray, n_windows: int = 7, alpha: float = 0.05, draws: int = 2000, seed: int = 0) -> float:
    """Power of Fisher pooling over ``n_windows`` independent windows, by resampling single-window p-values."""
    p = np.asarray(p, float)
    p = p[np.isfinite(p)]
    if len(p) == 0:
        return np.nan
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(draws):
        hits += st.fisher(rng.choice(p, n_windows)) < alpha
    return hits / draws

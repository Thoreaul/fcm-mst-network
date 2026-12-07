"""Statistical validation of window MSTs: null models and block bootstrap.

With n = 40-85 FCMs and T <= 36 months per window, n/T exceeds 1. The sample
correlation matrix is then singular and mostly noise, and any common factor
pushes the MST towards a star. A topology statistic is informative only if
it differs from what the same pipeline produces on data with no
structure, or with only a common factor. For each window this module:

1. **Null models** (Theiler et al., 1992; Bonanno et al., 2003). Surrogates
   are built on the window's own data matrix, keeping its exact missing-data
   pattern, and go through the identical pipeline (optional market-mode
   removal -> pairwise correlation -> MST -> statistics):

   * ``permute``: each FCM's observed values are shuffled among its observed
     months. Keeps every marginal distribution and the missingness mask;
     removes all cross-correlation and autocorrelation.
   * ``cyclic``: each FCM's observed sequence is rotated by an independent
     random lag. Also keeps most of the autocorrelation; removes
     cross-alignment.
   * ``one_factor``: ``x_it = a_i + b_i f_t + s_i e_it`` with the observed
     cross-sectional mean ``f_t``, fitted ``a_i, b_i, s_i`` and Gaussian
     ``e_it``. Tests whether the tree has structure beyond a single common
     factor, which on its own produces a star-shaped MST.

   The output is the null mean, standard deviation, 5% and 95% quantiles and
   the one-sided Monte Carlo p-value ``(1 + #{null >= observed}) / (B + 1)``.

2. **Moving-block bootstrap** (Kuensch, 1989) of the months, applied jointly
   to all FCMs so that the cross-section is preserved (the row bootstrap of
   Tumminello et al., 2007, with blocks for serial dependence). For each
   observed MST edge, its *support* is the share of replicate MSTs that
   contain it. We also report how often the hub is unchanged, and a
   percentile interval for degree centralization.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats

from .fastnet import critical_r, mst_edges, pairwise_corr, remove_market_mode, tree_stats

STATISTICS = (
    "degree_centralization",
    "spectral_centralization",
    "laplacian_energy_centralization",
    "tree_length",
    "share_degree_rho",
)


@dataclass(frozen=True)
class ValidationSettings:
    null_methods: tuple[str, ...] = ("permute", "cyclic", "one_factor")
    null_reps: int = 99
    bootstrap_reps: int = 100
    block_length: int = 6
    min_overlap: int = 12


# --------------------------------------------------------------------------- surrogates


def _permute(x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    out = np.full_like(x, np.nan)
    for j in range(x.shape[1]):
        rows = np.flatnonzero(np.isfinite(x[:, j]))
        out[rows, j] = rng.permutation(x[rows, j])
    return out


def _cyclic(x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    out = np.full_like(x, np.nan)
    for j in range(x.shape[1]):
        rows = np.flatnonzero(np.isfinite(x[:, j]))
        k = len(rows)
        shift = int(rng.integers(1, k)) if k > 1 else 0
        out[rows, j] = np.roll(x[rows, j], shift)
    return out


def fit_one_factor(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Cross-sectional-mean factor and per-FCM OLS (a, b, residual s.d.)."""
    obs = np.isfinite(x)
    with np.errstate(invalid="ignore"):
        f = np.nanmean(np.where(obs, x, np.nan), axis=1)
    f = np.where(np.isfinite(f), f, np.nanmean(f))
    a = np.zeros(x.shape[1])
    b = np.zeros(x.shape[1])
    s = np.zeros(x.shape[1])
    for j in range(x.shape[1]):
        r = obs[:, j]
        if r.sum() < 3:
            continue
        X = np.column_stack([np.ones(r.sum()), f[r]])
        coef, *_ = np.linalg.lstsq(X, x[r, j], rcond=None)
        a[j], b[j] = coef
        res = x[r, j] - X @ coef
        s[j] = res.std(ddof=2) if r.sum() > 2 else 0.0
    return f, a, b, s


def _one_factor(x: np.ndarray, rng: np.random.Generator, params) -> np.ndarray:
    f, a, b, s = params
    sim = a + np.outer(f, b) + rng.standard_normal(x.shape) * s
    return np.where(np.isfinite(x), sim, np.nan)


def surrogate(x: np.ndarray, method: str, rng: np.random.Generator, params=None) -> np.ndarray:
    if method == "permute":
        return _permute(x, rng)
    if method == "cyclic":
        return _cyclic(x, rng)
    if method == "one_factor":
        return _one_factor(x, rng, params if params is not None else fit_one_factor(x))
    raise ValueError(f"unknown null method {method!r}")


# --------------------------------------------------------------------------- pipeline


def _transform(x: np.ndarray, spec: str) -> np.ndarray:
    if spec == "raw":
        return x
    if spec == "market_residual":
        return remove_market_mode(x)
    raise ValueError(f"unknown network spec {spec!r}")


def network_statistics(x: np.ndarray, spec: str, share: np.ndarray | None, min_overlap: int):
    """Statistics of the MST built from ``x`` (T x n); also returns the tree."""
    corr, overlap = pairwise_corr(_transform(x, spec), min_overlap)
    nodes, u, v, w = mst_edges(corr)
    st = tree_stats(len(nodes), u, v, w)
    if share is not None and len(nodes) >= 5:
        deg = np.zeros(x.shape[1])
        np.add.at(deg, u, 1)
        np.add.at(deg, v, 1)
        sh = share[nodes]
        ok = np.isfinite(sh)
        st["share_degree_rho"] = stats.spearmanr(sh[ok], deg[nodes][ok]).statistic if ok.sum() >= 5 else np.nan
    return st, (nodes, u, v, w, corr, overlap)


def _summarize(observed: float, null: np.ndarray) -> dict:
    null = null[np.isfinite(null)]
    if not np.isfinite(observed) or len(null) == 0:
        return {}
    sd = null.std(ddof=1) if len(null) > 1 else np.nan
    return {
        "observed": observed,
        "null_mean": null.mean(),
        "null_sd": sd,
        "null_q05": np.quantile(null, 0.05),
        "null_q95": np.quantile(null, 0.95),
        "z": (observed - null.mean()) / sd if sd and sd > 0 else np.nan,
        "p_upper": (1 + np.sum(null >= observed)) / (len(null) + 1),
        "p_lower": (1 + np.sum(null <= observed)) / (len(null) + 1),
        "reps": len(null),
    }


def null_tests(x, spec, share, settings: ValidationSettings, rng) -> list[dict]:
    obs_stats, _ = network_statistics(x, spec, share, settings.min_overlap)
    params = fit_one_factor(x) if "one_factor" in settings.null_methods else None
    rows = []
    for method in settings.null_methods:
        draws = {k: [] for k in STATISTICS}
        for _ in range(settings.null_reps):
            xs = surrogate(x, method, rng, params)
            st, _ = network_statistics(xs, spec, share, settings.min_overlap)
            for k in STATISTICS:
                draws[k].append(st.get(k, np.nan))
        for k in STATISTICS:
            s = _summarize(obs_stats.get(k, np.nan), np.asarray(draws[k], float))
            if s:
                rows.append({"method": method, "statistic": k, **s})
    return rows


def block_bootstrap_rows(T: int, block: int, rng) -> np.ndarray:
    block = max(1, min(block, T))
    n_blocks = int(np.ceil(T / block))
    starts = rng.integers(0, T - block + 1, n_blocks)
    return np.concatenate([np.arange(s, s + block) for s in starts])[:T]


def bootstrap_support(x, spec, settings: ValidationSettings, rng, node_ids=None):
    """Edge support, hub stability and a percentile interval for C_D."""
    _, (nodes, u, v, w, corr, overlap) = network_statistics(x, spec, None, settings.min_overlap)
    ids = np.asarray(node_ids) if node_ids is not None else np.arange(x.shape[1])
    obs_edges = {frozenset((int(a), int(b))) for a, b in zip(u, v, strict=True)}
    deg = np.bincount(np.concatenate([u, v]), minlength=x.shape[1])
    hub = int(deg.argmax())
    counts = dict.fromkeys(obs_edges, 0)
    hub_same, cds = 0, []
    for _ in range(settings.bootstrap_reps):
        xb = x[block_bootstrap_rows(x.shape[0], settings.block_length, rng)]
        corr_b, _ = pairwise_corr(_transform(xb, spec), settings.min_overlap)
        nb, ub, vb, wb = mst_edges(corr_b)
        eb = {frozenset((int(a), int(b))) for a, b in zip(ub, vb, strict=True)}
        for e in obs_edges & eb:
            counts[e] += 1
        db = np.bincount(np.concatenate([ub, vb]), minlength=x.shape[1]) if len(ub) else np.zeros(1)
        hub_same += int(db.argmax() == hub)
        cds.append(tree_stats(len(nb), ub, vb, wb).get("degree_centralization", np.nan))
    B = settings.bootstrap_reps
    support = np.array([counts[e] / B for e in obs_edges]) if obs_edges else np.array([])

    # Noise floor: is each MST edge's correlation distinguishable from 0?
    r_edges = np.array([corr[a, b] for a, b in zip(u, v, strict=True)])
    n_edges = np.array([overlap[a, b] for a, b in zip(u, v, strict=True)])
    below = np.abs(r_edges) < critical_r(n_edges)
    cds = np.asarray(cds, float)
    summary = {
        "n_nodes": len(nodes),
        "q_ratio": len(nodes) / x.shape[0],
        "median_edge_overlap": float(np.median(n_edges)) if len(n_edges) else np.nan,
        "share_edges_below_noise_floor": float(below.mean()) if len(below) else np.nan,
        "mean_edge_support": float(support.mean()) if len(support) else np.nan,
        "share_edges_support_gt_50": float((support > 0.5).mean()) if len(support) else np.nan,
        "hub_id": int(ids[hub]),
        "hub_support": hub_same / B,
        "cd_boot_q05": float(np.nanquantile(cds, 0.05)),
        "cd_boot_q95": float(np.nanquantile(cds, 0.95)),
    }
    edge_rows = [
        {
            "u": int(ids[a]),
            "v": int(ids[b]),
            "support": counts[frozenset((int(a), int(b)))] / B,
            "correlation": float(corr[a, b]),
            "overlap": int(overlap[a, b]),
        }
        for a, b in zip(u, v, strict=True)
    ]
    return summary, edge_rows

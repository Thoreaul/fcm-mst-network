"""Does the mechanism organise the network? (docs/plans/analysis_plan_mst_mechanism.md)

Tools to bring the minimum spanning tree (MST) back into the mechanism tests:

* bank assortativity of an MST;
* an unsupervised two-group split of an MST (sign of the Fiedler vector of its
  weighted Laplacian) and its adjusted Rand index (ARI) with a label;
* weighted closeness on a tree;
* residualisation of FCM growth on mechanism factors with lags, firm exposures,
  and a circular-shift null that shifts all factors together.
"""

from __future__ import annotations

import numpy as np
from scipy import stats
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, shortest_path

from fcm_network.groups import bankcluster as bc
from fcm_network.networks import factors as fa
from fcm_network.networks.fastnet import mst_edges

# ---------------------------------------------------------------------------
# tree statistics
# ---------------------------------------------------------------------------


def tree(corr: np.ndarray):
    """MST edges (u, v, d) on the largest connected component (indices into corr)."""
    _, u, v, d = mst_edges(corr)
    return u, v, d


def assortativity(u: np.ndarray, v: np.ndarray, lab: np.ndarray) -> float:
    """Newman's assortativity of a binary label over undirected edges (NaN labels dropped)."""
    ok = np.isfinite(lab[u]) & np.isfinite(lab[v])
    a, b = lab[u][ok].astype(int), lab[v][ok].astype(int)
    if len(a) == 0:
        return np.nan
    e = np.zeros((2, 2))
    np.add.at(e, (a, b), 1)
    np.add.at(e, (b, a), 1)
    e /= e.sum()
    m = e.sum(axis=1)
    denom = 1 - (m**2).sum()
    return float((np.trace(e) - (m**2).sum()) / denom) if denom > 0 else np.nan


def _laplacian(n: int, u: np.ndarray, v: np.ndarray, w: np.ndarray) -> np.ndarray:
    A = np.zeros((n, n))
    A[u, v] = w
    A[v, u] = w
    return np.diag(A.sum(axis=1)) - A


def fiedler_split(n: int, u: np.ndarray, v: np.ndarray, d: np.ndarray) -> np.ndarray:
    """Two groups (0/1, -1 for nodes off the tree) from the Fiedler vector of the tree.

    Edge weights are the correlation implied by the distance, 1 - d^2 / 2
    (floored at 0.001); see amendment S-1 of the plan. Nodes not on the tree
    get -1. The orientation is irrelevant for the ARI.
    """
    nodes = np.unique(np.concatenate([u, v]))
    out = np.full(n, -1)
    if len(nodes) < 3:
        return out
    pos = {k: i for i, k in enumerate(nodes)}
    uu = np.array([pos[k] for k in u])
    vv = np.array([pos[k] for k in v])
    w = np.maximum(1.0 - d**2 / 2.0, 1e-3)
    L = _laplacian(len(nodes), uu, vv, w)
    vals, vecs = np.linalg.eigh(L)
    f = vecs[:, 1]
    out[nodes] = (f > 0).astype(int)
    return out


def ari(a: np.ndarray, b: np.ndarray) -> float:
    """Adjusted Rand index between two labelings (entries < 0 or NaN dropped)."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b) & (a >= 0) & (b >= 0)
    a, b = a[ok].astype(int), b[ok].astype(int)
    n = len(a)
    if n < 2:
        return np.nan
    _, ai = np.unique(a, return_inverse=True)
    _, bi = np.unique(b, return_inverse=True)
    c = np.zeros((ai.max() + 1, bi.max() + 1))
    np.add.at(c, (ai, bi), 1)

    def comb2(x):
        return x * (x - 1) / 2

    sij = comb2(c).sum()
    sa, sb = comb2(c.sum(axis=1)).sum(), comb2(c.sum(axis=0)).sum()
    exp = sa * sb / comb2(n)
    mx = (sa + sb) / 2
    return float((sij - exp) / (mx - exp)) if mx != exp else 0.0


def closeness(n: int, u: np.ndarray, v: np.ndarray, d: np.ndarray) -> np.ndarray:
    """Weighted closeness on the tree: (reachable - 1) / sum of path lengths; NaN off the tree."""
    g = coo_matrix((d, (u, v)), shape=(n, n)).tocsr()
    g = g + g.T
    D = shortest_path(g, directed=False)
    out = np.full(n, np.nan)
    nodes = np.unique(np.concatenate([u, v]))
    for i in nodes:
        r = np.isfinite(D[i]) & (np.arange(n) != i)
        s = D[i, r].sum()
        out[i] = r.sum() / s if s > 0 else np.nan
    return out


# ---------------------------------------------------------------------------
# factors
# ---------------------------------------------------------------------------


def lagged(F: np.ndarray, lags: int = 1, circular: bool = False) -> np.ndarray:
    """Columns [F_t, F_{t-1}, ...] for each factor (NaN for unavailable lags unless circular)."""
    cols = []
    for j in range(F.shape[1]):
        for k in range(lags + 1):
            if circular:
                cols.append(np.roll(F[:, j], k))
            else:
                c = np.full(len(F), np.nan)
                c[k:] = F[: len(F) - k, j] if k else F[:, j]
                cols.append(c)
    return np.column_stack(cols)


def shift_factors(F: np.ndarray, k: int) -> np.ndarray:
    """All factors shifted together by k months (circular over their common span)."""
    return np.roll(F, k, axis=0)


def valid_shifts(T: int, min_shift: int = 12) -> list[int]:
    return [k for k in range(1, T) if min(k, T - k) >= min_shift]


def exposures(x: np.ndarray, Z: np.ndarray, focal: list[int], pc1: np.ndarray, min_obs: int = 16) -> np.ndarray:
    """Sum of the coefficients in ``focal`` columns of Z from each firm's regression on [1, Z, pc1]."""
    z = fa.normal_scores(x)
    A = np.column_stack([np.ones(len(Z)), Z, pc1])
    okz = np.isfinite(A).all(axis=1)
    out = np.full(z.shape[1], np.nan)
    for j in range(z.shape[1]):
        ok = np.isfinite(z[:, j]) & okz
        if ok.sum() < max(min_obs, A.shape[1] + 3):
            continue
        b, *_ = np.linalg.lstsq(A[ok], z[ok, j], rcond=None)
        out[j] = b[[1 + c for c in focal]].sum()
    return out


def partial_spearman(y: np.ndarray, x: np.ndarray, c: np.ndarray) -> float:
    """Spearman partial correlation of y and x given c (ranks, linear residuals)."""
    ok = np.isfinite(y) & np.isfinite(x) & np.isfinite(c)
    if ok.sum() < 6:
        return np.nan
    ry, rx, rc = (stats.rankdata(a[ok]) for a in (y, x, c))
    A = np.column_stack([np.ones(ok.sum()), rc])

    def res(t):
        b, *_ = np.linalg.lstsq(A, t, rcond=None)
        return t - A @ b

    ey, ex = res(ry), res(rx)
    den = np.sqrt((ey**2).sum() * (ex**2).sum())
    return float((ey * ex).sum() / den) if den > 0 else np.nan


# ---------------------------------------------------------------------------
# window statistics
# ---------------------------------------------------------------------------


def residual_stats(x: np.ndarray, lab: np.ndarray, Z: np.ndarray) -> dict:
    """S3 and MST bank assortativity of the residuals of x on Z."""
    res = bc.residualize(x, Z)
    keep = np.isfinite(res).sum(axis=0) >= 12
    c = np.full((x.shape[1], x.shape[1]), np.nan)
    c[np.ix_(keep, keep)] = bc.window_corr(res[:, keep])
    u, v, _ = tree(c)
    return {"s3": bc.s3(c, lab), "assort": assortativity(u, v, lab)}


def raw_stats(x: np.ndarray, lab: np.ndarray) -> dict:
    c = bc.window_corr(x)
    u, v, d = tree(c)
    return {"s3": bc.s3(c, lab), "assort": assortativity(u, v, lab), "corr": c, "tree": (u, v, d)}


def centrality_stat(x: np.ndarray, Z: np.ndarray, focal: list[int], close: np.ndarray, pc1_scores, pc1_abs_load) -> float:
    e = exposures(x, Z, focal, pc1_scores)
    return partial_spearman(close, e, pc1_abs_load)


def split_ari(corr: np.ndarray, lab: np.ndarray) -> float:
    u, v, d = tree(corr)
    return ari(fiedler_split(corr.shape[0], u, v, d), lab)


def structural_split_test(bw, rng: np.random.Generator, reps: int = 199, corr: np.ndarray | None = None) -> dict:
    """ARI of the unsupervised MST split with the bank label against structural-null surrogates."""
    lab = bw.attrs["bank"]
    if corr is None:
        corr = bc.window_corr(bw.x)
    obs = split_ari(corr, lab)
    fit, res = bc.confounder_fit(bw.x, bw.attrs["bd"], bw.attrs["foreign"])
    null = np.array([split_ari(bc.window_corr(fa.factor_surrogate(fit, res, rng, "block", 6, 4)), lab) for _ in range(reps)])
    null = null[np.isfinite(null)]
    return {"ari": obs, "null_mean": float(null.mean()), "p": (1 + int((null >= obs).sum())) / (len(null) + 1)}


def n_components(n: int, u: np.ndarray, v: np.ndarray) -> int:
    g = coo_matrix((np.ones(len(u)), (u, v)), shape=(n, n))
    return int(connected_components(g, directed=False)[0])


MARGIN_FOCAL = [0, 1]  # columns of the lagged factor matrix: dIM5_t, dIM5_{t-1}


HEDGE_FOCAL = [2, 3]


def window_prep(bw) -> dict:
    lab = bw.attrs["bank"]
    r = raw_stats(bw.x, lab)
    u, v, d = r["tree"]
    close = closeness(bw.x.shape[1], u, v, d)
    F, L, _, _ = fa.em_pca(fa.normal_scores(bw.x), 1)
    return {"x": bw.x, "lab": lab, "s3": r["s3"], "assort": r["assort"], "close": close, "pc1": F[:, 0], "pc1abs": np.abs(L[:, 0])}


def factor_stats(preps: list[dict], rows: list[np.ndarray], Zfull: np.ndarray, focal=MARGIN_FOCAL) -> dict:
    """Sums over windows of residual - raw S3 and assortativity; mean partial correlation."""
    d_s3, d_as, pc, per = 0.0, 0.0, [], []
    for p, rw in zip(preps, rows, strict=True):
        Z = Zfull[rw]
        r = residual_stats(p["x"], p["lab"], Z)
        c = centrality_stat(p["x"], Z, focal, p["close"], p["pc1"], p["pc1abs"])
        d_s3 += r["s3"] - p["s3"]
        d_as += r["assort"] - p["assort"]
        pc.append(c)
        per.append(
            {
                "s3_raw": p["s3"],
                "s3_resid": r["s3"],
                "d_s3": r["s3"] - p["s3"],
                "assort_raw": p["assort"],
                "assort_resid": r["assort"],
                "d_assort": r["assort"] - p["assort"],
                "partial": c,
            }
        )
    return {"S1": d_s3, "S2": d_as, "S4": float(np.nanmean(pc)), "per_window": per}


def shift_test(preps, rows, F: np.ndarray, focal=MARGIN_FOCAL) -> dict:
    obs = factor_stats(preps, rows, lagged(F, 1, circular=True), focal)
    null = {k: [] for k in ("S1", "S2", "S4")}
    for k in valid_shifts(len(F), 12):
        s = factor_stats(preps, rows, lagged(shift_factors(F, k), 1, circular=True), focal)
        for key in null:
            null[key].append(s[key])
    out = {"per_window": obs["per_window"], "n_shifts": len(null["S1"]), "null": null}
    for key, side in (("S1", "lower"), ("S2", "lower"), ("S4", "upper")):
        nv = np.asarray(null[key], float)
        nv = nv[np.isfinite(nv)]
        o = obs[key]
        hits = (nv <= o).sum() if side == "lower" else (nv >= o).sum()
        out[key] = {"stat": o, "null_mean": float(nv.mean()), "null_sd": float(nv.std()), "p": (1 + int(hits)) / (len(nv) + 1)}
    return out

"""Community methods for a weak two-group structure (docs/plans/analysis_plan_communities.md)."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from scipy import stats
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

from fcm_network.groups import bankcluster as bc
from fcm_network.mechanism import purging as mm
from fcm_network.networks import factors as fa
from fcm_network.networks.fastnet import mst_edges, pairwise_corr, remove_market_mode, tree_stats

# ---------------------------------------------------------------------------
# residual correlations and partitions
# ---------------------------------------------------------------------------


def resid_corr(x: np.ndarray) -> np.ndarray:
    """Spearman correlations of the market-mode-removed series (NaN for short overlaps)."""
    return bc.window_corr(remove_market_mode(x))


def fisher_z(c: np.ndarray) -> np.ndarray:
    return np.arctanh(np.clip(c, -0.999, 0.999))


def size_tercile(size: np.ndarray) -> np.ndarray:
    ok = np.isfinite(size)
    out = np.full(len(size), np.nan)
    q = np.nanquantile(size, [1 / 3, 2 / 3])
    out[ok] = np.digitize(size[ok], q)
    return out


@dataclass
class Dyads:
    i: np.ndarray
    j: np.ndarray
    Q: np.ndarray  # orthonormal basis of the node effects (their span contains the constant)
    n: int


_DYAD_CACHE: dict = {}


def dyads(z: np.ndarray) -> Dyads:
    """Dyads with a finite z and the node-effects basis; cached by the pattern of finite pairs
    (the same for every surrogate of a window, since surrogates keep the missing months)."""
    key = (len(z), np.isfinite(z[np.triu_indices(len(z), 1)]).tobytes())
    hit = _DYAD_CACHE.get(key)
    if hit is not None:
        return hit
    if len(_DYAD_CACHE) > 64:
        _DYAD_CACHE.clear()
    dy = _dyads(z)
    _DYAD_CACHE[key] = dy
    return dy


def _dyads(z: np.ndarray) -> Dyads:
    n = len(z)
    iu, ju = np.triu_indices(n, 1)
    ok = np.isfinite(z[iu, ju])
    i, j = iu[ok], ju[ok]
    D = np.zeros((len(i), n))
    D[np.arange(len(i)), i] = 1.0
    D[np.arange(len(i)), j] = 1.0
    Q, _ = np.linalg.qr(D)
    return Dyads(i, j, Q, n)


def _resid(Q: np.ndarray, M: np.ndarray) -> np.ndarray:
    return M - Q @ (Q.T @ M)


def group_columns(dy: Dyads, g: np.ndarray) -> np.ndarray:
    gi, gj = g[dy.i], g[dy.j]
    cols = []
    for c in np.unique(g[np.isfinite(g)]):
        if (g == c).sum() >= 2:
            cols.append(((gi == c) & (gj == c)).astype(float))
    return np.column_stack(cols) if cols else np.zeros((len(dy.i), 0))


def gain(dy: Dyads, zv: np.ndarray, g: np.ndarray) -> float:
    """Increase in R^2 of z over the node-effects model from same-group indicators of g."""
    r = _resid(dy.Q, zv[:, None])[:, 0]
    B = _resid(dy.Q, group_columns(dy, g))
    if B.shape[1] == 0:
        return 0.0
    b, *_ = np.linalg.lstsq(B, r, rcond=None)
    tss = ((zv - zv.mean()) ** 2).sum()
    return float(((B @ b) ** 2).sum() / tss) if tss > 0 else np.nan


def partitions(bw) -> dict:
    a = bw.attrs
    return {"bank": a["bank"], "bd": a["bd"], "foreign": a["foreign"], "size": size_tercile(bw.size)}


def e1_stat(x: np.ndarray, parts: dict) -> dict:
    z = fisher_z(resid_corr(x))
    dy = dyads(z)
    zv = z[dy.i, dy.j]
    gains = {k: gain(dy, zv, g) for k, g in parts.items()}
    gains["D"] = gains["bank"] - max(gains["bd"], gains["foreign"], gains["size"])
    return gains


def stratified_perm_gain(x: np.ndarray, parts: dict, rng: np.random.Generator, reps: int = 999) -> float:
    """BESTest-style p for the bank gain: bank labels permuted within bd x foreign x size cells."""
    z = fisher_z(resid_corr(x))
    dy = dyads(z)
    zv = z[dy.i, dy.j]
    lab = parts["bank"]
    obs = gain(dy, zv, lab)
    cell = np.nan_to_num(parts["bd"], nan=9) * 100 + np.nan_to_num(parts["foreign"], nan=9) * 10 + np.nan_to_num(parts["size"], nan=9)
    null = np.empty(reps)
    for r in range(reps):
        p = lab.copy()
        for c in np.unique(cell):
            m = np.flatnonzero(cell == c)
            p[m] = lab[rng.permutation(m)]
        null[r] = gain(dy, zv, p)
    return (1 + int((null >= obs).sum())) / (reps + 1)


# ---------------------------------------------------------------------------
# E3 semi-supervised score, E4 residual eigenvalue, E5 hierarchical clustering
# ---------------------------------------------------------------------------


def loo_scores(c: np.ndarray, lab: np.ndarray) -> np.ndarray:
    n = len(c)
    out = np.full(n, np.nan)
    for i in range(n):
        others = np.arange(n) != i
        b = others & (lab == 1)
        nb = others & (lab == 0)
        if b.sum() and nb.sum():
            out[i] = np.nanmean(c[i, b]) - np.nanmean(c[i, nb])
    return out


def auc(score: np.ndarray, lab: np.ndarray) -> float:
    ok = np.isfinite(score) & np.isfinite(lab)
    s, y = score[ok], lab[ok]
    n1, n0 = (y == 1).sum(), (y == 0).sum()
    if n1 == 0 or n0 == 0:
        return np.nan
    r = stats.rankdata(s)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def e3_stat(x: np.ndarray, lab: np.ndarray) -> float:
    return auc(loo_scores(resid_corr(x), lab), lab)


def residual_matrix(x: np.ndarray, parts: dict) -> np.ndarray:
    z = fisher_z(resid_corr(x))
    dy = dyads(z)
    zv = z[dy.i, dy.j]
    B = np.column_stack([group_columns(dy, parts[k]) for k in ("bank", "bd", "foreign")])
    A = np.column_stack([dy.Q, B])
    b, *_ = np.linalg.lstsq(A, zv, rcond=None)
    r = zv - A @ b
    R = np.zeros_like(z)
    R[dy.i, dy.j] = r
    R[dy.j, dy.i] = r
    return R


def e4_stat(x: np.ndarray, parts: dict) -> float:
    return float(np.linalg.eigvalsh(residual_matrix(x, parts))[-1])


def mantegna(c: np.ndarray) -> np.ndarray:
    d = np.sqrt(np.clip(2 * (1 - np.where(np.isfinite(c), c, 0.0)), 0, None))
    np.fill_diagonal(d, 0.0)
    return d


def linkage_ari(c: np.ndarray, lab: np.ndarray, method: str = "average", ks=range(2, 9)) -> float:
    Z = linkage(squareform(mantegna(c), checks=False), method=method)
    return float(np.mean([mm.ari(fcluster(Z, k, "maxclust"), lab) for k in ks]))


def e5_stat(x: np.ndarray, lab: np.ndarray) -> float:
    return linkage_ari(bc.window_corr(x), lab, "average")


def stable_forest(x: np.ndarray, lab: np.ndarray, rng: np.random.Generator, reps: int = 100, thr: float = 0.5) -> dict:
    """Bootstrap edge support of the MST; ARI of the stable forest's components with the label."""
    n = x.shape[1]
    T = x.shape[0]
    count = {}
    for _ in range(reps):
        xs = x[rng.integers(0, T, T)]
        c, _ = pairwise_corr(xs, 12, "spearman")
        keep, u, v, _ = mst_edges(c)
        for a, b in zip(u, v, strict=True):
            e = (min(a, b), max(a, b))
            count[e] = count.get(e, 0) + 1
    stable = [e for e, k in count.items() if k / reps >= thr]
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in stable:
        parent[find(a)] = find(b)
    roots = np.array([find(a) for a in range(n)])
    sizes = np.bincount(roots, minlength=n)
    comp = np.where(sizes[roots] >= 2, roots, -1)
    same = [lab[a] == lab[b] for a, b in stable if np.isfinite(lab[a]) and np.isfinite(lab[b])]
    return {
        "n_stable_edges": len(stable),
        "ari_components": mm.ari(comp, lab),
        "share_same_type": float(np.mean(same)) if same else np.nan,
    }


# ---------------------------------------------------------------------------
# null generators
# ---------------------------------------------------------------------------


def _loo_group_mean(zz, mask, members, j):
    m = members.copy()
    m[j] = False
    cnt = (mask[:, m]).sum(axis=1)
    s = zz[:, m].sum(axis=1)
    return np.where(cnt > 0, s / np.maximum(cnt, 1), np.nan)


def group_fit(x: np.ndarray, groups: list[np.ndarray]):
    """Each firm on a market factor and one leave-one-out group factor per partition in ``groups``."""
    z = fa.standardize(fa.normal_scores(x))
    mask = np.isfinite(z)
    zz = np.where(mask, z, 0.0)
    T, n = z.shape
    fitted = np.zeros_like(z)
    resid = np.full_like(z, np.nan)
    allm = np.ones(n, bool)
    for j in range(n):
        cols = [np.ones(T), _loo_group_mean(zz, mask, allm, j)]
        for lab in groups:
            if np.isfinite(lab[j]):
                cols.append(_loo_group_mean(zz, mask, np.isfinite(lab) & (lab == lab[j]), j))
        A = np.column_stack(cols)
        ok = mask[:, j] & np.isfinite(A).all(axis=1)
        if ok.sum() <= A.shape[1] + 2:
            resid[mask[:, j], j] = z[mask[:, j], j]
            continue
        b, *_ = np.linalg.lstsq(A[ok], z[ok, j], rcond=None)
        fj = np.where(np.isfinite(A).all(axis=1), A @ b, 0.0)
        fitted[:, j] = fj
        resid[mask[:, j], j] = z[mask[:, j], j] - fj[mask[:, j]]
    return fitted, resid


def surrogates(bw, rng: np.random.Generator, reps: int, with_bank: bool = False):
    groups = [bw.attrs["bd"], bw.attrs["foreign"]] + ([bw.attrs["bank"]] if with_bank else [])
    fit, res = group_fit(bw.x, groups)
    for _ in range(reps):
        yield fa.factor_surrogate(fit, res, rng, "block", 6, 2 + len(groups))


def window_tests(bw, rng: np.random.Generator, reps: int = 199) -> dict:
    """E1, E3, E5a against the structural null and E4 against the bank-augmented null."""
    parts = partitions(bw)
    lab = parts["bank"]
    obs = {"E1": e1_stat(bw.x, parts), "E3": e3_stat(bw.x, lab), "E4": e4_stat(bw.x, parts), "E5a": e5_stat(bw.x, lab)}
    null = {"E1": [], "E3": [], "E5a": [], "E4": []}
    for xs in surrogates(bw, rng, reps):
        null["E1"].append(e1_stat(xs, parts)["D"])
        null["E3"].append(e3_stat(xs, lab))
        null["E5a"].append(e5_stat(xs, lab))
    for xs in surrogates(bw, rng, reps, with_bank=True):
        null["E4"].append(e4_stat(xs, parts))
    p = {}
    for k, o in (("E1", obs["E1"]["D"]), ("E3", obs["E3"]), ("E4", obs["E4"]), ("E5a", obs["E5a"])):
        nv = np.asarray(null[k], float)
        nv = nv[np.isfinite(nv)]
        p[k] = (1 + int((nv >= o).sum())) / (len(nv) + 1)
    return {"obs": obs, "p": p}


# ---------------------------------------------------------------------------
# E2 pooling over layers
# ---------------------------------------------------------------------------


def pooled_split(layers: list[tuple[np.ndarray, np.ndarray]], ids: np.ndarray, min_layers: int = 4):
    """Debiased sum of squared residual-correlation matrices over layers (ids index the union)."""
    pos = {k: i for i, k in enumerate(ids)}
    N = len(ids)
    S = np.zeros((N, N))
    present = np.zeros(N)
    meanrow = np.zeros(N)
    for lid, c in layers:
        A = np.where(np.isfinite(c), c, 0.0)
        np.fill_diagonal(A, 0.0)
        idx = np.array([pos[k] for k in lid])
        A2 = A @ A
        np.fill_diagonal(A2, 0.0)
        S[np.ix_(idx, idx)] += A2
        present[idx] += 1
        meanrow[idx] += A.sum(axis=1) / max(len(lid) - 1, 1)
    keep = present >= min_layers
    if keep.sum() < 3:
        return keep, np.zeros(int(keep.sum()), int)
    Sk = S[np.ix_(keep, keep)]
    m = meanrow[keep] / present[keep]
    m = m / np.linalg.norm(m) if np.linalg.norm(m) > 0 else m
    P = np.eye(len(m)) - np.outer(m, m)
    vals, vecs = np.linalg.eigh(P @ Sk @ P)
    split = (vecs[:, -1] > 0).astype(int)
    return keep, split


def simulate(bw, rng: np.random.Generator, delta: float = 0.0, bank_load: float = 0.0, size_grad: float = 0.0):
    """Confounded window (netext.simulate_window) plus an optional size-gradient factor."""
    from fcm_network.groups.extensions import simulate_window

    sim = simulate_window(bw, rng, delta, bank_load)
    if size_grad:
        T, n = bw.x.shape
        s = np.nan_to_num((bw.size - np.nanmean(bw.size)) / np.nanstd(bw.size))
        x = sim.x + size_grad * np.outer(rng.standard_normal(T), s)
        sim = replace(sim, x=np.where(np.isfinite(bw.x), x, np.nan))
    return sim


# ---------------------------------------------------------------------------
# C1, C2 global-position centralities of the MST
# ---------------------------------------------------------------------------


def global_centrality(x: np.ndarray, share: np.ndarray) -> dict:
    c, _ = pairwise_corr(x, 12, "spearman")
    keep, u, v, w = mst_edges(c)
    n = len(keep)
    out = {"C1": np.nan, "C2": np.nan}
    if n < 4:
        return out
    idx = {k: i for i, k in enumerate(keep)}
    ui = np.array([idx[k] for k in u])
    vi = np.array([idx[k] for k in v])
    A = np.zeros((n, n))
    A[ui, vi] = A[vi, ui] = 1.0
    ev = np.abs(np.linalg.eigh(A)[1][:, -1])
    sh = share[keep]
    ok = np.isfinite(sh)
    out["C1"] = float(stats.spearmanr(sh[ok], ev[ok])[0]) if ok.sum() > 3 else np.nan
    out["C2"] = tree_stats(n, ui, vi, w).get("spectral_centralization", np.nan)
    return out

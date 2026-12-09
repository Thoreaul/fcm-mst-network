"""Detectability, spectral and partial-correlation trees, directed trees, VAR connectedness
(docs/plans/analysis_plan_network_extensions.md).

Every network object is a minimum spanning tree (MST) or a minimum spanning
arborescence (directed MST).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from fcm_network.groups import bankcluster as bc
from fcm_network.mechanism import purging as mm
from fcm_network.networks import factors as fa
from fcm_network.networks.fastnet import pairwise_corr, remove_market_mode

# ---------------------------------------------------------------------------
# random-matrix quantities
# ---------------------------------------------------------------------------


def t_eff(x: np.ndarray) -> float:
    """Median number of observed months per column."""
    return float(np.median(np.isfinite(x).sum(axis=0)))


def mp_edge(gamma: float) -> float:
    """Upper edge of the Marchenko-Pastur law for a correlation matrix with n / T = gamma."""
    return (1.0 + np.sqrt(gamma)) ** 2


def clean_corr(c: np.ndarray) -> np.ndarray:
    """NaN off-diagonal entries set to 0, unit diagonal."""
    c = np.where(np.isfinite(c), c, 0.0)
    np.fill_diagonal(c, 1.0)
    return (c + c.T) / 2


def market_removed_corr(x: np.ndarray) -> np.ndarray:
    return bc.window_corr(remove_market_mode(x))


def spectral_split(c: np.ndarray, gamma: float) -> np.ndarray:
    """Two groups from the leading eigenvector above the MP edge; all -1 if none is above."""
    vals, vecs = np.linalg.eigh(clean_corr(c))
    keep = vals > mp_edge(gamma)
    if not keep.any():
        return np.full(len(c), -1)
    v = vecs[:, np.argmax(np.where(keep, vals, -np.inf))]
    return (v > 0).astype(int)


def spectral_ari(x: np.ndarray, lab: np.ndarray, gamma: float) -> float:
    split = spectral_split(market_removed_corr(x), gamma)
    return 0.0 if (split < 0).all() else mm.ari(split, lab)


def spectrum_summary(x: np.ndarray, lab: np.ndarray, gamma: float) -> dict:
    """Eigenvalues above the MP edge and the best |correlation| of their eigenvectors with the bank label."""
    vals, vecs = np.linalg.eigh(clean_corr(market_removed_corr(x)))
    edge = mp_edge(gamma)
    above = np.flatnonzero(vals > edge)
    ok = np.isfinite(lab)
    best = 0.0
    for i in above:
        r = np.corrcoef(vecs[ok, i], lab[ok])[0, 1]
        best = max(best, abs(r)) if np.isfinite(r) else best
    return {"mp_edge": edge, "top_eigenvalue": float(vals[-1]), "n_above_edge": int(len(above)), "best_abs_corr_with_bank": best}


def detectability(x: np.ndarray, lab: np.ndarray, excess: float) -> dict:
    """theta_hat / sqrt(gamma) for a bank block whose excess correlation is ``excess``."""
    n, te = x.shape[1], t_eff(x)
    gamma = n / te
    k = int(np.nansum(lab == 1))
    a2 = max(excess, 0.0)
    theta = k * a2 / (1 - a2)
    return {"n": n, "T_eff": te, "gamma": gamma, "k_bank": k, "a2": a2, "theta": theta, "ratio": theta / np.sqrt(gamma)}


# ---------------------------------------------------------------------------
# partial-correlation MST
# ---------------------------------------------------------------------------


def partial_corr(c: np.ndarray, delta: float = 0.5) -> np.ndarray:
    """Partial correlations from the PSD-projected correlation matrix shrunk towards I."""
    c = clean_corr(c)
    vals, vecs = np.linalg.eigh(c)
    c = (vecs * np.clip(vals, 0, None)) @ vecs.T
    d = np.sqrt(np.clip(np.diag(c), 1e-12, None))
    c = c / np.outer(d, d)
    cs = (1 - delta) * c + delta * np.eye(len(c))
    p = np.linalg.inv(cs)
    dp = np.sqrt(np.diag(p))
    r = -p / np.outer(dp, dp)
    np.fill_diagonal(r, 1.0)
    return r


def pc_assort(x: np.ndarray, lab: np.ndarray, delta: float = 0.5) -> float:
    r = partial_corr(bc.window_corr(x), delta)
    u, v, _ = mm.tree(r)
    return mm.assortativity(u, v, lab)


# ---------------------------------------------------------------------------
# directed MST (minimum spanning arborescence) of lead-lag correlations
# ---------------------------------------------------------------------------


def prewhiten(x: np.ndarray) -> np.ndarray:
    """AR(1) residuals of each column over its consecutive observed months (NaN elsewhere)."""
    out = np.full_like(x, np.nan)
    for j in range(x.shape[1]):
        y = x[:, j]
        ok = np.isfinite(y[1:]) & np.isfinite(y[:-1])
        if ok.sum() < 8:
            continue
        a, b = y[:-1][ok], y[1:][ok]
        a0, b0 = a - a.mean(), b - b.mean()
        phi = (a0 * b0).sum() / (a0 * a0).sum() if (a0 * a0).sum() > 0 else 0.0
        e = np.full(len(y) - 1, np.nan)
        e[ok] = b - b.mean() - phi * (a - a.mean())
        out[1:, j] = e
    return out


def leadlag(x: np.ndarray, min_overlap: int = 12) -> np.ndarray:
    """W[i, j] = Spearman correlation of e_i(t-1) with e_j(t) (i leads j); NaN if too few pairs."""
    e = prewhiten(remove_market_mode(x))
    n = e.shape[1]
    stacked = np.column_stack([e[:-1], e[1:]])
    c, _ = pairwise_corr(stacked, min_overlap, "spearman")
    w = c[:n, n:].copy()
    np.fill_diagonal(w, np.nan)
    return w


def _edmonds(C: np.ndarray, root: int) -> np.ndarray:
    """Chu-Liu/Edmonds minimum arborescence on a dense cost matrix (C[i, j] = cost of i -> j,
    inf if absent); returns parent[j] (parent[root] = -1)."""
    n = len(C)
    C = C.copy()
    np.fill_diagonal(C, np.inf)
    C[:, root] = np.inf
    parent = np.argmin(C, axis=0)
    parent[root] = -1
    # find a cycle
    color = np.zeros(n, int)
    cycle = None
    for start in range(n):
        path, v = [], start
        while v != -1 and color[v] == 0:
            color[v] = 1
            path.append(v)
            v = parent[v]
        if v != -1 and color[v] == 1:
            cycle = path[path.index(v) :]
        for u in path:
            color[u] = 2
        if cycle is not None:
            break
    if cycle is None:
        return parent
    cyc = np.zeros(n, bool)
    cyc[cycle] = True
    rest = np.flatnonzero(~cyc)
    m = len(rest)  # new node m is the contracted cycle
    idx = {int(v): i for i, v in enumerate(rest)}
    D = np.full((m + 1, m + 1), np.inf)
    D[:m, :m] = C[np.ix_(rest, rest)]
    w_in = C[parent[cycle], cycle]  # cost of the cycle edge into each cycle node
    enter = C[np.ix_(rest, cycle)] - w_in[None, :]  # entering the cycle at each node
    D[:m, m] = enter.min(axis=1)
    enter_at = np.array(cycle)[enter.argmin(axis=1)]
    leave = C[np.ix_(cycle, rest)]
    D[m, :m] = leave.min(axis=0)
    leave_from = np.array(cycle)[leave.argmin(axis=0)]
    sub = _edmonds(D, idx[root])
    out = parent.copy()
    for i, v in enumerate(rest):
        pi = sub[i]
        if pi == -1:
            out[v] = -1
        elif pi == m:
            out[v] = leave_from[i]
        else:
            out[v] = rest[pi]
    u = rest[sub[m]] if sub[m] != m else -1
    j = enter_at[idx[int(u)]] if u != -1 else None
    for v in cycle:
        out[v] = parent[v]
    if j is not None:
        out[j] = u
    return out


def arborescence(w: np.ndarray) -> list[tuple[int, int]]:
    """Minimum spanning arborescence (free root) of the distance sqrt(2(1 - w)).

    A virtual root with a large cost to every node picks the root: the optimum
    uses exactly one virtual edge. Pairs without a weight are not edges; if the
    graph has no spanning arborescence, nodes left attached only to the virtual
    root become extra roots.
    """
    n = len(w)
    d = np.sqrt(np.clip(2 * (1 - w), 0, None))
    big = 1e3
    C = np.full((n + 1, n + 1), np.inf)
    C[:n, :n] = np.where(np.isfinite(d), d, np.inf)
    C[n, :n] = big
    parent = _edmonds(C, n)
    return [(int(parent[j]), j) for j in range(n) if parent[j] not in (-1, n)]


def net_bank_lead(edges, lab: np.ndarray, w: np.ndarray) -> float:
    """Weighted net bank lead: (sum of lead-lag weights on bank -> non-bank edges minus those on
    non-bank -> bank edges) / number of edges (amendment X-1: every node except the root gets a
    parent, so unweighted counts are dominated by noise parents)."""
    if not edges:
        return np.nan
    s = 0.0
    for i, j in edges:
        if lab[i] == 1 and lab[j] == 0:
            s += w[i, j]
        elif lab[i] == 0 and lab[j] == 1:
            s -= w[i, j]
    return s / len(edges)


def directed_summary(edges, lab: np.ndarray, top5: np.ndarray) -> dict:
    heads = {j for _, j in edges}
    roots = [i for i in range(len(lab)) if i not in heads and any(e[0] == i for e in edges)]
    out_deg = np.zeros(len(lab))
    for i, _ in edges:
        out_deg[i] += 1
    bb = sum(1 for i, j in edges if lab[i] == 1 and lab[j] == 1)
    return {
        "share_bank_to_bank": bb / len(edges) if edges else np.nan,
        "root_is_top5_bank": bool(any(top5[r] for r in roots)),
        "mean_out_degree_top5": float(out_deg[top5].mean()) if top5.any() else np.nan,
        "mean_out_degree_others": float(out_deg[~top5].mean()),
    }


# ---------------------------------------------------------------------------
# window statistics on one panel (shared by real data, surrogates and simulations)
# ---------------------------------------------------------------------------


def window_stats(x: np.ndarray, lab: np.ndarray, gamma: float) -> dict:
    return {
        "s3": bc.s3(bc.window_corr(x), lab),
        "X2_ari": spectral_ari(x, lab, gamma),
        "X3_assort": pc_assort(x, lab),
        "X4_lead": _x4(x, lab),
    }


def _x4(x: np.ndarray, lab: np.ndarray) -> float:
    w = leadlag(x)
    return net_bank_lead(arborescence(w), lab, w)


def structural_surrogates(bw, rng: np.random.Generator, reps: int = 199):
    fit, res = bc.confounder_fit(bw.x, bw.attrs["bd"], bw.attrs["foreign"])
    for _ in range(reps):
        yield fa.factor_surrogate(fit, res, rng, "block", 6, 4)


def window_tests(bw, rng: np.random.Generator, reps: int = 199) -> dict:
    """Observed X2-X4 statistics and their structural-null draws for one window."""
    lab = bw.attrs["bank"]
    gamma = bw.x.shape[1] / t_eff(bw.x)
    obs = window_stats(bw.x, lab, gamma)
    null = [window_stats(xs, lab, gamma) for xs in structural_surrogates(bw, rng, reps)]
    out = {"obs": obs, "null": {k: np.array([d[k] for d in null], float) for k in obs}}
    for k in ("X2_ari", "X3_assort"):
        nv = out["null"][k][np.isfinite(out["null"][k])]
        out[f"{k}_p"] = (1 + int((nv >= obs[k]).sum())) / (len(nv) + 1)
    return out


def simulate_window(bw, rng: np.random.Generator, delta: float = 0.0, bank_load: float = 0.0, lead: float = 0.0):
    """Market factor with size-dependent loadings + broker-dealer / foreign blocks (delta) + a bank
    factor (bank_load) + non-bank loading ``lead`` on the bank factor's previous month; t(5) noise;
    the window's missing months."""
    T, n = bw.x.shape
    a = bw.attrs
    s = np.nan_to_num((bw.size - np.nanmean(bw.size)) / np.nanstd(bw.size))
    x = rng.standard_normal((T, 1)) * (0.5 + 0.15 * s) + rng.standard_t(5, size=(T, n)) / np.sqrt(5 / 3)
    for key in ("bd", "foreign"):
        x[:, np.nan_to_num(a[key]) == 1] += delta * rng.standard_normal((T, 1))
    bank = np.nan_to_num(a["bank"]) == 1
    nonbank = np.nan_to_num(a["bank"], nan=-1) == 0
    f = rng.standard_normal(T + 1)
    x[:, bank] += bank_load * f[1:, None]
    x[:, nonbank] += lead * f[:-1, None]
    return replace(bw, x=np.where(np.isfinite(bw.x), x, np.nan))


# ---------------------------------------------------------------------------
# VAR: Granger with a circular-shift null, Diebold-Yilmaz connectedness
# ---------------------------------------------------------------------------


def _lags(Y: np.ndarray, p: int) -> np.ndarray:
    return np.column_stack([np.roll(Y, k, axis=0) for k in range(1, p + 1)])


def granger_f(Y: np.ndarray, X: np.ndarray, p: int, caused: int, causing: list[int]) -> float:
    """F statistic for the lags of ``causing`` columns in the equation of ``caused`` (OLS)."""
    L = _lags(Y, p)[p:]
    y = Y[p:, caused]
    k = Y.shape[1]
    cols = [lag * k + c for lag in range(p) for c in range(k)]
    restr = [lag * k + c for lag in range(p) for c in causing]
    keep = [c for c in cols if c not in restr]
    A_u = np.column_stack([np.ones(len(y)), L[:, cols], X[p:]])
    A_r = np.column_stack([np.ones(len(y)), L[:, keep], X[p:]])
    ru = y - A_u @ np.linalg.lstsq(A_u, y, rcond=None)[0]
    rr = y - A_r @ np.linalg.lstsq(A_r, y, rcond=None)[0]
    q, dof = len(restr), len(y) - A_u.shape[1]
    return float(((rr @ rr - ru @ ru) / q) / ((ru @ ru) / dof))


def granger_shift(Y: np.ndarray, X: np.ndarray, p: int, caused: int, causing: list[int], min_shift: int = 12) -> dict:
    obs = granger_f(Y, X, p, caused, causing)
    T = len(Y)
    null = []
    for s in range(1, T):
        if min(s, T - s) < min_shift:
            continue
        Ys = Y.copy()
        Ys[:, causing] = np.roll(Y[:, causing], s, axis=0)
        null.append(granger_f(Ys, X, p, caused, causing))
    null = np.array(null)
    return {"F": obs, "p": (1 + int((null >= obs).sum())) / (len(null) + 1), "n_shifts": len(null)}


def var_fit(Y: np.ndarray, X: np.ndarray, p: int):
    """OLS VAR(p) with exogenous X: coefficient matrices A_1..A_p and residual covariance."""
    L = _lags(Y, p)[p:]
    A = np.column_stack([np.ones(len(L)), L, X[p:]])
    B = np.linalg.lstsq(A, Y[p:], rcond=None)[0]
    E = Y[p:] - A @ B
    k = Y.shape[1]
    coefs = [B[1 + lag * k : 1 + (lag + 1) * k].T for lag in range(p)]
    return coefs, np.cov(E.T)


def aic_order(Y: np.ndarray, X: np.ndarray, max_p: int = 6) -> int:
    best, bp = np.inf, 1
    T = len(Y) - max_p
    for p in range(1, max_p + 1):
        L = _lags(Y, p)[max_p:]
        A = np.column_stack([np.ones(T), L, X[max_p:]])
        E = Y[max_p:] - A @ np.linalg.lstsq(A, Y[max_p:], rcond=None)[0]
        S = E.T @ E / T
        aic = np.log(np.linalg.det(S)) + 2 * A.shape[1] * Y.shape[1] / T
        if aic < best:
            best, bp = aic, p
    return bp


def gfevd(coefs, sigma: np.ndarray, h: int = 10) -> np.ndarray:
    """Generalized FEVD (Pesaran-Shin), rows normalised to 1."""
    k = sigma.shape[0]
    p = len(coefs)
    psi = [np.eye(k)]
    for i in range(1, h):
        m = np.zeros((k, k))
        for j in range(1, min(i, p) + 1):
            m += coefs[j - 1] @ psi[i - j]
        psi.append(m)
    num = np.zeros((k, k))
    den = np.zeros(k)
    for m in psi:
        ms = m @ sigma
        num += ms**2 / np.diag(sigma)[None, :]
        den += np.diag(ms @ m.T)
    th = num / den[:, None]
    return th / th.sum(axis=1, keepdims=True)


def connectedness(th: np.ndarray) -> dict:
    k = len(th)
    off = th - np.diag(np.diag(th))
    to_others, from_others = off.sum(axis=0), off.sum(axis=1)
    return {"total": float(100 * off.sum() / k), "net": (100 * (to_others - from_others)).tolist()}

"""Confirmatory study: factor ladder, business-type clustering, breaks, crises.

Implements the tests of ``docs/plans/analysis_plan.md``. Every window is reduced to
a T x n growth matrix (normal scores are taken inside the factor fits), the
FCMs' mean market shares and their labels; each statistic is a function of
that input alone, so observed data and surrogates go through the same code.

Statistics (Section 4 of the plan)
    S1 tree length            mean Mantegna distance of the MST edges
    S2 share-degree           Spearman(mean share, MST degree)
    S3 bank block             mean rho(bank, bank) - mean rho(bank, nonbank)
    S4 join count             share of MST edges joining two FCMs of one type
    S5 degree centralization  Freeman, star = 1
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from fcm_network.config import Config
from fcm_network.data.panel import growth_col, share_col
from fcm_network.data.windows import Window
from fcm_network.networks import factors as fa
from fcm_network.networks.fastnet import mst_edges, pairwise_corr

STATS = ("tree_length", "share_degree", "bank_block", "join_count", "degree_centralization")


@dataclass
class WindowData:
    label: str
    end: pd.Timestamp
    x: np.ndarray  # T x n growth rates (NaN = missing)
    ids: np.ndarray
    share: np.ndarray
    bank: np.ndarray  # 1 bank, 0 nonbank, NaN unlabeled
    fcmbd: np.ndarray  # 1 FCM-BD, 0 FCM only, NaN unknown


def window_data(panel: pd.DataFrame, labels: pd.DataFrame, w: Window, cfg: Config, segment: str = "O") -> WindowData:
    """Growth matrix, shares and labels of the FCMs kept in window ``w``.

    Node filter as in the main pipeline: at least ``cfg.min_obs`` growth
    observations in the window and a growth rate in its last month.
    ``labels`` has columns ID_For, Date, bank, fcmbd (label in that month).
    """
    sub = panel[(panel["Date"] >= w.start) & (panel["Date"] <= w.end)]
    g = sub.pivot(index="Date", columns="ID_For", values=growth_col("Absolute Value", segment))
    g = g.reindex(pd.date_range(w.start, w.end, freq="MS"))
    keep = g.notna().sum() >= cfg.min_obs
    if cfg.require_alive_at_end:
        keep &= g.iloc[-1].notna()
    g = g.loc[:, keep]
    ids = g.columns.to_numpy()
    share = sub.groupby("ID_For")[share_col(segment)].mean().reindex(ids).to_numpy(float)
    lab = labels[labels["Date"] == w.end].drop_duplicates("ID_For").set_index("ID_For").reindex(ids)
    return WindowData(
        label=f"{w.start:%Y-%m}..{w.end:%Y-%m}",
        end=w.end,
        x=g.to_numpy(float),
        ids=ids,
        share=share,
        bank=lab["bank"].to_numpy(float),
        fcmbd=lab["fcmbd"].to_numpy(float),
    )


# ---------------------------------------------------------------------------
# statistics
# ---------------------------------------------------------------------------


def block_difference(corr: np.ndarray, lab: np.ndarray) -> float:
    """Mean correlation over pairs with both labels 1 minus mean over mixed pairs."""
    ok = np.isfinite(lab)
    one = ok & (lab == 1)
    zero = ok & (lab == 0)
    if one.sum() < 2 or zero.sum() < 1:
        return np.nan
    c11 = corr[np.ix_(one, one)]
    iu = np.triu_indices(one.sum(), 1)
    within = np.nanmean(c11[iu])
    across = np.nanmean(corr[np.ix_(one, zero)])
    return float(within - across)


def join_count(u: np.ndarray, v: np.ndarray, lab: np.ndarray) -> float:
    """Share of tree edges whose two labelled ends carry the same label."""
    lu, lv = lab[u], lab[v]
    ok = np.isfinite(lu) & np.isfinite(lv)
    return float((lu[ok] == lv[ok]).mean()) if ok.any() else np.nan


def window_statistics(x: np.ndarray, share: np.ndarray, lab: np.ndarray, min_overlap: int = 12) -> dict:
    """S1-S5 of one panel (observed or surrogate)."""
    corr, _ = pairwise_corr(x, min_overlap, "spearman")
    keep, u, v, w = mst_edges(corr)
    n = len(keep)
    deg = np.bincount(np.concatenate([u, v]), minlength=x.shape[1]).astype(float)[keep]
    out = {"n_nodes": n, "tree_length": float(np.mean(w)) if len(w) else np.nan}
    out["degree_centralization"] = (n * deg.max() - 2 * (n - 1)) / ((n - 1) * (n - 2)) if n > 3 else np.nan
    sh = share[keep]
    ok = np.isfinite(sh)
    out["share_degree"] = float(stats.spearmanr(sh[ok], deg[ok])[0]) if ok.sum() > 3 else np.nan
    out["bank_block"] = block_difference(corr, lab)
    out["join_count"] = join_count(u, v, lab)
    out["_corr"], out["_edges"], out["_deg"], out["_keep"] = corr, (u, v), deg, keep
    return out


def strata(share: np.ndarray, n_groups: int = 3) -> np.ndarray:
    """Share terciles (or ``n_groups`` quantile groups) used to stratify label permutations."""
    r = stats.rankdata(np.where(np.isfinite(share), share, -np.inf))
    return np.minimum((r - 1) * n_groups // len(r), n_groups - 1).astype(int)


def permute_within(lab: np.ndarray, groups: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Permute the labelled entries of ``lab`` within each group."""
    out = lab.copy()
    for g in np.unique(groups):
        idx = np.flatnonzero((groups == g) & np.isfinite(lab))
        out[idx] = lab[rng.permutation(idx)]
    return out


def label_tests(obs: dict, share: np.ndarray, lab: np.ndarray, rng: np.random.Generator, n_perm: int = 999) -> dict:
    """Stratified label-permutation tests of S3 and S4 (one-sided, larger = more clustering)."""
    corr, (u, v) = obs["_corr"], obs["_edges"]
    grp = strata(share)
    b0, j0 = block_difference(corr, lab), join_count(u, v, lab)
    bn, jn = np.empty(n_perm), np.empty(n_perm)
    for i in range(n_perm):
        lp = permute_within(lab, grp, rng)
        bn[i], jn[i] = block_difference(corr, lp), join_count(u, v, lp)
    return {
        "bank_block": b0,
        "bank_block_perm_mean": float(np.nanmean(bn)),
        "bank_block_p": (1 + int((bn >= b0).sum())) / (n_perm + 1) if np.isfinite(b0) else np.nan,
        "join_count": j0,
        "join_count_perm_mean": float(np.nanmean(jn)),
        "join_count_p": (1 + int((jn >= j0).sum())) / (n_perm + 1) if np.isfinite(j0) else np.nan,
    }


def partial_spearman(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Spearman correlation of a and b given c (rank-based partial correlation)."""
    ok = np.isfinite(a) & np.isfinite(b) & np.isfinite(c)
    if ok.sum() < 6:
        return np.nan
    r = np.corrcoef(np.vstack([stats.rankdata(a[ok]), stats.rankdata(b[ok]), stats.rankdata(c[ok])]))
    rab, rac, rbc = r[0, 1], r[0, 2], r[1, 2]
    return float((rab - rac * rbc) / np.sqrt((1 - rac**2) * (1 - rbc**2)))


# ---------------------------------------------------------------------------
# null ladder
# ---------------------------------------------------------------------------


def _summ(obs: float, null: np.ndarray, prefix: str) -> dict:
    null = null[np.isfinite(null)]
    if not np.isfinite(obs) or len(null) < 5:
        return {f"{prefix}_z": np.nan, f"{prefix}_p_upper": np.nan, f"{prefix}_p_lower": np.nan, f"{prefix}_null_mean": np.nan}
    sd = null.std(ddof=1)
    return {
        f"{prefix}_null_mean": float(null.mean()),
        f"{prefix}_null_sd": float(sd),
        f"{prefix}_z": float((obs - null.mean()) / sd) if sd > 0 else np.nan,
        f"{prefix}_p_upper": (1 + int((null >= obs).sum())) / (len(null) + 1),
        f"{prefix}_p_lower": (1 + int((null <= obs).sum())) / (len(null) + 1),
    }


def null_ladder(
    wd: WindowData,
    rng: np.random.Generator,
    ks: tuple[int, ...],
    reps: int = 99,
    mode: str = "block",
    block: int = 6,
    group_null: bool = True,
    min_overlap: int = 12,
    shrink: bool | str = "match",
) -> tuple[dict, dict]:
    """Observed S1-S5 and their z / p under each k-factor null (and the group null).

    Returns ``(row, observed)``; ``row`` has keys like ``k2_tree_length_z``.
    """
    obs = window_statistics(wd.x, wd.share, wd.bank, min_overlap)
    row = {s: obs[s] for s in STATS}
    row["n_nodes"] = obs["n_nodes"]
    z = fa.normal_scores(wd.x)
    fits = {}
    for k in ks:
        fit, res, tgt = fa.kfactor_null_fit(z, k, shrink)
        fits[f"k{k}"] = (fit, res, k, tgt)
    if group_null:
        fit, res, npar = fa.group_factor_fit(z, wd.bank)
        fits["grp"] = (fit, res, npar, None)
    for name, (fit, res, npar, tgt) in fits.items():
        acc = {s: np.empty(reps) for s in STATS}
        for b in range(reps):
            xs = fa.factor_surrogate(fit, res, rng, mode, block, npar, tgt)
            st = window_statistics(xs, wd.share, wd.bank, min_overlap)
            for s in STATS:
                acc[s][b] = st[s]
        for s in STATS:
            row.update(_summ(obs[s], acc[s], f"{name}_{s}"))
    return row, obs


def fisher(p) -> float:
    p = np.clip(np.asarray(p, float), 1e-4, 1)
    p = p[np.isfinite(p)]
    return float(stats.combine_pvalues(p, method="fisher").pvalue) if len(p) else np.nan


def stouffer(p) -> float:
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)
    p = p[np.isfinite(p)]
    return float(stats.combine_pvalues(p, method="stouffer").pvalue) if len(p) else np.nan


def exact_split_test(before, after) -> dict:
    """Two-sided exact permutation test of a difference in means between two small groups."""
    from itertools import combinations

    a, b = np.asarray(before, float), np.asarray(after, float)
    allv = np.concatenate([a, b])
    obs = b.mean() - a.mean()
    diffs = []
    for idx in combinations(range(len(allv)), len(b)):
        m = np.zeros(len(allv), bool)
        m[list(idx)] = True
        diffs.append(allv[m].mean() - allv[~m].mean())
    diffs = np.array(diffs)
    return {"diff_after_minus_before": float(obs), "p_two_sided": float((np.abs(diffs) >= abs(obs) - 1e-12).mean()), "n_splits": len(diffs)}


def circular_shift_test(x: np.ndarray, y: np.ndarray, min_shift: int, alternative: str = "less") -> dict:
    """Spearman correlation of two series, with a null from circular shifts of y.

    Shifts closer than ``min_shift`` (in either direction) are excluded so the
    shifted series does not overlap the original alignment. Keeps the
    autocorrelation of both series (Theiler-type surrogate).
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    n = len(x)
    obs = stats.spearmanr(x, y)[0]
    shifts = [s for s in range(1, n) if min(s, n - s) >= min_shift]
    null = np.array([stats.spearmanr(x, np.roll(y, s))[0] for s in shifts])
    p = (1 + int((null <= obs).sum() if alternative == "less" else (null >= obs).sum())) / (len(null) + 1)
    return {"rho": float(obs), "p": p, "n_shifts": len(shifts), "null_mean": float(null.mean())}


def run_window(
    wd: WindowData,
    seed: int,
    reps: int = 99,
    ks: tuple[int, ...] = (1, 2, 3, 4),
    n_perm_pa: int = 199,
    n_perm_lab: int = 999,
    iid_check: bool = False,
    min_overlap: int = 12,
) -> dict:
    """Everything the plan asks of one window, as one flat row."""
    rng = np.random.default_rng(seed)
    k_pa, lam, thr, pv = fa.parallel_analysis_classic(wd.x, rng, n_perm=n_perm_pa, min_overlap=min_overlap)
    k_use = max(k_pa, 1)
    ladder = tuple(sorted(set(ks) | {k_use}))
    row, obs = null_ladder(wd, rng, ladder, reps, "block", 6, True, min_overlap)
    row.update({"window": wd.label, "window_end": wd.end, "k_pa": k_pa, "k_use": k_use, "k_er": fa.eigenvalue_ratio(wd.x)})
    for i in range(3):
        row[f"eig{i + 1}"], row[f"eig{i + 1}_thr"], row[f"eig{i + 1}_p"] = float(lam[i]), float(thr[i]), float(pv[i])
    for s in STATS:  # the confirmatory rung, under a fixed name
        for suf in ("z", "p_upper", "p_lower", "null_mean"):
            row[f"kpa_{s}_{suf}"] = row.get(f"k{k_use}_{s}_{suf}", np.nan)
    for name, lab in (("bank", wd.bank), ("fcmbd", wd.fcmbd)):
        lt = label_tests(obs, wd.share, lab, rng, n_perm_lab)
        row.update({f"{name}_{k}": v for k, v in lt.items()})
        row[f"{name}_n_labelled"] = int(np.isfinite(lab).sum())
        row[f"{name}_share_ones"] = float(np.nanmean(lab)) if np.isfinite(lab).any() else np.nan
    z = fa.normal_scores(wd.x)
    _, L1, _, r1 = fa.em_pca(z, 1)
    snr = np.abs(L1[:, 0]) / np.nanstd(r1, axis=0)
    deg = np.full(len(wd.ids), np.nan)
    deg[obs["_keep"]] = obs["_deg"]
    row["share_degree_partial_snr"] = partial_spearman(wd.share, deg, snr)
    row["share_snr_rho"] = float(stats.spearmanr(wd.share, snr, nan_policy="omit")[0])
    if iid_check:
        sub, _ = null_ladder(wd, rng, (1, k_use), reps, "iid", 6, False, min_overlap)
        for k in (1, k_use):
            for s in ("tree_length", "share_degree"):
                for suf in ("z", "p_upper", "p_lower"):
                    row[f"iid_k{k}_{s}_{suf}"] = sub.get(f"k{k}_{s}_{suf}", np.nan)
    return row

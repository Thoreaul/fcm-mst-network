"""Robustness and mechanism tests for the bank cluster (docs/plans/analysis_plan_bank_clustering.md).

The confirmatory study found that bank-affiliated FCMs co-move more with each
other than with non-bank FCMs, beyond firm size. Bank affiliation is strongly
associated with broker-dealer registration and with a foreign parent, so this
module tests whether the cluster survives when those attributes are held
fixed, which FCMs drive it, how it depends on analysis choices, and whether
observable macro shocks explain it.

Main tools
    * a label-permutation test stratified jointly on size tercile and other
      binary attributes (an exact conditional test);
    * dyadic regression of pairwise Fisher-z correlations on pair attributes,
      with p-values from double semi-partialling QAP (Dekker, Krackhardt and
      Snijders 2007), which remains valid when the pair attributes are
      correlated with each other;
    * residualization of each firm's series on observed shocks before the
      correlations are computed.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from fcm_network.config import Config
from fcm_network.data.io import parse_month
from fcm_network.data.panel import growth_col, link_successions, share_col
from fcm_network.data.windows import Window
from fcm_network.networks import factors as fa
from fcm_network.networks.fastnet import pairwise_corr, remove_market_mode

EXCHANGE_DSROS = {"CME", "CBOT", "NYME", "KCBT", "NYCE", "NYBT", "EUXUS", "CEI"}
ATTRS = ("bank", "bd", "foreign", "exch")


def load_attributes(path: str, links: pd.DataFrame) -> pd.DataFrame:
    """Monthly FCM attributes from MainData: bank, bd, foreign, exch (1/0/NaN)."""
    cols = ["ID_For", "Year", "Month", "Bank/Nonbank", "FCM BD", "DSRO", "Country"]
    md = pd.read_excel(path, sheet_name="MainData", usecols=cols)
    md["Date"] = pd.to_datetime(
        {"year": pd.to_numeric(md["Year"], errors="coerce"), "month": md["Month"].map(parse_month), "day": 1}, errors="coerce"
    )
    md = md.dropna(subset=["ID_For", "Date"]).copy()
    md["ID_For"] = md["ID_For"].astype(int)
    md = link_successions(md, links)
    out = pd.DataFrame({"ID_For": md["ID_For"], "Date": md["Date"]})
    out["bank"] = md["Bank/Nonbank"].astype(str).str.strip().str.lower().map({"bank": 1.0, "nonbank": 0.0})
    reg = md["FCM BD"].astype(str).str.strip().str.upper()
    out["bd"] = np.where(reg.str.startswith("FCM BD"), 1.0, np.where(reg.isin(["FCM", "FCM SD"]), 0.0, np.nan))
    country = md["Country"].astype(str).str.strip()
    out["foreign"] = np.where(country.isin(["", "nan", "None"]), np.nan, (country != "USA").astype(float))
    dsro = md["DSRO"].astype(str).str.strip().str.upper()
    parts = dsro.str.split("/")
    out["exch"] = [
        np.nan if d in ("", "NAN", "NONE") else float(any(p in EXCHANGE_DSROS for p in ps)) for d, ps in zip(dsro, parts, strict=True)
    ]
    out["country"] = country
    return out.groupby(["ID_For", "Date"], as_index=False).first()


@dataclass
class BankWindow:
    label: str
    end: pd.Timestamp
    dates: pd.DatetimeIndex
    x: np.ndarray
    ids: np.ndarray
    size: np.ndarray  # log mean market share
    attrs: dict  # name -> array (1/0/NaN)
    country: np.ndarray


def bank_window(
    panel: pd.DataFrame,
    attrs: pd.DataFrame,
    w: Window,
    cfg: Config,
    segment: str = "O",
    min_obs: int | None = None,
) -> BankWindow:
    """Growth matrix, size and attributes of the FCMs kept in window ``w``."""
    min_obs = cfg.min_obs if min_obs is None else min_obs
    sub = panel[(panel["Date"] >= w.start) & (panel["Date"] <= w.end)]
    g = sub.pivot(index="Date", columns="ID_For", values=growth_col("Absolute Value", segment))
    dates = pd.date_range(w.start, w.end, freq="MS")
    g = g.reindex(dates)
    keep = g.notna().sum() >= min_obs
    if cfg.require_alive_at_end:
        keep &= g.iloc[-1].notna()
    g = g.loc[:, keep]
    ids = g.columns.to_numpy()
    share = sub.groupby("ID_For")[share_col(segment)].mean().reindex(ids).to_numpy(float)
    a = attrs[attrs["Date"] == w.end].drop_duplicates("ID_For").set_index("ID_For").reindex(ids)
    with np.errstate(divide="ignore"):
        size = np.log(np.where(share > 0, share, np.nan))
    return BankWindow(
        label=f"{w.start:%Y-%m}..{w.end:%Y-%m}",
        end=w.end,
        dates=dates,
        x=g.to_numpy(float),
        ids=ids,
        size=size,
        attrs={k: a[k].to_numpy(float) for k in ATTRS},
        country=a["country"].astype(str).to_numpy(),
    )


# ---------------------------------------------------------------------------
# block statistics and stratified permutation
# ---------------------------------------------------------------------------


def block_means(corr: np.ndarray, lab: np.ndarray) -> dict:
    """Mean correlation within label-1 pairs, within label-0 pairs and across."""
    one = np.isfinite(lab) & (lab == 1)
    zero = np.isfinite(lab) & (lab == 0)
    out = {"within_1": np.nan, "within_0": np.nan, "across": np.nan}
    if one.sum() >= 2:
        c = corr[np.ix_(one, one)]
        out["within_1"] = float(np.nanmean(c[np.triu_indices(one.sum(), 1)]))
    if zero.sum() >= 2:
        c = corr[np.ix_(zero, zero)]
        out["within_0"] = float(np.nanmean(c[np.triu_indices(zero.sum(), 1)]))
    if one.any() and zero.any():
        out["across"] = float(np.nanmean(corr[np.ix_(one, zero)]))
    return out


def s3(corr: np.ndarray, lab: np.ndarray) -> float:
    m = block_means(corr, lab)
    return m["within_1"] - m["across"]


def strata_codes(size: np.ndarray, *binaries: np.ndarray, n_size: int = 3) -> np.ndarray:
    """Joint stratum code from size quantile groups and binary attributes (NaN = own level)."""
    ok = np.isfinite(size)
    r = np.full(len(size), -1)
    if ok.any():
        ranks = pd.Series(size[ok]).rank(method="first").to_numpy()
        r[ok] = np.minimum(((ranks - 1) * n_size // ok.sum()).astype(int), n_size - 1)
    code = r.astype(np.int64) + 1
    for b in binaries:
        lev = np.where(np.isfinite(b), b, 2).astype(np.int64)
        code = code * 3 + lev
    return code


def stratified_test(corr: np.ndarray, lab: np.ndarray, strata: np.ndarray, rng: np.random.Generator, n_perm: int = 999) -> dict:
    """One-sided permutation test of S3 with labels permuted within strata."""
    obs = s3(corr, lab)
    null = np.empty(n_perm)
    idx_by = [np.flatnonzero((strata == s) & np.isfinite(lab)) for s in np.unique(strata)]
    for i in range(n_perm):
        lp = lab.copy()
        for idx in idx_by:
            if len(idx) > 1:
                lp[idx] = lab[rng.permutation(idx)]
        null[i] = s3(corr, lp)
    null = null[np.isfinite(null)]
    n_informative = int(sum(1 for idx in idx_by if len(idx) > 1 and 0 < np.nansum(lab[idx]) < len(idx)))
    return {
        "s3": obs,
        "s3_perm_mean": float(null.mean()) if len(null) else np.nan,
        "s3_excess": float(obs - null.mean()) if len(null) else np.nan,
        "p": (1 + int((null >= obs).sum())) / (len(null) + 1) if np.isfinite(obs) and len(null) else np.nan,
        "n_mixed_strata": n_informative,
    }


# ---------------------------------------------------------------------------
# dyadic regression with double semi-partialling QAP
# ---------------------------------------------------------------------------


def dyadic_design(bw: BankWindow, corr: np.ndarray, use_exch: bool = False):
    """Pair-level response (Fisher z of rho) and attribute matrices (n x n each)."""
    a = bw.attrs
    keep = np.isfinite(bw.size) & np.isfinite(a["bank"]) & np.isfinite(a["bd"]) & np.isfinite(a["foreign"])
    if use_exch:
        keep &= np.isfinite(a["exch"])
    idx = np.flatnonzero(keep)
    c = corr[np.ix_(idx, idx)]
    y = np.arctanh(np.clip(c, -0.999, 0.999))
    b, d, f = a["bank"][idx], a["bd"][idx], a["foreign"][idx]
    s = bw.size[idx]
    mats = {
        "both_bank": np.outer(b, b),
        "both_nonbank": np.outer(1 - b, 1 - b),
        "both_bd": np.outer(d, d),
        "both_foreign": np.outer(f, f),
        "size_sum": np.add.outer(s, s),
        "size_absdiff": np.abs(np.subtract.outer(s, s)),
    }
    if use_exch:
        e = a["exch"][idx]
        mats["both_exch"] = np.outer(e, e)
    return y, mats, idx


def _upper(m: np.ndarray, iu) -> np.ndarray:
    return m[iu]


def _ols_t(y: np.ndarray, X: np.ndarray, col: int) -> tuple[float, float]:
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    dof = len(y) - X.shape[1]
    s2 = resid @ resid / dof
    xtx_inv = np.linalg.pinv(X.T @ X)
    se = np.sqrt(s2 * xtx_inv[col, col])
    return float(beta[col]), float(beta[col] / se) if se > 0 else np.nan


def mrqap_dsp(y: np.ndarray, mats: dict, focal: str, rng: np.random.Generator, n_perm: int = 999) -> dict:
    """Coefficient of ``focal`` and its one-sided DSP-QAP p-value.

    The focal pair matrix is regressed on the other pair matrices; its residual
    matrix is permuted by rows and columns jointly (a relabelling of the nodes)
    and used in place of the focal regressor. The t-statistic of the observed
    residual is compared with the permutation distribution.
    """
    n = y.shape[0]
    iu = np.triu_indices(n, 1)
    yv = _upper(y, iu)
    ok = np.isfinite(yv)
    others = [k for k in mats if k != focal]
    Xo = np.column_stack([np.ones(len(yv))] + [_upper(mats[k], iu) for k in others])
    xf = _upper(mats[focal], iu)
    # residual of the focal regressor on the others, as a symmetric matrix
    bf, *_ = np.linalg.lstsq(Xo[ok], xf[ok], rcond=None)
    ef = xf - Xo @ bf
    E = np.zeros((n, n))
    E[iu] = ef
    E = E + E.T
    X_obs = np.column_stack([ef, Xo])
    coef_full, _ = _ols_t(yv[ok], np.column_stack([xf, Xo])[ok], 0)
    _, t_obs = _ols_t(yv[ok], X_obs[ok], 0)
    tn = np.empty(n_perm)
    for i in range(n_perm):
        p = rng.permutation(n)
        ep = E[np.ix_(p, p)][iu]
        _, tn[i] = _ols_t(yv[ok], np.column_stack([ep, Xo])[ok], 0)
    return {
        "coef": coef_full,
        "t": t_obs,
        "p": (1 + int((tn >= t_obs).sum())) / (n_perm + 1),
        "n_pairs": int(ok.sum()),
    }


# ---------------------------------------------------------------------------
# observed shocks and transforms
# ---------------------------------------------------------------------------


def residualize(x: np.ndarray, Z: np.ndarray, min_obs: int = 12) -> np.ndarray:
    """Residuals of each column of x (normal scores) on [1, Z] over its observed months."""
    z = fa.normal_scores(x)
    out = np.full_like(z, np.nan)
    A = np.column_stack([np.ones(len(Z)), Z])
    okz = np.isfinite(A).all(axis=1)
    for j in range(z.shape[1]):
        ok = np.isfinite(z[:, j]) & okz
        if ok.sum() < max(min_obs, A.shape[1] + 2):
            continue
        b, *_ = np.linalg.lstsq(A[ok], z[ok, j], rcond=None)
        out[ok, j] = z[ok, j] - A[ok] @ b
    return out


def window_corr(x: np.ndarray, method: str = "spearman", market: bool = False, min_overlap: int = 12) -> np.ndarray:
    if market:
        x = remove_market_mode(x)
    c, _ = pairwise_corr(x, min_overlap, method)
    return c


# ---------------------------------------------------------------------------
# tests that model the confounders explicitly (amendment B-1)
# ---------------------------------------------------------------------------


def _loo_group_mean(zz: np.ndarray, mask: np.ndarray, members: np.ndarray, j: int) -> np.ndarray:
    """Mean of the member columns in each month, leaving out column j."""
    m = members.copy()
    m[j] = False
    c = mask[:, m].sum(axis=1).astype(float)
    s = zz[:, m].sum(axis=1)
    return np.where(c > 0, s / np.where(c > 0, c, 1), np.nan)


def confounder_fit(x: np.ndarray, bd: np.ndarray, foreign: np.ndarray):
    """Each firm on a market factor and broker-dealer and foreign group factors.

    Factors are leave-one-out means of standardized normal scores over all
    firms, over firms with the same ``bd`` value and over firms with the same
    ``foreign`` value. Firm-specific loadings absorb size-related differences in
    exposure. No term depends on bank affiliation. Returns ``(fitted, resid)``.
    """
    z = fa.standardize(fa.normal_scores(x))
    mask = np.isfinite(z)
    zz = np.where(mask, z, 0.0)
    T, n = z.shape
    fitted = np.zeros_like(z)
    resid = np.full_like(z, np.nan)
    allm = np.ones(n, bool)
    for j in range(n):
        cols = [np.ones(T), _loo_group_mean(zz, mask, allm, j)]
        for lab in (bd, foreign):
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


def structural_null_test(bw: BankWindow, rng: np.random.Generator, reps: int = 499, corr: np.ndarray | None = None) -> dict:
    """S3 against surrogates from :func:`confounder_fit` (block-resampled residuals)."""
    lab = bw.attrs["bank"]
    if corr is None:
        corr = window_corr(bw.x)
    obs = s3(corr, lab)
    fit, res = confounder_fit(bw.x, bw.attrs["bd"], bw.attrs["foreign"])
    null = np.empty(reps)
    for i in range(reps):
        xs = fa.factor_surrogate(fit, res, rng, "block", 6, 4)
        null[i] = s3(window_corr(xs), lab)
    null = null[np.isfinite(null)]
    return {
        "s3": obs,
        "null_mean": float(null.mean()),
        "excess": float(obs - null.mean()),
        "p": (1 + int((null >= obs).sum())) / (len(null) + 1),
    }


def add_loading_product(bw: BankWindow, mats: dict, idx: np.ndarray) -> dict:
    """Add the product of first-factor loadings (a_i a_j) as a pair covariate."""
    _, L, _, _ = fa.em_pca(fa.normal_scores(bw.x), 1)
    a = L[idx, 0]
    out = dict(mats)
    out["loading_product"] = np.outer(a, a)
    return out

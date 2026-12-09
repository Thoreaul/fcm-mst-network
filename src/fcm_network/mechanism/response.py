"""Mechanism tests for the bank / non-bank divide (docs/plans/analysis_plan_volatility_response.md).

Two designs:

* **Aggregate flows (M1).** Value-weighted growth of bank and non-bank FCMs'
  customer funds, their difference, and their response to volatility shocks,
  with Newey-West errors and a circular-shift null of the shock series.
* **Differential sensitivity (M2, M3).** Two-way fixed-effects panel
  regressions of FCM growth on shock x attribute interactions. Month effects
  absorb every common shock, so only differences between FCMs are identified.
  The bank interactions are tested by permuting FCM-level bank labels within
  strata of size tercile, broker-dealer status and foreign parent. For speed,
  each FCM's interaction column is demeaned and residualized on the controls
  once; a permuted labelling is then a weighted sum of those columns
  (Frisch-Waugh-Lovell), so thousands of permutations cost seconds.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.api as sm

from fcm_network.groups.bankcluster import strata_codes

# ---------------------------------------------------------------------------
# fixed effects
# ---------------------------------------------------------------------------


def twoway_demean(v: np.ndarray, fi: np.ndarray, ti: np.ndarray, tol: float = 1e-11, max_iter: int = 5000) -> np.ndarray:
    """Remove unit and time means from v (unbalanced panel) by alternating projections."""
    v = np.asarray(v, float).copy()
    nf, nt = fi.max() + 1, ti.max() + 1
    cf = np.bincount(fi, minlength=nf).astype(float)
    ct = np.bincount(ti, minlength=nt).astype(float)
    for _ in range(max_iter):
        mf = np.bincount(fi, v, nf) / np.where(cf > 0, cf, 1)
        v -= mf[fi]
        mt = np.bincount(ti, v, nt) / np.where(ct > 0, ct, 1)
        v -= mt[ti]
        if np.abs(mf).max() < tol and np.abs(mt).max() < tol:
            break
    return v


def twoway_cluster_se(Xd: np.ndarray, resid: np.ndarray, fi: np.ndarray, ti: np.ndarray) -> np.ndarray:
    """Two-way cluster-robust s.e. (Cameron, Gelbach and Miller 2011): V_f + V_t - V_ft."""
    bread = np.linalg.pinv(Xd.T @ Xd)

    def meat(groups):
        u = Xd * resid[:, None]
        k = Xd.shape[1]
        s = np.zeros((groups.max() + 1, k))
        np.add.at(s, groups, u)
        return s.T @ s

    ft = fi.astype(np.int64) * (ti.max() + 1) + ti
    _, ft = np.unique(ft, return_inverse=True)
    V = bread @ (meat(fi) + meat(ti) - meat(ft)) @ bread
    return np.sqrt(np.clip(np.diag(V), 0, None))


def _ols(y, X):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ beta
    dof = max(len(y) - X.shape[1], 1)
    se = np.sqrt(np.clip(np.diag(np.linalg.pinv(X.T @ X)) * (r @ r) / dof, 0, None))
    return beta, se, r


# ---------------------------------------------------------------------------
# panel construction
# ---------------------------------------------------------------------------


def firm_month_panel(panel: pd.DataFrame, attrs: pd.DataFrame, shocks: pd.DataFrame, swap: pd.DataFrame | None = None) -> pd.DataFrame:
    """FCM-month rows with outcome, attributes and shocks.

    ``attrs``: ID_For, Date, bank, bd, foreign; ``shocks``: indexed by Date;
    ``swap``: ID_For, Date, swap (0/1). Outcome y = log(1 + growth of domestic
    funds), winsorized at the pooled 1st and 99th percentiles. Size is the log
    market share in the previous month, standardized within each month.
    """
    df = panel[["ID_For", "Date", "O", "share O", "growth Absolute Value O"]].copy()
    df = df.sort_values(["ID_For", "Date"])
    df["share_lag"] = df.groupby("ID_For")["share O"].shift(1)
    df = df[df["growth Absolute Value O"].notna() & (df["share_lag"] > 0)]
    y = np.log1p(df["growth Absolute Value O"])
    lo, hi = y.quantile([0.01, 0.99])
    df["y"] = y.clip(lo, hi)
    df["size"] = np.log(df["share_lag"])
    df["size"] = df.groupby("Date")["size"].transform(lambda s: (s - s.mean()) / s.std(ddof=0) if s.std(ddof=0) > 0 else s * 0)
    a = attrs[["ID_For", "Date", "bank", "bd", "foreign"]].drop_duplicates(["ID_For", "Date"])
    df = df.merge(a, on=["ID_For", "Date"], how="left")
    if swap is not None:
        df = df.merge(swap[["ID_For", "Date", "swap"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left")
        df["swap"] = df["swap"].fillna(0.0)
    df = df.merge(shocks, left_on="Date", right_index=True, how="left")
    modal = df.groupby("ID_For")["bank"].agg(lambda s: s.mode().iloc[0] if s.notna().any() else np.nan)
    df["bank_modal"] = df["ID_For"].map(modal)
    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# differential-sensitivity regression with label permutation
# ---------------------------------------------------------------------------


@dataclass
class FEDesign:
    df: pd.DataFrame
    fi: np.ndarray
    ti: np.ndarray
    firms: np.ndarray
    shocks: tuple[str, ...]
    controls: list[str]
    Cd: np.ndarray  # demeaned controls
    D: dict  # shock -> (n_obs x n_firms) demeaned, control-residualized firm-shock columns


def build_design(df: pd.DataFrame, shocks: tuple[str, ...], control_attrs: tuple[str, ...]) -> FEDesign:
    """Prepare the two-way FE design; rows with missing inputs are dropped."""
    need = ["y", "bank_modal", *shocks, *control_attrs]
    d = df.dropna(subset=need).reset_index(drop=True)
    firms, fi = np.unique(d["ID_For"].to_numpy(), return_inverse=True)
    _, ti = np.unique(d["Date"].to_numpy(), return_inverse=True)
    controls, cols = [], []
    for z in control_attrs:
        for s in shocks:
            controls.append(f"{z}x{s}")
            cols.append(twoway_demean(d[z].to_numpy(float) * d[s].to_numpy(float), fi, ti))
    Cd = np.column_stack(cols) if cols else np.zeros((len(d), 0))
    D = {}
    for s in shocks:
        sv = d[s].to_numpy(float)
        M = np.zeros((len(d), len(firms)))
        for j in range(len(firms)):
            col = np.where(fi == j, sv, 0.0)
            M[:, j] = twoway_demean(col, fi, ti)
        if Cd.shape[1]:
            B, *_ = np.linalg.lstsq(Cd, M, rcond=None)
            M = M - Cd @ B
        D[s] = M
    return FEDesign(d, fi, ti, firms, tuple(shocks), controls, Cd, D)


def _residual_y(des: FEDesign, y: np.ndarray) -> np.ndarray:
    yd = twoway_demean(y, des.fi, des.ti)
    if des.Cd.shape[1]:
        b, *_ = np.linalg.lstsq(des.Cd, yd, rcond=None)
        yd = yd - des.Cd @ b
    return yd


def _focal_t(des: FEDesign, yr: np.ndarray, lab: np.ndarray):
    X = np.column_stack([des.D[s] @ lab for s in des.shocks])
    beta, se, _ = _ols(yr, X)
    return beta, beta / np.where(se > 0, se, np.nan)


def firm_strata(des: FEDesign) -> tuple[np.ndarray, np.ndarray]:
    """FCM-level bank labels and strata (mean size tercile, modal bd, modal foreign)."""
    g = des.df.groupby("ID_For")
    lab = g["bank_modal"].first().reindex(des.firms).to_numpy(float)
    size = g["size"].mean().reindex(des.firms).to_numpy(float)
    bd = g["bd"].agg(lambda s: s.mode().iloc[0] if s.notna().any() else np.nan).reindex(des.firms).to_numpy(float)
    fo = g["foreign"].agg(lambda s: s.mode().iloc[0] if s.notna().any() else np.nan).reindex(des.firms).to_numpy(float)
    return lab, strata_codes(size, bd, fo)


def permutation_test(des: FEDesign, y: np.ndarray | None, rng: np.random.Generator, n_perm: int = 999, lab=None, strata=None) -> dict:
    """Bank x shock coefficients, their t-statistics and stratified-permutation p-values.

    One-sided p-values in both directions are returned for each shock.
    """
    if lab is None or strata is None:
        lab, strata = firm_strata(des)
    yr = _residual_y(des, des.df["y"].to_numpy(float) if y is None else y)
    beta, t = _focal_t(des, yr, lab)
    groups = [np.flatnonzero(strata == s) for s in np.unique(strata)]
    tn = np.empty((n_perm, len(des.shocks)))
    for i in range(n_perm):
        lp = lab.copy()
        for g in groups:
            if len(g) > 1:
                lp[g] = lab[rng.permutation(g)]
        tn[i] = _focal_t(des, yr, lp)[1]
    out = {}
    for k, s in enumerate(des.shocks):
        out[s] = {
            "coef": float(beta[k]),
            "t": float(t[k]),
            "p_upper": (1 + int((tn[:, k] >= t[k]).sum())) / (n_perm + 1),
            "p_lower": (1 + int((tn[:, k] <= t[k]).sum())) / (n_perm + 1),
        }
    return out


def clustered_fit(des: FEDesign) -> pd.DataFrame:
    """Full two-way FE fit with two-way clustered s.e. (bank interactions and controls)."""
    lab, _ = firm_strata(des)
    yr = twoway_demean(des.df["y"].to_numpy(float), des.fi, des.ti)
    cols, names = [], []
    for s in des.shocks:
        cols.append(twoway_demean(lab[des.fi] * des.df[s].to_numpy(float), des.fi, des.ti))
        names.append(f"bankx{s}")
    X = np.column_stack(cols + ([des.Cd] if des.Cd.shape[1] else []))
    names += des.controls
    beta, _, r = _ols(yr, X)
    se = twoway_cluster_se(X, r, des.fi, des.ti)
    return pd.DataFrame({"term": names, "coef": beta, "se_twoway": se, "t_twoway": beta / se})


# ---------------------------------------------------------------------------
# aggregate flows
# ---------------------------------------------------------------------------


def group_growth(df: pd.DataFrame, label: str = "bank") -> pd.DataFrame:
    """Value-weighted monthly growth of label-1 and label-0 FCMs (continuing FCMs only)."""
    d = df.dropna(subset=["growth Absolute Value O", label]).copy()
    d["O_lag"] = d["O"] / (1 + d["growth Absolute Value O"])
    d["dO"] = d["O"] - d["O_lag"]
    g = d.groupby(["Date", label])[["dO", "O_lag"]].sum()
    gr = (g["dO"] / g["O_lag"]).unstack(label)
    gr.columns = [f"g_{label}{int(c)}" for c in gr.columns]
    gr["gap"] = gr[f"g_{label}1"] - gr[f"g_{label}0"]
    return gr


def lagged_sum_regression(y: pd.Series, x: pd.Series, lags: int = 1, hac_lags: int = 5) -> dict:
    """Regress y on x_t..x_{t-lags}; return the sum of coefficients with its HAC s.e."""
    X = pd.concat({f"L{k}": x.shift(k) for k in range(lags + 1)}, axis=1)
    d = pd.concat([y.rename("y"), X], axis=1).dropna()
    m = sm.OLS(d["y"], sm.add_constant(d[X.columns])).fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags})
    w = np.r_[0.0, np.ones(lags + 1)]
    est = float(w @ m.params.to_numpy())
    se = float(np.sqrt(w @ m.cov_params().to_numpy() @ w))
    return {"sum": est, "se_hac": se, "t_hac": est / se, "n": int(m.nobs)}


def circular_shift_sum(y: pd.Series, x: pd.Series, lags: int = 1, min_shift: int = 12) -> dict:
    """Null distribution of the lagged-coefficient sum when x is circularly shifted."""
    obs = lagged_sum_regression(y, x, lags)["sum"]
    xs = x.dropna()
    n = len(xs)
    null = []
    for s in range(min_shift, n - min_shift + 1):
        xr = pd.Series(np.roll(xs.to_numpy(), s), index=xs.index)
        null.append(lagged_sum_regression(y, xr, lags)["sum"])
    null = np.array(null)
    return {
        "sum": obs,
        "p_upper": (1 + int((null >= obs).sum())) / (len(null) + 1),
        "p_lower": (1 + int((null <= obs).sum())) / (len(null) + 1),
        "n_shifts": len(null),
    }

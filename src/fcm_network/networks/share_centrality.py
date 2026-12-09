"""Do the FCMs with the largest market shares sit at the centre of the MST?

Market share measures *stock* concentration (who holds the customer funds);
MST centrality measures *co-movement* (whose monthly growth moves with many
others). This module relates the two inside each window.

Inference: consecutive rolling windows share 35 of 36 months, so the 250
window-level statistics are far from independent. Statements of the form
"positive in X% of windows" are descriptive. Tests use only the
**non-overlapping** windows (every 36th window), which gives about 7
nearly independent draws.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from fcm_network.data.panel import share_col
from fcm_network.data.windows import Window, non_overlapping
from fcm_network.networks.centrality import CENTRALITY_COLUMNS


def window_share_stats(panel: pd.DataFrame, windows: list[Window], segments) -> pd.DataFrame:
    """Mean, first-month and last-month market share of each FCM in each window."""
    rows = []
    for w in windows:
        sl = panel[(panel["Date"] >= w.start) & (panel["Date"] <= w.end)]
        for seg in segments:
            s = share_col(seg)
            g = sl.groupby("ID_For")[s]
            mean = g.mean()
            first = sl.loc[sl["Date"] == w.start].set_index("ID_For")[s]
            last = sl.loc[sl["Date"] == w.end].set_index("ID_For")[s]
            df = pd.DataFrame({"share_mean": mean, "share_start": first, "share_end": last})
            df["window"] = w.label
            df["segment"] = seg
            rows.append(df.reset_index())
    return pd.concat(rows, ignore_index=True)


def within_window_rank_correlations(nodes: pd.DataFrame, value_type: str = "Absolute Value") -> pd.DataFrame:
    """Spearman correlation between mean share and each centrality, per window.

    Only ``value_type="Absolute Value"`` networks are used by default: growth
    of the market share is built from the share itself, which would add a
    mechanical link to the comparison.
    """
    sub = nodes[nodes["value_type"] == value_type]
    out = []
    for (spec, win, seg), g in sub.groupby(["spec", "window", "segment"], sort=False):
        g = g.dropna(subset=["share_mean"])
        rec = {"spec": spec, "window": win, "segment": seg, "n": len(g)}
        for c in CENTRALITY_COLUMNS:
            if len(g) >= 5 and g[c].nunique() > 1:
                r, p = stats.spearmanr(g["share_mean"], g[c])
            else:
                r, p = np.nan, np.nan
            rec[f"rho {c}"] = r
            rec[f"p {c}"] = p
        out.append(rec)
    return pd.DataFrame(out)


def summarize_rank_correlations(rc: pd.DataFrame, windows: list[Window]) -> pd.DataFrame:
    """Descriptive share of positive windows plus tests on non-overlapping windows."""
    labels_no = {w.label for w in non_overlapping(windows)}
    out = []
    for (spec, seg), g in rc.groupby(["spec", "segment"], sort=False):
        for c in CENTRALITY_COLUMNS:
            r_all = g[f"rho {c}"].dropna()
            r_no = g.loc[g["window"].isin(labels_no), f"rho {c}"].dropna()
            k = int((r_no > 0).sum())
            sign_p = stats.binomtest(k, len(r_no), 0.5, alternative="greater").pvalue if len(r_no) else np.nan
            t_p = stats.ttest_1samp(r_no, 0.0).pvalue if len(r_no) > 2 else np.nan
            out.append(
                {
                    "spec": spec,
                    "segment": seg,
                    "centrality": c,
                    "windows": len(r_all),
                    "median_rho": r_all.median(),
                    "share_positive": (r_all > 0).mean(),
                    "nonoverlap_windows": len(r_no),
                    "nonoverlap_mean_rho": r_no.mean(),
                    "nonoverlap_positive": k,
                    "sign_test_p": sign_p,
                    "t_test_p": t_p,
                }
            )
    return pd.DataFrame(out)


def share_quartile_profile(nodes: pd.DataFrame, value_type: str = "Absolute Value") -> pd.DataFrame:
    """Mean MST degree and leaf share by within-window market-share quartile.

    Quartiles are formed inside each (window, segment), then averaged across
    windows; the row "top 1" is the FCM with the largest mean share.
    """
    sub = nodes[(nodes["value_type"] == value_type)].dropna(subset=["share_mean"]).copy()
    rank = sub.groupby(["spec", "window", "segment"])["share_mean"].rank(pct=True, method="first")
    sub["share_quartile"] = np.ceil(rank * 4).clip(1, 4).astype(int).map({1: "Q1 (smallest)", 2: "Q2", 3: "Q3", 4: "Q4 (largest)"})
    is_top = sub.groupby(["spec", "window", "segment"])["share_mean"].transform("max").eq(sub["share_mean"])
    sub["leaf"] = sub["degree"].eq(1)

    per_win = sub.groupby(["spec", "segment", "window", "share_quartile"]).agg(mean_degree=("degree", "mean"), leaf_share=("leaf", "mean"))
    prof = per_win.groupby(["spec", "segment", "share_quartile"]).mean()
    top = sub[is_top].groupby(["spec", "segment"]).agg(mean_degree=("degree", "mean"), leaf_share=("leaf", "mean"))
    top["share_quartile"] = "Top 1"
    top = top.reset_index().set_index(["spec", "segment", "share_quartile"])
    return pd.concat([prof, top]).sort_index().reset_index()


def hub_share_rank(nodes: pd.DataFrame, value_type: str = "Absolute Value") -> pd.DataFrame:
    """For each window, the market-share rank of the highest-degree FCM."""
    sub = nodes[nodes["value_type"] == value_type].dropna(subset=["share_mean"]).copy()
    sub["share_rank"] = sub.groupby(["spec", "window", "segment"])["share_mean"].rank(ascending=False, method="min")
    sub = sub.sort_values(["degree", "Betweenness Centrality"], ascending=False)
    hubs = sub.groupby(["spec", "window", "segment"], sort=False).head(1)
    cols = ["spec", "window", "segment", "ID_For", "degree", "share_mean", "share_rank"]
    if "Name" in hubs.columns:
        cols.insert(3, "Name")
    return hubs[cols].reset_index(drop=True)


def future_share_partial_correlation(
    nodes: pd.DataFrame,
    panel: pd.DataFrame,
    horizon_months: int = 36,
    centrality: str = "Degree Centrality",
    value_type: str = "Absolute Value",
) -> pd.DataFrame:
    """Does centrality predict future share growth among FCMs of similar size?

    In each window: ``y = log(share at end + h) - log(share at end)``,
    ``x = centrality``, control ``z = log(share at end)``. Returns the partial
    correlation of x and y given z (correlation of OLS residuals).
    """
    sub = nodes[nodes["value_type"] == value_type]
    out = []
    for (spec, win, seg), g in sub.groupby(["spec", "window", "segment"], sort=False):
        end = pd.Timestamp(win.split("..")[1] + "-01")
        fut = end + pd.DateOffset(months=horizon_months)
        s_fut = panel.loc[panel["Date"] == fut].set_index("ID_For")[share_col(seg)]
        d = g.set_index("ID_For")[["share_end", centrality]].join(s_fut.rename("share_fut"), how="inner")
        d = d[(d["share_end"] > 0) & (d["share_fut"] > 0)].dropna()
        if len(d) < 8:
            continue
        z = np.log(d["share_end"].to_numpy())
        y = np.log(d["share_fut"].to_numpy()) - z
        x = d[centrality].to_numpy(float)
        Z = np.column_stack([np.ones_like(z), z])
        ry = y - Z @ np.linalg.lstsq(Z, y, rcond=None)[0]
        rx = x - Z @ np.linalg.lstsq(Z, x, rcond=None)[0]
        if rx.std() == 0 or ry.std() == 0:
            continue
        out.append({"spec": spec, "window": win, "segment": seg, "n": len(d), "partial_corr": float(np.corrcoef(rx, ry)[0, 1])})
    return pd.DataFrame(out)

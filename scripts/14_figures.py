"""Draw the README figures from aggregate results (no FCM-level data).

python scripts/make_readme_figures.py --results RESULTS_DIR --out docs/figures

Inputs (written by the pipeline stages): bank_clustering/b1_structural_windows.csv,
flows_capital_timing/quality_summary.json, failures_robustness/events_summary_B.json,
margin_valuation/channels_summary.json, margin_concentration/lit_channels_summary.json,
pnl_funding/pnl_funding_summary.json, channel_tests/client_base_summary.json,
global_correction/tier1_holm.csv, global_correction/tier2_bh.csv, mst_mechanism/*.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BANK, GREY, ORANGE = "#1f5a99", "#8c8c8c", "#c26a1a"


def style():
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.titlesize": 9,
            "axes.labelsize": 9,
            "legend.fontsize": 8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titlelocation": "left",
            "xtick.direction": "out",
            "ytick.direction": "out",
            "legend.frameon": False,
            "savefig.dpi": 400,
            "savefig.bbox": "tight",
        }
    )


def letter(ax, s, dx=-0.18):
    ax.text(dx, 1.02, s, transform=ax.transAxes, fontweight="bold", fontsize=10, va="bottom")


def fig1(r: Path, out: Path):
    w = pd.read_csv(r / "bank_clustering" / "b1_structural_windows.csv")
    lp = pd.DataFrame(json.loads((r / "flows_capital_timing" / "quality_summary.json").read_text())["Q3"]["lp_path"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.8), gridspec_kw={"wspace": 0.35})
    x = np.arange(len(w))
    sig = (w["structural_p"] < 0.05).to_numpy()
    a.vlines(x, 0, w["structural_excess"], color=BANK, lw=1.2)
    a.scatter(x[sig], w["structural_excess"][sig], s=30, color=BANK, zorder=3, label="significant on its own (p < 0.05)")
    a.scatter(x[~sig], w["structural_excess"][~sig], s=30, facecolor="white", edgecolor=BANK, zorder=3, label="not significant on its own")
    a.axhline(0, color=GREY, lw=0.6)
    a.set_xticks(x)
    a.set_xticklabels([s.split("..")[0][:4] for s in w["window"]])
    a.set_xlabel("36-month window starting")
    a.set_ylabel("bank-bank minus bank-nonbank\ncorrelation, beyond null")
    a.set_title("Excess bank co-movement is positive in all\n7 windows; jointly p < 1e-5")
    a.legend(loc="upper left", fontsize=7, handletextpad=0.2)
    a.set_ylim(0, 0.06)
    a.margins(x=0.06)
    letter(a, "a")
    b.errorbar(lp["h"], lp["coef"], yerr=1.96 * lp["se"], fmt="o", color=BANK, ms=4, capsize=0, lw=1)
    b.axhline(0, color=GREY, lw=0.6)
    b.set_xlabel("months after the VIX shock")
    b.set_ylabel("gap response per unit\nchange in log VIX")
    b.set_title("The gap opens after the shock and\npartly reverses by month 3")
    b.set_xticks(range(7))
    b.margins(x=0.06)
    letter(b, "b")
    fig.savefig(out / "fig1_clustering_and_timing.png")
    plt.close(fig)


def fig2(r: Path, out: Path):
    b3 = json.loads((r / "failures_robustness" / "events_summary_B.json").read_text())["B3"]
    rows = [
        ("VIX", b3["perm"]["dVIX"]["coef"], b3["clustered_t"]["bankxdVIX"]),
        ("gold volatility\nbeyond VIX", b3["perm"]["dGVZ_perp"]["coef"], b3["clustered_t"]["bankxdGVZ_perp"]),
        ("oil volatility\nbeyond VIX", b3["perm"]["dOVX_perp"]["coef"], b3["clustered_t"]["bankxdOVX_perp"]),
    ]
    ch = json.loads((r / "margin_valuation" / "channels_summary.json").read_text())
    lc = json.loads((r / "margin_concentration" / "lit_channels_summary.json").read_text())
    pf = json.loads((r / "pnl_funding" / "pnl_funding_summary.json").read_text())
    l4 = json.loads((r / "channel_tests" / "client_base_summary.json").read_text())
    med = [
        ("margin, 5 largest firms", lc["R1"]["all"]["gap"]["share_split"], lc["R1"]["all"]["gap"]["share_split_ci90"]),
        ("all customer margin", ch["C1"]["gap"]["mediation"]["share"], ch["C1"]["gap"]["mediation"]["ci90"]),
        ("bank C&I lending", l4["all"]["D1_gap"]["share"], l4["all"]["D1_gap"]["share_ci90"]),
        ("large-bank deposits", lc["R3"]["all"]["gap"]["share"], lc["R3"]["all"]["gap"]["share_ci90"]),
        ("CP minus T-bill spread", pf["all_months"]["F1_dFS_gap"]["share"], pf["all_months"]["F1_dFS_gap"]["share_ci90"]),
        ("stock return (P&L)", pf["all_months"]["P1_rE_gap"]["share"], pf["all_months"]["P1_rE_gap"]["share_ci90"]),
    ]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.9), gridspec_kw={"wspace": 0.75, "width_ratios": [1, 1.25]})
    y = np.arange(len(rows))[::-1]
    for yi, (_, cf, t) in zip(y, rows, strict=True):
        a.errorbar(cf, yi, xerr=1.96 * abs(cf / t), fmt="o", color=BANK if abs(t) > 1.96 else GREY, ms=4, capsize=0, lw=1)
    a.axvline(0, color=GREY, lw=0.6)
    a.set_yticks(y)
    a.set_yticklabels([r_[0] for r_ in rows])
    a.set_xlabel("bank x shock coefficient (95% CI)")
    a.set_title("Bank FCMs respond to VIX;\ngold weaker, oil not at all")
    a.margins(y=0.15)
    letter(a, "a", -0.55)
    y = np.arange(len(med))[::-1]
    for yi, (_, s, ci) in zip(y, med, strict=True):
        b.errorbar(
            s * 100, yi, xerr=[[(s - ci[0]) * 100], [(ci[1] - s) * 100]], fmt="o", color=BANK if ci[0] > 0 else GREY, ms=4, capsize=0, lw=1
        )
    b.axvline(0, color=GREY, lw=0.6)
    b.set_yticks(y)
    b.set_yticklabels([m[0] for m in med])
    b.set_xlabel("share of gap's VIX response explained, %")
    b.set_title("Only clearing-house margin explains\na significant share")
    b.margins(y=0.1)
    letter(b, "b", -0.62)
    fig.savefig(out / "fig2_volatility_and_margin.png")
    plt.close(fig)


def fig3(r: Path, out: Path):
    t1 = pd.read_csv(r / "global_correction" / "tier1_holm.csv")
    t2 = pd.read_csv(r / "global_correction" / "tier2_bh.csv")
    t1["adj"], t1["tier"] = t1["holm_tier1"], "core"
    t2["adj"], t2["tier"] = t2[["bh_shift", "bh_hac"]].max(axis=1), "mech"
    d = pd.concat([t1[["test", "adj", "tier"]], t2[["test", "adj", "tier"]]])
    d["test"] = d["test"].str.replace(" (structural null, calibrated)", " (structural null)", regex=False)
    d = d.sort_values(["tier", "adj"], ascending=[True, False]).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(6.0, 0.16 * len(d) + 0.7))
    yy = np.arange(len(d))
    adj = np.clip(d["adj"].to_numpy(), 1e-4, 1)
    for yi, v, t in zip(yy, adj, d["tier"], strict=True):
        c = BANK if t == "core" else ORANGE
        ax.scatter(v, yi, s=26, color=c if v < 0.05 else "white", edgecolor=c, zorder=3)
    ax.axvline(0.05, color=GREY, ls="--", lw=0.8)
    ax.set_xscale("log")
    ax.set_xlim(5e-5, 1.6)
    ax.set_xticks([1e-4, 1e-3, 1e-2, 0.05, 1])
    ax.set_xticklabels(["≤0.0001", "0.001", "0.01", "0.05", "1"])
    ax.set_yticks(yy)
    ax.set_yticklabels(d["test"])
    ncore = int((d["tier"] == "core").sum())
    ax.axhline(ncore - 0.5, color=GREY, lw=0.5)
    nmech = len(d) - ncore
    ax.text(1.2e-3, ncore - 1.5, f"core findings ({ncore} tests, Holm)", color=BANK, va="center", fontsize=8)
    ax.text(1.5e-4, len(d) - 1.2, f"mechanism search ({nmech} tests,\nBenjamini-Hochberg)", color=ORANGE, va="top", fontsize=8)
    ax.set_xlabel("adjusted p-value")
    ax.set_title(f"Results surviving correction across all {len(d)} tests (filled)")
    ax.margins(y=0.015)
    fig.savefig(out / "fig3_multiple_testing.png")
    plt.close(fig)


def fig4(r: Path, out: Path):
    """Bank co-movement across windows and window lengths; what the mechanism factors remove."""
    m = r / "mst_mechanism"
    roll = pd.read_csv(m / "sens_rolling_structural.csv", parse_dates=["window_start", "window_end"])
    ln = pd.read_csv(m / "sens_window_length.csv", parse_dates=["window_start", "window_end"])
    pw = pd.read_csv(m / "s1_s2_s4_windows.csv", index_col=0)
    s = json.loads((m / "mst_mechanism_summary.json").read_text())
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.8), gridspec_kw={"wspace": 0.35, "width_ratios": [1.5, 1]})
    mid = lambda d: d["window_start"] + (d["window_end"] - d["window_start"]) / 2  # noqa: E731
    a.plot(mid(roll), roll["excess"], color=BANK, lw=1.0, label="36 months, rolling (1-month step)")
    for wl, mk in ((24, "o"), (48, "s")):
        d = ln[ln["length"] == wl]
        lab = f"{wl} months, non-overlapping"
        a.scatter(mid(d), d["excess"], marker=mk, s=16, facecolor="white", edgecolor=ORANGE, zorder=3, label=lab)
    a.axhline(0, color=GREY, lw=0.6)
    a.set_ylabel("bank-bank minus bank-nonbank\ncorrelation, beyond structural null")
    a.set_xlabel("window midpoint")
    a.set_title("Excess bank co-movement is positive in every\nwindow, for 24-, 36- and 48-month windows")
    a.set_ylim(0, 1.75 * max(roll["excess"].max(), ln["excess"].max()))
    a.legend(loc="upper left", fontsize=7)
    a.margins(x=0.02)
    letter(a, "a", -0.16)
    x = np.arange(len(pw))
    for xi, (_, row) in zip(x, pw.iterrows(), strict=True):
        b.plot([xi - 0.12, xi + 0.12], [row["s3_raw"], row["s3_resid"]], color=GREY, lw=0.8, zorder=1)
    b.scatter(x - 0.12, pw["s3_raw"], s=26, color=BANK, zorder=3, label="observed")
    b.scatter(x + 0.12, pw["s3_resid"], s=26, facecolor="white", edgecolor=BANK, zorder=3, label="margin and hedging factors removed")
    b.axhline(0, color=GREY, lw=0.6)
    b.set_xticks(x)
    b.set_xticklabels([w[:4] + "-" + w[11:13] for w in pw.index])
    b.set_xlim(-0.6, len(pw) - 0.4)
    b.set_ylabel("bank-bank minus bank-nonbank\ncorrelation (S3)")
    b.set_xlabel("36-month window")
    p1 = s["S1"]["p"]
    b.set_title(f"Removing the mechanism factors lowers it\n(sum over windows, shift-null p = {p1:.3f})")
    b.set_ylim(min(0.0, pw[["s3_raw", "s3_resid"]].min().min()) - 0.005, 1.45 * pw["s3_raw"].max())
    b.legend(loc="upper left", fontsize=7)
    letter(b, "b", -0.3)
    fig.savefig(out / "fig4_robustness_and_network.png")
    plt.close(fig)


def fig5(r: Path, out: Path):
    """Detectability of the bank community, and directed connectedness between groups."""
    m = r / "network_extensions"
    curve = pd.read_csv(m / "x1_recovery_curve.csv")
    win = pd.read_csv(m / "x1_windows.csv")
    dy = pd.read_csv(m / "x5_dy_rolling.csv", parse_dates=["window_end"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"wspace": 0.38})
    a.axvline(1.0, color=GREY, ls="--", lw=0.8)
    a.plot(curve["ratio"], curve["label_detect"], "-o", color=BANK, ms=3.5, lw=1.2, label="label-based test (S3), detection rate")
    a.plot(curve["ratio"], curve["ari_spectral"], "-s", color=ORANGE, ms=3.5, lw=1.2, label="no labels: spectral split, ARI")
    a.plot(curve["ratio"], curve["ari_mst"], "-^", color=GREY, ms=3.5, lw=1.2, label="no labels: MST split, ARI")
    a.plot(win["ratio"], np.full(len(win), -0.06), "|", color="black", ms=8, mew=1.2, label="observed windows")
    a.set_ylim(-0.1, 1.05)
    a.set_xlabel("bank-factor strength / detectability threshold")
    a.set_ylabel("recovery in simulation")
    a.set_title("Labelled tests see the bank block;\nunlabelled splits do not")
    a.legend(loc="upper left", fontsize=6.5)
    letter(a, "a", -0.17)
    for col, c, lab in (
        ("net_top5", BANK, "five largest bank FCMs"),
        ("net_other_bank", "#6fa0d8", "other bank FCMs"),
        ("net_nonbank", ORANGE, "non-bank FCMs"),
    ):
        b.plot(dy["window_end"], dy[col], color=c, lw=1.1, label=lab)
    b.axhline(0, color=GREY, lw=0.6)
    b.set_ylabel("net directional connectedness\n(transmitted minus received, %)")
    b.set_xlabel("end of 60-month window")
    import matplotlib.dates as mdates

    b.xaxis.set_major_locator(mdates.YearLocator(4))
    b.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    b.set_title("Who transmits shocks to whom\n(Diebold-Yilmaz, group level)")
    b.legend(loc="best", fontsize=6.5)
    letter(b, "b", -0.22)
    fig.savefig(out / "fig5_detectability_and_direction.png")
    plt.close(fig)


def fig6(r: Path, out: Path):
    """Which partition describes the network best; what pooling layers buys."""
    m = r / "communities"
    ew = pd.read_csv(m / "e_windows.csv")
    rec = pd.read_csv(m / "e2b_pooled_recovery.csv").groupby("ratio").mean(numeric_only=True)
    win = pd.read_csv(r / "network_extensions" / "x1_windows.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"wspace": 0.38})
    parts = (("bank", "bank"), ("bd", "broker-\ndealer"), ("size", "size\ntercile"), ("foreign", "foreign\nparent"))
    rng = np.random.default_rng(0)
    for k, (col, _lab) in enumerate(parts):
        y = 100 * ew[f"E1_gain_{col}"]
        a.bar(k, y.median(), color=BANK if col == "bank" else GREY, alpha=0.35, width=0.6)
        a.scatter(k + rng.uniform(-0.15, 0.15, len(y)), y, s=12, color=BANK if col == "bank" else "#555555", zorder=3)
    a.set_xticks(range(len(parts)))
    a.set_xticklabels([p[1] for p in parts])
    a.set_ylabel("extra variance of residual correlations\nexplained by the partition (%)")
    a.set_title("The bank partition explains the most\n(largest in 6 of 7 windows)")
    letter(a, "a", -0.2)
    b.axvspan(win["ratio"].min(), win["ratio"].max(), color=GREY, alpha=0.15, lw=0, label="observed windows")
    for col, c, mk, lab in (
        ("ari_1_layers", GREY, "^", "1 window"),
        ("ari_3_layers", "#6fa0d8", "s", "3 windows pooled"),
        ("ari_7_layers", BANK, "o", "7 windows pooled"),
    ):
        b.plot(rec.index, rec[col], marker=mk, color=c, ms=3.5, lw=1.2, label=lab)
    b.axvline(1.0, color=GREY, ls="--", lw=0.8)
    b.set_xlabel("bank-factor strength / detectability threshold\n(per window)")
    b.set_ylabel("unlabelled recovery (ARI)")
    b.set_title("Pooling windows helps, but not enough\nat the observed strength")
    b.legend(loc="upper left", fontsize=6.5)
    letter(b, "b", -0.2)
    fig.savefig(out / "fig6_partitions_and_pooling.png")
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", default="docs/figures")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    style()
    r = Path(a.results)
    fig1(r, out)
    fig2(r, out)
    fig3(r, out)
    if (r / "mst_mechanism" / "mst_mechanism_summary.json").exists():
        fig4(r, out)
    if (r / "network_extensions" / "network_extensions_summary.json").exists():
        fig5(r, out)
    if (r / "communities" / "communities_summary.json").exists():
        fig6(r, out)


if __name__ == "__main__":
    main()

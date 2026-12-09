"""The 2014 residual interest rule (docs/plans/analysis_plan_residual_interest.md).

    python scripts/appendix/residual_interest.py --data WORKBOOK --macro macro_monthly.csv --out results/residual_interest

Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.appendix import own_funds as of
from fcm_network.appendix import residual_interest as ri
from fcm_network.appendix import slr
from fcm_network.config import Config
from fcm_network.data import inputs as din
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel
from fcm_network.groups import bankcluster as bc
from fcm_network.stats.multitest import holm

BEFORE = ("2012-01-01", "2013-10-01")
BEFORE_X = ("2012-01-01", "2014-10-01")
AFTER = ("2014-11-01", "2016-10-01")
PIVOT = pd.Timestamp("2014-11-01")
PUBLISHED = pd.Timestamp("2013-11-01")
EVENT_SPAN = ("2013-11-01", "2015-10-01")
REGS = ("dVIX", "dVIX_l1")


def buffer_panel(data, links, df):
    o = of.own_funds(data, links)
    o = o.merge(df[["ID_For", "Date", "bank_modal", "bd", "foreign", "size"]], on=["ID_For", "Date"], how="inner")
    o = o[(o["R"] > 0) & o["E"].notna()].copy()
    o["b"] = of.winsor(o["E"] / o["R"])
    o["tri_r"] = o["TRI"] / o["R"]
    return o


def fcm_frame(o, before, after):
    ch = ri.window_change(o, before, after)
    w = o[(o["Date"] >= before[0]) & (o["Date"] <= before[1])]
    g = w.groupby("ID_For")
    mode = lambda s: s.mode().iloc[0] if s.notna().any() else np.nan  # noqa: E731
    attrs = pd.DataFrame(
        {"bank": g["bank_modal"].first(), "size": g["size"].mean(), "bd": g["bd"].agg(mode), "foreign": g["foreign"].agg(mode)}
    )
    ch = ch.join(attrs, how="left").dropna(subset=["bank"])
    strata = bc.strata_codes(ch["size"].to_numpy(float), ch["bd"].to_numpy(float), ch["foreign"].to_numpy(float))
    return ch, ch["bank"].to_numpy(float), strata


def gap_design(panel, attrs, macro):
    m = pd.read_csv(macro, parse_dates=["Date"]).set_index("Date")
    d = pd.DataFrame({"gap": slr.segment_gap(panel, attrs, "O")})
    d["dVIX"] = np.log(m["VIX"]).diff()
    d["dVIX_l1"] = d["dVIX"].shift(1)
    return d.dropna()


def ri2(d, pivot, k):
    pl = slr.placebo_pivots(d, k, EVENT_SPAN)
    null = np.array([slr.after_minus_before(d, p, k, True, REGS) for p in pl])
    obs = slr.after_minus_before(d, pivot, k, True, REGS)
    return obs, null, pl


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--macro", required=True)
    ap.add_argument("--out", default="results/residual_interest")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    _, rep = build_panel(load_main_data(a.data), Config())
    _, panel, _, _, _, df = din.load_inputs(a.data, a.macro)
    attrs = bc.load_attributes(a.data, rep.links)
    o = buffer_panel(a.data, rep.links, df)
    s: dict = {}

    # ---- RI1 ----------------------------------------------------------------
    ch, lab, strata = fcm_frame(o, BEFORE, AFTER)
    D = ch["D"].to_numpy(float)
    sdD = float(D.std(ddof=1))
    s["RI1_calibration"] = {
        "sd_D": sdD,
        "power_0.5sd": ri.diff_power(D, lab, strata, 0.5 * sdD, np.random.default_rng(7100)),
        "power_1.0sd": ri.diff_power(D, lab, strata, 1.0 * sdD, np.random.default_rng(7101)),
    }
    r1 = ri.diff_test(D, lab, strata, np.random.default_rng(7200))
    s["RI1"] = {
        **r1,
        "stat_sd_units": r1["stat"] / sdD,
        "n_fcms": int(len(D)),
        "n_bank": int(lab.sum()),
        "mean_D_bank": float(D[lab == 1].mean()),
        "mean_D_nonbank": float(D[lab == 0].mean()),
        "mean_pre_bank": float(ch.loc[lab == 1, "pre"].mean()),
        "mean_pre_nonbank": float(ch.loc[lab == 0, "pre"].mean()),
    }

    # ---- RI2 ----------------------------------------------------------------
    d = gap_design(panel, attrs, a.macro)
    obs, null, pl = ri2(d, PIVOT, 12)
    sd0 = float(np.nanstd(null, ddof=1))
    s["RI2_calibration"] = {
        "n_placebos": len(pl),
        "placebo_span": [str(pl[0].date()), str(pl[-1].date())],
        "placebo_sd": sd0,
        "size_at_0.05": slr.loo_size(null),
        **{f"power_{m}sd": slr.loo_power(null, m * sd0) for m in (1, 2, 3)},
    }
    s["RI2_valid"] = bool(s["RI2_calibration"]["size_at_0.05"] <= 0.08)
    s["RI2"] = {"stat": obs, "stat_placebo_sd_units": obs / sd0, "p": slr.p_upper(obs, null)}

    adj = holm(np.array([s["RI1"]["p"], s["RI2"]["p"]]))
    s["holm"] = {"RI1": float(adj[0]), "RI2": float(adj[1])}
    s["significant"] = {"RI1": bool(adj[0] < 0.05), "RI2": bool(adj[1] < 0.05 and s["RI2_valid"])}

    # ---- exploratory --------------------------------------------------------
    ex: dict = {}
    chx, labx, strx = fcm_frame(o, BEFORE_X, AFTER)
    ex["RI1_before_incl_announcement_year"] = ri.diff_test(chx["D"].to_numpy(float), labx, strx, np.random.default_rng(7300))
    for name, pivot, k in (("RI2_pivot_publication", PUBLISHED, 12), ("RI2_k6", PIVOT, 6), ("RI2_k24", PIVOT, 24)):
        ob, nu, _ = ri2(d, pivot, k)
        ex[name] = {"stat": ob, "p_upper": slr.p_upper(ob, nu), "p_lower": slr.p_upper(-ob, -nu)}
    q = o[(o["Date"] >= "2012-01-01") & (o["Date"] <= "2017-12-01")].copy()
    q["Q"] = q["Date"].dt.to_period("Q").astype(str)
    ex["mean_buffer_by_quarter"] = {f"{int(k[0])}_{k[1]}": float(v) for k, v in q.groupby(["bank_modal", "Q"])["b"].mean().items()}
    t = o[(o["Date"] >= "2014-01-01") & (o["Date"] <= "2014-12-01") & o["tri_r"].notna()]
    first = t.sort_values("Date").groupby("ID_For").first()
    ex["first_TRI_over_R_median"] = {str(int(k)): float(v) for k, v in first.groupby("bank_modal")["tri_r"].median().items()}
    s["exploratory"] = ex

    with open(out / "residual_interest_summary.json", "w") as fh:
        json.dump(s, fh, indent=2)
    print(json.dumps({k: v for k, v in s.items() if k != "exploratory"}, indent=2))
    print(json.dumps({k: v for k, v in ex.items() if k != "mean_buffer_by_quarter"}, indent=2))
    return s


if __name__ == "__main__":
    main()

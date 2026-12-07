"""Margin and valuation channels (docs/analysis_plan_channels.md).

python scripts/run_margin_valuation.py --results RESULTS_DIR --dgs10 DGS10_daily.csv --gold IR14270.csv \
    [--margin cleared_margin_monthly.csv] --out RESULTS_DIR/channels

Inputs from earlier steps: RESULTS_DIR/mechanism/m1_group_growth.csv (gap, dVIX)
and RESULTS_DIR/quality/q1_dollar_flows.csv (TB). ``--margin`` is a monthly CSV
with columns Date, IM (the initial-margin series chosen before any regression).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from fcm_network import channels as ch

DURATION = 8.0


def load(results: Path, dgs10: str, gold: str):
    gg = pd.read_csv(results / "volatility_response" / "m1_group_growth.csv", index_col=0, parse_dates=True)
    fl = pd.read_csv(results / "flows_capital_timing" / "q1_dollar_flows.csv", index_col=0, parse_dates=True)
    y = pd.read_csv(dgs10, parse_dates=["observation_date"]).set_index("observation_date")["DGS10"]
    y = pd.to_numeric(y, errors="coerce")
    ym = ch.month_end(y) / 100
    rT = (-DURATION * ym.diff()).rename("rT")
    g = pd.read_csv(gold, parse_dates=["observation_date"]).set_index("observation_date").iloc[:, 0]
    rG = np.log(pd.to_numeric(g, errors="coerce")).diff().rename("rG")
    df = pd.concat([gg["gap"], fl["TB"], gg["dVIX"], rT, rG], axis=1).loc["2002-04-01":"2025-10-01"]
    return df


def c2(df: pd.DataFrame) -> dict:
    out = {}
    for yname in ("gap", "TB"):
        y = df[yname]
        regs = {"rT": (df["rT"], 0), "dVIX": (df["dVIX"], 1)}
        main = ch.summed(y, regs, "rT")
        cs = ch.circular_shift(y, regs, "rT")
        m = ch.fit(ch.build(y, {"rT": (df["rT"], 1), "dVIX": (df["dVIX"], 1)}))
        gold = ch.fit(ch.build(y, {"rT": (df["rT"], 0), "rG": (df["rG"], 0), "dVIX": (df["dVIX"], 1)}))
        vix_without = ch.summed(y, {"dVIX": (df["dVIX"], 1)}, "dVIX")
        vix_with = ch.summed(y, regs, "dVIX")
        out[yname] = {
            "rT_coef": main["sum"],
            "rT_se_hac": main["se_hac"],
            "rT_t_hac": main["t_hac"],
            "p_shift_upper": cs["p_upper"],
            "n": main["n"],
            "mde80": 2.8 * main["se_hac"],
            "rT_lag1": {"coef": float(m.params["rT_L1"]), "p_hac": float(m.pvalues["rT_L1"])},
            "rT_lag0_with_lag1": float(m.params["rT_L0"]),
            "rG": {"coef": float(gold.params["rG_L0"]), "t_hac": float(gold.tvalues["rG_L0"]), "p_hac": float(gold.pvalues["rG_L0"])},
            "dVIX_sum_without_rT": vix_without["sum"],
            "dVIX_sum_with_rT": vix_with["sum"],
            "dVIX_t_with_rT": vix_with["t_hac"],
        }
    out["sd_rT"] = float(df["rT"].std())
    out["corr_rT_dVIX"] = float(df[["rT", "dVIX"]].corr().iloc[0, 1])
    return out


def c1(df: pd.DataFrame, margin: str) -> dict:
    im = pd.read_csv(margin, parse_dates=["Date"]).set_index("Date")["IM"]
    im.index = pd.DatetimeIndex(im.index).to_period("M").to_timestamp()
    dIM = np.log(im).diff().rename("dIM")
    d = df.join(dIM, how="left").loc["2014-01-01":]
    out = {"first_stage": ch.summed(d["dIM"], {"dVIX": (d["dVIX"], 1)}, "dVIX")}
    for yname in ("gap", "TB"):
        y = d[yname]
        regs = {"dIM": (d["dIM"], 1), "dVIX": (d["dVIX"], 1)}
        main = ch.summed(y, regs, "dIM")
        cs = ch.circular_shift(y, regs, "dIM")
        vix_with = ch.summed(y, regs, "dVIX")
        med = ch.mediated_share(y, {"dVIX": (d["dVIX"], 1)}, {"dIM": (d["dIM"], 1)}, n_boot=2000, seed=71)
        out[yname] = {
            "dIM_sum": main["sum"],
            "dIM_se_hac": main["se_hac"],
            "dIM_t_hac": main["t_hac"],
            "p_shift_upper": cs["p_upper"],
            "n": main["n"],
            "mde80": 2.8 * main["se_hac"],
            "dVIX_sum_with_dIM": vix_with["sum"],
            "dVIX_t_with_dIM": vix_with["t_hac"],
            "dVIX_p_with_dIM": float(2 * (1 - stats.norm.cdf(abs(vix_with["t_hac"])))),
            "mediation": med,
        }
    out["sd_dIM"] = float(d["dIM"].std())
    out["first_stage"].pop("coefs", None)
    return out


def c1_robustness(df: pd.DataFrame, margin: str) -> dict:
    """Unplanned robustness of C1 (March 2020 is nine s.d. of dIM): drop extreme months, leave one year out."""
    im = pd.read_csv(margin, parse_dates=["Date"]).set_index("Date")["IM"]
    im.index = pd.DatetimeIndex(im.index).to_period("M").to_timestamp()
    dd = df.join(np.log(im).diff().rename("dIM"), how="left").loc["2014-01-01":]
    rob = {}
    for label, drop in (
        ("no_2020_03_04", ["2020-03-01", "2020-04-01"]),
        ("no_crisis_2020_and_2022_03", ["2020-03-01", "2020-04-01", "2022-03-01"]),
    ):
        x = dd.copy()
        x.loc[pd.to_datetime(drop), ["gap", "TB"]] = np.nan
        r = {}
        for yn in ("gap", "TB"):
            regs = {"dIM": (x["dIM"], 1), "dVIX": (x["dVIX"], 1)}
            a = ch.summed(x[yn], regs, "dIM")
            cs = ch.circular_shift(x[yn], regs, "dIM")
            med = ch.mediated_share(x[yn], {"dVIX": (x["dVIX"], 1)}, {"dIM": (x["dIM"], 1)}, n_boot=2000, seed=72)
            r[yn] = {
                "dIM_sum": a["sum"],
                "t": a["t_hac"],
                "p_shift": cs["p_upper"],
                "share": med["share"],
                "ci90": med["ci90"],
                "vix_without": med["focal_sum_without"],
                "vix_with": med["focal_sum_with"],
                "n": a["n"],
            }
        rob[label] = r
    loyo = []
    for yr in range(2014, 2026):
        x = dd.copy()
        x.loc[x.index.year == yr, ["gap"]] = np.nan
        a = ch.summed(x["gap"], {"dIM": (x["dIM"], 1), "dVIX": (x["dVIX"], 1)}, "dIM")
        loyo.append((yr, a["sum"], a["t_hac"]))
    rob["leave_one_year_out_gap"] = loyo
    return rob


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--dgs10", required=True)
    ap.add_argument("--gold", required=True)
    ap.add_argument("--margin")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df = load(Path(a.results), a.dgs10, a.gold)
    s = {"C2": c2(df)}
    fam = {"C2a_valuation": s["C2"]["gap"]["p_shift_upper"]}
    if a.margin:
        s["C1"] = c1(df, a.margin)
        with open(out / "c1_robustness_unplanned.json", "w") as f:
            json.dump(c1_robustness(df, a.margin), f, indent=1)
        fam["C1a_margin"] = s["C1"]["gap"]["p_shift_upper"]
    order = sorted(fam, key=fam.get)
    holm, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(order) - i) * fam[k]))
        holm[k] = run
    s["confirmatory_p"], s["holm"] = fam, holm
    with open(out / "channels_summary.json", "w") as f:
        json.dump(s, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return s


if __name__ == "__main__":
    main()

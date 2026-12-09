"""Customer P&L and funding-liquidity channels (docs/plans/analysis_plan_pnl_funding.md).

python scripts/appendix/pnl_funding.py --results RESULTS_DIR --fred fred_daily.csv --dgs10 DGS10_daily.csv \
    --gold IR14270.csv --margin cleared_margin_customer_futures.csv --out RESULTS_DIR/pnl_funding

``fred_daily.csv``: Date and the FRED series NASDAQCOM, DCPF3M, DTB3, NFCI, DCOILWTICO.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.mechanism import channels as ch
from fcm_network.mechanism.channels import DURATION, load

CRISIS = [("2008-09-01", "2009-03-01"), ("2020-03-01", "2020-04-01")]


def prepare(results, fred, dgs10, gold, margin):
    df = load(Path(results), dgs10, gold)
    fl = pd.read_csv(Path(results) / "flows_capital_timing" / "q1_dollar_flows.csv", index_col=0, parse_dates=True)
    df = df.join(fl["TN"])
    f = pd.read_csv(fred, parse_dates=["Date"]).set_index("Date")
    me = {c: ch.month_end(pd.to_numeric(f[c], errors="coerce")) for c in ("NASDAQCOM", "DCPF3M", "DTB3", "NFCI", "DCOILWTICO")}
    rE = np.log(me["NASDAQCOM"]).diff()
    oil = me["DCOILWTICO"].where(me["DCOILWTICO"] > 0)
    rO = np.log(oil).diff()
    y10 = pd.read_csv(dgs10, parse_dates=["observation_date"]).set_index("observation_date")["DGS10"]
    rT = -DURATION * (ch.month_end(pd.to_numeric(y10, errors="coerce")) / 100).diff()
    g = pd.read_csv(gold, parse_dates=["observation_date"]).set_index("observation_date").iloc[:, 0]
    rG = np.log(pd.to_numeric(g, errors="coerce")).diff()
    rG.index = pd.DatetimeIndex(rG.index).to_period("M").to_timestamp()
    rets = pd.concat({"E": rE, "T": rT, "G": rG, "O": rO}, axis=1)
    rets = rets.loc["2000-01-01":]
    ts = ch.tsmom(rets.dropna(how="all"))
    fs = me["DCPF3M"] - me["DTB3"]
    out = df.join(
        pd.DataFrame({"rE": rE, "TSMOM": ts, "dFS": fs.diff(), "dNFCI": me["NFCI"].diff()}),
        how="left",
    )
    im = pd.read_csv(margin, parse_dates=["Date"]).set_index("Date")["IM"]
    im.index = pd.DatetimeIndex(im.index).to_period("M").to_timestamp()
    out = out.join(np.log(im).diff().rename("dIM"), how="left")
    return out


def channel(d: pd.DataFrame, yname: str, name: str, lags: int, side: str, seed: int) -> dict:
    y = d[yname]
    regs = {name: (d[name], lags), "dVIX": (d["dVIX"], 1)}
    est = ch.summed(y, regs, name)
    cs = ch.circular_shift(y, regs, name)
    p = cs["p_upper"] if side == "upper" else cs["p_lower"] if side == "lower" else min(1.0, 2 * min(cs["p_upper"], cs["p_lower"]))
    med = ch.mediated_share(y, {"dVIX": (d["dVIX"], 1)}, {name: (d[name], lags)}, n_boot=2000, seed=seed)
    res = {
        "sum": est["sum"],
        "se_hac": est["se_hac"],
        "t_hac": est["t_hac"],
        "p": p,
        "n": est["n"],
        "mde80": 2.8 * est["se_hac"],
        "sd_regressor": float(d[name].std()),
        "share": med["share"],
        "share_ci90": med["ci90"],
        "dVIX_sum_without": med["focal_sum_without"],
        "dVIX_sum_with": med["focal_sum_with"],
    }
    if lags == 0:
        m = ch.fit(ch.build(y, {name: (d[name], 1), "dVIX": (d["dVIX"], 1)}))
        res["lag1"] = {"coef": float(m.params[f"{name}_L1"]), "p_hac": float(m.pvalues[f"{name}_L1"])}
    d14 = d.loc["2014-01-01":]
    after = ch.mediated_share(
        d14[yname],
        {"dVIX": (d14["dVIX"], 1), "dIM": (d14["dIM"], 1)},
        {name: (d14[name], lags)},
        n_boot=2000,
        seed=seed + 1,
    )
    res["after_margin_2014"] = {
        "dVIX_sum_without": after["focal_sum_without"],
        "dVIX_sum_with": after["focal_sum_with"],
        "share": after["share"],
        "ci90": after["ci90"],
        "n": after["n"],
    }
    return res


SPECS = {
    "P1_rE_gap": ("gap", "rE", 0, "two"),
    "P1b_TSMOM_gap": ("gap", "TSMOM", 0, "upper"),
    "F1_dFS_gap": ("gap", "dFS", 1, "upper"),
    "F1b_dFS_TN": ("TN", "dFS", 1, "lower"),
    "F1b_dNFCI_gap": ("gap", "dNFCI", 1, "upper"),
    "rE_TB": ("TB", "rE", 0, "two"),
    "dFS_TB": ("TB", "dFS", 1, "upper"),
}


def run(d: pd.DataFrame) -> dict:
    out = {"corr_with_dVIX": {c: float(d[[c, "dVIX"]].corr().iloc[0, 1]) for c in ("rE", "TSMOM", "dFS", "dNFCI")}}
    for label, mask_crisis in (("all_months", False), ("no_crisis", True)):
        x = d.copy()
        if mask_crisis:
            m = np.zeros(len(x), bool)
            for a, b in CRISIS:
                m |= (x.index >= a) & (x.index <= b)
            x.loc[m, ["gap", "TB", "TN"]] = np.nan
        out[label] = {k: channel(x, *v, seed=81 + i) for i, (k, v) in enumerate(SPECS.items())}
    fam = {"P1": out["all_months"]["P1_rE_gap"]["p"], "F1": out["all_months"]["F1_dFS_gap"]["p"]}
    order = sorted(fam, key=fam.get)
    holm, run_max = {}, 0.0
    for i, k in enumerate(order):
        run_max = max(run_max, min(1.0, (len(order) - i) * fam[k]))
        holm[k] = run_max
    out["confirmatory_p"], out["holm"] = fam, holm
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    for a in ("--results", "--fred", "--dgs10", "--gold", "--margin", "--out"):
        ap.add_argument(a, required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    d = prepare(a.results, a.fred, a.dgs10, a.gold, a.margin)
    s = run(d)
    with open(out / "pnl_funding_summary.json", "w") as f:
        json.dump(s, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return s


if __name__ == "__main__":
    main()

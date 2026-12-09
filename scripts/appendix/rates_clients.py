"""Treasury volatility and leveraged-fund positions (docs/plans/analysis_plan_rates_clients.md).

python scripts/appendix/rates_clients.py --results RESULTS_DIR --dgs10 DGS10_daily.csv --tff tff_financial.csv \
    --margin cleared_margin_customer_futures.csv --out RESULTS_DIR/rates_clients
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.mechanism import channels as ch

CRISIS = [("2008-09-01", "2009-03-01"), ("2020-03-01", "2020-04-01")]
TSY = ["042601", "044601", "043602", "020601", "020604", "043607"]
ES = "13874A"


def tvol(dgs10: str) -> pd.Series:
    y = pd.read_csv(dgs10, parse_dates=["observation_date"]).set_index("observation_date")["DGS10"]
    dy = pd.to_numeric(y, errors="coerce").dropna().diff().dropna()
    v = dy.groupby(dy.index.to_period("M")).std() * np.sqrt(252)
    v.index = v.index.to_timestamp()
    return v.rename("TVOL")


def tff_monthly(path: str) -> pd.DataFrame:
    t = pd.read_csv(path, dtype={"cftc_contract_market_code": str}, parse_dates=["date"])
    t["month"] = t["date"].dt.to_period("M").dt.to_timestamp()
    last = t.sort_values("date").groupby(["cftc_contract_market_code", "month"]).tail(1)
    tsy = last[last["cftc_contract_market_code"].isin(TSY)].groupby("month")[["lev_money_positions_short", "open_interest_all"]].sum()
    lfs = tsy["lev_money_positions_short"] / tsy["open_interest_all"]
    gross_cols = ["lev_money_positions_long", "lev_money_positions_short", "asset_mgr_positions_long", "asset_mgr_positions_short"]
    fin = last[last["cftc_contract_market_code"].isin([*TSY, ES])]
    gross = fin.groupby("month")[gross_cols].sum().sum(axis=1)
    # contracts entering the set later would create jumps: use the always-present contracts for the gross change
    core = fin[fin["cftc_contract_market_code"].isin(["042601", "044601", "043602", "020601", ES])]
    gross_core = core.groupby("month")[gross_cols].sum().sum(axis=1)
    return pd.DataFrame({"LFS_raw": lfs, "LFS": (lfs - lfs.mean()) / lfs.std(), "dGross": np.log(gross_core).diff(), "gross_all": gross})


def main(argv=None):
    ap = argparse.ArgumentParser()
    for a in ("--results", "--dgs10", "--tff", "--margin", "--out"):
        ap.add_argument(a, required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = Path(a.results)
    gg = pd.read_csv(res / "volatility_response" / "m1_group_growth.csv", index_col=0, parse_dates=True)
    base = gg[["gap", "dVIX"]].loc["2002-04-01":"2025-10-01"].copy()
    base["dTVOL"] = np.log(tvol(a.dgs10)).diff().reindex(base.index)
    X = np.column_stack([np.ones(len(base)), base["dVIX"]])
    ok = base[["dTVOL", "dVIX"]].notna().all(axis=1).to_numpy()
    b, *_ = np.linalg.lstsq(X[ok], base["dTVOL"].to_numpy()[ok], rcond=None)
    base["dTVOLp"] = base["dTVOL"] - X @ b
    tf = tff_monthly(a.tff)
    base = base.join(tf, how="left")
    im = pd.read_csv(a.margin, parse_dates=["Date"]).set_index("Date")["IM"]
    im.index = pd.DatetimeIndex(im.index).to_period("M").to_timestamp()
    base["dIM"] = np.log(im).diff().reindex(base.index)
    s = {"corr_dTVOL_dVIX": float(base[["dTVOL", "dVIX"]].corr().iloc[0, 1]), "sd_dTVOLp": float(base["dTVOLp"].std())}
    for label in ("all", "no_crisis"):
        d = base.copy()
        if label == "no_crisis":
            m = np.zeros(len(d), bool)
            for lo, hi in CRISIS:
                m |= (d.index >= lo) & (d.index <= hi)
            d.loc[m, "gap"] = np.nan
        regs = {"dTVOLp": (d["dTVOLp"], 1), "dVIX": (d["dVIX"], 1)}
        t1 = ch.summed(d["gap"], regs, "dTVOLp")
        t1.pop("coefs")
        t1["p_shift_upper"] = ch.circular_shift(d["gap"], regs, "dTVOLp")["p_upper"]
        t1["mde80"] = 2.8 * t1["se_hac"]
        d14 = d.loc["2014-01-01":]
        t1m = ch.summed(d14["gap"], {"dTVOLp": (d14["dTVOLp"], 1), "dIM": (d14["dIM"], 1), "dVIX": (d14["dVIX"], 1)}, "dTVOLp")
        t1m.pop("coefs")
        d06 = d.loc["2006-08-01":]
        t2 = ch.interaction_test(d06["gap"], d06["dVIX"], d06["LFS"])
        s[label] = {"T1": t1, "T1_after_margin_2014": t1m, "T2": t2}
    desc = ch.summed(base["dGross"].loc["2006-08-01":], {"dVIX": (base["dVIX"].loc["2006-08-01":], 1)}, "dVIX")
    desc.pop("coefs")
    s["descriptive_gross_positions_on_dVIX"] = desc
    s["LFS_raw_range"] = [float(base["LFS_raw"].min()), float(base["LFS_raw"].max())]
    fam = {"T1": s["all"]["T1"]["p_shift_upper"], "T2": s["all"]["T2"]["p_upper"]}
    order = sorted(fam, key=fam.get)
    holm, run_max = {}, 0.0
    for i, k in enumerate(order):
        run_max = max(run_max, min(1.0, (len(order) - i) * fam[k]))
        holm[k] = run_max
    s["confirmatory_p"], s["holm"] = fam, holm
    base.to_csv(out / "rates_clients_inputs_public.csv", columns=["dTVOL", "dTVOLp", "LFS_raw", "LFS", "dGross", "dIM", "dVIX"])
    with open(out / "rates_clients_summary.json", "w") as f:
        json.dump(s, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return s


if __name__ == "__main__":
    main()

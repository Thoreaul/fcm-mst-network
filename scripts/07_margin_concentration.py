"""Literature-based channels for the unexplained gap (docs/analysis_plan_lit_channels.md).

python scripts/run_margin_concentration.py --data WORKBOOK --macro macro_monthly.csv --results RESULTS_DIR \
    --margin-xlsx CFTC_ClearedMarginReport.xlsx --deposits DPSLCBW027SBOG.csv --out RESULTS_DIR/lit_channels
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from run_failures_robustness import flows_panel
from run_volatility_response import CONTROLS, load_inputs

from fcm_network import channels as ch
from fcm_network import mechanism as me
from fcm_network import quality as q
from fcm_network.io import load_main_data, parse_month
from fcm_network.panel import build_panel, link_successions

CRISIS = [("2008-09-01", "2009-03-01"), ("2020-03-01", "2020-04-01")]


def _mask(idx, spans):
    m = np.zeros(len(idx), bool)
    for a, b in spans:
        m |= (idx >= a) & (idx <= b)
    return m


def workbook_fields(data, links, cols):
    md = pd.read_excel(data, sheet_name="MainData", usecols=["ID_For", "Year", "Month", *cols])
    md["Date"] = pd.to_datetime(
        {"year": pd.to_numeric(md["Year"], errors="coerce"), "month": md["Month"].map(parse_month), "day": 1}, errors="coerce"
    )
    md = md.dropna(subset=["ID_For", "Date"]).copy()
    md["ID_For"] = md["ID_For"].astype(int)
    md = link_successions(md, links)
    for c in cols:
        md[c] = pd.to_numeric(md[c], errors="coerce")
    return md.groupby(["ID_For", "Date"], as_index=False)[cols].sum(min_count=1)


def margin_split(xlsx):
    c = pd.read_excel(xlsx)
    c.columns = [x.replace("\n", " ") for x in c.columns]
    c["Date"] = pd.to_datetime(c["Business Date"]).dt.to_period("M").dt.to_timestamp()
    c = c.set_index("Date")
    im = c["Customer Futures"].astype(float)
    sh = c["Top5 % Futures"].astype(float)
    return pd.DataFrame(
        {"dIM": np.log(im).diff(), "dIM5": np.log(im * sh).diff(), "dIMr": np.log(im * (1 - sh)).diff(), "dTop5": sh.diff()}
    )


def r1(base: pd.DataFrame) -> dict:
    out = {"first_stage_top5_on_dVIX": ch.summed(base["dTop5"], {"dVIX": (base["dVIX"], 1)}, "dVIX")}
    out["first_stage_top5_on_dVIX"].pop("coefs")
    for label, drop in (("all", []), ("no_2020_03_04", ["2020-03-01", "2020-04-01"])):
        d = base.copy()
        d.loc[pd.to_datetime(drop), ["gap", "TB"]] = np.nan
        res = {}
        for yname in ("gap", "TB"):
            y = d[yname]
            regs = {"dIM5": (d["dIM5"], 1), "dIMr": (d["dIMr"], 1), "dVIX": (d["dVIX"], 1)}
            a5 = ch.summed(y, regs, "dIM5")
            ar = ch.summed(y, regs, "dIMr")
            cs = ch.circular_shift(y, regs, "dIM5")
            split = ch.mediated_share(y, {"dVIX": (d["dVIX"], 1)}, {"dIM5": (d["dIM5"], 1), "dIMr": (d["dIMr"], 1)}, seed=91)
            agg = ch.mediated_share(y, {"dVIX": (d["dVIX"], 1)}, {"dIM": (d["dIM"], 1)}, seed=92)
            res[yname] = {
                "dIM5_sum": a5["sum"],
                "dIM5_t": a5["t_hac"],
                "dIM5_p_shift_upper": cs["p_upper"],
                "dIMr_sum": ar["sum"],
                "dIMr_t": ar["t_hac"],
                "n": a5["n"],
                "share_split": split["share"],
                "share_split_ci90": split["ci90"],
                "share_aggregate": agg["share"],
                "share_aggregate_ci90": agg["ci90"],
                "dVIX_without": split["focal_sum_without"],
                "dVIX_with_split": split["focal_sum_with"],
            }
        out[label] = res
    return out


def r2(data, panel, attrs, rep, shocks):
    p = flows_panel(panel, attrs, drop_failed=False)
    p = p.dropna(subset=["growth Absolute Value O"])
    f = workbook_fields(data, rep.links, ["Excess/Deficient Funds in Seg"]).rename(columns={"Excess/Deficient Funds in Seg": "RI"})
    allf = f.sort_values(["ID_For", "Date"])
    allf["RI_prev"] = allf.groupby("ID_For")["RI"].shift(1)
    prev_date = allf.groupby("ID_For")["Date"].shift(1)
    allf.loc[prev_date != allf["Date"] - pd.DateOffset(months=1), "RI_prev"] = np.nan
    p = p.merge(allf[["ID_For", "Date", "RI", "RI_prev"]], on=["ID_For", "Date"], how="left")
    p["O_lag"] = p["O"] / (1 + p["growth Absolute Value O"])
    p["dRI"] = p["RI"] - p["RI_prev"]
    tot = p.groupby("Date")["O_lag"].sum()
    g = p.dropna(subset=["dRI"]).groupby(["Date", "bank"])["dRI"].sum().unstack("bank")
    ri = pd.DataFrame({"RI_B": g.get(1.0) / tot, "RI_N": g.get(0.0) / tot}).loc["2002-04-01":"2025-10-01"]
    x = shocks["dVIX"].reindex(ri.index)
    out = {}
    for c in ("RI_B", "RI_N"):
        s = ch.summed(ri[c], {"dVIX": (x, 1)}, "dVIX")
        cs = ch.circular_shift(ri[c], {"dVIX": (x, 1)}, "dVIX")
        out[c] = {"sum": s["sum"], "t_hac": s["t_hac"], "p_shift_upper": cs["p_upper"], "p_shift_lower": cs["p_lower"], "n": s["n"]}
    ps = panel[["ID_For", "Date", "S", "growth Absolute Value S"]].merge(
        attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    ps = ps.dropna(subset=["growth Absolute Value S", "bank"])
    ps = ps[np.isfinite(ps["growth Absolute Value S"]) & (ps["growth Absolute Value S"] > -1)]
    ps["S_lag"] = ps["S"] / (1 + ps["growth Absolute Value S"])
    ps["dS"] = ps["S"] - ps["S_lag"]
    gs = ps.groupby(["Date", "bank"])[["dS", "S_lag"]].sum()
    gr = (gs["dS"] / gs["S_lag"]).unstack("bank")
    gapS = (gr[1.0] - gr[0.0]).loc["2002-04-01":"2025-10-01"]
    gapS = gapS.clip(gapS.quantile(0.01), gapS.quantile(0.99))
    s = ch.summed(gapS, {"dVIX": (shocks["dVIX"].reindex(gapS.index), 1)}, "dVIX")
    cs = ch.circular_shift(gapS, {"dVIX": (shocks["dVIX"].reindex(gapS.index), 1)}, "dVIX")
    out["part30_gap"] = {"sum": s["sum"], "t_hac": s["t_hac"], "p_shift_upper": cs["p_upper"], "n": s["n"], "winsorized_1_99": True}
    return out, ri


def r3(base: pd.DataFrame) -> dict:
    out = {"corr_dDep_dVIX": float(base[["dDep", "dVIX"]].corr().iloc[0, 1])}
    for label, mask in (("all", np.zeros(len(base), bool)), ("no_crisis", _mask(base.index, CRISIS))):
        d = base.copy()
        d.loc[mask, ["gap", "TB"]] = np.nan
        res = {}
        for yname in ("gap", "TB"):
            y = d[yname]
            regs = {"dDep": (d["dDep"], 1), "dVIX": (d["dVIX"], 1)}
            a = ch.summed(y, regs, "dDep")
            cs = ch.circular_shift(y, regs, "dDep")
            med = ch.mediated_share(y, {"dVIX": (d["dVIX"], 1)}, {"dDep": (d["dDep"], 1)}, seed=93)
            d14 = d.loc["2014-01-01":]
            after = ch.mediated_share(d14[yname], {"dVIX": (d14["dVIX"], 1), "dIM": (d14["dIM"], 1)}, {"dDep": (d14["dDep"], 1)}, seed=94)
            res[yname] = {
                "sum": a["sum"],
                "t_hac": a["t_hac"],
                "p_shift_upper": cs["p_upper"],
                "n": a["n"],
                "mde80": 2.8 * a["se_hac"],
                "share": med["share"],
                "share_ci90": med["ci90"],
                "after_margin_share": after["share"],
                "after_margin_ci90": after["ci90"],
            }
        out[label] = res
    return out


def r4(df, data, rep, seed=95, n_perm=999):
    f = workbook_fields(data, rep.links, ["Adjusted Net Capital", "Customers' Seg Required 4d(a)(2)"])
    ok = (f["Adjusted Net Capital"] > 0) & (f["Customers' Seg Required 4d(a)(2)"] > 0)
    f["capacity"] = np.log(f["Adjusted Net Capital"] / f["Customers' Seg Required 4d(a)(2)"]).where(ok)
    d = df[(df["bank_modal"] == 0) & (df["Date"] >= "2002-04-01")]
    d = d.merge(f[["ID_For", "Date", "capacity"]], on=["ID_For", "Date"], how="left")
    d["capacity_firm"] = d.groupby("ID_For")["capacity"].transform("mean")
    d = d.dropna(subset=["capacity_firm"])
    des = me.build_design(d, ("dVIX",), CONTROLS)
    lab = q.firm_level(des, "capacity_firm")
    strata = q.strata_for(des, ("bd", "foreign"))
    perm = me.permutation_test(des, None, np.random.default_rng(seed), n_perm, lab, strata)
    return {
        "n_fcms": int(len(des.firms)),
        "n_obs": int(len(des.df)),
        "capacity_sd_across_fcms": float(np.nanstd(lab)),
        "capacity_median": float(np.nanmedian(lab)),
        **perm["dVIX"],
    }


def r5(panel, attrs, shocks):
    p = panel[["ID_For", "Date", "O", "growth Absolute Value O"]].merge(
        attrs[["ID_For", "Date", "bank", "foreign"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    p = p[p["bank"] == 1]
    gg = me.group_growth(p, "foreign").loc["2002-04-01":"2025-10-01"]
    gF = gg["gap"]
    qe = pd.Series(gF.index.month.isin([3, 6, 9, 12]).astype(float), index=gF.index)
    m = sm.OLS(gF, sm.add_constant(qe.rename("qe")), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    v = shocks["dVIX"].reindex(gF.index)
    X = pd.DataFrame({"qe": qe, "v0": v, "v1": v.shift(1), "qv0": qe * v, "qv1": qe * v.shift(1)})
    m2 = sm.OLS(gF, sm.add_constant(X), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    w = np.array([0, 0, 0, 0, 1, 1.0])
    est = float(w @ m2.params.to_numpy())
    se = float(np.sqrt(w @ m2.cov_params().to_numpy() @ w))
    return {
        "quarter_end_mean_diff": float(m.params["qe"]),
        "t_hac": float(m.tvalues["qe"]),
        "n": int(m.nobs),
        "dVIX_response_extra_at_quarter_end": est,
        "t_extra": est / se,
        "dVIX_response_other_months": float(m2.params["v0"] + m2.params["v1"]),
    }


def slr_window(base: pd.DataFrame) -> dict:
    out = {}
    for label, drop in (("all", []), ("without_2020_04", ["2020-04-01"])):
        d = base[["gap", "dVIX"]].copy()
        d.loc[pd.to_datetime(drop), "gap"] = np.nan
        w = ((d.index >= "2020-04-01") & (d.index <= "2021-03-01")).astype(float)
        X = pd.DataFrame({"w": w, "v0": d["dVIX"], "v1": d["dVIX"].shift(1)}, index=d.index)
        X["wv0"], X["wv1"] = X["w"] * X["v0"], X["w"] * X["v1"]
        m = sm.OLS(d["gap"], sm.add_constant(X), missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": 5})
        wt = np.array([0, 0, 0, 0, 1, 1.0])
        est = float(wt @ m.params.to_numpy())
        se = float(np.sqrt(wt @ m.cov_params().to_numpy() @ wt))
        out[label] = {"extra_response_in_window": est, "t_hac": est / se, "n": int(m.nobs)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    for a in ("--data", "--macro", "--results", "--margin-xlsx", "--deposits", "--out"):
        ap.add_argument(a, required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg, panel, attrs, sw, shocks, df = load_inputs(a.data, a.macro)
    _, rep = build_panel(load_main_data(a.data), cfg)
    res = Path(a.results)
    gg = pd.read_csv(res / "volatility_response" / "m1_group_growth.csv", index_col=0, parse_dates=True)
    fl = pd.read_csv(res / "flows_capital_timing" / "q1_dollar_flows.csv", index_col=0, parse_dates=True)
    dep = pd.read_csv(a.deposits, parse_dates=[0], index_col=0).iloc[:, 0]
    base = pd.concat([gg["gap"], fl["TB"], gg["dVIX"]], axis=1).loc["2002-04-01":"2025-10-01"]
    base = base.join(margin_split(a.margin_xlsx), how="left")
    base["dDep"] = np.log(ch.month_end(dep)).diff().reindex(base.index)
    s = {}
    s["R1"] = r1(base.loc["2014-01-01":])
    s["R2"], ri = r2(a.data, panel, attrs, rep, shocks)
    ri.to_csv(out / "r2_residual_interest_flows.csv")
    s["R3"] = r3(base)
    s["R4"] = r4(df, a.data, rep)
    s["R5"] = r5(panel, attrs, shocks)
    s["SLR_window"] = slr_window(base)
    fam = {"R1a": s["R1"]["all"]["gap"]["dIM5_p_shift_upper"], "R3": s["R3"]["all"]["gap"]["p_shift_upper"], "R4": s["R4"]["p_upper"]}
    order = sorted(fam, key=fam.get)
    holm, run_max = {}, 0.0
    for i, k in enumerate(order):
        run_max = max(run_max, min(1.0, (len(order) - i) * fam[k]))
        holm[k] = run_max
    s["confirmatory_p"], s["holm"] = fam, holm
    with open(out / "lit_channels_summary.json", "w") as f:
        json.dump(s, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return s


if __name__ == "__main__":
    main()

"""Theory-driven loop rounds (docs/analysis_plan_loop1.md, loop2.md, loop3.md).

python scripts/run_loop.py --round 1 --results RESULTS_DIR --cache CACHE_DIR \
    --margin-xlsx CFTC_ClearedMarginReport.xlsx --out RESULTS_DIR/loop
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from run_lit_channels import margin_split
from scipy import stats

from fcm_network import channels as ch

CRISIS = [("2008-09-01", "2009-03-01"), ("2020-03-01", "2020-04-01")]
FIN = ["13874A", "043602", "044601", "042601", "020601"]


def crisis_mask(idx, spans=CRISIS):
    m = np.zeros(len(idx), bool)
    for a, b in spans:
        m |= (idx >= a) & (idx <= b)
    return m


def holm(p: dict) -> dict:
    order = sorted(p, key=p.get)
    out, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(order) - i) * p[k]))
        out[k] = run
    return out


def option_share(path) -> pd.Series:
    t = pd.read_csv(path, dtype={"cftc_contract_market_code": str}, parse_dates=["date"])
    t = t[t["cftc_contract_market_code"].isin(FIN)]
    t["month"] = t["date"].dt.to_period("M").dt.to_timestamp()
    cols = ["lev_money_positions_long", "lev_money_positions_short", "asset_mgr_positions_long", "asset_mgr_positions_short"]
    t["gross"] = t[cols].sum(axis=1)
    last = t.sort_values("date").groupby(["kind", "cftc_contract_market_code", "month"]).tail(1)
    g = last.groupby(["month", "kind"])["gross"].sum().unstack("kind")
    opt = 1 - g["futonly"] / g["combined"]
    return ((opt - opt.mean()) / opt.std()).rename("OPT"), opt.rename("OPT_raw")


def round1(results: Path, cache: Path, margin_xlsx: str) -> dict:
    gg = pd.read_csv(results / "mechanism" / "m1_group_growth.csv", index_col=0, parse_dates=True).loc["2002-04-01":"2025-10-01"]
    base = gg.join(margin_split(margin_xlsx), how="left")
    base["xb"] = np.log1p(base["g_bank1"]) - base["dIM5"]
    base["xn"] = np.log1p(base["g_bank0"]) - base["dIMr"]
    base["xd"] = base["xb"] - base["xn"]
    opt, opt_raw = option_share(cache / "tff_options_futures.csv")
    base = base.join(opt).join(opt_raw)
    s = {"OPT_raw_range": [float(opt_raw.min()), float(opt_raw.max())]}
    for label, drop in (("all", None), ("no_2020_03_04", [("2020-03-01", "2020-04-01")]), ("no_crisis", CRISIS)):
        d = base.copy()
        if drop:
            m = crisis_mask(d.index, drop)
            d.loc[m, ["xb", "xn", "xd", "gap"]] = np.nan
        d14 = d.loc["2014-01-01":]
        r = {}
        for c in ("xb", "xn", "xd"):
            a = ch.summed(d14[c], {"dVIX": (d14["dVIX"], 1)}, "dVIX")
            a.pop("coefs")
            a["p_shift_upper"] = ch.circular_shift(d14[c], {"dVIX": (d14["dVIX"], 1)}, "dVIX")["p_upper"]
            r[c] = a
        d06 = d.loc["2006-08-01":]
        it = ch.interaction_test(d06["gap"], d06["dVIX"], d06["OPT"])
        it["p_two_sided"] = min(1.0, 2 * min(it["p_upper"], it["p_lower"]))
        r["L2"] = it
        s[label] = r
    s["confirmatory_p"] = {"L1a": s["all"]["xb"]["p_shift_upper"], "L2": s["all"]["L2"]["p_two_sided"]}
    s["holm"] = holm(s["confirmatory_p"])
    return s


def _fred_csv(path: Path) -> pd.Series:
    d = pd.read_csv(path)
    d.columns = ["Date", "v"]
    return pd.Series(pd.to_numeric(d["v"], errors="coerce").to_numpy(), index=pd.to_datetime(d["Date"]))


def round2(results: Path, cache: Path, margin_xlsx: str) -> dict:
    from run_mechanism import load_inputs

    from fcm_network import mechanism as me

    gg = pd.read_csv(results / "mechanism" / "m1_group_growth.csv", index_col=0, parse_dates=True).loc["2002-04-01":"2025-09-01"]
    q = gg[["gap", "dVIX"]].resample("QS").sum(min_count=3)
    a = _fred_csv(cache / "BOGZ1FL664090005Q.csv")
    li = _fred_csv(cache / "BOGZ1FL664190005Q.csv")
    lev = a / (a - li)
    q["dLev"] = np.log(lev).diff().reindex(q.index)
    for k in (2, 3, 4):
        q[f"Q{k}"] = (q.index.quarter == k).astype(float)
    s = {"corr_dLev_dVIXq": float(q[["dLev", "dVIX"]].corr().iloc[0, 1])}
    for label, spans in (("all", []), ("no_crisis", [("2008-07-01", "2009-01-01"), ("2020-01-01", "2020-04-01")])):
        d = q.copy()
        if spans:
            d.loc[crisis_mask(d.index, spans), "gap"] = np.nan
        dummies = {f"Q{k}": (d[f"Q{k}"], 0) for k in (2, 3, 4)}
        regs = {"dLev": (d["dLev"], 0), "dVIX": (d["dVIX"], 0), **dummies}
        k1 = ch.summed(d["gap"], regs, "dLev")
        k1.pop("coefs")
        k1["p_shift_lower"] = ch.circular_shift(d["gap"], regs, "dLev", min_shift=4)["p_lower"]
        without = ch.summed(d["gap"], {"dVIX": (d["dVIX"], 0), **dummies}, "dVIX")["sum"]
        k1["dVIX_coef_without_dLev"] = without
        k1["dVIX_coef_with_dLev"] = ch.summed(d["gap"], regs, "dVIX")["sum"]
        s[label] = {"K1": k1}
    cfg, panel, attrs, sw, shocks, df = load_inputs(str(cache / "fcm_panel.xls"), str(cache / "macro_monthly.csv"))
    p = panel[["ID_For", "Date", "O", "growth Absolute Value O"]].merge(
        attrs[["ID_For", "Date", "bank", "foreign"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    gF = me.group_growth(p[p["bank"] == 1], "foreign")["gap"].loc["2006-02-01":"2025-10-01"]
    f = pd.read_csv(cache / "fred_pnl_funding_daily.csv", index_col=0, parse_dates=True)["DTWEXBGS"]
    dUSD = np.log(ch.month_end(f)).diff().reindex(gF.index)
    x = shocks["dVIX"].reindex(gF.index)
    s["corr_dUSD_dVIX"] = float(pd.concat([dUSD, x], axis=1).corr().iloc[0, 1])
    for label, spans in (("all", []), ("no_crisis", CRISIS)):
        y = gF.copy()
        if spans:
            y[crisis_mask(y.index, spans)] = np.nan
        regs = {"dUSD": (dUSD, 1), "dVIX": (x, 1)}
        k2 = ch.summed(y, regs, "dUSD")
        k2.pop("coefs")
        k2["p_shift_lower"] = ch.circular_shift(y, regs, "dUSD")["p_lower"]
        s[label]["K2"] = k2
    s["confirmatory_p"] = {"K1": s["all"]["K1"]["p_shift_lower"], "K2": s["all"]["K2"]["p_shift_lower"]}
    s["holm"] = holm(s["confirmatory_p"])
    return s


def round3(results: Path, cache: Path, margin_xlsx: str) -> dict:
    from run_lit_channels import workbook_fields
    from run_mechanism import load_inputs

    from fcm_network import mechanism as me
    from fcm_network import quality as qu
    from fcm_network.bankcluster import strata_codes
    from fcm_network.io import load_main_data
    from fcm_network.panel import build_panel

    data = str(cache / "fcm_panel.xls")
    cfg, panel, attrs, sw, shocks, df = load_inputs(data, str(cache / "macro_monthly.csv"))
    _, rep = build_panel(load_main_data(data), cfg)
    f = workbook_fields(data, rep.links, ["Total Amount of Retail Forex Obligation"])
    retail_ids = set(f.loc[f["Total Amount of Retail Forex Obligation"] > 0, "ID_For"])
    d0 = df[(df["bank_modal"] == 0) & (df["Date"] >= "2002-04-01") & (df["Date"] <= "2025-10-01")].copy()
    d0["retail"] = d0["ID_For"].isin(retail_ids).astype(float)
    s = {"n_retail_nonbank_fcms": int(d0.loc[d0["retail"] == 1, "ID_For"].nunique())}
    rng = np.random.default_rng(97)
    for label, spans in (("all", []), ("no_crisis", CRISIS)):
        d = d0.copy()
        if spans:
            d.loc[crisis_mask(pd.DatetimeIndex(d["Date"]), spans), "y"] = np.nan
        des = me.build_design(d, ("dVIX",), ("bd", "foreign", "size"))
        lab = qu.firm_level(des, "retail")
        n1 = me.permutation_test(des, None, rng, 999, lab, qu.strata_for(des, ("bd", "foreign")))["dVIX"]
        des2 = me.build_design(d, ("dVIX",), ("bd", "foreign"))
        size_f = qu.firm_level(des2, "size")
        bins = [qu.firm_level(des2, c, "mode") for c in ("bd", "foreign")]
        strata = strata_codes(np.full(len(size_f), np.nan), *bins)
        n2 = me.permutation_test(des2, None, rng, 999, size_f, strata)["dVIX"]
        s[label] = {"N1_retail": n1, "N2_size": n2, "n_fcms": int(len(des.firms)), "n_obs": int(len(des.df))}
    s["confirmatory_p"] = {"N1": s["all"]["N1_retail"]["p_lower"], "N2": s["all"]["N2_size"]["p_upper"]}
    s["holm"] = holm(s["confirmatory_p"])
    return s


def buffer_round(results: Path, cache: Path, margin_xlsx: str) -> dict:
    import statsmodels.api as sm
    from run_mechanism import load_inputs

    cfg, panel, attrs, sw, shocks, df = load_inputs(str(cache / "fcm_panel.xls"), str(cache / "macro_monthly.csv"))
    c = pd.read_excel(margin_xlsx)
    c.columns = [x.replace("\n", " ") for x in c.columns]
    c["Date"] = pd.to_datetime(c["Business Date"]).dt.to_period("M").dt.to_timestamp()
    c = c.set_index("Date")
    im5 = c["Customer Futures"] * c["Top5 % Futures"]
    imr = c["Customer Futures"] * (1 - c["Top5 % Futures"])
    p = panel[["ID_For", "Date", "O", "S"]].copy()
    p = p.merge(attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left")
    p["OS"] = p["O"].fillna(0) + p["S"].fillna(0)
    p = p[(p["Date"] >= "2013-12-01") & (p["Date"] <= "2025-10-01")]
    p["rank"] = p.groupby("Date")["OS"].rank(ascending=False, method="first")
    top = p["rank"] <= 5
    s = {"top5_bank_share_of_slots": float(p.loc[top, "bank"].mean())}
    out = {}
    for label, col in (("O_plus_S", "OS"), ("O_only", "O")):
        ft = p[top].groupby("Date")[col].sum()
        fr = p[~top].groupby("Date")[col].sum()
        lr = (np.log(fr / imr) - np.log(ft / im5)).dropna()
        m = sm.OLS(lr, np.ones(len(lr))).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
        b1 = {"mean_log_ratio": float(m.params.iloc[0]), "t_hac": float(m.tvalues.iloc[0]), "n": int(m.nobs)}
        b1["p_one_sided"] = float(1 - stats.norm.cdf(b1["t_hac"]))
        b1["R_top_median"] = float((ft / im5).median())
        b1["R_rest_median"] = float((fr / imr).median())
        dl = lr.diff()
        x = shocks["dVIX"].reindex(dl.index)
        res = {}
        for lab2, drop in (("all", []), ("no_2020_03_04", ["2020-03-01", "2020-04-01"])):
            y = dl.copy()
            y.loc[y.index.isin(pd.to_datetime(drop))] = np.nan
            b2 = ch.summed(y, {"dVIX": (x, 1)}, "dVIX")
            b2.pop("coefs")
            b2["p_shift_lower"] = ch.circular_shift(y, {"dVIX": (x, 1)}, "dVIX")["p_lower"]
            res[lab2] = b2
        out[label] = {"B1": b1, "B2": res}
    s.update(out)
    s["confirmatory_p"] = {"B1": s["O_plus_S"]["B1"]["p_one_sided"], "B2": s["O_plus_S"]["B2"]["all"]["p_shift_lower"]}
    s["holm"] = holm(s["confirmatory_p"])
    return s


def round456(results: Path, cache: Path, margin_xlsx: str) -> dict:
    gg = pd.read_csv(results / "mechanism" / "m1_group_growth.csv", index_col=0, parse_dates=True).loc["2002-04-01":"2025-10-01"]
    fl = pd.read_csv(results / "quality" / "q1_dollar_flows.csv", index_col=0, parse_dates=True)
    d = gg.join(fl[["TB"]])
    ci = pd.read_csv(cache / "CILDCBW027SBOG.csv", parse_dates=["Date"]).set_index("Date").iloc[:, 0]
    d["dCI"] = np.log(ch.month_end(pd.to_numeric(ci, errors="coerce"))).diff().reindex(d.index)
    mac = pd.read_csv(cache / "macro_monthly.csv", parse_dates=["Date"]).set_index("Date")
    ff = mac["FEDFUNDS"].reindex(d.index)
    d["FF"] = (ff - ff.mean()) / ff.std()
    t = pd.read_csv(cache / "disagg_commodities.csv", dtype={"cftc_contract_market_code": str}, parse_dates=["date"])
    t["month"] = t["date"].dt.to_period("M").dt.to_timestamp()
    t["gross"] = t["prod_merc_positions_long"] + t["prod_merc_positions_short"]
    last = t.sort_values("date").groupby(["cftc_contract_market_code", "month"]).tail(1)
    d["dHedge"] = np.log(last.groupby("month")["gross"].sum()).diff().reindex(d.index)
    s = {"corr_with_dVIX": {c: float(d[[c, "dVIX"]].corr().iloc[0, 1]) for c in ("dCI", "dHedge")}}
    for label, spans in (("all", []), ("no_crisis", CRISIS)):
        x = d.copy()
        if spans:
            x.loc[crisis_mask(x.index, spans), ["gap", "TB", "g_bank0", "g_bank1"]] = np.nan
        res = {}
        for yname in ("gap", "TB"):
            regs = {"dCI": (x["dCI"], 1), "dVIX": (x["dVIX"], 1)}
            a = ch.summed(x[yname], regs, "dCI")
            a.pop("coefs")
            a["p_shift_upper"] = ch.circular_shift(x[yname], regs, "dCI")["p_upper"]
            med = ch.mediated_share(x[yname], {"dVIX": (x["dVIX"], 1)}, {"dCI": (x["dCI"], 1)}, seed=101)
            a["share"], a["share_ci90"] = med["share"], med["ci90"]
            res[f"D1_{yname}"] = a
        res["E1"] = ch.interaction_test(x["gap"], x["dVIX"], x["FF"])
        x06 = x.loc["2006-08-01":]
        for g in ("g_bank0", "g_bank1"):
            regs = {"dHedge": (x06["dHedge"], 1), "dVIX": (x06["dVIX"], 1)}
            a = ch.summed(x06[g], regs, "dHedge")
            a.pop("coefs")
            a["p_shift_upper"] = ch.circular_shift(x06[g], regs, "dHedge")["p_upper"]
            res[f"H1_{g}"] = a
        s[label] = res
    s["confirmatory_p"] = {
        "D1": s["all"]["D1_gap"]["p_shift_upper"],
        "E1": s["all"]["E1"]["p_upper"],
        "H1": s["all"]["H1_g_bank0"]["p_shift_upper"],
    }
    s["holm"] = holm(s["confirmatory_p"])
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--results", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--margin-xlsx", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fn = ROUNDS[a.round]
    s = fn(Path(a.results), Path(a.cache), a.margin_xlsx)
    with open(out / f"loop_round{a.round}_summary.json", "w") as f:
        json.dump(s, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return s


ROUNDS: dict = {0: buffer_round, 1: round1, 2: round2, 3: round3, 456: round456}

if __name__ == "__main__":
    main()

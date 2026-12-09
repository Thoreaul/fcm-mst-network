"""FCM failure event study and open robustness checks (docs/analysis_plan_events.md).

python scripts/run_failures_robustness.py --data WORKBOOK --macro macro_monthly.csv --out results/failures_robustness [--part A|B|all]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from run_volatility_response import CONTROLS, load_inputs, m2_sample

from fcm_network import events as ev
from fcm_network import mechanism as me
from fcm_network import quality as q

FAILED = {  # ID_For -> event month (public records)
    154: ("Refco", "2005-10-01"),
    226: ("MF Global", "2011-10-01"),
    145: ("Peregrine", "2012-07-01"),
    170: ("Sentinel", "2007-08-01"),
    105: ("Lehman", "2008-09-01"),
}
PRIMARY = ["Refco", "MF Global", "Peregrine"]
CRISIS = [("2008-09-01", "2009-03-01"), ("2020-03-01", "2020-04-01")]


def flows_panel(panel, attrs, drop_failed=True):
    p = panel[["ID_For", "Date", "O", "growth Absolute Value O"]].merge(
        attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    p = p.sort_values(["ID_For", "Date"])
    p["bank_prev"] = p.groupby("ID_For")["bank"].shift(1)
    p = p[p["bank"] == p["bank_prev"]]
    if drop_failed:
        for fid, (_, e) in FAILED.items():
            cut = pd.Timestamp(e) - pd.DateOffset(months=6)
            p = p[~((p["ID_For"] == fid) & (p["Date"] >= cut))]
    return p


def failed_shares(panel):
    tot = panel.groupby("Date")["O"].sum()
    out = {}
    for fid, (name, e) in FAILED.items():
        s = panel[(panel["ID_For"] == fid) & (panel["O"] > 0) & (panel["Date"] < pd.Timestamp(e))].sort_values("Date")
        if len(s):
            last = s.iloc[-1]
            out[name] = {"last_report": str(last["Date"].date()), "share_of_total": float(last["O"] / tot.loc[last["Date"]])}
    return out


def part_a(panel, attrs, shocks, seed=41):
    p = flows_panel(panel, attrs)
    fl = q.dollar_flows(p).loc["2002-04-01":]
    gg = me.group_growth(p, "bank").loc["2002-04-01":]
    series = {"TN": (fl["TN"], "lower"), "TB": (fl["TB"], "upper"), "gap": (gg["gap"], "upper")}
    x = shocks["dVIX"]
    events = {name: e for _, (name, e) in FAILED.items()}
    res = {"failed_fcm_share": failed_shares(panel)}
    for k, (y, side) in series.items():
        rng = np.random.default_rng(seed + len(k))
        main = ev.event_study(y, x, events, PRIMARY, h=3, side=side, rng=rng)
        sens = {
            "h1": ev.event_study(y, x, events, PRIMARY, h=1, side=side, rng=rng),
            "h6": ev.event_study(y, x, events, PRIMARY, h=6, side=side, rng=rng),
            "raw": ev.event_study(y, None, events, PRIMARY, h=3, side=side, rng=rng),
        }
        loo = {}
        for drop in PRIMARY:
            keep = [n for n in PRIMARY if n != drop]
            r = ev.event_study(y, x, events, keep, h=3, side=side, rng=rng)
            loo[f"without_{drop}"] = {"pooled": r["pooled"], "p_pooled": r["p_pooled"]}
        sens["leave_one_out"] = loo
        short = {kk: {"pooled": v["pooled"], "p_pooled": v["p_pooled"]} for kk, v in sens.items() if kk != "leave_one_out"}
        res[k] = {"main": main, "sensitivity": {**short, "leave_one_out": loo}}
    res["confirmatory_E1_p"] = res["TN"]["main"]["p_pooled"]
    return res


def part_b1(panel, attrs, shocks):
    p = flows_panel(panel, attrs, drop_failed=False)
    fl = q.dollar_flows(p).join(shocks["dVIX"], how="left").loc["2002-04-01":]
    out = {}
    crisis = np.zeros(len(fl), bool)
    for a, b in CRISIS:
        crisis |= (fl.index >= a) & (fl.index <= b)
    fail = ev.event_mask(pd.DatetimeIndex(fl.index), [e for _, e in FAILED.values()], 1, 3)
    for name, mask in (("all_months", np.zeros(len(fl), bool)), ("no_crisis", crisis), ("no_crisis_no_failures", crisis | fail)):
        tt = fl["TT"].where(~mask)
        hac = me.lagged_sum_regression(tt, fl["dVIX"], 1)
        cs = me.circular_shift_sum(tt, fl["dVIX"], 1, 12)
        out[name] = {**hac, "p_shift_upper": cs["p_upper"], "n_removed": int(mask.sum())}
    loyo = []
    for yr in sorted(set(fl.index.year)):
        tt = fl["TT"].where(fl.index.year != yr)
        r = me.lagged_sum_regression(tt, fl["dVIX"], 1)
        loyo.append({"year_left_out": int(yr), "sum": r["sum"], "t_hac": r["t_hac"]})
    loyo = pd.DataFrame(loyo)
    out["leave_one_year_out"] = {
        "sum_min": float(loyo["sum"].min()),
        "sum_max": float(loyo["sum"].max()),
        "t_min": float(loyo["t_hac"].min()),
        "t_max": float(loyo["t_hac"].max()),
        "year_at_t_min": int(loyo.loc[loyo["t_hac"].idxmin(), "year_left_out"]),
    }
    return out, loyo


def part_b2(df, observed_bank_vix=0.130, reps=100, n_perm=99, seed=51):
    d = m2_sample(df)
    des = me.build_design(d, ("dVIX", "dOVX"), CONTROLS)
    lab, strata = me.firm_strata(des)
    dd = des.df
    sd_y = float(dd["y"].std())
    _, ti = np.unique(dd["Date"], return_inverse=True)
    sv, so = float(dd["dVIX"].std()), float(dd["dOVX"].std())
    v, o = dd["dVIX"].to_numpy() / sv, dd["dOVX"].to_numpy() / so
    bank = lab[des.fi]
    eff = 0.15 * sd_y
    resp_v = eff * (dd["bd"].fillna(0) + dd["foreign"].fillna(0) - 0.7 * dd["size"]).to_numpy()
    resp_o = eff * (-dd["bd"].fillna(0) + 0.5 * dd["size"]).to_numpy()
    groups = dd.groupby("ID_For").indices
    target = observed_bank_vix * sv  # bank response to a one-s.d. dVIX shock
    rows = []
    for kappa in (0.0, 0.25, 0.5, 0.75, 1.0):
        for r in range(reps):
            rng = np.random.default_rng(seed + 1000 * r + int(kappa * 100))
            month_fx = rng.standard_normal(ti.max() + 1) * sd_y
            e = np.zeros(len(dd))
            for idx in groups.values():
                u = rng.standard_t(5, len(idx)) / np.sqrt(5 / 3)
                xx = np.zeros(len(idx))
                for k in range(len(idx)):
                    xx[k] = (-0.17 * xx[k - 1] if k else 0.0) + u[k]
                e[idx] = xx * sd_y
            y = month_fx[ti] + resp_v * v + resp_o * o - kappa * target * bank * o + e
            res = me.permutation_test(des, y, rng, n_perm, lab, strata)
            rows.append({"kappa": kappa, "rep": r, "p": res["dOVX"]["p_lower"]})
    pw = pd.DataFrame(rows)
    power = pw.groupby("kappa")["p"].apply(lambda s: float((s < 0.05).mean())).to_dict()
    mde = next((k for k in sorted(power) if k > 0 and power[k] >= 0.8), None)
    return {"power": power, "smallest_kappa_80": mde, "bank_vix_response_per_sd": target, "sd_dOVX": so}, pw


def part_b3(df, shocks, n_perm=999, seed=61):
    s = shocks.loc["2008-07-01":, ["dVIX", "dOVX", "dGVZ"]].dropna()
    orth, corr = {}, {}
    for c in ("dOVX", "dGVZ"):
        X = np.column_stack([np.ones(len(s)), s["dVIX"]])
        b, *_ = np.linalg.lstsq(X, s[c].to_numpy(), rcond=None)
        orth[c + "_perp"] = pd.Series(s[c].to_numpy() - X @ b, index=s.index)
        corr[c] = float(np.corrcoef(s["dVIX"], s[c])[0, 1])
    d = df[df["Date"] >= "2008-07-01"].drop(columns=[c for c in orth if c in df.columns]).copy()
    for c, ser in orth.items():
        d[c] = d["Date"].map(ser)
    shocks_used = ("dVIX", "dOVX_perp", "dGVZ_perp")
    des = me.build_design(d, shocks_used, CONTROLS)
    perm = me.permutation_test(des, None, np.random.default_rng(seed), n_perm)
    cf = me.clustered_fit(des).set_index("term")
    return {
        "corr_with_dVIX": corr,
        "n_obs": int(len(des.df)),
        "n_fcms": int(len(des.firms)),
        "perm": perm,
        "clustered_t": {f"bankx{sh}": float(cf.loc[f"bankx{sh}", "t_twoway"]) for sh in shocks_used},
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--macro", required=True)
    ap.add_argument("--out", default="results/failures_robustness")
    ap.add_argument("--part", default="all")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg, panel, attrs, sw, shocks, df = load_inputs(a.data, a.macro)
    summ = {}
    if a.part in ("A", "all"):
        summ["A"] = part_a(panel, attrs, shocks)
    if a.part in ("B", "all"):
        b1, loyo = part_b1(panel, attrs, shocks)
        loyo.to_csv(out / "b1_leave_one_year_out.csv", index=False)
        b2, pw = part_b2(df)
        pw.to_csv(out / "b2_power_m2b.csv", index=False)
        summ["B1"], summ["B2"], summ["B3"] = b1, b2, part_b3(df, shocks)
    with open(out / f"events_summary_{a.part}.json", "w") as f:
        json.dump(summ, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    return summ


if __name__ == "__main__":
    main()

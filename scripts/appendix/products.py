"""Product mix as a mechanism (docs/plans/analysis_plan_products.md).

    python scripts/appendix/products.py --data EXTENDED.xlsx --inputs inputs --out results/products [--fia FIA.xlsx]

Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.config import Config
from fcm_network.data import inputs as din
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel
from fcm_network.groups import bankcluster as bc
from fcm_network.stats.multitest import holm

FIN = ("020601", "042601", "043602", "044601", "13874A")
COMM = ("001602", "002602", "005602", "023651", "067651")
TREAS = FIN[:4]
EMINI = FIN[4:]


def monthly_oi(path: Path, codes, col: str = "open_interest_all", kind: str | None = None) -> pd.Series:
    d = pd.read_csv(path, dtype={"cftc_contract_market_code": str}, parse_dates=["date"])
    if kind is not None:
        d = d[d["kind"] == kind]
    d = d[d["cftc_contract_market_code"].isin(codes)]
    d["month"] = d["date"].dt.to_period("M").dt.to_timestamp()
    last = d.sort_values("date").groupby(["cftc_contract_market_code", "month"]).tail(1)
    w = last.pivot_table(index="month", columns="cftc_contract_market_code", values=col, aggfunc="sum")
    w = w.dropna()  # months with every contract
    return w.sum(axis=1)


def coef_sum(y: pd.Series, X: pd.DataFrame, cols) -> float:
    d = pd.concat([y.rename("y"), X], axis=1).dropna()
    A = np.column_stack([np.ones(len(d)), d[list(X.columns)].to_numpy(float)])
    b, *_ = np.linalg.lstsq(A, d["y"].to_numpy(float), rcond=None)
    names = ["const", *X.columns]
    return float(sum(b[names.index(c)] for c in cols))


def lagged(x: pd.Series, name: str) -> pd.DataFrame:
    return pd.DataFrame({name: x, f"{name}_l1": x.shift(1)})


def pm1(y, F) -> float:
    return coef_sum(y, lagged(F, "F"), ["F", "F_l1"])


def pm2(y, F, v) -> float:
    b0 = coef_sum(y, lagged(v, "V"), ["V", "V_l1"])
    b1 = coef_sum(y, pd.concat([lagged(v, "V"), lagged(F, "F")], axis=1), ["V", "V_l1"])
    return 1 - b1 / b0


def shifts(x: pd.Series, min_shift: int = 12):
    xs = x.dropna()
    n = len(xs)
    for s in range(min_shift, n - min_shift + 1):
        yield pd.Series(np.roll(xs.to_numpy(), s), index=xs.index)


def p_up(obs, null) -> float:
    v = np.asarray(null, float)
    return (1 + int((v >= obs).sum())) / (len(v) + 1)


def loo_size(null) -> float:
    v = np.asarray(null, float)
    return float(np.mean([p_up(v[i], np.delete(v, i)) < 0.05 for i in range(len(v))]))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", default="results/products")
    ap.add_argument("--fia", default=None, help="FIA monthly volume / OI workbook (context only)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    inp = Path(a.inputs)

    cfg = Config()
    panel, rep = build_panel(load_main_data(a.data), cfg)
    attrs = bc.load_attributes(a.data, rep.links)
    gap = din.gap_series(panel, attrs)["gap"]
    fin = monthly_oi(inp / "tff_options_futures.csv", FIN, kind="futonly")
    com = monthly_oi(inp / "disagg_commodities.csv", COMM)
    vix = pd.read_csv(inp / "macro_monthly.csv", parse_dates=["Date"]).set_index("Date")["VIX"]
    dfin, dcom = np.log(fin).diff(), np.log(com).diff()
    F = (dfin - dcom).rename("F")
    v = np.log(vix).diff().rename("V")
    idx = gap.index.intersection(F.dropna().index).intersection(v.dropna().index)
    y, F, v = gap.loc[idx], F.loc[idx], v.loc[idx]
    s: dict = {"sample": [str(idx[0].date()), str(idx[-1].date())], "n_months": len(idx)}

    # calibration
    n1 = np.array([pm1(y, Fs) for Fs in shifts(F)])
    n2 = np.array([pm2(y, Fs, v) for Fs in shifts(F)])
    c_unit = float(y.std() / F.std() / 4)
    pw = {}
    for m in (0.5, 1.0):
        yy = y + m * c_unit * F
        obs = pm1(yy, F)
        nn = np.array([pm1(yy, Fs) for Fs in shifts(F)])
        pw[f"planted_{m}"] = {"c": m * c_unit, "p": p_up(obs, nn)}
    s["calibration"] = {"PM1_size": loo_size(n1), "PM2_size": loo_size(n2), "n_shifts": len(n1), "PM1_power_planted": pw}

    o1, o2 = pm1(y, F), pm2(y, F, v)
    s["PM1"] = {"coef_sum": o1, "null_mean": float(n1.mean()), "p": p_up(o1, n1)}
    s["PM2"] = {
        "mediated_share": o2,
        "null_mean": float(n2.mean()),
        "p": p_up(o2, n2),
        "vix_sum_without": coef_sum(y, lagged(v, "V"), ["V", "V_l1"]),
        "vix_sum_with": coef_sum(y, pd.concat([lagged(v, "V"), lagged(F, "F")], axis=1), ["V", "V_l1"]),
    }
    adj = holm(np.array([s["PM1"]["p"], s["PM2"]["p"]]))
    s["holm"] = {"PM1": float(adj[0]), "PM2": float(adj[1])}
    s["significant"] = {k: bool(x < 0.05) for k, x in s["holm"].items()}

    ex: dict = {}
    for name, x in (("financial_only", dfin.loc[idx]), ("commodity_only", dcom.loc[idx])):
        nn = np.array([pm1(y, xs) for xs in shifts(x)])
        o = pm1(y, x)
        ex[name] = {"coef_sum": o, "p_upper": p_up(o, nn), "p_lower": p_up(-o, -nn)}
    for name, codes in (("treasury_minus_commodity", TREAS), ("emini_minus_commodity", EMINI)):
        f2 = (np.log(monthly_oi(inp / "tff_options_futures.csv", codes, kind="futonly")).diff() - dcom).loc[idx]
        nn = np.array([pm1(y, xs) for xs in shifts(f2)])
        o = pm1(y, f2)
        ex[name] = {"coef_sum": o, "p_upper": p_up(o, nn)}
    comb = monthly_oi(inp / "tff_options_futures.csv", FIN, kind="combined")
    fut = monthly_oi(inp / "tff_options_futures.csv", FIN, kind="futonly")
    osh = ((comb - fut) / comb).diff().loc[idx]
    nn = np.array([pm1(y, xs) for xs in shifts(osh)])
    o = pm1(y, osh)
    ex["options_share_financial"] = {"coef_sum": o, "p_two_sided": min(1.0, 2 * min(p_up(o, nn), p_up(-o, -nn)))}
    if a.fia:
        rd = pd.read_excel(a.fia, sheet_name="Raw Data")
        us = rd[rd["Jurisdiction"].astype(str).str.contains("United States")]
        vol = us.groupby(["Type", "New Group"])[rd.columns[11]].sum()
        ex["fia_us_volume_share"] = {f"{k[0]}|{k[1]}": float(x / vol.sum()) for k, x in vol.items() if x / vol.sum() >= 0.01}
        ex["fia_month"] = str(rd.columns[11])
    s["exploratory"] = ex

    with open(out / "products_summary.json", "w") as fh:
        json.dump(s, fh, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print(json.dumps(s, indent=2, default=str))
    return s


if __name__ == "__main__":
    main()

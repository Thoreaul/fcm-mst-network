"""Analysis inputs shared by the study's scripts: the firm-month panel with shocks, workbook fields, margin and hedging factors."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.config import Config
from fcm_network.data.io import load_main_data, parse_month
from fcm_network.data.panel import build_panel, link_successions
from fcm_network.groups import bankcluster as bc
from fcm_network.mechanism import response as me

CONTROLS = ("bd", "foreign", "size")


def load_inputs(data: str, macro_path: str):
    cfg = Config()
    panel, rep = build_panel(load_main_data(data), cfg)
    attrs = bc.load_attributes(data, rep.links)
    sw = pd.read_excel(data, sheet_name="MainData", usecols=["ID_For", "Year", "Month", "Customer Amount Cleared Swap Seg Required"])
    sw["Date"] = pd.to_datetime(
        {"year": pd.to_numeric(sw["Year"], errors="coerce"), "month": sw["Month"].map(parse_month), "day": 1}, errors="coerce"
    )
    sw = sw.dropna(subset=["ID_For", "Date"]).copy()
    sw["ID_For"] = sw["ID_For"].astype(int)
    sw = link_successions(sw, rep.links)
    sw["swap"] = (pd.to_numeric(sw["Customer Amount Cleared Swap Seg Required"], errors="coerce") > 0).astype(float)
    sw = sw.groupby(["ID_For", "Date"], as_index=False)["swap"].max()
    m = pd.read_csv(macro_path, parse_dates=["Date"]).set_index("Date").sort_index()
    shocks = pd.DataFrame(
        {
            "dVIX": np.log(m["VIX"]).diff(),
            "dOVX": np.log(m["OVX"]).diff(),
            "dGVZ": np.log(m["GVZ"]).diff(),
            "dFF": m["FEDFUNDS"].diff(),
        }
    )
    df = me.firm_month_panel(panel, attrs, shocks, sw)
    return cfg, panel, attrs, sw, shocks, df


def m2_sample(df):
    return df[(df["Date"] >= "2007-07-01")].copy()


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


def load_factors(inputs: Path) -> pd.DataFrame:
    """Monthly dIM5 (top-five customer futures margin) and dHedge (commodity hedgers' gross positions)."""
    c = pd.read_excel(inputs / "cleared_margin.xlsx")
    c.columns = [x.replace("\n", " ") for x in c.columns]
    c["Date"] = pd.to_datetime(c["Business Date"]).dt.to_period("M").dt.to_timestamp()
    c = c.set_index("Date").sort_index()
    im5 = c["Customer Futures"].astype(float) * c["Top5 % Futures"].astype(float)
    t = pd.read_csv(inputs / "disagg_commodities.csv", dtype={"cftc_contract_market_code": str}, parse_dates=["date"])
    t["month"] = t["date"].dt.to_period("M").dt.to_timestamp()
    t["gross"] = t["prod_merc_positions_long"] + t["prod_merc_positions_short"]
    last = t.sort_values("date").groupby(["cftc_contract_market_code", "month"]).tail(1)
    hedge = last.groupby("month")["gross"].sum()
    return pd.DataFrame({"dIM5": np.log(im5).diff(), "dHedge": np.log(hedge).diff()}).dropna()


def gap_series(panel, attrs):
    p = panel[["ID_For", "Date", "O", "growth Absolute Value O"]].merge(
        attrs[["ID_For", "Date", "bank"]].drop_duplicates(["ID_For", "Date"]), on=["ID_For", "Date"], how="left"
    )
    p = p.sort_values(["ID_For", "Date"])
    p["bank_prev"] = p.groupby("ID_For")["bank"].shift(1)
    p = p[p["bank"] == p["bank_prev"]]
    return me.group_growth(p, "bank").loc["2002-04-01":]

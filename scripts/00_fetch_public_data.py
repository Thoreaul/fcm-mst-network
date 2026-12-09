"""Download the public inputs of the pipeline into one folder.

python scripts/00_fetch_public_data.py --out inputs [--cleared-margin-xlsx PATH]

FRED (fred.stlouisfed.org) and the CFTC public reporting API
(publicreporting.cftc.gov) are fetched directly. Two inputs need a browser:
* CFTC Cleared Margin Reports: www.cftc.gov refuses scripted downloads; save
  "CFTC ClearedMarginReport Data_<MONTH>.xlsx" from
  https://www.cftc.gov/MarketReports/ClearedMarginReports/index.htm and pass it
  with --cleared-margin-xlsx; it is copied to inputs/cleared_margin.xlsx and its
  customer futures margin written to inputs/cleared_margin_customer_futures.csv.
* CFTC Bank Participation Reports (January 2023 to 2026, descriptive table only):
  https://www.cftc.gov/MarketReports/BankParticipation/deajanYYf.
The FCM workbook itself is private and is never fetched or stored here.
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
CFTC = "https://publicreporting.cftc.gov/resource/{}.json?"
TFF_FUT, TFF_COMB, DISAGG_FUT = "gpe5-46if", "yw9f-hn96", "72hh-3qpy"
TFF_ALL = ["13874A", "043602", "044601", "042601", "020601", "020604", "043607"]
TFF_CORE = ["13874A", "043602", "044601", "042601", "020601"]
COMMODITIES = ["002602", "005602", "001602", "067651", "023651"]  # corn, soybeans, SRW wheat, WTI, natural gas
DAILY = [
    "NASDAQCOM",
    "SP500",
    "DCPF3M",
    "DTB3",
    "NFCI",
    "NFCIRISK",
    "NFCICREDIT",
    "NFCILEVERAGE",
    "TEDRATE",
    "BAA10Y",
    "DTWEXBGS",
    "DCOILWTICO",
]


def fred(sid: str) -> pd.Series:
    raw = urllib.request.urlopen(FRED.format(sid), timeout=60).read()
    d = pd.read_csv(io.BytesIO(raw))
    return pd.Series(pd.to_numeric(d.iloc[:, 1], errors="coerce").to_numpy(), index=pd.to_datetime(d.iloc[:, 0]), name=sid)


def fred_raw(sid: str, path: Path, date_col: str = "observation_date"):
    s = fred(sid)
    pd.DataFrame({date_col: s.index.strftime("%Y-%m-%d"), sid: s.to_numpy()}).to_csv(path, index=False)


def monthly_mean(s: pd.Series) -> pd.Series:
    return s.resample("MS").mean().round(2)


def cftc(dataset: str, select: str, codes: list[str]) -> pd.DataFrame:
    q = {"$select": select, "$where": "cftc_contract_market_code in({})".format(",".join(f"'{c}'" for c in codes)), "$limit": "50000"}
    rows = json.loads(urllib.request.urlopen(CFTC.format(dataset) + urllib.parse.urlencode(q), timeout=120).read())
    t = pd.DataFrame(rows)
    t["date"] = pd.to_datetime(t["report_date_as_yyyy_mm_dd"])
    for c in select.split(","):
        if c.endswith(("_all", "_long", "_short")):
            t[c] = pd.to_numeric(t[c], errors="coerce")
    return t


def fetch(out: Path) -> None:
    vix = fred("VIXCLS")
    vm = monthly_mean(vix)
    pd.DataFrame({"observation_date": vm.index.strftime("%Y-%m-%d"), "VIXCLS": vm.to_numpy()}).loc[
        lambda d: d.observation_date >= "2001-01-01"
    ].to_csv(out / "VIXCLS_monthly.csv", index=False)
    macro = pd.DataFrame(
        {
            "FEDFUNDS": fred("FEDFUNDS"),
            "WPU01": fred("WPU01"),
            "VIX": vm,
            "OVX": monthly_mean(fred("OVXCLS")),
            "GVZ": monthly_mean(fred("GVZCLS")),
        }
    ).loc["2001-01-01":]
    macro.index.name = "Date"
    macro.to_csv(out / "macro_monthly.csv")
    fred_raw("DGS10", out / "DGS10_daily.csv")
    fred_raw("IR14270", out / "IR14270.csv")
    for sid in ("BOGZ1FL664090005Q", "BOGZ1FL664190005Q"):
        fred_raw(sid, out / f"{sid}.csv")
    for sid in ("DPSLCBW027SBOG", "CILDCBW027SBOG"):
        fred_raw(sid, out / f"{sid}.csv", date_col="Date")
    daily = pd.concat({sid: fred(sid) for sid in DAILY}, axis=1).sort_index()
    daily.index.name = "Date"
    daily.to_csv(out / "fred_pnl_funding_daily.csv")
    base = "report_date_as_yyyy_mm_dd,cftc_contract_market_code"
    pos = "open_interest_all,lev_money_positions_long,lev_money_positions_short,asset_mgr_positions_long,asset_mgr_positions_short"
    cftc(TFF_FUT, f"{base},market_and_exchange_names,{pos}", TFF_ALL).to_csv(out / "tff_financial.csv", index=False)
    both = []
    for ds, kind in ((TFF_COMB, "combined"), (TFF_FUT, "futonly")):
        t = cftc(ds, f"{base},{pos}", TFF_CORE)
        t["kind"] = kind
        both.append(t)
    pd.concat(both).to_csv(out / "tff_options_futures.csv", index=False)
    hed = "open_interest_all,prod_merc_positions_long,prod_merc_positions_short"
    cftc(DISAGG_FUT, f"{base},market_and_exchange_names,{hed}", COMMODITIES).to_csv(out / "disagg_commodities.csv", index=False)


def cleared_margin(xlsx: Path, out: Path) -> None:
    shutil.copyfile(xlsx, out / "cleared_margin.xlsx")
    c = pd.read_excel(xlsx)
    c.columns = [x.replace("\n", " ") for x in c.columns]
    d = pd.to_datetime(c["Business Date"]).dt.to_period("M").dt.to_timestamp()
    pd.DataFrame({"Date": d, "IM": c["Customer Futures"].astype(float)}).to_csv(out / "cleared_margin_customer_futures.csv", index=False)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="inputs")
    ap.add_argument("--cleared-margin-xlsx")
    ap.add_argument("--skip-download", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if not a.skip_download:
        fetch(out)
    if a.cleared_margin_xlsx:
        cleared_margin(Path(a.cleared_margin_xlsx), out)


if __name__ == "__main__":
    main()

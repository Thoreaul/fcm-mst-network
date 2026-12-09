"""Pseudo data with the layout of every input of the study, for running the whole package.

The FCM workbook is not distributed (see the README's data availability statement). So
that every script can be run without it, this module writes:

* ``FCM_pseudo.xlsx``: the workbook (sheets MainData and IDlookup, all 38 MainData
  columns, monthly from 2002-01 to 2025-10);
* ``FCM_pseudo_ext.xlsx``: the same panel extended to 2026-09, standing in for the
  workbook with the later CFTC reports appended (scripts/20_extend_panel.py);
* ``inputs/``: every public input in the format written by scripts/00_fetch_public_data.py
  and scripts/appendix/fetch_dealer_capacity.py;
* ``transfer_events.csv`` and ``gsib_parent_map.csv``: the two non-distributed
  hand-coded files, in their formats.

Everything is drawn from a stated model; no value comes from the real data. Growth of
customer funds is a factor model with a market factor tied to the change in log VIX, a
bank factor that loads more on VIX shocks, broker-dealer and foreign-parent factors, a
commodity-hedging factor for non-bank FCMs and Student-t noise. The structure exists
only so that tests have something to find; results on pseudo data mean nothing.
"""

from __future__ import annotations

import calendar
from pathlib import Path

import numpy as np
import pandas as pd

MAIN_COLUMNS = [
    "Period", "No", "ID_For", " Merchant Name", " Merchant Name.1", "Identifer", "FCM BD", "DSRO", "As of\nDate",
    "Adjusted Net Capital", "Net Capital  Requirement", "Risk Based Requirement Capital ", "Excess  Net Capital",
    "Customers' Assets in Seg", "Customers' Seg Required 4d(a)(2)", "Excess/Deficient Funds in Seg", "Target Residual Interest in Seg",
    "Funds in Separate Section 30.7 Accounts", "Customer Amount Pt. 30 Required",
    "Excess/Deficient Funds in Separate Section 30.7 Accounts",
    "Target Residual Interest in Section 30.7", "Funds in Separate Cleared Swap Segregation", "Customer Amount Cleared Swap Seg Required",
    "Excess/Deficient Funds in Cleared Swap Seg Accounts", "Target Residual Interest in Cleared Swap Seg",
    "Total Amount of Retail Forex Obligation", "Year", "Month", "Month.1", "RegAs", "DSRO1", "DSRO2", "Month Check",
    "Bank/Nonbank", "Region", "Country", "Unnamed: 36", "Unnamed: 37",
]  # fmt: skip

# FCMs whose failure months are coded in fcm_network.mechanism.failures.FAILED
FAILED_IDS = {154: "2005-10", 226: "2011-10", 145: "2012-07", 170: "2007-08", 105: "2008-09"}
COUNTRIES = {
    "USA": "North America",
    "UK": "Europe",
    "Japan": "Asia-Pacific",
    "France": "Europe",
    "Germany": "Europe",
    "Canada": "North America",
}
START, END_BASE, END_EXT = "2002-01", "2025-10", "2026-09"


def _months(a, b):
    return pd.period_range(a, b, freq="M")


def macro(seed: int = 1, start: str = "1995-01", end: str = "2026-12") -> pd.DataFrame:
    """Monthly macro series; dVIX drives the FCM panel below."""
    rng = np.random.default_rng(seed)
    m = _months(start, end)
    T = len(m)
    stress = np.zeros(T)
    for a, b in (("2008-09", "2009-03"), ("2011-08", "2011-10"), ("2020-03", "2020-05")):
        stress[(m >= pd.Period(a)) & (m <= pd.Period(b))] = 1.0
    lv = np.empty(T)
    lv[0] = np.log(18)
    for t in range(1, T):
        lv[t] = 0.85 * lv[t - 1] + 0.15 * np.log(18) + 0.12 * rng.normal() + 0.3 * stress[t]
    vix = np.exp(lv)
    ovx = np.exp(np.log(30) + 0.6 * (lv - np.log(18)) + 0.15 * rng.normal(size=T))
    gvz = np.exp(np.log(18) + 0.5 * (lv - np.log(18)) + 0.15 * rng.normal(size=T))
    d = pd.DataFrame(
        {
            "Date": m.to_timestamp(),
            "FEDFUNDS": np.clip(2 + np.cumsum(rng.normal(0, 0.15, T)), 0.05, 6).round(2),
            "WPU01": (180 * np.exp(np.cumsum(rng.normal(0.002, 0.02, T)))).round(1),
            "VIX": vix.round(2),
            "OVX": np.where(m >= pd.Period("2007-05"), ovx.round(2), np.nan),
            "GVZ": np.where(m >= pd.Period("2008-06"), gvz.round(2), np.nan),
        }
    )
    return d


def _attributes(rng, n):
    bank = rng.random(n) < 0.45
    bd = np.where(bank, rng.random(n) < 0.8, rng.random(n) < 0.4)
    country = np.where(rng.random(n) < 0.7, "USA", rng.choice(list(COUNTRIES)[1:], n))
    dsro = rng.choice(["CME", "NFA", "CBOT", "NYME"], n, p=[0.6, 0.25, 0.1, 0.05])
    return bank, bd, country, dsro


def fcm_panel(macro_df: pd.DataFrame, seed: int = 2, n_firms: int = 170):
    """Firm-month rows of MainData (to END_EXT), the IDlookup sheet and the coded events."""
    rng = np.random.default_rng(seed)
    m = _months(START, END_EXT)
    T = len(m)
    mac = macro_df.set_index(pd.PeriodIndex(macro_df["Date"], freq="M"))
    dvix = np.log(mac["VIX"]).diff().reindex(m).fillna(0).to_numpy()
    ids = np.arange(101, 101 + n_firms)
    bank, bd, country, dsro = _attributes(rng, n_firms)
    # entry and exit (the industry shrinks); failed FCMs exit at their event month, Lehman is a bank
    entry = np.where(rng.random(n_firms) < 0.6, 0, rng.integers(0, T - 60, n_firms))
    exit_ = np.minimum(entry + rng.integers(60, 2 * T, n_firms), T)
    for fid, mo in FAILED_IDS.items():
        i = fid - 101
        entry[i], exit_[i] = 0, m.get_loc(pd.Period(mo)) - 1
        bank[i] = fid == 105
    size0 = rng.lognormal(19.0, 1.6, n_firms)
    # factors
    hedge = rng.normal(0, 0.02, T)
    f_bd, f_for, f_bank = rng.normal(0, 0.015, (3, T))
    beta = 0.5 + 0.5 * rng.random(n_firms)
    g = (
        beta[:, None] * (0.004 + 0.05 * dvix + rng.normal(0, 0.015, T))
        + (bank[:, None] * (0.35 * f_bank + 0.12 * dvix))
        + (~bank[:, None] * 0.6 * hedge)
        + bd[:, None] * 0.4 * f_bd
        + (country != "USA")[:, None] * 0.4 * f_for
        + (0.02 + 0.05 * rng.random(n_firms))[:, None] * rng.standard_t(5, (n_firms, T))
    )
    level = size0[:, None] * np.exp(np.cumsum(g, axis=1))
    s_ratio = np.where(rng.random(n_firms) < 0.4, 0.0, rng.uniform(0.02, 0.4, n_firms))
    sw_ratio = np.where(bank & (rng.random(n_firms) < 0.6), rng.uniform(0.05, 0.8, n_firms), 0.0)
    buffer = rng.uniform(0.02, 0.3, n_firms)
    tri = buffer * rng.uniform(0.1, 0.6, n_firms)
    forex = (~bank) & (rng.random(n_firms) < 0.05)

    # successions (ID changes, same firm) and mergers (absorbed by another FCM), recorded as events
    events = []
    succ = {}
    cand = [i for i in range(n_firms) if exit_[i] == T and entry[i] == 0 and ids[i] not in FAILED_IDS]
    for i in rng.choice(cand, 8, replace=False):
        succ[int(i)] = int(rng.integers(60, T - 60))
    rows = []
    no = 0
    for i in range(n_firms):
        for t in range(entry[i], exit_[i]):
            if rng.random() < 0.004:
                continue
            per = m[t]
            fid = int(ids[i])
            if i in succ and t >= succ[i]:
                fid = int(ids[i]) + 1000  # the same business reports under a new ID
            o = float(level[i, t])
            r = o
            e = r * buffer[i] * np.exp(rng.normal(0, 0.3))
            s = o * s_ratio[i]
            sw = o * sw_ratio[i] if per >= pd.Period("2013-01") else 0.0
            anc = 0.08 * o + 5e6
            ncr = 0.05 * o + 1e6
            no += 1
            rows.append(
                {
                    "Period": "data0",
                    "No": no,
                    "ID_For": float(fid),
                    " Merchant Name": f"PSEUDO FCM {fid}",
                    " Merchant Name.1": f"PSEUDO FCM {fid}",
                    "Identifer": float(fid),
                    "FCM BD": "FCM BD" if bd[i] else "FCM",
                    "DSRO": dsro[i],
                    "As of\nDate": per.to_timestamp(how="end").normalize(),
                    "Adjusted Net Capital": round(anc),
                    "Net Capital  Requirement": round(ncr),
                    "Risk Based Requirement Capital ": np.nan,
                    "Excess  Net Capital": round(anc - ncr),
                    "Customers' Assets in Seg": round(r + e),
                    "Customers' Seg Required 4d(a)(2)": round(r),
                    "Excess/Deficient Funds in Seg": round(e),
                    "Target Residual Interest in Seg": round(r * tri[i]) if per >= pd.Period("2014-01") else np.nan,
                    "Funds in Separate Section 30.7 Accounts": round(1.1 * s),
                    "Customer Amount Pt. 30 Required": round(s),
                    "Excess/Deficient Funds in Separate Section 30.7 Accounts": round(0.1 * s),
                    "Target Residual Interest in Section 30.7": round(0.05 * s) if per >= pd.Period("2014-01") else np.nan,
                    "Funds in Separate Cleared Swap Segregation": round(1.1 * sw),
                    "Customer Amount Cleared Swap Seg Required": round(sw),
                    "Excess/Deficient Funds in Cleared Swap Seg Accounts": round(0.1 * sw),
                    "Target Residual Interest in Cleared Swap Seg": round(0.05 * sw) if sw else 0,
                    "Total Amount of Retail Forex Obligation": round(0.02 * o) if forex[i] else 0,
                    "Year": per.year,
                    "Month": calendar.month_name[per.month],
                    "Month.1": calendar.month_name[per.month],
                    "RegAs": 1,
                    "DSRO1": 1,
                    "DSRO2": np.nan,
                    "Month Check": np.nan,
                    "Bank/Nonbank": "Bank" if bank[i] else "NonBank",
                    "Region": COUNTRIES[country[i]],
                    "Country": country[i],
                    "Unnamed: 36": np.nan,
                    "Unnamed: 37": np.nan,
                }
            )
    main = pd.DataFrame(rows, columns=MAIN_COLUMNS)

    # events: successions (documented renames), mergers into another FCM, exits
    for i, t0 in succ.items():
        events.append(
            {"kind": "succession", "src_id": int(ids[i]), "det_receiver": int(ids[i]) + 1000, "doc_receiver": int(ids[i]) + 1000,
             "month": str(m[t0].to_timestamp().date()), "code": "rename", "level": "A", "inter_group": False,
             "source_title": "pseudo record", "source_url": ""}
        )  # fmt: skip
    exits = [i for i in range(n_firms) if exit_[i] < T and i not in succ]
    for i in rng.choice(exits, min(30, len(exits)), replace=False):
        same = np.flatnonzero((bank == bank[i]) & (entry <= exit_[i]) & (exit_[i] < exit_))
        other = np.flatnonzero((bank != bank[i]) & (entry <= exit_[i]) & (exit_[i] < exit_))
        cross = not (rng.random() < 0.85 and len(same))
        pool = other if cross else same
        if not len(pool):
            continue
        rcv = int(ids[rng.choice(pool)])
        month = str(m[exit_[i]].to_timestamp().date()) if exit_[i] < T else ""
        title = "pseudo court record" if rng.random() < 0.2 else "pseudo release"
        if rng.random() < 0.4:  # a merger the panel's cleaning detects
            code = rng.choice(["transfer", "undocumented"], p=[0.8, 0.2])
            kind, det = "merger", rcv
        else:  # an exit the cleaning does not link to a receiver
            code = rng.choice(["transfer", "wind-down", "undocumented"], p=[0.5, 0.2, 0.3])
            kind, det = "exit", np.nan
        events.append(
            {"kind": kind, "src_id": int(ids[i]), "det_receiver": det, "doc_receiver": rcv if code == "transfer" else np.nan,
             "month": month, "code": code, "level": rng.choice(["A", "B"]), "inter_group": bool(cross and code == "transfer"),
             "source_title": title, "source_url": ""}
        )  # fmt: skip
    ev = pd.DataFrame(events)
    lookup = pd.DataFrame(
        {
            "First_time/Not…": "",
            "Name": [f"PSEUDO FCM {i}" for i in sorted(set(main["ID_For"].astype(int)))],
            "ID": sorted(set(main["ID_For"].astype(int))),
            "First month": "",
            "Unnamed: 4": np.nan,
            "Unnamed: 5": np.nan,
        }
    )
    gsib = pd.DataFrame({"ID_For": ids[bank], "gsib_parent": (rng.random(int(bank.sum())) < 0.5).astype(int), "ambiguous": 0})
    # an FCM that reports under a new ID after a succession keeps its parent
    succ_ids = gsib[gsib["ID_For"].isin([int(ids[i]) for i in succ])].assign(ID_For=lambda g: g["ID_For"] + 1000)
    gsib = pd.concat([gsib, succ_ids], ignore_index=True)
    return main, lookup, ev, gsib, dvix


def _daily(rng, start, end, level, vol, name, date_col="observation_date", freq="B"):
    d = pd.date_range(start, end, freq=freq)
    v = level * np.exp(np.cumsum(rng.normal(0, vol, len(d))))
    return pd.DataFrame({date_col: d.strftime("%Y-%m-%d"), name: v.round(4)})


def public_inputs(macro_df: pd.DataFrame, out: Path, seed: int = 3) -> None:
    rng = np.random.default_rng(seed)
    out.mkdir(parents=True, exist_ok=True)
    macro_df.assign(Date=macro_df["Date"].dt.strftime("%Y-%m-%d")).to_csv(out / "macro_monthly.csv", index=False)
    pd.DataFrame({"observation_date": macro_df["Date"].dt.strftime("%Y-%m-%d"), "VIXCLS": macro_df["VIX"]}).to_csv(
        out / "VIXCLS_monthly.csv", index=False
    )
    # 10-year yield: mean-reverting around 4% with daily changes of about 6 bp
    yd = pd.date_range("1995-01-02", "2026-12-04", freq="B")
    yv = np.empty(len(yd))
    yv[0] = 4.0
    for t in range(1, len(yd)):
        yv[t] = 4.0 + 0.998 * (yv[t - 1] - 4.0) + 0.06 * rng.normal()
    pd.DataFrame({"observation_date": yd.strftime("%Y-%m-%d"), "DGS10": yv.round(3)}).to_csv(out / "DGS10_daily.csv", index=False)
    _daily(rng, "1995-01-01", "2026-10-01", 100, 0.03, "IR14270", freq="MS").to_csv(out / "IR14270.csv", index=False)
    for sid in ("BOGZ1FL664090005Q", "BOGZ1FL664190005Q"):
        _daily(rng, "1995-01-01", "2026-04-01", 3e6, 0.03, sid, freq="QS").to_csv(out / f"{sid}.csv", index=False)
    for sid in ("DPSLCBW027SBOG", "CILDCBW027SBOG"):
        _daily(rng, "1995-01-04", "2026-11-25", 2000, 0.005, sid, date_col="Date", freq="W-WED").to_csv(out / f"{sid}.csv", index=False)
    cols = ["NASDAQCOM", "SP500", "DCPF3M", "DTB3", "NFCI", "NFCIRISK", "NFCICREDIT", "NFCILEVERAGE"]
    cols += ["TEDRATE", "BAA10Y", "DTWEXBGS", "DCOILWTICO"]
    d = pd.date_range("1995-01-02", "2026-12-04", freq="B")
    fr = pd.DataFrame({"Date": d.strftime("%Y-%m-%d")})
    for c in cols:
        fr[c] = (50 * np.exp(np.cumsum(rng.normal(0, 0.01, len(d))))).round(3)
    fr.to_csv(out / "fred_pnl_funding_daily.csv", index=False)
    # CFTC cleared margin (monthly, from 2013-12)
    mm = pd.date_range("2013-12-31", "2026-10-31", freq="ME")
    mac = macro_df.set_index(macro_df["Date"].dt.to_period("M"))["VIX"]
    v = np.log(mac.reindex(mm.to_period("M")).to_numpy())
    cf = 3e11 * np.exp(0.4 * (v - v.mean()) + np.cumsum(rng.normal(0.003, 0.02, len(mm))))
    top5 = np.clip(0.55 + 0.05 * (v - v.mean()) + rng.normal(0, 0.01, len(mm)), 0.3, 0.9)
    cm = pd.DataFrame(
        {
            "Business\nDate": mm,
            "Total": cf * 2.0, "Futures": cf * 1.4, "CDS": cf * 0.1, "IRS": cf * 0.5,
            "Customer\nFutures": cf, "House\nFutures": cf * 0.4, "Customer\nCDS": cf * 0.05, "House\nCDS": cf * 0.05,
            "Customer\nIRS": cf * 0.3, "House\nIRS": cf * 0.2, "Top5 %\nFutures": top5, "Top5 %\nSwaps": top5, "Top5 %\nTotal": top5,
        }
    )  # fmt: skip
    cm.to_excel(out / "cleared_margin.xlsx", index=False)
    pd.DataFrame({"Date": mm.to_period("M").to_timestamp().strftime("%Y-%m-%d"), "IM": cf.round(0)}).to_csv(
        out / "cleared_margin_customer_futures.csv", index=False
    )
    # CFTC weekly positions (from 2006-06)
    wk = pd.date_range("2006-06-13", "2026-12-01", freq="W-TUE")

    def positions(codes, cols):
        rows = []
        for c in codes:
            lvl = rng.lognormal(12, 1)
            path = lvl * np.exp(np.cumsum(rng.normal(0, 0.03, len(wk))))
            df = pd.DataFrame({"report_date_as_yyyy_mm_dd": wk.strftime("%Y-%m-%dT00:00:00.000"), "cftc_contract_market_code": c,
                               "market_and_exchange_names": f"PSEUDO MARKET {c}", "open_interest_all": (3 * path).round()})  # fmt: skip
            for col in cols:
                df[col] = (path * rng.uniform(0.2, 0.8) * np.exp(rng.normal(0, 0.05, len(wk)))).round()
            df["date"] = wk.strftime("%Y-%m-%d")
            rows.append(df)
        return pd.concat(rows, ignore_index=True)

    positions(["001602", "002602", "005602", "023651", "067651"], ["prod_merc_positions_long", "prod_merc_positions_short"]).to_csv(
        out / "disagg_commodities.csv", index=False
    )
    tcols = ["lev_money_positions_long", "lev_money_positions_short", "asset_mgr_positions_long", "asset_mgr_positions_short"]
    positions(["020601", "020604", "042601", "043602", "043607", "044601", "13874A"], tcols).to_csv(out / "tff_financial.csv", index=False)
    opt = []
    for kind in ("combined", "futonly"):
        p = positions(["020601", "042601", "043602", "044601", "13874A"], tcols).drop(columns="market_and_exchange_names")
        p["kind"] = kind
        opt.append(p)
    pd.concat(opt, ignore_index=True)[
        ["report_date_as_yyyy_mm_dd", "cftc_contract_market_code", "open_interest_all", *tcols, "kind", "date"]
    ].to_csv(out / "tff_options_futures.csv", index=False)
    # dealer capacity (appendix)
    dm = pd.date_range("2013-04-01", "2026-12-01", freq="MS")
    pd.DataFrame(
        {
            "Date": dm.strftime("%Y-%m-%d"),
            "pd_tsy_net": (2e5 * np.exp(np.cumsum(rng.normal(0, 0.05, len(dm))))).round(),
            "pd_tsy_repo_gross": (3e6 * np.exp(np.cumsum(rng.normal(0, 0.03, len(dm))))).round(),
            "sofr_minus_effr": np.where(dm >= "2018-04-01", rng.normal(0.02, 0.03, len(dm)).round(4), np.nan),
        }
    ).to_csv(out / "dealer_capacity_monthly.csv", index=False)


def write(out: str | Path, seed: int = 0) -> dict:
    """Write every pseudo input under ``out``; returns the paths."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    mac = macro(seed + 1)
    main, lookup, ev, gsib, _ = fcm_panel(mac, seed + 2)
    month = main["Month"].map(list(calendar.month_name).index)
    per = pd.PeriodIndex(pd.to_datetime(dict(year=main["Year"], month=month, day=1)), freq="M")
    base = main[per <= pd.Period(END_BASE)]
    paths = {"data": out / "FCM_pseudo.xlsx", "data_ext": out / "FCM_pseudo_ext.xlsx", "inputs": out / "inputs",
             "events": out / "transfer_events.csv", "gsib_map": out / "gsib_parent_map.csv"}  # fmt: skip
    for path, md in ((paths["data"], base), (paths["data_ext"], main)):
        with pd.ExcelWriter(path) as w:
            md.to_excel(w, sheet_name="MainData", index=False)
            lookup.to_excel(w, sheet_name="IDlookup", index=False)
    ev.to_csv(paths["events"], index=False)
    gsib.to_csv(paths["gsib_map"], index=False)
    public_inputs(mac, paths["inputs"], seed + 3)
    return paths

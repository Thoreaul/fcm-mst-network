"""Append CFTC "Financial Data for FCMs" monthly files to the workbook panel.

    python scripts/20_extend_panel.py --data "FCM workbook.xls" --new-dir "dir with the monthly .xlsx" \\
        --out extended_panel.xlsx

The output keeps the workbook's MainData columns (sheet MainData) and copies
the IDlookup sheet, so every stage script can read it in place of the
workbook. Matching rule (docs/plans/analysis_plan_replication.md): normalised name
of an FCM in a new file equals the normalised name of an FCM reporting in the
workbook's last month; matched FCMs keep their ID and their bank, region and
country labels; unmatched FCMs get new IDs and no labels. A matching report
with counts only is printed. The output contains FCM-level data and must not
be committed.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

VALUE_COLS = [
    "Adjusted Net Capital",
    "Net Capital  Requirement",
    "Excess  Net Capital",
    "Customers' Assets in Seg",
    "Customers' Seg Required 4d(a)(2)",
    "Excess/Deficient Funds in Seg",
    "Target Residual Interest in Seg",
    "Funds in Separate Section 30.7 Accounts",
    "Customer Amount Pt. 30 Required",
    "Excess/Deficient Funds in Separate Section 30.7 Accounts",
    "Target Residual Interest in Section 30.7",
    "Funds in Separate Cleared Swap Segregation",
    "Customer Amount Cleared Swap Seg Required",
    "Excess/Deficient Funds in Cleared Swap Seg Accounts",
    "Target Residual Interest in Cleared Swap Seg",
    "Total Amount of Retail Forex Obligation",
]
SUFFIXES = r"\b(LLC|L L C|INC|INCORPORATED|CORP|CORPORATION|LTD|LIMITED|LP|L P|CO|COMPANY)\b"
MONTHS = "January February March April May June July August September October November December".split()


def norm(name: str) -> str:
    s = re.sub(r"[^A-Z0-9 ]", " ", str(name).upper())
    s = re.sub(SUFFIXES, " ", s)
    return re.sub(r"\s+", " ", s).strip()


def read_new(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, header=None)
    rows = raw[pd.to_numeric(raw[0], errors="coerce").notna() & raw[1].notna()].copy()
    out = pd.DataFrame(
        {"name": rows[1].astype(str).str.strip(), "regas": rows[2].astype(str).str.strip(), "dsro": rows[3].astype(str).str.strip()}
    )
    out["date"] = pd.to_datetime(rows[4], errors="coerce")
    for k, c in enumerate(VALUE_COLS):
        out[c] = pd.to_numeric(rows[5 + k], errors="coerce")
    return out.dropna(subset=["date"])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--new-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    md = pd.read_excel(a.data, sheet_name="MainData")
    lookup = pd.read_excel(a.data, sheet_name="IDlookup")
    month_num = md["Month"].map(lambda m: MONTHS.index(m) + 1 if m in MONTHS else pd.to_numeric(m, errors="coerce"))
    ym = md["Year"] * 100 + month_num
    last = md[ym == ym.max()].drop_duplicates("ID_For")
    key = {norm(n): r for n, r in zip(last[" Merchant Name"], last.itertuples(index=False), strict=True)}
    next_id = int(md["ID_For"].max()) + 1
    new_ids: dict = {}
    rows = []
    stats = {"matched": set(), "unmatched": set()}
    labels = last.set_index("ID_For")[["Bank/Nonbank", "Region", "Country", "RegAs"]]
    for f in sorted(Path(a.new_dir).glob("*.xlsx")):
        for r in read_new(f).to_dict("records"):
            k = norm(r["name"])
            base = key.get(k)
            row = dict.fromkeys(md.columns)
            if base is None:
                stats["unmatched"].add(k)
                new_ids.setdefault(k, next_id + len(new_ids))
                row["ID_For"] = new_ids[k]
            else:
                stats["matched"].add(k)
                row["ID_For"] = base.ID_For
                row.update(labels.loc[base.ID_For].to_dict())
            d = r["date"]
            row.update(
                {
                    " Merchant Name": r["name"],
                    "FCM BD": r["regas"],
                    "DSRO": r["dsro"],
                    "As of\nDate": d,
                    "Year": d.year,
                    "Month": MONTHS[d.month - 1],
                }
            )
            row.update({c: r[c] for c in VALUE_COLS if c in row})
            rows.append(row)
    ext = pd.concat([md, pd.DataFrame(rows, columns=md.columns)], ignore_index=True)
    with pd.ExcelWriter(a.out) as w:
        ext.to_excel(w, sheet_name="MainData", index=False)
        lookup.to_excel(w, sheet_name="IDlookup", index=False)
    print(
        f"new rows {len(rows)}; FCM names matched to the workbook's last month: {len(stats['matched'])}; "
        f"unmatched (new IDs, no labels): {len(stats['unmatched'])}"
    )


if __name__ == "__main__":
    main()

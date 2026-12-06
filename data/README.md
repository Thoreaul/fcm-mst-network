# Data

The FCM workbook used in the study is **confidential and not part of this
repository**. Keep it outside the repository (or in `data/raw/`, which is
ignored by git) and pass its location at run time:

```bash
export FCM_DATA="/path/to/your/FCM workbook.xls"   # or --data
export FCM_VIX="/path/to/VIXCLS.csv"               # or --vix
fcm-network run --out results
```

`.gitignore` excludes `data/raw/`, `results/` and every spreadsheet, CSV,
pickle and archive file, so neither the data nor derived tables (which contain
FCM-level shares) can be committed by accident. Check with `git status` before
each commit.

## Expected layout of the FCM workbook

Built from the CFTC's monthly *Financial Data for FCMs* reports
(<https://www.cftc.gov/MarketReports/financialfcmdata/index.htm>).

| sheet | columns used |
|---|---|
| `MainData` | `ID_For`, `Year`, `Month` (1–12 or an English month name), `Customers' Seg Required 4d(a)(2)` (O), `Customer Amount Pt. 30 Required` (S) |
| `IDlookup` | `ID`, `Name`, optionally `First month` |

`.xls`, `.xlsx` and `.csv` (MainData only) are accepted.

## VIX

`VIXCLS` from FRED (<https://fred.stlouisfed.org/series/VIXCLS>), daily or
monthly CSV with columns `observation_date` (or `DATE`) and `VIXCLS`. Daily
values are averaged within each month.

## Synthetic data

`fcm-network synthetic --out data/synthetic` writes a workbook with the same
layout for testing. It is generated from a factor model and contains no real
data.

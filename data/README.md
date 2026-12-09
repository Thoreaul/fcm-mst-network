# Data

No data are distributed with this repository. The FCM workbook is used under a condition
set by the project's advisor, Prof. Han Ma (School of Finance, Shanghai University of
Finance and Economics), that it not be redistributed; see "Data availability and
provenance" in the [README](../README.md). Keep it outside the repository (or in
`data/raw/`, which git ignores) and pass its path at run time with `--data`.

`.gitignore` excludes `data/raw/`, `results/`, `inputs/`, `pseudo/`, `.cache/` and every
spreadsheet, CSV, pickle and archive file, so neither the data nor derived FCM-level tables
can be committed by accident. Check `git status` before each commit.

## The FCM workbook

Built from the CFTC's monthly *Financial Data for FCMs* reports
(<https://www.cftc.gov/MarketReports/financialfcmdata/index.htm>), one row per FCM and
month. `.xls`, `.xlsx` and `.csv` (MainData only) are read.

**Sheet `MainData`**, 38 columns. Columns read by the code:

| column | content | source |
|---|---|---|
| `ID_For` | FCM identifier, constant across name changes | workbook |
| `Year`, `Month` | report month (`Month`: 1-12 or an English month name) | CFTC report |
| ` Merchant Name` | FCM name | CFTC report |
| `FCM BD` | `FCM` or `FCM BD` (also registered as a broker-dealer) | CFTC report |
| `DSRO` | designated self-regulatory organisation | CFTC report |
| `Adjusted Net Capital`, `Net Capital  Requirement`, `Excess  Net Capital` | capital | CFTC report |
| `Customers' Assets in Seg`, `Customers' Seg Required 4d(a)(2)`, `Excess/Deficient Funds in Seg`, `Target Residual Interest in Seg` | domestic futures customer funds (the main series is `Customers' Seg Required 4d(a)(2)`) | CFTC report |
| `Funds in Separate Section 30.7 Accounts`, `Customer Amount Pt. 30 Required`, `Excess/Deficient ...`, `Target Residual Interest in Section 30.7` | foreign futures customer funds (second layer) | CFTC report |
| `Funds in Separate Cleared Swap Segregation`, `Customer Amount Cleared Swap Seg Required`, `Excess/Deficient ...`, `Target Residual Interest in Cleared Swap Seg` | cleared swaps customer funds | CFTC report |
| `Total Amount of Retail Forex Obligation` | retail forex | CFTC report |
| `Bank/Nonbank` | `Bank` or `NonBank` (`Nonbank` also read) | coded in the workbook |
| `Region`, `Country` | parent's region and country (`foreign` = `Country` other than `USA`) | coded in the workbook |

The remaining columns (`Period`, `No`, ` Merchant Name.1`, `Identifer`, `As of\nDate`,
`Risk Based Requirement Capital `, `Month.1`, `RegAs`, `DSRO1`, `DSRO2`, `Month Check`,
`Unnamed: 36`, `Unnamed: 37`) are carried but not used. The exact list is
`MAIN_COLUMNS` in [`src/fcm_network/data/pseudo.py`](../src/fcm_network/data/pseudo.py).

**Sheet `IDlookup`**: `First_time/Not…`, `Name`, `ID`, `First month`, two empty columns.

**Extended workbook.** `scripts/20_extend_panel.py` appends CFTC monthly report files
published after the workbook ends, in the same layout (rule:
[`docs/plans/analysis_plan_replication.md`](../docs/plans/analysis_plan_replication.md)).

## Other files that are not distributed

| file | columns | used by |
|---|---|---|
| transfer events (`--events`) | `kind` (succession, merger, exit), `src_id`, `det_receiver`, `doc_receiver`, `month`, `code` (transfer, rename, wind-down, undocumented), `level`, `inter_group`, `source_title`, `source_url` | `scripts/22_documented_transfers.py` |
| G-SIB parent map (`--gsib-map`) | `ID_For`, `gsib_parent` (0/1), `ambiguous` (0/1) | `scripts/appendix/bank_label.py` |

Both are keyed to the workbook's `ID_For`, so they are not distributed either.

## Pseudo data

```bash
python scripts/make_pseudo_data.py --out pseudo
```

writes every file above, and every public input, in its exact layout: `FCM_pseudo.xlsx`
(2002-01 to 2025-10), `FCM_pseudo_ext.xlsx` (to 2026-09), `transfer_events.csv`,
`gsib_parent_map.csv` and `inputs/`. Values are drawn from the factor model described in
[`src/fcm_network/data/pseudo.py`](../src/fcm_network/data/pseudo.py); they contain no
real observation and results computed on them mean nothing. The README gives the command
that runs the whole pipeline on them.

The older `fcm-network synthetic` command writes a smaller workbook (only the columns the
section-1 network pipeline reads) for the CLI and the tests.

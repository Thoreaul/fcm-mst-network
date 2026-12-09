# Data report: broker-dealer FCMs' audited statements (SEC Form X-17A-5)

Descriptive only. No test was pre-specified, because the coverage below is
too thin on the non-bank side for one. Code: `scripts/appendix/collect_x17a5.py`
(EDGAR collection), `src/fcm_network/appendix/x17a5.py` (reading the statement of
financial condition), `scripts/appendix/summarize_x17a5.py` (this summary). The
FCM-level files stay in the git-ignored `.cache/x17a5`.

## What was collected

* 88 FCMs were also registered broker-dealers at some time since 2012
  (41 bank, 47 non-bank by modal label). 77 of them were matched to an
  EDGAR registrant: by exact name, by a unique EDGAR hit on a former name
  (renamed firms), or by a name that is identical once punctuation and
  legal-form words are removed. The rule used for each is recorded.
* For each matched registrant, the last original X-17A-5 filed in each
  year from 2012, restricted to the years the FCM appears in the CFTC
  reports: 500 FCM-years.
* 245 of the 500 are paper filings scanned as a one-page cover sheet
  (mostly before 2015) and carry no statement. Of the 255 with text, the
  three statement lines (total assets, liabilities subordinated to claims of
  general creditors, total equity) were read in 132; the rest are scanned
  images, PDFs whose fonts do not decode, or tables whose columns come out
  of the PDF as separate blocks of labels and numbers.

## Coverage

FCMs with a readable statement, by report year:

| year | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| bank | 6 | 8 | 4 | 8 | 10 | 10 | 8 | 6 | 10 | 6 | 9 |
| non-bank | 4 | 2 | 2 | 3 | 6 | 3 | 6 | 4 | 3 | 7 | 6 |

## Description (no claim)

| | FCM-years | FCMs | share reporting subordinated liabilities | median subordinated / total assets | mean | median equity / total assets |
|---|---|---|---|---|---|---|
| bank | 86 | 19 | 0.98 | 0.021 | 0.034 | 0.057 |
| non-bank | 46 | 13 | 0.54 | 0.000 | 0.041 | 0.043 |

Almost every bank broker-dealer FCM carries subordinated borrowings,
against about half of the non-bank ones (who the lender is was not read); among non-banks that have them, the amounts can be large,
so the means are similar. With 13 non-bank FCMs, most observed for only a
few years, this is a description of the sample, not evidence for or
against a capacity channel.

## What would make a test possible

Reading the remaining text reports needs a layout-aware table parser, and
the scanned ones need OCR; even then, the paper filings before 2015 and the
non-bank FCMs that are not broker-dealers (and so file only with the CFTC
and NFA) are out of reach. The FCMs' own monthly capital filings to the
CFTC are not public beyond the aggregates already used in this study.

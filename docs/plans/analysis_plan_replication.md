# Analysis plan: out-of-sample replication with the 2025-11 to 2026-09 CFTC data

Written after the 11 new monthly CFTC files (Financial Data for FCMs,
November 2025 to September 2026) were downloaded and their column layout was
checked, and before any growth rate, correlation or test was computed from
them. The plan's SHA-256 hash is sent to the person in the chat before the run,
so its time is recorded by a third party (the chat service), and it is
committed to the repository.

## Data

- The 11 new months are appended to the workbook panel (which ends 2025-10).
  Columns used: FCM name, registration (FCM / FCM BD), DSRO, customers'
  segregation requirement 4d(a)(2) (segment O) and Part 30.7 requirement
  (segment S), the same fields as in the workbook.
- Matching: an FCM in a new file is linked to a workbook ID_For when its
  normalised name (upper case, punctuation and the suffixes LLC, INC, CORP,
  CORPORATION, LTD, LP, L.P., CO removed, spaces collapsed) equals the
  normalised name of an FCM reporting in 2025-10. Unmatched FCMs (new
  entrants) get new IDs and no bank / foreign labels; they enter the
  market-mode removal and the structural null but not the labelled
  statistics. Bank, broker-dealer and foreign labels of matched FCMs are those
  of 2025-10; broker-dealer status in the new months is taken from the
  registration field.
- Growth rates, shares and filters exactly as in B1 (normal scores, at least
  24 growth months in the window, alive at the window end).
- Factors: dIM5 from the Cleared Margin Report (to 2026-10), dHedge from the
  CFTC Disaggregated reports (to 2026-12), VIX from FRED (refreshed to cover
  2026-09).

## Replication window

R = 2023-10 .. 2026-09 (36 months). Its last 11 months are new. Its first
25 months were used before only in the descriptive rolling-window
sensitivity analysis and in full-sample time-series regressions, never in a
confirmatory network test. This is a replication on a held-out window, with
11 truly new months, not a fully fresh sample.

## Tests (family R, Holm-adjusted within the family; one-sided, direction of the original result)

- **R1 (B1)**: bank excess co-movement against the B1 structural null, 999
  surrogates. Prediction: positive. Expected power is low (single-window
  power 5 to 15% for bank factors of 0.25 to 0.35 in the B-1 calibration).
- **R2 (E3)**: leave-one-out AUC of the bank label from residual
  correlations against the structural null, 999 surrogates. Prediction:
  above the null. Expected single-window power 55 to 83%.
- **R3 (S1)**: change in bank excess co-movement after purging each FCM's
  growth of dIM5 and dHedge (lags 0 and 1), against the circular shift of
  both factors over their common span (minimum shift 12). Prediction:
  negative.
- **R4 (margin and the gap, out of sample)**: regression of the gap (bank
  minus non-bank growth of segment O) on dIM5 at lags 0 and 1 and dVIX,
  estimated on 2014-02 .. 2025-10; its predictions for 2025-11 .. 2026-09
  are compared with the realised gap by the Spearman correlation; null: 9,999
  permutations of the realised gap over the 11 months. Prediction: positive.
  With 11 months its power is low.

Reported without a p-value: R1 with the MRQAP + loading test; the bank,
broker-dealer, size and foreign partition gains (E1) in window R; the sign
of the S-layer bank excess in window R.

Reading rule: a replication succeeds for a test if its Holm-adjusted p is
below 0.05. A failure of a low-power test (R1, R4) is reported as "not
replicated, low power", not as a contradiction. These tests are not added to
the global correction; they form their own family because they re-test
claims already counted there.

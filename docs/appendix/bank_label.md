# Results: what the bank label stands for

Plan: [`analysis_plan_bank_label.md`](../plans/analysis_plan_bank_label.md) (SHA-256
`4419f8b4...f8ca0`, recorded at 2026-12-08 21:57 UTC, before
the run). Code: `scripts/appendix/bank_label.py`, `src/fcm_network/appendix/bank_label.py`.
G-SIB parent: the parent group was on the FSB list in any year 2011-2025
(FCM-level assignment not distributed). Per window: 18 to 23 G-SIB-parent
and 4 to 7 other bank FCMs; 7 to 12 non-bank broker-dealers.

## Calibration (before the tests)

| test | false-positive rate at 0.05 | power, loading 0.25 | power, loading 0.35 | valid |
|---|---|---|---|---|
| G1 G-SIB block within banks | 0.01 | 0.31 | 0.78 | yes |
| G2 other banks are bank-like | 0.38 | 1.00 | 1.00 | no |
| G3 bank effect among broker-dealers | 0.12 | 0.97 | 1.00 | no |
| G4 G-SIB volatility response within banks | 0.05 | | | yes |
| G5 other banks' volatility response | 0.05 | | | yes |

G2 and G3 reject a true null too often (the structural surrogates without a
bank factor do not reproduce the correlation of the bank FCMs that the tests
compare), so by the plan's rule they are not read.

## Tests

| test | statistic | null mean | p | Holm |
|---|---|---|---|---|
| G1 (two-sided) | 0.012 | 0.005 | 0.47 | 0.94 |
| G2 (invalid) | 0.050 | 0.027 | (0.012) | (0.06) |
| G3 (invalid) | 0.034 | 0.013 | (0.018) | (0.07) |
| G4 (two-sided), 39 bank FCMs, 28 G-SIB | coef 0.026, t 0.83 | | 0.68 | 0.94 |
| G5 (upper), 99 FCMs, 11 other banks | coef 0.081, t 2.33 | | 0.25 | 0.74 |

## Reading

Within bank FCMs, those with a G-SIB parent neither co-move more with each
other than with the other bank FCMs (G1, a test with 78% power for a
G-SIB-specific factor of loading 0.35) nor respond more to volatility (G4).
There is no evidence that the bank effect is a G-SIB effect; the label
behaves as one group. Whether the smaller banks share the bank co-movement
(G2) and whether the effect holds among broker-dealers alone (G3) cannot be
read: both point that way nominally, but their nulls are miscalibrated.
G5's positive coefficient for the 11 non-G-SIB banks is not significant
under the permutation null.

## Exploratory (no claim)

* Without the 7 FCMs whose parent is ambiguous: G1 p = 0.98; G2 and G3
  nominal p = 0.010 and 0.005 (same calibration problem).
* G1 in the four windows after 2011, when the list existed: p = 0.90.
* Swap-dealer registration in place of G-SIB parent: co-movement p = 0.24
  (windows from 2014), volatility response p = 0.89 (from 2013).

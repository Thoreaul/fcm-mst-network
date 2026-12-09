# Results: how many labels make the bank block detectable

Plan: [`analysis_plan_semisup.md`](../plans/analysis_plan_semisup.md) (SHA-256
`07ebb4aa...d3ef`, recorded at 2026-12-08 23:45 UTC, before
the run). Code: `scripts/12_labels_needed.py`, `src/fcm_network/groups/semisup.py`.
Eight non-overlapping 36-month windows, 2002-04 .. 2026-03 (19 to 29 bank
FCMs per window).

## Calibration (computed before the tests)

100 null windows simulated from the 2011-04 .. 2014-03 window (broker-dealer
and foreign blocks, no bank factor), each tested at r = 0.25 with 99
surrogates: false-positive rate **0.09**, above the plan's limit of 0.08.
By the plan's rule SS1 and SS2 are **invalid and not read**. (With 100 draws
the rate's standard error is about 0.03, so 0.09 is not clearly above 0.05,
but the rule was fixed in advance and is applied as written.)

## Tests (not read)

| test | revealed fraction | mean held-out AUC | surrogate mean | p | Holm |
|---|---|---|---|---|---|
| SS1 | 0.25 | 0.74 | 0.63 | 0.005 | 0.01 |
| SS2 | 0.10 | 0.67 | 0.59 | 0.005 | 0.01 |

The surrogate means are well above one half because the surrogates keep the
broker-dealer, foreign-parent and size structure, which is correlated with
the bank label. In every window the observed AUC is above the surrogate
mean.

## Check of the prediction (pre-specified)

The closed-form prediction (see the plan) was compared with simulated
windows built from the 2005-04, 2011-04 and 2017-04 windows, with a bank
factor at 0.25, 0.5 and 1.0 times the BBP threshold, 50 draws each.

| bank-factor strength / threshold | AUC at r = 0.25, simulated | predicted | leave-one-out AUC, simulated | unlabelled spectral split, ARI |
|---|---|---|---|---|
| 0.25 | 0.539 | 0.538 | 0.566 | 0.002 |
| 0.5 | 0.571 | 0.572 | 0.620 | 0.003 |
| 1.0 | 0.623 | 0.632 | 0.694 | 0.007 |

The largest absolute difference between simulated and predicted mean AUC
over the grid (3 windows, 3 strengths, r = 0.1, 0.25, 0.5 and leave-one-out)
is 0.031, within the plan's 0.05: the prediction is **adequate**. Below the
threshold, an unlabelled spectral split recovers nothing (ARI below 0.01)
while the labelled score is above one half at every revealed fraction.

## Exploratory (no claim)

Observed mean AUC by revealed fraction, and the prediction from each
window's estimated excess correlation a2 (within-bank minus across mean of
the residual correlations; overlap 36 months in every window):

| window | banks | a2 | 0.05 | 0.10 | 0.25 | 0.50 | leave-one-out | banks needed for predicted AUC 0.75 |
|---|---|---|---|---|---|---|---|---|
| 2002-04 | 28 | 0.022 | 0.56 (0.53) | 0.59 (0.55) | 0.64 (0.58) | 0.67 (0.60) | 0.70 (0.63) | not reached |
| 2005-04 | 26 | 0.073 | 0.62 (0.60) | 0.71 (0.66) | 0.76 (0.71) | 0.81 (0.76) | 0.86 (0.80) | 11 |
| 2008-04 | 24 | 0.060 | 0.65 (0.58) | 0.72 (0.61) | 0.78 (0.67) | 0.82 (0.72) | 0.81 (0.76) | 20 |
| 2011-04 | 29 | 0.066 | 0.60 (0.59) | 0.66 (0.63) | 0.75 (0.69) | 0.80 (0.74) | 0.83 (0.78) | 18 |
| 2014-04 | 25 | 0.041 | 0.58 (0.55) | 0.66 (0.58) | 0.72 (0.61) | 0.76 (0.65) | 0.80 (0.69) | not reached |
| 2017-04 | 25 | 0.092 | 0.63 (0.61) | 0.69 (0.66) | 0.77 (0.73) | 0.84 (0.79) | 0.87 (0.83) | 8 |
| 2020-04 | 22 | 0.044 | 0.59 (0.55) | 0.63 (0.57) | 0.70 (0.62) | 0.74 (0.66) | 0.78 (0.70) | not reached |
| 2023-04 | 19 | 0.155 | 0.69 (0.68) | 0.75 (0.76) | 0.82 (0.83) | 0.86 (0.88) | 0.87 (0.91) | 2 |

Predicted values in brackets. In seven of eight windows the observed AUC is
above the prediction from the bank block alone at every fraction, by 0.01 to 0.11: real
windows carry other structure correlated with the bank label
(broker-dealer, foreign parent, size), which the block model leaves out and
which also lifts the surrogate means.

## Reading

The formal tests are not read, because the calibration's false-positive
rate (0.09) exceeds the limit fixed in the plan. The methodological part
holds: a simple closed form predicts, within 0.03 of AUC, how well a
labelled score separates a block that is below the BBP threshold, where
unlabelled methods find nothing. The detectability threshold is a property
of unlabelled methods only; with labels, accuracy rises smoothly with the
number of known bank FCMs and saturates at a level set by the block's
strength and the window length. In the data, the stronger windows (2005,
2017, 2023) would need between 2 and 11 known bank FCMs for an AUC of 0.75
from the bank block alone.

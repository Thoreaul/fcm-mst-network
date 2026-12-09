# Results: detectability, directed and partial-correlation trees, layers and new factors

Plan: [`analysis_plan_network_extensions.md`](../plans/analysis_plan_network_extensions.md)
(hashed before the run; amendment X-1 changed the directed statistic after a
unit test on simulated data, before any real-data run). Code:
`scripts/10_detectability_and_layers.py`, `src/fcm_network/groups/extensions.py`; pipeline
stage `network_extensions`. Only aggregate statistics are reported.

## Summary

- **The bank community is real but weak: below the threshold at which any
  unlabelled method can find it.** In all 7 windows the bank block's strength
  is 0.19 to 0.80 of the BBP detectability threshold. In simulation, a
  label-based statistic detects such a block in 16 to 36% of single windows
  (48% at the threshold, 83% at three times it), while unlabelled splits of
  the spectrum or of the MST recover essentially nothing (ARI at most 0.01 up
  to twice the threshold). This explains why S3u and S4 (and X2 below) fail
  while B1 and S1 succeed.
- **The bank / non-bank divide is also present in the second market layer**
  (foreign-futures customer funds): calibrated pooled p = 0.0003, robust to the
  global correction and even to Holm across all 46 tests.
- **No directional structure**: neither the directed MST nor group-level VARs
  show banks leading non-banks or the five largest bank FCMs leading other
  banks (X5a p = 0.057, not significant after correction).
- **Shared DSRO (proxy for a common clearing relationship)** adds a small
  amount of co-movement (calibrated p = 0.036; q = 0.10, not robust); the
  bank effect is unchanged when it is controlled for.
- **Invalid by the plan's own rule** (single-window false-positive rate above
  7.5% in calibration): X2 (10%), X3 (12 to 16%), X6 (10.5%). They are listed
  and not counted.

## X1. Detectability

| window | n | banks k | gamma = n/T | excess correlation a^2 | strength / threshold | eigenvalues above the MP edge | best abs. correlation of such an eigenvector with the bank label |
|---|---|---|---|---|---|---|---|
| 2002-05 | 88 | 28 | 2.44 | 0.011 | 0.19 | 2 | 0.28 |
| 2005-08 | 75 | 26 | 2.08 | 0.037 | 0.70 | 2 | 0.28 |
| 2008-11 | 61 | 24 | 1.69 | 0.041 | 0.80 | 2 | 0.49 |
| 2011-14 | 62 | 29 | 1.72 | 0.029 | 0.65 | 2 | 0.26 |
| 2014-17 | 51 | 25 | 1.42 | 0.020 | 0.42 | 2 | 0.40 |
| 2017-20 | 51 | 25 | 1.42 | 0.031 | 0.67 | 2 | 0.36 |
| 2020-23 | 46 | 22 | 1.28 | 0.026 | 0.53 | 1 | 0.43 |

Simulation (3 windows' masks and labels, 40 simulations per point):

| strength / threshold | 0 | 0.25 | 0.5 | 0.75 | 1 | 1.25 | 1.5 | 2 | 3 |
|---|---|---|---|---|---|---|---|---|---|
| label-based S3 above its null 95% quantile | 5% | 16% | 25% | 36% | 48% | 53% | 66% | 73% | 83% |
| unlabelled spectral split, ARI | 0.00 | 0.00 | 0.00 | 0.01 | 0.01 | 0.01 | 0.01 | 0.02 | 0.09 |
| unlabelled MST split, ARI | 0.00 | 0.00 | 0.00 | 0.00 | 0.01 | 0.00 | 0.01 | 0.01 | 0.02 |

Against the plan's predictions: the observed strength is below the threshold
in 7 of 7 windows (predicted at least 5); the label-based statistic detects
blocks below the threshold (as predicted); the unlabelled splits stay near
zero below the threshold (as predicted) but, contrary to the prediction, do
not rise above it until about three times the threshold. The asymptotic BBP
threshold is therefore necessary but far from sufficient at n of about 50,
T = 36 with missing months and heterogeneous market loadings: the top
eigen-directions above the edge are taken by other structure, and the bank
direction is only partly aligned with them (correlations 0.26 to 0.49 in the
data).

## X2-X4. Spectral split, partial-correlation MST, directed MST

| test | statistic | p | calibration: false-positive rate at 0.4 | status |
|---|---|---|---|---|
| X2 spectral two-block split (ARI with the bank label) | median 0.05 | 0.75 (calibrated pool) | 10% | invalid, not counted |
| X3 bank assortativity of the partial-correlation MST | median 0.32 | 0.002 (calibrated pool) | 12% (16% at 0.25); calibrated 7-window power at bank factor 0.25 / 0.35: 7% / 8% | invalid, not counted |
| X4 directed MST, weighted net bank lead (sum of 7 windows) | -0.019 (null mean 0.003, s.d. 0.080) | 0.77 | 2%; power with a planted lead of 0.3: 3% | valid, not significant |

X3's real-data rejection should not be read as conditional bank linkage: the
calibration shows it rejects as often without a bank effect as with one, so it
responds to something other than a bank block. Directed MST, exploratory: the
root is never one of the five largest bank FCMs; their mean out-degree (1.0)
equals that of other FCMs (0.99); bank-to-bank edges are 7 to 38% of edges.

## X5. Group-level lead-lag (2002-05 to 2025-10, VAR(1) by AIC, dVIX exogenous)

| test | F | p (shift null, 260 shifts) | calibration false-positive rate |
|---|---|---|---|
| X5a five largest bank FCMs -> other bank FCMs | 3.37 | 0.057 | 5% |
| X5b bank FCMs -> non-bank FCMs | 0.39 | 0.72 | 7% |
| exploratory: non-bank -> bank FCMs | 1.54 | 0.24 | |

Diebold-Yilmaz (generalized FEVD, horizon 10), full sample: total
connectedness 28.6%; net (transmitted minus received) -0.6 for the five
largest bank FCMs, +2.8 for other bank FCMs, -2.2 for non-bank FCMs. In
rolling 60-month windows the signs change over time (README Figure 4b); the
largest swing is non-banks' net receiving around 2020.

## X6. Quarter end

Coefficient on the quarter-end month 0.0014 (HAC t 0.18; placebo p 0.80);
calibration false-positive rate 10.5%, so the test is invalid by the plan's
rule and not counted. No sign of a quarter-end effect in any variant
(year-end 0.0009; from 2016 0.011).

## X7. Shared DSRO group (clearing proxy)

Median DSP-QAP coefficient 0.006; calibrated pooled p = 0.036 (nominal
0.11; single-window false-positive rate 3%). After the global correction
q = 0.10, not robust. With this control the both-bank coefficient has median
0.036 and pooled p 1e-5.

## X8. Foreign-futures layer (Part 30.7 secured amounts)

| window | banks / non-banks | excess bank co-movement beyond the structural null |
|---|---|---|
| 2002-05 | 22 / 27 | 0.023 |
| 2005-08 | 24 / 30 | -0.002 |
| 2008-11 | 22 / 27 | -0.005 |
| 2011-14 | 24 / 24 | 0.011 |
| 2014-17 | 21 / 23 | 0.048 |
| 2017-20 | 19 / 19 | 0.015 |
| 2020-23 | 19 / 17 | 0.095 |

Pooled p 0.004 nominal, 0.0003 calibrated (single-window false-positive rate
1%). The divide is strongest in the last two windows. The MSTs of the two
layers share no more edges than chance (Jaccard 0.00 to 0.05 against a null
mean of about 0.02): the group structure carries over across markets, the
specific links do not.

## Global correction (amendment G-2)

Tier 2 now has 29 counted tests (X2, X3 and X6 are listed but not counted).
Robust after BH with both p-value types: the seven earlier ones (C1a, P1,
R1a, R3, L2, H1, S1) plus X8.
X8 also holds under Holm across all 46 counted tests, together with H1, B1,
M3a and Q3b.

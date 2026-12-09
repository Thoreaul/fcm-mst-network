# Results: does the mechanism organise the network?

Plan: [`analysis_plan_mst_mechanism.md`](../plans/analysis_plan_mst_mechanism.md)
(hashed before the run; amendment S-1 changed the edge weight of the
unsupervised split after a unit test on simulated data, before any real-data
run). Code: `scripts/09_mechanism_and_network.py`, `src/fcm_network/mechanism/purging.py`;
pipeline stage `mst_mechanism`. Only aggregate statistics are reported.

## Calibration (simulated panels with the real windows' sizes and missing months)

| test | false-positive rate at 5% | power, loading 0.25 | power, loading 0.4 |
|---|---|---|---|
| S1 residual clustering, full matrix | 4% | 96% | 100% |
| S2 residual clustering, MST | 6% | 100% | 100% |
| S4 MST closeness vs margin exposure | 4% | 7% | 7% |

S1, S2, S4: 200 null simulations (a bank factor unrelated to the mechanism
factors), 100 per loading under the alternative (banks load on the top-five
margin factor, non-banks on the hedging factor).

| test | single-window false-positive rate (confounding 0.25 / 0.4) | power, bank factor 0.15 / 0.25 / 0.35 (calibrated 7-window pool) |
|---|---|---|
| S3u unsupervised MST split | 3% / 5% | 3% / 8% / 7% |

All four tests are valid (none over-rejects). S3u and S4 have essentially no
power at effect sizes like those in the data: an unsupervised split of the
tree and node closeness are dominated by other structure (market loadings and
size), so their results below are uninformative, not evidence against the
mechanism.

## Confirmatory results

Factor windows: 2014-04..2017-03, 2017-04..2020-03, 2020-04..2023-03 (51, 51
and 46 FCMs). The factors' common span is 2014-01 to 2026-10, longer than the
2014-02 to 2025-10 written in the plan (the plan's rule is "their common
span"; the data simply run longer), so the shift null has 131 shifts and a
smallest attainable p of 0.0076.

| test | statistic | shift-null mean (s.d.) | p | after global correction (BH, tier 2) |
|---|---|---|---|---|
| S1 change in bank excess co-movement, full matrix (sum over 3 windows) | -0.080 | 0.005 (0.019) | 0.0076 | q = 0.031, robust |
| S2 change in MST bank assortativity (sum) | -0.34 | -0.11 (0.17) | 0.098 | not significant |
| S3u ARI of the unsupervised MST split with the bank label (calibrated pool of 7 windows) | median 0.008 | | 0.69 | not significant (no power) |
| S4 partial correlation of MST closeness with margin exposure (mean of 3 windows) | -0.065 | -0.002 (0.11) | 0.73 | not significant (no power) |

Per window (S1): the bank excess co-movement S3 falls from 0.029 to 0.015
(2014-17), from 0.122 to 0.056 (2017-20) and from 0.049 to 0.049 (2020-23)
when each FCM's growth is purged of the top-five margin and commodity-hedging
factors (lags 0 and 1).

## Not in the plan (added after seeing S1, labelled as such)

| variant | S1 | p | S2 | p |
|---|---|---|---|---|
| as planned | -0.080 | 0.008 | -0.34 | 0.098 |
| March and April 2020 removed | -0.059 | 0.008 | -0.04 | 0.42 |
| without 2014-17 | -0.066 | 0.008 | -0.42 | 0.015 |
| without 2017-20 | -0.014 | 0.20 | -0.23 | 0.25 |
| without 2020-23 | -0.080 | 0.008 | -0.04 | 0.51 |

S1 does not hinge on the COVID months, but it does rest mainly on the
2017-2020 window: in 2014-2017 the factors remove about half of a small
excess, and in 2020-2023 nothing. The MST version (S2) moves in the same
direction but is within the null's range, and depends on March-April 2020.

## Sensitivity (in the plan, not in the correction)

| analysis | windows | excess positive | pooled p (nominal / calibrated) | single-window false-positive rate of the structural null |
|---|---|---|---|---|
| 36 months, rolling, 1-month step | 248 | 248 (100%) | not pooled (overlapping) | |
| 24 months, non-overlapping | 11 | 11 (100%) | 0.0014 / 0.0003 | 2% |
| 48 months, non-overlapping | 5 | 5 (100%) | 0.0010 / < 1e-5 | 0% |

In the rolling windows, 29% are significant on their own, as expected from the
low single-window power of the structural null.

Exploratory (no p-value claimed): the ARI of the unsupervised split with
broker-dealer status and with foreign parent is also near zero (medians
-0.005 and -0.006); S4 with the hedging exposure in place of the margin
exposure: -0.19 (shift-null mean 0.00, s.d. 0.11).

## Reading

By the plan's rules: the mechanism factors account for part of the bank /
non-bank organisation of the full correlation network (S1), concentrated in
2017-2020. On the MST the reduction is in the same direction but not
significant (S2); the MST keeps one edge per FCM, so it discards most of the
pairwise information that S1 uses. The unsupervised MST split and the
centrality test have no power at these sample sizes and say nothing either
way. The clustering itself is robust to the window length and to the choice
of windows.

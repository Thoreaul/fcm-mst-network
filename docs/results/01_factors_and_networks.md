# Study results: factor structure, bank clustering, breaks and crises

Plan: [`analysis_plan.md`](../plans/analysis_plan.md) (three amendments, all recorded
before the real-data tests were run; their SHA-256 hashes and times are in
`results/study/plan_sha256.txt`). Code: `src/fcm_network/networks/factors.py`,
`study.py`, `power.py`, `scripts/01_factors_and_networks.py`. Only aggregate statistics are
reported; FCM-level data stay outside the repository.

Data: CFTC FCM panel 2002-03 to 2025-10, segment O (domestic customer funds),
179 FCMs after linking 23 one-to-one business transfers; the growth of the
receiving FCM is masked in the month of 7 detected mergers into existing FCMs.
Labels: MainData's `Bank/Nonbank` column (all FCMs in every window labelled;
bank share 33-49%).

## 1. Calibration first (simulated windows matched to 2011-04..2014-03)

Simulated windows copy the real window's size (62 FCMs, T = 36), missing months,
two-factor loadings and factor series, residual scales and residual lag-1
autocorrelation (median -0.17), with Student-t(5) innovations.

False-positive rate at the 5% level, 200 null windows (no structure beyond the
two true factors):

| test | raw PCA null | spiked-shrinkage null | level-matched null (used) |
|---|---|---|---|
| bank block, size-stratified label permutation | 1.5% | 1.5% | 1.5% |
| MST join count, same permutation | 3.0% | 3.0% | 3.0% |
| share-degree vs k_PA null | 5.0% | 5.0% | 6.0% |
| share-degree vs one-factor null | 10.0% | 8.0% | 13.5% |
| degree centralization vs k_PA null | 1.0% | 4.0% | 1.5% |
| tree length vs k_PA null | 0.0% | 98.0% | 0.0% |

- Tree length reacts almost entirely to the null's overall correlation level, so
  its test against a fitted k-factor null is either useless or wildly
  anti-conservative depending on that level. Even with the level matched it is
  conservative at the true k. It is therefore secondary.
- A one-factor null is anti-conservative for share-degree when there are two
  factors: earlier "robust against the one-factor null" results were partly an
  artifact of an under-specified null.
- Parallel analysis recovered k = 0..4 in simulated panels in almost every
  replication (k = 2 in 196/200 calibration windows).

Power (100 windows per point; "7 windows" = Fisher pooling over 7 windows):

| planted structure | strength | test | 1 window | 7 windows |
|---|---|---|---|---|
| bank block factor | 0.15 | bank block permutation | 18% | 82% |
| bank block factor | 0.30 | bank block permutation | 92% | 100% |
| large FCMs as local hubs | 0.4 | share-degree vs k_PA null | 16% | 47% |
| large FCMs as local hubs | 0.6 | share-degree vs k_PA null | 39% | 97% |
| one leader | 0.3 | degree centralization vs k_PA null | 5% | 5% |
| one leader | 0.4 | degree centralization vs k_PA null | 15% | 45% |

A block factor of strength 0.15 raises the correlation among bank FCMs by about
0.02. Degree centralization has essentially no power for a single leader.

## 2. Confirmatory tests (7 non-overlapping windows, Holm over 5 tests)

| hypothesis | statistic | result | p | Holm p |
|---|---|---|---|---|
| H1 structure beyond one factor | 2nd eigenvalue vs permutations | above threshold in 6/7 windows | 7.6e-9 | 3.8e-8 |
| H2 bank clustering beyond size | bank-bank minus bank-nonbank mean rho, size-stratified permutation | median 0.048; excess over permutation mean 0.005-0.091 (median 0.020) | 0.00024 | 0.00097 |
| H3 share-degree beyond k_PA factors | Spearman(share, MST degree) vs level-matched k_PA null | median 0.19; not above null | 0.12 | 0.24 |
| H4 break in mid-2014 | bank block, 4 windows before vs 3 after | +0.022 after; exact permutation | 0.51 | 0.51 |
| H5 crisis tightening beyond the market factor | rank correlation of crisis exposure with excess tree length (one-factor, level-matched), 248 rolling windows, circular-shift null | rho = -0.49 | 0.0056 | 0.017 |

Reading the results with the wording rules of the plan:

- **H1 - supported.** The domestic customer-fund flows have more than one common
  factor in every window but the last (2020-04..2023-03). Parallel analysis gives
  k = 3 to at least 6 (the search stops at 6) in 2002-2020 and 1 in 2020-2023;
  over the full sample (64 FCMs with at least 120 months) at least 6 eigenvalues
  exceed their permutation thresholds, the first two clearly (6.08 and 4.64 vs
  2.97 and 2.66), the rest only just.
- **H2 - supported.** Bank-affiliated FCMs co-move more with each other than with
  non-bank FCMs, beyond what firm size explains. In the MST 63-75% of edges join
  two FCMs of the same type, against 50-61% under the stratified permutation
  (p < 0.05 in 6 of 7 windows). The result holds without merger masking
  (p = 0.0004) and with 48-month windows (p = 0.0013); it does not appear in the
  foreign segment S (p = 0.29). The broker-dealer split (FCM-BD vs FCM only) is
  weaker for the block statistic (pooled p = 0.096) and strong for the join
  count (pooled p < 0.0001); it overlaps with the bank split.
- **H3 - inconclusive.** Larger FCMs are more central (median rank correlation
  0.19; positive in 98% of 248 rolling windows), but a null with the estimated
  number of factors reproduces this association (pooled p = 0.12). The test has
  moderate power (47-97% for the simulated hub structures), so the data neither
  show nor exclude size-centrality beyond the factor structure. The association
  is not explained by data quality: controlling for each FCM's signal-to-noise
  ratio leaves a partial correlation of 0.15 (median over the 7 windows).
- **H4 - inconclusive** (minimum attainable p with 4 vs 3 windows is 0.029).
  Descriptively, after mid-2014 the number of factors is lower (by 2.9 on
  average, p = 0.11) and share-degree higher (by 0.11, p = 0.086).
- **H5 - supported, with a qualification.** Windows with more crisis months have
  shorter trees than a one-factor model with the same average correlation
  predicts: crises tighten co-movement beyond the market factor (Forbes-Rigobon
  heteroskedasticity is controlled by matching the correlation level window by
  window). Against the k_PA-factor null the association disappears (rho = -0.08,
  p = 0.34): the tightening is captured by the additional common factors, not by
  structure outside any low-rank model.

## 3. What the factors are (descriptive, full sample)

Each factor series regressed on the monthly change in log VIX (Newey-West
errors) and, separately, on month dummies:

| factor | change in log VIX: t (R^2) | seasonality: F-test p |
|---|---|---|
| f1 | -1.87 (0.007) | 0.15 |
| f2 | 0.87 (0.002) | 0.11 |
| f3 | 0.14 (0.000) | 0.002 |
| f4 | -5.49 (0.22) | 0.08 |
| f5 | -1.60 (0.013) | 0.43 |
| f6 | 1.12 (0.005) | 0.06 |

One factor (f4) is a volatility factor: it moves with changes in VIX (consistent
with margin requirements rising with volatility). f3 carries a seasonal pattern
and loads with the same sign on 97% of the FCMs (the sign of a factor is
arbitrary). The federal funds rate and farm prices were not added (the data
could not be retrieved in this run).

## 4. Secondary results and caveats

- Degree centralization: no evidence of a dominant FCM in any null (pooled
  p >= 0.81 against every k-factor null), but the power analysis shows the test
  cannot detect a single leader at moderate strength; this is "inconclusive", not
  evidence of polycentricity.
- Tree length against the level-matched null ladder: shorter than the one-factor
  null (pooled p = 0.009), longer than the 2-4 factor nulls; since the test is
  conservative only at the true k, these are not interpreted further.
- The k-factor fits use EM-PCA in each window; with k up to 6 and T = 36 the
  estimated loadings are noisy, which is why tree length is not used for
  confirmatory claims.
- Fisher pooling assumes the 7 windows are independent; they share no month, but
  market shares persist across windows.
- Parallel-analysis p-values have a floor of 1/200 = 0.005 (199 permutations).

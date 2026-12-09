# Analysis plan: does the mechanism explain the network structure?

Written before any test below is run on the real data. The earlier stages found
(i) bank-affiliated and non-bank FCMs form two co-movement groups (B1, structural
null) and (ii) a mechanism for the volatility response: bank FCMs' customer funds
follow clearing-house margin at the five largest clearing firms (R1a), non-bank
FCMs' funds follow commodity hedgers' positions (H1). Those mechanism tests used
aggregate time series only. This plan brings the minimum spanning tree (MST) and
the full correlation network back in, and asks whether the same two factors
organise the network itself.

Script: `scripts/run_mst_mechanism.py`; module: `src/fcm_network/mstmech.py`.
Pipeline stage: `mst_mechanism`.

## Data and common choices

- FCM growth: the same windows, filters and transform as B1 (domestic customer
  funds, segment O; 36-month non-overlapping windows from 2002-04; at least 24
  growth months; alive at window end; normal scores; pairwise Spearman
  correlations, at least 12 common months). Labels: bank / non-bank at the
  window end.
- Mechanism factors (monthly):
  - `dIM5`: log change of customer futures margin at the five largest clearing
    firms (CFTC Cleared Margin Reports: Customer Futures x Top5 % Futures),
    available 2014-02 to 2025-10;
  - `dHedge`: log change of commodity hedgers' gross positions (producer /
    merchant long + short, CFTC Disaggregated futures, corn, soybeans, SRW
    wheat, WTI, natural gas; last report of each month), from 2006-07.
- "Factor windows": the non-overlapping windows fully inside the period where
  both factors exist: 2014-04..2017-03, 2017-04..2020-03, 2020-04..2023-03 (3
  windows).
- MST: Kruskal on the Mantegna distance d = sqrt(2(1 - rho)).
- Circular-shift null for factors: both factor series are shifted together by
  the same k months over their common span (2014-02..2025-10, 141 months),
  min(k, 141 - k) >= 12; the same k is used in every window, so dependence
  across windows is kept. This keeps each factor's autocorrelation and the
  number of regressors, so any mechanical change from residualising on four
  regressors is in the null. Smallest attainable p is about 0.008.

## Confirmatory tests (added to tier 2 of the global correction)

**S1 - residual clustering (full matrix).** In each factor window, each FCM's
normal-score growth is regressed on `dIM5` and `dHedge`, each at lags 0 and 1
(4 regressors plus a constant). Statistic: the change in bank excess
co-movement, sum over the 3 windows of S3(residual) - S3(raw), where S3 = mean
bank-bank correlation minus mean bank-non-bank correlation. Prediction: the
mechanism factors account for part of the clustering, so the change is
negative. One-sided p: share of shifted statistics at or below the observed one.

**S2 - residual clustering (MST).** As S1 with the MST statistic in place of S3:
bank assortativity of the MST (Newman's assortativity coefficient of the
binary bank label over MST edges). Statistic: sum over windows of
assortativity(residual MST) - assortativity(raw MST). Prediction negative;
same null.

**S3u - unsupervised split of the MST.** In each of the 7 non-overlapping
windows of B1, the MST is split into two groups by the sign of the Fiedler
vector of its weighted Laplacian (edge weight 1/d); no labels are used. The
statistic is the adjusted Rand index (ARI) between this split and the bank
label. Null: the B1 structural-null surrogates (market, broker-dealer and
foreign group factors with firm-specific loadings, block-resampled residuals;
199 per window), passed through the same MST and split. Per-window one-sided p,
Fisher-pooled over the 7 windows, then calibrated as in amendment B-1 (pooled
statistic against 7 p-values drawn from simulated confounded null windows).
Prediction: the unsupervised split agrees with the bank label more than the
confounders alone produce.

**S4 - node centrality and margin exposure.** In each factor window, each
FCM's exposure is the coefficient on `dIM5` (lags 0 and 1 summed) in a
regression of its normal-score growth on `dIM5` and `dHedge` (lags 0 and 1)
and the window's first principal component (EM-PCA, normal scores). Centrality:
weighted closeness on the MST (distances d). Statistic: the mean over the 3
windows of the Spearman partial correlation between closeness and the `dIM5`
exposure, controlling for the absolute first-component loading (an FCM that
loads on any common factor is mechanically closer to the others). Prediction
positive (FCMs exposed to the margin factor sit nearer the centre of the
tree). Null: the factor circular shift above (the exposure is re-estimated on
the shifted factors; the PC1 control and the tree are unchanged).

The four tests enter tier 2 of the global correction (Benjamini-Hochberg). They
have no separate HAC version: as for the permutation-based tier-2 tests, the
same p-value is used in both BH runs.

## Calibration before the real-data run

On simulated panels with the real windows' dimensions and missing-data masks:

- S1, S2, S4 false-positive rate: growth = market factor + a bank factor that
  is unrelated to the mechanism factors (an independent AR(1) series) + t(5)
  noise; the real `dIM5` and `dHedge` series are used as factors. 200
  simulations; the tests must reject at most 7.5% at the 5% level.
- S1, S2, S4 power: as above, but the bank factor is `dIM5` (standardised) for
  bank FCMs and `dHedge` for non-bank FCMs, at loadings 0.25 and 0.4.
  100 simulations each.
- S3u: false-positive rate under the B0 confounded null (broker-dealer and
  foreign blocks of strength 0.25 and 0.4, no bank effect; 100 single windows
  each), and power with a bank factor of 0.15, 0.25 and 0.35 (60 windows
  each). The calibrated pooled p uses the 0.4 scenario.

If a test over-rejects in calibration, it is reported as invalid and its
p-value is not used; the plan is not changed after seeing real-data results.

## Sensitivity analyses (reported, not in the correction)

- **Rolling windows.** The B1 structural-null excess S3 computed in every
  36-month window with a one-month step (about 250 windows); reported as a time
  series with the share of windows with positive excess. Windows overlap by up
  to 35 months, so no p-value is pooled across them.
- **Window length.** B1 (structural null, 199 surrogates per window) repeated
  with non-overlapping windows of 24 and 48 months (minimum growth months 16
  and 32). Reported: the share of windows with positive excess and the Fisher
  pooled p, next to the single-window false-positive rate of the structural
  null at that length (100 simulated confounded windows at strength 0.4).
- **Exploratory (no p-value claimed):** S4 with `dHedge` exposure in place of
  `dIM5`; S3u ARI against broker-dealer and foreign labels; S1 and S2 per
  window.

## Reading rules

- S1 and S2 negative and robust after correction: the mechanism factors
  account for part of the network's bank / non-bank organisation.
- S1 and S2 not rejected: the factors explain the volatility response but not
  the clustering; the clustering then has a source the aggregate data do not
  reveal. Reported as such.
- S3u rejected: the two-group structure is visible in the network without
  labels, beyond what size, broker-dealer status and foreign parent produce.
- S4 is interpreted only together with S1 and S2; a positive S4 alone is not
  read as a mechanism.

## Amendment S-1 (before any real-data run)

The unit test on two simulated blocks of 10 FCMs (within-block correlation 0.6,
none across) found that with edge weight 1/d the Fiedler split of the MST
misassigns a subtree in 1 of 5 seeds (ARI 0.8): 1/d varies little between a
within-block edge (d = 0.89) and the bridge (d = 1.41). S3u therefore uses the
correlation implied by the distance, 1 - d^2/2 (floored at 0.001), as the edge
weight; the split recovers both blocks in all 5 seeds. Nothing else changes.

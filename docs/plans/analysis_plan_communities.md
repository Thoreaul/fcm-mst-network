# Analysis plan: community methods for a weak two-group structure

Written before any test below is run on the real data. Context: the bank /
non-bank structure is detected by label-based tests but lies below the
random-matrix detectability threshold, so unlabelled recovery fails
(`network_extensions_results.md`). The tests below follow the method families
that the literature recommends for this regime: model comparison of known
partitions, pooling over windows and layers, semi-supervised prediction,
goodness of fit after the known partitions, MST-compatible hierarchical
clustering, and the global-position centralities that H3 did not cover.

Script: `scripts/run_communities.py`; module: `src/fcm_network/communities.py`;
pipeline stage `communities`.

Common choices are those of B1 (7 non-overlapping 36-month windows from
2002-04, segment O, normal scores, pairwise Spearman correlations with at least
12 common months). "Residual correlations" are the Spearman correlations of
the market-mode-removed series, Fisher-z transformed. "Structural null" is the
B1 surrogate generator (market, broker-dealer and foreign group factors with
firm-specific loadings, block-resampled residuals; 199 surrogates per window).
"Calibrated pooled p" is the Fisher statistic of the 7 single-window p-values
against its distribution when the 7 p-values are drawn from 100 simulated
confounded null windows (broker-dealer and foreign blocks of strength 0.4, no
bank effect, the 2011-04..2014-03 window's masks and attributes), as in
amendment B-1. Size tercile: market-share tercile at the window end.

## E1. Is the bank partition the dominant mesoscale partition? (tier 2)

Dyadic block model on residual Fisher-z correlations z_ij:
z_ij = a_i + a_j + sum over groups c of m_c 1[g_i = g_j = c] + e_ij, where the
node effects a_i absorb heterogeneous loadings (degree correction). The gain
of a partition is the increase in R^2 over the node-effects-only model.
Partitions: bank, broker-dealer, foreign parent, size tercile. Statistic per
window: D = gain(bank) - max(gain(bd), gain(foreign), gain(size)). One-sided
(D larger than under the structural null, in which broker-dealer and foreign
blocks exist and bank has no effect); per-window p from 199 surrogates;
calibrated pooled p. Exploratory: each partition's gain; bank x broker-dealer
(four groups); a BESTest-style p for the bank gain against bank labels
permuted within broker-dealer x foreign x size-tercile cells (999).

## E2. Pooling windows and layers (tier 2 for E2a)

E2a. Debiased sum of squares (Lei and Lin 2023) over the 14 layers available
(7 windows of segment O and the windows of segment S with at least 6 bank and
6 non-bank FCMs): each layer's residual correlation matrix A_l, diagonal set
to 0, embedded in the union of FCMs (0 where an FCM is absent);
S = sum_l (A_l^2 - diag(A_l^2)). FCMs present in at least 4 layers are kept.
Split: sign of the leading eigenvector of S after removing its projection on
the vector of each FCM's mean residual loading (the first eigenvector of S is
dominated by heterogeneous loadings, which are not communities); statistic:
ARI with the bank label (each FCM's most frequent label). Null: one structural
surrogate per layer per replicate (199 replicates), the same pipeline.
One-sided.

E2b (simulation; no p-value). With the 7 O-windows' masks and labels, a bank
factor whose single-window strength is r times the BBP threshold
(r = 0.25, 0.5, 0.75, 1, 1.5), 30 simulations per r: ARI of the E2a split
using 1, 3 and 7 layers. Reported as the pooled recovery curve.

E2c (exploratory). Multilayer modularity (Mucha et al. 2010) on the residual
correlation layers with the uniform null of Bazzi et al. (2016), resolution 1,
interlayer coupling omega in {0.1, 1}, Leiden optimiser; ARI with the bank
label. Run only if `leidenalg` installs; no p-value.

## E3. Semi-supervised leave-one-out prediction (tier 2)

For each FCM i in a window, score_i = mean residual correlation of i with the
other bank FCMs minus that with the non-bank FCMs (i's own label unused).
Statistic per window: AUC of score_i for the bank label. One-sided; per-window
p from the structural null; calibrated pooled p. Node-level output is
aggregated only: the share of broker-dealers, foreign-parent FCMs and top
size-tercile FCMs among non-banks in the top score quartile versus all
non-banks, and the rank correlation of an FCM's score between consecutive
windows (persistence).

## E4. What the known partitions leave unexplained (tier 2)

Fit the E1 block model with bank, broker-dealer and foreign groups together;
residual matrix R (Fisher-z minus fit, diagonal 0, missing pairs 0).
Statistic per window: largest eigenvalue of R. Null: surrogates from a group-
factor model that adds a bank group factor to the B1 generator (so the null is
"bank + confounders + market suffice"), 199 per window; one-sided;
calibrated pooled p (calibration windows simulated from the same augmented
model). If rejected, exploratory: rank correlation of the leading residual
eigenvector with market share and with the first-factor loading (size gradient
or core-periphery), and the share of the leading eigenvector's mass on the top
size tercile.

## E5. Hierarchical clustering on the MST (tier 2 for E5a)

E5a. Average-linkage clustering of the Mantegna distance (raw Spearman
correlations); cut at K = 2, ..., 8 clusters; statistic per window: mean over
K of the ARI with the bank label. One-sided; structural null; calibrated
pooled p.

E5b (exploratory). The same with single linkage (equivalent to cutting the
K - 1 longest MST edges). E5c (exploratory). Bootstrap edge support of the MST
(100 resamples of months); the forest of edges with support at least 0.5; ARI
of its connected components (size at least 2) with the bank label, and the
share of stable edges joining two FCMs of the same type.

## C1 and C2. Global-position centralities (tier 2)

C1. Spearman correlation between market share and eigenvector centrality of
the (unweighted) MST, against the same k_PA-factor null as H3 (level-matched
shrinkage, block bootstrap, 99 surrogates, k_PA from `results/study`).
One-sided (positive); calibrated pooled p. Calibration: the study's DGP for the
2011-04 window (k = 2) with no effect (100 windows) and with "hubs" of strength
0.4 and 0.6 (50 each).

C2. Spectral centralization of the MST (largest adjacency eigenvalue scaled
between the path and the star) against the same null; one-sided (positive);
calibrated pooled p. Calibration: no effect (the same 100 windows) and
"leader" of strength 0.3 and 0.4 (50 each).

## Calibration of E1, E3, E4, E5a

On simulated confounded windows (the calibration window's masks and
attributes): false-positive rate with no bank effect at confounding 0.25 and
0.4 (100 windows each); power with a bank factor of 0.25 and 0.35 (60 windows
each) at confounding 0.25. For E4 the null windows also contain a bank factor
of 0.25 (the null of E4 includes the bank partition), and power is measured
with an added size-gradient factor of 0.3 (loading proportional to the
standardised log share). E2a: false-positive rate on 50 simulated 14-layer
panels without a bank effect. A test whose single-window false-positive rate
exceeds 7.5% is invalid and not counted; for tests with a calibrated pooled p
the rule is applied to the pooled rejection rate on the null calibration
windows instead (pools of 7 drawn from the 0.25 null windows, calibrated with
the 0.4 null windows).

## Global correction (amendment G-3 of the global-correction plan)

E1, E2a, E3, E4, E5a, C1, C2 join tier 2 (BH). Surrogate- and permutation-based
p-values enter both BH runs unchanged.

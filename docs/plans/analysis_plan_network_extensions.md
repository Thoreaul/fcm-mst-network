# Analysis plan: detectability, directed trees, partial correlations, layers and new factors

Written before any test below is run on the real data. Motivation: the MST tests
of `analysis_plan_mst_mechanism.md` that use no labels (S3u, S4) had almost no
power, while label-based tests of the same bank / non-bank structure reject
strongly. This plan (i) asks whether that is a property of the data that random
matrix theory predicts, (ii) adds network objects that are still MSTs but
carry other information (conditional dependence, direction, a second market
layer), and (iii) tests two further factors. Every network object here is an
MST (undirected) or a minimum spanning arborescence (directed); no other
graph filter is used.

Script: `scripts/run_network_extensions.py`; module:
`src/fcm_network/netext.py`; pipeline stage `network_extensions`.

Common choices are those of B1: the 7 non-overlapping 36-month windows from
2002-04, segment O (domestic futures customer funds), FCMs with at least 24
growth months and alive at the window end, normal scores, pairwise Spearman
correlations (at least 12 common months), Mantegna distance. "Structural null"
means the B1 surrogates (market, broker-dealer and foreign group factors with
firm-specific loadings, block-resampled residuals; 199 per window). "Calibrated
pooled p" means the Fisher statistic of the 7 single-window p-values compared
with its distribution when the 7 p-values are drawn from 100 simulated
confounded null windows (broker-dealer and foreign blocks of strength 0.4, no
bank effect; the 2011-04..2014-03 window's masks and attributes), as in
amendment B-1.

## X1. Detectability threshold (theory and simulation; no p-value)

For a block of k firms sharing a factor with loading a (unit idiosyncratic
variance), the spike strength is theta = k a^2. With n firms and T months
(gamma = n / T), the BBP transition (Baik, Ben Arous and Peche 2005) says the
top sample eigenvalue and eigenvector carry information about the block only if
theta > sqrt(gamma); below it, no method that does not use the labels can
recover the block in the large-n limit.

- Per window: k = number of bank FCMs, n, T_eff = median number of observed
  growth months per FCM, gamma = n / T_eff, a^2 estimated by the structural-null
  excess S3 (bank-bank minus bank-non-bank correlation beyond the null),
  theta_hat = k a^2 / (1 - a^2); reported ratio R = theta_hat / sqrt(gamma).
- Spectrum: eigenvalues of the market-mode-removed Spearman correlation matrix
  against the Marchenko-Pastur upper edge (1 + sqrt(gamma))^2; the largest
  |correlation| between an eigenvector above the edge and the bank indicator.
- Simulation (with the masks and labels of 3 windows: 2005-04, 2011-04,
  2017-04): market factor with size-dependent loadings + bank factor with
  loading a + t(5) noise, a chosen so that theta / sqrt(gamma) takes the values
  0.25, 0.5, 0.75, 1, 1.25, 1.5, 2, 3; 40 simulations per value and window.
  Recovery measured by the ARI with the bank label of (i) the X2 spectral split
  and (ii) the S3u MST split, and by the share of simulations in which the
  label-based S3 exceeds its 95% quantile under a = 0.
- Prediction: R < 1 in at least 5 of the 7 windows; in simulation the
  unsupervised ARI stays near 0 below R = 1 and rises above it, while the
  label-based statistic detects the block already below R = 1.

## X2. Spectral two-block detection with a random-matrix filter (tier 2)

Per window: remove the market mode, keep eigen-components of the correlation
matrix whose eigenvalue exceeds the Marchenko-Pastur upper edge
(1 + sqrt(gamma))^2; if none, the split is empty and the ARI is 0; otherwise
split the FCMs by the sign of the leading kept eigenvector. Statistic: ARI with
the bank label. Null: structural surrogates through the same steps. One-sided
per-window p; calibrated pooled p over the 7 windows. Prediction (from X1):
not detectable; the test is included because it is the full-matrix (SBM /
step-graphon) counterpart of S3u.

## X3. MST of partial correlations (tier 2)

Per window: the pairwise Spearman correlation matrix, projected to the nearest
positive semidefinite matrix by eigenvalue clipping, is shrunk towards the
identity, C_s = 0.5 C + 0.5 I, and inverted; partial correlations
r_ij = -P_ij / sqrt(P_ii P_jj); MST on sqrt(2 (1 - r_ij)). Statistic: bank
assortativity of this MST (Newman). Null: structural surrogates. One-sided
(positive), calibrated pooled p. Prediction: positive, i.e. bank FCMs are
conditionally linked to each other, not only through common factors.
Sensitivity (reported, not in the correction): shrinkage 0.3 and 0.7.

## X4. Directed MST (minimum spanning arborescence; tier 2)

Per window: market mode removed, each FCM's series prewhitened by an AR(1)
fitted on its observed months; lead-lag weight w_ij = Spearman correlation of
e_i(t-1) with e_j(t) (i leads j), at least 12 common pairs. Directed distance
sqrt(2 (1 - w_ij)); minimum spanning arborescence (Edmonds' algorithm) on the
complete directed graph. Statistic: net bank lead = (number of bank -> non-bank
edges minus non-bank -> bank edges) / (n - 1), summed over the 7 windows.
Null: one structural surrogate per window per replicate (199 replicates of the
sum), which has no lead-lag structure beyond each firm's own autocorrelation.
Two-sided (no directional prediction). Reported without a p-value: the share
of bank -> bank edges, whether the root is one of the five largest bank FCMs,
and out-degree of the five largest bank FCMs.

## X5. Group-level lead-lag: Granger and Diebold-Yilmaz (two tests, tier 2)

Monthly growth of three groups' domestic customer funds, 2002-04 to 2025-10:
the five largest bank FCMs (membership fixed by size in month t-1), other bank
FCMs, and non-bank FCMs; group growth uses only FCMs present in both months.
VAR with lag order by AIC (1 to 6) and dVIX as an exogenous regressor.

- X5a: do the five largest bank FCMs Granger-cause other bank FCMs?
- X5b: do bank FCMs (both bank groups) Granger-cause non-bank FCMs?

Statistic: Wald F of the lags of the causing series. Null: circular shift of
the causing series (min shift 12), so its autocorrelation is kept. Two-sided
by construction (F). Reported without p-values: Diebold-Yilmaz total and net
connectedness (generalized FEVD, horizon 10) over the full sample and in
rolling 60-month windows.

## X6. Quarter-end effect (tier 2)

Gap = bank minus non-bank growth (from `volatility_response`). Regression of
the gap on a quarter-end-month indicator (March, June, September, December),
the indicator lagged one month, and dVIX; Newey-West errors. Statistic:
coefficient on the quarter-end indicator. Null: in every calendar quarter one
of its three months is drawn at random as a placebo quarter end (9,999 draws).
Two-sided. Exploratory: year-end only; from 2016 (G-SIB surcharge
calculations).

## X7. Shared clearing relationship, proxied by the DSRO (tier 2)

Historical clearing-house membership by FCM is not public. The workbook's
monthly designated self-regulatory organization (DSRO) is grouped into CME
Group (CME, CBOT, NYME, CEI, and combinations with NFA), ICE US legacy
exchanges (NYCE, NYBT), other exchanges (KCBT, EUXUS), and NFA / CFTC only.
Pair covariate: both FCMs in the same exchange DSRO group (NFA-only pairs
are 0). DSP-QAP regression of Fisher-z correlations on both-bank, both-bd,
both-foreign, size sum and difference, the product of first-factor loadings,
and shared DSRO group; focal: shared DSRO group, one-sided positive, 499
permutations per window, Fisher-pooled, calibrated on 100 confounded null
windows in which DSRO has no effect. Exploratory: the both-bank coefficient
with this control.

## X8. Second layer: foreign futures (30.7) customer funds (tier 2)

The same B1 structural-null test on segment S (Part 30.7 secured amounts),
in the non-overlapping windows with at least 6 bank and 6 non-bank FCMs; the
calibration window is the 2011-04..2014-03 window of segment S. One-sided,
calibrated pooled p. Reported without a p-value: overlap (Jaccard) of the O-
and S-layer MSTs on their common FCMs and its value when the S-layer labels
of FCMs are permuted (199). The cleared-swaps segment is almost entirely bank
FCMs (about 15 bank and 2 non-bank FCMs), so no bank test is possible there.

## Calibration before the real run

X2, X3, X4: false-positive rate on 100 confounded null windows at strength
0.25 and 0.4 and power with a bank factor of 0.25 and 0.35 (60 windows each;
X4 power with a planted lead from banks to non-banks of 0.3). X5: rejection
rate on 200 simulated VARs without cross lags. X6: rejection rate on 200
simulated gaps without a quarter-end effect. X7: false-positive rate on the
100 null windows. A test that over-rejects (above 7.5%) is reported as invalid
and its p-value is not used.

## Global correction (amendment G-2 of the global-correction plan)

X2, X3, X4, X5a, X5b, X6, X7, X8 join tier 2 (BH). Tests based on surrogates,
permutations or shifts use the same p-value in both BH runs; X6 uses its HAC
p-value in the HAC run.

## Amendment X-1 (before any real-data run)

The unit test with a planted lead (non-banks follow the banks' factor one
month later) showed that the unweighted net count of bank -> non-bank minus
non-bank -> bank arborescence edges is dominated by noise: every node except
the root must receive a parent, so each bank gets one, often from a non-bank,
even when every non-bank's parent is correctly a bank. X4 therefore weights
each edge by its lead-lag correlation: net bank lead = (sum of w_ij over bank
-> non-bank edges minus the sum over non-bank -> bank edges) / (n - 1).
Everything else is unchanged.

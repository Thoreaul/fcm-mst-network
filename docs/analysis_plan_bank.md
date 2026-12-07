# Follow-up plan: is the bank cluster real, and what drives it?

Status: written after the confirmatory result H2 of `analysis_plan.md` (bank
FCMs co-move more with each other than with non-bank FCMs, beyond size) and
before any test below was run. Its SHA-256 is appended to
`results/study/plan_sha256.txt`. Because the hypothesis itself was suggested by
the data, these tests probe the robustness and mechanism of a known result; they
are not a fresh discovery test, and the write-up says so.

## 0. What a critic can say against H2, and the test for each

| critique | test |
|---|---|
| C1 The label stands in for another attribute: broker-dealer registration (76% of bank records vs 23% of non-bank), foreign parent (62% vs 13%), exchange vs NFA oversight, size | B1 |
| C2 A few large banks drive it | B2 |
| C3 It depends on analysis choices | B3 |
| C4 It is one period | B4 |
| C5 Banks just share exposure to observable macro shocks | B5 |
| C6 The tests are not calibrated when attributes are correlated | B0 |

## 1. Data and attributes (fixed)

Panel, segment O, windows, node filter and Spearman correlations exactly as in
`analysis_plan.md` (36-month windows; merger months masked; 7 non-overlapping
windows for inference). Attributes of each FCM in a window, taken in the window's
last month from MainData:

- `bank`: `Bank/Nonbank`;
- `bd`: registered as FCM-BD (`FCM BD`, `FCM BD SD`);
- `foreign`: `Country` not USA;
- `exch`: DSRO is an exchange (CME, CBOT, NYME, KCBT, NYCE, NYBT, EUXUS, CEI, or
  any of these jointly with NFA), against NFA alone;
- `size`: log of the FCM's mean market share in the window.

## 2. Statistics

- S3 (as before): mean Spearman rho over bank-bank pairs minus mean over
  bank-nonbank pairs. Also reported: nonbank-nonbank minus bank-nonbank.
- Dyadic regression: Fisher z of each pair's rho on indicators both-bank,
  both-nonbank, both-bd, both-foreign, both-exch, and the pair's size sum and
  absolute size difference (mixed-bank pairs are the baseline).

## 3. Tests

B0 Calibration. Simulated windows with the real attributes of the calibration
window (2011-04..2014-03), where correlation depends on a market factor, a
bd-only block, a foreign-only block and size, but not on bank. Report the
rejection rate at 5% of (a) the size-stratified test of H2, (b) the fully
stratified test of B1, (c) the dyadic-regression bank coefficient (MRQAP-DSP).
A test is usable for B1 only if its rate is at most 7.5% (200 replications).

B1 (primary). Bank clustering holds within strata defined jointly by size
tercile, bd and foreign: bank labels are permuted only among FCMs that share all
three (999 permutations), one-sided, Fisher-pooled over the 7 windows.
Secondary: the dyadic regression's both-bank coefficient with double
semi-partialling QAP (Dekker, Krackhardt and Snijders 2007), 999 permutations,
one-sided, pooled; and the same model with `exch` added.

B2 Influence. Recompute B1's pooled p (i) leaving out each FCM in turn from all
windows, (ii) leaving out the five largest bank FCMs of each window, (iii)
leaving out all FCMs of each foreign country with at least 3 bank FCMs.
Reported: the largest p over (i) and the p of (ii) and (iii).

B3 Specification curve. The size-stratified and fully stratified tests over all
combinations of window length (24, 36, 48, 60), correlation (Spearman, Pearson),
merger masking (on, off), minimum observations (18, 24, 30), segment (O, O+S),
and market-mode removal (none, leave-one-out mean). Reported: the share of
specifications with pooled p < 0.05 and the distribution of the median S3 excess.

B4 Periods. B1 separately on the 4 windows before and the 3 windows after
2014-04, and the share of the 248 rolling windows with stratified p < 0.05.

B5 Mechanism.
 (a) Observable shocks: each FCM's normal-score growth is regressed, within the
     window, on the change in log VIX, the change in the federal funds rate and
     farm-products PPI growth; S3 and B1 are recomputed on the residuals. If the
     cluster survives, it is not explained by common exposure to these shocks.
 (b) Exposures by label: full-sample betas of each FCM (at least 60 months) on
     the same three shocks, regressed on bank, bd, foreign and size (HC3).
 (c) Latent factors: for each of the full-sample factors, a Mann-Whitney test of
     loadings between bank and non-bank FCMs.
 (d) Time variation: rank correlation, over the 248 rolling windows, between the
     S3 excess and the window's mean federal funds rate and mean VIX
     (circular-shift null, two-sided).
 (e) US vs foreign banks: S3 computed separately for US-bank pairs and
     foreign-bank pairs against nonbanks.

Decision rule. The claim "bank FCMs form a co-movement cluster that is not
explained by size, broker-dealer status or foreign parent" is made only if B0
shows the B1 test is calibrated, B1 rejects at 5%, the largest leave-one-FCM-out
p stays below 0.05, and at least two thirds of B3's specifications reject.
Otherwise the write-up states which of C1-C6 it cannot rule out.

## Amendment B-1 (after B0, before the tests below were run on real data)

B0 showed that the fully stratified permutation test rejects 8% of null windows
when broker-dealer and foreign blocks have strength 0.25 (bound: 7.5%) and 12%
at strength 0.4, and MRQAP 5% and 9%. The size-only test of the confirmatory
study rejects 59% and 98%. Two tests that model the confounders explicitly are
added and calibrated the same way before being applied:

- B1s Structural null: each FCM's normal-score series is regressed on a market
  factor and on broker-dealer and foreign group factors (leave-one-out means;
  firm-specific loadings absorb size); surrogates are the fitted values plus
  block-resampled residuals (499 per window). S3 is compared with the surrogate
  distribution, one-sided, Fisher-pooled.
- B1q MRQAP with the product of the FCMs' first-factor loadings as an extra pair
  covariate (correlation in a factor model is multiplicative in loadings).

Pooled p-values of every B1 variant are also reported after calibration: the
null distribution of the pooled statistic is built by resampling 7 single-window
p-values from the B0 simulations. The claim is made if B1s or the calibrated
B1/B1q evidence rejects at 5% under the stronger (0.4) confounding scenario.

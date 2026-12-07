# Analysis plan: factor structure, business-type clustering, breaks and crises in FCM customer-fund co-movement

Status: written before any of the tests below were run on the CFTC panel. The
SHA-256 of this file is recorded in `results/study/plan_sha256.txt` at the start
of the run. Earlier exploratory results that motivated the plan (rolling MSTs,
one-factor nulls, a first look at eigenvalues) are listed in Section 9 so that
nothing below can be mistaken for a test that was chosen after seeing its result.

## 1. Data and preprocessing (fixed)

- CFTC FCM monthly panel, 2002-03 to 2025-10, segment O (domestic segregated
  funds, Sec. 4d(a)(2)), absolute balances. Segment S is the replication sample.
- Cleaning as in `panel.py`: drop missing IDs, zero balances, duplicates; growth
  rates only between consecutive months with a positive base; one-to-one
  business transfers linked into one series.
- New, primary: **merger months are masked.** When an FCM exits and an existing
  FCM's balance rises the next month by 2/3 to 3/2 of the exiting balance (and by
  more than 3 times its median absolute monthly change over the previous year),
  the receiving FCM's growth in that month is set to missing. Concentration
  measures are not changed (a merger is real consolidation). Robustness: no masking.
- Windows: 36-month rolling windows stepping one month (248 windows); node filter
  as before (>= 24 observations, alive at window end, >= 12 overlapping months per
  pair). Primary inference uses the 7 non-overlapping windows
  2002-04..2005-03, ..., 2020-04..2023-03.
- Correlation: Spearman (network); the factor model is fitted to normal scores
  (rank -> standard normal quantile within each firm and window), which have the
  same rank structure.

## 2. Labels (fixed coding rule)

- `bank` = 1 if the name under which the FCM reported in the window's last month
  is classified "Bank" in the workbook's `Bank` sheet, 0 if "Nonbank"; FCMs whose
  name is not in the sheet are unlabeled and left out of label tests only.
- An agricultural-vs-financial clientele label has no documented source in the
  data; it is not used in confirmatory tests.
- Amendment 1 (before any test was run): MainData carries its own row-level
  `Bank/Nonbank` column. It labels every record with a positive domestic balance,
  whereas name matching to the `Bank` sheet labels 92%, and the two agree on 99.7%
  of the records both label. The primary label is therefore MainData's
  `Bank/Nonbank` in the window's last month. Secondary label: registered as FCM-BD
  (also a broker-dealer: `FCM BD`, `FCM BD SD`) vs FCM only, the split used by
  Emm, Gay and Shen (2020).

## 3. Factor model and null ladder

- Number of factors per window: parallel analysis with deflation (Dobriban 2020;
  199 column permutations, 95th percentile). Ahn-Horenstein eigenvalue ratio is
  reported alongside. Primary k = parallel-analysis k (minimum 1).
- Amendment 2 (before any test was run, based on simulations only): in panels
  matched to the windows (T = 36, n = 60, 10% missing, k = 0..4) classic
  parallel analysis (j-th eigenvalue vs the 95th percentile of the j-th
  eigenvalue of column-permuted panels, 199 permutations) recovered k in almost
  every replication, while the deflated version over-selected (up to 6 when
  k = 3) because residuals after deflation have lower rank than permuted ones.
  Primary k = classic parallel analysis; the deflated rule is reported only.
- Estimation: EM-PCA on the normal-score panel with missing values (Stock and
  Watson 2002), giving factors F (T x k), loadings L (n x k), residuals E.
- Surrogate: X* = F L' + E*, with E* drawn independently for each firm by a
  moving-block bootstrap of its own observed residuals (block 6 months), rescaled
  by sqrt(m / (m - k - 1)) for m observed months, placed back in the firm's
  observed months (missingness kept). Robustness: i.i.d. residual resampling.
- Ladder: k = 1, 2, 3, 4 and k = k_PA. Group null for H3: market factor plus one
  factor per label group (leave-one-out group means), residuals as above.
- 99 surrogates per window and null for rolling windows; 199 for the 7
  non-overlapping windows.

- Amendment 3 (after the size calibration of Section 6, before any real-data
  test). With k equal to the true number of factors, the tree-length test
  rejected 0% of null windows when the null used the raw PCA fit and 99.5% when
  the fit was shrunk by the spiked-model formulas: tree length tracks the overall
  correlation level, which the null must reproduce. The primary null now rescales
  the PCA fit so that the surrogates' mean pairwise correlation equals the
  observed one (each firm's variance kept at 1). Even then the tree-length test is
  conservative at the true k (0% rejections), because estimated loadings are
  noisier than true ones; it is kept as a secondary test whose rejections are
  informative and whose non-rejections are not. The confirmatory test of H1
  becomes the parallel-analysis test of the second eigenvalue (structure beyond
  one factor), whose calibration is clean. The share-degree, degree-centralization
  and label tests had rejection rates of 1.5-6% at the true k; under a one-factor
  null with two true factors the share-degree test rejected 10-13.5%, so H3 is
  judged only against the k_PA null.

## 4. Statistics

- S1 tree length: mean MST distance, d = sqrt(2(1 - rho)).
- S2 share-degree: Spearman correlation between a firm's mean market share in the
  window and its MST degree.
- S3 bank block: mean Spearman correlation over bank-bank pairs minus mean over
  bank-nonbank pairs.
- S4 MST join count: share of MST edges whose two ends have the same label.
- S5 degree centralization (secondary; expected to have little power).
- Excess tree length: Delta L_w = (S1_obs - mean_null) / sd_null under the k-factor
  null of window w.

## 5. Hypotheses and tests

H1 (structure beyond one factor). Confirmatory (Amendment 3): the second
eigenvalue of the normal-score correlation matrix exceeds its column-permutation
distribution (classic parallel analysis); permutation p per window, pooled over
the 7 non-overlapping windows by Fisher. Secondary: S1 smaller than under each
k-factor null of the ladder (level-matched), one-sided.

H2 (bank clustering). S3 > 0 beyond firm size: labels permuted within share
terciles inside each window (999 permutations), one-sided; pooled by Fisher over
the 7 windows. Secondary: S3 against the one-factor null; S4 with the same
stratified permutation; for k_PA >= 2, Mann-Whitney test of each loading column
2..k between bank and nonbank firms.

H3 (size-centrality beyond factors and groups). S2 > null mean under the k = k_PA
null (confirmatory) and under the group null (secondary); pooled by Fisher.
Secondary: partial Spearman of share and degree given each firm's
signal-to-noise ratio |loading_1| / residual sd.

H4 (break in mid-2014, Du, Patel and Wijesekera 2026). Non-overlapping windows
before (4 windows, ending 2014-03) vs after (3 windows) for k_PA, Delta L (k = 1
null), S3 and S2. Exact two-sided permutation test over the 35 splits for each;
the confirmatory statistic is S3 (bank clustering). Minimum attainable p = 0.029.

H5 (crisis tightening beyond factors, Forbes and Rigobon 2002). Crisis months
fixed in advance: 2008-09..2009-03, 2011-10..2012-07, 2020-03..2020-04. Window
exposure = share of its 36 months in a crisis. Statistic: Spearman correlation,
over the 248 rolling windows, between exposure and Delta L_w under the
within-window k = 1 null (confirmatory) and k = k_PA null. One-sided (negative).
Inference: circular shifts of the exposure series by at least 36 windows, which
keeps the autocorrelation of both series.

Q5 (what the factors are; descriptive). Full-sample EM-PCA (firms with >= 120
months); each factor regressed on change in log VIX, change in the federal funds
rate and farm-products PPI growth, and separately on month dummies (seasonality);
Newey-West errors.

Multiplicity: the confirmatory family is {H1 at k_PA, H2, H3 at k_PA, H4 on S3,
H5 at k = 1}; Holm at 5%. Everything else is secondary and reported without
significance claims of its own.

## 6. Calibration and power (run before reading the real-data tests)

- DGP calibrated to a typical non-overlapping window: n, T = 36, missingness mask,
  loadings and factor series from the real data, residuals t(5) with AR(1)
  coefficient equal to the median estimated residual autocorrelation.
- Size: rejection rates at 5% of each test when the DGP has no extra structure,
  for block and i.i.d. residual resampling.
- Power: add a bank-block factor with loading delta for bank firms (H2), and a
  share-dependent loading on an extra factor (H3), on a delta grid; 200
  replications per point; report power curves and the delta with 80% power.

## 7. Wording rules

- Reject: "the data support ...", with effect size and interval.
- Not rejected and effect below the 80%-power delta: "effects larger than ... are
  ruled out".
- Not rejected otherwise: "inconclusive".

## 8. Replication and robustness

Segment S; no merger masking; i.i.d. residual resampling; window length 48.

## 9. Exploratory results seen before this plan

Rolling MSTs and one-factor nulls (Spearman and Pearson), the 7-window pooling of
tree length, spectral and degree centralization, full-sample and per-window
eigenvalue counts, the failure event study and VIX Granger tests. These are
reported as exploratory in the README.

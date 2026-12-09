# The bank / non-bank divide in FCM customer-fund co-movement

Follow-up to confirmatory hypothesis H2 of [`study_results.md`](01_factors_and_networks.md).
Plan: [`analysis_plan_bank_clustering.md`](../plans/analysis_plan_bank_clustering.md), written after H2 and
before any test below; amendment B-1 was added after the calibration step and
before the amended tests were run on real data (hashes and times in
`results/study/plan_sha256.txt`). Because H2 suggested the hypothesis, these
tests probe the robustness and mechanism of a known pattern rather than
discover it. Code: `src/fcm_network/groups/bankcluster.py`,
`scripts/02_bank_groups.py`; tests: `tests/test_bankcluster.py`.

## Summary

Bank-affiliated FCMs' domestic customer funds co-move more with each other than
with non-bank FCMs, and non-bank FCMs co-move more with each other than with
banks. The pattern holds when firm size, broker-dealer registration, foreign
parent and each firm's exposure to the common factor are modelled explicitly;
it does not depend on any single FCM, country or analysis choice; it is present
before and after 2014; and it is not explained by common exposure to volatility,
interest-rate or farm-price shocks. One mechanism is visible: bank FCMs'
customer funds rise when market volatility rises, non-bank FCMs' do not.

The original H2 test does not by itself support this claim: when broker-dealer
and foreign-parent clusters exist and are correlated with bank affiliation (as
in the data), it rejects in 59-98% of simulated null windows. The claim rests on
the tests below that pass the same calibration.

## 1. Why H2 alone was not enough

In MainData, 76% of bank-FCM records are also registered as broker-dealers
(FCM-BD) against 23% of non-bank records, and 62% of bank records have a
European or Asia-Pacific parent against 13%. A cluster driven by broker-dealer
status or by foreign ownership would therefore look like a bank cluster.

Calibration (B0). Null windows simulated on the real attributes of the
2011-04..2014-03 window: a market factor with size-dependent loadings,
broker-dealer and foreign blocks of strength 0.25 or 0.4, Student-t(5) noise,
the real missing months, and no bank effect. Rejection rate at 5%:

| test | blocks 0.25 | blocks 0.4 |
|---|---|---|
| size-stratified permutation (H2) | 59% | 98% |
| permutation stratified on size tercile, broker-dealer and foreign | 8% | 12% |
| dyadic regression, DSP-QAP (size, broker-dealer, foreign controls) | 5% | 9% |
| structural null (market, broker-dealer and foreign factors; firm-specific loadings) | 4% | 0% |
| dyadic regression, DSP-QAP, plus product of market loadings | 2% | 0% |

The residual over-rejection of the stratified test comes from size differences
within terciles; that of the plain dyadic regression from controlling size
additively while factor-driven correlation is multiplicative in loadings. The
last two tests model both and are calibrated.

Power of the 7-window pooled test against a true bank factor, with the 0.25
confounding present:

| bank factor | stratified | structural null | DSP-QAP + loadings |
|---|---|---|---|
| 0.15 | 30% | 44% | 3% |
| 0.25 | 94% | 94% | 48% |
| 0.35 | 100% | 100% | 99% |

**Correction (pipeline rerun).** The power figures above use the nominal Fisher
pooled p-value. The claim, however, rests on the *calibrated* pooled p-value,
and under confounding the structural null's single-window p-values cluster at
0.1 to 0.3 rather than being uniform, so the nominal pooled test is too
liberal and the calibrated one has less power. Recomputed with the code now in
`scripts/02_bank_groups.py` (amendment B-1 section; 60 simulated windows
per bank-factor size, calibration on 100 null windows at strength 0.25):

| bank factor | structural null, single window | structural null, calibrated 7-window pool | DSP-QAP + loadings, calibrated 7-window pool |
|---|---|---|---|
| 0.15 | 0% | 19% | 22% |
| 0.25 | 5% | 59% | 75% |
| 0.35 | 15% | 98% | 100% |

The single-window false-positive rate of the structural null in this rerun is
1% at both confounding strengths. The amendment B-1 tests previously ran
outside the scripts; they are now part of the `bank_clustering` stage, and
the rerun reproduces the window estimates within Monte Carlo error (window
p-values differ by at most 0.03; the calibrated pooled p-values are again
below 1e-5). Structural null in the rerun: excess positive in 7/7 windows
(0.011 to 0.040, median 0.030), 3 of 7 windows below 0.05 on their own,
nominal pooled p 0.0005.

## 2. Main result (7 non-overlapping 36-month windows, 2002-2023)

| test | effect in each window | pooled p | p calibrated on B0 (0.25 / 0.4) |
|---|---|---|---|
| structural null | excess S3 positive in 7/7 (0.011 to 0.041; median 0.029) | 0.00034 | < 1e-5 / < 1e-5 |
| DSP-QAP + loadings, both-bank coefficient | positive in 7/7 (0.005 to 0.079; median 0.036) | 2.7e-6 | < 1e-5 / < 1e-5 |
| fully stratified permutation | median excess 0.012 | 0.00015 | 0.0003 (0.25) |
| DSP-QAP without loading product | median coefficient 0.017 | 0.032 | 0.024 (0.25) |
| size-stratified (H2) | | 0.00029 | 0.87 (0.25) |

S3 is the mean Spearman correlation over bank-bank pairs minus the mean over
bank-nonbank pairs; "excess" is S3 minus its null mean. Calibrated p-values
compare the observed pooled Fisher statistic with its distribution when the 7
single-window p-values are drawn from the B0 null simulations (100,000 draws;
1e-5 is the resolution).

Exploratory (not in the plan): in the same dyadic regression the
both-nonbank coefficient is positive in 7/7 windows (median 0.045, pooled
p = 1.6e-7; p < 0.05 in 4 windows, all after 2011). The bank side dominates
before 2011 and the non-bank side after; the robust statement is a bank /
non-bank divide, with cross-type pairs the least correlated.

## 3. Robustness (on the fully stratified test unless stated)

- **Single firms (B2).** Dropping any one of the 121 FCMs in turn leaves the
  pooled p at or below 0.0026. Dropping the five largest bank FCMs of each window
  (8 FCMs in all): p = 0.0009. Dropping all FCMs of one foreign parent country
  (Netherlands, UK, France, Switzerland, Japan): p <= 0.001 each.
- **Analysis choices (B3).** 192 specifications (window 24/36/48/60 months;
  Spearman or Pearson; merger masking on/off; minimum observations 18/24/30;
  domestic or domestic+foreign funds; with or without market-mode removal): pooled
  p < 0.05 in 192/192 for both the stratified and the size-stratified test; the
  median excess is positive in all of them (median 0.021).
- **Periods (B4).** Before 2014-04: p = 0.001 (4 windows); after: p = 0.018
  (3 windows). Over 248 rolling windows the excess is positive in 92% and
  significant at 5% in 32%.
- **US and foreign banks (B5e).** Holding size and broker-dealer status fixed, US
  banks cluster against non-banks (pooled p = 0.0025, median excess 0.031) and so
  do foreign banks (p = 0.011, median excess 0.011, mostly after 2014).
- **Exchange oversight.** Adding both-exchange-DSRO to the dyadic regression
  leaves the both-bank coefficient's pooled p at 0.025.

## 4. Mechanism

- **Not common exposure to observed shocks (B5a).** After each FCM's series is
  regressed within the window on the change in log VIX, the change in the federal
  funds rate and farm-products PPI growth, the bank cluster remains (pooled
  p = 0.003, median excess 0.015); after the market mode is also removed it is
  clearer (p = 3.2e-6, median excess 0.027, p < 0.05 in 6 of 7 windows).
- **Different sensitivity to volatility (B5b).** Full-sample betas of 103 FCMs
  (33 banks) on the three shocks, regressed on bank, broker-dealer, foreign and
  size (HC3): bank FCMs' customer funds rise with VIX shocks relative to
  non-banks (bank coefficient 0.89, t = 3.3, p = 0.0009; mean beta 0.42 for banks,
  -0.13 for non-banks). No difference for the federal funds rate (p = 0.57) or
  farm prices (p = 0.17).
- **The latent volatility factor separates them (B5c).** Of six full-sample
  factors (64 FCMs, 28 banks), only the one that tracks VIX (f4) has loadings that
  differ between banks and non-banks (Mann-Whitney p = 4.6e-10; p = 0.0002 after
  controlling for broker-dealer, foreign and size).
- **Strength is not tied to the rate or volatility level (B5d).** Across rolling
  windows the cluster's excess is unrelated to the mean federal funds rate
  (rho = 0.08, p = 0.96) or mean VIX (rho = 0.15, p = 0.42).

Reading: bank and non-bank FCMs respond differently to volatility (consistent
with bank FCMs' institutional clients posting more margin or moving funds to
bank-affiliated FCMs when volatility rises), and beyond the measured shocks
each group shares a common component of its own.

## 5. What remains open

- Bank affiliation comes from the workbook's coding (`Bank/Nonbank`); a second
  coding in the `Bank` sheet agrees on 99.7% of records. 7 FCMs change label over
  time; the label in each window's last month is used.
- Monthly data before 2002-03 cover only 11 months, so there is no untouched
  sample for out-of-sample replication; the periods and specifications above are
  replications within the same panel.
- The influence and specification checks use the stratified test, which is
  slightly anti-conservative under strong confounding; the calibrated tests were
  run on the 7 confirmatory windows only.
- Clearing-membership and client-type data would allow a sharper mechanism test;
  they are not in the panel.
- Co-movement of balance growth is not exposure between FCMs: nothing here says
  that one FCM's distress would reach another.

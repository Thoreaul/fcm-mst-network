# FCM failures and open robustness checks

Plan: [`analysis_plan_failures_robustness.md`](analysis_plan_failures_robustness.md), written before any
outcome below was computed (hash in `results/study/plan_sha256.txt`). Code:
`src/fcm_network/events.py`, `scripts/run_failures_robustness.py`; tests:
`tests/test_events.py`. Only aggregate results are reported.

## Summary

- When a non-bank FCM fails, the remaining non-bank FCMs do not lose customer
  funds. Over the four months from the failure month, their funds rose by 0.9%
  of all FCMs' customer funds on average across Refco (2005), MF Global (2011)
  and Peregrine (2012) (p = 0.92 for the pre-registered outflow test). An
  outflow of 0.9% or more would have been detected. Flight to quality is not
  found in the setting most favourable to it.
- The rise in total customer funds after VIX shocks (Q1) is positive without
  the crisis months and the failure windows, but about a quarter of its full
  size (0.026 to 0.032 instead of 0.115; circular-shift p = 0.031 and 0.015;
  HAC t 1.5 to 1.7). Most of the full-sample magnitude comes from 2020: leaving
  that year out gives 0.033. The Q1 statement "total funds rise" holds in sign
  and under the circular-shift test, not under HAC errors, and its size is a
  2020 effect.
- The M2b test (non-banks more exposed to oil volatility) had 86% power for an
  effect three quarters the size of the bank response to VIX, and 56% for half
  of it. Its non-rejection rules out a large product-mix effect, not a moderate
  one.
- With oil and gold volatility made orthogonal to VIX, bank FCMs still respond
  more to gold volatility (+0.092, permutation p = 0.020, clustered t = 1.9) and
  not to oil volatility (-0.011, p = 0.78). The bank sensitivity is to equity
  and gold volatility, not to commodity volatility in general; "financial-market
  volatility" was too narrow a description.

## A. FCM failures

### Size of the events

Last reported domestic customer funds of the failed FCM, as a share of all
FCMs' funds in that month:

| FCM | event month | last report | share |
|---|---|---|---|
| Refco LLC | 2005-10 | 2005-09 | 6.9% |
| MF Global Inc | 2011-10 | 2011-08 | 4.3% |
| Peregrine Financial Group | 2012-07 | 2012-05 | 0.26% |
| Sentinel Management Group (secondary) | 2007-08 | 2007-07 | 1.3% |
| Lehman Brothers Inc (secondary, bank-labelled) | 2008-09 | 2008-07 | 3.9% |

### Results

S = sum, over months E to E + 3, of the series' residual after removing the
response to dVIX(t) and dVIX(t - 1); in fractions of all included FCMs' funds
(TN, TB) or in growth-rate points (gap). p: one-sided, against 239 placebo
windows (per event) or 20,000 draws of three non-overlapping placebo windows
(pooled).

| series (direction tested) | Refco | MF Global | Peregrine | pooled | p | 5% / 95% of pooled null |
|---|---|---|---|---|---|---|
| non-bank flow TN (< 0), **E1** | +0.014 | +0.001 | +0.013 | **+0.009** | **0.92** | -0.009 |
| bank flow TB (> 0), E2 | +0.061 | -0.002 | +0.059 | +0.039 | 0.11 | +0.073 |
| growth gap (> 0), E3 | +0.006 | -0.032 | -0.052 | -0.026 | 0.73 | +0.079 |

Per-event p-values for TN: 0.88, 0.60, 0.88.

Sensitivity of pooled TN (p for an outflow): window E to E + 1, +0.007
(p = 0.92); E to E + 6, +0.011 (p = 0.86); no dVIX adjustment, +0.010
(p = 0.93); leaving out Refco, MF Global or Peregrine, +0.007 to +0.013
(p = 0.82 to 0.94).

Secondary events (descriptive): after Sentinel, TN +0.018 (p = 0.93). After
Lehman, TN -0.034 (p = 0.004), TB -0.031, gap +0.21 (p = 0.02). Lehman is
labelled bank, so the prediction is ambiguous, and the window
(September to December 2008) is the most extreme stretch of the crisis; the
dVIX adjustment does not capture all of it. The Lehman window is therefore not
read as evidence of flight to quality.

### Reading

- The confirmatory test E1 does not reject; the point estimate has the wrong
  sign for flight to quality in all three events and all sensitivity checks.
- Mechanical transfers could mask an outflow only if part of the failed FCM's
  accounts went to non-bank FCMs. This bound is up to 4.3% for MF Global
  (whose positions were bulk-transferred to several clearing firms) but not
  for Peregrine, whose funds were 0.26% of the total while non-bank funds rose
  by 1.3% of the total beyond what dVIX predicts. For Refco, the receipt by Man Financial (November 2005) is a masked
  merger month and is not in TN.
- With three events the test can see a pooled outflow of about 0.9% of all
  funds; a smaller, diffuse movement of customers from non-bank to bank FCMs
  cannot be excluded.

## B. Robustness checks left open

### B1. Total dollar flow without crisis months

Sum of the dVIX(t) and dVIX(t - 1) coefficients for TT (total dollar change of
continuing FCMs over their lagged total):

| sample | months | sum | HAC t | circular-shift p |
|---|---|---|---|---|
| all months (Q1) | 282 | 0.115 | 1.65 | 0.004 |
| without 2008-09..2009-03 and 2020-03..04 | 273 | 0.026 | 1.51 | 0.031 |
| also without the five failure windows | 252 | 0.032 | 1.67 | 0.015 |

Leaving out one calendar year at a time: the sum ranges from 0.033 (without
2020) to 0.127, and the HAC t from 1.54 to 1.96. No single year other than 2020
changes the sum by more than 0.013.

### B2. Power of the product-mix test (M2b)

Outcomes simulated on the M2 design with confounded responses (calibration
strength 1) and a planted non-bank response to dOVX equal to kappa times the
observed bank response to a one-s.d. dVIX shock (0.025); 100 replications per
kappa:

| kappa | 0 | 0.25 | 0.5 | 0.75 | 1 |
|---|---|---|---|---|---|
| rejection rate at 5% | 0.04 | 0.15 | 0.56 | 0.86 | 0.99 |

Smallest kappa with power of at least 80%: 0.75.

### B3. Orthogonalized commodity shocks (2008-07 onward)

dOVX and dGVZ each correlate 0.62 with dVIX. After removing that common part
(114 FCMs, 11,857 FCM-months; controls bd, foreign and size; 999 stratified
permutations):

| bank x shock | coefficient | permutation p (> 0) | permutation p (< 0) | two-way clustered t |
|---|---|---|---|---|
| dVIX | +0.131 | 0.002 | 0.999 | 3.2 |
| dOVX residual | -0.011 | 0.78 | 0.22 | -0.3 |
| dGVZ residual | +0.092 | 0.020 | 0.98 | 1.9 |

### B4. Wording

The bank co-movement cluster survives the removal of VIX, interest-rate and
farm-price shocks ([`bank_clustering_results.md`](bank_clustering_results.md)), so the
volatility sensitivity documented here does not explain why bank FCMs move
together. The two are reported as separate findings.

## What the project can now claim, and what it cannot

- Supported: bank and non-bank FCMs form two co-movement groups; bank FCMs'
  customer funds respond more to equity and gold volatility, beyond size,
  broker-dealer status, foreign parent, swap clearing, interest rates and
  capital strength, after the shock and without anticipation.
- Not supported: flight to quality, either after volatility shocks (no dollar
  transfer, no role for capital) or after failures of non-bank FCMs (no
  outflow from the remaining non-banks).
- Weak: that total funds rise after VIX shocks outside 2020.
- Followed up in [`margin_valuation_results.md`](margin_valuation_results.md): margin explains
  most of the bank inflow and part of the gap. Open: the source of the equity
  and gold sensitivity. Margin deposits by bank
  FCMs' customers in equity-index and precious-metal futures would produce it.
  Public data can test this only at the group level: the CFTC Bank
  Participation Report (banks' aggregate positions by contract, monthly), the
  Traders in Financial Futures report (positions by trader type, weekly, from
  2006) and the CFTC Cleared Margin Reports (initial margin at clearing houses,
  monthly, from December 2013). Positions by FCM and product are not public.

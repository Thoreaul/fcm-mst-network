# Mechanism: volatility sensitivity of bank FCMs' customer funds

> **Correction (after the follow-up in [`flows_capital_timing_results.md`](04_flows_capital_timing.md)).**
> The tests below stand. Their reading as a reallocation toward bank FCMs
> (flight to quality) does not: in dollars the bank inflow is not taken from
> non-bank FCMs (the total rises), and capital strength plays no role. The
> supported statement is that bank FCMs' customer funds respond more to
> financial-market volatility, after the shock and without anticipation.

Plan: [`analysis_plan_volatility_response.md`](../plans/analysis_plan_volatility_response.md), written
before any test below was run (hash and time in
`results/study/plan_sha256.txt`). Code: `src/fcm_network/mechanism/response.py`,
`scripts/03_volatility_response.py`; tests: `tests/test_mechanism.py`. Only aggregate
results are reported.

## Summary

When equity-market volatility rises, customer funds grow faster at
bank-affiliated FCMs than at non-bank FCMs, and the difference is not explained
by size, broker-dealer registration, foreign parent, swap clearing or interest
rates. Funds at non-bank FCMs fall at the same time (clearly once the two
extreme crisis episodes are set aside), while the average across the two groups
does not change significantly: the pattern is a reallocation toward bank FCMs
(flight to quality), not a common rise in margin deposits. The alternative that
bank and non-bank FCMs simply serve different product markets (financial vs
commodity futures) predicts that non-banks respond more to oil-price volatility;
they do not.

## Calibration (before the real-data tests)

Outcomes were simulated on the real panel (same FCMs, months, labels, sizes and
missing cells) with month effects, responses to VIX and oil-volatility shocks
that depend on broker-dealer status, foreign parent and size but not on bank
affiliation, and Student-t(5) AR(1) noise. Rejection rates at 5% of the
label-permutation tests (200 replications each):

| confounding | bank x dVIX > 0 | bank x dOVX < 0 |
|---|---|---|
| moderate | 4.5% | 6.5% |
| strong | 4.0% | 1.0% |

All are within the plan's 7.5% bound.

## Confirmatory tests (Holm over five)

| test | estimate | p | Holm p | verdict |
|---|---|---|---|---|
| M1a bank-minus-nonbank growth after dVIX (sum of lags 0-1) | +0.181 (HAC t = 4.0) | 0.0038 (circular shift) | 0.015 | supported |
| M1b non-bank growth after dVIX | -0.040 (HAC t = -1.0) | 0.023 (circular shift) | 0.046 | supported (weak in full sample) |
| M2a bank x dVIX, two-way FE panel | +0.130 (two-way clustered t = 3.2) | 0.006 (label permutation) | 0.018 | supported |
| M2b bank x dOVX < 0, same panel | +0.011 (t = 0.3) | 0.47 | 0.47 | not supported |
| M3a bank x dVIX with swap x dVIX control, 2014-2025 | +0.135 (permutation t = 5.4) | 0.001 | 0.005 | supported (swap clearing does not explain it) |

dVIX is the monthly change in log VIX (s.d. 0.178). A one-standard-deviation
VIX shock widens the bank-minus-nonbank growth gap by about 3.2 percentage
points over two months. The panel (M2) covers 12,858 FCM-months, 125 FCMs
(39 bank-affiliated), 2007-07 to 2025-10, with FCM and month fixed effects and
interactions of each shock with broker-dealer status, foreign parent and size.

Reading of the decision table: M1 (flight to quality) is supported; M2 (product
mix) is not; M3 (swap clearing) is rejected as the explanation.

## Robustness

Flight to quality (M1, not pre-specified):

| variant | gap sum (HAC t) | non-bank sum (HAC t) |
|---|---|---|
| baseline | +0.181 (4.0) | -0.040 (-1.0) |
| without 2008-09..2009-03 and 2020-03..04 | +0.109 (4.9) | -0.066 (-3.1); circular-shift p = 0.004 |
| lags 0-2 | +0.241 (4.6) | -0.075 (-1.5) |
| equal-weighted (median growth) | +0.173 (2.8) | -0.031 (-1.7) |
| FCMs whose label never changes | +0.187 (4.2) | -0.040 (-1.0) |

The mean of the two groups' growth does not respond significantly to dVIX
(+0.050, t = 0.9).

Differential sensitivity (M2, pre-specified robustness):

| variant | bank x dVIX | permutation p |
|---|---|---|
| dVIX only, 2002-04..2025-10 | +0.119 (t = 5.2) | 0.002 |
| adding fed-funds interactions | +0.130 (t = 4.5) | 0.014 |
| normal-score outcome | +0.866 (t = 5.1) | 0.004 |
| gold volatility (GVZ) in place of oil | +0.091 (t = 3.2) | 0.025 |

Bank x dGVZ is also positive (+0.087, p = 0.062), so bank FCMs respond more to
financial-market volatility in general, and there is no sign that non-banks are
the more volatility-sensitive group for commodities.

Swap clearing (M3): 29 FCMs report cleared-swap customer funds after 2014, 72% of
them bank-affiliated. The swap x dVIX interaction is negative and insignificant
(-0.051, t = -1.5), and controlling for it leaves the bank response unchanged
(+0.122 without, +0.135 with). With all swap-clearing FCMs removed, the
bank cluster is still present in the three post-2014 windows (excess
0.145, 0.034, 0.038; structural-null pooled p = 0.020), although these windows
contain only 23-27 FCMs (5-7 banks).

## How this fits the earlier findings

- Bank and non-bank FCMs form two co-movement groups
  ([`bank_clustering_results.md`](02_bank_groups.md)); the volatility factor is
  the one whose loadings separate them.
- The mechanism results add a direction: in volatile months funds move toward
  bank FCMs and away from non-banks. A common, volatility-timed reallocation
  produces positive co-movement within each group and weak or negative
  co-movement across groups, which is the divide seen in the networks.

## What this does not show

- Monthly balances record net positions, not individual customers moving. The
  reallocation reading rests on the opposite signs of the two groups' responses
  and on the absence of a common response; account-level data would be needed to
  see customers switch FCMs.
- "Quality" is inferred from bank affiliation; capital ratios or credit ratings
  of the parents were not tested. The workbook's net-capital fields are the next
  test (do FCMs with thinner excess capital lose more funds after VIX shocks?).
- The non-bank outflow is weak in the full sample (HAC t = -1.0) and clear only
  once the two crisis episodes are excluded; the crisis months are noisy because
  of failures and bulk account transfers (Lehman 2008).
- Causality runs from volatility to flows only in the timing sense used here
  (shocks in month t and t - 1).

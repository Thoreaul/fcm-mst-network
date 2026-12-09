# Correction across all confirmatory tests

Plan: [`analysis_plan_global_correction.md`](../plans/analysis_plan_global_correction.md)
(written after the tests, fixing how they are combined; hash in
`results/study/plan_sha256.txt`). All 37 confirmatory tests of the project are
included, including the ones expected not to reject.

## Summary

- **Hold under Holm across all 37 tests:** more than one common factor (H1),
  bank clustering beyond size, broker-dealer status and foreign parent (B1),
  the bank response survives controlling for swap clearing (M3a), and the
  response follows the VIX shock in time (Q3b).
- **Hold under Holm within the core family (17 tests):** the four above, plus
  the bank-minus-nonbank gap rising after VIX shocks (M1a, Holm 0.0498) and
  the bank dollar inflow (Q1a, 0.0498). Both sit at the resolution limit of
  the circular-shift test (smallest attainable p 0.0038 x 13 = 0.0498).
  The bank x VIX panel coefficient (M2a) and crisis tree length (H5) reach
  0.062.
- **Update (amendment G-1).** The four network tests of
  [`mst_mechanism_results.md`](09_mechanism_and_network.md) joined tier 2, which
  now has 24 tests (41 in all). Of them, S1 (purging the margin and hedging
  factors lowers bank excess co-movement) is robust (q = 0.031 / 0.026); S2,
  S3u and S4 are not. The tier-2 results below were unchanged in which tests
  are robust; their q-values rise slightly with the larger family (shared
  q-value of the six robust tests 0.029 -> 0.031). The four tests that hold
  under Holm across all tests are the same with 41 tests as with 37. Current
  tables: `results/global_correction/`.
- **Update (amendment G-3).** Six community tests joined tier 2 (35 counted;
  E1 failed its calibration and is listed, not counted). E4 (structure left
  after the known partitions) is robust and holds under Holm across all 52
  tests; E2a, E3, E5a, C1 and C2 are not robust. See
  [`communities_results.md`](11_communities.md).
- **Update (amendment G-2).** Five network-extension tests joined tier 2 (29
  counted; X2, X3 and X6 failed their calibration and are listed, not
  counted). X8 (bank clustering in the foreign-futures layer) is robust and
  also holds under Holm across all 46 tests; X4, X5a, X5b and X7 are not
  robust. See [`network_extensions_results.md`](10_detectability_and_layers.md).
- **Mechanism search, robust under Benjamini-Hochberg with both p-value
  types (20 tests):** margin at the five largest clearing firms (C1a, R1a),
  customer P&L moving with stock returns (P1), co-movement with large-bank
  deposits (R3), option exposure (L2), and non-bank funds following commodity
  hedgers (H1). Not robust: funding liquidity (F1) and bank credit lines (D1),
  which pass with circular-shift p-values but not with HAC p-values.

## Tier 1: core findings (Holm over 17)

| test | p | Holm |
|---|---|---|
| H1 more than one factor | 7.6e-9 | 1.3e-7 |
| B1 bank clustering (structural null, calibrated) | 1.0e-5 | 1.6e-4 |
| Q3b response follows the shock | 1.1e-5 | 1.7e-4 |
| M3a bank x VIX survives swap control | 0.001 | 0.014 |
| M1a gap rises after VIX | 0.0038 | 0.0498 |
| Q1a bank dollar inflow | 0.0038 | 0.0498 |
| H5 crisis tree length | 0.0056 | 0.062 |
| M2a bank x VIX (panel) | 0.006 | 0.062 |
| M1b non-bank falls after VIX | 0.023 | 0.21 |
| Q1a non-bank dollar outflow | 0.023 | 0.21 |
| H3 share-degree | 0.12 | 0.83 |
| M2b bank x oil volatility | 0.47 | 1 |
| Q2a, Q2b capital cushion | 0.47 | 1 |
| H4 2014 break | 0.51 | 1 |
| Q1b equivalence (transfer) | 0.78 | 1 |
| E1 failures: non-bank outflow | 0.92 | 1 |

The original H2 (size-stratified bank clustering, p = 0.00024) is not counted:
its calibration showed it invalid under confounding, and amendment B-1 made B1
the primary test.

## Tier 2: mechanism search (Benjamini-Hochberg over 20)

| test | p (circular shift / permutation) | p (HAC) | q (shift) | q (HAC) | robust |
|---|---|---|---|---|---|
| C1a margin -> gap | 0.008 | 0.0004 | 0.029 | 0.004 | yes |
| R1a top-five margin | 0.008 | 0.002 | 0.029 | 0.008 | yes |
| P1 customer P&L | 0.008 | 0.001 | 0.029 | 0.007 | yes |
| R3 large-bank deposits | 0.004 | 0.003 | 0.029 | 0.009 | yes |
| L2 option exposure | 0.010 | < 0.001 | 0.029 | < 0.001 | yes |
| H1 commodity hedgers | 0.005 | 0.002 | 0.029 | 0.008 | yes |
| D1 bank credit lines | 0.012 | 0.027 | 0.029 | 0.078 | no |
| F1 funding liquidity | 0.012 | 0.12 | 0.029 | 0.27 | no |
| T1 Treasury volatility | 0.057 | 0.039 | 0.13 | 0.097 | no |
| T2 basis-trade positions | 0.15 | 0.21 | 0.30 | 0.37 | no |
| R4 non-bank capacity | 0.21 | (perm.) | 0.37 | 0.37 | no |
| buffer B2 drawdown | 0.27 | 0.23 | 0.44 | 0.39 | no |
| K1 broker-dealer leverage | 0.28 | 0.27 | 0.44 | 0.42 | no |
| N1 retail | 0.39 | (perm.) | 0.56 | 0.56 | no |
| K2 dollar | 0.46 | 0.50 | 0.61 | 0.67 | no |
| buffer B1 level | 0.58 | 0.58 | 0.73 | 0.73 | no |
| C2a Treasury valuation | 0.68 | 0.65 | 0.75 | 0.76 | no |
| E1 interest rates | 0.70 | 0.86 | 0.75 | 0.91 | no |
| N2 size | 0.71 | (perm.) | 0.75 | 0.79 | no |
| L1a add-ons at bank FCMs | 0.95 | 0.99 | 0.95 | 0.99 | no |

A robust association is not the same as an explanation: P1 and R3 are robust
associations that their own pre-specified share tests showed do not account
for the VIX response (`pnl_funding_results.md`, `lit_margin_valuation_results.md`).

## All 37 tests together

Holm: H1, B1, Q3b and M3a remain below 0.05. Benjamini-Hochberg: the 18
tests with p of 0.023 or less remain below 0.05.

## What the project can claim after correction

- Firm (family-wise): two co-movement groups defined by bank affiliation; the
  bank response to volatility survives swap clearing and follows the shock in
  time.
- Firm at the core level, at the resolution limit: the bank-minus-nonbank gap
  and the bank dollar inflow after VIX shocks.
- Supported at a 5% false discovery rate: margin at the largest bank-affiliated
  clearing firms carries the gap; non-bank FCMs' customer funds follow
  commodity hedging activity.
- Withdrawn as a robust finding: banks as liquidity providers via credit lines
  (D1).

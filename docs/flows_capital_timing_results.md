# Reallocation, capital strength and timing

> **Follow-up ([`failures_robustness_results.md`](failures_robustness_results.md)).** The total-flow rise in
> Q1 is about a quarter of its size without the crisis months and is mostly a
> 2020 effect; it is significant under the circular-shift test only. Failures
> of non-bank FCMs produce no outflow from the remaining non-banks. Bank FCMs
> also respond to gold volatility orthogonal to VIX, so "financial-market
> volatility" below should read "equity and gold volatility".

Plan: [`analysis_plan_flows_capital_timing.md`](analysis_plan_flows_capital_timing.md) (written, and
amended once, before any test below was run; hashes in
`results/study/plan_sha256.txt`). Code: `src/fcm_network/quality.py`,
`scripts/run_flows_capital_timing.py`; tests: `tests/test_quality.py`.

## Summary

The three tests were designed to turn the flight-to-quality reading of
[`volatility_response_results.md`](volatility_response_results.md) into direct evidence. Two of them
point the other way, and that reading is revised:

- In dollars, the extra funds that bank FCMs receive after a volatility shock
  are not taken from non-bank FCMs: total customer funds rise, and the rise
  accrues to bank FCMs.
- FCMs with weaker capital do not lose funds when volatility rises, and capital
  strength does not account for the bank effect.
- The timing is clean: no movement before the shock, a response in the month of
  the shock and the next, partial reversal after about three months, and no
  feedback from flows to volatility.

The robust finding is therefore that bank FCMs' customer funds are more
sensitive to financial-market volatility than non-banks', with a short-lived
component, which fits volatility-driven margin deposits by bank FCMs'
customers better than customers switching to safer FCMs.

## Q1 Dollar flows

Monthly dollar changes of bank and non-bank FCMs' domestic customer funds
(continuing FCMs, unchanged label), divided by the combined funds of these FCMs
in the previous month; sum of the responses to dVIX in months t and t - 1
(dVIX = change in log VIX, s.d. 0.178):

| series | response (HAC t) | circular-shift p |
|---|---|---|
| bank FCMs | +0.121 (1.9) | 0.004 (upper) |
| non-bank FCMs | -0.007 (-1.3) | 0.023 (lower) |
| total | +0.115 (1.7) | 0.004 (upper) |

Equivalence test of the total against plus or minus 50% of the bank response:
p = 0.78 (90% CI of the total: 0.001 to 0.229). The non-bank outflow is about 6%
of the bank inflow in dollars. Because bank FCMs hold most of the funds, the
growth-rate gap of `volatility_response_results.md` reflects a rise at banks, with a small
dip at non-banks, not a transfer between them.

## Q2 Capital cushion

Cushion = log(adjusted net capital / net capital requirement). Median across
FCMs: 2.00 for banks, 1.31 for non-banks; s.d. across FCMs 0.93. Calibration on
the real panel (responses depending on bank, broker-dealer, foreign and size but
not on the cushion): false-positive rate 5.5% for both tests.

| test | cushion x dVIX | p |
|---|---|---|
| Q2a all FCMs (FCM-level cushion; permuted within bank x bd x foreign x size) | -0.003 (t = -0.2) | 0.47 |
| Q2b non-bank FCMs only | +0.007 (t = 0.5) | 0.47 |
| lagged 12-month cushion, two-way clustered | -0.012 (t = -0.9) | |
| excess segregated funds ratio (92 FCMs) | +0.079 (t = 1.9) | 0.20 |

The bank x dVIX coefficient is +0.119 without the cushion interaction and +0.121
with it. From Q2a's standard error, a one-standard-deviation difference in
cushion changes the response to dVIX by at most about 0.02 (95% bound),
against 0.12 for bank affiliation: a capital channel one sixth the size of the
bank effect or larger is ruled out.

## Q3 Timing (bank-minus-nonbank growth gap)

| test | result |
|---|---|
| Q3a leads: dVIX_{t+1..t+3} on gap_t | coefficients -0.009, +0.015, +0.004; joint Wald p = 0.61; each 95% CI within (-0.042, 0.048) |
| Q3b cumulative response, months t and t + 1 | +0.181 (t = 4.2, p < 0.0001) |
| Q3c reverse: gap_t on dVIX_{t+1} | -0.16 (t = -0.7, p = 0.49) |

Response path (local projections, h months after the shock): +0.122 (h = 0),
+0.058 (1), +0.031 (2), -0.038 (3, p = 0.026), -0.021 (4), -0.009 (5),
-0.013 (6). About 30% of the first three months' response is reversed by month
six.

## Confirmatory tests (Holm over six)

| test | p | Holm p |
|---|---|---|
| Q3b response | 1.1e-5 | 6.6e-5 |
| Q1a bank inflow | 0.004 | 0.019 |
| Q1a non-bank outflow | 0.023 | 0.092 |
| Q2b cushion, non-banks | 0.47 | 1 |
| Q2a cushion | 0.47 | 1 |
| Q1b equivalence | 0.78 | 1 |

Q3a and Q3c needed non-rejection and did not reject.

## What changes in the project's conclusions

- Kept: bank and non-bank FCMs form two co-movement groups; bank FCMs' customer
  funds respond more to financial-market volatility (VIX and gold volatility),
  beyond size, broker-dealer status, foreign parent, swap clearing, interest
  rates and capital strength; the response follows the shock and does not
  precede it.
- Withdrawn: "funds move from non-bank to bank FCMs" (flight to quality). The
  dollars do not add up to a transfer, and capital strength, the natural measure
  of quality, plays no role.
- Open: the volatility sensitivity is consistent with margin on financial
  futures (equity-index and rate contracts, whose margins rise with VIX) held by
  bank FCMs' customers; testing it needs product-level positions by FCM, which
  the CFTC financial reports do not contain.

# Treasury volatility and leveraged-fund positions

Plan: [`analysis_plan_rates_clients.md`](../plans/analysis_plan_rates_clients.md), written
before any regression below was run (hash in `results/study/plan_sha256.txt`).
Code: `scripts/appendix/rates_clients.py`, `src/fcm_network/mechanism/channels.py`
(`interaction_test`); tests: `tests/test_channels.py`. Data: FRED DGS10; CFTC
Traders in Financial Futures (futures only), June 2006 onward.

## Summary

- **Treasury volatility (T1): not supported.** Rate volatility beyond VIX
  widens the gap by +0.036 (HAC t = 1.8, circular-shift p = 0.057, Holm 0.11);
  without the crisis months +0.010 (p = 0.33).
- **Basis-trade positioning (T2): not supported.** The gap's VIX response does
  not grow with leveraged funds' short share of Treasury futures (+0.036,
  t = 0.8, p = 0.15; without crises p = 0.16).
- **Descriptive:** asset managers and leveraged funds cut their gross positions
  in Treasury and E-mini S&P 500 futures when VIX rises (-0.052, HAC t = -2.0).
  The bank inflow therefore comes from higher margin per position, not from
  more positions.

## Results

dTVOL (change in log realized 10-year yield volatility) correlates 0.30 with
dVIX; its residual on dVIX has s.d. 0.28.

| test | sample | sum | HAC t | p (one-sided) |
|---|---|---|---|---|
| **T1** dTVOL residual | all months | +0.036 | 1.76 | 0.057 (circular shift) |
| T1 | without crises | +0.010 | 0.68 | 0.33 |
| T1, with dIM (2014+) | all months | +0.029 | 1.31 | |
| **T2** dVIX x leveraged-fund Treasury short share | all months (2006-08 on) | +0.036 | 0.82 | 0.15 (circular shift of the share) |
| T2 | without crises | +0.022 | 0.74 | 0.16 |

Leveraged funds' short share of the open interest in these Treasury futures
ranged from 10% to 51% over the sample. The smallest T1 effect detectable with
80% power is 0.057, i.e. about 0.016 for a one-s.d. residual shock, half the
gap's response to a one-s.d. VIX shock (0.032).

Holm over T1 and T2: 0.11 and 0.15. By the plan's rule, neither channel is
supported, and the search stops with this batch.

## Where the search ends

Supported, with pre-specified tests:

1. Bank FCMs' customer funds respond more to equity and gold volatility.
2. Clearing-house margin accounts for most of the bank inflow (64-82%).
3. The added margin sits at the five largest bank-affiliated clearing firms; the
   gap moves with margin there and not with margin elsewhere.
4. Financial clients cut positions when volatility rises, so the extra margin
   comes from higher margin per position.

Rejected: flight to quality (volatility shocks and FCM failures), FCM capital,
Treasury valuation, trend-follower P&L, funding liquidity outside crises,
large-bank deposit inflows as an explanation, non-bank capacity limits,
quarter-end window dressing, leverage-ratio relief, Treasury volatility and
basis-trade positioning.

Open, needing non-public data: why margin per position rises more for the
clients of the largest bank-affiliated FCMs (client-level margin and
clearing-member add-ons in CFTC Part 39 filings; positions by FCM and product),
and the part of the gap outside March 2020 that margin does not account for.

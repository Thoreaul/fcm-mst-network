# Buffers and the client base

Plans: [`analysis_plan_buffers.md`](../plans/analysis_plan_buffers.md),
[`analysis_plan_client_base.md`](../plans/analysis_plan_client_base.md) (hashes in
`results/study/plan_sha256.txt`). Code: `scripts/08_channel_tests.py --test buffers` and
`--test client_base`.

## Summary

- **Buffers (not supported).** Customers outside the five largest FCMs do not
  hold more money per dollar of required margin (log ratio -0.004, t = -0.2),
  and that ratio does not fall when VIX rises (p = 0.27). The five largest FCMs
  are bank-affiliated in every month. This revises the reading of [`addons_options_results.md`](../results/08_addons_options.md): the
  margin outside the top five that rises with VIX is largely margin at smaller
  bank FCMs, not margin that non-bank customers fail to fund.
- **Banks as liquidity providers (supported only in crises; not robust to the global correction).** Bank FCM
  inflows and the gap rise with C&I loan growth at domestic banks (gap +0.46,
  circular-shift p = 0.011, Holm 0.023; bank inflow +0.72, p = 0.004). Loan
  growth absorbs 39% of the bank inflow's VIX response (90% interval 2% to
  66%) but almost none outside the 2008 and 2020 crises.
- **Cost of idle cash (not supported).** The gap's VIX response does
  not grow with the federal funds rate (-0.028, p = 0.70).
- **Non-bank customers are commodity hedgers (supported).** Non-bank
  FCMs' customer funds grow with commercial hedgers' positions in grain and
  energy futures (+0.24, HAC t = 2.9, p = 0.005, Holm 0.014; without crises
  +0.20, p = 0.005). Hedging activity is uncorrelated with VIX (0.01). Bank
  FCMs load less on it (+0.15; without crises +0.07, p = 0.086).

## Buffer test (2013-12 to 2025-10)

| measure | log(R_rest / R_top) mean (t) | one-sided p | change on dVIX (t) | p (< 0) |
|---|---|---|---|---|
| O + S (**B1, B2**) | -0.004 (-0.2) | 0.58 | -0.013 (-0.7) | 0.27 |
| O only | +0.084 (4.4) | < 0.001 | -0.021 (-1.1) | 0.21 |

Median customer funds per dollar of margin: top five 1.54, rest 1.48 (O + S).
Without March-April 2020, the change on dVIX is +0.002 (O + S). Holm over B1
and B2: 0.58 and 0.55. With domestic funds only, the rest hold 8% more per
margin dollar, but that comparison depends on how Part 30 funds are allocated,
and the primary measure shows no difference.

## Credit lines, cost of idle cash, commodity hedgers (2002-04 to 2025-10; H1 from 2006-08)

| test | outcome | coefficient sum | HAC t | circular-shift p | share of VIX response (90%) |
|---|---|---|---|---|---|
| **D1** dCI | gap | +0.46 | 1.9 | 0.011 | 15% (-1% to 38%) |
| D1 | bank inflow TB | +0.72 | 2.5 | 0.004 | 39% (2% to 66%) |
| D1 without crises | gap | +0.32 | 1.4 | 0.038 | 0% (-10% to 9%) |
| D1 without crises | TB | +0.24 | 1.4 | 0.023 | 11% (-1% to 66%) |
| **E1** dVIX x federal funds rate | gap | -0.028 | -1.1 | 0.70 | |
| E1 without crises | gap | -0.021 | -0.8 | 0.88 | |
| **H1** dHedge | non-bank growth g0 | +0.24 | 2.9 | 0.005 | |
| H1 | bank growth g1 | +0.15 | 1.6 | 0.014 | |
| H1 without crises | g0 | +0.20 | 2.5 | 0.005 | |
| H1 without crises | g1 | +0.07 | 1.5 | 0.086 | |

Correlation with dVIX: dCI 0.20, dHedge 0.01. Holm over D1, E1, H1: 0.023,
0.70, 0.014.

## Reading

The two groups of FCMs serve different clients whose money follows different
shocks. Bank FCMs' customer funds follow margin on financial futures, which
rises with equity and gold volatility and is concentrated at the largest
bank-affiliated clearing firms; in crises, they also move with bank lending,
consistent with clients drawing on bank liquidity. Non-bank FCMs' customer
funds follow commodity hedging activity, which is unrelated to equity
volatility. The bank-minus-nonbank gap after VIX shocks is the result of this
difference in client base, not of customers moving between FCMs.

# Customer P&L and funding liquidity

Plan: [`analysis_plan_pnl_funding.md`](../plans/analysis_plan_pnl_funding.md), written
before any regression below was run (hash in `results/study/plan_sha256.txt`).
Code: `src/fcm_network/mechanism/channels.py`, `scripts/appendix/pnl_funding.py`; tests:
`tests/test_channels.py`. Data: FRED (NASDAQCOM, DCPF3M, DTB3, NFCI,
DCOILWTICO, DGS10, IR14270) and the CFTC Cleared Margin Reports.

## Summary

- **Customer P&L: present, but it does not explain the volatility response.**
  Holding the VIX shock fixed, the bank-minus-nonbank gap rises with the stock
  market in the same month and partly reverses the next month. Bank FCMs'
  customer accounts therefore behave as if net long equity. Because stocks fall
  when VIX rises, this P&L works against the volatility response: with the
  return in the regression, the VIX response is larger (0.22 instead of 0.18),
  not smaller.
- **Funding liquidity: not supported.** The commercial paper spread test
  rejects in the full sample, but the effect is absent outside the 2008 and
  2020 crises, it explains no significant share of the VIX response, and
  non-bank funds do not fall when funding tightens.
- **Trend-follower P&L: not found.**
- The part of the gap's VIX response not explained by clearing-house margin
  is therefore not explained by customer P&L or by funding stress either.

## Results (2002-04 to 2025-10; controls dVIX(t), dVIX(t - 1))

Correlation with dVIX: stock return rE -0.59, TSMOM proxy +0.14, commercial
paper spread change dFS +0.29, dNFCI +0.58.

| test | outcome | coefficient (sum) | HAC t | circular-shift p | share of the VIX response explained (90% interval) |
|---|---|---|---|---|---|
| **P1** rE(t), two-sided | gap | +0.228 | 3.3 | **0.008** (Holm 0.015) | -24% (-51% to -13%) |
| P1 check: rE(t - 1) | gap | -0.123 (HAC p = 0.018) | | | |
| P1b TSMOM(t), > 0 | gap | +0.065 | 0.4 | 0.23 | 2% (-6% to 11%) |
| **F1** dFS(t) + dFS(t - 1), > 0 | gap | +0.050 | 1.2 | **0.012** (Holm 0.015) | 10% (-7% to 38%) |
| F1b dFS, < 0 | non-bank flow TN | +0.008 | 1.8 | 1.00 | |
| F1b dNFCI, > 0 | gap | +0.080 | 3.1 | 0.004 | 29% (8% to 64%) |
| rE(t) | bank flow TB | +0.143 | 2.1 | 0.008 | -23% (-79% to -8%) |
| dFS | bank flow TB | +0.091 | 1.9 | 0.004 | 27% (7% to 72%) |

A negative share means that adding the variable makes the VIX response larger.
For P1 a one-s.d. stock return (5.3%) moves the gap by 1.2 percentage points.

### Without 2008-09 to 2009-03 and 2020-03 to 2020-04

| test | outcome | coefficient | HAC t | p | share (90% interval) |
|---|---|---|---|---|---|
| P1 rE(t) | gap | +0.250 | 4.2 | 0.008 | -46% (-85% to -28%) |
| P1b TSMOM | gap | -0.132 | -1.2 | 0.95 | -4% (-15% to 1%) |
| F1 dFS | gap | -0.051 | -1.2 | 1.00 | -10% (-31% to 2%) |
| F1b dFS | TN | +0.009 | 1.2 | 1.00 | |
| F1b dNFCI | gap | +0.033 | 1.1 | 0.038 | 12% (-10% to 40%) |
| dFS | TB | -0.001 | 0.0 | 0.53 | 0% (-39% to 41%) |

### After clearing-house margin (2014-01 onward, dIM(t) and dIM(t - 1) included)

VIX response of the gap left after margin: 0.107. Share of it explained by
rE -10% (-47% to 6%); TSMOM 0% (-12% to 6%); dFS 18% (-21% to 39%; 138
months); dNFCI 18% (-18% to 63%).

## Reading (rules fixed in the plan)

- P1 rejects, but its share interval is below zero, so customer P&L is not the
  reason for the volatility response. It is a separate effect, of the sign
  expected if bank FCMs' customers are on balance long equity, and it holds
  without the crisis months.
- F1 rejects in the full sample, but its share interval includes zero, the
  effect disappears without the crisis months, and non-bank funds do not fall
  when funding tightens, which the funding-liquidity story requires. It is
  read as a crisis effect, not as a channel.
- The broad financial conditions index (secondary) explains part of the VIX
  response in the full sample, but not significantly outside the crises or
  after margin. It shares most of its variation with VIX (correlation 0.58),
  so it adds little beyond it.
- What remains: aggregate margin is a noisy measure of what bank FCMs'
  customers owe, and customers may deposit cash above requirements in
  volatile months. Neither can be separated with public data.

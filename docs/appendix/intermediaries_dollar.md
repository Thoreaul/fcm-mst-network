# Intermediary balance sheets and the dollar

Plan: [`analysis_plan_intermediaries_dollar.md`](../plans/analysis_plan_intermediaries_dollar.md) (hash in
`results/study/plan_sha256.txt`). Code: `scripts/08_channel_tests.py --test intermediaries_dollar`.

## Summary

Neither channel is supported.

- **Broker-dealer leverage (K1).** Quarterly, the gap does not move with
  broker-dealer deleveraging (-0.07, HAC t = -0.6, circular-shift p = 0.28),
  and adding leverage leaves the VIX coefficient unchanged (0.178 with and
  without). Without the crisis quarters the sign turns positive (+0.18,
  t = 1.3). Leverage changes are nearly uncorrelated with quarterly VIX
  changes (0.03).
- **Dollar and foreign-parent bank FCMs (K2).** Foreign-parent minus US-parent
  bank FCM growth does not respond to the broad dollar (-0.001, t = 0.0,
  p = 0.46; without crises +0.05, p = 0.61).

Holm over K1 and K2: 0.57 and 0.57.

## Results

| test | sample | coefficient sum | HAC t | one-sided p (< 0) | n |
|---|---|---|---|---|---|
| K1 dlog broker-dealer leverage | 2002Q2 to 2025Q3 | -0.068 | -0.60 | 0.28 | 94 quarters |
| K1 | without 2008Q3-2009Q1, 2020Q1-Q2 | +0.177 | 1.27 | 0.95 | 89 |
| K2 dUSD(t) + dUSD(t - 1) | 2006-02 to 2025-10 | -0.001 | 0.00 | 0.46 | 236 months |
| K2 | without crises | +0.050 | 0.18 | 0.61 | 227 |

dUSD correlates 0.37 with dVIX.

## Reading

The bank premium is not a proxy for intermediary balance-sheet stress (as
measured by broker-dealer leverage) and is not tied to dollar funding
conditions of foreign banks.

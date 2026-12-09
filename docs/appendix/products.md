# Results: product mix as a mechanism

Plan: [`analysis_plan_products.md`](analysis_plan_products.md) with amendment
P-1 (SHA-256 `e4ea73bd...9ec03`, amended `ec86bc00...4fe5b`, both sent in the
project chat before the run). Code: `scripts/run_products.py`.

The FIA file for this item holds a single month (February 2026 against
February 2025), so the factors come from CFTC Commitments of Traders
futures open interest: five financial benchmark contracts (Treasury bond, 2-,
5-, 10-year notes, E-mini S&P 500) and five commodity contracts (wheat, corn,
soybeans, natural gas, WTI). Sample 2006-07 .. 2026-09, 243 months.

## Calibration

Leave-one-shift-out size at 0.05: 4.5% for both tests (220 circular shifts).
A planted effect of 0.086 (half the plan's unit) added to the gap is detected
with p = 0.005.

## Tests

| test | statistic | null mean | p | Holm |
|---|---|---|---|---|
| PM1 gap on financial minus commodity open-interest growth (sum of lags 0, 1) | 0.098 | 0.001 | 0.10 | 0.20 |
| PM2 share of the VIX response explained by the product factor | -0.9% | 0.3% | 0.98 | 0.98 |

Neither test is significant. The VIX response of the gap is unchanged when
the product factor is added (0.180 without, 0.182 with), so the volatility
mechanism is not a product-mix effect at this level of aggregation.

## Exploratory (no claim)

* Entered separately, commodity open-interest growth moves the gap
  strongly downward (sum -0.37, lower-tail p = 0.005): when commodity
  futures activity rises, non-bank FCMs' customer funds grow faster than
  banks'. Financial open interest alone shows nothing (-0.05, p = 0.25
  lower tail). The pre-registered difference mixes the two and is diluted
  by the Treasury contracts (Treasury minus commodity: -0.03, p = 0.65),
  while E-mini minus commodity is positive (0.24, p = 0.005).
* The options share of financial open interest moves with the gap
  (0.61, two-sided p = 0.027).
* These patterns were not pre-registered; a test of commodity activity and
  non-bank funds would need its own plan, ideally on data not used here.
* FIA, February 2026, U.S. exchanges (context only): interest-rate futures
  13% of contract volume, equity futures 5%, energy, agriculture and metals
  futures 6% together; options, which include securities options cleared by
  the OCC, make up most of the rest.

## Reading

The bank / non-bank difference in the response to volatility is not
explained by the relative activity of financial and commodity futures. The
exploratory link between commodity activity and non-bank funds fits the
study's earlier finding that commodity hedgers' positions organise part of
the network (S1), but it is a lead for a new plan, not a result.

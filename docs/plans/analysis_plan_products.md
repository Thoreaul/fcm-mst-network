# Plan: product mix as a mechanism

Fixed before any statistic below is computed. Code: `scripts/run_products.py`.

## Data note

The FIA file supplied for this item (Global Volume and Open Interest,
February 2026) holds one month: February 2026 and February 2025 volume and
open interest by contract, with year-to-date totals. It cannot give a
monthly series, so it is not used for the tests. The product factors are
built instead from the CFTC Commitments of Traders reports already in the
study's inputs, which give weekly open interest for benchmark contracts
from 2006-06.

## Question

If bank FCMs mostly clear financial futures (rates, equity index) for
institutional clients and non-bank FCMs mostly clear commodity futures, the
bank / non-bank gap in customer-fund growth should move with the relative
growth of financial and commodity open interest, and part of its response to
volatility could be a product-mix effect.

## Factor

Monthly open interest is the last weekly report of each month, summed over a
fixed set of contracts present throughout 2006-06 .. 2026-09:

* financial: U.S. Treasury bond, 2-, 5- and 10-year notes (CBOT), E-mini
  S&P 500 (CME), futures and options combined (TFF report);
* commodity: wheat (SRW), corn, soybeans (CBOT), natural gas, WTI crude oil
  (NYMEX), futures and options combined (disaggregated report).

The product factor is F = change in log financial open interest minus change
in log commodity open interest. Outcome: the monthly bank minus non-bank gap
of segment O from the extended panel (`run_replication.gap_series`).

## Tests (family of 2, Holm)

* **PM1, product mix moves the gap.** Sum of the coefficients on F and its
  first lag in an OLS of the gap on F, F lagged, and an intercept. One-sided,
  upper (bank funds grow relatively when financial open interest grows
  relatively). Null: the study's circular shift of the regressor (all shifts
  of at least 12 months; `mechanism.circular_shift_sum`).
* **PM2, product mix explains part of the volatility response.** With b0 the
  sum of the coefficients on the change in log VIX and its first lag in an
  OLS of the gap on those two terms, and b1 the same sum when F and F lagged
  are added, the mediated share is 1 - b1 / b0. One-sided, upper. Null: the
  same share with F circularly shifted (shifts of at least 12 months).

Reading rule: Holm-adjusted p below 0.05; not added to the global
correction. Sample: months where all series exist (2006-07 .. 2026-09).

## Calibration

For each test, size is checked by treating each circular shift in turn as
the observed series against the remaining shifts (false-positive rate at
0.05). Power for PM1 is reported for a planted effect: the gap plus c times
F, with c equal to 0.5 and 1 times the standard deviation of the gap over the
standard deviation of F, divided by 4.

## Exploratory (no claim)

PM1 with financial and commodity growth entered separately; with Treasury
contracts only and E-mini only; options share of the financial contracts
(combined minus futures-only open interest, over combined) as a second
factor; the FIA snapshot's U.S. volume split by asset class, for context
only.

## What a result would and would not show

A positive PM1 says that the gap follows the relative activity of financial
and commodity futures, consistent with different client mixes. It does not
show which FCMs clear which products; the CFTC FCM reports do not break
customer funds down by product.

## Amendment P-1 (before any statistic was computed)

The stored commodity file (`disagg_commodities.csv`) is the futures-only
disaggregated report, not futures and options combined. So that both sides
are measured the same way, both factors use futures-only open interest: the
financial contracts from the TFF futures-only report, the commodity
contracts from the disaggregated futures-only report. The options-share
exploratory factor is unchanged (it needs the combined TFF report).

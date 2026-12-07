# Analysis plan, loop round 1: clearing-member add-ons and option exposure

Written before any regression below was run. Looked at beforehand: that the
CFTC Traders in Financial Futures (TFF) futures-and-options dataset (yw9f-hn96)
has the same fields as the futures-only dataset. No outcome was examined.

## Theory

1. **Procyclical risk management by intermediaries** (Adrian and Shin 2010):
   a VaR-constrained intermediary tightens terms when volatility rises.
   Clearing members can require client margin above the clearing-house
   minimum (CFTC staff report on March-April 2020, p. 11). If the largest
   bank-affiliated FCMs add more, or their clients pre-fund more, bank FCMs'
   customer funds rise faster than the margin the clearing houses require.
2. **Option value in account equity** (Bollen and Whaley 2004, net buying
   pressure): customer funds are net liquidating equity and include option
   values. Institutions that hold options gain or lose equity when volatility
   jumps without depositing anything.

## Tests (Newey-West 5 lags; circular shift; controls as stated)

* **L1a (confirmatory, one-sided > 0).** Excess over clearing-house margin at
  bank FCMs: y = log(1 + value-weighted growth of bank FCMs' customer funds)
  minus dIM5 (change in log customer futures margin at the five largest parent
  firms). Sum of dVIX(t), dVIX(t - 1) coefficients, 2014-01 to 2025-10;
  circular shift of dVIX. Repeated without 2020-03 and 2020-04.
* L1b (descriptive): the same for non-bank FCMs against the rest of the
  margin, and the bank-minus-nonbank difference of the two.
* **L2 (confirmatory, two-sided).** Option share of institutional exposure:
  OPT(t) = 1 - (gross futures positions) / (gross futures-and-options
  delta-adjusted positions) of asset managers plus leveraged funds in the
  E-mini S&P 500 and the 2-, 5-, 10-year note and Treasury bond contracts
  (last report of the month, 2006-06 onward), standardized. Gap on dVIX(t),
  dVIX(t - 1), OPT(t - 1) and the interactions dVIX(t) x OPT(t - 1),
  dVIX(t - 1) x OPT(t - 2); statistic = sum of the interactions; null by
  circular shift of OPT; p = 2 x the smaller one-sided p. Repeated without the
  crisis months (2008-09 to 2009-03, 2020-03 to 2020-04).

Holm over L1a and L2.

## Reading

* L1a rejects and keeps its sign without March-April 2020: bank FCMs' customer
  funds rise beyond clearing-house margin when volatility rises (add-ons or
  pre-funding; the two cannot be separated with public data).
* L2 rejects: the gap's volatility response depends on institutions' option
  holdings; its sign says whether they are net long volatility.

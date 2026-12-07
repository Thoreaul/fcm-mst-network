# Analysis plan: Treasury volatility and leveraged-fund positions

Written before any regression below was run. Looked at beforehand: the
coverage of the CFTC Traders in Financial Futures (TFF) series used below
(June 2006 onward; Ultra 10-year from March 2016, long-term bond from March
2010). No outcome was examined.

## Motivation

Margin at the five largest (bank-affiliated) clearing firms carries the
bank-minus-nonbank gap (`lit_channels_results.md`). Which products carry it?
Bank FCMs' financial clients are concentrated in equity-index, Treasury and
metals futures; hedge funds running the Treasury cash-futures basis trade
clear through prime-broker (bank) FCMs (Barth and Kahn 2025). Two predictions:

1. Treasury volatility, beyond equity volatility, widens the gap (margin on
   Treasury futures rises with rate volatility).
2. The gap's response to VIX is larger when leveraged funds hold more Treasury
   futures short positions (the short leg of the basis trade).

## Data

* TVOL(t): annualized standard deviation of daily changes in the 10-year
  yield (FRED DGS10) within month t; dTVOL = change in its log. dTVOLp = the
  residual of dTVOL on a constant and dVIX(t) over 2002-04 to 2025-10.
* LFS(t): leveraged funds' short positions in the 2-, 5- and 10-year notes,
  Treasury bond, long-term bond and Ultra 10-year futures (TFF, futures only,
  last report of the month), summed and divided by the open interest of those
  contracts; standardized over its sample (2006-06 onward).

## Tests (gap as outcome; Newey-West 5 lags; controls dVIX(t), dVIX(t - 1))

* **T1 (confirmatory, one-sided > 0).** Sum of the dTVOLp(t) and dTVOLp(t - 1)
  coefficients, 2002-04 to 2025-10; circular shift of dTVOLp.
* **T2 (confirmatory, one-sided > 0).** Coefficient sum of dVIX(t) x LFS(t - 1)
  and dVIX(t - 1) x LFS(t - 2), with LFS(t - 1) as a control, 2006-08 onward;
  null by circular shift of the LFS series.
* T1 and T2 repeated without 2008-09 to 2009-03 and 2020-03 to 2020-04, and T1
  on 2014 onward with dIM(t), dIM(t - 1).
* Descriptive: monthly log change of asset managers' plus leveraged funds'
  gross positions (long + short) in these contracts and the E-mini S&P 500,
  regressed on dVIX(t), dVIX(t - 1): do financial clients add or cut positions
  when volatility rises?

Holm over T1 and T2.

## Reading and stopping

* T1 supported: rejects after Holm and keeps its sign without the crisis
  months. Then the bank premium extends to rate volatility, consistent with
  the client-mix explanation.
* T2 supported: rejects after Holm and keeps its sign without the crisis months.
* If neither is supported, the remaining candidates in the literature review
  (client-level excess margin, clearing-member add-ons, affiliate-depository
  balances, parent credit quality by month) need non-public data, and the
  search stops with this batch.

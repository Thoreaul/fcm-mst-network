# Analysis plan: customer P&L and funding liquidity

Written before any regression below was run. Only the coverage of the FRED
series (first and last dates) was looked at.

## Why

Clearing-house margin explains most of the bank inflow after VIX shocks but
about a fifth of the bank-minus-nonbank gap outside March 2020
(`channels_results.md`). Two further channels are tested.

1. **Customer P&L.** Customer funds are account equity, including gains and
   losses on open positions. If bank FCMs' customers (hedge funds, trend
   followers, institutional hedgers) tend to gain in stress and non-bank
   customers to lose, the gap moves with same-month market returns, beyond the
   level of volatility.
2. **Funding liquidity** (Brunnermeier and Pedersen 2009). Customers of bank
   FCMs can draw on bank credit to meet margin calls; customers of non-bank
   FCMs liquidate. The gap widens, and non-bank funds fall, when short-term
   funding for financial firms tightens.

## Data (FRED; month-end values of daily or weekly series)

* rE(t): log change of the NASDAQ Composite (NASDAQCOM).
* TSMOM(t): a public-data proxy of trend-follower P&L (Moskowitz, Ooi and
  Pedersen 2012): the average over equity (rE), Treasuries (rT, as in C2), gold
  (log change of IR14270) and crude oil (log change of DCOILWTICO) of
  sign(sum of the previous 12 monthly returns) x return in month t.
* FS(t): 3-month AA financial commercial paper rate (DCPF3M) minus 3-month
  T-bill rate (DTB3), percentage points; dFS = monthly change.
* dNFCI: monthly change in the Chicago Fed National Financial Conditions Index
  (secondary).

## Tests

Outcomes: gap(t) and, secondary, TB(t) and TN(t) as before. Sample 2002-04 to
2025-10. Controls dVIX(t), dVIX(t - 1). Newey-West (5 lags); circular shift of
the regressor of interest (minimum shift 12).

* **P1 (confirmatory, two-sided).** Coefficient of rE(t) on the gap. The P&L
  channel predicts an effect beyond dVIX; its sign depends on whether bank
  customers are net short or long equity exposure, which is not known, so the
  test is two-sided (p = 2 x the smaller one-sided circular-shift p).
  rE(t - 1) is added as a check (P&L is contemporaneous).
* P1b. Coefficient of TSMOM(t) on the gap (one-sided, > 0).
* **F1 (confirmatory, one-sided).** Sum of the dFS(t) and dFS(t - 1)
  coefficients on the gap > 0.
* F1b. Same for TN (< 0) and with dNFCI in place of dFS.
* For each channel: share of the dVIX response explained, 1 - (dVIX sum with
  the channel) / (dVIX sum without), 90% moving-block bootstrap interval (block
  6, 2,000 draws); and the same on 2014-01 onward with dIM(t), dIM(t - 1) also
  included, as the share of the VIX response left after margin.
* All tests repeated without 2008-09 to 2009-03 and 2020-03 to 2020-04.

Holm correction over P1 and F1. Smallest effects detectable with 80% power
(2.8 HAC standard errors) reported.

## Reading rules

* A channel is supported if its confirmatory test rejects after Holm and the
  lower end of its share interval is above zero.
* rE and dVIX are strongly correlated (VIX is S&P 500 implied volatility), so a
  share for rE mainly measures overlap; for P&L the test of rE beyond dVIX
  (P1) carries the weight.
* Results without the crisis months are reported whatever they show, and a
  channel whose effect disappears there is described as a crisis effect.
* No channel rejects: the remaining gap is not explained by these public
  measures; reported as such.

# Analysis plan: why bank FCMs' customer funds respond to volatility

Written before any of the data below was downloaded. Only the outcome series
already used in `mechanism_results.md` (the bank-minus-nonbank growth gap and
the dollar flows of `quality_results.md`) are reused.

## Candidate channels

1. **Margin.** Volatility raises initial and variation margin; customers of
   bank FCMs (concentrated in equity-index, rate and precious-metal futures)
   post more cash. Predicts: the gap moves with clearing-house initial margin,
   and controlling for margin removes much of the VIX response.
2. **Excess cash.** Customers park cash above requirements at bank FCMs in
   stress. Predicts: the VIX response survives the margin control.
3. **Valuation.** Account equity includes Treasury collateral and option values,
   which rise in stress without new deposits. Predicts: the gap moves with
   same-month Treasury returns, with no lag.

## Data (public)

* CFTC Cleared Margin Reports: month-end initial margin requirements at the
  reporting clearing organizations, December 2013 onward. Series used: customer
  initial margin for futures if the file separates it, otherwise total futures
  initial margin (the choice is recorded before any regression is run).
  dIM(t) = change in its log.
* FRED DGS10 (10-year Treasury yield, month-end). Treasury return proxy
  rT(t) = -8 x change in the yield (in decimals), duration 8.
* World Bank monthly commodity prices: gold, log change rG(t) (descriptive).
* CFTC Bank Participation Report: banks' share of open interest
  ((long + short) / (2 x open interest)) in gold (COMEX), E-mini S&P 500,
  10-year T-note and WTI crude, first report of each January (descriptive).

## Tests

Outcomes: gap(t) (as in M1) and TB(t) (as in Q1). Inference: Newey-West (5 lags)
and a circular-shift null of the regressor of interest (minimum shift 12), as
in M1.

* **C1a (confirmatory).** On 2014-01 onward, regress gap(t) on dIM(t),
  dIM(t - 1), dVIX(t), dVIX(t - 1). Margin channel: sum of the dIM coefficients
  > 0 (circular shift of dIM, one-sided).
* C1b. Share of the VIX response mediated: 1 - (dVIX sum with dIM) / (dVIX sum
  without dIM), same sample; 90% interval from a moving-block bootstrap of months
  (block 6, 2,000 draws). Also reported: dIM on dVIX (first stage).
* **C2a (confirmatory).** On 2002-04 onward, regress gap(t) on rT(t), dVIX(t),
  dVIX(t - 1). Valuation channel: coefficient of rT(t) > 0 (circular shift of
  rT, one-sided). Lagged rT(t - 1) is added as a check; the valuation channel
  predicts it is near zero.
* C2b. rG(t) added to C2a (descriptive, two-sided).
* C3. Bank open-interest shares by contract and year (descriptive). The margin
  channel explains the gold-but-not-oil pattern only if banks' shares are higher
  in gold and equity-index futures than in crude oil.
* All of C1 and C2 repeated with TB(t) as the outcome (descriptive).

Holm correction over C1a and C2a. The smallest effects detectable at 80% power
(2.8 HAC standard errors) are reported for both.

## Reading rules (fixed in advance)

* Margin channel supported: C1a rejects and the lower end of the C1b interval
  is above 0.
* Excess-cash channel favoured: C1a rejects but the dVIX sum with dIM stays
  significant (HAC p < 0.05) and C1b's interval includes 0.
* Valuation channel supported: C2a rejects and rT(t - 1) is not significant.
* None rejects: no channel is identified with these data; reported as such.
* The Cleared Margin Reports cover about 140 months, so C1 has less power than
  the earlier tests; a non-rejection there is weak evidence.

# Analysis plan: literature-based channels for the unexplained gap

Written before any regression below was run. Looked at beforehand: the list of
workbook fields, FRED coverage of the H.8 deposit series, and the summary
statistics of the Cleared Margin Report column "Top5 % Futures" (0.52 to 0.60).
No outcome was examined.

## Motivation

Aggregate customer futures margin explains most of the bank inflow after VIX
shocks but about a fifth of the bank-minus-nonbank gap outside March 2020
(`channels_results.md`); customer P&L and funding stress do not explain the
rest (`pnl_funding_results.md`). A literature search ranked the candidates
below by theoretical support and testability with public data.

## Tests

Inference as before: Newey-West (5 lags), circular shift of the regressor of
interest (minimum shift 12), moving-block bootstrap (block 6, 2,000 draws) for
shares of the VIX response. Controls dVIX(t), dVIX(t - 1).

### R1 (confirmatory). Margin concentrated at the largest clearing firms

Client margin is concentrated at a few bank-affiliated clearing firms (FSB
2018; CFTC staff report on March-April 2020). Split customer futures initial
margin into the part at the five largest parent firms,
IM5 = customer futures IM x "Top5 % Futures", and the rest, IMr. On 2014-01 to
2025-10, regress the gap on dIM5(t), dIM5(t - 1), dIMr(t), dIMr(t - 1) and dVIX.

* R1a: sum of the dIM5 coefficients > 0 (circular shift of dIM5).
* R1b (reported with R1a): share of the gap's VIX response explained by
  (dIM5, dIMr) versus by aggregate dIM. Mechanism supported if R1a rejects and
  the split explains a larger share than aggregate dIM, with the lower end of
  its interval above zero.
* First stage, descriptive: change in the top-5 share on dVIX.
* Repeated without 2020-03 and 2020-04.

### R2 (descriptive). Where the gap is: customer equity or the FCM's own buffer

The outcome so far ("Customers' Seg Required 4d(a)(2)") is customer equity.
The FCM's own buffer is "Excess/Deficient Funds in Seg" (residual interest).
Monthly dollar change of bank and non-bank residual interest, each divided by
the combined customer funds of the included FCMs in the previous month;
responses to dVIX(t) + dVIX(t - 1). Also the bank-minus-nonbank growth gap of
Part 30 funds ("Customer Amount Pt. 30 Required").

### R3 (confirmatory). Safe-haven deposit inflows to large banks

Banks receive deposit inflows when market liquidity dries up (Gatev and
Strahan 2006). dDep = monthly log change of deposits at large domestically
chartered commercial banks (FRED DPSLCBW027SBOG, weekly, month-end value).
Gap on dDep(t), dDep(t - 1) and dVIX, 2002-04 onward.

* R3: sum of the dDep coefficients > 0 (circular shift of dDep); share of the
  VIX response explained; repeated on 2014 onward with dIM, and without crisis
  months.

### R4 (confirmatory). Capacity rationing at non-bank FCMs

Non-bank FCMs hold much less capital per dollar of customer funds (Chicago Fed
Letter 507). If they ration, non-bank FCMs with more capital per dollar of
customer funds take in more after VIX shocks. Among non-bank FCMs only:
capacity = FCM mean of log(adjusted net capital / customer segregated funds
required). FCM-month panel with FCM and month fixed effects, outcome as in M1;
capacity x dVIX, with controls bd, foreign and size interacted with dVIX.
Permutation of capacity across non-bank FCMs within broker-dealer x foreign x
size strata (999 permutations), one-sided > 0.

### R5 (descriptive). Quarter-end balance sheets of foreign-parent bank FCMs

Foreign banks shrink balance sheets at quarter-ends (Du, Tepper and Verdelhan
2018). Mean value-weighted growth of foreign-parent bank FCMs minus US-parent
bank FCMs in quarter-end months (March, June, September, December) versus other
months, with a HAC t; and the same gap's dVIX response in quarter-end versus
other months.

### SLR window (descriptive)

Bank-minus-nonbank gap's dVIX response during the temporary SLR exclusion
(2020-04 to 2021-03) versus all other months, with and without 2020-04.
Twelve months only; reported for completeness.

## Multiplicity and reading

Holm correction over R1a, R3 and R4. R2, R5 and the SLR window are descriptive.
Every result is reported. The search stops with this batch: mechanisms that
need non-public data (customer-level excess margin, affiliate-depository
balances, parent leverage headroom by month) are listed as open, not tested by
proxy after proxy.

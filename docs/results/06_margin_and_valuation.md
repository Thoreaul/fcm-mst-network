# Why bank FCMs' customer funds respond to volatility: margin and valuation

## Summary

- **Margin (supported).** Bank FCMs' customer funds rise when customer initial
  margin at the clearing houses rises, and margin changes account for most of
  the bank inflow after VIX shocks (81%; 64-67% without March 2020). They
  account for a smaller part of the bank-minus-nonbank gap: 48% with 2020,
  17-19% without it.
- **Valuation (not supported).** The gap does not move with Treasury returns,
  and Treasury returns leave the VIX response unchanged.
- **Unexplained.** Most of the gap's VIX response outside 2020 is not
  accounted for by aggregate margin. Aggregate margin is a noisy measure of the
  margin owed by bank FCMs' customers, which biases the mediated share down;
  excess cash deposits are the other candidate. Public data cannot separate
  the two. Customer P&L and funding liquidity were tested next and do not
  account for it ([`pnl_funding_results.md`](../appendix/pnl_funding.md)).
- Banks hold about twice the share of gold as of crude-oil open interest,
  which fits the response to gold but not oil volatility.

Plan: [`analysis_plan_margin_valuation.md`](../plans/analysis_plan_margin_valuation.md), written before
any of the data below was downloaded (hash in `results/study/plan_sha256.txt`).
Code: `src/fcm_network/mechanism/channels.py`, `scripts/06_margin_and_valuation.py`; tests:
`tests/test_channels.py`.

## Deviations from the plan (data access)

* Gold: the World Bank commodity price files could not be reached from the
  analysis environment. The BLS import price index for nonmonetary gold
  (FRED IR14270, monthly) is used instead. Gold enters only the descriptive
  test C2b.
* Bank Participation Report: the January reports are online at the CFTC's
  standard addresses for 2023 to 2026 only; earlier years return "not found".
  C3 covers these four years.
* Cleared Margin Reports: the CFTC site refuses scripted downloads; the file
  (data to October 2026) was downloaded in a browser and passed on. The file
  separates customer from house margin, so the planned series is used:
  customer initial margin for futures, month-end, December 2013 onward. This
  choice, and a check that the series has no level break when Eurex was added
  in January 2020, were made before any regression.

## C2. Valuation channel (Treasury collateral)

Treasury return proxy rT(t) = -8 x change in the month-end 10-year yield
(FRED DGS10; s.d. 0.021, correlation with dVIX 0.18). Regressions on 2002-04 to
2025-10 (282 months) with dVIX(t) and dVIX(t - 1); Newey-West errors (5 lags);
circular shift of rT.

| outcome | rT(t) coefficient | HAC t | circular-shift p (> 0) | rT(t - 1) | dVIX sum without / with rT |
|---|---|---|---|---|---|
| gap, **C2a** | -0.058 | -0.37 | **0.68** | +0.043 (p = 0.74) | 0.181 / 0.183 |
| TB | +0.130 | 1.23 | 0.11 | -0.028 (p = 0.83) | 0.121 / 0.117 |

Gold return (C2b, IR14270): -0.040 (p = 0.57) for the gap, -0.001 (p = 0.99)
for TB.

Reading: the valuation channel is not supported. The gap does not move with
same-month Treasury returns, and adding them leaves the VIX response unchanged.
With 80% power the test would have detected a coefficient of 0.43, i.e. a gap
response of 0.009 to a one-s.d. Treasury return, against 0.032 for a one-s.d.
VIX shock: a valuation effect a third of the VIX effect or larger is unlikely.

## C3. Where banks hold futures (descriptive)

Banks' share of open interest, (long + short) / (2 x open interest), U.S. and
non-U.S. banks together, first report of January (percent):

| contract | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|
| COMEX gold | 22.4 | 20.4 | 24.6 | 31.0 |
| COMEX silver | 27.6 | 27.7 | 28.4 | 29.9 |
| NYMEX WTI crude | 11.2 | 11.7 | 11.5 | 11.1 |
| CME E-mini S&P 500 | 5.8 | 11.1 | 11.7 | 9.8 |
| CBOT 10-year note | 1.9 | 2.6 | 2.8 | 3.9 |
| NYMEX natural gas | 7.1 | 6.1 | 7.1 | 7.3 |
| CBOT corn | 6.3 | 4.7 | 7.5 | 8.2 |

Reading: banks are about twice as present in precious metals as in crude oil,
which fits the response to gold but not oil volatility. They are not more
present in equity-index futures than in crude, so their own positions do not
explain the equity (VIX) response. The report counts banks' own positions as
traders, not the positions of bank FCMs' customers, so this is indirect.

## C1. Margin channel

Customer futures initial margin, change in log dIM (s.d. 0.051); 2014-01 to
2025-10 (141 months). Regressions on dIM(t), dIM(t - 1), dVIX(t), dVIX(t - 1);
Newey-West errors (5 lags); circular shift of dIM (119 shifts, so the smallest
attainable p-value is 0.0083). First stage: dIM on dVIX, sum 0.19 (HAC t 2.2).

| outcome | dIM sum | HAC t | circular-shift p (> 0) | dVIX sum without / with dIM | share mediated (90% interval) |
|---|---|---|---|---|---|
| gap, **C1a / C1b** | +0.50 | 3.4 | **0.008** | 0.204 / 0.107 | **48% (5% to 72%)** |
| TB | +0.80 | 5.8 | 0.008 | 0.188 / 0.036 | 81% (51% to 95%) |

With dIM in the regression the dVIX sum for the gap is still 0.107 (HAC
t = 4.0, p < 0.001).

Confirmatory tests (Holm over two): C1a p = 0.008 (Holm 0.017); C2a p = 0.68
(Holm 0.68).

By the reading rules of the plan, the margin channel is supported: C1a rejects
and the lower end of the C1b interval is above zero. The VIX response that
remains is also significant, so margin is part, not all, of the explanation.

### Robustness (not in the plan; added because March 2020 is extreme)

In March 2020 customer futures margin rose by 47% in log terms, nine standard
deviations of dIM.

| sample | outcome | dIM sum | HAC t | circular-shift p | share mediated (90% interval) |
|---|---|---|---|---|---|
| without 2020-03 and 2020-04 | gap | +0.27 | 2.0 | 0.008 | 17% (3% to 36%) |
| | TB | +0.51 | 7.2 | 0.008 | 67% (46% to 97%) |
| also without 2022-03 | gap | +0.33 | 2.8 | 0.008 | 19% (5% to 39%) |
| | TB | +0.48 | 6.6 | 0.008 | 64% (43% to 94%) |

Leaving out one calendar year at a time, the gap's dIM sum ranges from 0.46 to
0.59 (HAC t 3.0 to 4.8), except without 2020: 0.22 (t 1.6).

Reading: bank FCMs' customer funds track clearing-house margin in every
subsample, and margin explains most of their inflow after VIX shocks. The
bank-minus-nonbank gap also tracks margin, but outside March 2020 margin
explains only about a fifth of the gap's VIX response.

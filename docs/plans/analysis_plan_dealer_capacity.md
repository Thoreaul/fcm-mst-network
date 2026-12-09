# Plan: dealer balance-sheet capacity and the bank FCMs' volatility response (dealer capacity study)

Fixed before any statistic below is computed. Code:
`scripts/run_dealer_capacity.py`. Before writing it, only the coverage of
the new series was looked at (first and last month of each).

## Question

Bank FCMs gain more customer funds than non-bank FCMs when volatility rises
(the study's mechanism result). If this rests on the balance-sheet capacity
of the bank groups, the bank FCMs' extra response should be weaker when the
dealers' balance sheets are already full or funding markets are tight. Both
states are measured from public aggregate data:

* S1, dealer inventory: the primary dealers' net positions in U.S. Treasury
  securities (New York Fed primary dealer statistics, series PDPOSGST-TOT,
  weekly, from 2013-04), monthly mean, lagged one month;
* S2, repo tightness: SOFR minus the effective federal funds rate (New York
  Fed reference rates via the OFR, daily, SOFR from 2018-04), monthly mean
  in basis points, lagged one month.

Each state is standardised over the months it is used.

## Data

The study's firm-month panel (`run_volatility_response.load_inputs` on the
extended workbook): outcome the winsorised log growth of an FCM's customer
segregated funds, the change in log VIX, controls broker-dealer, foreign
parent and size, modal bank label. DC1 uses 2013-05 .. 2026-09, DC2
2018-05 .. 2026-09.

## Tests (family of 2, Holm)

The firm-month design of the mechanism study (`mechanism.build_design`),
with three regressors: the change in log VIX, the state S, and their
product. Firm and month fixed effects; controls interacted with each
regressor. Focal coefficient: bank times (change in log VIX times S). p:
999 permutations of the bank label within strata (`mechanism.permutation_test`).
Both one-sided, lower tail (a weaker bank response when the state is high).

* **DC1.** S = S1.
* **DC2.** S = S2.

Reading rule: Holm-adjusted p below 0.05. Not added to the global
correction.

## Calibration (before the tests)

As in the own-funds study: 100 placebo bank labels permuted within the same
strata, each tested with 199 permutations; false-positive rate at 0.05 (one
sided) reported; above 0.08 the test is invalid and not read. Power: an
effect planted on the placebo label, bank FCMs' outcome plus c times the
product regressor, with c set so that one standard deviation of the product
moves the outcome by -0.1 and -0.25 of its standard deviation.

## Exploratory (no claim)

* DC1 and DC2 with the state measured in the same month.
* S3: the primary dealers' gross Treasury repo plus reverse repo financing
  (PDSORA-UTSETTOT plus PDSIRRA-UTSETTOT), lagged, in place of S1.
* The bank minus non-bank aggregate growth gap regressed on the change in
  log VIX, S and their product (HAC standard errors).

## What a result would and would not show

A weaker bank response when dealers' balance sheets are full would tie the
bank difference to the capacity of the bank groups at the time of the
shock. No interaction, with adequate power, would add a fourth result
against a capacity channel. The states are aggregate and partly driven by
the same shocks as VIX; lagging them makes them predetermined, not
exogenous.

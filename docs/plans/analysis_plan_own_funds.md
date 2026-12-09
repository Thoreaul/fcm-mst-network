# Plan: FCMs' own funds in customer accounts (own-funds study)

Fixed before any statistic below is computed. Code: `scripts/run_own_funds.py`.
Before writing it, only the coverage of the new columns was looked at
(number of FCMs reporting each column by year and bank label).

## Question

Every FCM keeps some of its own money in the customer segregated accounts:
the excess of the assets held in segregation over the amount it must
segregate. If bank FCMs differ because their parents give them more
balance-sheet capacity (the channel the SLR test could not detect at the
parent level), the difference should show at the FCM itself:

* BF1: when volatility rises, bank FCMs raise their own buffer relative to
  what they owe customers more (or cut it less) than non-bank FCMs;
* BF2: when the amount owed to customers rises, bank FCMs top up their own
  funds more than non-bank FCMs (pre-funding of customer margin).

## Data

Columns "Customers' Assets in Seg", "Customers' Seg Required 4d(a)(2)" and
"Excess/Deficient Funds in Seg" of the CFTC monthly FCM reports, in the
extended workbook (reported from late 2011; the sample starts 2012-01 and
ends 2026-09). Successions are linked as in the panel; months that the panel
masks after a merger are dropped. Coverage: 20 to 31 bank and 26 to 47
non-bank FCMs per year.

For FCM i in month t, with R the required amount and E the excess (both in
dollars), only consecutive months with R above zero in both:

* y1 = E(t) / R(t) - E(t-1) / R(t-1), the change in the buffer ratio;
* y2 = (E(t) - E(t-1)) / R(t-1), the change in own funds scaled by what was
  owed a month earlier;
* g = R(t) / R(t-1) - 1, growth of the amount owed.

Outcomes are winsorised at the pooled 1st and 99th percentiles.

## Tests (family of 2, Holm)

The study's firm-month design (`mechanism.build_design`): firm and month
fixed effects, controls broker-dealer, foreign parent and size (standardised
log share of the previous month), each interacted with the regressor; the
focal coefficient is bank times the regressor; p from 999 permutations of
the modal bank label within strata of size tercile, broker-dealer and
foreign parent (`mechanism.permutation_test`). Both tests two-sided (2 times
the smaller one-sided p, at most 1).

* **BF1.** Outcome y1, regressor the change in log VIX.
* **BF2.** Outcome y2, regressor g.

Reading rule: Holm-adjusted p below 0.05. Not added to the global
correction.

## Calibration (before the tests)

For each test, 100 placebo labels drawn by permuting the bank label within
the same strata, each tested with 199 permutations; false-positive rate at
0.05 reported. A test above 0.08 is invalid and not read. Power: 100 draws
of the outcome with a planted effect, bank FCMs' outcome plus c times the
regressor, with c set so that one standard deviation of the regressor moves
the outcome by 0.1 and 0.25 of its standard deviation; rejection rate at
0.05 reported.

## Exploratory (no claim)

BF1 with the first lag of VIX added (sum of lags 0 and 1); BF1 and BF2 from
2014 with the target residual interest as a control; the cleared-swaps
segregation layer, which from 2014 is held almost only by bank FCMs (12 to
17 bank and 0 to 2 non-bank FCMs per 36-month window), so no bank /
non-bank comparison is possible there: its aggregate growth on the change in
log VIX (sum of lags 0 and 1, circular-shift p), and, for bank FCMs that
report both layers, the mean within-FCM correlation of swaps-layer and
futures-layer growth.

## What a result would and would not show

A bank difference in BF1 or BF2 would locate part of the bank behaviour in
the FCM's own funding of customer accounts, a capacity channel. No
difference, with the calibration showing adequate power, would say that
the bank difference lives in customer funds themselves, not in how the FCM
funds them.

# Plan: the 2014 residual interest rule (residual interest study)

Fixed before any statistic below is computed. Code:
`scripts/run_residual_interest.py`. Before writing it, only the rule's
dates and the coverage of the data were looked at (number of FCMs reporting
in each window by bank label; first month with a target residual interest
reported).

## The rule

CFTC Regulation 1.22, amended in the customer protection rule published in
November 2013, requires each FCM to hold its own funds (residual interest)
in the customer segregated accounts at least equal to the sum of its
customers' margin deficits, so that no customer's margin call is covered
with another customer's money. The first compliance deadline, 6:00 p.m.
Eastern Time on the settlement date, applied from 14 November 2014 (79 FR
68148; 80 FR 15507). The rule raises the cost of carrying customers who
meet margin calls late, and the cost is larger for an FCM with less own
capital at hand.

## Question

If bank FCMs differ from non-bank FCMs through capacity (own or parent
funds available to pre-fund customer margin), a rule that forces
pre-funding should separate them:

* RI1: from before the rule to after it, the buffer of own funds in the
  customer accounts (relative to what is owed to customers) changes
  differently at bank and non-bank FCMs (two-sided: a constrained FCM may
  raise its buffer to comply, or shed customers who need it);
* RI2: customer funds move toward bank FCMs after the compliance date
  (one-sided: bank minus non-bank growth of customer segregated funds is
  higher after the date than before).

## Data

Extended workbook, successions linked, merger-masked months dropped (as in
the own-funds study). Buffer ratio b = E / R per FCM-month, where E is
"Excess/Deficient Funds in Seg" and R "Customers' Seg Required 4d(a)(2)",
R above zero, winsorised at the pooled 1st and 99th percentiles.

Windows: before = 2012-01 .. 2013-10 (before the final rule was published);
after = 2014-11 .. 2016-10 (the first two compliance years); the year in
between is left out of RI1. Coverage: 55 FCMs report at least 6 months in
both windows, 27 of them bank FCMs (modal label).

## Tests (family of 2, Holm)

* **RI1.** For each FCM with at least 6 months in each window, D = mean b
  after minus mean b before. Statistic: mean D of bank FCMs minus mean D of
  non-bank FCMs. p: 9,999 permutations of the bank label within strata
  (tercile of mean log share in the before window, modal broker-dealer,
  modal foreign parent; strata with one FCM are left fixed); two-sided.
* **RI2.** Monthly value-weighted bank minus non-bank growth of customer
  segregated funds (`slr.segment_gap`, segment O), residualised on the
  change in log VIX and its first lag, with the tested window left out of
  the fit (`slr.residuals_without`). Statistic: sum of the residual gap over
  the 12 months from 2014-11 minus the sum over the 12 months before
  (`slr.after_minus_before`, k = 12). p: upper tail against the same
  statistic at every placebo pivot from 2002 to 2026 whose 24-month window
  does not overlap 2013-11 .. 2015-10.

Reading rule: Holm-adjusted p below 0.05. Not added to the global
correction.

## Calibration (before the tests)

* RI1: the label permutation is exact under the null of no bank
  difference. Power: 200 draws of a planted bank shift in D equal to 0.5
  and 1.0 standard deviation of D, each tested with 999 permutations;
  rejection rate at 0.05 reported.
* RI2: leave-one-out size of the placebo distribution at 0.05 and power for
  shifts of 1, 2 and 3 placebo standard deviations (`slr.loo_size`,
  `slr.loo_power`). A size above 0.08 makes RI2 invalid and it is not read.

## Exploratory (no claim)

* RI1 with the before window ending at 2014-10 (the announcement year
  included in the before window).
* RI2 with the pivot at 2013-11 (publication of the final rule) and with
  k = 6 and k = 24.
* Mean buffer ratio of bank and non-bank FCMs by quarter, 2012 to 2017.
* The first target residual interest reported (2014), relative to R, by
  bank label.

## What a result would and would not show

A bank difference in RI1 or a move of customer funds toward bank FCMs in
RI2 would show that the bank / non-bank difference responds to a cost of
pre-funding customer margin, which is a capacity channel. No difference,
with adequate power, would add to the SLR and own-funds results against a
capacity explanation. Other parts of the November 2013 rule (risk
management programmes, daily reporting, disclosure documents) took effect
around the same time, so RI2 cannot attribute a move to the residual
interest requirement alone.

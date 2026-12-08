# Plan: the 2020-21 SLR exclusion as a natural experiment

Fixed before any statistic below is computed. Code: `scripts/run_slr.py`.

## Question

From April 2020 to March 2021 the Federal Reserve let bank holding companies
leave U.S. Treasuries and reserves at Federal Reserve Banks out of the
supplementary leverage ratio (SLR). Customer funds held by a bank FCM sit on
its parent's balance sheet, largely as Treasuries and cash at the Fed, so the
exclusion lowered the leverage cost of holding them for bank FCMs only. If
balance-sheet cost is part of why bank and non-bank FCMs differ, bank FCMs'
customer funds should grow faster than non-bank FCMs' while the exclusion
was in force, and slower after it expired.

## Outcome

The monthly bank minus non-bank growth gap in customer segregated funds
(segment O; `run_replication.gap_series`, firms with the same bank label in
consecutive months), from the extended panel. Its sum over a window is the
change in the log ratio of bank to non-bank funds among continuing firms.

To separate the exclusion from the market shocks of the same months, the gap
is residualised on the study's mechanism factors: change in log VIX and its
first lag, change in log customer futures initial margin at the largest
clearing firms (`dIM5`) and its first lag, with an intercept. The model is
fitted by OLS on every month with all regressors available, except the
12 months of the window being tested (leave-window-out), so that an event
window and a placebo window are treated the same way.

## Tests (family of 2, Holm)

Windows of 6 months, chosen to keep March 2020 and March 2022 (the COVID and
nickel margin shocks) out of the expiry test.

* **SL1, expiry** (primary). Sum of residual gaps over 2020-10..2021-03 minus
  the sum over 2021-04..2021-09 (pivot 2021-04). Expected positive.
* **SL2, onset.** Sum over 2020-04..2020-09 minus the sum over
  2019-10..2020-03 (pivot 2020-04). Expected positive. The pre-period
  contains March 2020, so this test is weaker by design.

Null: the same statistic at every placebo pivot month whose 12-month span
lies inside the residual model's sample and does not overlap 2019-10..2021-09;
each placebo refits the model without its own 12 months. One-sided p is
(1 + number of placebo values at or above the observed) / (number of
placebos + 1). A test supports an SLR effect if its Holm-adjusted p is below
0.05. This family is not added to the global correction; it is reported with
its own Holm adjustment, as the replication family is.

## Calibration and power (before reading SL1 and SL2)

* Size: placebo pivots are themselves the null, so for each placebo the same
  p is computed against the other placebos (leave-one-out); the false-positive
  rate at 0.05 is reported.
* Power: a step of size delta (log points, added to the residual gap spread
  evenly over the 6 months before each placebo pivot) is injected, for delta
  equal to 1, 2 and 3 placebo standard deviations of the statistic; power is
  the share of placebos detected at 0.05 against the remaining placebos.
* The placebo standard deviation is also reported in log points, to say how
  large a change in the bank / non-bank ratio the design could have seen.

## Exploratory (no claim)

Raw (unresidualised) gaps for SL1 and SL2; windows of 3 and 12 months; the
same contrasts in segment S (foreign futures), where the balance-sheet
argument applies the same way; the cumulative residual gap path from 2019-01
to 2022-06 for a figure.

## What a result would and would not show

A positive SL1 would say that bank FCMs' relative growth slowed when the
exclusion ended, beyond what volatility and margin explain. It would not
identify the SLR as the cause: other changes in the same months (the end of
the Fed's emergency facilities, falling volatility) are not controlled for
except through the factors. A null result with low power says the design
cannot detect an effect of the size the placebo spread allows, not that there
is none.

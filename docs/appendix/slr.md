# Results: the 2020-21 SLR exclusion

Plan: [`analysis_plan_slr.md`](../plans/analysis_plan_slr.md) (SHA-256 `87a987f8...8715`,
recorded at 2026-12-08 21:53 UTC, before the run). Code:
`scripts/appendix/slr.py`, `src/fcm_network/appendix/slr.py`. Outcome: the bank minus
non-bank growth gap in customer segregated funds, residualised on VIX and
top-five clearing margin (and their lags) with each tested window left out of
the fit. Sample with all regressors: 2014-02 .. 2026-09 (152 months).

## Calibration (placebos only, computed before the tests)

106 placebo pivots (2014-08 .. 2026-04, none overlapping 2019-10 .. 2021-09).
The 6-month after-minus-before contrast has a placebo standard deviation of
0.114 log points. Leave-one-out size at 0.05: 4.7%. Power at 0.05:

| injected change in the bank / non-bank ratio | SL1 (expiry) | SL2 (onset) |
|---|---|---|
| 1 sd (about 11%) | 0.32 | 0.17 |
| 2 sd (about 23%) | 0.70 | 0.55 |
| 3 sd (about 34%) | 0.92 | 0.91 |

## Tests

| test | prediction | statistic (log points) | p | Holm |
|---|---|---|---|---|
| SL1 expiry, pivot 2021-04 | before minus after > 0 | 0.015 | 0.44 | 0.88 |
| SL2 onset, pivot 2020-04 | after minus before > 0 | -0.421 | 1.00 | 1.00 |

Neither test supports an SLR effect. SL1 shows no change in relative growth
when the exclusion ended. SL2 points the opposite way from the prediction,
and far outside the placebo range: bank FCMs' funds fell by about 0.42 log
points relative to non-banks in the six months after the exclusion began,
compared with the six months before.

## Exploratory (no claim)

* The cumulative residual gap rises by about 0.24 log points from 2020-01 to
  2020-04 (the March 2020 inflow into bank FCMs that VIX and margin do not
  fully explain), then falls steadily through the exclusion and after its
  expiry, with no visible break in April 2021. SL2's negative value is this
  unwinding of the March 2020 inflow, which sits in its pre-period.
* Raw gaps: SL1 -0.024 (p = 0.55), SL2 -0.63 (p = 1.0).
* 3-month windows: SL1 p = 0.54. 12-month windows: SL1 0.29 (p = 0.024),
  but the after-window then contains March 2022, the nickel and energy
  margin shock that the 6-month design was chosen to avoid.
* Foreign-futures segment (S): SL1 p = 0.49, SL2 p = 0.59.

## Reading

With the expiry design able to detect a relative change of about 23% with
70% power, the data show no change at expiry and a relative decline of bank
funds during the exclusion. A balance-sheet-cost channel strong enough to
move customer funds between bank and non-bank FCMs is not seen. This is
consistent with the study's main finding that the bank / non-bank difference
follows volatility and clearing margin rather than the cost of the parent's
balance sheet; it does not rule out smaller effects, or effects on
quantities the CFTC reports do not measure (such as the parent's other
client clearing).

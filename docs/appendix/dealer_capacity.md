# Results: dealer balance-sheet capacity and the bank FCMs' volatility response

Plan: [`analysis_plan_dealer_capacity.md`](analysis_plan_dealer_capacity.md)
(SHA-256 `fc84f358...abb7`, sent in the project chat at 2026-12-08 23:53
UTC, before the run). Code: `scripts/run_dealer_capacity.py`. States from
the New York Fed primary dealer statistics (net Treasury positions, from
2013-04) and reference rates via the OFR (SOFR minus the effective federal
funds rate, from 2018-04), monthly means, lagged one month, standardised.

## Calibration (computed before the tests)

100 placebo bank labels, each tested with 199 permutations (lower tail):

| test | false-positive rate at 0.05 | power, -0.10 sd | power, -0.25 sd | valid |
|---|---|---|---|---|
| DC1 dealer net Treasury positions | 0.05 | 0.88 | 1.00 | yes |
| DC2 SOFR minus fed funds | 0.04 | 0.81 | 1.00 | yes |

Both tests are valid and detect a weakening of the bank response of 0.1
standard deviation per standard deviation of the interaction with high
probability.

## Tests (family of 2, Holm; one-sided, lower tail)

| test | months | FCMs (bank) | coefficient | in sd units | p (lower) | Holm |
|---|---|---|---|---|---|---|
| DC1 | 2013-05 .. 2026-09 | 85 (36) | 0.060 | +0.07 | 0.98 | 1.00 |
| DC2 | 2018-05 .. 2026-09 | 64 (28) | 0.062 | +0.06 | 0.91 | 1.00 |

Neither test supports the prediction. Both interactions have the opposite
sign: the bank FCMs' extra response to volatility is, if anything, larger
when dealers hold more Treasuries or repo is tighter. For DC1 the upper
tail p is 0.019 and for DC2 0.091; these were not the pre-registered
direction and are not claims.

## Exploratory (no claim)

* States in the same month: DC1 0.071 (upper p = 0.03), DC2 0.026 (upper p
  = 0.48).
* Dealers' gross Treasury repo plus reverse repo, lagged: 0.008 (upper p =
  0.21).
* Aggregate bank minus non-bank growth gap on the change in log VIX, the
  state and their product (HAC): DC1 0.017 (t = 0.80, 161 months); DC2
  -0.017 (t = -0.48, 101 months).

## Reading

With power above 0.8 to detect a modest weakening, the bank FCMs' extra
response to volatility does not weaken when dealer balance sheets are
full or repo is tight. This is the fourth test of a capacity channel
(after the SLR exclusion, FCM own funds and the 2014 residual interest
rule) to find nothing, and the first with high power against small
effects. The opposite-sign estimates fit a flight-to-safety reading better
than a capacity one: in strained funding conditions customers move more to
bank FCMs, not less. That reading is not tested here.

# Results: FCMs' own funds in customer accounts

Plan: [`analysis_plan_own_funds.md`](analysis_plan_own_funds.md) (SHA-256
`bc9f7b48...0aa43`, sent in the project chat at 2026-12-08 22:57 UTC, before
the run). Code: `scripts/run_own_funds.py`. Sample: 2012-01 .. 2026-09,
9,527 FCM-months of 92 FCMs (36 bank FCMs by modal label).

The excess of customer segregated assets over the amount required is the
FCM's own money in the customer accounts. BF1 asks whether bank FCMs change
this buffer differently from non-banks when volatility rises; BF2 whether
they top it up differently when the amount owed to customers rises.

## Calibration (computed before the tests)

100 placebo bank labels, permuted within strata (size tercile,
broker-dealer, foreign parent), each tested with 199 permutations. Power:
an effect planted on the placebo label, scaled so that one standard
deviation of the regressor moves the outcome by 0.10 or 0.25 of its
standard deviation.

| test | false-positive rate at 0.05 | power, 0.10 sd | power, 0.25 sd | valid |
|---|---|---|---|---|
| BF1 buffer ratio on the change in log VIX | 0.07 | 0.43 | 1.00 | yes |
| BF2 change in own funds on growth of the amount owed | 0.01 | 0.08 | 0.07 | yes (conservative) |

BF1 is valid and detects a moderate effect with certainty. BF2 is valid but
has no power: the growth of the amount owed, which the plan does not
winsorise, has extreme values (from -1 to above 400 times the previous
month, against a 99th percentile of 0.83, when an FCM's customer business
starts from almost nothing), and a handful of such months decide the fit.

## Tests (family of 2, Holm)

| test | coefficient | in sd units | p (two-sided) | Holm |
|---|---|---|---|---|
| BF1 | -0.037 | -0.09 | 0.34 | 0.68 |
| BF2 | 0.006 | (no power) | 0.89 | 0.89 |

Neither test is significant. BF1 points the opposite way from the capacity
story (bank FCMs' buffer ratio, if anything, falls more when volatility
rises), and the calibration rules out a bank difference of 0.25 sd in
either direction; a difference of about 0.1 sd cannot be ruled out. BF2 is
uninformative. Its conventional t-statistic (10.1) is far from its
permutation p, which is the extreme-value problem above: the permutation
test does not trust it, correctly.

## Post-hoc (not pre-registered; no claim)

Added after seeing BF2's calibration, to ask whether BF2 fails only because
of the extreme regressor values: the same test with the growth of the
amount owed winsorised at its 1st and 99th percentiles.

| | false-positive rate | power, 0.10 / 0.25 sd | coefficient (sd units) | p |
|---|---|---|---|---|
| BF2, winsorised regressor | 0.09 | 0.22 / 0.77 | -0.013 (-0.07) | 0.08 |

With the extremes removed the test regains some power but its
false-positive rate (0.09) is above the plan's 0.08 limit, so by the plan's
rule it would not be read. Its sign is again the opposite of pre-funding:
if anything, bank FCMs add less of their own money than non-banks when what
they owe customers grows.

## Exploratory (no claim)

* BF1 with the first VIX lag added: sum of the two bank coefficients -0.022
  (p = 0.68).
* From 2014, with the target residual interest (the buffer each FCM sets
  for itself, relative to the amount required) as a control: BF1 -0.034
  (p = 0.16), BF2 0.0045 (p = 0.90).
* Cleared-swaps segregation layer, bank FCMs only (21 bank FCMs report it in
  consecutive months from 2014; the non-bank FCMs that ever report it hold
  too little for a comparison): aggregate growth of the swaps amount owed
  rises with the change in log VIX, sum of lags 0 and 1 = 0.094 (HAC t =
  2.2; circular-shift p = 0.015 upper, 151 months).
* Bank FCMs that report both layers (17 with at least 24 months): mean
  within-FCM rank correlation of swaps-layer and futures-layer growth 0.09,
  so the two layers move largely independently inside the same FCM.

## Reading

The bank FCMs' stronger response to volatility in customer funds does not
show up in how much of their own money they keep in the customer accounts:
with power to detect a moderate difference, BF1 finds none, and its sign is
the opposite of a capacity channel. Together with the SLR result, this
points away from balance-sheet capacity, at the parent or at the FCM, as
the source of the bank difference: it lives in the customer funds
themselves (who the clients are and how their margin moves), not in how the
FCM funds them. The test of pre-funding (BF2) has no power as designed and
says nothing either way.

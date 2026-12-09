# Results: the 2014 residual interest rule

Plan: [`analysis_plan_residual_interest.md`](../plans/analysis_plan_residual_interest.md)
(SHA-256 `41d490d4...0fc2`, recorded at 2026-12-08 23:41
UTC, before the run). Code: `scripts/appendix/residual_interest.py`,
`src/fcm_network/appendix/residual_interest.py`.

From 14 November 2014 every FCM has had to cover its customers' margin
deficits with its own funds by 6 p.m. on the settlement date. If bank FCMs
differ from non-banks through capacity to pre-fund customer margin, this
rule should separate them.

## Calibration (computed before the tests)

* RI1 (55 FCMs with at least 6 months in both windows, 27 bank): the label
  permutation is exact under the null. The FCM-level change in the buffer
  ratio has a standard deviation of 0.20. Power at 0.05 for a bank shift of
  0.5 sd: 0.28; of 1 sd: 0.69.
* RI2 (223 placebo pivots, 2003-05 .. 2025-10): placebo standard deviation
  0.20 (sum of monthly residual growth gaps, 12 months after minus 12
  before). Leave-one-out size 0.049, so the test is valid. Power: 0.37,
  0.79 and 0.94 for shifts of 1, 2 and 3 placebo standard deviations.

## Tests (family of 2, Holm)

| test | statistic | in sd units | p | Holm |
|---|---|---|---|---|
| RI1 change in buffer ratio, bank minus non-bank | -0.045 | -0.22 sd of the FCM change | 0.47 (two-sided) | 0.79 |
| RI2 customer funds toward bank FCMs after the compliance date | 0.046 | 0.23 placebo sd | 0.40 (one-sided) | 0.79 |

Neither test is significant. Bank FCMs began with a larger buffer (mean
ratio 0.22 against 0.09 in the before window) and changed it by -0.015;
non-bank FCMs changed theirs by +0.030. Customer funds did not move toward
bank FCMs after the compliance date beyond what placebo dates produce.

RI1 has little power: a difference smaller than one standard deviation of
the FCM-level change (0.20 in buffer ratio) would usually be missed. RI2 can
rule out a move of about two placebo standard deviations or more.

## Exploratory (no claim)

* RI1 with the announcement year in the before window: -0.062 (p = 0.29).
* RI2 at the publication of the final rule (2013-11): -0.12 (lower-tail p
  = 0.23); with 6-month windows 0.033 (upper p = 0.42); with 24-month
  windows -0.062 (upper p = 0.65).
* Mean buffer ratio over all reporting FCMs, by quarter: non-bank FCMs fell
  from about 0.21 in 2014 Q1 to about 0.09 to 0.10 from 2014 Q3 to 2015 Q1;
  bank FCMs from about 0.27 to about 0.20. These means include FCMs that
  entered or left, so the fall partly reflects which FCMs reported; the
  balanced comparison in RI1 shows no such fall.
* Median first target residual interest reported in 2014, relative to the
  amount required: 0.022 at non-bank FCMs, 0.065 at bank FCMs.

## Reading

The rule that forced FCMs to pre-fund customer margin with their own money
did not separate bank from non-bank FCMs, either in their own buffers or in
where customer funds went. With the SLR and own-funds results, this is the
third test of a capacity channel to find nothing. The power of RI1 is low,
so it is weak evidence on its own; RI2 is better powered. Other parts of
the November 2013 rule took effect around the same time, so a null in RI2
covers the whole package, not the residual interest requirement alone.

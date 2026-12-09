# Results: out-of-sample replication (2023-10 .. 2026-09)

Plan: [`analysis_plan_replication.md`](analysis_plan_replication.md). Its
SHA-256 (`71b69ea9...a0dd`) was sent in the project chat at 2026-12-08
21:48 UTC, before any statistic was computed from the new months. New data:
the CFTC "Financial Data for FCMs" files for 2025-11 to 2026-09, appended
with `scripts/extend_panel.py` (64 FCM names matched to the workbook's last
month, 14 new names without labels); code `scripts/run_replication.py`. The
extended panel reproduces the original bank / non-bank gap series exactly in
the 283 overlapping months (largest difference 1e-16).

Window: 2023-10 .. 2026-09; 48 FCMs (19 bank, 27 non-bank, 2 unlabelled).
The last 11 months are new; the first 25 were never used in a confirmatory
network test.

| test | original result | replication | p | Holm (family of 4) |
|---|---|---|---|---|
| R1 bank excess co-movement (structural null) | positive in 7/7 windows, 0.011 to 0.040 | 0.055 | 0.018 | 0.072 |
| R2 leave-one-out AUC of the bank label | median 0.81 | 0.88 (null mean 0.77) | 0.043 | 0.091 |
| R3 purging margin and hedging factors lowers bank co-movement | -0.080 over 3 windows | -0.046 (null mean 0.004) | 0.030 | 0.091 |
| R4 margin -> gap, 11 months out of sample | in-sample coefficient positive | Spearman(predicted, actual) = -0.13 | 0.65 | 0.65 |

By the plan's reading rule (Holm-adjusted p below 0.05) **none of the four
tests replicates formally**. Three of them (R1, R2, R3) point the same way as
the original results, with effects as large as or larger than before, and
each is below 0.05 on its own; the family of four (including the
low-powered R4) pushes their adjusted values to 0.07 to 0.09. R4 does not
replicate: with 11 months, the in-sample margin coefficient does not predict
the new months' gap.

Exploratory (no claim): MRQAP with the loading product 0.031 (p = 0.053);
partition gains in this window: bank 3.3%, broker-dealer 0.6%, size 0.4%,
foreign 0.2%, so bank is again the most informative partition and by a wider
margin than before; the foreign-futures layer shows a bank excess of 0.048
(p = 0.035, 35 FCMs).

## Reading

The bank / non-bank structure and its link to the margin and hedging factors
look the same, and somewhat stronger, in the held-out window. The evidence
from one 36-month window is, as expected from the single-window power, too
weak to pass a four-test Holm correction; it is a directional, not a formal,
replication. The time-series mechanism does not carry over to 11 new months,
which says little either way given their number. A formal replication will
need about two more years of CFTC data (a fully new 36-month window).

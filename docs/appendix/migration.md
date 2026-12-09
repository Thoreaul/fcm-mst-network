# Results: where customer funds go when an FCM exits

Plan: [`analysis_plan_migration.md`](../plans/analysis_plan_migration.md) (SHA-256
`4ba315d1...58bb1`, recorded at 2026-12-08 22:01 UTC, before
the run). Code: `scripts/appendix/migration.py`, `src/fcm_network/appendix/migration.py`.

47 exits of FCMs with at least 0.05% of customer funds (18 bank, 29
non-bank), 2001 to 2026, excluding the 7 detected mergers.

| test | statistic (share of lost balance) | placebo mean (sd) | p | Holm |
|---|---|---|---|---|
| MG1 same bank / non-bank group | -2.44 | 1.56 (2.63) | 0.94 | 1.00 |
| MG2 five largest receivers | -3.70 | -0.51 (1.79) | 0.97 | 1.00 |

Neither test finds migration to the same group or to the largest FCMs.

## Power: the design cannot answer the question

The placebo standard deviations are 2.6 and 1.8 times the lost balances:
ordinary month-to-month movements of the groups' customer funds over a
4- to 9-month window are several times larger than the balance of a typical
exiting FCM. Adding a homophily share of 0.5 (half of every lost balance
going to the same group beyond size) raises the rejection rate only to
about 9%, and no share up to 1 reaches 80% power. The null result therefore
says nothing about whether customers move within their group; the aggregate
monthly data cannot isolate the transfers.

## Exploratory (no claim)

* All 7 detected mergers (exits absorbed by one existing FCM in a single
  month) went to an FCM of the same bank / non-bank group.
* Per-event values range over roughly -110 to +36 times the lost balance,
  dominated by the noise described above; thresholds of 0.01% and 0.1% and
  windows ending 1 or 6 months after the exit give the same picture
  (p from 0.89 to 1.0).

## Reading

A test of customer migration needs account-level or at least
receiver-specific transfer data (for example, bulk transfer notices or
clearing-member position transfers); FCM-level monthly balances are too
noisy. The one clean signal, the 7 bulk mergers, points to transfers within
group, but 7 events cannot support a claim.

# Results: documented transfers of customer accounts

Plan: [`analysis_plan_transfers.md`](../plans/analysis_plan_transfers.md) (SHA-256
`b1409d37...3a253`, recorded at 2026-12-08 22:33 UTC, before
any statistic was computed). Code: `scripts/22_documented_transfers.py`,
`src/fcm_network/stats/proportions.py`. The coded event list, with one public source
per documented event, is FCM-level and is not distributed.

## What was searched

80 events: 26 detected successions, 7 detected mergers and 47 further exits
of FCMs with at least 0.05% of customer funds. Sources, in order of
authority: bankruptcy-court orders and opinions (four FCM insolvencies),
SEC filings (10-K, 10-Q, 8-K, X-17A-5), CFTC orders and
releases, SIPC notices, company releases and FCM disclosure documents, and
financial news. Two events rest on weaker sources (a reposted customer
letter, a press release that does not name the receiving legal entity) and
are marked level B.

## V1, precision of the cleaning rules

| rule | detected | documented | undocumented | contradicted |
|---|---|---|---|---|
| merger into an existing FCM | 7 | 7 | 0 | 0 |
| succession to a new ID | 26 | 13 | 13 | 0 |

No detection is contradicted by the record. Every merger is documented
(precision 1.0, 95% interval 0.65 to 1.0). Half the successions are
documented (13, interval 0.77 to 1.0 for precision among documented and
contradicted); the 13 undocumented are small FCMs whose transfers left no
public trace that was found, so counting them as errors gives a lower
bound of 0.50 (0.32 to 0.68).

## V2, recall

30 documented single-receiver transfers to an FCM in the panel; the rules
found 20 (recall 0.67, interval 0.49 to 0.81). The 10 missed transfers went
into existing, mostly large receivers whose monthly change hid the inflow
(the merger rule requires a jump three times the receiver's typical
change), or happened in the same month as the receiver's first report, or
were spread over several months.

## V3, robustness of the core results

The 10 missed transfers were added to the cleaning (the receiver's growth
in the transfer month set to missing, as the merger rule does).

| result | original | corrected |
|---|---|---|
| bank excess co-movement, mean of 7 windows | 0.0277 | 0.0277 |
| windows with p < 0.05 (structural null, 499) | 2 | 2 |
| gap response to VIX, sum of lags 0 and 1 | 0.175 | 0.172 |
| HAC p / circular-shift p | 0.00004 / 0.004 | 0.00007 / 0.004 |

Both results are robust by the plan's rule: the estimates change by less
than 2% and no p-value crosses 0.05.

## T1, transfer homophily

14 documented block transfers between different parent groups with both
bank labels known. 13 went to an FCM of the same bank / non-bank group; if
receivers were drawn in proportion to their groups' share of customer funds,
3.4 would be expected. Exact Poisson-binomial p = 6e-9.

* Of 12 transfers out of non-bank FCMs, 11 went to non-bank FCMs; both
  transfers out of bank FCMs went to bank FCMs.
* Exploratory: the 2 court-approved sales out of insolvency both stayed in
  group (p = 0.16, too few to read); the 12 voluntary sales and acquisitions
  stayed in group 11 times (expected 2.4, p = 4e-8).

## Reading

The balance-based cleaning is accurate when it fires (no contradicted
detection) and finds two thirds of documented transfers; the transfers it
misses do not move the study's core results. Block transfers of customer
accounts stay almost entirely within the bank or the non-bank group. These
transfers are chosen by firms, trustees and courts, not by customers, so
T1 says that the industry consolidates within each group, the bank and
non-bank FCMs forming two largely separate markets for customer accounts;
it does not say how individual customers choose. This is consistent with
the network result that the two groups co-move as separate blocks.

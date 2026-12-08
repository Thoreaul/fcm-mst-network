# Plan: where customer funds go when an FCM exits

Fixed before any statistic below is computed. Code: `scripts/run_migration.py`,
`src/fcm_network/migration.py`. Before writing it, only the number of exit
events by size was looked at (no balances of other FCMs).

## Question

When an FCM leaves the market, its customers move their accounts. If bank
and non-bank FCMs serve different clients, those customers should move
mostly to FCMs of the same group as the one that left. A second question is
whether they move disproportionately to the largest FCMs, which would make
exits a source of concentration.

## Events

From the extended panel (2001-01 .. 2026-09), segment O. An exit is an FCM
whose last report is month t, at least 3 months before the panel's end,
whose largest market share in months t-5 .. t is at least 0.05%, and whose
bank label at t is known. Successions (one-to-one transfers to a new ID) are
already merged into one FCM by the panel and are not exits. Exits detected as
mergers into an existing FCM (`panel.detect_mergers`) are bulk transfers
chosen by firms, not by customers; they are excluded from the tests and
described separately.

Event window: from t_peak, the month of the exiting FCM's largest balance in
t-5 .. t, to t+3. The lost balance L is the exiting FCM's balance at t_peak.

## Statistic

For each event, receivers are the FCMs that report at both ends of the
window, excluding the exiting FCM and any FCM that receives a detected merger
inside the window. With the source's group "same" and the other group
"other", and changes measured between the window's first and last month:

$$A = \Delta O_{same} - O_{same} \cdot g_{other}$$

where O is the receivers' balance at the window's start and g is the
receivers' growth over the window. A is the inflow to the same group beyond
what the other group's growth implies. If customers move in proportion to
receivers' size, A is zero on average; if all of the lost balance goes to
the same group, A is about L.

* **MG1, group homophily** (primary). H1 = (sum of A over events) /
  (sum of L over events). One-sided, upper.
* **MG2, concentration.** The same with "same" replaced by the five largest
  receivers at the window's start and "other" by the remaining receivers.
  H2 = (sum of A_top5) / (sum of L). One-sided, upper.

Family of 2, Holm; reading rule Holm-adjusted p below 0.05. Not added to the
global correction.

## Null

Placebo windows: for each event, a month t' drawn at random from months whose
VIX level is in the same tercile (full-sample terciles) as at t, with the
event's window length, the event's source group and its L, and whose window
does not overlap any event window (all exits of at least 0.05%, including
mergers) and lies inside the panel. The placebo statistic replaces each
event's A by A at t' (no FCM excluded as source). 1,999 placebo replicates;
p = (1 + number of replicates at or above the observed) / 2,000. Matching on
VIX keeps the known bank / non-bank response to volatility out of the test.

## Calibration and power

Placebo replicates are exchangeable with the observed statistic under the
null, so the size is exact up to the matching. Power is reported for a
homophily share phi: the rejection rate at 0.05 when phi is added to a
placebo replicate (an extra phi of every lost balance going to the same
group), for phi = 0.1, 0.25, 0.5; and the phi giving 80% power.

## Exploratory (no claim)

Per-event A / L, by source group; the bank / non-bank migration matrix
(sum of A and of the other group's mirror statistic by source group); the
7 detected mergers: receiver group versus source group; thresholds of 0.01%
and 0.1%; windows ending at t+1 and t+6.

## What a result would and would not show

A positive MG1 says that customers of an exiting FCM move more to FCMs of
the same bank / non-bank group than size alone predicts, so the two groups
have partly separate client bases. It does not say why. A null result with
low power (few large exits) says little.

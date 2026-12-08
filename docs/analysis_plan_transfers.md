# Plan: documented transfers of customer accounts

Fixed before any statistic below was computed. Before writing it, the
public record of five insolvencies (Refco, Lehman, MF Global, Peregrine,
Penson) had been read, and the panel's first and last report months for
those FCMs and their known receivers had been looked at; the record of the
other events had not been collected. Code: `scripts/run_transfers.py`. Event list (FCM-level, not
distributed): `.cache/transfer_events.csv`.

## Questions

1. Does the panel's cleaning identify real transfers? The panel links an exit
   to a new ID that starts the next month with a similar balance
   (succession) and masks the receiver's growth when an exit's balance
   reappears at an existing FCM (merger). Both rules are inferred from
   balances only.
2. Do the study's core results change when the cleaning follows the
   documented record instead?
3. When customer accounts are transferred between FCMs as a block, do they go
   to an FCM of the same bank / non-bank group more often than receivers'
   size predicts?

## Events and documentation

Events: every detected succession (26) and merger (7), and every exit of an
FCM with at least 0.05% of segment-O funds in its last 6 months (54,
overlapping the mergers), 2002 .. 2026.

For each event, the public record is searched for the fate of the exiting
FCM's customer accounts, in this order of authority: court orders and
opinions; SEC and CFTC filings and releases; SIPC and trustee notices;
company press releases; reputable financial news. Each event is coded:

* `transfer`: a source names the FCM that received the customer accounts
  (or the business), with a date within 3 months of the panel event;
* `rename`: the same business continued under a new name or entity within
  the same group (counted as a transfer to that entity);
* `wind-down`: a source says the business closed, was liquidated with
  payouts, or was dispersed to several receivers without a single
  receiving FCM;
* `undocumented`: no source found.

Every coded event records its source (title, issuer, date, link).

## Analyses

* **V1, precision** of each rule: among detected successions and mergers,
  the share coded `transfer` or `rename` to the detected receiver, with a
  Wilson 95% interval. Undocumented events are reported, and the share is
  given both excluding them and counting them as errors.
* **V2, recall**: among exits coded `transfer` or `rename` to a single FCM
  present in the panel, the share detected by either rule.
* **V3, robustness.** A corrected panel: documented single-receiver transfers
  that were missed are linked (new receiver ID) or masked (existing
  receiver) as the rules would have done; detections contradicted by the
  record (a documented different receiver or a wind-down) are undone.
  Rerun on the corrected panel: (a) the bank excess co-movement against the
  structural null in each of the seven confirmatory windows (499
  surrogates); (b) the bank / non-bank gap's response to VIX (sum of lags 0
  and 1, HAC p and circular-shift p). Reading rule: a result is robust if its
  estimate changes by less than 20% and every p-value stays on the same side
  of 0.05 (for (a): the number of windows with p < 0.05 changes by at most
  one). If the corrected panel equals the original, V3 is reported as not
  needed.
* **T1, transfer homophily** (one confirmatory test). Events coded `transfer`
  between different parent groups (renamings and transfers inside one group
  excluded), with the bank label of both FCMs known. Statistic: number of
  events where receiver and source share the bank label. Null: each event's
  receiver is in the source's group with probability equal to that group's
  share of segment-O funds in the month before the event (source excluded);
  exact Poisson-binomial distribution; one-sided upper p. Read at 0.05.
  Not added to the global correction.

## Exploratory (no claim)

The court-ordered transfers in insolvencies (Refco 2005, Sentinel 2007,
Lehman 2008, MF Global 2011, Peregrine 2012, and any found): receivers,
amounts and the receivers' balance changes in the transfer months; T1 for
forced transfers only and for voluntary acquisitions only.

## What a result would and would not show

V1 and V2 measure how well balance-based rules find transfers that the
public record documents; transfers too small to be reported in the record
are outside both. T1 asks whether block transfers stay within group; most
are chosen by firms, trustees or courts, not by customers, so a positive T1
describes how the industry consolidates, not how customers choose.

# Plan: what the bank label stands for

Fixed before any statistic below is computed. Code: `scripts/run_bank_label.py`.
Before writing it, only the composition of the seven confirmatory windows by
the new attribute was looked at (counts of FCMs per group, no outcomes).

## Question

The study's "bank" label marks FCMs whose parent is a bank. Most of them
belong to the largest global dealer banks, so the bank effect could be a
global systemically important bank (G-SIB) effect: regulation (G-SIB
surcharge, enhanced SLR, TLAC) and dealer business that only those groups
share. Separately, almost every bank FCM is also a registered broker-dealer,
so bank and broker-dealer status overlap. This plan asks whether the bank
effects, in co-movement and in the volatility response, belong to the G-SIB
banks only, and whether the co-movement effect holds among broker-dealers.

## New attribute

`gsib_parent`: 1 if the FCM's parent banking group was on the FSB's G-SIB
list in any year from 2011 to 2025, else 0; defined for bank FCMs only. The
set of groups is the 2025 list (29 groups) together with the eight groups
removed since 2011 (BBVA, Commerzbank, Credit Suisse, Dexia, Lloyds, NatWest
/ RBS, Nordea, UniCredit). FCMs are assigned by parent at the time they
carried the bank label, through renamings and successions. The assignment is
FCM-level and is not distributed; seven FCMs whose parent changed between a
G-SIB and a non-G-SIB group, or was a joint venture, are flagged
`ambiguous`. The flag is time-invariant, so it is also defined before 2011
(it then marks the groups that became G-SIBs).

Window composition (bank FCMs, by window): 18 to 23 G-SIB-parent and 4 to 7
other bank FCMs; 20 to 27 bank and 1 to 4 non-broker-dealer bank FCMs. A
bank by broker-dealer four-group test is therefore possible only among
broker-dealers.

## Tests (family of 5, Holm)

Co-movement tests use the seven confirmatory windows of segment O, Spearman
correlations, and the structural surrogates of the study (market, broker-
dealer and foreign group factors, firm loadings and block-resampled
residuals; `communities.surrogates`), 499 per window. Each statistic is the
mean of its window values; its null is the mean of independent per-window
surrogate values, so each window counts once.

* **G1, G-SIB block within banks.** Mean correlation of G-SIB / G-SIB pairs
  minus mean correlation of G-SIB / other-bank pairs. Null: surrogates that
  also keep the bank factor (`with_bank=True`), so the null is "one bank
  block, no G-SIB sub-block". Two-sided.
* **G2, other banks are bank-like.** Mean correlation of other-bank /
  G-SIB pairs minus mean correlation of non-bank / G-SIB pairs. Null:
  surrogates without a bank factor. One-sided, upper. Positive means the
  label carries co-movement beyond the G-SIB groups.
* **G3, bank effect among broker-dealers.** Among broker-dealer FCMs only:
  mean bank / bank correlation minus mean bank / non-bank correlation.
  Null: surrogates without a bank factor, statistic computed on the same
  subset. One-sided, upper.

Volatility-response tests use the study's firm-month design
(`mechanism.build_design`, sample from 2007-07, shock dVIX, controls broker-
dealer, foreign and size interacted with the shock, firm and month fixed
effects) and its stratified label permutation (strata: size tercile, broker-
dealer, foreign), 999 permutations.

* **G4, G-SIB response within banks.** Bank FCMs only; label `gsib_parent`.
  Two-sided (2 times the smaller one-sided p, at most 1).
* **G5, other banks respond like banks.** Non-G-SIB FCMs only (other banks
  and non-banks); label bank. One-sided, upper.

Reading rule: Holm-adjusted p below 0.05. Like the replication and SLR
families, this family is reported with its own Holm adjustment and is not
added to the global correction.

## Calibration and power (before the tests)

* G1 to G3: 100 pseudo-datasets per window drawn from the null surrogates of
  each test; for each, the full pooled test is rerun with 199 surrogates;
  false-positive rate at 0.05 reported. Power: the same, with a common
  factor of loading 0.25 and 0.35 (in standard-deviation units) added to the
  G-SIB FCMs (G1), to the other-bank and G-SIB FCMs (G2), or to the bank
  FCMs (G3).
* G4, G5: 100 label-placebo draws (a random label with the same group sizes
  within strata) for the false-positive rate.

A test whose false-positive rate exceeds 0.08 is reported as invalid and not
read.

## Exploratory (no claim)

Results without the ambiguous FCMs; G1 and G4 with swap-dealer registration
(available from 2013) in place of G-SIB parent; G1 restricted to the three
windows after 2011, when the G-SIB list existed.

## What a result would and would not show

If G1 is positive and G2 is not, the bank effect in co-movement is mainly a
G-SIB effect; if G2 is positive, it extends to smaller banks. With 4 to 7
other bank FCMs per window, a null G1 or G2 can reflect low power, which the
calibration reports. None of these tests separates G-SIB regulation from
other features shared by the largest dealer banks.

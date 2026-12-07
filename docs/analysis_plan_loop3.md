# Analysis plan, loop round 3: liquidity-constrained clients at non-bank FCMs

Written before any regression below was run. Looked at beforehand: that the
workbook has the field "Total Amount of Retail Forex Obligation". No outcome
was examined.

## Theory

Round 1 found that non-bank customers do not add money when their margin
rises; they draw on balances already in their accounts. Margin-constrained
investors who cannot raise cash quickly meet higher margin by running down
excess balances or by cutting positions (Brunnermeier and Pedersen 2009;
Garleanu and Pedersen 2011). Retail clients and small firms are the most
constrained. Predictions, among non-bank FCMs:

1. FCMs serving retail clients take in less (or lose) customer funds after VIX
   shocks than other non-bank FCMs.
2. Smaller non-bank FCMs, whose clients are smaller, take in less than larger
   ones.

## Tests (non-bank FCMs only, 2002-04 to 2025-10; FCM-month panel with FCM and
month fixed effects; outcome as in M1; 999 permutations of the FCM-level
variable)

* **N1 (confirmatory, one-sided < 0).** retail = 1 if the FCM ever reports a
  positive retail forex obligation. retail x dVIX, with bd x dVIX, foreign x
  dVIX and size x dVIX as controls; permutation of retail within
  broker-dealer x foreign x size strata.
* **N2 (confirmatory, one-sided > 0).** FCM mean of size (lagged log share,
  standardized within month) x dVIX, with bd x dVIX and foreign x dVIX as
  controls; permutation of the FCM size mean within broker-dealer x foreign
  strata.
* Both repeated without the crisis months (2008-09 to 2009-03, 2020-03 to
  2020-04).

Holm over N1 and N2.

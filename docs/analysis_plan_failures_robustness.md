# Analysis plan: FCM failures and open robustness checks

Written before any outcome below was computed. Before writing it, only the
following were looked at: FCM names, their first and last reporting months,
their bank / broker-dealer / foreign labels, and the list of mergers that the
panel masks. No growth rate, flow or test statistic of any FCM was looked at.

## Part A. Do customers leave non-bank FCMs when a non-bank FCM fails?

### Why

The volatility tests in `quality_results.md` show no transfer from non-bank to
bank FCMs. Volatility is, however, an indirect safety shock. The failure of an
FCM is a direct one: its customers' money is at risk, and customers of similar
FCMs have a reason to move to FCMs they see as safer. If flight to quality
exists anywhere in these data, it should appear here.

### Events (fixed from public records, not from the data)

Primary, failures of non-bank FCMs (flight to quality predicts outflows from
the remaining non-bank FCMs):

| FCM (ID) | event month E | public event |
|---|---|---|
| Refco LLC (154) | 2005-10 | parent Refco Inc. disclosed hidden debt (10 Oct) and filed for bankruptcy (17 Oct 2005); accounts sold to Man Financial |
| MF Global Inc (226) | 2011-10 | bankruptcy 31 Oct 2011 with a shortfall in customer segregated funds |
| Peregrine Financial Group (145) | 2012-07 | July 2012, customer funds found missing; firm closed |

Secondary, reported but not pooled:

* Sentinel Management Group (170), 2007-08: registered FCM whose customers were
  mostly other FCMs and funds; halted redemptions in August 2007.
* Lehman Brothers Inc (105), 2008-09: labelled bank in the data, so the
  flight-to-quality prediction is ambiguous; coincides with the peak of the
  2008 crisis.

### Data

The panel of `quality_results.md` Q1: FCM-months with a growth rate of domestic
customer funds and an unchanged bank label, merger months masked as everywhere
else (this masks Man Financial's receipt of Refco's accounts in 2005-11). Each
failed FCM's rows are dropped from six months before its event month onward, so
its own run-off and disappearance are not counted.

Monthly series (as in Q1): TN = dollar change of non-bank FCMs, TB = dollar
change of bank FCMs, both divided by the combined funds of the included FCMs in
the previous month; gap = value-weighted growth of bank minus non-bank FCMs.

### Statistic

Each series is regressed on a constant, dVIX(t) and dVIX(t - 1), fitted on the
months outside every event window [E - 1, E + 3] (all five events). The event
statistic S(E) is the sum of the residuals over months E to E + 3.

Null distribution: S(t) for every start month t whose window [t, t + 3] lies in
the sample and does not overlap any event window. Pooled statistic: the mean of
S(E) over the three primary events; its null is the mean over three placebo
starts drawn without replacement with windows at least four months apart
(20,000 draws). One-sided p-values: (1 + number of null values at least as
extreme) / (1 + number of null values).

### Hypotheses

* **E1 (confirmatory):** pooled S(TN) < 0. Remaining non-bank FCMs lose funds
  after non-bank failures.
* E2: pooled S(TB) > 0. Bank FCMs gain.
* E3: pooled S(gap) > 0.
* Per-event p-values for each series, and the same statistics for Sentinel
  and Lehman, are descriptive.

Only E1 is confirmatory (alpha 0.05, one test). E2 and E3 are secondary: a
bank inflow can also be the mechanical transfer of the failed FCM's accounts
(MF Global's positions were bulk-transferred to other clearing firms), so E2
alone is not evidence of flight to quality; E1 is not affected in this
direction, because a mechanical transfer to non-bank FCMs raises TN.

### Size and power statements

* The failed FCM's last reported customer funds, as a share of all FCMs' funds
  in that month, is reported for each event, as a benchmark of the size of the
  shock.
* The 5% quantile of the pooled null of TN is reported: a pooled non-bank
  outflow smaller than this in magnitude could not have been detected.

### Sensitivity (reported whatever the result)

1. Windows E to E + 1 and E to E + 6.
2. No dVIX adjustment (raw series).
3. Leave one primary event out.

## Part B. Robustness checks left open in earlier results

* **B1. Total dollar flow without crisis months.** The Q1 total response
  (sum of the dVIX(t) and dVIX(t - 1) coefficients of TT) is re-estimated with
  the months 2008-09 to 2009-03 and 2020-03 to 2020-04 removed, and again with
  the five failure windows also removed; HAC (5 lags) and circular-shift
  p-values as in Q1. Also: the range of the estimate and of its HAC t when each
  calendar year is left out in turn. Question: is the positive total driven by
  a few months?
* **B2. Power of M2b.** On the M2 design (2007-07 onward; dVIX and dOVX; FCM and
  month effects; controls bd, foreign and size), outcomes are simulated as in
  the M2 calibration (confounding strength 1), plus a planted bank x dOVX
  effect whose response to a one-s.d. dOVX shock is minus kappa times the
  observed bank response to a one-s.d. dVIX shock (M2a coefficient 0.130),
  kappa in {0, 0.25, 0.5, 0.75, 1}; 100 replications each, 99 permutations.
  Reported: rejection rate of the M2b test at 5% for each kappa, and the
  smallest kappa with power of at least 80%.
* **B3. Orthogonalized commodity shocks.** On 2008-07 onward, dOVX and dGVZ are
  each replaced by their residuals from a regression on a constant and dVIX
  (monthly). The M2 panel is run with dVIX, dOVX-residual and dGVZ-residual;
  bank x each shock with stratified-permutation p-values (999 permutations,
  both directions) and two-way clustered t. Question: does the bank response to
  gold volatility survive once its common part with VIX is removed? If it does,
  the sensitivity is not to equity volatility alone, and "financial-market
  volatility" must be worded more broadly. Descriptive, no correction.
* **B4. Wording.** README and results files state that volatility sensitivity
  and the bank co-movement cluster are separate findings: the cluster survives
  removal of observable shocks, so the first does not explain the second.

Seeds are fixed in `scripts/run_events.py`.

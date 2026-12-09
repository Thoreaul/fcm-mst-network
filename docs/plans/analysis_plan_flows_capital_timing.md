# Plan: reallocation, capital strength and timing

Status: written after `mechanism_results.md` and before any test below was run
(SHA-256 appended to `results/study/plan_sha256.txt`). It addresses the three
limits stated there.

## Q1 Conservation: are the bank inflow and non-bank outflow the same dollars?

Monthly balances are net, so customers switching FCMs cannot be observed. What
can be tested is whether the two groups' dollar changes offset each other.

For month t, over FCMs reporting in t - 1 and t with an unchanged label (merger
receivers excluded), let TB_t and TN_t be the dollar changes of bank and
non-bank domestic customer funds divided by the total domestic funds of these
FCMs in t - 1. Regress TB, TN and TB + TN on dVIX_t and dVIX_{t-1}; statistic:
the sum of the two coefficients (Newey-West, 5 lags; circular-shift null).

- Q1a: sum for TB > 0 and sum for TN < 0 (one-sided, circular shift).
- Q1b (equivalence): the total response is small relative to the bank response:
  two one-sided tests (Schuirmann 1987) that the TB + TN sum lies within
  plus or minus 50% of the TB sum, using HAC standard errors.

## Q2 Capital strength

Capital cushion of FCM i in month t: c_it = log(adjusted net capital / net
capital requirement), reported for every record. Because the requirement rises
with customer funds, the cushion is measured before the outcome:

- FCM-level cushion: the FCM's mean c_it over its sample (primary; permuted);
- lagged cushion: mean of c over months t - 12 .. t - 1, at least 6 of them
  (robustness, clustered errors, with the lagged cushion level as a control).

Panel (two-way fixed effects, 2002-04..2025-10, same outcome and controls as the
mechanism study: bd, foreign, size, each interacted with dVIX; bank x dVIX also
included):

- Q2a: cushion x dVIX > 0, i.e. FCMs with thinner capital lose funds relative to
  others when volatility rises. Inference: FCM-level cushion values permuted
  within strata of bank x bd x foreign x size tercile (999 permutations), so the
  test is beyond bank affiliation; two-way clustered errors as a check.
- Q2b: Q2a within non-bank FCMs only (where the outflow is), same permutation
  without the bank stratum.
- Secondary: change in the bank x dVIX coefficient when cushion x dVIX is added
  (how much of the bank effect capital strength accounts for); excess segregated
  funds / segregation requirement in place of the cushion (about half of the
  records report it).

Calibration first: outcomes simulated on the real panel with responses to dVIX
that depend on bank, bd, foreign and size but not on the cushion (whose real
values, correlated with bank, are kept); rejection rate of Q2a and Q2b at 5%
over 200 replications must be at most 7.5%.

## Q3 Timing

Local projections (Jorda 2005) of the bank-minus-nonbank growth gap:

    gap_{t+h} = a_h + b_h dVIX_t + controls (gap_{t-1}, gap_{t-2}, dVIX_{t-1}, dVIX_{t-2}) + e

for h = -3, ..., 6, Newey-West errors with h + 5 lags.

- Q3a (no anticipation): b_{-3}, b_{-2}, b_{-1} jointly zero (Wald, HAC); the
  gap must not move before the shock.
- Q3b (response): b_0 + b_1 > 0.
- Q3c (no reverse effect): the gap does not predict next month's dVIX
  (regression of dVIX_{t+1} on gap_t with the same controls; two-sided).

Multiplicity: Holm over {Q1a-bank, Q1a-nonbank, Q1b, Q2a, Q2b, Q3a (reject means
failure), Q3b, Q3c (reject means failure)}; for Q3a and Q3c the claim needs
non-rejection, so they are reported with their p-values and with the size of
effect the test could detect (the 95% confidence interval).

Decision table:
- Reallocation of the same dollars is supported if Q1a holds and Q1b establishes
  equivalence.
- Capital strength is a direct "quality" channel if Q2a holds; it is the channel
  among non-banks if Q2b holds.
- The timing evidence is clean if Q3b holds and the Q3a and Q3c intervals exclude
  effects of the size of b_0 + b_1.

## Amendment Q-1 (before any real-data test)

The joint test of b_{-3}, b_{-2}, b_{-1} across three separate projections has
no simple joint covariance. Q3a is implemented as one regression of gap_t on
dVIX_{t+1}, dVIX_{t+2}, dVIX_{t+3}, controlling for dVIX_t, dVIX_{t-1},
gap_{t-1} and gap_{t-2}, with a HAC Wald test that the three lead coefficients
are zero. Q3b is the cumulative local projection: (gap_t + gap_{t+1}) on dVIX_t
with the Q3 controls. Local projections for h = 0..6 are still reported for the
response path.

# Literature-based channels for the unexplained gap

Plan: [`analysis_plan_margin_concentration.md`](../plans/analysis_plan_margin_concentration.md), written
before any regression below was run (hash in `results/study/plan_sha256.txt`).
Code: `scripts/07_margin_concentration.py`. Data: FCM panel, CFTC Cleared Margin
Reports (December 2013 to October 2026), FRED DPSLCBW027SBOG.

## Summary

- **Margin at the five largest clearing firms (R1, supported).** When VIX
  rises, the share of customer futures margin held at the five largest parent
  firms rises (t = 2.5). The bank-minus-nonbank gap moves with margin at those
  five firms (+0.51, circular-shift p = 0.008, Holm 0.017) and not at all with
  margin elsewhere (-0.006, t = 0.0). Splitting margin this way explains 52%
  of the gap's VIX response (90% interval 9% to 77%), against 48% for total
  margin; without March and April 2020, 22% (4% to 46%) against 17%.
- **The FCMs' own buffer (R2).** Bank FCMs also add to their own residual
  interest in segregation after VIX shocks (t = 4.2); non-bank FCMs do not.
  The amount is small (about 6% of the bank customer-fund response). The same
  bank-minus-nonbank response appears in Part 30 (foreign futures) funds.
- **Safe-haven deposits (R3).** The gap co-moves with deposits at large banks
  (Holm p = 0.011), but deposits explain no significant share of the VIX
  response, and the co-movement is weak outside the 2008 and 2020 crises.
- **Not supported:** capacity rationing at non-bank FCMs (R4, p = 0.21);
  quarter-end shrinkage at foreign-parent bank FCMs (R5); a larger response
  while Treasuries and reserves were excluded from the leverage ratio
  (April 2020 to March 2021): the response was smaller, not larger.

## Caveat on R1

The five largest parent firms are bank-affiliated, and their customers' margin
is part of bank FCMs' customer funds. Part of the link between the gap and
top-five margin is therefore mechanical. What is not mechanical: (a) volatility
raises the top-five share of margin, and (b) margin at all other clearing firms
has no relation with the gap. Together these say that volatility shifts margin
toward the largest bank-affiliated clearing firms. Whether through the products
and clients they clear (higher margin rates on equity-index, rate and metals
contracts) or through clients adding relationships with them in stress cannot
be told apart with these data.

## R1. Margin at the five largest parent firms (2014-01 to 2025-10, 141 months)

IM5 = customer futures initial margin x "Top5 % Futures"; IMr = the rest.
First stage: change in the top-5 share on dVIX(t) + dVIX(t - 1), +0.0083 per
unit of dVIX (HAC t = 2.5), i.e. +0.15 percentage points per one-s.d. shock.

| sample | outcome | dIM5 sum (t) | circular-shift p | dIMr sum (t) | share explained: split | share explained: total margin |
|---|---|---|---|---|---|---|
| all | gap | +0.51 (2.9) | 0.008 | -0.006 (0.0) | 52% (9% to 77%) | 48% (5% to 72%) |
| all | TB | +0.58 (4.4) | 0.008 | +0.22 (2.5) | 82% (51% to 96%) | 81% (50% to 94%) |
| without 2020-03, 2020-04 | gap | +0.30 (1.6) | 0.008 | -0.016 (-0.1) | 22% (4% to 46%) | 17% (3% to 37%) |
| without 2020-03, 2020-04 | TB | +0.34 (4.4) | 0.008 | +0.17 (3.0) | 68% (46% to 95%) | 67% (46% to 97%) |

Reading by the plan's rule: R1a rejects and the split explains a larger share
than total margin, with the lower end above zero, so the mechanism is
supported. The gain over total margin is small (4 to 5 percentage points), so
the improvement comes from where the margin sits, not from a better fit.

## R2. Where the response sits (descriptive)

Residual interest (FCM's own excess in segregation), monthly dollar change over
lagged customer funds, sum of dVIX(t) and dVIX(t - 1) coefficients (166 months
with the field):

| group | sum | HAC t | circular-shift p (> 0) |
|---|---|---|---|
| bank FCMs | +0.0072 | 4.2 | 0.007 |
| non-bank FCMs | +0.0003 | 1.6 | 0.062 |

Part 30 funds, bank-minus-nonbank growth gap (winsorized at 1% and 99%):
+0.146 (HAC t = 4.9, circular-shift p = 0.004), similar in size to the 4d gap.

## R3. Large-bank deposits (2002-04 to 2025-10)

Deposit growth at large domestically chartered banks correlates 0.21 with
dVIX.

| sample | outcome | dDep sum (t) | circular-shift p | share of VIX response (90%) | share after margin, 2014+ |
|---|---|---|---|---|---|
| all | gap | +1.01 (2.8) | 0.004 | 11% (0% to 23%) | -1% (-12% to 13%) |
| all | TB | +1.22 (3.1) | 0.008 | 20% (-2% to 37%) | -8% (-68% to 16%) |
| no crisis | gap | +0.44 (1.0) | 0.050 | -1% (-7% to 5%) | 4% (-11% to 18%) |
| no crisis | TB | +0.53 (2.3) | 0.004 | -4% (-23% to 10%) | 1% (-55% to 39%) |

R3 rejects, but the share interval includes zero: bank FCMs' customer funds
and large-bank deposits rise together, mainly in crises, without deposits
accounting for the VIX response.

## R4, R5 and the leverage-ratio window

- R4: among 115 non-bank FCMs, capacity (log adjusted net capital over customer
  funds; s.d. across FCMs 2.0) x dVIX: +0.007 (t = 0.8), permutation p = 0.21.
- R5: foreign-parent minus US-parent bank FCM growth in quarter-end months:
  +0.002 (t = 0.3); extra VIX response at quarter-ends -0.04 (t = -0.6).
- Leverage-ratio exclusion window (2020-04 to 2021-03): extra VIX response of
  the gap -0.33 (HAC t = -5.2), -0.35 without 2020-04. Twelve months, after the
  March 2020 peak; the sign is opposite to the leverage-capacity prediction.

## Confirmatory tests (Holm over three)

| test | p | Holm p |
|---|---|---|
| R3 deposits | 0.004 | 0.011 |
| R1a top-five margin | 0.008 | 0.017 |
| R4 non-bank capacity | 0.21 | 0.21 |

## Where this leaves the mechanism

Volatility raises margin, and the increase is concentrated at the largest
bank-affiliated clearing firms; this accounts for most of the bank inflow and
about half of the bank-minus-nonbank gap (about a fifth outside March 2020).
Bank FCMs also add a small own buffer. Deposit inflows, capacity limits at
non-banks, quarter-end window dressing and leverage-ratio relief do not explain
the rest. The next step that public data allow is to ask which products and
client types carry the top-five margin increase (CFTC Traders in Financial
Futures and Disaggregated positions).

# Clearing-member add-ons and option exposure

> **Revised by the buffer test ([`buffers_client_base_results.md`](../appendix/buffers_client_base.md)).**
> Customers outside the five largest FCMs do not hold larger buffers per
> margin dollar. The margin outside the top five that rises with VIX is
> largely at smaller bank FCMs, so "non-bank customers draw on existing
> balances" below is not supported; non-bank funds follow commodity hedging
> instead.

Plan: [`analysis_plan_addons_options.md`](../plans/analysis_plan_addons_options.md) (hash in
`results/study/plan_sha256.txt`). Code: `scripts/08_channel_tests.py --test addons_options`.

## Summary

- **Add-ons or pre-funding at bank FCMs (L1a): not supported.** After VIX
  shocks, bank FCMs' customer funds rise slightly *less* than clearing-house
  margin at the five largest firms (-0.024, HAC t = -2.2; p for a rise 0.95).
  There is no sign of money beyond what the clearing houses require.
- **The difference is at non-bank FCMs.** Their customer funds fall far behind
  the margin required at the other clearing firms (-0.16, t = -3.5; -0.11
  without March-April 2020). Relative to margin, bank minus non-bank is +0.14
  (circular-shift p = 0.008). Non-bank customers appear to meet higher margin
  from balances already in their accounts, while bank-FCM customers add new
  money about one for one with margin.
- **Option exposure (L2): significant, negative.** When asset managers and
  leveraged funds hold a larger option share of their exposure, the gap's VIX
  response is smaller (-0.080 per s.d., t = -4.2, two-sided p = 0.010, Holm
  0.019; without crises -0.046, p = 0.048). The sign is the opposite of
  "institutions are net long volatility".

## L1. Customer funds relative to clearing-house margin (2014-01 to 2025-10)

y = log(1 + value-weighted growth of customer funds) minus the change in log
customer futures margin (top five firms for bank FCMs, the rest for non-bank
FCMs); sum of dVIX(t) and dVIX(t - 1) coefficients.

| series | all months | without 2020-03, 2020-04 |
|---|---|---|
| bank FCMs minus top-five margin (**L1a**) | -0.024 (t = -2.2), p (> 0) = 0.95 | -0.025 (t = -1.7) |
| non-bank FCMs minus other margin | -0.159 (t = -3.5) | -0.105 (t = -4.1) |
| difference | +0.136 (t = 3.0), p = 0.008 | +0.080 (t = 2.7), p = 0.008 |

## L2. Option share of institutional exposure (2006-08 to 2025-10)

OPT = 1 - futures-only / futures-and-options (delta-adjusted) gross positions of
asset managers and leveraged funds in the E-mini S&P 500, 2-, 5-, 10-year note
and Treasury bond contracts. Raw range -2.0% to +1.4% (delta adjustment and
spread reclassification make it small and occasionally negative).

| sample | interaction sum (per s.d. of OPT) | HAC t | two-sided p (circular shift of OPT) |
|---|---|---|---|
| all months | -0.080 | -4.2 | 0.010 |
| without 2020-03, 2020-04 | -0.054 | -2.9 | 0.019 |
| without crises | -0.046 | -2.2 | 0.048 |

Unplanned check: OPT is not a time trend (correlation with time -0.04); with
dVIX x linear trend, or dVIX x post-2014 dummy, the interaction is -0.077
(t = -4.4) and -0.078 (t = -4.4).

Holm over L1a and L2: 0.95 and 0.019.

## Reading

- The bank premium is not money beyond clearing-house margin at bank FCMs.
  It reflects that non-bank customers do *not* add money when their margin
  rises: they draw down balances already held. This points to differences in
  clients' liquidity (who can bring new cash at short notice), tested next.
- L2 is significant but its measure is narrow (option share of a few percent)
  and the delta adjustment does not capture volatility exposure. The negative
  sign fits two readings that public data cannot separate: institutions are
  net sellers of volatility (their equity falls when VIX jumps), or option
  hedges lower the portfolio margin that rises with VIX.

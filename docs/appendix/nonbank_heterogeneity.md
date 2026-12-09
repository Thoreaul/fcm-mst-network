# Liquidity-constrained clients at non-bank FCMs

Plan: [`analysis_plan_nonbank_heterogeneity.md`](../plans/analysis_plan_nonbank_heterogeneity.md) (hash in
`results/study/plan_sha256.txt`). Code: `scripts/08_channel_tests.py --test nonbank_heterogeneity`.

## Summary

Neither prediction is supported. Within non-bank FCMs, neither those with
retail clients nor the smaller ones lose more customer funds after VIX shocks.
The pattern in [`addons_options_results.md`](../results/08_addons_options.md) (non-bank customer funds lag clearing-house margin) is
therefore general across non-bank FCMs, not concentrated in retail or small
firms.

## Results (115 non-bank FCMs, 11,208 FCM-months; 999 permutations)

| test | sample | coefficient x dVIX | t | one-sided p |
|---|---|---|---|---|
| N1 retail (17 FCMs ever reporting retail forex obligations), < 0 | all months | -0.011 | -0.4 | 0.39 |
| N1 | without crises | -0.036 | -1.2 | 0.17 |
| N2 FCM size (s.d. units), > 0 | all months | -0.010 | -0.7 | 0.71 |
| N2 | without crises | -0.015 | -1.0 | 0.79 |

Holm over N1 and N2: 0.79 and 0.79.

## What these tests add, with the two before

1. Bank FCMs' customer funds rise about one for one with clearing-house margin
   at the largest firms; there is no sign of add-ons or pre-funding beyond it.
2. Non-bank customer funds fall behind the margin required at the other
   clearing firms; this holds across non-bank FCMs, not only retail or small
   ones.
3. Higher institutional option holdings go with a smaller volatility response
   (significant after Holm; measure narrow).
4. Not supported: broker-dealer leverage, the dollar, retail orientation, size.

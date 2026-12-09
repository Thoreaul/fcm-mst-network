# Results: community methods for the weak bank / non-bank structure

Plan: [`analysis_plan_communities.md`](../plans/analysis_plan_communities.md) (hashed
before the run). Code: `scripts/11_communities.py`,
`src/fcm_network/groups/communities.py`; pipeline stage `communities`. Only
aggregate statistics are reported; FCM-level scores are computed and
discarded.

## Summary

- **Among the partitions available, bank explains the most.** Its gain in
  explained variance of residual correlations is the largest in 6 of 7
  windows (median 1.6% against 1.0% for broker-dealer, 0.4% for size and
  0.04% for foreign parent). The pre-specified pooled test (E1) failed its
  validity check and is not counted (see below).
- **A FCM's correlations alone predict whether it is a bank** (leave-one-out
  AUC median 0.81; calibrated p = 0.024; q = 0.07 after correction, not
  robust). Non-banks that behave most like banks are more often broker-dealers
  and, after 2014, foreign-owned; they are not the largest FCMs.
- **The known partitions are not the whole structure** (E4, p < 1e-5, robust
  and holding under Holm across all tests). What is left is a continuous
  factor aligned with firms' market loadings, not a further discrete
  community or a size-based core.
- **Pooling 14 windows and layers does not make the groups findable without
  labels** beyond what the confounders produce (E2a), as simulation predicts
  for the observed strength (README Figure 5b).
- **Hierarchical clustering on MST distances (E5a) and the global-position
  centralities (C1, C2) show nothing**; E5a and C1 have essentially no power,
  C2 has moderate power (85% for a leader of strength 0.4), so a dominant
  leader in the global sense is unlikely.

## Calibration

| test | single-window false-positive rate (confounding 0.25 / 0.4) | pooled rejection rate on 0.25 null pools, calibrated at 0.4 | pooled power, bank factor 0.25 / 0.35 | status |
|---|---|---|---|---|
| E1 bank minus best alternative partition gain | 1% / 0% | 85% | 100% / 100% | invalid, not counted |
| E3 leave-one-out AUC | 13% / 17% | 2% | 90% / 100% | valid |
| E5a average-linkage ARI | 5% / 8% | 2% | 4% / 10% | valid, no power |

E1's single-window test is very conservative, and its null p-values depend
strongly on the confounding strength, so the calibrated pooled p (which
assumes strength 0.4) is not reliable: it rejects 85% of pools drawn from
the 0.25 null. Because every single-window p is conservative under both
strengths, its nominal Fisher pooled p (0.008) is itself conservative; it is
reported but, by the plan's rule, not counted.

| test | null used | false-positive rate | power | status |
|---|---|---|---|---|
| E4 largest residual eigenvalue | bank + broker-dealer + foreign + market group factors | 0% (single window) | size-gradient factor 0.3: 32% single, 100% pooled | valid |
| E2a pooled unlabelled split | structural null, 14 layers | 2% (50 panels) | | valid |
| C1 share vs eigenvector centrality | k_PA-factor null | 7% | hubs 0.4 / 0.6: 5% / 1% pooled | valid, no power |
| C2 spectral centralization | k_PA-factor null | 1% | leader 0.3 / 0.4: 33% / 85% pooled | valid |

## Confirmatory results

| test | statistic | p | after global correction |
|---|---|---|---|
| E1 bank gain minus best alternative (not counted) | median 0.008 (bank 0.016, bd 0.010, size 0.004, foreign 0.0004); bank largest in 6/7 windows | nominal 0.008 | not counted |
| E2a pooled split of 14 layers (121 FCMs) | ARI 0.24 (null mean 0.21) | 0.33 | not significant |
| E3 leave-one-out AUC | median 0.81 (0.70 to 0.86) | 0.024 | q = 0.069 / 0.082, not robust |
| E4 largest eigenvalue of the residual after bank, bd and foreign blocks | 4.5 to 8.8 | < 1e-5 (calibrated) | robust; Holm across all 52 tests |
| E5a average-linkage ARI, mean over K = 2..8 | median 0.05 | 0.44 | not significant |
| C1 share vs eigenvector centrality of the MST | median 0.14 | 0.15 | not significant |
| C2 spectral centralization of the MST | median 0.12 | 0.36 | not significant |

## Exploratory

- E1: bank x broker-dealer (four groups) gains 2.2% (median), more than bank
  alone; a BESTest-style test with bank labels permuted within broker-dealer
  x foreign x size cells gives pooled p = 2e-6 (a weaker null than the
  structural one).
- E3: an FCM's score is persistent across consecutive windows (rank
  correlation 0.37 to 0.65). Among non-banks in the top score quartile, the
  share of broker-dealers is higher than among all non-banks in 5 of 7
  windows; the share of foreign-owned FCMs is higher in 2014-2023 (43 to 71%
  against 23 to 29%); the share of top-size-tercile FCMs is not higher.
- E4 follow-up (medians over windows): the leading residual eigenvector
  correlates -0.46 with the absolute first-factor loading and 0.10 with size;
  39% of its mass is on the top size tercile (one third if uniform). The
  remaining structure is a further continuous factor (consistent with H1's
  three or more factors), not a size-based core-periphery split.
- E2b (simulation, README Figure 5b): pooling 7 windows raises unlabelled recovery
  from ARI 0.02 to 0.14 at the threshold and to 0.33 at 1.5 times it; at the
  observed strengths (0.19 to 0.80 of the threshold) the expected pooled ARI
  is below 0.1.
- E2c: multilayer modularity (uniform null, Leiden) gives ARI 0.07 with the
  bank label at both couplings.
- E5b/E5c: single-linkage ARI is about 0; the bootstrap-stable MST edges
  (median 13 per window) join two FCMs of the same type 77% of the time, but
  their components barely match the labels (ARI 0.08).

## Reading

The bank / non-bank divide is the most informative of the observable
partitions and can be read off each FCM's correlation profile, but it is
weak, entangled with broker-dealer status and, recently, foreign ownership,
and it sits on top of continuous factor structure that no discrete partition
captures. Methods that must find the groups without labels, single-window or
pooled, cannot do so at these sample sizes, in line with the detectability
analysis.

# Analysis plan: correction across all confirmatory tests

Written after all tests below were run (their p-values are known), so this
plan fixes how they are combined, not which tests exist. Every confirmatory
test pre-registered in the project's plans is included, whether it was
expected to reject or not; none is dropped.

## Families

**Tier 1, core findings (Holm, family-wise error 5%).** All confirmatory tests
of the plans written before the mechanism search
(`analysis_plan.md`, `analysis_plan_bank.md`, `analysis_plan_mechanism.md`,
`analysis_plan_quality.md`, `analysis_plan_events.md`): H1, H3, H4, H5; the
bank-clustering test that amendment B-1 made primary (structural null,
calibrated p) in place of the original H2, which the calibration showed to be
invalid under confounding (H2 is listed but not counted); M1a, M1b, M2a, M2b,
M3a; Q1a (bank inflow), Q1a (non-bank outflow), Q1b, Q2a, Q2b, Q3b; E1.
17 tests.

**Tier 2, mechanism search (Benjamini-Hochberg, false discovery rate 5%).** All
confirmatory tests of the later plans (`analysis_plan_channels.md` onward):
C1a, C2a, P1, F1, R1a, R3, R4, T1, T2, L1a, L2, K1, K2, N1, N2, buffer B1, B2,
D1, E1 (rates), H1 (hedgers). 20 tests.

## Resolution of circular-shift p-values

Circular-shift nulls have 119 to 280 shifts, so their smallest attainable
p-value is 0.004 to 0.008. For tier 2, BH is therefore applied twice: with the
circular-shift p-values as reported, and with Newey-West (HAC) p-values of the
same statistic and direction (normal approximation; permutation-based tests,
R4, N1 and N2, keep their permutation p-values in both). A tier-2 finding is
called robust to the global correction only if its BH q-value is below 0.05
under both.

## Also reported

Holm and BH over all 37 tests together (the most conservative and the most
lenient summaries), with no change to the reading rules above.

## Amendment G-1 (before the MST-integration tests were run)

`analysis_plan_mst_mechanism.md` adds four confirmatory tests (S1, S2, S3u,
S4). They join tier 2, which grows to 24 tests; they have no HAC version, so
the same p-value enters both BH runs. Tier 1 is unchanged. A test that the
plan's calibration shows to be invalid is listed but not counted.

## Amendment G-2 (before the network-extension tests were run)

`analysis_plan_network_extensions.md` adds eight confirmatory tests (X2, X3,
X4, X5a, X5b, X6, X7, X8) to tier 2. Surrogate-, permutation- and shift-based
p-values enter both BH runs unchanged; X6 enters the HAC run with its
Newey-West p-value. A test that its calibration shows to be invalid is listed
but not counted.

## Amendment G-3 (before the community tests were run)

`analysis_plan_communities.md` adds seven confirmatory tests (E1, E2a, E3,
E4, E5a, C1, C2) to tier 2. Surrogate- and permutation-based p-values enter
both BH runs unchanged. A test that its calibration shows to be invalid is
listed but not counted.

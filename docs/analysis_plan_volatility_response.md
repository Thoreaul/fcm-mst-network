# Mechanism plan: why do bank FCMs' customer funds move together?

Status: written after `bank_cluster_results.md` and before any test below was
run. SHA-256 appended to `results/study/plan_sha256.txt`.

Established so far: bank and non-bank FCMs form two co-movement groups beyond
size, broker-dealer status and foreign parent; bank FCMs' customer funds rise
with VIX shocks relative to non-banks (full-sample betas, t = 3.3). Three
mechanisms make different predictions.

| mechanism | idea | prediction |
|---|---|---|
| M1 flight to quality | in stress, customers move funds from independent FCMs to bank-affiliated ones | after VIX shocks, funds flow out of non-banks and into banks: the bank-minus-nonbank growth gap rises and non-bank growth falls |
| M2 margin and product mix | exchanges raise margins with volatility; bank FCMs' clients trade financial futures (equity-volatility driven), non-banks' clients commodities | bank FCMs respond more to VIX and less to commodity volatility (oil, OVX) than non-banks; no outflow from non-banks is needed |
| M3 swap clearing | bank FCMs dominate cleared-swap clearing, whose funds respond to volatility | the bank-VIX response and the bank cluster weaken once swap-clearing FCMs are controlled for or excluded |

The mechanisms are not exclusive; each test below can support or reject one.

## Data (fixed)

- Panel as in the confirmatory study (O segment, links, merger months masked).
- Outcome: y_it = log(1 + g_it), g_it the monthly growth of FCM i's domestic
  customer funds, winsorized at the pooled 1st and 99th percentiles.
- Attributes in month t: bank, bd (FCM-BD), foreign (non-US country), size =
  log market share in t - 1, standardized within the month; swap = 1 if the FCM
  reports cleared-swap customer funds > 0 in month t (data from 2014-01).
- Shocks: dVIX = change in log VIX (primary); dOVX = change in log OVX (from
  2007-07); dGVZ = change in log GVZ (from 2008-07; robustness); dFF = change in
  the federal funds rate (control). FRED monthly averages.

## Tests

M1 (aggregate flows). For each month, value-weighted growth of the bank group and
of the non-bank group over FCMs that report in both t - 1 and t with the same
label (receivers in merger months excluded), and their difference D_t.
Regressions of D_t, bank growth and non-bank growth on dVIX_t and dVIX_{t-1};
the statistic is the sum of the two coefficients. Inference: Newey-West (5 lags)
and a circular-shift null of the dVIX series (shifts of at least 12 months),
one-sided. Confirmatory: (M1a) D sum > 0; (M1b) non-bank sum < 0.

M2 (differential sensitivity, panel). Two-way fixed effects (FCM and month):

    y_it = a_i + c_t + b_V bank_it dVIX_t + b_O bank_it dOVX_t
           + sum over z in {bd, foreign, size} (z_it dVIX_t, z_it dOVX_t) + e_it

on 2007-07..2025-10. Month effects absorb everything common to all FCMs,
so only differential responses are identified. Inference: (i) the t-statistics
of b_V and b_O against their distribution when each FCM's bank label (its modal
label) is permuted among FCMs with the same size tercile, bd and foreign status
(999 permutations); (ii) two-way clustered standard errors (FCM and month;
Cameron, Gelbach and Miller 2011) as a check. Confirmatory: (M2a) b_V > 0;
(M2b) b_O < 0. Robustness: dGVZ in place of dOVX; dVIX alone on 2002-04..2025-10;
adding dFF interactions; normal-score outcome instead of winsorized log growth.

M3 (swap clearing, 2014-01..2025-10). The M2 model with dVIX only, adding
swap_it dVIX_t. Confirmatory (M3a): b_V for bank stays positive with p < 0.05
(label permutation) once swap dVIX is included, i.e. swap clearing does not
account for the bank response. Secondary: the coefficient on swap dVIX and the
change in b_V; the structural-null cluster test of `bank_cluster_results.md` on
the three post-2014 non-overlapping windows with swap-clearing FCMs removed.

Calibration (before reading real-data results). Outcomes simulated on the real
panel structure (same FCMs, months, labels, sizes, missing cells): month effects
plus responses to dVIX and dOVX that depend on bd, foreign and size but not on
bank, Student-t(5) AR(1) noise (coefficient -0.17, as estimated). Rejection rates
at 5% of M2a and M2b by permutation and by clustered SEs, 200 replications. A
test is used as confirmatory only if its rate is at most 7.5%.

Multiplicity: Holm over {M1a, M1b, M2a, M2b, M3a} at 5%.

Decision table:
- M1 supported if M1a and M1b reject.
- M2 supported if M2a and M2b reject.
- M3 rejected as the explanation if M3a rejects (bank response survives).
- Any other pattern is reported as it is, with the mechanism left open.

# Topology and Concentration of Correlation Networks among U.S. Futures Commission Merchants

[![tests](https://github.com/Thoreaul/fcm-mst-network/actions/workflows/tests.yml/badge.svg)](https://github.com/Thoreaul/fcm-mst-network/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

Futures Commission Merchants (FCMs) hold the margin of U.S. futures customers.
This project measures how concentrated the industry is in two different senses
and how the two relate:

* **Stock concentration**: who holds the customer funds (CR4, CR8, HHI).
* **Co-movement concentration**: whether the month-to-month growth of FCMs'
  customer funds is organised around a few central firms. Measured on
  **minimum spanning trees (MSTs)** of rolling-window correlation networks.

Each window has more FCMs than months (n/T > 1), so most of the correlation
matrix is noise, and a single common factor on its own makes the MST
star-shaped. Every topology result is therefore **tested**: against
permutation, cyclic-shift and one-factor null models run through the
identical pipeline, on market-mode-removed correlations, and with
block-bootstrap reliability for every MST edge.

Data: CFTC monthly *Financial Data for FCMs*, 2002–2025 (~33,000 FCM-month
records). Research assistant project at the School of Finance, Shanghai
University of Finance and Economics, advised by Prof. Han Ma. Work in progress.

## Pipeline

```mermaid
flowchart LR
    A[CFTC FCM panel<br/>~33k FCM-months] --> B[Clean + align<br/>dedupe, zero filter]
    B --> C[Market shares<br/>O, S, O+S]
    C --> D[Monthly growth<br/>continuity-checked]
    C --> E[CR4 / CR8 / HHI]
    D --> F[250 rolling 36-month windows<br/>x 6 series]
    F --> G[Pairwise correlations<br/>min 12 common months]
    G --> H[Mantegna distance<br/>sqrt 2 1-rho]
    H --> I[1,500 MSTs]
    I --> J[Node centralities<br/>degree, betweenness, closeness,<br/>eigenvector, Laplacian]
    I --> K[Tree-level indices<br/>Freeman, spectral, Laplacian energy]
    H --> V[Validation<br/>3 null models, block bootstrap,<br/>market-mode removal]
    V --> K
    J --> L[Share vs centrality<br/>within-window rank tests]
    E --> M[HHI vs VIX<br/>ADF, Newey-West, Granger]
```

| step | what is done | where |
|---|---|---|
| Cleaning | parse mixed month formats and text amounts; drop records without FCM ID; drop zero domestic balances; detect duplicate FCM-months; link business transfers recorded under two IDs (one-to-one, audited in `entity_links.csv`) | `io.py`, `panel.py` |
| Shares and growth | shares on the full monthly cross-section; growth only between consecutive reported months and from a positive base | `panel.py` |
| Windows | 36-month windows, one-month step: 250 windows; FCMs need 24 non-missing growth rates and must survive to the window end | `windows.py`, `network.py` |
| Networks | pairwise-complete Spearman (default, robust to single extreme months) or Pearson correlations (min 12 overlapping months), Mantegna distance, Kruskal MST on defined distances only; `raw` and `market_residual` (market mode removed) specifications | `network.py`, `fastnet.py` |
| Centrality | five node centralities, including a closed-form Laplacian centrality checked against the eigenvalue definition | `centrality.py` |
| Tree concentration | Freeman degree / betweenness / closeness centralization; spectral radius and Laplacian energy rescaled between the path and the star | `topology.py` |
| Share vs centrality | within-window Spearman correlations; tests on non-overlapping windows; share quartile profiles; forward partial correlations | `share_centrality.py` |
| Validation | permutation, cyclic-shift and one-factor surrogates (residual bootstrap, so heavy tails are kept) with the same missing-data mask; Monte Carlo p-values; moving-block bootstrap edge support; per-edge noise floor | `validation.py`, `fastnet.py` |
| Econometrics | HHI–VIX merged by month; ADF/KPSS; OLS with Newey–West errors in levels and differences; Granger tests with AIC lag selection | `econometrics.py` |

Definitions and derivations are in [`docs/methodology.md`](docs/methodology.md).

## Main results

All claims below come from tests whose plans were written and hashed before the
tests were run (plans in `docs/analysis_plan_*.md`, hashes and the order in
which they were written in [`docs/preregistration.md`](docs/preregistration.md)),
and every test was first checked on simulated
data for false-positive rate and power. Only aggregate estimates are shown; no
FCM-level data are published. Panel: CFTC *Financial Data for FCMs*, 2002-03 to
2025-10, 179 FCMs.

**In one sentence.** Bank-affiliated and non-bank FCMs form two co-movement
groups because they serve different clients: bank FCMs' customer funds follow
clearing-house margin on financial futures, which rises with equity volatility
and concentrates at the largest bank-affiliated clearing firms, while non-bank
FCMs' funds follow commodity hedging activity; customers do not move money
between the two groups.

### 1. Two co-movement groups, and a response that follows volatility

![Figure 1](docs/figures/fig1_clustering_and_timing.png)

**Figure 1.** (a) In each non-overlapping 36-month window, bank-bank minus
bank-nonbank correlation of FCM growth after removing market,
broker-dealer-group and foreign-group factors with firm-specific loadings
(the structural null). The excess is positive in all 7 windows. The
confirmatory test pools the 7 windows (Fisher's method, calibrated on
simulated confounded data): p < 1e-5, the smallest attainable. Filled points
mark windows that are also significant on their own; most are not, because a
single window has only 36 months, so the per-window test has little power even
when the effect is real. The evidence is the consistency across windows, not
any one window: in simulations where bank status is confounded with
broker-dealer status and foreign parent, a bank factor of loading 0.35 is
detected in 15% of single windows but in 98% of calibrated 7-window pools
(0.25: 5% and 59%). (b)
Response of the bank-minus-nonbank growth gap to a change in log VIX, by
months after the shock (local projections, 95% Newey-West intervals,
2002-04 to 2025-10). A one-s.d. VIX shock widens the gap by about 3.2
percentage points over two months; about 30% reverses by month six. Future
shocks do not predict the gap (p = 0.61), and the gap does not predict VIX
(p = 0.49).

Further core findings: the industry's co-movement has more than one common
factor (parallel analysis, Holm p < 1e-7); top-8 concentration of domestic
customer funds rose from 0.56 to 0.71 (HHI 0.055 to 0.087); crises tighten
co-movement beyond what a one-factor model predicts (p = 0.006, Holm 0.06
after the global correction); larger FCMs are not shown to be more central
than the factor structure implies (p = 0.12).

### 2. What drives the gap

![Figure 2](docs/figures/fig2_volatility_and_margin.png)

**Figure 2.** (a) Bank x shock coefficients in a two-way fixed-effects panel
of FCM growth (114 FCMs, 2008-07 to 2025-10), with broker-dealer, foreign
parent and size each interacted with the shocks; oil (OVX) and gold (GVZ)
volatility are orthogonalized to VIX; 95% intervals from two-way clustered
errors (the gold coefficient has a stratified-permutation p of 0.02). (b)
Share of the gap's VIX response that disappears when each candidate variable
is added, with 90% moving-block bootstrap intervals. Margin rows use the CFTC
Cleared Margin Reports (2014-01 to 2025-10); without March-April 2020 their
shares are 22% (top five) and 17% (all margin). A negative share means the
variable masks part of the response.

**Mechanism.**

1. When equity volatility rises, clearing houses raise initial margin on
   financial futures. Asset managers and hedge funds cut positions at the same
   time (TFF data, t = -2.0), so the extra margin is margin per position.
2. The increase is concentrated at the five largest clearing firms, all bank
   affiliated: their share of customer futures margin rises with VIX
   (t = 2.5), and the gap moves with margin at those firms (+0.51,
   Holm-corrected within its test family p = 0.017) and not with margin elsewhere
   (-0.006).
3. Bank FCMs' customers post that margin as new cash: clearing-house margin
   accounts for 64-82% of the bank inflow after VIX shocks, and there is no
   money beyond it (customer funds minus top-five margin: -0.024).
4. Non-bank FCMs' customer funds follow commodity hedgers' positions in grain
   and energy futures (+0.24, t = 2.9; unrelated to VIX, correlation 0.01),
   not equity volatility.
5. Hence the gap: the two groups' customers face different margin shocks.
   Customers do not move between groups (no dollar transfer, equivalence
   p = 0.78; no outflow from non-banks after the failures of Refco, MF Global
   and Peregrine, p = 0.92, with an outflow of 0.9% of all funds detectable).

What remains open: why margin per position rises more at the largest clearing
firms, and the part of the gap that margin does not account for outside March
2020. Answering either needs client-level margin or positions by FCM and
product, which are not public.

### 3. Does the mechanism shape the network?

![Figure 4](docs/figures/fig4_robustness_and_network.png)

**Figure 4.** (a) Bank excess co-movement beyond the structural null in every
36-month window with a one-month step (248 windows) and in non-overlapping
24- and 48-month windows. It is positive in all of them; the pooled tests at
24 and 48 months give calibrated p = 0.0003 and p < 1e-5. (b) Bank-bank minus
bank-nonbank correlation in the three windows where the margin data exist,
before and after each FCM's growth is purged of the top-five margin and
commodity-hedging factors. The null shifts both factors in time together, so
it keeps their autocorrelation and the loss of degrees of freedom from
purging.

* **Full correlation network.** Purging the two mechanism factors lowers the
  bank excess co-movement (shift-null p = 0.008; robust after the global
  correction). Most of the reduction is in 2017-2020, where it halves the
  excess; it does not depend on March-April 2020, but without the 2017-2020
  window it is not significant (checks added after the result, labelled as
  such).
* **MST.** Bank assortativity of the tree falls in the same direction but
  within the null's range (p = 0.10). The tree keeps one edge per FCM and
  discards most of the pairwise information the full-matrix test uses.
* **Unsupervised split and centrality.** Splitting the MST in two without
  labels (Fiedler vector) does not recover the bank / non-bank divide, and MST
  closeness is unrelated to margin exposure; but simulation shows that neither
  test has power at effect sizes like these (at most 8%), so both are
  uninformative rather than negative.

Details: [`docs/mst_mechanism_results.md`](docs/mst_mechanism_results.md).

### 4. Why unlabelled network methods cannot see the groups, and what else the network shows

![Figure 5](docs/figures/fig5_detectability_and_direction.png)

**Figure 5.** (a) Simulated recovery of a bank block as a function of its
strength relative to the random-matrix (BBP) detectability threshold, with the
real windows' sizes, missing months and labels. Ticks: the seven observed
windows, all below the threshold (0.19 to 0.80 of it). (b) Net directional
connectedness (Diebold-Yilmaz) of three groups of FCMs in rolling 60-month
windows.

* **Detectability.** The bank / non-bank split is a weak two-community
  structure. A test that knows the labels averages over hundreds of bank
  pairs and detects blocks of this size; methods that must find the groups
  themselves (spectral split, MST split, node centrality) recover nothing at
  these strengths, and in simulation not until about three times the
  threshold. The failures of the unlabelled MST tests in section 3 are
  therefore expected, not evidence against the groups.
* **How many labels are needed.** Below the threshold, a score that uses a
  few known bank FCMs still sorts the rest better than chance. A closed-form
  prediction of its accuracy from the block's strength, the window length
  and the number of labels matches simulation to within 0.03 of AUC, while
  unlabelled spectral splits recover nothing (ARI below 0.01). The tests on
  the real windows were not read because their calibration was slightly
  oversized (0.09 against a limit of 0.08). Details:
  [`docs/semisup_results.md`](docs/semisup_results.md).
* **Second market layer.** The same divide appears in foreign-futures customer
  funds (calibrated p = 0.0003; it holds under Holm across all tests), while
  the two layers' MSTs share no more links than chance: the groups persist
  across markets, the specific links do not.
* **Direction.** A directed MST of lead-lag correlations and group-level VARs
  find no lead of banks over non-banks, nor of the five largest bank FCMs
  over other banks after correction.
* **Further factors.** Sharing a designated self-regulatory organisation (a
  proxy for a common clearing relationship; historical clearing-house
  membership is not public) adds little (p = 0.036, not robust); the bank
  effect is unchanged with it. A quarter-end test and two network tests
  failed their pre-registered calibration and are not counted.

Details: [`docs/network_extensions_results.md`](docs/network_extensions_results.md).

### 5. What community methods add

![Figure 6](docs/figures/fig6_partitions_and_pooling.png)

**Figure 6.** (a) Extra variance of the residual correlations explained by
each partition, beyond firm-specific loadings (bars: median over the 7
windows; points: windows). (b) Simulated recovery of the bank groups without
labels when 1, 3 or 7 windows are pooled (debiased sum of squared
correlation matrices); grey band: strengths of the observed windows.

* **Bank is the most informative partition.** It explains more of the
  network than broker-dealer status, size or foreign parent in 6 of 7
  windows, and combining it with broker-dealer status explains more still.
* **Each FCM's correlations predict its bank status** (leave-one-out AUC
  0.81). The non-banks that behave most like banks are more often
  broker-dealers and, after 2014, foreign-owned; they are not the largest
  FCMs.
* **The groups are not the whole structure.** After bank, broker-dealer and
  foreign blocks, a continuous factor aligned with firms' market loadings
  remains (robust after correction); it is not a size-based core-periphery
  split.
* **Pooling does not rescue unlabelled detection.** Pooling 14 windows and
  layers finds no more bank structure than the confounders produce, as
  simulation predicts for the observed strength; hierarchical clustering on
  MST distances and global-position centralities show nothing.

Details: [`docs/communities_results.md`](docs/communities_results.md).

### 6. Does it hold in new data and in the public record?

The CFTC has published eleven monthly reports since the workbook ends. With
them, the most recent 36-month window (2023-10 to 2026-09) was used as a
held-out test of four pre-registered results, with the plan fixed before the
new months were read.

| test | replication | p | Holm (4 tests) |
|---|---|---|---|
| bank excess co-movement (structural null) | 0.055 | 0.018 | 0.072 |
| leave-one-out AUC of the bank label | 0.88 | 0.043 | 0.091 |
| purging margin and hedging factors lowers bank co-movement | -0.046 | 0.030 | 0.091 |
| margin predicts the gap, 11 new months | rank correlation -0.13 | 0.65 | 0.65 |

* The three network results point the same way as before, with effects as
  large as or larger than in the original windows, and each is below 0.05 on
  its own; after the plan's four-test Holm correction none passes, so this
  is a directional, not a formal, replication.
* The time-series margin effect does not predict the eleven new months.
* A formal replication needs a fully new 36-month window, about two more
  years of CFTC data.

Details: [`docs/replication_results.md`](docs/replication_results.md).

**Public record of transfers.** Court orders, SEC filings, CFTC orders and
company releases were collected for 80 FCM exits, successions and mergers.
No transfer detected by the panel's balance-based cleaning is contradicted
by the record, and the cleaning finds two thirds of documented transfers;
adding the missed ones changes neither the bank co-movement result nor the
volatility response. Block transfers of customer accounts stay within the
bank or non-bank group in 13 of 14 cases (3.4 expected by size, p = 6e-9),
so the two groups also form largely separate markets for customer
accounts. Details: [`docs/transfers_results.md`](docs/transfers_results.md).

### 7. How each claim was tested, and why

| claim | method | why this method |
|---|---|---|
| more than one common factor | parallel analysis on EM-PCA with missing data | with more FCMs than months, noise alone produces large eigenvalues; permuted data give the noise benchmark |
| bank clustering | structural confounder null and dyadic regression (MRQAP, double semi-partialling) with a factor-loading covariate, both calibrated on simulated confounded data | bank affiliation overlaps broker-dealer status, foreign parent and size; a plain label permutation had 59-98% false positives in simulation |
| time-series responses (gap, flows, channels) | sums of current and lagged coefficients, Newey-West errors and a circular-shift null of the shock | monthly series are autocorrelated and heavy-tailed; shifting the shock keeps its autocorrelation while breaking its timing |
| bank response in the panel | two-way fixed effects (FCM and month), label permutation within size x broker-dealer x foreign strata, two-way clustered errors | month effects absorb every common shock; stratified permutation stays valid with few clusters (false-positive rate 4-6.5% in calibration) |
| timing | local projections (Jordà 2005), lead and reverse tests | separates response from anticipation and feedback |
| no transfer between groups | dollar-flow decomposition with an equivalence test (Schuirmann 1987); FCM-failure event study against placebo months | a growth-rate gap can arise without any money moving; failures are the case most favourable to flight to quality |
| what explains the response | share of the VIX response absorbed by a candidate, moving-block bootstrap interval | a variable can correlate with flows without accounting for the volatility response |
| whether unlabelled methods could find the groups | random-matrix (BBP) detectability threshold per window, checked by simulation with the real masks | separates "no structure" from "structure too weak for any unlabelled method" |
| which partition describes the network | gain in explained variance of residual correlations per partition, with firm-specific effects; leave-one-out prediction of bank status; residual eigenvalue after the known partitions | a significant bank effect does not say whether bank is the main grouping or what is left |
| direction | minimum spanning arborescence (directed MST) of prewhitened lead-lag correlations; VAR Granger tests with a circular-shift null; Diebold-Yilmaz connectedness | an undirected MST cannot show who leads |
| whether the mechanism shapes the network | purge each FCM's growth of the mechanism factors, recompute the correlation network and its MST; null shifts the factors in time | purging any regressors changes correlations mechanically; shifted factors keep that effect while breaking the link to the real timing |
| the whole project | pre-registration with hashes; Holm for core tests, Benjamini-Hochberg for the mechanism search | later tests were chosen after earlier results |

### 8. Explanations tested and rejected

| explanation | prediction | result |
|---|---|---|
| flight to quality | non-bank outflows, dollar transfer, role for capital | no transfer (p = 0.78); no outflow after FCM failures (p = 0.92); capital irrelevant (p = 0.47) |
| Treasury collateral valuation | gap moves with Treasury returns | p = 0.68 |
| customer P&L | gap moves with stock returns and explains the VIX response | it moves with returns but offsets the VIX response (share -24%) |
| funding liquidity | gap widens with the CP-T-bill spread | only in the 2008 and 2020 crises; not robust to the global correction |
| bank credit lines | gap moves with C&I lending | not robust to the global correction |
| clearing-member add-ons | bank funds exceed clearing-house margin | no (-0.024) |
| buffers outside the top five | more funds per margin dollar, drawn down in stress | no (p = 0.58, 0.27) |
| broker-dealer leverage, the dollar, interest rates | interaction with the VIX response | p = 0.28, 0.46, 0.70 |
| capacity, retail orientation, size of non-banks | heterogeneity among non-bank FCMs | p = 0.21, 0.39, 0.71 |
| Treasury volatility, basis-trade positions | gap responds to rate volatility or leveraged-fund shorts | p = 0.057, 0.15 |
| banks lead non-banks; largest banks lead other banks | lead-lag in a directed MST or a group VAR | p = 0.77, 0.72, 0.057 (not robust) |
| common clearing relationship (shared DSRO) | pairs with the same DSRO co-move beyond bank status | p = 0.036, not robust; bank effect unchanged |
| balance-sheet cost (the 2020-21 SLR exclusion) | bank funds grow faster while Treasuries and reserves are excluded, slower after it expires | no break at expiry (p = 0.44); bank funds fell relative to non-banks during the exclusion; [details](docs/slr_results.md) |
| the bank effect is a G-SIB effect | FCMs of G-SIB groups form a tighter block and respond more to volatility than other bank FCMs | no (p = 0.47, 0.68); [details](docs/bank_label_results.md) |
| clients follow their FCM type when an FCM exits | exiting FCMs' customers move to the same bank / non-bank group | not detectable: monthly balances are 2-3 times noisier than exit balances (p = 0.94); [details](docs/migration_results.md) |
| product mix (financial versus commodity futures) | gap follows relative open-interest growth and explains the VIX response | p = 0.10; explains none of the VIX response; [details](docs/products_results.md) |
| FCM capacity (own funds in customer accounts) | bank FCMs raise their own buffer more when volatility rises, or pre-fund more when customer requirements grow | no (p = 0.34, power 1.0 at 0.25 sd; sign opposite); pre-funding test has no power; [details](docs/own_funds_results.md) |
| FCM capacity (the 2014 residual interest rule) | forced pre-funding of customer margin changes bank and non-bank buffers differently, or moves customer funds to bank FCMs | no (p = 0.47, 0.40); [details](docs/residual_interest_results.md) |
| dealer balance-sheet capacity | bank FCMs' extra VIX response weakens when dealers hold more Treasuries or repo is tight | no (p = 0.98, 0.91; power above 0.8; both estimates have the opposite sign); [details](docs/dealer_capacity_results.md) |
| parent support through subordinated loans | bank broker-dealer FCMs carry more subordinated debt | descriptive only: 98% of bank and 54% of non-bank FCM-years report it, but only 13 non-bank FCMs have readable statements, too few for a test; [details](docs/x17a5_coverage.md) |

### 9. Multiple testing

![Figure 3](docs/figures/fig3_multiple_testing.png)

**Figure 3.** All 52 counted confirmatory tests of the project. Core tests
(17, written before the mechanism search) are Holm-adjusted; mechanism-search,
network and community tests (35) are Benjamini-Hochberg-adjusted twice, with
circular-shift, surrogate or permutation p-values and with HAC p-values, and
the larger q-value is shown. Four further tests failed their pre-registered
calibration and are listed in the results but not counted. Filled: below
0.05. Six results hold under Holm across all 52 tests: more than one factor,
bank clustering, the bank response surviving swap controls, its timing, bank
clustering in the foreign-futures layer, and structure left after the known
partitions. The gap and the bank inflow after VIX shocks reach Holm 0.0498 in
the core family, the resolution limit of the circular-shift test.
Details: [`docs/global_correction_results.md`](docs/global_correction_results.md).

### 10. What this design cannot show

Degree centralization has almost no power at T = 36 (a planted single leader is
found in 5-15% of simulated windows), so the data neither show nor rule out a
dominant FCM. Likewise, the bank / non-bank groups are below the random-matrix
detectability threshold, so no method that does not use the labels (MST
split, spectral split, centrality) can be expected to find them. An undirected MST cannot say which FCM drives another. The
mechanism rests on aggregate margin and position data; client-level evidence
is not public.

Full write-ups: [`study_results.md`](docs/study_results.md),
[`bank_clustering_results.md`](docs/bank_clustering_results.md),
[`volatility_response_results.md`](docs/volatility_response_results.md),
[`flows_capital_timing_results.md`](docs/flows_capital_timing_results.md),
[`failures_robustness_results.md`](docs/failures_robustness_results.md),
[`margin_valuation_results.md`](docs/margin_valuation_results.md),
[`pnl_funding_results.md`](docs/pnl_funding_results.md),
[`margin_concentration_results.md`](docs/margin_concentration_results.md),
[`rates_clients_results.md`](docs/rates_clients_results.md),
[`addons_options_results.md`](docs/addons_options_results.md),
[`intermediaries_dollar_results.md`](docs/intermediaries_dollar_results.md),
[`nonbank_heterogeneity_results.md`](docs/nonbank_heterogeneity_results.md),
[`buffers_client_base_results.md`](docs/buffers_client_base_results.md),
[`mst_mechanism_results.md`](docs/mst_mechanism_results.md),
[`network_extensions_results.md`](docs/network_extensions_results.md),
[`communities_results.md`](docs/communities_results.md).

## Quick start

```bash
git clone https://github.com/Thoreaul/fcm-mst-network.git
cd fcm-mst-network
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Try everything on synthetic data with the same layout as the CFTC workbook
fcm-network synthetic --out data/synthetic
fcm-network run --data data/synthetic/FCM_synthetic.xlsx \
                --vix  data/synthetic/VIXCLS_synthetic.csv \
                --out  results/synthetic

# Real data: keep the files wherever they are (e.g. outside the repo) and
# point to them with environment variables; see data/README.md
export FCM_DATA="/path/to/your/FCM workbook.xls"
export FCM_VIX="/path/to/VIXCLS.csv"
fcm-network run --out results --validate   # add --jobs N to set worker processes
```

A run without validation (3,000 MSTs: 2 specifications) takes about a minute.
`--validate` adds 3 null models x 99 surrogates and 100 bootstrap replicates
for each of 1,500 windows (about 600,000 MSTs, built with a vectorised SciPy
core) and takes roughly 10 minutes on 2 cores; it parallelises across cores. Parameters are in
[`configs/default.yaml`](configs/default.yaml); pass `--config` to change
window length, filters, etc. The exact configuration of each run is saved as
`results/config_used.yaml`.

## Reproducing the study

The whole analysis is one pipeline of 15 stages; each stage answers one
question with one pre-registered plan, and later stages read earlier stages'
outputs.

```bash
# 1. public inputs (FRED, CFTC public reporting API); the CFTC Cleared Margin
#    workbook must be saved from the CFTC website by hand (see the script header)
python scripts/fetch_public_data.py --out inputs \
       --cleared-margin-xlsx "/path/to/CFTC ClearedMarginReport Data.xlsx"

# 2. all stages, from the FCM workbook (not distributed) and the public inputs
python scripts/run_pipeline.py --data "$FCM_DATA" --inputs inputs --results results

python scripts/run_pipeline.py --list                       # stages and their questions
python scripts/run_pipeline.py ... --from margin_valuation  # resume from a stage
python scripts/run_pipeline.py ... --only global_correction figures
```

| stage | question |
|---|---|
| `networks_and_factors` | how many common factors; is there a dominant FCM; do crises tighten co-movement |
| `bank_clustering` | do bank FCMs co-move beyond size, broker-dealer status and foreign parent |
| `volatility_response` | do bank FCMs' funds respond more to volatility shocks |
| `flows_capital_timing` | is it a transfer between groups; does capital matter; does the response follow the shock |
| `failures_robustness` | do non-bank FCMs lose funds when a non-bank FCM fails; robustness checks |
| `margin_valuation` | does clearing-house margin or Treasury valuation explain the response |
| `pnl_funding` | do customer P&L or funding liquidity explain the rest |
| `margin_concentration` | is the margin at the largest clearing firms; buffers, deposits, capacity |
| `rates_clients` | Treasury volatility and leveraged-fund positions |
| `channel_tests` | add-ons, options, intermediaries, the dollar, non-bank heterogeneity, buffers, client base |
| `mst_mechanism` | do the margin and hedging factors organise the network and its MST |
| `network_extensions` | detectability threshold; partial-correlation and directed MSTs; group lead-lag; quarter end; shared DSRO; foreign-futures layer |
| `communities` | competing partitions, pooled windows and layers, leave-one-out prediction, residual structure, hierarchical clustering, global centralities |
| `global_correction` | which results survive correction across all confirmatory tests |
| `figures` | the README figures, from aggregate results only |

Seeds are fixed, so a rerun reproduces every reported number.

The follow-up studies (replication, SLR exclusion, bank label, migration, product mix, documented transfers, own funds, residual interest rule, labels needed, dealer capacity) are run separately, because they need the CFTC
monthly reports published after the workbook ends:

```bash
# append the CFTC "Financial Data for FCMs" monthly files to the workbook
python scripts/extend_panel.py --data "$FCM_DATA" --new-dir /path/to/cftc_monthly/ \
       --out .cache/fcm_panel_ext.xlsx          # FCM-level: never commit
python scripts/run_replication.py --data .cache/fcm_panel_ext.xlsx \
       --inputs inputs --out results/replication
python scripts/run_slr.py --data .cache/fcm_panel_ext.xlsx \
       --inputs inputs --out results/slr     # the 2020-21 SLR exclusion
python scripts/run_bank_label.py --data .cache/fcm_panel_ext.xlsx \
       --macro inputs/macro_monthly.csv --gsib-map .cache/gsib_parent_map.csv \
       --out results/bank_label             # G-SIB parents; map not distributed
python scripts/run_migration.py --data .cache/fcm_panel_ext.xlsx \
       --macro inputs/macro_monthly.csv --out results/migration
python scripts/run_products.py --data .cache/fcm_panel_ext.xlsx \
       --inputs inputs --out results/products
python scripts/run_transfers.py --data .cache/fcm_panel_ext.xlsx \
       --macro inputs/macro_monthly.csv --events .cache/transfer_events.csv \
       --out results/transfers             # coded event list not distributed
python scripts/run_own_funds.py --data .cache/fcm_panel_ext.xlsx \
       --macro inputs/macro_monthly.csv --out results/own_funds
python scripts/run_residual_interest.py --data .cache/fcm_panel_ext.xlsx \
       --macro inputs/macro_monthly.csv --out results/residual_interest
python scripts/run_semisup.py --data .cache/fcm_panel_ext.xlsx --out results/semisup
python scripts/fetch_dealer_capacity.py --out inputs/dealer_capacity_monthly.csv
python scripts/run_dealer_capacity.py --data .cache/fcm_panel_ext.xlsx \
       --macro inputs/macro_monthly.csv --capacity inputs/dealer_capacity_monthly.csv \
       --out results/dealer_capacity     # NY Fed primary dealer statistics, SOFR and EFFR
SEC_USER_AGENT="name email" python scripts/collect_x17a5.py --data .cache/fcm_panel_ext.xlsx --out .cache/x17a5
python scripts/summarize_x17a5.py --x17a5 .cache/x17a5 --out results/x17a5   # descriptive
```

## Outputs

| file | content |
|---|---|
| `summary.md` | headline numbers of the run |
| `tables/cleaning_report.csv` | records dropped at each step |
| `tables/concentration_monthly.csv` | CR4, CR8, HHI, 1/HHI per month and segment |
| `tables/window_topology.csv` | one row per MST: size, filters applied, all tree-level indices, hub |
| `tables/node_centrality.csv.gz` | one row per FCM x window x series: five centralities, degree, market shares, name |
| `tables/mst_edges.csv.gz` | all MST edges with distance and implied correlation |
| `tables/share_centrality_*.csv` | within-window rank correlations and their summary |
| `tables/share_quartile_profile.csv` | mean degree and leaf share by market-share quartile |
| `tables/hub_share_rank.csv` | the most connected FCM in each window and its share rank |
| `tables/validation_null_tests.csv` | per window, statistic and null: observed value, null mean/s.d./5-95% quantiles, z, Monte Carlo p |
| `tables/validation_bootstrap.csv` | per window: n/T, share of edges below the noise floor, mean edge support, hub stability, bootstrap interval of C_D |
| `tables/validation_edge_support.csv.gz` | bootstrap support, correlation and overlap of every MST edge |
| `tables/econ_*.csv` | stationarity tests, HAC regressions, Granger tests |
| `figures/*.png` | concentration, centralization over time (per specification), observed vs null bands, rank correlations, peak MST |

## Tests

```bash
pytest
```

246 tests. Most check results against known answers:

* the star scores 1 and the path is the minimum for every tree-level index;
  random trees fall in between; closed forms match eigenvalue computations;
* the Laplacian-centrality closed form matches networkx's eigenvalue-based
  implementation;
* MST total weight matches SciPy's MST; two independent blocks of FCMs are
  joined by exactly one edge; pairs with too few common months never become
  edges;
* growth rates are not computed across reporting gaps or from a zero base;
  shares sum to one;
* the null models are calibrated: p-values are roughly uniform on pure noise,
  a planted hub is detected, and a pure common factor is *not* flagged
  against the one-factor null; surrogates keep each series' values and
  missing months; the vectorised core reproduces pandas/networkx exactly;
* the econometric helpers recover the true Granger direction in simulated
  data, and HAC errors are wider than HC3 under autocorrelation;
* parallel analysis recovers the number of factors (0-3) in simulated panels
  with missing months; EM-PCA recovers the factor space; the level-matched
  k-factor null reproduces the observed mean correlation; block resampling keeps
  serial dependence and removes cross-firm correlation;
* the size-stratified label permutation keeps label counts per size group and
  detects a planted bank block; a planted merger is found and masked;
* when correlation comes only from broker-dealer status and bank affiliation is
  confounded with it, the size-only test is fooled while the fully stratified,
  structural-null and dyadic (DSP-QAP) tests are not, and they still detect a
  planted bank cluster;
* the two-way fixed-effects shortcut used for fast permutation reproduces a
  full dummy-variable regression; the label-permutation test of bank x shock
  interactions detects a planted bank response and is not fooled by a
  broker-dealer response;
* an end-to-end run on synthetic data.

The confirmatory study also has its own calibration (false-positive rates and
power on simulated windows matched to the data); see `docs/study_results.md`.

## Repository layout

```
src/fcm_network/   package (io, panel, concentration, windows, network,
                   fastnet, validation, centrality, topology,
                   share_centrality, econometrics, plotting, pipeline,
                   cli, synthetic, factors, study, power, bankcluster, mechanism,
                   quality, events, channels, multitest, mstmech, netext, communities)
scripts/           run_pipeline.py (all stages in order), fetch_public_data.py (public inputs),
                   run_study.py (confirmatory study), run_bank_clustering.py (bank cluster),
                   run_volatility_response.py (mechanism), run_flows_capital_timing.py (dollar flows,
                   capital, timing), run_failures_robustness.py (FCM failures, robustness),
                   run_margin_valuation.py (margin and valuation channels),
                   run_pnl_funding.py (customer P&L, funding liquidity),
                   run_margin_concentration.py (top-five margin, buffers, deposits),
                   run_rates_clients.py (Treasury volatility, leveraged funds),
                   run_channel_tests.py (add-ons, options, intermediaries, buffers, client base),
                   run_mst_mechanism.py (mechanism factors and the network / MST),
                   run_network_extensions.py (detectability, directed MSTs, layers, new factors),
                   run_communities.py (community methods),
                   run_global_correction.py (Holm / Benjamini-Hochberg across all tests),
                   make_readme_figures.py (README figures from aggregate results)
tests/             pytest suite
configs/           default parameters
docs/              methodology, pre-registered plans and their hashes, results by stage
notebooks/         walkthrough notebook
data/              raw data goes here (not tracked)
```

## Data sources

The FCM workbook used in the study, and the CFTC monthly files appended to it, are not distributed with this repository.

* CFTC, *Financial Data for FCMs*: <https://www.cftc.gov/MarketReports/financialfcmdata/index.htm>
* FRED, CBOE Volatility Index (VIXCLS) and other macro series: <https://fred.stlouisfed.org/series/VIXCLS>
* CFTC, Cleared Margin Reports: <https://www.cftc.gov/MarketReports/ClearedMarginReports/index.htm>
* CFTC, Traders in Financial Futures and Disaggregated Commitments of Traders: <https://publicreporting.cftc.gov>
* SEC EDGAR Form X-17A-5 audited statements of broker-dealer FCMs (collected by `scripts/collect_x17a5.py`; coverage and description in `docs/x17a5_coverage.md`, no test)
* New York Fed primary dealer statistics and reference rates (via the OFR), for the dealer capacity study
* Bankruptcy-court records, SEC filings, CFTC orders and company releases for FCM transfers (sources listed per event in the local event file; summarised in `docs/transfers_results.md`)
* FSB, lists of global systemically important banks (2011-2025): <https://www.fsb.org/2025/11/2025-list-of-global-systemically-important-banks/>. The assignment of FCMs to parent groups is FCM-level and is not distributed.

## License

MIT. See [LICENSE](LICENSE).

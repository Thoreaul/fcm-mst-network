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

## Findings so far

The confirmatory study follows a plan fixed before the tests were run
([`docs/analysis_plan.md`](docs/analysis_plan.md)); every test was first
checked on simulated windows matched to the data for false-positive rate and
power. Full results: [`docs/study_results.md`](docs/study_results.md). Panel
2002-03 to 2025-10, domestic customer funds, 179 FCMs; inference on the 7
non-overlapping 36-month windows, Holm-adjusted over the five confirmatory tests.

1. **Stock concentration rose in the domestic segment.** Top-8 share of
   domestic segregated funds went from 0.56 to 0.71, top-4 from 0.37 to 0.50,
   HHI from 0.055 to 0.087. The foreign segment was concentrated throughout.
2. **Co-movement has more than one common factor** (Holm p < 1e-7). Parallel
   analysis finds 3 to at least 6 factors per window until 2020 and 1 in
   2020-2023. One factor tracks changes in VIX (t = -5.5), another is seasonal.
3. **Bank and non-bank FCMs form two co-movement groups.** Bank-affiliated
   FCMs co-move more with each other than with non-banks, and non-banks more with
   each other, with cross-type pairs the least correlated. Because bank
   affiliation overlaps with broker-dealer registration and foreign ownership, the
   claim rests on tests that model those attributes, size and each firm's factor
   exposure explicitly and were calibrated first: a structural null (excess
   positive in 7/7 windows, calibrated p < 1e-5) and a dyadic regression with
   double semi-partialling QAP (coefficient positive in 7/7, calibrated
   p < 1e-5). It survives dropping any single FCM, the largest banks or any parent
   country, holds in all 192 specifications tried, before and after 2014, and
   after removing VIX, interest-rate and farm-price shocks. Details:
   [`docs/bank_cluster_results.md`](docs/bank_cluster_results.md).
4. **Mechanism: bank FCMs' customer funds are more sensitive to equity and
   gold volatility.** After a rise in VIX, customer funds grow faster at bank
   FCMs than at non-banks (a one-s.d. shock widens the gap by about 3.2
   percentage points over two months; circular-shift p = 0.004). In a two-way
   fixed-effects panel the bank response survives controls for size,
   broker-dealer status, foreign parent, interest rates, swap clearing and
   capital strength (label-permutation p = 0.006, calibrated beforehand); it
   extends to gold volatility orthogonal to VIX (p = 0.02) but not to oil
   volatility (p = 0.78). The response follows the shock, without anticipation
   (leads p = 0.61) or feedback (p = 0.49). Flight to quality is not supported:
   in dollars the bank inflow is not taken from non-banks, capital strength
   plays no role (p = 0.47), and after the failures of Refco, MF Global and
   Peregrine the remaining non-bank FCMs did not lose funds (p = 0.92; an
   outflow of 0.9% of all funds would have been detected). This sensitivity is
   a separate finding from finding 3: the bank cluster survives removing VIX
   shocks. Bank FCMs' inflows track customer initial margin at the clearing
   houses (Holm p = 0.017), which accounts for 64-81% of their response to VIX;
   it accounts for less of the bank-minus-nonbank gap (48%, or about a fifth
   outside March 2020), and Treasury valuation effects are not found (p = 0.68).
   Customer P&L moves the gap with the stock market but offsets rather than
   explains the volatility response, and funding stress matters only in the
   2008 and 2020 crises. Details: [`docs/mechanism_results.md`](docs/mechanism_results.md),
   [`docs/quality_results.md`](docs/quality_results.md),
   [`docs/events_results.md`](docs/events_results.md),
   [`docs/channels_results.md`](docs/channels_results.md),
   [`docs/pnl_funding_results.md`](docs/pnl_funding_results.md).
5. **Crises tighten co-movement beyond the market factor** (Holm p = 0.017).
   Windows with more crisis months have shorter trees than a one-factor model
   with the same average correlation predicts. The extra tightening is captured
   by the additional common factors.
6. **Larger FCMs are more central, but this is not shown to exceed the factor
   structure** (Holm p = 0.24; inconclusive given moderate power). The 2014
   break test is inconclusive (4 vs 3 windows).
7. **What this design cannot show.** Degree centralization has almost no power
   at T = 36 (a planted single leader is found in 5-15% of simulated windows), so
   the data neither show nor rule out a dominant FCM. Tree length against a
   fitted k-factor null is too sensitive to the null's correlation level to be
   used for confirmatory claims. An undirected MST cannot say which FCM drives
   another.

Earlier exploratory results (one-factor nulls, Pearson vs Spearman, the
VIX-HHI Granger tests and the failure event study) are kept in `results/` of
each run and are not used for claims above.

<!-- After running on the real data:
     cp results/figures/*.png docs/figures/ and uncomment the figures below.
![Concentration](docs/figures/concentration.png)
![Degree centralization vs null models](docs/figures/degree_centralization_vs_null.png)
![Share vs degree](docs/figures/share_degree_rank_corr_market_residual.png)
![Peak MST](docs/figures/mst_peak_centralization.png)
-->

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

193 tests. Most check results against known answers:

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
                   quality, events, channels)
scripts/           run_study.py (confirmatory study), run_bank_followup.py (bank cluster),
                   run_mechanism.py (mechanism), run_quality.py (dollar flows,
                   capital, timing), run_events.py (FCM failures, robustness),
                   run_channels.py (margin and valuation channels),
                   run_pnl_funding.py (customer P&L, funding liquidity)
tests/             pytest suite
configs/           default parameters
docs/              methodology, analysis plan, study results
notebooks/         walkthrough notebook
data/              raw data goes here (not tracked)
```

## Data sources

The FCM workbook used in the study is not distributed with this repository.

* CFTC, *Financial Data for FCMs*: <https://www.cftc.gov/MarketReports/financialfcmdata/index.htm>
* FRED, CBOE Volatility Index (VIXCLS): <https://fred.stlouisfed.org/series/VIXCLS>

## License

MIT. See [LICENSE](LICENSE).

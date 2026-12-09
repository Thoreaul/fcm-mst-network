# Bank and Non-Bank Futures Commission Merchants: Two Co-Movement Groups and the Clearing-Margin Channel

[![tests](https://github.com/Thoreaul/fcm-mst-network/actions/workflows/tests.yml/badge.svg)](https://github.com/Thoreaul/fcm-mst-network/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT%20%7C%20CC%20BY%204.0-green)

Code and results for a study of the customer funds held by U.S. Futures Commission
Merchants (FCMs), 2002-2026, using correlation networks and minimum spanning trees
(MSTs) of FCMs' monthly growth. Research assistant project at the School of Finance,
Shanghai University of Finance and Economics, advised by Prof. Han Ma.

## Overview

**Finding.** Bank-affiliated and non-bank FCMs form two co-movement groups because they
serve different clients. Bank FCMs' customer funds follow clearing-house margin on
financial futures, which rises with equity volatility and is concentrated at the largest
bank-affiliated clearing firms; non-bank FCMs' funds follow commodity hedging. Customers
do not move money between the two groups. The groups are real but weak: they lie below
the threshold at which any network method that does not know the labels can find them.

**How the argument runs.**

1. The industry's co-movement has more than one common factor ([section 1](#1-concentration-and-co-movement-structure)).
2. One of the structures beyond the market factor is a bank / non-bank divide ([section 2](#2-two-co-movement-groups)).
3. Bank FCMs' funds respond more to equity-volatility shocks, after the shock and not before ([section 3](#3-bank-fcms-funds-respond-to-volatility)).
4. The response is clearing-house margin at the five largest clearing firms; non-bank funds follow commodity hedgers; no money moves between groups ([section 4](#4-the-mechanism-clearing-house-margin)).
5. Network methods confirm the groups when the labels are known and cannot find them otherwise, as random-matrix theory predicts for blocks this weak ([section 5](#5-what-network-methods-can-and-cannot-see)).
6. The network results point the same way in a held-out window, and documented transfers of customer accounts stay within groups ([section 6](#6-out-of-sample-and-the-public-record)).

**Testing protocol.** Each confirmatory test was specified in a written plan, hashed
before the test was run; the plans and the full list of tests, including those that found
nothing, are in [`docs/analysis_plans.md`](docs/analysis_plans.md). Each test was checked
on simulated data for its false-positive rate and power before being applied, and all 52
counted tests are corrected for multiple testing together
([section 7](#7-multiple-testing)). Only aggregate statistics are published; no FCM-level
data are in this repository.

**Replication package.** The code in `scripts/` reproduces every number and figure below
from the FCM workbook and public data, stage by stage in the order of this README
(`scripts/run_all.py`; about 1.5 hours on 2 cores). The workbook cannot be
distributed ([data availability](#data-availability-and-provenance)); pseudo data in its
exact layout let every program run without it ([instructions](#instructions-to-replicators)).

## Main results

Panel: CFTC *Financial Data for FCMs*, 2002-03 to 2025-10 (179 FCMs, about 33,000
FCM-months); the held-out window adds the reports to 2026-09.

### 1. Concentration and co-movement structure

* Top-eight concentration of domestic customer funds rose from 0.56 to 0.71 (HHI from
  0.055 to 0.087).
* Each 36-month window has more FCMs than months, so most of a correlation matrix is
  noise and a single common factor alone makes an MST star-shaped. Every network
  statistic is therefore tested against permutation, cyclic-shift and one-factor null
  models run through the same pipeline, on market-mode-removed correlations, with
  block-bootstrap support for every MST edge.
* Co-movement has more than one common factor (parallel analysis, Holm p < 1e-7).
  Larger FCMs are not shown to be more central than the factor structure implies
  (p = 0.12).

Details: [`docs/results/01_factors_and_networks.md`](docs/results/01_factors_and_networks.md).

### 2. Two co-movement groups

![Figure 1](docs/figures/fig1_clustering_and_timing.png)

**Figure 1.** (a) In each non-overlapping 36-month window, bank-bank minus bank-nonbank
correlation of FCM growth after removing market, broker-dealer-group and foreign-group
factors with firm-specific loadings (the structural null). Filled points: windows also
significant on their own. (b) Response of the bank-minus-nonbank growth gap to a change
in log VIX, by months after the shock (local projections, 95% Newey-West intervals).

* The excess correlation is positive in all 7 windows; the pooled test (Fisher's method,
  calibrated on simulated confounded data) gives p < 1e-5, the smallest attainable.
* Bank affiliation overlaps broker-dealer status, foreign parent and size; a plain label
  permutation had 59-98% false positives in simulation, so the null keeps those
  structures and removes only the bank block.
* Single windows have little power (a bank factor of loading 0.35 is detected in 15% of
  simulated windows, in 98% of calibrated 7-window pools); the evidence is the
  consistency across windows. It holds in every rolling 36-month window (248) and in
  24- and 48-month windows (calibrated p = 0.0003 and p < 1e-5).

Details: [`docs/results/02_bank_groups.md`](docs/results/02_bank_groups.md).

### 3. Bank FCMs' funds respond to volatility

* A one-standard-deviation VIX shock widens the bank-minus-nonbank growth gap by about
  3.2 percentage points over two months; about 30% reverses by month six (Figure 1b).
* The response follows the shock: future shocks do not predict the gap (p = 0.61), and
  the gap does not predict VIX (p = 0.49).
* In a two-way fixed-effects panel of FCM growth (114 FCMs, 2008-07 to 2025-10), with
  broker-dealer status, foreign parent and size each interacted with the shocks, the bank
  x VIX interaction remains, also with controls for swap-clearing FCMs (Figure 2a; robust
  to Holm across all 52 tests). Inference permutes the bank label within size x
  broker-dealer x foreign strata, which kept a false-positive rate of 4-6.5% in
  calibration.

Details: [`docs/results/03_volatility_response.md`](docs/results/03_volatility_response.md),
[`docs/results/04_flows_capital_timing.md`](docs/results/04_flows_capital_timing.md).

### 4. The mechanism: clearing-house margin

![Figure 2](docs/figures/fig2_volatility_and_margin.png)

**Figure 2.** (a) Bank x shock coefficients in the two-way fixed-effects panel; oil
(OVX) and gold (GVZ) volatility orthogonalised to VIX; 95% intervals from two-way
clustered errors. (b) Share of the gap's VIX response absorbed when each candidate
variable is added, with 90% moving-block bootstrap intervals. Margin rows use the CFTC
Cleared Margin Reports (2014-01 to 2025-10); without March-April 2020 their shares are
22% (top five) and 17% (all margin).

1. When equity volatility rises, clearing houses raise initial margin on financial
   futures. Asset managers and hedge funds cut positions at the same time (TFF data,
   t = -2.0), so the extra margin is margin per position.
2. The increase is concentrated at the five largest clearing firms, all bank affiliated:
   their share of customer futures margin rises with VIX (t = 2.5), and the gap moves
   with margin at those firms (+0.51, Holm-corrected p = 0.017) and not with margin
   elsewhere (-0.006).
3. Bank FCMs' customers post that margin as new cash: clearing-house margin accounts for
   64-82% of the bank inflow after VIX shocks, and there is no money beyond it (customer
   funds minus top-five margin: -0.024).
4. Non-bank FCMs' funds follow commodity hedgers' positions in grain and energy futures
   (+0.24, t = 2.9), which are unrelated to VIX (correlation 0.01).
5. Customers do not move between groups: no dollar transfer (equivalence p = 0.78) and
   no outflow from non-bank FCMs after the failures of Refco, MF Global and Peregrine
   (p = 0.92, with an outflow of 0.9% of all funds detectable).

Details: [`docs/results/05_failures.md`](docs/results/05_failures.md),
[`docs/results/06_margin_and_valuation.md`](docs/results/06_margin_and_valuation.md),
[`docs/results/07_margin_concentration.md`](docs/results/07_margin_concentration.md),
[`docs/results/08_addons_options.md`](docs/results/08_addons_options.md).

### 5. What network methods can and cannot see

![Figure 3](docs/figures/fig3_robustness_and_network.png)

**Figure 3.** (a) Bank excess co-movement beyond the structural null in every rolling
36-month window and in non-overlapping 24- and 48-month windows. (b) Bank-bank minus
bank-nonbank correlation in the three windows with margin data, before and after each
FCM's growth is purged of the top-five margin and commodity-hedging factors.

* **The mechanism shapes the correlation network.** Purging the two factors lowers the
  bank excess co-movement (shift-null p = 0.008, robust to the global correction), most
  in 2017-2020. In the MST, bank assortativity falls in the same direction but within
  the null's range (p = 0.10): the tree keeps one edge per FCM and discards most of the
  pairwise information.

![Figure 4](docs/figures/fig4_detectability_and_direction.png)

**Figure 4.** (a) Simulated recovery of a bank block against its strength relative to
the random-matrix (BBP) detectability threshold, with the real windows' sizes, missing
months and labels; ticks mark the seven observed windows. (b) Net directional
connectedness (Diebold-Yilmaz) of three groups of FCMs in rolling 60-month windows.

* **The groups are below the detectability threshold.** All seven windows lie at 0.19 to
  0.80 of the threshold. A test that knows the labels averages over hundreds of bank
  pairs and detects blocks of this size; methods that must find the groups themselves
  (spectral split, MST split, node centrality) recover nothing at these strengths, and in
  simulation not until about three times the threshold. Unlabelled MST splits and
  centralities therefore have no power here (at most 8%) and are uninformative, not
  evidence against the groups.
* **A few labels are enough.** A score built from a few known bank FCMs sorts the rest
  better than chance below the threshold. A closed-form prediction of its accuracy from
  the block's strength, the window length and the number of labels matches simulation to
  within 0.03 of AUC, while unlabelled spectral splits reach an ARI below 0.01.
* **Second market layer.** The same divide appears in foreign-futures customer funds
  (calibrated p = 0.0003, robust to Holm across all tests), while the two layers' MSTs
  share no more links than chance: the groups persist across markets, the specific links
  do not.
* **No leader.** Directed MSTs of lead-lag correlations and group VARs find no lead of
  bank over non-bank FCMs.

![Figure 5](docs/figures/fig5_partitions_and_pooling.png)

**Figure 5.** (a) Extra variance of residual correlations explained by each partition,
beyond firm-specific loadings (bars: median over 7 windows). (b) Simulated recovery of
the groups without labels when 1, 3 or 7 windows are pooled.

* Bank status is the most informative partition (6 of 7 windows); each FCM's
  correlations predict its bank status (leave-one-out AUC 0.81). After the bank,
  broker-dealer and foreign blocks, a continuous factor aligned with market loadings
  remains. Pooling windows does not rescue unlabelled detection, as simulation predicts
  for this strength.

Details: [`docs/results/09_mechanism_and_network.md`](docs/results/09_mechanism_and_network.md),
[`docs/results/10_detectability_and_layers.md`](docs/results/10_detectability_and_layers.md),
[`docs/results/11_communities.md`](docs/results/11_communities.md),
[`docs/results/12_labels_needed.md`](docs/results/12_labels_needed.md).

### 6. Out of sample and the public record

The CFTC published eleven monthly reports after the workbook ends. The most recent
36-month window (2023-10 to 2026-09) was used as a held-out test, with the plan fixed
before the new months were read.

| test | held-out estimate | p | Holm (4 tests) |
|---|---|---|---|
| bank excess co-movement (structural null) | 0.055 | 0.018 | 0.072 |
| leave-one-out AUC of the bank label | 0.88 | 0.043 | 0.091 |
| purging margin and hedging factors lowers bank co-movement | -0.046 | 0.030 | 0.091 |
| margin predicts the gap, 11 new months | rank correlation -0.13 | 0.65 | 0.65 |

The three network results point the same way, with effects as large as before; after the
four-test correction none is formally significant, so this is a directional replication.
A formal one needs a fully new window (about two more years of reports).

Court orders, SEC filings, CFTC orders and company releases were collected for 80 FCM
exits, successions and mergers. Block transfers of customer accounts stay within the bank
or non-bank group in 13 of 14 cases (3.4 expected by size, p = 6e-9): the two groups are
also largely separate markets for customer accounts. No transfer detected by the panel's
cleaning is contradicted by the record, and adding the documented transfers it misses
changes neither the bank co-movement result nor the volatility response.

Details: [`docs/results/21_replication.md`](docs/results/21_replication.md),
[`docs/results/22_documented_transfers.md`](docs/results/22_documented_transfers.md).

### 7. Multiple testing

![Figure 6](docs/figures/fig6_multiple_testing.png)

**Figure 6.** All 52 counted confirmatory tests. Core tests (17, written before the
mechanism search) are Holm-adjusted; mechanism, network and community tests (35) are
Benjamini-Hochberg-adjusted twice (resampling and HAC p-values) and the larger q-value
is shown. Filled: below 0.05.

Six results hold under Holm across all 52 tests: more than one factor, bank clustering,
the bank response surviving swap controls, its timing, bank clustering in the
foreign-futures layer, and structure left after the known partitions. Four tests failed
their pre-specified calibration and are not counted.

Details: [`docs/results/13_multiple_testing.md`](docs/results/13_multiple_testing.md).

### 8. Limitations and open questions

* Why margin per position rises more at the largest clearing firms, and the part of the
  gap that margin does not account for outside March 2020, need client-level margin or
  positions by FCM and product, which are not public.
* Degree centralization has almost no power at T = 36, so the data neither show nor rule
  out a dominant FCM; an undirected MST cannot say which FCM drives another.
* Further pre-specified tests (alternative explanations, the meaning of the bank label,
  a data report on broker-dealer statements) are in the
  [appendix](docs/appendix/README.md); none changes the conclusions.

### Methods at a glance

| claim | method | why this method |
|---|---|---|
| more than one common factor | parallel analysis on EM-PCA with missing data | with more FCMs than months, noise alone produces large eigenvalues; permuted data give the benchmark |
| bank clustering | structural confounder null and dyadic regression (MRQAP, double semi-partialling), calibrated on simulated confounded data | bank affiliation overlaps broker-dealer status, foreign parent and size |
| time-series responses | sums of current and lagged coefficients, Newey-West errors, circular-shift null of the shock | monthly series are autocorrelated and heavy-tailed; shifting keeps autocorrelation and breaks timing |
| bank response in the panel | two-way fixed effects, label permutation within strata, two-way clustered errors | month effects absorb common shocks; stratified permutation stays valid with few clusters |
| timing | local projections (Jordà 2005), lead and reverse tests | separates response from anticipation and feedback |
| no transfer between groups | dollar-flow decomposition with an equivalence test (Schuirmann 1987); failure event study against placebo months | a growth-rate gap can arise without money moving |
| what explains the response | share of the VIX response absorbed by a candidate, block-bootstrap interval | correlation with flows is not the same as explaining the volatility response |
| whether unlabelled methods could find the groups | BBP detectability threshold per window, checked by simulation with the real masks | separates "no structure" from "structure too weak to find without labels" |
| whether the mechanism shapes the network | purge growth of the mechanism factors, recompute network and MST; null shifts the factors in time | purging changes correlations mechanically; shifted factors keep that effect |
| the whole project | analysis plans fixed and hashed before each test; Holm for core tests, Benjamini-Hochberg for the mechanism search | later tests were chosen after earlier results |

Definitions and derivations: [`docs/methodology.md`](docs/methodology.md).

## Repository structure

```
src/fcm_network/
  data/         loading and cleaning the CFTC panel, analysis inputs, windows, pseudo and synthetic data
  networks/     correlation networks, MSTs, null models, factor models, concentration (section 1)
  groups/       bank clustering tests, detectability, community methods, labels needed (sections 2, 5)
  mechanism/    volatility response, flows, failures, margin channels, purging (sections 3-5)
  stats/        multiple testing, time-series tests, proportions
  appendix/     code used only by appendix tests
scripts/        one script per stage, numbered in paper order; run_all.py runs them in order
  appendix/     appendix tests
docs/
  results/      one write-up per stage, numbered like the scripts
  appendix/     further pre-specified tests (index: docs/appendix/README.md)
  plans/        the analysis plans, unchanged since hashing
  analysis_plans.md, methodology.md, outputs.md, figures/
data/README.md  layout of the files that are not distributed
tests/          pytest suite
configs/        parameters of the network pipeline
notebooks/      walkthrough on synthetic data
pyproject.toml, uv.lock, .python-version   dependencies and the locked environment
```

## Data availability and provenance

### Statement about rights

The author has legitimate access to, and permission to use, all data used in this study.
The author does **not** have permission to redistribute the FCM workbook: it is used
under a condition set by the project's advisor, Prof. Han Ma (School of Finance, Shanghai
University of Finance and Economics), that the workbook not be redistributed, in whole or
in part. Some data therefore cannot be made publicly available, and the package contains
no FCM-level data, nor any table derived from them at the FCM level. Every result in the
repository is an aggregate statistic.

### Summary of availability

* Some data **cannot be made** publicly available: the FCM workbook, two hand-coded
  files keyed to its FCM identifiers, and one FIA file used only as context in the
  appendix.
* All other data are public and are downloaded by the package's scripts.
* Pseudo data in the exact layout of every input are generated by the package, so that
  every program can be run without the confidential files (see "Instructions").

### The FCM workbook (not distributed)

One workbook, two sheets (`MainData`, `IDlookup`), one row per FCM and month, March 2002
to October 2025. Its columns are listed in [`data/README.md`](data/README.md).

* **Underlying source.** The values come from the CFTC's *Financial Data for Futures
  Commission Merchants*, a monthly public report of each registered FCM's capital and
  customer funds (<https://www.cftc.gov/MarketReports/financialfcmdata/index.htm>; one
  file per month, free, no registration).
* **What the workbook adds.** An identifier that follows an FCM across name changes, a
  bank / non-bank label and the parent's region and country. These are not in the CFTC
  reports.
* **Rebuilding it.** A replicator can assemble the panel from the public monthly reports
  in the layout of `data/README.md`; `scripts/20_extend_panel.py` shows how report files
  are read and appended (it matches FCMs by normalised name). The identifier links, the
  bank label and the parent's country then have to be coded again, from the FCMs' public
  registrations and parent-company filings; a re-coded panel need not match the workbook
  exactly.
* **Later months.** The held-out window (section 6) appends the eleven monthly reports
  from November 2025 to September 2026 with `scripts/20_extend_panel.py`.

### Other files not distributed

* **Documented transfers** (`--events`): exits, successions and mergers of 80 FCMs coded
  from court records, SEC filings, CFTC orders and company releases (each row keeps the
  document's title and URL). Keyed to the workbook's identifiers, so not distributed.
* **FCM-to-G-SIB parent map** (`--gsib-map`, appendix only): whether an FCM's parent is
  on the FSB's list of global systemically important banks. Keyed to the workbook's
  identifiers, so not distributed.

* **FIA monthly volume workbook** (`--fia`, appendix product-mix note only, context, not
  run by `run_all.py`): one month (February 2026) of exchange volume and open interest
  from the Futures Industry Association; not redistributed.

Columns of the first two are in [`data/README.md`](data/README.md).

### Public data

Downloaded by `scripts/00_fetch_public_data.py` unless noted; the results use the vintage
downloaded in early December 2026 (latest observations 1-4 December 2026). FRED series
are revised from time to time, so a new download can differ slightly.

| file in `inputs/` | provider and series | access |
|---|---|---|
| `VIXCLS_monthly.csv`, `macro_monthly.csv` | FRED: VIXCLS (Cboe), OVXCLS, GVZCLS, FEDFUNDS, WPU01 (BLS); daily series averaged by month | fred.stlouisfed.org, free |
| `DGS10_daily.csv` | FRED: DGS10, 10-year Treasury constant-maturity yield (Board of Governors, H.15) | free |
| `IR14270.csv` | FRED: IR14270, import price index for nonmonetary gold (BLS) | free |
| `BOGZ1FL664090005Q.csv`, `BOGZ1FL664190005Q.csv` | FRED: security brokers and dealers' total financial assets and liabilities (Financial Accounts of the U.S., Z.1) | free |
| `DPSLCBW027SBOG.csv`, `CILDCBW027SBOG.csv` | FRED: deposits and C&I loans of large domestic banks (H.8) | free |
| `fred_pnl_funding_daily.csv` | FRED: NASDAQCOM, SP500, DCPF3M, DTB3, NFCI and its subindices, TEDRATE, BAA10Y, DTWEXBGS, DCOILWTICO | free |
| `tff_financial.csv`, `tff_options_futures.csv` | CFTC Traders in Financial Futures, futures-only (gpe5-46if) and futures-and-options (yw9f-hn96) | publicreporting.cftc.gov API, free |
| `disagg_commodities.csv` | CFTC Disaggregated Commitments of Traders, futures-only (72hh-3qpy): corn, soybeans, wheat, WTI, natural gas | publicreporting.cftc.gov API, free |
| `cleared_margin.xlsx`, `cleared_margin_customer_futures.csv` | CFTC Cleared Margin Reports, December 2013 to October 2026 | saved by hand from <https://www.cftc.gov/MarketReports/ClearedMarginReports/index.htm> (the site refuses scripted downloads), then passed to the fetch script |
| `dealer_capacity_monthly.csv` (appendix) | New York Fed primary dealer statistics (PDPOSGST-TOT, PDSORA-UTSETTOT, PDSIRRA-UTSETTOT); OFR short-term funding monitor (SOFR, EFFR) | `scripts/appendix/fetch_dealer_capacity.py`, free |
| none (appendix) | SEC EDGAR Form X-17A-5; FSB lists of G-SIBs | `scripts/appendix/collect_x17a5.py`; fsb.org |

## Dataset list

| data file | source | notes | provided |
|---|---|---|---|
| FCM workbook (`--data`) | CFTC reports, compiled | confidential, see above | no |
| extended workbook (`--data-ext`) | workbook + CFTC reports to 2026-09 | made by `scripts/20_extend_panel.py` | no |
| transfer events (`--events`) | public documents, coded | keyed to workbook IDs | no |
| G-SIB parent map (`--gsib-map`) | FSB lists, coded | keyed to workbook IDs | no |
| FIA volume workbook (`--fia`) | Futures Industry Association | appendix context only | no |
| `inputs/*` | public, table above | made by the fetch scripts | no (downloaded) |
| `pseudo/*` | generated | made by `scripts/make_pseudo_data.py` | no (generated) |

## Computational requirements

### Software

* Python 3.10 or later. The reported results were produced with Python 3.13.18, numpy
  2.5.3, pandas 3.0.5, scipy 1.18.1, networkx 3.7, statsmodels 0.15.0, matplotlib
  3.11.2, python-igraph 1.0.0 and leidenalg 0.12.0.
* `uv.lock` pins a full environment for Python 3.10 to 3.13
  (<https://docs.astral.sh/uv/>). The test suite passes under it on Python 3.10 and
  3.13, and the whole pipeline runs under it on the pseudo data (Python 3.13).
* Optional: `pypdfium2` (extra `x17a5`) for the X-17A-5 data report; `scikit-learn`
  (extra `dev`) for two tests.

### Controlled randomness

Every random draw comes from a NumPy `Generator` created with a fixed seed in the script
or function that uses it (`np.random.default_rng(seed)`); nothing uses a global seed.
Parallel tasks (`--jobs`) each receive their own fixed seed. The network pipeline's seed
is `seed` in [`configs/default.yaml`](configs/default.yaml); Leiden community detection
uses `seed=7` (`scripts/11_communities.py`); the pseudo data use `--seed` (default 0).
Running the same code on the same inputs reproduces every reported number.

### Memory, runtime and storage

Measured on a Linux machine with 2 cores. Peak memory of the whole pipeline on the pseudo
data, whose panel has the size of the real one, was about 700 MB. Public inputs take about
4 MB and all results about 2 MB.

| stages | minutes |
|---|---|
| sections 1-5 and 7 (`run_all.py` core stages; longest: communities 19, mechanism and network 14, detectability 9) | 61 |
| section 6 and labels needed (`--data-ext --events`) | 4 |
| appendix (`--appendix`; longest: bank label 18) | 23 |
| test suite | 3 |

Each part was timed while another run shared the same two cores, so the times are upper
bounds.

## Instructions to replicators

```bash
git clone https://github.com/Thoreaul/fcm-mst-network.git
cd fcm-mst-network
uv sync --locked --extra dev          # the locked environment in .venv
uv run pytest                         # 249 tests, about 3 minutes
```

Without uv: `python -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"`
(versions then follow `pyproject.toml`, not the lock). Every command runs from the
repository root; all paths are relative.

**With the confidential files** (each step's outputs go to `results/<stage>`):

```bash
# 1. public inputs; the CFTC Cleared Margin workbook is saved by hand first
uv run python scripts/00_fetch_public_data.py --out inputs \
       --cleared-margin-xlsx "/path/to/CFTC ClearedMarginReport Data.xlsx"
uv run python scripts/appendix/fetch_dealer_capacity.py --out inputs/dealer_capacity_monthly.csv

# 2. sections 1-5 and 7, and the figures
uv run python scripts/run_all.py --data "/path/to/FCM workbook.xls" --inputs inputs --results results \
       --figures-out docs/figures

# 3. section 6 and the labels-needed test: append the CFTC reports published after the workbook
uv run python scripts/20_extend_panel.py --data "/path/to/FCM workbook.xls" \
       --new-dir /path/to/cftc_monthly/ --out .cache/fcm_panel_ext.xlsx      # FCM-level: never commit
uv run python scripts/run_all.py --data "/path/to/FCM workbook.xls" --inputs inputs --results results \
       --data-ext .cache/fcm_panel_ext.xlsx --events /path/to/transfer_events.csv \
       --only replication labels_needed documented_transfers

# 4. appendix
uv run python scripts/run_all.py --data "/path/to/FCM workbook.xls" --inputs inputs --results results \
       --data-ext .cache/fcm_panel_ext.xlsx --appendix --gsib-map /path/to/gsib_parent_map.csv \
       --only slr migration products own_funds residual_interest dealer_capacity bank_label
```

`run_all.py --list` prints every stage and the question it answers; `--from STAGE`
resumes. Later stages read earlier stages' outputs, so run them in order.

**Without the confidential files**, every program runs on pseudo data:

```bash
uv run python scripts/make_pseudo_data.py --out pseudo
uv run python scripts/run_all.py --data pseudo/FCM_pseudo.xlsx --inputs pseudo/inputs \
       --results pseudo/results --data-ext pseudo/FCM_pseudo_ext.xlsx \
       --events pseudo/transfer_events.csv --appendix --gsib-map pseudo/gsib_parent_map.csv
```

This checks that the code runs end to end (about 2.5 hours on 2 cores, 45 minutes of it in the appendix bank-label test); the numbers
it produces carry no information about real FCMs. The section-1 network pipeline also
runs from the command line on a smaller synthetic workbook
(`fcm-network synthetic --out data/synthetic`, then `fcm-network run`); its output files
are listed in [`docs/outputs.md`](docs/outputs.md).

## List of exhibits

Every number in the README comes from the summary file of the stage named; the figures
are drawn by `scripts/14_figures.py` from aggregate result files only.

| exhibit | program | output files read |
|---|---|---|
| Section 1 | `01_factors_and_networks.py` | `results/study/study_summary.json` |
| Figure 1a, section 2 | `02_bank_groups.py` | `results/bank_clustering/b1_structural_windows.csv`, `b1_structural_summary.json` |
| Figure 1b, section 3 | `03_volatility_response.py`, `04_flows_capital_timing.py` | `results/flows_capital_timing/quality_summary.json` (Q3), `results/volatility_response/mechanism_summary.json` |
| Figure 2a | `05_failures.py` | `results/failures_robustness/events_summary_B.json` (B3) |
| Figure 2b, section 4 | `06_margin_and_valuation.py`, `07_margin_concentration.py`, `08_channel_tests.py`, `appendix/pnl_funding.py` | `results/margin_valuation/channels_summary.json`, `results/margin_concentration/lit_channels_summary.json`, `results/channel_tests/*_summary.json`, `results/pnl_funding/pnl_funding_summary.json` |
| Section 4 (no transfer, failures) | `04_flows_capital_timing.py`, `05_failures.py` | `results/flows_capital_timing/quality_summary.json`, `results/failures_robustness/events_summary_A.json` |
| Figure 3 | `09_mechanism_and_network.py` | `results/mst_mechanism/sens_rolling_structural.csv`, `sens_window_length.csv`, `s1_s2_s4_windows.csv`, `mst_mechanism_summary.json` |
| Figure 4 | `10_detectability_and_layers.py` | `results/network_extensions/x1_recovery_curve.csv`, `x1_windows.csv`, `x5_dy_rolling.csv`, `network_extensions_summary.json` |
| Figure 5 | `11_communities.py` | `results/communities/e_windows.csv`, `e2b_pooled_recovery.csv`, `communities_summary.json` |
| Section 5 (labels needed) | `12_labels_needed.py` | `results/semisup/semisup_summary.json`, `prediction_check.csv` |
| Section 6, table | `21_replication.py` | `results/replication/replication_summary.json` |
| Section 6, transfers | `22_documented_transfers.py` | `results/transfers/transfers_summary.json` |
| Figure 6, section 7 | `13_multiple_testing.py` | `results/global_correction/tier1_holm.csv`, `tier2_bh.csv`, `all_tests.csv` |
| Appendix | `scripts/appendix/*.py` | listed in [`docs/appendix/README.md`](docs/appendix/README.md) |

Programs are under `scripts/`. Each stage's write-up in `docs/results/` (same number)
reports its numbers and names the plan it followed.

## Tests

```bash
uv run pytest
```

249 tests. Most check results against known answers: tree-level indices against the
star and the path; the Laplacian-centrality closed form against networkx; MSTs against
SciPy; the null models' calibration (uniform p-values on noise, a planted hub found, a
pure common factor not flagged); growth rates never computed across reporting gaps;
parallel analysis recovering the number of factors; the stratified and structural tests
not fooled by a confounded broker-dealer structure while still finding a planted bank
block; the fixed-effects shortcut against a full dummy-variable regression; the
closed-form labels-needed prediction against simulation; the pseudo data read by every
loader; and an end-to-end run on synthetic data.

## References

Data:

* Commodity Futures Trading Commission. *Financial Data for Futures Commission
  Merchants*, monthly, 2002-2026. <https://www.cftc.gov/MarketReports/financialfcmdata/index.htm>.
* Commodity Futures Trading Commission. *Cleared Margin Reports*, monthly, 2013-2026.
  <https://www.cftc.gov/MarketReports/ClearedMarginReports/index.htm>.
* Commodity Futures Trading Commission. *Traders in Financial Futures* and *Disaggregated
  Commitments of Traders*, weekly. Public Reporting Environment,
  <https://publicreporting.cftc.gov>.
* Federal Reserve Bank of St. Louis. FRED, series listed under "Public data"; accessed
  December 2026. <https://fred.stlouisfed.org>.
* Federal Reserve Bank of New York. *Primary Dealer Statistics*.
  <https://www.newyorkfed.org/markets/counterparties/primary-dealers-statistics>.
* Office of Financial Research. *Short-term Funding Monitor*.
  <https://www.financialresearch.gov/short-term-funding-monitor/>.
* U.S. Securities and Exchange Commission. EDGAR, Form X-17A-5. <https://www.sec.gov/edgar>.
* Financial Stability Board. *List of Global Systemically Important Banks*, annual.
  <https://www.fsb.org>.

Methods: cited where used in [`docs/methodology.md`](docs/methodology.md).

## Citation and license

Citation metadata: [`CITATION.cff`](CITATION.cff). Code under the MIT License; text and
figures under CC BY 4.0; no data are distributed. See [LICENSE](LICENSE).

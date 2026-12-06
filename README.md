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
    J --> L[Share vs centrality<br/>within-window rank tests]
    E --> M[HHI vs VIX<br/>ADF, Newey-West, Granger]
```

| step | what is done | where |
|---|---|---|
| Cleaning | parse mixed month formats and text amounts; drop records without FCM ID; drop zero domestic balances; detect duplicate FCM-months | `io.py`, `panel.py` |
| Shares and growth | shares on the full monthly cross-section; growth only between consecutive reported months and from a positive base | `panel.py` |
| Windows | 36-month windows, one-month step: 250 windows; FCMs need 24 non-missing growth rates and must survive to the window end | `windows.py`, `network.py` |
| Networks | pairwise-complete Pearson correlations (min 12 overlapping months), Mantegna distance, Kruskal MST on defined distances only | `network.py` |
| Centrality | five node centralities, including a closed-form Laplacian centrality checked against the eigenvalue definition | `centrality.py` |
| Tree concentration | Freeman degree / betweenness / closeness centralization; spectral radius and Laplacian energy rescaled between the path and the star | `topology.py` |
| Share vs centrality | within-window Spearman correlations; tests on non-overlapping windows; share quartile profiles; forward partial correlations | `share_centrality.py` |
| Econometrics | HHI–VIX merged by month; ADF/KPSS; OLS with Newey–West errors in levels and differences; Granger tests with AIC lag selection | `econometrics.py` |

Definitions and derivations are in [`docs/methodology.md`](docs/methodology.md).

## Findings so far

> Numbers below come from the study's analysis of the real CFTC panel. Run the
> pipeline on the data to regenerate them (`results/summary.md`).

1. **Stock concentration rose in the domestic segment.** The top-8 FCMs'
   share of domestic segregated funds (O) went from about 56% in 2002 to
   about 71% in 2025. The foreign segment (S) was concentrated throughout
   (top 8 above 85%).
2. **Larger FCMs sit closer to the centre of the MST.** Within windows, market
   share and MST centrality are positively rank-correlated in 96% of
   windows. The relation is moderate: the most connected FCM is usually a
   mid-sized, agriculture-oriented firm rather than the largest one.
3. **The network is polycentric except around the COVID shock.** Degree
   centralization is low in most windows (several local hubs, no single
   leader). It peaks in the window covering 2020, when one large FCM is
   directly linked to about a third of the tree.
4. **VIX leads concentration, not the other way round.** Granger tests point
   from VIX to domestic HHI. The pipeline re-runs this on first differences
   with AIC-selected lags, and reports the HHI–VIX regressions with
   Newey–West errors in levels and differences (`econ_*.csv`).

<!-- After running on the real data:
     cp results/figures/*.png docs/figures/ and uncomment the figures below.
![Concentration](docs/figures/concentration.png)
![Degree centralization](docs/figures/degree_centralization.png)
![Share vs degree](docs/figures/share_degree_rank_corr.png)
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
fcm-network run --out results
```

A full run (1,500 MSTs) takes under a minute on a laptop. Parameters are in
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
| `tables/econ_*.csv` | stationarity tests, HAC regressions, Granger tests |
| `figures/*.png` | concentration, centralization over time, rank correlations, peak MST |

## Tests

```bash
pytest
```

106 tests. Most check results against known answers:

* the star scores 1 and the path is the minimum for every tree-level index;
  random trees fall in between; closed forms match eigenvalue computations;
* the Laplacian-centrality closed form matches networkx's eigenvalue-based
  implementation;
* MST total weight matches SciPy's MST; two independent blocks of FCMs are
  joined by exactly one edge; pairs with too few common months never become
  edges;
* growth rates are not computed across reporting gaps or from a zero base;
  shares sum to one;
* the econometric helpers recover the true Granger direction in simulated
  data, and HAC errors are wider than HC3 under autocorrelation;
* an end-to-end run on synthetic data.

## Repository layout

```
src/fcm_network/   package (io, panel, concentration, windows, network,
                   centrality, topology, share_centrality, econometrics,
                   plotting, pipeline, cli, synthetic)
tests/             pytest suite
configs/           default parameters
docs/              methodology and derivations
notebooks/         walkthrough notebook
data/              raw data goes here (not tracked)
```

## Data sources

The FCM workbook used in the study is not distributed with this repository.

* CFTC, *Financial Data for FCMs*: <https://www.cftc.gov/MarketReports/financialfcmdata/index.htm>
* FRED, CBOE Volatility Index (VIXCLS): <https://fred.stlouisfed.org/series/VIXCLS>

## License

MIT. See [LICENSE](LICENSE).

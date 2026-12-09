# Outputs of the network pipeline (`fcm-network run`)

The descriptive network pipeline (section 1 of the README) writes these files to its
output folder. They contain FCM-level quantities and must not be committed.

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

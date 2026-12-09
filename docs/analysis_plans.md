# Analysis plans and test record

Every confirmatory test in this project was written into a plan before it was run: the
statistic, sample, direction, inference, calibration requirement and the rule for reading
the result. Each plan's SHA-256 hash and the time it was recorded (UTC) are listed below,
in order, from the project's hash log (`results/study/plan_sha256.txt`); amendments are
separate entries. Plans are in [`plans/`](plans/) and have not changed since hashing.
Labels below are descriptive; some plans were renamed when the code was organised, with
unchanged content, so the hash recorded under the original name still matches.

What this record does and does not show:

* It fixes, for each test, the choices that could otherwise be made after seeing the
  result, and it lists every confirmatory test run, including those that failed their
  calibration or found nothing; all of them enter the multiple-testing correction.
* It is the authors' own record. It was not filed with an external registry, so its
  timing rests on this log and the repository history, not on a third-party timestamp.
* The first plan was written after the authors had worked with the data, and later plans
  were written after earlier results were known; the record constrains each test, not
  the choice of which questions to ask next.

Check a plan: `shasum -a 256 docs/plans/<plan>.md`.

| # | stage | plan file | sha256 (first 16) | recorded (UTC) | matches file now |
|---|---|---|---|---|---|
| 1 | networks and factors | [`analysis_plan.md`](plans/analysis_plan.md) | `82acb73ad2dc58ca` | Mon Dec  7 05:48:53 UTC 2026 | earlier version |
| 2 | networks and factors: amendment 1 | [`analysis_plan.md`](plans/analysis_plan.md) | `e6552e785d8a6ae6` | Mon Dec  7 05:49:25 UTC 2026 | earlier version |
| 3 | networks and factors: amendment 2 | [`analysis_plan.md`](plans/analysis_plan.md) | `03e58fad7e78b450` | Mon Dec  7 05:53:32 UTC 2026 | earlier version |
| 4 | networks and factors: amendment 3 | [`analysis_plan.md`](plans/analysis_plan.md) | `5419f3b13cf04989` | Mon Dec  7 06:06:18 UTC 2026 | yes |
| 5 | bank clustering | [`analysis_plan_bank_clustering.md`](plans/analysis_plan_bank_clustering.md) | `3d3bc19015b41fde` | Mon Dec  7 06:52:10 UTC 2026 | earlier version |
| 6 | bank clustering: amendment B-1 | [`analysis_plan_bank_clustering.md`](plans/analysis_plan_bank_clustering.md) | `09f96853cbdbcb62` | Mon Dec  7 07:03:12 UTC 2026 | yes |
| 7 | volatility response | [`analysis_plan_volatility_response.md`](plans/analysis_plan_volatility_response.md) | `5fc453746fa6599b` | Mon Dec  7 07:29:49 UTC 2026 | yes |
| 8 | flows, capital, timing | [`analysis_plan_flows_capital_timing.md`](plans/analysis_plan_flows_capital_timing.md) | `1b1ef0cad6ba246c` | Mon Dec  7 07:46:46 UTC 2026 | earlier version |
| 9 | flows, capital, timing: amendment Q-1 | [`analysis_plan_flows_capital_timing.md`](plans/analysis_plan_flows_capital_timing.md) | `8d95e0ac8c80e8a0` | Mon Dec  7 07:47:31 UTC 2026 | yes |
| 10 | failures and robustness | [`analysis_plan_failures_robustness.md`](plans/analysis_plan_failures_robustness.md) | `37f008aab5c6090d` | Mon Dec  7 08:07:16 UTC 2026 | yes |
| 11 | margin and valuation | [`analysis_plan_margin_valuation.md`](plans/analysis_plan_margin_valuation.md) | `6916804be7239016` | Mon Dec  7 08:27:59 UTC 2026 | yes |
| 12 | P&L and funding | [`analysis_plan_pnl_funding.md`](plans/analysis_plan_pnl_funding.md) | `04685e71a54b0eab` | Mon Dec  7 08:44:12 UTC 2026 | yes |
| 13 | margin concentration | [`analysis_plan_margin_concentration.md`](plans/analysis_plan_margin_concentration.md) | `b56653adb35af8c8` | Mon Dec  7 17:21:51 UTC 2026 | yes |
| 14 | rates and clients | [`analysis_plan_rates_clients.md`](plans/analysis_plan_rates_clients.md) | `cbc9008adeb538fe` | Mon Dec  7 17:50:56 UTC 2026 | yes |
| 15 | add-ons and options | [`analysis_plan_addons_options.md`](plans/analysis_plan_addons_options.md) | `9960ae1b00db2e44` | Mon Dec  7 21:41:22 UTC 2026 | yes |
| 16 | intermediaries and the dollar | [`analysis_plan_intermediaries_dollar.md`](plans/analysis_plan_intermediaries_dollar.md) | `6f8bffae0b518ea3` | Mon Dec  7 21:43:17 UTC 2026 | yes |
| 17 | non-bank heterogeneity | [`analysis_plan_nonbank_heterogeneity.md`](plans/analysis_plan_nonbank_heterogeneity.md) | `55bcda577481b345` | Mon Dec  7 21:44:09 UTC 2026 | yes |
| 18 | buffers | [`analysis_plan_buffers.md`](plans/analysis_plan_buffers.md) | `92b44e208eceb556` | Mon Dec  7 21:51:30 UTC 2026 | yes |
| 19 | client base | [`analysis_plan_client_base.md`](plans/analysis_plan_client_base.md) | `a9d5da4c6567ff1d` | Mon Dec  7 21:53:16 UTC 2026 | yes |
| 20 | global correction | [`analysis_plan_global_correction.md`](plans/analysis_plan_global_correction.md) | `5c7744d4c5f2ee6b` | Mon Dec  7 22:08:09 UTC 2026 | earlier version |
| 21 | MST and the mechanism | [`analysis_plan_mst_mechanism.md`](plans/analysis_plan_mst_mechanism.md) | `bed60d042ad38089` | Mon Dec  7 23:08:07 UTC 2026 | earlier version |
| 22 | global correction: amendment G-1 | [`analysis_plan_global_correction.md`](plans/analysis_plan_global_correction.md) | `877b39ce9f12f73e` | Mon Dec  7 23:08:07 UTC 2026 | earlier version |
| 23 | MST and the mechanism: amendment S-1 | [`analysis_plan_mst_mechanism.md`](plans/analysis_plan_mst_mechanism.md) | `2197ded0c3bfaf09` | Mon Dec  7 23:10:13 UTC 2026 | yes |
| 24 | network extensions | [`analysis_plan_network_extensions.md`](plans/analysis_plan_network_extensions.md) | `f79d04e939bd6fc6` | Tue Dec  8 01:04:10 UTC 2026 | earlier version |
| 25 | global correction: amendment G-2 | [`analysis_plan_global_correction.md`](plans/analysis_plan_global_correction.md) | `640de180ae5ccb38` | Tue Dec  8 01:04:10 UTC 2026 | earlier version |
| 26 | network extensions: amendment X-1 | [`analysis_plan_network_extensions.md`](plans/analysis_plan_network_extensions.md) | `605ec67a5281cc46` | Tue Dec  8 01:06:18 UTC 2026 | yes |
| 27 | community methods | [`analysis_plan_communities.md`](plans/analysis_plan_communities.md) | `a0c45c004d78831c` | Tue Dec  8 04:07:20 UTC 2026 | yes |
| 28 | global correction: amendment G-3 | [`analysis_plan_global_correction.md`](plans/analysis_plan_global_correction.md) | `2214a93daee5ad61` | Tue Dec  8 04:07:20 UTC 2026 | yes |
| 29 | out-of-sample replication | [`analysis_plan_replication.md`](plans/analysis_plan_replication.md) | `71b69ea9b2ed620e` | Tue Dec  8 21:48:05 UTC 2026 | yes |
| 30 | the 2020-21 SLR exclusion | [`analysis_plan_slr.md`](plans/analysis_plan_slr.md) | `87a987f8d1e618c0` | Tue Dec  8 21:53:18 UTC 2026 | yes |
| 31 | what the bank label stands for | [`analysis_plan_bank_label.md`](plans/analysis_plan_bank_label.md) | `4419f8b41c75377b` | Tue Dec  8 21:57:44 UTC 2026 | yes |
| 32 | customer migration after FCM exits | [`analysis_plan_migration.md`](plans/analysis_plan_migration.md) | `4ba315d1b118d982` | Tue Dec  8 22:01:09 UTC 2026 | yes |
| 33 | product mix | [`analysis_plan_products.md`](plans/analysis_plan_products.md) | `e4ea73bdfc028a1b` | Tue Dec  8 22:03:42 UTC 2026 | earlier version |
| 34 | product mix: amendment P-1 | [`analysis_plan_products.md`](plans/analysis_plan_products.md) | `ec86bc000203a1b6` | Tue Dec  8 22:04:20 UTC 2026 | yes |
| 35 | documented transfers of customer accounts | [`analysis_plan_transfers.md`](plans/analysis_plan_transfers.md) | `b1409d3758a403ce` | Tue Dec  8 22:33:12 UTC 2026 | yes |
| 36 | FCMs' own funds in customer accounts | [`analysis_plan_own_funds.md`](plans/analysis_plan_own_funds.md) | `bc9f7b48075b6144` | Tue Dec  8 22:57:24 UTC 2026 | yes |
| 37 | the 2014 residual interest rule | [`analysis_plan_residual_interest.md`](plans/analysis_plan_residual_interest.md) | `41d490d4a44c04e2` | Tue Dec  8 23:41:20 UTC 2026 | yes |
| 38 | how many labels make the bank block detectable | [`analysis_plan_semisup.md`](plans/analysis_plan_semisup.md) | `07ebb4aa36ba17c5` | Tue Dec  8 23:45:45 UTC 2026 | yes |
| 39 | dealer balance-sheet capacity | [`analysis_plan_dealer_capacity.md`](plans/analysis_plan_dealer_capacity.md) | `fc84f3589a7eb9be` | Tue Dec  8 23:53:31 UTC 2026 | yes |

## Names used in older plans

| name in plan | current name |
|---|---|
| `scripts/run_bank_followup.py` | `scripts/02_bank_groups.py` |
| `scripts/run_mechanism.py` | `scripts/03_volatility_response.py` |
| `scripts/run_quality.py` | `scripts/04_flows_capital_timing.py` |
| `scripts/run_events.py` | `scripts/05_failures.py` |
| `scripts/run_channels.py` | `scripts/06_margin_and_valuation.py` |
| `scripts/run_lit_channels.py` | `scripts/07_margin_concentration.py` |
| `scripts/run_loop.py --round 0/1/2/3/456` | `scripts/08_channel_tests.py --test buffers/addons_options/intermediaries_dollar/nonbank_heterogeneity/client_base` |
| `results/bank_followup, mechanism, quality, events, channels, lit_channels, loop` | `results/bank_clustering, volatility_response, flows_capital_timing, failures_robustness, margin_valuation, margin_concentration, channel_tests` |
| `bank_cluster_results.md, mechanism_results.md, quality_results.md, events_results.md` | `bank_clustering_results.md, volatility_response_results.md, flows_capital_timing_results.md, failures_robustness_results.md` |
| `channels_results.md, lit_channels_results.md` | `margin_valuation_results.md, margin_concentration_results.md` |
| `loop1/2/3_results.md, loop456_results.md` | `addons_options, intermediaries_dollar, nonbank_heterogeneity, buffers_client_base _results.md` |

## Paths after the reorganisation in paper order (December 2026)

The repository was reorganised so that files follow the order of the paper. Plans were
moved unchanged into `docs/plans/` (every hash above still matches); inside the plans, file,
script and module names are those in use when each plan was written. Current names:

| written as | now |
|---|---|
| `scripts/fetch_public_data.py` | `scripts/00_fetch_public_data.py` |
| `scripts/run_study.py` | `scripts/01_factors_and_networks.py` |
| `scripts/run_bank_clustering.py` | `scripts/02_bank_groups.py` |
| `scripts/run_volatility_response.py` | `scripts/03_volatility_response.py` |
| `scripts/run_flows_capital_timing.py` | `scripts/04_flows_capital_timing.py` |
| `scripts/run_failures_robustness.py` | `scripts/05_failures.py` |
| `scripts/run_margin_valuation.py` | `scripts/06_margin_and_valuation.py` |
| `scripts/run_margin_concentration.py` | `scripts/07_margin_concentration.py` |
| `scripts/run_channel_tests.py` | `scripts/08_channel_tests.py` |
| `scripts/run_mst_mechanism.py` | `scripts/09_mechanism_and_network.py` |
| `scripts/run_network_extensions.py` | `scripts/10_detectability_and_layers.py` |
| `scripts/run_communities.py` | `scripts/11_communities.py` |
| `scripts/run_semisup.py` | `scripts/12_labels_needed.py` |
| `scripts/run_global_correction.py` | `scripts/13_multiple_testing.py` |
| `scripts/make_readme_figures.py` | `scripts/14_figures.py` |
| `scripts/extend_panel.py` | `scripts/20_extend_panel.py` |
| `scripts/run_replication.py` | `scripts/21_replication.py` |
| `scripts/run_transfers.py` | `scripts/22_documented_transfers.py` |
| `scripts/run_pipeline.py` | `scripts/run_all.py` |
| `scripts/run_pnl_funding.py` | `scripts/appendix/pnl_funding.py` |
| `scripts/run_rates_clients.py` | `scripts/appendix/rates_clients.py` |
| `scripts/run_slr.py` | `scripts/appendix/slr.py` |
| `scripts/run_bank_label.py` | `scripts/appendix/bank_label.py` |
| `scripts/run_migration.py` | `scripts/appendix/migration.py` |
| `scripts/run_products.py` | `scripts/appendix/products.py` |
| `scripts/run_own_funds.py` | `scripts/appendix/own_funds.py` |
| `scripts/run_residual_interest.py` | `scripts/appendix/residual_interest.py` |
| `scripts/fetch_dealer_capacity.py` | `scripts/appendix/fetch_dealer_capacity.py` |
| `scripts/run_dealer_capacity.py` | `scripts/appendix/dealer_capacity.py` |
| `scripts/collect_x17a5.py` | `scripts/appendix/collect_x17a5.py` |
| `scripts/summarize_x17a5.py` | `scripts/appendix/summarize_x17a5.py` |
| `docs/study_results.md` | `docs/results/01_factors_and_networks.md` |
| `docs/bank_clustering_results.md` | `docs/results/02_bank_groups.md` |
| `docs/volatility_response_results.md` | `docs/results/03_volatility_response.md` |
| `docs/flows_capital_timing_results.md` | `docs/results/04_flows_capital_timing.md` |
| `docs/failures_robustness_results.md` | `docs/results/05_failures.md` |
| `docs/margin_valuation_results.md` | `docs/results/06_margin_and_valuation.md` |
| `docs/margin_concentration_results.md` | `docs/results/07_margin_concentration.md` |
| `docs/addons_options_results.md` | `docs/results/08_addons_options.md` |
| `docs/mst_mechanism_results.md` | `docs/results/09_mechanism_and_network.md` |
| `docs/network_extensions_results.md` | `docs/results/10_detectability_and_layers.md` |
| `docs/communities_results.md` | `docs/results/11_communities.md` |
| `docs/semisup_results.md` | `docs/results/12_labels_needed.md` |
| `docs/global_correction_results.md` | `docs/results/13_multiple_testing.md` |
| `docs/replication_results.md` | `docs/results/21_replication.md` |
| `docs/transfers_results.md` | `docs/results/22_documented_transfers.md` |
| `docs/pnl_funding_results.md` | `docs/appendix/pnl_funding.md` |
| `docs/rates_clients_results.md` | `docs/appendix/rates_clients.md` |
| `docs/intermediaries_dollar_results.md` | `docs/appendix/intermediaries_dollar.md` |
| `docs/nonbank_heterogeneity_results.md` | `docs/appendix/nonbank_heterogeneity.md` |
| `docs/buffers_client_base_results.md` | `docs/appendix/buffers_client_base.md` |
| `docs/slr_results.md` | `docs/appendix/slr.md` |
| `docs/bank_label_results.md` | `docs/appendix/bank_label.md` |
| `docs/migration_results.md` | `docs/appendix/migration.md` |
| `docs/products_results.md` | `docs/appendix/products.md` |
| `docs/own_funds_results.md` | `docs/appendix/own_funds.md` |
| `docs/residual_interest_results.md` | `docs/appendix/residual_interest.md` |
| `docs/dealer_capacity_results.md` | `docs/appendix/dealer_capacity.md` |
| `docs/x17a5_coverage.md` | `docs/appendix/x17a5_coverage.md` |
| `docs/analysis_plan*.md` | `docs/plans/analysis_plan*.md` |
| `docs/preregistration.md` | `docs/analysis_plans.md` |
| `fcm_network.io` | `fcm_network.data.io` |
| `fcm_network.panel` | `fcm_network.data.panel` |
| `fcm_network.windows` | `fcm_network.data.windows` |
| `fcm_network.synthetic` | `fcm_network.data.synthetic` |
| `fcm_network.fastnet` | `fcm_network.networks.fastnet` |
| `fcm_network.network` | `fcm_network.networks.network` |
| `fcm_network.centrality` | `fcm_network.networks.centrality` |
| `fcm_network.topology` | `fcm_network.networks.topology` |
| `fcm_network.validation` | `fcm_network.networks.validation` |
| `fcm_network.share_centrality` | `fcm_network.networks.share_centrality` |
| `fcm_network.concentration` | `fcm_network.networks.concentration` |
| `fcm_network.factors` | `fcm_network.networks.factors` |
| `fcm_network.study` | `fcm_network.networks.study` |
| `fcm_network.power` | `fcm_network.networks.power` |
| `fcm_network.pipeline` | `fcm_network.networks.pipeline` |
| `fcm_network.plotting` | `fcm_network.networks.plotting` |
| `fcm_network.bankcluster` | `fcm_network.groups.bankcluster` |
| `fcm_network.communities` | `fcm_network.groups.communities` |
| `fcm_network.netext` | `fcm_network.groups.extensions` |
| `fcm_network.semisup` | `fcm_network.groups.semisup` |
| `fcm_network.mechanism` | `fcm_network.mechanism.response` |
| `fcm_network.channels` | `fcm_network.mechanism.channels` |
| `fcm_network.quality` | `fcm_network.mechanism.flows` |
| `fcm_network.events` | `fcm_network.mechanism.failures` |
| `fcm_network.mstmech` | `fcm_network.mechanism.purging` |
| `fcm_network.multitest` | `fcm_network.stats.multitest` |
| `fcm_network.econometrics` | `fcm_network.stats.econometrics` |
| `fcm_network.transfers` | `fcm_network.stats.proportions` |
| `fcm_network.slr` | `fcm_network.appendix.slr` |
| `fcm_network.banklabel` | `fcm_network.appendix.bank_label` |
| `fcm_network.migration` | `fcm_network.appendix.migration` |
| `fcm_network.residual_interest` | `fcm_network.appendix.residual_interest` |
| `fcm_network.x17a5` | `fcm_network.appendix.x17a5` |

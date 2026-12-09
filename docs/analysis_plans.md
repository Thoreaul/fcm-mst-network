# Pre-registration record

Every confirmatory test in this project was written into a plan before it was run.
Each plan's SHA-256 hash (labels below are descriptive; the raw record keeps the labels used at the time) and the time it was recorded (UTC) are listed below, in order,
from `results/study/plan_sha256.txt`. Amendments are separate entries. Some plans were
renamed when the code was organised into one pipeline; their content is unchanged, so the
hash recorded under the original name still matches the renamed file. Plans keep the file
and script names they used when written (the mapping is in the last table).

Check a plan: `shasum -a 256 docs/<plan>.md`.

| # | stage | plan file | sha256 (first 16) | recorded (UTC) | matches file now |
|---|---|---|---|---|---|
| 1 | networks and factors | [`analysis_plan.md`](analysis_plan.md) | `82acb73ad2dc58ca` | Mon Dec  7 05:48:53 UTC 2026 | earlier version |
| 2 | networks and factors: amendment 1 | [`analysis_plan.md`](analysis_plan.md) | `e6552e785d8a6ae6` | Mon Dec  7 05:49:25 UTC 2026 | earlier version |
| 3 | networks and factors: amendment 2 | [`analysis_plan.md`](analysis_plan.md) | `03e58fad7e78b450` | Mon Dec  7 05:53:32 UTC 2026 | earlier version |
| 4 | networks and factors: amendment 3 | [`analysis_plan.md`](analysis_plan.md) | `5419f3b13cf04989` | Mon Dec  7 06:06:18 UTC 2026 | yes |
| 5 | bank clustering | [`analysis_plan_bank_clustering.md`](analysis_plan_bank_clustering.md) | `3d3bc19015b41fde` | Mon Dec  7 06:52:10 UTC 2026 | earlier version |
| 6 | bank clustering: amendment B-1 | [`analysis_plan_bank_clustering.md`](analysis_plan_bank_clustering.md) | `09f96853cbdbcb62` | Mon Dec  7 07:03:12 UTC 2026 | yes |
| 7 | volatility response | [`analysis_plan_volatility_response.md`](analysis_plan_volatility_response.md) | `5fc453746fa6599b` | Mon Dec  7 07:29:49 UTC 2026 | yes |
| 8 | flows, capital, timing | [`analysis_plan_flows_capital_timing.md`](analysis_plan_flows_capital_timing.md) | `1b1ef0cad6ba246c` | Mon Dec  7 07:46:46 UTC 2026 | earlier version |
| 9 | flows, capital, timing: amendment Q-1 | [`analysis_plan_flows_capital_timing.md`](analysis_plan_flows_capital_timing.md) | `8d95e0ac8c80e8a0` | Mon Dec  7 07:47:31 UTC 2026 | yes |
| 10 | failures and robustness | [`analysis_plan_failures_robustness.md`](analysis_plan_failures_robustness.md) | `37f008aab5c6090d` | Mon Dec  7 08:07:16 UTC 2026 | yes |
| 11 | margin and valuation | [`analysis_plan_margin_valuation.md`](analysis_plan_margin_valuation.md) | `6916804be7239016` | Mon Dec  7 08:27:59 UTC 2026 | yes |
| 12 | P&L and funding | [`analysis_plan_pnl_funding.md`](analysis_plan_pnl_funding.md) | `04685e71a54b0eab` | Mon Dec  7 08:44:12 UTC 2026 | yes |
| 13 | margin concentration | [`analysis_plan_margin_concentration.md`](analysis_plan_margin_concentration.md) | `b56653adb35af8c8` | Mon Dec  7 17:21:51 UTC 2026 | yes |
| 14 | rates and clients | [`analysis_plan_rates_clients.md`](analysis_plan_rates_clients.md) | `cbc9008adeb538fe` | Mon Dec  7 17:50:56 UTC 2026 | yes |
| 15 | add-ons and options | [`analysis_plan_addons_options.md`](analysis_plan_addons_options.md) | `9960ae1b00db2e44` | Mon Dec  7 21:41:22 UTC 2026 | yes |
| 16 | intermediaries and the dollar | [`analysis_plan_intermediaries_dollar.md`](analysis_plan_intermediaries_dollar.md) | `6f8bffae0b518ea3` | Mon Dec  7 21:43:17 UTC 2026 | yes |
| 17 | non-bank heterogeneity | [`analysis_plan_nonbank_heterogeneity.md`](analysis_plan_nonbank_heterogeneity.md) | `55bcda577481b345` | Mon Dec  7 21:44:09 UTC 2026 | yes |
| 18 | buffers | [`analysis_plan_buffers.md`](analysis_plan_buffers.md) | `92b44e208eceb556` | Mon Dec  7 21:51:30 UTC 2026 | yes |
| 19 | client base | [`analysis_plan_client_base.md`](analysis_plan_client_base.md) | `a9d5da4c6567ff1d` | Mon Dec  7 21:53:16 UTC 2026 | yes |
| 20 | global correction | [`analysis_plan_global_correction.md`](analysis_plan_global_correction.md) | `5c7744d4c5f2ee6b` | Mon Dec  7 22:08:09 UTC 2026 | earlier version |
| 21 | MST and the mechanism | [`analysis_plan_mst_mechanism.md`](analysis_plan_mst_mechanism.md) | `bed60d042ad38089` | Mon Dec  7 23:08:07 UTC 2026 | earlier version |
| 22 | global correction: amendment G-1 | [`analysis_plan_global_correction.md`](analysis_plan_global_correction.md) | `877b39ce9f12f73e` | Mon Dec  7 23:08:07 UTC 2026 | earlier version |
| 23 | MST and the mechanism: amendment S-1 | [`analysis_plan_mst_mechanism.md`](analysis_plan_mst_mechanism.md) | `2197ded0c3bfaf09` | Mon Dec  7 23:10:13 UTC 2026 | yes |
| 24 | network extensions | [`analysis_plan_network_extensions.md`](analysis_plan_network_extensions.md) | `f79d04e939bd6fc6` | Tue Dec  8 01:04:10 UTC 2026 | earlier version |
| 25 | global correction: amendment G-2 | [`analysis_plan_global_correction.md`](analysis_plan_global_correction.md) | `640de180ae5ccb38` | Tue Dec  8 01:04:10 UTC 2026 | earlier version |
| 26 | network extensions: amendment X-1 | [`analysis_plan_network_extensions.md`](analysis_plan_network_extensions.md) | `605ec67a5281cc46` | Tue Dec  8 01:06:18 UTC 2026 | yes |
| 27 | community methods | [`analysis_plan_communities.md`](analysis_plan_communities.md) | `a0c45c004d78831c` | Tue Dec  8 04:07:20 UTC 2026 | yes |
| 28 | global correction: amendment G-3 | [`analysis_plan_global_correction.md`](analysis_plan_global_correction.md) | `2214a93daee5ad61` | Tue Dec  8 04:07:20 UTC 2026 | yes |
| 29 | out-of-sample replication | [`analysis_plan_replication.md`](analysis_plan_replication.md) | `71b69ea9b2ed620e` | Tue Dec  8 21:48:05 UTC 2026 | yes (hash also sent in the project chat before the run) |
| 30 | the 2020-21 SLR exclusion | [`analysis_plan_slr.md`](analysis_plan_slr.md) | `87a987f8d1e618c0` | Tue Dec  8 21:53:18 UTC 2026 | yes (hash also sent in the project chat before the run) |
| 31 | what the bank label stands for | [`analysis_plan_bank_label.md`](analysis_plan_bank_label.md) | `4419f8b41c75377b` | Tue Dec  8 21:57:44 UTC 2026 | yes (hash also sent in the project chat before the run) |
| 32 | customer migration after FCM exits | [`analysis_plan_migration.md`](analysis_plan_migration.md) | `4ba315d1b118d982` | Tue Dec  8 22:01:09 UTC 2026 | yes (hash also sent in the project chat before the run) |
| 33 | product mix | [`analysis_plan_products.md`](analysis_plan_products.md) | `e4ea73bdfc028a1b` | Tue Dec  8 22:03:42 UTC 2026 | earlier version |
| 34 | product mix: amendment P-1 | [`analysis_plan_products.md`](analysis_plan_products.md) | `ec86bc000203a1b6` | Tue Dec  8 22:04:20 UTC 2026 | yes (hash also sent in the project chat before the run) |
| 35 | documented transfers of customer accounts | [`analysis_plan_transfers.md`](analysis_plan_transfers.md) | `b1409d3758a403ce` | Tue Dec  8 22:33:12 UTC 2026 | yes (hash also sent in the project chat before the run) |
| 36 | FCMs' own funds in customer accounts | [`analysis_plan_own_funds.md`](analysis_plan_own_funds.md) | `bc9f7b48075b6144` | Tue Dec  8 22:57:24 UTC 2026 | yes (hash also sent in the project chat before the run) |
| 37 | the 2014 residual interest rule | [`analysis_plan_residual_interest.md`](analysis_plan_residual_interest.md) | `41d490d4a44c04e2` | Tue Dec  8 23:41:20 UTC 2026 | yes (hash also sent in the project chat before the run) |
| 38 | how many labels make the bank block detectable | [`analysis_plan_semisup.md`](analysis_plan_semisup.md) | `07ebb4aa36ba17c5` | Tue Dec  8 23:45:45 UTC 2026 | yes (hash also sent in the project chat before the run) |
| 39 | dealer balance-sheet capacity | [`analysis_plan_dealer_capacity.md`](analysis_plan_dealer_capacity.md) | `fc84f3589a7eb9be` | Tue Dec  8 23:53:31 UTC 2026 | yes (hash also sent in the project chat before the run) |

## Names used in older plans

| name in plan | current name |
|---|---|
| `scripts/run_bank_followup.py` | `scripts/run_bank_clustering.py` |
| `scripts/run_mechanism.py` | `scripts/run_volatility_response.py` |
| `scripts/run_quality.py` | `scripts/run_flows_capital_timing.py` |
| `scripts/run_events.py` | `scripts/run_failures_robustness.py` |
| `scripts/run_channels.py` | `scripts/run_margin_valuation.py` |
| `scripts/run_lit_channels.py` | `scripts/run_margin_concentration.py` |
| `scripts/run_loop.py --round 0/1/2/3/456` | `scripts/run_channel_tests.py --test buffers/addons_options/intermediaries_dollar/nonbank_heterogeneity/client_base` |
| `results/bank_followup, mechanism, quality, events, channels, lit_channels, loop` | `results/bank_clustering, volatility_response, flows_capital_timing, failures_robustness, margin_valuation, margin_concentration, channel_tests` |
| `bank_cluster_results.md, mechanism_results.md, quality_results.md, events_results.md` | `bank_clustering_results.md, volatility_response_results.md, flows_capital_timing_results.md, failures_robustness_results.md` |
| `channels_results.md, lit_channels_results.md` | `margin_valuation_results.md, margin_concentration_results.md` |
| `loop1/2/3_results.md, loop456_results.md` | `addons_options, intermediaries_dollar, nonbank_heterogeneity, buffers_client_base _results.md` |

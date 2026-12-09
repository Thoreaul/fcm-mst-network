# Results by stage

One write-up per stage of the analysis, numbered like the scripts in `scripts/`. Each
reports the calibration of its tests before their results, and links to its
pre-specified plan in [`../plans/`](../plans/). The README summarises them in the order
of the argument; these documents are the full record, including tests that are not
carried into the main text.

| README section | write-up | script |
|---|---|---|
| 1. Concentration and co-movement structure | [`01_factors_and_networks.md`](01_factors_and_networks.md) | `scripts/01_factors_and_networks.py` |
| 2. Two co-movement groups | [`02_bank_groups.md`](02_bank_groups.md) | `scripts/02_bank_groups.py` |
| 3. Bank FCMs' funds respond to volatility | [`03_volatility_response.md`](03_volatility_response.md), [`04_flows_capital_timing.md`](04_flows_capital_timing.md) | `scripts/03_volatility_response.py`, `scripts/04_flows_capital_timing.py` |
| 4. The mechanism: clearing-house margin | [`05_failures.md`](05_failures.md), [`06_margin_and_valuation.md`](06_margin_and_valuation.md), [`07_margin_concentration.md`](07_margin_concentration.md), [`08_addons_options.md`](08_addons_options.md) | `scripts/05_failures.py` to `scripts/08_channel_tests.py` |
| 5. What network methods can and cannot see | [`09_mechanism_and_network.md`](09_mechanism_and_network.md), [`10_detectability_and_layers.md`](10_detectability_and_layers.md), [`11_communities.md`](11_communities.md), [`12_labels_needed.md`](12_labels_needed.md) | `scripts/09_mechanism_and_network.py` to `scripts/12_labels_needed.py` |
| 6. Out of sample and the public record | [`21_replication.md`](21_replication.md), [`22_documented_transfers.md`](22_documented_transfers.md) | `scripts/21_replication.py`, `scripts/22_documented_transfers.py` |
| 7. Multiple testing | [`13_multiple_testing.md`](13_multiple_testing.md) | `scripts/13_multiple_testing.py` |

Further pre-specified tests are in the [appendix](../appendix/README.md).

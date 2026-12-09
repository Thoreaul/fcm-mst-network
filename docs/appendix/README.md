# Appendix: further pre-specified tests

The main text (the repository README) follows one line of argument. This appendix
collects the other pre-specified tests: alternative explanations that were tested and
rejected, tests of the bank label's meaning, and one data report. Each has its plan in
[`../plans/`](../plans/) and its hash in [`../analysis_plans.md`](../analysis_plans.md);
none changes the main conclusions. Tests whose calibration failed are reported in the
documents below and are not counted anywhere.

## Alternative explanations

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
| balance-sheet cost (the 2020-21 SLR exclusion) | bank funds grow faster while Treasuries and reserves are excluded, slower after it expires | no break at expiry (p = 0.44); bank funds fell relative to non-banks during the exclusion; [details](slr.md) |
| the bank effect is a G-SIB effect | FCMs of G-SIB groups form a tighter block and respond more to volatility than other bank FCMs | no (p = 0.47, 0.68); [details](bank_label.md) |
| clients follow their FCM type when an FCM exits | exiting FCMs' customers move to the same bank / non-bank group | not detectable: monthly balances are 2-3 times noisier than exit balances (p = 0.94); [details](migration.md) |
| product mix (financial versus commodity futures) | gap follows relative open-interest growth and explains the VIX response | p = 0.10; explains none of the VIX response; [details](products.md) |
| FCM capacity (own funds in customer accounts) | bank FCMs raise their own buffer more when volatility rises, or pre-fund more when customer requirements grow | no (p = 0.34, power 1.0 at 0.25 sd; sign opposite); pre-funding test has no power; [details](own_funds.md) |
| FCM capacity (the 2014 residual interest rule) | forced pre-funding of customer margin changes bank and non-bank buffers differently, or moves customer funds to bank FCMs | no (p = 0.47, 0.40); [details](residual_interest.md) |
| dealer balance-sheet capacity | bank FCMs' extra VIX response weakens when dealers hold more Treasuries or repo is tight | no (p = 0.98, 0.91; power above 0.8; both estimates have the opposite sign); [details](dealer_capacity.md) |
| parent support through subordinated loans | bank broker-dealer FCMs carry more subordinated debt | descriptive only: 98% of bank and 54% of non-bank FCM-years report it, but only 13 non-bank FCMs have readable statements, too few for a test; [details](x17a5_coverage.md) |

## Documents

| topic | document | script |
|---|---|---|
| customer P&L and funding liquidity | [`pnl_funding.md`](pnl_funding.md) | `scripts/appendix/pnl_funding.py` |
| Treasury volatility and leveraged-fund positions | [`rates_clients.md`](rates_clients.md) | `scripts/appendix/rates_clients.py` |
| intermediaries and the dollar | [`intermediaries_dollar.md`](intermediaries_dollar.md) | `scripts/08_channel_tests.py --test intermediaries_dollar` |
| heterogeneity among non-bank FCMs | [`nonbank_heterogeneity.md`](nonbank_heterogeneity.md) | `scripts/08_channel_tests.py --test nonbank_heterogeneity` |
| buffers outside the top five; client base | [`buffers_client_base.md`](buffers_client_base.md) | `scripts/08_channel_tests.py --test buffers`, `--test client_base` |
| the 2020-21 SLR exclusion | [`slr.md`](slr.md) | `scripts/appendix/slr.py` |
| G-SIB parents versus other bank FCMs | [`bank_label.md`](bank_label.md) | `scripts/appendix/bank_label.py` |
| where customers of exiting FCMs go | [`migration.md`](migration.md) | `scripts/appendix/migration.py` |
| product mix | [`products.md`](products.md) | `scripts/appendix/products.py` |
| FCMs' own funds in customer accounts | [`own_funds.md`](own_funds.md) | `scripts/appendix/own_funds.py` |
| the 2014 residual interest rule | [`residual_interest.md`](residual_interest.md) | `scripts/appendix/residual_interest.py` |
| dealer balance-sheet capacity | [`dealer_capacity.md`](dealer_capacity.md) | `scripts/appendix/fetch_dealer_capacity.py`, `scripts/appendix/dealer_capacity.py` |
| broker-dealer FCMs' audited statements (data report) | [`x17a5_coverage.md`](x17a5_coverage.md) | `scripts/appendix/collect_x17a5.py`, `scripts/appendix/summarize_x17a5.py` |

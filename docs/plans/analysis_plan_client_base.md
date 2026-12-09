# Analysis plan, loop rounds 4 to 6: credit lines, cost of idle cash, hedgers

Written before any regression below was run. Looked at beforehand: coverage of
FRED CILDCBW027SBOG (C&I loans, domestically chartered commercial banks,
weekly, 1973 onward; a large-bank series was not found) and of CFTC
Disaggregated (futures only) producer/merchant positions in CBOT corn,
soybeans and SRW wheat and NYMEX WTI and natural gas (June 2006 onward). No
outcome was examined. Inference as before (Newey-West 5 lags; circular shift
of the regressor or state of interest). Holm over the three confirmatory tests
D1, E1 and H1.

## Round 4. Banks as liquidity providers (Kashyap, Rajan and Stein 2002;
Ivashina and Scharfstein 2010)

Clients of bank-affiliated FCMs can meet margin calls by drawing on credit
lines or deposits at the parent bank; draws on credit lines surge in stress.
Prediction: bank FCM inflows and the gap rise with C&I loan growth.

* **D1 (confirmatory, > 0).** Gap on dCI(t), dCI(t - 1) (change in log
  month-end CILDCBW027SBOG) and dVIX(t), dVIX(t - 1), 2002-04 to 2025-10; sum of
  the dCI coefficients. Also for the bank inflow TB, the share of the VIX
  response absorbed, and without crisis months.

## Round 5. The cost of idle cash (inventory theory of money demand, Baumol
1952, Tobin 1956; Nagel 2016)

When interest rates are high, holding idle cash is costly, so customers keep
less above the requirement and must bring new cash when margin rises.
Prediction: the gap's response to VIX is larger when the federal funds rate is
higher.

* **E1 (confirmatory, > 0).** interaction_test of the gap on dVIX with the
  standardized federal funds rate (FRED FEDFUNDS, already in the project) as
  the state, 2002-04 to 2025-10. Also without crisis months.

## Round 6. Who non-bank customers are: commodity hedgers (Keynes 1930;
Hirshleifer 1988)

If non-bank FCMs mainly serve commercial hedgers in agricultural and energy
futures, their customer funds follow hedging activity in those markets rather
than equity volatility.

* **H1 (confirmatory, > 0).** Non-bank FCMs' value-weighted growth g0 on
  dHedge(t), dHedge(t - 1) (change in log producer/merchant gross positions,
  long + short, summed over the five contracts, last report of the month) and
  dVIX(t), dVIX(t - 1), 2006-08 to 2025-10. Also for bank FCMs' growth g1
  (descriptive; the hedger channel predicts a smaller coefficient there) and
  without crisis months.

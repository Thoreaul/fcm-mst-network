# Analysis plan: do customers outside the largest FCMs hold larger buffers?

Written before any statistic below was computed.

## Hypothesis

Customers outside the largest clearing firms keep more money in their accounts
per dollar of required margin in normal times, and draw on it when margin
rises; customers of the largest (bank-affiliated) firms keep little beyond the
requirement and add new cash.

## Data

* Top-five FCMs each month: the five largest FCMs by domestic plus Part 30
  customer funds (O + S) that month, as a proxy for the five largest parent
  firms in the Cleared Margin Reports (a parent with two FCMs would make this
  imperfect). Their bank labels are reported.
* IM5 = customer futures initial margin x "Top5 % Futures"; IMr = the rest.
* R_top(t) = sum of O + S of the top-five FCMs / IM5(t); R_rest(t) = sum of
  O + S of all other FCMs / IMr(t). Month-end, 2013-12 to 2025-10.
* Caveat: customer funds include open-trade equity, options and Part 30 funds
  at exchanges not covered by the Cleared Margin Reports, so ratios above one
  are expected; the test compares the two groups, not the levels.

## Tests

* **B1 (confirmatory, one-sided > 0).** Mean of log(R_rest / R_top) over
  months; Newey-West t (12 lags).
* **B2 (confirmatory, one-sided < 0).** Change in log(R_rest / R_top) on dVIX(t),
  dVIX(t - 1): sum of coefficients; circular shift of dVIX. Buffers outside the
  top five are drawn down when volatility rises.
* Both repeated with domestic funds (O) only, and without 2020-03 and 2020-04
  (B2).

Holm over B1 and B2.

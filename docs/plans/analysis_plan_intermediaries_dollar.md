# Analysis plan, loop round 2: intermediary balance sheets and the dollar

Written before any regression below was run. Looked at beforehand: coverage of
FRED BOGZ1FL664090005Q and BOGZ1FL664190005Q (security brokers and dealers,
total financial assets and total liabilities, quarterly, 1945 onward) and of
DTWEXBGS (broad dollar index, 2006 onward). No outcome was examined.

## Theory

1. **Intermediary leverage** (Adrian, Etula and Muir 2014; He, Kelly and Manela
   2017): broker-dealer deleveraging marks bad times for intermediaries. If the
   bank premium reflects intermediary stress rather than volatility as such,
   the gap rises when broker-dealers deleverage, and leverage absorbs part of
   the VIX response.
2. **The dollar and foreign bank balance sheets** (Avdjiev, Du, Koch and Shin
   2019): a stronger dollar tightens the balance sheets of non-US banks. Bank
   FCMs with a foreign parent should then take in less customer money than
   US-parent bank FCMs when the dollar strengthens.

## Tests

* **K1 (confirmatory, one-sided < 0).** Quarterly, 2002Q2 to 2025Q3. Outcome:
  sum of the monthly bank-minus-nonbank gaps in the quarter. Regressors:
  change in log broker-dealer leverage, assets / (assets - liabilities), and
  the quarterly sum of dVIX, with quarter-of-year dummies; Newey-West (4 lags);
  circular shift of the leverage change (minimum shift 4 quarters). Also: the
  share of the VIX coefficient absorbed by leverage (VIX coefficient with and
  without it), and the same without 2008Q3 to 2009Q1 and 2020Q1 to 2020Q2.
* **K2 (confirmatory, one-sided < 0).** Monthly, 2006-02 to 2025-10. Outcome:
  value-weighted growth of foreign-parent bank FCMs minus US-parent bank FCMs.
  Regressors: dUSD(t), dUSD(t - 1) (change in log month-end DTWEXBGS) and
  dVIX(t), dVIX(t - 1); sum of the dUSD coefficients; Newey-West (5 lags);
  circular shift of dUSD. Also without the crisis months.

Holm over K1 and K2.

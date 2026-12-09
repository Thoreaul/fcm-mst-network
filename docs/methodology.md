# Methodology

This note gives the definitions behind every number the pipeline produces,
the derivations of the normalisations, and the reasons for the implementation
choices. Notation: FCMs are indexed by $i$, months by $t$; a window $W$ is a
set of 36 consecutive months.

## 1. Data and sample

* Source: CFTC *Financial Data for FCMs*, monthly, compiled into one panel
  workbook with a `MainData` sheet (one row per FCM-month) and an `IDlookup`
  sheet (FCM ID to name).
* Two balance series per FCM-month (column letters of the original sheet):
  * **O**: customer segregated funds required under CEA §4d(a)(2) (customers
    trading on U.S. exchanges);
  * **S**: secured amount required under CFTC Part 30 (customers trading on
    foreign exchanges);
  * **O + S**: total customer funds held.
* Sample: from 2002-03, the first month with FCM identifiers. FCM-months with
  $O = 0$ are dropped (configurable). Exact duplicate rows are removed and
  conflicting (FCM, month) duplicates are reported and resolved by keeping the
  last record.

**Business transfers recorded under two IDs.** The compilers keep a pure
renaming under one ID, but some transfers of an FCM business to another legal
entity appear as one ID ending and another starting (Merrill Lynch Pierce
Fenner & Smith → BofA Securities in 2019, JP Morgan Futures → JP Morgan
Securities in 2011). Left alone, the successor enters the networks only once
it has 24 months of data, so its arrival shows up as a sudden structural
change. A pair is linked into one series when FCM A's last month is t, FCM B's
first month is t+1, B's first domestic balance is within 2/3–3/2 of A's last
one, and the match is unique in both directions (an exit with two candidate
successors, or an entry with two candidate predecessors, is not linked).
Chains are followed to the latest ID. Every link is listed in
`tables/entity_links.csv`; `link_successions: false` turns this off.

## 2. Market shares and growth rates

For segment $k \in \{O, S, O+S\}$ and month $t$,

$$s^k_{it} = \frac{x^k_{it}}{\sum_j x^k_{jt}},$$

where the sum runs over **every** FCM in the cleaned cross-section of month
$t$. Two monthly growth series are built:

$$g^{k,\text{abs}}_{it} = \frac{x^k_{it}}{x^k_{i,t-1}} - 1, \qquad
g^{k,\text{share}}_{it} = \frac{s^k_{it}}{s^k_{i,t-1}} - 1.$$

A growth rate is defined only if FCM $i$ reports in both calendar months
$t-1$ and $t$ (a record that follows a reporting gap is not a one-month
change) and the base is positive. Undefined values are missing, never
$\pm\infty$.

**Concentration.** $CR_k(t)$ is the sum of the $k$ largest shares;
$HHI(t) = \sum_i s_{it}^2$ (0–1 scale); $1/HHI$ is the equivalent number of
equal-sized firms.

## 3. Rolling windows and node filters

Windows are 36 months long and move by one month: from 2002-04..2005-03 to
2023-01..2025-12, 250 windows. For each window, segment and growth type, an
FCM enters the network if

1. it has at least 24 **non-missing** growth rates in the window, and
2. it still reports a growth rate in the window's last month (FCMs that left
   the market during the window are excluded).

## 4. Correlation network and MST

Correlations are computed on pairwise-complete months, and a pair needs at
least 12 common months; otherwise the pair has no edge.

**Spearman (default) versus Pearson.** With the growth rates standardised to
z-scores, Pearson's coefficient is an average of monthly products,

$$r_{ij} = \frac{1}{T-1}\sum_{t=1}^{T} z_{it} z_{jt},$$

so one month contributes $z_{it} z_{jt}/(T-1)$, without bound. A series whose
values are near zero except for one month $a$ has mean $a/T$ and variance
$a^2/T$, so that month's z-score is $(T-1)/\sqrt{T}$ (4.7 for $T = 24$), and it
alone adds about $z_{jt}/\sqrt{T}$ to the correlation. In the data this
happened in March 2020, when customer funds jumped across the industry: one
FCM's correlation with its MST neighbours fell from a median of 0.85 to 0.15
when that single month was dropped. Spearman's coefficient is Pearson's on
ranks; a rank's z-score is at most
$\sqrt{3}\sqrt{(T-1)/(T+1)} < \sqrt{3}$, so one month moves it by at most
about $3/(T-1)$ (0.13 at $T = 24$). Its asymptotic efficiency relative to
Pearson's under normality is $9/\pi^2 \approx 0.91$. Ranks are taken within
each FCM's observed months in the window; this equals the Spearman coefficient
whenever two FCMs are observed in the same months (almost every pair after the
window filters), and the null models and bootstrap use the same estimator.
`corr_method: pearson` reproduces the Pearson networks for comparison. The
Mantegna (1999) distance

$$d_{ij} = \sqrt{2\,(1-\rho_{ij})} \in [0, 2]$$

is the Euclidean distance between the two standardised series (up to a
constant), so it satisfies the triangle inequality; the test-suite checks
this numerically.

The distance graph contains **only pairs with a defined distance**. If it is
disconnected, the MST is built on its largest component and the excluded FCMs
are recorded in `window_topology.csv`. The MST (Kruskal) keeps the $n-1$
shortest edges that connect all $n$ FCMs without cycles. Its edges are the
strongest co-movements that link the industry together.

**Two specifications.** `raw` uses the correlations of the growth rates
themselves. `market_residual` first removes the market mode: each FCM's
growth is regressed on the leave-one-out cross-sectional mean growth
$f_{-i,t}$ (the mean over the other FCMs observed in month $t$) over its own
observed months, and the residuals are correlated. This is the
"centre-of-mass" subtraction of Borghesi, Marsili and Miccichè (2007). It is
done series by series, so it works with missing data and with $n > T$, where
an eigen-decomposition of the singular, possibly indefinite pairwise matrix
would be unreliable. The reason it matters: under a pure one-factor model
$\rho_{ij} = \beta_i \beta_j$, so every FCM's most correlated partner is the
FCM with the largest $\beta$, and the MST is a star. Without this step a
star-like tree is the *expected* result of a common factor, not a finding.

**Pairwise-complete matrices.** A correlation matrix assembled pair by pair
need not be positive semi-definite (Higham, 2002), and then $d_{ij}$ need not
satisfy the triangle inequality. This does not affect the MST: Kruskal's
algorithm uses only the order of the edge weights, and $d$ is strictly
decreasing in $\rho$, so the MST on $d$ is the maximum spanning tree on
$\rho$. $d$ is used only as a monotone dissimilarity; no step relies on an
ultrametric or Euclidean interpretation.

*Why not fill missing distances with $+\infty$?* Then the "complete" graph is
always connected and the connectivity check is vacuous. And if the finite
edges alone do not connect two groups, the MST must use an infinite edge,
i.e. a link between two FCMs whose correlation could not be estimated.

## 5. Node centralities

All five are computed on the unweighted tree.

| measure | definition |
|---|---|
| degree | $C_D(i) = d_i/(n-1)$ |
| betweenness | share of shortest paths between other pairs that pass through $i$, normalised by $(n-1)(n-2)/2$ |
| closeness | $(n-1)/\sum_j \operatorname{dist}(i,j)$ |
| eigenvector | $i$-th entry of the unit Perron eigenvector of the adjacency matrix |
| Laplacian | drop in Laplacian energy when $i$ is removed (Qi et al., 2012) |

**Eigenvector centrality on trees.** A tree is bipartite, so if $\lambda_1$ is
an eigenvalue of its adjacency matrix then so is $-\lambda_1$. Power iteration
(networkx's default) does not converge in that case, so a dense symmetric
eigensolver is used instead.

**Laplacian centrality.** With $L = D - A$ and $\mu_k$ its eigenvalues,
the Laplacian energy is

$$E_L(G) = \sum_k \mu_k^2 = \operatorname{tr}(L^2) = \sum_i d_i^2 + \sum_i d_i .$$

Removing node $v$ deletes its $d_v$ edges: $v$'s own terms $d_v^2 + d_v$
disappear, and each neighbour $u$'s degree falls by one, which lowers
$d_u^2 + d_u$ by $2d_u$. Hence

$$\Delta E_L(v) = d_v^2 + d_v + 2\sum_{u \in N(v)} d_u ,$$

which is the closed form used. The tests compare it with networkx's
eigenvalue-based `laplacian_centrality` on random trees.

## 6. Graph-level concentration of an MST

Each index is scaled so that, among trees on $n$ nodes, the **star** scores 1.
This matters because $n$ falls from about 84 to about 44 over the sample:
without a size-free scale, a change in the index over time would partly
reflect fewer FCMs rather than a different structure.

**Freeman degree centralization.** With raw degrees,

$$C_D^{\text{graph}} = \frac{\sum_i (d_{\max} - d_i)}{(n-1)(n-2)} .$$

The denominator is the value for the star, the maximum over all graphs on
$n$ nodes. On a tree $\sum_i d_i = 2(n-1)$, so

$$C_D^{\text{graph}} = \frac{n\,d_{\max} - 2(n-1)}{(n-1)(n-2)} \approx \frac{d_{\max} - 2}{n}.$$

The path ($d_{\max} = 2$) gives $2/((n-1)(n-2))$, essentially 0. On a tree
the index therefore depends only on the hub's degree and on $n$.

**Freeman betweenness and closeness centralization** use the normalised node
values $b_i, c_i \in [0, 1]$:

$$C_B^{\text{graph}} = \frac{\sum_i (b_{\max} - b_i)}{n-1}, \qquad
C_C^{\text{graph}} = \frac{\sum_i (c_{\max} - c_i)}{(n-1)(n-2)/(2n-3)} .$$

For the star, the centre has $b = c = 1$ and each leaf has $b = 0$ and
$c = (n-1)/(2n-3)$ (distance 1 to the centre, 2 to the other $n-2$ leaves),
which gives the two denominators.

> The exploratory notebook divided *already normalised* centralities by the
> raw-degree denominators. That returns $C_D^{\text{graph}}/(n-1)$ and
> $C_B^{\text{graph}} \cdot 2/(n-2)$: the scaling factor changes with $n$
> across windows.

**Spectral centralization.** For trees on $n$ nodes the adjacency spectral
radius satisfies $2\cos(\pi/(n+1)) \le \lambda_1 \le \sqrt{n-1}$, with
equality for the path and the star (Lovász and Pelikán, 1973). We report
$\lambda_1/\sqrt{n-1}$ (star = 1) and the rescaled
$(\lambda_1 - \lambda_1^{\text{path}})/(\lambda_1^{\text{star}} - \lambda_1^{\text{path}}) \in [0,1]$.

**Laplacian-energy centralization.** For a tree, $E_L = \sum_i d_i^2 + 2(n-1)$.
Among degree sequences of trees, $\sum d_i^2$ is smallest for the path and
largest for the star, which gives $E_L^{\text{path}} = 6n - 8$ and
$E_L^{\text{star}} = (n-1)(n+2)$. The index
$(E_L - E_L^{\text{path}})/(E_L^{\text{star}} - E_L^{\text{path}})$ measures
degree dispersion on a 0–1 scale.

**Normalised tree length** (Onnela, Chakraborti, Kaski and Kertész, 2003) is the mean Mantegna
distance of the MST edges, $L = \frac{1}{n-1}\sum_{(i,j) \in \text{MST}} d_{ij}$.
It falls when FCMs move together more closely.

## 7. Statistical validation

With $n \approx 40$–$85$ FCMs and $T \le 36$ months, $n/T$ exceeds 1 in most
windows. The sample correlation matrix then has rank at most $T-1$ and is
dominated by noise (Laloux et al., 1999; Plerou et al., 2002). For
$\rho = 0$, the standard error of $r$ is about $1/\sqrt{T}$, and the
two-sided 5% critical value is $|r| \approx 0.33$ at $T = 36$ and $0.40$ at
$T = 24$. A topology statistic means something only if it differs from what
the same pipeline produces from data without the structure in question. The
pipeline (`--validate`) does three things in every window.

**Null models (surrogate data).** Following Theiler et al. (1992), surrogates
are generated under a null hypothesis and passed through the *identical*
pipeline (same FCMs, same missing-data mask, same specification, same filters)
to give a null distribution of each statistic:

| null | what is kept | what is destroyed | question answered |
|---|---|---|---|
| `permute` | each FCM's values and its missing months | cross-correlation, autocorrelation | is there any co-movement structure at all? |
| `cyclic` | as above plus most autocorrelation (each series rotated by its own random lag) | cross-alignment | same, robust to serial dependence |
| `one_factor` | $x_{it} = a_i + b_i f_t + e^{*}_{it}$ with the observed cross-sectional mean $f_t$, fitted $a_i, b_i$, and $e^{*}_{it}$ resampled from FCM $i$'s own residuals | everything beyond one common factor | is the tree more centralized than a common factor alone would make it? (Bonanno et al., 2003) |

**Why resample residuals.** Drawing the idiosyncratic noise from a normal
distribution would test a joint hypothesis, "one factor *and* normal,
homoskedastic noise". Monthly growth rates are heavy-tailed, so such a test
can reject only because the data are not normal. Each FCM's noise is
therefore drawn with replacement from its own fitted residuals, rescaled by
$\sqrt{k/(k-2)}$ for the two fitted parameters ($k$ = its observed months),
independently across FCMs: each FCM keeps its own tails and variance, and only
the co-movement beyond the factor is removed. The test-suite checks that data
generated by one factor with $t_{2.5}$ noise are not flagged.
(`one_factor_noise: gaussian` gives the normal version.)

With $B$ surrogates, the one-sided Monte Carlo p-value is
$p = (1 + \#\{\text{null} \ge \text{observed}\})/(B+1)$, which is exact
(not asymptotic) under the null. Statistics tested: degree, spectral and
Laplacian-energy centralization, tree length, and the share–degree Spearman
correlation. The test-suite checks the calibration: p-values are roughly
uniform on pure noise, a planted hub is detected against the permutation and
cyclic nulls, and data generated by one common factor are *not* flagged
against the one-factor null.

**Block bootstrap of edge reliability.** Tumminello et al. (2007) show that
the bootstrap reliability of an MST link can be low even when its
correlation is high, because links compete within the tree. Months are
resampled in moving blocks of 6 (Künsch, 1989), jointly for all FCMs so that
the cross-section is kept, and the MST is rebuilt. Each observed edge's
*support* is the share of replicate trees that contain it (Musciotto et al.,
2018, discuss this row bootstrap). Also reported: the share of edges with
support above 0.5, how often the hub is unchanged, and a percentile interval
for degree centralization.

**Noise floor.** For each MST edge, whether $|r_{ij}|$ exceeds the 5%
critical value given the pair's own overlap length, and $n/T$ per window.

**Inference across windows.** Consecutive windows share 35 of 36 months, so
the window-level p-values are strongly dependent. Counts are reported over
all windows (descriptive) and over the 7 non-overlapping windows.

## 8. Market share versus centrality

* Only *Absolute Value* networks are used. A growth rate of the market share is
  computed from the share itself, which would add a mechanical link.
* In each window, the Spearman correlation between an FCM's mean market share
  in the window and its centrality.
* **Overlap.** Consecutive windows share 35 of their 36 months, so the 250
  window statistics are strongly dependent. "Positive in X% of windows" is
  descriptive only. Tests (sign test, one-sample t-test) use the 7
  non-overlapping windows.
* **Share quartiles.** Within each window FCMs are split into share quartiles.
  The tables report mean MST degree and the fraction of leaves (degree 1) per
  quartile, averaged over windows.
* **Forward test.** Given similar size, does centrality predict share growth?
  In each window, the partial correlation between centrality and the next-36-
  month change in log share, controlling for log share at the window end.

## 9. Concentration and VIX

* VIX is FRED `VIXCLS`, averaged within each calendar month, merged with HHI
  **by month** (the merge fails loudly if a month is missing on either side).
* ADF and KPSS tests on levels and first differences.
* $\log VIX_t = a + b \cdot 100\,HHI_t + u_t$ in levels and in first
  differences. Standard errors: Newey–West HAC with bandwidth
  $\lfloor 4(T/100)^{2/9} \rfloor$. HC3 is shown for comparison only: the
  levels residuals have Durbin–Watson statistics far below 2, and HC3 does not
  correct for autocorrelation.
* Granger causality in both directions on first differences, with the lag
  order chosen by AIC in a bivariate VAR (maximum 6).

## 10. Factor models, calibration and power (confirmatory study)

The confirmatory study (`docs/plans/analysis_plan.md`, results in
`docs/results/01_factors_and_networks.md`) replaces the one-factor null by a ladder of k-factor
nulls and checks every test on simulated windows before it is applied.

**Number of factors.** Each firm's growth rates in a window are replaced by
normal scores (rank, then standard normal quantile), which keeps the rank
structure of the Spearman networks. Classic parallel analysis (Horn 1965; Buja
and Eyuboglu 1992; Dobriban 2020) compares the j-th eigenvalue of the
correlation matrix with the 95th percentile of the j-th eigenvalue when each
firm's observed months are permuted; k is the number of leading eigenvalues
above their thresholds. A deflated variant (remove j factors, test the top
residual eigenvalue) over-selected in simulations, because residuals after
deflation have rank T - 1 - j while permuted residuals do not.

**k-factor null.** EM-PCA (Stock and Watson 2002) fits k factors to the panel
with missing months. A surrogate is

$$X^{*} = c\,\hat F \hat L^{\top} + E^{*},$$

where each firm's residuals are resampled on their own by a moving-block
bootstrap (block 6), which keeps serial dependence and missing months and
removes cross-firm dependence beyond the factors. With n > T, PCA overstates
the common variance (Baik and Silverstein 2006; Paul 2007), and tree length
turned out to depend almost entirely on the null's overall correlation level:
against the raw fit the tree-length test never rejected, against a
spiked-model shrinkage it rejected in 98% of null windows. The scale c is
therefore set so that the surrogates' mean pairwise correlation equals the
observed one, with each firm's total variance kept at 1:

$$c^{2} = \frac{\overline{\rho}_{\text{obs}}}{\overline{\operatorname{cov}}(\hat F \hat L^{\top})}.$$

This is the window-by-window analogue of the heteroskedasticity correction of
Forbes and Rigobon (2002): a crisis that only raises the level of correlation
does not move the statistic.

**Calibration and power.** Simulated windows copy one real window (size,
missing months, two-factor loadings and factor paths, residual scales and
lag-1 autocorrelation, t(5) innovations). The label, share-degree and
degree-centralization tests reject 1.5-6% of null windows at the 5% level
when k is right; a one-factor null with two true factors makes the
share-degree test reject 10-13.5%. Power is computed for a bank-only block
factor (Noh 2000), for large FCMs acting as local hubs, and for a single
leader.

**Label alignment.** The bank-block statistic is the mean Spearman correlation
over bank-bank pairs minus the mean over bank-nonbank pairs. Its null permutes
the labels within share terciles of the window, so that "banks are larger and
larger FCMs correlate more" cannot produce a rejection.

**Crisis test.** Crisis months are fixed in advance. Over the 248 rolling
windows the rank correlation between a window's crisis exposure and its
excess tree length is compared with circular shifts of the exposure series
(at least 36 windows apart), which keep the autocorrelation of both series
(Theiler et al. 1992).

**Bank / non-bank clustering under confounding.** Bank affiliation is
correlated with broker-dealer registration and foreign ownership, so a label
permutation stratified on size alone is not informative (it rejected 59-98% of
simulated null windows with broker-dealer and foreign clusters only). Two tests
model the confounders: (i) a structural null in which each FCM loads, with its
own coefficients, on a market factor and on broker-dealer and foreign group
factors (leave-one-out means), with block-resampled residuals; (ii) a dyadic
regression of pairwise Fisher-z correlations on both-bank, both-nonbank,
both-broker-dealer and both-foreign indicators, size terms and the product of
the two FCMs' market loadings, with p-values from double semi-partialling QAP
(Dekker, Krackhardt and Snijders 2007). Both rejected at most 4% of the same null
windows. See `docs/results/02_bank_groups.md`.

**Mechanism tests.** Value-weighted growth of bank and non-bank FCMs'
customer funds (FCMs reporting in both months with an unchanged label) is
regressed on the current and lagged change in log VIX; inference uses
Newey-West errors and a circular-shift null of the VIX series. Differential
sensitivity is estimated in a two-way fixed-effects panel (FCM and month
effects; interactions of shocks with bank, broker-dealer, foreign and size),
with p-values from permuting FCM-level bank labels within size-by-broker-dealer-
by-foreign strata and two-way clustered errors (Cameron, Gelbach and Miller
2011) as a check. See `docs/results/03_volatility_response.md`.

**Dollar flows, capital and timing.** Dollar changes of bank and non-bank
FCMs' customer funds are scaled by their combined funds in the previous month
and regressed on current and lagged VIX shocks; a reallocation predicts that
their sum is zero, tested by two one-sided tests against a margin of half the
bank response (Schuirmann 1987). Capital strength is the log ratio of adjusted
net capital to the net capital requirement, interacted with the shock in the
same fixed-effects panel and permuted across FCMs within bank, broker-dealer,
foreign and size strata. Timing uses leads of the shock (anticipation), local
projections of the growth gap at horizons 0-6 (Jordà 2005) and the gap's
power to predict the next month's shock. See `docs/results/04_flows_capital_timing.md`.

**FCM failures.** For the failures of Refco (2005-10), MF Global (2011-10) and
Peregrine (2012-07), dated from public records, the dollar flows of the
remaining non-bank and bank FCMs (failed FCM's rows dropped from six months
before) are adjusted for the response to VIX shocks and summed over the failure
month and the next three. Each sum is compared with the same sum over every
non-event window, and the three events are pooled by their mean against draws
of three non-overlapping placebo windows. See `docs/results/05_failures.md`.

**Margin and valuation channels.** The bank-minus-nonbank growth gap and the
bank dollar flow are regressed on current and lagged changes in log customer
futures initial margin at the clearing houses (CFTC Cleared Margin Reports,
from December 2013) and in log VIX; the share of the VIX response explained by
margin is 1 minus the ratio of the VIX coefficient sums with and without
margin, with a moving-block bootstrap interval. A valuation channel is tested
with same-month Treasury returns (minus 8 times the change in the 10-year
yield). See `docs/results/06_margin_and_valuation.md`.

**Customer P&L and funding liquidity.** The growth gap is regressed on the
same-month NASDAQ return and on a time-series momentum P&L proxy (sign of each
asset's past 12-month return times its current return, averaged over equity,
Treasuries, gold and oil; Moskowitz, Ooi and Pedersen 2012), and on changes in
the financial commercial paper minus T-bill spread as a measure of funding
liquidity (Brunnermeier and Pedersen 2009), each beyond current and lagged VIX
shocks. See `docs/appendix/pnl_funding.md`.

## 11. Limitations

* **Correlation is not leadership.** The MST is undirected and built from
  same-month correlations. A high degree means "moves with many others", not
  "drives others"; a common shock (e.g. exchange margin increases) produces the
  same pattern. A directed analysis would use lagged cross-correlations or
  pairwise Granger tests.
* **Noise and size.** Small FCMs have noisier growth rates, which lowers their
  correlations with everyone and pushes them to the leaves. Part of the
  share–centrality association can come from this. The one-factor null
  absorbs the part due to factor loadings and idiosyncratic volatility (both
  are fitted per FCM); what remains in the `market_residual` specification is
  the association beyond them.
* **Small samples.** Even with the validation above, $T \le 36$ limits what
  can be resolved: many MST edges have low bootstrap support, and only strong
  departures from the nulls are detectable. Results should be read at the
  level of tree-wide statistics, not individual links.

## References

* Ahn, S. C., & Horenstein, A. R. (2013). Eigenvalue ratio test for the number of factors. *Econometrica*, 81(3), 1203–1227. doi:10.3982/ECTA8968
* Baik, J., & Silverstein, J. W. (2006). Eigenvalues of large sample covariance matrices of spiked population models. *Journal of Multivariate Analysis*, 97(6), 1382–1408. doi:10.1016/j.jmva.2005.08.003
* Bonanno, G., Caldarelli, G., Lillo, F., & Mantegna, R. N. (2003). Topology of correlation-based minimal spanning trees in real and model markets. *Physical Review E*, 68, 046130. doi:10.1103/PhysRevE.68.046130
* Borghesi, C., Marsili, M., & Miccichè, S. (2007). Emergence of time-horizon invariant correlation structure in financial returns by subtraction of the market mode. *Physical Review E*, 76(2), 026104. doi:10.1103/PhysRevE.76.026104
* Brunnermeier, M. K., & Pedersen, L. H. (2009). Market liquidity and funding liquidity. *Review of Financial Studies*, 22(6), 2201–2238. doi:10.1093/rfs/hhn098
* Buja, A., & Eyuboglu, N. (1992). Remarks on parallel analysis. *Multivariate Behavioral Research*, 27(4), 509–540.
* Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2011). Robust inference with multiway clustering. *Journal of Business & Economic Statistics*, 29(2), 238–249. doi:10.1198/jbes.2010.07136
* Dekker, D., Krackhardt, D., & Snijders, T. A. B. (2007). Sensitivity of MRQAP tests to collinearity and autocorrelation conditions. *Psychometrika*, 72(4), 563–581. doi:10.1007/s11336-007-9016-1
* Dobriban, E. (2020). Permutation methods for factor analysis and PCA. *Annals of Statistics*, 48(5), 2824–2847. doi:10.1214/19-AOS1907
* Du, W., Patel, R., & Wijesekera, S. (2026). Futures commission merchants concentration and commodity futures market microstructure: Empirical evidence. *Journal of Futures Markets*, 46(8), 1453–1469. doi:10.1002/fut.70116
* Emm, E. E., Gay, G. D., & Shen, M. (2020). Futures commission merchants, customer funds and capital requirements: An organizational analysis of the futures industry. *Journal of Commodity Markets*, 18, 100093. doi:10.1016/j.jcomm.2019.100093
* Forbes, K. J., & Rigobon, R. (2002). No contagion, only interdependence: Measuring stock market comovements. *Journal of Finance*, 57(5), 2223–2261. doi:10.1111/0022-1082.00494
* Freeman, L. C. (1979). Centrality in social networks: conceptual clarification. *Social Networks*, 1(3), 215–239.
* Higham, N. J. (2002). Computing the nearest correlation matrix—a problem from finance. *IMA Journal of Numerical Analysis*, 22(3), 329–343. doi:10.1093/imanum/22.3.329
* Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70.
* Horn, J. L. (1965). A rationale and test for the number of factors in factor analysis. *Psychometrika*, 30(2), 179–185.
* Jordà, Ò. (2005). Estimation and inference of impulse responses by local projections. *American Economic Review*, 95(1), 161–182. doi:10.1257/0002828053828518
* Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Annals of Statistics*, 17(3), 1217–1241. doi:10.1214/aos/1176347265
* Laloux, L., Cizeau, P., Bouchaud, J.-P., & Potters, M. (1999). Noise dressing of financial correlation matrices. *Physical Review Letters*, 83(7), 1467–1470. doi:10.1103/PhysRevLett.83.1467
* Lovász, L., & Pelikán, J. (1973). On the eigenvalues of trees. *Periodica Mathematica Hungarica*, 3, 175–182.
* Mantegna, R. N. (1999). Hierarchical structure in financial markets. *European Physical Journal B*, 11, 193–197.
* Millington, T., & Niranjan, M. (2021). Construction of minimum spanning trees from financial returns using rank correlation. *Physica A*, 566, 125605.
* Moskowitz, T. J., Ooi, Y. H., & Pedersen, L. H. (2012). Time series momentum. *Journal of Financial Economics*, 104(2), 228–250. doi:10.1016/j.jfineco.2011.11.003
* Musciotto, F., Marotta, L., Miccichè, S., & Mantegna, R. N. (2018). Bootstrap validation of links of a minimum spanning tree. *Physica A*, 512, 1032–1043. doi:10.1016/j.physa.2018.08.020
* Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703–708.
* Noh, J. D. (2000). Model for correlations in stock markets. *Physical Review E*, 61(5), 5981–5982. doi:10.1103/PhysRevE.61.5981
* Onnela, J.-P., Chakraborti, A., Kaski, K., & Kertész, J. (2003). Dynamic asset trees and Black Monday. *Physica A*, 324(1–2), 247–252. doi:10.1016/S0378-4371(02)01882-4
* Onnela, J.-P., Chakraborti, A., Kaski, K., Kertész, J., & Kanto, A. (2003). Dynamics of market correlations: taxonomy and portfolio analysis. *Physical Review E*, 68, 056110.
* Paul, D. (2007). Asymptotics of sample eigenstructure for a large dimensional spiked covariance model. *Statistica Sinica*, 17(4), 1617–1642.
* Plerou, V., Gopikrishnan, P., Rosenow, B., Amaral, L. A. N., Guhr, T., & Stanley, H. E. (2002). Random matrix approach to cross correlations in financial data. *Physical Review E*, 65(6), 066126. doi:10.1103/PhysRevE.65.066126
* Qi, X., Fuller, E., Wu, Q., Wu, Y., & Zhang, C.-Q. (2012). Laplacian centrality: A new centrality measure for weighted networks. *Information Sciences*, 194, 240–253.
* Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics*, 15(6), 657–680. doi:10.1007/BF01068419
* Stock, J. H., & Watson, M. W. (2002). Macroeconomic forecasting using diffusion indexes. *Journal of Business & Economic Statistics*, 20(2), 147–162. doi:10.1198/073500102317351921
* Theiler, J., Eubank, S., Longtin, A., Galdrikian, B., & Farmer, J. D. (1992). Testing for nonlinearity in time series: the method of surrogate data. *Physica D*, 58(1–4), 77–94. doi:10.1016/0167-2789(92)90102-S
* Tumminello, M., Coronnello, C., Lillo, F., Miccichè, S., & Mantegna, R. N. (2007). Spanning trees and bootstrap reliability estimation in correlation-based networks. *International Journal of Bifurcation and Chaos*, 17(7), 2319–2329. doi:10.1142/S0218127407018415

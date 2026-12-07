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

Pearson correlations are computed on pairwise-complete months, and a pair
needs at least 12 common months; otherwise the pair has no edge. The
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
| `one_factor` | $x_{it} = a_i + b_i f_t + s_i e_{it}$ with the observed cross-sectional mean $f_t$ and fitted $a_i, b_i, s_i$ | everything beyond one common factor | is the tree more centralized than a common factor alone would make it? (Bonanno et al., 2003) |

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

## 10. Limitations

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

* Bonanno, G., Caldarelli, G., Lillo, F., & Mantegna, R. N. (2003). Topology of correlation-based minimal spanning trees in real and model markets. *Physical Review E*, 68, 046130. doi:10.1103/PhysRevE.68.046130
* Borghesi, C., Marsili, M., & Miccichè, S. (2007). Emergence of time-horizon invariant correlation structure in financial returns by subtraction of the market mode. *Physical Review E*, 76(2), 026104. doi:10.1103/PhysRevE.76.026104
* Emm, E. E., Gay, G. D., & Shen, M. (2020). Futures commission merchants, customer funds and capital requirements: An organizational analysis of the futures industry. *Journal of Commodity Markets*, 18, 100093. doi:10.1016/j.jcomm.2019.100093
* Freeman, L. C. (1979). Centrality in social networks: conceptual clarification. *Social Networks*, 1(3), 215–239.
* Higham, N. J. (2002). Computing the nearest correlation matrix—a problem from finance. *IMA Journal of Numerical Analysis*, 22(3), 329–343. doi:10.1093/imanum/22.3.329
* Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *Annals of Statistics*, 17(3), 1217–1241. doi:10.1214/aos/1176347265
* Laloux, L., Cizeau, P., Bouchaud, J.-P., & Potters, M. (1999). Noise dressing of financial correlation matrices. *Physical Review Letters*, 83(7), 1467–1470. doi:10.1103/PhysRevLett.83.1467
* Lovász, L., & Pelikán, J. (1973). On the eigenvalues of trees. *Periodica Mathematica Hungarica*, 3, 175–182.
* Mantegna, R. N. (1999). Hierarchical structure in financial markets. *European Physical Journal B*, 11, 193–197.
* Musciotto, F., Marotta, L., Miccichè, S., & Mantegna, R. N. (2018). Bootstrap validation of links of a minimum spanning tree. *Physica A*, 512, 1032–1043. doi:10.1016/j.physa.2018.08.020
* Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703–708.
* Onnela, J.-P., Chakraborti, A., Kaski, K., & Kertész, J. (2003). Dynamic asset trees and Black Monday. *Physica A*, 324(1–2), 247–252. doi:10.1016/S0378-4371(02)01882-4
* Onnela, J.-P., Chakraborti, A., Kaski, K., Kertész, J., & Kanto, A. (2003). Dynamics of market correlations: taxonomy and portfolio analysis. *Physical Review E*, 68, 056110.
* Plerou, V., Gopikrishnan, P., Rosenow, B., Amaral, L. A. N., Guhr, T., & Stanley, H. E. (2002). Random matrix approach to cross correlations in financial data. *Physical Review E*, 65(6), 066126. doi:10.1103/PhysRevE.65.066126
* Qi, X., Fuller, E., Wu, Q., Wu, Y., & Zhang, C.-Q. (2012). Laplacian centrality: A new centrality measure for weighted networks. *Information Sciences*, 194, 240–253.
* Theiler, J., Eubank, S., Longtin, A., Galdrikian, B., & Farmer, J. D. (1992). Testing for nonlinearity in time series: the method of surrogate data. *Physica D*, 58(1–4), 77–94. doi:10.1016/0167-2789(92)90102-S
* Tumminello, M., Coronnello, C., Lillo, F., Miccichè, S., & Mantegna, R. N. (2007). Spanning trees and bootstrap reliability estimation in correlation-based networks. *International Journal of Bifurcation and Chaos*, 17(7), 2319–2329. doi:10.1142/S0218127407018415

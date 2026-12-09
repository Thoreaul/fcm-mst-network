# Plan: how many labels make the bank block detectable (semi-supervised study)

Fixed before any statistic below is computed. Code: `scripts/run_semisup.py`,
`src/fcm_network/semisup.py`. Nothing new was looked at before writing it:
the windows, surrogates and leave-one-out score are those of the
communities study (E3).

## Question

The network-extensions study found the bank block below the random-matrix
(BBP) detectability threshold in every window, so no method that ignores
the labels can find it; the communities study found that a leave-one-out
score that uses all other labels does find it (E3). Between the two lies the
question of how many labels are needed. The threshold is a property of
unlabelled methods; with labels there is no threshold, only a signal-to-noise
ratio that grows with the number of labels and saturates.

## Score and its predicted accuracy

In a window, c is the matrix of Spearman correlations of the market-removed
growth series (`communities.resid_corr`). A fraction r of the FCMs is
"revealed": round(r times the number of banks) bank FCMs and round(r times
the number of non-banks) non-bank FCMs, at least one of each, drawn at
random. For every hidden FCM i the score is its mean correlation with the
revealed bank FCMs minus its mean correlation with the revealed non-bank
FCMs; accuracy is the AUC of the score against the hidden FCMs' labels.

Under a block model in which bank pairs have excess correlation a2 and all
other pairs none, with T months of overlap, m_B revealed banks and m_N
revealed non-banks, a first-order approximation for sample correlations
gives the score a mean of a2 for a bank and 0 for a non-bank, and a variance
of about

$$ \frac{1}{T}\left( \frac{1 + (m_B - 1)\,a_2}{m_B} + \frac{1}{m_N} \right) $$

so the predicted AUC is

$$ \Phi\!\left( \frac{a_2}{\sqrt{2\,V}} \right) $$

where V is the variance above and Phi the standard normal distribution
function. The AUC exceeds one half for any number of labels, grows like the
square root of m_B while m_B times a2 is small, and saturates at
Phi(sqrt(a2 T / 2)) as m_B grows.

## Tests (family of 2, Holm)

Windows: the non-overlapping 36-month windows of the extended workbook
(`bank_window`, as in the communities study). In each window, 100 random
reveals per fraction; the window statistic is the mean AUC over reveals; the
study statistic is the mean over windows. Null: the structural surrogates of
the communities study (`communities.surrogates`, 199 per window, which keep
each window's size, broker-dealer and foreign structure and missing months
and remove the bank block); the study null is the mean over windows of the
surrogate statistics with the same index. One-sided upper p.

* **SS1.** Revealed fraction r = 0.25.
* **SS2.** Revealed fraction r = 0.10.

Reading rule: Holm-adjusted p below 0.05. Not added to the global
correction.

## Calibration (before the tests)

100 null windows simulated from the 2011-04 .. 2014-03 window
(`netext.simulate_window`, broker-dealer and foreign blocks with loading
0.3, no bank factor, the window's missing months), each tested at r = 0.25
with 99 surrogates; false-positive rate at 0.05 reported. Above 0.08, SS1
and SS2 are invalid and not read.

## Check of the prediction (pre-specified, descriptive)

In the three windows used by the network-extensions simulation (starting
2005-04, 2011-04, 2017-04), simulate windows with a bank factor whose
strength is 0.25, 0.5 and 1.0 times the BBP threshold (as in that study),
50 draws each, and compute the mean AUC at r = 0.1, 0.25, 0.5 and leave-one-
out (all other labels revealed). Compare with the predicted AUC, using a2 =
b^2 / (1 + b^2) for bank loading b and T the median pairwise overlap of
months in the window. The prediction is called adequate if the largest
absolute difference over the grid is at most 0.05. In the same draws the
unlabelled spectral split's ARI is reported, to show the contrast below the
threshold.

## Exploratory (no claim)

* The observed mean AUC curve over r = 0.05, 0.1, 0.25, 0.5 and leave-one-
  out, per window, with the predicted curve using each window's estimated
  excess correlation (within-bank minus across mean of c) and median
  overlap.
* The number of revealed bank FCMs at which the predicted AUC reaches 0.75
  in each window.

## What a result would and would not show

Rejection at r = 0.10 would show that a handful of known bank FCMs is
enough to sort the rest better than chance, although no unlabelled method
can; that is the practical meaning of a block below the detectability
threshold. An adequate prediction would give a closed-form guide to how
many labels are needed. Neither says what makes bank FCMs co-move.

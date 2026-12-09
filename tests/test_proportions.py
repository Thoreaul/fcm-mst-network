import numpy as np
from scipy import stats

from fcm_network.stats.proportions import poisson_binomial_upper, wilson


def test_poisson_binomial_matches_binomial():
    ps = [0.3] * 10
    assert abs(poisson_binomial_upper(4, ps) - stats.binom.sf(3, 10, 0.3)) < 1e-12
    assert abs(poisson_binomial_upper(0, ps) - 1.0) < 1e-12


def test_wilson_contains_estimate():
    lo, hi = wilson(7, 10)
    assert lo < 0.7 < hi and 0 <= lo and hi <= 1
    assert np.isnan(wilson(0, 0)[0])

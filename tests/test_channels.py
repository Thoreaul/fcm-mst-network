import numpy as np
import pandas as pd

from fcm_network.mechanism import channels as ch


def _data(n=180, seed=0, through_margin=True):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2010-01-01", periods=n, freq="MS")
    vix = pd.Series(rng.standard_normal(n), index=idx)
    im = 0.8 * vix + 0.6 * pd.Series(rng.standard_normal(n), index=idx)
    driver = im if through_margin else vix
    y = 0.5 * driver + pd.Series(rng.standard_normal(n), index=idx) * 0.5
    return y, vix, im


def test_month_end():
    d = pd.Series([1.0, 2.0, np.nan, 3.0], index=pd.to_datetime(["2020-01-02", "2020-01-31", "2020-02-27", "2020-02-14"]))
    m = ch.month_end(d.sort_index())
    assert m.loc["2020-01-01"] == 2.0 and m.loc["2020-02-01"] == 3.0


def test_lag_sum_recovers_coefficients():
    y, vix, im = _data()
    r = ch.summed(y, {"im": (im, 1), "vix": (vix, 1)}, "im")
    assert abs(r["sum"] - 0.5) < 0.15


def test_mediation_full_vs_none():
    y, vix, im = _data(seed=1, through_margin=True)
    full = ch.mediated_share(y, {"dVIX": (vix, 1)}, {"dIM": (im, 1)}, n_boot=200)
    assert full["share"] > 0.7 and full["ci90"][0] > 0.3
    y2, vix2, im2 = _data(seed=2, through_margin=False)
    none = ch.mediated_share(y2, {"dVIX": (vix2, 1)}, {"dIM": (im2, 1)}, n_boot=200)
    assert none["ci90"][0] < 0.2


def test_circular_shift_detects_and_is_calibrated():
    y, vix, im = _data(seed=3)
    r = ch.circular_shift(y, {"dIM": (im, 1), "dVIX": (vix, 1)}, "dIM")
    assert r["p_upper"] < 0.05
    rej = 0
    for s in range(40):
        y0, vix0, im0 = _data(seed=100 + s, through_margin=False)
        y0 = y0 - 0.5 * vix0  # no dependence on anything
        rej += ch.circular_shift(y0, {"dIM": (im0, 1)}, "dIM")["p_upper"] < 0.05
    assert rej <= 6


def test_tsmom_uses_only_past_returns():
    idx = pd.date_range("2000-01-01", periods=30, freq="MS")
    r = pd.DataFrame({"a": np.r_[np.full(15, 0.01), np.full(15, -0.02)], "b": 0.01}, index=idx)
    t = ch.tsmom(r)
    assert np.isnan(t.iloc[11]) and not np.isnan(t.iloc[12])
    # month 15: past 12 months of 'a' are +0.01 x 12 -> long, return -0.02; 'b' long +0.01
    assert abs(t.iloc[15] - (-0.02 + 0.01) / 2) < 1e-12


def test_interaction_detects_state_dependence():
    rng = np.random.default_rng(5)
    n = 200
    idx = pd.date_range("2005-01-01", periods=n, freq="MS")
    s = pd.Series(np.cumsum(rng.standard_normal(n)) * 0.2, index=idx)
    s = (s - s.mean()) / s.std()
    x = pd.Series(rng.standard_normal(n), index=idx)
    y = 0.3 * x + 0.4 * x * s.shift(1).fillna(0) + pd.Series(rng.standard_normal(n), index=idx) * 0.3
    r = ch.interaction_test(y, x, s)
    assert r["sum"] > 0.25 and r["p_upper"] < 0.05
    y0 = 0.3 * x + pd.Series(rng.standard_normal(n), index=idx) * 0.3
    assert ch.interaction_test(y0, x, s)["p_upper"] > 0.01

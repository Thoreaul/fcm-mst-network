import numpy as np
import pandas as pd

from fcm_network.mechanism import failures as ev


def _series(n=240, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2002-01-01", periods=n, freq="MS")
    x = pd.Series(rng.standard_normal(n), index=idx)
    y = 0.5 * x + 0.3 * x.shift(1).fillna(0) + pd.Series(rng.standard_normal(n), index=idx)
    return y, x


def test_event_mask_and_window_sum():
    idx = pd.date_range("2010-01-01", periods=12, freq="MS")
    m = ev.event_mask(idx, ["2010-05-01"], pre=1, h=3)
    assert m.sum() == 5 and m[3] and m[7] and not m[8]
    r = pd.Series(np.arange(12.0), index=idx)
    assert ev.window_sum(r, "2010-05-01", 3) == 4 + 5 + 6 + 7
    assert np.isnan(ev.window_sum(r, "2010-11-01", 3))


def test_residualize_removes_shock():
    y, x = _series()
    r = ev.residualize(y, x, np.ones(len(y), bool))
    d = pd.concat([r, x, x.shift(1)], axis=1).dropna()
    assert abs(np.corrcoef(d.iloc[:, 0], d.iloc[:, 1])[0, 1]) < 1e-8


def test_placebo_excludes_event_windows():
    y, x = _series()
    events = {"a": "2008-06-01"}
    r = ev.residualize(y, x, ~ev.event_mask(y.index, events.values()))
    pl = ev.placebo_sums(r, list(events.values()), 3)
    per = pl.index.to_period("M")
    e = pd.Period("2008-06", "M")
    assert not ((per >= e - 4) & (per <= e + 3)).any()


def test_null_is_calibrated_and_planted_effect_detected():
    rejections, hits = 0, 0
    for s in range(60):
        y, x = _series(seed=s)
        events = {"a": "2005-03-01", "b": "2010-07-01", "c": "2015-11-01"}
        res = ev.event_study(y, x, events, list(events), rng=np.random.default_rng(s), n_draws=2000)
        rejections += res["p_pooled"] < 0.05
        y2 = y.copy()
        for e in events.values():
            i = y2.index.get_loc(pd.Timestamp(e))
            y2.iloc[i : i + 4] -= 1.5
        res2 = ev.event_study(y2, x, events, list(events), rng=np.random.default_rng(s), n_draws=2000)
        hits += res2["p_pooled"] < 0.05
    assert rejections <= 8
    assert hits >= 50


def test_pooled_null_respects_gap():
    idx = pd.date_range("2000-01-01", periods=50, freq="MS")
    pl = pd.Series(np.arange(50.0), index=idx)
    null = ev.pooled_null(pl, 2, np.random.default_rng(1), n_draws=500, min_gap=4)
    assert len(null) == 500 and null.min() >= 2.0

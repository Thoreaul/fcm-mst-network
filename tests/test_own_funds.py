import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_own_funds as of  # noqa: E402


def _rows(id_, months, R, E):
    return pd.DataFrame(
        {
            "ID_For": id_,
            "Date": pd.to_datetime(months),
            of.COLS["R"]: R,
            of.COLS["E"]: E,
            of.COLS["TRI"]: np.nan,
            of.COLS["SW"]: 0.0,
        }
    )


def test_own_funds_frame_outcomes():
    md = _rows(1, ["2015-01-01", "2015-02-01", "2015-04-01"], [100.0, 200.0, 200.0], [10.0, 30.0, 30.0])
    d = of.own_funds_frame(md)
    r = d.set_index("Date")
    assert np.isnan(r.loc["2015-01-01", "y1"])
    assert r.loc["2015-02-01", "y1"] == pytest.approx(30 / 200 - 10 / 100)
    assert r.loc["2015-02-01", "y2"] == pytest.approx((30 - 10) / 100)
    assert r.loc["2015-02-01", "g_req"] == pytest.approx(1.0)
    # gap in months: no outcome
    assert np.isnan(r.loc["2015-04-01", "y1"])


def test_own_funds_frame_zero_required():
    md = _rows(2, ["2015-01-01", "2015-02-01"], [0.0, 50.0], [5.0, 5.0])
    d = of.own_funds_frame(md)
    assert d["y1"].isna().all() and d["g_req"].isna().all()


def test_holm():
    h = of.holm({"a": 0.01, "b": 0.04})
    assert h["a"] == pytest.approx(0.02)
    assert h["b"] == pytest.approx(0.04)
    h = of.holm({"a": 0.03, "b": 0.02})
    assert h["b"] == pytest.approx(0.04) and h["a"] == pytest.approx(0.04)


def test_two_sided_and_winsor():
    assert of.two_sided({"p_upper": 0.01, "p_lower": 0.99}) == pytest.approx(0.02)
    assert of.two_sided({"p_upper": 0.7, "p_lower": 0.6}) == 1.0
    s = pd.Series(np.arange(1000, dtype=float))
    w = of.winsor(s)
    assert w.min() == pytest.approx(s.quantile(0.01)) and w.max() == pytest.approx(s.quantile(0.99))

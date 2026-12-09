import numpy as np
import pandas as pd
import pytest

from fcm_network.config import Config
from fcm_network.data.io import load_main_data, load_vix, parse_month
from fcm_network.data.panel import build_panel, growth_col, share_col, wide_growth
from fcm_network.networks.concentration import concentration_table


@pytest.mark.parametrize(
    "value, expected",
    [(7, 7), (7.0, 7), ("07", 7), ("July", 7), ("jul", 7), (" Sept ".replace("t", ""), 9), ("Sep.", 9)],
)
def test_parse_month(value, expected):
    assert parse_month(value) == expected


@pytest.mark.parametrize("value", [0, 13, 7.5, "Julember", None, np.nan])
def test_parse_month_rejects(value):
    assert np.isnan(parse_month(value))


def test_load_main_data_handles_mixed_months_and_text_amounts(tmp_path):
    raw = pd.DataFrame(
        {
            "ID_For": [np.nan, 5.0, 5.0],
            "Customers' Seg Required 4d(a)(2)": ["1000", "2000", "n/a"],
            "Customer Amount Pt. 30 Required": [0.0, 10.0, 20.0],
            "Year": [1995, 2004, 2010],
            "Month": ["February", "March", 11],
        }
    )
    path = tmp_path / "x.xlsx"
    with pd.ExcelWriter(path) as w:
        raw.to_excel(w, sheet_name="MainData", index=False)
    out = load_main_data(path)
    assert list(out["Date"].dt.strftime("%Y-%m")) == ["1995-02", "2004-03", "2010-11"]
    assert out["O"].tolist()[:2] == [1000.0, 2000.0] and np.isnan(out["O"].iloc[2])
    assert out["ID_For"].isna().tolist() == [True, False, False]


def test_load_vix_daily_to_monthly(tmp_path):
    d = pd.DataFrame({"observation_date": ["2020-01-02", "2020-01-03", "2020-02-03", "2020-02-04"], "VIXCLS": ["10", ".", "20", "30"]})
    p = tmp_path / "v.csv"
    d.to_csv(p, index=False)
    v = load_vix(p)
    assert v["VIX"].tolist() == [10.0, 25.0]
    assert v["Date"].dt.day.eq(1).all()


def test_cleaning_counts(toy_raw):
    panel, rep = build_panel(toy_raw, Config())
    assert rep.n_zero_domestic == 1
    assert rep.n_exact_duplicates == 1
    assert rep.n_conflicting_duplicates == 0
    assert len(panel) == 9 and rep.n_fcms == 3


def test_market_shares_use_full_cross_section(toy_raw):
    panel, _ = build_panel(toy_raw, Config())
    sums = panel.groupby("Date")[share_col("O")].sum()
    np.testing.assert_allclose(sums.to_numpy(), 1.0)
    # FCM 3 enters in May 2002; it has no growth rate in May but must still be
    # in that month's denominator.
    may = panel[panel["Date"] == "2002-05-01"].set_index("ID_For")
    assert np.isnan(may.loc[3, growth_col("Absolute Value", "O")])
    assert may.loc[1, share_col("O")] == pytest.approx(121.0 / (121.0 + 50.0 + 200.0))


def test_growth_requires_consecutive_months_and_positive_base(toy_raw):
    panel, rep = build_panel(toy_raw, Config())
    g = panel.set_index(["ID_For", "Date"])[growth_col("Absolute Value", "O")]
    assert g[(1, pd.Timestamp("2002-04-01"))] == pytest.approx(0.10)
    assert g[(1, pd.Timestamp("2002-06-01"))] == pytest.approx(0.10)
    # FCM 2: April was dropped, so May is not a monthly growth rate.
    assert np.isnan(g[(2, pd.Timestamp("2002-05-01"))])
    assert g[(2, pd.Timestamp("2002-06-01"))] == pytest.approx(0.10)
    assert rep.n_gap_breaks == 1
    # FCM 1's S falls to 0 in May; growth from a zero base (June) is undefined.
    s = panel.set_index(["ID_For", "Date"])[growth_col("Absolute Value", "S")]
    assert s[(1, pd.Timestamp("2002-05-01"))] == pytest.approx(-1.0)
    assert np.isnan(s[(1, pd.Timestamp("2002-06-01"))])
    assert not np.isinf(panel.select_dtypes("number").to_numpy(float)).any()


def test_conflicting_duplicates_keep_last(toy_raw):
    extra = toy_raw.iloc[[0]].assign(O=999.0)
    panel, rep = build_panel(pd.concat([toy_raw, extra], ignore_index=True), Config())
    assert rep.n_conflicting_duplicates == 1
    row = panel[(panel["ID_For"] == 1) & (panel["Date"] == pd.Timestamp("2002-03-01"))]
    assert row["O"].tolist() == [999.0]


def test_wide_growth_has_every_month(toy_raw):
    panel, _ = build_panel(toy_raw, Config())
    w = wide_growth(panel, "Absolute Value", "O")
    assert len(w) == 4 and list(w.columns) == [1, 2, 3]


def test_concentration_known_values():
    panel = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2020-01-01"] * 5),
            "ID_For": range(5),
            share_col("O"): [0.4, 0.3, 0.1, 0.1, 0.1],
        }
    )
    cfg = Config(segments=("O",), top_k=(1, 2))
    c = concentration_table(panel, cfg).iloc[0]
    assert c["CR1 O"] == pytest.approx(0.4)
    assert c["CR2 O"] == pytest.approx(0.7)
    assert c["HHI O"] == pytest.approx(0.16 + 0.09 + 3 * 0.01)
    assert c["N_eq O"] == pytest.approx(1 / 0.28)


def _succ_raw(rows):
    df = pd.DataFrame(rows, columns=["ID_For", "y", "m", "O", "S"])
    return pd.DataFrame(
        {
            "ID_For": df["ID_For"].astype("Int64"),
            "Date": pd.to_datetime({"year": df["y"], "month": df["m"], "day": 1}),
            "O": df["O"],
            "S": df["S"],
        }
    )


def test_succession_links_one_to_one_transfer_and_chains():
    rows = [(1, 2010, m, 100.0, 0.0) for m in (1, 2, 3)]  # A: Jan-Mar
    rows += [(2, 2010, m, 105.0, 0.0) for m in (4, 5)]  # B takes over in Apr
    rows += [(3, 2010, m, 110.0, 0.0) for m in (6, 7)]  # C takes over from B in Jun
    rows += [(9, 2010, m, 500.0, 0.0) for m in range(1, 8)]  # unrelated FCM
    panel, rep = build_panel(_succ_raw(rows), Config())
    assert rep.n_successions_linked == 2
    assert set(panel["ID_For"]) == {3, 9}  # chain ends in the latest ID
    g = panel.set_index(["ID_For", "Date"])[growth_col("Absolute Value", "O")]
    assert g[(3, pd.Timestamp("2010-04-01"))] == pytest.approx(0.05)  # growth across the link


def test_ambiguous_successions_are_not_linked():
    rows = [(1, 2010, m, 100.0, 0.0) for m in (1, 2, 3)]
    rows += [(2, 2010, m, 100.0, 0.0) for m in (4, 5)]
    rows += [(3, 2010, m, 95.0, 0.0) for m in (4, 5)]  # two candidate successors
    rows += [(4, 2010, m, 1000.0, 0.0) for m in (1, 2, 3)]
    rows += [(5, 2010, m, 2500.0, 0.0) for m in (4, 5)]  # ratio 2.5: too different
    panel, rep = build_panel(_succ_raw(rows), Config())
    assert rep.n_successions_linked == 0
    assert set(panel["ID_For"]) == {1, 2, 3, 4, 5}

import numpy as np
import pandas as pd
import pytest

from fcm_network.config import Config
from fcm_network.data.synthetic import generate
from fcm_network.networks.pipeline import run
from fcm_network.stats import econometrics as ec


def _series(n=300, seed=0, b=0.5):
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    y = np.zeros(n)
    for t in range(1, n):
        x[t] = 0.5 * x[t - 1] + rng.normal()
        y[t] = 0.3 * y[t - 1] + b * x[t - 1] + rng.normal()
    dates = pd.date_range("2000-01-01", periods=n, freq="MS")
    return pd.DataFrame({"Date": dates, "x": np.cumsum(x), "y": np.cumsum(y)})


def test_merge_on_month_rejects_gaps():
    conc = pd.DataFrame({"Date": pd.date_range("2020-01-01", periods=4, freq="MS"), "HHI O": [0.1] * 4})
    vix = pd.DataFrame({"Date": pd.to_datetime(["2020-01-01", "2020-02-01", "2020-04-01"]), "VIX": [10, 11, 12]})
    with pytest.raises(ValueError):
        ec.merge_on_month(conc, vix)


def test_merge_on_month_aligns_by_date_not_position():
    conc = pd.DataFrame({"Date": pd.date_range("2020-01-01", periods=3, freq="MS"), "HHI O": [1.0, 2.0, 3.0]})
    vix = pd.DataFrame({"Date": pd.date_range("2019-12-01", periods=4, freq="MS"), "VIX": [9.0, 10.0, 20.0, 30.0]})
    m = ec.merge_on_month(conc, vix)
    assert m["VIX"].tolist() == [10.0, 20.0, 30.0]


def test_granger_detects_true_direction():
    df = _series()
    g = ec.granger_table(df, "x", "y", max_lag=4).set_index(["cause", "effect"])
    assert g.loc[("x", "y"), "p"] < 0.01
    assert g.loc[("y", "x"), "p"] > 0.05


def test_hac_wider_than_hc3_under_autocorrelation():
    df = _series(seed=1)
    r = ec.regression_table(df, "y", ["x"]).set_index("form")
    assert abs(r.loc["level", "t_HAC"]) < abs(r.loc["level", "t_HC3"])
    assert r.loc["level", "durbin_watson"] < 0.5


def test_stationarity_table_flags_random_walk():
    df = _series(seed=2)
    s = ec.stationarity_table(df, ["x"]).set_index("form")
    assert s.loc["level", "adf_p"] > 0.05
    assert s.loc["diff", "adf_p"] < 0.01


@pytest.mark.slow
def test_pipeline_end_to_end_on_synthetic(tmp_path):
    main, lookup, vix = generate(seed=3, n_firms=60, start="2000-01", end="2009-12")
    xlsx = tmp_path / "fcm.xlsx"
    with pd.ExcelWriter(xlsx) as w:
        main.to_excel(w, sheet_name="MainData", index=False)
        lookup.to_excel(w, sheet_name="IDlookup", index=False)
    vpath = tmp_path / "vix.csv"
    vix.to_csv(vpath, index=False)

    cfg = Config(validate=True, null_reps=9, bootstrap_reps=9, n_jobs=1)
    out = run(xlsx, tmp_path / "res", vix=vpath, cfg=cfg, make_figures=True)
    wins = out["networks"].windows
    n_win = wins["window"].nunique()
    assert len(wins) == n_win * 3 * 2 * 2  # segments x value types x specs
    assert (wins["n_edges"] == wins["n_nodes"] - 1).all()
    for k in ("degree_centralization", "spectral_centralization", "laplacian_energy_centralization"):
        assert wins[k].between(0, 1).all()
    assert (tmp_path / "res" / "summary.md").exists()
    for f in (
        "degree_centralization_raw.png",
        "degree_centralization_market_residual.png",
        "degree_centralization_vs_null.png",
        "mst_peak_centralization.png",
    ):
        assert (tmp_path / "res" / "figures" / f).exists(), f
    nodes = out["nodes"]
    assert nodes["Name"].notna().all()
    keys = ["spec", "window", "segment", "value_type"]
    assert nodes.groupby(keys).size().eq(wins.set_index(keys)["n_nodes"]).all()

    null_df, boot_df, edge_df = out["validation"]
    assert set(null_df["method"]) == {"permute", "cyclic", "one_factor"}
    assert null_df["p_upper"].between(0, 1).all() and (null_df["reps"] <= 9).all()
    assert len(boot_df) == n_win * 3 * 2  # Absolute Value only, both specs
    assert edge_df["support"].between(0, 1).all()
    assert "## Validation" in (tmp_path / "res" / "summary.md").read_text()

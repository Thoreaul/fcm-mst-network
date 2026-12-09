"""The 2020-21 SLR exclusion as a natural experiment (docs/plans/analysis_plan_slr.md).

    python scripts/appendix/slr.py --data EXTENDED.xlsx --inputs inputs --out results/slr

Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.appendix import slr
from fcm_network.config import Config
from fcm_network.data import inputs as din
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel
from fcm_network.groups import bankcluster as bc
from fcm_network.stats.multitest import holm

EVENT_SPAN = ("2019-10-01", "2021-09-01")
TESTS = {"SL1": (pd.Timestamp("2021-04-01"), -1.0), "SL2": (pd.Timestamp("2020-04-01"), 1.0)}  # pivot, sign of after-before


def run_family(d: pd.DataFrame, k: int, residualise: bool = True) -> dict:
    pl = slr.placebo_pivots(d, k, EVENT_SPAN)
    base = np.array([slr.after_minus_before(d, p, k, residualise) for p in pl])
    out = {"n_placebos": len(pl), "placebo_span": [str(pl[0].date()), str(pl[-1].date())] if pl else None}
    for name, (pivot, sign) in TESTS.items():
        obs = sign * slr.after_minus_before(d, pivot, k, residualise)
        null = sign * base
        out[name] = {
            "stat": obs,
            "null_mean": float(np.nanmean(null)),
            "null_sd": float(np.nanstd(null, ddof=1)),
            "p": slr.p_upper(obs, null),
        }
    return out, base


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="workbook extended with the new months (scripts/20_extend_panel.py)")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", default="results/slr")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    inp = Path(a.inputs)

    cfg = Config()
    raw = load_main_data(a.data)
    panel, rep = build_panel(raw, cfg)
    attrs = bc.load_attributes(a.data, rep.links)
    fac = din.load_factors(inp)
    mac = pd.read_csv(inp / "macro_monthly.csv", parse_dates=["Date"]).set_index("Date")
    d = slr.design(slr.segment_gap(panel, attrs, "O"), fac["dIM5"], mac["VIX"])
    s: dict = {"sample": [str(d.index[0].date()), str(d.index[-1].date())], "n_months": len(d)}

    # calibration and power, from placebos only
    fam, base = run_family(d, 6)
    sd = float(np.nanstd(base, ddof=1))
    cal = {"placebo_sd_logpoints": sd, "size_at_0.05": slr.loo_size(base), "size_at_0.05_SL2_orientation": slr.loo_size(-base)}
    for m in (1, 2, 3):
        cal[f"power_{m}sd_SL1"] = slr.loo_power(-base, m * sd)
        cal[f"power_{m}sd_SL2"] = slr.loo_power(base, m * sd)
    s["calibration"] = cal

    # confirmatory family
    s["n_placebos"] = fam["n_placebos"]
    s["placebo_span"] = fam["placebo_span"]
    for t in TESTS:
        s[t] = fam[t]
    adj = holm(np.array([s[t]["p"] for t in TESTS]))
    s["holm"] = {t: float(v) for t, v in zip(TESTS, adj, strict=True)}
    s["supported"] = {t: bool(v < 0.05) for t, v in s["holm"].items()}

    # exploratory
    ex: dict = {}
    raw_fam, _ = run_family(d, 6, residualise=False)
    ex["raw_k6"] = {t: raw_fam[t] for t in TESTS}
    for k in (3, 12):
        f, _ = run_family(d, k)
        ex[f"resid_k{k}"] = {"n_placebos": f["n_placebos"], **{t: f[t] for t in TESTS}}
    dS = slr.design(slr.segment_gap(panel, attrs, "S"), fac["dIM5"], mac["VIX"])
    f, _ = run_family(dS, 6)
    ex["segment_S_k6"] = {"n_placebos": f["n_placebos"], **{t: f[t] for t in TESTS}}
    span = pd.date_range(*EVENT_SPAN, freq="MS")
    r = slr.residuals_without(d, span)
    path = r.loc["2019-01-01":"2022-06-01"]
    ex["cum_resid_path"] = {str(i.date()): float(v) for i, v in path.cumsum().items()}
    s["exploratory"] = ex

    with open(out / "slr_summary.json", "w") as fh:
        json.dump(s, fh, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    pd.Series(base, name="after_minus_before").to_csv(out / "slr_placebo_stats.csv", index=False)
    print(json.dumps({k: v for k, v in s.items() if k != "exploratory"}, indent=2, default=str))
    return s


if __name__ == "__main__":
    main()

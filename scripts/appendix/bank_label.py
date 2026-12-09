"""What the bank label stands for (docs/plans/analysis_plan_bank_label.md).

    python scripts/appendix/bank_label.py --data WORKBOOK --macro inputs/macro_monthly.csv \
        --gsib-map GSIB_MAP.csv --out results/bank_label

GSIB_MAP.csv (ID_For, gsib_parent, ambiguous) is FCM-level and not distributed.
Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.appendix import bank_label as bl
from fcm_network.data import inputs as din
from fcm_network.data.windows import Window
from fcm_network.groups import bankcluster as bc
from fcm_network.mechanism import response as me
from fcm_network.stats.multitest import holm

WINDOWS = [
    ("2002-04-01", "2005-03-01"),
    ("2005-04-01", "2008-03-01"),
    ("2008-04-01", "2011-03-01"),
    ("2011-04-01", "2014-03-01"),
    ("2014-04-01", "2017-03-01"),
    ("2017-04-01", "2020-03-01"),
    ("2020-04-01", "2023-03-01"),
]
TWO_SIDED = {"G1": True, "G2": False, "G3": False}


def gsib_array(ids, gmap: pd.Series, bank: np.ndarray) -> np.ndarray:
    g = np.array([gmap.get(int(i), np.nan) for i in ids], float)
    return np.where(bank == 1, g, np.nan)


def vol_test(df, lab_col: str, subset, rng, n_perm: int) -> tuple:
    d = din.m2_sample(df)
    d = d[subset(d)].copy()
    des = me.build_design(d, ("dVIX",), din.CONTROLS)
    _, strata = me.firm_strata(des)
    lab = des.df.groupby("ID_For")[lab_col].first().reindex(des.firms).to_numpy(float)
    r = me.permutation_test(des, None, rng, n_perm, lab, strata)["dVIX"]
    return des, lab, strata, r, int(len(des.firms)), int(np.nansum(lab))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--macro", required=True)
    ap.add_argument("--gsib-map", required=True)
    ap.add_argument("--out", default="results/bank_label")
    ap.add_argument("--reps", type=int, default=499)
    ap.add_argument("--cal-pseudo", type=int, default=100)
    ap.add_argument("--cal-reps", type=int, default=199)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cfg, panel, attrs, sw, shocks, df = din.load_inputs(a.data, a.macro)
    gm = pd.read_csv(a.gsib_map)
    gmap = gm.set_index("ID_For")["gsib_parent"]
    amb = set(gm.loc[gm["ambiguous"] == 1, "ID_For"].astype(int))

    def windows(drop_ambiguous=False):
        ws = []
        for s, e in WINDOWS:
            bw = bc.bank_window(panel, attrs, Window(pd.Timestamp(s), pd.Timestamp(e)), cfg)
            if drop_ambiguous:
                keep = np.array([int(i) not in amb for i in bw.ids])
                bw = bc.BankWindow(
                    bw.label,
                    bw.end,
                    bw.dates,
                    bw.x[:, keep],
                    bw.ids[keep],
                    bw.size[keep],
                    {k: v[keep] for k, v in bw.attrs.items()},
                    bw.country[keep],
                )
            ws.append((bw, gsib_array(bw.ids, gmap, bw.attrs["bank"])))
        return ws

    wins = windows()
    s: dict = {"composition": []}
    for bw, gs in wins:
        G, Ob, N = bl.groups(bw.attrs["bank"], gs)
        s["composition"].append(
            {
                "window": bw.label,
                "n": len(bw.ids),
                "gsib": int(G.sum()),
                "other_bank": int(Ob.sum()),
                "nonbank": int(N.sum()),
                "bd_bank": int(((bw.attrs["bd"] == 1) & (bw.attrs["bank"] == 1)).sum()),
                "bd_nonbank": int(((bw.attrs["bd"] == 1) & (bw.attrs["bank"] == 0)).sum()),
            }
        )

    df = df.copy()
    df["gsib"] = df["ID_For"].map(gmap).astype(float)

    # calibration first
    cal: dict = {}
    for i, name in enumerate(("G1", "G2", "G3")):
        for load in (0.0, 0.25, 0.35):
            rng = np.random.default_rng(3100 + 10 * i + int(load * 100))
            cal[f"{name}_rej_loading_{load}"] = bl.calibrate(name, wins, rng, a.cal_pseudo, a.cal_reps, load, TWO_SIDED[name])
    rng = np.random.default_rng(3200)
    for name, col, sub in (
        ("G4", "gsib", lambda d: d["bank_modal"] == 1),
        ("G5", "bank_modal", lambda d: (d["bank_modal"] == 0) | ((d["bank_modal"] == 1) & (d["gsib"] == 0))),
    ):
        des, lab, strata, _, _, _ = vol_test(df, col, sub, rng, 1)
        groups_ = [np.flatnonzero(strata == k) for k in np.unique(strata)]
        rej = 0
        for _ in range(a.cal_pseudo):
            lp = lab.copy()
            for g in groups_:
                if len(g) > 1:
                    lp[g] = lab[rng.permutation(g)]
            r = me.permutation_test(des, None, rng, 199, lp, strata)["dVIX"]
            p = min(1.0, 2 * min(r["p_upper"], r["p_lower"])) if name == "G4" else r["p_upper"]
            rej += p < 0.05
        cal[f"{name}_placebo_rej"] = rej / a.cal_pseudo
    s["calibration"] = cal
    valid = {
        "G1": cal["G1_rej_loading_0.0"] <= 0.08,
        "G2": cal["G2_rej_loading_0.0"] <= 0.08,
        "G3": cal["G3_rej_loading_0.0"] <= 0.08,
        "G4": cal["G4_placebo_rej"] <= 0.08,
        "G5": cal["G5_placebo_rej"] <= 0.08,
    }
    s["valid"] = valid

    # confirmatory
    for i, name in enumerate(("G1", "G2", "G3")):
        s[name] = bl.pooled_test(name, wins, np.random.default_rng(3300 + i), a.reps, TWO_SIDED[name])
    _, _, _, r4, n4, k4 = vol_test(df, "gsib", lambda d: d["bank_modal"] == 1, np.random.default_rng(3400), 999)
    s["G4"] = {"coef": r4["coef"], "t": r4["t"], "p": min(1.0, 2 * min(r4["p_upper"], r4["p_lower"])), "n_firms": n4, "n_gsib": k4}
    _, _, _, r5, n5, k5 = vol_test(
        df, "bank_modal", lambda d: (d["bank_modal"] == 0) | ((d["bank_modal"] == 1) & (d["gsib"] == 0)), np.random.default_rng(3500), 999
    )
    s["G5"] = {"coef": r5["coef"], "t": r5["t"], "p": r5["p_upper"], "n_firms": n5, "n_other_bank": k5}
    names = ["G1", "G2", "G3", "G4", "G5"]
    adj = holm(np.array([s[k]["p"] for k in names]))
    s["holm"] = {k: float(v) for k, v in zip(names, adj, strict=True)}
    s["significant"] = {k: bool(s["holm"][k] < 0.05 and valid[k]) for k in names}

    # exploratory
    ex: dict = {}
    wa = windows(drop_ambiguous=True)
    for i, name in enumerate(("G1", "G2", "G3")):
        ex[f"{name}_no_ambiguous"] = bl.pooled_test(name, wa, np.random.default_rng(3600 + i), 199, TWO_SIDED[name])
    ex["G1_after_2011"] = bl.pooled_test("G1", wins[3:], np.random.default_rng(3610), 199, True)
    md = pd.read_excel(a.data, sheet_name="MainData", usecols=["ID_For", "FCM BD"])
    sdf = md.assign(sd=md["FCM BD"].astype(str).str.upper().str.contains("SD")).groupby("ID_For")["sd"].max()
    wsd = [(bw, np.where(bw.attrs["bank"] == 1, np.array([float(sdf.get(int(i), False)) for i in bw.ids]), np.nan)) for bw, _ in wins[4:]]
    ex["G1_swap_dealer_from_2014"] = bl.pooled_test("G1", wsd, np.random.default_rng(3620), 199, True)
    df["sdreg"] = df["ID_For"].map(sdf).astype(float)
    _, _, _, r, n, k = vol_test(
        df, "sdreg", lambda d: (d["bank_modal"] == 1) & (d["Date"] >= "2013-01-01"), np.random.default_rng(3630), 499
    )
    ex["G4_swap_dealer_from_2013"] = {
        "coef": r["coef"],
        "t": r["t"],
        "p": min(1.0, 2 * min(r["p_upper"], r["p_lower"])),
        "n_firms": n,
        "n_sd": k,
    }
    s["exploratory"] = ex

    with open(out / "bank_label_summary.json", "w") as fh:
        json.dump(s, fh, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print(json.dumps({k: v for k, v in s.items() if k not in ("exploratory", "composition")}, indent=2, default=str))
    return s


if __name__ == "__main__":
    main()

"""Where customer funds go when an FCM exits (docs/plans/analysis_plan_migration.md).

    python scripts/appendix/migration.py --data EXTENDED.xlsx --macro inputs/macro_monthly.csv --out results/migration

Only aggregate statistics are written.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.appendix import migration as mg
from fcm_network.config import Config
from fcm_network.data.io import load_main_data
from fcm_network.data.panel import build_panel, detect_mergers
from fcm_network.groups import bankcluster as bc
from fcm_network.stats.multitest import holm


def family(bal, labels, mergers, events, pool, rng, n_rep, kinds=("group", "top5")):
    L = np.array([e.L for e in events])
    res = {}
    for kind in kinds:
        A = np.array([mg.event_A(kind, bal, labels, mergers, e.start, e.end, e.group, e.src) for e in events])
        ok = np.isfinite(A)
        H = float(A[ok].sum() / L[ok].sum())
        cache: dict = {}
        null = np.empty(n_rep)
        for r in range(n_rep):
            num = 0.0
            for k in np.flatnonzero(ok):
                cands = pool[k]
                s, en = cands[rng.integers(len(cands))]
                key = (k, s)
                if key not in cache:
                    a = mg.event_A(kind, bal, labels, mergers, s, en, events[k].group, None)
                    cache[key] = 0.0 if not np.isfinite(a) else a
                num += cache[key]
            null[r] = num / L[ok].sum()
        p = (1 + int((null >= H).sum())) / (n_rep + 1)
        res[kind] = {
            "H": H,
            "null_mean": float(null.mean()),
            "null_sd": float(null.std(ddof=1)),
            "p": p,
            "n_events": int(ok.sum()),
            "per_event": [[events[k].group, float(A[k] / L[k])] for k in np.flatnonzero(ok)],
            "power": mg.power_curve(null),
        }
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--macro", required=True)
    ap.add_argument("--out", default="results/migration")
    ap.add_argument("--reps", type=int, default=1999)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cfg = Config()
    panel, rep = build_panel(load_main_data(a.data), cfg)
    attrs = bc.load_attributes(a.data, rep.links)
    labels = attrs.pivot_table(index="Date", columns="ID_For", values="bank", aggfunc="first")
    bal = mg.balances(panel)
    labels = labels.reindex(index=bal.index, columns=bal.columns)
    mergers = detect_mergers(panel)
    mids = set(mergers["from_id"].astype(int))
    vix = pd.read_csv(a.macro, parse_dates=["Date"]).set_index("Date")["VIX"].reindex(bal.index)
    terc = pd.qcut(vix, 3, labels=False)

    def run(min_share, post, n_rep, seed):
        ev_all = mg.find_events(bal, labels, mids, min_share, 5, post)
        ev_all_any = mg.find_events(bal, labels.fillna(-1), mids, 0.0005, 5, post)  # windows to avoid
        wins = [(e.start, e.end) for e in ev_all_any]
        ev = [e for e in ev_all if not e.merger]
        pool = mg.placebo_pool(bal, ev, wins, terc)
        keep = [k for k in range(len(ev)) if pool[k]]
        ev = [ev[k] for k in keep]
        pool = {i: pool[k] for i, k in enumerate(keep)}
        r = family(bal, labels, mergers, ev, pool, np.random.default_rng(seed), n_rep)
        r["events_by_group"] = {"bank": int(sum(e.group == 1 for e in ev)), "nonbank": int(sum(e.group == 0 for e in ev))}
        r["mergers"] = [e for e in ev_all if e.merger]
        return r, ev

    s: dict = {}
    main_r, _ = run(0.0005, 3, a.reps, 4100)
    merg = main_r.pop("mergers")
    s["MG1"] = main_r["group"]
    s["MG2"] = main_r["top5"]
    s["events_by_group"] = main_r["events_by_group"]
    adj = holm(np.array([s["MG1"]["p"], s["MG2"]["p"]]))
    s["holm"] = {"MG1": float(adj[0]), "MG2": float(adj[1])}
    s["significant"] = {k: bool(v < 0.05) for k, v in s["holm"].items()}

    ex: dict = {}
    by = {}
    for g, nm in ((1.0, "bank_source"), (0.0, "nonbank_source")):
        v = [x for gg, x in s["MG1"]["per_event"] if gg == g]
        by[nm] = {"n": len(v), "median_A_over_L": float(np.median(v)) if v else None}
    ex["MG1_by_source_group"] = by
    lab_m = []
    for e in merg:
        m = mergers[mergers["from_id"] == e.src]
        if m.empty:
            continue
        j = int(m["to_id"].iloc[0])
        tl = labels.at[e.t, j] if j in labels.columns else np.nan
        lab_m.append({"source_bank": e.group, "receiver_bank": float(tl) if np.isfinite(tl) else None})
    ex["mergers_same_group"] = {
        "n": len(lab_m),
        "same": int(sum(1 for d in lab_m if d["receiver_bank"] is not None and d["receiver_bank"] == d["source_bank"])),
    }
    for th in (0.0001, 0.001):
        r, _ = run(th, 3, 499, 4200 + int(th * 1e5))
        ex[f"threshold_{th}"] = {k: {"H": r[k]["H"], "p": r[k]["p"], "n": r[k]["n_events"]} for k in ("group", "top5")}
    for post in (1, 6):
        r, _ = run(0.0005, post, 499, 4300 + post)
        ex[f"post_{post}"] = {k: {"H": r[k]["H"], "p": r[k]["p"], "n": r[k]["n_events"]} for k in ("group", "top5")}
    s["exploratory"] = ex

    with open(out / "migration_summary.json", "w") as fh:
        json.dump(s, fh, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    brief = {
        k: ({kk: vv for kk, vv in v.items() if kk != "per_event"} if isinstance(v, dict) else v) for k, v in s.items() if k != "exploratory"
    }
    print(json.dumps(brief, indent=2, default=str))
    print(json.dumps(ex, indent=2, default=str))
    return s


if __name__ == "__main__":
    main()

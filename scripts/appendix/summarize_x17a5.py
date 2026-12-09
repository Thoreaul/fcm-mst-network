"""Coverage and descriptive ratios of the X-17A-5 reports collected by scripts/appendix/collect_x17a5.py.

    python scripts/appendix/summarize_x17a5.py --x17a5 .cache/x17a5 --out results/x17a5

Writes ``.cache/x17a5/firm_year.csv`` (FCM-level, not distributed) and an
aggregate ``coverage_summary.json``. Descriptive only; no test.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.appendix import x17a5 as xr


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--x17a5", default=".cache/x17a5")
    ap.add_argument("--out", default="results/x17a5")
    a = ap.parse_args(argv)
    X, out = Path(a.x17a5), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fl = pd.read_csv(X / "filings.csv", dtype={"cik": str})
    m = pd.read_csv(X / "matches.csv", dtype={"cik": str}).dropna(subset=["cik"])
    rows = []
    for r in fl.itertuples():
        p = X / "docs" / r.accession / "text.txt"
        if not os.path.exists(p):
            continue
        t = p.read_text(errors="ignore")
        d = pd.Timestamp(r.date)
        rows.append(
            {
                "cik": r.cik,
                "accession": r.accession,
                "filed": d,
                "report_year": d.year - 1 if d.month <= 6 else d.year,
                "n_chars": len(t),
                **xr.extract(t),
            }
        )
    x = pd.DataFrame(rows)
    link = x.merge(m[["ID_For", "cik", "first", "last", "bank"]], on="cik")
    link = link[(link["report_year"] >= link["first"]) & (link["report_year"] <= link["last"])]  # FCM's active years only
    link = link.sort_values("filed").drop_duplicates(["ID_For", "report_year"], keep="last")
    link.to_csv(X / "firm_year.csv", index=False)

    ok = link[link["total_assets"].notna()].copy()
    ok["sub"] = np.where(ok["has_subordinated_line"], ok["subordinated"], 0.0)
    ok = ok[ok["sub"].notna()]
    ok["sub_ta"] = ok["sub"] / ok["total_assets"]
    ok["eq_ta"] = ok["total_equity"] / ok["total_assets"]
    ok = ok[(ok["sub_ta"] >= 0) & (ok["sub_ta"] < 1)]
    g = ok.groupby("bank")
    by = pd.DataFrame(
        {
            "firm_years": g.size(),
            "fcms": g["ID_For"].nunique(),
            "share_with_sub_line": g["has_subordinated_line"].mean(),
            "median_sub_over_assets": g["sub_ta"].median(),
            "mean_sub_over_assets": g["sub_ta"].mean(),
            "median_equity_over_assets": g["eq_ta"].median(),
            "equity_read": g["eq_ta"].count(),
        }
    )
    cov = ok.groupby(["report_year", "bank"])["ID_For"].nunique().unstack(fill_value=0)
    s = {
        "matched_fcms": int(m["ID_For"].nunique()),
        "linked_firm_years": int(len(link)),
        "paper_or_empty": int((link["n_chars"] < 5000).sum()),
        "text_docs": int((link["n_chars"] >= 5000).sum()),
        "statement_read": int(len(ok)),
        "by_bank": by.reset_index().to_dict(orient="records"),
        "fcms_by_year": {str(k): {str(int(c)): int(v) for c, v in row.items()} for k, row in cov.iterrows()},
    }
    with open(out / "coverage_summary.json", "w") as fh:
        json.dump(s, fh, indent=2, default=float)
    print(json.dumps(s, indent=2, default=float))


if __name__ == "__main__":
    main()

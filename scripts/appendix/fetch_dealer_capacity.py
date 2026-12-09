"""Monthly dealer capacity and repo spread inputs for scripts/appendix/dealer_capacity.py.

    python scripts/appendix/fetch_dealer_capacity.py --out inputs/dealer_capacity_monthly.csv

Sources (public, aggregate): New York Fed primary dealer statistics API
(net Treasury positions PDPOSGST-TOT; Treasury repo PDSORA-UTSETTOT and
reverse repo PDSIRRA-UTSETTOT) and the OFR short-term funding monitor API
(SOFR and EFFR). Weekly and daily values are averaged by month.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import urllib.request

import pandas as pd

UA = os.environ.get("HTTP_USER_AGENT", "fcm-mst-network research script")


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        b = r.read()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def pd_series(key: str) -> pd.Series:
    d = pd.DataFrame(json.loads(get(f"https://markets.newyorkfed.org/api/pd/get/{key}.json"))["pd"]["timeseries"])
    d["asofdate"] = pd.to_datetime(d["asofdate"])
    return pd.to_numeric(d.set_index("asofdate")["value"], errors="coerce")


def ofr_series(mnemonic: str) -> pd.Series:
    d = json.loads(get(f"https://data.financialresearch.gov/v1/series/timeseries?mnemonic={mnemonic}"))
    rows = d if isinstance(d, list) else d["timeseries"]["aggregation"]
    s = pd.DataFrame(rows, columns=["date", "v"])
    s["date"] = pd.to_datetime(s["date"])
    return s.set_index("date")["v"].astype(float)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="inputs/dealer_capacity_monthly.csv")
    a = ap.parse_args(argv)
    net = pd_series("PDPOSGST-TOT")
    gross = pd_series("PDSORA-UTSETTOT") + pd_series("PDSIRRA-UTSETTOT")
    sofr, effr = ofr_series("FNYR-SOFR-A"), ofr_series("FNYR-EFFR-A")
    m = pd.DataFrame({"pd_tsy_net": net.resample("MS").mean(), "pd_tsy_repo_gross": gross.resample("MS").mean()})
    m = m.join((sofr - effr.reindex(sofr.index)).dropna().resample("MS").mean().rename("sofr_minus_effr"), how="outer")
    m.index.name = "Date"
    m.to_csv(a.out)
    print(m.notna().sum().to_dict())


if __name__ == "__main__":
    main()

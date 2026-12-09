"""Synthetic FCM panel with the same layout as the CFTC file.

The real "FCM database" workbook is not redistributed with this repository.
This generator produces a workbook with the same sheets, columns and quirks
(month names in early years, amounts stored as text, missing IDs before 2002,
zero domestic balances, reporting gaps, entry and exit) so that the full
pipeline and the test-suite can run anywhere.

The data-generating process is a factor model for monthly growth:

    g_it = beta_i * f_t + gamma_i * h_{s(i), t} + sigma_i * e_it

with a market factor ``f``, sector factors ``h`` and loadings ``beta_i`` that
increase with firm size. Between mid-2019 and mid-2021 a designated hub FCM's
own shock enters most other firms' growth, which should show up as a spike in
MST degree centralization. None of the numbers produced here are results.
"""

from __future__ import annotations

import calendar
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.config import COL_ID, COL_MONTH, COL_O_RAW, COL_S_RAW, COL_YEAR


def generate(seed: int = 7, n_firms: int = 120, start: str = "1995-01", end: str = "2025-12"):
    rng = np.random.default_rng(seed)
    months = pd.period_range(start, end, freq="M")
    T = len(months)
    n_sectors = 4

    # Entry and exit: the industry consolidates over time.
    entry = rng.integers(0, T // 2, n_firms)
    entry[: n_firms // 2] = 0
    life = rng.integers(48, int(1.4 * T), n_firms)
    exit_ = np.minimum(entry + life, T)
    exit_[:25] = T  # a core of long-lived firms

    size0 = rng.lognormal(mean=19.0, sigma=1.6, size=n_firms)
    size_rank = size0.argsort().argsort() / (n_firms - 1)
    beta = 0.2 + 0.8 * size_rank + rng.normal(0, 0.1, n_firms)
    sector = rng.integers(0, n_sectors, n_firms)
    gamma = rng.uniform(0.3, 1.0, n_firms)
    sigma = 0.02 + 0.06 * (1 - size_rank)
    s_ratio = np.where(rng.random(n_firms) < 0.4, 0.0, rng.uniform(0.02, 0.5, n_firms))

    stress = np.zeros(T)
    for a, b in (("2008-09", "2009-06"), ("2020-03", "2020-09")):
        stress[(months >= pd.Period(a)) & (months <= pd.Period(b))] = 1.0
    f = rng.normal(0.004, 0.02, T) * (1 + 1.5 * stress)
    h = rng.normal(0, 0.025, (n_sectors, T))
    e = rng.normal(0, 1, (n_firms, T))

    hub = int(np.argsort(size0)[-4])  # the 4th largest firm
    exit_[hub] = T
    entry[hub] = 0
    hub_era = (months >= pd.Period("2019-06")) & (months <= pd.Period("2021-05"))
    follow = rng.random(n_firms) < 0.5
    follow[hub] = False
    g = beta[:, None] * f + gamma[:, None] * h[sector] + sigma[:, None] * e
    hub_shock = rng.normal(0, 0.05, hub_era.sum())
    g[hub, hub_era] += hub_shock
    g[np.ix_(follow, hub_era)] += 0.9 * hub_shock

    level = size0[:, None] * np.exp(np.cumsum(g, axis=1))

    rows = []
    for i in range(n_firms):
        for t in range(entry[i], exit_[i]):
            if rng.random() < 0.006:  # reporting gap
                continue
            per = months[t]
            o = level[i, t]
            if rng.random() < 0.003:
                o = 0.0
            s = o * s_ratio[i]
            month_val = calendar.month_name[per.month] if per.year < 2005 else per.month
            rows.append(
                {
                    COL_ID: float(i + 1) if per >= pd.Period("2002-03") else np.nan,
                    " Merchant Name": f"SYNTHETIC FCM {i + 1:03d}",
                    COL_O_RAW: str(int(round(o))),
                    COL_S_RAW: round(s, 0),
                    COL_YEAR: per.year,
                    COL_MONTH: month_val,
                }
            )
    main = pd.DataFrame(rows)
    lookup = pd.DataFrame(
        {
            "ID": np.arange(1, n_firms + 1),
            "Name": [f"SYNTHETIC FCM {i:03d}" for i in range(1, n_firms + 1)],
            "First month": [str(months[entry[i]]) for i in range(n_firms)],
        }
    )

    # Log-VIX AR(1) with crisis spikes; FRED-style monthly CSV.
    lv = np.empty(T)
    lv[0] = np.log(18)
    for t in range(1, T):
        lv[t] = 0.85 * lv[t - 1] + 0.15 * np.log(18) + 0.12 * rng.normal() + 0.25 * stress[t]
    vix = pd.DataFrame({"observation_date": months.to_timestamp().strftime("%Y-%m-%d"), "VIXCLS": np.exp(lv).round(2)})
    return main, lookup, vix


def write_synthetic(out_dir: str | Path, seed: int = 7) -> tuple[Path, Path]:
    """Write ``FCM_synthetic.xlsx`` (MainData, IDlookup) and ``VIXCLS_synthetic.csv``."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    main, lookup, vix = generate(seed=seed)
    xlsx = out_dir / "FCM_synthetic.xlsx"
    with pd.ExcelWriter(xlsx) as w:
        main.to_excel(w, sheet_name="MainData", index=False)
        lookup.to_excel(w, sheet_name="IDlookup", index=False)
    vix_path = out_dir / "VIXCLS_synthetic.csv"
    vix.to_csv(vix_path, index=False)
    return xlsx, vix_path

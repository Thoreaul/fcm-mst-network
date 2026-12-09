"""Market-share concentration: CR_k, HHI and the equivalent number of firms."""

from __future__ import annotations

import pandas as pd

from fcm_network.config import Config
from fcm_network.data.panel import share_col


def concentration_table(panel: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Monthly CR_k, HHI and 1/HHI for every segment.

    ``CR_k = sum of the k largest shares``; ``HHI = sum of squared shares``
    (on the 0-1 scale, so a monopoly has HHI = 1). ``1/HHI`` is the number of
    equal-sized firms that would give the same HHI.
    """
    g = panel.groupby("Date")
    cols: dict[str, pd.Series] = {}
    for seg in cfg.segments:
        s = share_col(seg)
        for k in cfg.top_k:
            cols[f"CR{k} {seg}"] = g[s].apply(lambda x, k=k: x.nlargest(k).sum())
        hhi = g[s].apply(lambda x: (x**2).sum())
        cols[f"HHI {seg}"] = hhi
        cols[f"N_eq {seg}"] = 1.0 / hhi.where(hhi > 0)
        cols[f"N {seg}"] = g[s].count()
    out = pd.DataFrame(cols)
    out.index.name = "Date"
    return out.reset_index()

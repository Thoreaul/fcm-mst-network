"""Loading the raw CFTC FCM panel, the FCM name lookup and the VIX series."""

from __future__ import annotations

import calendar
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from fcm_network.config import COL_ID, COL_MONTH, COL_O_RAW, COL_S_RAW, COL_YEAR

log = logging.getLogger(__name__)

_MONTH_NAMES = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
_MONTH_NAMES.update({name.lower(): i for i, name in enumerate(calendar.month_abbr) if name})


def parse_month(value) -> float:
    """Parse a month given as 1-12, '07', 'July' or 'Jul'. Returns NaN if unparseable.

    The CFTC sheet stores early months as English names and later months as
    integers, so both forms must be handled.
    """
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan
    if isinstance(value, (int, np.integer)):
        m = int(value)
    elif isinstance(value, (float, np.floating)):
        if not float(value).is_integer():
            return np.nan
        m = int(value)
    else:
        s = str(value).strip().lower().rstrip(".")
        if s.isdigit():
            m = int(s)
        else:
            m = _MONTH_NAMES.get(s, -1)
    return float(m) if 1 <= m <= 12 else np.nan


def _read_sheet(path: Path, sheet: str, usecols=None) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix in {".xls", ".xlsx", ".xlsm"}:
        return pd.read_excel(path, sheet_name=sheet, usecols=usecols)
    if suffix == ".csv":
        df = pd.read_csv(path)
        return df[usecols] if usecols is not None else df
    raise ValueError(f"Unsupported file type: {path}")


def load_main_data(path: str | Path) -> pd.DataFrame:
    """Read the MainData sheet and return a tidy FCM-month panel.

    Returns columns ``ID_For`` (Int64, may be missing), ``Date`` (month start),
    ``O`` and ``S`` (float; unparseable amounts become NaN). No rows are
    dropped here except those whose date cannot be parsed; all cleaning
    decisions are made in :mod:`fcm_network.panel` so that they are logged.
    """
    path = Path(path)
    raw = _read_sheet(path, "MainData", usecols=[COL_ID, COL_O_RAW, COL_S_RAW, COL_YEAR, COL_MONTH])

    month = raw[COL_MONTH].map(parse_month)
    year = pd.to_numeric(raw[COL_YEAR], errors="coerce")
    ok = month.notna() & year.notna()
    if (~ok).any():
        log.warning("Dropping %d rows with unparseable Year/Month", int((~ok).sum()))

    out = pd.DataFrame(
        {
            "ID_For": pd.to_numeric(raw[COL_ID], errors="coerce").astype("Int64"),
            "Date": pd.to_datetime({"year": year[ok].astype(int), "month": month[ok].astype(int), "day": 1}),
            "O": pd.to_numeric(raw[COL_O_RAW], errors="coerce"),
            "S": pd.to_numeric(raw[COL_S_RAW], errors="coerce"),
        }
    )
    out = out.loc[ok].reset_index(drop=True)
    log.info("Loaded %d raw FCM-month records from %s", len(out), path.name)
    return out


def load_id_lookup(path: str | Path) -> pd.DataFrame:
    """Return a one-row-per-ID mapping ``ID -> Name`` from the IDlookup sheet.

    An ID can appear several times (renamings). If a ``First month`` column is
    present the most recent name is kept; otherwise the last listed name.
    """
    path = Path(path)
    lk = _read_sheet(path, "IDlookup")
    lk = lk.rename(columns=lambda c: str(c).strip())
    if "First month" in lk.columns:
        lk["First month"] = pd.to_datetime(lk["First month"], errors="coerce")
        lk = lk.sort_values(["ID", "First month"])
    lk = lk.drop_duplicates(subset="ID", keep="last")
    return lk[["ID", "Name"]].rename(columns={"ID": "ID_For"}).reset_index(drop=True)


def load_vix(path: str | Path) -> pd.DataFrame:
    """Load FRED VIXCLS (daily or monthly) and return a monthly mean series.

    Output columns: ``Date`` (month start) and ``VIX``. Daily data are averaged
    within each calendar month; monthly data pass through unchanged.
    """
    df = pd.read_csv(path)
    date_col = next(c for c in df.columns if c.lower() in {"observation_date", "date"})
    df["Date"] = pd.to_datetime(df[date_col])
    df["VIX"] = pd.to_numeric(df["VIXCLS"], errors="coerce")  # FRED writes '.' for holidays
    df = df.dropna(subset=["VIX"])
    monthly = df.set_index("Date")["VIX"].resample("MS").mean().dropna().rename("VIX").reset_index()
    return monthly

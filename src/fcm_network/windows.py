"""Rolling estimation windows."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True, order=True)
class Window:
    """A window of calendar months, both ends inclusive."""

    start: pd.Timestamp
    end: pd.Timestamp

    @property
    def label(self) -> str:
        return f"{self.start:%Y-%m}..{self.end:%Y-%m}"

    @property
    def n_months(self) -> int:
        return (self.end.year - self.start.year) * 12 + (self.end.month - self.start.month) + 1


def rolling_windows(
    first_start: str | pd.Timestamp,
    last_month: str | pd.Timestamp,
    length_months: int,
    step_months: int = 1,
) -> list[Window]:
    """All complete windows of ``length_months`` that end on or before ``last_month``.

    With the default settings (first start 2002-04, 36 months, step 1, data
    through 2025-12) this gives 250 windows, from 2002-04..2005-03 to
    2023-01..2025-12.
    """
    if length_months < 2 or step_months < 1:
        raise ValueError("length_months must be >= 2 and step_months >= 1")
    start = pd.Timestamp(first_start).to_period("M").to_timestamp()
    last = pd.Timestamp(last_month).to_period("M").to_timestamp()
    out: list[Window] = []
    while True:
        end = start + pd.DateOffset(months=length_months - 1)
        if end > last:
            break
        out.append(Window(start, end))
        start = start + pd.DateOffset(months=step_months)
    return out


def non_overlapping(windows: list[Window]) -> list[Window]:
    """Greedy subset of windows with no common month (for inference)."""
    out: list[Window] = []
    for w in sorted(windows):
        if not out or w.start > out[-1].end:
            out.append(w)
    return out

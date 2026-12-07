"""Configuration for the FCM correlation-network pipeline.

Every numerical choice used in the analysis lives here so that a run is fully
described by one :class:`Config` object (and can be serialised next to its
results).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

# Raw column names in the CFTC "FCM database" MainData sheet.
COL_ID = "ID_For"
COL_YEAR = "Year"
COL_MONTH = "Month"
COL_O_RAW = "Customers' Seg Required 4d(a)(2)"
COL_S_RAW = "Customer Amount Pt. 30 Required"

# Short names used everywhere after loading.
#   O     : customer segregated funds required under CEA 4d(a)(2) (U.S. exchanges)
#   S     : secured amount required under CFTC Part 30 (foreign exchanges)
#   O + S : total customer funds held by the FCM
SEGMENTS: tuple[str, ...] = ("O", "S", "O + S")

# Network specifications:
#   "raw"             : correlations of the growth rates themselves
#   "market_residual" : correlations after removing the market mode (each
#                       FCM's growth regressed on the leave-one-out
#                       cross-sectional mean); see fastnet.remove_market_mode
SPECS: tuple[str, ...] = ("raw", "market_residual")

# Two kinds of monthly growth series are built for each segment:
#   "Absolute Value" : growth of the FCM's own balance
#   "Market Share"   : growth of the FCM's share of the segment total
VALUE_TYPES: tuple[str, ...] = ("Absolute Value", "Market Share")


@dataclass(frozen=True)
class Config:
    # --- cleaning -----------------------------------------------------------
    # Drop FCM-months whose domestic segregated requirement (O) is zero.
    drop_zero_domestic: bool = True
    # Link business transfers that the data record under two IDs (e.g. Merrill
    # Lynch -> BofA Securities, 2019): an FCM whose last month is t and exactly
    # one FCM whose first month is t+1 with a starting balance within
    # succession_ratio of the exiting one's last balance, and vice versa.
    link_successions: bool = True
    succession_ratio: tuple[float, float] = (2 / 3, 3 / 2)
    # First month of the analysis sample (records before this have no FCM ID).
    sample_start: str = "2002-03-01"

    # --- rolling windows ----------------------------------------------------
    window_months: int = 36
    step_months: int = 1
    # First window starts here (one month after sample_start, because the first
    # growth rate needs a previous month).
    first_window_start: str = "2002-04-01"

    # --- correlation ----------------------------------------------------------
    # "spearman" (rank correlation; one month can move a correlation by at most
    # about 3/(T-1)) or "pearson" (one extreme month can dominate it).
    corr_method: str = "spearman"

    # --- mergers into existing FCMs -------------------------------------------
    # When an FCM exits and an existing FCM's balance jumps the next month by
    # about the exiting balance, the receiver's growth in that month is a merger
    # artifact, not a flow; it is set to missing (concentration is unchanged).
    mask_mergers: bool = True
    merger_ratio: tuple[float, float] = (2 / 3, 3 / 2)
    merger_jump_mult: float = 3.0

    # --- node filters inside a window --------------------------------------
    # Minimum number of non-missing monthly growth observations per FCM.
    min_obs: int = 24
    # Keep only FCMs that still report a growth rate in the window's last month.
    require_alive_at_end: bool = True
    # Minimum number of overlapping months for a pairwise correlation.
    min_overlap: int = 12

    # --- concentration ------------------------------------------------------
    top_k: tuple[int, ...] = (4, 8)

    # --- econometrics -------------------------------------------------------
    granger_max_lag: int = 6
    significance: float = 0.05

    # --- validation (null models + block bootstrap) -------------------------
    validate: bool = False
    validate_value_types: tuple[str, ...] = ("Absolute Value",)
    null_methods: tuple[str, ...] = ("permute", "cyclic", "one_factor")
    # Idiosyncratic noise of the one-factor null: "bootstrap" resamples each
    # FCM's own fitted residuals; "gaussian" draws normal noise (for comparison).
    one_factor_noise: str = "bootstrap"
    null_reps: int = 99
    bootstrap_reps: int = 100
    block_length: int = 6
    seed: int = 20251231
    n_jobs: int = 0  # 0 = all available cores

    # --- misc ---------------------------------------------------------------
    segments: tuple[str, ...] = SEGMENTS
    value_types: tuple[str, ...] = VALUE_TYPES
    specs: tuple[str, ...] = SPECS
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["top_k"] = list(self.top_k)
        d["succession_ratio"] = list(self.succession_ratio)
        d["merger_ratio"] = list(self.merger_ratio)
        d["segments"] = list(self.segments)
        d["value_types"] = list(self.value_types)
        for key in ("specs", "validate_value_types", "null_methods"):
            d[key] = list(d[key])
        return d

    @classmethod
    def from_yaml(cls, path: str | Path) -> Config:
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        tuple_keys = (
            "top_k",
            "segments",
            "value_types",
            "specs",
            "validate_value_types",
            "null_methods",
            "succession_ratio",
            "merger_ratio",
        )
        for key in tuple_keys:
            if key in raw:
                raw[key] = tuple(raw[key])
        return cls(**raw)

    def to_yaml(self, path: str | Path) -> None:
        with open(path, "w", encoding="utf-8") as f:
            yaml.safe_dump(self.to_dict(), f, sort_keys=False, allow_unicode=True)

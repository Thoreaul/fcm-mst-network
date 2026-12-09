"""Command-line entry point: ``fcm-network``."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from dataclasses import replace
from pathlib import Path

from fcm_network.config import Config


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="fcm-network", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run the full pipeline")
    r.add_argument(
        "--data",
        default=os.environ.get("FCM_DATA"),
        help="FCM workbook (MainData + IDlookup sheets); defaults to $FCM_DATA",
    )
    r.add_argument("--vix", default=os.environ.get("FCM_VIX"), help="FRED VIXCLS csv; defaults to $FCM_VIX")
    r.add_argument("--config", help="YAML config overriding the defaults")
    r.add_argument("--out", default="results", help="output directory")
    r.add_argument("--no-figures", action="store_true")
    r.add_argument("--validate", action="store_true", help="run null-model tests and block bootstrap")
    r.add_argument("--null-reps", type=int, help="surrogates per window and null model")
    r.add_argument("--bootstrap-reps", type=int, help="block-bootstrap replicates per window")
    r.add_argument("--jobs", type=int, help="worker processes for validation (0 = all cores)")

    s = sub.add_parser("synthetic", help="write a synthetic workbook with the CFTC layout")
    s.add_argument("--out", default="data/synthetic")
    s.add_argument("--seed", type=int, default=7)

    p.add_argument("-v", "--verbose", action="store_true")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if a.cmd == "synthetic":
        from fcm_network.data.synthetic import write_synthetic

        x, v = write_synthetic(a.out, a.seed)
        print(f"wrote {x} and {v}")
        return 0

    if not a.data:
        p.error("no data file: pass --data or set the FCM_DATA environment variable")
    from fcm_network.networks.pipeline import run

    cfg = Config.from_yaml(a.config) if a.config else Config()
    overrides = {
        "validate": True if a.validate else None,
        "null_reps": a.null_reps,
        "bootstrap_reps": a.bootstrap_reps,
        "n_jobs": a.jobs,
    }
    cfg = replace(cfg, **{k: v for k, v in overrides.items() if v is not None})
    run(a.data, a.out, vix=a.vix, cfg=cfg, make_figures=not a.no_figures)
    print(f"results written to {Path(a.out).resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Run the whole analysis, stage by stage, from the private FCM workbook and the public inputs.

python scripts/run_pipeline.py --data "/path/FCM workbook.xls" --inputs inputs --results results
python scripts/run_pipeline.py ... --from margin_valuation        # resume from a stage
python scripts/run_pipeline.py ... --only global_correction figures
python scripts/run_pipeline.py --list

Each stage runs one script with a pre-registered plan (docs/preregistration.md);
outputs go to RESULTS/<stage>. Public inputs come from scripts/fetch_public_data.py.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def stages(data: str, inp: Path, res: Path, jobs: int) -> list[tuple[str, str, list[list[str]]]]:
    """(name, question, commands); later stages read earlier stages' outputs."""
    py = [sys.executable]
    s = lambda name: str(HERE / f"{name}.py")  # noqa: E731
    macro, vix = str(inp / "macro_monthly.csv"), str(inp / "VIXCLS_monthly.csv")
    dgs10, gold = str(inp / "DGS10_daily.csv"), str(inp / "IR14270.csv")
    xlsx, im = str(inp / "cleared_margin.xlsx"), str(inp / "cleared_margin_customer_futures.csv")
    r = lambda d: str(res / d)  # noqa: E731
    return [
        (
            "networks_and_factors",
            "how many common factors; is there a dominant FCM; do crises tighten co-movement",
            [[*py, s("run_study"), "--data", data, "--vix", vix, "--out", r("study"), "--jobs", str(jobs)]],
        ),
        (
            "bank_clustering",
            "do bank FCMs co-move beyond size, broker-dealer status and foreign parent",
            [[*py, s("run_bank_clustering"), "--data", data, "--macro", macro, "--out", r("bank_clustering"), "--jobs", str(jobs)]],
        ),
        (
            "volatility_response",
            "do bank FCMs' funds respond more to volatility shocks",
            [
                [*py, s("run_volatility_response"), mode, "--data", data, "--macro", macro, "--out", r("volatility_response")]
                for mode in ("calibrate", "run")
            ],
        ),
        (
            "flows_capital_timing",
            "is it a transfer, does capital matter, does the response follow the shock",
            [
                [*py, s("run_flows_capital_timing"), mode, "--data", data, "--macro", macro, "--out", r("flows_capital_timing")]
                for mode in ("calibrate", "run")
            ],
        ),
        (
            "failures_robustness",
            "do non-bank FCMs lose funds when a non-bank FCM fails; robustness checks",
            [[*py, s("run_failures_robustness"), "--data", data, "--macro", macro, "--out", r("failures_robustness"), "--part", "all"]],
        ),
        (
            "margin_valuation",
            "does clearing-house margin or Treasury valuation explain the response",
            [
                [
                    *py,
                    s("run_margin_valuation"),
                    "--results",
                    str(res),
                    "--dgs10",
                    dgs10,
                    "--gold",
                    gold,
                    "--margin",
                    im,
                    "--out",
                    r("margin_valuation"),
                ]
            ],
        ),
        (
            "pnl_funding",
            "do customer P&L or funding liquidity explain the rest",
            [
                [
                    *py,
                    s("run_pnl_funding"),
                    "--results",
                    str(res),
                    "--fred",
                    str(inp / "fred_pnl_funding_daily.csv"),
                    "--dgs10",
                    dgs10,
                    "--gold",
                    gold,
                    "--margin",
                    im,
                    "--out",
                    r("pnl_funding"),
                ]
            ],
        ),
        (
            "margin_concentration",
            "is the margin at the largest clearing firms; buffers, deposits, capacity",
            [
                [
                    *py,
                    s("run_margin_concentration"),
                    "--data",
                    data,
                    "--macro",
                    macro,
                    "--results",
                    str(res),
                    "--margin-xlsx",
                    xlsx,
                    "--deposits",
                    str(inp / "DPSLCBW027SBOG.csv"),
                    "--out",
                    r("margin_concentration"),
                ]
            ],
        ),
        (
            "rates_clients",
            "Treasury volatility and leveraged-fund positions",
            [
                [
                    *py,
                    s("run_rates_clients"),
                    "--results",
                    str(res),
                    "--dgs10",
                    dgs10,
                    "--tff",
                    str(inp / "tff_financial.csv"),
                    "--margin",
                    im,
                    "--out",
                    r("rates_clients"),
                ]
            ],
        ),
        (
            "channel_tests",
            "add-ons, options, intermediaries, the dollar, non-bank heterogeneity, buffers, client base",
            [
                [
                    *py,
                    s("run_channel_tests"),
                    "--test",
                    t,
                    "--data",
                    data,
                    "--inputs",
                    str(inp),
                    "--results",
                    str(res),
                    "--margin-xlsx",
                    xlsx,
                    "--out",
                    r("channel_tests"),
                ]
                for t in ("buffers", "addons_options", "intermediaries_dollar", "nonbank_heterogeneity", "client_base")
            ],
        ),
        (
            "mst_mechanism",
            "do the margin and hedging factors organise the network (MST)",
            [[*py, s("run_mst_mechanism"), "--data", data, "--inputs", str(inp), "--out", r("mst_mechanism"), "--jobs", str(jobs)]],
        ),
        (
            "network_extensions",
            "detectability, directed and partial-correlation MSTs, lead-lag, quarter end, DSRO, second layer",
            [
                [
                    *py,
                    s("run_network_extensions"),
                    "--data",
                    data,
                    "--results",
                    str(res),
                    "--macro",
                    macro,
                    "--out",
                    r("network_extensions"),
                    "--jobs",
                    str(jobs),
                ]
            ],
        ),
        (
            "communities",
            "community methods: competing partitions, pooling, semi-supervised, residual fit, hierarchical, centralities",
            [[*py, s("run_communities"), "--data", data, "--results", str(res), "--out", r("communities"), "--jobs", str(jobs)]],
        ),
        (
            "global_correction",
            "which results survive correction across all confirmatory tests",
            [[*py, s("run_global_correction"), "--results", str(res), "--out", r("global_correction")]],
        ),
        (
            "figures",
            "README figures from aggregate results",
            [[*py, s("make_readme_figures"), "--results", str(res), "--out", str(HERE.parent / "docs" / "figures")]],
        ),
    ]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="private FCM workbook")
    ap.add_argument("--inputs", default="inputs")
    ap.add_argument("--results", default="results")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--from", dest="start")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    plan = stages(a.data or "", Path(a.inputs), Path(a.results), a.jobs)
    names = [p[0] for p in plan]
    if a.list:
        for i, (n, q, _) in enumerate(plan, 1):
            print(f"{i:2d}. {n:22s} {q}")
        return
    if not a.data:
        ap.error("--data is required")
    if a.only:
        unknown = set(a.only) - set(names)
        if unknown:
            ap.error(f"unknown stages: {sorted(unknown)}")
        plan = [p for p in plan if p[0] in a.only]
    elif a.start:
        if a.start not in names:
            ap.error(f"unknown stage: {a.start}")
        plan = plan[names.index(a.start) :]
    env = dict(os.environ)
    env.pop("PYTHONSAFEPATH", None)  # stages import shared helpers from sibling scripts
    env["PYTHONPATH"] = os.pathsep.join(p for p in (str(HERE), env.get("PYTHONPATH", "")) if p)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        env.setdefault(var, "1")  # stages parallelise over processes; one BLAS thread each
    for name, question, cmds in plan:
        t0 = time.time()
        print(f"== {name}: {question}", flush=True)
        for cmd in cmds:
            subprocess.run(cmd, check=True, cwd=HERE, env=env)
        print(f"   done in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()

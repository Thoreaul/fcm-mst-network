"""Reproduce every result of the study, stage by stage, in the order of the paper.

python scripts/run_all.py --data "/path/FCM workbook.xls" --inputs inputs --results results --figures-out docs/figures
python scripts/run_all.py ... --data-ext .cache/fcm_panel_ext.xlsx [--events EVENTS.csv]   # held-out window, labels, transfers
python scripts/run_all.py ... --data-ext .cache/fcm_panel_ext.xlsx --appendix [--gsib-map MAP.csv]
python scripts/run_all.py ... --from margin_valuation        # resume from a stage
python scripts/run_all.py ... --only global_correction figures
python scripts/run_all.py --list

Each stage runs one script under one pre-specified plan (docs/analysis_plans.md);
outputs go to RESULTS/<stage>, figures to RESULTS/figures unless --figures-out. Public inputs come from scripts/00_fetch_public_data.py.
The two appendix stages pnl_funding and rates_clients run with the core stages because
the multiple-testing correction counts their tests.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def stages(data: str, inp: Path, res: Path, jobs: int, figs: Path) -> list[tuple[str, str, list[list[str]]]]:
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
            [[*py, s("01_factors_and_networks"), "--data", data, "--vix", vix, "--out", r("study"), "--jobs", str(jobs)]],
        ),
        (
            "bank_clustering",
            "do bank FCMs co-move beyond size, broker-dealer status and foreign parent",
            [[*py, s("02_bank_groups"), "--data", data, "--macro", macro, "--out", r("bank_clustering"), "--jobs", str(jobs)]],
        ),
        (
            "volatility_response",
            "do bank FCMs' funds respond more to volatility shocks",
            [
                [*py, s("03_volatility_response"), mode, "--data", data, "--macro", macro, "--out", r("volatility_response")]
                for mode in ("calibrate", "run")
            ],
        ),
        (
            "flows_capital_timing",
            "is it a transfer, does capital matter, does the response follow the shock",
            [
                [*py, s("04_flows_capital_timing"), mode, "--data", data, "--macro", macro, "--out", r("flows_capital_timing")]
                for mode in ("calibrate", "run")
            ],
        ),
        (
            "failures_robustness",
            "do non-bank FCMs lose funds when a non-bank FCM fails; robustness checks",
            [[*py, s("05_failures"), "--data", data, "--macro", macro, "--out", r("failures_robustness"), "--part", "all"]],
        ),
        (
            "margin_valuation",
            "does clearing-house margin or Treasury valuation explain the response",
            [
                [
                    *py,
                    s("06_margin_and_valuation"),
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
                    s("appendix/pnl_funding"),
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
                    s("07_margin_concentration"),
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
                    s("appendix/rates_clients"),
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
                    s("08_channel_tests"),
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
            [[*py, s("09_mechanism_and_network"), "--data", data, "--inputs", str(inp), "--out", r("mst_mechanism"), "--jobs", str(jobs)]],
        ),
        (
            "network_extensions",
            "detectability, directed and partial-correlation MSTs, lead-lag, quarter end, DSRO, second layer",
            [
                [
                    *py,
                    s("10_detectability_and_layers"),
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
            [[*py, s("11_communities"), "--data", data, "--results", str(res), "--out", r("communities"), "--jobs", str(jobs)]],
        ),
        (
            "global_correction",
            "which results survive correction across all confirmatory tests",
            [[*py, s("13_multiple_testing"), "--results", str(res), "--out", r("global_correction")]],
        ),
        (
            "figures",
            "README figures from aggregate results",
            [[*py, s("14_figures"), "--results", str(res), "--out", str(figs)]],
        ),
    ]


def extended_stages(data_ext: str, inp: Path, res: Path, jobs: int, events: str | None) -> list[tuple[str, str, list[list[str]]]]:
    """Stages on the workbook extended with the CFTC reports published after it ends (scripts/20_extend_panel.py)."""
    py = [sys.executable]
    s = lambda name: str(HERE / f"{name}.py")  # noqa: E731
    macro = str(inp / "macro_monthly.csv")
    r = lambda d: str(res / d)  # noqa: E731
    out = [
        (
            "replication",
            "do the network results hold in a held-out window",
            [[*py, s("21_replication"), "--data", data_ext, "--inputs", str(inp), "--out", r("replication")]],
        ),
        (
            "labels_needed",
            "how many known bank FCMs make the groups detectable",
            [[*py, s("12_labels_needed"), "--data", data_ext, "--out", r("semisup"), "--jobs", str(jobs)]],
        ),
    ]
    if events:
        out.append(
            (
                "documented_transfers",
                "do documented transfers of customer accounts stay within the bank or non-bank group",
                [[*py, s("22_documented_transfers"), "--data", data_ext, "--macro", macro, "--events", events, "--out", r("transfers")]],
            )
        )
    return out


def appendix_stages(data_ext: str, inp: Path, res: Path, gsib_map: str | None) -> list[tuple[str, str, list[list[str]]]]:
    """Pre-specified follow-up tests reported in the appendix (docs/appendix)."""
    py = [sys.executable]
    s = lambda name: str(HERE / "appendix" / f"{name}.py")  # noqa: E731
    macro = str(inp / "macro_monthly.csv")
    r = lambda d: str(res / d)  # noqa: E731
    out = [
        (
            "slr",
            "the 2020-21 SLR exclusion",
            [
                [
                    *py,
                    s("slr"),
                    "--data",
                    data_ext,
                    "--inputs",
                    str(inp),
                    "--out",
                    r("slr"),
                ]
            ],
        ),
        (
            "migration",
            "where customers of exiting FCMs go",
            [[*py, s("migration"), "--data", data_ext, "--macro", macro, "--out", r("migration")]],
        ),
        (
            "products",
            "product mix",
            [
                [
                    *py,
                    s("products"),
                    "--data",
                    data_ext,
                    "--inputs",
                    str(inp),
                    "--out",
                    r("products"),
                ]
            ],
        ),
        (
            "own_funds",
            "FCMs' own funds in customer accounts",
            [[*py, s("own_funds"), "--data", data_ext, "--macro", macro, "--out", r("own_funds")]],
        ),
        (
            "residual_interest",
            "the 2014 residual interest rule",
            [[*py, s("residual_interest"), "--data", data_ext, "--macro", macro, "--out", r("residual_interest")]],
        ),
        (
            "dealer_capacity",
            "dealer balance-sheet capacity",
            [
                [
                    *py,
                    s("dealer_capacity"),
                    "--data",
                    data_ext,
                    "--macro",
                    macro,
                    "--capacity",
                    str(inp / "dealer_capacity_monthly.csv"),
                    "--out",
                    r("dealer_capacity"),
                ]
            ],
        ),
    ]
    if gsib_map:
        out.insert(
            1,
            (
                "bank_label",
                "G-SIB parents versus other bank FCMs",
                [[*py, s("bank_label"), "--data", data_ext, "--macro", macro, "--gsib-map", gsib_map, "--out", r("bank_label")]],
            ),
        )
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="private FCM workbook")
    ap.add_argument("--inputs", default="inputs")
    ap.add_argument("--results", default="results")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--figures-out", help="where the figures stage writes (default RESULTS/figures; docs/figures for the README)")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--data-ext", help="workbook extended with later CFTC reports (scripts/20_extend_panel.py)")
    ap.add_argument("--events", help="coded list of documented transfers (not distributed)")
    ap.add_argument("--appendix", action="store_true", help="also run the appendix tests (needs --data-ext)")
    ap.add_argument("--gsib-map", help="FCM -> G-SIB parent map for the appendix bank-label test (not distributed)")
    a = ap.parse_args(argv)
    inp, res = Path(a.inputs), Path(a.results)
    plan = stages(a.data or "", inp, res, a.jobs, Path(a.figures_out) if a.figures_out else res / "figures")
    if a.data_ext or a.list:
        plan += extended_stages(a.data_ext or "", inp, res, a.jobs, a.events)
    if a.appendix or a.list:
        if not (a.data_ext or a.list):
            ap.error("--appendix needs --data-ext")
        plan += appendix_stages(a.data_ext or "", inp, res, a.gsib_map)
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

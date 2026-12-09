"""Correction across all confirmatory tests (docs/plans/analysis_plan_global_correction.md).

python scripts/13_multiple_testing.py --results RESULTS_DIR --out RESULTS_DIR/global_correction

Tier 1 (core findings, Holm): every confirmatory test of the plans written before
the channel search. Tier 2 (channel search, Benjamini-Hochberg): every confirmatory
test of the later plans, adjusted twice (circular-shift or permutation p-values and
HAC p-values); a test is robust only if both q-values are below 0.05. No test is
left out, whether it was expected to reject or not.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from scipy import stats

from fcm_network.stats.multitest import benjamini_hochberg, holm


def _up(t):
    return float(1 - stats.norm.cdf(t))


def _lo(t):
    return float(stats.norm.cdf(t))


def _two(t):
    return float(2 * (1 - stats.norm.cdf(abs(t))))


def collect(r: Path):
    j = lambda f: json.loads((r / f).read_text())  # noqa: E731
    st = j("study/study_summary.json")["confirmatory_p"]
    bs = j("bank_clustering/b1_structural_summary.json")
    me = j("volatility_response/mechanism_summary.json")["confirmatory_p"]
    qu = j("flows_capital_timing/quality_summary.json")["confirmatory_p"]
    ev = j("failures_robustness/events_summary_A.json")["A"]
    tier1 = {
        "H1 more than one factor": st["H1_eig2_beyond_one_factor"],
        "B1 bank clustering (structural null)": bs["structural_p"]["calibrated_p_delta040"],
        "H3 share-degree": st["H3_share_degree_vs_kpa_null"],
        "H4 2014 break": st["H4_break_bank_block"],
        "H5 crisis tree length": st["H5_crisis_excess_tree_length_k1"],
        "M1a gap after VIX": me["M1a_gap_sum_positive"],
        "M1b non-bank after VIX": me["M1b_nonbank_sum_negative"],
        "M2a bank x dVIX": me["M2a_bank_dVIX_positive"],
        "M2b bank x dOVX": me["M2b_bank_dOVX_negative"],
        "M3a survives swap control": me["M3a_bank_dVIX_survives_swap"],
        "Q1a bank inflow": qu["Q1a_bank_inflow"],
        "Q1a non-bank outflow": qu["Q1a_nonbank_outflow"],
        "Q1b equivalence": qu["Q1b_equivalence"],
        "Q2a cushion": qu["Q2a_cushion"],
        "Q2b cushion non-bank": qu["Q2b_cushion_nonbank"],
        "Q3b response timing": qu["Q3b_response"],
        "E1 failures non-bank outflow": ev["confirmatory_E1_p"],
    }
    mv = j("margin_valuation/channels_summary.json")
    pf = j("pnl_funding/pnl_funding_summary.json")
    mc = j("margin_concentration/lit_channels_summary.json")
    rc = j("rates_clients/rates_clients_summary.json")
    bu = j("channel_tests/buffers_summary.json")
    ao = j("channel_tests/addons_options_summary.json")
    idl = j("channel_tests/intermediaries_dollar_summary.json")
    nh = j("channel_tests/nonbank_heterogeneity_summary.json")
    cb = j("channel_tests/client_base_summary.json")
    tier2 = [
        ("C1a margin -> gap", mv["confirmatory_p"]["C1a_margin"], _up(mv["C1"]["gap"]["dIM_t_hac"])),
        ("C2a Treasury valuation", mv["confirmatory_p"]["C2a_valuation"], _up(mv["C2"]["gap"]["rT_t_hac"])),
        ("P1 customer P&L (stock return)", pf["confirmatory_p"]["P1"], _two(pf["all_months"]["P1_rE_gap"]["t_hac"])),
        ("F1 funding liquidity", pf["confirmatory_p"]["F1"], _up(pf["all_months"]["F1_dFS_gap"]["t_hac"])),
        ("R1a top-five margin", mc["confirmatory_p"]["R1a"], _up(mc["R1"]["all"]["gap"]["dIM5_t"])),
        ("R3 large-bank deposits", mc["confirmatory_p"]["R3"], _up(mc["R3"]["all"]["gap"]["t_hac"])),
        ("R4 non-bank capacity (perm.)", mc["confirmatory_p"]["R4"], mc["confirmatory_p"]["R4"]),
        ("T1 Treasury volatility", rc["confirmatory_p"]["T1"], _up(rc["all"]["T1"]["t_hac"])),
        ("T2 basis-trade positions", rc["confirmatory_p"]["T2"], _up(rc["all"]["T2"]["t_hac"])),
        ("L1a add-ons at bank FCMs", ao["confirmatory_p"]["L1a"], _up(ao["all"]["xb"]["t_hac"])),
        ("L2 option exposure", ao["confirmatory_p"]["L2"], _two(ao["all"]["L2"]["t_hac"])),
        ("K1 broker-dealer leverage", idl["confirmatory_p"]["K1"], _lo(idl["all"]["K1"]["t_hac"])),
        ("K2 dollar", idl["confirmatory_p"]["K2"], _lo(idl["all"]["K2"]["t_hac"])),
        ("N1 retail (perm.)", nh["confirmatory_p"]["N1"], nh["confirmatory_p"]["N1"]),
        ("N2 size (perm.)", nh["confirmatory_p"]["N2"], nh["confirmatory_p"]["N2"]),
        ("Buffer B1 level", bu["confirmatory_p"]["B1"], bu["confirmatory_p"]["B1"]),
        ("Buffer B2 drawdown", bu["confirmatory_p"]["B2"], _lo(bu["O_plus_S"]["B2"]["all"]["t_hac"])),
        ("D1 bank credit lines", cb["confirmatory_p"]["D1"], _up(cb["all"]["D1_gap"]["t_hac"])),
        ("E1 interest rates", cb["confirmatory_p"]["E1"], _up(cb["all"]["E1"]["sum"] / cb["all"]["E1"]["se_hac"])),
        ("H1 commodity hedgers", cb["confirmatory_p"]["H1"], _up(cb["all"]["H1_g_bank0"]["t_hac"])),
    ]
    # amendment G-1: MST-integration tests (shift / calibrated nulls; same p in both BH runs)
    mm = r / "mst_mechanism" / "mst_mechanism_summary.json"
    if mm.exists():
        ms = json.loads(mm.read_text())
        names = {
            "S1": "S1 residual clustering (full matrix)",
            "S2": "S2 residual clustering (MST)",
            "S3u": "S3u unsupervised MST split",
            "S4": "S4 MST centrality and margin",
        }
        tier2 += [(names[k], p, p) for k, p in ms["confirmatory_p"].items() if ms["valid"][k]]
    # amendment G-2: network extensions
    nx_ = r / "network_extensions" / "network_extensions_summary.json"
    if nx_.exists():
        ns = json.loads(nx_.read_text())
        names = {
            "X2": "X2 spectral two-block detection",
            "X3": "X3 partial-correlation MST",
            "X4": "X4 directed MST: net bank lead",
            "X5a": "X5a top-five banks lead other banks",
            "X5b": "X5b banks lead non-banks",
            "X6": "X6 quarter-end effect",
            "X7": "X7 shared DSRO (clearing proxy)",
            "X8": "X8 foreign-futures layer",
        }
        hac = ns.get("hac_p", {})
        tier2 += [(names[k], p, hac.get(k, p)) for k, p in ns["confirmatory_p"].items() if ns["valid"][k]]
    # amendment G-3: community methods
    cmf = r / "communities" / "communities_summary.json"
    if cmf.exists():
        cs = json.loads(cmf.read_text())
        names = {
            "E1": "E1 bank is the dominant partition",
            "E2a": "E2a pooled layers, unlabelled split",
            "E3": "E3 semi-supervised prediction (AUC)",
            "E4": "E4 structure left after known partitions",
            "E5a": "E5a hierarchical clustering on MST distances",
            "C1": "C1 share vs eigenvector centrality",
            "C2": "C2 spectral centralization",
        }
        tier2 += [(names[k], p, p) for k, p in cs["confirmatory_p"].items() if cs["valid"][k]]
    return tier1, tier2


def correct(tier1: dict, tier2: list) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    t1 = pd.DataFrame({"test": list(tier1), "p": list(tier1.values())})
    t1["holm_tier1"] = holm(t1["p"])
    t2 = pd.DataFrame(tier2, columns=["test", "p_shift", "p_hac"])
    t2["bh_shift"] = benjamini_hochberg(t2["p_shift"])
    t2["bh_hac"] = benjamini_hochberg(t2["p_hac"])
    t2["robust"] = (t2["bh_shift"] < 0.05) & (t2["bh_hac"] < 0.05)
    allp = pd.concat([t1[["test", "p"]], t2[["test", "p_shift"]].rename(columns={"p_shift": "p"})], ignore_index=True)
    allp["holm_all"] = holm(allp["p"])
    allp["bh_all"] = benjamini_hochberg(allp["p"])
    return t1, t2, allp


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t1, t2, allp = correct(*collect(Path(a.results)))
    t1.to_csv(out / "tier1_holm.csv", index=False)
    t2.to_csv(out / "tier2_bh.csv", index=False)
    allp.to_csv(out / "all_tests.csv", index=False)
    return t1, t2, allp


if __name__ == "__main__":
    main()

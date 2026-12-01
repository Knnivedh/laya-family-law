"""Build Graph v4.4 from Graph v4.3 (Fix Lane 2, P1 mechanical fixes, 10x gap hunt).

Reads graph/laya-crpc-bns-section-decision-tree-v4.3.json and writes
graph/laya-crpc-bns-section-decision-tree-v4.4.json. The routing itself
lives in code (src/laya_v7_graph.py::evaluate_stage2_v7 and the v7.2
merge in src/laya_v72_integration.py::evaluate_v72_routes); this file is
the VERSIONED RECORD of the v4.4 change: version bump, a top-level
change note, and a `v44_change` field on each of the six affected
section records documenting the new runtime gate, its reason code,
and the graph-meaning evidence for it.

Rules:
- v4.3.json is NEVER touched (it is the input and stays frozen).
- Counts and identifiers stay at 83 sections / 121 nodes / 157 edges.
  Section labels and authority links are normalised. Display-only
  connections and affected branch conditions reflect the runtime gates.
- Validation before writing: same section/node/edge ids as v4.3,
  unique section ids, every node's section_set subset of sections,
  every edge endpoint exists.

Usage: python3 scripts/build_graph_v44.py [--check-only]
--check-only regenerates in memory and compares bytes with the
on-disk v4.4 file (exit 0 iff identical).
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if not __package__:
    sys.path.insert(0, str(REPO_ROOT))

from src.laya_legal_authority import attach_authorities
from src.laya_v7_rules_registry import RULES_BY_ID, STAGE2_RULES

V43_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.3.json"
V44_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.4.json"

MAINTENANCE_REFERENCE = "maintenance:maintenance-section-set"

REFERENCE_CONDITIONS = {
    ("maintenance:maintenance-root", MAINTENANCE_REFERENCE):
        "Reference catalogue for comparing independently applicable maintenance routes.",
    ("maintenance:bnss-144-leaf", MAINTENANCE_REFERENCE):
        "Reference only. BNSS s.144 can be the only selected provision.",
    ("maintenance:hma-24-leaf", MAINTENANCE_REFERENCE):
        "Reference for other routes. The runtime can retain HMA s.24 alone for an interim-only request.",
    ("maintenance:hma-25-leaf", MAINTENANCE_REFERENCE):
        "Reference for other routes. Retaining HMA s.25 does not also select interim or subsistence support.",
    ("maintenance:pwdva-20-leaf", MAINTENANCE_REFERENCE):
        "Reference for other routes. Assess domestic-violence monetary relief on its own facts.",
    (MAINTENANCE_REFERENCE, "maintenance:bnss-144-leaf"):
        "Reference to BNSS s.144. Evaluate the claimant and support facts before selecting it.",
    (MAINTENANCE_REFERENCE, "procedure:court-selection"):
        "Reference to forum and procedure. Apply the forum for the provisions actually selected.",
}

ROUTING_CONDITIONS = {
    ("maintenance:maintenance-root", "maintenance:interim-vs-permanent"): (
        "The request concerns interim relief in an HMA proceeding or a lump-sum settlement requiring a decree/HMA check.",
        (),
        "maint_subsistence_and_pending_hma",
    ),
    ("maintenance:maintenance-root", "maintenance:bnss-144-leaf"): (
        "Supported subsistence maintenance for the claimant or child can select BNSS s.144 without a pending HMA case.",
        ("subsistence_maintenance_bnss144",),
        "maint_subsistence_and_pending_hma",
    ),
    ("maintenance:maintenance-root", "maintenance:pwdva-20-leaf"): (
        "Monetary relief under PWDVA s.20 requires an eligible woman claimant with an observable domestic-violence or s.12 signal (not suppressed by broad harm denial).",
        ("pwdva_s20_monetary_relief",),
        "maint_pwdva20_monetary",
    ),
    ("maintenance:interim-vs-permanent", "maintenance:hma-24-leaf"): (
        "The HMA proceeding is pending, or it is being filed and interim relief is requested.",
        ("pending_hma_interim",),
        "maint_subsistence_and_pending_hma",
    ),
    ("maintenance:interim-vs-permanent", "maintenance:hma-25-leaf"): (
        "Lump-sum settlement is supported and the decree or related HMA proceeding gate is satisfied.",
        ("decree_or_lump_sum_settlement",),
        "maint_hma25_decree_or_lump_sum",
    ),
    ("maintenance:interim-vs-permanent", "maintenance:bnss-144-leaf"): (
        "Subsistence maintenance routes independently via BNSS s.144 (co-firing alongside HMA s.24 unless interim-only or adult child-only).",
        ("subsistence_maintenance_bnss144",),
        "maint_subsistence_and_pending_hma",
    ),
    ("custody:custody_sub_issue_choice", "custody:custody_section_set"): (
        "A custody request is supported. Check the proceeding and claimant before selecting a provision.",
        (),
        "custody_proceeding_choice",
    ),
    ("custody:custody_section_set", "custody:custody_leaf"): (
        "For custody within a pending or newly filed HMA proceeding, select HMA s.26 when applicable.",
        ("custody_inside_hma_proceeding",),
        "custody_proceeding_choice",
    ),
    ("custody:custody_sub_issue_choice", "stage2:custody-no-proceeding-subset"): (
        "A custody request is supported but an active HMA proceeding is not established. "
        "The base router selects the standalone guardianship/custody route and records its companion principles separately.",
        ("standalone_guardianship_custody", "no_pending_or_being_filed_hma"),
        "custody_proceeding_choice",
    ),
    ("stridhan:civil-vs-criminal", "stridhan:bns-316-leaf"): (
        "BNS s.316 criminal breach of trust requires a female claimant in a domestic relationship with withheld/disposed stridhan and demand_made not denied.",
        ("stridhan_withheld_or_disposed_criminal_trust",),
        "stridhan_bns316_entrustment",
    ),
    ("stage2:demand-gate", "stridhan:bns-316-leaf"): (
        "BNS s.316 proceeds only when demand_made is not denied (supported or unknown); an explicit non-demand gates it out under v4.4.",
        ("stridhan_withheld_or_disposed_criminal_trust",),
        "stridhan_bns316_entrustment",
    ),
    ("residence:residence_section_set", "residence:leaf_PWDVA_17"): (
        "Evaluate PWDVA s.17 shared-household right independently on supported residence_claim or coercive lockout for an eligible woman claimant.",
        ("shared_household_right_pwdva17",),
        "pwdva_17_shared_household",
    ),
    ("residence:leaf_PWDVA_17", "residence:leaf_PWDVA_19"): (
        "Assess PWDVA s.19 residence order independently on a supported residence_claim (not automatic from coercive lockout alone).",
        ("residence_order_pwdva19",),
        "pwdva_19_residence_order",
    ),
    ("residence:protection_vs_residence", "residence:leaf_PWDVA_18"): (
        "A grounded protection request can satisfy the protection signal. The router still checks qualifying harm "
        "or risk, domestic relationship, claimant eligibility and explicit denial.",
        ("protection_order_independent_pwdva18",),
        "pwdva_18_protection_order",
    ),
    ("residence:leaf_PWDVA_18", "residence:leaf_PWDVA_19"): (
        "Assess a residence order on independently supported residence facts and the residence-order request.",
        ("residence_order_pwdva19",),
        "pwdva_19_residence_order",
    ),
    ("matrimonial:v72-sma-hma-choice", "stage2:sma-28-leaf"): (
        "Check the Special Marriage Act mutual-consent prerequisites. Record a conditional route when required facts are missing.",
        ("mutual_consent_conditions_proved", "mutual_consent_conditions_unproved", "s29_one_year_bar_leave_unknown"),
        "v72_sma28_mutual_consent",
    ),
}


def align_visual_routes(graph: dict) -> None:
    """Distinguish references from case decisions without moving graph endpoints."""
    nodes = {node["node_id"]: node for node in graph["nodes"]}
    by_endpoints = {}
    for edge in graph["edges"]:
        by_endpoints.setdefault((edge["from"], edge["to"]), []).append(edge)
    for endpoints, condition in REFERENCE_CONDITIONS.items():
        edge, = by_endpoints[endpoints]
        edge.update(kind="reference", condition=condition)
    for endpoints, (condition, reasons, rule_id) in ROUTING_CONDITIONS.items():
        edge, = by_endpoints[endpoints]
        edge["condition"] = condition
        edge["rule_id"] = rule_id
        if reasons:
            edge["reason_codes"] = list(reasons)
    for edge in by_endpoints.get(("residence:leaf_PWDVA_20", "residence:residence_done"), []):
        if "cited as a set" in edge.get("condition", ""):
            edge["condition"] = (
                "PWDVA ss.17, 18, 19, and 20 are assessed independently on each triggered claim and eligibility check."
            )
            edge["rule_id"] = "maint_pwdva20_monetary"

    root = nodes["maintenance:maintenance-root"]
    root["question"] = "Which maintenance route fits the request and supported facts?"
    comparisons = {
        "full maintenance picture (all routes together)":
            "compare other maintenance routes (reference only)",
        "immediate maintenance now, no HMA case filed":
            "subsistence maintenance without a pending HMA case",
        "permanent alimony at/after an HMA decree":
            "lump-sum settlement subject to the decree/HMA gate",
    }
    root["options"] = [comparisons.get(item, item) for item in root["options"]]
    root["next"] = {comparisons.get(item, item): target for item, target in root["next"].items()}
    root["section_selection"] = "case_specific"

    stage = nodes["maintenance:interim-vs-permanent"]
    stage["question"] = "Is interim relief requested in an HMA proceeding, or is a lump-sum settlement supported?"
    settlement_option = stage["options"][1]
    stage["options"][1] = "Lump-sum settlement and decree/HMA proceeding evidence"
    stage["next"][stage["options"][1]] = stage["next"].pop(settlement_option)
    stage["section_selection"] = "case_specific"

    comparison = nodes[MAINTENANCE_REFERENCE]
    reference = "Review the BNSS s.144 eligibility route"
    comparison.update(
        question="Compare maintenance routes and their separate gates.",
        options=[reference],
        next={reference: "bnss-144-leaf"},
        section_selection="reference_only",
        section_set_note="This list is a reference catalogue. The runtime selects each provision "
                         "using its own case facts and may return a single provision.",
    )
    for leaf in ("bnss-144-leaf", "hma-24-leaf", "hma-25-leaf", "pwdva-20-leaf"):
        reference = "Compare related maintenance routes (reference only)"
        nodes[f"maintenance:{leaf}"].update(
            options=[reference], next={reference: "maintenance-section-set"},
        )
    nodes["maintenance:hma-25-leaf"]["question"] = (
        "HMA s.25 permanent relief. The v4.4 runtime checks lump-sum settlement and the decree/HMA proceeding gate."
    )

    custody = nodes["custody:custody_section_set"]
    custody["question"] = (
        "Check the custody context. Consider HMA s.26 within an active HMA proceeding and the standalone "
        "guardianship/custody route otherwise. Record applicable guardian and welfare principles separately."
    )
    custody["options"][0] = "A: Confirm the custody route supported by the facts"
    custody["section_selection"] = "case_specific"
    nodes["custody:custody_sub_issue_choice"]["section_selection"] = "case_specific"
    nodes["custody:custody_leaf"].update(
        question="Return the supported custody provision and explain the applicable guardian and welfare principles.",
        options=["A: Deliver the supported custody outcome"],
        section_selection="case_specific",
    )
    nodes["stage2:custody-no-proceeding-subset"].update(
        question="Consider the standalone guardianship/custody route. HMA s.26 needs an active HMA proceeding. "
                 "Guardian and welfare principles depend on the claimant and applicable facts.",
        section_selection="case_specific",
    )

V44_GATES = {
    "bns-316": {
        "gate": "v4.4: bns-316 is suppressed when `demand_made` is "
                "DENIED (the claimant has never asked for the stridhan "
                "back): no demand, no criminal-breach-of-trust route. "
                "The gate is on denied only, NOT on positive-only — 65 "
                "records expecting bns-316 have `demand_made` absent, "
                "and all 329 expecting records currently get bns-316, "
                "so a positive-only gate would break 65. Otherwise the "
                "disposition is inapplicable with reason "
                "v44_bns316_no_demand_made.",
        "evidence": "Lane C cluster C5 (10x gap hunt, PG-2 residual "
                    "audit): perfect separation verified — all 70 adds "
                    "have `demand_made` negative and expect []; all 329 "
                    "records expecting bns-316 have it positive (264) "
                    "or absent (65); zero cost. This record's own "
                    "meaning requires the stridhan to have been "
                    "demanded and refused / disposed of.",
        "reason_code": "v44_bns316_no_demand_made",
    },
    "hma-25": {
        "gate": "v4.4: hma-25 is kept only when `lump_sum_settlement` "
                "is supported. A decree alone (or a lump sum without a "
                "decree / HMA proceeding, which stays conditional) no "
                "longer routes to hma-25: post-decree ongoing "
                "maintenance without a lump-sum ask routes via "
                "bnss-144 instead. Otherwise the disposition is "
                "inapplicable with reason "
                "v44_hma25_no_lump_sum_settlement.",
        "evidence": "Lane C cluster C6 (10x gap hunt): perfect "
                    "separation verified — all 80 records expecting "
                    "hma-25 carry (decree, lump_sum_settlement, "
                    "money_fact); all 25 adds carry (decree, "
                    "money_fact) without `lump_sum_settlement`. "
                    "20 of the 25 are sole-cause (they already get "
                    "bnss-144 correctly); the other 5 also carry a "
                    "bnss-144 add (cluster C3e) and are NOT recovered "
                    "by this fix alone.",
        "reason_code": "v44_hma25_no_lump_sum_settlement",
    },
    "pwdva-23": {
        "gate": "v4.4: the pwdva-23 emission is SUPPRESSED entirely "
                "(it is never added to kept sections). The v7.2 "
                "predicate (src/laya_v72_children.py::"
                "pwdva_section_23) is preserved unchanged for future "
                "re-gating — if a future `interim_order_asked` key is "
                "defined, re-gate on it instead of deleting the rule. "
                "Suppression point is the v7.2 merge in "
                "src/laya_v72_integration.py::evaluate_v72_routes, "
                "recorded as gated_out with reason "
                "v44_pwdva23_suppressed_no_corpus_expectation.",
        "evidence": "Lane C cluster C7 (10x gap hunt): pwdva-23 "
                    "appears in NO expected set anywhere in the "
                    "post-F4 corpus (0 records expect it), yet the "
                    "graph emits it 20x (all inside cluster C3c, "
                    "pending-HMA relief). Sole-cause 0 — this "
                    "suppression recovers 0 records on its own.",
        "reason_code": "v44_pwdva23_suppressed_no_corpus_expectation",
    },
    "hma-10": {
        "gate": "v4.4: hma-10 is routed when `judicial_separation_only` "
                "is supported and `divorce_asked` is DENIED, in the "
                "stage-1 matrimonial-choice branch "
                "(src/laya_v7_graph.py §2). The route fires only when "
                "the Lane 01 judicial-separation disposition did NOT "
                "already run (no `judicial_separation` issue, no "
                "`judicial_separation_requested`, no "
                "`judicial_separation_act` in hma/sma) — the Lane 01 "
                "Act-confirmation gate keeps owning every case where "
                "it is in play. Governing Act sma routes to sma-23 "
                "instead (see that record).",
        "evidence": "Lane C cluster D2 (10x gap hunt): all 85 records "
                    "expect [hma-10] alone, got []; all 85 carry "
                    "`judicial_separation_only` supported (85/85) + "
                    "`divorce_asked` denied (85/85), and the signal is "
                    "in the 28-key vocab. This record's own meaning "
                    "text exists but the runtime never emitted it.",
        "reason_code": "v44_judicial_separation_only_no_divorce_asked",
    },
    "sma-23": {
        "gate": "v4.4: sma-23 is the SMA side of the hma-10 route "
                "(see that record): when `judicial_separation_only` "
                "is supported, `divorce_asked` is DENIED, and the "
                "governing Act is sma (`judicial_separation_act` == "
                "'sma'), the matrimonial-choice branch routes to "
                "sma-23 instead of hma-10. Same Lane 01 non-run "
                "condition applies.",
        "evidence": "Lane C cluster D2 (10x gap hunt): the HMA side "
                    "covers all 85 corpus records (all expect "
                    "[hma-10]); the SMA side has no corpus record "
                    "behind it and is the symmetric route the graph's "
                    "own hma-10 exclusions already name.",
        "reason_code": "v44_judicial_separation_only_no_divorce_asked",
    },
    "bnss-144": {
        "gate": "v4.4: the adult-child bar in the maintenance slice "
                "fires ONLY when `minor_child` is affirmatively "
                "DENIED (a verified adult child). A merely unknown "
                "`minor_child` no longer blocks bnss-144: with "
                "`child_maintenance_only` + `money_fact` supported, "
                "the maintenance is for the child, and the route is "
                "bnss-144. Otherwise the disposition is inapplicable "
                "with reason `adult_able_child_ineligible` (unchanged "
                "reason code).",
        "evidence": "Lane C cluster D5 (10x gap hunt): all 67 records "
                    "expect [bnss-144] alone, got []; all 67 carry "
                    "`money_fact` + `child_maintenance_only` "
                    "supported with `custody_claim` denied, and "
                    "`minor_child` merely unknown (absent). The bar "
                    "treated unknown as adult. Blast-radius check: "
                    "all 107 post-F4 records with "
                    "(`child_maintenance_only`, `money_fact`) "
                    "supported expect bnss-144; 0 records with that "
                    "pattern expect anything without it.",
        "reason_code": "adult_able_child_ineligible",
    },
}


def build() -> dict:
    v43 = json.loads(V43_PATH.read_text(encoding="utf-8"))
    g = copy.deepcopy(v43)
    errors: list[str] = []

    sec_ids = {s["id"] for s in g["sections"]}
    if len(sec_ids) != len(g["sections"]):
        errors.append("duplicate section ids")
    node_ids = {n["node_id"] for n in g["nodes"]}
    if len(node_ids) != len(g["nodes"]):
        errors.append("duplicate node ids")
    for n in g["nodes"]:
        for s in {*n.get("section_set", []), *n.get("section_ids", [])}:
            if s not in sec_ids:
                errors.append(f"node {n['node_id']} references unknown section {s}")
    for e in g["edges"]:
        if e["from"] not in node_ids or e["to"] not in node_ids:
            errors.append(f"edge {e} has unknown endpoint")

    for sec_id, change in V44_GATES.items():
        rec = next((s for s in g["sections"] if s["id"] == sec_id), None)
        if rec is None:
            errors.append(f"section record missing: {sec_id}")
            continue
        rec["v44_change"] = change

    if errors:
        print("GRAPH v4.4 BUILD FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        raise SystemExit(1)

    align_visual_routes(g)
    for edge in g["edges"]:
        if "rule_id" not in edge:
            continue
        rule = RULES_BY_ID.get(edge["rule_id"])
        if rule is None or not set(edge.get("reason_codes", ())).issubset(rule.reason_codes):
            raise ValueError(f"Invalid rule binding on {edge['from']} -> {edge['to']}: {edge['rule_id']}")
    g["version"] = "v4.4"
    g["date"] = "2026-11-30"
    g["derived_from"] = "v4.3 (graph/laya-crpc-bns-section-decision-tree-v4.3.json)"
    g["graph_v44_note"] = (
        "Graph v4.4 (Fix Lane 2, P1 mechanical fixes, 10x gap hunt, "
        "2026-11-30): v4.3 plus five sole-cause-verified runtime fixes "
        "in src/laya_v7_graph.py / src/laya_v72_integration.py, each "
        "backed by its section's own meaning text (see the v44_change "
        "field on bns-316, hma-25, pwdva-23, hma-10, sma-23, bnss-144): "
        "C5 bns-316 suppressed when demand_made is denied (70 adds, "
        "do NOT gate on positive-only — 65 expecting records have it "
        "absent); C6 hma-25 gated on lump_sum_settlement (20 "
        "sole-cause; the other 5 C6 records also carry a bnss-144 add "
        "and are not recovered by this fix alone); C7 pwdva-23 "
        "emission suppressed (0 records expect it anywhere; "
        "sole-cause 0); D2 judicial_separation_only + divorce_asked "
        "denied routes to hma-10 (HMA) / sma-23 (SMA) in the "
        "matrimonial-choice branch (85 records); D5 "
        "child_maintenance_only added to the bnss-144 maintenance "
        "trigger via the adult-child bar now firing only on an "
        "affirmatively denied minor_child (67 records). Fold-in: the "
        "parent-Act emission births-deaths-act-1969 (x15 adds) is NOT "
        "suppressed yet — filed as known over-emission until the D12 "
        "keys exist (G10); see docs/hardcore/gap-hunt-10x/fix-p1.md. "
        "Route IDs and graph topology stay at 83 sections, 121 nodes, and "
        "157 edges. Statutory labels and authority references come from "
        "the attached source catalog. Maintenance reference links do not "
        "select additional provisions. Custody and protection labels "
        "describe the corresponding case-specific routing gates."
    )
    g["graph_v44_changes"] = [
        "bns-316: suppressed when demand_made denied (C5, 70)",
        "hma-25: gated on lump_sum_settlement (C6, 20 sole-cause)",
        "pwdva-23: emission suppressed, 0 expected anywhere (C7, sole-cause 0)",
        "hma-10 / sma-23: judicial_separation_only + divorce_asked denied route (D2, 85)",
        "bnss-144: adult-child bar only on minor_child denied (D5, 67)",
        "births-deaths-act-1969: NOT suppressed — known over-emission (x15), filed until D12 keys exist",
        "visual routing: maintenance reference edges, case-specific custody, and explicit protection intent",
    ]
    g["stage2_rule_registry"] = [rule.to_dict() for rule in STAGE2_RULES]
    g["counts"] = {
        "sections": len(g["sections"]),
        "nodes": len(g["nodes"]),
        "edges": len(g["edges"]),
    }
    assert (g["counts"]["sections"], g["counts"]["nodes"],
            g["counts"]["edges"]) == (83, 121, 157), g["counts"]
    assert g["counts"] == v43.get("counts"), "counts changed vs v4.3"
    attach_authorities(g)
    return g


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()
    g = build()
    text = json.dumps(g, indent=2, ensure_ascii=False) + "\n"
    if args.check_only:
        if not V44_PATH.exists():
            print("v4.4 file does not exist yet", file=sys.stderr)
            return 1
        if V44_PATH.read_bytes() != text.encode("utf-8"):
            print("v4.4 builder does NOT reproduce the on-disk JSON byte-for-byte",
                  file=sys.stderr)
            return 1
        print("v4.4 builder reproduces the on-disk JSON byte-for-byte")
        return 0
    # write_bytes, not write_text: text mode would translate LF -> CRLF on
    # Windows and change the file's SHA-256 across platforms.
    V44_PATH.write_bytes(text.encode("utf-8"))
    print(f"wrote {V44_PATH} (83 sections / 121 nodes / 157 edges, "
          f"version v4.4)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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
- No section / node / edge is added, removed, or reworded: counts stay
  83 / 121 / 157 and every id, edge endpoint, and meaning/conditions
  field is byte-identical to v4.3 except the six added `v44_change`
  fields and the top-level version/note fields. (The v4.3 `v43_change`
  fields are carried over untouched.)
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
V43_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.3.json"
V44_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.4.json"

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
    for n in g["nodes"]:
        for s in n.get("section_set", []):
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
        "No section/node/edge added, removed, or reworded: counts stay "
        "83 / 121 / 157."
    )
    g["graph_v44_changes"] = [
        "bns-316: suppressed when demand_made denied (C5, 70)",
        "hma-25: gated on lump_sum_settlement (C6, 20 sole-cause)",
        "pwdva-23: emission suppressed, 0 expected anywhere (C7, sole-cause 0)",
        "hma-10 / sma-23: judicial_separation_only + divorce_asked denied route (D2, 85)",
        "bnss-144: adult-child bar only on minor_child denied (D5, 67)",
        "births-deaths-act-1969: NOT suppressed — known over-emission (x15), filed until D12 keys exist",
    ]
    g["counts"] = {
        "sections": len(g["sections"]),
        "nodes": len(g["nodes"]),
        "edges": len(g["edges"]),
    }
    assert (g["counts"]["sections"], g["counts"]["nodes"],
            g["counts"]["edges"]) == (83, 121, 157), g["counts"]
    assert g["counts"] == v43.get("counts"), "counts changed vs v4.3"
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
        if V44_PATH.read_text(encoding="utf-8") != text:
            print("v4.4 builder does NOT reproduce the on-disk JSON",
                  file=sys.stderr)
            return 1
        print("v4.4 builder reproduces the on-disk JSON byte-for-byte")
        return 0
    V44_PATH.write_text(text, encoding="utf-8")
    print(f"wrote {V44_PATH} (83 sections / 121 nodes / 157 edges, "
          f"version v4.4)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Build Graph v4.3 from Graph v4.2 (Lane F4, PG-2 mechanical fixes).

Reads graph/laya-crpc-bns-section-decision-tree-v4.2.json and writes
graph/laya-crpc-bns-section-decision-tree-v4.3.json. The routing itself
lives in code (src/laya_v7_graph.py::evaluate_stage2_v7); this file is
the VERSIONED RECORD of the v4.3 change: version bump, a top-level
change note, and a `v43_change` field on each of the three gated
section records documenting the new runtime gate, its reason code,
and the graph-meaning evidence for it.

Rules:
- v4.2.json is NEVER touched (it is the input and stays frozen).
- No section / node / edge is added, removed, or reworded: counts stay
  83 / 121 / 157 and every id, edge endpoint, and meaning/conditions
  field is byte-identical to v4.2 except the three added `v43_change`
  fields and the top-level version/note fields. (The hma-27 meaning
  is already joint-only in v4.2, so the D1-2 correction needs no JSON
  change; it is applied to the keyword/F5 meanings — see
  docs/hardcore/pg2-v43-change-log.md §5.)
- Validation before writing: same section/node/edge ids as v4.2,
  unique section ids, every node's section_set subset of sections,
  every edge endpoint exists.

Usage: python3 scripts/build_graph_v43.py [--check-only]
--check-only regenerates in memory and compares bytes with the
on-disk v4.3 file (exit 0 iff identical).
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
V42_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.2.json"
V43_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.3.json"

V43_GATES = {
    "pwdva-20": {
        "gate": "v4.3: pwdva-20 is kept only when a domestic-violence / "
                "s.12-application signal is present in the Stage 2 facts: "
                "violence, dv_injury_comp_asked, "
                "coercive_eviction_or_lockout, child_safety_risk, "
                "urgent_safety_risk, a requested violence / dv_compensation "
                "issue, or pwdva_monetary_basis_blocked explicitly DENIED "
                "(the strict evidence path's harm finding, which covers "
                "economic control — taking wages / blocking bank access — "
                "a form of domestic violence under PWDVA s.3 with no "
                "dedicated fact key). Otherwise the disposition is "
                "inapplicable with reason "
                "pwdva_s20_gated_no_dv_or_s12_signal.",
        "evidence": "This record's own meaning: applies 'where the "
                    "aggrieved person ... has incurred expenses or suffered "
                    "losses as a result of domestic violence', on an "
                    "application under s.12. The v4.2 runtime added it on "
                    "money_fact alone (reason pwdva_s20_monetary_relief) "
                    "with no DV signal in the gate (oracle M1/M2/M3).",
        "reason_code": "pwdva_s20_gated_no_dv_or_s12_signal",
    },
    "pwdva-18": {
        "gate": "v4.3: pwdva-18 is kept only when a protection-seeking "
                "signal is present in the Stage 2 facts: "
                "coercive_eviction_or_lockout, "
                "stay_in_house_under_eviction_pressure, "
                "dv_injury_comp_asked, residence_claim, or "
                "urgent_safety_risk (imminent danger). Stated violence "
                "alone does not fire it. Otherwise the disposition is "
                "inapplicable with reason "
                "pwdva_18_gated_no_protection_ask.",
        "evidence": "This record's own meaning: requires an application "
                    "under s.12 before the Magistrate AND prima facie "
                    "satisfaction that domestic violence has taken place "
                    "or is likely. The v4.2 runtime fired it on stated "
                    "violence alone (reason "
                    "protection_order_independent_pwdva18) (oracle M5). "
                    "No dedicated protection_asked / s.12-application fact "
                    "key exists in the 28-key vocab, so the gate uses the "
                    "observable protection-seeking signals; threat-only "
                    "cases without any of them remain a known gap.",
        "reason_code": "pwdva_18_gated_no_protection_ask",
    },
    "hmga-1956-s6": {
        "gate": "v4.3: the hmga-1956-s6 custody companion is added only "
                "when the claimant is NOT a third-party claimant: it is "
                "suppressed when claimant_role == 'other' (grandmother / "
                "uncle / aunt), with reason "
                "v43_third_party_claimant_no_natural_guardian. "
                "welfare-principle is unaffected and is still added for "
                "every custody case. The v4.2 v3_bundled companion added "
                "it for any Hindu minor custody with no claimant-role "
                "distinction (oracle M4/M8). Flipping the harness default "
                "to statutory_primary was measured and rejected (10/19, "
                "worse; drops welfare-principle from kept_ids and breaks "
                "F2-E1 — oracle_table.md §4).",
        "evidence": "This record's own meaning: the natural guardian "
                    "(father, then mother; mother for a child below five). "
                    "A grandmother/uncle claimant is not a natural guardian "
                    "under s.6, and the oracle children are 7 and 6, not "
                    "under five.",
        "reason_code": "v43_third_party_claimant_no_natural_guardian",
    },
}


def build() -> dict:
    v42 = json.loads(V42_PATH.read_text(encoding="utf-8"))
    g = copy.deepcopy(v42)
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

    for sec_id, change in V43_GATES.items():
        rec = next((s for s in g["sections"] if s["id"] == sec_id), None)
        if rec is None:
            errors.append(f"section record missing: {sec_id}")
            continue
        rec["v43_change"] = change

    if errors:
        print("GRAPH v4.3 BUILD FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        raise SystemExit(1)

    g["version"] = "v4.3"
    g["date"] = "2026-11-29"
    g["derived_from"] = "v4.2 (graph/laya-crpc-bns-section-decision-tree-v4.2.json)"
    g["graph_v43_note"] = (
        "Graph v4.3 (Lane F4, PG-2 mechanical fixes, 2026-11-29): v4.2 "
        "plus three runtime gates in src/laya_v7_graph.py, each backed by "
        "the gated section's own meaning text (see the v43_change field on "
        "pwdva-20, pwdva-18, hmga-1956-s6): pwdva-20 gated on a "
        "domestic-violence / s.12-application signal (oracle M1/M2/M3); "
        "pwdva-18 gated on a protection-seeking signal (oracle M5); "
        "hmga-1956-s6 companion suppressed for third-party claimants "
        "(claimant_role other; oracle M4/M8). No section/node/edge added, "
        "removed, or reworded: counts stay 83 / 121 / 157. The hma-27 "
        "meaning is already joint-only in v4.2, so the D1-2 correction "
        "needed no JSON change here; it is applied to the keyword/F5 "
        "meanings (docs/hardcore/pg2-v43-change-log.md §5). M7 relabel "
        "(pwdva-19 for mother-in-law lockout) is a label change, not a "
        "graph change (docs/hardcore/pg2-m7-relabel.md)."
    )
    g["graph_v43_changes"] = [
        "pwdva-20: DV/s.12 signal gate (M1/M2/M3)",
        "pwdva-18: protection-seeking signal gate (M5)",
        "hmga-1956-s6: third-party claimant suppression (M4/M8)",
        "hma-27: no JSON change (meaning already joint-only); D1-2 text "
        "correction applied to keyword/F5 meanings only",
    ]
    g["counts"] = {
        "sections": len(g["sections"]),
        "nodes": len(g["nodes"]),
        "edges": len(g["edges"]),
    }
    assert (g["counts"]["sections"], g["counts"]["nodes"],
            g["counts"]["edges"]) == (83, 121, 157), g["counts"]
    assert g["counts"] == v42.get("counts"), "counts changed vs v4.2"
    return g


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()
    g = build()
    text = json.dumps(g, indent=2, ensure_ascii=False) + "\n"
    if args.check_only:
        if not V43_PATH.exists():
            print("v4.3 file does not exist yet", file=sys.stderr)
            return 1
        if V43_PATH.read_bytes() != text.encode("utf-8"):
            print("v4.3 builder does NOT reproduce the on-disk JSON byte-for-byte",
                  file=sys.stderr)
            return 1
        print("v4.3 builder reproduces the on-disk JSON byte-for-byte")
        return 0
    # write_bytes, not write_text: text mode would translate LF -> CRLF on
    # Windows and change the file's SHA-256 across platforms.
    V43_PATH.write_bytes(text.encode("utf-8"))
    print(f"wrote {V43_PATH} (83 sections / 121 nodes / 157 edges, "
          f"version v4.3)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

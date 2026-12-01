"""Build Graph v4.2 from Graph v4.1 + the merged v7.2 route registry.

Reads graph/laya-crpc-bns-section-decision-tree-v4.1.json and
docs/v72_route_registry.json, appends one section record + one leaf
node per registry entry with graph_record == true, adds six new
choice nodes that attach the new leaves to the existing tree, and
writes graph/laya-crpc-bns-section-decision-tree-v4.2.json.

Attachment (single-parented, reachable from root:issue-classification):
- root += "matrimonial" option -> matrimonial:v72-matrimonial-choice
    -> matrimonial:judicial-separation-choice (hma-10, sma-23)
    -> matrimonial:v72-sma-hma-choice (11 Lane 04 leaves)
- root += "regime-gaps" option -> gaps:v72-regime-gaps-choice (14 Lane 06)
- residence:residence_sub_issue -> safety:v72-pwdva-procedure-choice
    (pwdva-12, pwdva-26, pwdva-27)
- maintenance:post-order-enforcement -> bnss-147 leaf
- custody:custody_sub_issue_choice -> children:v72-children-choice
    (16 Lane 05 leaves)

Rules:
- v4.json and v4.1.json are NEVER touched (v4.1 is the input).
- hma-13a has no record/leaf (deferred: no prose template — Lane 01).
- Forum/gate/gap-handoff registry entries get no record/leaf.
- Every new record is verification_status unreviewed (from the
  registry's review_status) and lane v72-lane-0N.
- Validation before writing: unique section ids, every node's
  section_set ⊆ sections, every edge endpoint exists, every NEW node
  reachable from the root. Counts are recomputed, not assumed.

Usage: python3 scripts/build_graph_v42.py [--check-only]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
V41_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.1.json"
REGISTRY_PATH = REPO_ROOT / "docs" / "v72_route_registry.json"
V42_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.2.json"

ACT_NAMES = {
    "hma": "Hindu Marriage Act, 1955",
    "sma": "Special Marriage Act, 1954",
    "pwdva": "Protection of Women from Domestic Violence Act, 2005",
    "bnss": "Bharatiya Nagarik Suraksha Sanhita, 2023",
    "bns": "Bharatiya Nyaya Sanhita, 2023",
    "gwa": "Guardians and Wards Act, 1890",
    "hmga": "Hindu Minority and Guardianship Act, 1956",
    "hama": "Hindu Adoptions and Maintenance Act, 1956",
    "mwpsc": "Maintenance and Welfare of Parents and Senior Citizens Act, 2007",
    "dmma": "Dissolution of Muslim Marriages Act, 1939",
    "mwprda": "Muslim Women (Protection of Rights on Divorce) Act, 1986",
    "mwpma": "Muslim Women (Protection of Rights on Marriage) Act, 2019",
    "divorce-act": "Indian Divorce Act, 1869",
    "pmda": "Parsi Marriage and Divorce Act, 1936",
    "fma": "Foreign Marriage Act, 1969",
    "jj": "Juvenile Justice (Care and Protection of Children) Act, 2015",
    "pcma": "Prohibition of Child Marriage Act, 2006",
    "rbd": "Registration of Births and Deaths Act, 1969",
    "fca": "Family Courts Act, 1984",
}


def act_for(section_id: str) -> str:
    prefix = section_id.split("-")[0]
    if section_id.startswith("divorce-act"):
        return ACT_NAMES["divorce-act"]
    if section_id.startswith("jj-"):
        return ACT_NAMES["jj"]
    return ACT_NAMES.get(prefix, "Indian family law (see provision)")


def section_number(provision: str) -> str:
    m = re.search(r"[Ss]\.?\s*([\dA-Za-z]+(?:\s*\([^)]*\))?)", provision)
    return m.group(0) if m else provision


def sid_of(entry: dict) -> str:
    """Section id of a registry entry (Lane 06 uses route_id)."""
    return str(entry.get("section_id") or entry.get("route_id") or "")


def build_section_record(entry: dict) -> dict:
    sid = sid_of(entry)
    provision = entry["provision"]
    forum = str(entry["forum_rule"]).split(";")[0].split("(")[0].strip()
    return {
        "act": act_for(sid),
        "court": forum,
        "escalate_rule": {
            "do_not_demand": [],
            "escalate_to": "human lawyer / LLM review",
            "missing_facts_to_ask": list(entry["factual_prerequisites"]),
            "note": "v7.2 route; unreviewed — human legal review required before release.",
            "when": "Low confidence on any prerequisite, or any missing fact material to the route.",
        },
        "exclusions": list(entry["exclusions"]),
        "id": sid,
        "keywords": [sid, provision],
        "laya_question": {
            "type": "choice",
            "question": provision,
        },
        "old_equivalent": "",
        "precedent": "",
        "prerequisites": list(entry["factual_prerequisites"]),
        "related_sections": [],
        "relief": provision,
        "section": section_number(provision),
        "title": provision,
        "triggers": [provision],
        "when_used": f"{provision} — {entry['review_status']}",
        "lane": entry["lane"],
        "verification_status": entry["review_status"],
        "merged_from": "docs/v72_route_registry.json",
        "lanes": [entry["lane"]],
        "effective_period": entry["effective_period"],
        "jurisdiction": entry["jurisdiction"],
        "official_source": entry["official_source"],
    }


def leaf_node(section_id: str, question: str) -> dict:
    return {
        "node_id": f"stage2:{section_id}-leaf",
        "lane": "stage2",
        "type": "section_set",
        "section_set": [section_id],
        "question": question,
        "options": [],
    }


def choice_node(node_id: str, lane: str, question: str, options: list[dict]) -> dict:
    return {
        "node_id": node_id,
        "lane": lane,
        "type": "choice",
        "question": question,
        "options": options,
    }


def option(value: str, nxt: str, sections: list[str]) -> dict:
    return {"value": value, "next": nxt, "section_set": list(sections)}


def edge(frm: str, to: str, lane: str, condition: str) -> dict:
    return {"condition": condition, "from": frm, "to": to, "lane": lane}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()

    v41 = json.loads(V41_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    new_entries = [
        e for e in registry["routes"] if e.get("graph_record") is True
    ]
    new_ids = [sid_of(e) for e in new_entries]
    assert len(new_ids) == len(set(new_ids)), "duplicate new section ids"

    existing_ids = {s["id"] for s in v41["sections"]}
    assert not (set(new_ids) & existing_ids), "new id already in v4.1"

    g = json.loads(json.dumps(v41))  # deep copy
    for entry in new_entries:
        g["sections"].append(build_section_record(entry))
        g["nodes"].append(
            leaf_node(sid_of(entry), entry["provision"])
        )

    by_lane: dict[str, list[str]] = {}
    for entry in new_entries:
        by_lane.setdefault(entry["lane"], []).append(sid_of(entry))

    # Lane 01's matrimonial leaves are exactly hma-10 + sma-23.
    matrimonial_ids = ["hma-10", "sma-23"]
    sma_hma_ids = [
        s for s in by_lane.get("lane-04", []) if s not in ("sma-23",)
    ]
    safety_ids = ["pwdva-12", "pwdva-26", "pwdva-27"]
    children_ids = by_lane.get("lane-05", [])
    gaps_ids = by_lane.get("lane-06", [])
    assert set(safety_ids) <= set(new_ids), "safety ids missing"
    assert "bnss-147" in new_ids, "bnss-147 missing"
    assert set(children_ids) == set(by_lane.get("lane-05", []))

    # New choice nodes.
    g["nodes"].append(choice_node(
        "matrimonial:v72-matrimonial-choice", "v72-lane-01",
        "Which matrimonial relief is sought under HMA or SMA?",
        [
            option("judicial-separation", "matrimonial:judicial-separation-choice", matrimonial_ids),
            option("sma-hma-relief", "matrimonial:v72-sma-hma-choice", sma_hma_ids),
        ],
    ))
    g["nodes"].append(choice_node(
        "matrimonial:judicial-separation-choice", "v72-lane-01",
        "Judicial separation under HMA s.10 or SMA s.23 (governing Act confirmed)?",
        [
            option("hma-10", "stage2:hma-10-leaf", ["hma-10"]),
            option("sma-23", "stage2:sma-23-leaf", ["sma-23"]),
        ],
    ))
    g["nodes"].append(choice_node(
        "matrimonial:v72-sma-hma-choice", "v72-lane-04",
        "SMA / HMA nullity and divorce relief (verified route)?",
        [option(s, f"stage2:{s}-leaf", [s]) for s in sma_hma_ids],
    ))
    g["nodes"].append(choice_node(
        "safety:v72-pwdva-procedure-choice", "v72-lane-02",
        "PWDVA procedure route: s.12 application, s.26 relief in other proceedings, or s.27 jurisdiction?",
        [option(s, f"stage2:{s}-leaf", [s]) for s in safety_ids],
    ))
    g["nodes"].append(choice_node(
        "children:v72-children-choice", "v72-lane-05",
        "Children and financial support: guardianship, HMGA, PWDVA custody/support, HAMA maintenance, or senior-citizen maintenance?",
        [option(s, f"stage2:{s}-leaf", [s]) for s in children_ids],
    ))
    g["nodes"].append(choice_node(
        "gaps:v72-regime-gaps-choice", "v72-lane-06",
        "Marriage-regime gap route (Muslim / Divorce Act / Parsi / Foreign Marriage), adoption, succession, child marriage, or birth registration?",
        [option(s, f"stage2:{s}-leaf", [s]) for s in gaps_ids],
    ))

    # Root options for the two new top-level branches.
    root = next(
        n for n in g["nodes"] if n["node_id"] == "root:issue-classification"
    )
    root["options"].append(option(
        "matrimonial", "matrimonial:v72-matrimonial-choice",
        matrimonial_ids + sma_hma_ids,
    ))
    root["options"].append(option(
        "regime-gaps", "gaps:v72-regime-gaps-choice", gaps_ids
    ))

    # Edges for every parent -> child link.
    new_edges = [
        edge("root:issue-classification", "matrimonial:v72-matrimonial-choice", "v72-lane-01", "user seeks matrimonial relief under HMA or SMA"),
        edge("root:issue-classification", "gaps:v72-regime-gaps-choice", "v72-lane-06", "marriage regime is not HMA/SMA, or the question is adoption / succession / child marriage / birth registration"),
        edge("matrimonial:v72-matrimonial-choice", "matrimonial:judicial-separation-choice", "v72-lane-01", "judicial separation is the relief sought"),
        edge("matrimonial:v72-matrimonial-choice", "matrimonial:v72-sma-hma-choice", "v72-lane-04", "SMA / HMA nullity or divorce relief is the relief sought"),
        edge("matrimonial:judicial-separation-choice", "stage2:hma-10-leaf", "v72-lane-01", "governing Act is HMA"),
        edge("matrimonial:judicial-separation-choice", "stage2:sma-23-leaf", "v72-lane-01", "governing Act is SMA"),
        edge("residence:residence_sub_issue", "safety:v72-pwdva-procedure-choice", "v72-lane-02", "PWDVA procedure route is needed (s.12 / s.26 / s.27)"),
        edge("maintenance:post-order-enforcement", "stage2:bnss-147-leaf", "v72-lane-03", "BNSS s.147 route is reached from a post-order enforcement question"),
        edge("custody:custody_sub_issue_choice", "children:v72-children-choice", "v72-lane-05", "children / financial-support route under GWA, HMGA, PWDVA, HAMA or MWPSC"),
    ]
    for s in sma_hma_ids:
        new_edges.append(edge("matrimonial:v72-sma-hma-choice", f"stage2:{s}-leaf", "v72-lane-04", f"SMA/HMA route {s} applies"))
    for s in safety_ids:
        new_edges.append(edge("safety:v72-pwdva-procedure-choice", f"stage2:{s}-leaf", "v72-lane-02", f"PWDVA procedure route {s} applies"))
    for s in children_ids:
        new_edges.append(edge("children:v72-children-choice", f"stage2:{s}-leaf", "v72-lane-05", f"children/support route {s} applies"))
    for s in gaps_ids:
        new_edges.append(edge("gaps:v72-regime-gaps-choice", f"stage2:{s}-leaf", "v72-lane-06", f"regime-gap route {s} applies"))
    g["edges"].extend(new_edges)

    # --- Validation ---
    errors: list[str] = []
    sec_ids = {s["id"] for s in g["sections"]}
    if len(sec_ids) != len(g["sections"]):
        errors.append("duplicate section ids")
    node_ids = {n["node_id"] for n in g["nodes"]}
    if len(node_ids) != len(g["nodes"]):
        errors.append("duplicate node ids")
    for n in g["nodes"]:
        for s in n.get("section_set", []):
            if s not in sec_ids:
                errors.append(f"node {n['node_id']} references unknown section {s}")
        for o in n.get("options", []):
            # Options are dicts ({value, next, section_set}) on the root
            # and the new choice nodes; some older nodes carry plain
            # string option labels with no section_set/next.
            if not isinstance(o, dict):
                continue
            for s in o.get("section_set", []):
                if s not in sec_ids:
                    errors.append(f"option in {n['node_id']} references unknown section {s}")
            if o.get("next") not in node_ids:
                errors.append(f"option in {n['node_id']} points to unknown node {o.get('next')}")
    for e in g["edges"]:
        if e["from"] not in node_ids:
            errors.append(f"edge from unknown node {e['from']}")
        if e["to"] not in node_ids:
            errors.append(f"edge to unknown node {e['to']}")
    # Reachability of every NEW node from the root (edges + options).
    adj: dict[str, list[str]] = {}
    for e in g["edges"]:
        adj.setdefault(e["from"], []).append(e["to"])
    for n in g["nodes"]:
        for o in n.get("options", []):
            if isinstance(o, dict) and o.get("next"):
                adj.setdefault(n["node_id"], []).append(o["next"])
    seen, stack = set(), ["root:issue-classification"]
    while stack:
        cur = stack.pop()
        if cur in seen:
            continue
        seen.add(cur)
        stack.extend(adj.get(cur, []))
    new_node_ids = {f"stage2:{s}-leaf" for s in new_ids} | {
        "matrimonial:v72-matrimonial-choice",
        "matrimonial:judicial-separation-choice",
        "matrimonial:v72-sma-hma-choice",
        "safety:v72-pwdva-procedure-choice",
        "children:v72-children-choice",
        "gaps:v72-regime-gaps-choice",
    }
    unreachable = sorted(new_node_ids - seen)
    if unreachable:
        errors.append(f"new nodes unreachable from root: {unreachable}")

    # PC-5 RESOLVED (graph-10x Lane 02, 2026-11-28): the "v4.1" label
    # used to name TWO artefacts — this graph's parent (graph v4.1)
    # and the evidence-first NOTEBOOK v4.1 in docs/v4-1-change-log.md.
    # Decision: bare "v4.1" denotes the GRAPH only (live lineage
    # v4 -> v4.1 -> v4.2). The notebook variant is renamed
    # "v4.1-evidence-first" — the label its own builder already emits
    # as notebook_version (src/build_laya_v4_1_evidence_first.py:238);
    # its filenames and recorded SHA stay as historical record. The
    # v4.1 JSON is untouched, so its graph_v41_note still says
    # "NOTEBOOK v4.1" as a historical record; v4.2 (this file's
    # output) carries the resolved label below.
    g["graph_v41_note"] = (
        "Graph v4.1 (10x plan V71-P2-2): single-root reachability, explicit options "
        "on empty choice nodes, welfare-principle scoring semantics, bnss-144-3 + "
        "bnss-146 under maintenance:post-order-enforcement. Distinct from the "
        "evidence-first notebook v4.1-evidence-first in docs/v4-1-change-log.md "
        "(PC-5 resolved 2026-11-28, graph-10x Lane 02: bare v4.1 denotes the graph)."
    )
    g["version"] = "v4.2"
    g["derived_from"] = "v4.1 (graph/laya-crpc-bns-section-decision-tree-v4.1.json)"
    g["graph_v42_note"] = (
        "Graph v4.2 (v7.2 coordinator, 2026-11-28): v4.1 plus 47 new "
        "section records from docs/v72_route_registry.json (all "
        "verification_status unreviewed), 47 leaf nodes, 6 choice nodes, "
        "53 edges. hma-13a has no record/leaf (deferred: no prose "
        "template). No v4.2 section is emittable by Stage 2 until a "
        "prose template exists for it (prose gate in "
        "src/laya_v72_integration.py)."
    )
    g["counts"] = {
        "sections": len(g["sections"]),
        "nodes": len(g["nodes"]),
        "edges": len(g["edges"]),
    }

    if errors:
        print("GRAPH v4.2 BUILD FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(
        f"v4.2 valid: sections {g['counts']['sections']} "
        f"(v4.1 {len(v41['sections'])} + {len(new_entries)}), "
        f"nodes {g['counts']['nodes']} "
        f"(v4.1 {len(v41['nodes'])} + {len(new_entries)} leaves + 6 choice), "
        f"edges {g['counts']['edges']} "
        f"(v4.1 {len(v41['edges'])} + {len(new_edges)}); "
        f"all {len(new_node_ids)} new nodes reachable from root"
    )
    if args.check_only:
        return 0
    # G10X-L03 (statutory meaning, 2026-11-28): preserve Lane 03's
    # `meaning` / `conditions` record fields across regenerations.
    # The builder rebuilds every section record from v4.1 + the route
    # registry, which know nothing about these fields; without this
    # carry-over, any rebuild (including the one performed by
    # tests/test_graph10x_wiring.py::test_v42_builder_reproduces_the_on_disk_json)
    # silently drops them. Only these two Lane 03 keys are carried over,
    # in the same order Lane 03 writes them (meaning, then conditions),
    # so a rebuild of an already-patched file is byte-identical.
    if V42_PATH.exists():
        try:
            existing = json.loads(V42_PATH.read_text(encoding="utf-8"))
            kept = {
                s["id"]: (s.get("meaning"), s.get("conditions"))
                for s in existing.get("sections", [])
                if isinstance(s, dict) and "id" in s
            }
            for s in g["sections"]:
                meaning, conditions = kept.get(s["id"], (None, None))
                if meaning is not None:
                    s["meaning"] = meaning
                if conditions is not None:
                    s["conditions"] = conditions
        except (OSError, ValueError) as exc:  # keep the rebuild working
            print(f"warning: could not carry over Lane 03 fields: {exc}",
                  file=sys.stderr)
    # write_bytes, not write_text: text mode would translate LF -> CRLF on
    # Windows and change the file's SHA-256 across platforms.
    V42_PATH.write_bytes(
        (json.dumps(g, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    )
    print(f"wrote {V42_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

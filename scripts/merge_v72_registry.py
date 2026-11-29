"""Merge the six v7.2 lane route fragments into one registry.

Reads docs/v72_swarm_state/routes-lane-0{1..6}.json (Lane 01 is a bare
list; Lanes 02-06 wrap their routes in a {"routes": [...]} dict) and
writes docs/v72_route_registry.json.

Rules (coordinator decisions, 2026-11-28):
- C3 fields are REQUIRED on every entry: provision, official_source,
  effective_period, jurisdiction, factual_prerequisites, exclusions,
  forum_rule, review_status. Missing/empty -> exit 1.
- Dedupe by section_id (or route_id when there is no section_id):
  the LOWEST lane number owns the entry; later duplicates are recorded
  in "also_in_lanes" and dropped. Exception: entries from the SAME lane
  file for the same section are kept as separate aspect entries (Lane 03
  records three bnss-144 aspects and two bns-316 aspects); they get an
  "aspect_index".
- route_type classification (explicit table, reviewable):
  - "gate": v72-l01-governing-act-gate, sma-29 (a bar/gate, not a route).
  - "forum-rule": hma-19, fca-7, sma-31 (forum/jurisdiction provisions).
  - "gap-handoff": state-law-input, hama-adoption, hsa-intestate,
    isa-testate, muslim-succession (Lane 06 route ids, not sections).
  - "section": everything else.
- graph_record: True only for route_type "section" entries whose section
  is not already in Graph v4.1 and is not deferred. hma-13a is DEFERRED
  (Lane 01: add the leaf only after prose templates exist).

Usage: python3 scripts/merge_v72_registry.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = REPO_ROOT / "docs" / "v72_swarm_state"
OUT_PATH = REPO_ROOT / "docs" / "v72_route_registry.json"
V41_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.1.json"

C3_FIELDS = (
    "provision",
    "official_source",
    "effective_period",
    "jurisdiction",
    "factual_prerequisites",
    "exclusions",
    "forum_rule",
    "review_status",
)

GATE_IDS = {"v72-l01-governing-act-gate", "sma-29"}
FORUM_RULE_IDS = {"hma-19", "fca-7", "sma-31"}
GAP_HANDOFF_IDS = {
    "state-law-input",
    "hama-adoption",
    "hsa-intestate",
    "isa-testate",
    "muslim-succession",
}
# Deferred even though they are real sections: no prose template yet.
DEFERRED_IDS = {"hma-13a": "deferred: no prose template (Lane 01 rule)"}


def route_key(entry: dict) -> str:
    return str(entry.get("section_id") or entry.get("route_id") or "")


def route_type_for(key: str) -> str:
    if key in GATE_IDS:
        return "gate"
    if key in FORUM_RULE_IDS:
        return "forum-rule"
    if key in GAP_HANDOFF_IDS:
        return "gap-handoff"
    return "section"


def main() -> int:
    fragments = sorted(STATE_DIR.glob("routes-lane-*.json"))
    if len(fragments) != 6:
        print(f"expected 6 lane fragments, found {len(fragments)}", file=sys.stderr)
        return 1

    v41 = json.loads(V41_PATH.read_text(encoding="utf-8"))
    v41_ids = {s["id"] for s in v41["sections"]}

    merged: list[dict] = []
    seen: dict[str, dict] = {}  # key -> first entry (for dedupe)
    aspect_counts: dict[str, int] = {}
    dedupe_notes: list[str] = []
    errors: list[str] = []

    for frag in fragments:
        lane = frag.stem.replace("routes-lane-", "lane-")
        raw = json.loads(frag.read_text(encoding="utf-8"))
        routes = raw if isinstance(raw, list) else raw.get("routes", [])
        for entry in routes:
            if not isinstance(entry, dict):
                errors.append(f"{frag.name}: non-dict route entry {entry!r}")
                continue
            key = route_key(entry)
            if not key:
                errors.append(f"{frag.name}: entry with no section_id/route_id")
                continue
            # C3 validation.
            for field in C3_FIELDS:
                if field not in entry or entry[field] in (None, "", [], {}):
                    errors.append(
                        f"{frag.name} {key}: missing/empty C3 field {field}"
                    )
            rtype = route_type_for(key)
            if key in seen and seen[key]["lane"] != lane:
                # Cross-lane duplicate: lowest lane owns it.
                seen[key].setdefault("also_in_lanes", []).append(lane)
                dedupe_notes.append(
                    f"{key}: duplicate in {lane} dropped; owned by "
                    f"{seen[key]['lane']}"
                )
                continue
            if key in seen and seen[key]["lane"] == lane:
                # Same-lane aspect entry (Lane 03 bnss-144 / bns-316).
                aspect_counts[key] = aspect_counts.get(key, 1) + 1
                entry = dict(entry)
                entry["aspect_index"] = aspect_counts[key]
            entry = dict(entry)
            entry["lane"] = lane
            entry["route_type"] = rtype
            if rtype == "section":
                if key in v41_ids:
                    entry["graph_record"] = False
                    entry["graph_record_reason"] = "already in Graph v4.1"
                elif key in DEFERRED_IDS:
                    entry["graph_record"] = False
                    entry["graph_record_reason"] = DEFERRED_IDS[key]
                else:
                    entry["graph_record"] = True
                    entry["graph_record_reason"] = "new in Graph v4.2"
            else:
                entry["graph_record"] = False
                entry["graph_record_reason"] = (
                    f"route_type {rtype}: not a relief section record"
                )
            seen[key] = entry
            merged.append(entry)

    if errors:
        print("REGISTRY MERGE FAILED — C3 validation errors:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    new_records = [e for e in merged if e.get("graph_record")]
    doc = {
        "generated_by": "scripts/merge_v72_registry.py (v7.2 coordinator)",
        "generated_from": [f.name for f in fragments],
        "counts": {
            "total_route_entries": len(merged),
            "by_lane": {
                lane: sum(1 for e in merged if e["lane"] == lane)
                for lane in sorted({e["lane"] for e in merged})
            },
            "by_route_type": {
                t: sum(1 for e in merged if e["route_type"] == t)
                for t in ("section", "gate", "forum-rule", "gap-handoff")
            },
            "new_graph_v42_records": len(new_records),
            "new_graph_v42_section_ids": sorted(
                route_key(e) for e in new_records
            ),
        },
        "dedupe_notes": dedupe_notes,
        "routes": merged,
    }
    OUT_PATH.write_text(
        json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"wrote {OUT_PATH} ({len(merged)} entries, "
          f"{len(new_records)} new v4.2 records)")
    for n in dedupe_notes:
        print(f"  dedupe: {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

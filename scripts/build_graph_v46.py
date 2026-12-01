#!/usr/bin/env python3
"""Build the v4.6 family-law reference graph from v4.5 and the v7.3 evaluator.

Reference nodes describe available metadata and candidate routes. Live eligibility
continues to be decided by the frozen v4.4 registry and the optional evaluator.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import json
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.laya_graph_engine import validate_graph_v41
from src.laya_legal_authority import lookup_authority
from src.laya_statute_rag import CARD_BY_ID
from src.laya_v73_statutes import EXPANDED_SECTION_METADATA, evaluate_v73_expanded

V45_PATH = ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.5.json"
V46_PATH = ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.6.json"
REFERENCE_ROOT = "expanded:v46-catalogue"
UNREVIEWED = "unreviewed_pending_lawyer_review"

# India Code documents for acts whose existing runtime lookup lacks an act-level URL.
ACT_SOURCES = {
    "crpc": "https://www.indiacode.nic.in/handle/123456789/15247?sam_handle=&view_type=browse",
    "ipc": "https://www.indiacode.nic.in/bitstream/123456789/15290/1/ipc.pdf#page=101",
}
OFFICIAL_DOMAINS = ("indiacode.nic.in", "legislative.gov.in", "mha.gov.in")


def evaluator_candidates() -> dict[str, list[str]]:
    """Read literal candidate IDs and trace messages from the evaluator.

    This manifest describes the explicit branches that call its candidate
    helper. The evaluator also consumes eligible v7.2 results dynamically.
    """
    syntax = ast.parse(inspect.getsource(evaluate_v73_expanded))
    reasons: dict[str, list[str]] = {}
    for node in ast.walk(syntax):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "_want" and node.args):
            continue
        section = node.args[0]
        if not (isinstance(section, ast.Constant) and isinstance(section.value, str)):
            continue
        entries = reasons.setdefault(section.value, [])
        if len(node.args) > 1:
            reason = node.args[1]
            if isinstance(reason, ast.Constant) and isinstance(reason.value, str):
                entries.append(reason.value)
    if not reasons:
        raise ValueError("The v7.3 evaluator has no explicit candidates. Update the graph manifest extractor.")
    return {sid: sorted(set(reasons[sid])) for sid in sorted(reasons)}


def add_primary_binding(section: dict, family_authorities: dict) -> None:
    sid = section["id"]
    if any(ref["relation"] == "primary" for ref in section.get("authority_refs", [])):
        return
    authority = lookup_authority(sid)
    if sid in {"crpc-125", "ipc-406"}:
        authority = {
            "act": sid.split("-")[0], "act_title": section["act"],
            "kind": "section", "number": section["section"],
        }
    if authority is None:
        raise ValueError(f"Missing primary statute for {sid}.")
    act = authority["act"]
    if act not in {"bns", "bnss"}:
        source_url = ACT_SOURCES.get(act) or authority["source_url"]
        family_authorities[sid] = {
            "act": act, "act_title": authority["act_title"], "kind": authority["kind"],
            "number": authority["number"], "source_url": source_url,
        }
    section.setdefault("authority_refs", []).append({"id": sid, "relation": "primary"})


def build() -> dict:
    graph = json.loads(V45_PATH.read_bytes())
    graph["version"] = "v4.6"
    graph["derived_from"] = f"v4.5 (graph/{V45_PATH.name})"
    graph["purpose"] = "LAYA Indian family-law decision graph and expanded statutory reference catalogue."
    sections = {section["id"]: section for section in graph["sections"]}
    candidates = evaluator_candidates()
    family_authorities = graph["authority_catalog"]["family_authorities"]
    graph["v46_runtime"] = {
        "base_registry": "graph/laya-crpc-bns-section-decision-tree-v4.4.json",
        "expanded_mode": "llm_hybrid",
        "evaluator": "src.laya_v73_statutes.evaluate_v73_expanded",
        "explicit_candidates": candidates,
        "additional_input": "Eligible v7.2 dispositions can also contribute at runtime.",
        "note": "The v4.6 edges are references. A candidate requires grounded facts and the live evaluator's gates.",
    }

    for section in sections.values():
        if section.get("act") and section["id"] != "welfare-principle":
            add_primary_binding(section, family_authorities)

    graph["nodes"].append({
        "node_id": REFERENCE_ROOT, "lane": "v46_reference", "type": "section_set",
        "question": "Which expanded statutory provisions are documented?",
        "section_set": [], "section_selection": "reference_only",
    })
    graph["edges"].append({
        "from": "root:issue-classification", "to": REFERENCE_ROOT, "lane": "v46_reference",
        "kind": "reference", "condition": "Browse the v7.3 statutory reference catalogue.",
    })
    for sid, (act, number, title, court, forum_authority) in sorted(EXPANDED_SECTION_METADATA.items()):
        card = CARD_BY_ID[sid]
        if sid not in sections:
            section = {
                "id": sid, "act": act, "section": number, "title": title,
                "lane": card.domain, "court": court, "forum_authority": forum_authority,
                "when_used": card.summary, "related_sections": [],
                "verification_status": UNREVIEWED,
                "retrieval_card": {
                    "elements": list(card.elements), "exclusions": list(card.exclusions),
                    "legacy_aliases": list(card.legacy_aliases), "lay_triggers": list(card.lay_triggers),
                    "postures": list(card.postures),
                },
            }
            add_primary_binding(section, family_authorities)
            graph["sections"].append(section)

        node_id = f"expanded:v46:{sid}"
        status = "v73_candidate" if sid in candidates else "catalogue_only"
        graph["nodes"].append({
            "node_id": node_id, "lane": card.domain, "type": "section_set",
            "section_ids": [sid], "section_set": [sid], "question": title,
            "section_selection": "reference_only", "v46_status": status,
        })
        graph["edges"].append({
            "from": REFERENCE_ROOT, "to": node_id, "lane": card.domain,
            "kind": "reference", "condition": (
                "The v7.3 evaluator checks this candidate when its statutory conditions are relevant."
                if status == "v73_candidate" else "Definition or statutory context for retrieval and reference."
            ),
        })

    graph["counts"] = {field: len(graph[field]) for field in ("sections", "nodes", "edges")}
    return graph


def validate_graph(graph: dict) -> list[str]:
    problems = validate_graph_v41(graph)["problems"]
    ids = [section["id"] for section in graph["sections"]]
    section_ids = set(ids)
    for label, values in (
        ("section", ids),
        ("node", [node["node_id"] for node in graph["nodes"]]),
        ("rule", [rule["rule_id"] for rule in graph["stage2_rule_registry"]]),
    ):
        duplicates = sorted(identifier for identifier, count in Counter(values).items() if count > 1)
        if duplicates:
            problems.append(f"Duplicate {label} IDs: {duplicates}.")

    for field, count in graph["counts"].items():
        if count != len(graph[field]):
            problems.append(f"Incorrect {field} count: {count}.")
    for node in graph["nodes"]:
        for sid in node.get("section_ids", ()):
            if sid not in section_ids:
                problems.append(f"Node {node['node_id']} references unknown section {sid}.")

    for lane_ids in graph["section_sets_for_test_case"].values():
        if isinstance(lane_ids, list):
            for sid in lane_ids:
                if sid not in section_ids:
                    problems.append(f"Test-case section set references unknown section {sid}.")

    for sid in graph["v46_runtime"]["explicit_candidates"]:
        if sid not in section_ids:
            problems.append(f"Evaluator candidate {sid} is missing from the graph.")

    catalog = graph["authority_catalog"]
    payload = (ROOT / catalog["path"]).read_bytes()
    if hashlib.sha256(payload).hexdigest() != catalog["sha256"]:
        problems.append("Authority catalogue does not match its pinned SHA-256.")
    records = json.loads(payload)["records"] | catalog["family_authorities"]
    records["bnss-144-3"] = lookup_authority("bnss-144-3")

    refs = set()
    for section in graph["sections"]:
        citations = section.get("authority_refs", ())
        if section.get("act") and section["id"] != "welfare-principle":
            primaries = [ref for ref in citations if ref["relation"] == "primary"]
            if len(primaries) != 1:
                problems.append(f"Section {section['id']} must bind exactly one primary authority.")
            else:
                ref = primaries[0]
                record = records.get(ref["id"]) or {}
                locator = ref.get("pinpoint") or record.get("number")
                if (record.get("kind") in {"section", "article"}
                        and str(locator).casefold() != str(section["section"]).casefold()):
                    problems.append(f"Section {section['id']} primary authority {ref['id']} has locator {locator}.")
        refs.update(ref["id"] for ref in citations)
    for rule in graph["stage2_rule_registry"]:
        refs.update(rule["source_refs"])
        for sid in rule["section_ids"]:
            if sid not in section_ids:
                problems.append(f"Rule {rule['rule_id']} references unknown section {sid}.")

    for identifier in sorted(refs):
        record = records.get(identifier)
        if record is None:
            problems.append(f"Unresolved authority {identifier}.")
            continue
        url = urlsplit(record.get("source_url", ""))
        host = url.hostname or ""
        if (url.scheme != "https" or not url.path.strip("/")
                or not any(host == domain or host.endswith("." + domain) for domain in OFFICIAL_DOMAINS)):
            problems.append(f"Authority {identifier} lacks an act or section URL on an official domain.")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="Compare generated bytes without writing.")
    args = parser.parse_args()
    graph = build()
    problems = validate_graph(graph)
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    payload = (json.dumps(graph, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if args.check_only:
        if not V46_PATH.exists() or V46_PATH.read_bytes() != payload:
            print("Graph v4.6 is stale. Run python scripts/build_graph_v46.py to regenerate it.", file=sys.stderr)
            return 1
    else:
        V46_PATH.write_bytes(payload)
    print(f"Graph {graph['version']} {graph['counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

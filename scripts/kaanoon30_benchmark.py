"""Freeze and replay a small, citation-labelled ILSIC-Lay evaluation."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Thread
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


REPO = Path(__file__).resolve().parents[1]
MANIFEST = REPO / "data" / "kaanoon_eval" / "ilsic30_manifest.json"
SALT = "LAYA v7.3 disjoint ILSIC family evaluation v1"
LEGACY_STATUTE_COUNTERPARTS = {
    "crpc-125": "bnss-144",
    "crpc-125(3)": "bnss-144-3",
    "crpc-126": "bnss-145",
    "crpc-127": "bnss-146",
    "crpc-128": "bnss-147",
    "ipc-405": "bns-316",
    "ipc-406": "bns-316",
    "ipc-498a": "bns-85",
}
GROUPS = {
    "custody": ("gwa-*", "hmga-*", "hma-26", "sma-38", "pwdva-21"),
    "other_marriage_regimes": ("sma-*", "dmma-*", "mwprda-*", "mwpma-*", "pmda-*", "divorce-act-*", "fma-*"),
    "maintenance": ("bnss-144", "bnss-145", "bnss-146", "bnss-147", "hma-24", "hma-25",
                    "hama-18", "hama-20", "pwdva-20"),
    "protection": ("pwdva-2", "pwdva-12", "pwdva-17", "pwdva-18", "pwdva-19",
                   "pwdva-22", "pwdva-23", "pwdva-25", "pwdva-31"),
    "family_allied": ("bns-*", "dpa-*"),
    "hma_matrimonial": ("hma-5", "hma-9", "hma-10", "hma-11", "hma-12",
                        "hma-13", "hma-13b", "hma-14", "hma-17"),
}
CASES_PER_GROUP = 5
DIRECT_IDENTIFIERS = (
    re.compile(r"https?://[^\s<>()]+", re.IGNORECASE),
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    re.compile(r"(?<!\d)(?:\+91[ -]?)?(?:[6-9]\d{9}|[6-9]\d{4}[- ]\d{5})(?!\d)"),
    re.compile(
        r"\b(?:aadhaar|aadhar|passport|pan(?:\s+card)?|bank\s+account|voter\s+id)"
        r"\s*(?:number|no\.?|id|#)?\s*[:=-]?\s*(?:\d[ -]?){7,16}\b"
        r"|\b(?:passport|pan(?:\s+card)?)\s*(?:number|no\.?|id|#)?\s*[:=-]?\s*"
        r"(?:[A-Z]\d{7}|[A-Z]{5}\d{4}[A-Z])\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:home address|mailing address|residential address)\s*[:=-]\s*[^\n.;]+", re.IGNORECASE),
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def reference_digest(values: list[str]) -> str:
    return sha256(json.dumps(sorted(values), ensure_ascii=False).encode("utf-8")).hexdigest()


def question_digest(question: str) -> str:
    return sha256(" ".join(question.casefold().split()).encode("utf-8")).hexdigest()


def source_id(row: dict) -> str:
    return f"{row['split']}:{row['source_line']}"


def load_tools(source: Path, tools_dir: Path | None):
    parser_dir = (tools_dir or source.parent).resolve()
    parser_files = ("run_ilsic.py", "kaanoon_reference.py", "run.py")
    hashes = {name: digest(parser_dir / name) for name in parser_files}
    sys.path.insert(0, str(parser_dir))
    from run_ilsic import COUNTERPARTS, load_candidates, reference_rows, section_meta_index

    if COUNTERPARTS != LEGACY_STATUTE_COUNTERPARTS:
        raise ValueError("Reference parser counterpart mapping differs from the frozen benchmark policy")
    return load_candidates, reference_rows, section_meta_index, hashes


def exclusions(paths: list[Path]) -> tuple[set[str], set[str], list[dict]]:
    ids, question_hashes, provenance = set(), set(), []
    for path in paths:
        text = path.read_text(encoding="utf-8-sig")
        if path.suffix == ".jsonl":
            rows = [json.loads(line) for line in text.splitlines() if line.strip()]
        else:
            rows = json.loads(text)["results"]
        if not rows:
            raise ValueError(f"No previous cases in {path.name}")
        ids.update(source_id(row) for row in rows)
        question_hashes.update(row["question_sha256"] for row in rows if row.get("question_sha256"))
        provenance.append({"file": path.name, "case_count": len(rows), "sha256": digest(path)})
    return ids, question_hashes, provenance


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def matches_group(ids: set[str], anchors: tuple[str, ...]) -> bool:
    return any(
        any(section.startswith(anchor[:-1]) for section in ids) if anchor.endswith("*")
        else anchor in ids
        for anchor in anchors
    )


def freeze(source: Path, tools_dir: Path | None, previous: list[Path], manifest: Path) -> dict:
    if manifest.exists():
        raise ValueError("Manifest already exists. A frozen set requires a new output path.")
    load_candidates, reference_rows, section_meta_index, tool_hashes = load_tools(source, tools_dir)
    records, source_audit = load_candidates(source, REPO)
    old_ids, old_hashes, exclusion_inputs = exclusions(previous)
    eligible = [
        row for row in records
        if row["split"] in ("test", "dev")
        and source_id(row) not in old_ids
        and row["question_sha256"] not in old_hashes
    ]
    eligible.sort(key=lambda row: sha256(f"{SALT}:{row['question_sha256']}".encode()).hexdigest())
    label_index = section_meta_index(source)
    by_group = {group: [] for group in GROUPS}
    for row in eligible:
        row["literal_ids"] = sorted({
            r["literal_section_id"] for r in reference_rows(row["references"], label_index)
        })
        cited = {LEGACY_STATUTE_COUNTERPARTS.get(section, section) for section in row["literal_ids"]}
        for group, anchors in GROUPS.items():
            if matches_group(cited, anchors):
                by_group[group].append(row)

    cases, used = [], set()
    for group in sorted(GROUPS, key=lambda key: (len(by_group[key]), key)):
        members = [row for row in by_group[group] if source_id(row) not in used][:CASES_PER_GROUP]
        if len(members) != CASES_PER_GROUP:
            raise ValueError(f"Insufficient unique candidates for {group}")
        for row in members:
            identifier = source_id(row)
            used.add(identifier)
            if any(not re.fullmatch(r"[\w.():-]+", label) for label in row["literal_ids"]):
                raise ValueError(f"Unresolved published label for {identifier}. Freeze requires catalog IDs.")
            cases.append({
                "id": identifier,
                "question_sha256": row["question_sha256"],
                "references_sha256": reference_digest(row["references"]),
                "literal_reference_ids": row["literal_ids"],
            })

    selected_splits = sorted({row["id"].split(":")[0] for row in cases})
    result = {
        "schema_version": 2,
        "dataset": "ILSIC-Lay",
        "source": "https://github.com/Law-AI/ilsic",
        "paper": "https://aclanthology.org/2026.findings-eacl.354/",
        "archives": {f"ilt-{split}.jsonl.xz": source_audit["splits"][split]["source_archive_sha256"]
                     for split in selected_splits},
        "metadata_sha256": digest(source / "id-section-meta.json"),
        "reference_tools_sha256": tool_hashes,
        "selection": {
            "salt": SALT,
            "strategy": "Citation strata in ascending candidate-count order, then salted question hash order.",
            "prior_kaanoon_cases_checked_for_overlap": source_audit["earlier_laya_kaanoon_items_checked"],
            "prior_groq_source_ids_excluded": len(old_ids),
            "unused_candidates": dict(Counter(row["split"] for row in eligible)),
            "source_splits": dict(Counter(row["id"].split(":")[0] for row in cases)),
            "case_count_by_stratum": dict.fromkeys(GROUPS, CASES_PER_GROUP),
            "exclusion_inputs": exclusion_inputs,
        },
        "cases": cases,
    }
    write_json(manifest, result)
    return result


def redact(question: str) -> tuple[str, int]:
    count = 0
    for pattern in DIRECT_IDENTIFIERS:
        question, n = pattern.subn("[REDACTED]", question)
        count += n
    return question, count


def load_frozen(source: Path, manifest: dict) -> list[dict]:
    if manifest.get("schema_version") != 2 or len(manifest["cases"]) != len(GROUPS) * CASES_PER_GROUP:
        raise ValueError("Unrecognized or incomplete frozen 30-case manifest")
    expected_ids = {row["id"] for row in manifest["cases"]}
    if len(expected_ids) != len(manifest["cases"]):
        raise ValueError("Duplicate source pointer in manifest")
    selected = {}
    for archive, expected_hash in manifest["archives"].items():
        path = source / archive
        if digest(path) != expected_hash:
            raise ValueError(f"Published archive hash mismatch for {archive}")
        split = archive.removeprefix("ilt-").removesuffix(".jsonl.xz")
        with lzma.open(path, "rt", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                key = f"{split}:{line_number}"
                if key in expected_ids:
                    selected[key] = json.loads(line)

    cases = []
    for pointer in manifest["cases"]:
        row = selected[pointer["id"]]
        question = row["instruction"].strip()
        if question_digest(question) != pointer["question_sha256"]:
            raise ValueError(f"Question hash mismatch for {pointer['id']}")
        if reference_digest(row["answer"]) != pointer["references_sha256"]:
            raise ValueError(f"Reference hash mismatch for {pointer['id']}")
        question, redactions = redact(question)
        literal = set(pointer["literal_reference_ids"])
        cases.append({**pointer, "question": question, "redactions": redactions,
                      "literal": literal,
                      "counterpart": {LEGACY_STATUTE_COUNTERPARTS.get(section, section) for section in literal}})
    return cases


def ask(endpoint: str, messages: list[dict]) -> dict:
    body = json.dumps({"messages": messages}, ensure_ascii=False).encode("utf-8")
    request = Request(endpoint, data=body, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=60) as response:
            reply = json.load(response)
    except HTTPError as error:
        with error:
            return {"http_status": error.code}
    except (URLError, TimeoutError) as error:
        return {"transport_error": type(error).__name__}
    return {
        "http_status": 200,
        "status": reply["status"],
        "extractor": reply["extractor"],
        "provisions": sorted({p["id"] for p in reply["provisions"]}),
        "question_ids": [q["id"] for q in reply["questions"]],
        "written_reply": bool(reply["answer"]),
        "safety_guidance": bool(reply.get("safety_message")),
    }


def grounded_followup(question: str, offered: list[str]) -> dict[str, bool]:
    from src.laya_chat_api import _declared_marriage_acts, _declared_other_personal_laws

    stated_acts = _declared_marriage_acts(question)
    if len(stated_acts) != 1 or _declared_other_personal_laws(question):
        return {}
    if "hma_applicable" in offered:
        return {"hma_applicable": stated_acts == {"hma"}}
    if "sma_registered_governs" in offered and stated_acts == {"sma"}:
        return {"sma_registered_governs": True}
    return {}


def measure(rows: list[dict], phase: str, inventories: dict[str, set[str]], label_type: str) -> dict:
    actual_count, written, tp, fp, fn = 0, 0, 0, 0, 0
    exact, exact_with_written, any_match = 0, 0, 0
    catalogue_metrics = {name: {"cases_with_outside_references": 0, "comparable_cases": 0, "exact": 0}
                         for name in inventories}
    statuses, extractors, misses, extras = Counter(), Counter(), Counter(), Counter()
    for row in rows:
        reply = row[phase]
        expected = set(row[f"expected_{label_type}"])
        actual_count += reply.get("http_status") == 200
        has_answer = reply.get("written_reply", False)
        written += has_answer
        predicted = set(reply.get("provisions", []))
        if label_type == "counterpart":
            predicted = {LEGACY_STATUTE_COUNTERPARTS.get(section, section) for section in predicted}
        true, missed, extra = expected & predicted, expected - predicted, predicted - expected
        tp += len(true)
        fn += len(missed)
        fp += len(extra)
        misses.update(missed)
        extras.update(extra)
        any_match += bool(true)
        exact += expected == predicted
        exact_with_written += expected == predicted and has_answer
        for name, inventory in inventories.items():
            comparable = expected & inventory
            metric = catalogue_metrics[name]
            metric["cases_with_outside_references"] += bool(expected - inventory)
            if comparable:
                metric["comparable_cases"] += 1
                metric["exact"] += (predicted & inventory) == comparable
        statuses[reply.get("status", str(reply.get("http_status", reply.get("transport_error"))))] += 1
        if reply.get("extractor"):
            extractors[reply["extractor"]] += 1

    return {
        "cases": len(rows),
        "http_successes": actual_count,
        "written_replies": written,
        "response_statuses": dict(statuses),
        "extractors": dict(extractors),
        "any_reference_match": any_match,
        "full_reference_set_matches": exact,
        "full_reference_set_matches_with_written_reply": exact_with_written,
        "labelled_sections_matched": tp,
        "additional_predicted_sections": fp,
        "missed_labelled_sections": fn,
        "micro_precision": tp / (tp + fp) if tp + fp else None,
        "micro_recall": tp / (tp + fn) if tp + fn else None,
        "micro_f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
        "catalogue_projected": catalogue_metrics,
        "top_missed_sections": dict(misses.most_common(10)),
        "top_additional_predictions": dict(extras.most_common(10)),
    }


def replay(args) -> int:
    sys.path.insert(0, str(REPO))
    from src.laya_chat_api import make_server, resolve_backend
    from src.laya_llm_stage1 import available_groq_keys
    from src.laya_v73_statutes import EXPANDED_SECTION_METADATA

    manifest = json.loads(args.manifest.read_bytes())
    cases = load_frozen(args.source, manifest)
    if args.mode == "llm_hybrid" and not available_groq_keys():
        raise ValueError("Set a runtime Groq API key to run llm_hybrid")
    if args.always_llm:
        os.environ["LAYA_LLM_ALWAYS"] = "1"
    graph = REPO / "graph" / "laya-crpc-bns-section-decision-tree-v4.4.json"
    inventory = {entry["id"] for entry in json.loads(graph.read_bytes())["sections"]}
    inventories = {"v4.4": inventory, "v4.4_plus_v7.3_metadata": inventory | set(EXPANDED_SECTION_METADATA)}
    runtime_hashes = {name: digest(REPO / "src" / name) for name in (
        "laya_chat_api.py", "laya_runtime.py", "laya_v7_evidence.py", "laya_v7_graph.py",
        "laya_llm_stage1.py", "laya_statute_rag.py", "laya_v73_statutes.py", "laya_prose_v2.py",
    )}

    rows = []
    resolved, checkpoint = resolve_backend(args.mode)
    with make_server(0, extractor_mode=args.mode, _resolved=(resolved, checkpoint)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        endpoint = f"http://127.0.0.1:{server.server_port}/v1/assess"
        try:
            for index, case in enumerate(cases, start=1):
                question = case["question"]
                messages = [{"text": question}]
                first = ask(endpoint, messages)
                if args.mode == "llm_hybrid":
                    outcome = first.get("extractor", first.get("transport_error", first.get("http_status")))
                    print(f"Case {index}/{len(cases)} completed using {outcome}", file=sys.stderr, flush=True)
                followup = grounded_followup(question, first.get("question_ids", [])) if args.followup else {}
                second = ask(endpoint, messages + [{"text": "Confirmed.", "answers": followup}]) if followup else first
                rows.append({
                    "id": case["id"],
                    "question_sha256": case["question_sha256"],
                    "redactions": case["redactions"],
                    "expected_literal": sorted(case["literal"]),
                    "expected_counterpart": sorted(case["counterpart"]),
                    "first_reply": first,
                    "grounded_followup_answers": followup,
                    "after_grounded_followup": second,
                })
        finally:
            server.shutdown()
            thread.join()

    phases = ["first_reply", "after_grounded_followup"] if args.followup else ["first_reply"]
    result = {
        "dataset": manifest["dataset"],
        "manifest_sha256": digest(args.manifest),
        "laya_git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip(),
        "requested_mode": args.mode,
        "resolved_mode": resolved,
        "checkpoint_sha256": (checkpoint or {}).get("sha256"),
        "always_llm": os.environ.get("LAYA_LLM_ALWAYS", "").lower() in ("1", "true", "yes"),
        "runtime_sha256_at_start": runtime_hashes,
        "runtime_files_changed_during_run": [
            name for name, before in runtime_hashes.items() if digest(REPO / "src" / name) != before
        ],
        "graph_sha256": digest(graph),
        "catalogue_section_counts": {name: len(ids) for name, ids in inventories.items()},
        "scoring": {
            "literal": "Compare complete published citation sets with returned provision IDs.",
            "counterpart": "Compare using the frozen prior ILSIC-Lay historical alias map, with applicability unadjudicated.",
            "catalogue": "For records with at least one reference in the catalogue, compare both sets after projection onto that catalogue.",
            "followup": "Answer a governing-law question only with an unambiguous declaration in the original question.",
        },
        "redacted_cases": sum(row["redactions"] > 0 for row in rows),
        "grounded_followups_sent": sum(bool(row["grounded_followup_answers"]) for row in rows),
        "metrics": {phase: {kind: measure(rows, phase, inventories, kind) for kind in ("literal", "counterpart")}
                    for phase in phases},
        "cases": rows,
    }
    write_json(args.output, result)
    print(json.dumps(result["metrics"], indent=2))
    first = result["metrics"]["first_reply"]["literal"]
    successful = first["http_successes"] == len(rows) and not result["runtime_files_changed_during_run"]
    if args.mode == "llm_hybrid":
        hosted = first["extractors"].get("llm_hybrid", 0)
        required_hosted = len(rows) if args.always_llm else 1
        successful = successful and hosted >= required_hosted
    return 0 if successful else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="Local ILSIC-Lay archive directory")
    parser.add_argument("--tools-dir", type=Path, help="Earlier ILSIC reference tools used while freezing")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--exclude", type=Path, action="append", default=[])
    parser.add_argument("--mode", choices=("evidence", "auto", "llm_hybrid"), default="evidence")
    parser.add_argument("--always-llm", action="store_true")
    parser.add_argument("--followup", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.freeze:
        if not args.exclude:
            parser.error("Specify the previous Groq result files with --exclude while freezing")
        result = freeze(args.source, args.tools_dir, args.exclude, args.manifest)
        print(f"Frozen {len(result['cases'])} case pointers in {args.manifest}.")
        return 0
    if not args.output or args.exclude or (args.always_llm and args.mode != "llm_hybrid"):
        parser.error("Replay requires --output. --always-llm applies only to llm_hybrid.")
    return replay(args)


if __name__ == "__main__":
    raise SystemExit(main())

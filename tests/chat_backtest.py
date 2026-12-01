"""Measure first-turn and optional HMA follow-up responses on the non-sealed suites."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
from threading import Thread
from time import perf_counter
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.laya_chat_api import make_server, resolve_backend
from src.laya_integrated import REPO_ROOT
from src.laya_runtime import assess_turn
from tests import integrated_backtest as integrated
from tests import recall_eval, v7_backtest


def _git_head() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(REPO_ROOT),
            text=True,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _suite_cases(selected: set[str] | None = None) -> dict[str, list[dict[str, Any]]]:
    integrated.verify_validation_sha()
    builders: dict[str, Any] = {}
    if selected is None or "validation" in selected:
        validation, _, _ = recall_eval.load_split(
            integrated.DEFAULT_MANIFEST, integrated.DEFAULT_VALIDATION,
        )
        builders["validation"] = [
            {
                "suite": "validation",
                "id": r.get("id") or f"validation-{i}",
                "text": r["text"],
                "reference": recall_eval.expected_sections(r),
                "lang": r.get("lang"),
                "cluster": (r.get("meta") or {}).get("cluster"),
                "blocks": list((r.get("meta") or {}).get("blocks") or []),
            }
            for i, r in enumerate(validation)
        ]
    if selected is None or "kaanoon" in selected:
        kaanoon = recall_eval.load_kaanoon_split(integrated.DEFAULT_KAANOON)
        builders["kaanoon"] = [
            {
                "suite": "kaanoon",
                "id": r.get("id") or f"kaanoon-{i}",
                "text": r["text"],
                "reference": recall_eval.expected_sections(r),
                "lang": r.get("lang") or "en",
                "cluster": (r.get("meta") or {}).get("cluster"),
                "blocks": [],
            }
            for i, r in enumerate(kaanoon)
        ]
    if selected is None or "16q" in selected:
        builders["16q"] = [
            {
                "suite": "16q",
                "id": r.get("id") or f"16q-{i}",
                "text": r["question"],
                "reference": set(r["gt_ids"]),
                "lang": "en",
                "cluster": r.get("category"),
                "blocks": [],
            }
            for i, r in enumerate(v7_backtest._load_16q())
        ]
    if selected is None or "brutal" in selected:
        builders["brutal"] = [
            {
                "suite": "brutal",
                "id": r.get("id") or f"brutal-{i}",
                "text": r["question"],
                "reference": set(r["gt_ids"]),
                "lang": "en",
                "cluster": r.get("category"),
                "blocks": [],
            }
            for i, r in enumerate(v7_backtest._load_brutal())
        ]
    return builders


def _suites() -> dict[str, list[tuple[str, set[str]]]]:
    return {
        name: [(c["text"], set(c["reference"])) for c in cases]
        for name, cases in _suite_cases().items()
    }


def _serialize_stage1(turn_record: Any, text: str) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    issues_out: dict[str, dict[str, Any]] = {}
    for k, v in sorted(getattr(turn_record, "extracted_issues", {}).items()):
        if v.intent != "uncertain" or v.span is not None:
            issues_out[k] = v.to_dict()
    facts_out: dict[str, dict[str, Any]] = {}
    for k, v in sorted(getattr(turn_record, "extracted_facts", {}).items()):
        if v.status != "unknown" or v.span is not None or v.source != "default":
            d = v.to_dict()
            if "span" not in d and v.span is not None:
                start, end = int(v.span.start), int(v.span.end)
                d["span"] = {
                    "start": start,
                    "end": end,
                    "text": text[start:end] if 0 <= start <= end <= len(text) else "",
                }
            facts_out[k] = d
    return issues_out, facts_out


def classify_stop_point(
    expected: set[str],
    chat_result: dict[str, Any],
    runtime_result: dict[str, Any],
    facts: dict[str, dict[str, Any]],
    issues: dict[str, dict[str, Any]],
) -> tuple[str, str, dict[str, str]]:
    """Classify disagreement and deterministic pipeline stop-point for a turn."""
    actual_chat = {p["id"] for p in chat_result.get("provisions", [])}
    core_sections = set(runtime_result.get("kept_statutory_ids", [])) - v7_backtest.CUSTODY_COMPANIONS
    candidates = set(runtime_result.get("candidates_before_gate") or [])
    dispositions = runtime_result.get("dispositions") or {}
    gated_layer_a = list(runtime_result.get("gated_out_layer_a") or [])

    missing = sorted(expected - actual_chat)
    extra = sorted(actual_chat - expected)
    if not missing and not extra:
        disagreement = "exact"
    elif missing and not extra:
        disagreement = "missing"
    elif extra and not missing:
        disagreement = "extra"
    else:
        disagreement = "both"

    missing_reasons: dict[str, str] = {}
    miss_stages: list[str] = []
    for sec in missing:
        if sec in core_sections:
            q_ids = [q.get("id") for q in chat_result.get("questions", []) if q.get("id")]
            q_suffix = f":questions={','.join(q_ids)}" if q_ids else ""
            missing_reasons[sec] = f"chat_held_back:{chat_result.get('status')}{q_suffix}"
            miss_stages.append("chat_held_back")
            continue

        disp = dispositions.get(sec)
        layer_a_hits = [g for g in gated_layer_a if g.startswith(f"{sec}:") or f" {sec}" in g]
        if disp is not None or sec in candidates or layer_a_hits:
            reason_codes = list((disp or {}).get("reason_codes") or [])
            missing_facts = list((disp or {}).get("missing_facts") or [])
            ignored = False
            if (
                sec == "pwdva-18"
                and "pwdva_18_gated_no_protection_ask" in reason_codes
                and (facts.get("protection_asked") or {}).get("status") == "supported"
            ):
                ignored = True
                missing_reasons[sec] = (
                    "routing_ignored_fact:protection_asked=supported->pwdva_18_gated_no_protection_ask"
                )
            elif any((facts.get(mf) or {}).get("status") == "supported" for mf in missing_facts):
                supported_mf = [mf for mf in missing_facts if (facts.get(mf) or {}).get("status") == "supported"]
                ignored = True
                missing_reasons[sec] = f"routing_ignored_fact:{','.join(supported_mf)}=supported->{','.join(reason_codes)}"
            if ignored:
                miss_stages.append("routing_ignored_fact")
            else:
                detail = ",".join(reason_codes) if reason_codes else (";".join(layer_a_hits) or "gated")
                status_lbl = (disp or {}).get("status") or "gated"
                missing_reasons[sec] = f"routing_gated_out:{status_lbl}:{detail}"
                miss_stages.append("routing_gated_out")
            continue

        active_issue_str = ",".join(f"{k}={v.get('intent')}" for k, v in sorted(issues.items()))
        if not runtime_result.get("in_scope", True):
            missing_reasons[sec] = f"extraction_missing:out_of_scope(issues={active_issue_str or 'none'})"
        else:
            missing_reasons[sec] = f"extraction_missing:no_candidate_from_stage1(issues={active_issue_str or 'none'})"
        miss_stages.append("extraction_missing")

    has_answer = isinstance(chat_result.get("answer"), str) and bool(chat_result.get("answer"))
    chat_delivered = has_answer or bool(chat_result.get("safety_message"))
    if miss_stages:
        if all(s == "chat_held_back" for s in miss_stages):
            stop_stage = "chat_held_back"
        elif "routing_ignored_fact" in miss_stages:
            stop_stage = "routing_ignored_fact"
        elif "routing_gated_out" in miss_stages:
            stop_stage = "routing_gated_out"
        else:
            stop_stage = "extraction_missing"
    elif extra:
        stop_stage = "extra_prediction"
    elif expected and not chat_delivered:
        stop_stage = "chat_held_back"
    else:
        stop_stage = "ok"

    return disagreement, stop_stage, missing_reasons


def build_case_trace(
    case: dict[str, Any],
    chat_result: dict[str, Any],
    *,
    extractor_mode: str,
    resolved_backend: str,
    checkpoint: dict[str, Any] | None,
    git_head: str,
    latency_ms: float | None = None,
) -> dict[str, Any]:
    """Capture structured extraction, graph disposition, and chat trace for one case."""
    text = case["text"]
    runtime_result, state = assess_turn(
        None,
        text,
        vocab_profile="brutal_primary",
        mode=extractor_mode,
        device="auto",
        strict_pwdva=True,
    )
    turn_record = state.turns[0] if state.turns else None
    issues_out, facts_out = _serialize_stage1(turn_record, text)
    reference = set(case["reference"])
    expected = reference - v7_backtest.CUSTODY_COMPANIONS
    actual_chat = {p["id"] for p in chat_result.get("provisions", [])}
    core_sections = set(runtime_result.get("kept_statutory_ids", [])) - v7_backtest.CUSTODY_COMPANIONS
    has_answer = isinstance(chat_result.get("answer"), str) and bool(chat_result.get("answer"))
    chat_delivered = has_answer or bool(chat_result.get("safety_message"))
    disagreement, stop_stage, missing_reasons = classify_stop_point(
        expected, chat_result, runtime_result, facts_out, issues_out,
    )

    return {
        "suite": case["suite"],
        "id": case["id"],
        "text": text,
        "lang": case.get("lang"),
        "cluster": case.get("cluster"),
        "blocks": list(case.get("blocks") or []),
        "input_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "git_head": git_head,
        "requested_mode": extractor_mode,
        "resolved_backend": resolved_backend,
        "checkpoint": checkpoint,
        "detected_lang": runtime_result.get("lang"),
        "detected_script": runtime_result.get("script"),
        "extractor_mode": runtime_result.get("extractor_mode"),
        "stage1": {
            "issues": issues_out,
            "facts": facts_out,
        },
        "stage2": {
            "in_scope": runtime_result.get("in_scope"),
            "candidates_before_gate": list(runtime_result.get("candidates_before_gate") or []),
            "dispositions": runtime_result.get("dispositions") or {},
            "gated_out": list(runtime_result.get("gated_out") or []),
            "gated_out_layer_a": list(runtime_result.get("gated_out_layer_a") or []),
            "gated_out_stage2": list(runtime_result.get("gated_out_stage2") or []),
            "kept_ids": list(runtime_result.get("kept_ids") or []),
            "kept_statutory_ids": list(runtime_result.get("kept_statutory_ids") or []),
            "core_sections": sorted(core_sections),
            "escalation_kinds": list(runtime_result.get("escalation_kinds") or []),
            "pending_clarifications": list(runtime_result.get("pending_clarifications") or []),
            "rule_trace": list(runtime_result.get("rule_trace") or []),
        },
        "chat": {
            "status": chat_result.get("status"),
            "provisions": sorted(actual_chat),
            "provision_details": list(chat_result.get("provisions") or []),
            "questions": list(chat_result.get("questions") or []),
            "has_answer": has_answer,
            "answer_len": len(chat_result["answer"]) if has_answer else 0,
            "safety_message": chat_result.get("safety_message"),
            "review_reason": chat_result.get("review_reason"),
            "escalations": list(chat_result.get("escalations") or []),
            "latency_ms": round(latency_ms, 2) if latency_ms is not None else None,
        },
        "expected_sections": sorted(expected),
        "reference_sections": sorted(reference),
        "core_exact": core_sections == expected,
        "chat_exact": actual_chat == expected,
        "chat_delivered": chat_delivered,
        "disagreement": disagreement,
        "missing_sections": sorted(expected - actual_chat),
        "extra_sections": sorted(actual_chat - expected),
        "stop_stage": stop_stage,
        "missing_candidate_reasons": missing_reasons,
    }



def _hma_followup(
    endpoint: str, text: str, applies: bool, expected: set[str],
) -> dict[str, Any]:
    request = Request(
        endpoint,
        json.dumps({
            "messages": [
                {"text": text},
                {"text": "Yes." if applies else "No.", "answers": {"hma_applicable": applies}},
            ],
        }).encode("utf-8"),
        {"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=15) as response:
            result = json.load(response)
    except HTTPError as exc:
        with exc:
            return {"error": f"http_{exc.code}", "expected_sections": sorted(expected)}
    except (URLError, TimeoutError) as exc:
        return {"error": type(exc).__name__, "expected_sections": sorted(expected)}

    actual = {p["id"] for p in result["provisions"]}
    return {
        "status": result["status"],
        "provisions": sorted(actual),
        "expected_sections": sorted(expected),
        "exact": actual == expected,
        "has_answer": isinstance(result["answer"], str) and bool(result["answer"]),
        "has_safety_message": bool(result.get("safety_message")),
        "question_ids": [q["id"] for q in result["questions"]],
    }


def _measure_hma_followups(
    endpoint: str, row: dict[str, Any], expected: set[str],
) -> dict[str, Any]:
    if not any(q.get("id") == "hma_applicable" for q in row["chat"]["questions"]):
        return {"hma_true": None, "hma_false": None}

    secular = {p for p in expected if not p.startswith("hma-")}
    positive = _hma_followup(endpoint, row["text"], True, expected)
    negative = _hma_followup(endpoint, row["text"], False, secular)
    if not expected:
        group = "empty_reference"
    elif secular == expected:
        group = "non_hma_reference"
    else:
        group = "mixed_reference" if secular else "hma_only_reference"
    negative["reference_group"] = group
    # Empty references have no independently labelled outcome under a changed Act.
    negative["expected_behavior_met"] = None
    if expected:
        expected_delivery = (
            negative.get("has_answer", False)
            if secular
            else negative.get("status") in {"needs_review", "urgent"} and not negative.get("has_answer")
        )
        negative["expected_behavior_met"] = (
            bool(negative.get("exact"))
            and expected_delivery
            and "hma_applicable" not in negative.get("question_ids", [])
            and (not row["chat"]["safety_message"] or negative.get("has_safety_message", False))
        )
    return {"hma_true": positive, "hma_false": negative}


# These named dispositions let the report distinguish known gate/label differences
# from generic missing candidates or other routing checks.
_FROZEN_LABEL_GATES = {
    "pwdva-20": {"pwdva_s20_gated_no_dv_or_s12_signal"},
    "pwdva-18": {"pwdva_18_gated_no_protection_ask"},
    "bnss-144": {"double_recovery_guard_claimant_unknown", "double_recovery_same_order"},
    "bns-316": {"v44_bns316_no_demand_made"},
}


def _audit_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    positive: Counter[str] = Counter()
    negative = {
        group: Counter(cases=0, expected_behavior_met=0, http_errors=0)
        for group in ("mixed_reference", "hma_only_reference", "non_hma_reference", "empty_reference")
    }
    gates: Counter[str] = Counter()
    gate_reasons: Counter[str] = Counter()
    stop_stages: Counter[str] = Counter()
    core_exact = chat_exact = written = exact_written = 0
    any_gate = only_gates = 0
    for row in rows:
        stop_stages[row["stop_stage"]] += 1
        core_exact += row["core_exact"]
        chat_exact += row["chat_exact"]
        written += row["chat"]["has_answer"]
        exact_written += row["chat_exact"] and row["chat"]["has_answer"]

        gated_sections = set()
        for section, reason in row["missing_candidate_reasons"].items():
            if not reason.startswith("routing_gated_out:"):
                continue
            codes = set(reason.split(":", 2)[2].split(","))
            matches = codes & _FROZEN_LABEL_GATES.get(section, set())
            if matches:
                gated_sections.add(section)
                gates[section] += 1
                gate_reasons.update(sorted(matches))
        if gated_sections:
            any_gate += 1
            only_gates += gated_sections == set(row["missing_sections"]) and not row["extra_sections"]

        answerable = bool(row["expected_sections"])
        positive["answerable_questions"] += answerable
        positive["answerable_turn1_delivered"] += answerable and row["chat_exact"] and row["chat"]["has_answer"]
        yes = row["turn2"]["hma_true"]
        no = row["turn2"]["hma_false"]
        if yes is None:
            yes = {**row["chat"], "exact": row["chat_exact"]}
        else:
            positive["hma_confirmation_questions"] += 1
            positive["http_errors"] += "error" in yes
            group = negative[no["reference_group"]]
            group["cases"] += 1
            group["http_errors"] += "error" in no
            group["expected_behavior_met"] += no["expected_behavior_met"] is True
        exact = bool(yes.get("exact"))
        has_answer = bool(yes.get("has_answer"))
        positive["exact_provision_set"] += exact
        positive["exact_with_assessment_or_urgent_status"] += exact and yes.get("status") in {"assessment", "urgent"}
        positive["answers_returned"] += has_answer
        positive["exact_with_answer"] += exact and has_answer
        positive["answerable_turn2_delivered"] += answerable and exact and has_answer

    positive.setdefault("hma_confirmation_questions", 0)
    positive.setdefault("http_errors", 0)
    return {
        "questions": len(rows),
        "core_exact": core_exact,
        "exact_provision_set": chat_exact,
        "answers_returned": written,
        "exact_with_answer": exact_written,
        "stop_stage_counts": dict(stop_stages),
        "frozen_label_gates": {
            "cases_with_any_gate_miss": any_gate,
            "cases_with_only_gate_misses_and_no_extra": only_gates,
            "missed_sections": dict(gates),
            "reason_codes": dict(gate_reasons),
        },
        "turn2_hma_true": dict(positive),
        "turn2_hma_false": {group: dict(counts) for group, counts in negative.items()},
    }

def _measure(
    endpoint: str,
    rows: list[Any],
    *,
    extractor_mode: str = "evidence",
    resolved_backend: str = "evidence",
    checkpoint: dict[str, Any] | None = None,
    git_head: str = "unknown",
    traces: list[dict[str, Any]] | None = None,
    measure_turn2: bool = False,
) -> dict[str, Any]:
    status_counts: Counter[str] = Counter()
    stop_stage_counts: Counter[str] = Counter()
    exact = status_exact = answers_returned = answer_exact = 0
    audit_rows: list[dict[str, Any]] = []
    tp = fp = fn = 0
    latencies = []
    for idx, row in enumerate(rows):
        if isinstance(row, dict):
            case = row
        else:
            text, reference = row
            case = {
                "suite": "custom",
                "id": f"case-{idx}",
                "text": text,
                "reference": set(reference),
                "lang": None,
                "cluster": None,
                "blocks": [],
            }
        request = Request(
            endpoint, json.dumps({"messages": [{"text": case["text"]}]}).encode("utf-8"),
            {"Content-Type": "application/json"},
        )
        start = perf_counter()
        try:
            with urlopen(request, timeout=15) as response:
                result = json.load(response)
        except HTTPError as exc:
            with exc:
                status_counts[f"http_{exc.code}"] += 1
            continue
        elapsed_ms = (perf_counter() - start) * 1000
        latencies.append(elapsed_ms)
        status_counts[result["status"]] += 1
        expected = set(case["reference"]) - v7_backtest.CUSTODY_COMPANIONS
        actual = {p["id"] for p in result["provisions"]}
        exact += actual == expected
        has_answer = isinstance(result["answer"], str) and bool(result["answer"])
        status_exact += actual == expected and result["status"] in {"assessment", "urgent"}
        answers_returned += has_answer
        answer_exact += actual == expected and has_answer
        tp += len(actual & expected)
        fp += len(actual - expected)
        fn += len(expected - actual)
        if traces is not None or measure_turn2:
            trace = build_case_trace(
                case,
                result,
                extractor_mode=extractor_mode,
                resolved_backend=resolved_backend,
                checkpoint=checkpoint,
                git_head=git_head,
                latency_ms=elapsed_ms,
            )
            stop_stage_counts[trace["stop_stage"]] += 1
            if measure_turn2:
                trace["turn2"] = _measure_hma_followups(endpoint, trace, expected)
                audit_rows.append(trace)
            if traces is not None:
                traces.append(trace)

    latencies.sort()
    summary: dict[str, Any] = {
        "questions": len(rows),
        "exact_provision_set": exact,
        "exact_with_assessment_or_urgent_status": status_exact,
        "answers_returned": answers_returned,
        "exact_with_answer": answer_exact,
        "micro_tp_fp_fn": [tp, fp, fn],
        "status_counts": dict(status_counts),
        "p50_ms": round(median(latencies), 2) if latencies else None,
        "p95_ms": round(latencies[(95 * len(latencies) - 1) // 100], 2) if latencies else None,
    }
    if measure_turn2:
        audit = _audit_summary(audit_rows)
        summary["core_exact"] = audit["core_exact"]
        summary["turn2_hma_true"] = audit["turn2_hma_true"]
        summary["turn2_hma_false"] = audit["turn2_hma_false"]
        summary["frozen_label_gates"] = audit["frozen_label_gates"]
        groups: dict[str, list[dict[str, Any]]] = {}
        for row in audit_rows:
            lang = row["detected_lang"] if row["suite"] == "brutal" else row["lang"]
            groups.setdefault(lang or "unknown", []).append(row)
        summary["by_language"] = {lang: _audit_summary(group) for lang, group in sorted(groups.items())}
    if traces is not None or measure_turn2:
        summary["stop_stage_counts"] = dict(stop_stage_counts)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--trace-out", type=Path)
    parser.add_argument(
        "--suites",
        nargs="+",
        help="Optional suite subset (validation, kaanoon, 16q, brutal).",
    )
    parser.add_argument("--mode", choices=("auto", "classifier", "evidence"), default="auto")
    parser.add_argument(
        "--measure-turn2", action="store_true",
        help="Replay both replies when HMA applicability is asked and report language and gate counts.",
    )
    args = parser.parse_args()
    selected: set[str] | None = None
    if args.suites:
        selected = {tok.strip() for item in args.suites for tok in item.split(",") if tok.strip()}
        valid = {"validation", "kaanoon", "16q", "brutal"}
        unknown = selected - valid
        if unknown:
            parser.error(f"unknown suite(s): {sorted(unknown)}")
    suites = _suite_cases(selected)
    resolved, ckpt_info = resolve_backend(args.mode)
    git_head = _git_head()
    traces: list[dict[str, Any]] | None = [] if args.trace_out else None
    with make_server(port=0, extractor_mode=args.mode, _resolved=(resolved, ckpt_info)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            endpoint = f"http://127.0.0.1:{server.server_port}/v1/assess"
            report = {
                name: _measure(
                    endpoint,
                    rows,
                    extractor_mode=args.mode,
                    resolved_backend=resolved,
                    checkpoint=ckpt_info,
                    git_head=git_head,
                    traces=traces,
                    measure_turn2=args.measure_turn2,
                )
                for name, rows in suites.items()
            }
        finally:
            server.shutdown()
            thread.join()
    output = json.dumps(report, indent=2) + "\n"
    print(output, end="")
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(output, encoding="utf-8")
    if args.trace_out and traces is not None:
        args.trace_out.parent.mkdir(parents=True, exist_ok=True)
        if args.trace_out.suffix.lower() == ".jsonl":
            args.trace_out.write_text(
                "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in traces),
                encoding="utf-8",
            )
        else:
            payload = {
                "metadata": {
                    "git_head": git_head,
                    "requested_mode": args.mode,
                    "resolved_backend": resolved,
                    "checkpoint": ckpt_info,
                    "custody_companions": sorted(v7_backtest.CUSTODY_COMPANIONS),
                    "total_cases": len(traces),
                },
                "summary": report,
                "traces": traces,
            }
            args.trace_out.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )


if __name__ == "__main__":
    main()

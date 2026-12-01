#!/usr/bin/env python3
"""Development-180 case scaffold (85% plan, section 3) — design-time only.

Validates and graph-compares the independent development set. It never runs a
trained model, never trains on the file, and never touches the blind release
set. See docs/dev-cases-180-protocol.md for the commissioning protocol.

Modes:
  --schema-example                print one template JSONL record
  --validate <dev180.jsonl>       schema check + quota + annotator-agreement report
  --compare-graph <dev180.jsonl>  run the CURRENT Stage-2 graph on the resolved
                                  annotations and compare against the resolved
                                  expected_sections; prints per-language and
                                  per-family exact counts, miss detail, and the
                                  ">=57/60 per language" gate verdict

Exit codes: 0 = ok / gate met, 1 = schema errors / gate missed, 2 = input problem.

Run from the repo root:  python3 scripts/dev_cases_scaffold.py --validate data/dev180/dev180.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

LANGS = ("en", "kn", "kn_roman")
FAMILIES = ("maintenance", "matrimonial", "custody", "dv_residence", "stridhan", "handoff")
PER_LANG = 60            # 60 cases per language
PER_FAMILY_PER_LANG = 12  # 12 per route family per language (5 families) + 10 handoff/OOS
GATE_PER_LANG = 57       # plan section 3 exit check: >=57/60 exact per language

SCHEMA_EXAMPLE = {
    "id": "DEV-EN-MAINT-001",
    "lang": "en",
    "route_family": "maintenance",
    "text": "My husband stopped giving me money six months ago. What can I do?",
    "source": {"kind": "collected", "note": "lay phrasing, kaanoon-style"},
    "annotations": {
        "a1": {
            "issues": {"maintenance": "requested"},
            "facts": {"money_fact": "supported", "in_scope": "supported"},
            "enums": {"claimant_sex": "F", "claimant_role": "spouse"},
            "expected_sections": ["bnss-144", "pwdva-20"],
            "forum": "Magistrate",
            "claimant": {"sex": "F", "role": "spouse"},
        },
        "a2": {
            "issues": {"maintenance": "requested"},
            "facts": {"money_fact": "supported", "in_scope": "supported"},
            "enums": {"claimant_sex": "F", "claimant_role": "spouse"},
            "expected_sections": ["bnss-144", "pwdva-20"],
            "forum": "Magistrate",
            "claimant": {"sex": "F", "role": "spouse"},
        },
        "resolved": {
            "issues": {"maintenance": "requested"},
            "facts": {"money_fact": "supported", "in_scope": "supported"},
            "enums": {"claimant_sex": "F", "claimant_role": "spouse"},
            "expected_sections": ["bnss-144", "pwdva-20"],
            "forum": "Magistrate",
            "review_notes": "reviewer confirmed against India Code BNSS s.144",
        },
    },
}


def _load(path: Path):
    if not path.is_file():
        print(f"input missing: {path} (the dev set is commissioned by humans; "
              "nothing is invented here)", file=sys.stderr)
        return None
    recs = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            recs.append(json.loads(line))
        except json.JSONDecodeError as exc:
            print(f"line {i}: bad JSON: {exc}", file=sys.stderr)
            return None
    return recs


def _check_record(r, idx) -> list[str]:
    errs = []
    if not isinstance(r.get("id"), str) or not r["id"]:
        errs.append(f"[{idx}] missing id")
    if r.get("lang") not in LANGS:
        errs.append(f"[{idx}] lang must be one of {LANGS}, got {r.get('lang')!r}")
    if r.get("route_family") not in FAMILIES:
        errs.append(f"[{idx}] route_family must be one of {FAMILIES}, got {r.get('route_family')!r}")
    if not isinstance(r.get("text"), str) or not r["text"].strip():
        errs.append(f"[{idx}] missing text")
    ann = r.get("annotations")
    if not isinstance(ann, dict) or not all(k in ann for k in ("a1", "a2", "resolved")):
        errs.append(f"[{idx}] annotations must contain a1, a2, resolved")
        return errs
    for who in ("a1", "a2", "resolved"):
        a = ann[who]
        if not isinstance(a, dict) or not isinstance(a.get("expected_sections"), list):
            errs.append(f"[{idx}] annotations.{who}.expected_sections must be a list")
        for k in ("issues", "facts", "enums"):
            if k in a and not isinstance(a[k], dict):
                errs.append(f"[{idx}] annotations.{who}.{k} must be an object")
    return errs


def cmd_validate(path: Path) -> int:
    recs = _load(path)
    if recs is None:
        return 2
    errs = []
    for i, r in enumerate(recs, 1):
        errs += _check_record(r, i)
    if errs:
        for e in errs:
            print(e, file=sys.stderr)
        return 1

    per_lang = Counter(r["lang"] for r in recs)
    per_lang_fam = Counter((r["lang"], r["route_family"]) for r in recs)
    print("== dev180 validate ==")
    print(f"records: {len(recs)}")
    print("per language:", {l: per_lang.get(l, 0) for l in LANGS},
          f"(target {PER_LANG} each)")
    short = [f"{l}/{f}: {per_lang_fam.get((l, f), 0)}/{PER_FAMILY_PER_LANG}"
             for l in LANGS for f in FAMILIES[:5]
             if per_lang_fam.get((l, f), 0) < PER_FAMILY_PER_LANG]
    print("quota shortfalls:", short if short else "none")

    # Annotator agreement: exact provision-set agreement + per-field agreement.
    exact_agree = field_total = field_agree = resolved_overrides = 0
    for r in recs:
        a1, a2, res = r["annotations"]["a1"], r["annotations"]["a2"], r["annotations"]["resolved"]
        if sorted(a1.get("expected_sections", [])) == sorted(a2.get("expected_sections", [])):
            exact_agree += 1
        if sorted(a1.get("expected_sections", [])) != sorted(res.get("expected_sections", [])):
            resolved_overrides += 1
        for k in ("issues", "facts"):
            keys = set(a1.get(k, {})) | set(a2.get(k, {}))
            for key in keys:
                field_total += 1
                if a1.get(k, {}).get(key) == a2.get(k, {}).get(key):
                    field_agree += 1
    n = len(recs)
    print(f"annotator exact-section agreement: {exact_agree}/{n} "
          f"({exact_agree / n:.1%})" if n else "no records")
    if field_total:
        print(f"annotator per-field agreement (issues/facts): {field_agree}/{field_total} "
              f"({field_agree / field_total:.1%})")
    print(f"reviewer-resolved deviations from a1: {resolved_overrides}/{n}")
    print("schema OK" if not errs else "schema ERRORS")
    return 0


def cmd_compare_graph(path: Path) -> int:
    recs = _load(path)
    if recs is None:
        return 2
    errs = []
    for i, r in enumerate(recs, 1):
        errs += _check_record(r, i)
    if errs:
        for e in errs:
            print(e, file=sys.stderr)
        return 1

    from src.laya_v7_graph import evaluate_stage2_v7
    from src.laya_v7_schema import IssueEvidence

    per_lang_exact = Counter()
    per_lang_n = Counter()
    per_fam_exact = Counter()
    per_fam_n = Counter()
    misses = []
    for r in recs:
        res = r["annotations"]["resolved"]
        issues = {k: IssueEvidence(issue=k, intent=v if v in
                                   ("requested", "incidental", "denied", "uncertain") else "uncertain",
                                   source="dev180_resolved", confidence=1.0)
                  for k, v in (res.get("issues") or {}).items()}
        facts = dict(res.get("facts") or {})
        for head, val in (res.get("enums") or {}).items():
            facts[head] = val
        denied = {k for k, ev in issues.items() if ev.intent == "denied"}
        facts["negated_issues"] = set(denied)
        facts["denied_issues"] = set(denied)
        dec = evaluate_stage2_v7(issues, facts, custody_vocab="v3_bundled")
        got = set(dec["kept_ids"])
        want = set(res.get("expected_sections") or [])
        per_lang_n[r["lang"]] += 1
        per_fam_n[(r["lang"], r["route_family"])] += 1
        if got == want:
            per_lang_exact[r["lang"]] += 1
            per_fam_exact[(r["lang"], r["route_family"])] += 1
        else:
            misses.append({
                "id": r["id"], "lang": r["lang"], "family": r["route_family"],
                "missing": sorted(want - got), "extra": sorted(got - want),
            })

    print("== dev180 graph compare (reviewed issues+facts -> current Stage 2) ==")
    gate_ok = True
    for l in LANGS:
        e, n = per_lang_exact.get(l, 0), per_lang_n.get(l, 0)
        ok = n > 0 and e >= GATE_PER_LANG
        gate_ok = gate_ok and ok
        print(f"  {l}: {e}/{n} exact (gate >= {GATE_PER_LANG}/{PER_LANG}: "
              f"{'PASS' if ok else 'FAIL'})")
    print("per family:")
    for l in LANGS:
        for f in FAMILIES:
            n = per_fam_n.get((l, f), 0)
            if n:
                print(f"  {l}/{f}: {per_fam_exact.get((l, f), 0)}/{n}")
    if misses:
        print(f"misses ({len(misses)}):")
        for m in misses[:25]:
            print(f"  {m['id']} [{m['lang']}/{m['family']}] "
                  f"missing={m['missing']} extra={m['extra']}")
    print("GATE:", "PASS" if gate_ok else "FAIL")
    return 0 if gate_ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--schema-example", action="store_true")
    ap.add_argument("--validate", type=Path)
    ap.add_argument("--compare-graph", type=Path, dest="compare_graph")
    args = ap.parse_args()
    if args.schema_example:
        print(json.dumps(SCHEMA_EXAMPLE, ensure_ascii=False, indent=2))
        return 0
    if args.validate:
        return cmd_validate(args.validate)
    if args.compare_graph:
        return cmd_compare_graph(args.compare_graph)
    ap.error("choose one of --schema-example, --validate, --compare-graph")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

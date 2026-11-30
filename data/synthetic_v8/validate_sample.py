"""Validate v8 sample records against data/synthetic_v8/schema_v8.json.

Two layers:
  1. JSON Schema validation (python `jsonschema` if importable, else a
     hand-rolled check of the required fields / enums / types in this file).
  2. Cross-field checks JSON Schema CANNOT express (referential integrity):
       - facts[].person_id references people[].person_id
       - facts[].proceeding_id (when non-null) references proceedings[]
       - what_they_want.proceeding_id (when non-null) references proceedings[]
       - span bounds: 0 <= span_start < span_end <= len(question_text);
         span_text (when present) == question_text[span_start:span_end]
       - expected_sections == exactly the section_ids with applies:true
       - at most ONE applies:false section_context entry per record
       - missing_from_graph entries: applies false, section_id null,
         note contains 'missing_from_graph', never in expected_sections
       - fact_key is in the schema enum (i.e. has a registered producer);
         PRODUCER_MISSING keys (succession_share, succession_will_validity,
         adoption_asked) are rejected by construction
       - in_scope true  => facts non-empty; in_scope false => expected [].

Also runs NEGATIVE tests (inline records that MUST fail): a record using
fact_key succession_share, and a record carrying a fabricated section id
for a missing-from-graph keyword.

Usage: python3 data/synthetic_v8/validate_sample.py
Exit 0 = all samples pass schema + cross-field checks AND both negative
tests fail as expected. Exit 1 otherwise.
"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA_PATH = HERE / "schema_v8.json"
SAMPLES_DIR = HERE / "samples"

# --- Layer 1: JSON Schema validation -------------------------------------
try:
    import jsonschema
    HAVE_JSONSCHEMA = True
except ImportError:  # fallback: hand-rolled structural check
    HAVE_JSONSCHEMA = False

REQUIRED_TOP = ["scenario_bundle_id", "scenario_family_id", "language",
                "question_text", "in_scope", "people", "proceedings",
                "section_context", "facts", "expected_sections",
                "what_they_want", "provenance"]
LANGUAGES = {"en", "kn", "kn_roman"}
SEXES = {"female", "male", "unknown"}
POLARITIES = {"positive", "negative", "uncertain"}
SOURCES = {"fact_bundle", "human_written"}


def hand_rolled_schema_check(rec):
    """Minimal structural check used only when `jsonschema` is unavailable."""
    errs = []
    for k in REQUIRED_TOP:
        if k not in rec:
            errs.append(f"missing required field: {k}")
    if errs:
        return errs
    if rec["language"] not in LANGUAGES:
        errs.append(f"bad language: {rec['language']!r}")
    if not isinstance(rec["question_text"], str) or not rec["question_text"]:
        errs.append("question_text must be a non-empty string")
    if not isinstance(rec["in_scope"], bool):
        errs.append("in_scope must be boolean")
    if not isinstance(rec["people"], list) or len(rec["people"]) < 1:
        errs.append("people must be a non-empty list")
    for p in rec.get("people", []):
        if "person_id" not in p or "role" not in p or "sex" not in p:
            errs.append(f"person missing required field: {p}")
        elif p["sex"] not in SEXES:
            errs.append(f"bad sex: {p['sex']!r}")
    if not isinstance(rec["proceedings"], list):
        errs.append("proceedings must be a list")
    if not isinstance(rec["section_context"], list) or len(rec["section_context"]) < 1:
        errs.append("section_context must be a non-empty list")
    for f in rec.get("facts", []):
        for k in ("fact_key", "person_id", "proceeding_id", "polarity"):
            if k not in f:
                errs.append(f"fact missing required field {k}: {f}")
        if f.get("polarity") not in POLARITIES:
            errs.append(f"bad polarity: {f.get('polarity')!r}")
    if rec.get("provenance", {}).get("source") not in SOURCES:
        errs.append("provenance.source must be fact_bundle or human_written")
    return errs


# --- Layer 2: cross-field checks JSON Schema cannot express --------------
def cross_field_checks(rec, schema):
    errs = []
    text = rec["question_text"]
    people = {p["person_id"] for p in rec["people"]}
    procs = {p["proceeding_id"] for p in rec["proceedings"]}
    for i, f in enumerate(rec["facts"]):
        tag = f"facts[{i}] ({f.get('fact_key')})"
        if f["person_id"] not in people:
            errs.append(f"{tag}: person_id {f['person_id']!r} not in people[]")
        pid = f["proceeding_id"]
        if pid is not None and pid not in procs:
            errs.append(f"{tag}: proceeding_id {pid!r} not in proceedings[]")
        ss, se = f.get("span_start"), f.get("span_end")
        if f["polarity"] in ("positive", "negative"):
            if not isinstance(ss, int) or not isinstance(se, int):
                errs.append(f"{tag}: polarity {f['polarity']} needs int spans")
            else:
                if not (0 <= ss < se <= len(text)):
                    errs.append(f"{tag}: span [{ss}, {se}) out of bounds "
                                f"(len={len(text)})")
                elif "span_text" in f and text[ss:se] != f["span_text"]:
                    errs.append(f"{tag}: span_text {f['span_text']!r} != "
                                f"text[{ss}:{se}] {text[ss:se]!r}")
        elif f["polarity"] == "uncertain":
            if ss is not None or se is not None:
                errs.append(f"{tag}: uncertain fact must have null spans")
    wtw = rec["what_they_want"]["proceeding_id"]
    if wtw is not None and wtw not in procs:
        errs.append(f"what_they_want.proceeding_id {wtw!r} not in proceedings[]")
    applies_true = sorted(e["section_id"] for e in rec["section_context"]
                          if e["applies"] and e.get("section_id"))
    if sorted(rec["expected_sections"]) != applies_true:
        errs.append("expected_sections "
                    f"{sorted(rec['expected_sections'])} != applies:true "
                    f"section_ids {applies_true}")
    n_rejected = sum(1 for e in rec["section_context"] if not e["applies"])
    if n_rejected > 1:
        errs.append(f"{n_rejected} applies:false entries (max 1)")
    for e in rec["section_context"]:
        if e.get("graph_status") == "missing_from_graph":
            if e["applies"] is not False:
                errs.append(f"missing entry {e['keyword_id']}: applies must be false")
            if e.get("section_id") is not None:
                errs.append(f"missing entry {e['keyword_id']}: section_id must "
                            f"be null, got {e.get('section_id')!r}")
            if "missing_from_graph" not in e.get("note", ""):
                errs.append(f"missing entry {e['keyword_id']}: note must "
                            "contain 'missing_from_graph'")
            if e.get("section_id") in rec["expected_sections"]:
                errs.append(f"missing entry {e['keyword_id']} in expected_sections")
        if e.get("section_id") is None and e.get("graph_status") != "missing_from_graph":
            errs.append(f"entry {e['keyword_id']}: null section_id without "
                        "graph_status missing_from_graph")
    if rec["in_scope"] and not rec["facts"]:
        errs.append("in_scope true but facts[] is empty")
    if not rec["in_scope"] and rec["expected_sections"]:
        errs.append("in_scope false but expected_sections is non-empty")
    return errs


def validate_record(rec, schema):
    errs = []
    if HAVE_JSONSCHEMA:
        v = jsonschema.Draft202012Validator(schema)
        errs += [f"schema: {e.message} (at {list(e.absolute_path)})"
                 for e in sorted(v.iter_errors(rec), key=lambda e: e.path)]
    else:
        errs += hand_rolled_schema_check(rec)
    errs += cross_field_checks(rec, schema)
    return errs


def main():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    registry = schema.get("fact_key_registry", {}).get("keys", {})
    n_missing = sum(1 for k in registry.values()
                    if k.get("producer_type") == "missing")
    print(f"schema: {SCHEMA_PATH}")
    print(f"jsonschema available: {HAVE_JSONSCHEMA}")
    print(f"fact_key_registry: {len(registry)} keys, "
          f"{n_missing} PRODUCER_MISSING")
    ok = True
    for path in sorted(SAMPLES_DIR.glob("sample_*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        errs = validate_record(rec, schema)
        status = "PASS" if not errs else "FAIL"
        print(f"{status}: {path.name} (lang={rec['language']}, "
              f"in_scope={rec['in_scope']}, facts={len(rec['facts'])}, "
              f"expected={rec['expected_sections']})")
        for e in errs:
            print(f"    - {e}")
        ok = ok and not errs
    # Negative tests: these records MUST fail validation.
    base = json.loads((SAMPLES_DIR / "sample_en.json").read_text(encoding="utf-8"))
    neg1 = copy.deepcopy(base)
    neg1["facts"][0]["fact_key"] = "succession_share"  # PRODUCER_MISSING
    neg2 = copy.deepcopy(base)
    neg2["section_context"].append({
        "keyword_id": "succession_intestate", "act": "Hindu Succession Act, 1956",
        "act_short": "HSA", "section": "8", "section_id": "hsa-8",
        "meaning": "Fabricated id test.", "conditions": ["x"],
        "applies": False, "graph_status": "missing_from_graph",
        "note": "missing_from_graph"})
    neg2["expected_sections"] = ["bnss-144"]
    for name, rec in [("succession_share fact_key", neg1),
                      ("fabricated section_id for missing keyword", neg2)]:
        errs = validate_record(rec, schema)
        if errs:
            print(f"PASS (correctly rejected): negative test '{name}' "
                  f"({len(errs)} error(s))")
        else:
            print(f"FAIL: negative test '{name}' was NOT rejected")
            ok = False
    print("ALL CHECKS PASSED" if ok else "VALIDATION FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

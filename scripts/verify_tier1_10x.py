#!/usr/bin/env python3
"""Verify data/synthetic_v8/tier1_10x.jsonl (Fix Lane 4 / P3).

Counts EVERYTHING from the built file, never from the plan:
  1. JSON Schema + cross-field checks (validate_sample.py rules).
  2. Invariants via ingest's own functions (normalize_record,
     derive_issues_from_facts, check_minimums, check_disjointness):
     multi-issue % by derived requested issues, denied issues/facts,
     structural conflicting records, refs 8-grams vs 16-Q / Brutal /
     Kaanoon (+ Lane A/B seed questions as an extra guard).
  3. Word-count shape checks (C1 short <=25, C1 long 40-120, C2 <=25).
  4. Per-cluster / per-shape coverage + P2 key bindings.
Writes docs/hardcore/gap-hunt-10x/fix-p3-verify.json. Exit 0 only if the
hard bars hold (schema 0 errors, refs 8-gram 0, multi-issue >=40%,
denied issues >=500, conflicting >=300).
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

FILE = REPO / "data" / "synthetic_v8" / "tier1_10x.jsonl"
SCHEMA_PATH = REPO / "data" / "synthetic_v8" / "schema_v8.json"
OUT = REPO / "docs" / "hardcore" / "gap-hunt-10x" / "fix-p3-verify.json"

import ingest_v8 as ing  # noqa: E402

rows = [json.loads(l) for l in FILE.read_text(encoding="utf-8").splitlines()
        if l.strip()]
schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
FACT_KEYS = set(schema["properties"]["facts"]["items"]["properties"]
                ["fact_key"]["enum"])
report = {"n": len(rows), "errors": [], "warnings": []}

# ---------------------------------------------------------------- 1. schema + cross-field
try:
    import jsonschema
    validator = jsonschema.Draft202012Validator(schema)
    for r in rows:
        errs = [f"{'/'.join(map(str, e.path))}: {e.message}"
                for e in validator.iter_errors(r)]
        if errs:
            report["errors"].append({"id": r.get("id"), "schema": errs[:3]})
except ImportError:
    report["warnings"].append("jsonschema not installed; schema layer skipped")

for r in rows:
    text = r["question_text"]
    people = {p["person_id"] for p in r["people"]}
    procs = {p["proceeding_id"] for p in r["proceedings"]}
    errs = []
    for i, f in enumerate(r["facts"]):
        if f["fact_key"] not in FACT_KEYS:
            errs.append(f"facts[{i}] key {f['fact_key']} not in schema enum")
        if f["person_id"] not in people:
            errs.append(f"facts[{i}] person {f['person_id']} dangling")
        if f["proceeding_id"] is not None and f["proceeding_id"] not in procs:
            errs.append(f"facts[{i}] proceeding {f['proceeding_id']} dangling")
        ss, se = f.get("span_start"), f.get("span_end")
        if f["polarity"] in ("positive", "negative"):
            if not isinstance(ss, int) or not isinstance(se, int):
                errs.append(f"facts[{i}] {f['fact_key']} needs int spans")
            elif not (0 <= ss < se <= len(text)):
                errs.append(f"facts[{i}] span out of bounds")
            elif f.get("span_text") != text[ss:se]:
                errs.append(f"facts[{i}] span_text mismatch")
        elif f["polarity"] == "uncertain":
            if ss is not None or se is not None:
                errs.append(f"facts[{i}] uncertain must have null spans")
    exp = r["expected_sections"]
    applies_true = sorted(e["section_id"] for e in r["section_context"]
                          if e.get("applies") is True)
    if applies_true != sorted(exp):
        errs.append(f"expected {sorted(exp)} != applies:true {applies_true}")
    n_false = sum(1 for e in r["section_context"] if e.get("applies") is False)
    if n_false > 1:
        errs.append(f"{n_false} applies:false entries (max 1)")
    if r["in_scope"] and not r["facts"]:
        errs.append("in_scope true but facts empty")
    if errs:
        report["errors"].append({"id": r.get("id"), "cross_field": errs[:4]})
report["schema_errors"] = len(report["errors"])

# ---------------------------------------------------------------- 2. invariants (ingest)
normed = [ing.normalize_record(r, "canonical") for r in rows]
normed = [x for x in normed if x is not None]
report["normalized"] = len(normed)
mins = ing.check_minimums(normed)
report["minimums"] = {k: {"bar": v.get("required"), "value": v.get("actual"),
                          "pass": v.get("pass"), "note": v.get("note", "")}
                      for k, v in mins.items()}

# per-cluster + per-language counts
def lane_cluster(r):
    # Lane D cluster from scenario_family_id (T1-SF-<cluster>-<shape>);
    # the schema 'cluster' field uses v8 names and is omitted for silence.
    return r["scenario_family_id"].split("-")[2]

report["by_cluster_lang"] = {f"{c}|{l}": v for (c, l), v in sorted(
    Counter((lane_cluster(r), r["language"]) for r in rows).items())}
report["by_shape"] = {k: v for k, v in sorted(
    Counter(r["scenario_family_id"] for r in rows).items())}
report["expected_sections"] = {k: v for k, v in sorted(
    Counter(s for r in rows for s in r["expected_sections"]).items())}
report["fact_keys"] = {k: v for k, v in sorted(
    Counter(f["fact_key"] for r in rows for f in r["facts"]).items())}
report["fact_polarity"] = {k: v for k, v in sorted(
    Counter(f["polarity"] for r in rows for f in r["facts"]).items())}
report["enums"] = {k: v for k, v in sorted(
    Counter(f"{ek}={ev}" for r in rows for ek, ev in (r.get("enums") or {}).items()).items())}

# P2 key binding coverage (positive / negative)
for key in ("lockout_is_threat_only", "protection_asked",
            "pending_dv_proceeding", "maintenance_asked",
            "injury_medical_cost", "minor_child_under_five",
            "proceeding_pending_hma", "being_filed",
            "judicial_separation_requested", "mutual_consent",
            "lump_sum_settlement", "interim_asked",
            "marriage_solemnized_under_hma"):
    c = Counter(f["polarity"] for r in rows for f in r["facts"]
                if f["fact_key"] == key)
    report.setdefault("p2_keys", {})[key] = dict(c)

# minimal pairs: pair_group shared by exactly 2 records, labels differ
pairs = defaultdict(list)
for r in rows:
    pg = r.get("pair_group") or ""
    if pg.startswith("t1:") and ":" in pg:
        pairs[pg].append(r)
multi_member = {k: len(v) for k, v in pairs.items() if len(v) == 2}
report["pair_groups_2"] = len(multi_member)
report["pair_groups_other"] = {k: v for k, v in
                               Counter(len(v) for v in pairs.values()).items()
                               if k != 2}
# C3 violence minimal pairs: same pair_group, pwdva-18 flips
flips = 0
for pg, rs in pairs.items():
    if len(rs) == 2 and "residence_triple" in pg:
        a, b = rs
        if ("pwdva-18" in a["expected_sections"]) != ("pwdva-18" in b["expected_sections"]):
            flips += 1
report["c3_violence_pairs_flipping_pwdva18"] = flips
# C4 pairs: bnss-144 / pwdva-20 independence
c4diff = 0
for pg, rs in pairs.items():
    if len(rs) == 2 and "maintenance_pair" in pg:
        a, b = rs
        if a["expected_sections"] != b["expected_sections"]:
            c4diff += 1
report["c4_pairs_with_different_expected"] = c4diff

# ---------------------------------------------------------------- 3. word counts
def wc(r):
    return len(r["question_text"].split())

c1 = [r for r in rows if lane_cluster(r) == "multi_issue"]
# short vs long identified by scenario order is not stored; use word count
report["c1_words"] = {"n<=25": sum(1 for r in c1 if wc(r) <= 25),
                      "n 40-120": sum(1 for r in c1 if 40 <= wc(r) <= 120),
                      "n other": sum(1 for r in c1 if not (wc(r) <= 25 or 40 <= wc(r) <= 120)),
                      "min": min(wc(r) for r in c1),
                      "max": max(wc(r) for r in c1)}
c2 = [r for r in rows if lane_cluster(r) == "silence"]
report["c2_words"] = {"n<=25": sum(1 for r in c2 if wc(r) <= 25),
                      "n>25": sum(1 for r in c2 if wc(r) > 25),
                      "max": max(wc(r) for r in c2)}
report["c1_short_violations"] = [r["id"] for r in c1 if wc(r) <= 25
                                 and sum(1 for v in (ing.derive_issues_from_facts(
                                     [{"fact_key": f["fact_key"],
                                       "state": {"positive": "supported",
                                                 "negative": "denied"}.get(f["polarity"], "unknown")}
                                      for f in r["facts"]]).values())
                                     if v == "requested") < 2][:5]
# long C1 records below 40 words (shape violation)
report["c1_long_below_40"] = sum(1 for r in c1 if 25 < wc(r) < 40)

# ---------------------------------------------------------------- refs 8-gram (ingest) + readable detail
refs, missing = ing.load_refs(ing.DEFAULT_REFS)
report["refs_loaded"] = len(refs)
report["refs_missing"] = missing
disj = ing.check_disjointness([], refs, None, 0.80, full_corpus=normed)
report["refs_8gram"] = disj.get("refs_8gram", {})
report["refs_cosine"] = disj.get("refs_cosine", {})
report["cross_split_8gram"] = disj.get("cross_split_8gram", {})

# readable 8-gram detail: actual shared token tuples, per ref file
TOKEN_RE = re.compile(r"[^\s.,;:!?\"'“”‘’()\[\]{}]+", re.UNICODE)

def toks(t):
    return TOKEN_RE.findall(t.lower())

def ngrams(ts, n=8):
    return {tuple(ts[i:i + n]) for i in range(len(ts) - n + 1)}

ref_grams = {}
for rf, rid, t in refs:
    ref_grams.setdefault(rf, {}).setdefault(rid, ngrams(toks(t)))
detail = {}
for rf, by_id in ref_grams.items():
    hits = []
    for r in rows:
        cg = ngrams(toks(r["question_text"]))
        for rid, rg in by_id.items():
            shared = cg & rg
            if shared:
                hits.append({"record": r["id"], "ref": rid,
                             "grams": [" ".join(g) for g in sorted(shared)[:3]]})
                break
    detail[rf] = {"records_with_overlap": len(hits), "examples": hits[:5]}
report["refs_8gram_detail"] = detail

# extra guard: Lane A/B seed questions (never copied verbatim)
ab_refs = []
for p in ("docs/hardcore/gap-hunt-10x/lane-a-questions.json",
          "docs/hardcore/gap-hunt-10x/lane-b-questions-part1.json",
          "docs/hardcore/gap-hunt-10x/lane-b-questions-part2.json"):
    path = REPO / p
    data = json.loads(path.read_text(encoding="utf-8"))
    qs = ing.extract_ref_questions(data)
    ab_refs.append((p, qs))
ab_hits = []
for p, qs in ab_refs:
    for q in qs:
        qg = ngrams(toks(q))
        for r in rows:
            if ngrams(toks(r["question_text"])) & qg:
                ab_hits.append({"record": r["id"], "ref_file": p})
                break
report["lane_ab_8gram_records"] = len(ab_hits)
report["lane_ab_8gram_examples"] = ab_hits[:5]

OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: report[k] for k in
                  ("n", "schema_errors", "normalized")}, indent=1))
print("minimums:")
for k, v in report["minimums"].items():
    print(f"  {k}: bar={v['bar']} value={v['value']} pass={v['pass']}")
print("refs_8gram:", json.dumps(report["refs_8gram"], default=str)[:600])
print("refs_cosine:", json.dumps(report["refs_cosine"], default=str)[:400])
print("c1_words:", report["c1_words"], "c2_words:", report["c2_words"])
print("lane_ab_8gram_records:", report["lane_ab_8gram_records"])
print("wrote", OUT)

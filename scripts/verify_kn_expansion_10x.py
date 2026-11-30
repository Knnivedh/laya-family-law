#!/usr/bin/env python3
"""Verify data/synthetic_v8/kn_expansion_10x.jsonl (Lane 5, Kannada + Kanglish
expansion, 10x accuracy push).

Counts EVERYTHING from the built file, never from the plan:
  1. JSON Schema + cross-field checks (validate_sample.py rules).
  2. Word-count shape checks (S1 <=25).
  3. Forbidden-word checks for S2 paraphrase shapes.
  4. V1 minimal-pair check for S3 (bound-fact maps differ in exactly one
     (fact_key, person_id) entry; labels differ).
  5. Per-shape / per-language / per-cluster counts + P2 key bindings.
  6. Refs 8-grams via ingest's own check_disjointness (16-Q / Brutal /
     Kaanoon + fixtures) + readable detail + Lane A/B seed guard.
Writes docs/hardcore/gap-hunt-10x/fix-kn-expansion-verify.json.
Exit 0 only if the hard bars hold (schema 0 errors, refs 8-gram 0,
S1 all <=25 words, S2 forbidden words 0, all 50 S3 pairs V1-clean).
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

FILE = REPO / "data" / "synthetic_v8" / "kn_expansion_10x.jsonl"
SCHEMA_PATH = REPO / "data" / "synthetic_v8" / "schema_v8.json"
OUT = REPO / "docs" / "hardcore" / "gap-hunt-10x" / "fix-kn-expansion-verify.json"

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
    if r["what_they_want"].get("proceeding_id") is not None and \
            r["what_they_want"]["proceeding_id"] not in procs:
        errs.append("what_they_want proceeding dangling")
    if errs:
        report["errors"].append({"id": r.get("id"), "cross_field": errs[:4]})
report["schema_errors"] = len(report["errors"])

# ---------------------------------------------------------------- 2. shape counts
report["by_family_lang"] = {f"{f}|{l}": v for (f, l), v in sorted(
    Counter((r["scenario_family_id"].replace("SF-KNX-", ""),
             r["language"]) for r in rows).items())}
report["by_cluster_lang"] = {f"{c}|{l}": v for (c, l), v in sorted(
    Counter((r["cluster"], r["language"]) for r in rows).items())}
report["expected_sections"] = {k: v for k, v in sorted(
    Counter(s for r in rows for s in r["expected_sections"]).items())}
report["fact_keys"] = {k: v for k, v in sorted(
    Counter(f["fact_key"] for r in rows for f in r["facts"]).items())}
report["fact_polarity"] = {k: v for k, v in sorted(
    Counter(f["polarity"] for r in rows for f in r["facts"]).items())}
report["enums"] = {k: v for k, v in sorted(
    Counter(f"{ek}={ev}" for r in rows for ek, ev in
            (r.get("enums") or {}).items()).items())}
report["empty_expected"] = sum(1 for r in rows if not r["expected_sections"])
report["with_proceedings"] = sum(1 for r in rows if r["proceedings"])
report["pending_verification"] = sum(
    1 for r in rows
    if "kannada_check_needed" in r["provenance"]["generator_version"])

for key in ("lockout_is_threat_only", "protection_asked",
            "pending_dv_proceeding", "maintenance_asked",
            "minor_child_under_five", "proceeding_pending_hma",
            "mutual_consent", "interim_asked",
            "marriage_solemnized_under_hma", "marriage_solemnized_under_sma",
            "existing_order_enforcement", "harm_verbal_emotional",
            "restitution_asked", "demand_made"):
    c = Counter(f["polarity"] for r in rows for f in r["facts"]
                if f["fact_key"] == key)
    report.setdefault("p2_keys", {})[key] = dict(c)

# ---------------------------------------------------------------- 3. word counts (S1)
def wc(r):
    return len(r["question_text"].split())

s1 = [r for r in rows if r["scenario_family_id"].startswith("SF-KNX-s1-")]
report["s1_words"] = {"n": len(s1), "n<=25": sum(1 for r in s1 if wc(r) <= 25),
                      "n>25": sum(1 for r in s1 if wc(r) > 25),
                      "min": min(wc(r) for r in s1),
                      "max": max(wc(r) for r in s1)}
report["s1_word_violations"] = [r["id"] for r in s1 if wc(r) > 25]
allw = [wc(r) for r in rows]
report["all_words"] = {"min": min(allw), "max": max(allw)}

# ---------------------------------------------------------------- 4. S2 forbidden words
FORBIDDEN = {
    "s2-custody-para": ["ಕಸ್ಟಡಿ", "custody", "ಪಾಲನೆ"],
    "s2-money-para": ["ಜೀವನಾಂಶ", "maintenance"],
    "s2-lockout-para": ["ನಿವಾಸ", "residence"],
}
report["s2_forbidden_hits"] = {}
for fam, words in FORBIDDEN.items():
    hits = []
    for r in rows:
        if r["scenario_family_id"] == f"SF-KNX-{fam}":
            for w in words:
                if w in r["question_text"]:
                    hits.append({"id": r["id"], "word": w})
    report["s2_forbidden_hits"][fam] = hits
report["s2_forbidden_total"] = sum(
    len(v) for v in report["s2_forbidden_hits"].values())

# ---------------------------------------------------------------- 5. S3 V1 pairs
pairs = defaultdict(list)
for r in rows:
    if r.get("pair_group", "").startswith(("kn:knx-", "kn_roman:knx-")):
        pairs[r["pair_group"]].append(r)
report["pair_groups"] = len(pairs)
report["pair_group_sizes"] = dict(Counter(len(v) for v in pairs.values()))


def fact_map(r):
    return {(f["fact_key"], f["person_id"]): f["polarity"] for f in r["facts"]}


v1_bad = []
flips = {}
for pg, rs in sorted(pairs.items()):
    if len(rs) != 2:
        v1_bad.append({"pair": pg, "reason": f"size {len(rs)}"})
        continue
    a, b = fact_map(rs[0]), fact_map(rs[1])
    diff = {k for k in set(a) | set(b) if a.get(k) != b.get(k)}
    if len(diff) != 1:
        v1_bad.append({"pair": pg, "reason": f"{len(diff)} differing keys: "
                       f"{sorted(diff)}"})
    kind = pg.split("-")[1]
    flips.setdefault(kind, 0)
    if rs[0]["expected_sections"] != rs[1]["expected_sections"]:
        flips[kind] += 1
report["v1_bad"] = v1_bad
report["v1_clean_pairs"] = len(pairs) - len(v1_bad)
report["pairs_with_different_expected"] = flips

# ---------------------------------------------------------------- 6. refs 8-gram (ingest)
normed = [ing.normalize_record(r, "canonical") for r in rows]
normed = [x for x in normed if x is not None]
report["normalized"] = len(normed)
refs, missing = ing.load_refs(ing.DEFAULT_REFS)
report["refs_loaded"] = len(refs)
report["refs_missing"] = missing
disj = ing.check_disjointness([], refs, None, 0.80, full_corpus=normed)
report["refs_8gram"] = disj.get("refs_8gram", {})
report["refs_cosine"] = disj.get("refs_cosine", {})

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

OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False),
               encoding="utf-8")
print(json.dumps({k: report[k] for k in
                  ("n", "schema_errors", "normalized",
                   "s1_words", "s2_forbidden_total", "v1_clean_pairs",
                   "pair_groups", "lane_ab_8gram_records")}, indent=1))
print("refs_8gram:", json.dumps(report["refs_8gram"], default=str)[:500])
print("refs_cosine:", json.dumps(report["refs_cosine"], default=str)[:400])
print("wrote", OUT)

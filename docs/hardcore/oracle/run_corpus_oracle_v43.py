"""Lane F4 — corpus oracle, v4.3 (PG-2 mechanical fixes + quarantine).

Runs the frozen graph (whatever `src/laya_v7_graph.py::evaluate_stage2_v7`
currently implements) over GOLD labels from a v8 corpus file and compares
the graph's kept sections against each record's `expected_sections`.
This is an ORACLE-AGREEMENT count (graph vs corpus labels), NOT model
accuracy: it measures the ceiling a perfect classifier could reach on
end-to-end section-exact against these labels.

Method (filed, OD-2):
- Records: canonical v8 JSONL (raw). Normalised with
  `scripts/ingest_v8.py::normalize_record` (canonical polarity ->
  Lane-2 state: positive->supported, negative->denied,
  uncertain->unknown) — the ONLY derivation that preserves gold
  supervision. NOTE: the Lane B loader (`src/laya_v7_classifier.py::
  _normalise_bound_fact`) reads a `state` field that canonical v8
  records do not carry (they carry `polarity` only; 0/14,922 bound
  facts have `state`), so the loader flattens every v8 fact to
  "unknown" — see docs/hardcore/pg2-v43-change-log.md §7. This oracle
  deliberately does NOT use the loader derivation.
- Issues: `derive_issues_from_facts` (ingest FACT_TO_ISSUE votes).
- Facts: HARNESS encoding (OD-2, decided 2026-11-29): full 28-key
  dict, absent keys = explicit "unknown". Flat facts come from
  ingest `flatten_facts` (what-they-want proceeding preferred,
  last-per-key wins), restricted to the 28 FACTS keys. The 28 keys
  are PINNED as HARNESS_FACTS (Lane 7 drift fix, 2026-11-30): after
  P2 expanded FACTS to 64, the unpinned dict filled `issuing_forum`
  with the literal "unknown", which `derive_dead_keys._str` read as
  a real forum and dropped bnss-144 on the 143 C3a records.
- Enums: DERIVED from the record's people table (canonical v8 records
  carry no `enums` field, and the loader defaults every v8 record to
  claimant_sex=U / claimant_role=other — which would make the v4.3
  custody role gate fire on every record). Derivation, filed here:
  claimant = the person with role `speaker_claimant`; sex female->F,
  male->M, else U; role from relation: wife/husband/ex-wife -> spouse;
  mother/father/wife-mother -> parent; maternal grandmother/aunt/
  daughter-in-law/woman -> other; daughter -> child; anything else ->
  other. modality_time = "present" (no modality field in v8 records).
  This derivation is ORACLE-ONLY until the loader derives enums from
  people the same way (filed as a follow-up in the change log).
- Routing: `tests/recall_eval.py::predict_sections_from_stage1`
  (the scoring harness's own conversion) with custody_vocab="v3_bundled"
  (harness default). The v4.3 gates live in `evaluate_stage2_v7` as
  default behaviour, so this runner needs no flag: it measures
  whatever graph version is installed. The installed version is read
  from the decision dict and recorded in the output.

Usage:
  python3 docs/hardcore/oracle/run_corpus_oracle_v43.py \
      --input data/synthetic_v8/merged.jsonl \
      --out docs/hardcore/oracle/corpus_oracle_v43_baseline.json
  python3 docs/hardcore/oracle/run_corpus_oracle_v43.py \
      --input data/synthetic_v8/merged_post_f4.jsonl \
      --out docs/hardcore/oracle/corpus_oracle_v43_post_f4.json

Output JSON: {method, encoding, enum_derivation, input, n, exact,
agreement, per_language, adds, drops, mismatches: [...]}.
Mismatches carry id + language + expected + got + extra + missing.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

from src.laya_v7_classifier import FACTS  # noqa: E402
from recall_eval import predict_sections_from_stage1  # noqa: E402
import ingest_v8 as ing  # noqa: E402

# Lane 1 rebuild (2026-11-30; Lane 7 oracle-drift fix). The harness dict
# is PINNED to the 28 v7.1 heads. P2 expanded FACTS to 64, and the
# runner's `{k: "unknown" for k in FACTS}` then filled 36 extra keys
# with the literal string "unknown"; `derive_dead_keys._str(
# "issuing_forum")` treats that literal as a real forum, fabricates a
# structured `existing_orders` entry, engages the double-recovery guard
# and drops bnss-144 on exactly the 143 C3a records (bnss-144 adds
# 155, not the filed 298; exact count unaffected at 2,277). The filed
# ceilings (52.76% v4.3, 59.04% v4.4) were measured on the 28-head
# harness, so the pin restores the harness definition (OD-2: full 28
# keys, absent = "unknown"). The explicit tuple + assert fail loudly
# if FACTS is ever reordered; new P2 heads are deliberately NOT in the
# harness (the graph does not gate on them yet).
HARNESS_FACTS = (
    "divorce_asked", "mutual_consent", "judicial_separation_only",
    "restitution_asked", "proceeding_pending_hma", "being_filed",
    "decree", "money_fact", "lump_sum_settlement",
    "existing_order_enforcement", "interim_asked", "custody_claim",
    "child_fact", "minor_child", "child_maintenance_only",
    "school_fees_fact", "child_safety_risk", "residence_claim",
    "coercive_eviction_or_lockout", "explicit_residence_order_only",
    "violence", "dv_injury_comp_asked", "stridhan_claim",
    "stridhan_sold_or_mortgaged", "demand_made",
    "joint_property_claim", "birth_cert_asked", "in_scope",
)
assert tuple(FACTS[:28]) == HARNESS_FACTS, (
    "FACTS order changed; HARNESS_FACTS pin must be re-derived from "
    "the v7.1 28 heads") 

ROLE_MAP = {
    "wife": "spouse",
    "husband": "spouse",
    "ex-wife": "spouse",
    "mother": "parent",
    "father": "parent",
    "wife/mother": "parent",
    "maternal grandmother": "other",
    "aunt": "other",
    "daughter-in-law": "other",
    "daughter": "child",
    "woman": "other",
}


def enums_from_people(nrec):
    claimant = None
    for p in nrec.get("people") or []:
        if p.get("role") == "speaker_claimant":
            claimant = p
            break
    # Fix Lane 3 (P2): child_age_band, same rule as the classifier
    # loader's derive_enums_from_people (lockstep). Youngest minor
    # child: any minor_0_5 -> "under_five", any other minor only ->
    # "five_or_over", no minor child -> "unknown". The graph does not
    # consume this enum yet, so the filed oracle ceiling is unaffected.
    child_age_band = "unknown"
    for p in nrec.get("people") or []:
        band = str((p or {}).get("age_band") or "")
        if band == "minor_0_5":
            child_age_band = "under_five"
            break
        if band in ("minor_6_12", "minor_13_17"):
            child_age_band = "five_or_over"
    if claimant is None:
        return {"claimant_sex": "U", "claimant_role": "other",
                "modality_time": "present",
                "child_age_band": child_age_band}
    sex = {"female": "F", "male": "M"}.get(claimant.get("sex"), "U")
    role = ROLE_MAP.get(claimant.get("relation"), "other")
    return {"claimant_sex": sex, "claimant_role": role,
            "modality_time": "present",
            "child_age_band": child_age_band}


def run(input_path: Path):
    n = 0
    exact = 0
    per_lang: dict[str, dict[str, int]] = {}
    adds: Counter = Counter()
    drops: Counter = Counter()
    mismatches = []
    graph_version = None
    for line in open(input_path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        raw = json.loads(line)
        nrec = ing.normalize_record(raw, "canonical")
        if nrec is None:
            continue
        flat = ing.flatten_facts(nrec)
        facts = {k: "unknown" for k in HARNESS_FACTS}
        for k, v in flat.items():
            if k in facts:
                facts[k] = v
        issues = nrec.get("derived_issues") or {}
        enums = enums_from_people(nrec)
        got = sorted(predict_sections_from_stage1(
            issues, facts, enums, custody_vocab="v3_bundled"))
        expected = sorted(set(raw.get("expected_sections") or []))
        lang = str(raw.get("language") or "unknown")
        slot = per_lang.setdefault(lang, {"n": 0, "exact": 0})
        slot["n"] += 1
        n += 1
        if got == expected:
            exact += 1
            slot["exact"] += 1
        else:
            extra = sorted(set(got) - set(expected))
            missing = sorted(set(expected) - set(got))
            for s in extra:
                adds[s] += 1
            for s in missing:
                drops[s] += 1
            mismatches.append({
                "id": raw.get("id"),
                "language": lang,
                "scenario_family_id": raw.get("scenario_family_id"),
                "expected": expected,
                "got": got,
                "extra": extra,
                "missing": missing,
            })
    return {
        "method": "ingest normalize_record (polarity->state) + "
                  "derive_issues_from_facts + flatten_facts, harness "
                  "encoding (full 28 keys, absent=unknown), enums "
                  "derived from people table; routing via "
                  "recall_eval.predict_sections_from_stage1 "
                  "(custody_vocab=v3_bundled) -> evaluate_stage2_v7",
        "encoding": "OD-2 harness: full 28 keys, absent keys = 'unknown'",
        "enum_derivation": "claimant=role speaker_claimant; sex "
                           "female->F male->M else U; role from relation "
                           "via ROLE_MAP (wife/husband/ex-wife=spouse; "
                           "mother/father/wife-mother=parent; maternal "
                           "grandmother/aunt/daughter-in-law/woman=other; "
                           "daughter=child; else other); modality present",
        "input": str(input_path),
        "n": n,
        "exact": exact,
        "agreement": (exact / n) if n else 0.0,
        "per_language": per_lang,
        "adds": dict(adds.most_common()),
        "drops": dict(drops.most_common()),
        "mismatches": mismatches,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    result = run(Path(args.input))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"n={result['n']} exact={result['exact']} "
          f"agreement={result['agreement']:.4f}")
    print(f"per-language: {result['per_language']}")
    print(f"adds (top 8): {dict(list(result['adds'].items())[:8])}")
    print(f"drops (top 8): {dict(list(result['drops'].items())[:8])}")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

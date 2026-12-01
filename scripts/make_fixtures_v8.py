#!/usr/bin/env python3
"""Regenerate tests/fixtures_v8/{v8,v71}_fixture.jsonl deterministically.

Those two files are referenced by tests/fixtures_v8/MANIFEST.json and
tests/test_v8_loader.py but were never committed to git (verified against the
full history: only MANIFEST.json ever existed under tests/fixtures_v8/). This
script rebuilds them byte-deterministically so a fresh clone passes the loader
tests. Record ids, per-record counts and the language mix follow MANIFEST.json
exactly; span offsets are computed mechanically with str.find(), as the
MANIFEST notes describe. After writing, the script re-loads both files through
src.laya_v7_classifier.load_corpus_jsonl and asserts every MANIFEST count.

Run from the repo root:  python3 scripts/make_fixtures_v8.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tests" / "fixtures_v8"
SAMPLES = ROOT / "data" / "synthetic_v8" / "samples"


def span(text: str, needle: str) -> dict:
    i = text.find(needle)
    assert i >= 0, f"span needle not found: {needle!r}"
    return {"text": needle, "start": i, "end": i + len(needle)}


def bound(fact_key, person_id, proceeding_id, polarity, sp, note):
    return {
        "fact_key": fact_key,
        "person_id": person_id,
        "proceeding_id": proceeding_id,
        "polarity": polarity,
        "note": note,
        "evidence_span": sp,
    }


def raw_span(sp, key, person_id, proceeding_id):
    return {
        "start": sp["start"], "end": sp["end"], "text": sp["text"],
        "key": key, "kind": "fact",
        "person_id": person_id, "proceeding_id": proceeding_id,
    }


def section_ctx(keyword_id, act, short, section, section_id, meaning, conditions, why):
    return {
        "keyword_id": keyword_id, "act": act, "act_short": short, "section": section,
        "section_id": section_id, "meaning": meaning, "conditions": conditions,
        "why_applies_here": why, "applies": True, "graph_status": "verified",
    }


def person(pid, role, relation, sex, age, notes):
    return {"person_id": pid, "role": role, "relation": relation,
            "sex": sex, "age_band": age, "notes": notes}


def provenance(seed):
    return {"source": "fixture", "generator_version": "make_fixtures_v8-1.0",
            "seed_scenario_id": seed, "text_mentions_act": False, "created": "2026-11-30"}


def build_div() -> dict:
    """LAYA8-DIV-0002 (en): 3 bound facts all on proceeding PR1, 1 section."""
    text = ("My husband started a divorce proceeding PR1 in court last year. "
            "I do not want a divorce. He stopped paying interim maintenance "
            "after PR1 began. What interim relief can I get in PR1?")
    sp_divorce = span(text, "I do not want a divorce")
    sp_being = span(text, "My husband started a divorce proceeding PR1 in court last year")
    sp_interim = span(text, "What interim relief can I get in PR1")
    want = {"proceeding_id": "PR1",
            "summary": "Interim maintenance while the PR1 divorce case is pending.",
            "relief": "interim maintenance"}
    return {
        "schema_version": "8.0",
        "id": "LAYA8-DIV-0002",
        "scenario_bundle_id": "SC-FIX-DIV-0002",
        "scenario_family_id": "SF-FIX-DIV-0002",
        "language": "en",
        "question_text": text,
        "in_scope": True,
        "people": [
            person("P1", "speaker_claimant", "wife", "female", "adult", "does not earn"),
            person("P2", "spouse", "husband", "male", "adult", "filed the PR1 divorce case"),
        ],
        "proceedings": [{"proceeding_id": "PR1", "kind": "divorce", "status": "pending"}],
        "section_context": [
            section_ctx("interim_maintenance", "Hindu Marriage Act, 1955", "HMA", "24", "hma-24",
                        "While a matrimonial proceeding is pending, either spouse can ask the court "
                        "for interim maintenance and litigation expenses.",
                        ["a matrimonial proceeding is pending", "the applicant needs support during it"],
                        "PR1 (divorce) is pending and P1 has no income; interim relief is asked inside PR1."),
        ],
        "facts": [
            bound("divorce_asked", "P1", "PR1", "negative", sp_divorce,
                  "P1 denies asking for divorce in PR1."),
            bound("being_filed", "P2", "PR1", "positive", sp_being,
                  "P2 started divorce proceeding PR1."),
            bound("interim_asked", "P1", "PR1", "positive", sp_interim,
                  "P1 asks for interim relief in PR1."),
        ],
        "spans": [
            raw_span(sp_divorce, "divorce_asked", "P1", "PR1"),
            raw_span(sp_being, "being_filed", "P2", "PR1"),
            raw_span(sp_interim, "interim_asked", "P1", "PR1"),
        ],
        "issues": {"maintenance": "requested", "divorce": "denied"},
        "enums": {"claimant_sex": "F", "claimant_role": "spouse",
                  "modality_time": "present", "claimant_person_id": "P1"},
        "expected_sections": ["hma-24"],
        "what_they_want": want,
        "scenario": {"what_they_want_proceeding_id": "PR1", "what_they_want": want},
        "provenance": provenance("SC-FIX-DIV-0002"),
        "cluster": "fixture_divorce_interim", "pair_group": "en:DIV-PR1-V0",
    }


def build_cust() -> dict:
    """LAYA8-CUST-0003 (kn): grandmother custody; text/people/context taken from
    the repo's own sample_kn.json so the Kannada script is byte-exact."""
    sample = json.loads((SAMPLES / "sample_kn.json").read_text(encoding="utf-8"))
    text = sample["question_text"]
    facts_raw = sample["facts"]
    assert [f["fact_key"] for f in facts_raw] == ["custody_claim", "minor_child"]
    facts, spans = [], []
    for f in facts_raw:
        sp = span(text, f["span_text"])
        # The sample offsets were themselves computed with str.find(); assert that.
        assert sp["start"] == f["span_start"] and sp["end"] == f["span_end"]
        facts.append(bound(f["fact_key"], f["person_id"], None, f["polarity"], sp, f["note"]))
        spans.append(raw_span(sp, f["fact_key"], f["person_id"], None))
    want = {"proceeding_id": None, "summary": "Grandson to stay with the grandmother.",
            "relief": "custody of grandson"}
    return {
        "schema_version": "8.0",
        "id": "LAYA8-CUST-0003",
        "scenario_bundle_id": "SC-FIX-CUST-0003",
        "scenario_family_id": "SF-FIX-CUST-0003",
        "language": "kn",
        "question_text": text,
        "in_scope": True,
        "people": sample["people"],
        "proceedings": [],
        "section_context": sample["section_context"],
        "facts": facts,
        "spans": spans,
        "issues": {"custody": "requested"},
        "enums": {"claimant_sex": "F", "claimant_role": "other",
                  "modality_time": "present", "claimant_person_id": "P1"},
        "expected_sections": ["gwa-1890", "welfare-principle"],
        "what_they_want": want,
        "scenario": {"what_they_want": want},
        "provenance": provenance("SC-FIX-CUST-0003"),
        "cluster": "fixture_custody_kn", "pair_group": "kn:CUST-V0",
    }


def build_maint() -> dict:
    """LAYA8-MAINT-0003 (kn_roman): 3 bound facts all on maintenance case PR1."""
    text = ("Nanna ganda nanage dudda koduvudilla. Naanu maintenance case PR1 "
            "hakidde, adaruu ippaga pending ide. Nanna demand maadide, "
            "interim maintenance bekagide.")
    sp_money = span(text, "dudda koduvudilla")
    sp_demand = span(text, "Nanna demand maadide")
    sp_interim = span(text, "interim maintenance bekagide")
    want = {"proceeding_id": "PR1",
            "summary": "Interim maintenance in my pending PR1 maintenance case.",
            "relief": "interim maintenance"}
    return {
        "schema_version": "8.0",
        "id": "LAYA8-MAINT-0003",
        "scenario_bundle_id": "SC-FIX-MAINT-0003",
        "scenario_family_id": "SF-FIX-MAINT-0003",
        "language": "kn_roman",
        "question_text": text,
        "in_scope": True,
        "people": [
            person("P1", "speaker_claimant", "wife", "female", "adult", "does not earn"),
            person("P2", "spouse", "husband", "male", "adult", "employed, stopped paying"),
        ],
        "proceedings": [{"proceeding_id": "PR1", "kind": "maintenance", "status": "pending"}],
        "section_context": [
            section_ctx("maintenance_monthly", "Bharatiya Nagarik Suraksha Sanhita, 2023", "BNSS",
                        "144", "bnss-144",
                        "A wife who cannot maintain herself can ask a Magistrate to order monthly "
                        "maintenance from her husband where he has sufficient means and has neglected "
                        "or refused to maintain her.",
                        ["claimant cannot maintain themselves", "respondent has sufficient means",
                         "respondent neglected or refused to maintain"],
                        "P2 stopped paying (money_fact) and a demand was made; no order exists yet."),
        ],
        "facts": [
            bound("money_fact", "P2", "PR1", "positive", sp_money, "P2 stopped paying P1."),
            bound("demand_made", "P1", "PR1", "positive", sp_demand, "P1 made a demand."),
            bound("interim_asked", "P1", "PR1", "positive", sp_interim, "P1 asks interim maintenance."),
        ],
        "spans": [
            raw_span(sp_money, "money_fact", "P2", "PR1"),
            raw_span(sp_demand, "demand_made", "P1", "PR1"),
            raw_span(sp_interim, "interim_asked", "P1", "PR1"),
        ],
        "issues": {"maintenance": "requested"},
        "enums": {"claimant_sex": "F", "claimant_role": "spouse",
                  "modality_time": "present", "claimant_person_id": "P1"},
        "expected_sections": ["bnss-144"],
        "what_they_want": want,
        "scenario": {"what_they_want_proceeding_id": "PR1", "what_they_want": want},
        "provenance": provenance("SC-FIX-MAINT-0003"),
        "cluster": "fixture_maint_knroman", "pair_group": "kn_roman:MAINT-PR1-V0",
    }


def build_v71() -> list[dict]:
    en_text = ("My husband has not paid maintenance for three months and I have "
               "no income. What can I do?")
    sp = span(en_text, "husband has not paid maintenance for three months")
    return [
        {
            "id": "FIX71-EN-0001", "lang": "en", "text": en_text,
            "issues": {"maintenance": "requested"},
            "facts": {"money_fact": "supported", "divorce_asked": "denied",
                      "proceeding_pending_hma": "denied"},
            "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present"},
            "spans": [{"start": sp["start"], "end": sp["end"], "text": sp["text"],
                       "key": "money_fact", "kind": "fact"}],
            "meta": {"cluster": "fixture_maint", "blocks": ["maintenance"], "split": "dev"},
        },
        {
            "id": "FIX71-KN-0001", "lang": "kn_roman",
            "text": "Nanna ganda nanna hesaralli stridhan koduvudilla mattu nanage "
                    "himse madthiddenu. Enu madbeku?",
            "issues": {"stridhan": "requested", "violence": "incidental"},
            "facts": {"stridhan_claim": "supported", "violence": "supported"},
            "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present"},
            "spans": [],
            "meta": {"cluster": "fixture_stridhan", "blocks": ["stridhan_violence"], "split": "dev"},
        },
    ]


def write_jsonl(path: Path, records: list[dict]) -> None:
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n"
    path.write_bytes(text.encode("utf-8"))  # byte-stable across Windows/Linux


def verify(manifest: dict) -> None:
    sys.path.insert(0, str(ROOT))
    from src.laya_v7_classifier import load_corpus_jsonl
    for fname, m in (("v8_fixture.jsonl", manifest["v8_fixture.jsonl"]),
                     ("v71_fixture.jsonl", manifest["v71_fixture.jsonl"])):
        _recs, rep = load_corpus_jsonl(OUT / fname)
        checks = {
            "records": rep["n_ok"], "facts": rep["n_facts_total"],
            "bound_facts": rep["n_bound_facts"],
            "bound_facts_with_proceeding": rep["n_bound_facts_with_proceeding"],
            "sections": rep["n_expected_sections"],
            "section_context": rep["n_section_context"],
            "people": rep["n_people"], "proceedings": rep["n_proceedings"],
        }
        for key, want in m.items():
            if key in ("per_record", "notes", "langs"):
                continue
            got = checks[key]
            assert got == want, f"{fname}: {key} manifest={want} actual={got}"
        assert rep["langs"] == m["langs"], f"{fname}: langs {rep['langs']} != {m['langs']}"
        print(f"  {fname}: all MANIFEST counts verified ({checks})")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((OUT / "MANIFEST.json").read_text(encoding="utf-8"))

    v8 = [build_div(), build_cust(), build_maint()]
    for r, pr in zip(v8, manifest["v8_fixture.jsonl"]["per_record"]):
        assert r["id"] == pr["id"], (r["id"], pr["id"])
        assert len(r["facts"]) == pr["facts"] == pr["bound_facts"]
        assert len(r["expected_sections"]) == pr["sections"]
    write_jsonl(OUT / "v8_fixture.jsonl", v8)
    print(f"wrote {OUT / 'v8_fixture.jsonl'} ({len(v8)} records)")

    v71 = build_v71()
    write_jsonl(OUT / "v71_fixture.jsonl", v71)
    print(f"wrote {OUT / 'v71_fixture.jsonl'} ({len(v71)} records)")

    print("verifying against tests/fixtures_v8/MANIFEST.json via load_corpus_jsonl:")
    verify(manifest)
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

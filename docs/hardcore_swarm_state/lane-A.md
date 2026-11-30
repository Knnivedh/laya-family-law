# Lane A — v8 JSON Schema — status

- **Lane:** A (schema)
- **Date:** 2026-11-29
- **Status:** DONE — schema written, validated, samples pass. No training, no pushes, no accuracy claims.
- **Branch:** graph-10x, HEAD b543919 (verified before writing). Nothing committed (coordinator merges).

## What I wrote

- `data/synthetic_v8/schema_v8.json` — JSON Schema (draft 2020-12) for ONE v8 training record, encoding the coordinator canonical shape from `docs/hardcore_swarm_state.md`:
  - Required top-level: `scenario_bundle_id`, `scenario_family_id` (Lane C grouping key), `language` (en|kn|kn_roman), `question_text` (non-empty), `in_scope` (boolean), `people[]` (`person_id` required, `role` string, `sex` female|male|unknown), `proceedings[]` (`proceeding_id` required, `type`/`status` strings), `section_context[]` (`keyword_id`, `act`, `section`, `meaning`, `conditions` string-or-array, `applies` boolean), `facts[]` (LIST of bound objects: `fact_key`, `person_id`, `proceeding_id`, `span_start` int ≥0, `span_end` int > span_start, `polarity` positive|negative|uncertain), `expected_sections[]`, `what_they_want` (object with `proceeding_id`, the proceeding Lane B's derivation resolves against), `provenance` (`source` fact_bundle|human_written — `template` forbidden by the enum — `generator_version`, `seed_scenario_id`).
  - Rules enforced in-schema: facts[] may be empty only when `in_scope` is false (and then `expected_sections` must be []); positive/negative facts must carry non-null int spans, uncertain facts must have null spans; `section_id` is required (non-null string) except for missing-from-graph entries, where it must be null.
  - Cross-field rules JSON Schema cannot express (referential integrity, span bounds/substring match, expected_sections == applies:true section ids, max one applies:false entry, missing-entry rules) are enforced by `data/synthetic_v8/validate_sample.py`.
  - `fact_key_registry` (top-level object in the schema file): 31 keys — the 28 v7.1 fact keys, each with producer `laya_v7_classifier.FACTS:<key>` (4-state classifier head, `src/laya_v7_classifier.py`) and consumer graph Stage 2 `evaluate_stage2_v7` via Lane B's bound→flat derivation; plus 3 PRODUCER_MISSING keys (below). The schema `fact_key` enum contains only the 28 registered keys, so a record using an unregistered key fails validation by construction.
  - `keyword_registry`: 36 keyword_ids, each mapped to a Lane 1 entry number, graph section ids and graph status. Lane 2's 18 slugs are adopted as canonical; the other 18 slugs are Lane-A-defined for Lane 1 keywords with no Lane 2 slug.
  - `missing_keywords`: the 6 verified-missing Lane 1 keywords (M1–M6), 9 keyword_id rows (M1 has 3: succession_intestate / succession_daughter_share / succession_will).
- `data/synthetic_v8/validate_sample.py` — validator: JSON Schema via `jsonschema` (4.10.3, available) with a hand-rolled structural fallback, plus all cross-field checks above, plus 2 negative tests.
- `data/synthetic_v8/build_samples.py` — builds the samples with span offsets computed by `str.find()`, never hand-written (plan §2.2.3: Lane 2 offsets were 0/79 exact).
- `data/synthetic_v8/samples/` — 4 samples: `sample_en.json` (bnss-144 maintenance), `sample_kn.json` (gwa-1890 + welfare-principle custody), `sample_kn_roman.json` (hma-24 interim, bound to PR1), `sample_oos_en.json` (out-of-scope succession record: in_scope false, facts [], expected [], section_context applies:false with `missing_from_graph` note, section_id null).

## Validation result

- `python3 -m json.tool data/synthetic_v8/schema_v8.json` — parses OK.
- Schema document itself is valid JSON Schema draft 2020-12 (`Draft202012Validator.check_schema` passes).
- `python3 data/synthetic_v8/validate_sample.py` — **ALL CHECKS PASSED** (exit 0): all 4 samples PASS schema + cross-field checks; both negative tests correctly rejected (record using `succession_share` as fact_key; record with fabricated section id `hsa-8` for a missing keyword).
- Consistency checks: keyword_id enum (36) == keyword_registry (36); fact_key enum (28) == registered producers (28).

## Keys / keywords I could NOT register a producer for

- **Fact keys (PRODUCER_MISSING — do not generate records using them):**
  - `succession_share` — required by Lane 2 F8-E2 / plan C-05. F8 generation deferred or `[]` + applies:false until registered.
  - `succession_will_validity` — required by Lane 2 F8-E3 (will-validity dispute, conflicting state); F8-E3 as written stretches `money_fact` for this.
  - `adoption_asked` — required by Lane 2 F7 (adoption request); no v7.1 key expresses "wants to adopt" (F7-E1/E2 carry only child_fact/minor_child). Needs the HAMA-vs-JJ/CARA route decision (plan C-06) as well.
- **Keywords (6 verified-missing, representable but flagged):** M1 succession (Hindu Succession Act), M2 HAMA adoption ss.6–12, M3 Family Courts Act ss.3/7/8, M4 BNSS s.531 / BNS s.358 transition, M5 BNS s.85 + Dowry Prohibition Act, M6 PWDVA s.3 definition. Representation rule enforced in-schema: `applies:false`, `graph_status: missing_from_graph`, `section_id: null`, `note` containing the literal string `missing_from_graph`; never in `expected_sections[]`. The `section` field still carries the real statutory citation (e.g. "3" for PWDVA s.3) — a citation, not a fabricated graph id.
- 6 of the 28 registered fact keys have no Lane 2 worked-example usage (`judicial_separation_only`, `existing_order_enforcement`, `school_fees_fact`, `explicit_residence_order_only`, `birth_cert_asked`, `in_scope`) — heads exist in code, no example exercises them.
- Per-key graph consumption (whether Stage 2 actually reads each flat fact key) is NOT verified here; that is Lane H's oracle check. The registry's consumer is the graph input contract, not a verified read.

## What I need from other lanes / open items for the coordinator

1. **PG-1 C-04 (coordinator decision):** `keyword_id` mapping. I adopted Lane 2's 18 slugs as canonical and defined 18 more for the remaining Lane 1 keywords. If the coordinator picks a different mapping, the enum + registry need a remap and a schema-version bump.
2. **PG-1 C-05 (legal reviewer + Lane B):** register producers for `succession_share`, `succession_will_validity`, `adoption_asked`, or file a written deferral of F7/F8 generation. Until then, F7/F8 records are `[]` + applies:false only.
3. **Lane B:** the bound→flat derivation function does not exist yet (plan §2.2.1) — the registry names it as the consumer path, but nothing can feed the graph until Lane B lands it. Also: confirm whether bound `in_scope` facts are still emitted or whether the top-level `in_scope` boolean supersedes them.
4. **Divergence recorded, not hidden:** this schema encodes the coordinator canonical shape, which differs from Lane 2 §1.8's fuller skeleton (Lane 2 also carries `id`, `lang`, `text`, `scenario`, `issues`, `enums`, `spans`, `meta`). I tolerated optional `id` / `schema_version` only. Lane B (loader) and Lane D (generator) must reconcile the Lane 2 skeleton against this schema — do not silently emit Lane 2-shaped records and expect them to validate.
5. **Lane D:** generator prompt must be barred from emitting span offsets (plan C-03) — offsets are computed mechanically at ingest from `question_text` (see `build_samples.py` for the pattern).
6. **Lane E:** ingest should reuse `validate_sample.py`'s cross-field checks (referential integrity, expected==applies:true, ≤1 rejected entry, missing-entry rules) — JSON Schema alone does not enforce them.
7. No accuracy numbers are claimed in this lane. No Kaggle/GitHub action taken. No sealed files opened.

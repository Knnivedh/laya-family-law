# Lane B — Loader fix + bound→flat derivation + unit test — STATUS

- **Lane:** B (loader)
- **Date:** 2026-11-29
- **Status:** DONE (PG-1 items 1–2). View B (item 3) NOT implemented — see below.
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `b543919`.
- **Nothing committed** (per instructions — files left in the working tree for the coordinator to merge). No Kaggle/GitHub push. No sealed material opened. No accuracy number claimed anywhere in this file.

## Files changed (only these)

| File | Change |
|---|---|
| `src/laya_v7_classifier.py` | v8 loader + derivation functions (see below) |
| `scripts/train_v71_classifier.py` | `--check-data-only` now prints per-file v8 counts |
| `tests/test_v8_loader.py` | NEW — 5 unit tests (unittest; pytest is not installed on this VM, so the task's "or unittest" branch was used) |
| `tests/fixtures_v8/v8_fixture.jsonl` | NEW — 3 v8 records, one per language (EN = Lane 2 F3-E2, KN = F2-E3, kn_roman = F1-E3) |
| `tests/fixtures_v8/v71_fixture.jsonl` | NEW — 2 v7.1-shaped records |
| `tests/fixtures_v8/MANIFEST.json` | NEW — expected per-file counts for the fixtures |

NOT touched by this lane: `scripts/smoke_backbones.py` shows as modified in `git status`, but that is Lane C's concurrent work, not mine — I did not open or edit it.

## What was fixed (Lane 4 §3.1 L3-1, all three failures)

1. **`facts` as a list no longer crashes.** `load_corpus_jsonl` now branches on the shape: dict → the old v7.1 path (unchanged); list → the v8 path, which normalises each bound object via `_normalise_bound_fact`. No `.items()` is ever called on a list.
2. **Span `person_id`/`proceeding_id` RETAINED.** Normalised spans now carry `person_id`, `proceeding_id`, `subject_id`, `about_id` (None on v7.1 spans, never invented). `bind_evidence` also propagates a span's own `person_id`/`proceeding_id` into its `binding` dict when present, instead of only the record-level enum guess.
3. **`section_context` / `expected_sections` READ.** Every normalised record now carries `section_context` (verbatim list), `expected_sections` (sorted, deduped), plus `scenario`, `people`, `proceedings`, `facts_bound` (every bound fact object, binding ids retained), and `claimant_person_id`. The loader report gains per-file counts: `n_v8_records`, `n_v71_records`, `n_facts_total`, `n_bound_facts`, `n_bound_facts_with_proceeding`, `n_expected_sections`, `n_section_context`, `n_people`, `n_proceedings`, `malformed_facts`, `schema_versions`.
4. **Derivation function implemented** in the pipeline (`src/laya_v7_classifier.py`):
   - `derive_flat_facts(record)` → `{fact_key: state}` (28 heads, missing → `"unknown"`).
   - `derive_flat_facts_with_provenance(record)` → `(flat, provenance)`; provenance maps each key to `{"state", "rule", "fact"}` (the chosen bound object).
   - Rule (Lane 2 §1.3), per key: (1) prefer the fact whose `proceeding_id` matches the proceeding named in `scenario.what_they_want`; (2) else the fact bound to the most recent proceeding; (3) else a fact with `proceeding_id` None; (4) else first in list order. "Named" is detected by: explicit `what_they_want_proceeding_id` field, an explicit `PRn` token in the text, or a kind-word match (`divorce`, `maintenance`, …) against the proceedings' `kind`. "Most recent" = **last entry of `proceedings`** (documented assumption — the v8 schema carries no filing-date field; if a date field is added later, `_most_recent_proceeding_id` is the one place to change).
   - Non-chosen bound facts are NOT discarded: `facts_bound` keeps them all, so same-key/different-proceeding facts never collapse. The flat dict is the rule-resolved view the 28 heads train on; `facts_bound` is the lossless view.
   - Accepts both a raw v8 record and a normalised record; a v7.1 dict passes through (aliases canonicalised, missing keys → `"unknown"`).
   - Tolerance note: the loader also accepts the shared-state shorthand spellings (`question_text` for `text`, `language` for `lang`, `person_id` for `subject_id`, `span_start`/`span_end` for `evidence_span` offsets) so both spellings load. Lane 2 remains the canonical shape; see "Needs from other lanes".

## Test results

Command: `python3 -m unittest discover -s tests -p "test_v8_loader.py" -v` (pytest is not installed on this VM: `ModuleNotFoundError: No module named 'pytest'` — unittest used per the task's fallback).

```
test_a_loader_accepts_v8_fixture ... ok
test_b_loader_still_accepts_v71_fixture ... ok
test_c_derivation_f3e2_no_collapse ... ok
test_c_derivation_two_proceedings_same_key ... ok
test_d_check_data_only_exits_0_with_manifest_counts ... ok
----------------------------------------------------------------------
Ran 5 tests in 0.110s
OK
```

What each test proves:
- (a) v8 fixture loads: 3 records, langs en/kn/kn_roman, 8 bound facts (6 with a proceeding), 4 expected sections, 4 section-context entries; spans keep P1/PR1 binding; all fixture span/evidence offsets are exact substrings of their record's text (asserted in-test).
- (b) v7.1 fixture loads exactly as before: flat fact values identical to the input dict, `facts_bound == []`, `expected_sections == []`, `section_context == []`, `claimant_person_id is None`, span binding stays None, `meta.blocks` preserved.
- (c) F3-E2: flat `divorce_asked == "denied"`, `being_filed == "supported"`, `interim_asked == "supported"`; provenance rule is `named_proceeding`; `facts_bound` retains both bound facts distinct by `subject_id`/`proceeding_id`. Plus a synthetic same-key/two-proceeding case: named-proceeding branch (explicit `PR2` token), most-recent branch (unnamed → last proceeding), list-order sensitivity (swapped proceedings flip the result), and kind-word naming (`divorce` in `what_they_want` picks the divorce proceeding's fact).
- (d) `--check-data-only` subprocess exits 0 and its per-file lines match `MANIFEST.json`.

Regression checks (also run, all green):
- `--check-data-only` on the real v7.1 corpus still exits 0 with the known counts: `train=7500 val=500` (unchanged from Lane 4's run).
- `encode_labels()` runs on all 3 v8 records (11 issue + 28 fact labels) and on the v7.1 fixture — the new record keys do not break downstream consumers (all consumers read only `issues`/`facts`/`enums`/`spans`/`clauses`).
- Existing loader-dependent test still passes: `python3 -m unittest discover -s tests -p "test_balanced_grouped_corpus.py" -v` → 1 test OK.

## --check-data-only output

V8 fixture (command: `python3 scripts/train_v71_classifier.py --train-file tests/fixtures_v8/v8_fixture.jsonl --val-file tests/fixtures_v8/v8_fixture.jsonl --check-data-only`):

```
train: records=3 facts=8 bound_facts=8 bound_facts_with_proceeding=6 sections=4 section_context=4 (v8=3 v7.1=0)
val: records=3 facts=8 bound_facts=8 bound_facts_with_proceeding=6 sections=4 section_context=4 (v8=3 v7.1=0)
OK: train=3 val=3 (torch NOT needed for this mode).
```

Counts match `tests/fixtures_v8/MANIFEST.json` exactly (records 3, facts 8, bound_facts 8, bound_facts_with_proceeding 6, sections 4, section_context 4, people 7, proceedings 2; per-record 3/2/3 facts, 1/2/1 sections). Exit code 0.

v7.1 regression (same command on `data/synthetic_v7_1/train.jsonl` + `validation.jsonl`):

```
train: records=7500 facts=210000 bound_facts=0 bound_facts_with_proceeding=0 sections=0 section_context=0 (v8=0 v7.1=7500)
val: records=500 facts=14000 bound_facts=0 bound_facts_with_proceeding=0 sections=0 section_context=0 (v8=0 v7.1=500)
OK: train=7500 val=500 (torch NOT needed for this mode).
```

("facts=210000" on v7.1 = 7,500 records × 28 flat dict entries — the count definition for dict-shaped facts, documented in the manifest notes.)

Fixture offsets: all span/evidence offsets in both fixture files were computed mechanically with `str.find()` by the generator script (`/tmp/gen_v8_fixtures.py`, not part of the repo) and re-asserted in-test — never hand-written. (The generator's own assert caught one hand-counted v7.1 offset that was wrong; it was corrected to the computed value. This is the same failure Lane 4 measured at 0/79 on Lane 2's hand-written offsets.)

## View B status — NOT IMPLEMENTED IN THIS PASS (explicit, not dropped)

The View B section head — multi-label prediction over the 83 sections with its own auxiliary loss (Lane 2 §1.4) — **cannot be implemented in this pass and was not implemented**. It needs: the 83-section vocab (from the graph file), a new model head in `build_model()` (`src/laya_v7_classifier.py`), an auxiliary loss term + loss-weight wiring in `scripts/train_v71_classifier.py`, and a training signal decision (View B is a second pass over the same records with the section gloss appended — the gloss construction and the View A/B batching do not exist anywhere yet). Doing any of that half-way inside a loader lane would have produced an untested head that silently trains on nothing. **The coordinator should file the formal deferral decision per PG-1 item 3** (consequence, as the plan states: the concept-grounding supervision is lost; View A alone is then the whole training signal).

What IS in place for View B: the loader reads and retains `section_context` and `expected_sections` on every normalised record, so the supervision View B needs is available at the integration point. No head, loss, or gloss code exists yet.

## Needs from other lanes / coordinator

1. **Coordinator — View B deferral decision (PG-1 item 3).** See above. Formal written deferral, with the consequence recorded, before the Kaggle push.
2. **Lane A (schema) — confirm canonical field spellings.** `docs/hardcore_swarm_state.md`'s "canonical v8 record shape" summary uses different names from Lane 2 (`language`/`question_text`/`person_id`/`span_start`/`span_end` vs Lane 2's `lang`/`text`/`subject_id`/`evidence_span`). The loader accepts both; the schema should pick one so the tolerance can be tightened. Also: should `what_they_want_proceeding_id` (structured override for the derivation rule) become a real schema field, or stay a loader-only tolerance?
3. **Lane A (schema) — confirm the "most recent proceeding" assumption.** The derivation defines "most recent" as last in the `proceedings` list because v8 has no date field. If proceedings will not reliably be in filing order, the schema needs a date/order field and `_most_recent_proceeding_id` changes.
4. **Lane E (ingest) — span offsets must be computed mechanically.** The fixture generator pattern (`text.find(span_text)`, reject on miss) is the working example; ingest should validate offsets the same way and never trust generator-emitted offsets (Lane 4: 0/79 exact on hand-written ones).
5. **Lane C (smoke) — confirm Part (b) on a v8 file.** The loader side is done; the grouping rewrite is Lane C's. Note `scripts/smoke_backbones.py` already shows uncommitted changes in this tree — I have not touched it, so any merge must take Lane C's version, not mine.
6. **Coordinator — F3-E2 wording note.** The task brief calls F3-E2 a "two-proceeding case", but Lane 2's F3-E2 has ONE proceeding (PR1) with two facts of different subjects/polarities. The test covers both readings: the F3-E2 record itself (no collapse across subject/polarity) AND a synthetic genuine two-proceeding same-key case (named vs most-recent branches). No action needed unless the coordinator wants the fixture record itself to carry two proceedings.

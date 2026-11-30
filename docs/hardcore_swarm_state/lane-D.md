# Lane D — status (generator prompt + scenario bundles)

- **Lane:** D
- **Date:** 2026-11-29
- **Branch:** graph-10x, HEAD b543919. No commits made (coordinator merges).
- **Status:** DONE — all deliverables filed, all acceptance checks green (0 failures).
- **No sealed material opened.** No accuracy claimed anywhere.

## Deliverables

| File | What it is |
|---|---|
| `docs/hardcore/prompts/generator_v8.1.md` | Generator prompt v8.1: bundle → narrative, per language (EN/KN/Kanglish), 40% ban-list rotation, layman-register rules, offsets never emitted, 3 worked prompt examples (EN/KN/Kanglish from real keyword entries), keyword-id map, rejection rules |
| `data/synthetic_v8/scenario_bundles/residence_lockout.jsonl` | 180 bundles |
| `data/synthetic_v8/scenario_bundles/joint_property_stridhan.jsonl` | 140 bundles |
| `data/synthetic_v8/scenario_bundles/custody.jsonl` | 150 bundles |
| `data/synthetic_v8/scenario_bundles/divorce_ancillary.jsonl` | 200 bundles |
| `data/synthetic_v8/scenario_bundles/maintenance.jsonl` | 140 bundles |
| `data/synthetic_v8/scenario_bundles/dense_multi_issue.jsonl` | 120 bundles |
| `data/synthetic_v8/scenario_bundles/scope_negation.jsonl` | 120 bundles |
| `data/synthetic_v8/worked_examples.jsonl` | 24 full v8 records (Lane 2 F1–F8), all offsets recomputed mechanically |
| `data/synthetic_v8/check_spans.py` | Span + structure checker (run: `python3 check_spans.py --bundles --worked`) |

## Bundle counts per cluster / language

| Cluster | Bundles | EN | KN | Kanglish | Empty-expected |
|---|---|---|---|---|---|
| residence_lockout | 180 | 63 | 63 | 54 | 0 |
| joint_property_stridhan | 140 | 49 | 49 | 42 | 10 |
| custody | 150 | 56 | 52 | 42 | 0 |
| divorce_ancillary | 200 | 70 | 70 | 60 | 0 |
| maintenance | 140 | 49 | 49 | 42 | 0 |
| dense_multi_issue | 120 | 42 | 42 | 36 | 0 |
| scope_negation | 120 | 42 | 42 | 36 | 20 |
| **TOTAL** | **1,050** | **371 (35.3%)** | **367 (35.0%)** | **312 (29.7%)** | **30** |

- Language split matches the plan target (~35% EN / 35% KN / 30% Kanglish) in
  every cluster.
- **Yield model:** ~6 narratives per bundle → ~6,300 narrative capacity vs the
  ~4,800 target. Per-cluster yield at 6/bundle vs plan §5.1 targets:
  residence 1,080 vs 1,100; stridhan 840 vs 850; custody 900 vs 750;
  divorce 1,200 vs 600; maintenance 840 vs 400; multi-issue 720 vs 550;
  scope/negation 720 vs 500. Residence/stridhan are ~2% under target at 6/bundle
  and clear it at ~6.2/bundle; all other clusters are over target. Lanes F/G
  should confirm their per-bundle paraphrase yield against these numbers.
- Every bundle passed validation: `section_context` + `expected_sections` fixed,
  3–5 active facts + 1 distractor fact, all person/proceeding ids resolve,
  `expected_sections` == applies:true context ids (sorted/deduped), no
  hypothetical fact marked `supported`, no missing entry with `applies: true`.
- **Coverage:** 59 distinct section ids appear in `expected_sections`
  (audit: 0 ids outside Lane 1's list — no fabricated section id anywhere).
  All 6 missing keywords (M1–M6) appear as `applies: false` +
  `missing_from_graph: true` entries with `section_id: null` (never fabricated):
  M1 succession ×10, M2 HAMA adoption ×20, M3 Family Courts Act ×10,
  M4 transition ×2, M5 cruelty/dowry ×30, M6 PWDVA s.3 ×20.
- Minimal pairs: `pair_group` links pair families (e.g. lockout actor
  husband vs in-law, violence vs no-violence lockout, bnss-144 vs pwdva-20,
  hma-13 vs hma-13b, hma-24 vs hma-25, stridhan vs joint property,
  asked vs mentioned-not-asked, adoption vs guardianship).

## Worked-example span check

- `python3 data/synthetic_v8/check_spans.py --bundles --worked`:
  **worked_examples.jsonl: 24 records, 78 spans exact, 0 failures;
  scenario_bundles/: 1,050 bundles, 0 failures. TOTAL FAILURES: 0.**
- Lane 2's hand-written offsets were 0/79 exact (Lane 4). All 78 non-null spans
  (24 issue spans + 54 fact evidence spans) were recomputed mechanically with
  `text.find()`; 79 corrections were applied (78 offsets + 1 case-fix on
  F1-E2 `divorce_asked`, where the span text differed in case from the text);
  0 unresolvable. The 79th span Lane 4 counted was F6-E3's unknown-state
  violence span, set to `null` per Lane 2 §1.3 (unknown facts have null spans).
- Rewrites applied to the 24 (per plan §2.5 / §1.2): F7-E1/E2 and F8-E1/E2/E3 →
  `expected_sections: []` + `applies: false` + `missing_from_graph` (M1/M2 held,
  do not train); F7-E3 provisional adoption entry stripped at entry level
  (real sections gwa-1890 + welfare-principle kept); hma-27 meanings corrected
  to joint-only (D1-2) in F5-E1/F5-E2; F5-E2's denied `stridhan_claim` fact with
  a null span dropped (Lane 2 §5.3; denial remains in
  `issues.stridhan: denied` + polarity notes).
- Caveat carried from Lane 2: the 24 examples show the 2–3 decisive bound facts
  per record (abbreviated in Lane 2 §3), not a fully populated fact list.
  Full fact completion is Lanes F/G's job for generated records.

## Keywords I could NOT build a bundle for (and why)

Seven Lane 1 graph ids have **no distinct meaning/conditions text in Lane 1**
(they are listed under a keyword with a shared meaning, or only as an id), so no
bundle grounds them by id — inventing a distinct meaning would violate the
meaning rule (Lane 2 §5.3). They need meanings from graph-10x before coverage:

| Graph id | Lane 1 keyword | Why no bundle |
|---|---|---|
| `gwa-9`, `gwa-12`, `gwa-17` | 7 (guardianship) | Listed as present/unreviewed; no distinct meaning text |
| `hama-21` | 20 (dependants definition) | Definition section for s.22; no distinct meaning text |
| `mwpsc-9` | 21 (senior-citizen) | Listed with ss.4/5/12; no distinct meaning text |
| `divorce-act-1869-s22` | 23 | Listed as a graph id; no distinct meaning text (Lane 1's meaning cites ss.18–19, which have no record — D1-4) |
| `pmda-1936-s34` | 23 (Parsi judicial separation) | One-line mention only; no conditions text |

Everything else in Lane 1's 33 keywords is covered: 27 present keywords have
bundles (59 section ids as expected), and the 6 missing keywords have
`applies: false` + `missing_from_graph` bundles.

## Decisions taken inside this lane (for the coordinator to confirm)

1. **Keyword ids:** adopted Lane 2's slugs as canonical (plan §4 PG-1 C-04),
   plus 19 new slugs marked † in the prompt's §6 map (e.g. `stridhan_hma27`,
   `joint_property_division`, `divorce_sma`, `adoption_hama`,
   `succession_intestate`). If the coordinator picks a different mapping table,
   rename mechanically — labels untouched.
2. **Record shape:** worked examples and the prompt use Lane 2 §1.8 as canonical
   (`id`, `lang`, `text`, `facts[]` with `evidence_span`, `issues`, `enums`,
   `section_context`, `expected_sections`, `spans`, `provenance`, `meta`).
   NOTE — the shared-state file's "canonical v8 record shape" summary lists
   different field names (`scenario_bundle_id`, `language`, `question_text`,
   `facts[]` as `{fact_key, person_id, proceeding_id, span_start, span_end,
   polarity}`). Lane A to confirm which shape the schema encodes; if the
   shared-state summary is authoritative, the bundles' field names
   (`seed_scenario_id`, `scenario_family_id`, `language`, `what_they_want`,
   `active_facts[]` with `person_id`/`about_id`/`proceeding_id`/`polarity`)
   still map 1:1 onto it, but the worked examples would need a mechanical
   rename.
3. **hma-27 joint-only** applied everywhere (bundles + worked examples, D1-2).
4. **F7/F8 held** per plan §2.5 (see span-check section above). F7-E2's JJ/CARA
   route decision stays open (PG-1 C-05); the bundles teach the CARA *process*
   question (keyword 24, `jj-adoption-s61`) but do not route single/relative
   adoption between HAMA and JJ/CARA.

## Needs from other lanes

- **Lane A (schema):** register 4 new fact keys with named producers (plan C-05):
  `adoption_asked`, `nullity_asked`, `separation_asked`, `succession_share`
  (each flagged in the bundles/worked examples with an explicit note). Also
  needed: a generic proceeding-pending fact key — bundles use
  `proceeding_pending_hma` for SMA proceedings too (flagged in-bundle). Also
  confirm the record-shape question in (2) above and the keyword-id map (1).
- **Lane E (ingest):** enforce the 40% ban-list rotation by
  `seed_scenario_id` number (prompt §2); reject any record whose offsets were
  generator-filled (offsets must be `null` at generation, filled mechanically);
  enforce the ≤20% `text_mentions_act` budget.
- **Lanes F/G (generation):** bundle yield assumption is ~6 narratives/bundle
  (see yield model above). Minimal-pair bundles sharing a `pair_group` differ in
  exactly one bound fact — generate them so that one fact is the only
  difference in the ask. Rotating archetypes (SMA nullity/restitution,
  Christian/Parsi/FMA, bnss-147 arrears, CrPC-125 alias) vary section/facts by
  variation index — the distinguishing fact is in the bundle's fact notes and
  `why_applies_here`.
- **Lane H (oracle):** worked examples are the oracle input. Note: F7-E1/E2 and
  F8-E1/E2/E3 are `expected_sections: []` by design (held, not oracle failures);
  F7-E3's expected sections are the real `gwa-1890` + `welfare-principle`.
  The 8/19 oracle mismatch pattern from Lane 4 (graph over-emits) is a PG-2
  question for the coordinator, not a Lane D decision.
- **Coordinator:** confirm the keyword-id map (1) and the record-shape question
  (2); decide the 7 no-meaning ids above (graph-10x meanings, or accept the gap).

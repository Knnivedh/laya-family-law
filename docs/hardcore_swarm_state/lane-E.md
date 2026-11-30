# Lane E — verifier + ingest: status

Lane: E (verifier + ingest). Coordinator: parent agent (session 87aec786).
Working copy: `~/workspace/laya-v71-work`, branch `graph-10x`.
Last updated: 2026-11-29 (ingest runs re-run after the dual-shape upgrade
and the verifier-coverage passes). Nothing committed by this lane; files
are in the working tree for the coordinator to merge/commit.

## Files written

- `scripts/ingest_v8.py` (~3,030 lines) — the ingest script.
  CLI: `python3 scripts/ingest_v8.py --input <jsonl> --out <dir>`.
  Exit codes: 0 = audit written, 0 rejections, every check PASS;
  1 = any record rejected or any check FAIL; 2 = no FAIL but ≥1 check
  NOT RUN. Writes `accepted.jsonl`, `rejected.jsonl` (raw records) and
  `split_audit.json` into `--out`.
- `docs/hardcore/prompts/verifier_a.md` — verifier A spec (rule/anchor
  extraction) + deterministic reference implementation notes.
- `docs/hardcore/prompts/verifier_b.md` — verifier B spec (clause-level
  voting + graph-oracle re-derivation) + deterministic reference
  implementation notes.
- `tests/fixtures_v8/ingest_fixture.jsonl` — 11 Lane-2-shape records
  (7 good, 4 deliberately bad). Built by `/tmp/build_fixture.py`
  (scratch; spans computed mechanically with `text.find()`).
- `tests/fixtures_v8/ingest_fixture_canonical.jsonl` — 5 canonical-shape
  records (4 good converted from R1/R2/R5/R6, 1 deliberately bad span).

No other files created or modified by this lane. Existing checker
scripts (`scripts/check_ngram_leakage.py`,
`scripts/check_clause_supervision.py`) were read, not modified.

## What the ingest script does (checks 1–7)

1. Schema validation: canonical-shape records against
   `data/synthetic_v8/schema_v8.json` via jsonschema (Draft202012);
   Lane-2-shape records against the Lane-2 §1.8 manual validation.
   Dual-shape: per-record shape detection, per-shape validation,
   normalisation to one internal form for all downstream checks.
2. Mechanical span-offset checks (`text.find()` recomputation; a span
   passes iff `text[start:end] == span text` AND
   `text.find(span text, start) == start` — slightly more permissive
   than Lane D's `check_spans.py`, which requires
   `text.find(span text) == start`; a true second occurrence of a
   repeated phrase is legitimate).
3. Referential integrity (person/proceeding ids; expected sections in
   graph v4.2; `section_id` None is legitimate when the entry is
   explicitly flagged `missing_from_graph`).
4. Role-swap test (claimant↔other-party subject/about signatures).
5. 8-gram disjointness + cosine checks vs train/val splits (0 shared
   8-grams, cosine < 0.80 at ingest) and vs 436 reference questions
   (brutal bank 230, Kaanoon heldout 28, HMA27 ground truth 16,
   maintenance fixtures 162).
6. §2.8 minimums (per-cluster counts, per-language split, minimal-pair
   count, conflicting/denied/empty/third-party/hypothetical counts).
7. Writes `split_audit.json` next to the ingested corpus.

Dual verifiers (both BLIND to target labels — text only): a record
passes only if BOTH match the target active labels 100%;
disagreement = reject, never tie-break. Verifier A: rule/anchor
extraction. Verifier B: clause-level section voting + graph-oracle
re-derivation. The oracle comparison (`kept_ids` vs
`expected_sections`) is REPORTED as `oracle_agrees` and does NOT
reject by default (PG-2 / C6); `--oracle-as-reject` makes it reject.

Honest constraint: no external LLM API is available to this swarm, so
both verifiers are two INDEPENDENT deterministic implementations
inside `ingest_v8.py`. The prompt docs specify the LLM verifiers
(Qwen2.5-32B-Instruct for A, Mistral-Small-24B for B, per the 70% plan)
that supersede them under the same I/O contract and pass rule.
Anchor/paraphrase tables cover the Lane-2 worked-example phrasings,
Lane D's 24 worked examples, and the fixtures, in EN, kn_roman, and
Kannada script. Unseen phrasings fail closed.

## Ingest run results (2026-11-29, final runs)

### 1. Lane-2 fixture — `tests/fixtures_v8/ingest_fixture.jsonl`
- In 11, accepted 7, rejected 4. Verdict FAIL (exit 1) — expected: the
  verdict is FAIL on a fixture because the §2.8 absolute-count minimums
  cannot pass on 11 records, and the 4 bad records are meant to reject.
- Rejections (each for its designed reason):
  - LAYA8-MAINT-0007 — span start +5 (span check; 1 of 39 spans failed).
  - LAYA8-MAINT-0008 — fact subject `P9` dangling (refs).
  - LAYA8-MAINT-0009 — hypothetical fact marked supported (semantics).
  - LAYA8-MAINT-0010 — provenance source `template` (schema).
- Spans 38/39 passed. Role-swap: pass 10, na 1. Verifier A 10/11,
  verifier B 10/11 (the 11th is R8, rejected on refs with verifier
  knock-on). Oracle agrees 5, disagrees 6 (known PG-2 over-emissions).
- Disjointness: family leakage pass, cross-split 8-gram PASS (0 shared,
  train=5 dev=2), cross-split cosine PASS (max 0.4837 < 0.80), refs
  8-gram PASS (0 shared vs 436 ref questions), refs cosine PASS
  (max 0.6655), label-combination PASS. Sealed NOT RUN (see below).
- Minimums: 1/25 pass (only records-with-2+-people ≥60%); the rest
  fail on absolute counts, as expected on a fixture. Minimal pairs: 1
  (R1/R11). Act-name budget PASS (0 flagged).

### 2. Lane D worked examples — `data/synthetic_v8/worked_examples.jsonl`
- In 24, accepted 14, rejected 10. Verdict FAIL (exit 1) — expected on
  24 records (minimums + the 10 rejections below).
- Spans 78/78 passed (Lane D mechanically fixed offsets — the 0/79
  failure from Lane 4 is closed on this file). Role-swap: pass 23,
  na 1. Verifier A 19/24, verifier B 19/24. Oracle agrees 15,
  disagrees 9 (known PG-2 patterns). Keyword warnings: 2
  (`adoption_hama` ×2 — the only slug in neither enum; see needs).
- Accepted: MAINT-0001, MAINT-0002, DIV-0001, DIV-0002, RES-0001,
  RES-0002, RES-0003, STR-0001, STR-0003, RES2-0001, RES2-0002,
  RES2-0003, ADP-0001, ADP-0003.
- Rejected (10):
  - 5 on the 30–220 word floor only (verifiers pass): MAINT-0003 (25w),
    CUST-0003 (26w), DIV-0003 (28w), ADP-0002 (18w), SUC-0002 (24w).
    Lane D's examples violate Lane 2 §1.8's floor — coordinator
    decision needed (see needs).
  - CUST-0001, CUST-0002 — extra `child_fact` only, both verifiers.
    `child_fact` annotation differs between Lane 2's F2 example
    (present alongside `custody_claim`) and Lane D's CUST-0001/0002
    (absent for equivalent mentions). Verifiers follow Lane 2.
  - STR-0002 — missing `stridhan` denied only, both verifiers. No
    surface trigger exists for it in the text.
  - SUC-0001 — missing `procedure` requested only, both verifiers.
    "What share do my children and I get?" has no mechanical trigger.
  - SUC-0003 — missing `money_fact` (parent, third_party,
    conflicting) + `procedure` requested, both verifiers. Succession
    role model + procedure trigger (see needs).
- Disjointness: family leakage pass, refs cosine PASS (max 0.6389),
  label-combination PASS. refs 8-gram FAIL: RES2-0001 shares the
  8-gram "him to come back and live with me" with brutal-bank B-075
  (see needs). Cross-split NOT RUN (all 24 records are train).

### 3. Canonical fixture — `tests/fixtures_v8/ingest_fixture_canonical.jsonl`
- In 5, accepted 4, rejected 1. Verdict FAIL (exit 1) — expected (the
  1 bad record + fixture-scale minimums).
- Rejection: LAYA8-CANON-0001 — bad span (span_start +5), caught by
  BOTH the schema `span_text` check and the mechanical span check.
- Spans 11/12 passed. Role-swap: pass 4, na 1. Verifier A 5/5,
  verifier B 5/5. Oracle agrees 2, disagrees 3. Refs 8-gram/cosine
  PASS. Cross-split NOT RUN (canonical records carry no split).
- Canonical-specific behaviours confirmed: derived issues
  (proceeding-pending → divorce incidental; child mentions derive NO
  issue; negative polarity → denied/denied), `compare_about=False`,
  hypothetical + per-cluster minimums NOT RUN (no modality/cluster
  fields in the canonical shape), `conflicting` minimum unmeetable
  (canonical polarity enum has no `conflicting` value).

## Checks NOT RUN (with reasons — never claimed as passed)

- Sealed blind-hash check (all three runs): no `--sealed-index`
  supplied; sealed files were NOT opened. A trusted operator must
  build the index first:
  `scripts/check_ngram_leakage.py --build-hash-index test-bank/sealed/sealed-fresh-20.json test-bank/sealed/sealed-kannada-8.json --hash-index-out data/synthetic_v7_1/sealed-hash-index.json`
  — trusted run only, never by a lane agent.
- Cross-split 8-gram + cosine (worked examples, canonical fixture):
  needs ≥1 train AND ≥1 dev/val record in the accepted set; worked
  examples are all train (14/0), canonical records carry no split
  (0/0). Runs on the Lane-2 fixture (train=5 dev=2) and passes.
- §2.8 minimum items NOT RUN on canonical-shape inputs (8 items):
  `hypothetical_records` (no `enums.modality_time`) and the 7
  per-cluster counts (no `meta.cluster`). Reported as `pass: null`
  in the audit, not as failures.

## Bugs found and fixed in this lane (verifier/ingest side)

- Role normalisation (`speaker_claimant` → `speaker`) in `active_facts`.
- Role-swap test design (subject/about signatures compared separately,
  not the union of facts touching each person).
- Polarity follows state for denied facts (Lane 2 F1-E2:
  denied/denied). Two fixture records had polarity `asserted` for
  denied facts — the FIXTURE was corrected, not the verifier.
- `pwdva-19` scope: emitted only when the coercion is by the spouse
  (Lane 2 F4-E1 vs F4-E3; Lane 4). My own fixture R4 was corrected to
  match (expected += `pwdva-19`, with the matching section_context
  entry).
- Negation detection for contractions (`don't` → `don t` after
  normalisation; `n't` never matched). Segment-level issue voting
  with positional negation (negation counts only before the anchor).
  Divorce-only mention markers scoped to the divorce issue.
- Quoted polarity: quote-span OVERLAP (not just sentence-start
  containment); "told me" removed as a quoted marker (indirect
  reported speech is `asserted` — RES-0003).
- `pwdva-18`: bare stated violence does not trigger it; needs a
  protection ask or residence+coercion (DIV-0001).
- `pwdva-22` no longer emitted (no attested Lane-1 rule).
- `hma-27` only with a divorce context (succession joint property is
  not HMA s.27). `hma-25` on decree; `hma-24` via `being_filed` too.
- `hmga-1956-s6` withheld for non-parent claimants (grandparent/uncle
  markers, incl. Kannada `ತೀರಿಕೊಂಡ`).
- Canonical: negative polarity → denied/denied; child mentions derive
  no issue; pending proceedings derive divorce incidental;
  `check_refs` skips `about_id` None for canonical records (one
  person per fact by design); `section_id` None allowed when flagged
  `missing_from_graph`; keyword warnings only when the slug is in
  neither enum; ID regex allows digit family codes (`RES2`).
- Semantics: only FACT spans count for the empty-expected spans rule
  (issue spans are legitimate on empty records — ADP-0002).
- Minimums print: NOT RUN items are no longer printed as FAILs.

## Needs from other lanes / coordinator decisions

1. **Reconcile the two v8 shapes (coordinator).** Lane A's
   `data/synthetic_v8/schema_v8.json` encodes the coordinator canonical
   shape, which diverges from Lane 2 §1.8 (no id/lang/text/scenario/
   issues/enums/spans/meta; facts bind one person_id with
   positive/negative/uncertain polarity). Ingest accepts and
   normalises both; Lane B and Lane D must reconcile which shape the
   corpus is generated in.
2. **Canonical-shape gaps (Lane A).** No issues / modality_time /
   split / cluster fields; no `conflicting` polarity value (the ≥300
   conflicting minimum cannot be met by canonical records); single
   `person_id` per fact (no about-role); `span_text` optional
   (offsets verifiable only by bounds without it — recommend always
   emitting it); `what_they_want.relief` should always be emitted
   (the derived-issues stopgap cannot see the ask otherwise).
3. **Word floor (coordinator).** Lane 2 §1.8 requires 30–220 words;
   5 of Lane D's 24 worked examples are 18–28 words. Either Lane D
   lengthens them or the floor is lowered by decision — ingest will
   not weaken it unilaterally.
4. **Keyword remap (Lane 1 / coordinator).** `adoption_hama` is in
   neither Lane A's canonical enum nor the 18 provisional Lane-2
   slugs (2 warnings on ADP-0001/ADP-0002). All other Lane-D slugs
   are in the canonical enum.
5. **Refs 8-gram failure (coordinator / Lane D).** RES2-0001 shares
   "him to come back and live with me" with brutal-bank B-075. The
   §2.6 rule is 0 shared 8-grams; reword the phrase or adjudicate the
   rule (generic layman phrasing vs leak). Ingest does not weaken it.
6. **`child_fact` annotation (Lane 2 / Lane D).** Lane 2 F2 has it
   alongside `custody_claim`; Lane D CUST-0001/0002 omit it. One
   convention must win before generation, or the verifiers will keep
   rejecting one side's records.
7. **Missing surface triggers (Lane 2).** No blind-verifiable trigger
   exists for `stridhan` denied (STR-0002) or for the `procedure`
   issue on "What share do I get?" / "Who is right?" (SUC-0001/
   SUC-0003). Lane 2 must either define the trigger or drop the
   label from the verifier's match set.
8. **Succession role model (Lane 2).** SUC-0003's `money_fact`
   (parent, third_party, conflicting) has no anchor and no role
   derivation in either verifier. Lane 2 must define how
   multi-generational counterparty roles are expressed, or exclude
   such facts from verification.
9. **PG-2 oracle mismatches (not a lane decision).** Oracle agrees
   15/24 on worked examples, 5/11 on the Lane-2 fixture, 2/5 on the
   canonical fixture. The 9 worked-example disagreements are the
   known over-emission patterns (Lane 4). Reported only; the
   graph-vs-labels resolution belongs to the coordinator.
10. **Sealed blind-hash index (trusted operator).** See "Checks NOT
    RUN" above — ingest cannot run the sealed check until the index
    exists.
11. **Re-run ingest** once Lane A's schema / Lane D's corpus shape
    settles, and once the LLM verifiers (Qwen2.5-32B-Instruct,
    Mistral-Small-24B) land — the deterministic implementations are
    the regression reference for them.

## What this lane did NOT do (boundaries)

- Did not open `test-bank/sealed/` or any sealed text.
- Did not commit, push to GitHub, or push to Kaggle.
- Did not claim any accuracy numbers. Verifier pass rates above are
  ingest-acceptance rates on 11/24/5-record inputs, not model
  accuracy.
- Did not weaken any check to make a fixture pass. Every rejection
  above is either a designed bad record, a fixture bug corrected
  against Lane 2's own worked examples (with the correction noted),
  or a documented finding for the coordinator.

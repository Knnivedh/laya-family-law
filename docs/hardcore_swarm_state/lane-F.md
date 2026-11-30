# Lane F — English corpus (v8) — STATUS: COMPLETE

**Date:** 2026-11-29 (final run 16:22 IST)
**Generator:** `scripts/gen_v8_en.py` (deterministic, seed 20261129, `gen_v8_en-1.0-deterministic-bundles`)
**Corpus:** `data/synthetic_v8/corpus_en.jsonl` — **1,685 records** (target 1,685, exact)
**Manifest:** `data/synthetic_v8/corpus_en_manifest.json`
**Validation:** generator self-check **ALL CHECKS PASSED** (0 validation errors) + independent
re-verification (`/tmp/laneF_verify.py`, fresh `jsonschema` load of `schema_v8.json`):
0 schema errors, spans 6,000/6,000 exact, 0 duplicate texts, 0 duplicate ids.
Lane A's `data/synthetic_v8/validate_sample.py` also passes (samples + negative tests).

## Records per cluster (all exact on target, ±0%)

| Cluster | Target | Actual |
|---|---|---|
| residence_lockout | 390 | 390 |
| joint_property_stridhan | 320 | 320 |
| custody_welfare | 320 | 320 |
| divorce_stage | 250 | 250 |
| maintenance_enforcement | 160 | 160 |
| multi_issue | 140 | 140 |
| scope_negation | 105 | 105 |
| **Total** | **1,685** | **1,685** |

## Minimal pairs: 100 (40 strict, 60 ask-following)

Pair members share template + slots + all non-decisive facts; exactly one decisive
bound fact is flipped and `expected_sections` change with it. STRICT pairs keep the ask
sentence identical; ASK-FOLLOWING pairs rewrite the ask to follow the flipped fact.
Members have distinct families (`SF-PR-xxA` / `SF-PR-xxB`) so a pair never splits
across train/val; the link lives only in the manifest. All 100 links independently
verified (members exist, `expected_sections` differ, flipped fact present, distinct
families). Pair generation is atomic: if either member fails to build, neither is
emitted (v=5 backup variant per archetype).

## Ban-list (no act/section names): 1,556 records, 92.3%

Task requires ≥40%; Lane 2 allows ≤20% to mention an act. ~15% of records whose
kernel offers a lay mention (e.g. "Someone told me about section 125") get one,
flagged `provenance.text_mentions_act=true`.

## Span check: 6,000 / 6,000 exact, 0 failed

Spans computed mechanically with `text.find()` after composing text, never
hand-written; independently re-verified in `main()` and again in the external
verifier. Word counts 30–220 on every record. 0 build skips, 0 duplicates.

## Other counts

- Multi-section (≥2): 920 (54.6%); multi-domain (≥2): 1,455 (86.4%)
- ≥2 people: 1,645; **≥2 proceedings: 70** (RES-12 + MUL-03 + MUL-05 carry a second
  proceeding; ≥52 is the EN proportional share of the 150 corpus-wide gate)
- Fact polarities: positive 4,980, negative 1,020, uncertain 0
- Empty-expected (in scope): 55; out-of-scope (succession, Lane 1 M1): 10
- Conflict-account records: 50 (JNT-13 / CUS-13 / MUL-08 families — see below)
- Templates: **all 10 tracked per cluster** (real commit-time counts, not asserted)
- Modality (prose only; schema has no modality field): quoted T4 = 177, hypothetical
  T5 = 148, present = 1,360; quoted-kernel records (SCP-01/02 relay) = 20

## What is short: NOTHING

All targets met exactly. No padding, no duplicates, no near-duplicate filler.

## Schema alignment decisions (Lane A governs)

- `keyword_id` and `graph_status` follow Lane A's canonical `keyword_registry`
  in `schema_v8.json`, not Lane 1's per-section notes. The registry disagreed with
  Lane 1 on **9 sections** (bnss-144-3, bnss-146, hma-26: verified →
  present_unreviewed; pwdva-22: present_unreviewed → verified; sma-27/28:
  present_unreviewed → present_staged_not_wired; hmga-1956-s6, gwa-1890,
  welfare-principle: verified → present_unreviewed); the registry governs.
- **16 keyword_ids remapped** to the registry enum (incl. mwpsc-4
  `senior_maintenance` → `senior_citizen_maintenance`, found only by the run-2
  validation failure on 10 records — run 1's 1,069 errors were the other 15).
- **HMA s.27 keyword split** (registry / Lane 1 #8 / D1-A): same section, two
  keyword_ids by scenario — `joint_property_division` (70 records: JNT-04 flat in
  both names, JNT-08 joint savings, JNT-10 plot in both names, + pair P11) vs
  `stridhan_hma27` (320 records: gold/jewellery/FD/wedding-cash Stridhan). Implemented
  as a per-kernel `keyword_override` in the generator.
- **Lane D prompt/bundles still absent** at generation time
  (`docs/hardcore/prompts/` does not exist, `data/synthetic_v8/scenario_bundles/`
  empty). Bundles authored inline in the script from Lane 1/2; manifest says so.
  If Lane D lands bundles later, the coordinator decides whether to merge.
- **No LLM used.** LLM diversification + dual-verifier round-trip are Lane D/E
  pipeline steps still to run on this corpus.

## Honest limitations (do not hide these)

1. **Self-overlap: 100% of records share ≥1 8-gram** with another record; mean
   within-family trigram overlap 0.395 (Lane 2 §5.2.4 cap <0.55 — mean passes),
   **max 0.918**. The max is driven by minimal-pair members, which are
   near-identical by design (one flipped fact only) — contrastive pairs, not
   paraphrases. The residual overlap is the cost of deterministic templates; LLM
   diversification (Lane D/E) is the intended remedy.
2. **No `conflicting` polarity exists** in Lane A's enum, so the Lane 2 §6 minimum
   (≥300 `conflicting` fact labels corpus-wide) cannot be expressed. Disputed facts
   are encoded as TWO bound facts on the same key with different `person_id`s
   (one per account), 50 records. Needs a Lane A / coordinator decision.
3. **Keyword coverage gaps (not errors):** `muslim_personal_law` and
   `non_hindu_divorce` (both `present_handoff_only`) and `forum_family_court` have
   no EN records. The 6 verified-missing Lane 1 keywords (M1–M6) appear only as
   `applies:false` entries per the registry's representation rule (M1 succession in
   the 10 out-of-scope records).

## Needs from other lanes

- **Lane A / coordinator:** decision on the `conflicting` polarity encoding (item 2
  above); confirm the HMA s.27 keyword split matches the intended training signal.
- **Lane D/E:** LLM diversification + dual-verifier round-trip on this corpus
  (stated in the manifest as still to run).
- **Coordinator:** merge/commit — Lane F does not commit. Nothing pushed to
  Kaggle or GitHub. No sealed material opened; no accuracy claimed anywhere.

## Run history

- Run 1: 1,686 records, 1,069 keyword_id enum errors (Lane A registry not yet
  applied), spans 5,902/5,902. Discarded.
- Run 2: counts exact (1,685, all clusters on target, 100 pairs), but 10 errors —
  `mwpsc-4 senior_maintenance` not in the enum. Discarded.
- Run 3: **ALL CHECKS PASSED**; corpus byte-identical to the final run.
- Final run (after manifest-note fixes only): corpus byte-identical to run 3,
  manifest notes corrected, **ALL CHECKS PASSED**.

# Lane G — KN / Kanglish corpus (v8) — status

- **Lane:** G (corpus KN/Kanglish)
- **Date:** 2026-11-29
- **Status:** DONE — both language files generated at full target, all checks pass. No training, no pushes, no accuracy claims, no commits (coordinator merges).
- **Branch:** graph-10x, HEAD b543919 (verified before writing). Working copy `~/workspace/laya-v71-work`.

## What I wrote

- `scripts/gen_v8_kn.py` — deterministic generator (`laneG-deterministic-v8.1`): 48 inline scenario bundles (RES-01–11, STR-01–09, CUS-01–09, DIV-01–07, MNT-01–05, MUL-01–04, SCO-01–03), built from the Lane 1 keywords; Lane D's bundles were not present (`data/synthetic_v8/scenario_bundles/` empty, 0 bundles found at generation time), so the script builds its own bundles in the same shape as Lane 2's worked examples and has a `load_external_bundles()` hook for later. Spoken register: colloquial Kannada as actually spoken (not formal/legal Kannada); Kanglish is organic Roman-script Kannada + English code-mixing, not mechanical transliteration. Span offsets are computed mechanically with `text.find()` after the text is composed — never hand-written. Facts stay bound (`person_id` + `proceeding_id` on every fact). Generator version `laneG-deterministic-v8.1`, `provenance.source: fact_bundle`.
- `data/synthetic_v8/corpus_kn.jsonl` — **1,680 records** (target 1,680).
- `data/synthetic_v8/corpus_kn_roman.jsonl` — **1,440 records** (target 1,440).
- `data/synthetic_v8/corpus_kn_manifest.json` and `corpus_kn_roman_manifest.json` — counts per cluster/archetype, minimal pairs, ban-list share, span check, trigram overlap, stats.

## Records per cluster (both files exact, ±0%)

| Cluster | KN target | KN | Kanglish target | Kanglish |
|---|---|---|---|---|
| residence_lockout | 390 | 390 | 335 | 335 |
| joint_property_stridhan | 318 | 318 | 273 | 273 |
| custody_welfare | 318 | 318 | 273 | 273 |
| divorce_stage | 248 | 248 | 212 | 212 |
| maintenance_enforcement | 160 | 160 | 137 | 137 |
| multi_issue | 141 | 141 | 120 | 120 |
| scope_negation_role | 105 | 105 | 90 | 90 |
| **Total** | **1,680** | **1,680** | **1,440** | **1,440** |

All 48 archetypes are present in both files (KN 32–36 records each; Kanglish 27–31 each). Allocation is balanced across archetypes within each cluster (base + remainder), so no archetype is shorted to zero — this was fixed in this pass after sequential fill left 5 archetypes at zero in Kanglish (CUS-09, DIV-07, MNT-05, RES-11, STR-09) and MNT-05 at 16 in KN.

## Minimal pairs (≥100 required per file)

- **KN: 246** — P-RES-LOCK 36, P-CUS-MENTION 36, P-STR-GOLD 36, P-DIV-13 36, P-DIV-2425 35, P-DIV-FILED 35, P-MNT-PAIR 32.
- **Kanglish: 212** — P-RES-LOCK 31, P-CUS-MENTION 31, P-STR-GOLD 31, P-DIV-13 31, P-DIV-2425 30, P-DIV-FILED 30, P-MNT-PAIR 28.
- Definition: two records from the two archetypes of a pair group at the same generation ordinal (same slotset position + variant cycle), differing in exactly the paired fact set.

## Ban list

- **100% of records in both files contain no act/section names** (`provenance.text_mentions_act: false` on every record; ban list checked mechanically). The 40% requirement is exceeded, not just met.

## Span check (text.find, mechanical)

- **KN: 4,629 spans checked, 0 failed.** Kanglish: 3,968 checked, 0 failed.
- Positive/negative facts carry int spans verified against `question_text`; uncertain facts carry null spans.

## Script check / validation

- Generator run: exit 0. **Validation errors: 0, schema errors: 0** (JSON Schema via `jsonschema`, Lane A schema, plus the Lane A cross-field checks) in both files.
- Language check over the full files (independent regex re-check): **0 failures** — KN records contain Kannada script and no Latin letters; Kanglish records contain Latin script and no Kannada script.
- Dedup: unique `question_text` in both files (no padding with duplicates); unique ids (KN 0001–4999, Kanglish 5001–9999, no collisions across files).
- Trigram (character-trigram Jaccard, Lane 2 §4.3): worst within family **KN 0.485, Kanglish 0.545** (both < 0.55). Worst cross-family same-variant: KN 0.996, Kanglish 1.0 — see the honest-limitation note below; the texts differ, there are no identical `question_text` values.
- Shortfall: **none** — `shortfall: {}` in both manifests.

## Coverage contributions toward Lane 2 §6 corpus-wide minimums (KN + Kanglish)

- Conflicting-evidence facts: 193 (KN 104 + Kanglish 89). Negative facts: 660 (355 + 305). Empty-expected records: 130 (70 + 60). Multi-section records (≥2 expected): 1,700 of 3,120 (54.5%, ≥40% minimum). Records with ≥2 people: 3,120 (100%). Records with ≥2 proceedings: 130 (70 + 60). Records carrying a rejected (applies:false) section entry: 854. Third-party / on-behalf records (SCO-02): 65. Hypothetical / not-yet-filed records (SCO-01, `being_filed` uncertain): 65. Out-of-scope records (SCO-03): 65 (35 + 30).

## Fixes made in this pass (for the record)

1. **Anchor fix, Parts 1–3:** one sentence unit per archetype now carries every non-`city` slot dimension in *every* alternative (`city` is surfaced by the locale unit), so records differing in a single slot can never produce identical text. The first full run had 842 KN / 752 Kanglish duplicate-`question_text` errors (~half the records); after the fix, **0**.
2. **Audit-found gaps** (a programmatic per-archetype/per-language coverage audit, not in the original plan): RES-03/RES-06/RES-07, STR-06 (KN), CUS-03/CUS-05/CUS-06/CUS-07/CUS-09, SCO-02 all had slot dimensions missing from some alternatives; fixed the same way.
3. **MUL-02 slot change:** `duration_m × gold` → `gold [3,5,8,10] × city [0,1,2]`; core2 now anchors gold, locale anchors city; the stray `{duration_m}` in core3 was removed.
4. **Distractor variety:** MNT-01 and MNT-03 distractors went from 2 to 3 alternatives — their variant pairs shared the distractor and pushed Kanglish within-family trigram overlap to 0.572; now 0.545.
5. **Balanced allocation** (see above) and **a stats bug fix**: the generator double-counted negative facts (`fact_negative` was incremented twice); manifests now carry the true counts (KN 355, Kanglish 305). Corpus files were verified byte-identical before/after that fix.

## What is short / honest limitations

- **Deterministic combinatorial diversity only — NOT LLM diversification.** Within-family paraphrases rotate 3 sentence alternatives; cross-family slot-only variants of one archetype share wording. The cross-family trigram value of 1.0 (Kanglish) is a character-trigram-*set* artifact: the two texts differ (e.g. "eradu tingaluinda" vs "mooru tingaluinda") but both slot words occur elsewhere in each text, so the unordered trigram sets coincide. No identical texts exist, but LLM diversification (Lane D/E pipeline) is still required before the corpus can claim Phase C diversity.
- **No dual-verifier round-trip was run.** No verifier models were available to this lane; provenance carries no faked verifier fields.
- **KN wording has no P2.1 native-speaker audit yet** (open item carried from `src/laya_lang_pack.py`).
- **Lane D bundles absent** (0 found); inline bundles used instead. If Lane D lands bundles later, the generator's `load_external_bundles()` hook can pick them up, but the corpora would need regeneration and re-validation.
- The 6 verified-missing Lane 1 keywords (M1–M6: succession, HAMA adoption, Family Courts Act, BNSS s.531/BNS s.358, BNS s.85 + Dowry Prohibition Act, PWDVA s.3) are not generatable as applying sections; F7/F8-style records stay deferred per Lane A (producer-missing keys `succession_share`, `succession_will_validity`, `adoption_asked` were not used).

## What I need from other lanes / for the coordinator

1. **Lane B (loader):** run the loader check (contract C2) against `corpus_kn.jsonl` / `corpus_kn_roman.jsonl` — these files are the first KN/Kanglish v8 records the loader will see.
2. **Lane D/E:** LLM diversification of this corpus is still required (see limitations above) before any Phase C diversity claim.
3. **P2.1 native-speaker audit:** Kannada/Kanglish wording in these 3,120 records is unreviewed by a native speaker; flag for the audit lane when it runs.
4. Nothing else is blocking. No accuracy numbers are claimed in this lane. No Kaggle/GitHub action taken. No sealed files opened. Nothing committed.

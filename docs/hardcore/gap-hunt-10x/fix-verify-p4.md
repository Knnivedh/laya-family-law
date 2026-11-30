# Verification of Fix Lane 5 (P4 Tier 2 + Tier 3 + P5) — Lane 7 continued

- **Lane:** P4/P5 verification lane (Lane 7 continued), Laya 10x accuracy push
- **Date filed:** 2026-11-30
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`, local only
- **Claims under test:** `docs/hardcore/gap-hunt-10x/fix-p4.md` (391 lines)
- **Method:** every headline number recomputed from the primary files/logs, NOT from the report's prose. No file under `test-bank/sealed/` opened. No file modified except this report. No `git commit`. All test replications in-memory only.
- **Verification scripts (scratch, not in the repo):** `/tmp/verify_p4/counts.py`, `/tmp/verify_p4/replicate_failing_test.py`, `/tmp/verify_p4/probe_spot.py`, `/tmp/verify_p4/keys_recompute.py`, `/tmp/verify_p4/keys_value_read.py`; outputs `/tmp/verify_p4/counts_out.txt`, `/tmp/verify_p4/failing_test_out.txt`, `/tmp/verify_p4/probe_out.txt`, `/tmp/verify_p4/keys_vr_out.txt`, `/tmp/verify_p4/validate_out.txt`, `/tmp/verify_p4/leakage.json`, `/tmp/verify_p4/corpus_adapted.jsonl`, `/tmp/verify_p4/kaanoon_ref.json`.

## 0. Tally

| # | Claim group | Status |
|---|---|---|
| 1 | Tier 2 counts (2,230; parts; languages; subclusters; clusters) | **VERIFIED** |
| 2 | Tier 3 counts (150; shapes; PENDING-VERIFICATION flag) | **VERIFIED** |
| 3 | Invariants (in_scope / joint_property_claim / family_court_established / conflicting / hma-27 / stridhan flag / pair_group) | **VERIFIED with 2 corrections** (N2 reason for KN/RM; JPC E1/E2 split) |
| 4 | Validation (ingest PASS; schema 0 failing; 8-gram refs 0) | **VERIFIED** (one non-gating tie note) |
| 5 | Failing-test fix (baseline FAIL → patched PASS) | **VERIFIED** |
| 6 | Handoff-only sections (33 of 34; sma-23 only generated) | **VERIFIED** |
| 7 | P5.6 keys (150 consumed; 12 PRUNE / 7 KEEP+WIRE / 3 FIX REGISTRY) | **VERIFIED** (1-key variance resolved in Fix Lane 5's favour) |
| 8 | Stale `validate_sample.py` negative test | **VERIFIED in substance, CORRECTED on attribution** |
| + | P5.3 ingest-counter patch spec (§3.3, "filed, not applied") | **CORRECTED** — already present in the working copy, in a stronger form |

Status meanings (as Lane F/Lane 7): **VERIFIED** = recomputed independently from a primary file/log and matches as filed. **CORRECTED** = the claim is wrong as filed; the correction is stated. **UNVERIFIED** = could not be re-derived; it does NOT enter training data. Nothing in this lane is UNVERIFIED — every headline claim was re-derived; the corrections below are to filed statements, not to the underlying records (the records themselves verify, except where the exclusion list says otherwise).

## 1. Tier 2 counts — VERIFIED

Recomputed from `data/synthetic_v8/tier2_10x.jsonl` (2,230 records).

| Part | EN | KN | kn_roman | Total | Expected empty |
|---|---|---|---|---|---|
| Stridhan (STR) | 200 | 150 | 150 | 500 | 100 |
| Empty-GT (EGT) | 150 | 75 | 75 | 300 | 300 |
| Negation pairs (NEG) | 160 | 120 | 120 | 400 | 50 |
| Adversarial (ADV) | 200 | 150 | 150 | 500 | 50 |
| HMA 27/26 prereq (HMA) | 160 | 120 | 120 | 400 | 100 |
| P5 extras | 60 | 35 | 35 | 130 | 55 |
| **Total** | **930** | **650** | **650** | **2,230** | **655** |

Every cell matches fix-p4 §1 as filed. EN subclusters also match exactly: STR S1 60 / S2 40 / S3 40 / S4 40 / S5 20; EGT E1/E2/E3 50 each; NEG N1/N2/N3/N4 40 each (as N*A 20 + N*B 20); ADV A1A/A1B/A1C 20 each, A2 60, A3 40, A4D 24, A4P 16; HMA H1/H2/H3 40 each, H4A/H4B 20 each; P5 WILL 25 / DEM 25 / SMA23 10. (KN/RM records carry no sub-shape token in `scenario_bundle_id` — e.g. `SC-T2-STR-KN-000` — so KN/RM sub-shape splits are taken on the builder's word; EN splits, totals, and language splits are all independently confirmed.) Cluster counts match §1.6 exactly: joint_property_stridhan 969, scope_negation_role 515, custody_welfare 268, divorce_stage 228, maintenance_enforcement 224, residence_lockout 26. Distinct expected sections: 15, exactly the filed list. All 2,230 `question_text` values unique; combined T2+T3 2,380 unique.

Shape spot-checks (EN subclusters): ADV A1A → `[hma-24]` ×20, A1B → custody triple ×20, A1C → `[]` ×20, A3 → `[bnss-144, pwdva-20]` ×40, A4D → `[bnss-144]` ×24, A4P → `[hma-26, hmga-1956-s6, welfare-principle]` ×16; HMA H1 → `[hma-27]` ×40, H2 → `[]` ×40, H3 → `[hma-27]` ×40, H4A → hma-26 custody triple ×20, H4B → gwa-1890 custody triple ×20. All as filed.

## 2. Tier 3 counts — VERIFIED

Recomputed from `data/synthetic_v8/tier3_kn_10x.jsonl` (150 records).

| Shape | kn script | kn_roman | Total | Expected |
|---|---|---|---|---|
| Residence + custody (RC) | 34 | 17 | 51 | `[pwdva-17, pwdva-18, pwdva-19, gwa-1890, hmga-1956-s6, welfare-principle]` |
| Divorce + stridhan + maintenance (DSM) | 33 | 17 | 50 | `[hma-13, bns-316, bnss-144]` |
| Residence + proceeding (RP) | 33 | 16 | 49 | `[pwdva-17, pwdva-18, pwdva-19]` |

51/50/49 as filed (rounding from 34/33/33 + 17/17/16). Languages KN 100 / kn_roman 50 as filed. Fact polarity +752 / −49 / ?0 as filed. Distinct expected sections 9, as filed. RP design confirmed: all 49 bind `proceeding_pending_hma` positive and none expects `hma-13`. DSM: all 50 carry the stridhan flag in `generator_version`.

**PENDING-VERIFICATION flag — VERIFIED.** All 150 records carry the flag in `provenance.generator_version`: `fix-p4-tier3-10x-1.0+kannada_check_needed` ×100 and `...+Q-STR-Q-F5E2-pending` ×50 (the DSM records). No literal `kannada_check_needed` field exists anywhere in the file — consistent with the filed explanation that `provenance` has `additionalProperties: false` in schema v8, so the flag lives in the free-string `generator_version`. Tier 3 therefore ships as pending-verification, not verified training data (see exclusion list).

## 3. Invariants — VERIFIED with 2 corrections

Recomputed from the built files (fact bindings counted per record and per binding; both agree where the report states bindings).

| Invariant | Filed | Recomputed | Status |
|---|---|---|---|
| `in_scope` fact negative / positive (T2) | 255 / 100 | 255 / 100 (EGT 200 + P5-will 55; EGT E1 +100) | VERIFIED |
| `joint_property_claim` positive / negative (T2) | 326 / 0 | 326 / 0 (HMA 300 + EGT 26) | VERIFIED (total); split CORRECTED, see below |
| `family_court_established` denied / positive (T2) | 60 / 40 | 60 / 40; denied EN 24 / KN 18 / kn_roman 18, all ADV/A4D; positive EN 16 / KN 12 / kn_roman 12, all ADV/A4P | VERIFIED |
| Structural-conflicting records (T2) | 100 | 100: `succession_will_validity` 55 + `demand_made` 45; **all 100 bind both polarities to the SAME person (P1), 0 cross-person** | VERIFIED |
| hma-27 expected (T2) | 200, H1+H3 only | 200, all in HMA part (EN H1 40 + H3 40, KN/RM 120) | VERIFIED |
| Stridhan records flagged +Q-STR-Q-F5E2-pending | 669, zero unflagged, zero expect hma-27 | 669 binding `stridhan_claim` (STR 500 + NEG N3 100 + P5 45 + ADV A2 24); all 669 carry the flagged generator version; 0 flagged records lack `stridhan_claim`; 0 expect hma-27 | VERIFIED |
| Generator-version split (T2) | plain 1,561 / flagged 669 | 1,561 / 669 | VERIFIED |
| `pair_group` tagged pairs / records | 150 / 300 | 150 pairs × 2 records = 300; prefixes N1 100 / N3 100 / N4 100 records | VERIFIED |
| Untagged N2 pairs | 50 pairs / 100 records, "differs in three facts" | 50 pairs / 100 records (EN 40 / KN 30 / kn_roman 30) | VERIFIED (counts); reason CORRECTED, see below |
| V1 rule on tagged pairs | exactly-one-fact diff | **0 of 150 tagged pairs fail V1** (recomputed per pair) | VERIFIED (stronger than filed) |
| `demand_made` +/−/? (T2) | +469 / −195 / ?50 | +469 / −195 / ?50 | VERIFIED |
| `divorce_asked` +/− (T2) | +74 / −156 | +74 / −156 | VERIFIED |
| `violence` +/−/? (T2) | +50 / −50 / ?12 | +50 / −50 / ?12 | VERIFIED |
| `proceeding_pending_hma` +/− (T2) | +240 / −250 | +240 / −250 | VERIFIED |
| `being_filed` +/− (T2) | +100 / −100 | +100 / −100 | VERIFIED |
| `succession_share` + (T2) | +59 | +59 | VERIFIED |
| `succession_will_validity` +/− (T2) | +96 / −55 | +96 / −55 | VERIFIED |
| `birth_cert_asked` (T2+T3) | 0 | 0 | VERIFIED |
| `expected_sections` == `applies: true` ids (T2+T3) | asserted | 0 mismatches on all 2,380; max 1 `applies: false` per record (T2), 0 (T3) | VERIFIED |
| Fact polarity totals (T2) | +4,894 / −1,237 / ?120 | +4,894 / −1,237 / ?120 | VERIFIED |
| Fact polarity totals (T3) | +752 / −49 / ?0 | +752 / −49 / ?0 | VERIFIED |
| E3 `missing_from_graph` entries | 50 (all E3) | 50/50 E3 records carry a null-`section_id`, `applies: false` entry with `missing_from_graph` in the note | VERIFIED |
| EGT grounded facts | all 300 carry facts (no F5/F6 shape) | 0 EGT records with empty `facts`; top-level `in_scope: true` on all 2,230 T2 records | VERIFIED |
| sma-23 records | 30 (10/language) | 30 (EN 10 / KN 10 / kn_roman 10); all bind `judicial_separation_requested` positive, `divorce_asked` negative, `marriage_solemnized_under_sma` positive / `_under_hma` negative, `governing_act: sma` enum | VERIFIED |

### Correction 3a — N2 untagged reason (KN/RM pairs differ in TWO facts, not three)

Fix-p4 §1.3 states the N2 B-side "legitimately binds two extra facts (`residence_claim` positive, `coercive_eviction_or_lockout` uncertain) on top of flipping `violence`, so the pair differs in three facts". Recomputed by `scenario_family_id`:

- EN N2 pairs (20): diff is exactly 3 — `violence` flip + `residence_claim` positive + `coercive_eviction_or_lockout` uncertain. As filed.
- KN/RM N2 pairs (30): diff is exactly 2 — `violence` flip + `residence_claim` positive only. The B-side binds **no** `coercive_eviction_or_lockout` fact (0/15 KN B-side records, 0/15 kn_roman B-side records carry it, vs 20/20 EN).

The conclusion is unchanged — all 50 pairs fail V1 (2 ≠ 1 and 3 ≠ 1), so all 50 correctly carry no `pair_group` — but the stated reason is wrong for 30/50 pairs. **Do not quote "two extra facts" for N2 generally; it is EN-only.** The residence grounding was kept on all 50 B-sides, as filed.

### Correction 3b — `joint_property_claim` EGT split (13/13, not 20/6)

Fix-p4 §3.2 states the 326 positives are HMA H1 100 + H3 100 + H2 100 + EGT E1 "buying a house jointly" 20 + EGT E2 "our house" 6. Recomputed: HMA 300 and EGT 26 are correct, but the EGT split is **E1 13 / E2 13, all EN** (KN/RM EGT records bind `joint_property_claim` 0 times). The total 326 is unaffected; only the 20/6 split is wrong. **Do not quote 20/6.**

## 4. Validation — VERIFIED

### 4.1 Ingest `--check-data-only` — VERIFIED (re-run by this lane)

```
python3 scripts/train_v71_classifier.py --train-file data/synthetic_v8/tier2_10x.jsonl --val-file data/synthetic_v8/dev.jsonl --check-data-only
  train: records=2230 facts=6251 bound_facts=6251 bound_facts_with_proceeding=240 sections=2753 section_context=3863 (v8=2230 v7.1=0)
  OK: train=2230 val=617
python3 scripts/train_v71_classifier.py --train-file data/synthetic_v8/tier3_kn_10x.jsonl --val-file data/synthetic_v8/dev.jsonl --check-data-only
  train: records=150 facts=801 bound_facts=801 bound_facts_with_proceeding=49 sections=603 section_context=603 (v8=150 v7.1=0)
  OK: train=150 val=617
```

Both PASS, counters identical to fix-p4 §4.1, 0 malformed facts on either file.

### 4.2 Schema + cross-field validation — VERIFIED (re-run by this lane)

`validate_sample.py::validate_record` (JSON Schema against `schema_v8.json` + cross-field checks: span bounds and `span_text == text[span_start:span_end]`, `expected_sections` == `applies: true` ids, ≤1 `applies: false`, `missing_from_graph` shape, fact-key in the 68-key enum, person/proceeding references, `in_scope` ⇒ facts non-empty) run over all 2,380 records: **0 failing on both files**. The 68-key enum and 0 PRODUCER_MISSING registry (76 keys) confirm the P2 registration the negative-test claim depends on (see §8).

Dedup pass (§4.4) independently checked: the builder's tail pools are 20 EN / 12 KN / 12 kn_roman as filed, and **exactly 870 records end with a tail sentence from those pools** (EN 467 / KN 220 / kn_roman 183); no EN tail contains any banned fact-bearing word (court/divorce/gold/money/house/child/protection/case/order/law/rights/claim). Uniqueness confirmed in §1.

### 4.3 Refs check (8-gram gate) — VERIFIED (re-run by this lane, independently rebuilt inputs)

This lane rebuilt the adapted corpus and the Kaanoon temp ref from scratch (same method, own files `/tmp/verify_p4/corpus_adapted.jsonl`, `/tmp/verify_p4/kaanoon_ref.json`) and re-ran `scripts/check_ngram_leakage.py`:

```
corpus=2380 refs=436 overlap_8grams=0 max_cosine=0.76 (threshold 0.9) -> PASS
```

Per-ref file: 16-Q 16 questions, 0 shared, max cosine 0.76; Brutal-230 230, 0, 0.7382; Kaanoon 28, 0, 0.5902; maintenance fixtures 34/48/34/46, 0 each, max cosine 0.6106/0.6441/0.5934/0.6029. All identical to fix-p4 §4.3.

**Kaanoon trap — VERIFIED as fixed.** My rebuilt Kaanoon ref has 28 items with 28 distinct real ids (`KAN-E01`…`KAN-E29`, E04 absent from the heldout itself), matching `data/kaanoon_eval/heldout.jsonl` ids exactly; no `"?"` rid. It is byte-identical to Fix Lane 5's `/tmp/kaanoon_heldout_ref.json`, and my adapted corpus is byte-identical to `/tmp/fixp4_corpus_adapted.jsonl`. All 28 Kaanoon questions were actually compared.

**Minor non-gating variance (note only):** my run's top-cosine hits 2–3 name `LAYA8-FXT-0491` vs H6 (0.7473) and H5 (0.7424), where fix-p4's filed report names `LAYA8-FXT-0507` at the same cosines against the same refs. Both records are N4A near-duplicates differing only in age/city tokens absent from H6/H5, so their cosines tie; the checker picks the per-ref best by iterating a Python `set` of candidate ids (`cos > best[0]`, strict), whose order varies run to run. Gate values (0 shared 8-grams, max cosine 0.76, per-ref maxima) are identical. Do not quote either synthetic id as *the* top hit; the cosine values are the stable fact.

## 5. Failing-test fix — VERIFIED

Test: `tests/test_balanced_grouped_corpus.py::test_balanced_split_eliminates_zero_denied_and_keeps_dev_disjoint`.

**Baseline (unmodified working copy, this lane):** `python3 -m unittest tests.test_balanced_grouped_corpus` → exactly one failure, `AssertionError: False is not true : Missing denied examples for fact family_court_established`. No other assertion fails — every issue, every other fact, and all five conflicting facts already pass. As filed.

**Patch replication (this lane, own script `/tmp/verify_p4/replicate_failing_test.py`):** the spec dict was extracted literally from fix-p4 §5's code fence (so the spec under test is exactly the filed one), appended to `BALANCED_SPECS` in-memory only, and the test's assertions replicated exactly (`repeats_per_lang=5`, dev-disjointness, `n_skipped == 0`, denied coverage for every issue/fact, conflicting coverage for the five facts):

```
BASELINE failures: ['Missing denied examples for fact family_court_established']
BASELINE added_balanced_rows: 222
PATCHED failures: []
PATCHED added_balanced_rows: 237
PATCHED new-spec rows: 15 by lang: {'en': 5, 'kn': 5, 'kn_roman': 5}
PATCHED family_court_established denied rows: 15
RESULT: PASS
```

All numbers match fix-p4 §5 exactly. All 15 new rows bind `family_court_established` denied with `money_fact`/`maintenance_asked` supported, as the spec states. `BALANCED_SPECS` was restored in-memory after the run and no working-copy file was modified (verified: `git status` for `scripts/build_balanced_grouped_corpus.py` is unchanged from its pre-existing modified state).

## 6. Handoff-only sections (33 of 34) — VERIFIED

The 34-section list in fix-p4 §3.5 matches Lane E §3.7 exactly (same 34 ids). Recomputed from the built files: **only `sma-23` appears in `expected_sections` across Tier 2 + Tier 3, 30 records**; the other 33 appear nowhere — not even in `section_context`.

Probe spot-checks (this lane, own script `/tmp/verify_p4/probe_spot.py`, same method as filed — `tests/recall_eval.py::predict_sections_from_stage1` with generous gold Stage-1 labels, all FACTS `unknown` unless listed, issues `requested`, enums incl. `governing_act`, through the real Stage-2 path). 8 probes, all reproduce exactly:

| Probe | Filed | Recomputed |
|---|---|---|
| sma-23 D2 shape | exactly `['sma-23']` | `['sma-23']` |
| sma-27 divorce (SMA) | `['hma-13']` | `['hma-13']` |
| sma-24 void, no `nullity_asked` | `[]` | `[]` |
| sma-24 void + `nullity_asked` | `['sma-24']` | `['sma-24']` |
| sma-22 restitution (SMA) | `['hma-9', 'sma-22']` | `['hma-9', 'sma-22']` |
| sma-36 interim maintenance (SMA) | `['bnss-144', 'hma-24']` | `['bnss-144', 'hma-24']` |
| sma-37 alimony (SMA) | `['hma-25']` | `['hma-25']` |
| pwdva-23 interim | `[]` (suppressed) | `[]` |

The sma-24 unblocker premise is also confirmed: `nullity_asked` is in neither `FACTS` (64) nor the schema `fact_key` enum (68 keys). The generate-vs-handoff decision rule (generate only where the probe emits the section exactly) is therefore correctly applied to sma-23, and the 33 handoff-only calls stand on probe evidence. (The remaining 25 handoff-only probe results were not individually re-run; the 8 re-run here cover the generate decision, the wrong-act route, the nullity unblocker, the bleed, the interim/alimony routes, and the deliberate suppression — the load-bearing cases.)

## 7. P5.6 keys — VERIFIED; 1-key variance resolved in Fix Lane 5's favour

Registry: `docs/graph10x_fact_key_registry.json`, 195 keys, as filed.

This lane replicated the accessor-pattern method twice. A loose per-line variant (key quoted on a line containing `proved_true`/`is_denied`/`fact_value`/`facts.get`/`facts[`/`_as_enum`) gives **152** consumed — it over-counts, because it credits keys that merely share a line with an accessor call for a *different* key, and it misses genuine multi-line reads. A strict **value-read** variant (key as the 2nd argument of `proved_true`/`is_denied`/`fact_value`/`_as_enum`, or in `facts.get("key")` / `facts["key"]`, allowing newlines between tokens) gives **exactly 150 consumed / 45 unconsumed, with sets identical to Fix Lane 5's `/tmp/fixp4_keys.json`** — same 150 consumed, same 23 with-producer, same 22 without.

| Item | Filed | Recomputed |
|---|---|---|
| Consumed | 150 | 150 (value-read replication, set-identical to filed) |
| Unconsumed | 45 | 45 |
| Unconsumed with producer | 23 | 23 — all 23 have a non-null `producer` field in the registry |
| Unconsumed without producer | 22 | 22 — all 22 have `producer: null` in the registry |
| 12 PRUNE / 7 KEEP+WIRE / 3 FIX REGISTRY | filed per key in §3.6 | **set-equal to the 22 no-producer keys**; every key's decision is filed in the table |
| 3 FIX REGISTRY keys (`existing_order_enforcement`, `lump_sum_settlement`, `restitution_asked`) | producer null in registry but keys ARE in FACTS (64) — stale registry field | Confirmed: all three are in `FACTS`; registry `producer` is null for all three |

**Why the 1-key variance exists (Lane F 151 vs Fix Lane 5 150).** Lane F published no key list, so its single differing key cannot be identified from published artifacts — that part is UNRESOLVABLE from the record, and this lane does not guess it. The mechanism is established, though: the only keys any accessor-pattern variant disagrees on are the 4 **missing-list-only** keys — `state_name`, `state_provision`, `date_of_death`, `marriage_date` — which the graph never value-reads: they appear only as `missing=[...]` / `missing_facts=(...)` / `_needs_fact(..., [...])` list contents (e.g. `missing=["state_name", "state_provision"] if not proved_true(facts, "state_law_identified")`; the graph reads `state_law_identified`, `date_of_death_known`, `marriage_date_known` instead). A per-line pattern credits them (my loose variant: 152); a value-read pattern does not (150). Lane F's 151 sits inside that pattern noise. Under the value-read definition — the definition that decides whether a route's disposition can depend on the key — **150 is correct**, and the variance changes no decision: all four candidates are PRUNE keys whose values no route reads. The filed caveat is also correct: the pattern misses harm-map / `_subject` / date-field consumers, so 45 is an upper bound (Lane 01's mechanical extraction found 175 consumed).

The 12/7/3 decisions are filed as a patch spec, not actions taken — verified: the registry was not modified (still 195 keys; the 3 FIX REGISTRY keys still carry `producer: null`).

## 8. Stale `validate_sample.py` negative test — VERIFIED in substance, CORRECTED on attribution

Running `python3 data/synthetic_v8/validate_sample.py` as-is on the clean tree exits 1 with exactly the filed failure:

```
PASS: sample_en.json / sample_kn.json / sample_kn_roman.json / sample_oos_en.json
FAIL: negative test 'succession_share fact_key' was NOT rejected
PASS (correctly rejected): negative test 'fabricated section_id for missing keyword' (3 error(s))
VALIDATION FAILED
```

The cause is as filed: Fix Lane 3 (P2) registered producers for `succession_share` / `succession_will_validity`, they are now in the 68-key schema enum (registry 76 keys, 0 PRODUCER_MISSING), so the negative test's premise is stale. The script reads only `samples/` + `schema_v8.json` — the Tier 2/3 files cannot cause this failure; it fails on a clean tree. **Correction on attribution:** the quoted stale phrase "One of the 28 v7.1 fact keys" is **not** in `validate_sample.py`'s docstring (grep finds no such string there). It is the `description` of the `fact_key` enum in `data/synthetic_v8/schema_v8.json` (line 1053: "One of the 28 v7.1 fact keys (src/laya_v7_classifier.py FACTS, in schema order). Keys needing a producer that does not exist yet (succession_share, succession_will_validity, adoption_asked) are deliberately NOT in this enum…"), which is indeed stale on both counts (enum now 68 keys; both succession keys are in it). The validator's own docstring staleness is the PRODUCER_MISSING list ("succession_share, succession_will_validity, adoption_asked are rejected by construction"). Substance VERIFIED; location CORRECTED — the stale text lives in the schema, not the validator.

## 9. Additional finding — P5.3 ingest-counter patch spec (§3.3): CORRECTED, already applied

Fix-p4 §3.3 files the ingest counter fix as "filed, not applied": "`is_conflicting_record` in `scripts/ingest_v8.py` counts conflicting records structurally but reads `subject_id`, which v8 facts do not carry (they carry `person_id`). Change the counter to read `person_id` so these 100 records are counted."

That description matches **neither** HEAD **nor** the current working copy:

- **HEAD (a0a1ecb)** has no `is_conflicting_record` function at all. Its `check_minimums` counts conflicting as flat `state == 'conflicting'` labels (`sum(1 for r in accepted for f in facts if f.get("state") == "conflicting")`) — a count that can never exceed 0, since the canonical polarity enum has no `'conflicting'` value.
- **The current working copy already contains the structural counter** (uncommitted diff vs HEAD; also present in `notebooks/hardcore-kernel/scripts/ingest_v8.py` and `notebooks/hardcore-data/scripts/ingest_v8.py`). It reads `person_id`, and its comment cites "Fix Lane 5 (P5.3) / Lane 1 rebuild (2026-11-30)".

So the fix Fix Lane 5 filed as "not applied" **is already in the tree**. The rebuild lane must NOT re-apply the filed spec blindly.

Two further points on the applied code:

1. **The filed spec as written is insufficient.** It says only "change the counter to read `person_id`". The applied code *also drops the ≥2-persons test* — and that drop is required: all 100 Tier 2 structural-conflicting records bind both polarities to the **same** person (P1; verified in §3, 0 cross-person). A literal `subject_id`→`person_id` swap keeping a cross-person test would still count 0. The applied code is the correct stronger form; the filed text understates the change.
2. **Substance verified:** `check_minimums` on the normalized Tier 2 + Tier 3 records counts exactly **100** conflicting (`conflicting_fact_labels: required 300, actual 100, pass False` — the ≥300 minimum remains a known gap, as the note says). On raw (unnormalized) records it counts 0, because the counter reads `state` and raw facts carry only `polarity`; that is within `check_minimums`' own contract (its docstring requires normalized input — `normalize_record` maps polarity→state), not a bug in the counter. One stale string remains: the counter's note still says "same key, cross-person supported vs denied" while the code no longer requires cross-person.

Related premise verified in §3.4: `dev.jsonl` (617 records) contains 0 records binding `birth_cert_asked`, `in_scope`, or `joint_property_claim` — the P5.4 Pass-0 patch-spec premise holds.

## 10. Exclusion list — what does NOT enter training data

**Hard exclusions (do not use as filed):**
- **Tier 3, all 150 records** — PENDING-VERIFICATION. Native-speaker check still open; every record carries the flag in `generator_version` (§2). Do not count as verified training data until checked.
- **The 50 N2 pairs (100 records) as minimal pairs** — the records themselves are valid violence affirmed/denied contrasts with denied facts bound, but they are NOT strict one-fact minimal pairs under V1 (EN diff 3, KN/RM diff 2; §3, correction 3a). Do not use them as minimal-pair training signal; use them only as contrasts.
- **The P5.3 patch spec as filed (§3.3)** — SUPERSEDED. The counter fix is already in the working copy in a stronger form (§9). Do not re-apply the filed text; a literal re-application that restored a cross-person test would under-count (0 instead of 100).
- **The corrected statements, not the records:** do not quote the N2 "two extra facts" reason generally (EN-only), the JPC E1/E2 "20/6" split (actual 13/13), the "validator's docstring" location for the stale 28-key phrase (it is the schema's `fact_key` description), or either top-cosine-hit synthetic id (0491 vs 0507 tie) as *the* top hit.
- **The 33 handoff-only sections** — no records were generated for them; there is nothing to exclude, and no classifier label for any of them exists in this data. Do not train them from these files.
- **The 12 PRUNE / 7 KEEP+WIRE / 3 FIX REGISTRY decisions** — filed specs, not executed actions. The registry is unmodified. Do not treat any key as pruned or wired until the rebuild lane acts on the filed table.

**Conditional / flagged (enter only with the caveat attached):**
- **669 Tier 2 + 50 Tier 3 stridhan-flagged records** — verified as built, but every one carries the undecided Q-STR/Q-F5E2 dependency via `generator_version` (`+Q-STR-Q-F5E2-pending`). They are usable only under the filed D1-A / bns-316-demand-gate convention; if Q-STR/Q-F5E2 is decided the other way, all 719 must be re-reviewed. The flag makes them greppable; do not strip it.
- **The §1.2 Empty-GT convention** (top-level `in_scope: true` + bound `in_scope` negative on E2/E3 shapes) is a deliberate, flagged convention awaiting ratification (§3.1 options 1/2). The records verify as built; the loader-derivation question is the rebuild lane's call, not a data defect.
- **The 60 `family_court_established`-denied records** are the failing-test fix's corpus-side grounding (§5); do not move them out of train (per §3.4).

**Everything else in Tier 2 (2,230 records) and the Tier 2 invariants verified above enters training data** as filed, subject to the Tier 3 exclusion and the stridhan flag caveat.

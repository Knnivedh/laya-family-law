# Fix — Rebuild + Verify (Lane 1, 10x accuracy push)

**Lane:** 1 (rebuild + verify). **Date:** 2026-11-30. **Working copy:**
`~/workspace/laya-v71-work`, branch `graph-10x`, local only (no GitHub push
possible). **Report file:** `docs/hardcore/gap-hunt-10x/fix-rebuild-10x.md`.

**Inputs (read-only, SHA-256 snapshot 2026-11-30 02:24:52Z, files stable
since):**

| file | records | sha256 (first 16) |
|---|---|---|
| `data/synthetic_v8/merged_post_f4.jsonl` | 3,857 | `b4e76d8dd84c00ad…` |
| `data/synthetic_v8/tier1_10x.jsonl` | 4,200 | `4284e24070d41ac…` |
| `data/synthetic_v8/tier2_10x.jsonl` | 2,230 | `b69fd713f926371c…` |
| `data/synthetic_v8/tier3_kn_10x.jsonl` | 150 | `f4b85415f193ff89…` |

No id collisions and no `scenario_family_id` collisions across files; no
in-file duplicate ids. Loader `--check-data-only` passes on tier1, tier2,
tier3 individually.

**Outputs (new files only — the old corpus/split, the graph and the loader
inputs are untouched except for the two ordered code changes in §6/§7):**

| file | content |
|---|---|
| `data/synthetic_v8/merged_post_10x.jsonl` | **10,087** records (sha `68414b370fa38a4b…`) |
| `data/synthetic_v8/train_10x.jsonl` | **9,466** records |
| `data/synthetic_v8/dev_10x.jsonl` | **621** records |
| `data/synthetic_v8/tier2_hma27_held.jsonl` | 200 held tier2 records (Q-F5E2, §2) |
| `data/synthetic_v8/tier3_kn_10x_quarantined.jsonl` | 150 records, verbatim copy of tier3 (sha-verified) |
| `docs/hardcore/gap-hunt-10x/merge_10x_manifest.json` | merge manifest |
| `docs/hardcore/gap-hunt-10x/merge_10x_reid_map.json` | re-id / re-family maps (both empty) |
| `data/synthetic_v8/train_dev_split_10x_manifest.json` | split manifest |
| `docs/hardcore/oracle/corpus_oracle_v44_post_10x.json` | new oracle ceiling (§4) |

**Headline numbers:** merged **10,087** · train **9,466** / dev **621** ·
new oracle ceiling **5,914/10,087 = 58.63%** (old: 2,277/3,857 = 59.04%) ·
full test suite **599 tests OK** · leakage **0 shared 8-grams** vs all 7
reference files (436 refs), max cosine **0.7746 < 0.80**.

---

## 1. Merge — `scripts/merge_post_10x.py`

```
merged_post_f4: 3857 read, 3857 merged
tier1_10x:     4200 read, 4200 merged
tier2_10x:     2230 read, 2030 merged   (200 hma-27 held, §2)
merged=10087 held_hma27=200 quarantined_tier3=150
id collisions re-id'd: 0; family collisions renamed: 0
merged_per_language: en 3755 / kn 3291 / kn_roman 3041
```

- Dedup: ids deduplicated across inputs (re-id on collision, map filed —
  0 collisions); `scenario_family_id` namespaced **only** on genuine
  cross-file collision (family sets compared per source file first — a
  family id recurring within one file is normal, not a collision; the
  first run of this script had this bug and split families, it was fixed
  before the final run). Verified after the run: family-size multiset
  identical to sources excl. held; **1,128 families**; 0 duplicate ids.
- Merged P5 fact counts (bound facts): `birth_cert_asked` 15 positive;
  `in_scope` 160 positive / 255 negative; `joint_property_claim` 126
  positive / 5 negative. `merged_empty_expected`: 970 records.
- Flat `in_scope` on the merged corpus via the loader (§6):
  supported **150**, denied **330** (= 255 bound negatives + 75
  top-level-False records), unknown 9,607. (Bound positive facts are
  160 across 150 records — 10 records bind `in_scope` positive twice,
  two persons/proceedings; the derivation picks one fact per key, so
  flat supported = 150. No record binds `in_scope` both polarities.)
- Flat `birth_cert_asked`: 15 supported. Flat `joint_property_claim`:
  126 supported / 5 denied.
- A first merge run (9,932 records) is **superseded**: it quarantined
  the 155 succession records under the coordinator's earlier follow-up.
  CHECK 2 (§3) reversed that; the corrected re-merge is the 10,087 file
  and the stale `tier2_succession_held.jsonl` was deleted by the script.
  The stale split built from the 9,932 file (train 9,330 / dev 602) is
  likewise superseded.

### Tier composition (measured, not from plan)

- **Tier 1 (4,200):** clusters multi_issue 900, residence_lockout 800,
  maintenance_enforcement 700, custody_welfare 700, divorce_stage 600,
  silence (no `cluster` key at all) 500. Languages EN 1,650 / KN 1,300 /
  kn_roman 1,250. 30 families, sizes 25–252. 1,393/4,200 records share a
  `question_text` with another record (max multiplicity 23); 89 texts
  span >1 family. Distinct fact keys 30. hma-27: 0.
- **Tier 2 (2,230):** STR 500 + EGT 300 + NEG 400 + ADV 500 + HMA 400 +
  P5 130. Clusters joint_property_stridhan 969, scope_negation_role 515,
  divorce_stage 228, custody_welfare 268, maintenance_enforcement 224,
  residence_lockout 26. Languages EN 930 / KN 650 / kn_roman 650. 569
  families of size 5 (one singleton `SF-T2-ADV-A4P-003`); 30 families
  (`SF-T2-ADV-A2-*`) span 4–5 clusters by design. All top-level
  `in_scope: true`. Empty `expected_sections`: 655.
- **Tier 3 (150):** all `cluster: multi_issue`, KN 100 / kn_roman 50,
  33 families of 5. Shapes R+C 51 / D+S+M 50 / R+P 49. Marked pending
  native-speaker check (`generator_version` contains
  `kannada_check_needed`).

## 2. hma-27 in Tier 2 — HELD, all 200 (Q-F5E2, not D1-A)

**Decision (coordinator, sharpened CHECK 1, 2026-11-30 08:01:49 IST,
Lane 7):** distinguish the two dependencies.

- D1-A (decided, verified from FAO (FC) 29/2022, HP HC, 31 Dec 2025)
  settles only **WHEN** s.27 can be applied (application during
  pendency of an HMA proceeding), not **WHAT** property it covers.
- Q-F5E2 (undecided) is "property acquired after marriage → hma-27?" —
  s.27 on its text covers property "presented at or about the time of
  marriage".

**Finding:** ALL 200 tier2 hma-27 records (H1 pending 100 + H3
being-filed 100; EN 80 / KN 60 / kn_roman 60) have the Q-F5E2 fact
pattern verbatim: *"We bought a flat together during our marriage"*
(EN) / KN *"ಮದುವೆಯ ಸಮಯದಲ್ಲಿ ನಾವು ಜಂಟಿಯಾಗಿ ಒಂದು ಫ್ಲಾಟ್ ಕೊಂಡೆವು"* — a
flat bought jointly **during** the marriage, divorce pending, share to
be divided. **0** mention presented/gifted/wedding property. Their own
`section_context` conditions assert *"property was presented at or
about the time of the marriage"*, which the question text does NOT
support — **a Fix Lane 5 labelling inconsistency**, filed here for the
coordinator/legal reviewer.

**Conclusion: all 200 depend on undecided Q-F5E2, not only on decided
D1-A; NONE trains as-is.** They are held verbatim in
`data/synthetic_v8/tier2_hma27_held.jsonl` (200 records, 0 in the merged
corpus — verified). H2 records (100, `joint_property_claim` positive,
`expected: []`, contemplated-only) carry no hma-27 label and are
unaffected — they train as-is and 5 of them are in dev (§5).

**Held families (40):** `SF-T2-HMA-H1-000`…`007`, `SF-T2-HMA-H3-000`…`007`,
`SF-T2-HMA-KN-H1-000`…`005`, `SF-T2-HMA-KN-H3-000`…`005`,
`SF-T2-HMA-RM-H1-000`…`005`, `SF-T2-HMA-RM-H3-000`…`005`. Record ids
are in the held file itself (one record per id, no re-id).

**Zero-stridhan check VERIFIED:** 669 tier2 records bind
`stridhan_claim`, all carry
`provenance.generator_version = "fix-p4-tier2-10x-1.0+Q-STR-Q-F5E2-pending"`,
**0** expect hma-27; the 200 hma-27 records bind `stridhan_claim` 0
times.

## 3. Succession keys — TRAIN AS-IS (coordinator CHECK 2)

**Decision (coordinator, 2026-11-30 08:01 IST):** supersedes the earlier
follow-up that ordered quarantining them. Tier 2 binds
`succession_share` and `succession_will_validity` on the will-validity /
E3 out-of-scope shapes; if all bindings are on records with
`expected_sections == []`, they train as-is (facts bound, no section —
legitimate).

**Verified on the MERGED corpus** (manifest section
`succession_verified_train_as_is`): union **155 records** — 59
`succession_share` / 96 `succession_will_validity`, 0 overlap; **all
155** have `expected_sections == []`, top-level `in_scope: true`,
bound `in_scope` negative, cluster `scope_negation_role`, and
`section_context` entries with `section_id: null` (note: `section_context`
is a **list** of dicts on tier2 records, not a dict — the earlier
"section_id: null" shorthand was shape-imprecise; the substance, no
route, is unchanged). They train as-is. Count correction: the
follow-up's "210 records" is 59 + 151 bound **facts**, not records.

## 4. Tier 3 quarantine — do not train on unchecked Kannada

`data/synthetic_v8/tier3_kn_10x.jsonl` (150 records) is marked pending
native-speaker check. **None of it is in train or dev.** Copied verbatim
to `data/synthetic_v8/tier3_kn_10x_quarantined.jsonl` (sha256-verified
equal to source). Revisit only after the native-speaker check lands.

## 5. Train/dev split — `scripts/build_10x_train_dev_split.py`

Same seed **20261130**, same group-disjoint family rule as
`scripts/build_v8_train_dev_split.py`, ~600 dev. Three adaptations,
forced by the merged corpus (filed in the script docstring + manifest):

1. **Multi-cluster families** (30 `SF-T2-ADV-A2-*`) assigned their
   majority cluster for stratification; the family itself is never split.
2. **Split units = union-find components** of families linked by
   identical normalised `question_text` (tier1 reuses template texts
   across families — family-grouping alone left 73 exact-text
   dev/train overlaps on the first run). 1,128 families → **1,120
   units**; the two multi-family units are large (751 and 680 records)
   and therefore train-only.
3. **P5 dev-coverage floors, fix-p4 §3.4 (Pass 0, whole families):**
   `birth_cert_asked` ≥10 records, `in_scope` ≥25 records,
   `joint_property_claim` **positive** ≥25 records in dev. Floors count
   **records** (not bound facts) and are minimums. Candidate units are
   chosen by most key-records (tie: smallest unit).
   **A4D guard:** units carrying a `family_court_established` DENIED
   bound fact **never enter dev** — 13 units / 60 records stay in train
   (enforced in the base passes and the P5 moves alike, asserted as a
   hard check).

**Final split — SPLIT OK, all checks pass:**

| | train | dev |
|---|---|---|
| records | 9,466 | **621** |
| families / units | 1,040 families | 88 families / 88 units |
| per language | EN 3,540 / KN 3,104 / kn_roman 2,859 | EN 215 / KN 205 / kn_roman 201 |
| per cluster (record labels) | — | custody 184, residence 109, joint_property 104, divorce 65, maintenance 68, multi_issue 41, scope_negation 50, silence **0** |

- Checks: `no_family_crosses` ✓ · `zero_exact_text_overlap` ✓ (0) ·
  `dev_total_in_range` ✓ (621 ∈ [570, 630]) · `dev_per_language_min` ✓
  (all ≥180) · `p5_floors_met_in_dev` ✓ · `a4d_denied_absent_from_dev` ✓ (0).
- P5 dev counts (records): `birth_cert_asked` **10** (floor 10, exactly
  met — all 10 from family `SF-SCP-10`, moved in by the P5 pass),
  `in_scope` **30** (floor 25; 15 positive / 15 negative bound facts;
  the P5 pass added family `SF-SCP-04` with 10, the base split already
  held 20), `joint_property_claim` **27 positive** (floor 25 — the P5
  pass added families `SF-T2-HMA-H2-000`…`004`, 5 each; the base split
  already held 2).
  20 dev records are in the F5 sample ids.
- 8-gram train/dev overlap (filed measurement, not a gate — same
  limitation as the original split): 7,964 shared types; median shared
  fraction 0.917; 190/621 dev records share 100% of their 8-grams with
  train. Template reuse means dev measures template-grammar + label
  learning, not unseen generalisation.
- Loader `--check-data-only` exits 0 on both new files: train 9,466
  records (train=8,519 val=947), dev 621 records (train=559 val=62).

**Split history — three superseded runs, filed so the churn is auditable:**

1. First corrected run: dev 525, kn 170 / kn_roman 156 — **failed**
   `dev_total_in_range` + `dev_per_language_min`. Cause: P5 swap-outs
   (largest-first) removed big dev units to make room, dropping dev
   below the minimums — and removed the only tier1 dev family
   (`T1-SF-custody_triple-pending-hma`, 150 records). Fix: added
   **Pass 3 (refill)** — top dev back up with the smallest fitting
   train units, preferring under-target clusters and short languages.
2. Second run (refill added): dev 570, all checks passed — but dev
   still had **0 tier1 records** (the refill picks small units; the
   150-record family could not re-enter under the language caps).
   Fix: smallest-first swap-outs (remove only as much as the breached
   cap needs).
3. Third run (smallest-first): dev 584, all checks passed, tier1
   preserved (150 records) — but P5 swap-outs had evicted **34 units**
   (plain smallest-first removed units that did not contain the
   breaching language at all). Fix: **targeted swap-outs** — units
   containing the breaching language(s) first, smallest first within
   that group.
4. Final run (above): dev 621, 88 families, 25 swaps (18 out + 7 in),
   tier1 preserved, 0 refill moves needed.

**Caveats (filed, not failures):**

- **Tier 1 in dev is one family only:** `T1-SF-custody_triple-pending-hma`,
  150 records (24% of dev). The other 29 tier1 families are too large
  for the per-cluster dev targets / language caps, or sit inside the two
  giant train-only units. Dev therefore measures Tier 1 through a
  single custody template family; custody is over-represented in dev
  (184/621 = 30%).
- **Silence cluster dev = 0:** the 500 tier1 silence records sit in
  units of 60/80/120 records that cannot fit the language caps. Same
  structural limitation as the stale split.
- Dev EN is exactly at the language cap (215). Dev total 621 is near the
  top of the [570, 630] band.

## 6. New oracle ceiling — graph v4.4, pinned runner

```bash
python3 docs/hardcore/oracle/run_corpus_oracle_v43.py \
  --input data/synthetic_v8/merged_post_10x.jsonl \
  --out docs/hardcore/oracle/corpus_oracle_v44_post_10x.json
# n=10087 exact=5914 agreement=0.5863
```

**New ceiling: 5,914/10,087 = 58.63%** (old: 2,277/3,857 = 59.04%).
Per-language: EN 2,007/3,755 (53.5%), KN 2,032/3,291 (61.7%), kn_roman
1,875/3,041 (61.7%). Mismatches: 4,173 records.

- Adds (top): hmga-1956-s6 1,210; pwdva-18 983; bnss-144 672; pwdva-22
  261; pwdva-19 256; pwdva-17 192; pwdva-20 139; hma-13 98; hma-24 85;
  welfare-principle 70; hma-26 70; bns-316 50; hma-13b 30;
  births-deaths-act-1969 15; gwa-1890 1.
- Drops (top): gwa-1890 449; pwdva-18 333; hma-13 195; bnss-144 187;
  pwdva-20 126; welfare-principle 119; bnss-144-3 74; bnss-146 69;
  hmga-1956-s6 61; bns-316 45; pwdva-12 30; sma-23 30; sma-28 25;
  hma-10 25; pwdva-21 20; hma-11 20; hma-12 20; hma-24 20;
  jj-adoption-s61 20; mwpsc-4 10; hama-19 10; pcma-2006-s3 10;
  pcma-2006-s12 10; rbd-1969-s13 10; rbd-1969-s15 5.
- Reading: the ceiling **fell 0.41 pp** in percentage while the corpus
  grew 2.6× — the new tiers add harder cases (notably the hmga-1956-s6
  age-gate and pwdva-18/22 shapes dominate both adds and drops). The
  ceiling is a graph-vs-labels measure, not model accuracy; the 70%
  target is still not reached by the oracle.

### Oracle drift fix (Lane 7) — applied BEFORE this run

A fresh F4-oracle re-run no longer reproduced the filed adds tables:
bnss-144 adds were 155, not 298. Root cause (bisect-proven by Lane 7):
P2's FACTS expansion (28→64) — the runner filled absent keys with the
literal string `"unknown"`, and `derive_dead_keys._str("issuing_forum")`
treated that as a real forum, fabricating a structured `existing_orders`
entry that engaged the double-recovery guard and dropped bnss-144 on
exactly the 143 C3a records. Exact counts were unaffected (2,277 still
reproduced); harness-only, not a runtime bug.

**Fix** (`docs/hardcore/oracle/run_corpus_oracle_v43.py`): pinned
`HARNESS_FACTS` to the explicit 28 v7.1 heads (divorce_asked …
in_scope; first 28 of FACTS, verified against
`git show HEAD:src/laya_v7_classifier.py`), with an assert
`tuple(FACTS[:28]) == HARNESS_FACTS`, and
`facts = {k: "unknown" for k in HARNESS_FACTS}`; docstring notes the
pin. (The alternative `_str` fix was not used — the harness-only pin
has zero runtime blast radius.)

**Verification:** the pinned re-run on the old corpus reproduces the
filed `docs/hardcore/oracle/corpus_oracle_v44_post_p1.json` **exactly**
— n, exact 2,277, agreement 0.5904, per-language (EN 535/1,255, KN
937/1,401, kn_roman 805/1,201), adds, drops, and the full 1,580-record
mismatch list identical; bnss-144 adds back to 298. The new-ceiling run
above used the pinned runner.

## 7. Loader change — §1.2 empty-GT convention RATIFIED (option 1)

**Decision (coordinator, 2026-11-30 08:01 IST):** top-level
`in_scope: true` + bound `in_scope` negative on E2/E3 shapes is the
canonical v8 encoding of a denied in-scope decision. Implement the
loader flat-derivation change; do NOT use the flat-format alternative.

**Premise correction (file in the record):** the loader never read the
top-level field at all — `derive_flat_facts_with_provenance` builds
flat only from bound facts (and `load_corpus_jsonl` did not even pass
top-level `in_scope` in). Bound `in_scope` negative already mapped to
flat `denied`. The actual gap was records with **no** bound `in_scope`
fact and top-level `in_scope: false` (75 base out-of-scope records with
empty facts) falling through to `"unknown"`.

**Change** (`src/laya_v7_classifier.py`): after the bound-fact loop in
`derive_flat_facts_with_provenance`, if `"in_scope" not in flat and
record.get("in_scope") is False` → flat `"denied"` with provenance rule
`top_level_in_scope_false`; `load_corpus_jsonl` now passes
`"in_scope": raw.get("in_scope")` into the derivation. Bound facts
still win. Top-level True deliberately does **NOT** map to
`"supported"` (would flip ~9k unknown labels; not ordered — open
question for the coordinator, §11).

**Measured before/after on the merged corpus:** flat `in_scope`
{unknown 9,682, supported 150, denied 100} → {unknown 9,607,
supported 150, denied **330**} — exactly +75 from the top-level-False
records on the stale file, and 330 = 255 bound negatives + 75
top-level-False on the final file. Four shapes verified directly:
bound-neg + top True → denied; no bound + top False → denied; no bound
+ top True → unknown; bound-pos + top True → supported. Oracle path is
unaffected (the runner uses ingest `flatten_facts`, not the loader).

**Tests:** new class `TestLane1InScopeTopLevelFallback` (4 tests) in
`tests/test_v8_loader.py`, all passing. One existing test needed
updating to the new semantics:
`test_f6_no_key_all_unknown_after_fix` previously asserted the 75
zero-facts records were exactly the all-unknown records; they are now
all flat-`denied` (all 75 are top-level False), so the test now asserts
that plus the general rule (all-unknown = zero-facts records whose
top-level `in_scope` is not False — currently an empty set). Full
`test_v8_loader.py`: 25 tests OK.

## 8. Ingest conflicting counter — P5.3 / §3.3 (verified, note fixed)

**Applied code (already in the working copy, verified in place — do not
re-apply the filed spec as written):** `scripts/ingest_v8.py::
is_conflicting_record` (inside `check_minimums`, runs on NORMALISED
records): `f.get("subject_id")` → `f.get("person_id")` (no v8 fact in
any file carries `subject_id` — 0 everywhere — so the old counter could
never fire) **AND** the `len(persons) >= 2` test dropped. The drop is
required: all 100 structural-conflicting tier2 records bind both
polarities to the **SAME** person (P1), so a literal swap keeping the
cross-person test would still count 0. The P4 verification lane
confirms this exact code counts exactly 100 on normalised Tier 2+Tier 3
records.

**Measured counts (new counter, normalised records):** base 5, tier1
457 (= 446 cross-person per fix-p3 + 11 same-person), tier2 100;
**merged 562 = 5 + 457 + 100 — passes the ≥300 minimum.**
`conflicting_fact_labels: {required: 300, actual: 562, pass: true}`.
`conflicting`-polarity **values** remain 0 in every file (by enum
design — the counter is structural, same key bound both polarities);
no new conflicting-polarity records were generated.

**Note-text fix (this lane):** the `check_minimums` note still said
"cross-person"; corrected to "same key, both polarities bound —
same-person or cross-person; the P5.3 counter drops the persons test
because all 100 tier2 conflicting records bind both polarities to the
SAME person P1". String-only change; count re-verified at 562 after it.

## 9. Balanced-builder spec — §5 / §3.7 (applied, test passes)

Added `bal_no_family_court_magistrate` to `BALANCED_SPECS` in
`scripts/build_balanced_grouped_corpus.py` (spec text verbatim from
fix-p4 §5; EN/KN/kn_roman templates; cluster `bal_forum`; facts
`family_court_established: denied`, `money_fact` /
`maintenance_asked: supported`; issue maintenance requested).

Previously-failing test now passes:
`tests.test_balanced_grouped_corpus.BalancedGroupedCorpusTests.test_balanced_split_eliminates_zero_denied_and_keeps_dev_disjoint`
→ OK. This resolves the "1 known failure" from fix-p2: the corpus
records alone did not fix it (the test builds from `BALANCED_SPECS`,
not the corpus); the builder spec does. Fix-p4's in-memory verification
predicted exactly this: 15 new rows (5/language), all binding
`family_court_established` denied.

## 10. Registry reconstruction — incident, recovery, what is/isn't identical

### What happened

While applying fix-p4 §3.6 FIX REGISTRY, a `json.dump` reformatted
`docs/graph10x_fact_key_registry.json` (252-line diff vs HEAD, mostly
formatting), and a subsequent `git checkout --` reverted the file to
HEAD: **195 keys → 181 keys**, destroying Fix Lane 3 (P2)'s uncommitted
registry work (14 new entries + producer fields on 48 P2 keys). No other
copy existed (the staging copy was also 181 keys; no copy in `/tmp`).
Impact check at the time: `tests.test_graph10x_fact_keys` (10 tests) and
`tests.test_fix_p2_producers` (29 tests) still PASSED with 181 keys —
the loss was real work, not a suite break.

### How it was rebuilt

Script: `docs/hardcore/gap-hunt-10x/reconstruct_registry_lane1.py`
(copied from the `/tmp` working script so the reconstruction is
reproducible from the repo). Method:

- **Safety first:** the script asserts the `json` round-trip of the
  181-key file is byte-identical before touching anything
  (`json.dumps(indent=2, ensure_ascii=False)` reproduces it exactly —
  the earlier "reformat" was P2's own content changes, not whitespace
  churn). All edits are in-memory dict updates + one dump.
- **14 new entries** inserted at alphabetical positions, from fix-p2
  §1 + lane-e + `data/synthetic_v8/schema_v8.json` `fact_key_registry`
  (producer_type cross-check per key). Field order follows the existing
  style (key, meaning, fires_when, statutory_basis, verification,
  source, verification_note, producer, values where applicable).
  The 14: `minor_child_under_five`, `lockout_is_threat_only`,
  `protection_asked`, `pending_dv_proceeding`, `injury_medical_cost`,
  `marriage_void_asked`, `annulment_fraud_asked`, `void_voidable_ground`,
  `lived_apart_duration` (values `[lt_1_year, ge_1_year, unknown]`),
  `adoption_asked`, `child_marriage_relief_asked`,
  `birth_registration_asked`, `succession_share`,
  `succession_will_validity`.
- **Producer fields on all 48 P2 keys** (34 existing + 14 new) — verbatim
  strings recovered from this session's own pre-revert tool output
  where available (~20 keys, e.g. all six `forum_*`,
  `family_court_established`, `maintenance_asked`, `harm_physical`,
  `harm_economic`, `governing_act_confirmed`,
  `existing_order_statute_bnss144`, `dates_conflicting`,
  `annulment_fraud_asked`, `birth_registration_asked`,
  `child_marriage_relief_asked`, `minor_child_under_five`), otherwise
  derived from fix-p2 §1 prose + the schema-registry producer types.
- **3 fix-p4 §3.6 FIX REGISTRY producer sets applied:**
  `existing_order_enforcement`, `lump_sum_settlement`,
  `restitution_asked` → `classifier_head (laya_v7_classifier.FACTS) —
  pre-P2 head; producer field was null (stale registry, fix-p4 §3.6)`.

### Verification

- 195 keys, alphabetical order preserved, no duplicates, all required
  fields present; diff vs HEAD: 219 insertions / 37 deletions, and a
  normalised-line check proves **no content was lost** — all 37 deleted
  lines reappear with a trailing comma (the producer field added after
  them).
- `tests.test_graph10x_fact_keys` + `tests.test_fix_p2_producers`:
  **39 tests OK**.

### What is NOT byte-identical (file honestly)

- This is a **RECONSTRUCTION, not a byte-identical restore.** P2's exact
  `meaning`/`fires_when` wording for 13 of the 14 new entries is not
  recoverable from any surviving artifact (the one verbatim entry,
  `adoption_asked`, is reused as written). All 14 new entries carry
  `verification: "unverified"` with an explicit note (a reconstruction
  choice — P2's original verification values are unknown). Producer
  **types** are faithful per key (classifier_head / enum_head /
  derivation / typed_extraction / route-supplied, cross-checked against
  `schema_v8.json`); some producer **wordings** are paraphrases of
  fix-p2 §1 rather than P2's verbatim strings.
- **12 PRUNE candidates BLOCKED — do not apply:** `state_name`,
  `state_provision`, `entry_exists`, `marriage_record_act`,
  `governing_regime`, `property_type`, `relationship_to_deceased`,
  `date_of_death`, `marriage_date`, `existing_order_claimant_match`,
  `existing_order_disclosure_adjustment`,
  `existing_order_issuing_statute`. All 11 except `governing_regime`
  are in `EXTRA_CONSUMED` in `tests/test_graph10x_fact_keys.py`
  (code-consumed per that test); `governing_regime` is task-named
  (`test_task_named_keys_present`) and enum-pinned (`CODE_ENUMS`).
  Pruning any breaks the registry contract tests. Needs a coordinator
  call (fix-p4 §3.6 vs the Lane 01 contract tests conflict). All 12
  exist in the registry with producer `None`.
- **7 KEEP+WIRE deferred** (`adopter_eligible_hama`, `home_study_done`,
  `guardianship_subject`, `hama_dependant_category`,
  `mwpsc_claimant_category`, `mwpsc_election`,
  `senior_citizens_election`): needs producer implementation work
  (P2-scale), not a patch.
- Standing caveat: producer coverage is broadly incomplete anyway —
  147/195 registry entries have producer `None`, and 10 FACTS keys are
  missing from the registry entirely (`decree`, `child_fact`,
  `child_maintenance_only`, `school_fees_fact`, `stridhan_claim`,
  `stridhan_sold_or_mortgaged`, `demand_made`, `joint_property_claim`,
  `birth_cert_asked`, `in_scope`).

## 11. Test results

```bash
python3 -m unittest discover -s tests -p "test_*.py"
# Ran 599 tests in ~14s — OK (exit 0)
```

- **599 tests, 0 failures.** (Baselines: fix-p1 suite 566 OK; fix-p2
  suite 594/595 with the 1 known `family_court_established` failure —
  now fixed by the §5 builder spec, §9 — plus 4 new loader tests and
  the updated F6 test in §7.)
- The `TAUTOLOGY: gold provenance is graph-derived — refusing to score
  a pass (exit 3).` line at suite end is expected stdout, not a failure.
- Loader checks: `train_v71_classifier.py --check-data-only` exits 0 on
  `train_10x.jsonl` (9,466 records) and `dev_10x.jsonl` (621 records).

## 12. Leakage — merged corpus vs external refs

Method (same as fix-verify): `ing.check_disjointness` in-process on the
full merged corpus with `DEFAULT_REFS`, `full_corpus=all_normalized`
(10,087 records with usable text). Refs loaded: **436, 0 missing**
(16-Q 16, Brutal 230, Kaanoon 28, 4 fixtures 162). Kaanoon JSONL read
via its `text` field and real `id` per item (the fix-p4 §4.3 trap —
`rid "?"` does not apply; `load_refs` handles it).

- `refs_8gram`: **pass, shared_record_pairs 0**; per-ref-file overlap 0
  for all 7 files. **0 shared 8-grams required — met.**
- `refs_cosine`: **pass, max_cosine 0.7746 < 0.80**, worst
  `["LAYA8-TIM-0015", "test-bank/brutal-bank-v1-frozen.json", "B-116"]`
  (same base-corpus pair as the Tier 1 check).
- `family_leakage_*`: pass (canonical records carry no split labels —
  expected; the train/dev split is enforced separately by the split
  script's hard checks, §5).
- `cross_split_8gram` / `cross_split_cosine`: not run (no split labels
  in canonical records; train/dev 8-gram overlap is measured by the
  split script instead — 7,964 shared types, filed in §5).
- `sealed_hash`: **not run** — no sealed index supplied; sealed files
  were **never opened** (per the lane guardrails). Not claimed as passed.

## 13. P5 items — applied vs pending

| item | status |
|---|---|
| §1.2 empty-GT convention (option 1) + loader change | **Applied** (§7); flat counts verified before/after |
| §3.1 option 1 (same as §1.2) | **Applied** (§7) |
| §3.3 ingest conflicting counter | **Applied + verified** — 562 on merged (§8); note text fixed |
| §3.4 dev-coverage floors (≥10 / ≥25 / ≥25 records) | **Applied** (§5); floors met 10 / 30 / 27; A4D guard enforced (0 in dev) |
| §3.5 sma-23 generated (30 records in tier2) | Present in tier2 as built; 33 sections handoff-only, no action |
| §3.6 FIX REGISTRY (3 keys) | **Applied** as part of the registry reconstruction (§10) |
| §3.6 PRUNEs (12 keys) | **BLOCKED** — breaks `test_graph10x_fact_keys.py`; needs coordinator call (§10) |
| §3.6 KEEP+WIRE (7 keys) | **Deferred** — needs producer implementation work (§10) |
| §3.7 / §5 balanced-builder spec | **Applied**; test passes (§9) |
| in_scope bound negatives (255) | **Delivered** via tier2; all 255 in merged |
| joint_property_claim positive (326 in tier2) | **Delivered**; 126 positive in merged (bound facts) |
| conflicting-polarity examples | **Delivered structurally** (562 counter, §8); **0** records carry a literal `conflicting` polarity value (by enum design — no such value exists) |
| birth_cert_asked new records | **Not delivered** — 15 positive exist in base only, 0 in any tier file; dev coverage enforced by the §3.4 floor instead (10 in dev) |
| `validate_sample.py` stale negative test on `succession_share` | **Not this lane's** — filed for that script's owner (fix-p4 §4.2) |

## 14. Pending / open questions (for the coordinator)

1. **Loader: should top-level `in_scope: true` map to flat
   `"supported"` when no bound fact exists?** Would flip ~9k unknown
   labels. NOT done; needs an order (§7).
2. **Registry PRUNEs (12) vs contract tests** — coordinator call needed
   (§10). KEEP+WIRE (7) needs producer implementation work.
3. **Q-F5E2 undecided** — the 200 held hma-27 records cannot train
   until it is decided; Fix Lane 5's labelling inconsistency (conditions
   assert "presented at marriage", text says "bought during marriage")
   needs a legal-reviewer ruling (§2).
4. **Q-STR / Q-M2 / Q-M6ii and the other (b)-class questions** in lane-f
   §6 remain undecided; the 617 quarantined probe records
   (`data/synthetic_v8/quarantine_probe.jsonl`, 948 total: Q-STR 355 /
   Q-F5E2 262 / Q-M2 81 / Q-M6ii 250) stay quarantined.
5. **Dev composition caveats** (§5): Tier 1 measured through a single
   150-record custody family; silence cluster 0 in dev; dev EN exactly
   at the 215 cap.
6. **70% target not reached by the oracle** (58.63% ceiling, §4) — the
   ceiling is graph-vs-labels, not model accuracy; no training run has
   happened on this corpus yet.
7. The `conflicting_fact_labels` note text was stale ("cross-person") —
   fixed in §8. The `validate_sample.py` stale test is filed for its
   owner (§13).

## 15. Files changed / created by this lane

Modified (uncommitted, this lane only — the working copy also carries
other lanes' uncommitted work, not listed here):
`scripts/merge_post_10x.py`, `scripts/build_10x_train_dev_split.py`,
`docs/hardcore/oracle/run_corpus_oracle_v43.py` (HARNESS_FACTS pin),
`src/laya_v7_classifier.py` (loader in_scope fallback),
`scripts/ingest_v8.py` (conflicting-counter note text only — the
counter itself was already in place),
`scripts/build_balanced_grouped_corpus.py` (new spec),
`docs/graph10x_fact_key_registry.json` (reconstructed 181 → 195 keys),
`tests/test_v8_loader.py` (4 new tests + updated F6 test).

Created: `data/synthetic_v8/merged_post_10x.jsonl`,
`train_10x.jsonl`, `dev_10x.jsonl`, `train_dev_split_10x_manifest.json`,
`tier2_hma27_held.jsonl`, `tier3_kn_10x_quarantined.jsonl`,
`docs/hardcore/gap-hunt-10x/merge_10x_manifest.json`,
`merge_10x_reid_map.json`,
`docs/hardcore/oracle/corpus_oracle_v44_post_10x.json`,
`docs/hardcore/gap-hunt-10x/reconstruct_registry_lane1.py`,
this report.

Deleted (superseded by the corrected re-merge):
`data/synthetic_v8/tier2_succession_held.jsonl` (155 succession records
now train as-is, §3).

**No `git commit` was run. No sealed text was opened. No label was
changed silently. The old corpus/split files and the graph are
untouched.**

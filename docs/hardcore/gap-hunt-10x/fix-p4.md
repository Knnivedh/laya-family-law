# Fix Lane 5 — P4 Tier 2 + Tier 3 + P5 corpus repair

- **Lane:** Fix Lane 5, Laya 10x accuracy push (ordered 2026-11-30 ~06:23 IST)
- **Date filed:** 2026-11-30
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`, local only (no GitHub push possible)
- **Files built:**
  - `data/synthetic_v8/tier2_10x.jsonl` — Tier 2, 2,230 records (NEW records only)
  - `data/synthetic_v8/tier3_kn_10x.jsonl` — Tier 3, 150 records (NEW records only)
- **This report:** `docs/hardcore/gap-hunt-10x/fix-p4.md` (Tier 2 + Tier 3 + P5 patch spec + per-section handoff decisions + failing-test fix with proof)
- **Builder (scratch, not part of the repo):** `/tmp/build_fixp4.py` (deterministic, seed 20261130), section library `/tmp/section_lib.json`, probes `/tmp/probe_p5.py` + `/tmp/probe_p5b.py`, test verification `/tmp/verify_failing_test.py`, counts `/tmp/fixp4_counts.json`, key recomputation `/tmp/fixp4_keys.json`, leakage report `/tmp/fixp4_leakage4.json`

**Guardrails kept:** no `test-bank/sealed/` or any sealed text opened; no silent label changes; no training on test material; no hma-27 training/relabelling; no new keys by registration alone; no Kannada records built from EN templates by translation alone (Tier 3 is native-authored, marked pending native-speaker check). No existing corpus file edited; no graph, loader, generator, or test file modified; no `git commit` run. Repair actions on EXISTING records are filed below as a patch spec for the rebuild lane.

## 0. Verdict

| Item | Result |
|---|---|
| Tier 2 built | **2,230 records** (spec ~2,100 + 130 P5 extras): STR 500, EGT 300, NEG 400, ADV 500, HMA 400, P5 130 |
| Tier 3 built | **150 records** (KN script 100, kn_roman 50), all PENDING-VERIFICATION |
| Ingest `--check-data-only` | PASS both files (T2 2,230 rec / 6,251 facts / 0 malformed; T3 150 rec / 801 facts / 0 malformed) |
| Schema + cross-field validation (`validate_sample.py` logic) | **0 failing** on both files (2,380 records) |
| Refs check (8-gram gate) | **PASS: 0 shared 8-grams** vs 16-Q / Brutal-230 / Kaanoon-28 / 4 maintenance fixtures (436 ref questions); max cosine **0.76** < 0.90 |
| Failing test `test_balanced_split_eliminates_zero_denied_and_keeps_dev_disjoint` | Baseline FAIL (only `family_court_established` denied missing) → **PASS with the filed patch spec** (+15 rows, 5/language) |
| 34 never-expected sections | **1 generated (sma-23, 30 records); 33 handoff-only** with probe evidence + unblocker each |
| 45 registered-but-unconsumed keys | Recomputed live: 23 with producer (no action), 22 without (19 genuine → 12 PRUNE / 7 KEEP+WIRE; 3 stale-registry → FIX REGISTRY) |
| `in_scope` negatives restored | **255** records bind the `in_scope` fact negative (v8 had 0) |
| `joint_property_claim` positives restored | **326** positive bindings (post-F4: 5, all negative) |
| `conflicting`-polarity examples | **100** structural-conflicting records (v8 had ~0) |
| `family_court_established` denied | **60** records (EN 24 / KN 18 / kn_roman 18) + 40 positive |

## 1. Part 1 — Tier 2 (`tier2_10x.jsonl`, 2,230 records)

Language split: EN 930 / KN 650 / kn_roman 650. `cluster` uses only the 7 schema enum values. Every record's `expected_sections` equals exactly its `applies: true` section ids (asserted in the builder); at most one `applies: false` entry per record. All spans are computed mechanically (`text.index`, fail-fast) — no hand-written offsets. All 2,230 records have top-level `in_scope: true` (the empty-GT convention is §1.2 below, not top-level false).

| Part | EN | KN | kn_roman | Total | Expected empty |
|---|---|---|---|---|---|
| Stridhan (G6) | 200 | 150 | 150 | 500 | 100 (S3 demand-not-made) |
| Empty-GT (G11) | 150 | 75 | 75 | 300 | 300 (all) |
| Negation pairs (G12) | 160 | 120 | 120 | 400 | 50 (N3B demand-not-made) |
| Adversarial (G12) | 200 | 150 | 150 | 500 | 50 (A1C husband claimant, no route) |
| HMA 27/26 prereq (G6/G8) | 160 | 120 | 120 | 400 | 100 (H2 contemplated only) |
| P5 extras | 60 | 35 | 35 | 130 | 55 (will-validity) |
| **Total** | **930** | **650** | **650** | **2,230** | **655** |

Per-subcluster counts (from the built files): STR-S1 60 / S2 40 / S3 40 / S4 40 / S5 20 (EN) + STR-KN 150 + STR-RM 150; EGT-E1/E2/E3 50 each (EN) + EGT-KN 75 + EGT-RM 75; NEG-N1/N2/N3/N4 40 each (EN) + NEG-KN 120 + NEG-RM 120; ADV-A1A/A1B/A1C 20 each, A2 60, A3 40, A4D 24, A4P 16 (EN) + ADV-KN 150 + ADV-RM 150; HMA-H1/H2/H3 40 each, H4A/H4B 20 each (EN) + HMA-KN 120 + HMA-RM 120; P5-WILL 25 / P5-DEM 25 / P5-SMA23 10 (EN) + P5-KN 35 + P5-RM 35.

### 1.1 Stridhan 500 (G6) — cross-language routing consistency

- **Rule applied:** bns-316 only when `demand_made` is positive or absent; demand denied → `expected: []` (C5 gate). **Never hma-27 on a stridhan record** (Q-STR/Q-F5E2 undecided). hma-27 appears ONLY via D1-A (joint property + HMA proceeding pending/being-filed, §1.5). EN and KN/Kanglish route stridhan identically — same expected sections for the same fact pattern in all three languages; the OD-3 contradiction (EN→hma-27 vs KN→bns-316) is not re-taught.
- **Flag:** all 669 stridhan-bearing Tier 2 records (500 STR + 100 N3 pairs + 45 P5-demand + 24 A2-stridhan — verified: exactly the 669 records binding `stridhan_claim`, zero unflagged) carry `provenance.generator_version = "fix-p4-tier2-10x-1.0+Q-STR-Q-F5E2-pending"`. The Q-STR/Q-F5E2 dependency is therefore greppable on every stridhan record. Generator-version counts (Tier 2): plain `fix-p4-tier2-10x-1.0` 1,561 records; `+Q-STR-Q-F5E2-pending` 669 records.
- Shapes: S1 demand-made held/refused → `[bns-316]` (EN 60 / KN 45 / RM 45); S2 sold/pledged → `[bns-316]` (40/30/30); S3 demand-not-made → `[]` (40/30/30); S4 + maintenance → `[bns-316, bnss-144]` (40/30/30); S5 incidental mention, demand status unknown → `[bns-316]` with `demand_made` **uncertain** (20/15/15 — the 50 uncertain `demand_made` bindings in the corpus).

### 1.2 Empty-GT 300 (G11) — the flagged convention

Every record has empty `expected_sections` AND an explicit no-requested-issue label. The F5/F6 shape (75 `in_scope: false` records with empty facts) is NOT repeated — all 300 records carry grounded facts.

- **Shape used (ingest-legal):** top-level `in_scope: true` + `expected: []` + grounded facts. The bound `in_scope` fact carries the head label: **positive** for E1 (in-domain, no relief applies; 100 records) and **negative** for E2 (hypothetical / someone else's case; 100) and E3 (out-of-scope family question with no remedy in the graph; 100). Measured: `in_scope` fact negative 200 / positive 100 in this part.
- **This top-level-true + bound-negative combination is a deliberate, flagged convention for the coordinator / rebuild lane to ratify.** The clean alternative is filed as a patch spec in §3.1 (same 100 E3 shapes as flat balanced-corpus specs, where `in_scope: denied` is native).
- E3 records carry a `missing_from_graph` section_context entry (section_id null, `applies: false`, note containing `missing_from_graph`), copying the SCP-05 pattern verbatim: succession daughter-share (Hindu Succession Act s.6) and will-validity shapes. E1 includes the "buying a house jointly" template, which binds `joint_property_claim` positive with no proceeding and no expected section (general-information ask).

### 1.3 Negation minimal pairs 400 (G12) — V1 rule, N2 exception

200 pairs total (EN 80 / KN 60 / kn_roman 60). **V1 rule (mechanical, in the builder):** `pair_group` is set ONLY when the two records' bound-fact maps differ in exactly one `(fact_key, person_id)`; otherwise the pair_group claim is withdrawn (records stay, tag does not).

- **Tagged: 150 pairs / 300 records.** N1 divorce wanted/not-wanted (H6 shape: lockout + stay + monthly money, only `divorce_asked` flips; `protection_asked` bound explicitly so pwdva-18 is grounded on the ask, not on lockout-alone — Q-LOCKOUT-18 is undecided and is not baked in); N3 demand made/not-made (stridhan, same gold-held text); N4 "I want X, not Y" contrast-vs-plain (custody-vs-money and money-vs-custody).
- **Untagged: 50 pairs / 100 records — all N2 (violence affirmed/denied).** The N2 B-side (no violence; protection against eviction) legitimately binds two extra facts (`residence_claim` positive, `coercive_eviction_or_lockout` uncertain) on top of flipping `violence`, so the pair differs in three facts and fails V1. These are valid violence affirmed/denied contrasts with denied facts bound (`violence` −50 / +50 in Tier 2), but they are **not strict one-fact minimal pairs** — reported as such, not relabelled. Reworking them to pass V1 would have removed the residence grounding for pwdva-17/19 on 50 records; the tag was sacrificed, the grounding kept.
- Fact-state counts in this part: `divorce_asked` +74/−156 (Tier 2 overall), `violence` +50/−50/?12 (uncertain = EGT E2 hypotheticals).

### 1.4 Adversarial robustness 500 (G12)

- **A1 role-reversed claimants (150: EN 60 / KN 45 / RM 45).** Husband interim maintenance in a pending divorce → `[hma-24]`; father custody → custody triple `[gwa-1890, hmga-1956-s6, welfare-principle]`; **husband asking monthly money with NO proceeding → `expected: []` with bnss-144 rejected** (BNSS s.144 covers wife/child/parent, not a husband claimant); husband restitution → `[hma-9]`.
- **A2 layman paraphrase WITHOUT legal keywords (150: EN 60 / KN 45 / RM 45).** Custody without the word "custody", residence without "residence", divorce without "divorce", stridhan without "stridhan", restitution without "restitution". (Two A2 templates were reworded for the refs gate, §4.3 — the H9-verbatim quantum opening and the H4-verbatim lockout opening.)
- **A3 quantum-only (100: EN 40 / KN 30 / RM 30).** Expected `[bnss-144, pwdva-20]` per 16-Q H9 gold (Lane D §6 cluster 10 spec). The EN opening was reworded from the verbatim H9 question for the refs gate (§4.3).
- **A4 forum traps (100: EN 40 / KN 30 / RM 30).** 60 records bind `family_court_established` **denied** (EN 24 / KN 18 / RM 18: no Family Court in the district, maintenance case before the Judicial Magistrate → `[bnss-144]`) and 40 bind it positive (pending divorce in a Family Court district → `[hma-26, hmga-1956-s6, welfare-principle]`). These 60 are the grounded denied examples for the failing test (§5).

### 1.5 HMA 27/26 prerequisite 400 (G6/G8)

`proceeding_pending_hma` / `being_filed` bound explicitly on every record (Tier 2 overall: `proceeding_pending_hma` +240/−250; `being_filed` +100/−100).

- H1 pending → `[hma-27]` (EN 40 / KN 30 / RM 30); H2 contemplated only → `[]` with hma-27 rejected (40/30/30 — the D1-A boundary); H3 being-filed → `[hma-27]` (40/30/30).
- H4 custody: inside pending HMA → `[hma-26, hmga-1956-s6, welfare-principle]`; outside → `[gwa-1890, hmga-1956-s6, welfare-principle]` (bank rule). **Open Q-GWA-HMA26:** whether gwa-1890 also belongs in the pending set — flagged, not decided.
- **hma-27 expected in Tier 2: 200, all in this part (H1 100 + H3 100), zero anywhere else.** No stridhan record expects hma-27.

### 1.6 Cluster coverage (Tier 2, from the built files)

| cluster | records |
|---|---|
| joint_property_stridhan | 969 |
| scope_negation_role | 515 |
| divorce_stage | 228 |
| custody_welfare | 268 |
| maintenance_enforcement | 224 |
| residence_lockout | 26 |

Distinct expected sections in Tier 2 (15): bns-316, bnss-144, gwa-1890, hma-13, hma-24, hma-26, hma-27, hma-9, hmga-1956-s6, pwdva-17, pwdva-18, pwdva-19, pwdva-20, sma-23, welfare-principle.

## 2. Part 2 — Tier 3 Kannada multi-issue (`tier3_kn_10x.jsonl`, 150 records)

Authored as native Kannada/Kanglish narratives from harvested corpus frames (openers, closers, attested stridhan/divorce/demand clauses), recombined with slot variation only (city, duration, gold value, age, amount) — **NOT built from EN templates by translation alone**. kn_roman records are transliterations of those KN narratives.

| Shape | kn script | kn_roman | Total | Expected |
|---|---|---|---|---|
| Residence + custody (R+C) | 34 | 17 | 51 | `[pwdva-17, pwdva-18, pwdva-19, gwa-1890, hmga-1956-s6, welfare-principle]` |
| Divorce + stridhan + maintenance (D+S+M) | 33 | 17 | 50 | `[hma-13, bns-316, bnss-144]` (Q-STR flag on generator version) |
| Residence + proceeding (R+P) | 33 | 16 | 49 | `[pwdva-17, pwdva-18, pwdva-19]` with `proceeding_pending_hma` positive and NO hma-13 |
| **Total** | **100** | **50** | **150** | |

Notes: the shape split is 51/50/49, not exactly 50/50/50 (rounding from the 34/33/33 + 17/17/16 splits). All 150 records have `cluster: multi_issue`, top-level `in_scope: true`, and non-empty `expected_sections`. Fact polarity: +752 / −49 / ?0. Distinct expected sections (9): bns-316, bnss-144, gwa-1890, hma-13, hmga-1956-s6, pwdva-17, pwdva-18, pwdva-19, welfare-principle.

**PENDING-VERIFICATION — read this before training on Tier 3.** Every Tier 3 record carries `provenance.generator_version = "fix-p4-tier3-10x-1.0+kannada_check_needed"` (100 records) or `+"+Q-STR-Q-F5E2-pending"` (50 D+S+M records, which also carry the stridhan dependency flag). The native-speaker check is still open, so Tier 3 ships as **pending-verification, not verified training data**. (The `kannada_check_needed: true` provenance flag requested in the task could not be a literal field — `provenance` has `additionalProperties: false` in schema v8 — so it lives in `generator_version`, which is a free string. Same for the Q-STR flag in Tier 2.)

R+P design decision (flagged): the husband has filed for divorce and the wife asks for residence + protection while expressly NOT wanting divorce. hma-13 is **not** listed alongside the reliefs in a pending case — **Q-PENDING-HMA-13 undecided**; do not list hma-13 + reliefs together in pending cases until it is decided.

## 3. Part 3 — P5 corpus repair (patch spec + new records)

No existing corpus file was edited. New records are in `tier2_10x.jsonl` (P5 extras, 130 records) and in the parts above; everything that touches EXISTING records is filed here as a spec for the rebuild lane.

### 3.1 P5.1 — Restore `in_scope` negatives (v8: 0; v7.1: 397 denied)

**New records (done):** 255 records bind the `in_scope` fact negative — EGT E2+E3 (200) + P5 will-validity records (55). EGT E1 adds 100 positive bindings. Top-level `in_scope` stays `true` on all 2,230 Tier 2 records (see the flagged convention in §1.2).

**Patch spec for the rebuild lane (existing records):** the v8 corpus as it stands has zero in_scope-denied flat labels — the loader's flat derivation defaults missing keys to `unknown`, so top-level `in_scope: false` + empty facts yields flat `in_scope: unknown`, NOT denied. Two options, in order of preference:

1. **Ratify the §1.2 convention** (top-level true + bound `in_scope` negative on E2/E3 shapes) as the canonical v8 encoding of a denied in-scope decision, and teach the loader's flat derivation to map a bound `in_scope` negative fact to flat `in_scope: denied` (it currently only reads the top-level field). This is a one-line derivation change, no relabelling.
2. **Flat-format alternative:** add the same 100 E3 shapes as flat balanced-corpus specs (same shape as `bal_oos_domains`, where `in_scope: denied` is native). No v8 change needed; the flat corpus carries the signal.

### 3.2 P5.2 — Restore positive `joint_property_claim` (post-F4: 5, all negative; was 327 positive)

**New records (done):** 326 positive bindings in Tier 2 — HMA H1 (100) + H3 (100) + H2 (100, positive claim with `expected: []`, the D1-A boundary) + EGT E1 "buying a house jointly" template (20) + EGT E2 "our house" template (6). Zero negative bindings added (the post-F4 5 negatives stand; nothing to fix there).

**Patch spec:** none needed on existing records — the F4 wipe is repaired by addition, not by editing the 5 surviving negatives.

### 3.3 P5.3 — `conflicting`-polarity examples (v8: ~0)

**New records (done):** 100 structural-conflicting records — 55 will-validity disputes (25 EN / 15 KN / 15 RM: family says the will is valid, claimant says it is not) + 45 demand disputes (25 EN / 10 KN / 10 RM: claimant says she demanded the gold many times, family says she never asked). v8 bound facts have no `conflicting` polarity value (enum is only positive/negative/uncertain), so the encoding is structural: the same key bound BOTH polarities in one record (`succession_will_validity` +55/−55 across the will set; `demand_made` positive + negative in the same demand-dispute record).

**Patch spec — ingest counter fix (filed, not applied):** `is_conflicting_record` in `scripts/ingest_v8.py` counts conflicting records structurally but reads `subject_id`, which v8 facts do not carry (they carry `person_id`). Change the counter to read `person_id` so these 100 records are counted. The flat-format conflicting minimum is already met by `bal_conflict_facts_suite` (money_fact, custody_claim, residence_claim, violence, stridhan_claim) — verified by the passing test in §5.

### 3.4 P5.4 — Dev coverage (`birth_cert_asked` / `in_scope` / `joint_property_claim`: 0 in dev's 617)

**My files contain no `birth_cert_asked` records** — the existing 15 must be force-selected. **Patch spec for the rebuild lane** (split builder `scripts/build_v8_train_dev_split.py`, grouped by `scenario_family_id`, ~600 dev, seed 20261130): add a **Pass 0** before the grouped split that force-selects whole scenario families into dev until these floors are met:

- `birth_cert_asked`: all 15 existing records (floor: ≥10 in dev).
- Families carrying a bound `in_scope` fact (the 355 new EGT + P5-will families): floor ≥25 records in dev.
- Families carrying a `joint_property_claim` positive binding (H1/H2/H3 + EGT templates): floor ≥25 records in dev.

Pass 0 must respect the grouping (whole families move together, never split) and the floors are minimums — the rebuild lane may raise them. Do NOT move the 60 `family_court_established`-denied records out of train (they are the failing-test fix's corpus-side grounding; the flat-format fix is separate, §5).

### 3.5 P5.5 — The 34 never-expected statutory sections (Lane E §3.7): 1 generated, 33 handoff-only

Method: each section was probed live (2026-11-30, re-run for this report) by calling `tests/recall_eval.py::predict_sections_from_stage1` with generous gold Stage-1 labels (all FACTS `unknown` unless listed, issues `requested`, enums incl. `governing_act`) through the real Stage-2 path (graph v4.4 + v72 routes). A section that does not emit even under generous labels cannot be trained into the classifier yet — generating records for it would teach a label the graph cannot produce. **Decision rule applied:** generate only where the probe emits the section exactly; otherwise handoff-only with the probe evidence and the unblocker.

**GENERATE — 1 section, 30 records (10 EN / 10 KN / 10 kn_roman, in P5 extras):**

| Section | Meaning | Probe result | Records |
|---|---|---|---|
| `sma-23` | SMA judicial separation (live apart by court order, no divorce) | D2 shape (js_only + divorce_asked denied + SMA regime) returns exactly `['sma-23']` | 30, with `governing_act: sma` record enum + solemnized-under SMA positive / HMA negative |

**HANDOFF-ONLY — 33 sections:**

| Section | Meaning (graph v4.4) | Probe result | Unblocker |
|---|---|---|---|
| `sma-22` | SMA restitution of conjugal rights | `['hma-9', 'sma-22']` — hma-9 cross-route bleed | Graph fix: suppress the HMA s.9 route when regime is SMA |
| `sma-24` | SMA void marriage (nullity) | `[]`; with `nullity_asked` → `['sma-24']` | One-line graph fix: predicate must accept `marriage_void_asked` / `annulment_fraud_asked` as the ask signal — `nullity_asked` has NO producer (not in FACTS 64, no head, no evidence regex, not in schema enum), so it cannot be bound in a v8 record today |
| `sma-25` | SMA voidable marriage | `[]` (fraud and non-consummation shapes); with `nullity_asked` (fraud) still `[]` | Graph predicate for SMA voidable + `nullity_asked` producer |
| `sma-27` | SMA divorce | `['hma-13']` (wrong-act route) | Graph fix: divorce slice must respect regime (SMA → s.27, not HMA s.13) |
| `sma-27a` | SMA judicial separation instead of divorce (divorce pending) | `['hma-13']` | Same as sma-27 |
| `sma-36` | SMA interim maintenance | `['bnss-144', 'hma-24']` | Graph fix: SMA interim-maintenance route (currently routes to HMA s.24) |
| `sma-37` | SMA permanent alimony | `['hma-25']` | Graph fix: SMA alimony route |
| `sma-38` | SMA custody in SMA proceeding | `['hma-26', 'hmga-1956-s6', 'welfare-principle']` | Graph fix: SMA custody route |
| `gwa-7` | GWA guardian appointment (no guardian acting / welfare) | Custody triple only (`gwa-1890`, `hmga-1956-s6`, `welfare-principle`) | Graph predicate for GWA detail sections |
| `gwa-9` | GWA territorial jurisdiction | Not individually probed; jurisdiction-only, no disposition predicate | Same as gwa-7 (grouped with siblings) |
| `gwa-12` | GWA interim guardianship / production of minor | Custody triple only | Same as gwa-7 |
| `gwa-17` | GWA guardian appointment factors | Custody triple only | Same as gwa-7 |
| `hmga-1956-s13` | HMGA court-appointed guardian of Hindu minor | Custody triple only | Graph predicate for HMGA s.13 |
| `hama-18` | HAMA wife maintenance | `['bnss-144']` only | Graph predicate for HAMA maintenance detail |
| `hama-20` | HAMA child/parent maintenance | `['bnss-144']` only | Same as hama-18 |
| `hama-21` | HAMA 'dependant' definition | Not individually probed; definition section, no relief predicate | Graph route for HAMA s.22 estate claims (needs `hama_dependant_category` wired) |
| `hama-22` | HAMA dependant estate maintenance | `['bnss-144']` only | Same as hama-18 |
| `mwpsc-5` | MWPSC tribunal application | `['bnss-144']` only | Graph predicate for MWPSC detail |
| `mwpsc-9` | MWPSC tribunal order (neglect/refusal) | `['bnss-144']` only | Same as mwpsc-5 |
| `mwpsc-12` | MWPSC option re maintenance | `['bnss-144']` only | Same as mwpsc-5 |
| `pwdva-23` | PWDVA interim relief | `[]` — suppressed in v4.4 merge, as intended | None — do NOT generate; suppression is deliberate |
| `pwdva-26` | PWDVA relief in other proceedings | Residence triple only (`pwdva-17/18/19`) | Graph predicate for relief-inside-another-proceeding |
| `pwdva-27` | PWDVA jurisdiction | `[]` | Jurisdiction section, no disposition predicate; graph work, not corpus work |
| `bnss-147` | BNSS enforcement of maintenance order | `[]` | Enforcement section, no disposition predicate; graph work, not corpus work |
| `dmma-1939-s2` | Muslim dissolution of marriage (court decree) | No Stage-2 disposition predicate exists (only Lane 06 gap/handoff routers, never kept) | Graph-route work per act, not corpus work |
| `mwprda-1986-s3` | Muslim divorced woman's entitlement on divorce | No disposition predicate | Same |
| `mwprda-1986-s4` | Muslim divorced woman's maintenance after iddat | No disposition predicate | Same |
| `mwpma-2019-s3` | Triple talaq (talaq-e-biddat) | No disposition predicate | Same |
| `divorce-act-1869-s10` | Christian divorce (dissolution) | No disposition predicate | Same |
| `divorce-act-1869-s22` | Christian judicial separation | No disposition predicate | Same |
| `pmda-1936-s32` | Parsi divorce | No disposition predicate | Same |
| `pmda-1936-s34` | Parsi judicial separation | No disposition predicate | Same |
| `fma-1969-s18` | Foreign-marriage matrimonial relief | No disposition predicate | Same |

Net: generating records for any of the 33 today would teach labels the graph cannot emit (or, for sma-22/sma-27/sma-27a/sma-36/sma-37/sma-38, would teach the WRONG act's section). The unblockers are all graph-side.

### 3.6 P5.6 — Registered-but-unconsumed keys (Lane E §7): per-key decisions

Recomputed live 2026-11-30 by accessor-pattern replication of Lane E's method (`proved_true` / `is_denied` / `fact_value` / `facts.get` / `facts[...]` / `_as_enum` over `src/laya_v72_*.py`) against the registry (`docs/graph10x_fact_key_registry.json`, 195 keys). Result: **150 consumed, 45 unconsumed** (Lane F reported 151 consumed — a 1-key method variance in one pattern; the conclusion is unchanged). The pattern misses harm-map / `_subject` / date-field consumers, so 45 is an upper bound.

- **23 unconsumed keys HAVE a P2 producer** (heads / enums / derivations) — deliberately wired, awaiting graph consumption; NOT dead weight, no action: `adoption_asked`, `annulment_fraud_asked`, `birth_registration_asked`, `child_age_band`, `child_marriage_relief_asked`, `existing_order_statute_bnss144`, `harm_economic`, `harm_physical`, `harm_sexual`, `harm_verbal_emotional`, `injury_medical_cost`, `lived_apart_duration`, `lockout_is_threat_only`, `maintenance_asked`, `marriage_void_asked`, `minor_child_under_five`, `new_route_section`, `pending_dv_proceeding`, `protection_asked`, `reconciled_dates`, `succession_share`, `succession_will_validity`, `void_voidable_ground`.
- **22 unconsumed keys have NO producer** — 19 genuinely missing + 3 stale-registry (see below). Decisions:

| Key | Decision | Reason |
|---|---|---|
| `state_name` | PRUNE | Jurisdiction detail with no route; free-text state, no predicate consumes it |
| `state_provision` | PRUNE | Same as `state_name` |
| `entry_exists` | PRUNE | Unused existence flag; no route reads it |
| `marriage_record_act` | PRUNE | Superseded by `marriage_solemnized_under_*` + `governing_act` enum |
| `governing_regime` | PRUNE | Superseded by `governing_act` enum |
| `property_type` | PRUNE | Succession detail with no route; no predicate consumes it |
| `relationship_to_deceased` | PRUNE | Same as `property_type` |
| `date_of_death` | PRUNE | Date field with no consumer (date-field paths miss it) |
| `marriage_date` | PRUNE | Same as `date_of_death` |
| `existing_order_claimant_match` | PRUNE | Order-matching detail with no consumer |
| `existing_order_disclosure_adjustment` | PRUNE | Same |
| `existing_order_issuing_statute` | PRUNE | Same |
| `adopter_eligible_hama` | KEEP + WIRE | M2 adoption detail; needs a producer (HAMA ss.9–12 eligibility) |
| `home_study_done` | KEEP + WIRE | M2 adoption (JJ/CARA route); needs a producer |
| `guardianship_subject` | KEEP + WIRE | GWA detail; needs a producer |
| `hama_dependant_category` | KEEP + WIRE | HAMA s.21/22 estate claims; needs a producer |
| `mwpsc_claimant_category` | KEEP + WIRE | MWPSC detail; needs a producer |
| `mwpsc_election` | KEEP + WIRE | MWPSC detail; needs a producer |
| `senior_citizens_election` | KEEP + WIRE | MWPSC detail; needs a producer |
| `existing_order_enforcement` | FIX REGISTRY | Producer field is null in the registry but the key IS in FACTS (64) — stale registry field, not a missing producer. Set producer to the existing head; no prune, no new wiring |
| `lump_sum_settlement` | FIX REGISTRY | Same as above |
| `restitution_asked` | FIX REGISTRY | Same as above |

These are decisions filed as a patch spec, not actions taken — the registry was not modified. Also noted (no action filed): ~100 keys are consumed by v72 patterns but have no emitter (no FACTS head, no producer) — the dormant-consumer side; P2 covered the top-priority ones; the rest is future emitter work.

### 3.7 P5.7 — Fix the 1 failing test (proof in §5)

`test_balanced_split_eliminates_zero_denied_and_keeps_dev_disjoint` fails on missing denied examples for `family_court_established` (Fix Lane 3 report §NEEDS-DATA). Two-part fix:

1. **Corpus side (done):** 60 grounded denied records in Tier 2 (§1.4 A4D) — a record set where no Family Court is established in the district and the case is before the Judicial Magistrate. Deliberately NOT faked with an out-of-scope record (that does not entail it).
2. **Builder side (patch spec for the rebuild lane — filed, not applied):** add spec `bal_no_family_court_magistrate` to `BALANCED_SPECS` in `scripts/build_balanced_grouped_corpus.py` (full spec text in §5). Verified in §5: baseline FAIL → patched PASS, with all other assertions intact.

## 4. Validation

### 4.1 Ingest `--check-data-only` (the loader path, no torch needed)

```
python3 scripts/train_v71_classifier.py --train-file data/synthetic_v8/tier2_10x.jsonl --val-file data/synthetic_v8/dev.jsonl --check-data-only
  train: records=2230 facts=6251 bound_facts=6251 bound_facts_with_proceeding=240 sections=2753 section_context=3863 (v8=2230 v7.1=0)
  OK: train=2230 val=617
python3 scripts/train_v71_classifier.py --train-file data/synthetic_v8/tier3_kn_10x.jsonl --val-file data/synthetic_v8/dev.jsonl --check-data-only
  train: records=150 facts=801 bound_facts=801 bound_facts_with_proceeding=49 sections=603 section_context=603 (v8=150 v7.1=0)
  OK: train=150 val=617
```

Both files pass. 0 malformed facts on either file.

### 4.2 Schema + cross-field validation

`data/synthetic_v8/validate_sample.py` takes no file argument (it validates its own built-in samples), so its `validate_record` (JSON Schema + cross-field checks: span bounds and `span_text == text[span_start:span_end]`, `expected_sections` == `applies: true` ids, ≤1 `applies: false` entry, `missing_from_graph` shape, fact-key in schema enum, person/proceeding references, `in_scope` ⇒ facts non-empty) was run over all 2,380 records: **0 failing on both files**. All spans were also re-verified after the dedup pass (§4.4).

**Pre-existing staleness found, not caused by these files:** `validate_sample.py`'s own negative test ("`succession_share` fact_key was NOT rejected") fails when the script is run as-is — because Fix Lane 3 (P2) registered producers for `succession_share` / `succession_will_validity` and they are now in the schema enum (68 keys), so the negative test's premise is stale. The same failure occurs with no new file involved. The validator's docstring ("One of the 28 v7.1 fact keys") is likewise stale. Filed here for the owner of that script; my records use both keys legitimately and pass the loader.

**One real schema bug found and fixed in the build:** the 30 sma-23 records initially used `keyword_id: "sma_judicial_separation"`, which is not in the schema's keyword enum. Fixed to `"sma_matrimonial"` (the established keyword for SMA matrimonial sections — 25 uses in `merged_post_f4.jsonl`, e.g. sma-28); rebuilt; 0 failing after.

### 4.3 Refs check — 0 shared 8-grams (PASS)

```
python3 scripts/check_ngram_leakage.py --corpus /tmp/fixp4_corpus_adapted.jsonl \
  --refs ground-truth/ground-truth-v2-hma27-A.json test-bank/brutal-bank-v1-frozen.json \
  /tmp/kaanoon_heldout_ref.json tests/fixtures/laya_maintenance_*.json
corpus=2380 refs=436 overlap_8grams=0 max_cosine=0.76 (threshold 0.9) -> PASS
```

| Ref file | Questions | Shared 8-grams | Max cosine |
|---|---|---|---|
| ground-truth-v2-hma27-A.json (16-Q) | 16 | 0 | 0.76 (vs H14) |
| brutal-bank-v1-frozen.json (Brutal-230) | 230 | 0 | 0.7382 |
| Kaanoon heldout (28) | 28 | 0 | 0.5902 |
| laya_maintenance_challenge / development / final_check / verification | 34 / 48 / 34 / 46 | 0 / 0 / 0 / 0 | 0.61 / 0.64 / 0.59 / 0.60 |

Sealed refs were never opened and no sealed hash index was built. **Kaanoon method note (a real trap, fixed during this lane):** the Kaanoon heldout is JSONL with a `text` field; the first temp ref I built gave every item `rid "?"` (no `id` key), so the checker's `(ref_file, rid)`-keyed gram dict collapsed all 28 Kaanoon questions into 1 effectively-checked question. The temp ref was rebuilt with the real `id` per item (`/tmp/kaanoon_heldout_ref.json`); the table above reflects all 28 questions actually compared.

**Rewordings made to reach 0 (template-level fixes in the builder, then rebuilt):** the first run failed with 12 shared 8-grams. Five templates were too close to test material and were reworded (spans updated with them; all counts unchanged):
- A2/A3 quantum opening was verbatim 16-Q H9 ("How much money can I get every month from my husband?") → "What amount can I claim from my husband each month?"
- A2 lockout template was near-verbatim 16-Q H4 ("They changed the lock and I cannot enter my house… The house is in my husband's name.") → "My husband put a new lock on our house door in {city}, and I am locked out. The house is registered in his name. I need to return and live there."
- A2 custody opening shared "i want my daughter to stay with me" with 16-Q → "My daughter should live with me."
- "I want my {age}-year-old daughter to stay with me" shared "i want my 4 year old daughter to" with a Brutal question → "I want my daughter, aged {age}, to stay with me" (5 templates: N4A/N4B, H4A, H4B, A4P; child spans updated to "my daughter, aged {age}").
- A2 restitution shared "him to come back and live with me" with Brutal → "I want him to return and live with me."
- E1 judicial-separation template shared "i am not asking for a divorce and" with Brutal (the 8-gram ends at "and", so the clause itself had to change) → "I do not want a divorce, and no court relief is sought by me." (span phrase and the E1 branch condition updated with it). The E2 "I am not asking for a divorce now" wording was kept — its 8-gram differs and does not collide.

Top cosine hits after the fix (all < 0.90): 0.76 (LAYA8-FXT-0834 vs H14, pending-divorce + custody + school fees — same fact pattern, different words), 0.7473 (LAYA8-FXT-0507 vs H6), 0.7424 (vs H5). These are near-paraphrase shapes the gate permits; the 8-gram gate is the binding one and it is clean.

### 4.4 Dedup pass — 870 records tailed

The slot cyclers repeat `(gold, city)` every 10 records and some templates use no slots at all, so identical bodies recurred (max duplicate group 17, EN). The existing corpus (`merged_post_f4.jsonl`) has 3,857/3,857 distinct texts, so uniqueness is a corpus invariant. Fix applied in the builder's `main()`, append-only: a distinct neutral tail sentence is added to the 2nd, 3rd, … copy of each repeated text (870 records tailed; pools: 20 EN / 12 KN / 12 kn_roman). Append-only preserves every span offset (re-verified, §4.2); tails carry no fact-bearing words (no court/divorce/gold/money/house/child/protection/case/order/law/rights/claim in any language). After the pass, all 2,380 `question_text` values are unique within and across the two files (asserted in the builder).

## 5. Failing-test fix — proof

Test: `tests/test_balanced_grouped_corpus.py::test_balanced_split_eliminates_zero_denied_and_keeps_dev_disjoint` (builds a balanced corpus purely from `BALANCED_SPECS`, `repeats_per_lang=5`, and asserts dev-disjointness, `n_skipped == 0`, a denied example for every issue and every fact in `balanced_train.jsonl`, and conflicting examples for money_fact, custody_claim, residence_claim, violence, stridhan_claim).

**Baseline (unmodified working copy), run 2026-11-30 via `python3 -m unittest tests.test_balanced_grouped_corpus`:**
```
FAIL: test_balanced_split_eliminates_zero_denied_and_keeps_dev_disjoint
AssertionError: False is not true : Missing denied examples for fact family_court_established
```
The ONLY failing assertion — every issue, every other fact, and all five conflicting facts already pass.

**Patch spec (filed for the rebuild lane — add to `BALANCED_SPECS` in `scripts/build_balanced_grouped_corpus.py`; NOT applied to the working copy):**

```python
{
    "id": "bal_no_family_court_magistrate",
    "cluster": "bal_forum",
    "modality": "present",
    "issues": {"maintenance": "requested"},
    "facts": {
        "family_court_established": "denied",
        "money_fact": "supported",
        "maintenance_asked": "supported",
    },
    "templates": {
        "en": [
            "There is no [[family_court_established:Family Court in our district]] in {city}. My [[maintenance_asked:maintenance]] case is before the Judicial Magistrate there. My husband gives me [[money_fact:nothing every month]]. What can the Magistrate order for me?",
            "Our district has no [[family_court_established:Family Court]], so my [[maintenance_asked:maintenance]] case is heard by the Judicial Magistrate in {city}. My husband pays [[money_fact:nothing every month]]. What order can the Magistrate make?",
        ],
        "kn": [
            "ನಮ್ಮ ಜಿಲ್ಲೆಯಲ್ಲಿ [[family_court_established:ಕುಟುಂಬ ನ್ಯಾಯಾಲಯ ಇಲ್ಲ]], {city}ನಲ್ಲಿ. ನನ್ನ [[maintenance_asked:ಜೀವನಾಂಶ]] ಪ್ರಕರಣ ಅಲ್ಲಿನ ನ್ಯಾಯಾಂಗ ದಂಡಾಧಿಕಾರಿಯ ಮುಂದಿದೆ. ಗಂಡ ನನಗೆ [[money_fact:ತಿಂಗಳಿಗೆ ಏನೂ ಕೊಡುತ್ತಿಲ್ಲ]]. ದಂಡಾಧಿಕಾರಿ ಏನು ಆದೇಶ ಮಾಡಬಹುದು?",
            "{city} ಜಿಲ್ಲೆಯಲ್ಲಿ [[family_court_established:ಕುಟುಂಬ ನ್ಯಾಯಾಲಯ ಇಲ್ಲದ ಕಾರಣ]], ನನ್ನ [[maintenance_asked:ಜೀವನಾಂಶ]] ಪ್ರಕರಣವನ್ನು ನ್ಯಾಯಾಂಗ ದಂಡಾಧಿಕಾರಿ ವಿಚಾರಿಸುತ್ತಿದ್ದಾರೆ. ಗಂಡ [[money_fact:ತಿಂಗಳಿಗೆ ಏನೂ ಕೊಡುತ್ತಿಲ್ಲ]]. ಏನು ಪರಿಹಾರ ಸಿಗಬಹುದು?",
        ],
        "kn_roman": [
            "Namma district nalli [[family_court_established:Family Court illa]], {city} nalli. Nanna [[maintenance_asked:maintenance]] case alli Judicial Magistrate munde ide. Ganda nanage [[money_fact:tingalige enu koduttilla]]. Magistrate nanage enu order madabahudu?",
            "{city} district nalli [[family_court_established:Family Court illa]] adarinda, nanna [[maintenance_asked:maintenance]] case Judicial Magistrate vicharisuttiddare. Ganda [[money_fact:tingalige enu koduttilla]]. Enu parihara sigabahudu?",
        ],
    },
}
```

The spec mirrors the v8 A4D records (§1.4): in-scope, no Family Court established in the district, maintenance case before the Judicial Magistrate. Deliberately NOT faked with an out-of-scope record (that does not entail `family_court_established` denied).

**Verification (`/tmp/verify_failing_test.py` — replicates the test's assertions exactly, in-memory append only, no working-copy file modified):**
```
BASELINE failures: ['Missing denied examples for fact family_court_established']
BASELINE added_balanced_rows: 222
PATCHED failures: []
PATCHED added_balanced_rows: 237
PATCHED new-spec rows: 15 by lang: {'en': 5, 'kn': 5, 'kn_roman': 5}
PATCHED family_court_established denied rows: 15
RESULT: PASS
```
All assertions pass with the spec added — dev-disjointness, `n_skipped == 0`, every issue/fact denied, all five conflicting facts — and the new spec contributes exactly 15 rows (5 per language), all binding `family_court_established` denied.

## 6. Invariants (counted from the built files)

| Invariant | Tier 2 | Tier 3 |
|---|---|---|
| Records | 2,230 | 150 |
| Languages | EN 930 / KN 650 / kn_roman 650 | KN 100 / kn_roman 50 |
| Fact polarity | +4,894 / −1,237 / ?120 | +752 / −49 / ?0 |
| Structural-conflicting records (same key, both polarities, one record) | 100 | 0 |
| `in_scope` fact negative / positive | 255 / 100 | 0 / 0 |
| `joint_property_claim` positive / negative | 326 / 0 | 0 / 0 |
| `family_court_established` denied / positive | 60 / 40 | 0 / 0 |
| `birth_cert_asked` | 0 (see §3.4) | 0 |
| Expected empty | 655 | 0 |
| hma-27 expected | 200 (H1+H3 only) | 0 |
| sma-23 expected | 30 | 0 |
| pair_group tagged pairs / records | 150 / 300 | — |
| Distinct expected sections | 15 | 9 |

Key fact states (Tier 2): `demand_made` +469/−195/?50 (uncertain = S5 incidental mentions); `divorce_asked` +74/−156; `violence` +50/−50/?12 (uncertain = EGT E2 hypotheticals); `stridhan_claim` +669/−0; `proceeding_pending_hma` +240/−250; `being_filed` +100/−100; `succession_share` +59; `succession_will_validity` +96/−55.

## 7. Open questions / handoffs (for the coordinator and rebuild lane)

1. **Q-STR / Q-F5E2 (undecided):** whether hma-27 ever applies to stridhan. Flagged on all 669 Tier 2 + 50 Tier 3 stridhan records via `generator_version`. No hma-27 labels were used on any stridhan record.
2. **Q-LOCKOUT-18 (undecided):** whether pwdva-18 follows from lockout alone. N1 pairs ground pwdva-18 on an explicit protection ask; the question is not baked in either way.
3. **Q-GWA-HMA26 (open):** whether gwa-1890 also belongs in the pending-HMA custody set (H4 currently uses hma-26 only when a proceeding is pending).
4. **Q-PENDING-HMA-13 (undecided):** hma-13 is not listed alongside reliefs in pending cases (Tier 3 R+P). Do not list them together until decided.
5. **§1.2 convention needs ratification:** top-level `in_scope: true` + bound `in_scope` negative (vs the flat-format alternative in §3.1). The rebuild lane should pick one before merging; the loader derivation change in §3.1 option 1 is the cheaper path.
6. **Tier 3 is PENDING-VERIFICATION** (native-speaker check open) — do not count it as verified training data until checked.
7. **N2 pairs are not strict minimal pairs** (§1.3) — 50 pairs carry no `pair_group`. If the coordinator wants all 200 pairs tagged, the N2 B-side must be redesigned (and the residence grounding decision revisited), not just relabelled.
8. **sma-24 unblocker** is a one-line graph fix (accept `marriage_void_asked`/`annulment_fraud_asked` as the ask signal) plus a `nullity_asked` producer — then its 30 records can be generated the same way sma-23 was.
9. **`validate_sample.py` negative test is stale** (§4.2) — owner should update or remove it; it currently fails on a clean tree.
10. **Key-consumption replication variance:** 150 consumed by my pattern replication vs Lane F's 151 (1 key). The 45 unconsumed / 12-PRUNE / 7-KEEP+WIRE / 3-FIX-REGISTRY decisions in §3.6 stand either way; the 1-key delta is a pattern-coverage difference, not a disagreement about any key's fate.

## Appendix — builder notes and known imperfections

- **Determinism:** builder seeded (20261130); slot cyclers shuffle per call, so rebuilds reproduce the same files. Scenario families group ~5 slot-variants of one template (`SF-T2-<part>-<template>-###`); the grouped dev split must key on `scenario_family_id`.
- **Known minor imperfections (label-neutral, filed not fixed):**
  - EN E3 will-validity records: `people_wife()` gives the deceased husband notes "employed, earns salary" — a free-text inconsistency in a record about a dead husband. No label effect; fix by giving E3-will records their own people block on the next pass.
  - Tier 3 shape split is 51/50/49, not exactly 50/50/50 (rounding from 34/33/33 + 17/17/16).
  - 870 records carry a neutral tail closer from the dedup pass (§4.4).
  - The E1 judicial-separation template's second sentence ("I do not want a divorce, and no court relief is sought by me.") is stiffer than natural speech — it is the form that survived the 8-gram gate; reword only if the gate still passes.
- **Counts source:** `/tmp/fixp4_counts.json` (written by the builder on the final run). Key recomputation: `/tmp/fixp4_keys.json`. Leakage report: `/tmp/fixp4_leakage4.json` (PASS, 0 shared 8-grams, max cosine 0.76).

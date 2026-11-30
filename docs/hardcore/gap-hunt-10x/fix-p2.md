# Fix Lane 3 (P2 — fact keys with derivation) — report

**Lane:** Fix Lane 3 (P2) of the Laya 10x accuracy push (ordered 2026-11-30 ~06:23 IST).
**Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`, local only.
**Plan:** `docs/hardcore/gap-hunt-10x/lane-f.md` §4 P2, §3 G13, §1.5; Lane E `lane-e.md` (key inventory); Lane C `lane-c.md` (cluster evidence).
**Status:** IMPLEMENTED. Contract check passes (exit 0). Full suite 594/595 — the single failure is a filed NEEDS-DATA item (§7), not a regression.
**No commit made** (per guardrails). No sealed text opened. No graph JSON dispositions changed. No corpus records modified.

## 0. Summary of what was built

49 P2 items, in 5 producer types:

| Producer type | Count | What it means |
|---|---|---|
| classifier head (`FACTS`) | 36 | 4-state head the classifier learns from text; evidence regex + generator binding |
| classifier enum head (`ENUMS`) | 4 | enum-valued head (`governing_act`, `child_age_band`, `lived_apart_duration`, `issuing_statute`) |
| derivation | 3 | computed from other facts/enums, never generator-bound: `domestic_violence_prima_facie`, `existing_orders`, `void_voidable_ground` |
| typed extraction (date) | 4 | `filing_date`, `alleged_conduct_date`, `new_route_period_start`, `new_route_period_end` — ISO date strings emitted as `FactEvidence.value`, not heads |
| route-supplied | 1 | `new_route_section` — a section-id string supplied by the Stage 2 caller, never a Stage 1 head |
| new issue | 1 | `judicial_separation` — ISSUES 11 → 12 |

Vocab after this lane: **12 issues, 64 facts, 7 enums** (FACTS 28 → 64, ENUMS 3 → 7).
Registry: `docs/graph10x_fact_key_registry.json` 181 → 195 keys, every P2 key carrying a `producer` field.
Schema: `data/synthetic_v8/schema_v8.json` — `fact_key` enum 28 → 68, registry 31 → 76 entries, **zero PRODUCER_MISSING left**; new optional top-level `enums` property (7 heads; NOT in `required`).

**Corpus-minimum bar (A1 gate):** no per-key minimum is defined anywhere in the codebase. Adopted bar, stated here: **≥20 positive bound examples** (the scale of the smallest viable key clusters; `birth_cert_asked` at 15 total was flagged thin/degenerate in Lane E), plus dev presence. Per-key counts are in §5.

## 1. Per-key producer + generator support (priority order from the task)

### (1) `minor_child_under_five` — head + loader/ingest backstop derivation
- **Producer:** classifier head; loader backstop derivation in `derive_flat_facts_with_provenance` and ingest `flatten_facts`: positive iff any `people[].age_band == 'minor_0_5'`, negative iff a minor child exists but none under five; bound facts always win. The graph does not gate hmga-1956-s6 on it yet (graph lanes' job), so the oracle ceiling is unaffected by the derivation alone. The classifier must still learn it from text; the oracle number is conditional on gold values.
- **Generator:** EN + KN `build_record` auto-binds it from people age_band (reuses the `minor_child`/`child_fact` evidence span; skipped when no child span exists — `span_of` raises if the phrase is absent, so it is never forced).
- **Corpus minimum:** CURRENT merged corpus already meets it — **651 supported / 890 denied** via the loader backstop (3,857 records). EN scratch: 301 pos / 344 neg. KN scratch: 455 (173/282); kn_roman 390 (158/232). **MEETS.**

### (2) `governing_act` (+ `marriage_solemnized_under_hma/sma`, `governing_act_confirmed`) — enum head + 2 heads
- **Producer:** `governing_act` is an enum head, domain {muslim, christian, parsi, foreign-marriage, hma, sma, unknown}; the two solemnized-under keys are heads; `governing_act_confirmed` is a head. Evidence: Act-name anchors (`_HMA_ACT_RE`, `_OTHER_MATRIMONIAL_ACT_RE`) + "registered marriage" anchors. Loader derives `governing_act` from the two solemnized-under boolean heads (both supported = conflict → "unknown"); generator record enums win; rule-based path derives it in `_enums_from_facts`. Oracle runner `enums_from_people` extended with `child_age_band` only (lockstep); runner output JSON unchanged because the graph does not consume the new enum yet. Do NOT change the runner's output strings (byte-identical reproduction check).
- **Generator:** EN kernels P2K-02 (SMA divorce), P2K-03 (SMA mutual consent, enums `lived_apart ge_1_year`), P2K-04 (HMA divorce). **New this session:** counterpart negatives — P2K-02/03 bind `marriage_solemnized_under_hma` negative, P2K-04 binds `marriage_solemnized_under_sma` negative (see §6.4).
- **Corpus minimum:** current merged corpus 0 bound for all three heads and the enum (all unknown). EN scratch: hma 30 pos / 60 neg; sma 60 pos / 30 neg; `governing_act_confirmed` 30 pos; enums governing_act sma 60 / hma 30. **MEETS after P2K rebuild; below minimum in the current corpus.**

### (3) `lockout_is_threat_only` — head
- **Producer:** classifier head; evidence from threat verbs vs completed lockout. Supported iff a lockout threat is present and no COMPLETED lockout; the completed-lockout check runs on threat-masked text because `_COERCIVE_LOCKOUT_RE` itself matches "threatening to throw me out". The bare `coercive_lockout` fact is untouched.
- **Generator:** EN kernel P2K-05 (threat-only lockout, [pwdva-17, pwdva-19]; deliberately NO pwdva-18 rej entry — the lockout-limb convention is undecided, see open items).
- **Corpus minimum:** current 0. EN scratch: 30 pos. **MEETS after rebuild.**

### (4) `protection_asked` (+ `pending_dv_proceeding`) — heads
- **Producer:** classifier heads; evidence from ask text / pending-proceeding anchors.
- **Generator:** EN kernels P2K-06 (protection ask, [pwdva-18]), P2K-07 (pending DV + maintenance, [bnss-144]).
- **Corpus minimum:** current 0. EN scratch: protection_asked 60 pos; pending_dv_proceeding 30 pos. **MEETS after rebuild.**

### (5) `maintenance_asked`, `injury_medical_cost` — heads
- **Producer:** classifier heads; distinct from subsistence `money_fact`. Evidence: `maintenance_asked` supported iff `_MAINT_ASK_RE` matches OR (`money_fact` AND NOT injury-cost context AND NOT existing order); denied iff `_MAINT_NO_ASK_RE` matches; else unknown. Injury costs and enforcement are money asks of a different kind and do not mint a maintenance ask.
- **Generator:** EN kernels P2K-08 (maintenance ask, [bnss-144]), P2K-09 (custody + maintenance no-ask, [hmga-1956-s6, gwa-1890]; binds `maintenance_asked` negative), P2K-10 (injury costs, [pwdva-20, pwdva-22]).
- **Corpus minimum:** current 0. EN scratch: maintenance_asked 60 pos / 30 neg; injury_medical_cost 30 pos. **MEETS after rebuild.**

### (6) `marriage_void_asked` / `annulment_fraud_asked` (+ shared `void_voidable_ground`) — heads + derivation
- **Producer:** the two asks are classifier heads (evidence from void/annulment text anchors); `void_voidable_ground` is a derivation in the bridge only (string-valued "void" / "voidable" / "unknown"; both supported = unknown, never guessed).
- **Generator:** EN kernels P2K-11 (void, [hma-11]), P2K-12 (annulment fraud, [hma-12]).
- **Corpus minimum:** current 0 (both asks; the derivation is 0 by construction). EN scratch: 30 pos / 29 pos. **MEETS after rebuild.**

### (7) `temporary_custody_asked` — head
- **Producer:** classifier head; evidence from "temporar*" text separation.
- **Generator:** EN kernel P2K-13 (temporary custody, [hmga-1956-s6, gwa-1890]).
- **Corpus minimum:** current 0. EN scratch: 30 pos. **MEETS after rebuild.**

### (8) `lived_apart_duration` — enum head
- **Producer:** classifier enum head, domain {lt_1_year, ge_1_year, unknown}. Evidence: numeric ("two years", "two months") plus number-less forms — "lived apart for over a year" / "for a year" → ge_1_year; "less than a year" / "under a year" → lt_1_year.
- **Generator:** kernel-declared via `K()`'s `enums=` param (P2K-01, P2K-03: ge_1_year).
- **Corpus minimum:** current 0 (enum all unknown). EN scratch: ge_1_year 60. **MEETS after rebuild.**

### (9) `judicial_separation_requested` + the `judicial_separation` ISSUE — head + new issue
- **Producer:** classifier head + new issue (ISSUES 11 → 12). `_FACT_TO_ISSUE_FALLBACK` and ingest `FACT_TO_ISSUE` map the fact to the issue. Evidence follows the runtime's `judicial_separation_intent()` helper as the tested authority (see §6.1 for why): the fact and the issue follow the helper's verdict (requested→supported, denied→denied, uncertain→uncertain, None→unknown); the issue is OMITTED entirely when the helper returns None; JS requested + `divorce_asked` in the same turn → "uncertain" (same conflict rule as the runtime). The graph reads the issue via `_wanted()`.
- **Generator:** EN kernel P2K-01 (judicial separation, [hma-10], enums lived_apart ge_1_year). Its text now says "under a court order" (JS fix, §6.1).
- **Corpus minimum:** current 0. EN scratch: 30 pos. Balanced-train denied coverage for the issue AND the fact comes from the builder spec `bal_deny_js_and_divorce_for_restitution` (§6.5). **MEETS after rebuild; A1 gate (contract check) PASSES now — see §2.**

### (10) `child_age_band` — enum head
- **Producer:** classifier enum head, domain {under_five, five_or_over} in the registry (classifier adds "unknown" as the no-minor-child value). Semantics: youngest minor child's band — any minor_0_5 → "under_five"; any other minor only → "five_or_over"; no minor child → "unknown". Loader derives it in `derive_enums_from_people` and the oracle runner's `enums_from_people` (same rule, lockstep).
- **Generator:** record `enums` computed in EN + KN `build_record` from people; emitted only when some value is non-"unknown", so existing records stay unchanged.
- **Corpus minimum:** current merged corpus **651 under_five / 890 five_or_over** (derivable from people). EN scratch: 301 / 344. **MEETS.**

### (11) `harm_physical` / `harm_sexual` / `harm_verbal_emotional` / `harm_economic` + `domestic_violence_prima_facie` — heads + derivation (M6 gate)
- **Producer:** the four harm categories are classifier heads; `domestic_violence_prima_facie` is a derivation (`derive_dead_keys` + bridge): supported iff any `harm_*` supported AND domestic relationship (absent domestic_relationship mirrors the graph normaliser default True). A bare `violence` bit does NOT satisfy it. The graph does not gate on it yet.
- **Evidence semantics (corrected this session, §6.2):** an unstated harm category is **"unknown"**, never "denied". Anchors run on `vio_text` (the negation-masked text the `violence` fact uses). `_HARM_VERBAL_RE` now includes past-tense "threatened to kill/harm/hurt/beat".
- **Generator:** EN kernel P2K-23 (harm categories, [pwdva-18, pwdva-22]); harm positives also bound in P2K-06/10.
- **Corpus minimum:** current 0 for all four harm heads; the prima_facie derivation is 0 supported / 3,857 denied on the current corpus (no harm bound). EN scratch: physical 60, sexual 30, verbal 30, economic 30 pos. **MEETS after rebuild.**

### (12) `adoption_asked`, `child_marriage_relief_asked`, `birth_registration_asked` — heads; D1 keys first
- **Producer:** classifier heads (evidence ask/category anchors). The 3 D1 keys were registered FIRST as producers, as ordered: `adoption_asked`, `succession_share`, `succession_will_validity` (flipped from PRODUCER_MISSING to classifier_head in the schema registry; the other two were already in `KNOWN_FACT_KEYS`).
- **Generator:** EN kernels P2K-16 (adoption, [jj-adoption-s61]), P2K-17 (child marriage relief, [pcma-2006-s3]), P2K-18 (birth registration, [rbd-1969-s13]). P2K-19 (will validity) is out-of-scope prose only (`facts=[]` per the canonical rule: in_scope false + non-empty facts is rejected by ingest); succession share already has SCP-05. Both have **0 bound in-scope examples by design** — no graph route exists (Lane 1 M1/M2), so they cannot be trained in-scope until the route lands.
- **Corpus minimum:** current 0. EN scratch: adoption 30, child-marriage 30, birth-reg 30 pos; succession_share / succession_will_validity 0. **MEETS after rebuild except the two succession keys — see NEEDS-DATA (§7).**

### (13) Forum keys + dates/savings keys (M3/M4) — heads, enum head, typed extractions, derivation, route-supplied
- **Producer:**
  - `family_court_established` + six `forum_*` — classifier heads. Evidence: Family Court + six forum anchors; no-anchor keys default to "unknown", not "denied".
  - `issuing_statute` — classifier enum head {bnss-144, crpc-125, hma-24, hma-25, pwdva-20, mwpsc-2007, unknown}. `issuing_forum` — classifier head (enum-valued fact). Evidence: statute/forum anchors incl. the "passed … by the Family Court" form.
  - `existing_orders` — derivation (structured list; see §6.3 for the tightened bare-order rule).
  - `existing_order_statute_bnss144` — classifier head.
  - `pending_at_commencement`, `legacy_order_procedure_verified`, `reconciled_dates`, `dates_conflicting` — classifier heads.
  - `filing_date`, `alleged_conduct_date`, `new_route_period_start`, `new_route_period_end` — typed date extractions (ISO strings; `filing_date` via "filed on/in <date>"; conduct date from a date token in a harm/lockout clause; period start/end from "period … from <date> to <date>"; slash dates are D/M/Y). Read by `laya_v72_dates` via `dates_evidence_from_facts`. `_parse_date` and `existing_orders_from_facts` now unwrap `FactEvidence.value` (and plain `{"value": …}` dicts).
  - `new_route_same_claimant` — classifier head (no text anchor; generator-bound only when data lanes supply text). `new_route_section` — route-supplied, never bound.
- **Generator:** EN kernels P2K-20 (forum, [hma-13], 8 forum facts), P2K-21 (dates, [bnss-144]; filing/conduct dates, period start/end, `pending_at_commencement` positive — the negative evidence contradicted the 12 March 2024 filing date, so it was changed to positive), P2K-22 (enforcement BNSS 144, [bnss-144-3], enums bnss-144), P2K-24 (legacy order, [bnss-144-3], enums crpc-125). P2K-18 gained a `minor_child` fact (its t6 short template rendered 27 words, below the 30-word floor).
- **Corpus minimum:** current 0 for all. EN scratch: forum keys 30 pos each; `pending_at_commencement` 30; `legacy_order_procedure_verified` 30; `dates_conflicting` 60 neg; `issuing_forum` 60 pos; `existing_order_statute_bnss144` 30 pos; filing/conduct/period dates 30 pos each; `reconciled_dates` 0; `new_route_same_claimant` 0; `family_court_established` 30 pos / **0 neg**. **MEETS after rebuild except `reconciled_dates`, `new_route_same_claimant`, and the denied side of `family_court_established` — see NEEDS-DATA (§7).**

## 2. Contract check (A1 gate)

```
python3 scripts/check_graph_contract.py
Classifier vocab: 12 issues, 64 facts, enums [child_age_band, claimant_role,
  claimant_sex, governing_act, issuing_statute, lived_apart_duration, modality_time]
Distinct graph-consumed fact/enum keys: 65
UNCOVERED keys: 0
PASS: 100% of graph input keys covered, 0 dead keys (exit 0).
```

- Baseline was exit 1 with the one UNCOVERED key `judicial_separation_requested`. It is now FACT (covered); the `judicial_separation` issue is read by the graph via `_wanted()`.
- The contract output's reverse-dead lists show the 36 new heads + 4 new enums as "NEVER read by the graph" — expected; graph consumption is the graph lanes' job, not this lane's. (`legacy_order_procedure_verified` is read by `derive_dead_keys`; `existing_orders` is DERIVED (bridge); `judicial_separation_requested` is FACT.)

## 3. Test results

- **Full suite:** `python3 -m unittest discover -s tests -p "test_*.py"` → **595 tests, 594 pass, 1 failure** (see §7 — the `family_court_established` denied-coverage gap, filed as NEEDS-DATA, not a regression).
- Baseline was 566 tests OK; this lane adds `tests/test_fix_p2_producers.py` (**29 tests**, incl. the 2 regression tests added this session, §6.2–6.3) plus edits to `tests/test_v8_loader.py` (enums lockstep: `child_age_band` added to the head tuple; `test_f6_no_key_all_unknown_after_fix` scoped to `FACTS[:28]` — new heads are legitimately all-unknown until data lands), `tests/test_graph10x_wiring.py` (derivation count updated for the 2 new derivations), and `tests/test_pwdva_evidence.py` (one assertion updated for the behaviour change in §6.2, with rationale in the test).
- The "TAUTOLOGY: gold provenance is graph-derived — refusing to score a pass (exit 3)" line at the end of full-suite runs comes from the oracle test inside the suite, not from the suite itself. The oracle tautology test (`test_kaanoon_gg_check_is_tautology_check_not_pass`) now PASSES (it was failing before the JS alignment fix in §6.1).

## 4. Ingest / loader validation (`--check-data-only`)

`python3 scripts/train_v71_classifier.py --train-file … --val-file … --check-data-only` (torch NOT needed):

| Input | Result |
|---|---|
| Committed v8 split (`data/synthetic_v8/train.jsonl` / `dev.jsonl`) | **OK: train=3240 val=617**, 0 malformed facts |
| EN scratch build (`/tmp/p2_scratch2/corpus_en.jsonl`, contains all 24 P2K kernels) + same dev | **OK: train=2402 val=617**, 0 malformed facts |

The new keys validate and the corpus still loads. (Note: `--check-data-only` is a flag of `train_v71_classifier.py`, the loader's validation path — not of `ingest_v8.py`.)

## 5. Corpus minimums (A1 gate, bar ≥20 positive bound examples)

### 5.1 Current built corpus — `data/synthetic_v8/merged_post_f4.jsonl` (3,857 records)

| Key | supported | denied | Verdict |
|---|---|---|---|
| `minor_child_under_five` (loader backstop from people) | 651 | 890 | **MEETS** |
| `child_age_band` (enum, from people) | 651 under_five | 890 five_or_over | **MEETS** |
| `existing_orders` (derivation) | 143 | 3,714 | **MEETS** (143 structured entries derivable from existing order facts) |
| every other new head / enum | 0 | 0 | below minimum — needs P2K rebuild |
| `domestic_violence_prima_facie` (derivation) | 0 | 3,857 | below minimum (no harm_* bound in corpus) |
| `governing_act` / `lived_apart_duration` / `issuing_statute` (enums) | all unknown | — | below minimum |

### 5.2 EN scratch build — `/tmp/p2_scratch2/corpus_en.jsonl` (2,402 records; 717 P2K; validation 0 errors, spans exact, ALL CHECKS PASSED)

Every kernel-bound P2 key has **29–30 positive examples** (≥20 met). Negatives where bound: `minor_child_under_five` 301/344, `marriage_solemnized_under_hma` 30/60, `marriage_solemnized_under_sma` 60/30, `maintenance_asked` 60/30, `dates_conflicting` 0/60. Enums: child_age_band under_five 301 / five_or_over 344; governing_act sma 60 / hma 30; lived_apart_duration ge_1_year 60; issuing_statute bnss-144 30 / crpc-125 30.
**Zero bound examples (by design):** `succession_share`, `succession_will_validity` (oos prose only), `reconciled_dates`, `new_route_same_claimant` (no text anchor), the three derivations, `new_route_section` (route-supplied).
KN scratch builds (earlier session, unchanged since): kn 1,680 records, kn_roman 1,440; spans 0 failed, schema errors 0; `minor_child_under_five` auto-bound kn 455 (173 pos / 282 neg), kn_roman 390 (158 pos / 232 neg); enums child_age_band under_five 269/246, five_or_over 329/267.

### 5.3 Balanced-train denied coverage (the test's gate)
`scripts/build_balanced_grouped_corpus.py` defaults missing issues to "uncertain" and missing facts to "unknown", so denied coverage for new keys must come from its synthetic specs (until the corpus rebuild). Denied bindings for **34 of the 35** missing facts were added to existing specs (§6.5); the 35th is the §7 failure. All 12 issues have denied coverage.

## 6. Verification fixes made this session (bugs found by running the suite)

### 6.1 JS issue/fact freelancing past the runtime helper (6 failures → 0)
The runtime's `judicial_separation_intent()` is the tested authority for JS intent (it masks quotes, third-party and hypothetical contexts; requires a court-order mention for the lay form). My first version emitted the `judicial_separation` issue as "requested" from the bare `js_only` literal match and the fact as supported/denied from `js_only`, which (a) awarded hma-10 for "My sister wants judicial separation." (third-party), (b) blocked hma-10 for the lay court-order case, (c) let a bare "Yes." + confirmation award hma-10, (d) awarded hma-10 for "I want judicial separation. I want a divorce too." (conflict). **Fix:** `js_only` reverted to its original definition (the lay-extension regex `_JS_LIVE_APART_LAY_RE` was removed); `judicial_separation_requested` status and the issue now follow `judicial_separation_intent(text)`; the issue is OMITTED entirely when the helper returns None; the same conflict rule as the runtime is applied in evidence. All 6 JS tests pass.

### 6.2 Harm categories emitted as "denied" by default (5 failures → 0, plus 1 test updated)
My evidence emitted all four `harm_*` as "denied" when the category wasn't mentioned. `resolve_harm` in `src/laya_v72_safety.py` returns DENIED on a denied fact, so every unstated category counted as positively denied: `pwdva_18_disposition` returned pwdva-18 "inapplicable" (`harm_denied_no_current_risk`) and the graph's §5b guard removed pwdva-18. This broke `test_specific_danger_survives_separate_broad_denial`, `test_end_to_end_lockout_and_child_only_father`, `test_grounded_isolation_batch_invariance_and_edge_guards`, `test_maintenance_applicability_matrix`, and `test_independent_economic_control_survives_broad_denial`. **Fix:** an unstated harm category is **"unknown"** (absence of a mention is not a denial of the category); anchors run on `vio_text` (the negation-masked text), and `_HARM_VERBAL_RE` gained past-tense "threatened to kill/harm/hurt/beat". **Behaviour change (deliberate, test updated):** `test_independent_economic_control_survives_broad_denial` now expects the 'safety' escalation to be present — "takes my wages / prevents bank access" mints `harm_economic`=supported (economic abuse under PWDVA s.3), and the safety module's own design treats ANY alleged harm as a current risk → GUIDANCE-level escalation; the referral (protection officer / support service) is the correct PWDVA referral for economic abuse. The test's pre-P2 assertion of NO safety escalation predates the `harm_economic` key. Its core assertions (BASIS_BLOCKER False, pwdva-20 kept) still hold. Pre-existing gap noted, NOT fixed: the `violence` fact itself already mints "supported" for "He never beats me." / "He does not hit me." (the negation mask doesn't cover those forms) — my harm keys match its behaviour exactly.

### 6.3 Structured `existing_orders` fabricated from a bare statute mention (1 failure → 0)
`test_new_maintenance_order_is_not_treated_as_existing_order_enforcement` returned 'needs_review' instead of 'assessment' with `kept: []`. Mechanism: the text "apply for a new BNSS 144 maintenance order" names the statute under which a NEW order is sought, but the pre-existing prospective regex misses that statute-interleaved form, so the pre-existing `existing_order` flag is already True there; my producer then assembled a structured entry from the statute name alone, which engaged the double-recovery guard and dropped bnss-144. **Fix (tightened bare-order rule, both producers):** a structured entry is assembled only when an ISSUED order is evidenced — an ORDER_ISSUED anchor, an issuing-forum phrase, or a legacy verdict. A bare statute name is NOT enough. The graph derivation additionally PRESERVES an evidence-supplied structured entry instead of rebuilding (and only builds one itself when forum is known or legacy is verified True — a denied legacy fact is not an order detail). Regression tests added: new-order ask → `existing_orders` denied/[]; genuine issued order ("The Family Court passed a maintenance order under BNSS 144 in 2022…") → supported with statute bnss-144, forum family court, arrears True.

### 6.4 Generator counterpart negatives (training quality)
P2K-02/03 (SMA) now bind `marriage_solemnized_under_hma` negative; P2K-04 (HMA) binds `marriage_solemnized_under_sma` negative. EN scratch: hma 30 pos / 60 neg, sma 60 pos / 30 neg. (The balanced builder has no SMA-marriage record, so the generator is the in-scope source for these denials.)

### 6.5 Balanced-builder denied coverage (1 failure → 1 failure, different fact)
The balanced test requires a denied example for every issue and every fact in the balanced train set. Added denied bindings for 34 of the 35 missing facts to existing specs (no new template text in any language — KN archetypes still need Kannada authorship): harm/ask heads onto `bal_deny_violence_maint` (explicit "no physical cruelty or threat" text) and `bal_deny_js_and_divorce_for_restitution` (restitution-only record); `minor_child_under_five`, `existing_order_statute_bnss144`, `issuing_forum`, `pending_at_commencement`, `legacy_order_procedure_verified`, `new_route_same_claimant` onto `bal_deny_lump_interim_existing_prospective` ("no children at all", "no earlier court order yet", "no matrimonial suit pending"); `marriage_solemnized_under_sma` denied onto `bal_male_pending_hma_interim` (an HMA case is not SMA); `marriage_solemnized_under_hma` denied + the six `forum_*` denied onto `bal_oos_domains` — vacuous on out-of-scope records (no marriage to solemnise; no aggrieved person / residence / marriage place to ground any forum fact). These are coverage denials; in-scope denied examples must come from the P2K kernels on corpus rebuild.

## 7. NEEDS-DATA list (for the data lanes)

- **`family_court_established` — denied side (the suite's 1 remaining failure).** Positive side exists (P2K-20, 30 pos in scratch). No grounded denied example exists anywhere: no builder spec, generator kernel, or corpus record states that no Family Court is established for an area (an out-of-scope record does NOT entail it — the proposition is about the area, not the parties — so it was deliberately NOT placed there). Needed: a record set where no Family Court is established (e.g. a Magistrate-forum record in a district without a Family Court), or a P2K forum kernel binding it negative. Until that lands, `test_balanced_split_eliminates_zero_denied_and_keeps_dev_disjoint` fails with "Missing denied examples for fact family_court_established".
- **`succession_share`, `succession_will_validity`:** producers registered (heads + evidence regexes); generator support is oos prose only (P2K-19 will-validity; succession share already has SCP-05) because no graph route exists (Lane 1 M1/M2) and ingest rejects non-empty facts on out-of-scope records. 0 bound in-scope examples — needs the graph route first.
- **`reconciled_dates`, `new_route_same_claimant`:** no text anchor in evidence or generator — generator-bound only when data lanes supply text.
- **`domestic_violence_prima_facie`, `existing_orders`, `void_voidable_ground`:** derivations, never bound by design; their training signal comes from their input keys (harm_*, existing_order_enforcement + statute/forum, marriage_void_asked/annulment_fraud_asked). `new_route_section`: route-supplied, never bound by design.
- **KN/Kanglish archetypes** for the text-anchored keys: need Kannada authorship (file specs, do not invent Kannada text). KN got vocab + auto-bind + enums only.

## 8. Open follow-ups (not silently fixed)

- Oracle runner's `enums_from_people` needs `governing_act` / `lived_apart_duration` / `issuing_statute` derivations once the graph consumes those enums (currently only `child_age_band` added).
- Graph wiring to actually consume the new keys (hmga-1956-s6 age gate, governing_act routing, PWDVA s.3 gate, hma-10 routing) belongs to the graph lanes. The contract's reverse-dead lists (36 heads + 4 enums "NEVER read by the graph") are their worklist.
- The (b)-class legal questions (Q-LOCKOUT-18, Q-THREAT-LOCKOUT, Q-CHILD-AGE-KEY residue, etc.) remain undecided and were not touched.
- P2K-05 (threat-only lockout) deliberately asserts no pwdva-18 position (no rej entry) — the lockout-limb convention is undecided.
- `test_f6_no_key_all_unknown_after_fix` is scoped to `FACTS[:28]` because new heads are legitimately all-unknown until data lands.
- The EN generator has no `--out` flag: any future scratch build must temp-patch `OUT_PATH`/`MANIFEST_PATH` to /tmp and revert, verifying with `git status` that the real corpus files are untouched. (Scratch artifacts this session: `/tmp/p2_scratch2/corpus_en.jsonl` + manifest; `/tmp/gen_v8_en.py.mine.bak`.)
- The forum six + `marriage_solemnized_under_hma` denied examples in the balanced builder are vacuous coverage denials on out-of-scope records (§6.5) — replace with in-scope denied examples from the P2K kernels on corpus rebuild.

## 9. Files changed (this lane; uncommitted)

- `src/laya_schema_v71.py` — 14 missing keys appended to `KNOWN_FACT_KEYS` (199 → 213, append-only).
- `docs/graph10x_fact_key_registry.json` — 14 new entries + `producer` on all 48 P2 fact/enum keys (181 → 195).
- `src/laya_v7_classifier.py` — ISSUES 11 → 12, FACTS 28 → 64, ENUMS 3 → 7; `judicial_separation_requested` fallback; `minor_child_under_five` backstop; `child_age_band` enum derivation; loader `governing_act` derivation + new-head default fix.
- `scripts/ingest_v8.py` — `FACT_TO_ISSUE` JS mapping; `flatten_facts` minor_child_under_five backstop.
- `docs/hardcore/oracle/run_corpus_oracle_v43.py` — `enums_from_people` + `child_age_band`.
- `src/laya_v7_graph.py` — `DEAD_KEY_DERIVATIONS` 7 → 9; `derive_dead_keys` prima_facie + structured `existing_orders` (tightened rule + preserve evidence entry, §6.3).
- `src/laya_integrated.py` — `BRIDGE_DERIVED_KEYS` + `void_voidable_ground` derivation; `_enums_from_facts` for the 4 new enum heads.
- `src/laya_v7_evidence.py` — P2 regexes/parsers + computation block + 46 new `facts` entries + standalone `existing_orders`; harm unknown-by-default (§6.2); JS follows the runtime helper (§6.1); tightened existing_orders rule (§6.3).
- `src/laya_v72_integration.py` — `_parse_date` / `existing_orders_from_facts` unwrap `FactEvidence.value`.
- `data/synthetic_v8/schema_v8.json` — fact_key enum 28 → 68; registry 31 → 76, zero PRODUCER_MISSING; `enums` property.
- `scripts/gen_v8_en.py` — 68-key vocab; `TARGETS += p2_fact_keys: 720`; 24 P2K kernels; auto-bind + record enums; counterpart negatives (§6.4).
- `scripts/gen_v8_kn.py` — 68-key vocab; auto-bind + record enums (no new KN archetypes).
- `scripts/build_balanced_grouped_corpus.py` — denied coverage for the JS issue/fact + 34 facts (§6.5).
- `tests/test_fix_p2_producers.py` (new, 29 tests) — contract check; evidence probes incl. negative controls; loader derivations; generator auto-bind; bare/new-order/generic-order existing_orders regressions; harm unknown-by-default.
- `tests/test_v8_loader.py`, `tests/test_graph10x_wiring.py`, `tests/test_pwdva_evidence.py` — updates noted in §3.

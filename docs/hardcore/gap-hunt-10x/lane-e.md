# Lane E — Stage-1 / fact-key coverage gap hunt (10x accuracy push)

- **Lane:** E (Stage-1 / fact-key coverage)
- **Date:** 2026-11-30
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only)
- **Scope:** which layman phrasings never map to any fact key; which keys/sections are missing or dead — with evidence. No sealed material opened (`test-bank/sealed/` untouched). Every number below was recomputed from a primary file in this working copy by this lane, except where explicitly marked "memory-reported, not re-verified here".
- **Method:** (1) enumerated the vocabularies in `data/synthetic_v8/schema_v8.json`, `src/laya_v7_classifier.py`, `src/laya_schema_v71.py`, `docs/graph10x_fact_key_registry.json`, `graph/laya-crpc-bns-section-decision-tree-v4.3.json`; (2) counted actual fact-key bindings in `data/synthetic_v8/merged.jsonl` (4,805), `merged_post_f4.jsonl` (3,857), `train.jsonl` (3,240), `dev.jsonl` (617), and `data/synthetic_v7_1/train.jsonl` (7,500) for comparison; (3) ran all 32 test phrasings through the live rule-based Stage-1 emitter `extract_grounded_v7` (`src/laya_v7_evidence.py`) and 4 of them end-to-end through `evaluate_stage2_v7` (`src/laya_v7_graph.py`); (4) string-searched every Stage-1 file for each of the 159 new keys; (5) re-ran `scripts/check_graph_contract.py`.

## Headline counts

| Count | What |
|---|---|
| **163** | Keys with **no working text-level Stage-1 emission path**: 159 new v7.2 keys + 3 `PRODUCER_MISSING` keys + 1 `UNCOVERED` key (`judicial_separation_requested`) |
| **159 / 159** | New v7.2 fact keys that the rule-based extractor (`src/laya_v7_extractor.py`) never mentions — 0 mentions; the classifier head mentions 0; the v8 generators mention 0 |
| **127 / 149** | Keys consumed by the v7.2 Stage-2 modules (my regex scan) that have **no** classifier / evidence / bridge / enum emitter at all |
| **3** | `PRODUCER_MISSING` keys in the schema registry, excluded from the `fact_key` enum by construction |
| **1** | Key with no producer, derivation, or default anywhere: `judicial_separation_requested` — `check_graph_contract.py` exits 1, A1 gate FAIL |
| **51 / 83** | Graph sections that **never** appear in `expected_sections` in the merged 4,805-record corpus (only 32 distinct sections ever expected) |
| **8 / 9** | Missing-keyword ids (M1–M6) with **zero** corpus records — only `succession_daughter_share` appears at all (×10, `applies:false` only) |
| **17 / 32** | Test phrasings that fire **no actionable issue or the wrong route** (15 fire no issue at all; 2 fire an issue but the wrong route: #24 SMA-as-HMA, #27 senior-citizen-as-child) |
| **0 / N** | Supported facts fed to Stage 2 by the ingest oracle path: `flatten_facts` returns `None` for every key on canonical records (see §5) — the merge report's 30% oracle ceiling was measured on that feed |

**Single biggest Stage-1 gap:** the v7.2 graph is 159 keys deep and Stage 1 cannot say any of them. Registration (`KNOWN_FACT_KEYS` 40 → 199) only makes the keys *recognised*; no emitter — regex, classifier head, generator, or loader — produces a single one from user text. Every v7.2 route that turns on one of those keys is dormant on live questions, and the only thing standing between a user and those routes is a clarification question or silence. Second-biggest, and the one that corrupts measurement itself: the ingest oracle feeds Stage 2 all-`None` facts (§5).

---

## 1. The vocabulary as it exists

| Vocabulary | Size | Source |
|---|---|---|
| Classifier fact heads (`FACTS`) | **28** | `src/laya_v7_classifier.py` L172–200 |
| Classifier issues (`ISSUES`) | **11** | `src/laya_v7_classifier.py` L139–152 (`maintenance, custody, residence, divorce, stridhan, joint_property, violence, dv_compensation, restitution, birth_certificate, procedure`) |
| Classifier enum heads | 3 | `claimant_sex, claimant_role, modality_time` |
| Schema `fact_key` enum (v8, bound facts) | **28** (same 28) | `data/synthetic_v8/schema_v8.json`, `properties.facts.items.properties.fact_key.enum` |
| Schema fact-key registry | **31** (28 + 3 `PRODUCER_MISSING`) | `schema_v8.json`, `fact_key_registry.keys` |
| `KNOWN_FACT_KEYS` (registered) | **199** | `src/laya_schema_v71.py` L162–374 |
| Graph-10x fact-key registry | **181** (62 verified / 117 unverified) | `docs/graph10x_fact_key_registry.json`; registry ⊆ `KNOWN_FACT_KEYS` (verified by set comparison) |
| Keyword registry | **36 keyword_ids** = 27 present + 9 missing, grouped as 33 core keywords (M1 = 3 ids, M2 = 2 ids) | `schema_v8.json`, `keyword_registry.keywords` |
| Graph sections (v4.3) | **83** | `graph/laya-crpc-bns-section-decision-tree-v4.3.json`, `counts.sections = 83` |
| Graph phrasebook (static data) | 126 phrases, 19 mappings, 156 synonyms, 7 issues | graph JSON `stage1.phrasebook` / `mappings_detail` |

Note on the "33 core keywords / 6 missing" phrasing in the plan: the plan counts 6 missing *groups* M1–M6; the schema expands them to 9 keyword_ids (M1: `succession_intestate`, `succession_daughter_share`, `succession_will`; M2: `adoption_relative_child`, `adoption_single_parent`; M3: `family_courts_act`; M4: `transition_bnss_531`; M5: `cruelty_dowry_bns85`; M6: `dv_definition_pwdva3`). Both counts are correct at their own level of grouping.

## 2. The three Stage-1 emitters (what "Stage 1" actually is in code)

There is no single Stage-1 module. Three different emitters feed Stage 2, plus a static phrasebook that no runtime code consults:

1. **Classifier fact head** — `src/laya_v7_classifier.py` `FACTS` (28 heads, 4 states each: supported/denied/unknown/conflicting), converted to Stage-1 facts by `_classifier_to_stage1` (`src/laya_integrated.py` L410–467). This is what the v8 fine-tune is training. It can emit only the 28.
2. **Rule-based evidence extractor** — `extract_grounded_v7` (`src/laya_v7_evidence.py` L709–1193), reached via `extract_v7(mode="evidence")` and `_rule_based_stage1` (`src/laya_integrated.py` L532). It emits the 28 FACTS **plus** derived/meta keys (see §3.2): `domestic_relationship`, `first_demand_never_made`, `forum_question_asked`, `procedure_how_to_asked`, `interim_only_asked`, `interim_unpaid_with_joint_or_parallel`, `money_fact_child_or_parallel`, `stay_in_house_under_eviction_pressure`, `stridhan_held_by_inlaws_refused`, `stridhan_safe_in_own_possession`, `stridhan_abandoned_or_undisputed`, `urgent_safety_risk`, `hypothetical_or_joint_prop_fact_only`, `no_dispute_empty`, `stridhan_held_or_disposed`, `pwdva_monetary_basis_blocked` (L1141). English-regex only; Kannada/Kanglish phrasings go through the classifier path in `_auto_stage1`, not through any Kannada phrasebook.
3. **Bridge derivations** — `_attach_bridge_facts` (`src/laya_integrated.py` L238–283) + `derive_dead_keys` (`src/laya_v7_graph.py` L296–356), the latter applied fill-if-absent inside `evaluate_stage2_v7` (L663–665). `BRIDGE_DERIVED_KEYS` (`src/laya_integrated.py` L211–226) adds `arrears_recovery_asked`, `maintenance_variation_asked`, `post_decree_lump_sum_enforcement`, `judicial_separation_act`, the `*_negated` projections, and the 7 dead keys.
4. **Static phrasebook (NOT an emitter)** — the graph JSON's `stage1.phrasebook` (126 phrases) and `mappings` (19 mappings, 156 synonyms) live in `graph/v2-lanes/lane1-phrasebook.json` / `lane2-stage1-mapping.json`. The only code that loads them is `src/merge_v2.py` L28–29 — a build-time mechanical walk that produced the graph JSON itself. No runtime, extractor, classifier, or loader code reads them. The 21 Kannada phrases are therefore documentation, not coverage: a Kannada phrasing outside those 21 has no regex path at all and depends entirely on the classifier.
5. **Loader derivation (bound → flat), two copies, one broken** — the correct one is `derive_flat_facts_with_provenance` (`src/laya_v7_classifier.py` L772–862, with `_normalise_bound_fact` L878 mapping `polarity` → `state`). The ingest copy `flatten_facts` (`scripts/ingest_v8.py` L1112–1126) reads `f.get("state")` — but canonical v8 bound facts carry **only `polarity`, no `state` field** (verified on `merged.jsonl` record 1: `{'fact_key': 'money_fact', 'person_id': 'P2', 'proceeding_id': None, 'polarity': 'positive', 'span_start': 3, 'span_end': 41, ...}`). See §5.

---

## 3. Dead-key list, with evidence

### 3.1 D1 — `PRODUCER_MISSING`: 3 keys (cannot be emitted, cannot even be recorded)

From `schema_v8.json` `fact_key_registry.keys` (`producer_type: "missing"`), each deliberately **excluded from the `fact_key` enum**, so a corpus record using one fails schema validation by construction:

| Key | Needed for | Consumer today |
|---|---|---|
| `adoption_asked` | "I want to adopt" (Lane 2 F7) | none — HAMA adoption is M2 (missing); JJ/CARA adoption is keyword 24 (`jj-adoption-s61`, present unreviewed) |
| `succession_share` | "I want my father's property share" (Lane 2 F8-E2; plan §4.2 C-05 / §5 C-05) | none — no graph route (M1 missing). F8-E2 as written *stretches* `joint_property_claim` for this and says so in its note |
| `succession_will_validity` | "Is my husband's will valid?" (Lane 2 F8-E3) | none — F8-E3 as written stretches `money_fact` with state `conflicting` for this |

Merge-report DEC-4 is confirmed: F7/F8 generation deferred for Run #1 on exactly these 3 keys. **Verification:** registry text for all three says `PRODUCER_MISSING — do not generate records using this key until registered`; the v8 corpus contains zero records using any of them (they cannot validate).

### 3.2 D2 — The 7 graph dead keys: fixed in the graph, but 2 are semantically hollow

The graph-10x Lane 02 fix is real and verified in this working copy: `derive_dead_keys` (`src/laya_v7_graph.py` L296–356) derives all 7, and `evaluate_stage2_v7` applies them fill-if-absent (L663–665); the bridge delegates to the same function (`src/laya_integrated.py` L283). The evidence extractor also emits all 7 (`src/laya_v7_evidence.py`). So these 7 are **no longer dead on the graph path** — the merge report's underlying claim (Stage 1 emits none of them) is stale for this set. What remains is a quality defect, not a coverage defect:

| Key | Derivation (graph L322–345) | Gap |
|---|---|---|
| `money_fact_child_or_parallel` | `child_maintenance_only` only | OK (corrected from the bridge's looser version) |
| `stay_in_house_under_eviction_pressure` | lockout AND residence_claim | Outcome-redundant in its sole graph use (per the L02 comment); a genuine "stay-intent without lockout" signal needs a new head |
| `stridhan_held_by_inlaws_refused` | claim AND (demand OR sold) | Outcome-redundant in its sole graph use; holder identity (in-laws vs husband) needs a new head |
| `stridhan_safe_in_own_possession` | **hard-coded `False`** (L331–336: "No possession signal exists in the 28 classifier facts") | **Hollow.** "My gold is safe with me" can never be distinguished from "no Stridhan mentioned". Both this and the next key read `denied` on every question |
| `stridhan_abandoned_or_undisputed` | **hard-coded `False`** (same comment) | **Hollow**, same cause |
| `urgent_safety_risk` | `child_safety_risk` only (L337–341: "Imminent-danger language has no classifier head") | **Partial.** "He threatens to kill me" fires `violence` + the evidence regex, but the classifier path has no urgency head; the graph ORs `violence` into `urgent_safety` itself at the use site, so this only matters for the v7.2 safety routes that read the key directly |
| `hypothetical_or_joint_prop_fact_only` | `modality_time == hypothetical` OR (joint_property_claim AND no other live fact) | OK |

### 3.3 D3 — `judicial_separation_requested`: the one key nothing supplies (A1 gate FAIL)

`python3 scripts/check_graph_contract.py` (re-run by this lane, exit 1):

- Graph-consumed fact/enum keys: **63**. Classified: FACT 27, DERIVED 26, ENUM 3, DEFAULTED 2, LEGACY 3, ALIAS 1, **UNCOVERED 1**.
- The one UNCOVERED key: **`judicial_separation_requested`** — read in `evaluate_stage2_v7`'s judicial-separation slice (`src/laya_v7_graph.py` L1042–1043: fires the `judicial_separation_disposition` alongside `_wanted("judicial_separation")`), with no classifier head, no derivation, no default. On the classifier path it reads `False` on every question.
- Companion defect: the **issue** `judicial_separation` is also never emitted by Stage 1. The classifier's 11 `ISSUES` do not include it; the evidence extractor's issue dict is built from the same 11. The only place the issue is ever created is the runtime session-amendment path (`src/laya_runtime.py` L634–653) and tests. Empirically (§4, phrasing 10): "I want to live separately with a court order but I do not want divorce" fires the *fact* `judicial_separation_only` but **no issue**, so `_wanted("judicial_separation")` is False and the slice can only fire via the uncovered fact key — which never fires. The judicial-separation route is therefore reachable only through a runtime amendment, never from a first question.

### 3.4 D4 — Reverse-dead: emitted, never read (signal dies in Stage 2)

From `check_graph_contract.py` output (re-run): "Facts NEVER read by the graph: `school_fees_fact`"; "Issues NEVER read by the graph: `procedure`".

- `school_fees_fact` — emitted by the evidence extractor (`src/laya_v7_evidence.py`, `_SCHOOL_FEES_RE`) and present in the v8 corpus (115 records, all positive; §3.5). Stage 2 never reads it, so "I need money for my daughter's school fees" (§4, phrasing 13) gets exactly the same sections as a bare maintenance ask. The school-fees amount node exists only as a document node (`doc-school-fee-amount`), never as a kept section.
- `procedure` issue — emitted by the extractor for "which court / how do I file" questions (§4, phrasing 17: `forum_question_asked` fires), but the graph never reads the `procedure` issue. Forum answers come from procedure nodes, not from the issue.

### 3.5 D5 — Thin / degenerate keys in the v8 corpus (defined, barely or never trained)

Counts recomputed by this lane from `data/synthetic_v8/merged.jsonl` (4,805 records, 14,922 bound facts), `merged_post_f4.jsonl` (3,857 / 11,638), `train.jsonl` (3,240), `dev.jsonl` (617). All 28 enum keys appear in the merged corpus — none is zero-count — but several are degenerate:

| Key | Merged (4,805) | Post-F4 (3,857) | Dev (617) | Degeneracy |
|---|---|---|---|---|
| `birth_cert_asked` | 15, all positive | 15 | **0** | 15 examples total; dev cannot measure it at all |
| `in_scope` | 60, **all positive** | 60 | **0** | **No negative example in v8.** The out-of-scope signal is untrainable from v8. Contrast v7.1 train (7,500): `in_scope` supported 7,103 / **denied 397**. The v8 corpus dropped the entire OOS class |
| `joint_property_claim` | 332 (327 pos / 5 neg) | **5, all negative** | **0** | The F4 fix pass wiped out every positive instance (327 → 0 positive). Post-F4, the key exists only as a negative. Any `hma-27`-via-joint-property signal in training now comes from `stridhan_claim` alone |
| `explicit_residence_order_only` | 65, all positive | 65 | 12 | Single polarity; never denied |
| `school_fees_fact` | 115, all positive | 115 | 6 | Single polarity; and reverse-dead (§3.4) |
| `judicial_separation_only` | 85, all positive | 85 | 35 | Single polarity |
| `lump_sum_settlement` | 85 (80 pos / 5 neg) | 85 | 6 | Near-single-polarity |
| `decree` | 105, all positive | 105 | 6 | Single polarity |
| `existing_order_enforcement` | 148 (143 pos / 5 neg) | 148 | 37 | Near-single-polarity |
| `being_filed` | 230 (165 pos / 65 uncertain) | 230 | 36 | Never negative |

Two structural notes: (a) the corpus has **no `conflicting` polarity at all** in v8 (merge report DEC-6: strict conflicting count 5 vs minimum 300 — the will-validity case, F8-E3, is the one place that state is needed, and it is deferred with the key); (b) `dev.jsonl` is missing 3 of the 28 keys entirely (`birth_cert_asked`, `in_scope`, `joint_property_claim`), so the group-disjoint dev cannot measure them even in principle.

### 3.6 D6 — The 159 new v7.2 keys (the bulk of the dead-key problem)

`KNOWN_FACT_KEYS` is 199 (`src/laya_schema_v71.py` L162–374); the pre-graph-10x set was 40. The 159 new keys are registered and defined in `docs/graph10x_fact_key_registry.json` (181 keys, registry ⊆ KNOWN — verified by set comparison), but **no Stage-1 emitter produces any of them from text** (full verification in §6). Thematically they fall into: governing-act / forum keys (`governing_act`, `governing_act_confirmed`, `governing_regime`, `forum_*` ×6, `family_court_established`, `marriage_solemnized_under_hma/sma`, `marriage_registered_under_sma/chapter_iii`); harm keys (`harm_physical/sexual/verbal_emotional/economic`, `domestic_violence_prima_facie`, `threat_of_harm`, `third_party_report`, `dv_injury`); nullity/voidability keys (`impotence_at_marriage/institution`, `mental_disorder_*`, `non_consummation_wilful_refusal`, `prohibited_relationship`, `sapinda_relationship`, `spouse_living_at_marriage`, `consent_by_coercion_or_fraud`, `pregnant_by_other_at_marriage`, `petitioner_knew_pregnancy_at_marriage`, `voidability_limitation_expired`, `voidable_time_limit_expired`); dates/savings keys (`marriage_date`, `marriage_date_known`, `filing_date`, `alleged_conduct_date`, `pending_at_commencement`, `legacy_order_procedure_verified`, `new_route_*`, `reconciled_dates`, `dates_conflicting`); custody/guardianship keys (`child_age_band`, `guardianship_asked`, `guardianship_subject`, `natural_guardian_claim`, `gwa_application_pending`, `temporary_custody_asked`, `welfare_assessment`, `minor_currently_at_risk`, `minor_ordinary_residence_known`); adoption keys (`adopter_eligible_hama`, `adopter_hindu`, `adoption_path_hint`, `child_legally_free`, `home_study_done`, `cara_registered`); succession keys (`succession_governing_law`, `will_exists`, `relationship_to_deceased`, `property_type`, `date_of_death`, `date_of_death_known`, `deceased_hindu`, `estate_inherited_by_heirs`, `dependant_no_share_in_estate`, `hama_dependant_category`, `widowed_daughter_in_law_claim`); maintenance-detail keys (`wife_maintenance_asked`, `child_maintenance_asked`, `aged_parent_maintenance_asked`, `unmarried_daughter_maintenance_asked`, `wife_no_independent_income`, `claimant_unable_to_maintain_self`, `respondent_has_sufficient_means`, `respondent_is_parent`, `father_in_law_coparcenary_means`, `remarried`, `mwpsc_*`, `bnss_144_claim_parallel`); and the SMA/HMA procedural keys (`sma_proceeding_pending`, `sma_decree_passed/being_passed`, `proceeding_pending_other`, `ex_parte_posture`, `rcr_decree_non_compliance`, `withdrawn_without_reasonable_excuse`, `reasonable_excuse_for_withdrawal`, `lived_together_after_knowledge_free_consent`, `intercourse_after_discovery_with_consent`, `court_leave_exceptional_hardship`, `marriage_less_than_one_year`, `respondent_not_heard_seven_years`, `ground_not_heard_alive_seven_years`, `respondent_outside_india`, `husband_not_resident_in_india`, `husband_alive`, `alternate_relief_requested`, `separation_grounds_stated`, `judicial_separation_act`, `judicial_separation_requested`, `existing_orders`, `issuing_statute/forum`, `existing_order_*`, `state_law_*`, `correction_needed`, `registration_delay`, `entry_exists`, `paperwork_contradictory`, `location_checked/sufficient`, `petitioner_resides_in_district`, `parties_last_resided_together_in_district`, `respondent_resides_in_district`, `wife_petitioner_resides_in_district`, `wife_domiciled_three_years_resident`, `aggrieved_person_identified`, `domestic_relationship_former`, `shared_household_current/former`, `pwdva_application_pending`, `interim_protection_needed`, `monetary_loss_linked`, `relief_sought`, `triple_talaq_alleged`, `coercion_or_trafficking`, `below_minimum_age_at_marriage`, `party_age_at_marriage`, `party_sex`, `child_hindu`, `claimant_hindu`, `hama_applicable`, `hmga_applicable`, `marriage_record_act/present`, `marriage_solemnized_in_district`, `custom_permits_prohibited_relationship`).

### 3.7 D7 — Dead sections: 51 of 83 graph sections never expected in the corpus

Only **32 distinct sections** ever appear in `expected_sections` across the merged 4,805 records. The 51 never expected, grouped:

- **Procedure/document nodes (17 — arguably not "expected" by design, but then they have no training signal either):** `proc-court-family-court`, `proc-court-magistrate`, `proc-filing-hma`, `proc-filing-magistrate`, `proc-interim-relief`, `proc-evidence`, `proc-final-order-enforcement`, `proc-divorce-gate`, `proc-timeline-staged`, `doc-marriage-proof`, `doc-birth-certificate`, `doc-income-ask-not-demand`, `doc-school-fee-amount`, `doc-husband-whereabouts`, `doc-stridhan-list-proof`, `doc-residence-proof`, `births-deaths-act-1969`.
- **Statutory sections with zero corpus expectation (34):** `sma-22`, `sma-23`, `sma-24`, `sma-25`, `sma-27`, `sma-27a`, `sma-36`, `sma-37`, `sma-38` (the entire SMA family except `sma-28`, which has 25); `gwa-7`, `gwa-9`, `gwa-12`, `gwa-17`, `hmga-1956-s13` (all guardianship detail except `gwa-1890`); `hama-18`, `hama-20`, `hama-21`, `hama-22` (all HAMA maintenance except `hama-19`, which has 10); `mwpsc-5`, `mwpsc-9`, `mwpsc-12` (all senior-citizen detail except `mwpsc-4`, which has 10); `pwdva-23`, `pwdva-26`, `pwdva-27`, `bnss-147`; `dmma-1939-s2`, `mwprda-1986-s3`, `mwprda-1986-s4`, `mwpma-2019-s3`, `divorce-act-1869-s10`, `divorce-act-1869-s22`, `pmda-1936-s32`, `pmda-1936-s34`, `fma-1969-s18` (the entire Muslim/Christian/Parsi/foreign-marriage family).
- **Barely alive (1–20 expectations):** `hma-11` 20, `hma-12` 20, `pwdva-21` 20, `jj-adoption-s61` 20, `hama-19` 10, `mwpsc-4` 10, `pcma-2006-s3` 10, `pcma-2006-s12` 10, `rbd-1969-s13` 10, `rbd-1969-s15` 5.

Consequence: a classifier trained on this corpus can never predict 34 statutory sections, because they have zero positive labels. The SMA, GWA-detail, HAMA-detail, MWPSC-detail, and non-Hindu-divorce routes are dead *in training* even though the graph contains them.

---

## 4. Phrasing → missing-key table (32 phrasings, run live)

Run 2026-11-30 by this lane: each phrasing passed through `extract_grounded_v7` (`src/laya_v7_evidence.py`, the rule-based Stage 1). "Facts fired" lists supported facts **excluding** the always-on generic ones (`in_scope`, `domestic_relationship`, `claimant_sex`, `claimant_role`), which fire on nearly every in-scope phrasing and carry no issue signal. "Kept" is `evaluate_stage2_v7` output, run for the 4 phrasings marked †; for the rest, kept is inferred from the issue set (Stage 2 keeps nothing without a `requested` issue) and marked as such. "Missing key" names the fact key that *should* fire (registered in `KNOWN_FACT_KEYS` / registry where noted, else a new key that needs registering).

| # | Layman phrasing | Issue fired | Facts fired (supported, excl. generic) | Should fire / missing key | Result today |
|---|---|---|---|---|---|
| 1 | My husband threw me out of the house and changed the locks. | residence, violence | `coercive_eviction_or_lockout`, `residence_claim` | — (covered) | † kept `pwdva-17, pwdva-19, pwdva-18` ✓ |
| 2 | He took my jewellery and gold given at my wedding and will not return it. | stridhan | `stridhan_claim`, `demand_made`, `stridhan_held_or_disposed` | — (covered) | Works (HMA 27 / BNS 316 route) |
| 3 | My 4-year-old daughter lives with me, I want her custody. | custody | `child_fact`, `custody_claim`, `minor_child` | **`child_age_band`** (registered, no emitter) — the under-five / age-band distinction the F4 custody residual needs; also `temporary_custody_asked` | Custody fires, but no age signal: the hmga-1956-s6 ×616 under-five residual cannot be resolved from this |
| 4 | He married again without divorcing me. | **none** | *(none)* | **No key exists.** Needs a new key, e.g. `second_marriage_during_subsistence` / `bigamy_alleged` (graph `mappings_detail.unmapped_terms`: "second marriage / bigamy" → escalate, no verified id; flagged `hma-bigamy-unverified`). Nearest registered key `spouse_living_at_marriage` is a nullity ground, not bigamy | † kept `[]`, `in_scope: True`, `oos_handoff: false`, escalations `procedure, court` only. Silent — not even an OOS handoff |
| 5 | I want my father's property share, my brother took everything after father died. | **none** | *(none)* | **`succession_share`** (D1, PRODUCER_MISSING) + `succession_governing_law`, `relationship_to_deceased`, `property_type`, `date_of_death_known`, `deceased_hindu`, `estate_inherited_by_heirs` (all registered, no emitter) | † kept `[]`, `in_scope: True`, `oos_handoff: false`. Silent. Only 10 corpus records even mention the concept, all `applies:false` |
| 6 | My husband beats me every week. | violence | `violence` | **`harm_physical`** + `domestic_violence_prima_facie` (registered, no emitter) — the PWDVA s.3 definitional threshold (M6) | Violence fires; PWDVA s.18 kept only if a protection ask is present (v4.3 gate). No s.3 definition key exists to judge *whether this counts as DV* |
| 7 | My husband gives me no money for food and rent. | maintenance | `money_fact` | — (covered for BNSS 144) | Works for maintenance; quantum unanswerable (no income key — phrasebook unmapped term, §4 note) |
| 8 | He demands dowry money from my parents and harasses me for it. | violence | `violence` | **No key exists for dowry demand / cruelty.** M5: BNS s.85 + Dowry Prohibition Act missing. Registered `harm_economic`, `harm_verbal_emotional`, `domestic_violence_prima_facie` have no emitter | † kept `[]` — `pwdva-18` disposition `inapplicable`, reason `pwdva_18_gated_no_protection_ask`. A dowry-harassment question with no explicit protection ask gets **nothing**, despite `violence` firing |
| 9 | I want a divorce, we both agree to end the marriage. | divorce | `divorce_asked` | `mutual_consent` did **not** fire on "we both agree" — the regex needs explicit mutual-consent wording; `governing_act_confirmed` (registered, no emitter) | Divorce fires; mutual-consent route (HMA 13B) depends on the consent regex hitting |
| 10 | I want to live separately with a court order but I do not want divorce. | **none** | `judicial_separation_only` | **`judicial_separation_requested`** (D3, UNCOVERED) + the `judicial_separation` **issue**, which no Stage-1 emitter produces | Fact fires, issue doesn't → Stage 2 slice unreachable from a first question (§3.3) |
| 11 | My husband left me and I want him to come back and live with me. | restitution | `restitution_asked` | — (covered); `withdrawn_without_reasonable_excuse` / `reasonable_excuse_for_withdrawal` (registered, no emitter) for the RCR defence side | Works |
| 12 | My husband is not paying the maintenance the court ordered. | maintenance | `existing_order_enforcement`, `money_fact` | `arrears_recovery_asked` / `maintenance_variation_asked` exist only in the extractor's `_post_order_split_facts` (`src/laya_v7_extractor.py` L563–588) — not in the evidence dict used here; `existing_order_statute_bnss144`, `legacy_order_procedure_verified` (registered, no emitter) | Works for enforcement; arrears-vs-variation split is extractor-only |
| 13 | I need money for my daughter's school fees. | maintenance | `child_fact`, `minor_child`, `money_fact`, `school_fees_fact` | — key exists and fires, but **reverse-dead** (§3.4): Stage 2 never reads `school_fees_fact` | Same sections as bare maintenance; school-fees signal discarded |
| 14 | My in-laws sold my gold without asking me. | stridhan | `stridhan_claim`, `demand_made`, `stridhan_held_or_disposed`, `stridhan_sold_or_mortgaged` | — (covered) | Works; note `stridhan_held_by_inlaws_refused` is derived, not text-emitted |
| 15 | I want to adopt my sister's child. | **none** | `child_fact`, `minor_child`, `hypothetical_or_joint_prop_fact_only` (!) | **`adoption_asked`** (D1, PRODUCER_MISSING) + `adopter_eligible_hama`, `adopter_hindu`, `adoption_path_hint` (registered, no emitter). HAMA vs JJ/CARA route undecidable from these facts | † kept `[]`, `in_scope: True`. Also note the spurious `hypothetical_or_joint_prop_fact_only` firing: `child_fact` + `minor_child` with no other live fact trips the derivation (graph L342–345) |
| 16 | I am a single woman and I want to adopt a child. | **none** | `child_fact`, `minor_child` | **`adoption_asked`** + `adopter_eligible_hama`, `child_legally_free`, `home_study_done`, `cara_registered` (JJ/CARA route — plan notes F7-E2 may be a JJ/CARA case, not HAMA; the corpus never uses `jj-adoption-s61` in a record's facts) | kept `[]` (inferred). Single-adopter eligibility has no key path at all |
| 17 | Which court should I go to for my family case? | procedure | `forum_question_asked` | **`family_court_established`, `forum_aggrieved_resides`, `forum_cause_arose`, `forum_place_last_resided`, `forum_place_marriage`, `forum_place_residence`, `forum_respondent_resides`** (all registered, no emitter) | `procedure` issue is reverse-dead (§3.4); forum is answered from procedure nodes, never from a fact |
| 18 | My father died without a will, who gets his house? | **none** | *(none)* | **`succession_share`** (D1) + `succession_governing_law`, `will_exists` (= false — no "will absent" key can fire), `relationship_to_deceased`, `property_type`, `date_of_death_known` | Silent. Intestate succession (M1) has no question shape in the corpus at all |
| 19 | My husband made a will leaving everything to his brother, is the will valid? | **none** | *(none)* | **`succession_will_validity`** (D1, PRODUCER_MISSING) + `will_exists` (registered, no emitter) | Silent. The `conflicting`-polarity case the corpus starves (DEC-6) |
| 20 | My husband died and my in-laws say I get nothing from his property. | **none** | *(none)* | **`succession_share`** (D1) + `widowed_daughter_in_law_claim`, `hama_dependant_category`, `estate_inherited_by_heirs`, `deceased_hindu` — note HAMA s.19 (widowed daughter-in-law maintenance, `hama-19`, 10 corpus records) is the *maintenance* answer, not the succession answer, and nothing distinguishes the two asks | Silent. Widow's succession share vs HAMA s.19 maintenance are conflated by absence |
| 21 | My daughter is 16 and her marriage is being fixed, can I stop it? | **none** | `child_fact`, `minor_child` | **`below_minimum_age_at_marriage`, `child_age_band`, `coercion_or_trafficking`** (registered, no emitter). PCMA ss.3/12 exist in the graph but no key feeds them | Silent, despite `pcma-2006-s3/s12` being in the graph and 10 corpus records each. Age 16 is never extracted — no age key fires from text |
| 22 | My child's birth certificate has the wrong name, how do I correct it? | birth_certificate | `birth_cert_asked`, `child_fact`, `minor_child` | `correction_needed`, `registration_delay` (registered, no emitter) | Works at issue level; the correction-vs-registration distinction has no key |
| 23 | My husband's second wife is claiming maintenance too. | maintenance | `money_fact` | `governing_act_confirmed`, `remarried` (registered, no emitter); polygamy/second-marriage status has no key (see #4) | Fires generic maintenance; the second-wife validity question is invisible |
| 24 | I was married under the Special Marriage Act and want a divorce. | divorce | `divorce_asked` | **`marriage_solemnized_under_sma`, `governing_act_confirmed`, `governing_act`** (registered, no emitter); `sma_proceeding_pending`, `sma_decree_passed` | **Mis-route risk, not just silence:** `divorce_asked` fires the HMA s.13 route. Nothing records that this is an SMA marriage, so SMA s.27 never fires and HMA s.13 fires instead. All SMA sections except `sma-28` have zero corpus expectations (§3.7) |
| 25 | My husband is impotent and we never had a physical relationship. | **none** | *(none)* | **`impotence_at_marriage`, `impotence_at_institution`, `non_consummation_wilful_refusal`** (registered, no emitter) — HMA s.12 / SMA s.25 voidable-marriage grounds | Silent. A core nullity ground has no text path |
| 26 | My husband has not been heard from for 8 years, can I remarry? | **none** | *(none)* | **`respondent_not_heard_seven_years`, `ground_not_heard_alive_seven_years`** (registered, no emitter) — HMA s.13(1)(vii) ground | Silent. "8 years" is never extracted as a duration |
| 27 | My mother is 70 and her son will not look after her, can she claim maintenance? | maintenance | `child_fact`, `minor_child`, `money_fact`, `school_fees_fact` (!) | **`mwpsc_claimant_category`, `mwpsc_application_asked`, `respondent_has_sufficient_means`, `respondent_is_parent`, `senior_citizens_election`** (registered, no emitter) | **Mis-fire:** the extractor reads "mother/son" as a *child* pattern — `child_fact`, `minor_child`, and `school_fees_fact` all fire for a 70-year-old parent. MWPSC ss.4/5/9/12 have no key path; `mwpsc-4` has 10 corpus records, the rest 0 |
| 28 | My husband was married before and did not tell me. | **none** | *(none)* | **`spouse_living_at_marriage`, `consent_by_coercion_or_fraud`** (registered, no emitter) — HMA s.11/s.12 void/voidable grounds | Silent. Prior-marriage concealment is a nullity ground with no text path |
| 29 | He threatens to kill me if I go to the police. | violence | `violence`, `urgent_safety_risk` | **`threat_of_harm`, `harm_verbal_emotional`** (registered, no emitter) | Works at v4 level (`violence` → protection route); the v7.2 `threat_of_harm` distinction is unemitted |
| 30 | I want interim maintenance while my divorce case is going on. | maintenance | `interim_asked`, `interim_only_asked`, `money_fact`, `proceeding_pending_hma` | — (covered) | Works. Note `proceeding_pending_hma` fired here from "divorce case is going on" without an explicit pending-proceeding statement |
| 31 | My husband and I married less than a year ago and I want a divorce now. | divorce | `divorce_asked` | **`marriage_less_than_one_year`, `marriage_date_known`, `court_leave_exceptional_hardship`** (registered, no emitter) — HMA s.14 one-year bar | Divorce fires with no s.14 bar check; the duration "less than a year" is never extracted |
| 32 | My husband's family says our marriage is invalid because we are related. | **none** | *(none)* | **`prohibited_relationship`, `sapinda_relationship`, `custom_permits_prohibited_relationship`** (registered, no emitter) — HMA s.11 / SMA s.24 void-marriage grounds | Silent |

**Tally of the table:** 32 phrasings run. 15 fire a broadly correct issue with the right facts (1, 2, 3, 6, 7, 9, 11, 12, 13, 14, 22, 23, 29, 30, 31 — and of these, 13 is reverse-dead, 31 misses the s.14 bar, 3 misses the age band). **17 fire no actionable issue or the wrong route** (no issue: 4, 5, 8, 10, 15, 16, 17, 18, 19, 20, 21, 25, 26, 28, 32; wrong route: 24 SMA divorce answered as HMA, 27 senior-citizen maintenance read as child maintenance). Distinct missing keys named in the table: **~48** (counting the per-row keys; the full list is the union of §3.6's registered-but-unemitted keys relevant here plus 3 keys that do not exist at all: a bigamy/second-marriage key, a dowry-demand/cruelty key, and a will-absent key).

Two additional phrasebook-level gaps (from the graph JSON itself, `stage1.mappings_detail.unmapped_terms`, 8 terms — all still unmapped in v4.3): dowry demand/harassment, criminal complaint for beating/assault/intimidation (no BNS section other than s.316 verified), second marriage/bigamy, maintenance **quantum** ("how much money exactly" — husband's income, school fees, whereabouts unknown; must escalate, never invent), judicial separation (ambiguous with divorce), visitation as a standalone section, birth-certificate Act citation, contested/mutual-consent divorce (since resolved: `hma-13/13b` now exist). The quantum gap is a fact-key gap too: there is no income/quantum key anywhere in the 199.

---

## 5. The ingest oracle defect (measurement is broken, not just coverage)

**Finding (verified by this lane, 3 records + code read).** The merge report's F2 ceiling — "graph oracle agrees with corpus labels on only 30% (1,434/4,805)" — was measured through `run_oracle_on_target` (`scripts/ingest_v8.py` L4230–4252), which flattens gold bound facts with `flatten_facts` (L1112–1126). That function reads `f.get("state")`; canonical v8 bound facts carry **no `state` field** (only `polarity`). Re-run by this lane on the first 3 merged records:

| Record | `flatten_facts` non-None | `derive_flat_facts` non-unknown | Oracle kept with ingest-flat | Oracle kept with classifier-flat | Expected |
|---|---|---|---|---|---|
| SC-PR-01A-0 | 0 / 2 | 2 / 28 | `[]` | `['bnss-144']` | `['bnss-144']` |
| SC-PR-01B-0 | 0 / 2 | 2 / 28 | `[]` | `['bnss-144', 'pwdva-20']` | `['bnss-144', 'pwdva-20']` |
| SC-PR-01A-1 | 0 / 2 | 2 / 28 | `[]` | `['bnss-144']` | `['bnss-144']` |

So the F2 oracle ran Stage 2 with **every fact `None`** (read as not-proved). The 30% it still scored came from the *issues* alone (`derive_issues_from_facts`, `scripts/ingest_v8.py` L733) plus graph defaults (`domestic_relationship=True`). The provenance is explicit: `data/synthetic_v8/ingest_merged/split_audit.json` records `checks.verifier_b.oracle_agrees: 1434`, and `docs/hardcore/pg2-encoding-decision.md` L14 names `run_oracle_on_target` as "the merge-report F2 measurement".

**What this does and does not mean.** It does NOT mean the true gold-fact ceiling is 100% — the graph's over-emission (pwdva-20 ×963, hmga-1956-s6 ×853 in the merge report) and drops are real and issue-driven too. It DOES mean the filed 30% ceiling is a **lower bound measured on a broken fact feed**, and no corrected ceiling exists until the oracle is re-run with `derive_flat_facts` (classifier L772) instead of `flatten_facts`. This lane did not re-run the full 4,805-record oracle, so no replacement number is claimed here. **Note:** a later re-measurement is memory-reported (Lane F4, v4.3 + M7 relabel, **52.76% — 2,035/3,857**) — not re-verified by this lane; whether that run used the fixed derivation is the first thing to check before quoting it.

**Related staleness:** the schema's `_about` for the fact-key registry says the bound→flat derivation "does not exist yet (plan §2.2.1, PG-1)". That is now **partly stale**: the derivation exists in `src/laya_v7_classifier.py` (`derive_flat_facts_with_provenance`, L772–862, used by the classifier's own encode path at L1072). But the ingest/loader side never imports it — `scripts/ingest_v8.py` has its own broken copy — so the claim remains true for the loader/oracle path, which is the path that produced the published ceiling.

---

## 6. The 6 missing sections (M1–M6) — what each needs, what breaks today

"6 missing sections" = 6 groups, 9 keyword_ids. For each: the fact keys + graph routes needed, and the live behaviour today (all verified: kept `[]`, `in_scope: True`, `oos_handoff: false` for the tested representatives).

### M1 — Succession / inheritance (Hindu Succession Act, 1956; also ISA 1925 / personal-law succession)
- **Keyword ids:** `succession_intestate` (HSA s.8), `succession_daughter_share` (HSA s.6), `succession_will` (will).
- **Fact keys needed:** `succession_share` (D1, PRODUCER_MISSING — register first), `succession_will_validity` (D1), plus emitters for registered-but-unemitted `succession_governing_law`, `will_exists`, `relationship_to_deceased`, `property_type`, `date_of_death`, `date_of_death_known`, `deceased_hindu`, `estate_inherited_by_heirs`, `dependant_no_share_in_estate`, `hama_dependant_category`. Also a "no will" / intestate marker (no key can express will-absent today) and an ancestral-vs-self-acquired property distinction (plan §2.2.2 requires it in `scenario.ambiguity`).
- **Graph routes needed:** new HSA section records (ss.6/8/10/15 etc. — exact ids to be verified against India Code text, none exist; plan: "Zero mentions of 'Hindu Succession' in entire v4.2 JSON"), nodes + edges from a succession root, and a guardrail separating succession share from HAMA s.22 dependant maintenance and from `joint_property_claim` (HMA s.27). Personal-law succession (Muslim/Christian) needs its own governing-law branch — `succession_governing_law` is registered for exactly this.
- **Breaks today:** phrasings 5, 18, 19, 20 — no issue, no fact, kept `[]`, in-scope, no handoff. The user gets silence, not even an escalation to a human lawyer (escalation_kinds were only `procedure, court`). Corpus: 10 records, all `succession_daughter_share` `applies:false`, `expected_sections: []`. The F8 worked examples still carry `†` ids and must be rewritten to the fallback form before generation (plan §2.5). Highest-priority missing keyword per the plan.

### M2 — Adoption under HAMA (Hindu Adoptions and Maintenance Act, ss.6–12)
- **Keyword ids:** `adoption_relative_child`, `adoption_single_parent` (HAMA ss.6–12).
- **Fact keys needed:** `adoption_asked` (D1, PRODUCER_MISSING — register first), plus emitters for `adopter_eligible_hama`, `adopter_hindu`, `adoption_path_hint`, and for the JJ/CARA side `child_legally_free`, `home_study_done`, `cara_registered`. The HAMA-vs-JJ/CARA route decision (plan §5 C-06) must be made before any key is wired: phrasing 15 (sister's child) is HAMA; phrasing 16 (single woman, abandoned child) may be JJ/CARA.
- **Graph routes needed:** HAMA ss.6–12 section records (graph has HAMA only for ss.18–22 maintenance); a route node distinguishing HAMA adoption (Hindu-law, relative's child, ceremonies/registration, effects on birth-family rights) from JJ/CARA adoption (`jj-adoption-s61`, present unreviewed, DM order since 2021). Note the corpus never uses `jj-adoption-s61` in any record's facts despite 20 records expecting it.
- **Breaks today:** phrasings 15, 16 — no issue, kept `[]`, in-scope. Worse, phrasing 15 spuriously fires `hypothetical_or_joint_prop_fact_only` (child facts + no other live fact), which could misroute a real adoption ask into the hypothetical/joint-property branch. F7-E1/E2 deferred (DEC-4).

### M3 — Family Courts Act, 1984 (ss.3/7/8)
- **Keyword id:** `family_courts_act` (ss.3/7/8).
- **Fact keys needed:** emitters for `family_court_established` + the six `forum_*` keys (`forum_aggrieved_resides`, `forum_cause_arose`, `forum_place_last_resided`, `forum_place_marriage`, `forum_place_residence`, `forum_respondent_resides`) — all registered, none emitted. Also `location_checked` / `location_sufficient` for the territorial test.
- **Graph routes needed:** FCA section records (the Act is mentioned 28 times in the JSON text and cited by the forum nodes, but no `family-courts-act-*` section record exists); s.7(1) Explanation (g) jurisdiction (guardianship/custody/access expressly in Family Court) and s.8 ouster (ordinary courts excluded where a Family Court exists). The forum keyword (#26) also cites `hma-19` and `sma-31`, which likewise have no section records — either add them or drop the citations (plan §5 C-07).
- **Breaks today:** phrasing 17 fires `procedure` + `forum_question_asked`, but the `procedure` issue is reverse-dead and no forum fact exists, so the answer can only come from static procedure nodes. Any "why Family Court / can the District Court still hear this" question has no grounded route.

### M4 — Transition (BNSS s.531 / BNS s.358; CrPC s.125 → BNSS s.144)
- **Keyword id:** `transition_bnss_531` (BNSS s.531 / BNS s.358).
- **Fact keys needed:** emitters for `pending_at_commencement`, `filing_date`, `alleged_conduct_date`, `legacy_order_procedure_verified`, `new_route_section`, `new_route_period_start/end`, `new_route_same_claimant`, `issuing_statute`, `issuing_forum`, `existing_orders`, `existing_order_statute_bnss144`, `reconciled_dates`, `dates_conflicting` — all registered, none emitted. The v7.2 dates module (`src/laya_v72_dates.py`) consumes these; `assess_dates` wiring is dormant until an emitter lands (integration report §5).
- **Graph routes needed:** `bnss-531` / `bns-358` section records (s.531 appears 4 times in roadmap/notes only; s.358 zero times). The two savings provisions differ (BNSS s.531 vs BNS s.358) — the §531 conflation was fixed in graph-10x, but with no records there is nothing to test the distinction against. `bnss-144`'s `old_equivalent` field (CrPC s.125) already exists for the alias mapping.
- **Breaks today:** no phrasing in §4 tests this directly (it needs a date-bearing question: "my maintenance case was filed in 2023, which law applies now?"). By construction, any such question fires `money_fact`/`existing_order_enforcement` and gets the BNSS s.144 route with no savings check — pre-1-July-2024 orders and pending cases are answered as if the transition did not happen. This is a silent wrong-answer risk, not a silent non-answer.

### M5 — Cruelty / dowry harassment (BNS s.85 + Dowry Prohibition Act, 1961)
- **Keyword id:** `cruelty_dowry_bns85` (BNS s.85).
- **Fact keys needed:** a new key for dowry demand / cruelty complaint (none exists in the 199 — `harm_economic` / `harm_verbal_emotional` are the nearest registered keys, no emitter), plus emitters for `harm_physical`, `harm_sexual`, `harm_verbal_emotional`, `harm_economic`, `domestic_violence_prima_facie`, `threat_of_harm`, `third_party_report`, `dv_injury`. Dowry demand must be distinguishable from Stridhan (property) and from generic violence.
- **Graph routes needed:** `bns-85` section record (0 mentions in the graph) + Dowry Prohibition Act record(s). The graph's own `unverified_excluded` list states: "Any BNS section other than BNS s.316 — unverified — do not use as fact." Until that exclusion is lifted by verification, the correct behaviour is recognition + handoff, never a civil-section answer.
- **Breaks today:** phrasing 8 — `violence` fires, but kept `[]` (`pwdva-18` gated on a protection ask). A woman reporting dowry harassment with no explicit "protect me" wording gets no section and no handoff. The phrasebook's unmapped term "dowry demand / dowry harassment" → "escalate to human lawyer" is the documented behaviour, but nothing in the live pipeline performs that escalation (kept `[]`, `oos_handoff: false`).

### M6 — Definition of domestic violence (PWDVA s.3, + s.2 definitions)
- **Keyword id:** `dv_definition_pwdva3` (PWDVA s.3).
- **Fact keys needed:** emitters for `domestic_violence_prima_facie` + the four `harm_*` keys + `domestic_relationship_former`, `shared_household_current/former` — the s.3/s.2(s) threshold test (physical, sexual, verbal/emotional, economic abuse; harassment incl. dowry-related; domestic relationship; shared household). These are the keys every PWDVA relief (ss.17–22) depends on.
- **Graph routes needed:** a `pwdva-3` definitional record (0 mentions of "PWDVA s.3" in the graph) plus s.2 definition records, wired as a prerequisite gate in front of the ss.17–22 reliefs — not as another relief section.
- **Breaks today:** phrasings 6, 8, 29. The pipeline can fire `violence` but cannot judge *whether the alleged facts amount to DV*: economic abuse ("he controls all the money and won't let me work"), a single slap vs a pattern, constant insults — all reduce to the same `violence` bit. This is the most load-bearing hole (plan Lane 1 gap 2): every PWDVA relief routes through a definition that does not exist in the graph. The v4.3 gates added in Lane F4 (pwdva-20 gated on a DV/s.12 signal, pwdva-18 on a protection-seeking signal) make this worse, not better, until the s.3 keys exist — the gates test for signals that Stage 1 cannot emit.

---

## 7. Stage-1 new-key verification (merge-report claim check)

**Claim under test** (merge report §"Known ceiling" context; integration report §5; Lane 01 report): *"Stage 1 emits none of the new keys."*

**Method.** (a) Took the 159 new keys as `KNOWN_FACT_KEYS[40:]` (`src/laya_schema_v71.py` L162–374; pre-10x set = first 40 entries). (b) String-searched each key (quoted) in every Stage-1 file. (c) Independently regex-scanned the v7.2 Stage-2 modules (`src/laya_v72_*.py`: `proved_true` / `is_denied` / `fact_value` / `facts.get` / `facts[...]` / `_as_enum`) for consumed keys, and subtracted the union of all emitter sets (28 FACTS + evidence-emitted keys + bridge-derived keys + 3 enum heads).

**Result — claim CONFIRMED, with two narrow corrections:**

| File | Mentions of the 159 new keys | What the mentions are |
|---|---|---|
| `src/laya_v7_extractor.py` (rule-based Stage 1) | **0 / 159** | — |
| `src/laya_v7_classifier.py` (fact head) | **0 / 159** | The two hits in an earlier broad search (`interim_only_asked`, `stridhan_held_or_disposed`) are original-40 keys, not new keys |
| `scripts/gen_v8_en.py`, `scripts/gen_v8_kn.py` (corpus generators) | **0 / 159** | Generators cannot produce a single v7.2 key in training data |
| `scripts/ingest_v8.py` (loader) | **0 / 159** | Loader cannot carry one either |
| `src/laya_v7_evidence.py` | **1 / 159**: `pwdva_monetary_basis_blocked` (L1141) | **Derived, not text-emitted** — computed from `existing_order_enforcement` + money facts as a gate blocker, not from any user phrasing |
| `src/laya_integrated.py` (bridge) | **2 / 159**: `pwdva_monetary_basis_blocked`, `judicial_separation_act` | Both bridge-derived (`BRIDGE_DERIVED_KEYS` L211–226; `judicial_separation_act` derived from `judicial_separation_only` + act context), not text-emitted |

**Consumption side (independent re-scan):** the v7.2 modules consume **149 keys** by my regex (Lane 01's mechanical extraction found 175, including harm-map, `_subject`, and typed date-field consumers my patterns miss — the difference is method, not disagreement). Of my 149, **127 have no emitter of any kind** (not classifier, not evidence, not bridge, not enum); 22 have one. Of the 159 new keys, **129 are consumed by the v7.2 modules** by my regex; the other 30 are registered but not consumed by those patterns either (e.g. `harm_physical/sexual/verbal_emotional/economic`, `child_age_band`, `home_study_done`, `maintenance_asked`, `governing_regime`, `mwpsc_election`, `senior_citizens_election`, `reconciled_dates`, `state_name`, `state_provision`) — registered-but-dormant on both sides: no emitter produces them, and no regex-visible consumer reads them (some are consumed via the harm map / `_subject` / date-field paths Lane 01 counted).

**Where exactly emission fails, per key family:**
1. **No regex exists.** The evidence extractor's patterns (`_VIOLENCE_RE`, `_MAINT_CLAIM_RE`, `_CUSTODY_ASK_RE`, etc. in `src/laya_v7_evidence.py`) cover only the original 28 + derived keys. There is no pattern for harm categories, governing act, marriage act, ages/dates, nullity grounds, adoption eligibility, succession facts, or forum facts.
2. **No head exists.** The classifier's `FACTS` tuple is fixed at 28; `FACTS` × `FACT_STATES` defines the fact head (`src/laya_v7_classifier.py` L1489). Adding a key means a new head, new training labels, and a schema change — none has happened for any of the 159.
3. **No training signal exists.** The v8 generators mention 0 of the 159, so even if a head were added tomorrow, there are zero labelled examples to train it on (and the schema enum would reject the key until registered — the A1 gate working as designed, but also the thing that makes the corpus silent).
4. **No loader path exists.** `scripts/ingest_v8.py` mentions 0 of the 159; bound facts can only carry the 28 enum keys.

**Merge-report claim verdicts (each re-checked):**

| Merge-report / integration-report claim | Lane E verdict |
|---|---|
| "Stage 1 emits none of the new keys" | **CONFIRMED** (0/159 text-emitted; only 2 bridge/evidence-derived mentions, neither from user phrasing) |
| "3 PRODUCER_MISSING keys" (DEC-4) | **CONFIRMED** — `adoption_asked`, `succession_share`, `succession_will_validity`; all excluded from the enum |
| "Dead keys" (7 non-FACT keys) | **PARTLY STALE — fixed since.** `derive_dead_keys` now derives all 7 in-graph (L296–356, applied L663–665). 2 remain semantically hollow (hard-coded `False`), 1 partial (§3.2) |
| "Derivation function does not exist yet" (schema `_about`, PG-1) | **PARTLY STALE.** Exists in the classifier (`derive_flat_facts_with_provenance`, L772–862) but **not** in the loader; the ingest copy is broken (§5) |
| "Graph oracle agrees 30%" (F2 ceiling) | **MEASURED ON A BROKEN FEED — see §5.** The number is real as a run output, but the fact input to that run was all-`None`. Do not quote 30% as the gold-fact ceiling without the re-run |
| "Stage 1 emits none of the new keys" as the reason accuracy is stuck at 51.6% frozen / 50% Kaanoon | **CONSISTENT.** Nothing in this lane contradicts it; the dormant 159 keys + the 51 never-expected sections + the 18/32 silent phrasings are the mechanism |

---

## 8. What to fix first (for the merge coordinator, not done by this lane)

1. **Re-run the corpus oracle with `derive_flat_facts`, not `flatten_facts`.** One-line-class fix in `run_oracle_on_target` (`scripts/ingest_v8.py` L4238) or in `flatten_facts` itself (map `polarity` → `state` via the classifier's `_normalise_bound_fact`). Until then every PG-2 / ceiling number is suspect, and the F4-reported 52.76% needs its derivation path confirmed before it is quoted. (This lane did not re-run the full oracle.)
2. **Register producers for the 3 D1 keys** (`adoption_asked`, `succession_share`, `succession_will_validity`) and add the corresponding heads — M1/M2 are the two largest silent areas (4 of the 32 test phrasings, plus the widow/maintenance conflation in #20).
3. **Emitter work, prioritised by §4 frequency:** (a) `governing_act` / `marriage_solemnized_under_hma/sma` / `governing_act_confirmed` — fixes the SMA mis-route (#24), the single most dangerous failure (wrong act, not silence); (b) the four `harm_*` keys + `domestic_violence_prima_facie` — the M6 definitional gate everything PWDVA depends on; (c) `child_age_band` (+ age extraction generally) — the F4 custody under-five residual (hmga-1956-s6 ×616) and the child-marriage route (#21) both need it; (d) `judicial_separation_requested` + the `judicial_separation` issue — the only A1-FAIL key; (e) forum/`family_court_established` keys (M3); (f) the dates/savings keys (M4) before any transition question is answered wrong.
4. **Corpus repair:** restore `in_scope` negatives (v8 has 0; v7.1 had 397 denied); restore positive `joint_property_claim` (post-F4: 5, all negative); add `conflicting`-polarity examples (currently ~0; needed for will-validity); put `birth_cert_asked` / `in_scope` / `joint_property_claim` into dev (currently 0 in dev); generate records for the 34 never-expected statutory sections or formally mark them handoff-only.
5. **Do not train the 159 new keys by registration alone.** Each needs (i) a producer (head or derivation) named in the registry, (ii) generator support, (iii) a corpus minimum — in that order, per the A1 gate. The 30 registered-but-unconsumed keys (§7) should be pruned or wired deliberately, not left as registry dead weight.

## Appendix — files read (primary sources)

- `data/synthetic_v8/schema_v8.json` — fact-key registry (31 keys), keyword registry (36 ids), `missing_keywords` (9 ids), `fact_key` enum (28)
- `src/laya_v7_classifier.py` — `ISSUES` L139, `FACTS` L172, `derive_flat_facts_with_provenance` L772, `_normalise_bound_fact` L878
- `src/laya_v7_evidence.py` — `extract_grounded_v7` L709, fact dict L1050–1145, `pwdva_monetary_basis_blocked` L1141
- `src/laya_v7_extractor.py` — `_post_order_split_facts` L563, `extract_v7` L681
- `src/laya_integrated.py` — `_classifier_to_stage1` L410, `_auto_stage1` L469, `_rule_based_stage1` L532, `BRIDGE_DERIVED_KEYS` L211, `_attach_bridge_facts` L238
- `src/laya_v7_graph.py` — `DEAD_KEY_DERIVATIONS` L276, `derive_dead_keys` L296, `evaluate_stage2_v7` L638 (dead-key application L663), judicial-separation slice L1042
- `src/laya_schema_v71.py` — `KNOWN_FACT_KEYS` L162–374 (199)
- `docs/graph10x_fact_key_registry.json` — 181 keys
- `graph/laya-crpc-bns-section-decision-tree-v4.3.json` — 83 sections, `stage1` phrasebook/mappings/unmapped terms
- `scripts/ingest_v8.py` — `flatten_facts` L1112, `run_oracle_on_target` L4230, `derive_issues_from_facts` L733
- `scripts/check_graph_contract.py` — re-run, exit 1 (1 UNCOVERED)
- `data/synthetic_v8/merged.jsonl`, `merged_post_f4.jsonl`, `train.jsonl`, `dev.jsonl`, `ingest_merged/split_audit.json` — counts above
- `data/synthetic_v7_1/train.jsonl` — v7.1 comparison counts (`in_scope` denied 397)
- `docs/hardcore/merge_report_phase1.md` — claims verified in §7
- `docs/hardcore/pg2-encoding-decision.md` L14 — F2 measurement provenance
- `docs/graph10x_swarm_state/lane-01-fact-keys.md`, `docs/graph10x_integration_report.md` §5 — "159 new keys" provenance
- `~/workspace/goals/english-family-law-chatbot-retest/files/laya-graph/hardcore-finetune-plan.md` §1 (33 keywords, M1–M6), §2.5, §4.2, §5

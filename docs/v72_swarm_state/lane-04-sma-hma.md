# Lane 04 — SMA + HMA matrimonial relief (v7.2 swarm)

Owner files only (C1): `src/laya_v72_sma_hma.py`, `tests/test_v72_sma_hma.py`,
`docs/v72_swarm_state/routes-lane-04.json`, this doc. No existing file was
edited. Working copy `~/workspace/laya-v71-work`, head `91769ce`.

## What already existed (audit — do not duplicate)

- **No SMA section exists anywhere in the graph or predicates.** Graph v4.1
  (`graph/laya-crpc-bns-section-decision-tree-v4.1.json`, 68 nodes / 104 edges)
  contains zero `sma-` occurrences; its `sections` list has no SMA record.
  The only SMA footprint in the codebase is `sma-23` as a Stage 2
  disposition + prose template: `src/laya_v7_graph.py` routes it from the
  `judicial_separation_act` fact (`JUDICIAL_SEPARATION_SECTIONS`,
  `SECTION_FORUM_AUTHORITY`), `src/laya_prose_v2.py` lists it in
  `KNOWN_SECTIONS`, and `tests/test_hma_judicial_separation.py` covers it
  (SMA judicial separation via an explicit act parameter, separate source
  and disposition, no HMA text in SMA prose).
- **No HMA nullity predicates exist.** Stage 2 (`src/laya_v7_graph.py`)
  covers HMA §§9, 13, 13B, 24–27 only. `hma-11` / `hma-12` occur nowhere in
  `src/` or the graph JSON except the word "nullity" in prose/graph notes
  (e.g. HMA s.25 applying to a nullity decree; a fixture question about an
  HMA nullity decree). HMA §10 exists in Stage 2 + prose only (Lane 01's).
- **Regime handling already in the HTTP layer** (`src/laya_chat_api.py`):
  `_declared_marriage_acts` reads explicit own-marriage act statements
  without inferring a law from identity, and an explicit SMA statement
  never leads to an HMA confirmation prompt. This lane's
  `resolve_regime()` follows the same rule at predicate level.
- **SMA s.27A exists in the statute** (verified in the India Code text):
  alternate relief is an SMA provision too, not only HMA s.13A.

## What I built

`src/laya_v72_sma_hma.py` — pure predicates (typed evidence in, disposition
out; Stage 2 contract C4). No predicate reads raw question strings, item
IDs, dataset names, or GT annotations. Regime is resolved only from
`governing_act` / `marriage_solemnized_under_sma|hma` /
`marriage_registered_under_sma` (`resolve_regime()`); a ceremony, a name,
or a state of residence is never read and can never establish the regime
(tested behaviourally).

| Predicate | Section | Notes |
|---|---|---|
| `sma_22_restitution` | sma-22 | Withdrawal without reasonable excuse; reasonable excuse is a bar |
| `sma_23_judicial_separation` | sma-23 | Any s.27(1)/(1A) ground, or RCR-decree non-compliance. Closes the gap that Stage 2 routes sma-23 with no grounds check |
| `sma_24_void` | sma-24 | s.4(a)–(d) limbs + impotence; s.24(2) Ch-III exclusion; custom proviso defeats s.4(d); no sapinda limb in SMA s.4 |
| `sma_25_voidable` | sma-25 | (i) wilful-refusal non-consummation; (ii) pregnancy + provisos; (iii) coercion/fraud + provisos; time-barred / lived-together-after-knowledge → inapplicable |
| `sma_27_divorce` | sma-27 | s.27(1)(a)–(h), (1A) wife-only, (2) breakdown; mutual consent → inapplicable (belongs to s.28); gated by s.29 |
| `sma_27a_alternate_relief` | sma-27a | Conditional-only by design (judicial discretion); excluded for s.27(1)(h)-only proceedings |
| `sma_28_mutual_consent` | sma-28 | Living separately ≥1 yr + unable to live together + mutual agreement; s.29-gated |
| `sma_31_forum` | sma-31 | Returns a plain dict (forum is derived, not a remedy): proved s.31(1)/(2) limb(s) or needs_fact |
| `sma_36_alimony_pendente_lite` | sma-36 | **Staged** — wife-only (unlike HMA s.24); needs a pending Ch V/VI proceeding |
| `sma_37_permanent_alimony` | sma-37 | **Staged** — wife-only; needs a decree passed/being passed |
| `sma_38_custody` | sma-38 | **Staged** — minor child in a pending Ch V/VI proceeding; coordinate with Lane 05 |
| `hma_11_void` | hma-11 | s.5(i)/(iv)/(v) contravention |
| `hma_12_voidable` | hma-12 | (a) impotence; (b) s.5(ii); (c) force/fraud + s.12(2) provisos; (d) pregnancy + provisos |
| `evaluate_v72_sma_hma` | aggregator | `kept_ids` = core eligible only; `staged_dispositions` separate; conflicting divorce+JS asks downgrade both to conditional |

SMA operative text (§§4, 22–29, 31, 34, 36–38) was read from the India Code
PDF linked in the roadmap (crawled copy 2025-07-29) — including the s.29
one-year bar, s.31(1)(iiia) wife-petitioner forum, s.27A, and the s.25
provisos. HMA §§11–12 operative text was **not** re-verified in this lane.

## Per-item status

| Item | Status |
|---|---|
| SMA §§22–23 restitution / separation | done (predicates + tests) |
| SMA §§24–25 nullity | done |
| SMA §§27–28 divorce (+ s.27A alternate relief, s.29 gate) | done |
| SMA §31 forum | done (`sma_31_forum`, dict result) |
| SMA §§36–38 maintenance / custody | done as **staged** predicates (built + tested, deliberately NOT in `kept_ids`); wiring is blocked-on-coordinator / Lane 05 decision |
| HMA §§11–12 nullity | done as predicates; **blocked-on-human-legal-review** (operative text not re-verified here) |
| HMA §13A alternate relief | **not built here — Lane 01 owns it** (see boundary below) |
| SMA routes review | operative text verified from India Code; still **blocked-on-human-legal-review** before any release |
| Tests | done — 67 tests, all passing on this VM (CPU only, no torch): `python3 -m unittest tests.test_v72_sma_hma` |
| Regression check | done — `tests.test_v7_rules` + `tests.test_hma_judicial_separation` (38 tests) still pass; no existing file touched |

## Lane 01 boundary (assumed)

- Lane 01 owns HMA §10 judicial separation and HMA §13A alternate relief,
  including any wiring that emits `hma-10` from a divorce proceeding.
  Lane 04 built **no** `hma-13a` predicate and emits no `hma-13a`
  disposition; `hma-13a` appears in `routes-lane-04.json` only as a
  registry entry marked "OWNED BY LANE 01" so the coordinator does not
  double-count it as unbuilt.
- Lane 04 **did** build SMA §27A (the SMA counterpart of HMA §13A) and
  SMA §23, because those are SMA-path provisions inside this lane's scope.
  If Lane 01 prefers one shared alternate-relief shape, the coordinator
  should reconcile `sma-27a` (conditional-only, SMA) with Lane 01's
  `hma-13a` at integration; the two must not be merged into one section id.
- Lane 05 owns the children-slice integration; `sma-38` stays staged until
  Lane 05 / coordinator decide how it composes with GWA/HMA custody.

## Exact integration spec for the coordinator

1. **Import** (single integration commit, do not edit lane files):
   `from src.laya_v72_sma_hma import evaluate_v72_sma_hma` in the Stage 2
   wiring point (`src/laya_v7_graph.py`).
2. **Regime facts (new Stage 1 evidence keys — extractor work, not this
   lane):** `governing_act` ("hma"/"sma"/"other"/"unknown"),
   `marriage_solemnized_under_sma`, `marriage_solemnized_under_hma`,
   `marriage_registered_under_sma`. These must come from explicit
   record/court-paper statements only — never from ceremony, name, or
   residence. Until the extractor emits them, call the aggregator with
   `governing_act="unknown"` and every predicate returns `needs_fact`.
3. **New ground/prerequisite fact keys** (all boolean, `proved_true`
   semantics; unknown/absent = not proved): `withdrawn_without_reasonable_excuse`,
   `reasonable_excuse_for_withdrawal`, `rcr_decree_non_compliance`,
   `spouse_living_at_marriage`, `unsoundness_incapacity_at_marriage`,
   `mental_disorder_unfit_at_marriage`, `recurrent_insanity_at_marriage`,
   `below_minimum_age_at_marriage`, `prohibited_relationship`,
   `custom_permits_prohibited_relationship`, `sapinda_relationship`,
   `impotence_at_marriage`, `impotence_at_institution`,
   `marriage_registered_chapter_iii`, `non_consummation_wilful_refusal`,
   `pregnant_by_other_at_marriage`, `petitioner_knew_pregnancy_at_marriage`,
   `petitioner_ignorant_of_pregnancy_at_marriage`,
   `proceedings_within_one_year_of_marriage`,
   `proceedings_within_one_year_after_coercion_or_discovery`,
   `intercourse_after_discovery_with_consent`,
   `consent_by_coercion_or_fraud`, `lived_together_after_knowledge_free_consent`,
   `mental_disorder_at_marriage`, `voidable_time_limit_expired`,
   `ground_adultery`, `ground_desertion_two_years`,
   `ground_imprisonment_seven_years`, `ground_cruelty`,
   `ground_unsoundness_incurable`, `ground_venereal_disease`,
   `ground_leprosy`, `ground_not_heard_alive_seven_years`,
   `ground_wife_husband_sexual_offence`,
   `ground_wife_maintenance_order_no_cohabitation`,
   `ground_no_cohabitation_after_separation_decree_one_year`,
   `ground_no_restitution_after_rcr_decree_one_year`,
   `marriage_less_than_one_year`, `court_leave_exceptional_hardship`,
   `living_separately_one_year_or_more`, `unable_to_live_together`,
   `mutual_agreement_to_dissolve`, `sma_proceeding_pending`,
   `wife_no_independent_income`, `sma_decree_passed`,
   `sma_decree_being_passed`, `marriage_solemnized_in_district`,
   `respondent_resides_in_district`,
   `parties_last_resided_together_in_district`,
   `wife_petitioner_resides_in_district`, `petitioner_resides_in_district`,
   `respondent_outside_india`, `respondent_not_heard_seven_years`,
   `wife_domiciled_three_years_resident`, `husband_not_resident_in_india`.
   Reuse existing keys where they already exist: `divorce_asked`,
   `mutual_consent`, `restitution_asked`, `judicial_separation_asked`,
   `nullity_asked`, `maintenance_asked`, `custody_asked`/`custody_claim`,
   `minor_child`, `claimant_sex`, `claimant_role`, `negated_issues`.
4. **Merge rule:** union `evaluate_v72_sma_hma(...)["kept_ids"]` into Stage 2
   `kept_stat` only for sections whose status is `eligible`; `sma-27a`
   (conditional-only) and the staged §§36–38 must never enter `kept_ids`.
   `sma-23` from this module supersedes the current no-grounds routing in
   `evaluate_stage2_v7` (which routes on `judicial_separation_act` alone);
   keep the existing `judicial_separation_act` fact as the regime input
   for that path until the extractor emits `governing_act`.
5. **Graph v4.2 records** (from `routes-lane-04.json`): add records for
   `sma-22`, `sma-23`, `sma-24`, `sma-25`, `sma-27`, `sma-27a`, `sma-28`,
   `sma-31`, `sma-36`, `sma-37`, `sma-38`, `hma-11`, `hma-12`
   (and `hma-13a` only from Lane 01's fragment, not this lane's).
   Forum authority strings: SMA sections → `SMA s.31 / FCA ss.7–8`
   (District Court); HMA nullity → `HMA s.19 / FCA ss.7–8`.
6. **Prose (not this lane):** EN/KN prose templates are still missing for
   every new section id above; promoting any of them to `kept_ids` in the
   live pipeline before prose exists will trip the renderer's
   invalid-record handoff (same class of gap as bnss-144-3/146 in v4.1).
   Gate promotion on prose templates + human legal review.
7. **Do not repeat as verified:** the fee3c23 commit claims (227/230
   Brutal, 418/498 grouped_dev) are unverified; no score in this lane is a
   measured accuracy — the 67 tests are unit tests of predicates, not an
   evaluation result.

# Lane 06 — Regime gaps + adoption / succession / child marriage (v7.2)

Scope: roadmap §2 "Marriage-regime gaps" and "Adoption, succession and
child marriage". Working copy `~/workspace/laya-v71-work`, head `91769ce`.
Status: **done (code + tests + registry fragment)** — all routes
**unreviewed / gap-handoff only**; nothing is release-eligible until human
legal review verifies the operative text against the Gazette.

## What I built

- `src/laya_v72_gaps.py` — pure typed-evidence functions (contract C4:
  typed evidence in, disposition out; never reads raw question strings,
  item IDs, dataset names, or GT annotations). Returns `GapDisposition`
  (route_id, status, forum, forum_authority, reason_codes, missing_facts,
  handoff, review_status, safety, related_routes). `hma_ids` is always
  empty by construction; `no_hma_ids()` is the coordinator guard.
- `tests/test_v72_gaps.py` — 36 unit tests, CPU only, no torch.
  **36/36 pass** (`python -m unittest tests.test_v72_gaps`).
  Existing suite unaffected: `tests/test_v7_rules.py` still 27/27.
- `docs/v72_swarm_state/routes-lane-06.json` — 19 route entries, each with
  provision, official source, effective period, jurisdiction, factual
  prerequisites, exclusions, forum rule, review status (C3).

### Regime gaps — gap+handoff only, never HMA by analogy
`route_regime_case()` dispatches on the typed `governing_act` fact only
(identity, ceremony, name, residence never establish the regime).
- Muslim: DMMA 1939 s.2 dissolution (`dmma-1939-s2`); MWPRDA 1986
  ss.3–4 post-divorce rights (`mwprda-1986-s3`, `-s4`); MWPMA 2019
  ss.3–4 triple talaq (`mwpma-2019-s3`).
- Divorce Act 1869: s.10 dissolution / ss.18–19 nullity
  (`divorce-act-1869-s10`), s.22 judicial separation
  (`divorce-act-1869-s22`).
- Parsi Act 1936: s.32 dissolution / s.30 nullity (`pmda-1936-s32`),
  s.34 judicial separation (`pmda-1936-s34`).
- Foreign Marriage Act 1969 s.18 (`fma-1969-s18`).
- State legislation/amendments (`state-law-input`): recorded as a separate
  jurisdictional input, never merged into a central-Act route; a state
  flag on a regime case keeps the regime route in `related_routes`.
- Unknown regime → `needs_fact` (never a default Act). HMA/SMA →
  `inapplicable` (out of this lane; Lanes 01/04 own them).

### Adoption — two SEPARATE paths
`route_adoption()` / `route_hama_adoption()` / `route_jj_adoption()`:
HAMA 1956 ss.9–12 (Hindu adopter + Hindu child only; inapplicable
otherwise, with a pointer to JJ/CARA — never forced into HAMA) vs JJ Act
2015 ss.56–61 as amended 2021 + CARA Regulations 2022 (child legally
free, CARA registration, home study, DM order under s.61). Best outcome
is `conditional` — never `eligible` without review.

### Succession — by governing law, never by default
`route_succession()`: Hindu intestate → HSA 1956 ss.8–15 (conditional);
testate → ISA 1925 probate (`isa-testate`); Muslim → personal-law
handoff (`muslim-succession`, gap only); unknown law → `needs_fact`.
No route computes shares or decides heirship.

### Child marriage — safety first
`check_child_marriage()`: currently-at-risk minor or coercion/trafficking
→ `safety` outcome + PCMA 2006 s.12 void path (urgent help independent of
any legal route); child at marriage → s.3 voidable, District Court,
2-years-after-majority limitation checked (`voidability_limitation_expired`
→ conditional, never a clean disposition); adult at marriage →
inapplicable; unknown age → `needs_fact`. Thresholds: female <18, male <21
(PCMA s.2(a)).

### RBD — DISTINCT §13 vs §15 paths
`route_rbd()`: delay bands → s.13 (late fee ≤30 days; Registrar written
permission 30 days–1 year; First-Class Magistrate order after 1 year,
s.13(3)); correction of an existing entry → s.15 (Registrar inquiry).
If both apply, §13 is primary and §15 is listed in `related_routes`
with an explicit "do not merge" handoff. In-time registration →
inapplicable.

## What already existed (audit — NOT duplicated)

| Item | Where at 91769ce | Lane 06 treatment |
|---|---|---|
| JJ §61 adoption forum guard (adoption → District Magistrate, needs_review, s.61-as-amended-2021 note) | `src/laya_chat_api.py` (~L79–80 `_ADOPTION_RE`, L340–349) | **Already done at chat layer.** Extended with typed-evidence path + prerequisites + HAMA/JJ separation in `route_jj_adoption()`; legal content still unreviewed. Pointer recorded in registry `notes` for `jj-adoption-s61`. |
| RBD §13 delayed / §15 correction text guards (`section_13_delayed_registration` / `section_15_correction` subroutes, s.13(3) Magistrate + s.15 inquiry notes) | `src/laya_chat_api.py` (~L93–101, L130–136, L370–377) | **Already done at chat layer.** Extended with typed-evidence routing (delay bands, distinct paths, both-applies handling) in `route_rbd()`; state procedures still unvalidated. Pointers in registry `notes` for `rbd-1969-s13` / `rbd-1969-s15`. |
| Personal-law regime detection (muslim/christian/parsi/foreign regexes; HMA suppressed + `unsupported_personal_marriage_law` review reason; ACT_SOURCES incl. muslim/christian/parsi/foreign/jj_act) | `src/laya_chat_api.py` (~L28–32, L62–77, L312–313); `src/laya_v7_evidence.py` L148 `_OTHER_MATRIMONIAL_ACT_RE` | **Already done at text layer only; no dispositions.** This lane adds the typed-evidence dispatcher (`route_regime_case`) and per-statute gap routes. No duplication: the chat layer keeps its text guards; Stage 2 gets the typed routes on integration. |
| Birth-registration Act-level id (`births-deaths-act-1969`, Registrar forum) | `src/laya_v7_graph.py` L69; `src/laya_prose_v2.py` L326, L607, L680 | **Already done.** Lane 06 does not re-emit it; `route_rbd()` returns the new distinct `rbd-1969-s13` / `rbd-1969-s15` route ids for the coordinator to map onto it (see integration spec). |
| Adoption mention in graph v4.1 | `graph/laya-crpc-bns-section-decision-tree-v4.1.json` (escalation note only: legitimacy/adoption affecting natural-guardian status) | Note only, no route. No duplication. |
| Muslim / Divorce Act / Parsi / Foreign / succession / child-marriage dispositions in Stage 2 | None found anywhere in `src/laya_v7_graph.py`, `src/laya_legal_registry.py`, `tests/test_v7_rules.py` | **Built new in this lane.** |

## Per-item status

| Item | Status |
|---|---|
| Regime identification + gap/handoff routing (Muslim ×3, Divorce Act, Parsi, Foreign, state input) | done (code + tests) / **blocked-on-human-legal-review** for release |
| HAMA adoption path | done (code + tests) / **blocked-on-human-legal-review** |
| JJ/CARA adoption path (typed extension of existing s.61 guard) | done (code + tests) / **blocked-on-human-legal-review** |
| Succession routing by governing law | done (code + tests) / **blocked-on-human-legal-review** |
| Child-marriage safety / age / timing / voidability / forum checks | done (code + tests) / **blocked-on-human-legal-review** |
| RBD §13 vs §15 distinct paths (typed extension of existing guards) | done (code + tests) / **blocked-on-human-legal-review**; state-procedure validation still open (see below) |
| Any "eligible" disposition in this lane | none — by design; no route is eligible |
| GPU / training work | none in this lane; nothing blocked-on-GPU |

## Open / blocked items (not mine to close here)

- **State RBD procedures unvalidated.** The roadmap requires RBD §13/§15
  replacement "after validating state procedures". State fee/permission/
  Magistrate-order procedures were NOT validated in this lane (no Gazette
  or state-rule check run); both RBD routes are unreviewed and the
  registry says so. Needs a human (or a lane with Gazette access) to
  validate state procedures before release.
- **No operative text verified against the Gazette.** All 19 routes are
  unreviewed or gap-handoff. Effective periods (e.g. JJ 2021 amendments
  in force 1 September 2022; PCMA in force 1 November 2007; MWPMA in force
  31 July 2019) are as commonly cited and marked "verify against Gazette".
- **No extractor facts exist yet** for the new typed keys (see integration
  spec). Until Stage 1 emits them, these routes are reachable only by
  direct Stage 2 call.
- **Mohd Abdul Samad v State of Telangana (2024)** is cited in the
  roadmap for MWPRDA; BNSS s.144 availability for divorced Muslim women
  is recorded as a separate question in the registry exclusion for
  `mwprda-1986-s3` and is NOT decided by this lane (Lane 02/03 own
  maintenance-date questions).

## Integration spec for the coordinator (exact wiring needed)

Do NOT edit existing files in this lane (C1). The coordinator's single
integration commit should:

1. **Import the module in Stage 2** (`src/laya_v7_graph.py`):
   `from .laya_v72_gaps import route_regime_case, route_adoption,
   route_succession, check_child_marriage, route_rbd, no_hma_ids`.
   Call the five routers from `evaluate_stage2_v7()` AFTER the existing
   HMA/SMA/PWDVA/BNSS dispositions, only when the corresponding typed
   facts are present; merge their `GapDisposition`s into the disposition
   map with status mapping: `gap_handoff`/`safety` → needs_review with
   `review_reason` = route_id; `conditional` → conditional disposition;
   `needs_fact` → missing facts appended; `inapplicable` → no-op.
   Assert `no_hma_ids()` over every Lane 06 disposition before emitting.
2. **New typed fact keys for Stage 1** (extractor must emit these; names
   are fixed by `src/laya_v72_gaps.py`): `governing_act` (enum:
   muslim/christian/parsi/foreign-marriage/hma/sma/unknown),
   `relief_sought` (enum), `triple_talaq_alleged`, `state_law_applies`,
   `state_law_identified`, `adoption_path_hint` (hama/jj-cara/unknown),
   `adopter_hindu`, `child_hindu`, `adopter_eligible_hama`,
   `child_legally_free`, `cara_registered`, `home_study_done`,
   `succession_governing_law` (hindu/muslim/indian-succession/unknown),
   `will_exists`, `date_of_death_known`, `relationship_to_deceased`,
   `property_type`, `party_age_at_marriage`, `party_sex`,
   `marriage_date_known`, `voidability_limitation_expired`,
   `minor_currently_at_risk`, `coercion_or_trafficking`,
   `registration_delay` (within-21-days/21-days-to-30-days/
   30-days-to-1-year/after-1-year/unknown), `correction_needed`,
   `entry_exists`.
3. **Graph v4.2 records** (from `routes-lane-06.json`, 19 entries):
   add one record per route_id; gap+handoff records are handoff-only
   leaves (no disposition edge to any HMA node — verify by test);
   `rbd-1969-s13`/`rbd-1969-s15` replace the broad
   `births-deaths-act-1969` identifier as the two distinct sub-routes
   (keep the Act-level id as parent, do not delete it — frozen-file rules).
   `jj-adoption-s61` links to the existing chat-API s.61 guard note.
4. **Forum table**: add `SECTION_FORUM_AUTHORITY` entries for
   `dmma-1939-s2`, `mwprda-1986-s3`, `mwprda-1986-s4`, `mwpma-2019-s3`,
   `divorce-act-1869-s10`, `divorce-act-1869-s22`, `pmda-1936-s32`,
   `pmda-1936-s34`, `fma-1969-s18`, `hama-adoption`, `jj-adoption-s61`,
   `hsa-intestate`, `isa-testate`, `muslim-succession`, `pcma-2006-s3`,
   `pcma-2006-s12`, `rbd-1969-s13`, `rbd-1969-s15` (forums/authorities
   are in the registry fragment).
5. **Regression test the coordinator must add**: a Stage 2-level test
   that a Muslim/Christian/Parsi/Foreign case with any relief never yields
   an `hma-*` kept id (the unit-level proof is
   `tests/test_v72_gaps.py::NoHmaRoutingTests`).
6. **Do not repeat as verified**: the fee3c23 claims 227/230 Brutal /
   418/498 grouped_dev are UNVERIFIED; this lane makes no accuracy claim.

## Files owned by this lane (only these were created)

- `src/laya_v72_gaps.py`
- `tests/test_v72_gaps.py`
- `docs/v72_swarm_state/routes-lane-06.json`
- `docs/v72_swarm_state/lane-06-gaps.md` (this file)

No existing file was edited. No push to GitHub (per C2).

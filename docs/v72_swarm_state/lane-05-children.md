# Lane 05 — Children & financial support (v7.2 swarm)

Scope: roadmap §2 "Children and financial support". Working copy
`~/workspace/laya-v71-work`, head `91769ce`. Contracts C1–C5 binding;
this lane owns ONLY the four files listed in §1.

## 1. Files delivered (owned by this lane only — no existing file edited)

| File | What |
|---|---|
| `src/laya_v72_children.py` | 17 pure predicates + `evaluate_v72_children()` (Stage 2 contract C4) |
| `tests/test_v72_children.py` | 63 unit tests, all passing on this VM (CPU only, no torch) |
| `docs/v72_swarm_state/routes-lane-05.json` | 17 route entries (provision, source, period, jurisdiction, prerequisites, exclusions, forum, review status) |
| `docs/v72_swarm_state/lane-05-children.md` | This file |

Run: `python3 -m unittest tests.test_v72_children` → `Ran 63 tests — OK`
(0.003 s; pytest is not installed on this VM, so unittest was used.
Neighbouring suites re-checked after my change: `test_v7_rules` 27 OK,
`test_pwdva_evidence` 15 OK — untouched by this lane, verified as regression
sanity only.)

## 2. What already existed (audit before building — not duplicated)

- **GWA, Act level only** — `gwa-1890` is an emittable Act-level id
  (`src/laya_v7_graph.py:40, 290–291, 593–595`): eligible for standalone
  guardianship/custody when no HMA proceeding is pending, inapplicable
  when HMA s.26 supersedes. **No section-level GWA predicates existed**
  (§§7/9/12/17 are new here).
- **HMGA §6, ungated companion only** — `hmga-1956-s6` is added as a
  "v3_bundled" custody companion alongside `welfare-principle`
  (`laya_v7_graph.py:361–362, 586–595`) with NO applicability gate.
  The gate is the new work: `hmga_gate()` in this lane. The existing
  id is **reused**, not duplicated — see §6.
- **HMA s.26 custody** — existing Stage 2 custody slice
  (`laya_v7_graph.py:586–597`); untouched.
- **PWDVA §§17–20, 22 only** — `laya_v7_graph.py:48–52, 68, 620–642`.
  **PWDVA §21 and §23 did not exist anywhere** (grep over `src/`,
  `tests/`, `docs/` — zero hits). New here.
- **HAMA §§18–22 did not exist anywhere** — zero hits in `src/` /
  `tests/` / `graph/` (only a passing mention in
  `docs/statutory-gaps-government-sources.md:32` and the roadmap).
  New here. Note the id prefix is `hama-*` to avoid colliding with
  HMA (`hma-*`).
- **MWPSC route did not exist in Stage 2** — only the §12 election
  *question* in the chat layer: `SENIOR_CITIZENS_QUESTION` and its
  enforcement in `assess_conversation`
  (`src/laya_chat_api.py:33, 42, 84, ~SENIOR_CITIZENS_QUESTION` handling).
  The §§4/5/9/12 predicates are new here; the chat question is
  corroboration for the §12 election framing, not a Stage 2 route.
- **Registry** — `src/laya_legal_registry.py` holds only the
  CrPC/BNS/BNSS crosswalk + citation gate; no GWA/HMGA/HAMA/MWPSC
  metadata. No change needed from this lane.
- **Fee3c23 claims** (227/230 Brutal, 418/498 grouped_dev) are
  UNVERIFIED per shared state C5 and are not repeated anywhere in
  this lane's files.

## 3. What was built

`src/laya_v72_children.py` — 17 predicates, all pure (typed evidence
in, `RemedyDisposition` out; never reads raw text, item IDs, dataset
names, or GT annotations):

| Section | Predicate | Design point |
|---|---|---|
| GWA s.7 | `gwa_section_7` | Person vs property kept distinct via `guardianship_subject`; eligible only with minor + ask + subject + welfare assessment |
| GWA s.9 | `gwa_section_9` | Territorial jurisdiction (minor's ordinary residence); unknown residence → `needs_fact`, never a guessed forum |
| GWA s.12 | `gwa_section_12` | Interim protection; requires pending application + risk; no pending application → conditional |
| GWA s.17 | `gwa_section_17` | Welfare paramount — companion to s.7, not a standalone remedy |
| HMGA s.6 | `hmga_section_6` | Gated by `hmga_gate()`; under-five → mother ordinarily has custody; unknown age → conditional |
| HMGA s.13 | `hmga_section_13` | Welfare paramount companion, same gate |
| PWDVA s.21 | `pwdva_section_21` | Temporary custody; requires s.2(a) eligibility + pending PWDVA application + custody ask |
| PWDVA s.23 | `pwdva_section_23` | Interim/ex parte; requires prima facie DV; ex parte only with `ex_parte_posture`, else interim-only |
| HAMA s.18 | `hama_section_18` | **Conditional-only by design** (operative disqualifiers not re-verified) |
| HAMA s.19 | `hama_section_19` | **Conditional-only by design**; verified s.19(2) bars enforced (no coparcenary means / remarriage → inapplicable) |
| HAMA s.20 | `hama_section_20` | Minor child / aged-infirm parent / unmarried daughter unable to maintain self; runs in parallel with BNSS s.144 (no election bar) |
| HAMA s.21 | `hama_section_21` | Dependants defined — 9 verified categories; definitional gate for s.22 |
| HAMA s.22 | `hama_section_22` | Dependants' maintenance from the inherited estate; share obtained → inapplicable |
| MWPSC s.4 | `mwpsc_section_4` | Parent / senior citizen unable to maintain self + respondent with means |
| MWPSC s.5 | `mwpsc_section_5` | Application to the Maintenance Tribunal; rides on s.4 entitlement |
| MWPSC s.9 | `mwpsc_section_9` | **Conditional-only by design** (Tribunal discretion; quantum/cap unverified — no cap asserted anywhere) |
| MWPSC s.12 | `mwpsc_section_12` | Election: `mwpsc` → eligible; `bnss_144` → inapplicable; parallel claim + no election → `needs_fact` |

`evaluate_v72_children(facts, issues=None)` runs all 17 and applies
the roadmap §1 acceptance rule: a denied `custody` / `maintenance` /
`violence` issue forces the corresponding sections inapplicable.
A junk-key test proves the evaluator ignores raw text / item IDs /
dataset names.

### Verification actually done in this session

- **HAMA §§20–22 operative text READ** from the India Code copy of
  the Act (`.../AA1956____78.pdf`, crawled 2026-08-18): s.20(1)–(3) +
  Explanation, s.21(i)–(ix), s.22(1)–(4), s.24, s.2, s.3(b)–(c) read
  verbatim. Also HAMA s.19(2) (coparcenary means; ceases on
  remarriage) and the s.18/s.19 headings. Exact scope verified:
  s.20 covers **children (minor, legitimate or illegitimate) and aged
  or infirm parents** plus unmarried daughters unable to maintain
  themselves — *not* adult children generally; s.21/s.22 cover
  **dependants of a deceased Hindu only**, out of the inherited estate.
- **GWA / HMGA / PWDVA / MWPSC operative text NOT re-read** — the
  MWPSC India Code fetch timed out and was not retried (per the
  fetch-failure instruction). Those predicates encode only coarse
  gates/posture and stay conditional/needs_fact where operative detail
  is unverified. This is why HAMA §§18–19 and MWPSC §9 are
  conditional-only.
- Gazette notifications and case law were **not** checked for any
  route. Hence **every** route's review status is
  `unreviewed — needs human legal review` (HAMA §§20–22 entries note
  the India Code text that was read, but are still not
  release-eligible).

## 4. Per-item status

| Item | Status |
|---|---|
| GWA §§7, 9, 12, 17 predicates + tests | done (code + 63 tests passing) / **blocked-on-human-legal-review** for release (operative text not re-read) |
| HMGA §§6, 13 gate + predicates + tests | done (code + tests) / **blocked-on-human-legal-review** for release |
| PWDVA §§21, 23 predicates + posture tests | done (code + tests) / **blocked-on-human-legal-review** for release |
| HAMA §§18–22 predicates + tests | done (code + tests); §§20–22 source text verified from India Code, §§18–19 partial; all **blocked-on-human-legal-review** for release (Gazette/case-law check outstanding) |
| MWPSC §§4, 5, 9, 12 predicates + §12 election tests | done (code + tests) / **blocked-on-human-legal-review** for release (operative text not re-read; fetch timed out) |
| GPU / training work | none — not applicable to this lane (pure predicates, CPU only) |
| GitHub push | not done — forbidden for lanes (coordinator/main agent pushes) |

## 5. EXACT integration spec for the coordinator

Do NOT edit lane files. The integration commit (coordinator only) is:

1. **Import** in `src/laya_v7_graph.py`:
   `from .laya_v72_children import evaluate_v72_children, FORUMS as V72_CHILDREN_FORUMS, SECTION_IDS as V72_CHILDREN_IDS`
   and, inside `evaluate_stage2_v7`, after the custody slice (§3) and
   before the final kept-ids assembly: merge
   `evaluate_v72_children(facts, issues)` dispositions into the
   disposition map / `kept_ids`, **only** for sections whose status is
   `eligible` (conditional / needs_fact / inapplicable feed
   clarification + `gated_out`, never `kept_ids`). Precedence: where
   the new HAMA s.20 / MWPSC s.4 routes overlap an existing BNSS s.144
   route, keep both (parallel routes — no election bar except MWPSC
   s.12, which the chat layer already enforces); where the new
   `hmga-1956-s6` disposition conflicts with the existing v3-bundled
   companion, the **gated** v72 disposition wins (gate first, then
   companion).
2. **Forum tables** in `src/laya_v7_graph.py`: add the 16 new ids to
   `SECTION_FORUM_AUTHORITY` from `V72_CHILDREN_FORUMS`
   (`hmga-1956-s6` already present — do not duplicate it); add
   `pwdva-21`, `pwdva-23` to `MAGISTRATE_SECTIONS`; add
   `gwa-7/9/12/17`, `hmga-1956-s13`, `hama-18..22` to the
   Family/District-Court set (HAMA forum is unreviewed — keep the
   "confirm local jurisdiction" note); add `mwpsc-4/5/9/12` to a new
   `TRIBUNAL_SECTIONS = frozenset({...})` with forum
   "Maintenance Tribunal".
3. **Graph v4.1 → v4.2 records** (new records; `hmga-1956-s6` gets an
   amended record noting the gate, NOT a second record): add one record
   per new section id — `gwa-7`, `gwa-9`, `gwa-12`, `gwa-17`,
   `hmga-1956-s13`, `pwdva-21`, `pwdva-23`, `hama-18`, `hama-19`,
   `hama-20`, `hama-21`, `hama-22`, `mwpsc-4`, `mwpsc-5`, `mwpsc-9`,
   `mwpsc-12` (16 new records) + amend `hmga-1956-s6`. Edges: from
   the custody lane (`custody:custody_section_set`) for GWA/HMGA/
   PWDVA-21; from the maintenance lane for HAMA-20/MWPSC; PWDVA-23
   from the PWDVA interim posture node (Lane 02 owns that node —
   coordinate, do not duplicate).
4. **Stage 1 fact keys to teach the extractor** (new; none exist
   today — the predicates degrade to `needs_fact` until Stage 1 emits
   them): `guardianship_asked`, `guardianship_subject`
   (`person`/`property`/`both`), `minor_ordinary_residence_known`,
   `gwa_application_pending`, `interim_protection_needed`,
   `welfare_assessment`, `hmga_applicable`, `governing_regime`,
   `natural_guardian_claim`, `child_age_band`
   (`under_five`/`five_or_over`), `pwdva_application_pending`,
   `temporary_custody_asked`, `domestic_violence_prima_facie`,
   `ex_parte_posture`, `hama_applicable`, `claimant_hindu`,
   `wife_maintenance_asked`, `husband_alive`,
   `widowed_daughter_in_law_claim`, `father_in_law_coparcenary_means`,
   `remarried`, `child_maintenance_asked`,
   `aged_parent_maintenance_asked`,
   `unmarried_daughter_maintenance_asked`,
   `claimant_unable_to_maintain_self`, `respondent_is_parent`,
   `deceased_hindu`, `hama_dependant_category`, `estate_inherited_by_heirs`,
   `dependant_no_share_in_estate`, `mwpsc_claimant_category`
   (`parent`/`senior_citizen`), `respondent_has_sufficient_means`,
   `mwpsc_application_asked`, `mwpsc_application_pending`,
   `bnss_144_claim_parallel`, `mwpsc_election`
   (`mwpsc`/`bnss_144`). Reused existing keys: `minor_child`,
   `custody_claim`, `domestic_relationship`, `claimant_sex`,
   `violence`, `interim_asked`, `urgent_safety_risk`,
   `proceeding_pending`.
5. **Prose**: no new prose templates in this lane. Until human legal
   review passes, `eligible` v72 dispositions render only with the
   existing generic route wording + the route's India Code source URL
   from `routes-lane-05.json`; `hama-18`, `hama-19`, `mwpsc-9` can
   never be eligible (conditional-only by design) and must render as
   clarification/legal-review, never as a granted route.
6. **Tests to run at integration**: `tests.test_v72_children` (63),
   full unit suite, frozen SHA checks, CPU rule-based backtests
   (frozen-500 / Kaanoon / Brutal rule-based only — no neural run,
   no GPU here). Per-slice acceptance table per roadmap §3.

## 6. Notes / open questions for the coordinator

- **HAMA forum is unreviewed.** I used "District Court (confirm
  local jurisdiction)" — whether HAMA maintenance lies in Family
  Court under FCA s.7 needs the human legal review; do not hard-code
  a Family Court forum for HAMA until then.
- **MWPSC s.9 quantum/cap deliberately not encoded.** Do not let any
  other lane assert a ₹10,000 cap (or any figure) for s.9 without a
  verified source read.
- **HMGA s.6 id reuse.** The v3-bundled companion already emits
  `hmga-1956-s6` as "eligible" with no gate. After integration the
  gated predicate must replace that unconditional companion emission,
  or the gate is meaningless.
- **Lane boundary.** HAMA adoption (Ch. II, §§5–17) belongs to Lane 06
  (adoption/succession), not this lane — this lane covers only Ch. III
  maintenance (§§18–22). SMA §§36–38 custody/maintenance belongs to
  Lane 04.

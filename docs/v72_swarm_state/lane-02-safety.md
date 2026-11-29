# Lane 02 — Safety / DV / ordinary maintenance separation (v7.2)

Roadmap: `docs/family-law-coverage-roadmap.md` §1, "Separate safety,
domestic-violence relief and ordinary maintenance" (incl. the Prabha Tyagi
note and the §1 Acceptance paragraph). Shared-state contracts C1–C5 apply;
this lane owns only the four files listed below and edited no existing file.

## What was built

- `src/laya_v72_safety.py` — pure Stage 2 predicates (typed evidence in,
  disposition out; never reads raw question strings, item IDs, dataset
  names, or GT annotations — contract-tested in
  `tests/test_v72_safety.py::ContractTests`).
  - `resolve_actor` — PWDVA s.2(a) actor: woman / man / unknown, plus
    third-party-reporter flag. Male claimant → every PWDVA disposition
    `inapplicable`; safety guidance still available.
  - `resolve_relationship` — current / former / none / unknown domestic
    relationship, resolved separately from harm and risk. **Strict:**
    unlike Stage 2's `default=True`, an absent domestic-relationship fact
    is UNKNOWN here and yields `needs_fact`, never a silent PWDVA route.
    A past shared household is itself evidence of a former relationship
    (s.2(f)).
  - `resolve_harm` / `resolve_all_harms` — per harm type (physical,
    sexual, verbal/emotional, economic) → DENIED / HISTORICAL / ALLEGED /
    LIKELY / UNKNOWN. Denial beats a generic affirmation; supported
    past-tense = HISTORICAL; supported present-tense = ALLEGED; unknown +
    a risk signal (threat, urgent risk, coercive lockout) = LIKELY; a
    `conflicting` status is UNKNOWN. Economic abuse is qualifying harm
    under s.3 and unblocks s.20 on its own; denial of physical harm alone
    never blocks it.
  - `current_safety_risk` / `safety_guidance` — safety help independent of
    every legal route. URGENT only on an immediate-danger fact
    (`urgent_safety_risk` / `child_safety_risk`); GUIDANCE on any current
    risk (alleged/likely harm, threat, coercive lockout); NONE when all
    harm is denied and no risk signal exists. A specific danger survives
    a broad denial (threat/urgent facts are read independently).
  - `pwdva_18_disposition` — eligible on ALLEGED/LIKELY harm;
    CONDITIONAL (needs `current_safety_risk`) on HISTORICAL-only harm;
    INAPPLICABLE on all-denied.
  - `pwdva_20_disposition` — checks the s.20 facts the roadmap asks for:
    domestic relationship (current or former) + qualifying harm (incl.
    economic abuse) + monetary loss linked to that harm
    (`monetary_loss_linked`, fallback `money_fact`). Preserves the scoped
    chatbot fix's `pwdva_monetary_basis_blocked` rule: the blocker applies
    only when no qualifying harm of any type survives the denial.
  - `pwdva_17_19_dispositions` — current shared household → eligible;
    former shared household only → CONDITIONAL + human legal review
    (never eligible); explicitly denied shared household with no former
    relationship → INAPPLICABLE. If the shared-household fact is absent
    (the v7 extractor does not emit it yet) a current relationship falls
    back to eligible — the Stage 2-compatible leniency, flagged for
    tightening once the extractor emits `shared_household_current`.
  - `pwdva_22_disposition` — eligible on ALLEGED/HISTORICAL harm +
    affirmed injury + compensation asked; LIKELY-only → `needs_fact`
    (no injury established); all-denied → INAPPLICABLE.
  - `resolve_pwdva_route` — s.12 original application (no other
    proceeding pending) vs s.26 relief in other proceedings (HMA or other
    proceeding pending → s.26 eligible, s.12 CONDITIONAL naming s.26) vs
    s.27 jurisdiction (eligible when any of aggrieved-resides /
    respondent-resides / cause-arose is supported; `needs_fact` when all
    three are unknown — never a guessed forum).
  - `evaluate_safety(facts)` — aggregate; `review_required` is True only
    when a residence disposition is CONDITIONAL on a former shared
    household (legal review), never for a former relationship alone.
- `tests/test_v72_safety.py` — 35 unit tests, all passing on this VM
  (CPU only, no torch): paired denied/historical/alleged/likely × all
  four harm types; the required denied-harm negative (no urgent/DV
  disposition, no safety escalation) and genuine-urgent positive;
  economic abuse (incl. denial-of-physical-harm does not block s.20);
  former relationship / former shared household (review) / never shared /
  no relationship / unknown relationship; third-party reporting; s.12 /
  s.26 / s.27 cases; contract tests (raw text/IDs ignored,
  JSON-serialisable output, generic-`violence` fallback to physical only).
- `docs/v72_swarm_state/routes-lane-02.json` — 8 route entries
  (pwdva-12, pwdva-26, pwdva-27, pwdva-17, pwdva-18, pwdva-19, pwdva-20,
  pwdva-22), each with provision, official source, effective period,
  jurisdiction, factual prerequisites, exclusions, forum rule, review
  status. **Every entry is "unreviewed — needs human legal review"**:
  the roadmap's cited PWDVA source text was NOT verified by this lane —
  the India Code PDF fetch failed with a network error on 2026-11-28 and
  was not retried. Effective periods therefore state the Act, not a
  verified commencement date.

## What already existed (audit at head 91769ce — do not duplicate)

- Stage 2 PWDVA predicates: `src/laya_v7_graph.py` §5 (lines ~619–642)
  emits pwdva-17/18/19/20/22, gated only on `sex != "male"` and
  `domestic_relationship` (default True), with `violence` as a single
  undifferentiated fact. No s.12/s.26/s.27 distinction, no per-harm-type
  states, no former-relationship handling for residence, no third-party
  reporting. `SECTION_FORUM_AUTHORITY` (lines ~68) already maps all five
  PWDVA sections to Magistrate / PWDVA s.27 / JMFC.
- Scoped chatbot fix (roadmap: "covers these explicit patterns and
  preserves distinct affirmative harm and safety cues — limited routing
  evidence"): `src/laya_v7_evidence.py` `strict_pwdva=True` — broad denial
  (`_PWDVA_BROAD_DENIAL_RE`), scoped denial, threat denial, never-shared,
  past-shared, economic-control patterns; `src/laya_runtime.py` carries
  `pwdva_monetary_basis_blocked` through `assess_turn`; `src/laya_chat_api.py`
  `_chat_result` sets status `urgent` + a safety message when `safety` is
  in `escalation_kinds`, and `ACT_SOURCES["pwdva"]` points at the India
  Code PWDVA PDF. Tests: `tests/test_pwdva_evidence.py` (15 tests, incl.
  explicit-denial-no-urgency, specific-danger-survives-denial,
  economic-control-survives-denial, past-shared-household-keeps-s.20) and
  `tests/test_v7_rules.py` §pwdva-17/18/19/22 independence tests.
- Prabha Tyagi v Kamlesh Devi (SC, paras 58–62) is cited only as a code
  comment in `src/laya_v7_evidence.py` (~line 414) and in the roadmap.
  **The judgment text was NOT verified by this lane** — former
  shared-household residence is therefore recorded as needing human legal
  review, with no over-claim (see status table).
- No `pwdva-12`, `pwdva-26`, or `pwdva-27` predicate, graph record, or
  prose template exists anywhere in the repo (searched `src/`, `tests/`,
  `docs/`, `graph/`).

## Per-item status

| Item | Status |
|---|---|
| Paired tests denied/historical/alleged/likely × 4 harm types | done (35 tests pass) |
| Actor / relationship / harm / current-risk resolved separately | done |
| Economic abuse (s.3) incl. s.20 unblock | done |
| Former domestic relationships (ss.18/20/22 eligible) | done |
| Third-party reporting (no route for reporter; safety guidance kept) | done |
| PWDVA gating: facts needed for s.20 | done (`monetary_loss_linked` + harm + relationship) |
| s.12 original vs s.26 in other proceedings vs s.27 jurisdiction | done (predicates + routes) |
| Urgent help independent of any established legal route | done |
| Former shared household / right to reside (Prabha Tyagi paras 58–62) | blocked-on-human-legal-review (case-law text unverified; conditional + review flag, never eligible) |
| All 8 routes verified against operative PWDVA text | blocked-on-human-legal-review (India Code PDF fetch failed; review_status unreviewed for all) |
| Extractor emitting the new typed facts (`harm_*`, `threat_of_harm`, `domestic_relationship_former`, `shared_household_*`, `third_party_report`, `proceeding_pending_other`, `forum_*`, `monetary_loss_linked`, `dv_injury`) | partial (predicates read them with documented fallbacks to existing facts; extractor change is coordinator work — see integration spec) |
| Graph v4.2 records / prose templates for pwdva-12/26/27 | partial (registry entries written; graph + prose wiring is coordinator work) |
| Classifier training / GPU work | blocked-on-GPU (none needed here; no training run, no torch) |

No scores are claimed. The fee3c23 commit claims (227/230 Brutal,
418/498 grouped_dev) are UNVERIFIED and are not repeated anywhere in this
lane's files.

## Exact integration spec (for the coordinator)

Do NOT edit `src/laya_v7_graph.py` in this lane's commit; apply these
changes in the single integration commit:

1. **Extractor (new facts, `src/laya_v7_evidence.py`, `extract_grounded_v7`)**
   — emit, as `FactEvidence` with `status` supported/denied/unknown and
   `modality_time` `"past"`/`"present"` where noted:
   `harm_physical`, `harm_sexual`, `harm_verbal_emotional`,
   `harm_economic` (per-type affirmation/denial; `modality_time="past"`
   for historical harm); `threat_of_harm` (threat to harm/kill);
   `domestic_relationship_former`; `shared_household_current`,
   `shared_household_former`; `third_party_report`,
   `aggrieved_person_identified`; `proceeding_pending_other`;
   `forum_aggrieved_resides`, `forum_respondent_resides`,
   `forum_cause_arose`; `monetary_loss_linked`; `dv_injury`.
   Fallbacks already in the module (generic `violence` → physical harm
   only; `urgent_safety_risk` → threat; `money_fact` → monetary loss)
   mean the predicates work before the extractor lands, but per-type
   resolution is UNKNOWN until it does. Reuse the existing strict-PWDVA
   denial masks (`_PWDVA_BROAD_DENIAL_RE`, `_PWDVA_SCOPED_DENIAL_RE`,
   `_PWDVA_THREAT_DENIAL_RE`, `_VIOLENCE_NEG_MASK_RE`) so a denial of
   one type never mints another type.
2. **Stage 2 wiring (`src/laya_v7_graph.py`, `evaluate_stage2_v7`)** —
   after the existing §5 PWDVA block, call
   `from .laya_v72_safety import evaluate_safety` and:
   - if `evaluate_safety(facts).dispositions["pwdva-18"].status == "inapplicable"`
     with reason `harm_denied_no_current_risk`, suppress any `pwdva-18`
     kept by the old block and drop the `safety` escalation unless
     `safety_guidance(facts).urgent` is True (closes the roadmap's
     denied-harm → urgent + s.18 probe);
   - if a residence disposition is `conditional` with reason
     `former_shared_household_needs_legal_review`, keep pwdva-17/19 OUT
     of `kept_ids` and add `review_required` to the result;
   - surface `safety_guidance(facts)` as an escalation independent of
     `kept_ids` (URGENT → `safety` kind + the existing chat-API urgent
     status; GUIDANCE → `safety` kind without urgent status);
   - expose `routes` (s.12/s.26/s.27) in the result dict under key
     `"pwdva_routes"` for the chat API to render the forum.
   Regression guard: `tests/test_pwdva_evidence.py` (15 tests) and
   `tests/test_v7_rules.py` must still pass unchanged.
3. **Graph v4.2 records (`graph/…v4.2…`, `src/build_graph_v4.py`)** —
   add records `pwdva-12`, `pwdva-26`, `pwdva-27` from
   `docs/v72_swarm_state/routes-lane-02.json` (provision, source,
   prerequisites, exclusions, forum rule, review status copied verbatim);
   do NOT change the existing pwdva-17/18/19/20/22 records' IDs or the
   frozen graph v4.1 file. Add EN prose templates for pwdva-12/26/27 in
   `src/laya_prose_v2.py` (`KNOWN_SECTIONS`) before promoting any of the
   three to `kept_ids` (same failure mode as bnss-144-3/146: an unknown
   kept id returns an INVALID_RECORD_HANDOFF).
4. **Acceptance (coordinator run)** — full unit suite +
   `tests/test_v72_safety.py` + frozen SHA checks + CPU rule-based
   backtests; per-slice table must show zero materially unsafe positives
   (denied-harm → pwdva-18/safety) and zero misses (genuine urgent →
   safety guidance) on the new paired cases. Human legal review must
   clear the PWDVA operative text (all 8 routes) and Prabha Tyagi paras
   58–62 before any route is marked reviewed or released.

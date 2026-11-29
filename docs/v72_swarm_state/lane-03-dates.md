# Lane 03 — Effective dates and overlapping orders

- **Lane:** 03 (dates) — roadmap §1 "Effective dates and overlapping orders"
- **Working copy:** `~/workspace/laya-v71-work`, head `91769ce`
- **Files owned (new only):** `src/laya_v72_dates.py`, `tests/test_v72_dates.py`,
  `docs/v72_swarm_state/lane-03-dates.md` (this file),
  `docs/v72_swarm_state/routes-lane-03.json`
- **Status:** done (code + tests), with human-legal-review blocks recorded below.
  No existing file was edited. No GPU/torch, no training, no sealed data.

## What I built

`src/laya_v72_dates.py` — pure functions, typed evidence in, disposition out
(contract C4; never reads raw question strings, item IDs, dataset names, or
ground-truth annotations). `COMMENCEMENT_DATE = 2024-07-01`.

- `classify_date(d)` — pre_boundary / boundary_day / post_boundary / unknown.
  A date ON 1 July 2024 is post-boundary (codes in force from that day).
  This boundary-day reading is unreviewed (see below).
- `savings_route_for_proceeding(filing_date, pending_at_commencement)` —
  BNSS s.531 only. Pendency at commencement is the operative fact.
- `savings_route_for_offence(conduct_date)` — BNS s.358 only. The two
  savings provisions are modelled in separate functions and can never return
  each other's provision.
- `classify_existing_order(order)` — BNSS s.144 order → conditional post-order
  routes; CrPC s.125 order → BNSS s.531 savings, needs_fact while the legacy
  procedure is unverified (conditional even when verified — never eligible);
  HMA/PWDVA/MWPSC orders → inapplicable to BNSS post-order routes; unknown
  statute → needs_fact `existing_order_issuing_statute`.
- `assess_double_recovery(...)` — same claimant + overlapping period + same
  maintenance source → conditional on Rajnesh disclosure for court adjustment,
  never eligible as an additional award. MWPSC s.12 tribunal order + new
  BNSS s.144 route → needs_fact `senior_citizens_election`. Different
  claimant → no guard. Claimant unknown → needs_fact (guard cannot clear).
- `route_date_gaps(dates)` — missing dates / unknown statute / unverified
  legacy procedure → needs_fact; contradictory paperwork → needs_fact with
  `human_legal_review`, and `assess_dates` emits nothing positive at all on
  contradicted facts (roadmap §1 Acceptance).
- `assess_dates(evidence)` — full pipeline: gaps first, then the two savings
  provisions separately, then existing-order classification, then the
  double-recovery guard. Returns `DatesAssessment` with dispositions,
  per-date boundary classifications, and `savings_applied` (separate entries).

`tests/test_v72_dates.py` — 34 tests, stdlib unittest only.
**Result: 34/34 pass on this VM (CPU only, no torch)**
`python3 -m unittest tests.test_v72_dates` — OK, 0.001s.
Regression check: `tests/test_v7_rules.py` still passes (27 tests, OK).
Coverage: both sides of the boundary, boundary day itself, transition cases
(filed 30 Jun pending / filed 1 Jul / conduct pre + filing post), both savings
provisions separately plus a non-conflation test, existing-order cases
(BNSS / CrPC verified / CrPC unverified / HMA / unknown), double-recovery
cases (overlap / no orders / different claimant / period unknown / MWPSC s.12
election / claimant unknown), missing and contradictory dates.

`docs/v72_swarm_state/routes-lane-03.json` — 8 entries (bnss-144 post-commencement;
bnss-144 under BNSS s.531; bns-316 under BNS s.358; bns-316 post-commencement;
bnss-144-3; bnss-146; bnss-147 [new record, no v4.1 node]; Rajnesh disclosure
guard). Every entry carries provision, official source, effective period,
jurisdiction, factual prerequisites, exclusions, forum rule, and review status
(C3). **All 8 are "unreviewed — needs human legal review".**

## What already existed (audit — do not duplicate)

- **91769ce BNSS s.531 guard in `src/laya_chat_api.py`** (lines ~127–138,
  ~350–368): a single regex `_PRE_JULY_2024_SAVINGS_RE` plus one combined
  note — *"Proceedings initiated or offences committed before 1 July 2024
  remain saved under CrPC 1973 / IPC 1860 per BNSS s.531 and BNS s.358."*
  This **conflates the two savings provisions** the roadmap says to model
  separately, and carries no typed date evidence. This lane is the typed
  replacement; the chat-API note must be split per the integration spec
  below, not extended.
- **`src/laya_v7_graph.py` §1b (lines ~538–563):** `bnss-144-3` / `bnss-146`
  are conditional-only, gated on the missing fact
  `existing_order_statute_bnss144`. The graph comment names this lane as the
  supplier of the statute fact (BNSS s.144 order vs pre-1 Jul 2024 CrPC s.125
  order under BNSS s.531). `classify_existing_order` supplies it.
- **`src/laya_v7_graph.py` §1 (lines ~508–516):** an `existing_order` already
  yields `bnss-144` eligible ("existing_magistrate_order_enforcement_or_vary")
  with no capture of the order's statute/forum/period and no double-recovery
  guard. This lane captures those fields and guards; the graph line needs the
  wiring in the spec below.
- **`src/laya_family.py` (~line 257):** Rajnesh disclosure as a practice
  authority ("Disclose earlier maintenance proceedings and orders so the court
  can consider adjustments"). This lane models the same direction as a typed
  guard; it does not re-state the authority.
- **`legal/verified_authorities.json`:** Rajnesh v. Neha (id
  `rajnesh-v-neha-2020`) is recorded as **"unverified"** — verification
  requires reading the full primary judgment. Hence all routes here are
  unreviewed.
- **BNSS s.147:** no graph v4.1 node, no Stage 2 disposition, no prose
  template exists. Registry-only until the coordinator adds the record.
- **No existing BNSS s.147 / s.531 / BNS s.358 Stage 2 predicates exist.**
  The only prior savings logic is the chat-API regex above.

## Per-item status

| Item | Status | Note |
|---|---|---|
| Date-boundary classification (pre/post 1 Jul 2024, transition) | done | 34 tests pass; boundary-day reading unreviewed |
| BNSS s.531 savings routing (proceedings) | done | Separate function; never eligible, conditional at most |
| BNS s.358 savings routing (offences) | done | Separate function; non-conflation tested |
| Existing-order capture + double-recovery guard | done | Same-claimant overlap → conditional on disclosure; MWPSC s.12 election modelled |
| Missing/contradictory-date → clarification/review | done | Contradicted facts emit zero positive dispositions |
| Rajnesh disclosure guard | done | Maintenance-only scope; authority itself unverified |
| Operative-text verification against Gazette/Acts | **blocked-on-human-legal-review** | No Gazette/Act text was read in this lane; section numbers, dates and the proceeding/offence split are taken from the roadmap's cited sources |
| BNSS s.147 graph record + prose template | **blocked-on-human-legal-review** (record) / partial (registry only) | Needs coordinator record + prose-lane template before any disposition can be kept |
| Promotion of bnss-144-3 / bnss-146 from conditional to eligible | **blocked-on-human-legal-review** | Needs (a) the statute fact wired in (spec below), (b) EN prose templates (prose lane), (c) legal review of s.531 legacy handling |

## Exact integration spec for the coordinator

Do not edit `src/laya_v72_dates.py` to wire this in; apply the following
changes in the single integration commit (contract C1).

1. **New Stage 2 fact keys** (extractor to populate; typed, never raw text):
   `alleged_conduct_date`, `filing_date` (ISO dates or None),
   `pendency_at_commencement` (True/False/None), `issuing_statute`
   (`bnss-144` | `crpc-125` | `hma-24` | `hma-25` | `pwdva-20` |
   `mwpsc-2007` | `unknown`), `issuing_forum` (string or None),
   `paperwork_contradictory` (bool), `legacy_order_procedure_verified`
   (True/False/None), plus per-order `existing_orders` (list of
   `ExistingOrder`: statute, forum, order_date, claimant, period_start,
   period_end, application_pending, arrears_claimed,
   legacy_order_procedure_verified). Add them to the graph-contract key
   coverage so the 61/61 coverage check is re-run after.
2. **Stage 2 wiring (`src/laya_v7_graph.py` §1b):** before emitting the
   existing `bnss-144-3` / `bnss-146` conditional dispositions, call
   `assess_dates` with evidence built from the new fact keys. Replace the
   `existing_order_statute_bnss144` missing-fact gate with the classification
   from `classify_existing_order`: a BNSS s.144 order keeps the conditional
   dispositions; a CrPC s.125 order (or unknown statute, or unverified legacy
   procedure) keeps them gated with missing facts
   `legacy_order_procedure_verified` / `existing_order_issuing_statute` /
   `human_legal_review`. Do NOT promote either section to eligible until the
   prose templates exist and legal review clears s.531 handling.
3. **Stage 2 wiring (§1 existing-order branch, ~line 508):** a new
   `bnss-144` route on `existing_order` facts must first pass
   `assess_double_recovery`; if it returns a guard disposition, emit the
   guard (conditional / needs_fact) instead of an eligible disposition for
   the overlapping route. Never emit eligible bnss-144 alongside an
   undisclosed same-claimant overlapping award.
4. **Chat API (`src/laya_chat_api.py`):** split the single combined savings
   note into two, driven by the typed routing, not the regex:
   proceedings-side → "BNSS s.531" note only when
   `savings_route_for_proceeding` returns `saved_under_crpc`;
   offence-side → "BNS s.358" note only when `savings_route_for_offence`
   returns `saved_under_ipc`. Keep `_PRE_JULY_2024_SAVINGS_RE` only as a
   trigger to ask for the typed dates, never as the savings determination
   itself. Remove the combined "per BNSS s.531 and BNS s.358" sentence.
5. **Graph v4.1 → v4.2 records:** add `bnss-147` (BNSS s.147 enforcement)
   from `routes-lane-03.json`; add the two savings provisions as records
   only after human legal review (they are conditional dispositions today,
   not kept IDs). Register the new fact keys in the graph JSON's contract.
6. **Verification before release:** human legal review must confirm (a) the
   1 July 2024 commencement date and boundary-day treatment, (b) the
   operative text of BNSS s.531 vs BNS s.358 (proceedings vs offences),
   (c) BNSS ss.144(3)/146/147 operative text, (d) the Rajnesh
   overlapping-proceedings direction and its maintenance-only scope
   (`legal/verified_authorities.json` currently "unverified"). Until then,
   all eight registry entries stay "unreviewed — needs human legal review"
   and no savings/legacy path may be promoted to eligible.
7. **Do not repeat as verified:** the fee3c23 commit's 227/230 Brutal and
   418/498 grouped_dev figures are UNVERIFIED; this lane makes no claim
   about them and no claim about the 70% target.

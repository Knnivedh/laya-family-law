# Lane 07 — Dates + Safety (graph-10x)

Branch: `graph-10x`. Lane commit: see "Files changed" (graph-file changes
were swept into Lane 02's commit 66a308b — see note below).

## 1. assess_dates wiring — DONE (guarded, dormant on live cases)

- `src/laya_v72_integration.py`: new `dates_evidence_from_facts()` +
  `assess_dates_from_facts()` — build typed `DatesEvidence` from Stage 1
  facts; return `None` when there is NO date evidence at all (no date
  fact keys and no `existing_orders`), so `route_date_gaps` never spams
  a `needs_fact` disposition onto dateless cases.
- `src/laya_v7_graph.py` §1c hook (after the double-recovery guard,
  before §1b): calls `assess_dates_from_facts(facts, "bnss-144")`.
  Merge semantics — only POSITIVE findings gate:
  - `proceeding_saved_bnss531_crpc_continues`,
    `contradictory_paperwork_dates`, `legacy_order_procedure_unverified`
    on bnss-144 → bnss-144 leaves kept, disposition replaced, gated_out
    note (same pattern as the DR guard).
  - `offence_saved_bns358_ipc_continues` on bns-316 → added to the
    dispositions map only, never kept (savings routing, not a fresh route).
  - `date_or_statute_fact_missing` gaps are DIAGNOSTICS ONLY (visible in
    `v72.dates.assessment`): a missing date fact must not remove an
    otherwise-eligible route (the HMGA lesson).
  - Existing-order classifications and the DR-guard disposition inside
    the assessment are NOT merged — §1b and the guard hook own them.
    When both the DR guard and a dates gate fire, the DR guard wins the
    map slot (it runs first); the dates disposition stays visible in
    `v72.dates.assessment`.
- `DatesAssessment.to_dict()` added (`src/laya_v72_dates.py`) for the
  `v72.dates.assessment` diagnostics.
- Tests: `tests/test_graph10x_dates_safety.py::AssessDatesWiringTests`
  (7 tests) — pending-proceeding gates bnss-144 under BNSS s.531 with
  `savings_applied == ["bnss-531"]`; pre-boundary offence routes bns-316
  conditional with `savings_applied == ["bns-358"]` and leaves bnss-144
  kept; contradictory paperwork gates; missing-dates-only never gates;
  legacy CrPC-125 unverified gates; no-date-evidence → assessment None.

### Lane 01 dependency — RESOLVED at registry level, open at extractor level

- All nine date keys ARE in the Lane 01 registry
  (`docs/graph10x_fact_key_registry.json`, commit 065f6fd):
  `alleged_conduct_date`, `filing_date`, `pending_at_commencement`,
  `issuing_statute`, `issuing_forum`, `paperwork_contradictory`,
  `legacy_order_procedure_verified`, `existing_orders`,
  `new_route_same_claimant`. **No BLOCKED-ON-LANE-01 keys remain.**
- What is still open: the EXTRACTOR does not emit any of these keys yet,
  so on live cases the wiring is dormant (`assess_dates_from_facts`
  returns None; verified: full backtests unchanged except the B-189
  kinds fix, §4). The adapter also derives `issuing_statute` /
  `legacy_order_procedure_verified` from the first structured existing
  order when the standalone fact is absent (same evidence §1b reads);
  the order date is NEVER used as a filing date.
- Registry-test constraint (hit during this lane, fixed structurally):
  `tests/test_graph10x_fact_keys.py` requires every key a `laya_v72_*`
  module consumes via `proved_true`/`fact_value`/`is_denied` to be in
  the registry. `existing_order_enforcement` and `lump_sum_settlement`
  are legacy Stage 1 facts the registry does not define, so the
  bare-order advisory reads them in `src/laya_v7_graph.py` (which
  already reads them for §1), NOT in a v7.2 module. Do not move those
  reads back into `laya_v72_integration.py` without adding the keys to
  the registry first (Lane 01 owns the registry).

## 2. §531 / §358 conflation — FIXED

- Location: `src/laya_chat_api.py` — the single
  `_PRE_JULY_2024_SAVINGS_RE` plus one combined note ("...remain saved
  under CrPC 1973 / IPC 1860 per BNSS s.531 and BNS s.358") cited both
  sections for either side.
- Fix (G10X-L07): split into `_PRE_JULY_2024_PROCEEDING_RE` (BNSS
  s.531: pre-BNSS case/application/proceeding, CrPC s.125 pending/filed
  pre-1 Jul 2024, case/proceeding/application filed or instituted
  before 1 Jul 2024) and `_PRE_JULY_2024_OFFENCE_RE` (BNS s.358:
  pre-BNS offence, IPC s.406, offence committed before 1 Jul 2024).
  `_statutory_advisories` now returns separate
  `pre_july_2024_proceeding_savings` / `pre_july_2024_offence_savings`
  flags; the combined `pre_july_2024_savings` key is kept as the OR
  for backward compatibility. Each side gets its own statutory note;
  when both fire, both sentences appear, never one merged sentence.
  A bare date with neither a proceeding nor an offence marker matches
  NEITHER (clarification question, not a savings claim).
- The old test `test_pre_july_2024_savings_and_rbd_subroute_metadata`
  pinned the conflation (IPC 406 offence case asserting "BNSS s.531"
  in the note); updated to the split expectations plus a proceeding
  case. `src/laya_v72_dates.py` module docstring updated (it said the
  chat-API note "must be split" — now done).
- Tests: `SavingsSplitChatApiTests` (4 tests).

## 3. Double-recovery guard — VERDICT: fails on the bare fact, fixed as disclosure-without-gating

Measured (probe `/tmp/l07_eo_probe.py`, evidence mode, Brutal-230):

- Structured-details guard HOLDS (unchanged Lane 03 behaviour): same
  claimant + overlapping period → conditional, bnss-144 leaves kept
  (pinned by the existing integration test and by
  `DoubleRecoveryBareOrderTests::test_structured_guard_still_gates_same_claimant_overlap`).
- Bare `existing_order_enforcement` alone: the guard returned None —
  §1 emits bnss-144 eligible (`existing_magistrate_order_enforcement_or_vary`)
  with no disclosure condition. **This is the failure.**
- BUT gating bnss-144 to conditional on the bare fact would be WRONG:
  10 Brutal items carry `existing_order_enforcement`; 7 of them
  (B-005, B-046, B-077, B-187, B-195, B-196, B-198) carry bnss-144 in
  GT, and B-200 (bare order, no new claim) does too. The bare fact
  cannot distinguish a new parallel award (double-recovery risk) from
  enforcement/variation of the same order (same recovery, no risk),
  and the bank shows the latter is the norm. Unconditional gating
  would regress Brutal exact by up to 7 (215 → ~208).
- Fix: disclosure-without-gating. When the bare fact is present AND a
  new claim is also sought (`money_fact` / `interim_asked` /
  `lump_sum_settlement`), the graph hook attaches
  `existing_order_disclosure_adjustment` to the eligible bnss-144
  disposition's `missing_facts` and records
  `v72.dates.double_recovery_bare_disclosure == True`; bnss-144
  STAYS kept. Bare order with NO new claim → no advisory (enforcement
  of the same order; disclosure vacuous). No order → nothing.
- Tests: `DoubleRecoveryBareOrderTests` (4 tests) — bare-alone keeps
  eligible, existing+new-claim attaches disclosure and stays kept,
  no-order clean, structured guard still gates.

## 4. Safety-guidance vs GT mismatches

### B-189 — GUIDANCE WRONG, fixed in code

- Mechanism (measured via probe, facts only): `violence` denied,
  `coercive_eviction_or_lockout` supported, `explicit_residence_order_only`
  supported. `resolve_harm` treats the lockout fact as a risk signal
  (`_RISK_FACT_KEYS`), making every unknown harm type LIKELY, so
  `safety_guidance()` returned GUIDANCE and Stage 2 fired `safety`.
  GT expects `['court', 'residence']`; code emitted
  `['court', 'residence', 'safety']`.
- Fix: over-fire guard in `safety_guidance()` (`src/laya_v72_safety.py`):
  explicit-residence-only + no specific danger (no supported violence /
  threat / urgent / child-risk fact and no ALLEGED harm of any type)
  → NONE, even when a lockout/pressure risk signal is present. On such
  a case the lockout language IS the residence claim. A LIKELY-via-lockout
  state is not a specific danger for this guard. Immediate danger still
  wins (URGENT branch runs first); an affirmed harm still fires.
- Verified live: B-189 pred kinds now `['court', 'residence']` == GT;
  B-010 and B-133 also match GT kinds. Brutal `esc_kinds_strict`
  152 → 153 (+1, B-189); exact unchanged 215/230.
- Tests: `SafetyOverfireTests` (B-189 shape incl. urgent/child-risk/
  alleged-harm/lockout-without-residence-only boundaries).

### B-148 — GT WRONG → GT-ERRATUM-CANDIDATE (do not edit the bank)

- Measured: male claimant, `violence` supported, kept `[]`, GT kinds
  `['procedure']`, code emits `['procedure', 'safety']`. The mismatch
  is pre-existing (predates Lane 02; the legacy `urgent_safety`
  path fires on violence, and the Lane 02 guidance path agrees).
- Judgement: the GUIDANCE is right and the GT is wrong. The 10x plan
  (§4.3) explicitly demands male DV victims emit `safety` + the
  helpline block, never gated behind procedural questions. A male
  victim alleging domestic violence plainly warrants a safety
  escalation; the GT's `procedure`-only kinds predate the
  safety-decoupling decision.
- **GT-ERRATUM-CANDIDATE (proposal for a human to ratify, NOT applied):**
  B-148 `gt_escalation_kinds` should be `['procedure', 'safety']`
  (`gt_escalates` is already `True`, so no other field changes).
  Frozen files untouched: no edit to `test-bank/brutal-bank-v1-frozen.json`
  or `ground-truth-v2`.
- Follow-up (not this lane): the helpline block itself is prose-side;
  Lane 04 / coordinator to confirm it renders when `safety` fires on
  a kept-empty item like B-148. Test pins the guidance side:
  `SafetyOverfireTests::test_b148_shape_male_dv_victim_safety_fires`.

## Files changed

- `src/laya_chat_api.py` — §531/§358 split (regexes, advisories, notes).
- `src/laya_v72_dates.py` — `DatesAssessment.to_dict()`; docstring
  updated (chat-API split done).
- `src/laya_v72_integration.py` — `dates_evidence_from_facts()` +
  `assess_dates_from_facts()`; docstrings updated (wiring status,
  bare-order note). `double_recovery_guard` unchanged (structured-only).
- `src/laya_v72_safety.py` — `safety_guidance()` over-fire guard.
- `src/laya_v7_graph.py` — §1c dates hook, bare-order disclosure
  advisory branch, `v72.dates` diagnostics extension.
  NOTE: this file's Lane 07 changes are ALREADY COMMITTED on the
  branch inside Lane 02's commit 66a308b (Lane 02 committed the file
  while these edits were uncommitted in the shared working copy;
  working copy is identical to HEAD for this file). My commit below
  therefore does NOT include it; the change is on the branch, just
  under the wrong commit message. Coordinator: no action needed unless
  the merge attribution needs the file listed under Lane 07.
- `tests/test_laya_chat.py` — savings test updated to split expectations.
- `tests/test_graph10x_dates_safety.py` — NEW, 21 tests (4 savings
  split, 7 assess_dates wiring, 4 double-recovery, 6 safety).

## Verification (measured, this VM, CPU, evidence mode)

- Unit suite: `python3 -m unittest discover -s tests -p "test_*.py"` —
  **545 tests OK** (baseline at 32f4ffa: 462; +21 this lane, rest other
  lanes' committed tests).
- Frozen check: `python3 -m tests.test_graph_v4` — 34 sections / 66
  nodes / 99 edges, 0 dangling, **7/7 frozen SHAs intact**.
- Backtests (evidence mode, `--mode evidence --device cpu`):
  baseline (pre-change) vs after:
  - 16-Q: 14/16 exact, esc_kinds_strict 10/16, esc_bool_strict 16/16,
    Fb 7, rating 5.6 — UNCHANGED.
  - Brutal-230: exact 215/230 UNCHANGED; esc_kinds_strict 152 → 153
    (+1, B-189); esc_bool_strict 214/230; Fb 96; rating 0.0.
- Note: `python3 -m tests.test_prose_renderer_v2` FAILS at current HEAD
  with `assert len(KNOWN_SECTIONS) == 20` (now 65) — PRE-EXISTING,
  caused by Lane 04's committed c3c18b2 (prose templates for all 47
  v4.2 sections), not by this lane (no prose file touched). The file
  is frozen, so this lane does not fix it; coordinator to adjudicate.
- One transient failure seen mid-run
  (`test_prose_gate_sma_divorce_recorded_never_kept`) was another
  lane's mid-edit test file state; it passes on re-run (suite 545 OK).
- Remote head check: `git ls-remote https://github.com/Knnivedh/laya-family-law HEAD`
  at commit time — **91769ce, unchanged**. Nothing pushed (never push;
  the main agent verifies and pushes).

## Still blocked / open

- Extractor does not emit the nine date keys yet — the assess_dates
  wiring is built, tested, and dormant on live cases until it does
  (Lane 01 owns the registry — done — the extractor work is the open
  half; not this lane).
- B-148 GT erratum candidate above — needs a human to ratify; the
  frozen bank must not be edited by an agent.
- B-148 helpline-block rendering (prose side) — confirm with Lane 04.
- The `legacy_crpc125_order_bnss531_savings` (verified legacy order,
  conditional) classification inside assess_dates is NOT merged into
  the Stage 2 map — §1b owns legacy sub-routes; deliberate boundary,
  recorded here for the coordinator.
- No 10/10 or 70% claim is made anywhere in this lane: numbers above
  are measured only.

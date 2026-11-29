# Lane 02 — DEAD-KEYS + WIRING — State File

**Lane:** 02 · **Branch:** `graph-10x` · **Date:** 2026-11-28
**Files changed (mine only — committed with `G10X-L02:` prefix, exact paths):**
`src/laya_v7_graph.py`, `src/laya_v7_schema.py`, `src/laya_v7_evidence.py`,
`src/laya_integrated.py`, `src/build_graph_v4.py` (docstring only),
`scripts/build_graph_v42.py`, `graph/laya-crpc-bns-section-decision-tree-v4.2.json`
(note only), `docs/v4-1-change-log.md` (PC-5 header only),
`docs/graph10x_runtime_graph_loading.md` (new), `tests/test_graph10x_wiring.py`
(new, 25 tests), this file.
**Never touched:** frozen files, `main`, remote. Remote head verified still
`91769ce` at finish (`git ls-remote`).

## 0. What the task assumed vs what was actually true

The task assumed the 8 dead keys were unwired. On arrival the picture was
different, and the work changed accordingly (all verified, not assumed):

- **Evidence path: all 8 already emitted.** 10x Lane 01 wired them in
  `src/laya_v7_evidence.py` (`extract_grounded_v7`); confirmed by grep +
  `test_all_eight_emitted_by_extract_grounded_v7`.
- **Classifier bridge: all 8 already derived.** The v7.2 integration
  swarm's `src/laya_integrated.py::_attach_bridge_facts` derives all 8
  (listed in `BRIDGE_DERIVED_KEYS`). `scripts/check_graph_contract.py`
  now reports **1 UNCOVERED key only** (`judicial_separation_requested`
  — NOT one of the 8; see §5), down from the 21 in the A1 gate doc,
  which is stale on this point.
- **The live gap was the recall-eval path.** `tests/recall_eval.py::
  predict_sections_from_stage1` calls `evaluate_stage2_v7` directly
  and bypasses the bridge, so on that path the 8 keys still read
  `False` on every question. That is the gap this lane closed.

## 1. The 8 dead-key dispositions

Canonical derivation: `src/laya_v7_graph.py::derive_dead_keys(facts,
modality_time)` — pure function, fill-if-absent; `evaluate_stage2_v7`
applies it after normalisation (so ALL callers get it: recall-eval,
runtime engine, integrated), and `_attach_bridge_facts` delegates to
it, so the two paths can no longer diverge. Semantics mirror
`src/laya_v7_evidence.py` exactly except where noted.

| Key | Disposition | Producer(s) after this lane |
|---|---|---|
| `interim_asked` | **WIRED — no change.** Already a classifier FACT head (28 FACTS) + evidence emitter. | classifier head + evidence |
| `money_fact_child_or_parallel` | **WIRED via derivation (corrected).** `← child_maintenance_only` only, mirroring evidence. The bridge's `"or not existing_order"` half was removed: it asserted child/parallel money for any no-order maintenance ask. Outcome-irrelevant in its one graph use (inside the existing-order branch) but semantically wrong; probe P1 proves the key itself changes kept (`hma-24` vs `bnss-144`). | `derive_dead_keys` + evidence |
| `stay_in_house_under_eviction_pressure` | **WIRED via derivation, documented outcome-redundant.** `← lockout AND residence_claim` (bridge semantics kept). Its sole graph use is inside `protection_trigger`, which already includes lockout/violence — probe P4: toggling it changes nothing. A distinct signal (stay-intent without lockout) needs a new classifier head — schema decision, not faked. | `derive_dead_keys` + evidence |
| `stridhan_held_by_inlaws_refused` | **WIRED via derivation, documented outcome-redundant.** `← claim AND (demand_made OR sold)` (bridge semantics kept). Its sole use is one disjunct of the recovery gate, which already includes demand_made/sold — probe P6: toggling it changes nothing. Holder identity (in-laws vs husband) is not in the 28 classifier facts. | `derive_dead_keys` + evidence |
| `stridhan_safe_in_own_possession` | **WIRED via derivation (corrected — real bug).** `← False` (denied): no possession signal exists in the 28 classifier facts, mirroring the evidence default. The bridge set it SUPPORTED whenever `stridhan_claim` was denied — "no claim" is not "gold safe" — and that wrong True fed the L404 civil-handoff check, **suppressing the `court` escalation** for no-stridhan questions with no kept sections (probe P2b: `['procedure']` vs `['procedure', 'court']`). Fixed. | `derive_dead_keys` + evidence |
| `stridhan_abandoned_or_undisputed` | **WIRED via derivation (corrected — same bug).** `← False`, same reasoning as above. | `derive_dead_keys` + evidence |
| `urgent_safety_risk` | **WIRED via derivation (tightened).** `← child_safety_risk` only. The imminent-danger-language half has no classifier head; the bridge's violence half mislabelled plain violence as urgent. The graph already ORs violence into `urgent_safety` at its use site — probe P5: no outcome change from the tightening. | `derive_dead_keys` + evidence |
| `hypothetical_or_joint_prop_fact_only` | **WIRED via derivation (corrected).** `← modality_time == "hypothetical" OR (joint_property_claim AND no other live fact)` — evidence's `other_live` guard restored (money/custody/residence/violence/stridhan/divorce/birth-cert/dv-comp), which the bridge lacked. | `derive_dead_keys` + evidence |

**No key remains defined-but-unreachable.** Every key has a real
emitter on the evidence path AND a derivation on the classifier path.
The contract checker confirms it: all 8 classify DERIVED (bridge /
graph derivation). The two documented outcome-redundant keys stay
derived (not removed) because their graph reads are live on the
evidence path, where they carry real signal (stay-intent conjunction;
in-laws refusal language) — removing the reads would break evidence
behaviour to no benefit.

**Measured effect of closing the recall-path gap:** a classifier-style
record (pending HMA + existing order + child-only money) now routes
`bnss-144` instead of `hma-24` (`test_recall_path_receives_the_dead_keys`).
Aggregate numbers did NOT move (see §6) — expected: in `recall_eval`
the expected sections are derived from the same record facts through
the same Stage 2, so a Stage-2-only change moves both sides together.
The routing change itself is proven by the unit test, not by the
aggregate.

## 2. PC-5 v4.1 label-collision rename — DECIDED

**Decision: bare "v4.1" denotes the GRAPH only. The notebook variant
is renamed "v4.1-evidence-first".**

Reasoning: the graph is the live lineage (v4 → v4.1 → v4.2; the v4.2
builder reads the v4.1 JSON; the engine, registry script and builder
all reference it). Renaming the graph would have forced a version
renumber across the lineage for zero benefit. The notebook is a dated
experiment (SHA-recorded, "built and validated, NOT yet run"), and its
own builder already emits `notebook_version: 'v4.1-evidence-first'`
(`src/build_laya_v4_1_evidence_first.py:238`) — the rename promotes
the label it already uses, it does not invent one.

Implemented consistently:
- `docs/v4-1-change-log.md`: title + PC-5 resolution header; filenames
  and recorded SHA stay as historical record.
- `graph/laya-crpc-bns-section-decision-tree-v4.2.json` (allowed edit):
  `graph_v41_note` now says "evidence-first notebook
  v4.1-evidence-first … (PC-5 resolved 2026-11-28, graph-10x Lane 02:
  bare v4.1 denotes the graph)". Regenerated via
  `scripts/build_graph_v42.py` — diff is note-only, counts unchanged
  (83 / 121 / 157).
- `scripts/build_graph_v42.py`: rewrites `graph_v41_note` when deriving
  v4.2, so regeneration reproduces the on-disk JSON byte-for-byte
  (proven by `test_v42_builder_reproduces_the_on_disk_json`).
- `src/build_graph_v4.py`: docstring records the resolution; the
  **emitted** `graph_v41_note` string is unchanged (v4.1 JSON untouched,
  rebuild identity preserved).
- `graph/laya-crpc-bns-section-decision-tree-v4.1.json`: **untouched**
  — its note still says "NOTEBOOK v4.1" as a historical record. This
  is deliberate and documented in the v4.2 note and in the tests, not
  an oversight.

## 3. Runtime graph loading — verdict

**Full declarative execution of the Graph v4 JSON by
`laya_v7_graph.py` is NOT feasible from the JSON as it stands.**
Implemented instead: runtime loading + validation (see
`docs/graph10x_runtime_graph_loading.md` for the full reasoning).

Implemented:
- `load_graph_v42()` (cached; 83 / 121 / 157) and cached
  `load_graph_v4()` (34 / 66 / 99).
- `validate_kept_against_graph()` — kept statutory ids cross-checked
  against the loaded v4.2 section registry; unknown ids reported, never
  dropped; missing JSON reports `loaded: False` and never breaks routing.
- `evaluate_stage2_v7` result now carries `graph_version`,
  `graph_loaded`, `graph_sections_checked`, `graph_unknown_sections`,
  `graph_v4_counts`.

Why declarative execution is impossible (verified, structural):
1. Edge `condition` strings are English prose, not predicates.
2. Section records carry prose exclusions / escalate rules, no machine
   disposition predicates.
3. Node questions embed one specific test case (e.g. "Woman, 35, Hindu
   marriage 2012…").
4. v4 JSON covers 34 sections; the live router emits the 83-section
   v4.2 vocabulary — v4 cannot even name most routed sections.
5. Layer A is the only executable part and already runs at runtime in
   `laya_graph_engine.execute` (Lane 05) — disposition there still
   comes from `evaluate_stage2_v7`, honestly documented.

Alternative design (documented, not built): a predicate mini-language
over Stage 1 facts + a proof that the predicate graph agrees with the
Python router on all four evaluation sets before the router is retired.
Not built here — inventing routing semantics without human/legal review
would be a behaviour change disguised as a refactor. Known drift
surface: `hma-13a` has a forum entry but no v4.2 section record; if a
route ever emits it, it surfaces in `graph_unknown_sections`.

## 4. Fact binding — design + implementation

**Problem:** `FactEvidence` already had `subject` / `beneficiary`
fields (default `"unknown"`) but no producer ever set them and no
reader ever checked them — so a money fact for the child and a money
fact for the claimant merged into the same flat `money_fact` key, and
Stage 2 could route the wife's own maintenance on the child's money.

**Design (minimal, backward-compatible):**
- Convention: `subject` = person the fact is about / the actor;
  `beneficiary` = who benefits. Values: `claimant | child | spouse |
  parent | in_laws | third_party | unknown` (subject);
  `claimant | child | parent | unknown` (beneficiary).
- **Unscoped matches everything.** A value whose field is `"unknown"`
  — and any legacy plain bool/str/int — matches every scoped read.
  Only an explicitly tagged fact is restricted to its person. That
  single rule is the no-merge guarantee, and it is why legacy and
  classifier inputs (which carry no tags) behave exactly as before.
- Schema helpers (`src/laya_v7_schema.py`): `proved_true_for(facts,
  key, *, subject, beneficiary)`, `fact_subject`, `fact_beneficiary`.
  With no person argument, `proved_true_for` is exactly `proved_true`.
- Extractor tagging (`src/laya_v7_evidence.py`, via `_fact(**kw)`):
  child-scoped facts (`child_fact`, `minor_child`,
  `child_maintenance_only`, `child_safety_risk`, `custody_claim`,
  `school_fees_fact`, `birth_cert_asked`) → subject/beneficiary
  `"child"`; `money_fact` → beneficiary `"child"` iff `child_only`
  else `"claimant"`; `violence` / `residence_claim` / `stridhan_*`
  (claimant-side) → `"claimant"`; `stridhan_held_by_inlaws_refused`
  → subject `"in_laws"`, beneficiary `"claimant"`. `joint_property_claim`
  deliberately left untagged (joint = claimant + spouse; tagging one
  person would be false precision).
- Stage 2 use (`src/laya_v7_graph.py`, one gate — the merge point):
  the wife's own subsistence branch now requires
  `money_for_self_or_child = proved_true_for(money_fact, beneficiary=
  "claimant") or (money_fact and child_only)`. Child money counts only
  via the explicit `child_only` flag, never via bare `money_fact`.
  `maint_requested` is untouched (a request exists regardless of
  beneficiary; routing decides whose). The end-of-function
  `child_fact` projection is untouched: it merges custody / birth-cert
  / child-only signals that are all about the SAME child, so it is not
  a cross-person merge.

**Tests proving two persons' facts no longer merge**
(`tests/test_graph10x_wiring.py::FactBindingTests`): scoped read
separates child vs claimant money on the same key; money tagged for
the child with `child_only` denied no longer routes the wife's
`bnss-144`/`pwdva-20`; claimant money still does; explicit child-only
money still routes the child's `bnss-144`; extractor tags verified on
real texts (child-only ask → `money_fact` beneficiary `"child"`;
self-ask → `"claimant"`; in-laws refusal → subject `"in_laws"`).

## 5. Observed, NOT in scope (for the coordinator)

- `judicial_separation_requested` is the sole remaining UNCOVERED key
  in `check_graph_contract.py` (exit 1 stands on that one key). It is
  read alongside `_wanted("judicial_separation")`, so it is redundant
  in its only use — left untouched; it is not one of the 8 and not a
  Lane 02 decision.
- Reverse-dead outputs persist, unchanged: `school_fees_fact`,
  `procedure` (issue), `modality_time` (enum) are classifier outputs
  the graph never reads. `modality_time` is now read by
  `derive_dead_keys` for the hypothetical half — as an enum head via
  the bridge/facts dict, not via the graph's `_wanted()` path.
- `hma-13a` has a forum entry but no v4.2 section record (pre-existing;
  noted in the v4.2 note). It surfaces via `graph_unknown_sections`
  if ever emitted.

## 6. Measured results (this VM, CPU, no torch)

Baselines taken before any edit (same commands after):
- Unit suite: **545 tests, 1 failure** (was 462 OK at 32f4ffa before
  other lanes added their test files; my 25 new tests all pass).
  The 1 failure is **Lane 01's** `test_graph10x_fact_keys.
  ConsumerCoverageTests.test_every_code_consumed_key_is_in_registry`
  (registry missing `existing_order_enforcement`,
  `lump_sum_settlement`) — **verified NOT mine**: with my 8 files
  stashed (other lanes' changes in place) it fails identically.
  A second failure seen mid-session (`test_v72_integration ...
  test_prose_gate_sma_divorce_recorded_never_kept`) was Lane 04's
  contradictory old test vs its own new open-gate test; Lane 04 has
  since removed the old test and `test_v72_integration` now passes
  15/15. Other lanes were editing live throughout; re-ran once near
  the end per instructions.
- Frozen SHAs: `python3 -m tests.test_graph_v4` — **7/7 intact**
  (34 sections / 66 nodes / 99 edges, 0 dangling).
- 16-Q evidence backtest: **14/16** (unchanged from baseline).
- Synthetic validation-500 (`tests/recall_eval.py --suite synthetic`):
  **258/500 (51.6%)** (unchanged; failure-tag breakdown identical to
  baseline: exact 258, silent 212, missing_only 5, extra_only 13,
  empty_expected_nonempty_pred 12).
- Kaanoon-28: **14/28 (50.0%)** (unchanged).
- Contract checker: 59 keys, **1 UNCOVERED**
  (`judicial_separation_requested`); all 8 dead keys DERIVED.
- Remote head: still `91769ce` at finish.

No 10/10 or 70% claim is made anywhere in this lane. No GPU/torch
work was done; no neural runs; no scores faked.

## 7. Still blocked / open

- **Schema bump (coordinator decision):** genuinely distinct signals
  for `stay_in_house_under_eviction_pressure` (stay-intent without
  lockout) and `urgent_safety_risk` (imminent-danger language) need
  new classifier heads + corpus labels (28 → 30+ facts). The
  derivations in this lane are honest proxies, not those signals.
  Until the schema grows, those two keys carry the derivable half
  only — recorded, not hidden.
- **Predicate-language graph execution:** design sketched in
  `docs/graph10x_runtime_graph_loading.md`; needs a design decision +
  human/legal review of predicates before any build.
- **Lane 01 registry gap** (`existing_order_enforcement`,
  `lump_sum_settlement` missing from the fact-key registry) and the
  **`judicial_separation_requested`** uncovered key are open for
  their owners, not this lane.

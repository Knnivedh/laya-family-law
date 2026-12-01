# LAYA English-First Precision, HMA Multi-Turn Delivery, & v4.4 Decision Graph Alignment — Handover Implementation Plan

> **Purpose:** Complete, self-contained engineering & agent-handover plan for taking LAYA from Phase 1 baseline to **>75% accuracy across English evaluation targets**, completing Turn-2 HMA secular delivery, adding a live declarative Stage 2 rule registry (`rule_trace`), aligning `v4.4` decision-graph metadata and the HTML visual explainer, and producing a transparent final scorecard without breaking Kannada compat or weakening statutory rules.
>
> **Workspace Repo:** `C:\Users\LOQ\.zcode\workspace\draft-23756edc-3fe4-452b-9444-a010c8cc34dc\laya-family-law`  
> **Visualizer Workspace:** `C:\Users\LOQ\Documents\Codex\2026-11-27\analyzed-skill-md-l1-375-titled`  
> **Base Commit (`HEAD`):** `2aecaab034d2d793b5e86bf19a559d5c2d245b49` (+ uncommitted Phase 1–3 & partial Step 4 changes in working tree)

---

## 1. Environment & Non-Negotiable Constraints

### Exact Shell & Python Execution (Windows PowerShell 5.1)
PowerShell 5.1 does **not** support `&&` command chaining — use separate lines or `; if ($LASTEXITCODE -eq 0) { ... }`. Always run with UTF-8 and offline HuggingFace hub cache:

```powershell
cd C:\Users\LOQ\.zcode\workspace\draft-23756edc-3fe4-452b-9444-a010c8cc34dc\laya-family-law
$env:PYTHONUTF8 = "1"
$env:HF_HUB_OFFLINE = "1"
$PY = "C:\Users\LOQ\.gemini\antigravity\scratch\.laya_venv\Scripts\python.exe"
```

### Guardrails (Never Violate)
1. **English-first priority:** User explicitly deprioritized Kannada (`kn`) and Romanized Kannada (`kn_roman`) tuning (`"do it in english that enough no anoth lange give more priretry for it"`). Do not spend cycles tuning `kn`/`kn_roman` lexicons; keep existing Kannada support and classifier compatibility unbroken.
2. **Never alter frozen artifacts or SHAs:**
   - Never modify `test_graph_v4.py::FROZEN_SHA256`, `data/synthetic_v7_1/validation.jsonl`, `data/kaanoon_eval/heldout.jsonl`, `ground-truth/ground-truth-v2-hma27-A.json`, `graph/laya-crpc-bns-section-decision-tree-v4.3.json`, or `test-bank/sealed/*`.
   - Never open `test-bank/sealed/*.json`.
3. **Never weaken genuine legal rules to chase a metric:**
   - Keep `pwdva-20` DV/s.12 signal gate (`src/laya_v7_graph.py`), `pwdva-18` protection-ask gate, `bns-316` `demand_made` denied gate (`v4.4`), and Turn-1 `hma_applicable` clarification gate when the governing Marriage Act is omitted.
4. **Never fabricate independent human gold:** `scripts/v72_oracle_independent.py` stays `blocked-on-human-legal-review` until qualified legal reviewers populate `data/dev180/dev180.jsonl` per `docs/dev-cases-180-protocol.md`.
5. **Preserve `--kaanoon-gg-check` Stage 2 oracle pin:** `tests/test_graph10x_oracle.py` pins the exact 5 Stage 2 label-vs-graph drift items (`KAN-E02`, `KAN-E03`, `KAN-E05`, `KAN-E08`, `KAN-E28`) documented in `docs/label-drift-root-cause.md`. Stage 1 extraction fixes must NOT break that check.

---

## 2. Verified Current State & Baseline Metrics

### Already Completed (Before This Handover)
1. **Trace Harness (`tests/chat_backtest.py`, `tests/test_laya_chat.py`):**
   - Added `--trace-out`, `--suites`, `classify_stop_point`, `build_case_trace` recording `stage1`, `stage2`, `chat`, `stop_stage`, and `missing_candidate_reasons`. Note `build_case_trace` L279 already reads `runtime_result.get("rule_trace")` (currently `[]`).
2. **Phase 1 PWDVA §18 Protection Fix & Raw-Offset Spans (`src/laya_v7_graph.py`, `src/laya_v7_evidence.py`, `tests/test_pwdva_evidence.py`):**
   - Wired `protection_asked`, explicit denial (`source == "explicit_denial"`), `harm_signal`, and `dom_rel_unknown -> needs_fact` into `evaluate_stage2_v7`.
   - Added `_blank_preserving_offsets` & `_split_non_hypothetical_clauses_with_offsets`; wired raw-offset `TextSpan`s for `protection_asked`, `violence`, `urgent_safety_risk`, and `harm_*`.
   - Verified `brutal` `routing_ignored_fact` dropped `3 -> 0` (`B-082`, `B-168`, `B-193`), contract check `UNCOVERED keys: 0`.
3. **Checkpoint Compatibility & HTTP Auto Mode Fix (`src/laya_v7_classifier.py`, `src/laya_chat_api.py`):**
   - Added `_resolve_checkpoint_vocab` & neutral backfill for legacy `11/28/3` checkpoints (`models/v71-classifier/best/model.pt`) into `12/64/7`.
   - Added `_ChatHandler._request_extractor_mode()` in `src/laya_chat_api.py:509-515` so HTTP `--mode auto` passes `"auto"` instead of forcing pure `"classifier"`. *(Important: `results/chat_trace_phase1_auto.json` was captured BEFORE this HTTP fix and has NOT been re-run yet.)*
4. **Already Staged / Partially Wired (UNVERIFIED — Working Tree Dirt!):**
   - `src/laya_v7_evidence.py` L196-306 already has updated regexes (`_DIVORCE_ASKED_RE`, `_MUTUAL_CONSENT_RE`, `_INDECISION_CUE_RE`, `_INDECISION_ATTACH_BACK_RE`, `_CUSTODY_CONFLICT_DOMAIN_RE`, `_MAINT_CONFLICT_DOMAIN_RE`, `_RES_CONFLICT_DOMAIN_RE`, `_MAINT_PROC_PHRASE_RE`, `_BIRTH_CERT_*`, `_AGREED_SETTLED_MAINT_RE`, `_AGREED_SETTLED_CUSTODY_RE`, `_PAST_NO_ACTION_RE`).
   - `_conflicting_claims(clauses)` (`src/laya_v7_evidence.py:750-765`) and `claim_status` (`L1124-1127`, `L1712`, `L1721`, `L1723`) are wired.
   - `tests/test_v7_rules.py:493-592` contains new regression `test_english_conflicts_procedure_incidental_and_kaanoon_guards` — **NOT yet run/passing** because several of the constants above (`_MAINT_PROC_PHRASE_RE`, `_BIRTH_CERT_*`, `_AGREED_SETTLED_*`, `_PAST_NO_ACTION_RE`, `_THIRD_PARTY_CONTINUATION_RE`, minor speaker `<=12` custody suppression, `interim_while_pending` refinement, Kaanoon `KAN-E02/E20/E21/E22/E24`) are NOT yet wired!

### Verified Scorecard Comparison (Turn-1 Replay Before Final Fixes)

| Suite / Slice | Config | Core Exact | Turn-1 Chat Exact | Turn-1 Exact + Answer | Stop-Stage Breakdown |
|---|---|---:|---:|---:|---|
| `validation ALL` (n=500) | `baseline_ev` | 278 (55.6%) | 248 (49.6%) | 130 (26.0%) | ok:248, ext_miss:197, held:35, extra:20 |
| `validation ALL` (n=500) | `phase1_ev` | 279 (55.8%) | 249 (49.8%) | 130 (26.0%) | ok:249, ext_miss:197, held:35, extra:19 |
| `validation ALL` (n=500) | `phase1_auto` *(pre-HTTP fix)* | **392 (78.4%)** | 299 (59.8%) | 180 (36.0%) | ok:299, extra:111, held:88, gated:2 |
| **`validation EN` (n=235)** | `phase1_ev` | **207 (88.1%)** | **177 (75.3%)** | **129 (54.9%)** | ok:177, held:35, extra:19, ext_miss:4 |
| **`kaanoon` (n=28, EN)** | `phase1_ev` | **17 (60.7%)** | **13 (46.4%)** | **5 (17.9%)** | ok:13, ext_miss:8, held:5, gated:1, extra:1 |
| `kaanoon` (n=28, EN) | `phase1_auto` *(pre-HTTP fix)* | 17 (60.7%) | 4 (14.3%) | 1 (3.6%) | broken by `do_POST` forcing `"classifier"` |
| `16q` (n=16, EN, v2 GT) | `phase1_ev` | 7 (43.8%) | 7 (43.8%) | 6 (37.5%) | ok:7, gated:9 |
| `brutal ALL` (n=230) | `phase1_ev` | 131 (57.0%) | 96 (41.7%) | 78 (33.9%) | ok:96, gated:84, held:35, ext_miss:15 (all KN B-203..217) |
| **`brutal EN_detected` (n=214)** | `phase1_ev` | **130 (60.7%)** | **95 (44.4%)** | **78 (36.4%)** | **0 EN extraction misses**; 84 v4.3/v4.4 gates vs v2 GT + 35 HMA holds |

### Exact Remaining English Gap Inventory
1. **`validation EN` (`23` non-held Stage 2 misses + `35` HMA holds):**
   - `4` `extraction_missing` (`SYN-VA-0009, 0168, 0443, 0471`): `interim_while_pending` in `src/laya_v7_evidence.py:1359` matches `"while the ... case goes on"` and falsely suppresses `bnss-144` when both `bnss-144` and `hma-24` are expected.
   - `7` conflict / indecision `extra_prediction`: `SYN-VA-0051, 0083` (`bnss-144` wanted, `gwa-1890` conflicted), `0205, 0241, 0412, 0453, 0454` — re-test with existing `_conflicting_claims` wiring and tighten any unmatched clause phrasing.
   - `3` procedure-only maintenance (`SYN-VA-0163, 0414, 0457`): wire `_MAINT_PROC_PHRASE_RE`.
   - `2` incidental negative birth certificate (`SYN-VA-0308, 0322`): wire `_BIRTH_CERT_INCIDENTAL_CUE_RE` + `_BIRTH_CERT_NEG_EXISTS_RE` vs `_BIRTH_CERT_ASK_ACTION_RE`.
   - `2` third-party mother-in-law continuations (`SYN-VA-0077, 0198`): Clause 2 `"She gets no money..."` lacks explicit 3P noun after Clauses 1 & 3 are stripped.
   - `1` minor `<=12` speaker custody leak (`SYN-VA-0360`): minor asking school support also triggers custody on `"which court ... for my child's custody"`? Check `SYN-VA-0360` exact wording vs `test_v7_rules.py:560` and wire minor-speaker guard cleanly.
   - *(Note on `4` label-drift items `SYN-VA-0090, 0144, 0174, 0403`: live Stage 2 rightly triggers `pwdva-18` + `urgent` on threats / hospital injury; do NOT weaken safety/PWDVA rules.)*
   - *(Note on `SYN-VA-0129` in the 35 held set: `core=['hma-25', 'hma-13b', 'gwa-1890']` has agreed custody leak — wire `_AGREED_SETTLED_CUSTODY_RE` & `_AGREED_SETTLED_MAINT_RE`.)*
2. **`kaanoon` (`n=28`, EN): `15` non-ok items:**
   - `5` Turn-1 `chat_held_back` waiting on `hma_applicable` (`KAN-E01, E07, E12, E13, E29` — Turn-2 recovery target!).
   - `7` fixable EN extraction/scope gaps:
     - `KAN-E15, E26` (`hma-13`, `hma-13b`): verify against newly updated `_DIVORCE_ASKED_RE` / `_MUTUAL_CONSENT_RE`.
     - `KAN-E20` (`hma-13` only, currently predicts `pwdva-17/18/19`): husband asking eviction of wife (`caused by her`, `force her to evict`) -> fix claimant `sex="male"` + non-claimant eviction filter.
     - `KAN-E21` (`[]`, currently predicts `pwdva-17/18/19`): landlord eviction (`rent agreement`, `tenant`, `eviction suit`) -> OOS (`in_scope=False`).
     - `KAN-E02` (`gwa-1890` + v4.3 drift): wire `"kids remain ... with mother"` / `"options to get kids"` in `_CUSTODY_ASK_RE`.
     - `KAN-E22, E24` (`gwa-1890, hma-9`): typo/abbreviated restitution + child custody (`"brng her back"`, `"take away my wfe and Child"`, `"9monthold child"`).
   - *(Remaining 3: `KAN-E14` Hinglish, `KAN-E18` friend/third-party `bns-316` gated, `KAN-E23` brother asking for sister — inspect only if clearly first-person English; otherwise leave appropriately scoped.)*
3. **`brutal` (`n=230`) & `16q` (`n=16`) Honest Ceiling Against Frozen `v2` GT:**
   - All `214` English-detected Brutal cases have **0 `extraction_missing`**.
   - `84` Brutal misses and `9` `16q` misses are **`routing_gated_out`** due to deliberate `v4.3`/`v4.4` statutory gates (`69 pwdva-20` needing DV/s.12, `8 pwdva-18` needing protection ask, `5 bnss-144` double-recovery guard, `3 bns-316` `demand_made` gate) evaluated against pre-`v4.3` frozen `v2` labels.
   - Reaching `>75%` on Brutal/`16q` **without falsifying legal rules** requires either scoring **Turn-2 confirmed + gate-annotated `dev180` / post-v4.4 adjudicated labels** OR formal lawyer adjudication to confirm/adjust `pwdva-20` s.12 gating. Never silently revert statutory gates.

---

## 3. Scope Summary

- **In Scope:**
  1. Complete and test Stage 1 English extractor fixes (`src/laya_v7_evidence.py`, `tests/test_v7_rules.py`).
  2. Re-benchmark and stabilize hybrid `--mode auto` (`src/laya_chat_api.py`, `src/laya_integrated.py`, `src/laya_v7_classifier.py`).
  3. Complete and measure Turn-2 HMA confirmation & mixed secular delivery (`src/laya_chat_api.py`, `tests/test_laya_chat.py`, `tests/chat_backtest.py`).
  4. Add declarative Stage 2 rule registry + live `rule_trace` (`src/laya_v7_graph.py`, `src/laya_runtime.py`, `scripts/check_graph_contract.py`).
  5. Reconcile remaining `v4.4` decision graph edge metadata and wire live-trace + raw-offset evidence into `work/build-laya-graph-visual.mjs` -> `outputs/laya-graph-explainer.html`.
  6. Run full unit suite, contract check, graph builder `--check-only`, 4-config oracle checks, and final Turn-1 + Turn-2 `evidence` & `auto` benchmarks.
- **Out of Scope:**
  - Kannada (`kn`) / Romanized Kannada (`kn_roman`) extractor lexical tuning.
  - Opening or editing `test-bank/sealed/*` or frozen datasets.
  - Creating fake human-annotated gold files (`dev180.jsonl`).

---

## 4. Ordered Atomic Implementation Tasks

### Task 1 — Complete & Verify Stage 1 English Extractor Fixes
- **Target Files:** `src/laya_v7_evidence.py`, `tests/test_v7_rules.py`
- **Action Items:**
  1. Wire `_MAINT_PROC_PHRASE_RE` (`L265`): if maintenance cues appear ONLY inside `_MAINT_PROC_PHRASE_RE` / `_PROC_HOW_RE` and no substantive non-payment/support ask exists (`money_fact` false), keep `issue="procedure"` without firing `money_fact` (`SYN-VA-0163, 0414, 0457`).
  2. Wire `_BIRTH_CERT_INCIDENTAL_CUE_RE`, `_BIRTH_CERT_NEG_EXISTS_RE`, `_BIRTH_CERT_ASK_ACTION_RE` (`L271-283`): suppress `birth_cert_asked` when text states incidental absence (`"no birth certificate yet, that is not my question"`) without a registration/correction ask (`SYN-VA-0308, 0322`).
  3. Wire `_AGREED_SETTLED_MAINT_RE`, `_AGREED_SETTLED_CUSTODY_RE`, and `_PAST_NO_ACTION_RE` (`L284-295`): strip/exclude settled clauses before testing `money_fact`/`custody_claim` (without suppressing true `child_maintenance_only` or contested asks) and suppress historical empty threat + `"nothing happened after that"` from `residence_claim` / `coercive_lockout`.
  4. Wire `_THIRD_PARTY_CONTINUATION_RE` (`L42`) in `_split_non_hypothetical_clauses_with_offsets` (`L706-741`): when the document has at least one excluded `_THIRD_PARTY_ACTOR_RE` clause (`has_3p_in_doc`), exclude subsequent third-person pronoun continuations (`_THIRD_PARTY_CONTINUATION_RE.search(cl)`) that contain **no** first-person token (`\b(?:i|me|my|mine|we|us|our|ours)\b`). Fixes `SYN-VA-0077, 0198` while preserving `"My cousin said ... I want ..."`.
  5. Refine `interim_while_pending` (`L1356-1360`): check exact difference between `SYN-VA-0009, 0168, 0443, 0471` (expecting `bnss-144 + hma-24`) vs `B-117` / any `hma-24`-only regression (`tests/test_v7_rules.py`), so `"money to live on while the case goes on"` keeps `bnss-144 + hma-24` as asserted in `test_v7_rules.py:553` while genuine HMA-24-only wording preserves its behavior.
  6. Wire minor speaker `<= 12` custody guard (`L1202` & `L1373`): when speaker states minor age `<= 12` (`minor_self_support`) and does not legitimately seek child custody (per `test_v7_rules.py:560`), suppress `custody_claim` leak (`SYN-VA-0360`).
  7. Add Kaanoon EN patterns & guards cleanly:
     - `_CUSTODY_ASK_RE` (`L390`): add `"kids remain ... with mother"`, `"options to get kids"` (`KAN-E02`).
     - `_RESTITUTION_RE` (`L308`) & `_CHILD_MENTION_RE` (`L115`): handle `"9monthold"`, `"brng ... back"`, `"wfe"` typo alongside spouse/marital context (`KAN-E22, E24`) while keeping `child_return_mask` (`L1304`) accurate so child-only abduction never triggers `hma-9`.
     - Scope & Sex (`L1154-1185`): recognise `rent agreement` + `tenant` + `eviction suit` as landlord OOS (`KAN-E21`), and recognize husband-petitioner cues (`caused by her`, `force her to evict`, `pay rent to her`) as `sex="male"` (`KAN-E20`) and prevent husband-trying-to-evict-wife from firing wife-protection PWDVA §§17–19.
- **Verification:**
  ```powershell
  $PY -m unittest tests.test_v7_rules tests.test_pwdva_evidence tests.test_laya_chat tests.test_graph10x_oracle -q
  $PY scripts/check_graph_contract.py
  ```
  - **Acceptance:** `test_english_conflicts_procedure_incidental_and_kaanoon_guards` passes, `0` UNCOVERED keys, `test_graph10x_oracle` (`--kaanoon-gg-check`) remains green (same 5 pinned Stage 2 drift items).

### Task 2 — Verify Hybrid `--mode auto` HTTP Fix & Audit Classifier English Precision
- **Target Files:** `src/laya_chat_api.py`, `src/laya_integrated.py`, `src/laya_v7_classifier.py` (read-only audit first; edit only if needed)
- **Action Items:**
  1. Re-run `tests.chat_backtest --mode auto` (post `_request_extractor_mode()` fix) on `--suites validation kaanoon 16q brutal` to measure true `auto` baseline after the HTTP fix.
  2. Inspect any remaining `extra_prediction` on EN (`validation EN` and `kaanoon`): compare why `phase1_auto` lost EN chat exactness relative to `evidence` mode (`49` EN extra_predictions earlier). If unanchored classifier predictions override grounded EN extractor/negation checks in `src/laya_integrated.py`, tighten the English arbitration / span-grounding contract without reducing Kannada classifier recall.
- **Verification:**
  ```powershell
  $PY -m tests.chat_backtest --mode auto --trace-out results/chat_trace_task2_auto.json > results/chat_backtest_task2_auto.json
  ```
  - **Acceptance:** `kaanoon` & `validation EN` in `mode="auto"` at least match `mode="evidence"` precision/exactness, while `validation ALL` preserves classifier-driven KN recovery (`>= 75%` core).

### Task 3 — Complete Turn-2 HMA Confirmation, Secular Delivery & Multi-Turn Scoring
- **Target Files:** `src/laya_chat_api.py`, `tests/test_laya_chat.py`, `tests/chat_backtest.py`
- **Action Items:**
  1. Audit all `35` EN `validation` + `5` `kaanoon` + `35` `brutal` `chat_held_back` cases to verify:
     - Are any explicitly stating own marriage under HMA (`"Hindu Marriage Act"`, `"married under Hindu law"`, etc.) missed by `_MARRIAGE_ACT` (`L55`)? Expand ONLY unambiguous Act/law-governed formulations; never infer HMA merely from `"Hindu"` identity (`test_hma_route_waits_for_applicability_confirmation`).
     - Does Turn-2 `answers={"hma_applicable": True}` cleanly deliver every held HMA case?
     - Does Turn-2 `answers={"hma_applicable": False}` cleanly deliver non-HMA routes (`_without_hma_routes` L252 + `_chat_result` L198) on mixed cases (`KAN-E12`, `SYN-VA-0429`, `B-007`) while keeping pure-HMA as `status="needs_review"`, `provisions=[]` (`test_mixed_law_unknown_and_unprompted_facts`)?
  2. Add end-to-end multi-turn regression tests + live HTTP server `mode="auto"` test in `tests/test_laya_chat.py`.
  3. Extend `tests/chat_backtest.py` with an optional `--measure-turn2` flag (non-breaking to Turn-1 output schema) that replays Turn-2 `hma_applicable=True` for HMA-held cases and reports both **Turn-1** and **Turn-2 confirmed** delivery & accuracy metrics cleanly.
- **Verification:**
  ```powershell
  $PY -m unittest tests.test_laya_chat -q
  ```
  - **Acceptance:** All HMA positive/negative/conflict/mixed tests pass; Turn-2 confirmation unlocks `~35/35` held EN validation & `5/5` Kaanoon cases when confirmed `True`, and delivers secular routes on `False`.

### Task 4 — Live Declarative Rule Registry & `rule_trace`
- **Target Files:** `src/laya_v7_rules_registry.py` (new, single-source declarative catalog) or inside `src/laya_v7_graph.py`, `src/laya_runtime.py`, `scripts/check_graph_contract.py`, `tests/test_graph10x_wiring.py`
- **Action Items:**
  1. Define declarative rule metadata entries covering Stage 2 statutory slices (`maintenance`, `matrimonial`, `custody`, `pwdva`, `stridhan`, `joint_property`, `birth_registration`, `v72_routes`, `oos_safety`):
     - `rule_id` (unique, stable, e.g., `pwdva_18_protection_order`, `bnss_144_maintenance`, `bns_316_demand_gate`, `gwa_1890_standalone_custody`, etc.)
     - `issue`, `section_ids`, `input_facts` (paired with producer: `evidence`/`classifier`/`bridge`/`runtime`), `condition` (concise predicate summary matching code), `outcomes` (`eligible`/`conditional`/`inapplicable`/`needs_fact`), `reason_codes`, `source_refs` (from `laya_legal_authority`).
  2. Emit populated `rule_trace` list from `evaluate_stage2_v7` (`src/laya_v7_graph.py:1535+`) recording which rules fired vs gated, matched fact values/statuses, and attached raw-offset `TextSpan`s when present; pass `rule_trace` through `assess_turn` (`src/laya_runtime.py`) so `tests/chat_backtest.py:279` captures real traces.
  3. Extend `scripts/check_graph_contract.py` & `tests/test_graph10x_wiring.py` to fail on duplicate `rule_id`, unknown fact/issue keys, unknown producers, or runtime `rule_trace` IDs missing from the registry.
- **Verification:**
  ```powershell
  $PY scripts/check_graph_contract.py
  $PY -m unittest tests.test_graph10x_wiring tests.test_pwdva_evidence -q
  ```
  - **Acceptance:** `rule_trace` is populated on live turns, every `rule_id` & fact key passes contract validation with `0` uncovered/dangling references.

### Task 5 — Align `v4.4` Decision Graph JSON & Live-Trace HTML Visualizer
- **Target Files:** `scripts/build_graph_v44.py`, `graph/laya-crpc-bns-section-decision-tree-v4.4.json`, `C:\Users\LOQ\Documents\Codex\2026-11-27\analyzed-skill-md-l1-375-titled\work\build-laya-graph-visual.mjs`, `outputs/laya-graph-explainer.html`, `tests/` (visual-trace parity test)
- **Action Items:**
  1. Audit remaining edges in `scripts/build_graph_v44.py` & `v4.4.json` (e.g., `maintenance:interim-vs-permanent -> maintenance:bnss-144-leaf` L15273, custody edges, protection edges) so every routing edge's `condition`, `reason_codes`, and `rule_id` metadata match the live Stage 2 registry (preserving the `83 / 121 / 157` topology invariants unless tests specify otherwise).
  2. Regenerate `graph/laya-crpc-bns-section-decision-tree-v4.4.json` cleanly via `build_graph_v44.py` and verify `--check-only` exits `0`.
  3. Export a Python-generated JSON trace snapshot (running real `extract_grounded_v7` + `assess_turn` + `rule_trace` + raw `TextSpan` char offsets on curated demo flows including the exact `"I want protection right now"` / `"an order to stop the threats"` flow, standalone `bnss-144`, custody clarification, lockout `pwdva-17/18/19`, Stridhan `bns-316`, SMA `sma-28`) and update `work/build-laya-graph-visual.mjs` to consume real trace spans & live rule IDs rather than hardcoded synthetic JS facts; rebuild `outputs/laya-graph-explainer.html` (`< 1,000,000` bytes).
  4. Add a parity test asserting character offsets `[start:end]` match exact source substrings and trace `rule_id`s match the visual JSON.
- **Verification:**
  ```powershell
  $PY scripts/build_graph_v44.py --check-only
  node C:\Users\LOQ\Documents\Codex\2026-11-27\analyzed-skill-md-l1-375-titled\work\build-laya-graph-visual.mjs `
       graph\laya-crpc-bns-section-decision-tree-v4.4.json `
       C:\Users\LOQ\Documents\Codex\2026-11-27\analyzed-skill-md-l1-375-titled\outputs\laya-graph-explainer.html
  ```
  - **Acceptance:** Byte-identical `v4.4.json` `--check-only` pass, explainer HTML compiles cleanly under 1 MB with verified offset playback and live rule IDs.

### Task 6 — Audit Frozen `16q` / `Brutal` Ceiling & Independent Oracle Contract
- **Target Files:** `tests/chat_backtest.py`, `scripts/v72_oracle_independent.py` (verify behavior; do NOT alter frozen gold)
- **Action Items:**
  1. Generate a clear decomposition on `16q` and `brutal` (`EN_detected` n=214 vs KN n=16):
     - Separate Turn-1 core & delivered vs Turn-2 confirmed (`hma_applicable=True`).
     - Quantify exact misses attributable strictly to `v4.3/v4.4` legal gates (`pwdva-20`, `pwdva-18`, `bnss-144` double-recovery, `bns-316` `demand_made`) vs genuine EN runtime misses.
     - Present explicit decision point if user wishes lawyer adjudication on `pwdva-20` s.12 gate using `docs/dev-cases-180-protocol.md` (since reverting a statutory gate without legal sign-off would violate correctness).
  2. Confirm `scripts/v72_oracle_independent.py` remains cleanly gated on real human annotations (`dev180.jsonl`).

### Task 7 — Full Release Verification & Final Scorecard
- **Commands to Run After Final Edit (All Must Be Re-Run Fresh):**
  ```powershell
  $PY scripts/check_graph_contract.py
  $PY scripts/build_graph_v44.py --check-only
  $PY -m unittest discover -s tests -p "test_*.py" -q
  $PY -m tests.full_accuracy_suite --mode evidence --device cpu
  $PY -m tests.chat_backtest --mode evidence --trace-out results/chat_trace_final_evidence.json > results/chat_backtest_final_evidence.json
  $PY -m tests.chat_backtest --mode auto --trace-out results/chat_trace_final_auto.json > results/chat_backtest_final_auto.json
  ```
  *(Plus Turn-2 `--measure-turn2` report & `node` visual build check.)*

---

## 5. Immediate Handover Checklist (For Next Agent Picking Up)

1. **Read First (in this exact order):**
   - This file (`plan.md`)
   - `tests/test_v7_rules.py` lines `493-592` (`test_english_conflicts_procedure_incidental_and_kaanoon_guards`)
   - `src/laya_v7_evidence.py` lines `196-318`, `706-766`, `1153-1275`, `1326-1460`, `1687-1895`
2. **Remember Current Dirty State:**
   - Do **not** discard uncommitted Phase 1–3 edits (`chat_backtest.py`, `laya_v7_graph.py`, `laya_v7_classifier.py`, `laya_chat_api.py`, `laya_v7_evidence.py`, `tests/`).
   - `src/laya_v7_evidence.py` already has regex additions for Task 1 at `L196-306`, and `tests/test_v7_rules.py:493-592` has the failing Task 1 test ready. Start immediately at **Task 1 Step 1**!
3. **Target Success Criteria (>75% English Reality Check):**
   - **English `validation` (n=235):** Target `>= 93%` Stage 2 core (up from 88.1%), `>= 78%` Turn-1 chat exact (75.3% baseline; `>= 90%` Turn-2 confirmed delivered excluding the 4 safety label-drift cases).
   - **English `kaanoon` (n=28):** Target `>= 82%` Stage 2 core (up from 60.7%), `>= 78%` Turn-2 confirmed delivered (Turn-1 remains below 75% strictly because 5 genuine HMA cases legitimately require Turn-1 clarification).
   - **English `16q` & `brutal` (`EN_detected`, n=214):** Report transparently! Turn-1 strict `v4.4` scores will remain `< 75%` against pre-`v4.3` frozen `v2` labels (`84` Brutal & `9` `16q` `routing_gated_out` deltas, plus `15` KN-script rows `B-203..B-217` tagged `lang="en"`), unless human legal review adjudicates loosening `pwdva-20` s.12 / updating `dev180` gold.
   - **Full Unit Suite & Contracts:** `0` unit test failures, `0` uncovered contract keys, byte-identical `v4.4.json`, `< 1 MB` live-trace HTML visualizer verified.

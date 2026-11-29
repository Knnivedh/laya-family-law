# v7.2 Integration Report — coordinator (2026-11-28)

Baseline: remote head `91769ce` (57 commits). Working copy: 7 lane
commits on top of it, plus this integration. **No push made.**
Remote head re-checked at the end of the integration: still
`91769ce` — it did not move during this work.

## 1. What was built

| Piece | File(s) | What it is |
|---|---|---|
| Merged route registry | `docs/v72_route_registry.json` (via `scripts/merge_v72_registry.py`) | 71 route entries from the 6 lane fragments. Dedupe: sma-23, sma-31, hma-13a owned by Lane 01 (Lane 04 duplicates dropped). Lane 03's 3× bnss-144 / 2× bns-316 aspects kept as separate entries. C3 fields validated on every entry (provision, official_source, effective_period, jurisdiction, factual_prerequisites, exclusions, forum_rule, review_status) — all present. 47 new Graph v4.2 records. |
| Integration aggregator | `src/laya_v72_integration.py` | Coordinator-owned. `evaluate_v72_routes()` runs the Lane 04/05/06 + §13A predicates and returns merged dispositions (RemedyDisposition objects), gap dispositions, kept_ids (prose-gated), staged ss.36–38, gated_out, SMA §31 forum. Plus the §10 legacy bridge, the Lane 03 order-detail helpers, and `hmga_companion_allowed()`. |
| Stage 2 wiring | `src/laya_v7_graph.py` (edited) | §1 post-chain double-recovery guard; §1b existing-order classification refinement; §2 replaced by the Lane 01 judicial-separation disposition (+ legacy bridge); §3 HMGA regime gate on the v3_bundled companion; §5b Lane 02 safety guards (denied-harm pwdva-18 suppression, former-household conditional downgrade, safety-guidance escalation flag); §7 new-routes merge; forum tables + Maintenance Tribunal court branch. |
| Graph v4.2 | `graph/laya-crpc-bns-section-decision-tree-v4.2.json` (via `scripts/build_graph_v42.py`) | v4.1 + 47 section records + 47 leaves + 6 choice nodes + 53 edges = **83 sections / 121 nodes / 157 edges**. All 53 new nodes reachable from the root. hma-13a has NO record/leaf (deferred: no prose template). v4.json and v4.1.json untouched. |
| Integration tests | `tests/test_v72_integration.py` (15 tests) | Prose gate, §10 bridge, §13A conditional-only, double-recovery guard (on/off), §1b refinement (on/off), denied-harm suppression, safety-guidance escalation, pwdva routes, gap no-HMA invariant, children routes never kept, issue-set normalisation. |
| Test update | `tests/test_v7_rules.py` (one test) | The v3_bundled custody assertion updated for the HMGA regime gate (see §3). |
| Manifest fix | `data/synthetic_v7_1_balanced/manifest.json` | SHAs regenerated from disk (Lane 07 finding). Row counts and seed unchanged (8084 / 498 / 7002, seed 7102). |

Frozen files: **none touched** (graph v2/v3, ground-truth-v2,
brutal-bank-v1-frozen, test_graph_v4.py, test_prose_renderer_v2.py,
filed results, test-bank/sealed/). `git status` confirms only
`src/laya_v7_graph.py`, `tests/test_v7_rules.py` and the manifest were
modified; everything else is new files.

## 2. Verification — BEFORE vs AFTER (same commands, CPU, this VM)

BEFORE = lanes merged, no wiring. AFTER = integration wired.
Commands: `python3 tests/recall_eval.py --suite synthetic`
(frozen-500), `--suite synthetic --validation-path
data/synthetic_v7_1_balanced/grouped_dev.jsonl`,
`--suite kaanoon`, and
`PYTHONPATH=. python3 tests/v7_backtest.py --suite both --mode evidence --device cpu`.

| Suite | BEFORE | AFTER | Delta |
|---|---|---|---|
| Unit suite (`python3 -m unittest discover -s tests`) | 447 OK | **462 OK** (447 + 15 new) | +15, 0 failures |
| Frozen SHA (test_graph_v4.py) | PASS 7/7 | PASS 7/7 | — |
| Prose v2 (test_prose_renderer_v2.py) | PASS 246 | PASS 246 | — |
| Frozen-500 evidence | 258/500 (51.6%) | 258/500 (51.6%) | 0 |
| Grouped_dev evidence | 307/498 (61.7%) | 307/498 (61.7%) | 0 |
| Kaanoon-28 evidence | 14/28 (50.0%) | 14/28 (50.0%) | 0 |
| 16-Q evidence | 14/16, micro-F1 0.9808, court 13/16, esc_kinds_strict 10/16, rating **7.6**, fb 3 | 14/16, micro-F1 0.9808, court 13/16, esc_kinds_strict 10/16, rating **5.6**, fb 7 | exact/F1/court/esc unchanged; **rating −2.0, fb +4** |
| Brutal-230 rule-based evidence | 215/230, micro-F1 0.9651, court 215/230, silent 15, esc_kinds_strict 153, fb 59, rating 0.0 | 215/230, micro-F1 0.9651, court 215/230, silent 15, esc_kinds_strict **152**, fb **96**, rating 0.0 | exact/F1/court/silent unchanged; **esc_kinds −1, fb +37** |

**Drift vs filed numbers (pre-existing, not caused by this
integration).** The filed rule-based numbers (Colab backtest,
`results/laya_v71_backtest_rule_based.json`) are frozen-500 261/500
and Brutal 210/230. Recomputed at head `91769ce` BEFORE this
integration they are already 258/500 and 215/230. Cause: the user's
commits between `3bb114e` and `91769ce` touched the scoring path
(`fee3c23` changed `src/laya_v7_evidence.py` 228 lines and
`src/laya_v7_graph.py` 31 lines; `2488d84` changed
`tests/v7_backtest.py`). Cite the recomputed numbers (258/500,
215/230), not the filed ones, for this head.

### 2a. The two AFTER deltas, attributed

**16-Q rating 7.6 → 5.6 and brutal Fb 59 → 96 — one cause:
`pwdva-21`.** Lane 05's `pwdva_section_21` returns conditional
(`pwdva_s21_no_pending_application`) on any custody case with a minor
child and no pending PWDVA application. The merged disposition enters
`candidates_before_gate`, and its reason contains `no_pending`, which
is a `STATUTORY_GATE_REASON_SUBSTRING` in `compute_fb` — so it counts
as Fb. Attribution run (`/tmp/v72_fb_attr.py`, the backtest's own
`compute_fb`): 16-Q Fb 7 = pwdva-21 ×4 + hma-26 ×3 (hma-26 is
pre-existing); brutal Fb 96 = hma-26 ×44 (pre-existing) + pwdva-21
×37 + hma-27 ×8 + bnss-144-3 ×3 + pwdva-20 ×2 + pwdva-18 ×1 +
bnss-146 ×1. The +4 / +37 are exactly the pwdva-21 counts. This is
the same pattern as hma-26 (conditional on no pending proceeding,
already counted as Fb) — the metric is working as designed on a new
gated route, not a wiring bug. Exact, micro-F1, court and escalation
counts are unchanged; only the Fb-derived rating moves. Follow-up
for the parent: whether the Fb metric should count new conditional
routes this way is a metric-design question, not a code fix — the
lane's conditional design is deliberate and its tests pin it.

**Brutal esc_kinds_strict 153 → 152 (−1) — B-189.** The Lane 02
safety guidance fires a `safety` escalation on a residence case
(pwdva-17/19 kept, no pwdva-18) where the GT expects no safety kind.
That is the lane's intended independent-safety-escalation behaviour;
the GT disagrees on this one item. Verified by running the same
attribution against the pre-integration code (git stash): B-148's
safety mismatch is pre-existing; B-189 is the only new one. Exact,
micro-F1, court and silent are unchanged.

## 3. Coordinator decisions (with reasons)

1. **PROSE GATE (hard).** A new section id enters `kept_ids` only if
   it is in `laya_prose_v2.KNOWN_SECTIONS`. No new v7.2 section has a
   prose template, so every new route lands as a disposition +
   gated_out entry, never as a kept section. This keeps the prose
   renderer's invalid-record handoff unreachable. When a template
   lands for a section, the gate opens for that section only.
2. **§10 LEGACY BRIDGE (option b).** The Lane 01 disposition requires
   `governing_act_confirmed`; Stage 1 does not emit that key yet. A
   supported `judicial_separation_act` counts as confirmation for
   legacy cases — the same evidence the old §2 block used; only the
   fact key is new. Remove the bridge once Stage 1 emits the key.
   (The bridge reads the Act via `fact_value`, not `proved_true`,
   because the Act is an enum string `"hma"`/`"sma"` and
   `proved_true` returns False for it.)
3. **HMGA COMPANION GATE — regime-only, NOT the strict version.**
   First wired strict (block unless the gated predicate is eligible):
   measured 16-Q 14→11 and Kaanoon 14→10 — the gate removed
   GT-correct `hmga-1956-s6` from custody items (K0, H2, H5) solely
   because Stage 1 emits no `governing_regime` / `hmga_applicable` /
   `minor_child` / `child_age_band` facts. That is a missing-evidence
   penalty, not a legal correction. Rewired to the regime gate:
   block ONLY when HMGA is affirmatively inapplicable (denied, or a
   non-Hindu governing regime — never by analogy). Unknown
   applicability keeps the legacy companion. The strict version is a
   follow-up once Stage 1 emits the regime keys. The gate still has
   teeth (a Muslim-regime custody case loses the companion — pinned
   by the updated test). The full s.6 disposition is still recorded
   in `result["v72"]["dispositions"]`.
4. **MERGE POLLUTION FIX.** The first wiring merged ALL v72
   dispositions into Stage 2's dispositions map, including
   needs_fact/inapplicable records for sections never asked. Those
   polluted `candidates_before_gate` and inflated Fb (first AFTER run:
   16-Q 11/16 was the hmga gate, but Fb also spiked from merge
   pollution). Now only eligible/conditional dispositions enter the
   main map; needs_fact/inapplicable records stay in
   `result["v72"]["dispositions"]` (still measurable, not in Fb).
5. **§2 Fb hygiene.** The §2 gated_out note is added only when the
   judicial-separation issue was actually wanted (in play); a stray
   Act fact with no request records the disposition but no note.
   The placeholder note (`judicial separation (v72): ...`) is phrased
   so its head has no section-like token and never parses as a gated
   section.
6. **§5 SAFETY — suppression replaces, never pops.** A suppressed
   pwdva-18 keeps its Lane 02 inapplicable disposition in the map
   (so the gate catch stays measurable in Fb) instead of being
   deleted. The actor gate (male claimant) needed no new suppression:
   the old §5 block already marks pwdva-18 inapplicable there.
7. **DATES — guarded, not unconditional.** The double-recovery guard
   and the §1b classification run ONLY when Stage 1 supplied
   `existing_orders` details. The full `assess_dates` assessment is
   NOT wired: its fact keys do not exist in Stage 1, and
   `route_date_gaps` emits a needs_fact bnss-144 disposition whenever
   ANY date fact is missing — which would spam every case that has no
   date facts at all. The guard is applied post-§1 (covers every
   §1 bnss-144 route, not just the existing_order branch).
8. **§1b refinement.** When an order classification exists, the
   bnss-144-3/146 dispositions take its status/reason (conditional
   for a BNSS order, needs_fact for an unverified legacy CrPC order,
   inapplicable for another statute's order). Otherwise the legacy
   conditional + missing-statute-fact stands.
9. **GRAPH v4.2 attachment.** New leaves attach through 6 new choice
   nodes under the existing parents (root matrimonial / regime-gaps,
   residence, post-order-enforcement, custody). Existing parents with
   empty options lists keep edges-only (their own convention); the
   new choice nodes carry options like the root. Forum/gate/gap-
   handoff registry entries get no record/leaf. `hma-19`, `fca-7`,
   `sma-31` are forum rules (registry only, no leaf). `sma-29` is a
   gate inside `sma_27_divorce` (registry only). The 5 Lane 06
   non-section route ids are gap-handoffs (registry only).
10. **COURT SETS.** Only unambiguous additions: PWDVA §§12/21/23/26/27
    + bnss-147 → Magistrate; MWPSC §§4/5/9/12 → new
    `TRIBUNAL_SECTIONS` + a `court_for_v7` branch (inert until an
    mwpsc id is kept). SMA/HMA-nullity/GWA/HAMA sections are NOT in
    the court sets — their forum is District Court and `court_for_v7`
    has no District Court bucket (follow-up). Their forums live in
    `SECTION_FORUM_AUTHORITY` from the lane/registry data.

## 4. Per-slice acceptance table (roadmap §1/§2/§3)

Status key: **done** (implemented + verified on CPU) · **partial**
(implemented, gated/blocked in part) · **blocked-on-GPU** ·
**blocked-on-human-legal-review** · **blocked-on-extractor**
(Stage 1 fact keys do not exist yet).

### §1 — Correct the high-impact assumptions

| Item | Status | Evidence / blocker |
|---|---|---|
| Governing Act typed unknown/conflict; SMA never → HMA prompt | done | Lane 01 module + §2 wiring; 67 lane tests + integration tests pass |
| HMA §10 confirmation gate + §19 forum | partial | Wired with the legacy bridge (decision 2); full gate needs Stage 1 `governing_act_confirmed` — blocked-on-extractor |
| HMA §13A conditional-only | done | Never eligible, never kept; recorded in dispositions |
| Safety / DV / ordinary maintenance separated | done | Lane 02 module + §5b wiring; denied-harm suppression + former-household conditional + independent safety escalation verified by tests |
| Denied/historical/alleged/likely harm paired tests | done | Lane 02 tests (35) + integration tests |
| Economic abuse / former relationships / third-party reporting | partial | Predicates exist and are tested; former-household conditional fires only on the new `shared_household_former` fact — blocked-on-extractor for live cases |
| Effective dates + 1 Jul 2024 boundary | partial | Lane 03 module tested; savings routing NOT wired into Stage 2 (fact keys absent) — blocked-on-extractor |
| No implied double recovery | partial | Guard wired post-§1, fires only on `existing_orders` details — blocked-on-extractor for live cases |
| BNSS §531 / BNS §358 kept separate | partial | Lane 03 separates them in `assess_dates`; the 91769ce chat-API note that conflates them is NOT yet split (Lane 03 supplied a typed replacement — not applied here, it is a chat-API edit) |

### §2 — Expand by verified route

| Item | Status | Evidence / blocker |
|---|---|---|
| SMA §§22–25, 27–28, 27A, 31 + HMA §§11–12 | partial | Predicates wired; dispositions recorded; **never in kept_ids** (no prose templates) — blocked-on-human-legal-review + prose |
| SMA §§36–38 staged | done | Recorded as `staged_dispositions`, never kept (Lane 04 design) |
| HMA §10 / SMA §23 (judicial separation) | done | Wired as the §2 replacement (bridge); eligible when confirmed; graph v4.2 records + leaves exist |
| Children: GWA §§7/9/12/17, HMGA §§6/13, PWDVA §§21/23, HAMA §§18–22, MWPSC §§4/5/9/12 | partial | Predicates wired; dispositions recorded; never kept (no prose) — blocked-on-human-legal-review + prose; HMGA companion gated on regime only (decision 3) |
| Regime gaps (Muslim, Divorce Act, Parsi, Foreign Marriage) | partial | Gap/handoff routes wired; no HMA by analogy (invariant tested); never kept — blocked-on-human-legal-review |
| Adoption (HAMA + JJ/CARA separately) | partial | Routes wired as gap/handoffs; no disposition — blocked-on-human-legal-review |
| Succession by governing law | partial | Routes wired as gap/handoffs — blocked-on-human-legal-review |
| Child-marriage safety checks | partial | `check_child_marriage` wired; safety disposition recorded — blocked-on-human-legal-review |
| RBD §§13/15 distinct paths | partial | Routes wired as gap/handoffs — blocked-on-human-legal-review |
| Graph v4.2 records for all new routes | done | 47 records + 47 leaves + 6 choice nodes + 53 edges; all reachable; all unreviewed |

### §3 — Measure generalisation and legal correctness separately

| Item | Status | Evidence / blocker |
|---|---|---|
| Grouped splits by scenario family | done | Builder + tests (Lane 07); grouped_dev recomputed 307/498, unchanged by the integration |
| Frozen split left as regression fixture | done | Never re-tuned; frozen SHA intact; frozen-500 258/500 unchanged |
| Kaanoon limits documented | done | Lane 07 doc §3; Kaanoon 14/28 unchanged; never re-labelled |
| Four-way graph oracle (GG/PP/GP/PG) | blocked-on-human-legal-review | Runner exists (`scripts/v72_oracle_independent.py`); **no independent gold labels exist** — oracle cannot run |
| Per-slice release claims | partial | Table in `docs/v72_release_claims.md` §4 extended below; safety/legal columns still unmeasured — blocked-on-human-legal-review |
| Sealed Fresh-20 / Kannada-8 re-run | blocked-on-GPU | Sealed sets never opened; pre-sealed gate (300-item holdout, ≥80%/language) not passed; needs the Colab training run |
| 70% unseen target | **not reached** | Unseen: frozen-500 51.6%, Kaanoon 50.0%, sealed 35%/50% (last measured). The v7.2 work does not change these; the classifier training (70-percent-plan.md) is the path. Do not claim 70%. |

### Release-claims extension (post-integration, CPU, this VM)

| Slice | Exact (n) | Change vs pre-integration | Status |
|---|---|---|---|
| Frozen-500 evidence | 258/500 (51.6%) | 0 | regression fixture only |
| Grouped_dev evidence | 307/498 (61.7%) | 0 | not releasable (kn/kn_roman low, safety columns unmeasured) |
| Kaanoon-28 evidence | 14/28 (50.0%) | 0 | not releasable (router-agreement only, en-only, n=28) |
| 16-Q evidence | 14/16, rating 5.6 (was 7.6) | exact 0; rating −2.0 from Fb +4 (pwdva-21 gate) | not releasable (Fb/rating moved by new gated-route coverage; see §2a) |
| Brutal-230 rule-based evidence | 215/230, rating 0.0 | exact 0; esc_kinds −1 (B-189 safety guidance); Fb +37 (pwdva-21) | probe bank only |
| New v7.2 routes | 0 authored examples | — | blocked-on-human-legal-review (separately authored examples required per route, never re-labelled Kaanoon) |
| Independent dev gold | no gold exists | — | blocked-on-human-legal-review |

## 5. What still needs work (not done here)

- **Extractor fact keys (blocked-on-extractor, ~100+ across lanes).**
  The single biggest blocker: without them the new predicates return
  needs_fact. L01 ~15, L02 ~17, L03 ~10, L04 ~60, L05 40, L06 25+.
  Priority keys: `governing_act_confirmed`, `governing_regime`,
  `hmga_applicable`, `existing_orders` (+ `new_route_same_claimant` /
  periods), `shared_household_former`, `domestic_relationship_former`,
  `pwdva_application_pending`, `harm_*`, `minor_child`,
  `child_age_band`, `natural_guardian_claim`, `temporary_custody_asked`.
- **Prose templates for all 47 new section ids** (Lane 09's
  domain). Until they exist, no new route can be kept — by design.
- **Human legal review of all 71 routes** (review_status is
  unreviewed on every entry; two Lane 04/05 items have India Code
  text verified but still need review). No route is releasable.
- **GPU work (blocked-on-GPU):** classifier training (70-percent
  plan), backbone smoke, sealed re-runs, grouped OOF thresholds.
  The parent's Colab training run started 28 Nov ~19:12 IST — do not
  duplicate; check with the parent for its results.
- **Colab/Kaggle choice:** Colab is the standing choice; Kaggle is a
  fallback probe only. The user has not changed this.
- **District Court bucket in `court_for_v7`** (for SMA/GWA/HAMA
  sections) + splitting the 91769ce §531/§358 chat-API note.
- **Strict HMGA gate** (unknown → block) once Stage 1 emits the
  regime keys.
- **Fb metric review:** new conditional routes (pwdva-21) move the
  16-Q rating via Fb; whether that is the desired behaviour is a
  metric-design question for the parent.
- **The 300-item human holdout** (100/language, ≥80% per language)
  is not built; the pre-sealed gate is not passed; sealed sets stay
  sealed.

## 6. Files changed in this integration (local only, no push)

- Modified: `src/laya_v7_graph.py`, `tests/test_v7_rules.py`,
  `data/synthetic_v7_1_balanced/manifest.json` (SHAs only).
- New: `src/laya_v72_integration.py`,
  `tests/test_v72_integration.py`, `docs/v72_route_registry.json`,
  `scripts/merge_v72_registry.py`, `scripts/build_graph_v42.py`,
  `graph/laya-crpc-bns-section-decision-tree-v4.2.json`,
  `docs/v72_integration_report.md` (this file), `docs/v72_status.md`
  (updated), `docs/v72_swarm_state.md` (coordinator state).
- Lane commits (already in local history, not pushed):
  da541f4, ca745a9, 30d8da3, 5d434b0, d7e8f78, 63db834, 11b2ed8.

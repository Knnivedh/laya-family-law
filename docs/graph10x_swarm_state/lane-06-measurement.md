# Lane 06 — MEASUREMENT (graph-10x swarm)

- **Status:** DONE 2026-11-28 ~20:35 IST (this VM, CPU-only, no torch).
- **Branch:** `graph-10x`, commit `32f4ffa` at start. Remote head checked at
  end: still `91769ce` (no rebase/merge done, nothing pushed).
- **Full write-up:** `docs/graph10x_measurement.md` (grouping rule, oracle
  results, Kaanoon correctness-vs-agreement design, recomputed baselines
  with attribution).

## 1. Grouped v2 split (NEW — frozen split untouched)

- Files: `data/synthetic_v7_1_grouped_v2/grouped_train.jsonl` (7,470 rows,
  324 families), `grouped_dev.jsonl` (530 rows, 35 families),
  `manifest.json`. Builder: `scripts/graph10x_grouped_split.py`.
- Pool: all 8,000 frozen-corpus rows. Frozen files read-only; validation
  SHA still `7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e`
  (matches `data/synthetic_v7_1/manifest.json`).
- Grouping rule: family = (sorted canonical block names, full label tuple
  (issues, facts, enums)); canonical block strips leading `kn_` and
  trailing `_colloq`; exact-normalised-text duplicates unioned. 359
  families (largest 91, median 22); 358/359 span >1 language.
- Individual-block linking measured and REJECTED: collapses the pool to
  93 components with a 3,514-row giant (would make dev exclude the most
  common scenarios). The earlier grouped dev (498) used that rule.
- Leakage check: shared family keys **0**, shared normalised texts **0**,
  shared ids **0**. Diagnostics: 33/37 dev canonical blocks also in
  train; 428/530 dev rows share a word 8-gram with train; max TF cosine
  dev-vs-train **0.9772** (SYN-TR-6882 / SYN-TR-6980), median of per-dev
  max 0.8485 — template wording recurs across families by design.
- Dev covers all 11 requested issues, all 3 languages, all 12 clusters.
  Overlap: 30/530 dev rows were in the frozen validation file; 6/530
  were in the old grouped dev (nearly disjoint item sets).

## 2. Graph-oracle gate (A2)

- Script: `scripts/graph10x_oracle.py`; tests:
  `tests/test_graph10x_oracle.py` (20 tests OK).
- 16-Q GG-degraded: **9/16 (56.2%)**, micro-P 1.0 / R 0.698, 0 extra
  sections. Same 7 misses as the A2 audit (custody triple ×4, pwdva-18
  ×2, births-deaths-act-1969 ×1) — all missing-input artefacts, a lower
  bound, not the ceiling.
- 16-Q PP-evidence: **14/16 (87.5%)**, micro-F1 0.9808.
- Brutal-230 GG: **NOT MEASURED — blocked** (bank has no gold
  issues/facts/enums; inventing labels would be tautological).
- Brutal-230 PP-evidence: **215/230 (93.5%)**, micro-P 1.0 / R 0.933;
  C1–C12, C14 all 100%, **C13 1/16**; all 15 misses missing-only.
- Kaanoon GG check: **28/28 — TAUTOLOGY-CHECK, not a score** (proves
  harness wiring + that Kaanoon expected_sections are graph-derived).
- Full GG oracle still blocked everywhere: no independent gold file
  (issues + full facts + enums + expected_sections) exists. Script is
  ready (`--gold <file> --gold-provenance independent`).

## 3. Kaanoon correctness vs agreement

- 14/28 is **agreement with the current router**, not correctness
  (expected_sections are graph-derived by construction).
- Measured without new labels: GG tautology check 28/28 (above);
  annotation-notes mining — 8/28 notes mention a section outside
  expected_sections, all 8 as contrastive explanations of why it does
  NOT fire (0 assert an extra section should apply); 3 annotator-flagged
  graph gaps among the 7 empty-expected items (E10 male child-only,
  E16 HMA s.10 judicial separation — no route, E19 male eviction asker)
  + E01 standing nuance + E08 interim-in-DV approximation.
- Correctness design (not yet run): independent re-annotation of the 28
  Kaanoon items from statute text, 2 annotators + adjudicator,
  per-section statutory reasons, NEW file, scored by GG. Full design in
  `docs/graph10x_measurement.md` §3.

## 4. Recomputed baselines (32f4ffa, CPU, evidence mode)

| Suite | Recomputed | vs shared-state baseline |
|---|---|---|
| Frozen-500 evidence | 258/500 (51.6%), P/R/F1 0.886/0.466/0.611, silent 212 | Identical |
| Grouped v2 dev (NEW) | **303/530 (57.2%)**, P/R/F1 0.923/0.525/0.669, silent 200, Wilson CI [52.9, 61.3] | New number |
| Old grouped dev | 307/498 (61.7%) | Identical |
| Kaanoon-28 | 14/28 (50.0%); eviction 0/3, restitution 1/4 | Identical |
| 16-Q | 14/16, F1 0.9808, court 13/16, esc_bool 16/16 | Identical |
| Brutal-230 | 215/230, F1 0.9651, court 215/230, esc_bool 214/230, C13 1/16 | Identical |

Attribution of the only delta (258/500 → 303/530, +5.6pp): **item
composition, not leakage removal and not a system change.** Same commit,
same harness, same mode; dev sets nearly disjoint; per-cluster swings
(hn_f 82/82 vs 39/47; hn_g 0/12 vs 9/18) show family-level variance
dominating; CIs overlap. No leakage effect can be isolated from
composition with one 35-family draw. The 418/498 grouped_dev claim was
not reproduced and is not repeated as verified anywhere in this lane.

Cross-suite pattern: micro-precision 1.0 everywhere — the evidence
pipeline under-predicts (recall-limited), never over-predicts. Largest
measured recall gap is Kannada: frozen-500 kn 30/153 (19.6%), kn_roman
22/112 (19.6%) vs en 206/235 (87.7%); Brutal C13 1/16.

## 8. Post-commit re-check (2026-11-28 ~20:45 IST, HEAD `6bd2e04`)

With other lanes' UNCOMMITTED src edits present, numbers moved:
frozen-500 258 → **267/500**, grouped-v2 dev 303 → **309/530**, Brutal
PP 215 → **208/230**, 16-Q unchanged (GG 9/16, PP 14/16). Isolated in a
worktree: at committed HEAD `065f6fd` (Lane 01) the numbers are still
258/500 and 215/230, so Lane 01's committed change moved nothing — the
movement is other lanes' uncommitted in-flight graph edits
(`src/laya_v7_graph.py` +281 lines, `src/laya_v7_schema.py` +93 lines
at check time). One transient failure of this lane's own suite occurred
in a single run during that window (20/20 on immediate re-run, and
20/20 again afterwards) — consistent with a concurrent mid-edit import
of the graph module, not a defect in this lane's tests. Coordinator:
re-run baselines after each lane merge.

## 5. Files changed (this lane only)

- `scripts/graph10x_grouped_split.py` (new)
- `scripts/graph10x_oracle.py` (new)
- `tests/test_graph10x_oracle.py` (new, 20 tests)
- `data/synthetic_v7_1_grouped_v2/grouped_train.jsonl` (new)
- `data/synthetic_v7_1_grouped_v2/grouped_dev.jsonl` (new)
- `data/synthetic_v7_1_grouped_v2/manifest.json` (new)
- `docs/graph10x_measurement.md` (new)
- `docs/graph10x_swarm_state/lane-06-measurement.md` (new, this file)

Nothing else touched. Frozen files verified intact (validation SHA
above; `python3 -m tests.test_graph_v4` 7/7 — see §6). No push made.

## 6. Test results

- New tests: `python3 -m unittest tests.test_graph10x_oracle` — **20/20 OK**.
- Full unit suite: `python3 -m unittest discover -s tests -p "test_*.py"` —
  **488/492 pass at final re-run; 4 failures, ALL from other lanes'
  in-flight changes, none from this lane.** The failures at final check:
  `test_laya_chat...test_pre_july_2024_savings_and_rbd_subroute_metadata`
  (expects "BNSS s.531", gets BNS s.358 savings text),
  `test_v72_integration...test_prose_gate_sma_divorce_recorded_never_kept`
  (`sma-27` unexpectedly in kept_ids), and two
  `test_prose_kn_mutants` failures (Lane 04 prose area). The first two
  were verified PASSING on a pristine worktree at `32f4ffa`
  (2026-11-28 ~20:40 IST); the count moved 2 → 4 between re-runs while
  other lanes kept editing (`src/laya_v72_safety.py`,
  `src/laya_v72_dates.py`, `src/laya_chat_api.py`, `src/laya_prose_v2.py`,
  `src/laya_prose_kn.py`, `src/laya_v72_integration.py` all modified by
  others at commit time). This lane touches no `src/` file and no
  existing test; its own 20 tests pass inside every full run.
- Frozen check: `python3 -m tests.test_graph_v4` — **PASS: 34 sections /
  66 nodes / 99 edges, 0 dangling, 7/7 frozen SHAs intact.**

## 7. Still needs human labels / a GPU

- Human labels (blocking the oracle): independent gold Stage-1 inputs +
  expected sections for 16-Q re-annotation (16 items), Kaanoon
  re-annotation (28 items, design in §3 of the measurement doc), and/or
  Brutal bank (230 items).
- Human legal review: Kaanoon gaps E10/E16/E19 + nuances E01/E08.
- GPU: none needed for this lane; no neural runs done. Classifier-side
  PP numbers remain the classifier lane's / Colab work.
- Queued, not run: repeat grouped-v2 build at 2–3 more seeds to
  separate leakage effect from composition (spread across draws).

# v7.2 Implementation Swarm — Shared State

Coordinator: v7.2 swarm coordinator (subagent). Parent: main agent.
Working copy: `~/workspace/laya-v71-work`, synced to remote head `91769ce` (verified clean, 28 Nov ~19:07 IST).
Roadmap: `docs/family-law-coverage-roadmap.md` (user calls it the v7.2 roadmap; the file never says "v7.2" — treat it as the v7.2 scope).
Baseline: audited at commit `2488d84`; Graph v4.1, 36 records, 68 nodes, 104 edges; 16 emittable IDs; BNSS 144(3)/146 live in HTTP intake; HMA §10 missing at baseline.

## Cross-lane contracts (binding)

- **C1 — Disjoint file ownership.** Each lane owns ONLY its listed new files. No lane edits another lane's files or ANY existing file. If an existing file must change, record the exact change spec in the lane doc; the coordinator integrates.
- **C2 — Hard guardrails.** Never touch frozen files: `tests/test_graph_v4.py`, `tests/test_prose_renderer_v2.py`, graph v2/v3 JSONs, ground-truth-v2, `brutal-bank-v1-frozen.json`, filed results, anything under `test-bank/sealed/`. Never open sealed test-bank text. No GPU, no torch on this VM. No training runs, no neural runs, no faked scores. GPU steps are prepared as Colab-ready scripts and QUEUED, never run here. Do NOT push to GitHub — working copy only; the main agent verifies and pushes afterwards. The user and another agent are actively committing to this repo (3 commits 28 Nov 11:07–13:03 IST).
- **C3 — Route registry.** Every new route entry records: provision, official source, effective period, jurisdiction, factual prerequisites, exclusions, forum rule, review status. Each lane writes its own fragment at `docs/v72_swarm_state/routes-lane-0N.json`; the coordinator merges into `docs/v72_route_registry.json`.
- **C4 — Predicate contract (same as Stage 2).** Every predicate is pure: typed evidence in, disposition out. Never reads raw question strings, item IDs, dataset names, or ground-truth annotations.
- **C5 — Honest status only.** Labels: done / partial / blocked-on-GPU / blocked-on-human-legal-review. The fee3c23 commit message claims 227/230 Brutal and 418/498 grouped_dev — treat as UNVERIFIED claims; never repeat them as verified. Do not claim 70% or any target until a real run measures it.

## Lane table

| Lane | Scope (roadmap) | Owns (new files only) | Status |
|---|---|---|---|
| 01 governing | §1 Governing Act & forum; HMA §10 + §13A | `src/laya_v72_governing.py`, `tests/test_v72_governing.py`, `docs/v72_swarm_state/lane-01-governing.md`, `docs/v72_swarm_state/routes-lane-01.json` | pending |
| 02 safety | §1 Safety / DV / ordinary maintenance | `src/laya_v72_safety.py`, `tests/test_v72_safety.py`, `docs/v72_swarm_state/lane-02-safety.md`, `docs/v72_swarm_state/routes-lane-02.json` | pending |
| 03 dates | §1 Effective dates & overlapping orders | `src/laya_v72_dates.py`, `tests/test_v72_dates.py`, `docs/v72_swarm_state/lane-03-dates.md`, `docs/v72_swarm_state/routes-lane-03.json` | pending |
| 04 sma-hma | §2 Matrimonial relief (SMA + HMA nullity/alternate) | `src/laya_v72_sma_hma.py`, `tests/test_v72_sma_hma.py`, `docs/v72_swarm_state/lane-04-sma-hma.md`, `docs/v72_swarm_state/routes-lane-04.json` | pending |
| 05 children | §2 Children & financial support | `src/laya_v72_children.py`, `tests/test_v72_children.py`, `docs/v72_swarm_state/lane-05-children.md`, `docs/v72_swarm_state/routes-lane-05.json` | pending |
| 06 gaps | §2 Regime gaps + adoption/succession/child marriage | `src/laya_v72_gaps.py`, `tests/test_v72_gaps.py`, `docs/v72_swarm_state/lane-06-gaps.md`, `docs/v72_swarm_state/routes-lane-06.json` | pending |
| 07 measure | §3 Generalisation vs legal correctness | `scripts/v72_grouped_split.py`, `scripts/v72_oracle_independent.py`, `tests/test_v72_measurement.py`, `docs/v72_swarm_state/lane-07-measure.md`, `docs/v72_release_claims.md` | pending |

## Read-first (all lanes)

Before writing code, read: the roadmap, `src/laya_v7_graph.py`, `src/laya_v7_schema.py`, `src/laya_graph_engine.py`, and the tests/docs relevant to your lane. **Audit what already exists at head 91769ce before building it** — the other agent's commits (2488d84 chatbot API, fee3c23 MuRIL extractor, 91769ce statutory guards) already implemented parts (e.g. `JUDICIAL_SEPARATION_SECTIONS` in `laya_v7_graph.py`, `tests/test_hma_judicial_separation.py`, JJ §61 / RBD §13/15 guards). Do not duplicate; extend or record as already-done with a pointer.

## Coordinator integration (after lanes)

Wire new modules into Stage 2 via a single integration commit (import the v72 registry in `src/laya_v7_graph.py`), extend graph v4.1 → v4.2 with new records from the registry, run the full unit suite + frozen SHA checks + CPU rule-based backtests, write the per-slice acceptance table, and report. Colab is the compute platform; T4 was unavailable 28 Nov 18:13–18:18 IST ("No backend with GPU available", no reset time). Kaggle is undecided — do not pick it unilaterally. The 70% recall plan (`docs/70-percent-plan.md`) is the standing plan for the classifier — v7.2 work must stay consistent with it.

## Progress log

- 2026-11-28 ~19:08 IST: swarm launched; shared state created; 7 lanes spawned.

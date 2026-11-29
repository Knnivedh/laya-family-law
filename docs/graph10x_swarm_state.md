# Graph 10x Swarm — Shared State

Coordinator: graph-10x coordinator (subagent). Branch: `graph-10x` (from local HEAD 32f4ffa, v7.2 integration commit). Remote head at start: 91769ce. **Never push to GitHub — the main agent verifies and pushes.** Never touch `main`.

## Goal

Raise the LAYA decision graph (Graph v4.2: 83 sections / 121 nodes / 157 edges) from the user's 7/10 toward 10/10: every article/section meaning precise and verified, deeper and more accurate. Never claim 10/10 or 70% unseen accuracy until a real measurement supports it.

## Baselines at 32f4ffa (recomputed, CPU, this VM — the numbers every lane must not regress)

- Unit suite: **462 tests OK** (`python3 -m unittest discover -s tests -p "test_*.py"`)
- Frozen check: `python3 -m tests.test_graph_v4` — 34 sections / 66 nodes / 99 edges, 0 dangling, **7/7 frozen SHAs intact**
- Frozen-500 evidence: **258/500**
- grouped_dev: **307/498** (the 418/498 claim from commit fee3c23 is UNVERIFIED — never repeat it as verified)
- Kaanoon-28: **14/28**
- 16-Q: **14/16** (F1 0.9808, court 13/16)
- Brutal-230 rule-based: **215/230**

## Hard guardrails (all lanes)

- NEVER touch frozen files: graph v2/v3 JSONs, ground-truth-v2, brutal bank, sealed sets, `tests/test_graph_v4.py`, `tests/test_prose_renderer_v2.py`. NEVER open `test-bank/sealed/*.json` text beyond aggregates already logged.
- This VM has NO GPU and no torch. No neural runs, no training, no faked scores. GPU steps are prepared as Colab-ready scripts and QUEUED, not run.
- Do NOT invent statute text. Verify from India Code (indiacode.nic.in) where fetchable; flag anything unverifiable as UNVERIFIED.
- Do NOT claim any route is human-reviewed — every v7.2 route stays unreviewed until a human signs it.
- Every lane: tests stay green and frozen SHAs 7/7 intact after merge.
- Commit to `graph-10x` only, with a clear message (prefix `G10X-L0N:`). Write your own state file under `docs/graph10x_swarm_state/lane-0N-<name>.md`.
- Check the remote head is still 91769ce before finishing; if it moved, say so — do not rebase or merge it.

## Lane map

| Lane | Name | State file | Depends on |
|------|------|-----------|------------|
| 01 | FACT-KEYS | lane-01-fact-keys.md | — |
| 02 | DEAD-KEYS + WIRING | lane-02-dead-keys-wiring.md | — |
| 03 | STATUTORY MEANING | lane-03-statutory-meaning.md | — |
| 04 | PROSE | lane-04-prose.md | Lane 01 (fact keys for template gating) — read-only coordination, do not block on it |
| 05 | REVIEW PACK | lane-05-review-pack.md | — |
| 06 | MEASUREMENT | lane-06-measurement.md | — |
| 07 | DATES + SAFETY | lane-07-dates-safety.md | Lane 01 (assess_dates fact keys) — coordinate via shared state, do not block on it |

## Cross-lane coordination notes

- Lane 01 owns the fact-key registry: `docs/graph10x_fact_key_registry.json` (key → meaning, when it fires, statutory basis, verification status). Lanes 04 and 07 read it; if a key they need is missing, they list it as BLOCKED-ON-LANE-01 in their state file instead of inventing it.
- Lane 02 owns `src/laya_v7_graph.py` runtime loading and the PC-5 label-collision decision.
- Lane 03 owns statutory-meaning depth: `docs/graph10x_statutory_meaning.md` + amendments to graph v4.2 record `meaning`/`conditions` fields (graph v4.2 is NOT frozen; v4/v4.1 JSONs are untouched).
- Lane 06 owns the new grouped split and the graph-oracle gate; its baseline recomputation is the reference for the coordinator's before/after table.
- Merge order: lanes commit independently; coordinator merges in lane order 01→07, running the full unit suite + frozen check after each merge. A lane that breaks tests gets its merge held and the lane re-dispatched.

## Integration

- Coordinator merges all lanes, re-runs unit suite + frozen check + evidence-mode backtests (frozen-500, Kaanoon-28, 16-Q, Brutal-230 rule-based) before vs after, attributes every delta, and reports: branch + head, files changed, test/SHA results, before-vs-after numbers, what is still unreviewed / unverified / blocked on a human or a GPU, and the honest remaining gap to 10/10.
- **DONE 2026-11-28 ~20:20 IST.** All 7 lanes merged (11 lane commits). Coordinator verification: unit suite **545 OK** (baseline 462, +83 new tests, 0 failures); frozen check **7/7 SHAs intact**; v4.2 JSON verified 83/83 with `meaning` + `conditions`, counts 83/121/157. Backtests at HEAD: frozen-500 258/500, old grouped dev 307/498, grouped-v2 dev 303/530, Kaanoon-28 14/28, 16-Q 14/16, Brutal-230 215/230 — exact-match unchanged everywhere; only delta is esc_kinds_strict 152 → 153 (+1, B-189 fix, Lane 07). Merge fixes: registry gap (2 keys added, 179 → 181); frozen `run_validation()` count assert documented stale-by-design (file untouched). Full report: `docs/graph10x_integration_report.md`. Integration commit: G10X-INT (registry fix + state + tracker + report). **Nothing pushed.**

## Status

- 2026-11-28 ~20:00 IST: branch created, state file written, 7 lanes spawned.
- 2026-11-28 ~20:20 IST: all 7 lanes done; coordinator verification complete; integration commit made. Awaiting main-agent verification + push.

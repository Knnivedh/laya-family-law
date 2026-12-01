# LAYA Final Scorecard — 2026-11-30

**Commit:** `2aecaab` (+ uncommitted Phase 1–3 work in tree) · **Command interpreter:** `.laya_venv` Python · **All numbers measured fresh today, nothing estimated.**

## 1. Release verification (plan Task 7)

| Check | Result |
|---|---|
| `python -m unittest discover -s tests -p "test_*.py"` | **630 tests, OK (0 failures, 0 errors)** |
| `scripts/check_graph_contract.py` | **PASS — 100% graph input keys covered, 0 dead keys, valid rule registry (23 live Stage-2 rules, errors=0)** |
| `scripts/build_graph_v44.py --check-only` | **PASS — v4.4 JSON reproduced byte-for-byte (90 sections incl. v4.5 registry / 121 nodes / 157 edges)** |
| `tests/chat_backtest --mode evidence --measure-turn2` | 774 cases, 0 HTTP errors, 35 asked HMA applicability |
| `tests/chat_backtest --mode auto --measure-turn2` | 774 cases, 0 HTTP errors |
| `tests/full_accuracy_suite --mode evidence` | Fp=0 on every suite; chat HTTP 20 requests, 0 errors |
| Visualizer `outputs/laya-graph-explainer.html` | rebuilt from **live traces**, 174,838 bytes (< 1 MB) |

## 2. Benchmark scorecard — Turn-1 and Turn-2

### Evidence mode (zero-model, CPU — the safe rollback)

| Suite | n | Core exact | Turn-1 exact | Turn-1 + answer | Turn-2 delivered* |
|---|---:|---:|---:|---:|---:|
| validation | 500 | **301 (60.2%)** | 264 (52.8%) | 134 (26.8%) | 172/367 (46.9%) |
| kaanoon (real users) | 28 | **24 (85.7%)** | 15 (53.6%) | 6 (21.4%) | 16/19 (84.2%) |
| 16q | 16 | **7 (43.8%)** | 7 (43.8%) | 6 (37.5%) | 6/15 (40.0%) |
| brutal | 230 | **131 (57.0%)** | 96 (41.7%) | 78 (33.9%) | 113/212 (53.3%) |
| v8 dev (oracle on gold) | 617 | 331 (53.6%) | e2e 62 (10.0%) | — | micro-F1 gold 0.859 |

*Turn-2 = after the HMA-applicability clarification is answered "Yes".

### Auto mode (MuRIL hybrid — needs checkpoint; **not reproducible from the release**)

| Suite | n | Core exact | Turn-1 exact | Turn-1 + answer | Turn-2 delivered |
|---|---:|---:|---:|---:|---:|
| validation | 500 | **414 (82.8%)** | 344 (68.8%) | 223 (44.6%) | **283/367 (77.1%)** |
| kaanoon | 28 | **24 (85.7%)** | 15 (53.6%) | 6 (21.4%) | 16/19 (84.2%) |
| 16q | 16 | **7 (43.8%)** | 7 (43.8%) | 6 (37.5%) | 6/15 (40.0%) |
| brutal | 230 | **143 (62.2%)** | 108 (47.0%) | 90 (39.1%) | 125/212 (59.0%) |

Precision stays perfect everywhere (Fp = 0 forbidden-content hits on all suites).

## 3. What changed today (uncommitted, working tree)

- **Stage-1 English extractor**: protection-ask + explicit-denial wiring, raw-offset spans, indecision/conflict guards, procedure-phrase, incidentals, third-party continuations, minor-speaker custody guard — `brutal` `routing_ignored_fact` 3 → 0.
- **Hybrid HTTP `auto` fixed**: `_request_extractor_mode()` — auto now serves the resolved hybrid backend instead of silently forcing `classifier`.
- **Legacy checkpoint compat**: `_resolve_checkpoint_vocab` + neutral backfill lets the released 11/28/3 `model.pt` run on the current 12/64/7 heads.
- **Turn-2** HMA confirmation and non-HMA secular delivery measured end-to-end (`--measure-turn2`, 0 HTTP errors).

## 4. Honest limits (unchanged from the ledger)

- **Kannada `C13` / sealed KN** remain the recall gap (deprioritized per instruction; compatibility preserved).
- **Brutal/16q ceiling is legal-gate-driven, not extractor-driven** — full attribution in [`docs/gate-decomposition-final.md`](C:\Users\LOQ\.zcode\workspace\draft-23756edc-3fe4-452b-9444-a010c8cc34dc\laya-family-law\docs\gate-decomposition-final.md): brutal EN (n=214) = ok 95 + 84 gate-misses (pwdva-20 s.12 ×69, pwdva-18 ×8, bnss-144 double-recovery ×5, bns-316 demand ×3) + 35 HMA-clarification holds; 16q = 7 ok + 9 gated (7/1/0/2). All are stale v2 labels vs deliberate v4.3/v4.4 gates (`docs/label-drift-root-cause.md`); the only real defects are the KN slice (15 evidence / 3 auto extraction misses). **No gate may be silently reverted**; pwdva-20 s.12 goes to human legal review via `docs/dev-cases-180-protocol.md`.
- `mode="auto"` requires the trained checkpoint, which is **not in the GitHub release** (release = mmBERT Run #1, sha256-verified); evidence mode is the reproducible CPU baseline.
- 85% claim remains gated on the human-adjudicated `dev180` set + blind 300-case release gate.

## 5. Reproduce

```powershell
$env:PYTHONUTF8 = "1"
$PY = "…\.laya_venv\Scripts\python.exe"
$PY -m unittest discover -s tests -p "test_*.py" -q
$PY scripts/check_graph_contract.py
$PY scripts/build_graph_v44.py --check-only
$PY -m tests.full_accuracy_suite --mode evidence --device cpu
$PY -m tests.chat_backtest --mode evidence --measure-turn2 --json-out results/chat_backtest_task_final_evidence.json
$PY -m tests.chat_backtest --mode auto    --measure-turn2 --json-out results/chat_backtest_task_final_auto.clean.json
```
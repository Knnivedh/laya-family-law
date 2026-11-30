# Lane K — Kernel notebook + runbook — status

- **Lane:** K (kernel notebook adaptation + runbook + CLI commands)
- **Date:** 2026-11-29
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `b543919` (verified at build time; HEAD printed by the CPU-smoke validation run matched)
- **Status:** DONE (preparation only). No kernel pushed, no commit made, nothing pushed to Kaggle or GitHub. No accuracy number is claimed anywhere in this lane's files.

## Files written (only these)

| File | What it is |
|---|---|
| `notebooks/laya_v71_hardcore_train.ipynb` | Adapted kernel notebook, 23 cells (repo notebook had 21) |
| `notebooks/hardcore-kernel/laya_v71_hardcore_train.ipynb` | Identical copy for the push directory (`cmp` clean) |
| `notebooks/hardcore-kernel/kernel-metadata.json` | New kernel id `knnivedhbhat/laya-v71-hardcore-train`, private, GPU + internet on |
| `docs/hardcore/runbook.md` | Exact CLI runbook for the coordinator (§1 pre-push checklist → §6 sequence) |
| `docs/hardcore_swarm_state/lane-K.md` | This file |

No other files were touched. Other lanes' in-progress files were observed (modified `scripts/smoke_backbones.py`, `scripts/train_v71_classifier.py`, `src/laya_v7_classifier.py`; new `data/synthetic_v8/`, `scripts/ingest_v8.py`, `scripts/vram_smoke_v8.py`, `tests/test_v8_loader.py`) but not edited.

## Validation results

- **Notebook JSON:** valid — `python3 -c "import json; json.load(open(...))"` passes; 23 cells; `nbformat` 4.5, kernelspec python3.
- **Code cells:** all 18 code cells pass `ast.parse` (no syntax errors).
- **CPU smoke path executed:** cells 1, 2, 6, 7, 22 run in sequence with `CPU_SMOKE_TEST = True` on this VM. Frozen validation SHA matches (`7640d067…`, n=500). v8 files absent → `V8_READY=False`, v8 checks correctly deferred, no fallback to the v7.1 corpus. Integrated self-test + 16-Q spot check ran. Summary cell wrote `results/hardcore_run_summary.json` with every artifact honestly `NOT RUN`; that test artifact was deleted afterwards (`results/` restored).
- **Colab removal:** zero `/content/` paths, zero `Colab/T4` wording; clone target is `/kaggle/working/laya-family-law`; `CPU_SMOKE_TEST = False` is the default. "Colab" appears only in the header's route-supersession explanation.
- **Sealed refusal:** the notebook refuses any path containing `sealed` (case-insensitive) and any path under `test-bank/` except the plan's named readable reference `test-bank/brutal-bank-v1-frozen.json`, raising `SystemExit` (exit 2) — mirroring `tests/integrated_backtest.py::refuse_sealed` and `tests/recall_eval.py::FORBIDDEN_PATH_SUBSTRINGS`. Sealed filenames appear only as names inside the refusal message/markdown, never as paths to open. No sealed cell exists.
- **Kernel metadata:** parses; `id` `knnivedhbhat/laya-v71-hardcore-train`, `code_file` `laya_v71_hardcore_train.ipynb`, `enable_gpu` true, `enable_internet` true, `is_private` true.
- **Kernel copy:** `cmp` of the repo notebook vs the kernel-directory copy is clean (identical).
- **Runbook:** every command is exact and copy-runnable; no `<placeholder>` commands. The only angle-bracket text is prose (`<placeholder>` in the "no placeholders" sentence, `<command>` describing echoed shell lines, `<suite>` in a filename-pattern description) and the `<<'EOF'` heredoc marker, which is a real shell construct, not a placeholder.
- **GPU cells NOT executed:** no Kaggle push was made (per task) and this VM has no GPU. The VRAM / smoke / train / eval / calibration cells are adapted from verified `--help` output and the plan's commands, but have not run. The first GPU run is the submitted kernel itself.

## Adaptations made (repo notebook → hardcore notebook)

- Cell 0 rewritten: Kaggle T4 route (Colab-only rule superseded 2026-11-29), Phase 1 gates that must be green before pushing, sealed-never rule.
- Cell 1: `CPU_SMOKE_TEST = False` default; v8 paths (`data/synthetic_v8/train.jsonl`, `data/synthetic_v8/dev.jsonl`); frozen-500 kept as sanity reference only; sealed guards; `ORACLE_GOLD` / `SEALED_INDEX` empty-by-default (open/queued, not passed).
- Cell 2: clone to `/kaggle/working/laya-family-law`, checkout branch `graph-10x`, `EXPECTED_HEAD` check (empty by default → warning; runbook sets it in the kernel copy).
- Cells 6–7 (G0): frozen SHA + v8 presence/SHA/counts + `split_audit.json` (unfiled audit = STOP) + `--check-data-only` + leakage gate (readable refs; sealed via blind index only if supplied) + graph contract + clause supervision + oracle-if-supplied + self-test + 16-Q spot check. CPU mode defers v8 checks instead of failing.
- Cells 8–9: VRAM smoke, preferring Lane I's `scripts/vram_smoke_v8.py` when present (verified at write time: it exists and accepts `--backbone/--train-file/--max-seq-len/--json-out`, same as `vram_smoke.py`); probe backbone mmBERT-base.
- Cells 10–11: backbone smoke Part (a) → Part (b); winner picked in code by worst-language section-exact from `smoke_backbones_b.json` (keys verified in source: `part_b_smoke_f1.backbones[bb].worst_language_exact_rate`, `status: "RUN"`); <3pp gap → STOP inconclusive; dev-collapse guard (`n_smoke_dev`, `n_dev_signatures_held_out`); VRAM re-run on the winner if it differs from the probe.
- Cells 12–18: nested curve with runtime re-stepping (N ≥ 6,000 → 2k/4k/full; 3,500 ≤ N < 6,000 → 2k/3k/full; N < 3,500 → 2k/full); output dirs `models/v71-classifier-hardcore-{2k,mid,full}`; `BACKBONE` must be set by the smoke cell (training refuses otherwise); `focal_ce` challenger not run at every subset.
- Cells 15/17: eval cell after each step (dev + frozen sanity via the train script, then integrated backtest `--suite all`, argmax decode).
- Cell 19: OOF dump on TRAIN only + calibration (`--kappas 50,150,300 --max-passes 3`, full checkpoint only, before the G1 backtest); temperature scaling noted as internal/automatic (Lane 4 closed).
- Cell 20: full eval, per-suite G1–G4 first, then `--suite all` classifier + rule-based baseline + `recall_eval.py --suite kaanoon` cross-check. G1 reported as a sanity number, not gated (PG-3 recommended resolution).
- Cell 22: run summary → `results/hardcore_run_summary.json` + learning-curve table from `train_log.jsonl`; missing artifacts read NOT RUN.

## What I could NOT fully adapt (conditional items, not silent gaps)

1. **v8 train/dev filenames are assumed, not confirmed.** At write time `data/synthetic_v8/` contains `schema_v8.json`, samples, and build/validate scripts, but no `train.jsonl` / `dev.jsonl` / `split_audit.json`, and `scripts/ingest_v8.py` names no train/dev output files. The notebook defaults to `data/synthetic_v8/train.jsonl` / `data/synthetic_v8/dev.jsonl` and FAILS LOUDLY if they are absent (never falls back to v7.1). The coordinator must confirm the names against Lane E's manifest; the runbook §1a gives the exact edit point (two constants, cell 1 only).
2. **BACKBONE is unset until the smoke cell runs** — by design (no predetermined winner). The notebook cannot be "completed" without a GPU run.
3. **ORACLE_GOLD and SEALED_INDEX are empty by default.** The G0 oracle item is reported OPEN (not passed) and the sealed leakage check QUEUED until Lane H / a trusted operator supplies them.
4. **EXPECTED_HEAD is empty in the repo notebook.** The runbook (§2 step 3) sets it in the kernel copy from the checkout HEAD automatically.
5. **PG-3 is implemented as the recommended resolution** (dev = selection/early-stopping set; frozen-500 = sanity-only, reported not gated; calibration = full-train OOF). The coordinator must still file the PG-3 paragraph; if the resolution is rejected, the notebook needs the `--val-file` swap noted in runbook §1a (G1 gate then ≥80%, not 78%).
6. **Kernel id conflict (flagged, not resolved by this lane).** Lane 3 §1.3 recommended reusing Run #1's kernel id `knnivedhbhat/notebookc0ca5cf1b2`. The Lane K task defines the new slug `knnivedhbhat/laya-v71-hardcore-train`, and the metadata + runbook use the new slug. If the coordinator chooses reuse instead, only the `id` field in `kernel-metadata.json` (and the slug in runbook §3) changes.
7. **The metadata has no accelerator field.** The Kaggle kernel-metadata format has none (verified: Run #1's metadata is the same shape). The T4 is named by the `--accelerator NvidiaTeslaT4` push flag, given verbatim in the runbook. No accelerator key was invented.
8. **Lane C's grouping rewrite was still in progress at validation time** (`scripts/smoke_backbones.py` shows as modified in the working tree; its current content was not re-verified). The notebook's dev-collapse guard catches a bad grouping at runtime, but the coordinator should confirm the `scenario_family_id` grep check in runbook §1a passes before pushing.

## Needs from other lanes / coordinator

- **Lane A:** schema present at validation time (`data/synthetic_v8/schema_v8.json` parses). Nothing further needed unless the schema changes the record shape again.
- **Lane B:** `--check-data-only` must pass on a v8 file (PG-1 acceptance). The notebook's G0 cell is the check; Lane K cannot run it until v8 files exist.
- **Lane C:** smoke Part (b) `scenario_family_id` grouping (see item 8 above).
- **Lane E:** ingest output filenames for the manifest (item 1) + `split_audit.json` with no violations. Without these, the notebook stops at cell 6 in GPU mode — correctly.
- **Lane H:** independent gold file for the A2 oracle (or confirmation the item stays OPEN into the run log).
- **Lane I:** VRAM wrapper present with matching CLI (verified). Nothing further needed.
- **Coordinator:** PG-2 per-cluster decisions + PG-3 paragraph filed; Kaggle route confirmation; remaining GPU quota checked (no CLI command exists — account page); merge + HEAD for `EXPECTED_HEAD`; kernel-id decision (item 6); G5/G6 are out of scope for this notebook (Human-300 does not exist; no sealed-capable eval script exists).

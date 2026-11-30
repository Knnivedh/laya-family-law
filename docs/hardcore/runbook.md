# LAYA v7.1 — Hardcore Fine-Tune: Kaggle Runbook (Lane K)

- **Kernel:** `knnivedhbhat/laya-v71-hardcore-train` (new kernel — see the note at the end of §2)
- **Accelerator:** Nvidia Tesla T4 (`--accelerator NvidiaTeslaT4` on the push command)
- **Notebook:** `notebooks/laya_v71_hardcore_train.ipynb` (23 cells, adapted from `notebooks/laya_v71_train_backtest.ipynb`)
- **Kernel directory (push from here):** `notebooks/hardcore-kernel/` (notebook copy + `kernel-metadata.json`)
- **Download directory (new, never reuse Run #1's):** `~/workspace/kaggle-output-hardcore`
- **Status:** PREPARATION ONLY. No kernel has been pushed. Do not push until §1 is green.
- **Sources:** `docs/hardcore-plan-lanes/lane-03-training-run.md` (§1–§9), merged plan `files/laya-graph/hardcore-finetune-plan.md` §3, `~/workspace/custom-connectors/custom.kaggle/CONNECTOR.md` (CLI 2.2.5, wrapper path, Run #1 pattern).

Every command in this runbook is exact and copy-runnable from the working copy `~/workspace/laya-v71-work` unless it says otherwise. There are no `<placeholder>` commands. Where a value must come from a previous command's output (the repo HEAD), the runbook gives the exact command that produces it and the exact command that consumes it.

## Notebook cells in order (23)

| Cell | Type | What it does |
|---|---|---|
| 0 | markdown | Header: Phase 1 gates that must be green before pushing; sealed sets are NEVER evaluated; Kaggle route (not Colab) |
| 1 | code | Setup: `CPU_SMOKE_TEST = False`; v8 corpus paths; sealed-refusal guards; `sh()` helper |
| 2 | code | Clone/checkout `graph-10x` into `/kaggle/working/laya-family-law`; print HEAD; `EXPECTED_HEAD` check |
| 3 | markdown | Push dependency: files that must have landed before the GPU cells run |
| 4 | code | GPU check (`nvidia-smi`) |
| 5 | code | `pip install torch transformers sentencepiece` + version print |
| 6 | code | G0a: frozen-split SHA check + v8 files exist/SHA/counts + `split_audit.json` presence |
| 7 | code | G0b: `--check-data-only` + leakage gate + graph contract + clause supervision + oracle (if supplied) + self-test + 16-Q spot check |
| 8 | markdown | VRAM smoke test (A6): what it checks and the fallback ladder |
| 9 | code | VRAM smoke on the probe backbone (mmBERT-base) |
| 10 | markdown | 3-backbone smoke test (A4): selection rule, <3pp inconclusive rule |
| 11 | code | Backbone smoke Part (a) → Part (b); winner by worst-language exact; `BACKBONE` set; VRAM re-confirm if the winner differs |
| 12 | markdown | Nested learning curve config + re-stepping rule + checkpoint layout |
| 13 | code | Pre-train re-confirm + read N + pick the mid step (4k / 3k / none) |
| 14 | code | Train subset 2,000 → `models/v71-classifier-hardcore-2k` |
| 15 | code | Eval after 2k: dev + frozen sanity + integrated backtest `--suite all` (argmax) |
| 16 | code | Train mid subset → `models/v71-classifier-hardcore-mid` (skipped if the curve collapsed) |
| 17 | code | Eval after mid: dev + frozen sanity + integrated backtest `--suite all` (argmax) |
| 18 | code | Train full set → `models/v71-classifier-hardcore-full` |
| 19 | code | OOF dump (train only) + calibration, κ ∈ {50, 150, 300}, max 3 passes → `thresholds.json` |
| 20 | code | Full eval: G1–G4 per-suite, then `--suite all` classifier + rule-based baseline + recall Kaanoon cross-check |
| 21 | markdown | Sealed re-run (G6): NOT in this notebook (deliberately) |
| 22 | code | Run summary → `results/hardcore_run_summary.json` + learning-curve table |

Run config (all in the notebook, cell 13 `BASE`): backbone = smoke winner; loss `weighted_ce` + `--class-weights` (β=0.999, unknown 0.25, cap 8×), `focal_ce` challenger only; lr 2e-5 encoder / 1e-4 heads; epochs ≤ 4, patience 2; micro-batch 8 / grad-accum 2 (effective 16); max_seq_len 320, max_clauses 8; bf16 + grad-checkpointing; seed 42; 1-pass span pooling. ASL is NOT an option (the train script only accepts `weighted_ce` / `focal_ce`).

## §1 — Pre-push checklist (ALL must be green; do not push until they are)

### 1a. Phase 1 gates (coordinator-owned shared state)

- [ ] **A — schema:** `data/synthetic_v8/schema_v8.json` exists and validates v8 records.
- [ ] **B — loader:** the loader check passes on a v8 file (run this exact command in the working copy):
  ```bash
  cd ~/workspace/laya-v71-work
  python3 scripts/train_v71_classifier.py --train-file data/synthetic_v8/train.jsonl --val-file data/synthetic_v8/dev.jsonl --check-data-only
  ```
  Expected: an `OK:` line with counts matching Lane E's manifest. Any other outcome is a STOP (PG-1).
- [ ] **C — smoke grouping:** `scripts/smoke_backbones.py` groups Part (b) by `scenario_family_id` (Lane C rewrite landed). The notebook refuses a collapsed dev set, but check the source line first:
  ```bash
  cd ~/workspace/laya-v71-work
  grep -n "scenario_family_id" scripts/smoke_backbones.py
  ```
  Expected: at least one match in the grouping code. No match means Lane C has not landed — STOP.
- [ ] **D — scenario bundles filed** (`data/synthetic_v8/scenario_bundles/`).
- [ ] **E — ingest + split audit:** `scripts/ingest_v8.py` has run and `data/synthetic_v8/split_audit.json` exists with no violations:
  ```bash
  cd ~/workspace/laya-v71-work
  ls -la data/synthetic_v8/split_audit.json data/synthetic_v8/schema_v8.json
  python3 -c "import json; a=json.load(open('data/synthetic_v8/split_audit.json')); print('audit keys:', sorted(a.keys())); print('violations:', a.get('violations') or a.get('dispositions') or 'none recorded')"
  ```
- [ ] **H — oracle table filed** (PG-2 per-cluster graph-vs-labels decision recorded).
- [ ] **PG-3 paragraph filed** in the run log: frozen-500 role + single number + early-stopping file + calibration procedure. This notebook implements the recommended resolution (frozen-500 = sanity-only, reported not gated; early stopping + selection on the group-disjoint dev `data/synthetic_v8/dev.jsonl`; calibration = full-train OOF). If the coordinator rejects that resolution, the notebook must be edited before pushing: point `--val-file` at the frozen file and gate G1 at ≥80% (400/500) — the 78% bar is disputed and is not used here.
- [ ] **Corpus paths confirmed:** `data/synthetic_v8/train.jsonl` and `data/synthetic_v8/dev.jsonl` are the exact names in Lane E's ingest manifest. If the manifest names different files, edit the two constants (`TRAIN_FILE`, `VAL_FILE`) in cell 1 of `notebooks/laya_v71_hardcore_train.ipynb` only, re-validate the JSON (command in §2, step 2), and re-copy to the kernel directory (command in §2, step 1).

### 1b. Repo HEAD

```bash
cd ~/workspace/laya-v71-work
git rev-parse HEAD
git status --short
```

Record the HEAD in the run log. The kernel copy of the notebook carries `EXPECTED_HEAD` (cell 1); §2 step 3 sets it from the checkout automatically, so a stale checkout is caught inside the kernel instead of silently training on old code.

### 1c. Kaggle account + GPU quota

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels list --mine --page-size 5
```

Expected: the command succeeds and lists the account's kernels (this is the token check). The account is `knnivedhbhat` (nivedhbhat15@gmail.com); GPU quota is 30 GPU hours/week (2× Tesla T4). **There is no CLI command that reports remaining quota** — check the remaining hours on the Kaggle account page and record the number in the run log before pushing. A stalled run burns quota; do not push without that number.

### 1d. Route confirmation

Confirm with the coordinator that the Kaggle route stands (the 70% plan and the repo notebook still say Colab-only; the 2026-11-29 instruction supersedes them for this run). If Colab is reinstated instead, this kernel is not pushed — the training commands are identical except for the kernel-packaging step.

## §2 — Kernel directory + push (execution session only)

The push directory is `notebooks/hardcore-kernel/`. Its exact contents:

```
notebooks/hardcore-kernel/
├── laya_v71_hardcore_train.ipynb   # copy of notebooks/laya_v71_hardcore_train.ipynb
└── kernel-metadata.json            # content below, verbatim
```

### `kernel-metadata.json` (verbatim — also the file on disk)

```json
{"code_file":"laya_v71_hardcore_train.ipynb","competition_sources":[],"dataset_sources":[],"enable_gpu":true,"enable_internet":true,"id":"knnivedhbhat/laya-v71-hardcore-train","is_private":true,"kernel_sources":[],"kernel_type":"notebook","language":"python","title":"laya-v71-hardcore-train"}
```

Notes on the metadata (verified against Run #1's `kernel-metadata.json`, same shape): `id` is the new kernel slug `knnivedhbhat/laya-v71-hardcore-train`; `code_file` must match the notebook filename in this directory; `is_private: true`, `enable_gpu: true`, `enable_internet: true` (internet must stay ON — backbones download from Hugging Face at run time). **The metadata format has no accelerator field** — the T4 is selected by the `--accelerator NvidiaTeslaT4` flag on the push command, exactly as Run #1's v1 push did it. Do not invent an accelerator key in the metadata.

### Steps (in order)

```bash
cd ~/workspace/laya-v71-work

# Step 1 — copy the repo notebook into the kernel directory (fresh copy every time).
cp notebooks/laya_v71_hardcore_train.ipynb notebooks/hardcore-kernel/laya_v71_hardcore_train.ipynb

# Step 2 — the kernel copy must be identical to the repo notebook at this point.
cmp notebooks/laya_v71_hardcore_train.ipynb notebooks/hardcore-kernel/laya_v71_hardcore_train.ipynb

# Step 3 — set EXPECTED_HEAD in the KERNEL COPY ONLY, from the current checkout HEAD.
# (Reads the HEAD itself; nothing to fill in. The repo notebook keeps EXPECTED_HEAD unset.)
python3 - <<'EOF'
import json, subprocess
p = "notebooks/hardcore-kernel/laya_v71_hardcore_train.ipynb"
head = subprocess.run(["git", "-C", "/home/hatch/workspace/laya-v71-work", "rev-parse", "HEAD"],
                      capture_output=True, text=True).stdout.strip()
nb = json.load(open(p))
src = nb["cells"][1]["source"]
for i, line in enumerate(src):
    if line.startswith("EXPECTED_HEAD = "):
        src[i] = f'EXPECTED_HEAD = "{head}"\n'
nb["cells"][1]["source"] = src
json.dump(nb, open(p, "w"), indent=1, ensure_ascii=False)
print("EXPECTED_HEAD set to", head)
EOF

# Step 4 — re-validate both JSON files after the edit.
python3 -c "import json; json.load(open('notebooks/hardcore-kernel/laya_v71_hardcore_train.ipynb')); print('notebook JSON OK')"
python3 -c "import json; m=json.load(open('notebooks/hardcore-kernel/kernel-metadata.json')); print('metadata OK:', m['id'], '| code_file:', m['code_file'], '| gpu:', m['enable_gpu'], '| internet:', m['enable_internet'])"

# Step 5 — push (this creates kernel version 1 of the NEW kernel id; it is a submitted run).
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels push -p ~/workspace/laya-v71-work/notebooks/hardcore-kernel --accelerator NvidiaTeslaT4
```

Do NOT push from `~/workspace/kaggle-kernel/notebookc0ca5cf1b2` — that is Run #1's kernel. Pushing the hardcore notebook there would create a new version of Run #1's kernel and split its history.

**Kernel-id note (flagged for the coordinator, not silently resolved):** Lane 3 §1.3 recommended reusing the Run #1 kernel id `knnivedhbhat/notebookc0ca5cf1b2` (a push creates a new version of the same kernel). The Lane K task defines the new slug `knnivedhbhat/laya-v71-hardcore-train`, and this runbook + metadata use the new slug. If the coordinator decides to reuse the old id instead, change only the `id` field in `notebooks/hardcore-kernel/kernel-metadata.json` (and the slug in §3) — nothing else changes.

## §3 — Status / logs / output (read-only checks; safe to run any time)

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels list --mine --page-size 5
$K kernels status knnivedhbhat/laya-v71-hardcore-train
$K kernels logs knnivedhbhat/laya-v71-hardcore-train
```

- `kernels status` returns `RUNNING`, `COMPLETE`, or `FAILED`.
- `kernels logs` is the full run log — the only source of numbers until checkpoints are downloaded and re-verified from files. A number that exists only in the log is reported as **log-derived, not file-verified**.
- A pushed kernel version is a submitted run: progress only via `status` / `logs` / `output`. There is no live cell view. A browser draft session is separate — its cells, output, and checkpoints do NOT transfer to the submitted run (Run #1's draft sessions and submitted run disagreed on 7.5k progress; trust the submitted run's logs).
- `kernels status` / `logs` 404 before any version is pushed means no submitted run exists yet, not a broken token. `kernels list` is the token check.
- Wall-clock reference only (not a promise): Run #1 was pushed 22:52 IST and finished overnight (Kaggle completion email 2026-11-29 00:10 IST). Budget a similar overnight window; do not assume a duration for the hardcore run, which trains on a larger/different corpus.

## §4 — What a FAILED status means, and the rule

**FAILED means the submitted run stopped with an error — it does not mean "push again". The rule is: read the full logs first, find the failing cell, fix the cause, then re-push as a new kernel version. Never re-push blindly.**

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels logs knnivedhbhat/laya-v71-hardcore-train
```

Read the whole log, not the tail. Map the failure to the notebook cell using the `$ <command>` lines the notebook prints (every shell command is echoed before it runs) and the cell-0–22 table above. The common causes, in the order to check them:

| Log symptom | Likely cause | Fix (then re-push as a new version) |
|---|---|---|
| `FROZEN SPLIT MISMATCH` (cell 6) | Frozen validation file is not the frozen 500 | STOP. Reconcile the split first; do not train or score. |
| v8 train/dev file MISSING (cell 6) | Lane E ingest has not landed, or the manifest names different files | Fix the paths (cell 1 constants) or wait for the ingest; never fall back to the v7.1 template corpus. |
| `split_audit.json is missing` / audit violations (cell 6) | Corpus filed without an audit, or the audit records violations | Reconcile before training; a corpus with an unfiled audit does not train. |
| `--check-data-only` fails (cells 7 / 13) | PG-1 loader gap (Lane B) | Loader fix required; do not train. |
| Leakage gate fails (cell 7) | Shared 8-gram vs a readable bank, or cosine ≥ 0.90 | Data fix required; never train on a leaking corpus. |
| VRAM smoke FAILED (cell 9 / 11) | OOM at micro-batch 8, loss does not decrease, or annotated labels lost to truncation | Apply the §4.3 fallback ladder in order: (a) `--batch-size 4 --grad-accum 4`; (b) `--freeze-backbone`; (c) `--lora` (must be merged with `--merge-lora` before evaluation). Record the largest fitting size in the run log. |
| Smoke INCONCLUSIVE / dev set collapsed (cell 11) | Top two backbones within <3pp, or the `scenario_family_id` grouping did not take effect | Repeat the smoke with more seeds/data, or wait for the Lane C grouping fix. Do not declare a winner on a <3pp gap. |
| `BACKBONE is unset` (cell 13) | Smoke cell did not complete | Fix the smoke; do not train on a default backbone. |
| Loss NaN / exploding, or train loss flat over the first epoch | lr / data / label-encoding problem | STOP the subset. Check lr / data / labels; do not let it run to epoch 4 hoping it recovers. |
| Logs stop mid-subset with no error | Transient Kaggle error or stalled worker | Read the full log; if no cause is visible, record the stall and re-push the same kernel directory as a new version (one retry, logged). |
| Any cell raises `SystemExit` with the sealed-refusal message | A path or suite containing `sealed` was handed to a cell | That is the guard working as designed. Find what supplied the sealed path and remove it; the notebook never evaluates sealed sets. |

After fixing the cause, re-run §2 steps 1–5 (fresh copy, `cmp`, set `EXPECTED_HEAD`, re-validate, push). A re-push creates a new version of the same kernel — the kernel slug does not change. Record every failed attempt in the run log (`results/hardcore-run-log.md`): version number, failing cell, log excerpt, fix applied.

## §5 — Download + hash verification (after COMPLETE)

**Never download output to `/tmp`.** It is a 512M tmpfs; the first Run #1 download failed with "No space left on device". Download directly to `~/workspace/kaggle-output-hardcore` (a NEW directory — not `~/workspace/kaggle-output-v1`, which holds Run #1 artifacts). If a download fails part-way, retry to a fresh directory; do not resume into a partial one.

```bash
mkdir -p ~/workspace/kaggle-output-hardcore
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels output -k knnivedhbhat/laya-v71-hardcore-train -p ~/workspace/kaggle-output-hardcore
```

Verify on disk before declaring the run complete. Run #1's artifacts were never downloaded — do not repeat that. These `find` commands work regardless of how Kaggle nests the downloaded files:

```bash
# 1. What arrived at all.
find ~/workspace/kaggle-output-hardcore -type f | sort

# 2. The three checkpoints must exist (one model.pt per subset).
find ~/workspace/kaggle-output-hardcore -path "*v71-classifier-hardcore-2k*" -name "model.pt" -exec ls -lh {} \;
find ~/workspace/kaggle-output-hardcore -path "*v71-classifier-hardcore-mid*" -name "model.pt" -exec ls -lh {} \;
find ~/workspace/kaggle-output-hardcore -path "*v71-classifier-hardcore-full*" -name "model.pt" -exec ls -lh {} \;

# 3. Thresholds + OOF predictions (full checkpoint only).
find ~/workspace/kaggle-output-hardcore -name "thresholds.json" -exec ls -lh {} \;
find ~/workspace/kaggle-output-hardcore -name "oof-preds.jsonl" -exec ls -lh {} \;

# 4. Backtest + smoke + summary JSONs.
find ~/workspace/kaggle-output-hardcore -name "hardcore_*.json" -exec ls -lh {} \;
find ~/workspace/kaggle-output-hardcore -name "smoke_backbones_*.json" -exec ls -lh {} \;
find ~/workspace/kaggle-output-hardcore -name "vram_smoke*.json" -exec ls -lh {} \;
find ~/workspace/kaggle-output-hardcore -name "hardcore_run_summary.json" -exec ls -lh {} \;

# 5. Hash every downloaded checkpoint and record the hashes in the run log.
#    (There is no published hash to compare against — the point is to record
#    exactly which bytes were downloaded, so a later re-download can be checked.)
find ~/workspace/kaggle-output-hardcore -name "model.pt" -exec sha256sum {} \; | tee ~/workspace/kaggle-output-hardcore/checkpoint-sha256.txt
sha256sum ~/workspace/kaggle-output-hardcore/checkpoint-sha256.txt
```

A checkpoint counts as **file-verified** only when its `model.pt` is on disk above with a non-zero size and a recorded sha256. Until then, any number for that subset is log-derived — say so in the run log and in any report. If any of the three `model.pt` files is missing, the run is NOT complete: check the kernel logs for the failing cell (§4) before doing anything else.

## §6 — Nested-curve + eval + calibration sequence (in order)

The notebook runs this sequence in cells 13–22. The order is binding; do not skip ahead to the full set, and do not run the full backtest before calibration.

1. **Pre-train (cell 13):** re-confirm `--check-data-only`; read N from the train file; pick the mid step — N ≥ 6,000 → 2k / 4k / full; 3,500 ≤ N < 6,000 → 2k / 3k / full; N < 3,500 → 2k / full (no mid step).
2. **2k (cells 14–15):** train `--train-subset 2000` → `models/v71-classifier-hardcore-2k`; then eval (dev + frozen sanity + integrated backtest `--suite all`, argmax decode). Gate: pipeline works end to end. No accuracy bar. If a language slice collapses, stop and re-examine the smoke.
3. **Mid (cells 16–17):** train `--train-subset 3000` (or 4000) → `models/v71-classifier-hardcore-mid`; then eval the same way. Gate: learning-curve slope is visible (record best mean val macro-F1 and dev section-exact for 2k vs mid).
4. **Full (cell 18):** train the full set → `models/v71-classifier-hardcore-full`.
5. **OOF + calibration (cell 19, full checkpoint only):** dump predictions on the TRAIN split only (`--val-file` points at the train file — deliberate, the script refuses validation files), then `python3 scripts/calibrate_thresholds.py --oof-predictions models/v71-classifier-hardcore-full/oof-preds.jsonl --train-file data/synthetic_v8/train.jsonl --checkpoint-dir models/v71-classifier-hardcore-full/best --kappas 50,150,300 --max-passes 3`. Writes `models/v71-classifier-hardcore-full/best/thresholds.json`. Temperature scaling is internal/automatic (no `--temperature` flag). Freeze thresholds before the G1 backtest. Acceptance: ≥ +3pp OOF exact over independent per-head calibration.
6. **Full eval — gates G1 → G2 → G3 → G4 (cell 20):** per-suite first (`--suite validation`, `--suite kaanoon`, `--suite 16q`, `--suite brutal`, each to its own `results/hardcore_backtest_<suite>.json`), then `--suite all` (`results/hardcore_backtest_classifier.json`), then the rule-based baseline (`results/hardcore_backtest_rule_based.json`), then the recall Kaanoon cross-check (`results/hardcore_recall_kaanoon.json`). Bars: G1 frozen-500 reported as a sanity number, not gated (PG-3 dispute — see §1a); G2 Kaanoon-28 evaluation only, never tuned against; G3 16-Q ≥ 14/16 (no regression); G4 Brutal ≥ 210/230 (harness rule-based reference; 230/230 is the v7-live aspiration, not the bar).
7. **Summary (cell 22):** writes `results/hardcore_run_summary.json` and prints the learning-curve table from each subset's `train_log.jsonl`. Missing artifacts read NOT RUN.

### Run log (file before declaring anything complete)

One file, `results/hardcore-run-log.md` (written from the downloaded outputs + kernel logs): every command run, repo HEAD, kernel version, corpus file SHAs + record counts, backbone + licence verification lines, VRAM sweep table, learning-curve table (subset → epochs logged → best mean val macro-F1 → dev section-exact), calibration κ comparison, and every gate result with its exact command. If a number is log-derived only (checkpoint not downloaded), say so — never present a log line as a file-verified number.

### Rollback

Every subset keeps its own `best/` checkpoint; rolling back means re-pointing `--checkpoint` / `--eval-checkpoint` at an earlier subset's `best/model.pt` — never delete a subset's checkpoint to "save space" mid-run. If the hardcore full checkpoint is worse than Run #1's 7.5k checkpoint on G2–G4, Run #1's checkpoint remains the filed baseline (its numbers are log-derived; say so). Do not overwrite `models/v71-classifier-*`.

### Out of scope for this runbook (separate sessions)

- **G5 Human-300:** does not exist yet. No runnable command exists until Phase D delivers the set and its harness suite. Do not invent a file path.
- **G6 sealed re-run:** only after G5 passes, separate session, frozen checkpoint, with the mandatory disclosure (adaptive exposure; Wilson intervals at minimum passing counts: Fresh-20 14/20 → 48.1–85.5%, Kannada-8 6/8 → 40.9–92.9%, combined 20/28 → 52.9–84.8%). No sealed-capable eval script exists in this working copy — the coordinator must supply or verify the G6 mechanism. Do not improvise one by editing a harness to accept sealed paths.

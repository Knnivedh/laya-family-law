# Lane 03 — Hardcore Fine-Tuning Run Plan (Kaggle T4)

- **Lane:** 3 — Training-run plan (planning only)
- **Date:** 2026-11-29
- **Status:** PLAN ONLY. No training run started, no kernel pushed, no Release touched.
- **Scope:** full fine-tuning (NOT LoRA/QLoRA) of the Laya Stage 0/1 multi-head classifier, via the Kaggle CLI on a Kaggle T4 GPU.
- **Target (unchanged):** minimum 70% exact on unseen questions. NOT reached by Run #1 (see §0). No accuracy is claimed in this plan.

## §0 — Baseline: what Run #1 proved and did not prove

Run #1 (Kaggle API submitted kernel, pushed 2026-11-28 22:52 IST, `knnivedhbhat/notebookc0ca5cf1b2`, version 1, `--accelerator NvidiaTeslaT4`) is COMPLETE. Log-derived results only — checkpoints were never downloaded and re-verified from files:

| Subset | Best mean val macro-F1 (issue+fact) | Frozen-500 section-exact |
|---|---|---|
| 2k | 0.6753 | 329/500 (65.8%, silent 43) |
| 4k | 0.8291 | 470/500 (94.0%, silent 2) |
| 7.5k | 0.9888 | 499/500 (99.8%, silent 0); train-set 7,490/7,500 (99.9%) |

7.5k-checkpoint backtest through the integrated harness (same run): frozen-500 499/500; **Kaanoon-28 6/28 (21.4%); 16-Q 8/16 (50.0%); Brutal-230 114/230 (49.6%, silent 53)**. Rule-based in the same run: 16-Q 14/16, Brutal-230 215/230 (93.5%). Verdict recorded in the training-process log: the classifier learned synthetic template phrasing, not real questions. No sealed re-run was done.

Post-training diagnosis (verified, do not re-derive): frozen split leaky (500/500 val items share block signatures with train); only 58/7,500 train questions mention any act name, 0 mention "section"; the model outputs issue/fact labels only and never a section. Backbone question OPEN: pure MuRIL 129/230 beat pure mmBERT 114/230 on Brutal; hybrid auto mode was 227/230. This plan therefore benchmarks before committing and changes the DATA first (Lanes 1–2), not just the hyperparameters.

**Dependencies — this run must not start until all of these are settled (they belong to other lanes / Phase A):**
1. **Lane 1 (keywords):** the minimum 20+ core legal keywords/concepts, each with meaning, scenarios it applies in, and conditions needed (instruction 2026-11-29 ~20:05 IST).
2. **Lane 2 (template/corpus):** the improved training template — normal questions + full article-section context (BNS, BNSS, HMA, etc.) so the model learns the core legal concepts themselves — and the rebuilt corpus file(s). Until Lane 2 lands, every `--train-file` / `--val-file` below is a placeholder pointing at the old corpus; substitute the new paths and re-run the §6 G0 pre-flight gates on them.
3. **Phase A gates A1–A8** (`docs/70-percent-plan.md` §2): dead keys, graph oracle, clause-supervision audit, backbone audit (A4), grouped-split audit (A5), VRAM smoke (A6), brief reconciliation (A7). Training starts only when A1–A8 pass. An A2 (oracle) failure does not block training but re-scopes the target — record the ceiling.
4. **Corpus leakage gate** (§6 G0): 0 shared 8-grams vs every readable reference bank, cosine < 0.90 — on the NEW corpus, not just the old one.

**Route conflict — flagged for the coordinator, not resolved here:** `docs/70-percent-plan.md` §3 and `notebooks/laya_v71_train_backtest.ipynb` both say Colab-only ("user rule: Colab ONLY for computing/testing/code; no Kaggle, no comparison"). The 2026-11-29 ~20:05 IST voice instruction changed the route to hardcore fine-tuning via the Kaggle CLI on Kaggle GPU, replacing the earlier "train locally himself" plan. This lane plan follows the task instruction (Kaggle CLI) and the Run #1 precedent (which already used Kaggle successfully). The coordinator must confirm the Kaggle route stands before the push; if Colab is reinstated, the training commands in §3 are identical except for the kernel-packaging step (§1.3) — the Colab path is `notebooks/laya_v71_train_backtest.ipynb` with `CPU_SMOKE_TEST = False`.

## §1 — Kaggle CLI: exact commands (verified pattern from Run #1)

### §1.1 — Tool and account (verified)

- Wrapper (the `kaggle` binary is NOT on PATH; the wrapper only fixes `PYTHONPATH`): `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`
- CLI version: 2.2.5. Auth: API token at `~/.kaggle/access_token` (mode 600). **Never print, copy, or paste the token or key into any file, log, notebook, or chat message.**
- Account: `knnivedhbhat` (nivedhbhat15@gmail.com). GPU quota: 30 GPU hours/week (2× Tesla T4 available); a running session counts against it. Remaining quota for this run was NOT verified in this planning pass — check it before pushing (a stalled run burns quota).
- Source of truth: `~/workspace/custom-connectors/custom.kaggle/CONNECTOR.md` (read 2026-11-29). `docs/kaggle-cli-api.md` does **not** exist in this working copy (see §9).

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels list --mine --page-size 5        # token check + kernels on the account
```

### §1.2 — Status / log / output (read-only checks; safe to run any time)

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels status knnivedhbhat/notebookc0ca5cf1b2   # RUNNING / COMPLETE / FAILED
$K kernels logs   knnivedhbhat/notebookc0ca5cf1b2   # full run logs (text) — the ONLY source of Run #1 numbers so far
$K kernels output -k knnivedhbhat/notebookc0ca5cf1b2 -p ~/workspace/kaggle-output-hardcore
```

Rules learned from Run #1 (CONNECTOR.md gotchas):
- **Never download output to `/tmp`.** It is a 512M tmpfs; the first Run #1 download failed with "No space left on device". Download directly to `~/workspace/...`. Use a NEW directory for this run (`~/workspace/kaggle-output-hardcore`), not `~/workspace/kaggle-output-v1` (Run #1 artifacts).
- A second Run #1 download attempt to `~/workspace/kaggle-output` failed with exit 2 after ~45M partial; retry to a fresh directory, do not resume into a partial one.
- `kernels status` / `logs` 404 before any version is pushed means no submitted run exists yet, not a broken token. `kernels list` is the token check.
- A pushed kernel version is a submitted run: progress only via `status` / `logs` / `output`. There is no live cell view. A browser draft session is separate — its cells, output, and checkpoints do NOT transfer to the submitted run (Run #1's draft sessions and submitted run disagreed on 7.5k progress; trust the submitted run's logs).
- Kernel last run time verified 2026-11-29: `knnivedhbhat/notebookc0ca5cf1b2` status `KernelWorkerStatus.COMPLETE`, lastRunTime 2026-11-28 17:22:27 UTC.

### §1.3 — Packaging the hardcore kernel (do this in the execution session, not now)

Run #1's kernel is a copy of the repo notebook with exactly three kinds of edits (verified by diffing `notebooks/laya_v71_train_backtest.ipynb` against `~/workspace/kaggle-kernel/notebookc0ca5cf1b2/notebookc0ca5cf1b2.ipynb`): `CPU_SMOKE_TEST = True` → `False`, `/content/laya-family-law` → `/kaggle/working/laya-family-law`, and the `SKIP (CPU_SMOKE_TEST=True)` strings updated. Reproduce that pattern for the hardcore run:

1. Start from the CURRENT repo notebook `notebooks/laya_v71_train_backtest.ipynb` (21 cells: frozen-split check → rule-based self-test → 3-backbone smoke → nested curve → OOF calibration → integrated backtest; deliberately NO sealed cell).
2. Apply the Lane 2 corpus paths and the §2 smoke winner (backbone) to the training cells; set `CPU_SMOKE_TEST = False`; replace the Colab clone path with `/kaggle/working/laya-family-law`.
3. Copy the adapted notebook into the kernel directory as `notebookc0ca5cf1b2.ipynb` (same kernel id — a push creates a new version of the same kernel; do NOT create a second kernel id without coordinator approval, or Run #1's history splits).
4. Verify `kernel-metadata.json` in `~/workspace/kaggle-kernel/notebookc0ca5cf1b2/` still reads: `id knnivedhbhat/notebookc0ca5cf1b2`, `is_private: true`, `enable_gpu: true`, `enable_internet: true` (verified 2026-11-29 — internet must stay ON: backbones download from Hugging Face at run time).
5. Before pushing, diff the kernel notebook against the repo notebook and record the diff in the run log; a stale checkout is the classic failure (the notebook prints the repo HEAD it executes — check it against the pushed HEAD before trusting any number).

### §1.4 — Push (execution session only)

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels push -p ~/workspace/kaggle-kernel/notebookc0ca5cf1b2 --accelerator NvidiaTeslaT4
```

This is the exact Run #1 push form (metadata already has `enable_gpu: true`; the `--accelerator NvidiaTeslaT4` flag is what the 2026-11-28 v1 push used). Then poll with §1.2 only. Expected wall-clock for Run #1: pushed 22:52 IST, finished overnight (Kaggle completion email 2026-11-29 00:10 IST) — budget a similar overnight window; do not assume a duration for the hardcore run, which trains on a larger/different corpus.

## §2 — Backbone smoke comparison (BEFORE committing)

No predetermined winner. Three candidates, all already accepted by `scripts/train_v71_classifier.py --backbone` (verified via `--help`):

| Backbone | Licence (as stated in `scripts/smoke_backbones.py`; re-verify at run time via the HF Hub API) | Notes |
|---|---|---|
| `jhu-clsp/mmBERT-base` | MIT | 307M params, 1,833 languages; primary candidate in Run #1 |
| `google/muril-base-cased` | Apache-2.0 | Indian-language focus, transliteration-aware pretraining — serious Kanglish challenger; pure-MuRIL beat pure-mmBERT on Brutal in Run #1 (129/230 vs 114/230) |
| `FacebookAI/xlm-roberta-base` | MIT | Multilingual baseline |

Script: `scripts/smoke_backbones.py` (verified present, `--help` verified). It has two parts; run both, in order, inside the kernel (it needs torch + GPU; on this VM it exits 2 — do not run here):

```bash
# Part (a) — tokenizer-only diagnostics (transformers only, no training):
# fertility (tokens/whitespace word, median + p95) by language (en / kn / kanglish),
# length inflation vs English, truncation rate at max_seq_len 320,
# evidence retention (fraction of annotated spans fully inside the first 320 tokens).
python3 scripts/smoke_backbones.py --part a \
    --train-file <TRAIN_FILE> --val-file <VAL_FILE> \
    --json-out /tmp/smoke_backbones_a.json

# Part (b) — 1-fold smoke-F1: all three backbones on the SAME grouped 2,000-example
# subset, identical exposure, loss, and partitions; per-language section-exact via Graph v4.
python3 scripts/smoke_backbones.py --part b --n-train 2000 --epochs 1 \
    --train-file <TRAIN_FILE> --val-file <VAL_FILE> \
    --json-out /tmp/smoke_backbones_b.json
```

How Part (b) works (verified in source): it groups train records by template-block signature (`meta.blocks` — the corpus carries no `template_family_id`), holds out every 7th signature as dev (~1/7 of signatures), trains each backbone with `--batch-size 4 --grad-accum 2 --lr 2e-5 --max-seq-len 320 --max-clauses 8 --grad-checkpoint --seed 42`, then scores section-exact overall and per language (en / kn / kn_roman) via `tests/recall_eval.py` helpers.

**Selection rule (binding, from the 70% plan / GPT-RERUN):** pick the backbone with the highest **worst-language** section-exact rate. If the top two differ by < ~3pp, the smoke is inconclusive — repeat with more seeds/data; do not declare a winner on a <3pp gap. **Do not train on a backbone whose licence was not confirmed in the run log** (the script re-verifies licences via the HF Hub API and marks them UNVERIFIED otherwise).

**Known discrepancies to record, not to silently fix mid-run:**
- Part (b) trains with `--fp16`, while the full run (§3) uses `--bf16`. Note the difference in the run log; if the smoke winner is close, re-confirm it under `--bf16` at the 2k step before committing to the full curve.
- Part (b) is a 1-epoch, 2k-example smoke test (a ~20-minute compatibility check). It is NOT a reliable winner decision on its own — it gates the full run, it does not replace the §3 learning curve.
- If Lane 2's new corpus changes the block-signature grouping (e.g. scenario-based records with no `meta.blocks`), Part (b)'s grouping must be re-checked by the execution agent before trusting its split; a random-row split would leak scenario families across train/dev.

## §3 — Full run config

### One-line config

**Backbone per §2 smoke winner; loss `weighted_ce` + `--class-weights` (effective-number, β=0.999, unknown 0.25, cap 8×), `focal_ce` (γ∈{0,1,2}) as challenger only; lr 2e-5 encoder / 1e-4 heads; epochs ≤4, patience 2; micro-batch 8 / grad-accum 2 (effective 16); max_seq_len 320, max_clauses 8; bf16 + grad-checkpointing; seed 42; 1-pass span pooling.**

### Loss — correction to the task wording (verified in code)

- **ASL (Asymmetric Loss) is NOT an option and must not be run.** It is a binary multi-label loss: it allows simultaneous supported=0.8 and denied=0.8 on the same head, which is invalid for the 4 mutually exclusive states per issue/fact head. It existed only in the plan and never landed in code (`scripts/train_v71_classifier.py` docstring + `--loss` choices `{weighted_ce, focal_ce}`; `--help` verified).
- **Baseline:** `--loss weighted_ce` — multi-head weighted cross-entropy over the 4 mutually exclusive states per head (softmax per head, Σ p = 1). With `--class-weights`, class weights use effective-number weighting (β=0.999, unknown-state relative weight 0.25, capped at 8×). This is the "class-balanced CE" the task names — it is `weighted_ce + --class-weights`, not a separate loss flag.
- **Challenger:** `--loss focal_ce` — class-balanced focal CE, `L = −w_y (1 − p_y)^γ log p_y`, γ ∈ {0, 1, 2}. Run the challenger ONLY as a second pass on the winning backbone at the 2k step (or on the full set if the 2k baseline is promising but rare-state precision is weak). Select focal only if it improves grouped OOF exact over weighted CE without materially degrading rare-state precision. Do not run both losses at every subset — that doubles GPU time for a comparison the 2k step can settle.
- **Label smoothing = 0.0** (both consultations agree; smoothing compresses rare-head logits). The train script's default loss-weights are `issue:0.30,fact:0.30,enum:0.15,gate:0.10,span:0.05,clause:0.10` — use the script default and record it; the 70% plan's `L_issue + L_fact + 0.5 L_enum + …` decomposition is a different normalisation and must not be pasted over the script's flags.
- Class imbalance is real (maintenance 2,255 requested vs restitution 118, ~19:1, in the old corpus) — that is why weights are capped (8×), not inverse-frequency. Recompute the imbalance table for the NEW corpus in the run log; if Lane 2's corpus changes the ratio materially, re-derive β / unknown-weight / cap from the new counts and record the change (do not carry the old numbers blindly).

### Full command table

Script: `scripts/train_v71_classifier.py` (verified present, `--help` verified). Run from the repo root, `--device cuda`. Use DISTINCT output dirs from Run #1 (`models/v71-classifier-*` are Run #1's; overwriting them destroys the only record of Run #1's checkpoints on Kaggle output — the local copies were never downloaded).

```bash
# 0. CPU-safe pre-flight (works on this VM too — no torch needed):
python3 scripts/train_v71_classifier.py \
    --train-file <TRAIN_FILE> --val-file <VAL_FILE> --check-data-only
# Expected on the OLD corpus: OK: train=7500 val=500. On the NEW corpus, record the
# actual counts; any mismatch vs Lane 2's manifest is a STOP (see §7).

# 1. Shared base flags (backbone substituted from the §2 winner):
BASE="--train-file <TRAIN_FILE> --val-file <VAL_FILE> \
  --backbone <SMOKE_WINNER> --epochs 4 --batch-size 8 --grad-accum 2 \
  --lr 2e-5 --head-lr 1e-4 --loss weighted_ce --class-weights \
  --pooling one_pass --max-seq-len 320 --max-clauses 8 \
  --weight-decay 0.01 --warmup-frac 0.1 --patience 2 \
  --device cuda --bf16 --grad-checkpoint --seed 42"

# 2. Nested learning curve (see §3.1 for gates at each step):
python3 scripts/train_v71_classifier.py $BASE --train-subset 2000 --output-dir models/hardcore-2k
python3 scripts/train_v71_classifier.py $BASE --train-subset 4000 --output-dir models/hardcore-4k
python3 scripts/train_v71_classifier.py $BASE                     --output-dir models/hardcore-full
```

Each run writes: `models/hardcore-*/best/` (`model.pt` + `config.json` + `label_maps.json`), `models/hardcore-*/last/`, `models/hardcore-*/train_log.jsonl` (one JSON object per epoch), `models/hardcore-*/data_report.json`. `thresholds.json` is NEVER written by training — it comes from §5 calibration. Early stopping: `--patience 2` on mean val macro-F1 (issue+fact), `--min-delta 0.001`; the best checkpoint is kept. Epochs are capped at 4 by the script's design (over-training past 4 epochs on 7.5k synthetic examples memorises templates) — do not pass `--epochs 5+`.

**Corpus paths — parameterised, not hardcoded.** `<TRAIN_FILE>` / `<VAL_FILE>` default to the old corpus:
- Old (default, grouped-split alternative also exists): `data/synthetic_v7_1/train.jsonl` (7,500) / `data/synthetic_v7_1/validation.jsonl` (500, frozen sha256 `7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e`).
- Grouped alternative (verified present): `data/synthetic_v7_1_grouped_v2/grouped_train.jsonl` (7,470) / `grouped_dev.jsonl` (530). Use the grouped files IF the A5 audit / Lane 2 says the new corpus is grouped by scenario family; a random split on scenario-based data leaks families across train/val exactly as the old split leaked block signatures. Record which split was used in the run log — never mix them mid-curve.
- New (Lane 2): substitute Lane 2's train/val paths. The nested sizes then become 2k / 4k / full-N where N = new train size (not necessarily 7,500). If N < 4,000, the curve collapses to 2k / full-N — record that, do not force a 4k step on a smaller corpus.

### §3.1 — Nested subsets / learning curve and acceptance gates

Train in order; do NOT skip ahead to the full set. After each subset, score its BEST checkpoint on the frozen validation split before starting the next subset:

```bash
python3 scripts/train_v71_classifier.py --eval-checkpoint models/hardcore-2k/best/model.pt \
    --val-file <VAL_FILE> --device cuda
# repeat for hardcore-4k and hardcore-full
```

| Step | What runs | Gate to proceed to the next step |
|---|---|---|
| 2k | `--train-subset 2000` | Pipeline works end to end (loss decreases, checkpoint + `train_log.jsonl` exist, frozen-val eval runs). No accuracy bar — this step validates the plumbing and the smoke winner under `--bf16`. If the §2 winner looks wrong here (e.g. a language slice collapses), stop and re-examine the smoke, do not push on. |
| 4k | `--train-subset 4000` | Learning-curve slope is visible: record best mean val macro-F1 and frozen-val section-exact for 2k vs 4k. Decision rules (70% plan, GPT-RERUN): 4k→full improves ≥5pp → more diverse data likely worthwhile; 2–5pp → expand targeted weak clusters; <2pp → diagnose labels, graph inputs, model capacity, and domain mismatch BEFORE expanding. These are decision heuristics, not statistical-significance claims — do not report them with paired uncertainty estimates you did not compute. |
| Full (N) | full train file | §6 G1–G4 gates. If the full run fails them, do NOT expand the corpus yet — diagnose by head (per-head recall/precision), by cluster, and by language slice, then fix the specific failure (backbone, supervision, gating, or thresholds) and re-run. |

Additional curve diagnostics (record, do not gate on alone): synthetic improves but human-proxy (Kaanoon) stagnates → prioritise narrative realism (Lane 2's job, not more epochs); individual heads improve but graph exact does not → prioritise joint decoding and calibration (§5).

## §4 — VRAM math for the T4 (16 GB)

### §4.1 — The authority is the measurement, not this table

The numbers below are an **order-of-magnitude estimate** (labelled ESTIMATE) built from the verified parameter count (307M, `scripts/smoke_backbones.py` docstring). They exist to show the config is plausible on a 16 GB T4 and to set the smoke-test expectation. The binding evidence is `scripts/vram_smoke.py` (§4.3) run on the real GPU with the real corpus — if it disagrees with this table, the measurement wins.

### §4.2 — Estimate (mmBERT-base, 307M params, bf16, grad-checkpointing on)

| Component | Arithmetic | ESTIMATE |
|---|---|---|
| Weights (bf16) | 307M × 2 B | ~0.61 GB |
| Gradients (bf16) | 307M × 2 B | ~0.61 GB |
| AdamW states m+v (fp32) | 307M × 4 B × 2 | ~2.46 GB |
| fp32 master weights (AdamW) | 307M × 4 B | ~1.23 GB |
| **Static subtotal** | | **~4.91 GB** |
| Activations, micro-batch 8 × 320 tokens (worst-case fully padded), grad-checkpointing on | ~22 layer-boundary activations stored; recompute buffers per layer | ~0.5–1.5 GB |
| CUDA context, fragmentation, tokenizer/workspace headroom | | ~0.5–1.0 GB |
| **Estimated peak, micro-batch 8** | | **~6–7.5 GB** |

Why micro-batch 8 / grad-accum 2 (effective batch 16) fits a 16 GB T4: the static ~4.9 GB dominates and does not grow with batch size; only activations scale with micro-batch, and gradient checkpointing trades ~30% extra compute for storing only layer-boundary activations instead of every layer's intermediates. At micro-batch 8 the estimated peak (~6–7.5 GB) leaves ~8–10 GB of headroom on the T4 (15,360 MiB usable, per the Run #1 Colab T4 report) — and, importantly, it is also inside the vram-smoke gate of < 6.5 GB at micro-batch 8 (the RTX 5050 8 GB portability target; on the 16 GB T4 the same number is a target, not a cap — see §4.3). Dynamic padding (batches padded to the longest sequence in the batch, not to 320) means real usage is below the worst-case padded row above; the 320-token figure is the ceiling, not the typical case. The old 9-pass encoding (one forward pass per clause) is NOT used — the adopted config is 1-pass span pooling (`--pooling one_pass`): each example is ONE sequence plus per-clause span pooling, so sequence count per step is micro-batch × 1, not × 9. (The "~9× VRAM saving" claim for 1-pass is UNVERIFIED — 8.1× padded tokens, not proven VRAM — per the train script docstring; do not repeat it as fact.)

Scaling with micro-batch (activations only; static ~4.9 GB constant): micro-batch 1 ≈ 5.1 GB, 2 ≈ 5.3 GB, 4 ≈ 5.6 GB, 8 ≈ 6–7.5 GB (ESTIMATES — the sweep in §4.3 measures all four). If the corpus's real sequences are much shorter than 320 on average (dynamic padding), all four land lower.

### §4.3 — VRAM smoke test (mandatory, BEFORE the §3 curve)

Script: `scripts/vram_smoke.py` (verified present, `--help` verified). GPU-only; exits 2 on this VM — run it inside the kernel as the first GPU cell after the frozen-split check:

```bash
python3 scripts/vram_smoke.py --backbone <SMOKE_WINNER> \
    --train-file <TRAIN_FILE> --max-seq-len 320 --json-out /tmp/vram_smoke.json
```

What it does (verified in source): (1) micro-batch sweep 1, 2, 4, 8 — forward + backward + optimizer step on REAL tokenized corpus batches, bf16 autocast, gradient checkpointing on, records peak allocated memory per size and the largest fitting size; (2) loss-decrease check — 32 real records, 10 optimizer steps at the largest fitting micro-batch, lr 2e-5, loss must decrease (final < initial); (3) truncation audit at max_seq_len 320 — counts truncated records and ANNOTATED SPANS whose tokens fall beyond 320.

**Gates (all must pass; exit 0 = pass, 1 = gate failure, 2 = torch/transformers missing):**

| Gate | Pass bar |
|---|---|
| Peak memory at micro-batch 8 | < 6.5 GB (portability target; on the 16 GB T4 this is the target, not the cap — but a peak far above it means the config will not port to the RTX 5050) |
| Largest fitting micro-batch | 8 (target; otherwise the report names the largest fitting size as the fallback) |
| Loss decreases on 32-example subset | Yes (final < initial). Non-decreasing loss = the probe training loop is broken, not that the model is bad — STOP. |
| Annotated labels lost to truncation | 0 |

**Fallback ladder if micro-batch 8 OOMs (in order; the train script FAILS loudly with this suggestion — it never silently shrinks the batch):** (a) `--batch-size 4 --grad-accum 4` (same effective batch 16 — re-run that subset with ONLY those two flags changed); (b) `--freeze-backbone` (heads only — a controlled degradation, record it as such); (c) `--lora` (needs `peft`; LoRA rank 8 on attention projections only — and a LoRA checkpoint MUST be merged with `--merge-lora CKPT OUT` before evaluation, since the eval path reads plain `model.pt`). An OOM at 8 is a GATE FAILURE for the target, not a reason to silently shrink the batch — the run log must name the largest fitting size. Never silently discard information beyond 192 tokens or 8 clauses; record truncation events.

## §5 — Calibration: OOF + Empirical Bayes (TRAIN data only — never the frozen val split)

**Contamination rule (explicit, non-negotiable):** thresholds are calibrated on TRAIN data only via out-of-fold (OOF) predictions. **Never Val-500, never all 8,000 (train+val).** Including Val-500 in OOF calibration would compromise its frozen evaluation status (GPT-RERUN correction). `scripts/calibrate_thresholds.py` enforces this — it REFUSES validation files. Training never writes `thresholds.json`; calibration is a separate step that writes it next to the checkpoint.

```bash
# 1. Dump per-record predictions on the TRAIN split only.
#    (--val-file points at the TRAIN file here — that is deliberate, not a typo.
#     The script refuses validation files, so this is the only way the dump runs.)
python3 scripts/train_v71_classifier.py \
    --eval-checkpoint models/hardcore-full/best/model.pt \
    --val-file <TRAIN_FILE> --device cuda \
    --dump-predictions models/hardcore-full/oof-preds.jsonl

# 2. Calibrate (only on the full-set checkpoint, after the §3 curve completes).
python3 scripts/calibrate_thresholds.py \
    --oof-predictions models/hardcore-full/oof-preds.jsonl \
    --train-file <TRAIN_FILE> \
    --checkpoint-dir models/hardcore-full/best \
    --kappas 50,150,300 --max-passes 3
# Writes models/hardcore-full/best/thresholds.json
```

How it works (verified via `--help` + 70% plan §3): per-head thresholds via 5-fold OOF predictions on Train only, then Empirical Bayes shrinkage toward a recall-biased global threshold: `τ_k = [n_k+/(n_k+ + κ)]·τ_k* + [κ/(n_k+ + κ)]·τ_global`, clipped to [0.22, 0.75]. **κ is a hyperparameter, not a default:** compare κ = 50, 150, 300 on grouped dev data, with separate priors for issue intent, fact states, and enums (fixed κ = 150 is unproven — at κ=150 a head with 118 positives gets only ~44% local-threshold weight vs ~94% for 2,255). τ_global maximises micro-F_β=1.75 (recall weighted 3×). Heads with < ~20 positive calibration examples keep the shared threshold. Coordinate refinement: up to 3 regularised passes including paired adjustments for strongly coupled graph inputs, subject to Micro-P_OOF ≥ 0.91; the precision-floor default is 0.91 (Pareto frontier measured at P_micro ∈ {0.88, 0.90, 0.91, 0.93, 0.95} — 0.91 is a starting constraint, not optimal). **Freeze τ before touching Val-500.**

**Acceptance:** ≥ +3pp OOF exact match over independent per-head calibration; smaller gains are inconclusive. Calibrate thresholds **directly against Stage 2 section-set exact match** (with the precision-floor guardrail), not marginal per-head F1 — marginal optimisation under-recalls joint AND gates (0.75 × 0.75 = 0.56 joint recall). Do not let aggregate precision hide critical FPs in individual categories.

**Unverified item (see §9):** the 70% plan also says "temperature scaling first (single scalar T on validation NLL)". No `--temperature` flag appears in `calibrate_thresholds.py --help`; whether temperature scaling happens inside the script or is a separate manual step was NOT verified in this planning pass. The execution agent must confirm this from the script source before calibrating — do not assume it happened because thresholds.json exists.

**Ordering constraint:** calibration happens AFTER the full-set training and BEFORE the §6 G1 frozen-val backtest of the full checkpoint (thresholds change the decoded sections). The 2k/4k checkpoints are evaluated with argmax decode (no calibrated thresholds) — that is expected and must be noted when comparing curve points.

## §6 — Evaluation gates (in order; each maps to an exact command)

Run the gates in this order. A gate failure stops forward motion — see §7 for re-run vs data-fix. The harness for G1–G4 is `tests/integrated_backtest.py` (verified present, `--help` verified). **Note:** `scripts/backtest_laya.py` named in the task brief does **not** exist in this working copy — the harness is `tests/integrated_backtest.py`; do not call the non-existent path.

**G0 — Pre-flight (before ANY training or scoring; all CPU-safe except where noted). STOP the run if any fails.**

```bash
# Frozen split identity (old corpus; Lane 2 must supply the new corpus's frozen SHA):
sha256sum data/synthetic_v7_1/validation.jsonl
# Must equal 7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e
python3 scripts/train_v71_classifier.py --train-file <TRAIN_FILE> --val-file <VAL_FILE> --check-data-only
python3 scripts/check_ngram_leakage.py --corpus <TRAIN_FILE> --refs ground-truth/ground-truth-v2-hma27-A.json test-bank/brutal-bank-v1-frozen.json --out results/leakage-hardcore.json
# Gate: 0 shared word 8-grams vs every readable reference bank; max normalised TF cosine < 0.90.
# Sealed banks are checked ONLY through a blind hash index (--sealed-index) by a trusted
# operator — never by opening test-bank/sealed/*.json. If no sealed index exists, the
# sealed check is reported QUEUED (exit 2); the readable-reference checks still decide.
python3 scripts/check_graph_contract.py   # graph contract (A1)
python3 scripts/run_graph_oracle.py --gold <INDEPENDENT_GOLD> --gold-provenance independent  # oracle ceiling (A2)
python3 scripts/check_clause_supervision.py --train-file <TRAIN_FILE> --val-file <VAL_FILE>  # clause supervision (A3)
python3 src/laya_integrated.py --self-test   # integrated runtime, rule-based, no torch
```

Also verify the repo HEAD inside the kernel matches the pushed HEAD (the notebook prints it) and record `git rev-parse HEAD`, the kernel version number, and the corpus SHAs in the run log.

**G1 — Frozen synthetic validation (500).** Sanity gate, NOT the 70% proof — it measures in-distribution fit only.

```bash
python3 tests/integrated_backtest.py --mode classifier --suite validation \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_validation.json
# (also: --suite all runs G1–G4 in one command — see below; run per-suite first so a
#  failure is attributable, then --suite all for the filed record.)
```

Bar (70% plan Phase B): micro-R ≥ 0.90, micro-P ≥ 0.92, section-exact ≥ 0.78 (i.e. ≥ 390/500), silent-failure rate < 1% on validation (in-scope questions with zero sections). Plus the gate diagnostics: FN rate introduced by gating ≤ 2%; positive sibling-clause retention ≥ 98%; same-clause mixed-polarity accuracy ≥ 95%; explicit denial suppression ≥ 95%; combined-question requested-issue recall ≥ 92% (drop after combining ≤ 5pp); negation minimal-pair accuracy ≥ 95%; claimant-role accuracy ≥ 95%; mention-vs-request accuracy ≥ 95%; graph input contract coverage 100%. Run #1 reference: 499/500 — a high frozen-val number after the hardcore data rebuild means LESS than it did in Run #1 if the new corpus is still template-shaped; treat it as a sanity gate and move on to G2–G4.

**G2 — Kaanoon-28 (real phrasing, evaluation only, never tuned against).**

```bash
python3 tests/integrated_backtest.py --mode classifier --suite kaanoon \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_kaanoon.json
# Cross-check with the recall harness (never sealed; refuses test-bank paths):
python3 tests/recall_eval.py --suite kaanoon --json-out results/hardcore_recall_kaanoon.json
```

Bar: improvement over Run #1's 6/28 is required, but no fixed pass number is set in the 70% plan for Kaanoon alone — the binding bars are G5 (Human-300) and G6 (sealed). Record exact / micro-P / micro-R / silent and the per-question misses. The known failure pattern to watch: bnss-144 / pwdva-20 are top false negatives on Brutal but top false positives on Kaanoon — if that inversion persists, it is a Lane 2 minimal-pair problem (target it first in the next data round), not a threshold problem. **Never tune thresholds, data, or prompts against Kaanoon** — it is evaluation only; tuning against it converts it into training data.

**G3 — 16-Q regression (no regression allowed).**

```bash
python3 tests/integrated_backtest.py --mode classifier --suite 16q \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_16q.json
```

Bar: still **14/16** (the rule-based reference, misses H6 and H14). Run #1's classifier regressed this to 8/16 — a hardcore checkpoint that does not restore 14/16 FAILS G3 even if G1 looks good. Frozen hashes intact; unit suite green.

**G4 — Brutal-230 (known adversarial bank — regression check, NOT the target).**

```bash
python3 tests/integrated_backtest.py --mode classifier --suite brutal \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_brutal.json
```

Bar and honest discrepancy (record both numbers in the report): the integrated-harness rule-based reference measured on this VM is **210/230 (91.3%)**, while the v7 live run (a different code path, RTX) reported 230/230. G4's bar is **no regression vs the harness reference (≥ 210/230) with silent failures driven toward 0**; 230/230 through the harness is the aspiration, not the bar — do not report a harness 210/230 as "230/230" by citing the v7-live number. Run #1's classifier scored 114/230 here (silent 53) — the hardcore run must close most of that gap before G5 is meaningful. Brutal-230 at 100% would still NOT be evidence of generalisation (it is a known bank).

All four suites in one filed command (after the per-suite runs):

```bash
python3 tests/integrated_backtest.py --mode classifier --suite all \
    --checkpoint models/hardcore-full/best/model.pt \
    --json-out results/hardcore_backtest_classifier.json
python3 tests/integrated_backtest.py --mode rule-based --suite all \
    --json-out results/hardcore_backtest_rule_based.json   # baseline comparison, same run
```

**G5 — Human-300 gate (pre-sealed go/no-go; ALL must pass before any sealed GPU run is spent).**

- What: 300 independent human-written questions, 100 per language (English / Kannada script / Kanglish), fictional, by bilingual contributors + independent legal annotators; composition per language 35 ordinary single-issue / 25 multi-issue / 15 indirect-or-colloquial / 15 negation-scope-role-modality contrasts / 10 out-of-scope-or-ambiguous; coverage across all 11 legal issues. Authors work from the statutory task specification, NOT from existing question banks, observed classifier mistakes, or sealed-set distributions. Two independent annotators establish gold issues/facts/sections; disagreements adjudicated by an appropriately qualified reviewer.
- Bar: **≥ 80% exact per language** (≥ 80/100 each — 80/100 gives a 95% Wilson lower bound of 71.1%; 70/100 gives only 60.4%, which is why the ≥75%-overall / ≥70%-per-language relaxation is REJECTED). Also: silent-failure rate ≤ 1.0% and out-of-scope / negated-clause FP rate ≤ 5.0%.
- **Status: Human-300 DOES NOT EXIST YET** (no file under `data/` or `test-bank/` was found in this planning pass). G5 cannot run until Phase D delivers it. The exact scoring command is therefore TBD — expected form is the integrated harness with a new suite once Phase D lands it; do NOT invent a file path. **Do not inspect Human-300 errors to repeatedly optimise the model and then reuse it as an independent release gate** — once tuned against, it becomes development data and a fresh confirmation set is necessary.
- Also required before sealed: the pre-sealed checklist from the 70% plan §5 (graph oracle 100% on validated scenarios → grouped OOF ≥ 75% exact → Val-500 ≥ 80% exact → named contrast diagnostics → Human-300 ≥ 80% per language → sealed ≥ 70% exact).

**G6 — Sealed re-run (ONLY after G5 passes; separate session; frozen checkpoint).**

- Sets (never opened — this plan lists only their names and counts, which the task brief already states): `test-bank/sealed/sealed-fresh-20.json` (20), `test-bank/sealed/sealed-kannada-8.json` (8).
- Targets: **Fresh-20 ≥ 14/20 (70%), Kannada-8 ≥ 6/8 (75%); combined 20/28 (71.4%)**.
- **There is deliberately NO sealed cell in the training notebook and NO sealed command in this plan's runbook** — the sealed re-run happens in a separate session on the frozen checkpoint, after G5 passes. **Open item (see §9):** no sealed-capable eval script was verified in this working copy — `tests/integrated_backtest.py` refuses any sealed suite and `tests/recall_eval.py` refuses any path containing `sealed`/`test-bank`. The coordinator must supply or verify the sealed-run mechanism before G6; do not improvise one by editing a harness to accept sealed paths.
- **Disclosure rule (mandatory in the G6 report):** the aggregate sealed results have already informed development priorities — disclose that adaptive exposure. Even at minimum passing counts, Fresh-20 14/20 → Wilson 48.1–85.5%, Kannada-8 6/8 → 40.9–92.9%, combined 20/28 → 52.9–84.8%: the requested ≥70% sample accuracy is measured, but population accuracy ≥70% is NOT statistically established. Neither sealed set measures Kanglish; the Human-300 gate partly addresses that.
- Also re-run at G6 time: Brutal-230, 16-Q, latency (mean per-question time vs the 15 s gate — GPU run only), and the full unit suite.

## §7 — Checkpoints, logging, and failure / rollback rules

### What must be saved (per run, per subset)

- `models/hardcore-{2k,4k,full}/best/model.pt` + `config.json` + `label_maps.json` (+ `thresholds.json` added by §5 to the full checkpoint only), `last/`, `train_log.jsonl`, `data_report.json`, `oof-preds.jsonl` (full only).
- `results/hardcore_backtest_*.json` (per-suite + `--suite all`, classifier + rule-based), `results/leakage-hardcore.json`, `/tmp/smoke_backbones_a.json` + `/tmp/smoke_backbones_b.json` (copy these out of `/tmp` into `results/` before the kernel ends — Kaggle output download is the only way they survive), `/tmp/vram_smoke.json` (same).
- Run log (one file, `results/hardcore-run-log.md`): every command run, repo HEAD, kernel version, corpus file SHAs + record counts, backbone + licence verification lines, VRAM sweep table, learning-curve table (subset → epochs logged → best mean val macro-F1 → frozen-val exact), calibration κ comparison, and every gate result with its exact command. If a number is log-derived only (checkpoint not downloaded), say so — never present a log line as a file-verified number.
- Download outputs with §1.2 to `~/workspace/kaggle-output-hardcore` and verify the checkpoints exist on disk before declaring the run complete. Run #1's artifacts were never downloaded — do not repeat that.

### What stops the run (STOP — do not continue to the next step)

| Trigger | Action |
|---|---|
| Frozen validation SHA mismatch (`sha256sum` ≠ `7640d067…` for the old corpus; ≠ Lane 2's frozen SHA for the new corpus) | STOP. Do not train or score. Reconcile the split first. |
| `--check-data-only` fails, or train/val counts ≠ Lane 2's manifest | STOP. Data fix required (§7 re-run vs data-fix table). |
| Leakage gate fails (any shared 8-gram vs a readable bank, or cosine ≥ 0.90) | STOP. Data fix required. Never train on a leaking corpus. |
| Any backbone licence UNVERIFIED in the smoke log | STOP for that backbone. Do not train on it until resolved. |
| VRAM smoke fails (OOM at 8 with no fitting size, loss does not decrease, annotated labels lost to truncation) | STOP. Apply the §4.3 fallback ladder; if the ladder fails, STOP and escalate — do not train blind. |
| Loss NaN / exploding, or train loss does not decrease over the first epoch | STOP the subset. Check lr / data / label encoding; do not let it run to epoch 4 hoping it recovers. |
| Early-stopping fires at epoch 1–2 with val macro-F1 far below the previous subset's | STOP the curve. Diagnose before the next subset (likely a data or backbone problem, not a need for more data). |
| G3 regression (16-Q < 14/16) or G4 collapse on the full checkpoint | STOP forward motion to G5/G6. Diagnose by head/cluster/language (§7 table). |
| Kernel FAILED status, or logs stop mid-subset with no error | Do NOT re-push blindly. Read the full logs, find the failing cell, fix the cause, then re-push as a new kernel version. |

### Re-run vs data fix (decision table)

| Observation | Response |
|---|---|
| Plumbing failure (OOM with a known fallback, transient Kaggle error, wrong path/HEAD, smoke script bug) | **Re-run** the affected step only, with the fix, same data. Record the failed attempt in the run log. |
| Backbone smoke winner is wrong at the 2k step (a language slice collapses, tokenizer fertility is pathological) | **Re-run** the 2k step on the runner-up backbone; update the smoke record. Do not carry a bad backbone through the whole curve. |
| Loss choice is wrong (weighted CE plateaus; rare-state precision collapses) | **Re-run** the affected subset with the `focal_ce` challenger (γ grid {0,1,2}) — one variable changed, everything else fixed. |
| Calibration gains < +3pp OOF exact, or thresholds push precision below the 0.91 floor | **Re-run** calibration with a different κ / precision floor from the §5 grid. If no κ helps, the problem is the model or the data, not the thresholds — stop tuning thresholds. |
| Learning curve flat (< 2pp from 4k → full) | **Data fix, not a re-run.** Diagnose labels, graph inputs, model capacity, and domain mismatch before expanding. Do NOT just add 20k repetitive templates — both consultations agree repetitive volume can still sit below 70%. |
| Synthetic improves but Kaanoon / Human-300 stagnates | **Data fix (Lane 2).** Prioritise narrative realism / scenario-based diversity; more epochs or more of the same templates will not help. |
| Per-head recall collapses on a high-fan-out fact (joint_property, coercive_eviction_or_lockout, residence_claim, custody_claim, minor_child — each unlocks ≥ 2 sections) | **Data fix + loss weighting.** These five are gated individually (recall ≥ 0.88 each in the 70% plan); weight their loss 1.5× and lower their activation thresholds in the next data round. |
| Graph-exact flat while per-head F1 rises | **Joint decoding / calibration fix** (§5), not more training. |
| Sealed gate G6 fails after G5 passed | **Do NOT re-tune on sealed.** Record the result with the §6 disclosure. The next step is a new data round (Phase C error mining from the NON-sealed gates) and a fresh Human-300 confirmation set — never a sealed-driven patch. |

### Rollback

- Every subset keeps its own `best/` checkpoint; rolling back means re-pointing `--checkpoint` / `--eval-checkpoint` at an earlier subset's `best/model.pt` — never delete a subset's checkpoint to "save space" mid-run.
- If the hardcore full checkpoint is worse than Run #1's 7.5k checkpoint on G2–G4, the Run #1 checkpoint remains the filed baseline (its numbers are log-derived; say so). Do not overwrite `models/v71-classifier-*` — the hardcore dirs are separate precisely so rollback is a pointer change, not a recovery operation.
- If a kernel push corrupts the kernel directory, the repo notebook + this plan rebuild it ( §1.3) — the kernel directory is a derived artifact, not the source of truth.

## §8 — Sequenced runbook (execution order)

1. Confirm the Kaggle route with the coordinator (§0 conflict note) + check remaining GPU quota.
2. Collect Lane 1 keywords and Lane 2 corpus paths; substitute `<TRAIN_FILE>` / `<VAL_FILE>`; record the new corpus manifest + SHAs.
3. G0 pre-flight (§6): frozen SHA, `--check-data-only`, leakage gate, graph contract, oracle, clause supervision, integrated self-test. All must pass.
4. VRAM smoke (§4.3) on the §2 winner's backbone — actually run it BEFORE the backbone smoke's Part (b) if time is short, since an OOM invalidates the whole curve regardless of backbone.
5. Backbone smoke Part (a) → Part (b) (§2); name the winner by worst-language exact; record licences.
6. Curve: 2k → eval → 4k → eval → full (§3.1 gates at each step). If the smoke winner fails at 2k under `--bf16`, re-run 2k on the runner-up before proceeding.
7. OOF dump + calibration (§5) on the full checkpoint only; freeze thresholds.
8. Gates G1 → G2 → G3 → G4 (per-suite, then `--suite all` + rule-based baseline) (§6).
9. G5 Human-300 — ONLY when Phase D has delivered it; all per-language bars must pass.
10. G6 sealed re-run — separate session, frozen checkpoint, with the §6 disclosure. Download all outputs (§1.2) and file the run log (§7) before declaring anything complete.

## §9 — What this lane could NOT verify (open items for the coordinator)

1. **`docs/kaggle-cli-api.md` does not exist** in this working copy (the task brief said "if present"). The Kaggle commands here come from `~/workspace/custom-connectors/custom.kaggle/CONNECTOR.md` (verified) and the Run #1 training-process log (verified). If a `docs/kaggle-cli-api.md` exists elsewhere, reconcile it with §1 before pushing.
2. **`scripts/backtest_laya.py` does not exist.** The eval harness is `tests/integrated_backtest.py` (verified, `--help` verified). Any other lane referencing `backtest_laya.py` must be corrected to the harness path.
3. **Human-300 does not exist yet.** No file under `data/` or `test-bank/`; G5 has no runnable command until Phase D delivers the set and its harness suite. Do not invent a path.
4. **No sealed-capable eval script was verified.** `tests/integrated_backtest.py` refuses sealed suites; `tests/recall_eval.py` refuses any path containing `sealed`/`test-bank`. The G6 mechanism must be supplied/verified by the coordinator — do not improvise it by editing a harness to accept sealed paths.
5. **Temperature scaling (plan: "single scalar T on validation NLL, first") has no flag in `calibrate_thresholds.py --help`.** Confirm from the script source whether it is internal or a separate manual step before calibrating.
6. **VRAM numbers in §4.2 are estimates**, not measurements. The binding evidence is the `vram_smoke.py` sweep on the real GPU. The script's own gate (< 6.5 GB at micro-batch 8) and its sweep (1, 2, 4, 8) were verified in source; the per-component GB figures were computed here from the 307M parameter count and must be replaced by measured peaks in the run log.
7. **New-corpus paths, record counts, and frozen SHA are TBD** (Lanes 1–2). Every `<TRAIN_FILE>` / `<VAL_FILE>` / `full-N` in this plan is a parameter until Lane 2 lands. The grouped-split files (`data/synthetic_v7_1_grouped_v2/grouped_train.jsonl` 7,470 / `grouped_dev.jsonl` 530) exist, but whether the hardcore run uses them or Lane 2's new grouped files is an A5/Lane 2 decision, not this lane's.
8. **Remaining Kaggle GPU quota was not checked** in this planning pass (the account quota is 30 GPU hours/week; Run #1's consumption is not itemised in the logs read). Check before pushing.
9. **The hardcore kernel notebook does not exist yet.** Run #1's kernel notebook is the verified template (§1.3); the hardcore adaptation (Lane 2 paths + smoke winner + `CPU_SMOKE_TEST = False`) is execution-session work, not done here.
10. **Route conflict (§0):** the 70% plan and the repo notebook say Colab-only; the 2026-11-29 ~20:05 IST instruction says Kaggle CLI. This plan follows Kaggle per the task brief. Coordinator confirmation required before the push.
11. **Sealed files were not opened** (per the hard rule). Only their filenames/counts, already stated in the task brief and the notebook, are used here. No sealed content appears in this plan.

## Sources verified for this plan (2026-11-29, this VM)

- `~/workspace/custom-connectors/custom.kaggle/CONNECTOR.md` — CLI 2.2.5, wrapper path, token location, quota, Run #1 push/status/logs/output pattern, /tmp gotcha.
- `scripts/train_v71_classifier.py --help` + docstring — backbones, loss choices (ASL absent), epochs ≤ 4, batch/grad-accum, lr, max_seq_len 320, `--class-weights` (β 0.999 / unknown 0.25 / cap 8×), `--check-data-only`, `--eval-checkpoint`, `--dump-predictions` (train only), outputs layout.
- `scripts/smoke_backbones.py --help` + source — 3 backbones, Part (a)/(b), grouped block-signature holdout, `--fp16` in Part (b), worst-language selection rule, licence re-verification.
- `scripts/vram_smoke.py --help` + source — sweep (1, 2, 4, 8), < 6.5 GB gate, loss-decrease check, truncation audit (0 labels lost), exit codes.
- `scripts/calibrate_thresholds.py --help` — OOF on train only, κ ∈ {50, 150, 300}, precision floor 0.91, max 3 passes, refuses validation files.
- `scripts/check_ngram_leakage.py`, `scripts/check_clause_supervision.py`, `scripts/run_graph_oracle.py`, `scripts/check_graph_contract.py` — `--help` verified.
- `tests/integrated_backtest.py --help` — `--mode {auto,rule-based,classifier}`, `--suite {all,validation,kaanoon,16q,brutal}`, sealed refused.
- `tests/recall_eval.py --help` — `--suite {synthetic,kaanoon}`, never sealed, refuses `sealed`/`test-bank` paths.
- `notebooks/laya_v71_train_backtest.ipynb` (21 cells) vs `~/workspace/kaggle-kernel/notebookc0ca5cf1b2/notebookc0ca5cf1b2.ipynb` (21 cells) — diffed; only `CPU_SMOKE_TEST`, `/kaggle/working` path, and SKIP-string edits.
- `docs/70-percent-plan.md` §§2–3, 5–6 — Phase A gates, FALLBACK-2 config, loss amendment, learning-curve decision rules, calibration formula, Phase B acceptance gates, Human-300 gate, sealed targets + disclosure.
- `data/synthetic_v7_1/manifest.json` — train 7,500 / val 500, frozen sha256 `7640d067…`, language split; `wc -l` verified: train 7,500, val 500, grouped_train 7,470, grouped_dev 530, Kaanoon heldout 28.
- Kaggle CLI live check: `kernels list --mine` and `kernels status knnivedhbhat/notebookc0ca5cf1b2` → `KernelWorkerStatus.COMPLETE`.
- Training-process log (`workspace/goals/english-family-law-chatbot-retest/files/laya-graph/training-process-log.md`, Attempt 6) — Run #1 results, all log-derived.

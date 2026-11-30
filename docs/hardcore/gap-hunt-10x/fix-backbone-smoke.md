# Fix Lane 4 — Backbone smoke prep (MuRIL vs mmBERT)

- **Lane:** Fix Lane 4 (backbone smoke prep), Laya 10x accuracy push, ordered 2026-11-30 ~06:23 IST, escalated ~07:49 IST to 10+ lanes
- **Date:** 2026-11-30
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only — no GitHub push possible)
- **Plan source:** `workspace/goals/english-family-law-chatbot-retest/files/laya-graph/hardcore-finetune-plan.md` §3.2 (backbone smoke), §3.4.1 (VRAM smoke), §3.5 (2k re-confirmation)
- **Lane F refs:** `lane-f.md` §1.4 D17/D18 (backbone note UNVERIFIED; 0 proven graph-ceiling items in Run #1)
- **Guardrails kept:** no file under `test-bank/sealed/` opened. No corpus, graph, or loader file modified. No `git commit`. **No smoke result is claimed anywhere in this report — there is no GPU on this VM and no smoke score was measured.**

## §0 — Result

The backbone smoke test is **ready to run on Kaggle T4** and **fully verified as far as CPU allows**. Three new files, all untracked, left uncommitted for the coordinator:

| File | What it is |
|---|---|
| `scripts/smoke_backbone_10x.py` | Kaggle wrapper: config validation, `--dry-run-cpu` verification, full GPU run (VRAM smoke → part (a) → part (b) → post-smoke evals → decision). Fails loudly, never fakes a number. |
| `scripts/smoke_backbone_10x_config.json` | The smoke config: backbones, identical hyperparameters, corpus paths, binding decision criteria, VRAM gates, Kaggle procedure. |
| `docs/hardcore/gap-hunt-10x/smoke_dry_run_cpu.json` | Machine-readable output of the CPU dry run (exit 0). |

**What is NOT done:** no GPU smoke score exists. Part (a) tokenizer audit, part (b) 1-epoch smoke-F1, VRAM measurements, Kaanoon/Brutal/16-Q evals, and the winner decision all remain GPU-only and are listed in §5.

## §1 — What the smoke is (from the plan, not invented)

Three candidates, all already accepted by `scripts/train_v71_classifier.py --backbone` (verified via `--help` on this VM):

| Backbone | Licence (expected; re-verified at run time via HF Hub API) | Notes |
|---|---|---|
| `jhu-clsp/mmBERT-base` | MIT | 307M params, 1,833 languages; Run #1 backbone |
| `google/muril-base-cased` | Apache-2.0 | Indian-language focus, transliteration-aware — the Kanglish challenger |
| `FacebookAI/xlm-roberta-base` | MIT | Multilingual baseline |

**Part (a) — tokenizer audit** (`scripts/smoke_backbones.py --part a`): fertility (tokens/whitespace word, median + p95) per language (en / kn / kn_roman), length inflation vs English, truncation rate at max_seq_len 320, evidence retention (fraction of annotated spans fully inside the first 320 tokens). Needs transformers only.

**Part (b) — 1-fold smoke-F1** (`--part b --n-train 2000 --epochs 1`): all three backbones on the SAME grouped 2,000-example subset, identical exposure, loss, and partitions; per-language section-exact via Graph v4. Training flags (identical for all three): `--batch-size 4 --grad-accum 2 --lr 2e-5 --max-seq-len 320 --max-clauses 8 --grad-checkpoint --seed 42`, `--fp16` (see the discrepancy note in §4).

**Post-smoke evals (added by this lane, per the task):** each RUN backbone's best checkpoint is additionally scored on the fixed dev `data/synthetic_v8/dev.jsonl` (617, val macro-F1 + section-exact), Kaanoon-28 (section-exact), Brutal-230 and 16-Q (via `tests/integrated_backtest.py --mode classifier --suite brutal|16q`). These are sanity/tie-break context, not the decision metric — see §3.

### §1.1 The plan's L3-2 blocker is already fixed — verified, not assumed

The plan (§3.2) records a BLOCKER: part (b)'s grouping collapsed on v8 because it grouped by `meta.blocks`, which Lane 2 deleted — every v8 record got the single empty signature `()`. **That blocker no longer exists in this working copy.** `scripts/smoke_backbones.py` was rewritten (Lane C rewrite, 2026-11-29) to group by `scenario_family_id` (top-level or `meta.scenario_family_id`), with a `meta.blocks` fallback for v7.1-shaped records and a singleton key for records with neither. Verified in the dry run (§2.1): grouping on `tier1_10x.jsonl` is `scenario_family_id`, 30 groups, 5 dev groups held out, 2,000 train / 750 dev. No change to `smoke_backbones.py` was needed from this lane.

## §2 — What was verified on CPU (measured, with commands)

Environment: this VM, Python 3.12.3, **no torch, no transformers, no GPU** (`import torch` and `import transformers` both fail). Everything below ran here and is reproducible with one command:

```bash
python3 scripts/smoke_backbone_10x.py --dry-run-cpu \
    --out docs/hardcore/gap-hunt-10x/smoke_dry_run_cpu.json   # exit 0
```

### §2.1 Grouped split (the L3-2 check)

`split_grouped_holdout` on `data/synthetic_v8/tier1_10x.jsonl` (4,200 records):

| | Value |
|---|---|
| Grouping | `scenario_family_id` ✓ |
| Groups | 30 (largest family 252 records) |
| Dev groups held out (every 7th) | 5 → 750 dev records |
| Train (capped) | 2,000 |
| Train langs en / kn / kn_roman | 794 / 608 / 598 |
| Dev langs en / kn / kn_roman | 291 / 240 / 219 |

**Caveat (real, record it):** tier1 has only 30 scenario families, so the smoke dev is 5 whole families (750 records) — and the per-language dev rates rest on 219–291 records each. That is thin for a 3pp decision margin; it is one more reason the smoke is a gate, not a verdict, and why §3 requires a repeat on a <3pp gap. On the merged corpus (many more families) this thinness should shrink — re-check the group/dev counts in the dry run after the corpus switch (§4).

### §2.2 Data loading + label encoding for both tokenizers' shared path

- `scripts/train_v71_classifier.py --train-file data/synthetic_v8/tier1_10x.jsonl --val-file data/synthetic_v8/dev.jsonl --check-data-only` → **OK: train=4200 val=617, 0 malformed facts** (22,702 bound facts loaded). Exit 0, no torch needed. (Fix Lane 4 / P3 reported the same; re-verified here.)
- `load_corpus_jsonl` + `encode_labels` on all 4,200 train + 617 val records: **0 failures**. Label vectors are the current sizes (see §2.4).
- Kaanoon file loads through the same loader: `data/kaanoon_eval/heldout.jsonl` → **28 records, all EN** (load check only — no score without a GPU).

### §2.3 Metric computation on dummy/small outputs

`score_label_predictions` + `recall_eval.score_predictions` on the first 200 dev records, with predictions built in `predict_text()` format:

| Dummy input | mean macro-F1 (issue+fact) | Section-exact |
|---|---|---|
| Perfect predictions (gold copied) | **0.875** | 200/200 = 1.0 |
| Null predictions (all `uncertain` / `unknown`, gold enums) | 0.2339 | — (not computed; null labels are not a section predictor) |

**Metric quirk, verified and important:** perfect predictions score **0.875, not 1.0**, on macro-F1. `_head_scores` counts every class absent from the scored slice as F1 0 (e.g. a 3-record single-class head scores macro-F1 0.25 despite micro-F1 1.0). Consequence, written into the config and the wrapper: **compare macro-F1 ONLY across backbones on the SAME dev set** — never against 1.0, and never against Run #1 numbers computed on a different split. Section-exact does not have this quirk (perfect labels → 200/200).

### §2.4 Label-space change vs Run #1 (found by the dry run, not assumed)

The current loader's label space is **12 issues / 64 facts / 7 enums** — `judicial_separation` is now a 12th issue, and the enums add `governing_act`, `child_age_band`, `lived_apart_duration`, `issuing_statute` to the original 3. Run #1's `label_maps.json` is 11 / 28 / 3. **The smoke trains the current head sizes; Run #1's mmBERT checkpoint cannot be dropped into the current eval path as-is.** Any comparison of a new smoke checkpoint against the Run #1 checkpoint must go through section-exact on the same eval sets, not through label-space metrics.

### §2.5 Fail-loud probes (all must raise — all did)

| Probe | Result |
|---|---|
| Missing train file (`load_raw_jsonl` on a nonexistent path) | `FileNotFoundError` raised ✓ |
| Missing checkpoint (`evaluate_checkpoint` on `models/does-not-exist/best/model.pt`) | `RuntimeError` raised ("torch/transformers are not installed on this VM…") ✓ — no fake score |
| Missing tokenizer/config (`scripts/smoke_backbones.py --part b` on this VM) | Exit **2**, prints "CODE READY, RUN ON COLAB… No numbers are reported from this VM" ✓ |
| VRAM smoke on CPU (`scripts/vram_smoke_v8.py --backbone google/muril-base-cased …`) | Loud error: "torch is NOT installed on this machine. VRAM smoke needs a GPU…" ✓ — no VRAM number |
| Bad config: unknown backbone | `ValueError` raised, names the allowed three ✓ |
| Bad config: train file path does not exist | `FileNotFoundError` raised, names the path ✓ |
| Bad config: config file itself missing | `FileNotFoundError` raised ✓ |

### §2.6 Decision-function self-test (pure python, in the dry-run report)

`decide()` in `scripts/smoke_backbone_10x.py` was exercised on synthetic inputs (no GPU needed):

| Case | Input (worst-language rates) | Output |
|---|---|---|
| Clear winner | a 0.60, b 0.50 | **WINNER: a** |
| Tie | a 0.60, b 0.59 (gap 1pp < 3pp) | **INCONCLUSIVE** — repeat with more seeds/data |
| One NOT-RUN | a 0.60 RUN, b NOT-RUN | **PROVISIONAL-WINNER: a** — full run must not start without coordinator sign-off |
| Top backbone licence UNVERIFIED | a 0.60 UNVERIFIED, b 0.50 MATCH | **NO-DECISION** |
| All NOT-RUN | — | **NO-DECISION** |

**Bug found and fixed by the self-test:** the first dry run read the config margin `3.0` (percentage points) as a 0–1 rate, so even a 10pp gap returned INCONCLUSIVE. Fixed in `load_config` (values > 1 are divided by 100); the self-test now returns WINNER on the clear-winner case. The fix is in the shipped script; the filed dry-run JSON is from the post-fix run.

## §3 — Decision criteria (binding, from plan §3.2 — not invented)

- **Primary:** highest **worst-language** section-exact rate on the grouped smoke dev (part b). Worst language = min over en / kn / kn_roman.
- **Margin:** if the top two differ by **< ~3pp, the smoke is INCONCLUSIVE** — repeat with more seeds (43, 44) and/or a larger n-train (4000). Do not declare a winner on a <3pp gap.
- **Licence:** do not train on a backbone whose licence was not confirmed in the run log (the script re-verifies via the HF Hub API and marks it UNVERIFIED otherwise).
- **Secondary metrics (context only):** fixed-dev 617 section-exact + val macro-F1, Kaanoon-28, Brutal-230, 16-Q. They do **not** override the primary metric when the primary gap is ≥ 3pp. If the primary is inconclusive AND the secondaries all point the same way by ≥ 3pp, that is evidence for the repeat run, not a substitute for it.
- **Smoke is a gate, not a verdict:** part (b) is a 1-epoch, 2k-example compatibility check. It gates the full run; it does not replace the §3.5 learning curve.
- **Fallback if one backbone fails to load/train:** that backbone is reported **NOT-RUN with the exact error — no number is faked**. Fix the cause, re-run the smoke for that backbone alone on the identical split, then decide. If it still fails, escalate to the coordinator; do not silently drop it — MuRIL vs mmBERT is decision-relevant prior evidence (§6), so a winner declared over a NOT-RUN backbone is at most PROVISIONAL and the full run must not start on it without coordinator sign-off.
- **VRAM fallback ladder (plan §3.4.1, in order):** (a) `--batch-size 4 --grad-accum 4` (same effective batch 16, only those two flags changed); (b) `--freeze-backbone` (heads only — a controlled degradation, record as such); (c) `--lora` (needs `peft`, rank 8 on attention projections only; a LoRA checkpoint MUST be merged with `--merge-lora CKPT OUT` before evaluation). An OOM at micro-batch 8 is a GATE FAILURE for the target, not a reason to silently shrink the batch — the run log must name the largest fitting size.

## §4 — Exact Kaggle procedure for the smoke run

### §4.1 Inputs (switch the corpus before pushing)

The config's `train_file_dry_run` is `data/synthetic_v8/tier1_10x.jsonl` — **dry-run prep only**. The smoke run itself must use the **new merged corpus once Lane 1 rebuilds it** (tier1 + tier2 + tier3 + the v8 post-F4 base, as rebuilt). Switch procedure (mechanical, no judgment):

1. Replace `corpus.train_file_dry_run` in `scripts/smoke_backbone_10x_config.json` with the merged path (keep `val_file` = `data/synthetic_v8/dev.jsonl` unless Lane 1's rebuild replaces the dev — if it does, update `val_file` too and re-verify disjointness).
2. Re-run `python3 scripts/smoke_backbone_10x.py --dry-run-cpu` and confirm: grouping is `scenario_family_id`, 0 shared `scenario_family_id` between train and val, label encoding 0 failures.
3. Only then push. **Do not push a smoke run on tier1 alone as the backbone decision** — tier1 covers Tier 1 clusters only (no Tier 2/3, no SMA / personal-law records), so a tier1-only winner would be conditional on that slice.

Also confirm before pushing: remaining Kaggle GPU quota (30 GPU h/week on account `knnivedhbhat` — not verified in any lane) and that `kernel-metadata.json` still reads `id knnivedhbhat/notebookc0ca5cf1b2`, `enable_gpu: true`, `enable_internet: true` (internet must stay ON: backbones download from Hugging Face at run time).

### §4.2 Commands (Kaggle, per plan §3.1)

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels list --mine --page-size 5        # token check
# Push the hardcore kernel (repo notebook adapted per plan §3.1: CPU_SMOKE_TEST=False,
# /kaggle/working/laya-family-law paths, smoke winner applied only AFTER §3 decides it —
# the kernel pushed for the SMOKE must not pre-commit a backbone).
$K kernels push -p ~/workspace/kaggle-kernel/notebookc0ca5cf1b2 --accelerator NvidiaTeslaT4
# Poll only via status / logs / output:
$K kernels status knnivedhbhat/notebookc0ca5cf1b2
$K kernels logs   knnivedhbhat/notebookc0ca5cf1b2
$K kernels output -k knnivedhbhat/notebookc0ca5cf1b2 -p ~/workspace/kaggle-output-hardcore
```

Inside the kernel, in order (the wrapper does all of this; the commands below are what it runs, for the run log):

```bash
# 0. VRAM smoke per backbone (plan §3.4.1, v8-aware script — do NOT use scripts/vram_smoke.py,
#    which does not understand v8 records). Gates: peak < 6.5 GB at micro-batch 8;
#    largest fitting micro-batch 8; loss decreases on the 32-example probe;
#    0 annotated labels lost to truncation.
python3 scripts/vram_smoke_v8.py --backbone <BACKBONE> \
    --train-file <MERGED_TRAIN_FILE> --max-seq-len 320 \
    --json-out /kaggle/working/smoke_10x/vram_<BACKBONE>.json

# 1. Part (a) tokenizer audit (all three backbones).
python3 scripts/smoke_backbones.py --part a \
    --train-file <MERGED_TRAIN_FILE> --val-file data/synthetic_v8/dev.jsonl \
    --json-out /kaggle/working/smoke_10x/smoke_a.json

# 2. Part (b) 1-epoch smoke-F1 (identical flags for all three backbones).
python3 scripts/smoke_backbones.py --part b --n-train 2000 --epochs 1 \
    --train-file <MERGED_TRAIN_FILE> --val-file data/synthetic_v8/dev.jsonl \
    --json-out /kaggle/working/smoke_10x/smoke_b.json

# 3. Post-smoke evals per RUN backbone (wrapper step; per-backbone checkpoint
#    from the part (b) work dir). Kaanoon-28 + fixed dev via evaluate_checkpoint;
#    Brutal-230 + 16-Q via the integrated backtest:
python3 tests/integrated_backtest.py --mode classifier --checkpoint <CKPT> \
    --suite brutal --json-out /kaggle/working/smoke_10x/backtest_brutal_<BACKBONE>.json
python3 tests/integrated_backtest.py --mode classifier --checkpoint <CKPT> \
    --suite 16q --json-out /kaggle/working/smoke_10x/backtest_16q_<BACKBONE>.json

# Or run the whole sequence with one command (recommended — it enforces the order,
# the identical flags, the fail-loud behaviour, and the §3 decision rule):
python3 scripts/smoke_backbone_10x.py \
    --config scripts/smoke_backbone_10x_config.json \
    --work-dir /kaggle/working/smoke_10x \
    --out /kaggle/working/smoke_10x/report.json
```

**Expected runtime:** ~20 min for part (b) (plan §3.2) + minutes for part (a) and the VRAM smokes + ~10–15 min for the post-smoke evals. Budget ~1 GPU-hour total. Do not assume a duration — record actual wall-clock in the report. Download the report + JSONs to `~/workspace/kaggle-output-hardcore/smoke_10x/` (new dir; never `/tmp` — 512M tmpfs — and never the Run #1 dir).

### §4.3 Known discrepancy to log, not silently fix

Part (b) trains with `--fp16` while the full run (§3.3) uses `--bf16` (plan §3.2, recorded). **The smoke winner must be re-confirmed under `--bf16` at the 2k full-run step (§3.5)** before committing to the 4k/full curve. If the 2k bf16 step contradicts the smoke (e.g. a language slice collapses), stop and re-examine the smoke — do not push on.

## §5 — What remains GPU-only (not verified, not claimed)

| # | Item | Needs |
|---|---|---|
| 1 | VRAM smoke per backbone (peak at micro-batch 8, largest fitting size, loss-decrease probe, truncation audit) | T4 + torch (`scripts/vram_smoke_v8.py`) |
| 2 | Part (a) tokenizer audit (fertility, truncation, span retention) | transformers |
| 3 | Part (b) smoke-F1 for mmBERT / MuRIL / XLM-R (the actual comparison) | torch + GPU |
| 4 | Post-smoke evals: fixed dev 617, Kaanoon-28, Brutal-230, 16-Q per backbone | GPU checkpoints from (3) |
| 5 | Winner decision on measured numbers (apply §3) | (3) + (4) |
| 6 | Licence re-verification via HF Hub API at run time | internet on the kernel |
| 7 | Merged-corpus switch (§4.1) + dry-run re-verification on it | Lane 1 rebuild landing first |

## §6 — Backbone evidence baseline (honest, with provenance)

No number below is a smoke result. Both backbones' prior numbers come from *different* runs on *different* data, and are stated only so the smoke has a prior to test — not a winner to confirm.

### mmBERT — Run #1 (the measured baseline)

- **Run:** Kaggle kernel `knnivedhbhat/notebookc0ca5cf1b2`, pushed 2026-11-28 22:52 IST, `--accelerator NvidiaTeslaT4`, status COMPLETE (last run 2026-11-28 17:22:27 UTC). Backbone `jhu-clsp/mmBERT-base`, full fine-tuning, 4 epochs.
- **Corpus:** 7.5k v7.1 template records (train 7,500 / frozen val 500).
- **Measured (recomputed from the per-row prediction dumps by Lane D, verified by Lane F D1):** frozen-500 **499/500 (99.8%)**; Kaanoon-28 **6/28 (21.4%)**; 16-Q **8/16 (50.0%)**; Brutal-230 **114/230 (49.6%, silent 53)**. Best mean val macro-F1 (issue+fact) at 7.5k: **0.9888**. Rule-based in the same harness: Kaanoon 14/28, 16-Q 14/16, Brutal 215/230 (harness reference; the C1 integrated-runtime reference is 210/230 — do not report a classifier Brutal number against 230/230 as if that were the harness baseline).
- **Caveat:** frozen-500 is a leaky template proxy (500/500 validation items share a block signature with train); 499/500 measures template fit, not real accuracy. The real-set numbers are the ones the smoke must beat on the new corpus.

### MuRIL — another agent's run (log-reported, NOT reproduced here)

- **Source:** `~/workspace/kaggle-output-v1/laya-family-law/results/v71-muril-10x-report.md` (other agent's Windows run, NVIDIA RTX 5050, bf16, 4 epochs, `pool_mode="mean_ln"`; 8,084 balanced train rows; 498 block-disjoint grouped-dev rows) + `results/laya_v71_muril_auto.json`.
- **Stated there (not verified by Lane D or Lane F — Lane F D17 marks this UNVERIFIED):** pure MuRIL Brutal-230 **129/230 (56.1%)**, 16-Q **10/16 (62.5%)**, grouped-dev 374/498 (75.10%), frozen-500 493/500, Kaanoon-28 **8/28 (28.6%)**. Hybrid auto (MuRIL + rule-based fallback) Brutal **227/230**, 16-Q 14/16, grouped-dev 418/498.
- **How to cite it:** "pure MuRIL 129/230 beats pure mmBERT 114/230 on Brutal **in two different runs on different corpora**" — a reason to run the smoke, not a result of it. **Do not cite the hybrid 227/230 as verified** (Lane F D17: the run is not reproduced here; the claim that its 3 Brutal misses are exactly the C13 both-fails follows only if the hybrid numbers hold). The hybrid number plays no role in the smoke: the smoke compares pure backbones only.
- **Why the question is unsettled:** 129 vs 114 is a 15-item gap on one suite, measured under different training data (balanced 8,084 vs template 7,500), different hardware, and different eval paths — and both are ~100 items behind rule-based on Brutal (Lane D §7: "A backbone swap does not touch any cluster in §6"). The smoke settles it on the same data, same flags, same split — or it does not settle it, and the tie rule (§3) applies.

## §7 — Open items for the coordinator / other lanes

1. **Merged corpus (Lane 1):** the smoke cannot run until the rebuild lands and §4.1 is followed. Tier1 alone (4,200 records, 30 families) is dry-run prep, not the decision corpus.
2. **Kannada native-speaker check (still open, C13 `kannada_check_needed`):** Tier 1/3 Kannada text is fragment-bank Kannada, not native-speaker reviewed. A MuRIL win driven by the Kannada slice should be read with that caveat until the check lands.
3. **hma-13/13b label decision (PC-5, still open):** the smoke trains `hma-13b` as a distinct label (existing corpus convention). If PC-5 merges it into `hma-13`, the label space changes and the smoke should be re-run, not re-interpreted.
4. **GPU quota:** remaining Kaggle GPU quota for this run was not verified — check before pushing (§4.1).
5. **Metric comparability:** the label space grew to 12/64/7 (§2.4) and macro-F1 has the absent-class quirk (§2.3). Any future report comparing smoke macro-F1 to Run #1's 0.9888 must state both facts, or the comparison is meaningless.

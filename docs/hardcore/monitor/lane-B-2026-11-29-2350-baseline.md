# Lane B — Sweep 1 (baseline) — 2026-11-29 ~23:48 IST

Monitor Lane B (training + Kaggle), verifier only, read-only on training files.
Working copy: ~/workspace/laya-v71-work, branch graph-10x, HEAD a0a1ecb.

## Verdict: NO DISCREPANCY vs parent ground truth (~23:44 IST). Baseline confirmed.

## 1. train/dev files — ABSENT (training cannot have started)

- `data/synthetic_v8/train.jsonl`: does NOT exist.
- `data/synthetic_v8/dev.jsonl`: does NOT exist.
- No file matching train/dev/test exists anywhere in `data/synthetic_v8/` (checked with grep over `ls`).
- Corpus files present (for reference only, NOT train/dev):
  - `data/synthetic_v8/merged.jsonl` — 4,805 lines
  - `data/synthetic_v8/merged_post_f4.jsonl` — 3,857 lines, sha256 `b4e76d8dd84c00add0a798040e2eb6b29313ddb99d158e6bd87d5f06b201481e`
  - `data/synthetic_v8/quarantine_probe.jsonl`, `corpus_en.jsonl`, `corpus_kn.jsonl`, `corpus_kn_roman.jsonl`, `worked_examples.jsonl`, `cluster_pair_attribution.json`, `schema_v8.json` also present.

## 2. Kaggle GPU quota (live, `kaggle quota`, 23:48 IST)

- GPU: used 5.76h, remaining 24.24h, total 30.00h, refresh 2026-12-05T00:00:00+00:00
- TPU: used 0.00h, remaining 20.00h, total 20.00h, same refresh
- Matches parent ground truth exactly (24.24h remaining). No quota consumed since ~23:44 IST — consistent with no run in progress.

## 3. Kernel status (live, `kaggle kernels list --user knnivedhbhat` + `kaggle kernels status`)

- Hardcore kernel `knnivedhbhat/laya-v71-hardcore-train`: DOES NOT EXIST.
  - Not present in the user's kernel list (only `notebookc0ca5cf1b2` and four `kannada-tts-*` kernels listed).
  - `kaggle kernels status knnivedhbhat/laya-v71-hardcore-train` → "Cannot access kernel ... (Permission 'kernels.get' was denied). The most likely cause is a wrong kernel slug." — consistent with never having been pushed.
  - Local notebook exists unpushed: `notebooks/laya_v71_hardcore_train.ipynb` (57,969 bytes, 2026-11-29 15:57) + `notebooks/hardcore-kernel/kernel-metadata.json`.
- Run #1 kernel `notebookc0ca5cf1b2`: status `KernelWorkerStatus.COMPLETE`, lastRunTime 2026-11-28 17:22:27.527000. This is the OLD run — its outputs must not be mistaken for hardcore-run outputs.

## 4. Local kernel outputs — all Run #1 era, nothing from a hardcore run

- `~/workspace/kaggle-output-v1/` (timestamps IST 2026-11-29):
  - `notebookc0ca5cf1b2.log` (557,211 bytes, 08:41) — Run #1 log
  - `split-2k/` (07:40), `split-2k-20m/` (07:41), `split-4k-20m/` (07:52), `split-4k-20m-v2/` (08:21), `split-7.5k-20m/` (14:05)
  - `laya-family-law/` (08:41), `release-v7.1-classifier-upload-manifest.json` (14:06)
- `~/workspace/kaggle-output/` — empty.
- No `kaggle-output-v1/` inside `~/workspace/laya-v71-work/`.
- No new output files since the Run #1 era. No hardcore-run output exists anywhere checked.

## 5. Accuracy numbers verified this sweep

- NONE. No hardcore training run exists, so there is no accuracy number to verify (no mean val macro-F1, no label-exact, no section-exact, no Kaanoon-28, no frozen-500 sanity from the hardcore run).
- Run #1 numbers (2k 0.6753 / 4k 0.8291 / 7.5k 0.9888 macro-F1) are NOT re-verified in this sweep — they belong to the old run and are out of Lane B scope except as a confusion guard.

## 6. Discrepancies

- NONE found this sweep. Every parent ground-truth item re-verified: train/dev absent, no kernel pushed, quota 24.24h remaining.

## Commands run (evidence)

- `ls -la data/synthetic_v8/`; `wc -l` + `sha256sum` on merged files; `ls | grep -iE "train|dev|test"` → no match
- `kaggle quota` (PYTHONPATH=~/workspace/custom-connectors/custom.kaggle PYTHONNOUSERSITE=1)
- `kaggle kernels list --user knnivedhbhat`; `kaggle kernels status knnivedhbhat/laya-v71-hardcore-train`; `kaggle kernels status notebookc0ca5cf1b2`
- `ls -la ~/workspace/kaggle-output-v1/`, `~/workspace/kaggle-output/`; `git branch --show-current` (graph-10x), `git log --oneline -3` (HEAD a0a1ecb)

## Next

- Sweep 2 at ~00:08 IST (20 min), then ~every 20 min for ~2h (6 sweeps total). Re-check train/dev, kernel status, quota, new local outputs.

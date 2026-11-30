# Lane 8 (Path C training rounds) — Round 2 status

- **Lane:** 8, Laya 10x accuracy push. **Time:** 2026-11-30 ~08:45 IST.
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`, local only.
- **Status: PREP + RE-SYNC DONE — DATASET CREATE INTERRUPTED. No dataset created, no kernel pushed yet.**
- **Step 4 attempt (2026-11-30 ~08:50 IST):** `kaggle datasets create -p notebooks/hardcore-data` was dispatched but the exec service restarted mid-run; the command did not complete. Verified after: dataset `knnivedhbhat/laya-v71-hardcore-data` does NOT exist (`datasets list --mine` shows only kannada-tts; `datasets status` returns 403 Forbidden). **NOT retried — awaiting parent instruction before re-attempting (approval card expected on retry).**

## Step 1 — Cell 19 replacement (DONE, verified)
- Master notebook `notebooks/laya_v71_hardcore_train.ipynb` cell 19 replaced with Lane 3 §3.4 genuine 5-fold OOF text.
- Merge step (fix-calibration §3.1 step 3) inlined in cell 19 between the fold-dump loop and `verify_oof.py` (direct in-cell Python stamping `fold` + `fold_checkpoint` sha256 per row); the replacement text assumes it as a separate cell, inlining preserves order without shifting cell indices.
- Fold training carries the full-run flags (`--pooling one_pass --weight-decay 0.01 --warmup-frac 0.1`) per "same config as full run" — Lane 3's literal fold commands omit them.
- Verified: cell 19 contains `build_oof_folds`, `fold_checkpoint`, `verify_oof`; old in-sample dump (`--dump-predictions models/v71-classifier-hardcore-full/oof-preds` from the full checkpoint) is gone; cells 1 and 19 compile.
- Cell 1 re-pointed: `TRAIN_FILE = data/synthetic_v8/train_10x.jsonl` (9,466), `VAL_FILE = data/synthetic_v8/dev_10x.jsonl` (621).

## Step 2 — Packaged-tree re-sync (DONE, 0 diffs)
- Packager `docs/hardcore/package_kernel.py` edited: FILES now package `merged_post_10x.jsonl`, `train_10x.jsonl`, `dev_10x.jsonl`, `train_dev_split_10x_manifest.json`, `tier1_10x.jsonl`, `tier2_10x.jsonl`, `tier3_kn_10x_quarantined.jsonl` (quarantined copy only — never trains), `tier2_hma27_held.jsonl` (held — never trains). Old post-F4 `train.jsonl`/`dev.jsonl`/split manifest REMOVED from the package.
- Tail SHA asserts re-pointed: train_10x `ab653a8f…`, dev_10x `7dbe185d…` (full SHAs verified against disk), validation unchanged.
- Packager run: 149 files, 113.5 MB, all SHA asserts OK. Stale old split files deleted from both packaged trees (they were not in the manifest, but were still on disk).
- Lane 2 §4 comparison re-run: **0 diffs** src/scripts in both trees; manifest self-consistent (0 mismatches, 149 entries, both trees); manifest vs working copy 0 diffs; packaged classifier vocab **12 issues / 64 FACTS / 7 enums** in both trees; packaged `flatten_facts` has the polarity fix; packaged notebook cell 19 = replacement, cell 1 = train_10x/dev_10x.

## Step 3 — Backbone smoke prep (dry-run DONE on new corpus, GPU smoke NOT run)
- Smoke config `scripts/smoke_backbone_10x_config.json`: `train_file_dry_run` → `data/synthetic_v8/train_10x.jsonl`, `val_file` → `data/synthetic_v8/dev_10x.jsonl` (note fields updated with the 10x facts + dev caveats).
- `--check-data-only` on train_10x/dev_10x: **OK train=9466 val=621**, 0 malformed.
- `--dry-run-cpu` exit 0, filed at `docs/hardcore/gap-hunt-10x/smoke_dry_run_cpu_10x.json`: grouping `scenario_family_id`, 1,040 groups, 2,000 train capped / 1,490 smoke dev, encode 0 failures, 12/64/7, Kaanoon loads 28.
- Family-disjointness re-verified on disk: train 1,040 families / dev 88 families, **0 shared**; held hma-27 in train/dev **0**; tier3 in train/dev **0**.
- Kaggle quota (live): GPU **24.23h remaining / 30h**, refresh 2026-12-05T00:00:00Z. Kernel `knnivedhbhat/laya-v71-hardcore-train` exists (last run 2026-11-29 19:50 UTC). Dataset `knnivedhbhat/laya-v71-hardcore-data` does NOT exist yet — to be created in step 4.
- **No smoke winner yet — no GPU score exists.** The smoke runs inside the kernel (cell 11) after the dataset + kernel push; winner decision per fix-backbone-smoke.md §3 (primary: worst-language section-exact; <3pp → INCONCLUSIVE; licence UNVERIFIED → NO-DECISION; NOT-RUN backbone → provisional only).

## Dev caveats (carried into all reporting)
- Dev measures Tier 1 through a single 150-record custody family (30% of dev); silence cluster has 0 records in dev; dev EN is exactly at the 215 cap. Lean on Kaanoon-28 as the honest unseen proxy.
- New oracle ceiling: **5,914/10,087 = 58.63%** (rebuild). Primary gate is dev label-exact ≥70%; section-exact bar is ≥90% of ceiling (≥52.8% absolute).

## Next (in order)
1. `kaggle datasets create -p notebooks/hardcore-data` (approval card expected — user awake).
2. `kaggle kernels push -p notebooks/hardcore-kernel --accelerator NvidiaTeslaT4`; verify RUNNING; logs ~2 min for SHA-manifest pass.
3. Monitor via CLI only; on completion measure per plan §2 (dev label-exact, section-exact vs 58.63% ceiling, Kaanoon-28, G3 16-Q, G4 Brutal vs 210/230), Lane B classifier measurement, file in `results/hardcore-run-log.md`.
4. OOF + calibration per fix-calibration §3 (inside the kernel, cell 19) — do NOT quote the stale shipped 0.9993.

## Guardrails honoured
- No dataset created from stale data. No kernel pushed. No `git commit`. No sealed text opened. No browser. Kaggle CLI only.

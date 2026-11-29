# LAYA v7.1 classifier — training process log (till now)

Written 2026-11-29 ~12:45 IST, from verified checks and run logs. Every number
carries its source. Log-derived numbers are labelled as such until the
artifacts are downloaded and recomputed.

## The model being trained

- Backbone: jhu-clsp/mmBERT-base, 4 epochs per subset, lr 2e-5 / head-lr 1e-4,
  weighted_ce loss, bf16, CUDA.
- Nested learning curve: 2,000 → 4,000 → 7,500 training records, then
  eval-checkpoints, learning-curve table, OOF calibration, backtest, summary.
- Frozen split verified in-notebook: train 7,500 / val 500,
  sha256 7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e.
- Notebook: LAYA v7.1 — Train Run #1 + Backtest,
  kaggle.com/code/knnivedhbhat/notebookc0ca5cf1b2 (also the Colab notebook
  notebooks/laya_v71_train_backtest.ipynb in the repo).
- Exit bar (from the 70% plan): synthetic held-out macro/micro-F1 ≥ 0.95 per
  head. No subset has reached it on the draft runs; the submitted run's 7.5k
  reached 0.9888 mean val macro-F1 (log-derived).

## Attempt 1 — Colab T4, 2026-11-27 22:33–23:59 IST — NO TRAINING

- First runtime was CPU-only despite the T4 setting (torch 2.14.1+cpu,
  cuda False). No training happened.
- Second runtime was a real T4 (15,360 MiB, CUDA 13.0, torch cu130) but the
  session dropped 48 s into training, still in setup/model download. No
  checkpoint or log survived. 5 reconnects failed.
- After a tab reload the Colab sign-in was lost; Google rejected the saved
  password for nivedhbhat15@gmail.com (the saved login then was the Elvyn
  account). Sign-in was restored later by the user signing in himself
  (2026-11-28 ~18:13 IST).
- Script bug found (GPU-independent): scripts/smoke_backbones.py:202
  KeyError 'meta' — train records have no "meta" key, so the 3-backbone
  smoke cell fails on every runtime. Fixed later (local commit 5d26f57)
  and pushed to GitHub 2026-11-28.
- Rule-based backtest re-confirmed from this run
  (results/laya_v71_backtest_rule_based.json): frozen-500 261/500 (52.2%),
  Kaanoon-28 14/28 (50%), 16-Q 14/16, Brutal-230 210/230 (91.3%).
  NO classifier numbers — no training ran.

## Attempt 2 — Colab T4, 2026-11-28 18:13–18:18 IST — NO GPU

- Sign-in restored (user signed in as nivedhbhat15 himself). T4 connect
  failed twice: "Failed to assign a backend / No backend with GPU
  available", no reset time stated. No training ran. A blank test notebook
  Untitled11.ipynb was left in his Drive.

## Attempt 3 — Colab T4, 2026-11-28 evening — STARTED, STALLED, STOPPED

- User reported T4 available; a full Colab training run started (~22 min in
  and active at one check; ~40–55 min in at later checks). It then appeared
  stuck — notebook open but no new output (~66 min, no progress).
- User stopped the stuck run 2026-11-28 ~20:19 IST and directed training
  to Kaggle, superseding the Colab-only rule for this run. No Colab
  accuracy numbers ever resulted.

## Attempt 4 — Kaggle draft session #1, 2026-11-28, checked 22:21 IST — PARTIAL

- Browser session, 2x Tesla T4, account knnivedhbhat. Read-only check,
  signed in as nivedhbhat15.
- 2,000 subset: COMPLETED all 4 epochs. Best mean val macro-F1 0.6753.
  Checkpoint models/v71-classifier-2k/best/model.pt.
- 4,000 subset: COMPLETED all 4 epochs. Best mean val macro-F1 0.8291.
  Checkpoint models/v71-classifier-4k/best/model.pt.
- 7,500 subset: STARTED, NO epoch completed. Output ends after a
  UserWarning, no error line. Why/when it stopped is unknown.
- Eval, OOF calibration, backtest and summary cells NOT run — NO classifier
  backtest numbers from this run. Session STOPPED ("Draft Session off").
- The 52.2%/50% numbers visible in the notebook are the old 27 Nov
  rule-based references, not this run.

## Attempt 5 — Kaggle draft session #2 (Run All), 2026-11-28 22:40–22:44 IST — STUCK

- User clicked Run All ~22:28 on his phone. Setup cells [1]–[8] ran
  22:26–22:27 (repo HEAD 91769ce, 2x T4, frozen split matches, 16-Q spot
  check 5/5). Training cell started subset 2,000 but output stops after a
  UserWarning — no epoch/loss/F1 lines. Session stuck on "starting"
  ~4 min, Run All greyed out, nothing executing.
- Eval/OOF/backtest/summary cells never ran — still NO classifier numbers.
- Conflict noted at the time: this does not match the 22:21 check's 2k/4k
  checkpoints (0.6753/0.8291). The submitted-kernel run (attempt 6)
  later resolved it — those checkpoints were real.

## Attempt 6 — Kaggle API submitted kernel, pushed 2026-11-28 22:52 IST — COMPLETE

- Pushed via the Kaggle CLI/API (not the browser): kernel version 1,
  --accelerator NvidiaTeslaT4, private, GPU + internet on. Status verified
  RUNNING at push (lastRunTime 17:22:27 UTC). Finished overnight — Kaggle
  email 2026-11-28 18:40 UTC / 2026-11-29 00:10 IST. Status checked
  2026-11-29 morning and again 12:36 IST: KernelWorkerStatus.COMPLETE.
- Training (log-derived, from `kernels logs` read 2026-11-29):
  2k best mean val macro-F1 0.6753; 4k best 0.8291; 7.5k best 0.9888.
  The 7.5k subset DID complete all epochs in this run.
- Synthetic frozen-500 section-exact: 2k 329/500 (65.8%, silent 43);
  4k 470/500 (94.0%, silent 2); 7.5k 499/500 (99.8%, silent 0).
  Train-set section-exact 7,490/7,500 (99.9%).
- Classifier backtest, 7.5k checkpoint (integrated backtest in the same
  run): validation 499/500 (99.8%); Kaanoon 6/28 (21.4%); 16-Q 8/16
  (50.0%); Brutal 114/230 (49.6%, silent 53).
- Rule-based in the same run: 16-Q 14/16 (gate rating raw 7.6, capped
  7.6, misses H6 and H14); Brutal 215/230 (93.5%) but §3.2 bar FAIL —
  silent 15 (bar requires 0) and per-category minimum 0.0625 (C13
  Kannada 1/16).
- Run summary lists checkpoints OK: models/v71-classifier-2k/best/model.pt,
  models/v71-classifier-4k/best/model.pt,
  models/v71-classifier/best/model.pt (7.5k default), plus thresholds.json
  and OOF predictions.
- Verdict: the classifier learned synthetic phrasing, not real questions.
  Far behind rule-based on real sets. 70% unseen target NOT reached.
  No sealed re-run was done and no ≥70% claim is made.
- Artifacts NOT on disk locally: `kernels output` download failed twice
  (first to /tmp — 512M tmpfs, no space; second to ~/workspace/kaggle-output
  — exit 2, ~45M partial, removed). All numbers above are log-derived
  only. Retry running 2026-11-29 ~12:45 IST to ~/workspace/kaggle-output-v1.
  Artifacts remain on Kaggle at kaggle.com/code/knnivedhbhat/notebookc0ca5cf1b2.

## What has NOT happened yet

- No classifier checkpoint has been downloaded and re-verified from files
  (only logs so far).
- No sealed Fresh-20 / Kannada-8 re-run (needs the RTX 5050 machine).
- No training on the expanded ~12.5–13k corpus (Phase C of the 70% plan).
- No 300-item independent human-written holdout (Phase D pre-sealed gate).
- A deep diagnosis of the post-training issues is running separately
  (subagent, started 2026-11-29 ~12:40 IST); its findings go to
  files/laya-graph/post-training-diagnosis.md.

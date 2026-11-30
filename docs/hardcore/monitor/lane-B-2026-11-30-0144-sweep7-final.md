# Lane B — Sweep 7 (final, ~2h close-out) — 2026-11-30 ~01:44 IST

Monitor Lane B (training + Kaggle), verifier only, read-only on training files.
Working copy: ~/workspace/laya-v71-work, branch graph-10x, HEAD a0a1ecb (unchanged).

## Verdict: NO CHANGE vs sweep 6. Kernel still ERROR, no retry yet. NO new discrepancy from Lane B's own checks.

## 1. train/dev files — UNCHANGED (SHAs re-verified)

- `data/synthetic_v8/train.jsonl`: 3,240 lines, sha256 `35d04e56…` — IDENTICAL to sweep 6.
- `data/synthetic_v8/dev.jsonl`: 617 lines, sha256 `cc3e4217…` — IDENTICAL to sweep 6.
- `data/synthetic_v8/train_dev_split_manifest.json`: unchanged, mtime 2026-11-29 19:39 UTC.
- No new train/dev files, no re-split.

## 2. Kaggle GPU quota (live, `kaggle quota`, 01:44 IST)

- GPU: used 5.77h, remaining 24.23h, total 30.00h, refresh 2026-12-05T00:00:00+00:00
- Unchanged since sweep 6. No further GPU consumed — no retry run.

## 3. Kernel status (live)

- Hardcore kernel `knnivedhbhat/laya-v71-hardcore-train`: still `KernelWorkerStatus.ERROR`, lastRunTime still 2026-11-29 19:50:23.180000 UTC (2026-11-30 01:20:23 IST). No new run, no re-push.
- Run #1 kernel `notebookc0ca5cf1b2`: still `KernelWorkerStatus.COMPLETE`, lastRunTime 2026-11-28 17:22:27.527000 (unchanged).

## 4. Local outputs / work tree

- `~/workspace/kaggle-output-v1/`, `~/workspace/kaggle-output/`: no new files.
- New files since sweep 6 (by mtime, UTC-correct window): only sibling-monitor outputs in `results/` — `monitor-training-verification.md` (19:57 UTC), `monitor-data-verification.md` (19:57 UTC), `monitor-r1.log` (20:11 UTC). These are monitor writes, not training artefacts. No training-file writes since sweep 6.

## 5. Cross-check with sibling monitor outputs (read-only)

- `results/monitor-training-verification.md` (sweep 3, ~01:39 IST) and `results/monitor-data-verification.md` INDEPENDENTLY confirm Lane B sweep 6: kernel appeared, status ERROR, log line `AssertionError: STOP — SHA manifest missing: /kaggle/working/packaged_sha_manifest.json` at cell In [2], quota 5.77h used / 24.23h remaining, train/dev 3,240/617 with matching SHAs. Two independent verifications now agree.
- Sibling monitor filed DISCREPANCY D1 (in `results/monitor-data-verification.md` §2): the run log claims R1 "RUNNING (verified 01:34 IST)" while live API polls from 01:20:56 IST already showed ERROR (5 consistent ERROR polls). Lane B corroborates the ERROR side: my sweep 6 live check at ~01:23 IST already returned ERROR, and the kernel lastRunTime is 01:20:23 IST with a ~10 s failure — it cannot have been RUNNING at 01:34 IST. Lane B does NOT file a duplicate discrepancy; D1 belongs to the sibling monitor's file — cross-referenced here.
- Sibling note: the run log also says v1 was "PUSHED ~01:34 IST", but lastRunTime is 01:20:23 IST — a second timing inconsistency in the same run-log entry (already covered by their D1 file).
- Minor: the sibling `results/monitor-r1.log` timestamps are labelled IST but hold UTC values (e.g. "19:50:56 IST" = 01:20:56 IST real). Same UTC/IST labelling trap Lane B hit in sweeps 2–5; noted, not filed as a discrepancy.

## 6. Accuracy numbers verified this sweep

- NONE. Still no successful hardcore run; no accuracy number exists to verify.

## 7. Discrepancies (Lane B)

- NONE new this sweep. Standing items from sweep 6 remain open: (a) Round 1 ERROR, no retry yet; (b) dev-set 8-gram leakage flag (616/617 dev records share ≥1 8-gram with train, 155 at 100%) — gate-validity question for parent/Lane A; (c) packaged-manifest note cites a "~01:30 IST" decision but was generated 01:19:58 IST; (d) Lane B's own sweeps 2–5 `find` method corrected (see sweep-6 file §6).

## End of Lane B loop

- 7 sweeps total: 23:48, 00:01, 00:22, 00:42, 01:02, 01:23, 01:44 IST (~2h from monitor start 23:46 IST). Final state: train/dev built and verified, kernel v1 pushed and ERRORED (packaging defect, no training), quota 24.23h remaining, no retry as of 01:44 IST.

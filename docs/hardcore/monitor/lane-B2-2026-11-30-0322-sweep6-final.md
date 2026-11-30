# Lane B2 — Sweep 6 (final, ~2h close-out) — 2026-11-30 ~03:22 IST — NO CHANGE vs sweep 5

Monitor Lane B2 (training + Kaggle), second cycle, verifier only, read-only on training files.
Working copy: ~/workspace/laya-v71-work, branch graph-10x, HEAD a0a1ecb (unchanged).

## Verdict: NO CHANGE vs sweep 5 (03:03 IST). Dataset still absent, kernel still ERROR, no v2, no retry of dataset creation. Loop closes with Round 1 still blocked on parent/user approval.

## 1. train/dev files — UNCHANGED (SHAs re-verified, 03:22 IST)

- `data/synthetic_v8/train.jsonl`: 3,240 lines, sha256 `35d04e56f06f759fd98c24885196f427e685dcb8411c0116cfbecdac4695879b` — IDENTICAL across all 6 Lane B2 sweeps.
- `data/synthetic_v8/dev.jsonl`: 617 lines, sha256 `cc3e4217e9dce3865bea81d735a383c6a8b1b633cb4400fff6568771241b1578` — IDENTICAL.
- `data/synthetic_v8/train_dev_split_manifest.json`: sha256 `351aac4255fa5198fe855efac38ab3ef480967fbfadaa44b96beb2d52b452ca4` — IDENTICAL.
- Packaged manifest still `67f9c193…`; packaged notebook still `c4225ba9…` — PATH C tree unchanged since 02:04:59 IST. No re-split, no new train/dev files.

## 2. Kaggle GPU quota (live, `kaggle quota`, 03:22 IST)

- GPU: used **5.77h**, remaining **24.23h**, total 30.00h, refresh 2026-12-05T00:00:00+00:00.
- Unchanged across all 6 Lane B2 sweeps (and since Lane B sweep 6). Only +0.01h consumed all night (the single failed v1 run). No further GPU consumed — no retry run.

## 3. Kernel status (live, 03:22 IST)

- Hardcore kernel `knnivedhbhat/laya-v71-hardcore-train`: still `KernelWorkerStatus.ERROR`, lastRunTime still 2026-11-29 19:50:23.180000 UTC (2026-11-30 01:20:23 IST). No v2, no new run, no re-push — in all 6 sweeps.
- Run #1 kernel `notebookc0ca5cf1b2`: still `KernelWorkerStatus.COMPLETE`, lastRunTime 2026-11-28 17:22:27.527000 (unchanged). Not confused with the hardcore run.

## 4. Dataset status (live, 03:22 IST) — STILL NOT CREATED

- `kaggle datasets list --user knnivedhbhat`: only the 4 kannada-tts datasets; no `laya-v71-hardcore-data` — in all 6 sweeps.
- Blocker unchanged: awaiting parent/user approval to retry `kaggle datasets create` (per run-log 02:37 IST entry). No retry observed in any sweep.

## 5. Local outputs / work tree

- `results/hardcore-run-log.md`: mtime 21:07:21 UTC (02:37:21 IST) — unchanged since sweep 4.
- `~/workspace/kaggle-output-v1/`, `~/workspace/kaggle-output/`: no new files.
- New files since sweep 5 are monitor-side only (Lane A2 sweep 5, Lane C2 sweep 6, Lane C3 sweep 1 + 2 findings, Lane D2 closing finding, monitor-log.md, sibling verification files). No training-file changes. HEAD still a0a1ecb.

## 6. Sibling-monitor cross-check (read-only)

- Lane C2 sweep 6 (final, 03:05 IST): no change; all Lane B2 numbers match its own live checks; D-B2-2 still open and uncorrected. Sibling sweep 7 (~03:01 IST) repeats the "no new files anywhere" phrasing error (files landed after 02:41 IST) — noted by Lane C2 as a repeat, not re-filed.
- Lane D2 closing finding (03:04 IST): NO STALL over 01:32–03:03 IST; longest coordinator gap ~44 min (01:20 → 02:04), under the 60-min threshold. Notes the v2 approval-card block and the uncorrected run-log line 132. Verified where checkable by Lane C2.
- Lane C3 findings (03:08 IST, claims-monitor, not re-filed here): monitor-log entry timestamped "~03:36 IST" but written ~03:06 IST (typo, wording-only); Lane A2 sweep 5 labels the sealed-dir mtime "12:32 IST" — correct value 27 Nov 12:32 UTC = 18:02 IST (zone-label error only; sealed dir still untouched, 3 files, 27 Nov).
- No ruling on the dev-set 8-gram leakage gate-validity question seen in any sibling file this cycle.

## 7. Accuracy numbers verified this cycle

- NONE — in all 6 sweeps. No successful hardcore run exists; no accuracy number exists to verify (no mean val macro-F1, no label-exact, no section-exact, no Kaanoon-28, no frozen-500 sanity). The two accuracies were never conflated in any file Lane B2 read (label-exact gate ≥70% vs section-exact capped by the 52.76% graph ceiling).

## 8. Discrepancies (Lane B2, this cycle)

- **D-B2-1 (sweep 3, filed):** sibling sweep-5 "NO new files anywhere since 02:00 IST; package dir unchanged" — wrong; PATH C re-package landed 02:04:55–02:04:59 IST. Independently filed also by Lane C2 (0225 finding). Finding: lane-B2-2026-11-30-0222-finding.md.
- **D-B2-2 (sweep 4, filed):** run-log row 1 still claims v1 "RUNNING (verified 01:34 IST)" — contradicted by live API ERROR + lastRunTime 01:20:23 IST + log failure ~01:20:33 IST; row 2 dates the ERROR "~01:35 IST", ~14 min late vs measured ~01:20:33 IST (coordinator clock-skew pattern). Round table internally contradictory. Corroborated by Lane C2 sweep 5; still uncorrected at close. Finding: lane-B2-2026-11-30-0243-finding.md.
- No new discrepancies in sweeps 5–6.

## 9. Cycle summary (Lane B2, 6 sweeps: 01:46, 02:02, 02:22, 02:43, 03:03, 03:22 IST)

- Takeover state verified and held: train/dev built 01:09:56 IST, SHAs matched the manifest in every sweep.
- Only training event of the cycle: PATH C re-package 02:04:55–02:04:59 IST (packager rewritten, manifest regenerated `67f9c193…`, notebook rewritten `c4225ba9…`, kernel-metadata now lists dataset source, new local dataset dir `notebooks/hardcore-data/` with 132 files). Dataset staged locally only — never created on Kaggle, kernel never re-pushed.
- Root cause VERIFIED by Lane B2 (sweep 4): `kaggle kernels pull` returned only the .ipynb (v1 PATH A notebook, sha `2510b78b…`) — the CLI push transmits only notebook text; PATH A impossible via CLI. Corroborated by Lane C2 from the CLI source.
- Standing open items at close: (a) D-B2-2 uncorrected in the run-log; (b) Round 1 blocked on parent/user approval to retry dataset creation; (c) dev-set 8-gram leakage gate-validity question — no ruling seen (616/617 dev records share ≥1 8-gram with train, 155 at 100%); (d) packaged-manifest note still cites "~01:30 IST" parent decision + "~02:05 IST" supersession, the latter uncorroborated outside the note (Lane A2 finding B1, partly overtaken by the run-log PATH C entry).
- Timing (projection, not a claim): at 03:22 IST, even an immediate approval + dataset upload + push (~03:35) with ~65-min rounds gives R1 ~04:40 and R2 starting ~04:40 (before the 05:30 no-new-round cutoff); R3 could not start before ~05:45. Realistic overnight yield is now 2 rounds, not the 4 in the plan.

## End of Lane B2 loop

- 6 sweeps total: 01:46, 02:02, 02:22, 02:43, 03:03, 03:22 IST (~2h from takeover). Final state: train/dev verified, kernel v1 ERROR, PATH C staged locally, dataset NOT on Kaggle, no v2 push, quota 24.23h remaining, no accuracy numbers exist.

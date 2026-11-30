# Lane A finding A5 (update to A2/A4) — Verifier B jumped +519 and the accepted set churned; code edited again mid-run

- **Date/time:** 2026-11-30 ~00:33 IST (Sweep 3).
- **Monitor:** Lane A (corpus + gates), read-only verification. No training file edited.
- **Severity:** MEDIUM — same version-drift pattern as A2/A4, but two things are new: the accepted count moved for the first time, and the accepted set churned (gains AND losses).

## Evidence

Lane A sweep-3 full ingest re-run, same command/input as sweeps 1–2, code snapshot as loaded at run start (~18:58 UTC; `fix_stage6.py` era):
- `python3 scripts/ingest_v8.py --input data/synthetic_v8/merged.jsonl --out ~/workspace/laya-monitor/laneA_ingest_sweep3`
- Durable audit: `~/workspace/laya-monitor/laneA_ingest_sweep3/split_audit.json` (input_sha256 `751a840b…`, version still `lane-E-v1.3`)
- Verifier A **483** (unchanged vs sweep 2), verifier B **3,380** (was 2,861 in sweep 2 — **+519**), accepted **136** (was 134 — **+2**). Verdict still FAIL.
- Everything else unchanged: schema 4,805/4,805; spans 14,597/14,597; referential 4,805/0; role-swap 4,650/40/115; oracle agrees 2,082 / disagrees 2,723; refs 8-gram 0 shared (full_corpus scope); refs cosine max 0.7565; minimums 16 pass / 8 fail / 1 NOT RUN.
- Accepted-set churn (diff vs sweep-2 audit): gained **LAYA8-CUS-0001, LAYA8-CUS-0031, LAYA8-MNT-0041, LAYA8-MNT-0061**; lost **LAYA8-CUS-0003, LAYA8-CUS-0037**. Net 134 → 136. The accepted set is NOT monotonically growing under F5's edits.
- `scripts/ingest_v8.py` mtime **19:01:43 UTC** at sweep-3 close — edited AGAIN during the run (after the process loaded the module, so this run measured the 18:46 code; the next run will measure the 19:01 code). Version string still `lane-E-v1.3`. No `lane-F5.md` filed yet (Lane C sweep 3, 00:26 IST, confirms the same).

## Correct value

- Current-code (18:46 UTC snapshot) full-corpus ingest: verifier A 483/4,805 (10.1%), verifier B 3,380/4,805 (70.3%), accepted **136/4,805 (2.8%)**. Verdict still **FAIL** — acceptance remains capped by verifier A (~10%) and the near-duplicate gate.
- All three Lane A full runs on the same corpus file now read: sweep 1 (pre-F5 code in file at run time) A 453 / B 2,781 / accepted 134; sweep 2 A 483 / B 2,861 / accepted 134; sweep 3 A 483 / B 3,380 / accepted 136. The B-pass rate has risen 57.9% → 59.5% → 70.3% while acceptance barely moved — the binding constraint is verifier A + duplicates, not B.
- Standing requirement (from A2/A4, still unmet): F5 files its report with its own numbers, and the ingest version is bumped (or the file hash recorded) on every verifier-code change.

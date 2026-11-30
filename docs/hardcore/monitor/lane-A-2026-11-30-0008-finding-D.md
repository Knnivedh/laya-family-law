# Lane A finding A4 — Verifier counts moved AGAIN between two Lane A full runs (~30 min apart); code edited twice more, still no version bump

- **Date/time:** 2026-11-30 ~00:08 IST (Sweep 2).
- **Monitor:** Lane A (corpus + gates), read-only verification. No training file edited.
- **Severity:** MEDIUM — extends finding A2. The accepted count is stable, but the verifier counts are a moving target while Lane F5 edits the code, and the version string still cannot distinguish the code states.

## Claim (where it was made)

Finding A2 (2026-11-29 ~23:59 IST) filed current-code full-corpus numbers from Lane A's sweep-1 full ingest re-run: verifier A **453**, verifier B **2,781**, accepted **134/4,805** (input_sha256 `751a840b…`, ingest `lane-E-v1.3`).

## Evidence (commands run + outputs)

1. Lane A sweep-2 full ingest re-run, same command, same input file, current code:
   - `python3 scripts/ingest_v8.py --input data/synthetic_v8/merged.jsonl --out ~/workspace/laya-monitor/laneA_ingest_full` (started 18:32 UTC, finished ~18:37 UTC / 00:07 IST)
   - Durable audit: `~/workspace/laya-monitor/laneA_ingest_full/split_audit.json` (input_sha256 `751a840b…`, version `lane-E-v1.3`)
   - Verifier A **483** (+30 vs sweep 1), verifier B **2,861** (+80 vs sweep 1), accepted **134** (unchanged), oracle agrees 2,082 / disagrees 2,723 (unchanged), role-swap 4,650/40/115 (unchanged), referential 4,805/0 (unchanged), refs 8-gram 0 shared, refs cosine max 0.7565 (unchanged), minimums 16 pass / 8 fail / 1 NOT RUN (unchanged), verdict FAIL.
2. The movement is a code change, not noise — cross-lane determinism check:
   - Lane C ran the identical full ingest concurrently (`/tmp/laneC_ingest/full/split_audit.json`, same start time, same input). The two audit dicts are **byte-identical** (`a == b` → True): same A 483 / B 2,861 / accepted 134, same accepted-ID set.
   - `stat scripts/ingest_v8.py`: mtime **18:26:32 UTC** at sweep-2 start (after sweep 1's run, which ran 18:22–~18:26 UTC), then **18:34:45 UTC** — edited AGAIN during the sweep-2 runs (after both processes had loaded the module, so it did not affect these two runs; the NEXT run will measure the 18:34 code).
   - Version string still `lane-E-v1.3` in both runs.
3. The sweep-1 audit file itself (`/tmp/laneA_ingest/full/split_audit.json`) was lost in the runtime restart (~00:00 IST, /tmp wiped). Its counts survive in finding A2; the ID-level evidence for sweep 1 is gone. The sweep-2 audit is stored durably at `~/workspace/laya-monitor/laneA_ingest_full/split_audit.json` instead.

## Correct value

- Current-code (as of 18:32 UTC snapshot) full-corpus ingest: verifier A **483/4,805 (10.1%)**, verifier B **2,861/4,805 (59.5%)**, accepted **134/4,805 (2.8%)**. Verdict still **FAIL**.
- The accepted count (134) is stable across the F5 edits so far; the A/B pass counts are not — they moved +30/+80 in ~30 min. Any filed verifier count must carry the code mtime (or a code hash) alongside the version string, or it is unverifiable after the next edit.
- Required (repeat of A2): F5 files its report with its own numbers, and the ingest version is bumped (or the file hash recorded) on every verifier-code change.

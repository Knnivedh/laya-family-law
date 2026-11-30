# Lane A finding A6 (update to A2/A4/A5) — Verifier counts moved a third time; accepted 136 → 139

- **Date/time:** 2026-11-30 ~00:58 IST (Sweep 4).
- **Monitor:** Lane A (corpus + gates), read-only verification. No training file edited.
- **Severity:** MEDIUM — same version-drift pattern; new numbers only. No new gate passes; verdict still FAIL.

## Evidence

Lane A sweep-4 full ingest re-run, same command/input as sweeps 1–3, code snapshot as loaded at run start (~19:23 UTC; F5 fix stages 7–10 era):
- `python3 scripts/ingest_v8.py --input data/synthetic_v8/merged.jsonl --out ~/workspace/laya-monitor/laneA_ingest_sweep4`
- Durable audit: `~/workspace/laya-monitor/laneA_ingest_sweep4/split_audit.json` (input_sha256 `751a840b…`, version still `lane-E-v1.3`)
- Verifier A **503** (was 483 — +20), verifier B **3,547** (was 3,380 — +167), accepted **139** (was 136 — +3, gained **LAYA8-MNT-0021, LAYA8-MNT-0032, LAYA8-MNT-0101**, lost none). Verdict still FAIL.
- Everything else unchanged vs sweep 3: schema 4,805/4,805; spans 14,597/14,597; referential 4,805/0; role-swap 4,650/40/115; oracle agrees 2,082 / disagrees 2,723; refs 8-gram 0 shared (full_corpus scope); refs cosine max 0.7565; minimums 16 pass / 8 fail / 1 NOT RUN.
- `scripts/ingest_v8.py` mtime **19:24:06 UTC** at sweep-4 close — edited AGAIN during the run. Still no `lane-F5.md`. Lane C sweep 4 (00:47 IST) independently verified findings A4 and A5 by reading Lane A's durable audits directly (byte-identical cross-check for A4; all A5 numbers + accepted-set diff reproduced).

## Correct value — full-run progression on the same corpus file

| Run | Code snapshot | Verifier A | Verifier B | Accepted | Verdict |
|---|---|---|---|---|---|
| Sweep 1 (~23:59 IST) | pre-F5-anchors in file | 453 | 2,781 | 134 | FAIL |
| Sweep 2 (~00:07 IST) | 18:26 UTC edit | 483 | 2,861 | 134 | FAIL |
| Sweep 3 (~00:33 IST) | 18:46 UTC (Stage 6) | 483 | 3,380 | 136 | FAIL |
| Sweep 4 (~00:58 IST) | 19:21 UTC (Stages 7–10) | 503 | 3,547 | 139 | FAIL |

- Current numbers (19:21 UTC code): A 503/4,805 (10.5%), B 3,547/4,805 (73.8%), accepted **139/4,805 (2.9%)**.
- Standing requirement (from A2, still unmet after four runs): F5 files its report with its own numbers, and the ingest version is bumped (or the file hash recorded) on every verifier-code change. Until then every quoted verifier/accepted count needs a code-mtime attached.

# Lane A finding A2 — Lane F3's filed verifier numbers are STALE: ingest code changed after F3's run, no version bump, no F5 report filed

- **Date/time:** 2026-11-30 ~00:12 IST (Sweep 1).
- **Monitor:** Lane A (corpus + gates), read-only verification. No training file edited.
- **Severity:** HIGH — the newest filed full-ingest numbers (Lane F3 §5) describe code that no longer exists in the working copy, and the version string cannot tell the two apart.

## Claim (where it was made)

`docs/hardcore_swarm_state/lane-F3.md` §5 (full ingest re-run, "fixed code", ingest v1.3, on current `merged.jsonl` sha `751a840b…`):
- Verifier A **180** pass, verifier B **216** pass; oracle agrees 2,082 / disagrees 2,723; accepted **44 → 45**; role-swap 4,650/40/115; referential 4,805/0.
- These numbers are the newest filed full-corpus ingest numbers after F1's fix.

## Evidence (commands run + outputs)

1. `scripts/ingest_v8.py` kept changing AFTER F3's run:
   - `stat` at sweep start: `scripts/ingest_v8.py` mtime **2026-11-29 18:08:11 UTC** (23:38 IST); `lane-F3.md` mtime **17:19:35 UTC** (22:49 IST). The code file is ~49 min NEWER than F3's report.
   - `stat` again during the sweep: mtime **2026-11-29 18:26:32 UTC** — edited AGAIN mid-sweep (a live process was running `python3 /tmp/laneF5/measure.py dev-only`, i.e. Lane F5 is actively working).
   - `grep -n "Lane F5" scripts/ingest_v8.py` → dozens of hits across BOTH verifiers (anchor tables Stages 2–3, negation handling, segment matching, `verify_b` issue-derivation change at line ~2930: "canonical records carry no independent issue labels — derive issues from the extracted facts by the same rule gold uses"). This is a major deterministic-verifier fix, not a tweak.
2. Version string does NOT distinguish the two code states:
   - `grep INGEST_VERSION scripts/ingest_v8.py` → `"lane-E-v1.3"` — the same string F3's run reported. A re-run of the same command now silently measures different code.
3. No F5 status report exists to supersede F3:
   - `docs/hardcore_swarm_state/` contains `lane-F5-sample-ids.json` only (a 300-record dev sample list from `merged_post_f4.jsonl`, seed 20261129; no results). No `lane-F5.md`. `grep -rln "F5" docs/hardcore/ docs/hardcore_swarm_state/` finds no F5 report.
4. My independent measurements with the CURRENT code:
   - Fresh 200-record sample, seed 42, `--no-refs`: verifier A 21/200, verifier B 124/200, accepted 15/200.
   - Second 200-record sample, seed 123, `--no-refs`: verifier A 18/200, verifier B 108/200, accepted 14/200.
   - FULL ingest re-run, current code + current corpus (`/tmp/laneA_ingest/full/split_audit.json`, input_sha256 `751a840b…`): verifier A **453**, verifier B **2,781**, accepted **134/4,805**. Oracle agrees 2,082 / disagrees 2,723 (unchanged — F5 touched no oracle code, as F3 predicted).
   - Cross-check: sample verifier rates (A ~9–10.5%, B ~54–62%) are consistent with the full run (A 9.4%, B 57.9%). The full-run accepted rate (2.79%) is LOWER than the sample rates (~7%) for a filed, mechanical reason — the near-duplicate gate fires on 276 of the 410 dual-verifier passers in the full corpus but on only 3/200 and 0/200 in random samples (pairs are rarely both present in a 200-sample). Sample acceptance must NOT be extrapolated to full-corpus acceptance.

## Correct value

- F3's verifier counts (A 180, B 216) and accepted count (45) describe **pre-F5 code**. They are stale.
- Current-code full-corpus numbers (Lane A re-run, 2026-11-30 ~00:05 IST): verifier A **453/4,805 (9.4%)**, verifier B **2,781/4,805 (57.9%)**, accepted **134/4,805 (2.8%)**. Verdict still **FAIL**.
- F3's NON-verifier numbers reproduce exactly on the current code and are NOT stale: role-swap 4,650/40/115, referential 4,805/0, schema 4,805/4,805, spans 14,597/14,597, oracle 2,082/2,723, minimums 16 pass / 8 fail / 1 NOT RUN — all confirmed by my full re-run.
- Required: (a) F5 files its report with its own full-corpus numbers; (b) the ingest version string is bumped when verifier code changes, so two runs of "v1.3" stop meaning different code.

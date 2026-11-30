# Lane C finding — Verifier counts keep moving under the same "v1.3" label (confirms + extends Lane A A2)

- **Filed:** 2026-11-30 ~00:10 IST, Lane C (claims monitor), sweep 2.
- **Status:** CONFIRMED STALE + NEW DRIFT. F3's filed verifier numbers no
  longer describe the code; neither do Lane A's. The accepted count (134)
  reproduces exactly. Verdict impact: none (ingest verdict stays FAIL).

## Claim(s)

- `docs/hardcore_swarm_state/lane-F3.md` §5 (ingest "v1.3", current merged
  sha 751a840b…): verifier A **180** pass, verifier B **216** pass, accepted
  **44 → 45**.
- Lane A full re-run (~00:05 IST, same code label + same corpus): verifier A
  **453**, verifier B **2,781**, accepted **134/4,805**.

## Evidence (Lane C independent full re-run, sweep 2)

`python3 scripts/ingest_v8.py --input data/synthetic_v8/merged.jsonl --out
/tmp/laneC_ingest/full` (run 00:02–00:07 IST, input sha 751a840b…,
`INGEST_VERSION` still `lane-E-v1.3`, exit 1 = verdict FAIL):

| Measure | F3 filed | Lane A re-run | Lane C re-run (this sweep) |
|---|---|---|---|
| Verifier A pass | 180 | 453 | **483** |
| Verifier B pass | 216 | 2,781 | **2,861** |
| Accepted | 45 | 134 | **134** |
| Oracle agrees / disagrees | 2,082 / 2,723 | 2,082 / 2,723 | **2,082 / 2,723** |
| Role-swap | 4,650 / 40 / 115 | 4,650 / 40 / 115 | **4,650 / 40 / 115** |
| Referential | 4,805 / 0 | 4,805 / 0 | **4,805 / 0** |
| Schema / spans | 4,805 / 14,597 | same | **same** |
| Refs 8-gram / cosine max | 0 / 0.7565 | 0 / 0.7565 | **0 / 0.7565** |
| Minimums | 16 / 8 / 1 NOT RUN | 16 / 8 / 1 NOT RUN | **16 / 8 / 1 NOT RUN** |

Everything except the two verifier pass counts reproduces exactly across all
three runs. The verifier counts move because Lane F5 is editing the verifier
code live:

- `grep -c "Lane F5" scripts/ingest_v8.py` = **38 hits** (anchor tables,
  negation handling, `verify_b` issue-derivation change) — confirmed present
  in the current file.
- `scripts/ingest_v8.py` mtime moved **18:08 → 18:26 → 18:34:45 UTC** during
  the Lane A / Lane C sweeps, while `INGEST_VERSION` stayed `lane-E-v1.3`
  throughout (grep line 114). Three code states, one version string.
- No `lane-F5.md` status report exists yet; F5's work scripts appeared at
  `docs/hardcore_swarm_state/lane-F5-work/` (measure.py, mine.py,
  ngram_mine.py, fix_stage5.py — code only, no result numbers filed).

## Correct value

- Current-code (as of 00:07 IST) full-corpus numbers: verifier A **483/4,805
  (10.1%)**, verifier B **2,861/4,805 (59.5%)**, accepted **134/4,805 (2.8%)**,
  verdict **FAIL**. (My own numbers are already stale in principle: the file
  was edited again at 18:34:45 UTC, mid-run — treat any verifier count as
  code-state-dated, not absolute.)
- F3's 180/216/45 describe pre-F5 code and must not be quoted as current.
  Lane A's 453/2,781 describe an intermediate code state and are already
  superseded by 483/2,861.
- The accepted count 134 reproduced exactly in both independent re-runs and
  is the stable headline; the verifier pass counts are not stable while F5
  edits live.

## Required (restating Lane A A2, still open)

(a) F5 files its report with its own full-corpus numbers; (b) the ingest
version string is bumped whenever verifier code changes, so two runs of
"v1.3" stop meaning different code. Until then, every verifier count must be
quoted with its run time + code mtime.

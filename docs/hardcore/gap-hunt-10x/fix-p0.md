# Fix Lane 1 (P0) — measurement hygiene + legal questions — report

- **Lane:** Fix Lane 1 (P0), 10x accuracy push ordered 2026-11-30 ~06:23 IST
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`,
  HEAD `a0a1ecb` (local only)
- **Plan source:** `docs/hardcore/gap-hunt-10x/lane-f.md` §4 P0, §2, §6
- **Status:** items 1–3 DONE. Item 4 (Lane B through the classifier)
  **BLOCKED on GPU — not run, not faked** (see §4).
- **Guardrails kept:** no file under `test-bank/sealed/` opened at any
  point. No `git commit` — all changes left uncommitted for the
  coordinator to review. No graph JSON, corpus, or generator modified.
  No legal decision made on any question.

## 1. Oracle fix — `run_oracle_on_target` on raw records

### The bug (reproduced before the fix)

`flatten_facts` (`scripts/ingest_v8.py` L1112) read only
`f.get("state")`, but canonical v8 bound facts carry only `polarity`
(0/14,922 bound facts in `merged.jsonl` have a `state` field). On raw
records it returned every fact as `None`, and `run_oracle_on_target`
(L4230) returned `[]` — the F2 30% measurement (1,434/4,805, recorded
in `ingest_merged/split_audit.json` as `verifier_b.oracle_agrees:
1434`) was scored on that broken feed. Reproduced pre-fix on
`LAYA8-MNT-0001/0002/0003`:

| record | expected | `flatten_facts(raw)` | `run_oracle_on_target(raw)` | same call on normalised record |
|---|---|---|---|---|
| LAYA8-MNT-0001 | `['bnss-144']` | `{money_fact: None, violence: None}` | `([], 'ok')` | `(['bnss-144'], 'ok')` |
| LAYA8-MNT-0002 | `['bnss-144', 'pwdva-20']` | all `None` | `([], 'ok')` | `(['bnss-144', 'pwdva-20'], 'ok')` |
| LAYA8-MNT-0003 | `['bnss-144']` | all `None` | `([], 'ok')` | `(['bnss-144'], 'ok')` |

Note the bug had **two** layers, not one: a raw canonical record also
carries no `derived_issues`, and `derive_issues_from_facts` itself
reads `state` — so a `flatten_facts`-only fix would have left the
issues empty. (For LAYA8-MNT-0001 the graph still returns `bnss-144`
from facts alone, so the flatten fix alone happens to suffice there;
it does not suffice in general.) Both layers are fixed.

### The change (`scripts/ingest_v8.py`, two hunks)

1. **`flatten_facts`:** when a bound fact carries no `state`, map its
   `polarity` → `state` via `CANONICAL_POLARITY`
   (positive→supported, negative→denied, uncertain→unknown).
   Records that already carry `state` (normalised records, Lane-2
   shape) are untouched; an unrecognised polarity still yields
   `None`, exactly as before.
2. **`run_oracle_on_target`:** if the record is not already
   normalised (`shape` not in `canonical`/`lane2`) and any bound fact
   is polarity-only (state absent, polarity in `CANONICAL_POLARITY`),
   normalise it first via `normalize_record(rec, "canonical")` — so
   facts get real states *and* issues are derived — then proceed as
   before. `run_oracle_on_target(raw)` now equals
   `run_oracle_on_target(normalize_record(raw, "canonical"))` by
   construction.

### Proof (recomputed after the fix)

- Direct test: `LAYA8-MNT-0001` raw → `flatten_facts` =
  `{money_fact: 'supported', violence: 'denied'}`;
  `run_oracle_on_target(raw)` = `(['bnss-144'], 'ok')` — matches its
  expected sections exactly. MNT-0002 → `['bnss-144', 'pwdva-20']`,
  MNT-0003 → `['bnss-144']`, both exact.
- Equivalence sweep: `run_oracle_on_target(raw)` vs
  `run_oracle_on_target(normalised)` on the **first 500** post-F4
  records: **500/500 identical**. Raw-path exact on those 500:
  200/500 (a property of the graph vs labels, not of the fix).
- **F4 runner unaffected (verified):**
  `python3 docs/hardcore/oracle/run_corpus_oracle_v43.py --input
  data/synthetic_v8/merged_post_f4.jsonl` re-run after the fix gives
  **n=3,857 exact=2,035 agreement=0.5276** (EN 490/1,255, KN 831/1,401,
  Kanglish 714/1,201), and the output JSON is **byte-identical** to the
  filed `docs/hardcore/oracle/corpus_oracle_v43_post_f4.json`
  (mismatches, adds, drops all identical). The F4 runner never calls
  `run_oracle_on_target` and only flattens normalised records, so the
  fallback never triggers there — as predicted.
- **Full test suite: 566 tests, OK** (`python3 -m unittest discover
  -s tests`, exit 0, ~12s). That is the pre-existing 563 plus **3 new
  regression tests** added by this lane in
  `tests/test_v8_loader.py` (`TestFixLane1OracleRawRecord`):
  flatten maps polarity on a raw record; `run_oracle_on_target` on
  raw LAYA8-MNT-0001 equals the normalised call and its expected
  sections; raw-vs-normalised equality on the first 50 post-F4
  records. (The `TAUTOLOGY: gold provenance is graph-derived…`
  line printed at the end of the run is expected stdout from a test
  that invokes `scripts/graph10x_oracle.py` as a subprocess — a guard
  output, not a failure.)

## 2. Training encode derivation — the answer

**Training uses the loader's `derive_flat_facts_with_provenance`
derivation, which already maps polarity→state (Lane F6). The
polarity→state bug does NOT affect training. The F4 docstring's claim
about the loader is stale.**

Full trace + empirical proof filed at
`docs/hardcore/training-encode-derivation.md`. Summary:

- Path (read end to end): notebook
  `notebooks/laya_v71_hardcore_train.ipynb` → shells out to
  `scripts/train_v71_classifier.py` (`load_splits` →
  `load_corpus_jsonl` from `src/laya_v7_classifier.py`) → v8
  list-form facts → `_normalise_bound_fact` → `_bound_fact_state`
  (explicit valid `state` wins, else polarity→state via
  `_canonical_polarity_map()`, i.e. ingest's `CANONICAL_POLARITY`) →
  `derive_flat_facts_with_provenance` (Lane 2 §1.3 rule:
  named-proceeding → most-recent → no-proceeding → first; all bound
  facts also kept as `facts_bound`) → flat 28-key dict →
  `encode_labels(rec)` reads `record["facts"][n]` as the fact-head
  targets. Issues and enums are likewise derived from the
  polarity-mapped bound facts / people table (Lane F6). The notebook
  has no inline encode; the packaged copies under
  `notebooks/hardcore-data/` and `notebooks/hardcore-kernel/` are
  byte-identical to the working-copy files, so the Kaggle/Colab run
  uses this same path.
- Recomputed: `load_corpus_jsonl` on `merged_post_f4.jsonl` gives
  n=3,857, 11,638 bound facts, flat states **supported 9,660 /
  denied 1,513 / unknown 96,823** (unknown is almost entirely absent
  keys — ~3 bound facts per record over 28 heads — not the bug;
  pre-F6 all 28 keys were 100% unknown). LAYA8-MNT-0001 loads as
  `money_fact: supported, violence: denied`.
- Loader flat vs ingest flatten (first 200 records): **5,595/5,600
  = 99.91%**; the 5 mismatches are the documented tie-break
  difference (loader Lane 2 §1.3 vs ingest last-per-key-wins), all on
  `money_fact`.
- One doc fix owed (not done by this lane — the runner is a filed
  artifact): the F4 runner docstring should say the loader now maps
  polarity→state (Lane F6) and that the runner uses the ingest
  derivation as an independent harness choice, not because the loader
  is broken. No loader change is needed before training.

## 3. Legal questions — filed, none decided

Filed at `docs/hardcore/legal-questions-10x.md` — **18 questions**,
each with the options, the affected record counts, example ids, and
the filed source. No decision, no relabelling, no graph change on
any of them:

| # | Question | Affected records |
|---|---|---|
| 1 | Q-LOCKOUT-18 — lockout alone → s.18? | 247 adds (shape total 708: 461 expect / 247 do not) |
| 2 | Q-CHILD-S18 — violence against the child → claimant's s.18? | 65 adds (sole-cause 0) |
| 3 | Q-THREAT-LOCKOUT — threat-only counts as lockout? | 159 (C4a) + 70 (D4) + 30 (C2c) |
| 4 | Q-RES17 — s.17 only when the shared-household right is at issue? | 95 adds (70 expect [18,19] w/o 17) |
| 5 | Q-BNSS-SUBSECTION — parent bnss-144 vs 144-3/146 | 143 (74 × 144-3, 69 × 146) |
| 6 | Q-PENDING-HMA-13 — relief inside pending HMA: which sections? | 60 (of 190 proceeding-pending) |
| 7 | Q-PARENT-MAINTENANCE-ROUTE — bnss-144 vs mwpsc-4 / hama-19 | 20 (10 + 10) |
| 8 | Q-PWDVA-12 — is the s.12 application listed? | 30 |
| 9 | Q-GWA-HMA26 — both gwa-1890 and hma-26 for HMA-pending custody? | 110 drops (sole-cause 0) |
| 10 | Q-CHILD-AGE-KEY residue — mother+0–5 split; wife 0/45 | 120 (137 expect / 80 do not, mother+0–5) |
| 11 | Q-STR — stridhan → hma-27 vs bns-316 (quarantined) | 355 |
| 12 | Q-F5E2 — property acquired during marriage → hma-27? (quarantined) | 262 |
| 13 | Q-M2 — bnss-144 exclusivity, pending-HMA interim ask (quarantined) | 81 |
| 14 | Q-M6ii — pwdva-22 vs pwdva-20 (quarantined) | 250 |
| 15 | PC-5 — hma-13b distinct section or hma-13 variant? | no single cluster count; 600-record divorce data gated on it |
| 16 | Q-PROTECTION-ASK-KEY — add `protection_asked` / `pending_dv_proceeding`? | 70 (D4) + KAN-E08 |
| 17 | A `gwa-1890` companion convention | Lane A 32: 12 FPs; 4/32 vs 7/32 exact |
| 18 | A `pwdva-20` borderline calls (A02 / A19) | 2 questions |
| — | Appendix: M1–M6 section-id verification vs India Code text | verification task, not a call |

Sources consolidated: Lane F §6, Lane C §2–§3, and
`docs/hardcore/pg2-legal-questions.md` (Lane F4), with Lane C's
filed-figure corrections carried in (Q-LOCKOUT-18 "~115" → 247;
Q-RES17 "65" → 70; Q-CHILD-AGE-KEY "75" → 80 do-not-expect).

## 4. Lane B 40 questions through the classifier — BLOCKED on GPU

**Not run. Not faked. No number is claimed.**

- Verified live on this VM: `import torch` → `ModuleNotFoundError`;
  `models/` does not exist; the C2 default checkpoint resolves to
  `models/v71-classifier/best/model.pt`, which is absent.
  `run_question(text, mode="classifier")` raises `FileNotFoundError`
  ("no trained checkpoint found at …/models/v71-classifier/best/
  model.pt; run the Colab notebook first or use --mode rule-based"),
  and `mode="auto"` silently falls back to rule-based with
  `fallback_reason` set (Lane F §1.2 B13, re-verified by this lane).
  The driver below was itself run here and fails with exactly that
  `FileNotFoundError` — no output file was produced.

### Exact command for the training run (Kaggle/Colab, after a checkpoint exists)

```bash
python3 docs/hardcore/gap-hunt-10x/lane-b-run-classifier.py \
    --checkpoint models/v71-classifier-hardcore-full/best/model.pt
```

- Driver (new file, ready to run):
  `docs/hardcore/gap-hunt-10x/lane-b-run-classifier.py` — same 40
  questions (`lane-b-questions-part1/2.json`) and same scoring as
  `lane-b-run.py`, but through `src/laya_integrated.run_question`
  with **strict `mode="classifier"`** (never `mode="auto"`, which
  would silently re-measure rule-based numbers as classifier
  numbers). It asserts every row actually used the classifier
  (`extractor == "classifier"`, `fallback_reason is None`) and exits
  2 otherwise. Outputs `lane-b-results-classifier.json` and
  `lane-b-stats-classifier.json` in the same directory.
- To measure the Run #1 (mmBERT) checkpoint instead, pass
  `--checkpoint models/v71-classifier/best/model.pt`.
- Baseline to beat (rule-based, Lane B): KN 0/16, Roman 0/16, EN 1/8,
  overall 1/40 (2.5%); silent 29/40. The classifier reference point
  is C13 13/16 on short templated Kannada — the B set decides whether
  Kannada is broken or only rule-based is broken (Lane F §4 P0
  item 4).

## Files changed / created by this lane

- **Changed:** `scripts/ingest_v8.py` (oracle fix, 2 hunks) —
  `tests/test_v8_loader.py` (3 regression tests,
  `TestFixLane1OracleRawRecord`).
- **Created:** `docs/hardcore/training-encode-derivation.md`,
  `docs/hardcore/legal-questions-10x.md`,
  `docs/hardcore/gap-hunt-10x/fix-p0.md` (this report),
  `docs/hardcore/gap-hunt-10x/lane-b-run-classifier.py` (GPU driver,
  unrun here).
- **Untouched:** graph JSON, corpus files, generators, the F4 oracle
  runner, the notebook. All changes uncommitted (no `git commit`,
  per instructions).

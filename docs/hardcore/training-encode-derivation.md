# Training encode derivation — which derivation does training really use?

- **Lane:** Fix Lane 1 (P0), 10x accuracy push, 2026-11-30
- **Question (Lane F §4 P0 item 2):** the F4 oracle docstring
  (`docs/hardcore/oracle/run_corpus_oracle_v43.py`) states the loader
  (`_normalise_bound_fact`) flattens every v8 fact to `unknown` because
  it reads `state`, while the classifier has
  `derive_flat_facts_with_provenance` (L772–862) which the loader never
  imports. Which derivation does the actual training encode path use,
  and does the polarity→state bug affect training?
- **Answer, in one line:** training uses the loader's
  `derive_flat_facts_with_provenance` derivation — which **already**
  maps polarity→state (Lane F6 fix, 2026-11-29) — so **the
  polarity→state bug does NOT affect training**. The F4 docstring's
  claim about the loader is **stale**: it was true before Lane F6 and
  is false at the current HEAD (`a0a1ecb` + uncommitted Phase 1 work).
  The docstring should be corrected on the next edit of that file; the
  code is correct as-is.

## 1. The actual training encode path (read end to end)

```
notebooks/laya_v71_hardcore_train.ipynb
  (cells 7/13/14/16/18: shells out to scripts/train_v71_classifier.py
   with --train-file data/synthetic_v8/train.jsonl
        --val-file   data/synthetic_v8/dev.jsonl)
    └─ scripts/train_v71_classifier.py::load_splits (L279-287)
         └─ src/laya_v7_classifier.py::load_corpus_jsonl (L935+)
              ├─ v8 list-form facts → _normalise_bound_fact (L878)
              │    └─ _bound_fact_state (L869): explicit valid `state`
              │       wins; otherwise polarity → state via
              │       _canonical_polarity_map() (L625), which reads
              │       ingest's CANONICAL_POLARITY
              │       (positive→supported, negative→denied,
              │        uncertain→unknown), with a literal fallback
              │       that is asserted equal to it in tests.
              ├─ flat 28-key dict ← derive_flat_facts_with_provenance
              │    (L772-862), Lane 2 §1.3 rule per key:
              │    named-proceeding → most-recent-proceeding →
              │    no-proceeding → first. All bound facts are ALSO kept
              │    on the record as `facts_bound` (lossless view).
              ├─ issues: derived from the (now polarity-mapped) bound
              │    facts via _derive_issues_from_facts for canonical v8
              │    records (Lane F6); records that carry issues keep
              │    them exactly as read.
              └─ enums: derived from the people table (OD-2 rule) for
                 canonical v8 records; raw enums win per head when valid.
         └─ ClauseDataset.__getitem__ → encode_labels(rec) (L1216)
              ├─ fact head targets: FACT_STATE_INDEX[record["facts"][n]]
              │    for the 28 heads — i.e. the flat dict above.
              ├─ issue head targets: record["issues"][n] (derived above).
              └─ clause-local targets: span-anchored from record["facts"]
                 / record["issues"] (same flat values).
```

The notebook contains **no inline encode**: it only shells out to
`scripts/train_v71_classifier.py` (verified by extracting every code
cell — `load_corpus_jsonl` / `derive_flat` / `encode` appear in no
notebook cell; the only `facts` mention is the run-summary dict).
The packaged copies are identical to the working-copy files
(`diff` clean for `src/laya_v7_classifier.py` under both
`notebooks/hardcore-data/src/` and `notebooks/hardcore-kernel/src/`,
and the two notebook files are identical to each other), so the
Kaggle/Colab run uses this same path.

## 2. Empirical proof (recomputed 2026-11-30, this lane)

- Training files really are bound-list form: `train.jsonl` /
  `dev.jsonl` records carry `facts` as a **list** of bound objects
  with `polarity` only (e.g. first bound fact of the first train
  record: `money_fact`, `polarity: positive`, no `state`).
- `load_corpus_jsonl('data/synthetic_v8/merged_post_f4.jsonl')`:
  `n_ok=3857, n_v8=3857, n_bound_facts=11638,
  n_records_derived_issues=3772, n_records_derived_enums=3857`.
  Flat-fact state distribution over 3,857 records × 28 heads
  (107,996 values): **supported 9,660 / denied 1,513 /
  unknown 96,823**. The `unknown` mass is almost entirely *absent*
  keys (a record binds ~3 facts; the other ~25 heads are correctly
  `unknown`), not the bug: before Lane F6, all 28 keys were 100%
  `unknown` (locked by `test_f6_no_key_all_unknown_after_fix`).
  Spot check: `LAYA8-MNT-0001` loads as
  `money_fact: supported, violence: denied`, issues
  `maintenance: requested, violence: denied`, enums
  `claimant_sex F / claimant_role spouse / modality_time present`.
- Loader flat vs ingest flatten (first 200 post-F4 records):
  **5,595/5,600 = 99.91%** agreement. The 5 mismatches are all on
  `money_fact` and are the *documented* tie-break difference, not a
  polarity bug: ingest `flatten_facts` = last-per-key-wins, loader =
  Lane 2 §1.3 (named → most-recent → no-proceeding → first).
  Locked by `test_f6_flat_facts_match_ingest_200` (≥99% bar).

## 3. What the F4 docstring gets wrong, and what stays different

- **Stale:** "the loader (`_normalise_bound_fact`) reads a `state`
  field that canonical v8 records do not carry … so the loader
  flattens every v8 fact to `unknown`" and "this oracle deliberately
  does NOT use the loader derivation". At current HEAD the loader
  *does* map polarity→state (Lane F6, `test_f6_*` in
  `tests/test_v8_loader.py`, incl.
  `test_f6_normalise_bound_fact_polarity_only`,
  `test_f6_derive_flat_facts_raw_canonical_record`,
  `test_f6_polarity_map_is_ingests_map`). The F4 oracle's choice to
  use `normalize_record` + `flatten_facts` instead is still a valid
  independent harness — it just is no longer the *only* correct
  derivation, and the 52.76% ceiling is not threatened by the loader
  (re-run after the Fix Lane 1 oracle change: byte-identical,
  2,035/3,857 — see `fix-p0.md`).
- **Still genuinely different between training encode and the F4
  oracle harness (both correct, both filed):**
  1. Tie-break on same-key multi-bound-fact conflicts: loader Lane 2
     §1.3 vs ingest last-per-key-wins (99.91% agreement, §2 above).
  2. The oracle harness routes through
     `tests/recall_eval.py::predict_sections_from_stage1` with
     `custody_vocab="v3_bundled"` and OD-2 full-28-key encoding;
     training supervises the 28 fact heads + 11 issue heads +
     enum heads directly and never calls the graph at train time.
     The graph is only applied at inference/backtest time.

## 4. Consequence for the next training run

- **No loader change is needed before training.** The
  polarity→state bug lives only in the ingest-side oracle path
  (`run_oracle_on_target` / `flatten_facts` on raw records), which
  Fix Lane 1 repaired in `scripts/ingest_v8.py` — training never
  touched that path.
- The one doc fix owed: update the F4 runner docstring to say the
  loader now maps polarity→state (Lane F6) and that the runner uses
  the ingest derivation as an *independent* harness choice, not
  because the loader is broken. (Doc-only; not done by this lane —
  the runner file is a filed artifact, left untouched.)
- Residual known divergence to keep in mind when comparing oracle
  ceiling vs trained-model accuracy: the 5/5,600 tie-break records
  and the enum derivation (both derive enums from `people` by the
  OD-2 rule, so they agree — verified by
  `test_f6_enums_match_oracle_runner_200`).

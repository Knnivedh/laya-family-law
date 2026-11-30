# Lane H — status (graph oracle)

- **Lane:** H. Read-only on graph code/files. No commits. No browser. No sealed/test-bank material opened.
- **Date:** 2026-11-29
- **Files:** `docs/hardcore/oracle/` — `oracle_fixture_19.jsonl`, `run_oracle.py`,
  `oracle_results.json`, `oracle_table.md` (full table + per-mismatch entries).

## Oracle reproduction result

- **MATCHES Lane 4 §2.2 exactly: 11/19 exact, 8/19 mismatch** under
  `custody_vocab="v3_bundled"` (harness default), same 8 mismatches, same extra
  sections, all over-emissions, never under-emissions.
- Exact: F1-E2, F2-E1, F3-E2, F3-E3, F4-E1, F5-E1, F5-E2, F5-E3, F6-E1, F6-E2, F6-E3.
- Mismatches: F1-E1 (+pwdva-20), F1-E3 (+bnss-144, +pwdva-20), F2-E2 (+pwdva-20),
  F2-E3 (+hmga-1956-s6), F3-E1 (+pwdva-18), F4-E2 (+bnss-144, +pwdva-22),
  F4-E3 (+pwdva-19), F7-E3 (+hmga-1956-s6).
- Fixture reconstructed from lane-02 (Lane D had not written
  `data/synthetic_v8/worked_examples.jsonl` yet). Method: gold issues + flat
  facts via `tests/recall_eval.py::predict_sections_from_stage1` into
  `src/laya_v7_graph.py::evaluate_stage2_v7`.

## Statutory_primary delta

- **10/19 exact — worse than v3_bundled's 11/19.** It fixes neither F2-E3 nor
  F7-E3 in `kept_ids` (extra `hmga-1956-s6` gone, but `welfare-principle` now
  missing from `kept_ids`, moved to `applied_principles`), and it BREAKS F2-E1
  (loses `hmga-1956-s6` + `welfare-principle` from `kept_ids`). All other
  mismatches unchanged. Flipping the harness default does not resolve the
  custody-vocab contradiction; the `expected_sections` convention would have to
  change too.

## SMA probe result

- **SMA ss.36–38 CANNOT be emitted in `kept_ids` by the current runtime.**
  Predicates exist in `src/laya_v72_sma_hma.py` and evaluate correctly
  (P-SMA-36 → `sma-36` eligible; P-SMA-37 → `sma-37` eligible; P-SMA-38 →
  `sma-38` eligible; no-regime control → all three `needs_fact`
  `governing_act_unknown`), but they live only in `v72.staged_dispositions`.
  Same probes keep `bnss-144` + `pwdva-20` (or the custody triple) in
  `kept_ids` — so wiring SMA in would raise a parallel-routes question for
  PG-2. Full probe table in `oracle_table.md` §6.

## Corpus oracle result

- **NOT RUN** — no `data/synthetic_v8/corpus_*.jsonl` files exist yet
  (`data/synthetic_v8/` does not exist). Re-run once Lanes F/G land files;
  needs Lane A shape + Lane B bound→flat derivation to consume v8 records.
  (Note: by end of run, `data/synthetic_v8/` held only Lane A/B artefacts —
  schema + 4 single-record samples with no `issues` head — not corpus files,
  so not oracle-runnable without inventing labels.)

## Mismatch counts by class

- Graph-gap candidate: **7** (F1-E1, F1-E3, F2-E2, F2-E3, F3-E1, F4-E2, F7-E3)
- Label-error candidate: **1** (F4-E3 — graph meaning text has no actor
  condition for pwdva-19; runtime and meaning agree, label needs a stated
  legal basis to withhold s.19 for a mother-in-law lockout)
- F5-E2 / hma-27 tension flagged separately: runtime and label agree on
  `hma-27`, but the graph's own meaning exceptions say s.27 "does not cover
  property acquired after marriage" — the flat was bought during the marriage.
  Needs a human legal call; the oracle "exact" does not settle it.
- Supplementary probe F8-E1 reproduced: succession question misrouted to
  `bnss-144` + `pwdva-20` via `money_fact` (supports the dedicated
  succession-key gap).

## New finding needing a coordinator decision

- **Fact-encoding sensitivity:** `proved_true(..., default=True)` for
  `minor_child` treats an absent key (True) differently from explicit
  `"unknown"` (False). F2-E2 flips from over-emit (`bnss-144` + `pwdva-20`)
  to empty `kept_ids` between the two encodings. Headline 11/19 is unaffected,
  but the corpus oracle must state which encoding it uses.

## Needs from other lanes / coordinator

1. PG-2 branch (a)/(b) per mismatch cluster + F5-E2/hma-27 legal call +
   custody-vocab decision (see §4 of oracle_table.md).
2. Fact-encoding decision for the corpus oracle (absent vs explicit
   `"unknown"`).
3. Lanes F/G corpus files so the corpus oracle can run.
4. Lanes A/B v8 shape + bound→flat derivation for corpus consumption.
5. Lane 1 / legal reviewer: hma-27 joint-only meaning correction; F4-E3
   actor-basis question.

## No accuracy claimed

All counts above are oracle-agreement counts (graph output vs Lane 2 labels),
not model accuracy. Nothing was pushed to Kaggle or GitHub; nothing committed.

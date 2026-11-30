# PG-2 encoding decision (OD-2) — Lane F4 (2026-11-29)

**Decision: the corpus oracle (and therefore the training gates) use
the HARNESS encoding — full 28 fact keys, absent keys = explicit
`"unknown"` — since that is what scores the run.**

## What the choice is

Two encodings were in play:

| Encoding | Definition | Where it comes from |
|---|---|---|
| Harness encoding (OD-2, **chosen**) | All 28 classifier fact keys present in every record's fact dict; a key with no bound fact is `"unknown"`. Enums derived from the people table (claimant = role `speaker_claimant`; sex female→F, male→M, else U; role from relation: wife/husband/ex-wife→spouse, mother/father/wife-mother→parent, maternal grandmother/aunt/daughter-in-law/woman→other, daughter→child, else other; modality_time `"present"`). Issues derived from facts (ingest `derive_issues_from_facts`). | `docs/hardcore/oracle/run_corpus_oracle_v43.py`; the same derivation the scoring harness (`tests/recall_eval.py::predict_sections_from_stage1`, custody_vocab `v3_bundled`) uses. |
| Ingest / listed-facts encoding | Only keys with a bound fact are present; no enums (unknown/other defaults). | `scripts/ingest_v8.py::run_oracle_on_target` (the merge-report F2 measurement). |

## Why the harness encoding

1. **It is what scores the run.** The training gates and the recall
   harnesses consume the 28-key fact vector with `"unknown"` defaults
   (the classifier emits a 28-key fact head; `load_graph_v43` /
   `evaluate_stage2_v7` read facts through `proved_true`, which
   treats `"unknown"` as not-proved). An oracle measured in any other
   encoding would not predict the scored outcome.
2. **It is the only encoding that preserves the gold labels' enum
   information.** The ingest control (no enums) reproduces the merge
   report exactly (1,434/4,805 = 29.8%) but loses claimant sex/role,
   which the v4.3 gates depend on (pwdva-20's male exclusion,
   the custody role gate). Measured difference on v4.2 code:
   1,434 → 1,543 (+109), almost entirely pwdva-20 adds falling
   963 → 732 because male/child claimants no longer get it.
3. **It is reproducible.** The runner (`run_corpus_oracle_v43.py`)
   documents the derivation in its docstring and in its output JSON
   (`method` field), and the enum derivation is filed there until the
   loader derives enums from people the same way (see below).

## Consequences, stated plainly

- **F2-E2 (oracle-19) flips on encoding.** Under the listed-facts
  encoding F2-E2 is exact; under the full-28 harness encoding it is
  NOT (empty kept_ids — `minor_child="unknown"` gates bnss-144 out
  as `adult_able_child_ineligible`). This is the §9 sensitivity Lane H
  filed: an explicit `"unknown"` is not the same as an absent key.
  The oracle-19 v4.3 result is therefore reported both ways: 17/19
  relabelled (listed-facts) and 16/19 relabelled (full-28). The
  corpus ceiling (52.76%) is measured in the harness encoding.
- **The loader bug interacts with this decision.** The classifier
  loader (`src/laya_v7_classifier.py`) reads a `state` field that
  canonical v8 records do not carry (0/14,922 bound facts have
  `state`), so it returns every fact `"unknown"` for all 4,805
  records — which *coincidentally* looks like the harness encoding
  but carries zero supervision. The harness encoding is a *choice of
  defaults for absent keys*; the loader bug is a *loss of present
  keys*. They must not be confused: the fix (Lane B / coordinator —
  map polarity→state in the loader; derive issues + enums from
  facts/people) is required before training regardless of encoding.
  Until the loader derives enums from people, the oracle's
  people-derived enums are oracle-only.
- **Enum derivation is filed, not hidden.** The derivation rule above
  (role from relation, etc.) is recorded in the corpus runner's
  docstring and in this file. If the loader derives enums differently,
  the ceiling must be re-measured.

## What was measured in this encoding

- Pre-fix (v4.2 code): 1,543/4,805 = 32.11%.
- Post-fix (v4.3 code, pre-quarantine): 2,187/4,805 = 45.52%.
- Post-fix, post-quarantine (the ceiling): 2,035/3,857 = 52.76%.
- The ingest-control number (1,434/4,805) is kept in the change log
  as the cross-check that the F4 runner reproduces the merge report.

# Lane F6 — loader polarity→state fix (Lane F4 §7 bug)

- **Lane:** F6. Branch `graph-10x`, working copy `~/workspace/laya-v71-work`.
- **Task:** brutal-overnight-training-plan.md fix phase, Lane F6 — the
  `load_corpus_jsonl` polarity bug filed by Lane F4
  (`docs/hardcore_swarm_state/lane-F4.md` §7,
  `docs/hardcore/pg2-v43-change-log.md` §7).
- **Status:** DONE — all acceptance items measured and filed (2026-11-29).
  No commits (coordinator commits).
- **Hard rules observed:** no sealed files opened; no edits to the brutal
  bank, GT v2, filed results, any corpus file, the schema, or the graph.
  Fix is in loader/derivation code + tests only (2 files).

## 0. Final measured numbers

| Acceptance item | Result |
|---|---|
| (a) Bound-fact states vs `ingest_v8.normalize_record`, 200-record spot-check | **690/690 = 100%** (0 mismatches) |
| (a) Flat-fact states vs `ingest_v8.flatten_facts`, same 200 | **5,595/5,600 = 99.91%**; all 5 mismatches are the DEC-6 structural-conflict tie-break (see §5) |
| (a) Keys >95% a single state after fix | 15 keys, all verified genuine corpus skew (raw polarity counts; see §4) |
| (b) Derived issues vs ingest `derived_issues`, same 200 | **2,200/2,200 = 100%** (0 mismatches) |
| (b) Note: the corpus carries **no `issues` field** (0/3,857 records) — the reference is ingest's `derive_issues_from_facts`, not a corpus field (see §5) |
| (c) Enums vs F4 runner `enums_from_people`, same 200 | **600/600 = 100%** (0 mismatches); `claimant_person_id` 200/200 |
| (c) `python3 scripts/train_v71_classifier.py --data data/synthetic_v8/merged_post_f4.jsonl --check-data-only` | **exit 0** — `OK: train=3471 val=386` (same counts as before the fix) |
| (d) Full test suite | **563 tests OK** (was 550; +13 new Lane F6 tests, 0 regressions) |
| (e) Kernel notebook path | Notebook never imports a loader directly — it only shells out to `scripts/train_v71_classifier.py` (10 references, 0 to `load_corpus` / `laya_v7_classifier`); the fix covers its whole training path (see §6) |
| v7.1 regression (`--data data/synthetic_v7_1/train.jsonl --check-data-only`) | exit 0, 7,500 records, `OK: train=6750 val=750` |

## 1. Bug reproduced BEFORE the fix (measured, not claimed)

`load_corpus_jsonl` on `data/synthetic_v8/merged_post_f4.jsonl`
(3,857 records, 11,638 bound facts; raw polarity positive 9,800 /
negative 1,513 / uncertain 325; **0/11,638 bound facts carry `state`**):

- First 500 records, flat facts (28 × 500): **14,000/14,000 "unknown"**.
- First 500 records, bound facts: **1,820/1,820 "unknown"**.
- First 500 records, issues: **5,500/5,500 "uncertain"**.
- First 500 records, enums: **500/500 `(U, other, present)`**.
- Full file, flat facts: **107,996/107,996 "unknown"; 28/28 keys 100%
  "unknown"**.
- `--check-data-only` passed on counts alone before the fix (exit 0) —
  the merge report's loader PASS was counts-only and missed this.

## 2. Root cause

`src/laya_v7_classifier.py::_normalise_bound_fact` read only a `state`
field. Canonical v8 records carry `polarity` only. The same missing
field was read by `derive_flat_facts_with_provenance` (via the bound
facts' `state`), so the flat 28-head dict was constant "unknown" too.
Separately, the loader read `issues` / `enums` fields that canonical
records do not carry at all (0/3,857 records have either field), so
issues were all "uncertain" and enums all defaulted — including
`claimant_role="other"` for every record, which would have made the
v4.3 custody role gate fire on every record.

## 3. The fix (files + lines)

All in `src/laya_v7_classifier.py` (only file changed besides tests):

- **Polarity→state, reusing ingest's path** (`_ingest_v8()`,
  `_canonical_polarity_map()`, `_bound_fact_state()`): the loader loads
  `scripts/ingest_v8.py` at runtime (importlib, cached; stdlib-only at
  import, ~0.4 s, no side effects) and takes the mapping from its
  `CANONICAL_POLARITY` (positive→supported, negative→denied,
  uncertain→unknown). Literal fallbacks (`_POLARITY_TO_STATE_FALLBACK`,
  `_FACT_TO_ISSUE_FALLBACK` / `_FACT_INCIDENTAL_FALLBACK`) apply only
  if the file cannot be loaded; lockstep tests assert the fallbacks
  equal ingest's tables. Precedence: an explicit valid `state` still
  wins (Lane-2 / v7.1 records carry one); polarity is used only when
  no valid state is present.
- **`_normalise_bound_fact`**: `state` now comes from
  `_bound_fact_state(raw_fact)`.
- **`derive_flat_facts_with_provenance`**: bound facts are normalised
  through `_normalise_bound_fact` before grouping, so the derivation
  yields real states even when called directly on a raw canonical
  record (idempotent on already-normalised facts).
- **Issues** (`load_corpus_jsonl`, after the facts block): when a v8
  record carries no `issues` field, intents are derived from the bound
  facts via ingest's `derive_issues_from_facts` (fallback: the local
  copy, lockstep-tested). Records that DO carry issues (Lane-2 / v7.1)
  keep them exactly as read.
- **Enums + claimant id** (`load_corpus_jsonl`): new
  `derive_enums_from_people()` implements the OD-2 rule filed by Lane
  F4 (claimant = `speaker_claimant`; sex female→F, male→M, else U;
  role from relation via the filed ROLE_MAP; modality `"present"`). It
  fills any enum head the raw record does not supply a valid value
  for; raw enums win per head when valid. `claimant_person_id` is
  derived from the people table when the raw enums dict lacks it.
  The enum rule lives here (not imported from the oracle runner)
  because that runner is an oracle script, not a library; the test
  imports the runner's `enums_from_people` and asserts exact agreement.
- **Report counters**: `n_records_derived_issues`,
  `n_records_derived_enums` added to the loader report. Full file:
  issues derived on 3,772 records, enums on 3,857.
- **Docstring**: `load_corpus_jsonl` documents the polarity mapping
  and the derivation.

Tests: `tests/test_v8_loader.py`, new class `TestF6LoaderPolarityFix`
(13 tests): polarity map == ingest's map (live + fallback), issue
tables == ingest's tables, polarity-only normalisation (all 3 values +
unknown polarity), explicit-state-wins, raw-canonical flat derivation,
bound/issue/enum 200-record spot-checks vs ingest / F4 runner,
fallback-issue-derivation == ingest's function, flat-vs-flatten ≥99%
with every mismatch proven to be a same-key polarity conflict,
no-key-all-unknown, raw issues/enums still win (fixture), and
`--check-data-only` on the post-F4 file.

## 4. After-distribution (full file, n=3,857) — before vs after

Before (measured §1): every key 3,857/3,857 "unknown" (100%).
After, bound facts: **supported 9,800 / denied 1,513 / unknown 325**
— exactly the raw polarity counts (positive 9,800 / negative 1,513 /
uncertain 325). Flat facts after: supported 9,660 / denied 1,513 /
unknown 96,823 (flat supported is 140 below bound supported: same-key
multi-bound collapse over 110 occurrences; the lossless `facts_bound`
list is unchanged). Issues after (11 × 3,857 = 42,427 values):
requested 4,818 / denied 1,201 / incidental 305 / uncertain 36,103;
3,772 records have ≥1 non-uncertain issue. Enums after:
(F, spouse) 2,760; (F, parent) 672; (F, other) 192; (M, parent) 154;
(M, spouse) 69; (F, child) 10 — zero records left on the
(U, other, present) defaults.

Per-key flat distribution after (unknown / supported / denied):

| fact key | unknown | supported | denied |
|---|---|---|---|
| divorce_asked | 2,786 | 284 | 787 |
| mutual_consent | 3,613 | 132 | 112 |
| judicial_separation_only | 3,772 | 85 | 0 |
| restitution_asked | 3,667 | 150 | 40 |
| proceeding_pending_hma | 3,662 | 190 | 5 |
| being_filed | 3,692 | 165 | 0 |
| decree | 3,752 | 105 | 0 |
| money_fact | 2,584 | 1,036 | 237 |
| lump_sum_settlement | 3,772 | 80 | 5 |
| existing_order_enforcement | 3,709 | 143 | 5 |
| interim_asked | 3,727 | 120 | 10 |
| custody_claim | 2,810 | 925 | 122 |
| child_fact | 2,851 | 1,006 | 0 |
| minor_child | 2,672 | 1,185 | 0 |
| child_maintenance_only | 3,685 | 172 | 0 |
| school_fees_fact | 3,742 | 115 | 0 |
| child_safety_risk | 3,560 | 287 | 10 |
| residence_claim | 2,832 | 990 | 35 |
| coercive_eviction_or_lockout | 2,921 | 931 | 5 |
| explicit_residence_order_only | 3,792 | 65 | 0 |
| violence | 3,283 | 539 | 35 |
| dv_injury_comp_asked | 3,827 | 25 | 5 |
| stridhan_claim | 3,453 | 399 | 5 |
| stridhan_sold_or_mortgaged | 3,725 | 132 | 0 |
| demand_made | 3,433 | 334 | 90 |
| joint_property_claim | 3,852 | 0 | 5 |
| birth_cert_asked | 3,842 | 15 | 0 |
| in_scope | 3,807 | 50 | 0 |

Keys >95% a single state after the fix (15): joint_property_claim
99.9% unknown, birth_cert_asked 99.6%, dv_injury_comp_asked 99.2%,
in_scope 98.7%, explicit_residence_order_only 98.3%,
lump_sum_settlement 97.8%, judicial_separation_only 97.8%, decree
97.3%, school_fees_fact 97.0%, interim_asked 96.6%,
stridhan_sold_or_mortgaged 96.6%, existing_order_enforcement 96.2%,
being_filed 95.7%, child_maintenance_only 95.5%, restitution_asked
95.1%. All are genuine corpus skew, verified against raw bound-fact
polarity counts — e.g. `joint_property_claim` has exactly 5 bound
facts in the whole corpus, all negative (→ denied 5); `birth_cert_asked`
has exactly 15, all positive; `in_scope` has 60 bound facts, all
positive, over 50 records (flat supported 50 after same-key collapse).
0 keys are 100% unknown after the fix. The only all-unknown flat
records are exactly the 75 records with zero bound facts.

## 5. Mismatches and discrepancies filed (not silently fixed)

1. **Flat vs ingest flatten, 5 mismatches (99.91% agreement).**
   All 5 are `money_fact` on LAYA8-MNT-0042 / -0044 / -0046 / -0048 /
   -0050 (same shape): the key is bound 3× with differing polarity —
   P2 negative ("my son gives me money every month") vs P1 positive
   ×2 ("I have no income of my own", "I cannot work any more"). No
   proceedings. Ingest `flatten_facts` takes last-per-key-wins →
   "supported"; the loader's Lane 2 §1.3 rule (named → most-recent →
   no-proceeding → first) takes the first no-proceeding fact →
   "denied". This is the DEC-6 structural-conflict shape (same key,
   different person, different polarity; 5 records corpus-wide). The
   derivation function was NOT changed: the loader's rule is the
   documented Lane 2 rule already covered by existing tests, and the
   lossless `facts_bound` list (all 3 facts) is identical either way.
   The new test asserts every flat mismatch is a same-key polarity
   conflict, so a future rule change is caught, not hidden.
2. **Corpus carries no `issues` field.** Acceptance (b) as worded
   ("match the corpus `issues` field") has no corpus field to match
   against (0/3,857 records). The measured reference is ingest's
   `derive_issues_from_facts` output: 2,200/2,200 = 100% on the
   200-record sample.
3. **85 records yield no derived issue**: 75 have zero bound facts;
   10 carry +/- facts only on keys with no issue head (child_fact /
   minor_child / school_fees_fact / child_safety_risk / in_scope).
   They stay all-"uncertain" on issues — correct, not a loader gap.
4. **`in_scope` head is NOT fed by the top-level boolean (filed, not
   changed).** 75 records carry top-level `in_scope: false`, but all 60
   bound `in_scope` facts in the corpus are positive, so the flat
   `in_scope` head is supported 50 / unknown 3,807 / denied 0. Neither
   ingest nor the loader maps the top-level boolean into the fact head,
   and the oracle encodes it the same way (unknown), so changing the
   loader alone would diverge the training signal from the oracle
   encoding. Coordinator call: whether the top-level boolean should
   feed the head (and the oracle) is a follow-up, not part of this fix.

## 6. Notebook / training-path coverage (criterion (e))

Every loader on the training path goes through the single fixed
function `src/laya_v7_classifier.py::load_corpus_jsonl`:
`scripts/train_v71_classifier.py` (the notebook's only route — the
notebook shells out to it in 10 cells and contains zero references to
`load_corpus` or direct `laya_v7_classifier` imports; it clones the
whole repo on Kaggle, so `scripts/ingest_v8.py` is present for the
runtime reuse), `scripts/smoke_backbones.py`,
`scripts/vram_smoke.py`, `scripts/calibrate_thresholds.py`,
`scripts/check_clause_supervision.py`, `tests/recall_eval.py`.
Checked, NOT changed: `src/laya_v7_evidence.py` (live evidence path —
derives facts from question text at inference, reads no corpus
records; not a training-path loader).

## 7. Files changed / written (this lane, all uncommitted)

- `src/laya_v7_classifier.py` — polarity→state mapping (runtime reuse
  of ingest's `CANONICAL_POLARITY` + fallbacks), bound-fact
  normalisation in the flat derivation, derived issues, derived enums
  + claimant id, report counters, docstring.
- `tests/test_v8_loader.py` — 13 new Lane F6 tests.
- `docs/hardcore_swarm_state/lane-F6.md` (this file).
- Untouched: every corpus file (`merged_post_f4.jsonl` sha unchanged),
  the schema, the graph, the brutal bank, GT v2, filed results.
  `git status` shows only the two code/test files modified (plus
  pre-existing parallel-lane changes, not mine).

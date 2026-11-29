# Graph-10x Measurement — Lane 06

How every LAYA number in the graph-10x swarm is measured, what each number
actually proves, and what is still unmeasured. All numbers below were
recomputed on this VM (CPU-only, no torch) at commit `32f4ffa`, except where
a number is explicitly labelled as carried from an earlier log.

## 1. What each number measures (read this before quoting any of them)

| Number | What runs | What it measures | What it does NOT measure |
|---|---|---|---|
| Frozen-500 evidence 258/500 (51.6%) | `tests/recall_eval.py` (evidence extraction + Stage 2) on `data/synthetic_v7_1/validation.jsonl`; expected sections derived by running Stage 2 on gold labels | Stage-1 extraction quality on synthetic paraphrases from the same grammars as training | Graph correctness (expected sections are graph-derived); unseen-human-question accuracy |
| Grouped v2 dev 303/530 (57.2%) | Same harness on `data/synthetic_v7_1_grouped_v2/grouped_dev.jsonl` | Stage-1 extraction on scenario families absent from the v2 train partition | Same as above; also NOT comparable to 258/500 (different items, §2) |
| Old grouped dev 307/498 (61.7%) | Same harness on `data/synthetic_v7_1_balanced/grouped_dev.jsonl` | Stage-1 extraction on block-disjoint families (train-7500 pool only) | Same as above; NOT comparable to either of the above |
| Kaanoon-28 14/28 (50.0%) | Same harness, `--suite kaanoon` | Evidence extraction + graph vs graph-derived expected sections on 28 real Kaanoon questions | Graph correctness; see §3 — this is **agreement with the current router**, not correctness |
| 16-Q PP 14/16 (87.5%) | `tests/v7_backtest.py --mode evidence` (also `scripts/graph10x_oracle.py --legacy-16q` PP) | Evidence extraction + graph vs independently annotated `gt_ids` | Graph alone (that's the GG oracle, §4) |
| Brutal-230 PP 215/230 (93.5%) | Same backtest, `statutory_primary` custody | Evidence extraction + graph vs independently adjudicated `gt_sections` | Graph alone (GG blocked, §4) |
| 16-Q GG-degraded 9/16 (56.2%) | `scripts/graph10x_oracle.py --legacy-16q` | Stage 2 alone on legacy 8-key gold facts, no issues — a **lower bound** | The oracle ceiling (7 misses are missing-input artefacts) |
| Kaanoon GG 28/28 | `scripts/graph10x_oracle.py --kaanoon-gg-check` | Harness wiring only — proves the Kaanoon labels are graph-derived | Graph correctness (tautology by construction) |
| Brutal GG | — | **NOT MEASURED** — blocked, no gold Stage-1 inputs exist | — |

One pattern across every suite: micro-precision is 1.0 (zero false
positives) while recall is the binding constraint (frozen-500 micro-R
0.466; Brutal-230 micro-R 0.933; 16-Q micro-R 0.962). Every miss is a
missing section or a silent prediction, never an extra section. The
evidence pipeline under-predicts; it does not over-predict.

## 2. The grouped v2 split — what changed and why the number went UP

New files: `data/synthetic_v7_1_grouped_v2/{grouped_train,grouped_dev}.jsonl`
+ `manifest.json`. Builder: `scripts/graph10x_grouped_split.py`.

- Pool: all 8,000 frozen-corpus rows (train 7,500 + validation 500).
  The frozen files were read only — validation SHA still
  `7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e`.
- Grouping rule: family = (sorted canonical block names, full label tuple
  (issues, facts, enums)); canonical block strips leading `kn_` and
  trailing `_colloq`; rows sharing an exact normalised text are unioned
  into the same family. Whole families go to train or dev.
  359 families (largest 91 rows, median 22); 358/359 span >1 language.
- Sizes: train 7,470 (324 families), dev 530 (35 families). Dev covers
  all 11 requested issues, all 3 languages, all 12 clusters.
- Leakage check (verified by the builder, raises on any leak):
  shared family keys **0**, shared normalised texts **0**, shared ids **0**.
- Honest diagnostics (not hidden): 33 of the dev's 37 canonical blocks
  also appear in train; 428/530 dev rows share a word 8-gram with train;
  max TF cosine dev-vs-train **0.9772** (pair SYN-TR-6882 / SYN-TR-6980),
  median of per-dev max cosine 0.8485. Template wording recurs across
  families by design — the grouping guarantee is at scenario-family
  level, not at wording level.
- Why individual-block linking was NOT used: it collapses the pool into
  93 components with a 3,514-row giant, whose exclusion would make dev
  systematically exclude the most common scenarios (measured; see the
  builder docstring). The earlier grouped dev (498) used that rule and
  carries that bias; the v2 dev is more representative.
- Overlap with the other dev sets: only 30/530 v2-dev rows were in the
  frozen validation file; only 6/530 were in the old grouped dev. The
  three dev sets are nearly disjoint item sets.

**Result: 303/530 (57.2%), Wilson 95% CI [52.9, 61.3] — HIGHER than the
frozen split's 258/500 (51.6%), CI [47.2, 56.0].** The honest attribution
is item composition, not leakage removal: dev is 35 whole families, and
family-level variance dominates (hn_f 82/82 = 100% on v2 vs 39/47 on
frozen; hn_g 0/12 on v2 vs 9/18 on frozen; Kannada kn 40/141 = 28.4% on
v2 vs 30/153 = 19.6% on frozen). The CIs overlap. Leakage removal did
not produce a lower number here, and no leakage-removal effect can be
isolated from composition with a single 35-family dev set. Do not quote
57.2% as "better than 51.6%" — the splits measure different item sets
under different grouping; report both, labelled. A cleaner leakage-effect
estimate would need several grouped dev draws (same rule, different
seeds) — queued, not run (each draw is a new file + a new harness run).

## 3. Kaanoon: separating correctness from agreement with the router

### The problem

The 14/28 Kaanoon number is routinely read as "the system is right on
half of real questions". It is not. `data/kaanoon_eval/heldout.jsonl`
carries hand-annotated issues/facts/enums (real human work) BUT its
`expected_sections` were derived deterministically by running Stage 2 on
those labels (`build_heldout.py` validates exact equality with
`evaluate_stage2_v7`). So the 14/28 measures whether the evidence
extractor reproduces the annotator's Stage-1 labels well enough for
Stage 2 to emit the same sections Stage 2 emits from the gold labels —
agreement with the current router, given the annotator's Stage-1 reading.
If the graph is wrong about a question, the "expected" answer is wrong
in exactly the same way, and a perfect pipeline scores 28/28 while
being wrong in law.

### What was measured without new human labels

1. **GG tautology check** (`scripts/graph10x_oracle.py --kaanoon-gg-check`):
   Stage 2 on the gold issues/facts vs `expected_sections` = **28/28
   (100%)**, exactly as predicted. This confirms the harness wiring and
   confirms the labels are graph-derived. It is NOT an oracle score and
   must never be quoted as one.
2. **Annotation-notes mining** (diagnostic, not a score): section IDs
   mentioned in the 28 `annotation_notes` were compared with
   `expected_sections`. 8/28 notes mention a section outside
   `expected_sections` — in all 8 cases the mention is a contrastive
   explanation of why it does NOT fire (E01: custody routes to hma-26
   "not gwa-1890"; E08: "no hma-24" because no HMA proceeding is
   pending; E26: hma-27 gated by the D2 rule; E20/E29: male claimant, so
   no pwdva-17/18). Zero notes assert an additional section should
   apply. The notes therefore contain **no router-independent section
   expectation that contradicts the expected lists** — but they were
   written alongside graph-derived labels, so this is weak evidence at
   best, and it is reported as a diagnostic, not as agreement.
3. **Annotator-flagged gaps** (qualitative, from the same notes): of the
   7 items with empty `expected_sections`, 3 are flagged by the annotator
   as graph gaps rather than genuinely out-of-scope questions — E10
   (male + child-only branch emits bnss-144 only when minority is
   verified), E16 (HMA s.10 judicial separation has NO route in the
   graph), E19 (male asker seeking eviction; the graph routes residence
   relief to a female claimant only). E01 adds an unmodelled nuance
   (standing of a legal wife who is not the biological mother "NOT
   modelled in the graph") and E08 notes the bnss-144 + pwdva-20 routing
   is "approximate for the interim-in-DV nuance". These are the closest
   thing to a correctness signal in the file — and they point the wrong
   way for the graph on at least 3/28 items. They are not a rate: the
   notes were not written as a correctness audit.

**Bottom line: no correctness number for Kaanoon can be produced without
new human labels. What exists measures agreement (14/28) plus a harness
check (28/28, tautological) plus qualitative gap flags (3 gaps + 2
nuances).**

### The correctness check that is needed (design, not yet run)

Independent re-annotation of the 28 Kaanoon items (or a fresh slice of
the same size), by annotators who have NOT seen the graph, the router,
or the current `expected_sections`:

- **Source of labels (binding):** annotate from the written statute
  text (India Code / Gazette) plus the question text. Never run the
  graph, the router, the extractor, or any system output to produce a
  label. `expected_sections` is the annotator's own answer to "which
  statutory sections govern this claimant's relief on these facts?",
  with a one-line statutory reason per section.
- **Two annotators per item minimum;** disagreements go to a third
  (legally qualified) adjudicator; the disagreement is recorded, not
  silently resolved. Inter-annotator agreement (exact-set match rate
  between the two first annotators) is reported alongside the score —
  if annotators agree with each other at, say, 80%, a system score
  above that is meaningless.
- **Record per item:** `expected_sections` (independent), `issues`,
  `facts`, `enums` (independent re-annotation, so GP/PG/PP can also
  run), `annotator`, `annotated_on`, `statute_sources` (section
  citations), `slice` (statute / remedy / claimant / procedural
  posture / date boundary / jurisdiction / language /
  negation-uncertainty, per the v7.2 oracle spec).
- **File:** a NEW file (e.g. `data/kaanoon_eval/heldout_independent.jsonl`,
  partition `development`), never an edit of `heldout.jsonl`.
- **Scoring:** `scripts/graph10x_oracle.py --gold <file>
  --gold-provenance independent` — GG is the graph-correctness number;
  GP/PG/PP then separate Stage-1 from Stage-2 error. The existing
  14/28 stays as the agreement number; the two are reported side by
  side, never merged.
- **Cost note:** 28 items × 2 annotators is small; the same protocol
  scales to the 300-item holdout in the 70-percent plan, where it is
  already the agreed gate. The Kaanoon re-annotation is the cheapest
  first slice of that work.

Until that file exists, any sentence of the form "the graph is X%
correct on real questions" is unmeasured. The honest sentence is:
"the pipeline agrees with the current router on 14/28 real questions;
whether the router itself is right on those questions is unmeasured,
with 3 annotator-flagged gaps in the 7 empty-expected items."

## 4. The graph-oracle gate (A2)

Script: `scripts/graph10x_oracle.py`. Tests: `tests/test_graph10x_oracle.py`
(20 tests OK). It reuses the A2 four-config contract (GG/GP/PG/PP) and
the legacy-16Q degraded mapping from `scripts/run_graph_oracle.py`
(which it does not modify), and adds the Brutal and Kaanoon modes plus
refusals for synthetic/Kaanoon files as `--gold`.

| Oracle run | Result | Reading |
|---|---|---|
| 16-Q GG-degraded | **9/16 (56.2%)**, micro-P 1.0 / R 0.698, 0 extra sections | Lower bound, not the ceiling. All 7 misses are missing sections traceable to inputs the legacy file cannot express: custody triple (gwa-1890 + hmga-1956-s6 + welfare-principle) on K0/H2/H5/H14 (needs `custody_claim`), pwdva-18 on H4/H6 (needs a violence/coercive fact), births-deaths-act-1969 on H7 (needs `birth_cert_asked`). Identical miss set to the A2 audit — graph v4.2 did not change these. |
| 16-Q PP-evidence | **14/16 (87.5%)**, micro-F1 0.9808; misses H6 (pwdva-18), H14 (hma-13) | Extraction + graph vs independent `gt_ids`. Matches the canonical backtest exactly. |
| Brutal-230 GG | **NOT MEASURED — blocked** | The bank carries question + adjudicated `gt_sections` but no gold issues/facts/enums. Inventing labels would be tautological; hand-annotating 230 items is human work, not done. |
| Brutal-230 PP-evidence | **215/230 (93.5%)**, micro-P 1.0 / R 0.933; per-category C1–C12, C14 all 100%, **C13 1/16** | Extraction + graph vs independent GT. All 15 misses are C13 (Kannada) and all are missing-only. Matches the canonical backtest exactly. |
| Kaanoon GG check | **28/28 (tautology)** | Wiring confirmed; labels confirmed graph-derived. Not a score. |

The full GG oracle (gold issues + full 28 facts + enums, independent)
still cannot run anywhere: no such gold file exists. The two blockers
are human annotation of gold Stage-1 inputs for 16-Q re-annotation (16
items, cheapest) and/or the Brutal bank (230 items), plus the Kaanoon
re-annotation in §3. The oracle script is ready for all three the day
those files exist (`--gold <file> --gold-provenance independent`
[+ `--pred-file` for GP/PG/PP]).

## 5. Recomputed baselines (all at 32f4ffa, CPU, evidence mode)

| Suite | Old-split / baseline number | Recomputed now | Changed? |
|---|---|---|---|
| Frozen-500 evidence | 258/500 (51.6%) | 258/500 (51.6%), micro-P/R/F1 0.886/0.466/0.611, silent 212 | No — reproduced exactly |
| Grouped v2 dev (NEW) | — (did not exist) | **303/530 (57.2%)**, micro-P/R/F1 0.923/0.525/0.669, silent 200 | New number; see §2 attribution (composition, not leakage removal) |
| Old grouped dev | 307/498 (61.7%) | 307/498 (61.7%) | No — reproduced exactly |
| Kaanoon-28 | 14/28 (50.0%) | 14/28 (50.0%), per-category eviction 0/3, restitution 1/4 | No — reproduced exactly |
| 16-Q | 14/16 (F1 0.9808, court 13/16) | 14/16 (F1 0.9808, court 13/16, esc_bool 16/16) | No — reproduced exactly |
| Brutal-230 rule-based | 215/230 | 215/230 (F1 0.9651, court 215/230, esc_bool 214/230), C13 1/16 | No — reproduced exactly |

Attribution of the only delta (frozen 258/500 → grouped-v2 303/530,
+5.6pp): **item composition, not a system change and not a leakage
effect.** Nothing in the pipeline changed between the two runs (same
commit, same harness, same mode); the dev sets are nearly disjoint
(6 shared rows between v2 dev and old grouped dev; 30/530 v2-dev rows
were in the frozen validation file). Per-cluster swings (hn_f 100% vs
83%; hn_g 0% vs 50%) show family-level variance dominating. The
unreconciled 418/498 grouped_dev claim from commit fee3c23 was not
reproduced and is not repeated as verified anywhere in this lane's
work; the measured grouped_dev number remains 307/498.

**Post-commit re-check (2026-11-28 ~20:45 IST, HEAD `6bd2e04`):** with
other lanes' UNCOMMITTED src edits present in the shared working copy,
the numbers moved — frozen-500 258 → **267/500**, grouped-v2 dev 303 →
**309/530**, Brutal PP 215 → **208/230**, 16-Q unchanged (GG 9/16, PP
14/16). Attribution was isolated in a worktree: at committed HEAD
`065f6fd` (Lane 01) the numbers are still 258/500 and 215/230, so Lane
01's committed change moved nothing; the movement comes from other
lanes' uncommitted in-flight graph edits (`src/laya_v7_graph.py` +281
lines, `src/laya_v7_schema.py` +93 lines at check time). This lane
touches no `src/` file. The coordinator must re-run baselines after
each lane merge — the numbers above are the 32f4ffa reference, not a
live guarantee while other lanes are editing the graph.

## 6. What still needs human labels / a GPU

- **Human labels (blocking the oracle):** independent gold Stage-1
  inputs + expected sections for 16-Q re-annotation (16 items, cheapest
  first step), Kaanoon re-annotation (28 items, §3 design), and/or the
  Brutal bank (230 items). Until then GG is 9/16-degraded on 16-Q and
  unmeasured on Brutal-230, and Kaanoon correctness is unmeasured.
- **Human legal review:** the 3 annotator-flagged Kaanoon gaps (E10,
  E16, E19) plus E01/E08 nuances are review items for the graph lanes,
  not measurement items.
- **GPU:** nothing in this lane needs a GPU. No neural runs were done
  or are needed for these measurements; the classifier-side numbers
  (PP with a trained classifier) remain the classifier lane's work and
  need the Colab/RTX run.
- **Multiple grouped draws:** to isolate any leakage effect from
  composition, repeat the v2 build at 2–3 more seeds and report the
  spread. Queued, not run.
- **Kannada extraction:** the single largest measured recall gap —
  frozen-500 kn 30/153 (19.6%) and kn_roman 22/112 (19.6%) vs en
  206/235 (87.7%); Brutal C13 1/16; v2 dev kn 40/141 (28.4%). This is
  an extractor problem (Stage 1), visible in every suite, and it is
  orthogonal to the graph-oracle work.

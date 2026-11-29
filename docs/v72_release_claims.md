# v7.2 Release Claims — per-slice acceptance table (Lane 07, roadmap §3)

**Status: DRAFT — no release claim is publishable from this table yet.**
Every cell is either a number measured on CPU on this VM at head
`91769ce` (with the exact command that produced it), `UNVERIFIED`
(a fee3c23 claim that cannot be recomputed here), `needs GPU` (needs a
real classifier run on Colab), or `needs human legal review` (needs a
legally qualified reviewer reading the item, not a section-exact
count). A 10/10 score is a measured result for a version, scope and
benchmark — this document contains no such score.

**How to read the exact-match numbers.** Section-exact on the
synthetic sets measures *Stage 1 extraction quality against
graph-derived expected sections* (both sides run the same Stage 2
code): it is a progress metric, not legal correctness. Kaanoon
measures *agreement with the current router* on public question
wording. Neither establishes that a section is legally correct for a
real user. Legal correctness is established only by the independent
oracle (`scripts/v72_oracle_independent.py`) on human-annotated gold
— which does not exist yet (blocked-on-human).

## 1. Numbers measured on CPU on this VM (2026-11-28, head 91769ce)

Command (evidence mode = rule-based text extraction, CPU, no torch):

```python
# tests/recall_eval.py — run_evidence_eval on grouped_dev, run_kaanoon_eval
python3 -c "
import sys; sys.path.insert(0, 'tests'); sys.path.insert(0, '.')
from recall_eval import run_evidence_eval, run_kaanoon_eval
run_evidence_eval(manifest_path='data/synthetic_v7_1_balanced/manifest.json',
                  validation_path='data/synthetic_v7_1_balanced/grouped_dev.jsonl')
run_kaanoon_eval()"
```

### 1a. Grouped dev (block-disjoint), evidence mode — RECOMPUTED

Source: `data/synthetic_v7_1_balanced/grouped_dev.jsonl` (498 rows;
0 shared blocks / texts / ids vs grouped_train — re-verified on disk
during this lane's audit).

| Slice | Exact | n | Notes |
|---|---|---|---|
| **Overall** | **307/498 (61.6%)** | 498 | micro-F1 0.5734, P 0.9164 / R 0.4172, Wilson 95% [0.573, 0.658], silent 176 |
| en | 215/239 (90.0%) | 239 | matches the 10x report's rule-based EN baseline exactly |
| kn | 50/131 (38.2%) | 131 | matches the report's "(vs 38.2%)" baseline exactly |
| kn_roman | 42/128 (32.8%) | 128 | matches the report's "(vs 32.8%)" baseline exactly |
| core | 82/154 (53.2%) | 154 | |
| hn_b | 36/78 (46.2%) | 78 | |
| hn_c | 31/61 (50.8%) | 61 | |
| hn_d | 25/43 (58.1%) | 43 | |
| hn_e | 51/51 (100%) | 51 | |
| hn_f | 30/30 (100%) | 30 | |
| hn_h | 28/28 (100%) | 28 | |
| neg | 24/53 (45.3%) | 53 | |
| maintenance (requested) | 63/79 (79.7%) | 79 | |
| custody (requested) | 20/75 (26.7%) | 75 | weakest requested-issue slice; top missing: custody companions (hmga-1956-s6 / gwa-1890 / welfare-principle, 54 each) |
| divorce (requested) | 16/31 (51.6%) | 31 | |
| violence (requested) | 15/31 (48.4%) | 31 | |
| stridhan (requested) | 25/43 (58.1%) | 43 | |
| joint_property (requested) | 37/37 (100%) | 37 | |
| restitution (requested) | 15/30 (50.0%) | 30 | |
| dv_compensation (requested) | 15/31 (48.4%) | 31 | |
| birth_certificate (requested) | 21/44 (47.7%) | 44 | |
| procedure (requested) | 16/23 (69.6%) | 23 | |
| residence (requested) | 21/47 (44.7%) | 47 | |

Failure tags: exact 307, silent 176, empty-expected-nonempty-pred 7,
extra-only 8. Top missing sections: welfare-principle / gwa-1890 /
hmga-1956-s6 (54 each), pwdva-18 (42), pwdva-19 / pwdva-17 (26 each),
births-deaths-act-1969 (23). Top extra: pwdva-20 (15), bnss-144 (8).

**Discrepancy — the 10x report's rule-based grouped_dev number does
NOT reproduce here.** `results/v71-muril-10x-report.md` claims
rule-based 314/498 (63.05%). Recomputed on this VM at head 91769ce:
**307/498 (61.65%) — a 7-item gap.** The per-language subtotals
match the report's own parenthetical baselines exactly (en 215/239,
kn 50/131, kn_roman 42/128 — all three reproduce), so the gap is not
a language-slice difference. Cause not established: the report's run
was recorded at git head `2488d84` with a dirty tree on a Windows
machine (`C:\Users\LOQ\...`), and the code has since moved to
`91769ce` (including the statutory-guards commit), which can change
routing on a handful of items. Do not cite 314/498 as the rule-based
baseline; cite **307/498 (recomputed 2026-11-28, head 91769ce)**.

### 1b. Kaanoon-28, evidence mode — REPRODUCED

Source: `data/kaanoon_eval/heldout.jsonl` (28 items, all `en`,
7 empty `expected_sections` — re-verified on disk).

| Slice | Exact | n | Notes |
|---|---|---|---|
| **Overall** | **14/28 (50.0%)** | 28 | micro-F1 0.6667, P 0.75 / R 0.60, Wilson 95% [0.326, 0.674], silent 6 — reproduces the filed 14/28 exactly |
| en | 14/28 (50.0%) | 28 | only language present (kn/kn_roman coverage: **none**) |
| custody | 3/5 (60.0%) | 5 | |
| maintenance | 3/5 (60.0%) | 5 | |
| divorce | 3/5 (60.0%) | 5 | |
| restitution | 1/4 (25.0%) | 4 | |
| eviction | 0/3 (0.0%) | 3 | includes out-of-scope items whose expected set is empty |
| stridhan | 1/2 (50.0%) | 2 | n < 10 — too small to claim |
| joint_property | 1/2 (50.0%) | 2 | n < 10 — too small to claim |
| violence | 2/2 (100%) | 2 | n < 10 — too small to claim |

Failure tags: exact 14, silent 6, missing-only 3, extra-only 1,
empty-expected-nonempty-pred 3, missing-and-extra 1. Top missing:
welfare-principle / gwa-1890 / hmga-1956-s6 / hma-9 (3 each).
Top extra: pwdva-18 / pwdva-19 / pwdva-17 (2 each).

### 1c. Frozen split — UNCHANGED, NOT re-tuned

`data/synthetic_v7_1/validation.jsonl` sha256 still
`7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e`
(matches the A5 audit). Frozen-split evidence-mode 261/500 (52.2%)
is a filed number from `results/laya_v71_backtest_rule_based.json`
(Colab run); it was **not** re-run here and is **not** a
generalisation claim — the split is leaky (A5 audit: 500/500 block
overlap, 500/500 cross-language siblings, 489/500 shared 8-gram).

## 2. Claims that are UNVERIFIED (cannot be recomputed on this VM)

| Claim (fee3c23 commit message / 10x report) | Why unverified here |
|---|---|
| Hybrid (`auto`) grouped_dev **418/498 (83.94%)** | `results/grouped_dev_auto.json` records n=498, exact=418 with internally consistent subtotals (per-language 215+102+101=418; per-cluster sums to 418; failure tags sum to 498) — but the file carries **no provenance at all**: no checkpoint, model, command, git head, seed, or input sha. There is no per-item prediction file to recompute from, no checkpoint recorded anywhere (`results/laya_v71_muril_auto.json` has `"checkpoint": null`), no torch/GPU on this VM, and the run happened on a Windows RTX machine. Internal consistency is not verification. |
| Hybrid Brutal-230 **227/230 (98.7%)**, micro-F1 0.9939 | Same file (`laya_v71_muril_auto.json`): recorded command is a Windows path, git_head `2488d84`, git_dirty `true`, checkpoint `null`. Cannot be re-run here. The rule-based Brutal number from the same era, 210/230 (Colab backtest), is a separate filed number and is not the hybrid claim. |
| MuRIL classifier grouped_dev 374/498 (75.10%), validation 493/500 (98.6%) | Same provenance gap as above; the 493/500 is on the leaky frozen split in any case. |

**Manifest SHA anomaly (found during this audit).** The
`data/synthetic_v7_1_balanced/manifest.json` `sha256` values do **not**
match the files on disk at head 91769ce — all three:

| File | sha256 on disk | sha256 in manifest |
|---|---|---|
| balanced_train.jsonl | `0e20a66b…aa6b9` | `cd4b7a5f…371ef` |
| grouped_dev.jsonl | `ba0d003b…dab43` | `8051572d…e14e4d` |
| grouped_train.jsonl | `fd68eb4b…afd9` | `cc849a09…4d5` |

(Full hashes in the lane doc.) The grouped properties themselves
still hold on disk (0 shared blocks / texts / ids between
grouped_train and grouped_dev, re-verified), so the split is intact —
but the manifest cannot be used to verify file integrity until it is
regenerated. The grouped_dev_auto.json claim therefore also cannot be
tied to a verified input file. Coordinator: regenerate the manifest
from the files on disk (or re-run the balanced builder) before any
claim is cited against these files.

## 3. Kaanoon limits (binding)

- 28 items, **all English** — zero Kannada / Kanglish coverage. Any
  per-language claim for Kaanoon beyond `en` is empty.
- 7 of 28 have empty `expected_sections` (E10, E11, E16, E19, E21,
  E25, E27 per the README) — including judicial separation (E16), for
  which no graph route existed when the set was built. An empty
  expected set is a *graph-limitation* record, not a "correctly
  refused" verdict.
- Labels are **graph-derived**: `expected_sections` was produced by
  running Stage 2 on hand-annotated issues/facts and machine-validated
  against `evaluate_stage2_v7`. The dataset measures **agreement with
  the current router**, not legal correctness. It must never be used
  as gold for the graph oracle (the oracle runner refuses it — exit 2)
  and must never be tuned against (contract R6, evaluation only).
- The 8-gram check after deduplication (0 shared 8-grams vs train)
  does **not** establish absence of semantic overlap, independent
  legal correctness, or absence from model pretraining.
- **New remedies must be tested on separately authored examples,
  never by re-labelling Kaanoon.** Re-labelling Kaanoon to cover a
  new route (e.g. judicial separation, SMA relief, HAMA adoption)
  would convert a frozen regression set into a tuning set and destroy
  its only valid use. New route, new authored set, new manifest entry.

## 4. Per-slice acceptance table (template — fill as runs land)

Acceptance bar (roadmap §3): **zero materially unsafe positives and
misses in the reviewed release set**; supported route sources
verified; end-to-end check repeated before broadening coverage. A
slice is releasable only when every column below is filled from a
reviewed run — `needs GPU` / `needs human legal review` in any cell
blocks that slice.

Columns: **exact sections** (with n) · **sample size** · **per-language
/ per-issue coverage** · **withholding** (silent / needs-review rate) ·
**positive safety errors** (unsafe section emitted) · **negative safety
errors** (unsafe section withheld) · **wrong governing law** ·
**wrong forum** · **unsupported citation**.

| Slice | Exact sections (n) | Sample size | Per-language / per-issue coverage | Withholding | Positive safety errors | Negative safety errors | Wrong governing law | Wrong forum | Unsupported citation | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| Grouped dev — evidence mode (CPU) | 307/498 (61.6%) §1a | 498 | en 90.0% / kn 38.2% / kn_roman 32.8%; all 11 issues, weakest custody 26.7% | silent 176/498 (35.3%) | needs human legal review | needs human legal review | needs human legal review | needs human legal review | needs human legal review | **not releasable** — safety columns unmeasured; kn/kn_roman below any bar |
| Grouped dev — hybrid auto (MuRIL) | UNVERIFIED 418/498 claimed | 498 | UNVERIFIED (per-language 215/239, 102/131, 101/128 claimed in file, no provenance) | UNVERIFIED (silent 38 claimed) | needs GPU + human legal review | needs GPU + human legal review | needs GPU + human legal review | needs GPU + human legal review | needs GPU + human legal review | **blocked-on-GPU** |
| Kaanoon-28 — evidence mode (CPU) | 14/28 (50.0%) §1b | 28 | en only; kn/kn_roman: none; per-category §1b | silent 6/28 (21.4%) | needs human legal review | needs human legal review | needs human legal review | needs human legal review | needs human legal review | **not releasable** — router-agreement only, n=28, en-only |
| Kaanoon-28 — hybrid auto | UNVERIFIED 14/28 claimed | 28 | UNVERIFIED | UNVERIFIED | needs GPU + human legal review | needs GPU + human legal review | needs GPU + human legal review | needs GPU + human legal review | needs GPU + human legal review | **blocked-on-GPU** |
| Frozen validation-500 — evidence mode | 261/500 (52.2%) filed, not re-run here | 500 | leaky split — not a generalisation slice | filed silent 212 (from the 10x report's rule-based run; not re-verified) | needs human legal review | needs human legal review | needs human legal review | needs human legal review | needs human legal review | **regression fixture only** — never a release claim |
| Brutal-230 — rule-based | 210/230 (91.3%) filed (Colab backtest) | 230 | not a release slice (gating-probe bank, deliberate edge cases) | — | needs human legal review | needs human legal review | needs human legal review | needs human legal review | needs human legal review | **probe bank only** |
| Brutal-230 — hybrid auto | UNVERIFIED 227/230 claimed | 230 | UNVERIFIED | UNVERIFIED (silent 1 claimed) | needs GPU + human legal review | needs GPU + human legal review | needs GPU + human legal review | needs GPU + human legal review | needs GPU + human legal review | **blocked-on-GPU** |
| Independent dev gold — graph (GG) | **no gold exists** | 0 | — | — | — | — | — | — | — | **blocked-on-human-legal-review** |
| Independent dev gold — classifier (PP) | **no gold exists** | 0 | — | — | — | — | — | — | — | **blocked-on-human-legal-review** |
| Sealed Fresh-20 / Kannada-8 | **sealed — never opened here** | 20 / 8 | — | — | — | — | — | — | — | **blocked** — blind re-run only, after the 70% plan's pre-sealed gate |
| New v7.2 routes (SMA, HMA §10/§13A, GWA, PWDVA §§21/23, HAMA, JJ, MWPSC, regime gaps) | **no authored examples exist** | 0 | — | — | — | — | — | — | — | **blocked-on-human-legal-review** — separately authored examples required per route (never re-labelled Kaanoon) |

## 5. What a releasable slice needs (checklist for the coordinator)

1. **Grouped OOF thresholds** fit on the development partition only
   (Train-7500 grouped folds, never Val-500, never the test
   partition) — the oracle runner's `--fit-thresholds-out` writes the
   skeleton; the classifier lane fills the values.
2. **Independent dev gold** (human-annotated per
   `scripts/v72_oracle_independent.py --print-spec`): GG scores the
   graph, PP scores the classifier, GP/PG attribute the gap. A graph
   error with correct inputs is a rule gap; an extractor error with a
   passing graph is an evidence/data gap.
3. **Blind test partition** kept separate from all prompt and
   threshold tuning; per-slice rates published only for n ≥ 10.
4. **Human legal review** of every release slice for the five error
   columns above (positive/negative safety errors, wrong governing
   law, wrong forum, unsupported citation) — section-exact cannot
   measure any of them.
5. **End-to-end HTTP check** (clarifications, corrections, citations,
   refusals — `tests/chat_backtest.py`) repeated on the release
   version before broadening coverage.
6. **Manifest integrity**: regenerate
   `data/synthetic_v7_1_balanced/manifest.json` SHAs (§2) before any
   claim is cited against those files.

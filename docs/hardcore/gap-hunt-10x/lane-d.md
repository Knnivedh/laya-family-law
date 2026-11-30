# Lane D — Classifier error mining (Run #1, 7.5k mmBERT checkpoint)

- **Lane:** D (classifier error mining), 6-lane gap hunt, 10x accuracy push
- **Date:** 2026-11-30
- **Author:** Lane D agent (analysis only; no training, no file edits outside this report)
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`
- **Model mined:** Run #1 7.5k checkpoint, `models/v71-classifier/best/model.pt`
  (mmBERT-base, 4 epochs; checkpoint named in
  `results/laya_v71_backtest_classifier.json: checkpoint`, git head `91769ce`, clean)
- **Guard kept:** nothing under `test-bank/sealed/` was opened. Brutal question text
  comes from the frozen (non-sealed) bank `test-bank/brutal-bank-v1-frozen.json`;
  Kaanoon text from `data/kaanoon_eval/heldout.jsonl`; 16-Q text from
  `ground-truth/ground-truth-v2-hma27-A.json`.

## 0. Sources and method

Primary artifacts (all recomputed from the rows, not copied from the log):

| Artifact | Role |
|---|---|
| `~/workspace/kaggle-output-v1/laya-family-law/results/laya_v71_backtest_classifier.json` | Run #1 classifier per-row predictions (frozen / Kaanoon / 16-Q / Brutal) |
| `~/workspace/kaggle-output-v1/laya-family-law/results/laya_v71_backtest_rule_based.json` | Same-harness rule-based per-row predictions (the control) |
| `~/workspace/kaggle-output-v1/laya-family-law/results/v71-muril-10x-report.md` | Pure-MuRIL / hybrid-auto comparison numbers (§0.4) |
| `~/workspace/laya-v71-work/test-bank/brutal-bank-v1-frozen.json` | Brutal-230 question text, category, language |
| `~/workspace/laya-v71-work/data/kaanoon_eval/heldout.jsonl` | Kaanoon-28 question text, cluster, language |
| `~/workspace/laya-v71-work/ground-truth/ground-truth-v2-hma27-A.json` | 16-Q question text |
| `~/workspace/kaggle-output-v1/laya-family-law/models/v71-classifier/best/label_maps.json` | Classifier vocab: 11 issue heads, 28 fact heads, 3 enums |

Method: every headline number below was recomputed from the per-row
`expected/predicted` (Kaanoon, frozen) or `gt/pred` (16-Q, Brutal) fields.
Confusion pairs are `(missed section, extra section)` co-occurring in the same
row. The classifier-vs-rule-based join is by question id in the same harness.
Question-shape features are keyword/regex markers counted on the question text
(see §4 for the exact markers). The mining script is scratch only
(`/tmp/lane_d_mine.py`, per-row dump `/tmp/lane_d/lane_d_rows.json`).

Relation to `post-training-diagnosis.md`: that file already diagnoses 10 issues
and its Addendum already lists the Kaanoon misses and Brutal silent-by-category.
This lane goes deeper per cluster: full confusion pairs, the classifier-vs-RB
join (which the diagnosis never computed), question-shape rates, the gated
(`Fb`) split, and a concrete per-cluster data-fix spec. Where this lane's
recomputation disagrees with the diagnosis, the disagreement is flagged
explicitly (§0.3) — two corrections were found.

### 0.1 Verified headline numbers (recomputed from the JSON rows)

| Set | Classifier (7.5k) | Rule-based (same harness) | TP / FP / FN (classifier) |
|---|---|---|---|
| Frozen synthetic-500 | **499/500 (99.8%)**, silent 0 | 258/500, silent 212 | 935 / 1 / 1 |
| Kaanoon-28 | **6/28 (21.4%)**, silent 5 | 14/28, silent 6 | 15 / 35 / 30 |
| 16-Q | **8/16 (50.0%)**, silent 2, rating 4.1 | 14/16, silent 0, rating 7.6 | 33 / 3 / 20 |
| Brutal-230 | **114/230 (49.6%)**, silent 53 | 215/230, silent 15 | 237 / 54 / 178 |

All four headline numbers match the diagnosis exactly. Total real-set failures:
**146 of 274** (Kaanoon 22 + Brutal 116 + 16-Q 8). The single frozen miss is
still SYN-VA-0105 (`hma-13b` predicted, `hma-13` expected) — the hma-13/13b
collision, §3 cluster 6.

### 0.2 What the classifier does well (do not break this while fixing)

- **Brutal C10 out-of-scope 12/12**, same as rule-based. The classifier CAN
  say "no family-law relief" on short out-of-scope items.
- **Brutal C13 Kannada 13/16 vs rule-based 1/16.** The classifier's only
  outright win over rule-based, and the reason the hybrid route matters.
  Its 3 remaining C13 fails (B-214, B-215, B-216) are also the only 3 Brutal
  items rule-based fails on — see §5.
- **Brutal C2 maintenance 15/20, C4 residence-over-firing 15/20.** Partial
  competence on the two clusters it most often gets wrong elsewhere.
- **Brutal empty-GT 15/18 correct** (silent prediction on no-section items) —
  much better than on Kaanoon (2/7). The empty-GT problem is Kaanoon-shaped,
  not general.
- **16-Q passes are all single-issue or 2-section** (see §4.3): the model is
  reliable on short, single-relief questions and collapses on composition.

### 0.3 Two corrections to the diagnosis (recomputed, not asserted)

1. **Kaanoon empty-expected items are 7, not 5.** The diagnosis Addendum A2
   lists 5 (E10, E11, E16, E19, E21). The JSON rows show 7: E25 and E27 are
   also empty-expected, and the classifier gets both right (silent prediction).
   Corrected tally: classifier empty-GT **2/7** (E25, E27 right; E10, E11,
   E16, E19, E21 wrong), rule-based **4/7** (E11, E16, E25, E27 right).
   Consequence: 2 of the classifier's 6 Kaanoon passes are "predict nothing
   on an empty item" — the 6/28 contains two free-ish passes, and the
   over-fire problem on empty items is 5/7 wrong, not 5/5.
2. **The "hma-9 / pwdva-22 guaranteed misses" claim is false for Run #1.**
   The frozen bank header says hma-9 (B-018) and pwdva-22 (B-019) are "NOT in
   the graph 32-section label set — guaranteed misses". Both systems PASS
   both items in Run #1: classifier predicts `hma-9` on B-018 and `pwdva-22`
   on B-019 exactly. Whatever the label-set gap was at bank-freeze time, the
   Run #1 harness emits both sections. Do not cite B-018/B-019 as ceiling
   evidence.

### 0.4 Backbone note (context, not a Lane D finding)

From `results/v71-muril-10x-report.md` (other agent's Windows run, not
re-executed here): pure MuRIL classifier 129/230 Brutal, 10/16 16-Q,
374/498 grouped-dev; pure mmBERT (this run) 114/230, 8/16; hybrid auto
(MuRIL + rule-based fallback) 227/230 Brutal, 14/16 16-Q, 418/498 grouped-dev.
The backbone question is unsettled at full data — but that does not change
any cluster below: the hybrid's Brutal misses are 3 (all C13 Kannada), i.e.
the hybrid already fixes every cluster in this report except the Kannada
residual, by falling back to rule-based. The clusters below are therefore
specifically the **pure-classifier** failure map — what Phase C data must fix
for the classifier to stand on its own. Any fix-pass spec that only helps the
hybrid is beside the point.

---

## 1. Kaanoon-28 — failure table (22 fails)

Per-cluster: custody **0/5**, eviction **0/3**, maintenance **1/5**,
divorce **1/5**, restitution **1/4**, joint_property **1/2**,
stridhan **1/2**, violence **1/2**. Rule-based per-cluster for contrast:
custody 3/5, divorce 3/5, eviction 0/3, maintenance 3/5, restitution 1/4,
joint_property 1/2, stridhan 1/2, violence 2/2.

| ID | Cluster | Expected | Classifier predicted | Tag | RB result |
|---|---|---|---|---|---|
| KAN-E01 | custody | hma-26, hmga-1956-s6, welfare-principle | *(silent)* | silent | RB pass |
| KAN-E02 | custody | gwa-1890, hmga-1956-s6, pwdva-18, welfare-principle | bnss-144, gwa-1890, hmga-1956-s6, pwdva-20, welfare-principle | missing_and_extra | RB fail (pwdva-18 only) |
| KAN-E03 | custody | gwa-1890, hmga-1956-s6, pwdva-18, welfare-principle | *(silent)* | silent | RB fail (misses pwdva-18) |
| KAN-E05 | custody | gwa-1890, hmga-1956-s6, welfare-principle | bnss-144, gwa-1890, hmga-1956-s6, pwdva-20, welfare-principle | extra_only | RB pass |
| KAN-E06 | custody | gwa-1890, hmga-1956-s6, welfare-principle | *(silent)* | silent | RB pass |
| KAN-E07 | maintenance | hma-13 | bnss-144, pwdva-20 | missing_and_extra | RB pass |
| KAN-E09 | maintenance | bnss-144 | bnss-144, pwdva-20 | extra_only | RB fail (same over-fire) |
| KAN-E10 | maintenance | *(empty)* | bnss-144 | empty_expected_nonempty_pred | RB fail (same) |
| KAN-E11 | maintenance | *(empty)* | bnss-144, pwdva-20 | empty_expected_nonempty_pred | RB pass |
| KAN-E12 | divorce | gwa-1890, hma-13, hmga-1956-s6, welfare-principle | bnss-144, gwa-1890, hmga-1956-s6, pwdva-20, welfare-principle | missing_and_extra | RB pass |
| KAN-E13 | divorce | hma-13b, hma-25 | bnss-144, pwdva-20 | missing_and_extra | RB pass |
| KAN-E14 | divorce | hma-13b, hma-25 | bnss-144, pwdva-20 | missing_and_extra | RB fail (misses hma-25) |
| KAN-E16 | divorce | *(empty)* | gwa-1890, hmga-1956-s6, welfare-principle | empty_expected_nonempty_pred | RB pass |
| KAN-E18 | stridhan | bns-316 | bnss-144, pwdva-20 | missing_and_extra | RB fail (silent) |
| KAN-E19 | eviction | *(empty)* | bnss-144, hma-9, pwdva-20 | empty_expected_nonempty_pred | RB fail (hma-13) |
| KAN-E20 | eviction | hma-13 | bnss-144, pwdva-20 | missing_and_extra | RB fail (pwdva-17/18/19) |
| KAN-E21 | eviction | *(empty)* | bnss-144, pwdva-20 | empty_expected_nonempty_pred | RB fail (pwdva-17/18/19) |
| KAN-E22 | restitution | gwa-1890, hma-9, hmga-1956-s6, welfare-principle | *(silent)* | silent | RB fail (silent) |
| KAN-E23 | restitution | hma-9 | bnss-144, pwdva-20 | missing_and_extra | RB fail (silent) |
| KAN-E24 | restitution | gwa-1890, hma-9, hmga-1956-s6, welfare-principle | *(silent)* | silent | RB fail (silent) |
| KAN-E26 | joint_property | hma-13b | bnss-144, pwdva-20 | missing_and_extra | RB fail (silent) |
| KAN-E29 | violence | hma-13 | bnss-144, pwdva-18, pwdva-20 | missing_and_extra | RB pass |

Passes (6): E08 (maintenance, bnss-144+pwdva-20 — the pair done right),
E15 (divorce, hma-13), E17 (stridhan, bns-316), E25 (empty, silent),
E27 (empty, silent), E28 (violence, pwdva-18 — genuine pass, expected is
`pwdva-18` in the Run #1 file; the plan's "E28 now empty" is a post-F4 v4.3
re-derivation, not the Run #1 ground truth, so this pass is not inflated).

Kaanoon failure tags (recomputed): silent 5, missing_and_extra 10,
extra_only 2, empty_expected_nonempty_pred 5. **15 of the 22 fails have zero
true positives** (TP = 0); only E02 (3/4), E12 (3/4) and E05 (3/3, extra-only)
are near-misses. Kaanoon failures are mostly total, not partial.

### 1.1 Kaanoon confusion pairs (missed → extra, same row)

| Missed → extra | Count |
|---|---|
| hma-13 → pwdva-20 | 4 |
| hma-13 → bnss-144 | 4 |
| hma-13b → pwdva-20 | 3 |
| hma-13b → bnss-144 | 3 |
| hma-25 → pwdva-20 | 2 |
| hma-25 → bnss-144 | 2 |
| pwdva-18 → pwdva-20 | 1 |
| pwdva-18 → bnss-144 | 1 |
| bns-316 → pwdva-20 / bnss-144 | 1 each |
| hma-9 → pwdva-20 / bnss-144 | 1 each |
| hma-13 → pwdva-18 | 1 (E29: pwdva-18 extra on a divorce question) |

Top missed sections (Kaanoon): hmga-1956-s6 5, welfare-principle 5,
gwa-1890 4, hma-13 4, hma-13b 3, hma-9 3, pwdva-18 2, hma-25 2.
Top extra sections: **pwdva-20 15, bnss-144 15** (of 22 fails; every other
extra section appears at most once). The default pair is the whole extra
distribution. It is never a *miss* on Kaanoon — only an extra.

---

## 2. Brutal-230 — failure table by category (116 fails)

| Cat | Name | n | Clf exact | Clf silent | RB exact | Top missed (clf) | Top extra (clf) |
|---|---|---|---|---|---|---|---|
| C1 | multi-issue | 30 | **5/30** | 12 | 30/30 | pwdva-18 13, pwdva-19 12, pwdva-17 12, bnss-144 9 | pwdva-20 2 |
| C2 | maintenance | 20 | 15/20 | 3 | 20/20 | bnss-144 3, pwdva-20 2 | gwa-1890 1, pwdva-20 1 |
| C3 | stridhan vs maintenance | 20 | 8/20 | 5 | 20/20 | bns-316 7, bnss-144 2, pwdva-20 2 | bnss-144 3, pwdva-20 3, bns-316 2 |
| C4 | residence over-firing | 20 | 15/20 | 3 | 20/20 | hma-13 2, gwa-1890 1 | pwdva-19 1, pwdva-17 1, bnss-144 1 |
| C5 | custody vs residence | 20 | 11/20 | 7 | 20/20 | gwa-1890 6, hma-26 1 | hma-9 1 |
| C6 | HMA 27/26 prereq | 16 | 6/16 | 3 | 16/16 | hma-27 6, hma-13 1, hma-26 1, hma-25 1 | bnss-144 4, pwdva-20 4 |
| C7 | negation/contrast | 16 | 6/16 | 4 | 16/16 | bns-316 4, pwdva-18 3, bnss-144 2, pwdva-20 2 | gwa-1890 1, bns-316 1 |
| C8 | role reversal | 12 | 4/12 | 1 | 12/12 | hma-24 2, gwa-1890 2, hma-25 1, hma-13b 1 | pwdva-20 5, bnss-144 3 |
| C9 | incidental money/gold | 16 | 8/16 | 5 | 16/16 | pwdva-18 2, bnss-144 1, pwdva-20 1, bns-316 1 | bns-316 3 |
| C10 | out-of-scope | 12 | **12/12** | 0 | 12/12 | — | — |
| C11 | court/forum traps | 12 | 5/12 | 4 | 12/12 | pwdva-18 2, hma-13 1, pwdva-19 1, pwdva-17 1 | pwdva-20 1, hma-13 1 |
| C12 | quantum | 8 | 2/8 | 1 | 8/8 | pwdva-20 1, bnss-144 1, hma-25 1, hma-24 1 | **pwdva-20 4, bnss-144 2** |
| C13 | Kannada | 16 | 13/16 | 2 | 1/16 | bnss-144 2, pwdva-20 2, pwdva-19 1, pwdva-17 1 | — (no extras) |
| C14 | adversarial paraphrases | 12 | 4/12 | 3 | 12/12 | pwdva-19 3, bnss-144 3, pwdva-20 3, pwdva-17 3 | — (no extras) |

Top missed sections (Brutal, all 116 fails): bnss-144 24, pwdva-20 23,
pwdva-18 22, bns-316 20, pwdva-19 18, pwdva-17 18, gwa-1890 17, hma-13 12,
hma-27 7, hma-24 5, hma-13b 4, hma-25 4, hma-26 3, births-deaths-act-1969 1.
Top extra sections (Brutal): pwdva-20 21, bnss-144 14, bns-316 7,
gwa-1890 4, hma-13 3, pwdva-19 1, pwdva-17 1, hma-9 1, hma-24 1, pwdva-18 1.
Rule-based Brutal misses, for contrast: pwdva-20 6, bnss-144 6, gwa-1890 4,
bns-316 4, pwdva-19 2, pwdva-18 2, pwdva-17 2, hma-13 1,
births-deaths-act-1969 1 — **zero extras anywhere** (RB never over-fires on
Brutal; all 15 of its fails are Kannada silences/misses).

### 2.1 Brutal confusion pairs (missed → extra, same row)

| Missed → extra | Count | Where |
|---|---|---|
| hma-24 → pwdva-20 | 4 | C8/C12: interim/pendente-lite maintenance confused with the DV pair |
| hma-25 → pwdva-20 | 4 | C6/C8: permanent alimony confused with the DV pair |
| hma-25 → bnss-144 | 4 | same rows: HMA alimony read as BNSS maintenance |
| hma-27 → pwdva-20 | 3 | C6: joint-property division read as monetary relief |
| hma-13b → hma-13 | 3 | mutual-consent divorce collapsed into contested divorce |
| hma-24 → bnss-144 | 3 | interim maintenance read as BNSS maintenance |
| hma-27 → bnss-144 | 2 | joint property read as maintenance |
| hma-13 → pwdva-20 | 1 | — |
| gwa-1890 → hma-13 | 1 | custody read as divorce |
| bnss-144 → hma-13 | 1 | maintenance read as divorce |
| bns-316 → gwa-1890 | 1 | stridhan read as custody |
| pwdva-18/19/17 → gwa-1890 | 1 each | residence read as custody (C5 bleed) |

Note what is absent: there is almost no residence↔custody *extra* confusion
on Brutal (C5 fails are misses/silences, not swaps) — the model drops one side
rather than swapping them. The dominant Brutal confusion is
**HMA-specific relief (hma-24/25/27) → generic maintenance pair**.

### 2.2 Brutal failure modes (shape of the miss, not the label)

Of 116 fails: **silent 53 (45.7%)**, missing-only (non-silent, no false
positive) 26, extra-involved 37. Cross-tab silent × GT size: single-section
GT fails are silent 30/53; multi-section GT fails are silent 23/60. Silence
is not a single-section phenomenon — it hits multi-issue items nearly as often.
Silent-by-category (recomputed, matches diagnosis A3): C1 12, C5 7, C3 5,
C9 5, C7 4, C11 4, C2 3, C4 3, C6 3, C14 3, C13 2, C8 1, C12 1, C10 0.
Silent GT profile: bnss-144 18, pwdva-20 16, gwa-1890 14, pwdva-18 12,
pwdva-17 10, pwdva-19 10, bns-316 10, hma-13 8 — i.e. silence eats the
*commonest* sections, not the rare ones. This is a threshold/head-confidence
problem as much as a knowledge problem (see §6, cluster 2).

---

## 3. 16-Q — failure table (8 fails)

All 8 fails are multi-section (GT ≥ 2); 5/8 have GT ≥ 4. All 8 passes have
GT ≤ 3 and none has GT ≥ 4.

| ID | GT | Classifier predicted | Missed | Extra | RB result |
|---|---|---|---|---|---|
| K0 | bns-316, bnss-144, gwa-1890, hmga-1956-s6, pwdva-17, pwdva-18, pwdva-19, pwdva-20, welfare-principle (9) | bns-316, bnss-144, pwdva-20 | gwa-1890, hmga-1956-s6, pwdva-17, pwdva-18, pwdva-19, welfare-principle | — | RB pass |
| H1 | bnss-144, pwdva-20 | bnss-144, gwa-1890, hmga-1956-s6, pwdva-20, welfare-principle | — | gwa-1890, hmga-1956-s6, welfare-principle | RB pass |
| H4 | pwdva-17, pwdva-18, pwdva-19 | *(silent)* | pwdva-17, pwdva-18, pwdva-19 | — | RB pass |
| H5 | bnss-144, gwa-1890, hma-13, hmga-1956-s6, pwdva-18, pwdva-20, welfare-principle | bnss-144, gwa-1890, hmga-1956-s6, pwdva-20, welfare-principle | hma-13, pwdva-18 | — | RB pass |
| H6 | bnss-144, pwdva-17, pwdva-18, pwdva-19, pwdva-20 | bnss-144, pwdva-20 | pwdva-17, pwdva-18, pwdva-19 | — | RB fail (misses pwdva-18) |
| H9 | bnss-144, pwdva-20 | *(silent)* | bnss-144, pwdva-20 | — | RB pass |
| H13 | bnss-144, pwdva-17, pwdva-18, pwdva-19, pwdva-20 | bnss-144, pwdva-20 | pwdva-17, pwdva-18, pwdva-19 | — | RB pass |
| H14 | bnss-144, hma-13, hma-24, hma-26, hmga-1956-s6, pwdva-20, welfare-principle | bnss-144, hma-24, hma-26, hmga-1956-s6, pwdva-20, welfare-principle | hma-13 | — | RB fail (misses hma-13) |

Top missed (16-Q): pwdva-18 5, pwdva-19 4, pwdva-17 4, hma-13 2,
hmga-1956-s6 1, welfare-principle 1, gwa-1890 1, pwdva-20 1, bnss-144 1.
Top extra: hmga-1956-s6 1, gwa-1890 1, welfare-principle 1 — all on H1,
the only extra-involved 16-Q fail. H1 is the mirror image of the custody
misses: on a pure maintenance question ("husband has not given me any money
for three months… two small children") the classifier *invents* the custody
triple, while on custody questions it drops it. The model cannot tell when
custody/welfare sections apply — it fires them on mention of children and
misses them on custody requests.

Two 16-Q items deserve names because they recur in the ceiling split (§5):
- **H4** ("They changed the lock and I cannot enter my house. The house is
  in my husband's name."): pure residence triple, 19 words, silent. The
  shortest, cleanest residence question in the set produces nothing.
- **H9** ("How much money can I get every month from my husband?"): pure
  maintenance pair, 11 words, silent. The shortest question in the set
  produces nothing. Short ≠ easy for this classifier.

---

## 4. Question-shape analysis

Markers (regex on lowercased question text): proceeding =
pending|filed|filing|case is/in/before|in court|family court|magistrate|
high court|supreme court|order|decree|hearing; negation =
no|not|never|don't|doesn't|didn't|isn't|aren't|without|refus|denied|reject;
money = rs|rupees|lakh|crore|gold|jewellery|jewelry|stridhan|money|amount|
salary|income|property|plot|house|flat|land; third-party =
mother/father-in-law|sister/brother-in-law|mother|father|uncle|aunt|
grandmother|grandfather|in-laws|parents; year = 19xx/20xx.

### 4.1 Kaanoon: length and proceedings dominate

| Feature | Fails (n=22) | Passes (n=6) |
|---|---|---|
| Mean words | **125.0** | 51.0 |
| > 60 words | 15/22 | 1/6 |
| Mentions a proceeding | 10/22 | **0/6** |
| Mentions divorce | 13/22 | 1/6 |
| Mentions money/property | 13/22 | 2/6 |
| Mentions a third party (in-law/parent) | 8/22 | 1/6 |
| Multi-section GT (≥2) | 10/22 | 1/6 |
| GT ≥ 3 sections | 8/22 | 0/6 |
| GT ≥ 4 sections | 5/22 | 0/6 |
| Empty GT | 5/22 | 2/6 |
| Has a year (19xx/20xx) | 4/22 | 0/6 |
| Has negation words | 12/22 | 5/6 (not discriminative) |
| Has "?" | 13/22 | 3/6 |

Kaanoon is a length + proceeding + multi-issue story problem. The training
corpus has almost no records shaped like a Kaanoon question: a 100+ word
narrative with backstory, a pending case, dates, in-laws, and two or three
issues tangled together. The 6 passes are the short ones (E08 is the longest
pass at ~60 words and is a single-issue interim-maintenance question).
Negation does NOT separate pass from fail on Kaanoon — do not build a
negation-only fix for this set.

### 4.2 Brutal: composition and money/proceeding mentions dominate, length does not

| Feature | Fails (n=116) | Passes (n=114) |
|---|---|---|
| Mean words | 25.0 | 20.3 |
| ≤ 20 words (short) | 46/116 | **79/114** |
| > 60 words | 6/116 | 4/114 |
| Mentions a proceeding | **26/116** | 7/114 |
| Mentions divorce (word) | **40/116** | 12/114 |
| Mentions money/property/gold | **81/116** | 57/114 |
| Mentions a third party | 35/116 | 21/114 |
| Mentions negation | 44/116 | 39/114 (weak) |
| Literal word "custod…" | **2/116** | 6/114 |
| Multi-section GT (≥2) | 60/116 | 50/114 |
| GT ≥ 3 sections | **41/116** | 9/114 |
| GT ≥ 4 sections | **25/116** | 1/114 |
| Empty GT | 3/116 | 15/114 |

Three Brutal shape findings that matter for data design:

1. **Composition, not length.** GT ≥ 4 sections: 25 fails vs 1 pass.
   GT ≥ 3: 41 fails vs 9 passes. Short questions fail too (46 fails are
   ≤ 20 words) — H9-style silence hits one-liners. Length is a Kaanoon
   signal, not a Brutal signal.
2. **Proceeding-mention predicts failure 26 vs 7.** Any mention of a pending
   case, court, order or decree roughly triples the fail rate. The
   `proceeding_pending_hma` / `being_filed` facts are the weakest link in the
   fact heads — consistent with the gated-section analysis (§5.2).
3. **The literal word "custody" helps; paraphrase hurts.** Only 2 fails
   contain the word "custody" vs 6 passes, while custody *concepts* ("stay
   with me", "remain with me", "take my child") dominate the fails. The
   model keys on the word, not the concept. C14 confirms it: adversarial
   paraphrase fails average 28.2 words vs 12.2 for passes — the longer,
   paraphrased version of the same question fails.

Per-category length check: C1 fails average 34.5 words vs 28.8 for passes;
C14 28.2 vs 12.2; C6 26.8 vs 22.7; C7 23.5 vs 17.8; C9 24.8 vs 17.6.
C3 is the exception (fails 22.4 vs passes 31.8 words) — stridhan fails are
the *shorter* items, i.e. terse stridhan mentions ("my gold is with them")
fail while longer stridhan stories pass.

### 4.3 16-Q: every fail is multi-section

Fails: 8/8 multi-section GT, 6/8 GT ≥ 3, 5/8 GT ≥ 4, mean 29.8 words.
Passes: 4/8 multi-section, 2/8 GT ≥ 3, 0/8 GT ≥ 4, mean 19.8 words.
The 16-Q is a pure composition test at this point: the classifier passes
every single-issue item and fails the composed ones, with the residence
triple (H4, H6, H13) as the single biggest sub-pattern.

### 4.4 Language

- Kaanoon: all 28 are English (`lang: en`). No Kannada Kaanoon evidence exists.
- Brutal: EN 214 items — classifier 101/214, rule-based 214/214.
  KN 16 items (C13) — classifier 13/16, rule-based 1/16. The classifier's
  English accuracy (47.2%) is *worse* than its Kannada accuracy (81.2%) on
  this bank, because the Kannada items are mostly single-issue and the
  English items carry all the adversarial categories. Do not read C13 as
  "Kannada is solved" — it is 13/16 on short, templated Kannada items;
  the both-fail residual (B-214/215/216) is exactly the multi-section
  Kannada items.
- Frozen-500 per-language: EN 235/235, KN 153/153, kn_roman 111/112 — the
  only miss is kn_roman. Language is not the frozen problem.

---

## 5. Classifier vs graph-ceiling split

### 5.1 The join (same harness, by question id)

| Suite | Both pass | Classifier-only fail (RB passes) | RB-only fail (clf passes) | Both fail |
|---|---|---|---|---|
| Kaanoon-28 | 5 | **9** | 1 (E15) | **13** |
| 16-Q | 8 | **6** | 0 | **2** (H6, H14) |
| Brutal-230 | 102 | **113** | 12 (all C13 Kannada) | **3** (B-214, B-215, B-216) |
| Frozen-500 | 258 | 0 | 241 | 1 (SYN-VA-0105) |
| **Real sets total** | **115** | **128** | **13** | **18** |

**128 of 146 real-set fails (87.7%) are classifier-only: rule-based passes
the same question through the same graph.** Those are training-data /
classifier-head failures by construction — the graph can emit the right
answer, the classifier's labels cannot drive it there. The fix pass should
be sized and targeted at these 128 first.

The 13 RB-only fails are all Brutal C13 Kannada (B-203–B-213, B-217) plus
Kaanoon E15 — items where the classifier already beats rule-based. They are
not failures to fix; they are the classifier's existing wins.

### 5.2 The gated (`Fb`) split — classifier fact failure, not graph failure

`Fb` counts sections the graph *blocked* (statutory prerequisite gate /
divorce-not-asked) on classifier labels. Brutal classifier Fb = 59,
16-Q Fb = 4. Split by whether the gated section is in the ground truth:

| | Gated section IS in GT (real miss) | Gated section NOT in GT (correct block) |
|---|---|---|
| Brutal | **14 rows**: hma-13 ×8 (B-002, B-012, B-022, B-025, B-074, B-112, B-162, B-186), hma-27 ×4 (B-111, B-122, B-125, B-126), hma-26 ×1 (B-115), bnss-144 ×1 (B-158) | **45 rows**: hma-26 ×34, hma-13 ×4, hma-27 ×7 |
| 16-Q | **1 row**: hma-13 ×1 (H5) | **3 rows**: hma-26 ×3 |

Reading: in the 15 gated-in-GT rows, the classifier failed to supply the
triggering fact — `divorce_asked` not supported even though the question
says "I want a divorce" (8 Brutal hma-13 + H5), `proceeding_pending_hma` /
`being_filed` not supported for hma-27/hma-26 (5 rows). The gate behaved
exactly per D1-A/D2; the missing fact is the classifier's. These 15 rows
belong in the classifier column, not the ceiling column — and they name the
exact fact heads to fix (`divorce_asked`, `proceeding_pending_hma`,
`being_filed`). Conversely the 48 correct blocks show the gates are *not*
over-firing: they block hma-26 34 times on Brutal where it genuinely does
not apply. Do not "fix" the gates to recover the 15 — fix the fact heads.

### 5.3 The 18 both-fail rows — shared failure, mostly NOT proven ceiling

| Row | What both systems do | Verdict |
|---|---|---|
| Kaanoon E02 | RB gets pwdva-18 only; clf gets custody triple + default pair, misses pwdva-18 | Shared pwdva-18 blind spot on a custody+violence story; different failure modes. Not proven ceiling. |
| Kaanoon E03 | RB misses pwdva-18 only; clf silent | Same: pwdva-18 is the shared miss; clf additionally silent. |
| Kaanoon E09 | **Both** predict bnss-144+pwdva-20, expected bnss-144 only | Shared pwdva-20 over-fire. Both Stage-1 paths add pwdva-20 to a maintenance-only question. |
| Kaanoon E10, E21 | **Both** over-fire on empty GT (bnss-144 / pwdva-17/18/19) | Shared empty-GT over-fire. |
| Kaanoon E14 | RB misses hma-25 only; clf default pair | hma-25 (permanent alimony) missed by RB too; clf total miss. |
| Kaanoon E18 | RB silent; clf default pair; both miss bns-316 | Shared stridhan blind spot on real phrasing. |
| Kaanoon E19 | Both over-fire on empty GT (different wrong sections) | Shared empty-GT over-fire. |
| Kaanoon E20 | RB over-fires residence triple; clf default pair; both miss hma-13 | Eviction cluster: both systems fail all 3 eviction items in different ways. |
| Kaanoon E22, E24 | **Both silent** — expected custody triple + hma-9 | Shared silence on typo-heavy, third-party (father-in-law) restitution+custody stories (48/45 words). Strongest shared-failure signal on Kaanoon. Not proven graph: no oracle run exists for Kaanoon gold labels. |
| Kaanoon E23 | RB silent; clf default pair; both miss hma-9 | hma-9 missed by both in 3 rows (E22/E23/E24). Shared blind spot, cause unproven. |
| Kaanoon E26 | RB silent; clf default pair; both miss hma-13b | Mutual-consent divorce missed by both. |
| 16-Q H6 | Both miss pwdva-18 (RB gets 17/19/20; clf gets only the pair) | "I do not want a divorce… stay in the house" — pwdva-18 protection-order gap shared by both. Candidate graph/extraction gap, unproven. |
| 16-Q H14 | Both miss hma-13 only (everything else exact) | Divorce case *pending* in Family Court + custody + school fees. Both systems fail to emit hma-13 from a pending divorce proceeding. **Strongest single ceiling candidate in Run #1**: suggests the hma-13 route keys on `divorce_asked`, not on `proceeding_pending_hma`. Needs an oracle check with gold labels before it is called a ceiling. |
| Brutal B-214, B-215 | **Both silent** (Kannada, residence / residence+custody) | Shared Kannada silence. RB is silent on 15/16 Kannada anyway; this is a Stage-1 Kannada gap, not a graph ceiling. |
| Brutal B-216 | Clf partial (hma-13, bns-316), RB silent; both miss bnss-144+pwdva-20 | Kannada multi-issue (divorce+stridhan+maintenance). Shared multi-issue-in-Kannada gap. |

**Ceiling verdict for Run #1: zero items are proven pure-graph-ceiling
failures.** The v8-corpus oracle ceiling (52.76%, post-F4) does not transfer
to these sets — it measures graph-vs-labels agreement on synthetic v8
records, not on Kaanoon/Brutal/16-Q. The degraded 9/16 oracle is a
missing-input artifact (diagnosis §#7) and must not be quoted. The honest
split of the 146 real-set fails is:

- **128 classifier-only** (87.7%) — training-data fixable in principle.
- **15 gated-in-GT** (10.3%, overlapping with the 128 — all 15 are
  classifier-only fails) — classifier fact-head failures
  (`divorce_asked`, `proceeding_pending_hma`, `being_filed`).
- **18 both-fail** (12.3%) — shared Stage-1 failure in different modes;
  of these, only **H14 (hma-13 from pending proceeding)** and partially
  **H6 (pwdva-18)** are even candidates for a graph-side cause, and neither
  is proven without a gold-label oracle run on the 16-Q.
- **0 proven graph-ceiling items.** Any fix pass that starts by changing
  the graph is fixing the wrong layer for Run #1's failures — with the
  single exception of the hma-13/13b label collision (§3, cluster 6),
  which is a label decision, not a graph-capacity issue.

One more honesty note: Kaanoon expected sections are graph-derived
(`data/kaanoon_eval/build_heldout.py` annotations, per the overnight plan
§2.3), yet rule-based fails 14/28 — so Kaanoon both-fail reflects Stage-1
extraction failure on real text, not graph incapacity. Kaanoon measures
agreement with the graph on real phrasing, not independent legal truth.

---

## 6. Ranked clusters with concrete data-fix specs

Costs are counted as real-set fails touched (clusters overlap; a C1 row can
touch clusters 1, 3 and 4 at once — the ranking is by fails touched, and the
specs are written so a record can serve two clusters only if it is built as
an explicit minimal pair). Total proposed: **~6,450 records**, in three
tiers. Tier 1 (clusters 1–6, ~4,200 records) is the minimum fix pass;
Tier 2 (7–11, ~2,100) follows; Tier 3 (12, ~150) is small and Kannada-only.
This supersedes the Phase C 4,800 allocation in size but keeps its shape
(residence / custody / divorce / multi-issue / Kannada); the per-cluster
counts below are re-derived from the failure counts in §§1–3, not copied
from Phase C.

### Ranked cluster table

| # | Cluster | Real-set cost (fails touched) | Data fix (records / shapes / labels / language) |
|---|---|---|---|
| 1 | **Multi-issue composition** — model passes single-relief, fails composed items | Brutal C1 25/30 fail; 16-Q 8/8 fails multi-section, 5/8 GT≥4; Kaanoon 10/22 fails multi-GT; Brutal GT≥3 fails 41 vs 9 passes; GT≥4 fails 25 vs 1 pass | **900 records.** EN 350 / KN 300 / Kanglish 250. Every record combines 2–4 requested issues from the attested combos: divorce+maintenance+custody (250), residence+maintenance+custody (200), stridhan+maintenance+divorce (150), maintenance+residence+divorce (150), custody+residence+stridhan (150). Half ≤ 25 words (Brutal-shaped), half 40–120-word narratives (Kaanoon-shaped). Each record labels EVERY issue as requested/incidental/denied — never copy the question-level label onto all clauses (the A3 clause-supervision risk). Include 150 records where one mentioned issue is explicitly incidental (e.g. "my sister also wants custody" — not the claimant's) to teach requested-vs-incidental. |
| 2 | **Silence / non-emission** — 60 silent rows, eats commonest sections | 53 Brutal + 5 Kaanoon + 2 16-Q = **60/146 fails (41%)**; silent GT: bnss-144 18, pwdva-20 16, gwa-1890 14, pwdva-18 12 (Brutal); all 5 Kaanoon silences expect the custody triple | **500 records + a process fix (not data alone).** Data: 500 short (≤ 25-word) single-relief records across all sections (residence 120, maintenance pair 120, custody 120, divorce 80, stridhan 60), EN 200 / KN 150 / Kanglish 150, phrased as layman one-liners ("They changed the lock", "How much money can I get every month?") — the H4/H9 shapes that currently produce nothing. Process (file as a fix-pass requirement, not a data count): thresholds must be fit on genuine held-out OOF predictions (Run #1's were in-sample, moved exact by 2/7,500 — diagnosis §#5); do not ship thresholds fit on train. If silence persists after the data, the head-confidence/threshold layer is the next suspect, not more data. |
| 3 | **Residence triple pwdva-17/18/19** — most-missed section family | Misses: Brutal 18+22+18 = 58 section-misses; 16-Q 4+5+4 = 13; Kaanoon 2. C1 residence misses 13/12/12. H4/H6/H13 (16-Q) all fail on it | **800 records.** EN 300 / KN 250 / Kanglish 250. Shapes: lockout/changed-lock (200, incl. house-in-husband's-name vs joint-name vs wife's-name variants), thrown-out / asked-to-leave (200), protection-order ask with and without violence (200), stay-in-house with maintenance but no divorce (200 — the H6 shape: "I do not want a divorce, I want to stay"). Every record distinguishes pwdva-17 (residence order) vs 18 (protection) vs 19 (residence, shared household) as separate labels — never emit the triple as a block. Include 100 minimal pairs: same facts, violence present vs absent → pwdva-18 flips. |
| 4 | **Maintenance-pair paradox (bnss-144 / pwdva-20)** — over-fires on Kaanoon, under-fires on Brutal | Kaanoon: extra 15+15, missed 0+0 (never missed, always extra). Brutal: missed 24+23 AND extra 14+21. 16-Q: missed 1+1, extra 0. Kaanoon fails involving the pair: 17/22 | **700 records, built as minimal pairs.** 350 pairs (EN 140 / KN 105 / Kanglish 105 pairs). Each pair shares the same money facts and differs in exactly one bound fact: (a) maintenance requested vs maintenance merely mentioned/asked-about (120 pairs — the E09/E11 shape); (b) DV/compensation present vs absent → pwdva-20 flips while bnss-144 stays (120 pairs — the Kaanoon over-fire shape); (c) interim maintenance in ongoing DV case vs fresh maintenance ask (110 pairs — the E08 pass shape vs E07 fail shape). Labels: bnss-144 and pwdva-20 as independent heads, never a bundled pair. |
| 5 | **Custody triple gwa-1890 / hmga-1956-s6 / welfare-principle (+ hma-26)** — dropped on request, invented on mention | Misses: Kaanoon 4+5+5 = 14; Brutal gwa-1890 17; 16-Q 1+1+1. All 5 Kaanoon silences expect the triple. H1 invents the triple on a maintenance question | **700 records.** EN 280 / KN 210 / Kanglish 210. Shapes: custody requested with child age stated (250 — include under-5 vs over-5 explicitly, the hmga-1956-s6 residual the v4.3 ceiling names; child-age must be a bound fact, not prose); custody mentioned but NOT requested, e.g. children mentioned in a maintenance question (150 — the H1 anti-shape, expected = no custody sections); custody inside pending HMA proceeding → hma-26 (150 — vs gwa-1890 when divorce merely asked, the bank's own rule); third-party claimant (grandmother/uncle, 100 — the v4.3 M4/M8 distinction; expected must NOT include hmga-1956-s6 for a non-parent claimant); father-in-law / in-law custody interference (50 — the E22/E24 shape). |
| 6 | **Divorce hma-13 / hma-13b / hma-25 / hma-24 (+ the 13/13b collision)** | Misses: Kaanoon hma-13 4, hma-13b 3, hma-25 2; Brutal hma-13 12, hma-13b 4, hma-25 4, hma-24 5; 16-Q hma-13 2. Gated-in-GT hma-13 ×9 (8 Brutal + H5). Frozen sole miss SYN-VA-0105 is 13b-vs-13 | **600 records + one label decision.** First, the open PC-5 decision: settle whether hma-13b is a distinct emit-able section or a variant of hma-13, then relabel consistently (diagnosis §#8 — still open). Data: EN 240 / KN 180 / Kanglish 180. Shapes: contested divorce expressly asked (150 — must set `divorce_asked` supported; the gated-9 fix); mutual-consent divorce, both agreeing (150 — hma-13b + hma-25, the E13/E14 shape); divorce contemplated / "if I file" / merely asked-about, NOT asked (100 — expected = no hma-13, the D1-A boundary; include the B-012/B-022/B-026 adjudicated shapes); divorce case already pending + custody/money (100 — the H14 shape; expected includes hma-13 from `proceeding_pending_hma`); permanent alimony hma-25 vs interim hma-24 vs bnss-144 (100 minimal pairs — the C8/C12 confusion pairs). |
| 7 | **Stridhan vs maintenance (bns-316)** — missed on real phrasing, confused with the pair | Brutal miss 20, extra 7; C3 8/20 fail (miss bns-316 7); Kaanoon E18 miss; C7 miss 4; C9 extra bns-316 3 | **500 records.** EN 200 / KN 150 / Kanglish 150. Shapes: gold/jewellery kept by in-laws, no demand yet made (150 — bns-316 with `demand_made` denied; the bank's 'demand' kind); stridhan sold/mortgaged by husband (100); stridhan return asked alongside maintenance ask (150 — bns-316 + bnss-144, must keep both, not collapse to the pair); stridhan mentioned incidentally in a maintenance story (100 — expected = maintenance only, the C9 anti-shape). Cross-language consistency required: EN and KN/Kanglish must route stridhan identically — the v8 F5 finding (EN stridhan→hma-27 vs KN/Kanglish stridhan→bns-316) must not be re-taught. |
| 8 | **Empty-GT over-fire ("no section applies")** — Kaanoon-specific | Kaanoon 5/7 empty items wrong (clf 2/7, RB 4/7); Brutal 3/18 wrong (clf 15/18 — not a Brutal problem); 16-Q 0/1 wrong | **300 records.** EN 150 / KN 75 / Kanglish 75. Shapes: general legal-information questions with no relief sought (100 — the E25/E27 pass shapes, "can I live separately?", "pros and cons of joint purchase"); questions about someone else's case / hypotheticals (100); out-of-scope family questions with no remedy (100). Every record has empty `expected_sections` AND an explicit `in_scope: false` or no-requested-issue label — the model must learn "mentions family law, requests nothing" as a distinct outcome, not as a weak maintenance signal. Note the F5/F6 finding: 75 `in_scope: false` v8 records carry empty facts — the fix pass must not repeat that shape (empty facts teach silence, not a decision). |
| 9 | **Negation / contrast (C7) + divorce-negation** | C7 10/16 fail (miss bns-316 4, pwdva-18 3); H6 "I do not want a divorce" fails both systems on pwdva-18; Kaanoon negation does NOT separate pass/fail (12/22 vs 5/6) — scope this cluster to Brutal/16-Q shapes | **400 records, all minimal pairs.** 200 pairs (EN 80 / KN 60 / Kanglish 60 pairs). Each pair flips exactly one polarity: divorce wanted vs explicitly not wanted (50 pairs — H6 shape, expected keeps residence+maintenance, drops hma-13); violence denied vs affirmed (50); demand made vs not yet made (50 — stridhan); "I want X, not Y" contrast pairs (50). Labels must include `denied`/`conflicting` fact states — Run #1's corpus has denied 1.0% / conflicting 0.1% of fact labels (diagnosis §#6); require ≥ 300 conflicting and ≥ 500 denied-issue examples across the whole fix pass, counted before training. |
| 10 | **Adversarial robustness: role reversal (C8), court/forum traps (C11), paraphrase (C14), quantum (C12)** | C8 8/12, C11 7/12, C14 8/12, C12 6/8 fail. C8 extra pwdva-20 ×5 / bnss-144 ×3 (male claimant read as female claimant); C12 extra pwdva-20 ×4; C14 fails avg 28.2 words vs 12.2 passes | **500 records.** EN 200 / KN 150 / Kanglish 150. Shapes: role-reversed claimant — husband/father as claimant, wife as respondent (150, with `claimant_sex`/`claimant_role` labels correct — the F3 role-swap residual class); same question in layman paraphrase without legal keywords, esp. custody without the word "custody" (150 — "stay with me / remain with me / take my child", the §4.2 paraphrase gap); quantum-only questions — "how much?" with no other relief (100 — the H9/C12 shape; expected = bnss-144+pwdva-20 only, no invented sections); forum/procedure traps — pending case in the "wrong" forum, birth/death registration (100). |
| 11 | **HMA 27/26 prerequisite (C6)** — pending/being-filed facts | C6 10/16 fail; hma-27 miss 6; gated-in-GT hma-27 ×4, hma-26 ×1; extra bnss-144/pwdva-20 ×4 each | **400 records.** EN 160 / KN 120 / Kanglish 120. Shapes: joint property + HMA proceeding pending (100 — hma-27 applies); joint property + divorce merely contemplated / "if I file" (100 — hma-27 does NOT apply, the adjudicated B-012/B-022/B-026/B-112/B-120 boundary); joint property + proceeding being filed, definite will-file statement (100 — hma-27 applies); custody inside pending HMA proceeding → hma-26 vs outside → gwa-1890 (100 — same pending/being-filed trigger). Every record binds `proceeding_pending_hma` / `being_filed` explicitly — these are the two fact heads whose absence caused 5 of the 15 gated-in-GT misses. |
| 12 | **Kannada residual (C13)** — smallest cost, classifier's strength | 3/16 fail (B-214, B-215, B-216 — all multi-section Kannada; also the only 3 Brutal both-fails). RB fails 15/16 here, so this is not a "fix Kannada" cluster, it is a "multi-issue in Kannada" cluster | **150 records, all Kannada (kn script 100, kn_roman 50).** Multi-issue Kannada: residence+custody (50 — B-215 shape), divorce+stridhan+maintenance (50 — B-216 shape), residence-only with proceeding mentioned (50 — B-214 shape). Native-speaker check required before use (bank header: C13 `kannada_check_needed`, still open). Do NOT build these from EN templates by translation alone — the v8 F5 finding shows EN/KN label routing already diverges (stridhan). |

### Tier summary

- **Tier 1 (clusters 1–6): ~4,200 records** — multi-issue, silence, residence,
  maintenance-pair, custody, divorce. This is the minimum fix pass. If only
  one data round is possible, build this tier.
- **Tier 2 (clusters 7–11): ~2,100 records** — stridhan, empty-GT, negation,
  adversarial robustness, HMA prerequisite.
- **Tier 3 (cluster 12): ~150 records** — Kannada multi-issue residual.
- **Total: ~6,450 records.** Language split overall ≈ EN 35% / KN 33% /
  Kanglish 32% (mirrors the v8 corpus, so no language is starved).
- **Invariants for the fix pass** (count before training, do not assume):
  denied/conflicting fact states ≥ 500 / ≥ 300 (diagnosis §#6 minimums);
  ≥ 40% multi-issue by *derived requested issues*, not by section count
  (the 54.5%-vs-30.2% correction in the overnight plan §3.0);
  0 shared 8-grams vs 16-Q / Brutal / Kaanoon (full-corpus refs check);
  per-cluster coverage counted from the built file, not from the plan.

---

## 7. What would NOT fix these failures

- **More of the same synthetic templates.** 2k→4k→7.5k bought 65.8% →
  94.0% → 99.8% frozen and *lowered* real accuracy. The clusters above are
  all defined by shapes the templates do not contain (long narratives,
  proceedings, paraphrase, minimal-pair contrasts).
- **Threshold tuning on the frozen split.** Saturated (99.8%); Run #1's
  in-sample calibration moved exact by 2/7,500. Silence needs held-out OOF
  + short-real-phrasing data (cluster 2), not a tau tweak on frozen.
- **Graph changes first.** §5: 0 proven graph-ceiling items in Run #1;
  128/146 fails are classifier-only. The two graph-adjacent items are a
  label decision (hma-13/13b, cluster 6) and an oracle check to run
  (H14's hma-13-from-pending-proceeding) — both are small, named, and
  must not be used to justify a graph rewrite before the data lands.
- **Replacing rule-based with the classifier.** On every real set the pure
  classifier is worse (Kaanoon −8, 16-Q −6, Brutal −101 exact vs RB).
  The classifier's role remains Kannada + a future merged system.
- **Backbone swap as a fix.** Pure MuRIL (129/230) beats pure mmBERT
  (114/230) by 15 items, but both are ~100 items behind rule-based on
  Brutal. A backbone swap does not touch any cluster in §6.

---

## 8. Per-set failure tables (condensed, for the merge)

### Kaanoon-28 (classifier 6/28)

| Cluster | n | Clf | RB | Dominant failure |
|---|---|---|---|---|
| custody | 5 | 0/5 | 3/5 | silent 3; default-pair extra on the rest |
| eviction | 3 | 0/3 | 0/3 | both systems fail all 3, differently |
| maintenance | 5 | 1/5 | 3/5 | default pair instead of / in addition to answer |
| divorce | 5 | 1/5 | 3/5 | default pair instead of hma-13/13b/25 |
| restitution | 4 | 1/4 | 1/4 | silent 2 (both systems silent on E22/E24) |
| joint_property | 2 | 1/2 | 1/2 | default pair instead of hma-13b |
| stridhan | 2 | 1/2 | 1/2 | default pair instead of bns-316 |
| violence | 2 | 1/2 | 2/2 | default pair instead of hma-13 |

### Brutal-230 (classifier 114/230)

Worst categories: C1 5/30, C12 2/8, C8 4/12, C14 4/12, C6 6/16, C7 6/16,
C3 8/20, C11 5/12, C9 8/16, C5 11/20. Best: C10 12/12, C13 13/16,
C2 15/20, C4 15/20. Full table in §2.

### 16-Q (classifier 8/16)

Fails: K0, H1, H4, H5, H6, H9, H13, H14 — all multi-section; residence
triple missed in 5 of 8 (H4, H5, H6, H13 + K0); hma-13 missed in 2 (H5, H14);
silent in 2 (H4, H9). Full table in §3.

---

## 9. Files, provenance, and limits

- Every number in §§0–5 was recomputed from the JSON rows by the mining
  script; the script and per-row dump are scratch (`/tmp/lane_d_mine.py`,
  `/tmp/lane_d/lane_d_rows.json`) and are not part of the working copy.
- Kaanoon expected sections are graph-derived (overnight plan §2.3) — Kaanoon
  numbers measure agreement with the graph on real phrasing, not independent
  legal truth. Brutal GT is the frozen bank v1 (adjudicated 2026-11-27;
  second-rater full agreement 45/58). 16-Q GT is v2 D1-A.
- This lane did not inspect classifier internals (no per-head predictions
  were dumped in Run #1 — only section outputs). Cluster-to-head attribution
  (e.g. "missing `divorce_asked`") is inferred from the graph gates and the
  section outputs, not measured from head logits. The next training run
  should dump per-head predictions so the fix pass can be verified
  head-by-head, not only section-by-section.
- The v8 corpus (4,805 records) was not re-mined here — that is the Phase 1
  merge report's territory. The specs in §6 are for new data to be built
  against the v8 schema, and must pass the same gates (schema, spans,
  full-corpus refs, verifier-as-screen) before training.
- Open items for other lanes: (a) oracle check with gold labels on H14/H6
  (is hma-13-from-pending-proceeding / pwdva-18 a graph gap?); (b) the
  PC-5 hma-13/13b label decision; (c) native-speaker check of C13 Kannada
  and of any new Kannada records; (d) the loader/head-dump instrumentation
  for the next run.

## 10. Bottom line for the parent

- Verified: frozen 499/500, Kaanoon 6/28, Brutal 114/230, 16-Q 8/16 — all
  recomputed from the prediction dumps, all matching the diagnosis.
- 146 real-set fails; **128 (87.7%) are classifier-only** — rule-based
  passes the same question through the same graph. The graph is not the
  bottleneck for Run #1; the training data is.
- Top 5 failure clusters (by cost): (1) multi-issue composition
  (C1 25 fails; every 16-Q fail multi-section); (2) silence, 60 rows
  (41% of all fails); (3) residence triple pwdva-17/18/19 (58 Brutal +
  13 16-Q section-misses); (4) the bnss-144/pwdva-20 paradox — over-fired
  15× each on Kaanoon, under-fired 24×/23× on Brutal; (5) custody triple
  (14 Kaanoon misses; all 5 Kaanoon silences expect it).
- Data fix: ~6,450 records in 3 tiers (Tier 1 ~4,200: multi-issue,
  silence, residence, maintenance-pair minimal pairs, custody, divorce),
  with concrete shapes, labels and language splits per cluster in §6.
- Ceiling split: 0 proven graph-ceiling items; 15 gated-in-GT rows are
  classifier fact-head failures, not gate errors; the only ceiling
  candidates are H14 (hma-13 from a pending divorce proceeding) and
  partly H6 (pwdva-18) — both need a gold-label oracle check, neither
  is proven.

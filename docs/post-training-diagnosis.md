# Post-training diagnosis — LAYA v7.1 classifier (Kaggle submitted kernel, 28–29 Nov 2026)

**Date:** 2026-11-29 (written ~13:00 IST)
**Scope:** read-only diagnosis after the Kaggle v7.1 training run. No training run, no GitHub push, no repo modification.
**Deliverable requested by:** Nivedh (voice call 2026-11-29 ~12:38 IST) — "deeply check what all issue after even training also."

## Provenance — read this first

- **All run numbers below are LOG-DERIVED, not recomputed.** Source: `~/workspace/kaggle-logs/kernel-v1.log` (5,864 lines, pulled fresh 2026-11-29 with the Kaggle CLI wrapper from submitted kernel `knnivedhbhat/notebookc0ca5cf1b2`, status COMPLETE). Every number was re-read from that log and matches the 29 Nov morning log read — **no disagreement found**.
- **Checkpoints and result JSONs are NOT on disk locally.** The Kaggle output download to `~/workspace/kaggle-output-v1` was still in progress at write time (188 MB downloaded, `results/` not yet present). So: per-item breakdowns beyond the log's printed first-10/first-8 miss lists are **not available yet** — the Kaanoon remaining 12 misses and the Brutal silent-by-category split are unknown until the JSONs land. Nothing in this file invents them.
- **Corpus counts in §2 and §5 were recomputed by Muse** from `data/synthetic_v7_1/train.jsonl` + `validation.jsonl` in the working copy (branch graph-10x, head b543919). Those are the only recomputed numbers here.
- **Never open `test-bank/sealed/*.json` beyond aggregates already logged** — that guard was kept; sealed sets were not re-run in the kernel and are not opened here.
- **No 70% claim is made anywhere in this file.** Nothing below says the target is reachable by any fix until a real run measures it.

## Headline verdict

**The training worked exactly as designed — and proved the design is the problem, not the training.**

| Measure | Classifier (7.5k ckpt) | Rule-based (same run) | What it means |
|---|---|---|---|
| Synthetic frozen-500 | **499/500 (99.8%)**, micro P/R 0.9989, silent 0 | 258/500 (51.6%), silent 212 | The classifier memorised the synthetic grammar |
| Kaanoon-28 (real questions) | **6/28 (21.4%)**, micro P/R/F1 0.3000/0.3333/0.3158, TP/FP/FN 15/35/30, silent 5 | 14/28 (50.0%) | The classifier is **worse than the rule-based system it was meant to replace** |
| 16-Q | **8/16 (50.0%)**, gate rating **4.1** | 14/16 (87.5%), rating 7.6 | −6 exact vs rule-based |
| Brutal-230 | **114/230 (49.6%)**, silent 53, Fb 59 | 215/230 (93.5%), silent 15, Fb 59 | −101 exact vs rule-based |
| Sealed Fresh-20 / Kannada-8 | **not run** | not run | No 70% proof exists in either direction |

The 70% exact target on unseen real questions is **not reached** (best real-text evidence: Kaanoon 6/28 = 21.4%). The classifier passes every Phase B acceptance gate on the frozen split (micro-R ≥0.90, micro-P ≥0.92, exact ≥0.78) — and the plan itself says those are "a sanity gate, not the 70% proof", because the frozen split is in-distribution.

The single most important fact in this file: **frozen-500 99.8% and Kaanoon 21.4% are the same checkpoint in the same run.** A model that is near-perfect on the training distribution and near-useless on real questions has not learned family law — it has learned template grammar.

---

## Ranked issues (by impact on reaching 70% exact on unseen real questions)

### #1 — DATA: the synthetic corpus teaches template grammar, not real-question language
**Type: DATA (biggest blocker)**

**Evidence (log-derived + recomputed):**
- Same checkpoint, same run: frozen-500 499/500 (99.8%) vs Kaanoon 6/28 (21.4%) vs Brutal 114/230 (49.6%). The gap is distribution, not capacity — per-head val metrics at 7.5k epoch 4 are ~0.99 on every head (issue macro 0.9871, fact macro 0.9905, enums ~1.0).
- **Leak measured by Muse, not just claimed:** 500/500 validation items share their block signature with train (computed from `data/synthetic_v7_1/{train,validation}.jsonl`: 199 distinct train block signatures, 183 val signatures, 100% overlap). The roadmap's "500/500 share the same block signature" is confirmed.
- **Labels are graph-derived, not independent:** `validation.jsonl` carries no `expected_sections`; expected sections are produced by running Graph v4 on the gold labels (`tests/recall_eval.py::expected_sections`). So 499/500 measures "does the classifier reproduce what the graph would say from the same labels" — the graph grading its own extraction (oracle doc, `docs/impl_phaseA_A2_oracle.md`).
- **Precision collapses on real text:** Kaanoon micro-P 0.30 (35 FP vs 15 TP). The classifier does not just miss sections on real questions — it invents wrong ones.
- **Learning curve is a template curve:** 2k → 329/500 (65.8%), 4k → 470/500 (94.0%), 7.5k → 499/500 (99.8%) on the frozen split, while Kaanoon went *down* vs rule-based (14/28 → 6/28). More of the same synthetic data will not fix this — both consultations already said 20k repetitive templates can still sit below 70%.

**Fix:** Phase C of the 70% plan — ~4,800 targeted **LLM-diversified narrative** records (not more templates): fact-bundle-conditioned generation with statutory keywords forbidden, dual-verifier round-trip (keep only 100% label agreement), 5% human spot-check on KN/Kanglish. Allocation per plan: residence/lockout/DV 1,300; joint property vs Stridhan 1,100; custody/welfare 950; divorce modes/pending/interim 850; multi-issue spoken Kannada + Kanglish 600.
**Concrete next step:** generate the 4,800 narratives with the Phase C pipeline code, run the dual-verifier filter, and retrain — do not retrain on another 4k of template rows.

### #2 — EVAL: there is currently no valid unseen measure at all
**Type: EVAL**

**Evidence:**
- Frozen-500 is 100% template-overlapping with train (§#1) and graph-derived (§#1). It cannot be quoted as "unseen" evidence for anything.
- The Kaanoon leakage report (`data/kaanoon_eval/leakage_report.json`) is **STALE vs the current train file** (recorded in the recall swarm tracker) — the 0-shared-8-gram disjointness claim has not been refreshed after the last corpus change.
- The only genuine unseen sets — Sealed Fresh-20 (7/20 baseline) and Kannada-8 (4/8 baseline) — were **not re-run** in the kernel (needs the RTX machine; cannot run here).
- The Human-300 independent holdout (Phase D, ≥80% exact per language pre-sealed gate) **does not exist** — no blind-register / holdout files found in `data/` or `docs/`.

**Fix:** build the Human-300 (100/language, human-written, 0 8-gram overlap with train, inter-annotator κ≥0.85) and a genuinely group-disjoint dev set (group by template_family_id / scenario family — Phase A gate A5). Refresh the Kaanoon leakage report after every corpus change.
**Concrete next step:** commission the 300 human-written questions before the next training run; until then, Kaanoon-28 is the only real-text evidence and must be quoted as such (n=28, Wilson [0.10, 0.40] at 6/28).

### #3 — TRAINING: the classifier defaults to bnss-144 + pwdva-20 and goes silent on the residence / custody / divorce clusters
**Type: TRAINING (failure pattern, not a separate cause — the cause is #1; the pattern is what Phase C must target)**

**Evidence (log-derived, full miss lists as printed in the log):**
- **Kaanoon, custody 0/5:** KAN-E01, E02, E03, E05, E06 all miss; 3 of them silent. Maintenance E07/E09/E10/E11 miss (E08 not in the printed first-10; unknown). Divorce E12 misses (hma-13 expected, got bnss-144 + pwdva-20).
- **16-Q, all 8 misses printed:** pwdva-17/18/19 (residence) missed in 5 of 8 (K0, H4, H5, H6, H13); hma-13 (divorce) missed in H5 and H14; silent on H4 and H9. H1 over-fires the same custody cluster (gwa-1890, hmga-1956-s6, welfare-principle as FPs on a maintenance question) that it misses elsewhere — the model cannot tell *when* custody/welfare sections apply.
- **Brutal, first-10 misses:** 5/10 silent (B-002, B-006, B-008, B-010, B-012), concentrated in residence (pwdva-17/18/19) and hma-13/hma-26 items. Per-category (names from `brutal-test-200-plan.md`): C1 multi-issue 5/30 (worst), C8 role reversal 4/12, C12 quantum 2/8, C14 adversarial paraphrases 4/12, C11 court/forum traps 5/12, C6 HMA 27/26 prereq 6/16, C7 negation/contrast 6/16. **C10 out-of-scope 12/12 (perfect)** and **C13 Kannada 13/16** are the classifier's only strong categories.
- Micro-recall on real sets: 16-Q 0.6226, Kaanoon 0.3333, Brutal 0.5711 — vs 0.9989 on the frozen split. The failure is recall, not precision, on the 16-Q and Brutal; on Kaanoon it is both (micro-P 0.30).

**Fix:** the Phase C allocation already targets exactly these clusters (residence 1,300 / custody 950 / divorce 850), plus counterfactual minimal pairs (custody vs residence, divorce_asked vs being_filed, Stridhan vs joint property, mentioned vs requested) and the A8 fact-binding representation — the classifier currently emits unbound per-head states, so it cannot distinguish "custody mentioned in passing" from "custody requested".
**Concrete next step:** when Phase C data is generated, verify per-cluster coverage *before* training (count residence/custody/divorce records in the new file) and add a per-cluster acceptance check to the next backtest.

### #4 — GRAPH / DATA: 21 graph keys have no classifier producer; Stage 1 emits none of the v7.2 keys
**Type: GRAPH + DATA**

**Evidence:**
- Oracle doc (`docs/impl_phaseA_A2_oracle.md`, Lane B notes): **"21 graph keys have no classifier producer"**, so a PG/PP oracle run "will systematically miss the branches those keys gate (`interim_only_asked`, post-order split facts, `*_negated`)". The 10x swarm had earlier found 8 dead keys; the 21-key count is the current classifier-producer gap.
- v7.2 integration report (`docs/v72_integration_report.md`): Stage 1 emits no `governing_regime` / `hmga_applicable` / date keys; **~100+ Stage 1 fact keys still needed** (Lane 05: 40, Lane 06: 25+). The 71 new routes and 47 new sections (graph v4.2, 83 sections) can never fire.
- Measured consequence: v7.2 wiring changed **exact-match numbers on zero backtests** — frozen-500 258/500, Kaanoon 14/28, 16-Q 14/16, Brutal 215/230, all unchanged after the merge (v72_status.md coordinator outcome). The graph got bigger; the system did not get better, because nothing feeds the new branches.

**Fix:** Phase A gate A1 — audit all 28 fact keys + 3 enum heads against the graph's exact input dictionary; give every key a defined producer (classifier head or deterministic derivation); then wire the ~100 v7.2 keys.
**Concrete next step:** run the A1 schema check (`src/laya_v7_classifier.py` vs `src/laya_v7_graph.py` input dictionary) and file the uncovered-key list; do not add more graph routes until the existing ones have producers.

### #5 — TRAINING: "OOF calibration" was in-sample, not out-of-fold — the thresholds are near-vacuous
**Type: TRAINING (method)**

**Evidence (log-derived):**
- `scripts/calibrate_thresholds.py` ran on predictions dumped from the **train split** (`oof-preds.jsonl`, 7,500 records, "train split only") with the fully trained checkpoint. The model had memorised train: **7,490/7,500 = 99.9% section-exact** on the same records.
- Result: OOF exact 0.9993 at kappa=50 vs 0.9988 at tau_0 — calibration moved exact by **0.0005**. Micro-P 0.9997, micro-R 1.0 on the calibration set. Thresholds fit on saturated predictions cannot discriminate.
- The plan required **5-fold OOF** temperature scaling + Empirical Bayes shrinkage; the run did single-pass in-sample "OOF" instead. Thresholds *were* applied in the backtest (`src/laya_integrated.py:186` loads `thresholds.json`, `:198` decodes with it — verified in the working copy), but they carry almost no signal.
- The frozen-500 guard held (Val-500 NOT touched by calibration — sha256 + filename check in the log), so the 499/500 is not calibration contamination. The problem is the opposite: calibration was done where there was nothing left to calibrate.

**Fix:** proper K-fold OOF — retrain K folds (or hold out a calibration fold the model never saw) and fit thresholds on genuinely held-out predictions; until then, treat all thresholds as uncalibrated defaults.
**Concrete next step:** in the next training run, reserve a 500-record calibration fold disjoint from train *and* from the frozen validation split, and re-fit thresholds on it before backtesting.

### #6 — TRAINING: rare states are starved — "conflicting" fact = 236 labels in 8,000 records (0.1%)
**Type: TRAINING / DATA**

**Evidence (recomputed by Muse from the corpus):**
- Fact-state distribution, train+val (224,000 fact labels): unknown 195,269 (87.2%), supported 26,278 (11.7%), denied 2,217 (1.0%), **conflicting 236 (0.1%)**.
- Issue-intent distribution (88,000 labels): uncertain 74,737 (84.9%), requested 9,041 (10.3%), incidental 3,497 (4.0%), **denied 725 (0.8%)**.
- Learning-curve consequence (log-derived): fact class 3 (`conflicting`) F1 **0.1111 at 4k → 0.9647 at 7.5k** — it only learns with the full 7.5k, and only in-distribution. Issue `denied` is the weakest issue state at both 4k (0.8333) and 7.5k (0.9574). The 2k run's fact head is the weak head overall (macro 0.5768 vs issue 0.7738).
- The plan's class-balanced focal CE challenger (L3) was **never run** — the run used `--loss weighted_ce` (the plan's preferred L2 starting config, so this is a gap in comparison, not a deviation).

**Fix:** targeted augmentation for denied/conflicting states (counterfactual minimal pairs that flip polarity/negation), and run the L3 focal-CE challenger against L2 on the same grouped dev set.
**Concrete next step:** count denied/conflicting labels in the Phase C generation spec and require a minimum (e.g. ≥300 conflicting, ≥500 denied-issue examples) before training; run L2 vs L3 and keep whichever wins on the *grouped* dev set, not the frozen split.

### #7 — PROCESS: Phase A gates were bypassed — training ran with A2/A3/A5/A6/A7/A8 unexecuted
**Type: EVAL / PROCESS**

**Evidence:**
- The 70% plan §2 exit rule: *"training starts only when A1–A8 all pass."* The kernel log contains **no** oracle run, **no** clause-supervision audit, **no** grouped-split audit, **no** VRAM smoke test, **no** A7 reconciliation, **no** A8 fact-binding design. Only A4 ran — and only the backbone half (mmBERT 34.3% > XLM-R 28.8% > MuRIL 15.1% on the 1,137-dev smoke set); the tokenizer audit (fragmentation, negation minimal pairs) was never filed.
- Status of each gate against the plan (checked 2026-11-29):
  - A1 dead keys + graph contract: code fix exists (10x swarm), **no filed schema audit**; 21 keys still without a producer (§#4).
  - A2 graph oracle: **OPEN** — harness built (`scripts/run_graph_oracle.py`), full oracle blocked on human annotation of gold Stage-1 inputs. Degraded smoke test (facts-only legacy input): **9/16 exact** — the doc explicitly says this is a *missing-input artifact, not a measured graph ceiling* and must not be quoted as "the graph caps at 56%". All 7 misses are missing sections, 0 extra; every miss traces to a trigger the legacy file cannot express (custody_claim in K0/H2/H5/H14, violence/coercive fact for pwdva-18 in H4/H6, birth_cert_asked in H7). The same clusters the classifier misses.
  - A3 clause supervision audit: **not filed** — the #1-ranked danger (copying question-level labels onto every clause) is unaddressed as a measured fact. The classifier docstring claims span-derived clause supervision; no audit verifies it.
  - A5 grouped split audit: **not done — and now fails on the evidence**: 500/500 val items share block signatures with train (§#1).
  - A6 VRAM smoke (RTX 5050, <6.5 GB): **not done** — the run was on Kaggle T4 (2×15 GB); no peak-memory record exists for the RTX.
  - A7 brief reconciliation (Fresh-20 18/5/27 vs 20/7/28): **not done** — still open.
  - A8 fact binding: **not done** — no bound subject/event/span representation exists.
- Consequence: GPU time was spent without knowing the graph ceiling, without a valid dev set, and with meaningless calibration. The plan's §9 risk 1 (gold-input oracle fails → re-scope the target to the measured ceiling) cannot even be evaluated yet.

**Fix:** run A2 (needs a human annotator for gold Stage-1 inputs on a dev set — the Phase D holdout's first slice can serve), A3, A5, A7 before the next training run; record the A2 ceiling and re-scope if GG < 100%.
**Concrete next step:** annotate gold issues+facts+enums for the 16-Q (human, has not seen classifier predictions) — that unblocks the full four-config oracle on an existing set.

### #8 — GRAPH: hma-13 vs hma-13b label collision (PC-5 rename decision still open)
**Type: GRAPH / DATA**

**Evidence (log-derived):**
- The **only** frozen-500 miss is SYN-VA-0105: pred `hma-13b`, expected `hma-13`.
- 16-Q H5 and H14 both miss `hma-13`; classifier Fb includes `hma_13_13b_divorce_not_asked` (1 on 16-Q, 12 on Brutal). Rule-based also misses hma-13 on H14, so this is a label/mapping problem, not purely a classifier problem.
- The PC-5 v4.1 label-collision rename decision was recorded open in the 10x swarm and is still open.

**Fix:** settle the rename/merge decision (HMA s.13 vs s.13B mutual-consent divorce) and relabel the corpus consistently.
**Concrete next step:** one human legal decision on whether hma-13b is a distinct emit-able section or a variant of hma-13; then a corpus relabel pass.

### #9 — EVAL: the MuRIL claim from the other agent's commit is in tension with the smoke benchmark
**Type: EVAL**

**Evidence (log-derived):**
- 3-backbone smoke benchmark (A4, n_smoke_train 2000, n_smoke_dev 1137, 29 dev signatures held out): mmBERT-base **390/1137 (34.3%)**, worst-lang 27.7% kn_roman; XLM-R **327/1137 (28.8%)**; MuRIL **172/1137 (15.1%)**, worst-lang 13.1%. mmBERT was the right pick.
- The other agent's commit fee3c23 ("v7.1: balanced EN/KN/Kanglish MuRIL extractor + hybrid chatbot auto mode (227/230 Brutal, 418/498 grouped_dev)") claims a MuRIL-based system at 227/230 Brutal — with **zero provenance** (Lane 07: "UNVERIFIED (zero provenance, checkpoint null, dirty tree)"), and the grouped_dev baseline does not reproduce (307/498 recomputed vs 314 claimed). These two claims cannot both be right about MuRIL.

**Fix:** reproduce fee3c23 from its checkpoint/log before adopting MuRIL anywhere; keep mmBERT as the backbone.
**Concrete next step:** ask for the fee3c23 checkpoint + run log, or mark the claim unverified and do not build on it.

### #10 — GRAPH / PROCESS: v7.2 and graph-10x are done locally but unpushed, unreviewed, and the latency gate is still red
**Type: GRAPH / PROCESS**

**Evidence:**
- Remote head still 91769ce (verified 2026-11-28). The v7.2 work (41 files, 6 commits) and the graph-10x branch (b543919, 12 commits, 44 files, +27,854/−140) are local only.
- All 71 v7.2 routes need human lawyer review; ~65% of the new fact keys are unverified; no section meaning has direct India Code verification (mirror sites only).
- CI: license gate now passes on 91769ce, but G14-CPU + G15 still fail — the student ONNX model (`models/student_int8.onnx`) has not landed, so latency cannot even be measured. (The classifier itself is fast: 0.026s/Q on 16-Q, 0.133s/Q claimed on GPU — but that is not the student-distilled latency the gate measures.)

**Fix:** human legal review of the 71 routes + India Code verification of section meanings, then push (needs the GitHub sign-in fix); land the student ONNX so G14/G15 can be measured.
**Concrete next step:** the v7.2 push is blocked on sign-in, not on code — fix the sign-in first, then push; review can proceed in parallel on the local branch.

---

## What the classifier actually won (do not lose this)

- **Brutal C13 Kannada 13/16 vs rule-based 1/16.** The classifier solved the one category the rule-based system could never fix — Kannada-form questions. Rule-based Brutal is 215/230 with *every* category at 100% except C13 (1/16) and 15 silent items; its bar failure is entirely the Kannada gap. The classifier is the only path to Kannada, even though it is worse overall.
- **C10 out-of-scope 12/12 (perfect)** and C4 residence-over-firing 15/20, C2 maintenance 15/20 — the classifier does learn *some* real distinctions.
- **Backbone choice validated:** mmBERT > XLM-R > MuRIL on the smoke benchmark (§#9).
- **Latency is not the problem:** 0.026s/Q on the 16-Q backtest (CPU, integrated runtime); the G14 failure is about the missing student model, not the classifier's speed.

## What NOT to do

- **Do not retrain on more of the same synthetic templates.** 2k→4k→7.5k bought 65.8% → 94.0% → 99.8% on the frozen split and *lowered* real-text accuracy. The plan's Phase C diversification is the fix; more templates are the trap.
- **Do not quote 499/500 (99.8%) as system accuracy.** It is a template-memorisation score on a leaky, graph-derived split. The honest current numbers are Kaanoon 6/28 and Brutal 114/230 for the classifier; 14/28 and 215/230 for rule-based.
- **Do not replace rule-based with the classifier.** On every real set the classifier is worse (Kaanoon −8, 16-Q −6, Brutal −101). The classifier's role is Kannada + a future merged system, not a replacement.
- **Do not quote the degraded oracle 9/16 as "the graph caps at 56%".** The oracle doc forbids that reading — it is a missing-input artifact; the true ceiling is unmeasured until gold Stage-1 inputs exist.
- **Do not tune thresholds on the frozen split.** It is already saturated (99.8%); threshold tuning there is fitting noise.
- **Do not claim 70% is reachable by any fix until a real run measures it** — the Human-300 gate (≥80%/language) and the sealed re-run (Fresh-20 ≥14/20, Kannada-8 ≥6/8) are the only proofs that count.

## Appendix A — Phase A gate status (plan §2, checked 2026-11-29)

| Gate | Status | Evidence |
|---|---|---|
| A1 dead keys + graph contract | Partial — code fix exists, no filed audit; 21 keys lack a producer | oracle doc Lane B notes; §#4 |
| A2 graph oracle | OPEN — harness built, blocked on human annotation; degraded smoke 9/16 (missing-input artifact, not a ceiling) | `docs/impl_phaseA_A2_oracle.md` |
| A3 clause supervision audit | Not done | no audit file; kernel log has no audit |
| A4 backbone benchmark + tokenizer audit | Partial — benchmark ran (mmBERT won), tokenizer audit not filed | kernel log, §#9 |
| A5 grouped split audit | Not done — and fails on the evidence (500/500 overlap) | §#1 recomputation |
| A6 VRAM smoke (RTX 5050) | Not done — run was on Kaggle T4 | kernel log |
| A7 brief reconciliation | Not done | still open |
| A8 fact binding | Not done | no bound representation exists |

## Appendix B — Numbers table (all log-derived unless marked)

| # | Number | Source |
|---|---|---|
| 1 | 2k best mean val macro-F1 0.6753; 4k 0.8291; 7.5k 0.9888 | kernel log, training summary |
| 2 | Frozen-500 section-exact: 2k 329/500 (65.8%, silent 43); 4k 470/500 (94.0%, silent 2); 7.5k 499/500 (99.8%, silent 0) | kernel log |
| 3 | Train section-exact 7,490/7,500 (99.9%) | kernel log |
| 4 | Classifier backtest (7.5k ckpt): val 499/500; Kaanoon 6/28 (21.4%); 16-Q 8/16 (50.0%, rating 4.1); Brutal 114/230 (49.6%) | kernel log |
| 5 | Rule-based same run: val 258/500 (51.6%, −3 vs 261 baseline — harness difference, integrated runtime vs v7_backtest evidence mode); Kaanoon 14/28; 16-Q 14/16 (rating 7.6); Brutal 215/230 (93.5%, per_cat all 100% except C13 1/16, silent 15) | kernel log |
| 6 | 500/500 val items share block signature with train (199 train sigs, 183 val sigs) | **recomputed by Muse** from corpus JSONL |
| 7 | Fact states train+val: unknown 87.2%, supported 11.7%, denied 1.0%, conflicting 0.1% (236 labels); issue intents: uncertain 84.9%, requested 10.3%, incidental 4.0%, denied 0.8% (725) | **recomputed by Muse** from corpus JSONL |
| 8 | OOF calibration: kappa=50, OOF exact 0.9993, micro-P 0.9997, micro-R 1.0 — on train-split predictions (7,500 records) | kernel log |
| 9 | 3-backbone smoke: mmBERT 390/1137 (34.3%), XLM-R 327/1137 (28.8%), MuRIL 172/1137 (15.1%) | kernel log |
| 10 | Config: mmBERT-base, 1-pass pooling, max_seq_len 320, max_clauses 8, bf16, micro-batch 8 / grad-accum 2, lr 2e-5 / head-lr 1e-4, wd 0.01, warmup 0.1, patience 2, max 4 epochs, seed 42, **loss weighted_ce** (focal-CE challenger never run) | kernel log |
| 11 | Classifier Fb: 59 Brutal (statutory_prerequisite_gate 47, hma_13_13b 12), 4 on 16-Q; rule-based Fb: 59 Brutal (all statutory_prerequisite_gate), 3 on 16-Q | kernel log |
| 12 | Kaggle output download: in progress at write time (188 MB, `results/` not yet present) — summary JSONs not yet available for full per-item recomputation | local filesystem, 2026-11-29 ~13:00 IST |

## Appendix C — Files and sources consulted

- `~/workspace/kaggle-logs/kernel-v1.log` / `kernel-v1.txt` (fresh pull, 2026-11-29)
- `~/workspace/laya-v71-work` (branch graph-10x, head b543919): `src/laya_v7_classifier.py` (label vocab, ISSUE_INTENTS/FACT_STATES), `src/laya_integrated.py:186/198` (thresholds loading), `docs/v72_status.md`, `docs/v72_integration_report.md`, `docs/v72_route_registry.json`, `docs/impl_phaseA_A2_oracle.md`, `docs/recall_status.md`, `data/synthetic_v7_1/{train,validation}.jsonl` (recomputed counts), `data/kaanoon_eval/` (28 eval + 16 study)
- `~/workspace/goals/english-family-law-chatbot-retest/files/laya-graph/70-percent-plan.md` (Phase A gates A1–A8, Phase B config/gates, Phase C/D/E)
- NOT opened: `test-bank/sealed/*.json` (guard kept); the Kaggle result JSONs (not yet downloaded).

## Single biggest blocker

**#1 — the synthetic corpus.** The classifier learned template grammar (99.8% frozen) instead of real family-law language (21.4% Kaanoon). Until Phase C's diversified narratives exist and Phase D's Human-300 can measure them, no amount of retraining, threshold tuning, or graph expansion will move the real number — and there is currently no valid unseen measure to prove any improvement at all.

# Lane 3 — Calibration + per-head thresholds (fix report)

- **Lane:** 3 (calibration + per-head thresholds), Laya 10x accuracy push
- **Date:** 2026-11-30
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only)
- **Guardrails kept:** no file under `test-bank/sealed/` opened. No thresholds
  fitted for the new model (it does not exist yet). No thresholds fitted on the
  frozen 500 or on dev. Corpus, graph, and loader untouched. No commit.
- **Inputs read:** `scripts/calibrate_thresholds.py`, `src/laya_calibration.py`,
  `scripts/train_v71_classifier.py` (dump path + docstring),
  `docs/rtx-recall-training-commands.md` §5, the hardcore notebook cell 19,
  `tests/recall_eval.py` + `src/laya_v7_graph.py` (Stage-2 routing),
  Run #1 artifacts under `~/workspace/kaggle-output-v1/laya-family-law/`
  (`models/v71-classifier/oof-preds.jsonl`, `models/v71-classifier/best/thresholds.json`,
  `data/synthetic_v7_1/train.jsonl`, `models/v71-classifier/train_log.jsonl`),
  `docs/hardcore/gap-hunt-10x/lane-f.md` §3 G7, `lane-d.md` §2.2/§6 cluster 2,
  `workspace/goals/english-family-law-chatbot-retest/files/laya-graph/brutal-overnight-training-plan.md`
  §0–§2 (PG-3 / DEC-2).

## §0 — Headline verdict

**The calibration *script* is sound given genuine OOF input. The calibration
*pipeline as executed in Run #1* was not OOF at all — it was in-sample, and
the shipped thresholds are the product of that error.** The script cannot
detect this from the dump alone (same row count, same ids), which is why this
lane adds a verifier that can, a fold builder that makes genuine OOF cheap to
produce, and a patch that records provenance in `thresholds.json`.

Three further findings, all recomputed (not asserted):

1. **Run #1's shipped thresholds moved Stage-2 exact by +5 rows out of 7,500**
   (argmax 7,490 → calibrated 7,495) under the graph code they were fitted
   with — i.e. they fitted noise on memorised data. (The diagnosis's "2/7,500"
   reproduces as the delta under *current* v4.4 routing, 7,213 → 7,215; see §2.)
2. **The shipped `thresholds.json` OOF number (0.9993) is stale under the
   current graph.** Re-scoring the identical dump + identical thresholds
   through current v4.4 routing gives 0.9620. Never quote 0.9993 again; the
   number is meaningless without the Stage-2 code that produced it.
3. **In-sample calibration contains zero evidence about the silence problem.**
   On the Run #1 dump the shipped thresholds suppress 45 active argmax labels
   across 7,500 rows and produce zero excess silence — while held-out reality
   is 38/498 silent on grouped dev and 60/146 silent fails on the real sets.
   No threshold procedure run on in-sample predictions could ever have seen
   this coming.

## §1 — OOF procedure verdict (traced data flow)

### 1.1 What the script does — verified correct *conditional on genuine OOF*

`scripts/calibrate_thresholds.py` (identical md5 in all three copies:
working copy, `notebooks/hardcore-kernel/`, `notebooks/hardcore-data/`):

| Step | Mechanism | Verdict |
|---|---|---|
| Temperature first | One T per head family, grid {0.5…2.0} on OOF NLL | Correct order (scale before thresholding). |
| Global tau_0 | Per family, grid 0.25–0.65 on OOF Stage-2 exact | Correct objective (section exact, not head F1). |
| Per-head tau | F1.2 (recall-weighted) for the ACTIVE state per head on OOF | Correct; recall-weighting is the right bias for a silence problem. |
| EB shrinkage | tau_h shrunk toward family tau_0 with kappa compared in {50,150,300}, best kappa by OOF exact | Correct; heads with few positives collapse to tau_0, which is the safe behaviour for the 36 new fact heads that have ~0 positives in v8 (see §1.4). |
| Coordinate passes | Up to 3 passes, ±0.05 per head + paired moves on 5 graph-coupled (issue, fact) pairs, micro-P floor 0.91 | Correct; paired moves are the right fix for a single-coordinate optimiser. |
| Decode rule | argmax wins; below tau falls back to neutral (`uncertain`/`unknown`) | Matches `src/laya_v7_classifier.decode_with_thresholds()` exactly (read both; same rule). |
| Guards | Refuses frozen-validation sha / `validation` in filename; requires dump count + id set == train file | Correct as far as they go — but see §1.2: they cannot detect in-sample. |
| Stage-2 scoring | `tests/recall_eval.py::predict_sections_from_stage1` → `src/laya_v7_graph.evaluate_stage2_v7` (routing defaults to the current graph load, v4.4 at time of writing) | Correct code path, **but the graph version is not recorded** — fixed by this lane's patch (§4). |

`src/laya_calibration.py` is a **separate, parallel system** (V71-P7-3):
per-head temperature + ECE/Brier/AURC gates, fit on a "calibration split"
(n ≥ 500, never a test bank). It is **not called by the notebook, not called
by `calibrate_thresholds.py`, and has never been run** (no calibration split
exists, no torch on this VM). It produces no `thresholds.json`. For the new
round: **do not apply both systems** (double temperature scaling). Use
`calibrate_thresholds.py` as the decode-time artifact; `laya_calibration.py`'s
ECE/Brier may be computed *report-only* on the genuine OOF dump as a
diagnostic — never as a second fitted temperature.

### 1.2 What is broken — the OOF dump was never OOF

Traced end to end:

- `docs/rtx-recall-training-commands.md` §5 says: *"After the 5-fold grouped
  OOF models are trained on Train-7500 (one model per fold, each excluding
  its fold — **fold files/commands are a Lane A / coordinator item, not in
  this doc yet**)"* — and then gives the dump command that was actually run:
  `--eval-checkpoint models/v71-classifier/best/model.pt --val-file
  data/synthetic_v7_1/train.jsonl --dump-predictions models/v71-classifier/oof-preds.jsonl`.
  That is the **single full checkpoint evaluated on its own train file**.
- `scripts/train_v71_classifier.py` has **no fold option** (`--fold`,
  `--kfold`, `KFold` — none exist; its docstring says *"repeat with --seed
  1..5 … are NOT k-fold — use --train-file / --val-file with Lane 02's fold
  files for true k-fold"*). No fold files exist anywhere in the working copy
  or the Kaggle output.
- The shipped dump proves it from its own bytes: 7,500 rows, ids unique,
  **no `fold` field on any row**, train-file sha256 matches
  `thresholds.json`'s recorded `train_file_sha256`
  (`0de7ddd7…`, recomputed here), and only three model dirs exist in the
  Kaggle output (`v71-classifier`, `-2k`, `-4k`) — no fold models.
- The train log confirms one 4-epoch run (val mean macro-F1 0.7685 → 0.9888);
  there is no second training run to have produced fold predictions.
- **The hardcore notebook repeats the bug.** Cell 19 ("OOF calibration")
  dumps from `models/v71-classifier-hardcore-full/best/model.pt` with
  `--val-file {TRAIN_FILE}` and calls the result OOF. If the new round runs
  cell 19 as written, it ships in-sample thresholds again. Replacement cell
  text is in §3.4 — the notebook file itself was **not** edited by this lane
  (JSON edit risk; coordinator/training lane to apply).

Consequence of the break: every number `calibrate_thresholds.py` optimised
in Run #1 (temperatures, tau_0, per-head taus, kappa, coordinate passes) was
optimised against predictions the model had memorised. The script's own
guards could not catch it — coverage (count + id set) passes trivially for
an in-sample dump, and the frozen-sha guard only excludes the frozen file.

### 1.3 What the script could not do even in Run #1 — head-set drift

Running the current script on Run #1's dump today crashes mid-run with a
bare `KeyError: 'judicial_separation'` (reproduced here, `--limit 200`):
the loader's head list has drifted since Run #1 — **11 → 12 issues,
28 → 64 facts** (v7.2/graph-10x registry expansion). The Run #1 dump carries
the old heads; the script iterates the current `ISSUES`/`FACTS` and dies in
`per_head_tau_oof` after temperature + tau_0 already printed. For the new
round this is not a blocker (the loader emits all 12 issues + 64 facts for
v8 records — verified on `data/synthetic_v8/train.jsonl`, first record:
62/64 facts `unknown`, 2 `supported`), but the crash mode is unacceptable:
a stale dump must fail with a named error, not a `KeyError`. Fixed by the
patch in §4 (up-front head-set validation).

Note for the new round: 36 of the 64 fact heads have ~0 positive gold labels
in v8 (new keys, no generator support yet — Lane E). Their per-head F1.2 tau
is unidentified (the code's empty-denominator convention returns precision =
recall = 1.0, so the grid's first value wins) and EB shrinkage then pulls
them to tau_0 — that is the correct fallback, but the training lane must
record, per head, the gold-active count `N+` from the OOF fit so nobody
reads those taus as measured.

### 1.4 Leakage audit of the script itself

- Frozen 500: refused by sha256 + filename. Verified the sha in the script
  (`7640d067…`) equals the sha of `data/synthetic_v7_1/validation.jsonl`
  (recomputed here). **Pass.**
- Dev: **not refused before this lane** — a `--train-file
  data/synthetic_v8/dev.jsonl` passed the guards (name contains neither
  `validation` nor the frozen sha). Fixed by the patch in §4 (name refusal;
  id/family-level check lives in `verify_oof.py`).
- Sealed: the script never takes a sealed path (train file + OOF dump only);
  nothing to refuse. No sealed file was opened by this lane.
- Gold labels: the dump carries embedded `gold_*` (written by the train
  script's dump step) and the script re-reads gold from `--train-file` via
  `load_corpus_jsonl` for the coverage check. Verified on Run #1 data:
  embedded gold facts == current-loader gold facts on all 210,000
  (7,500 × 28) head values, 0 mismatches. (The current loader returns 64
  fact heads vs 28 embedded — a superset, not a disagreement.)

## §2 — Dry-run: Run #1's in-sample thresholds vs the honest procedure

All numbers below were recomputed by this lane from
`models/v71-classifier/oof-preds.jsonl` + `models/v71-classifier/best/thresholds.json`
(dry-run scripts in `/tmp/lane3_dryrun.py`, `/tmp/lane3_stage2.py` — scratch,
not shipped; the shipped scripts are in §4/§5).

### 2.1 The dump is memorised, not held out

| Measure (recomputed) | Value |
|---|---|
| Rows / unique ids / `fold` field present | 7,500 / 7,500 / **none** |
| Argmax label-exact, issues only | 7,450/7,500 (99.33%) |
| Argmax label-exact, facts only | 7,422/7,500 (98.96%) |
| Argmax label-exact, issues AND facts | **7,380/7,500 (98.40%)** |
| Worst head, argmax accuracy | issue `dv_compensation` 99.55%; worst fact `mutual_consent` 99.73% |
| Mean max-prob (`maintenance` head) / share > 0.99 | 0.8809 / 25.9% |

Even the *worst* of 39 heads is 99.55% accurate by argmax on this dump. No
per-head threshold fitted on it can carry information about held-out
behaviour — the signal is saturated.

### 2.2 Temperature: the fitter "learns" to sharpen memorised probs

NLL grid recomputed on the dump (this is step 1 of `calibrate_thresholds.py`):

| T | Issue NLL | Fact NLL |
|---|---|---|
| **0.5 (shipped)** | **0.1255** | **0.0019** |
| 0.75 | 0.1905 | 0.0047 |
| 1.0 | 0.2470 | 0.0122 |
| 1.5 | 0.3441 | 0.0497 |
| 2.0 | 0.4299 | 0.1157 |

On memorised data, sharpening (T < 1) always wins NLL because the probs are
nearly one-hot and nearly always right. On genuine held-out data a T < 1 is a
red flag, not a finding: an overconfident model being sharpened further.
**Rule for the new round: if the OOF temperature fit returns T < 1 for either
family, report it as a suspicion (memorisation / too-easy OOF), do not
celebrate it.**

### 2.3 The honest comparison: what calibration actually moved

Stage-2 exact recomputed with `tests/recall_eval.py::predict_sections_from_stage1`
(the same scorer the calibration script uses), argmax decode (T=1.0, no
thresholds) vs shipped calibrated thresholds:

| Scoring code | Argmax | Shipped calibrated | Delta |
|---|---|---|---|
| Run #1-era graph code (Kaggle snapshot `src/laya_v7_graph.py`) | 7,490/7,500 (99.87%) | **7,495/7,500 (99.93%)** | **+5** |
| Current working-copy code (v4.4 routing) | 7,213/7,500 (96.17%) | 7,215/7,500 (96.20%) | +2 |

- Under the Run #1-era code the reproduction is **exact**: calibrated
  7,495, micro-P 0.9997, micro-R 1.0, silent-fail rows 0 — byte-identical to
  the filed `thresholds.json` `oof` block. The script's arithmetic is not in
  question; its input is.
- The diagnosis's "moved exact by 2/7,500" reproduces as the delta under
  **current** routing (+2), while the shipped-file delta is **+5**. Both are
  negligible: calibration changed ~0.03–0.07% of rows. A threshold procedure
  that moves 5 rows on the data it was fitted on has measured nothing.
- **The 0.9993 is stale.** Same dump, same thresholds, current routing:
  0.9620 (7,215/7,500). The 280-row gap is graph drift (v4.3/v4.4 gates:
  pwdva-20 DV/s.12 gate, custody companion role gate), not a scoring error —
  `tests/recall_eval.py` is byte-identical between the two copies; only
  `src/laya_v7_graph.py` differs. **Do not quote 0.9993 as a current number.**
  The patch records Stage-2 code shas in `thresholds.json` so this drift is
  visible next time instead of silent.

### 2.4 Split-half "validation" of in-sample predictions measures nothing

Fit per-head F1.2 taus on a random half (A) of the dump, evaluate active-state
micro-P/R on A and on the other half (B) — both halves in-sample:

| | Issue micro-P/R | Fact micro-P/R |
|---|---|---|
| Fit A, eval A | 0.9998 / 1.0000 | 0.9999 / 1.0000 |
| Fit A, eval B | 1.0000 / 1.0000 | 0.9997 / 1.0000 |

A→B agreement is perfect because the model trained on B too. Any "held-out"
split of an in-sample dump is still in-sample. This is the trap a naive
"split the OOF file" check falls into; only fold-model provenance (one model
per fold, each excluding its fold) escapes it.

### 2.5 Silence: in-sample says nothing, held-out says everything

Decoding the Run #1 dump with the shipped thresholds (T=0.5, per-head taus):

| Measure | In-sample dump (7,500) | Held-out reality |
|---|---|---|
| Stage-1 silent rows (no active issue AND no active fact after decode) | 397 (5.29%) — **exactly the 397 out-of-scope records** (`in_scope` supported 7,103/7,500); zero excess silence | Grouped dev (auto): **38/498 silent (7.6%)** (`grouped_dev_auto.json`); real sets: **60/146 silent fails (41%)** (Lane D §2.2, verified by Lane F) |
| Argmax-active labels suppressed by thresholds | 45 labels / 44 rows | — (unmeasurable in-sample) |
| Silent *fail* rows (empty prediction, non-empty gold sections) | 0 under Run #1-era code; 3 under current routing | Kaanoon 5, Brutal 53, 16-Q 2 |
| Heads flagged as threshold suspects by `diagnose_silence.py` | **none** | — (no per-head dev dump exists yet; see §5) |

The honest procedure's difference, in one line: **in-sample calibration
cannot see silence because there is no silence in-sample to see.** The
thresholds it ships are therefore untested exactly where they matter most —
short real phrasings ("They changed the lock", "How much money can I get
every month?") that Lane D names as the H4/H9 shapes.

### 2.6 What genuine OOF would have changed (what this dry-run cannot show)

There is **no genuine OOF prediction set for Run #1** — no fold models were
ever trained, so no honest per-head thresholds for the Run #1 model can be
produced now, and this lane does not pretend otherwise. The comparison above
is therefore *in-sample thresholds vs nothing*, not *in-sample vs honest*:
the honest numbers do not exist and cannot be reconstructed from the shipped
dump. What the dry-run proves is the *size* of the vacuum: every fitted
quantity (T=0.5, tau_0, all 39 per-head taus, kappa=50) was selected on data
where the model is 98.4% label-exact by argmax, and moved the outcome by 5
rows. Any claim that those thresholds generalise is unsupported.

## §3 — Ready-to-run procedure for the NEW training round

### 3.1 Order of operations (training lane)

The full model trains first (existing notebook flow, unchanged); the OOF
machinery runs **after the full checkpoint exists, before its backtest**,
because thresholds change the decoded sections. Fold models train on
~4/5 of train each with the **same** backbone / hyperparams / epochs as the
full run. Fold models early-stop on **their own fold val file — never on
dev** (early-stopping a fold model on dev would leak dev into the OOF
predictions).

```
# 0. On the FINAL train file (after fix lanes land it; re-run if it changes).
#    N=3,240, 483 families at time of writing — do not hard-code N.
python3 scripts/build_oof_folds.py \
    --train-file data/synthetic_v8/train.jsonl \
    --out-dir data/synthetic_v8/oof_folds --seed 20261130
# -> oof_fold{k}_train.jsonl / oof_fold{k}_val.jsonl (k=0..4)
#    + oof_folds_manifest.json. Expected: val 647-649 records per fold.

# 1. Train one fold model per fold (same config as the full run; only the
#    files differ). BACKBONE = smoke winner, as for the full run.
for k in 0 1 2 3 4; do
  python3 scripts/train_v71_classifier.py \
      --train-file data/synthetic_v8/oof_folds/oof_fold${k}_train.jsonl \
      --val-file   data/synthetic_v8/oof_folds/oof_fold${k}_val.jsonl \
      --backbone <SMOKE_WINNER> \
      --epochs 4 --batch-size 8 --grad-accum 2 --lr 2e-5 --head-lr 1e-4 \
      --loss weighted_ce --class-weights --patience 2 \
      --max-seq-len 320 --max-clauses 8 \
      --output-dir models/v71-classifier-hardcore-oof-fold${k} \
      --device cuda --bf16 --grad-checkpoint --seed 42
done

# 2. Dump held-out predictions per fold (each fold model sees ONLY its fold).
for k in 0 1 2 3 4; do
  python3 scripts/train_v71_classifier.py \
      --eval-checkpoint models/v71-classifier-hardcore-oof-fold${k}/best/model.pt \
      --val-file data/synthetic_v8/oof_folds/oof_fold${k}_val.jsonl \
      --device cuda \
      --dump-predictions models/v71-classifier-hardcore-oof-fold${k}/fold-preds.jsonl
done

# 3. Merge the 5 fold dumps, stamping provenance on every row.
#    (The train script's --dump-predictions does NOT write fold fields yet;
#    the merge adds them. sha256 of each fold model's model.pt is the
#    fold_checkpoint value — a path is accepted too, a sha is preferred.)
python3 - <<'EOF'
import hashlib, json
from pathlib import Path
rows = []
for k in range(5):
    ckpt = Path(f"models/v71-classifier-hardcore-oof-fold{k}/best/model.pt")
    sha = hashlib.sha256(ckpt.read_bytes()).hexdigest()
    for line in open(f"models/v71-classifier-hardcore-oof-fold{k}/fold-preds.jsonl"):
        r = json.loads(line)
        r["fold"] = k
        r["fold_checkpoint"] = sha
        rows.append(r)
Path("models/v71-classifier-hardcore-full/oof-preds.jsonl").write_text(
    "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
print("merged OOF rows:", len(rows))
EOF

# 4. VERIFY before calibrating — exit 2 means stop, do not calibrate.
python3 scripts/verify_oof.py \
    --oof-predictions models/v71-classifier-hardcore-full/oof-preds.jsonl \
    --train-file data/synthetic_v8/train.jsonl \
    --folds-manifest data/synthetic_v8/oof_folds/oof_folds_manifest.json \
    --dev-file data/synthetic_v8/dev.jsonl \
    --frozen-file data/synthetic_v7_1/validation.jsonl \
    --full-checkpoint models/v71-classifier-hardcore-full/best/model.pt \
    --out models/v71-classifier-hardcore-full/oof_verify.json

# 5. Calibrate (pure python, CPU, minutes for the per-head fit; the
#    coordinate passes are the slow part — each try_move re-scores all of
#    train through Stage 2, ~10s per full score at N=3,240 on this VM's CPU).
python3 scripts/calibrate_thresholds.py \
    --oof-predictions models/v71-classifier-hardcore-full/oof-preds.jsonl \
    --train-file data/synthetic_v8/train.jsonl \
    --checkpoint-dir models/v71-classifier-hardcore-full/best \
    --kappas 50,150,300 --max-passes 3
# -> models/v71-classifier-hardcore-full/best/thresholds.json

# 6. Only then run the full-checkpoint backtest (G1-G4) — it must use the
#    calibrated thresholds, and the backtest numbers must be reported with
#    the thresholds.json oof_provenance + stage2_code_sha256 alongside.
```

GPU budget (estimate, not a promise): the full 7.5k Run #1 took ~1.3h of GPU
for 4 epochs. Five fold models on ~2,590 records each ≈ 5 × ~0.5h ≈ 2.5h,
plus the full run. Fold models may early-stop earlier (patience 2) — the
estimate is an upper bound, not a quote.

### 3.2 Exact inputs the calibration step needs from the training run

| Input | Path / format | Source |
|---|---|---|
| Merged OOF dump | `models/v71-classifier-hardcore-full/oof-preds.jsonl` — one JSON object per train record, fields exactly as `--dump-predictions` writes (`id`, `lang`, `gold_issues`, `gold_facts`, `gold_enums`, `pred_issues`, `pred_facts`, `pred_enums`) **plus** `fold` (int 0–4) and `fold_checkpoint` (sha256 of that fold's `model.pt`) on every row | Step 3 merge above |
| Train file | `data/synthetic_v8/train.jsonl` (final, post-fix; N=3,240 at time of writing) | Fix lanes / coordinator |
| Fold manifest | `data/synthetic_v8/oof_folds/oof_folds_manifest.json` (family→fold map, per-fold shas) | `build_oof_folds.py` |
| Full checkpoint dir | `models/v71-classifier-hardcore-full/best/` containing `model.pt` (calibrate only checks it exists; the file itself is not read) | Full training run |
| Dev + frozen files (verify only) | `data/synthetic_v8/dev.jsonl`, `data/synthetic_v7_1/validation.jsonl` | Existing |

### 3.3 Per-head threshold output format (`thresholds.json`)

Written by `calibrate_thresholds.py` next to the full checkpoint
(contract C2). Fields (new Lane 3 fields marked ★):

```json
{
  "temperature_issue": 0.5, "temperature_fact": 0.5,
  "tau_0_issue": 0.25, "tau_0_fact": 0.5,
  "tau_issue": {"maintenance": 0.5, "...": 0.0},
  "tau_fact": {"divorce_asked": 0.27, "...": 0.0},
  "kappa": 50,
  "kappas_compared": {"50": {"exact": 0, "exact_rate": 0.0, "micro_p": 0.0, "micro_r": 0.0}, "...": {}},
  "precision_floor": 0.91,
  "oof": {"n": 3240, "exact": 0, "exact_rate": 0.0, "micro_p": 0.0, "micro_r": 0.0,
          "pareto": {"0.88": {"exact_rate": 0.0, "micro_p": 0.0, "passes_floor": true}}},
  "oof_source": "models/v71-classifier-hardcore-full/oof-preds.jsonl",
  "oof_provenance": "fold-fields present",                       // ★
  "stage2_code_sha256": {"recall_eval.py": "<sha256>",           // ★
                          "laya_v7_graph.py": "<sha256>"},
  "train_file": "data/synthetic_v8/train.jsonl",
  "train_file_sha256": "<sha256>",
  "val_500_untouched": true,
  "frozen_val_sha256_refused": "7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e",
  "decode_rule": "argmax, neutral fallback (uncertain/unknown) if argmax prob < head threshold",
  "smoke_only": false
}
```

`oof_provenance` must read `fold-fields present`; anything else means the
thresholds are unverified and must not ship. `smoke_only` must be `false`
(any `--limit` run is smoke-only by construction). The runtime applies this
file at decode time via `src/laya_v7_classifier.decode_with_thresholds()`.

### 3.4 Notebook cell 19 replacement (do NOT run the old cell)

Old cell 19 dumps from the single full checkpoint on the full train file and
calls it OOF — the Run #1 bug verbatim. Replacement (same cell position,
same constants; `build_oof_folds.py` / `verify_oof.py` must be in the packaged
tree — they are new files in `scripts/`, see §4):

```python
# OOF calibration — GENUINE 5-fold grouped OOF on TRAIN data only, FULL
# checkpoint only, BEFORE the G1 backtest of the full checkpoint.
# The old cell dumped the full checkpoint on its own train file and called
# it OOF. That is IN-SAMPLE, not OOF (Run #1 shipped thresholds fitted on
# it; they moved Stage-2 exact by 5 rows in 7,500). Never do that again.
# Fold models early-stop on their own fold val file — never on dev.
if CPU_SMOKE_TEST:
    print("SKIP (CPU_SMOKE_TEST=True): calibration needs trained checkpoints.")
else:
    sh("python3 scripts/build_oof_folds.py "
       f"--train-file {TRAIN_FILE} --out-dir data/synthetic_v8/oof_folds "
       "--seed 20261130", check=True)
    for k in range(5):
        sh("python3 scripts/train_v71_classifier.py "
           f"--train-file data/synthetic_v8/oof_folds/oof_fold{k}_train.jsonl "
           f"--val-file data/synthetic_v8/oof_folds/oof_fold{k}_val.jsonl "
           f"--backbone {BACKBONE} --epochs 4 --batch-size 8 --grad-accum 2 "
           "--lr 2e-5 --head-lr 1e-4 --loss weighted_ce --class-weights "
           "--patience 2 --max-seq-len 320 --max-clauses 8 "
           f"--output-dir models/v71-classifier-hardcore-oof-fold{k} "
           "--device cuda --bf16 --grad-checkpoint --seed 42", check=True)
        sh("python3 scripts/train_v71_classifier.py --eval-checkpoint "
           f"models/v71-classifier-hardcore-oof-fold{k}/best/model.pt "
           f"--val-file data/synthetic_v8/oof_folds/oof_fold{k}_val.jsonl "
           "--device cuda "
           f"--dump-predictions models/v71-classifier-hardcore-oof-fold{k}/fold-preds.jsonl",
           check=True)
    sh("python3 scripts/verify_oof.py "
       "--oof-predictions models/v71-classifier-hardcore-full/oof-preds.jsonl "
       f"--train-file {TRAIN_FILE} "
       "--folds-manifest data/synthetic_v8/oof_folds/oof_folds_manifest.json "
       f"--dev-file {VAL_FILE} --frozen-file {FROZEN_VAL} "
       "--full-checkpoint models/v71-classifier-hardcore-full/best/model.pt",
       check=True)
    sh("python3 scripts/calibrate_thresholds.py "
       "--oof-predictions models/v71-classifier-hardcore-full/oof-preds.jsonl "
       f"--train-file {TRAIN_FILE} "
       "--checkpoint-dir models/v71-classifier-hardcore-full/best "
       "--kappas 50,150,300 --max-passes 3", check=True)
```

The merge step (fold dumps → `oof-preds.jsonl`, stamping `fold` +
`fold_checkpoint` per row) runs **between** the fold-dump loop and
`verify_oof.py`, as its own cell, using the exact snippet from §3.1 step 3
(a `python3 - <<'EOF'` heredoc executed from the repo root; the
`verify_oof.py` call above assumes it has already run — do not reorder).
Order is authoritative: build → train folds → dump folds → **merge** →
verify → calibrate.

Acceptance for the calibration step (carried from old cell 19, now
meaningful only on genuine OOF): ≥ +3pp OOF exact over independent per-head
calibration; smaller gains are inconclusive. On in-sample data this bar was
unmeasurable (exact already 99.9%); on genuine OOF it is a real bar.

### 3.5 Leakage checks that prove no leakage (all enforced, not asserted)

| Check | Where | Fails when |
|---|---|---|
| Frozen 500 untouched | `calibrate_thresholds.py` (sha + filename refusal) | `--train-file` is the frozen split |
| Dev untouched by calibration | `calibrate_thresholds.py` (new: `dev` in filename refusal) + `verify_oof.py` (id + family overlap vs dev file) | dev passed as train file, or any train id/family appears in dev |
| Frozen untouched by OOF dump | `verify_oof.py` (id + family overlap vs frozen file) | any dump id/family appears in frozen |
| Genuine OOF (not in-sample) | `verify_oof.py` (fold fields present; ≥5 distinct fold checkpoints; none equals the full checkpoint; row.fold matches manifest family→fold) | provenance-less dump (Run #1 fails here); fold dump from the full model; wrong fold assignment |
| Stale dump | `calibrate_thresholds.py` (new: head-set == current 12 issues / 64 facts) + `verify_oof.py` (same check) | dump heads ≠ loader heads |
| Coverage | `calibrate_thresholds.py` (count + id set == train file) | partial / wrong-file dump |
| Stage-2 drift | `thresholds.json: stage2_code_sha256` (new) | — (recorded, not gated: re-score after any graph change; never carry the OOF number across one) |

## §4 — Scripts delivered (new / changed, all tested)

No commit made. Corpus, graph, loader untouched.

| File | Change | Test result |
|---|---|---|
| `scripts/calibrate_thresholds.py` (+61/−7) | (a) refuses `--train-file` with `dev` in the name; (b) up-front head-set validation with a named error instead of a mid-run `KeyError`; (c) records `oof_provenance` in `thresholds.json` + loud warning when fold fields are absent; (d) records `stage2_code_sha256` (`tests/recall_eval.py`, `src/laya_v7_graph.py`); (e) hardcoded "7,500" messages now use the actual train N/name; (f) docstring corrected — the old text pointed at the in-sample dump command as the OOF source | End-to-end `--limit 200` run on a fabricated genuine-OOF dump (see below): writes `thresholds.json` with `oof_provenance: "fold-fields present"`, stage-2 shas, `smoke_only: true`. Run #1 dump now fails with the clear head-set error instead of `KeyError`. `dev.jsonl` as `--train-file` refused with a named error. |
| `scripts/build_oof_folds.py` (new) | Grouped 5-fold split by `scenario_family_id`; greedy balance by count then language; writes `oof_fold{k}_train/val.jsonl` + `oof_folds_manifest.json`; asserts family-disjointness, id-uniqueness, exact reconstruction; refuses dev/validation/sealed inputs | On `data/synthetic_v8/train.jsonl` (3,240 recs, 483 families): folds 647–649 records; per-fold languages en 200–215 / kn 233–241 / kn_roman 200–206. All assertions pass. |
| `scripts/verify_oof.py` (new) | Pre-calibration gate: coverage, fold provenance, fold-assignment vs manifest, fold-checkpoint distinctness + inequality with the full checkpoint, head set, id+family disjointness vs dev/frozen; per-fold argmax label-exact as a reported (never gated) sanity metric | **Rejects Run #1's dump** (exit 2; failures: 7,500 rows lack fold provenance; stale head set). **Passes** a fabricated genuine-OOF dump built from v8 train + the fold manifest (exit 0; 5 distinct fold checkpoints; 0 id/family overlap with dev/frozen). |
| `scripts/diagnose_silence.py` (new) | Silence diagnostic on a dev prediction dump (see §5). Fits nothing. | On the Run #1 dump: 0 silent rows, 0 flagged heads — the in-sample dump carries zero silence signal (see §2.5). Runs clean end to end. |

Test notes: the fabricated OOF dump (`/tmp/fake_oof.jsonl`, scratch, not
shipped) uses gold-like probs (0.90 on the true state), so its scores are
1.0 by construction — it exercises the pipeline, it is not a result. The
fabricated thresholds files (`/tmp/lane3_fake_thresholds*.json`) are marked
`smoke_only: true` and were never written next to a real checkpoint.
`--limit` runs of `calibrate_thresholds.py` are smoke-only by design.

Deliberate non-change: `scripts/train_v71_classifier.py` was **not**
modified. Adding `--fold`/`--fold-checkpoint` flags to its dump step would
make provenance automatic, but the dump path needs a GPU model to test and
cannot be exercised on this VM; a wrong edit there breaks the training
run. The merge snippet in §3.1 step 3 stamps provenance instead, and
`verify_oof.py` catches any merge error before calibration runs. If the
training lane wants the flags, that is a separate, GPU-tested change.

## §5 — Silence guard: diagnostic to run if silence persists after the data fix

Lane D cluster 2: 60/146 real-set fails are silence (53 Brutal + 5 Kaanoon +
2 16-Q), and silence eats the *commonest* sections (Brutal silent GT:
bnss-144 18, pwdva-20 16, gwa-1890 14, pwdva-18 12). Lane F G7: the cause is
"threshold/head-confidence as much as knowledge". The data fix (500 short
single-relief records, Lane D §6 cluster 2) addresses the knowledge side.
If silence persists after that data lands, run this diagnostic — it separates
the two causes per head instead of guessing.

### 5.1 Command (training lane, after thresholds exist)

```bash
# 1. Dump per-head probs on DEV with the full checkpoint (evaluation only —
#    this dump is NEVER a calibration input).
python3 scripts/train_v71_classifier.py \
    --eval-checkpoint models/v71-classifier-hardcore-full/best/model.pt \
    --val-file data/synthetic_v8/dev.jsonl --device cuda \
    --dump-predictions /tmp/dev-preds.jsonl

# 2. Diagnose (pure python, CPU, fits nothing).
python3 scripts/diagnose_silence.py \
    --dump-predictions /tmp/dev-preds.jsonl \
    --gold-file data/synthetic_v8/dev.jsonl \
    --thresholds models/v71-classifier-hardcore-full/best/thresholds.json \
    --out /tmp/silence_diagnosis.json
```

Dev is the selection set (PG-3): using its predictions to *diagnose* silence
is legitimate evaluation. Thresholds are **never re-fit here** — a threshold
change suggested by this output goes back through the OOF procedure (§3.1),
never through a dev edit.

### 5.2 What it reports (per head, per silent record)

- **Overall:** dev n, silent rows (decoded no active issue AND no active
  fact while gold has ≥1 active head), silent rate.
- **Per silent record, one of three causes:**
  - `threshold_caused` — ≥1 gold-active head had the **correct** argmax
    with prob **below** its tau, and no gold-active head had a wrong argmax.
  - `knowledge_caused` — every gold-active head had a **wrong** argmax.
  - `mixed` — both present.
- **Per head:** gold-active n, argmax-active n, decoded-active n,
  threshold-caused misses (correct argmax, prob < tau), knowledge misses
  (wrong argmax), gray-band share (gold-active records with prob in
  [tau, tau+0.15)).
- **Flag rule (a head is named a threshold suspect iff BOTH hold):**
  threshold-caused misses ≥ 5% of its gold-active dev records **AND** ≥ 5
  records. Below that, the head is noise, not a threshold problem.

### 5.3 Heads to watch first (from Lane D's gated + silence analysis)

| Head | Why it is a suspect |
|---|---|
| `divorce_asked` (fact) | Gated-in-GT hma-13 ×9 (8 Brutal + H5): question says "I want a divorce", fact not supported. |
| `proceeding_pending_hma`, `being_filed` (facts) | Gated-in-GT hma-27 ×4, hma-26 ×1; H14 (hma-13 from pending proceeding) is the strongest ceiling candidate. |
| `coercive_eviction_or_lockout`, `residence_claim`, `explicit_residence_order_only` (facts) + `residence` (issue) | Residence triple is the most-missed family (58 Brutal + 13 16-Q section-misses); H4 (19 words) and H9 (11 words) are silent. |
| `custody_claim`, `child_fact`, `minor_child` (facts) + `custody` (issue) | All 5 Kaanoon silences expect the custody triple; H1 invents it on a maintenance question (same heads, opposite error — check both directions). |
| `money_fact` (fact) + `maintenance` (issue) | The bnss-144/pwdva-20 pair is never a Kaanoon miss, only an extra (15× each), and a Brutal miss 24×/23× — threshold asymmetry between the two heads is a prime suspect. |
| `joint_property_claim`, `stridhan_claim`, `demand_made` (facts) | hma-27 gated-in-GT ×4; stridhan missed 20× on Brutal; `joint_property_claim` post-F4 is 5 records, all negative (Lane F E7) — its tau is EB-shrunk to tau_0 and unmeasured. |

### 5.4 How to read the outcome

- **`threshold_caused` dominates** (and specific heads are flagged): the OOF
  taus are too high for real phrasing. Action: re-check the OOF tau per
  flagged head — look at the OOF per-head confidence distribution for that
  head (same [tau, tau+0.15) gray-band cut on OOF, not dev). If the OOF
  distribution is also piled just below tau, the tau was fitted on too-easy
  OOF (template probs) and the fix is better OOF data (more real-shaped
  records in train), not a lower tau. **Do not lower taus on dev.**
- **`knowledge_caused` dominates:** thresholds are not the problem. The
  heads need data (Lane D clusters 1/3/5/6 shapes), not tuning. Further
  threshold work is stopped; the fix pass is re-scoped to the failing heads.
- **`mixed` dominates with no head flagged:** the silence is compositional
  (multi-issue records where each head is individually near-tau). That is a
  data-shape problem (Lane D cluster 1), not a per-head threshold problem.

### 5.5 Baseline (measured now, for comparison after the fix)

On Run #1's in-sample dump the diagnostic returns **0 silent rows, 0
flagged heads** — the null baseline that proves the diagnostic cannot be run
on in-sample data. The first real baseline will be the new round's dev dump;
record its silent rate next to the grouped-dev section silent count
(38/498 in Run #1) so the two are comparable. If the new dev silent rate is
still ≥ 5% after the data fix, §5.4 decides the next step.

## §6 — Open items / limits (for the parent)

1. **No genuine OOF predictions exist for any model yet.** The fold models
   have not been trained (GPU work, training lane, §3.1 steps 1–2). No
   thresholds for the new model are claimed anywhere in this report.
2. **Notebook cell 19 must be replaced** (§3.4) before the new round runs —
   as written it reproduces the Run #1 error exactly.
3. **New-head taus will be largely unmeasured.** 36/64 fact heads have ~0
   positives in v8; their taus collapse to tau_0 by EB shrinkage. Record
   per-head gold-active `N+` from the OOF fit alongside every tau so this is
   visible; do not present those taus as fitted values.
4. **Temperature < 1 on genuine OOF is a suspicion, not a result** (§2.2).
   If it recurs on genuine OOF, the folds are not separating (template
   leakage across families) and the split — not the temperature — is suspect.
5. **`laya_calibration.py` (ECE/Brier/AURC) is report-only** if used at all
   (§1.1). Its gates (ECE ≤ 0.03, Brier ≤ 0.04, AURC ≤ 0.02, auto-accept
   precision ≥ 0.99) were never validated on this system and must not gate
   the run.
6. **The 0.9993 OOF number in the shipped Run #1 `thresholds.json` is stale**
   (0.9620 under current routing, §2.3). Any report still quoting it must be
   corrected; the file itself is a historical artifact, not a live result.
7. **Dev per-head prediction dump does not exist yet** — §5.1 step 1 can only
   run after the full checkpoint exists. Until then the silence guard has no
   baseline beyond the section-level counts (dev silent 38/498; real-set
   silent fails 60/146).

# Backbone smoke plan — executable checklist (Lane I)

- **Lane:** I — backbone smoke prep + VRAM smoke prep + Kaggle quota
- **Date:** 2026-11-29
- **Status:** PLAN + PREP ONLY. Nothing in this file was run on a GPU.
  No accuracy number is claimed anywhere here.
- **Sources:** `docs/hardcore-plan-lanes/lane-03-training-run.md` §2–§4,
  `docs/hardcore-plan-lanes/lane-04-verification.md` §3,
  `scripts/smoke_backbones.py`, `scripts/vram_smoke.py`,
  `scripts/vram_smoke_v8.py` (this lane), `scripts/train_v71_classifier.py`
  `--backbone` choices (verified: all three ids below are accepted).

## 0. Read this first — this smoke CANNOT run on the planning VM

This VM has **no GPU and no torch** (`python3 -c "import torch"` →
`ModuleNotFoundError`). The backbone smoke (Part b) and the VRAM smoke
both need torch + CUDA. The commands below are written to run **on the
Kaggle T4, inside the hardcore kernel** (or on the RTX 5050 machine for
the VRAM smoke only), by the coordinator / execution session. Do not
run them here expecting numbers; `smoke_backbones.py` exits 2 here and
`vram_smoke_v8.py` exits 2 here, by design.

## 1. Preconditions — do NOT start the smoke until all of these hold

| # | Precondition | Owner / status |
|---|---|---|
| P1 | A v8 train file exists (merged; Lanes F/G generate per-language corpora, Lane E merges/ingests). Substitute its real path for `<TRAIN_FILE>` / `<VAL_FILE>` everywhere below. Until it exists, every smoke command below fails at file load — correctly. | F/G/E — pending at time of writing (`data/synthetic_v8/` does not exist yet) |
| P2 | Lane B's loader fix has landed and `--check-data-only` passes on the v8 file. `smoke_backbones.py` loads via `laya_v7_classifier.load_corpus_jsonl`, which crashes on the v8 `facts` LIST (Lane 4 §3.1: `.items()` on a list). | B — pending |
| P3 | Lane C's smoke-grouping fix has landed: `smoke_backbones.py:202` groups by `meta.blocks`, which Lane 2 deleted. On v8 every record collapses to the single empty signature `()` and the dev hold-out is empty or whole-corpus (Lane 4 §3.2). Part (b) must group by `scenario_family_id` before it runs on v8. **Do not run Part (b) on v8 until C confirms the fix.** NOTE (2026-11-29, at write time): the working tree already shows an *uncommitted* edit to `scripts/smoke_backbones.py` implementing `scenario_family_id` grouping with a `meta.blocks` fallback — this looks like Lane C's fix landing concurrently. Coordinator: confirm with Lane C's status file whether P3 is now met; do not take this note as the confirmation. | C — fix observed in-tree, uncommitted; confirmation pending |
| P4 | The Kaggle route is confirmed by the coordinator (Lane 3 §0 route conflict: 70% plan + repo notebook say Colab-only; the 2026-11-29 instruction says Kaggle CLI). | Coordinator |
| P5 | GPU quota checked (§6 below — done 2026-11-29, 24.24h remaining). Re-check immediately before pushing; a stalled run burns quota. | Coordinator / execution session |

If P2 or P3 is not met, the smoke is BLOCKED — record the blocker, do
not work around it by running Part (b) on the old v7.1 corpus and
calling the result a v8 decision. (A v7.1 smoke run is a different
measurement; if one is done for plumbing, label it as such.)

## 2. The three backbones (exact HF repo ids)

Ids copied character-for-character from lane-03 §2 and
`scripts/smoke_backbones.py` `BACKBONES`; all three are also accepted
by `scripts/train_v71_classifier.py --backbone` (choices verified in
source). No predetermined winner.

| # | Hugging Face repo id | Licence (as stated in `scripts/smoke_backbones.py` + lane-03 §2) | Permissive for training use? | Notes |
|---|---|---|---|---|
| 1 | `jhu-clsp/mmBERT-base` | MIT | Yes — MIT is permissive | 307M params, 1,833 languages; primary candidate in Run #1 |
| 2 | `google/muril-base-cased` | Apache-2.0 | Yes — Apache-2.0 is permissive | Indian-language focus, transliteration-aware pretraining; serious Kanglish challenger. Pure MuRIL beat pure mmBERT on Brutal in Run #1 (129/230 vs 114/230) |
| 3 | `FacebookAI/xlm-roberta-base` | MIT | Yes — MIT is permissive | Multilingual baseline |

**Licence verdict: no non-commercial licence among the three.**
MIT and Apache-2.0 are both permissive licences that allow training use.
Nothing here carries a non-commercial (NC) restriction. Two caveats,
both binding:

1. The licence strings above are **as stated in-repo** (GPT-RERUN §7,
   "verified from published model cards"). They MUST be re-verified at
   run time: `scripts/smoke_backbones.py` re-checks each id via the
   Hugging Face Hub API (`verify_licences()`) and marks it UNVERIFIED
   if the hub lookup fails or mismatches. **Do not train on a backbone
   whose licence was not confirmed in the run log** (lane-03 §2 rule).
   If the hub reports a different licence string (e.g. case/format
   difference vs `MIT` / `Apache-2.0`), record the exact hub string and
   resolve the mismatch before training — do not silently accept it.
2. Licence ≠ weights availability: the kernel needs internet on
   (`kernel-metadata.json`: `enable_internet: true`) because backbones
   download from Hugging Face at run time. If the download fails, that
   is a load failure (§5), not a licence failure.

## 3. Smoke commands (run inside the Kaggle kernel, repo root)

### Part (a) — tokenizer-only diagnostics (transformers only, no training)

For each backbone: fertility (tokens / whitespace word, median + p95)
by language (en / kn / kn_roman), length inflation vs English,
truncation rate at max_seq_len 320, evidence retention (fraction of
annotated spans fully inside the first 320 tokens). No claim about
Kanglish fragmentation is made until these measurements exist — fewer
tokens does not automatically mean better semantics.

```bash
python3 scripts/smoke_backbones.py --part a \
    --train-file <TRAIN_FILE> --val-file <VAL_FILE> \
    --json-out /tmp/smoke_backbones_a.json
# Copy the JSON out of /tmp into results/ before the kernel ends:
#   cp /tmp/smoke_backbones_a.json results/smoke_backbones_a.json
```

### Part (b) — 1-fold smoke-F1 (torch + GPU; ~20-minute compatibility check)

All three backbones on the SAME grouped 2,000-example subset, identical
exposure, loss, and partitions; per-language section-exact via Graph v4.
Grouping is by `scenario_family_id` after Lane C's fix (see P3 — the
current code groups by `meta.blocks` and is broken for v8).

```bash
python3 scripts/smoke_backbones.py --part b --n-train 2000 --epochs 1 \
    --train-file <TRAIN_FILE> --val-file <VAL_FILE> \
    --json-out /tmp/smoke_backbones_b.json
# Copy the JSON out of /tmp into results/ before the kernel ends:
#   cp /tmp/smoke_backbones_b.json results/smoke_backbones_b.json
```

Part (b) internals (verified in source, for the run log — do not
re-derive): holds out every 7th signature as dev (~1/7 of signatures);
trains each backbone with `--batch-size 4 --grad-accum 2 --lr 2e-5
--max-seq-len 320 --max-clauses 8 --grad-checkpoint --seed 42`.

**Known discrepancy to record, not silently fix (lane-03 §2):**
Part (b) trains with `--fp16`, while the full run uses `--bf16`. Note
the difference in the run log. If the smoke winner is close, re-confirm
it under `--bf16` at the 2k step before committing to the full curve.

**What Part (b) is NOT:** a 1-epoch, 2k-example smoke test is a
compatibility gate, not a reliable winner decision on its own. It gates
the full run; it does not replace the §3 learning curve (2k → 4k →
full, lane-03 §3.1). If the smoke winner looks wrong at the 2k step
(e.g. a language slice collapses), stop and re-examine the smoke — do
not push on.

## 4. Decision rule (binding)

From lane-03 §2 / the 70% plan (GPT-RERUN), unchanged:

1. **Pick the backbone with the highest worst-language section-exact
   rate** — worst over (en, kn, kn_roman), not the overall rate. A
   backbone that wins overall but collapses on one language loses.
2. **If the top two differ by < ~3pp, the smoke is inconclusive —
   repeat with more seeds / data; do NOT declare a winner on a <3pp
   gap.** Record the gap and the repeat plan; the full curve does not
   start on an inconclusive smoke.
3. **Do not train on a backbone whose licence was not confirmed in the
   run log** (§2, caveat 1). An UNVERIFIED licence is a STOP for that
   backbone, not a warning to note and proceed.
4. If a backbone is NOT-RUN (train script does not accept it, or it
   fails to load — see §5), record it as NOT-RUN with the exact reason.
   **No number is faked for it.** A two-backbone comparison with the
   third NOT-RUN is a partial result, not a three-way decision — say so.

Record in the run log for the winner: backbone id, licence
verification line from the smoke output, worst-language exact rate per
language, the gap to the runner-up, and the Part (a) fertility /
truncation table for that backbone.

## 5. If a backbone fails to load

| Symptom | Action |
|---|---|
| `AutoModel` / `AutoTokenizer.from_pretrained` fails (network, HF hub unreachable, repo id typo) | STOP that backbone. Verify the id spelling against §2 (copy, do not retype), check `enable_internet: true` in the kernel metadata, retry once. If it still fails, mark NOT-RUN with the exact error and continue the smoke for the other two. Do not substitute a different repo id (e.g. a `bert-base` alias) without coordinator approval — a different id is a different backbone. |
| Tokenizer loads but the model OOMs / dtype unsupported on T4 | Record as NOT-RUN with the error. Do not silently shrink the smoke config (batch / seq len) for one backbone only — identical exposure is the point of the comparison. If all three OOM, the smoke config itself is wrong; escalate, do not re-run with ad-hoc flags. |
| Train script rejects the backbone (`--backbone` choices) | NOT-RUN with the exact message. Lane B owns adding it to `parse_args` and to `BACKBONES` in `src/laya_v7_classifier.py`. (All three ids are accepted today — verified — so this should not fire; if it does, something regressed.) |
| Licence UNVERIFIED / MISMATCH in the smoke log | STOP for that backbone (see §4.3). Resolve the licence question first; the other backbones may still be smoked. |
| Part (a) runs but Part (b) crashes on the v8 file (loader / grouping) | That is P2/P3 not met. STOP, file the blocker with Lane B/C, do not patch the smoke script inline in the kernel. |

## 6. VRAM smoke (gate A6, v8) — `scripts/vram_smoke_v8.py`

Run the VRAM smoke **before** the backbone smoke's Part (b) if time is
short — an OOM invalidates the whole curve regardless of backbone
(lane-03 §8, step 4). It runs once per candidate backbone in practice;
at minimum run it on the §4 winner before the 2k step.

```bash
python3 scripts/vram_smoke_v8.py --backbone <SMOKE_WINNER> \
    --train-file <TRAIN_FILE> --max-seq-len 320 \
    --json-out /tmp/vram_smoke_v8.json
# Copy out of /tmp before the kernel ends:
#   cp /tmp/vram_smoke_v8.json results/vram_smoke_v8.json
```

What it does (adapted from `scripts/vram_smoke.py`; same gates):
(1) micro-batch sweep 1, 2, 4, 8 — forward + backward + optimizer step
on REAL tokenized v8 corpus batches, bf16 autocast, gradient
checkpointing on, records peak allocated memory per size and the largest
fitting size; (2) loss-decrease check — 32 real records, 10 optimizer
steps at the largest fitting micro-batch, lr 2e-5, loss must decrease
(final < initial); (3) truncation audit at max_seq_len 320 — counts
truncated records and ANNOTATED SPANS (v8 bound-fact `span_start` /
`span_end` + legacy `spans[]`) whose tokens fall beyond 320.

**Gates (all must pass; exit 0 = pass, 1 = gate failure, 2 = cannot run):**

| Gate | Pass bar |
|---|---|
| Peak memory at micro-batch 8 | < **6.5 GB** (`PEAK_MEMORY_TARGET_GB = 6.5`, `vram_smoke_v8.py`, same value as `vram_smoke.py:70`). Portability target for the RTX 5050 (8 GB); on the 16 GB T4 this is the target, not the cap — but a peak far above it means the config will not port to the RTX 5050. |
| Largest fitting micro-batch | 8 (target; otherwise the report names the largest fitting size as the fallback) |
| Loss decreases on 32-example subset | Yes (final < initial). Non-decreasing loss = the probe training loop is broken, not that the model is bad — STOP. |
| Annotated labels lost to truncation | 0 |

**Fallback ladder if micro-batch 8 OOMs** (in order; the train script
fails loudly with this suggestion — it never silently shrinks the
batch): (a) `--batch-size 4 --grad-accum 4` (same effective batch 16 —
re-run that subset with ONLY those two flags changed); (b)
`--freeze-backbone` (heads only — a controlled degradation, record it
as such); (c) `--lora` (needs `peft`; LoRA rank 8 on attention
projections only — and a LoRA checkpoint MUST be merged with
`--merge-lora CKPT OUT` before evaluation, since the eval path reads
plain `model.pt`). An OOM at 8 is a GATE FAILURE for the target, not a
reason to silently shrink the batch — the run log must name the largest
fitting size.

**v8-specific notes on the script:**
- It reads v8 JSONL directly (`question_text` / `language` /
  `facts[]` bound objects) and does NOT use the v7 loader (Lane 4 §3.1
  crash). It flattens `facts[]` with Lane 2 §1.3's rule (prefer the
  fact whose `proceeding_id` matches the proceeding named in
  `what_they_want`, else the last fact per key).
- It imports head-size constants from `src/laya_v7_classifier.py`
  lazily, AFTER the GPU check — so on a CPU-only machine it still
  fails cleanly (see below).
- The truncation audit trusts the file's span offsets. Offsets must be
  mechanically computed (shared-state rule); Lane 4 found the worked
  examples' hand-written offsets 0/79 exact, so an audit run on
  hand-written offsets is meaningless — confirm offsets are
  machine-generated before trusting a "0 lost" result.

**CPU-only behaviour (verified on this VM, 2026-11-29):**

```
$ python3 scripts/vram_smoke_v8.py --backbone jhu-clsp/mmBERT-base \
      --train-file data/synthetic_v8/train.jsonl
ERROR: torch is NOT installed on this machine.
VRAM smoke needs a GPU (and torch). Do not run here.
Run this script on the Kaggle T4 (via the hardcore kernel) or the RTX 5050 machine:
  python3 scripts/vram_smoke_v8.py --backbone jhu-clsp/mmBERT-base --train-file data/synthetic_v8/train.jsonl
```
Exit code **2**. `python3 -m py_compile scripts/vram_smoke_v8.py` → OK.
The v8 reader was separately sanity-checked on a 2-record v8-shaped
file (no torch needed): `question_text` / `language` / bound `facts[]`
parse, flat-fact derivation yields `{'money_fact': 'supported'}`,
spans `[(11, 25)]` / `[(0, 6)]` read correctly.

## 7. Kaggle GPU quota check (run 2026-11-29, this lane session)

CLI/token verified working. Commands run:

```bash
K=~/workspace/custom-connectors/custom.kaggle/bin/kaggle
$K kernels list --mine --page-size 5        # exit 0
$K kernels status knnivedhbhat/notebookc0ca5cf1b2   # COMPLETE, exit 0
$K quota                                     # exit 0
```

**Quota IS exposed via the CLI** — the `quota` subcommand exists
(`kaggle quota`: "Show the current user's weekly GPU and TPU
accelerator quota"). This corrects lane-03 §9.8 ("remaining GPU quota
was not checked") and the earlier "quota not exposed via CLI" belief.
Exact output, 2026-11-29:

```
resource  used   remaining  total   refreshAt
--------  -----  ---------  ------  -------------------------
GPU       5.76h  24.24h     30.00h  2026-12-05T00:00:00+00:00
TPU       0.00h  20.00h     20.00h  2026-12-05T00:00:00+00:00
```

- **GPU: 5.76h used, 24.24h remaining of 30.00h/week; refreshes
  2026-12-05T00:00:00+00:00 (UTC).** Sufficient headroom for the smoke
  (~20 min Part (b) + VRAM sweep) plus the nested 2k → 4k → full curve,
  provided no run stalls. Re-check with `$K quota` immediately before
  any push; a stalled/looping kernel burns this balance.
- The 5.76h used is the account total; it is NOT itemised per kernel,
  so Run #1's share of it cannot be stated from this output — do not
  attribute the 5.76h to Run #1 alone (other kernels exist on the
  account, e.g. kannada-tts runs).
- `kernels list --mine` shows 5 kernels; the training kernel
  `knnivedhbhat/notebookc0ca5cf1b2` last ran 2026-11-28 17:22:27 UTC,
  status `KernelWorkerStatus.COMPLETE` (matches lane-03 §1.2).
- No API token value appears anywhere in this file or in any command
  output recorded here. The token at `~/.kaggle/access_token` was never
  printed, copied, or written anywhere.

## 8. Execution checklist (for the coordinator / execution session)

- [ ] P1–P5 (§1) all hold; v8 train/val paths substituted for
      `<TRAIN_FILE>` / `<VAL_FILE>`; corpus SHAs recorded in the run log.
- [ ] `$K quota` re-checked immediately before pushing; remaining hours
      recorded.
- [ ] VRAM smoke (`vram_smoke_v8.py`) on the candidate backbone(s) —
      gates §6 all PASS; `/tmp/vram_smoke_v8.json` copied to `results/`.
- [ ] Backbone smoke Part (a) → Part (b); both JSONs copied to `results/`.
- [ ] Licences confirmed in the run log for all three backbones (§2);
      no UNVERIFIED backbone is trained on.
- [ ] Winner named by worst-language exact (§4); gap to runner-up
      recorded; <3pp → repeat, do not declare.
- [ ] If the winner is close, re-confirm under `--bf16` at the 2k step
      (Part (b) uses `--fp16`; the full run uses `--bf16`).
- [ ] Proceed to the lane-03 §3 curve (2k → eval → 4k → eval → full)
      only after the above; file everything in `results/hardcore-run-log.md`.

## 9. Open items / needs from other lanes (Lane I)

1. **Lane B (loader):** smoke Part (a)/(b) cannot load any v8 file
   until the loader fix lands and `--check-data-only` passes on v8.
   `vram_smoke_v8.py` works around the loader with its own reader, but
   `smoke_backbones.py` does not — do not edit it (Lane C owns it).
2. **Lane C (grouping):** Part (b) grouping must move from
   `meta.blocks` to `scenario_family_id` before any v8 Part (b) run;
   otherwise the dev set is empty or whole-corpus.
3. **Lanes F/G/E (corpus):** no v8 train file exists yet; the smoke's
   `<TRAIN_FILE>` / `<VAL_FILE>` are placeholders until the merged
   corpus lands. If the corpus is ~4,200 records after the ~600
   group-disjoint dev carve-out (Lane 4 §4.5), the 4k curve step is ~95%
   of full — the coordinator should re-step the curve (e.g. 2k / 3k /
   full) rather than run a meaningless 4k step.
4. **Coordinator:** confirm the Kaggle route (§1 P4) and the frozen-500
   role/threshold question (Lane 4 §4.3: Lane 2 forbids it as a gate /
   early-stopping set at ≥80%; Lane 3 gates G1 at ≥78% and early-stops
   on it) — the smoke's dev set and the curve's early stopping depend
   on which rule stands.
5. **No sealed material** was opened for this lane. No accuracy number
   is claimed. No kernel was pushed.

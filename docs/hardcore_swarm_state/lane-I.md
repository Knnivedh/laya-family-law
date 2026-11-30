# Lane I status — backbone smoke prep + VRAM smoke prep + Kaggle quota

- **Lane:** I
- **Date:** 2026-11-29
- **Coordinator:** parent agent (session 87aec786)
- **Status:** DONE (prep only). No kernel pushed, no GPU run, no accuracy claimed.

## Files written (only these two + this status file)

1. `docs/hardcore/backbone_smoke.md` — backbone smoke plan as an executable
   checklist: the 3 backbones with exact HF ids (`jhu-clsp/mmBERT-base`,
   `google/muril-base-cased`, `FacebookAI/xlm-roberta-base` — verified
   character-for-character against lane-03 §2, `smoke_backbones.py`
   `BACKBONES`, and the train script's `--backbone` choices), licences
   (MIT / Apache-2.0 / MIT — all permissive for training use, none
   non-commercial; re-verification via the HF Hub API at run time is
   mandatory, do not train on an UNVERIFIED licence), smoke commands
   (Part (a) + Part (b), flags as in lane-03), decision rule
   (worst-language exact decides; <3pp gap = repeat, do not declare a
   winner), failure-to-load handling, VRAM smoke section, Kaggle quota
   section, execution checklist. States plainly the smoke cannot run on
   this VM (no GPU/torch) and must run on the Kaggle T4.
2. `scripts/vram_smoke_v8.py` — v8-aware VRAM smoke script adapted from
   `scripts/vram_smoke.py`. Reads v8 JSONL directly (own reader — does
   NOT use the v7 loader, which crashes on the v8 `facts` list per Lane 4
   §3.1); `question_text`/`language` with v7 fallbacks; bound-fact
   `span_start`/`span_end` + legacy `spans[]` for the truncation audit;
   flat-fact derivation per Lane 2 §1.3. Micro-batch sweep (1,2,4,8),
   bf16 + grad checkpointing, loss-decrease check (32 records, 10 steps,
   lr 2e-5), 0-annotated-labels-lost audit at max_seq_len 320.
   `PEAK_MEMORY_TARGET_GB = 6.5` gate carried over from `vram_smoke.py:70`.

## Verification run on this VM

- `python3 -m py_compile scripts/vram_smoke_v8.py` → **OK**.
- `python3 scripts/vram_smoke_v8.py --backbone jhu-clsp/mmBERT-base --train-file data/synthetic_v8/train.jsonl`
  → exit **2**, clean no-GPU message:
  `ERROR: torch is NOT installed on this machine. / VRAM smoke needs a GPU (and torch). Do not run here. / Run this script on the Kaggle T4 (via the hardcore kernel) or the RTX 5050 machine: ...`
  (GPU check fires before any file load, so the not-yet-existing v8 file
  is not the failure — the missing GPU is.)
- v8 reader sanity-checked separately on a 2-record v8-shaped file in
  /tmp (no torch needed): `question_text`/`language`/bound `facts[]`
  parse; flat derivation yields `{'money_fact': 'supported'}`; spans
  `[(11, 25)]`, `[(0, 6)]` read correctly.
- `scripts/smoke_backbones.py` was READ ONLY, not edited (Lane C owns
  it). Issues found in it are filed here, not fixed: (a) Part (b)
  grouping by `meta.blocks` collapses on v8 (Lane 4 §3.2 — Lane C's fix);
  (b) it loads via the v7 loader, which crashes on v8 (Lane 4 §3.1 —
  Lane B's fix).

## Kaggle quota finding

CLI + token verified working (`kernels list --mine` exit 0,
`kernels status knnivedhbhat/notebookc0ca5cf1b2` → COMPLETE, exit 0).
**Quota IS exposed via the CLI** — `kaggle quota` exists. Exact output
2026-11-29:

```
resource  used   remaining  total   refreshAt
--------  -----  ---------  ------  -------------------------
GPU       5.76h  24.24h     30.00h  2026-12-05T00:00:00+00:00
TPU       0.00h  20.00h     20.00h  2026-12-05T00:00:00+00:00
```

- **GPU: 5.76h used, 24.24h remaining of 30.00h/week; refreshes
  2026-12-05T00:00:00+00:00 UTC.** Headroom is sufficient for the smoke
  plus the nested curve, provided no run stalls.
- The 5.76h is the account total, NOT itemised per kernel — Run #1's
  share cannot be stated from this output; do not attribute it to Run #1.
- `kernels list --mine` shows the training kernel
  `knnivedhbhat/notebookc0ca5cf1b2`, last run 2026-11-28 17:22:27 UTC.
- No token value was printed, copied, or written anywhere.

## Needs from other lanes / coordinator

1. **Lane B:** loader fix + `--check-data-only` passing on v8 — blocks
   `smoke_backbones.py` Parts (a)/(b) on any v8 file.
2. **Lane C:** smoke grouping `meta.blocks` → `scenario_family_id` —
   blocks Part (b) on v8. NOTE: at write time the working tree already
   shows an uncommitted edit to `scripts/smoke_backbones.py` implementing
   exactly this (with a `meta.blocks` fallback) — apparently Lane C's fix
   landing concurrently. I did NOT make that edit (I only read the file);
   coordinator should confirm P3 with Lane C's status file. Likewise
   `src/laya_v7_classifier.py` shows uncommitted modifications (Lane B's
   area), also not mine.
3. **Lanes F/G/E:** no v8 train file exists yet (`data/synthetic_v8/`
   absent); smoke `<TRAIN_FILE>`/`<VAL_FILE>` are placeholders until the
   merged corpus lands.
4. **Coordinator:** confirm the Kaggle route (Lane 3 §0 conflict) and
   settle the frozen-500 role/threshold (Lane 2 ≥80% never-a-gate vs
   Lane 3 G1 ≥78% + early-stop on it); also note Lane 4 §4.5 — if the
   corpus is ~4,200 after the dev carve-out, the 4k curve step needs
   re-stepping (e.g. 2k / 3k / full).

## Not done / not claimed

- No smoke run (no GPU here); no accuracy numbers; no kernel pushed;
  no commit; no sealed material opened; no browser used.

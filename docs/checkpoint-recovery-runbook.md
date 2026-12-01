# Checkpoint recovery runbook (85% plan §2, item 3)

Status: 2026-11-30. All hashes below were verified locally on this machine.

## 1. What is recoverable

GitHub release **tag `v7.1-classifier`** on `Knnivedh/laya-family-law`:
**180 assets, 3,685,039,573 bytes total** (verified via `gh api
repos/Knnivedh/laya-family-law/releases/tags/v7.1-classifier`):
`config.json`, `label_maps.json`, `v71-classifier-7.5k-thresholds.json`, and
3 models × 59 parts (`v71-classifier-<2k|4k|7.5k>-model.pt.part-00…58`,
20 MiB each except the last).

```bash
gh release download v7.1-classifier --repo Knnivedh/laya-family-law --dir dl
cat dl/v71-classifier-7.5k-model.pt.part-* > model.pt
sha256sum model.pt   # must equal the table below
```

| Model | Rows | sha256 of reassembled model.pt | Verified locally |
|---|---|---|---|
| 2k | 2,000 | `312f32159948e1677a58d845efcbb5e2c01bd1ee664e48ab3a2adf8a5fb568e7` | no |
| 4k | 4,000 | `cf07c2951597f0a165d294c5f118329904493b75485318e1bed17152087e7aa9` | no (use split-…-v2 parts only) |
| **7.5k** | 7,500 | `0e5bd5b8dcc0af5f98ab6caf691efe32d2c6d705de41e609b188368e1dc09fad` | **YES 2026-11-30** |

Placement (what `src/laya_integrated.py` expects):
`models/v71-classifier/best/model.pt` + `config.json` + `thresholds.json`
(rename `v71-classifier-7.5k-thresholds.json` → `thresholds.json`) +
`label_maps.json`. Done in the main clone at
`models/v71-classifier/best/` (sha256 matches).

## 2. Critical finding: the release is mmBERT, not MuRIL

`models/v71-classifier/best/config.json` says `"backbone":
"jhu-clsp/mmBERT-base"`. So the release contains **Run #1 (mmBERT)** — the run
`docs/post-training-diagnosis.md` diagnoses (pure classifier: Brutal 114/230,
Kaanoon 6/28; learned synthetic phrasing).

The headline hybrid numbers **227/230 Brutal + 418/498 grouped_dev**
(`results/laya_v71_muril_auto.json`, provenance: git `2488d84…`,
`git_dirty=true`, `checkpoint: null` → default path) were produced with a
**`google/muril-base-cased`** checkpoint (`pool_mode="mean_ln"`, 4 epochs) that
was in the owner's local `models/v71-classifier/best/` but is **NOT among the
release assets**. Conclusion: **227/230 is not byte-reproducible from the
release**; the MuRIL checkpoint must be re-trained (85% plan §4) on the
leak-free v8 split (`scripts/build_leakfree_v8_split.py`).

## 3. Reproduction procedure (Run #1 mmBERT numbers)

```bash
git worktree add /tmp/laya-recovery/wt-2488d84 2488d841d5a340993882efb860cfcba4ed4dbca3
# place the verified checkpoint in that worktree's models/v71-classifier/best/
cd /tmp/laya-recovery/wt-2488d84
python3 -X utf8 -m tests.integrated_backtest --mode auto --suite all --misses 10 \
  --json-out /tmp/laya-recovery/repro-2488d84.json
```

Running in the background at 2026-11-30 (log: `/tmp/laya-recovery/repro-2488d84.log`).
Expect the Run #1 numbers, not 227/230. Then run the same checkpoint on current
HEAD and record the delta.

## 4. Current-HEAD behavior with the checkpoint present

On HEAD, loading this mmBERT checkpoint raises state_dict errors
(`LayaMultiHeadClassifier` arch mismatch, ~18 s) — measured. With the
2026-11-30 startup fix, `auto` resolves the backend **once** at startup:
pre-warm failure ⇒ `auto` falls back to CPU evidence and `/health` reports
`evidence`; explicit `--mode classifier` exits with an actionable error. A
failed inference mid-request still returns HTTP 503 (unchanged contract).

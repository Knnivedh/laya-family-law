# Trained checkpoints — v7.1-classifier

The trained classifier checkpoints are **not in this repo**. The weights live only as
assets on the GitHub Release below (each model is ~1.2 GB, too large for the repo).

- **Release:** https://github.com/Knnivedh/laya-family-law/releases/tag/v7.1-classifier
- **Training:** full fine-tuning of the base transformer (all weights updated, not
  LoRA/QLoRA), 4 epochs each, on Kaggle GPU (Run #1, finished overnight 2026-11-28/29).
- **Assets:** 180 total — 3 models × 59 parts of 20 MiB, plus `config.json`,
  `label_maps.json`, and `v71-classifier-7.5k-thresholds.json`.

## Models

| Model | Training size | File size (bytes) | sha256 of reassembled `model.pt` |
|---|---|---|---|
| 2k | 2,000 records | 1,228,344,915 | `312f32159948e1677a58d845efcbb5e2c01bd1ee664e48ab3a2adf8a5fb568e7` |
| 4k | 4,000 records | 1,228,344,915 | `cf07c2951597f0a165d294c5f118329904493b75485318e1bed17152087e7aa9` |
| 7.5k | 7,500 records | 1,228,344,915 | `0e5bd5b8dcc0af5f98ab6caf691efe32d2c6d705de41e609b188368e1dc09fad` |

Hashes verified 2026-11-30 by hashing the local checkpoints
(`~/workspace/kaggle-output-v1/laya-family-law/models/v71-classifier*/best/model.pt`);
the 7.5k hash also matches the release upload manifest.

## Download and reassembly

Each model is split into 59 parts named
`v71-classifier-<2k|4k|7.5k>-model.pt.part-01` … `.part-59` (20,971,520 bytes each,
except the last part). Download all 59 parts for the model you want, then:

```bash
cat v71-classifier-7.5k-model.pt.part-* > model.pt
sha256sum model.pt   # must match the table above
```

## ⚠️ 4k split warning

The **first** 4k split directory (`split-4k-20m/`) is BAD: it was made while the
checkpoint file was still downloading, so parts 07–19 are empty or partial.
Always use the corrected split **`split-4k-20m-v2/`** (and the Release assets,
which were uploaded from it).

## Headline results (for context, not a claim)

- Frozen synthetic validation: 499/500 (7.5k).
- Real sets are much weaker: Kaanoon 6/28, Brutal 114/230, 16-Q 8/16 — the
  classifier learned synthetic phrasing, not real questions. See
  `docs/post-training-diagnosis.md` for the full diagnosis.

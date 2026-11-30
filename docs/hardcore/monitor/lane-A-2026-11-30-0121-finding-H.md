# Lane A finding A8 (HIGH) — Train/dev split mechanics verify exactly, BUT dev independence is weak: 35 minimal pairs split across train/dev + extreme 8-gram overlap (manifest numbers verified)

- **Date/time:** 2026-11-30 ~01:21 IST (Sweep 5).
- **Monitor:** Lane A (corpus + gates), read-only verification. No training file edited.
- **Severity:** HIGH — not a wrong number (the manifest is honest about the 8-gram stats), but the split's fitness as a held-out selection set is materially weaker than "group-disjoint" suggests, and the pair split is not in the manifest at all.

## What VERIFIES exactly (recomputed from the files, not read off the manifest)

`data/synthetic_v8/train.jsonl` (3,240) + `dev.jsonl` (617) + `train_dev_split_manifest.json`, input `merged_post_f4.jsonl` (sha `b4e76d8d…` ✓):
- Partition exact: train 3,240 + dev 617 = 3,857; train/dev id overlap 0; union == post-F4 ids; all records byte-identical to post-F4 by id (0 differing); unique ids 3,240 / 617.
- Families: train 483, dev 86, total 569, **intersection 0** ✓ (family-grouped split holds; `family_cross_split: []` ✓).
- Per-language counts match manifest exactly (train en 1,040 / kn 1,186 / kn_roman 1,014; dev en 215 / kn 215 / kn_roman 187). Per-cluster counts match manifest exactly (train residence 791 / custody 765 / divorce 544 / joint 360 / maintenance 314 / scope 249 / multi 217; dev 169 / 146 / 100 / 69 / 68 / 51 / 14).
- Exact-text overlap 0 ✓. Train/dev shas match manifest ✓ (`35d04e56…` / `cc3e4217…`). F5-sample overlap: 47 in dev, 253 in train ✓ (manifest's 47 ✓).

## What is WEAK (verified by Lane A recomputation)

### 1. 35 minimal pairs split 1/1 across train/dev — NOT in the manifest
- Pair-group values: train 137 distinct, dev 40 distinct, **35 values present in both files, each with exactly 1 member in train and 1 in dev** (Counter `{(1,1): 35}`).
- **All 35 span 2 different `scenario_family_id`s** (0 share a family) — so family-grouping cannot keep them together; the split rule and the pair structure are orthogonal by construction.
- A minimal pair differs in exactly one bound fact (F2 V1 rule). 35 dev records (5.7% of dev) each have a near-twin in train differing by one fact — a memorisation shortcut on the selection set.
- Intact pairs: 87 fully in train, 0 fully in dev (dev's other 5 pair values are quarantine singletons).

### 2. 8-gram train/dev overlap — manifest numbers verified EXACTLY, and they are extreme
Recomputed with ingest's exact tokenizer (`tokenize`/`ngrams` from `scripts/ingest_v8.py`) on `question_text`:
- Shared 8-gram types: **9,524** ✓ (manifest 9,524).
- Dev records sharing ≥1 8-gram with train: **616/617** ✓.
- Median shared fraction per dev record: **0.9** ✓; mean **0.7758329198153525** ✓ (matches to all digits).
- Dev records >50% shared: **495** ✓; >80%: **423** ✓; 100% shared: **155** ✓ (25% of dev shares every 8-gram with train).
- Cause (filed context, not new): template-generated corpus — the same template sentences recur across families, so family-grouping does not produce n-gram disjointness. The ingest cross-split 8-gram check (which requires 0 shared) was `not_run` in every audit (it needs an accepted train+dev split; accepted train/dev were 0/0) — it has never passed on this corpus, and on this split it would fail by 9,524 types.

### 3. Observation (not a discrepancy)
- Dev `multi_issue` is 14 records vs the manifest's `cluster_targets.multi_issue` 36 (all other clusters meet or exceed target: residence 169/149, custody 146/142, divorce 100/100, joint 69/67, maintenance 68/59, scope 51/47). The manifest's `checks` do not include per-cluster targets, so nothing filed is wrong — but the smallest cluster is the most under-represented in dev.

## Correct value / consequence

- The split is mechanically correct and honestly manifested, but **dev is not an independent holdout in the n-gram sense**: 616/617 dev records share 8-grams with train (median 90%), 155 share 100%, and 35 dev records have a minimal-pair twin in train. A dev label-exact score will be inflated relative to a truly unseen set — the plan's ≥70% dev gate must be read with that inflation in mind, and the sealed Fresh-20/Kannada-8 (never opened) remain the only uncontaminated check.
- Required: the coordinator records the pair split + overlap as known dev-set limitations alongside the manifest (the 8-gram stats are already there; the 35 split pairs are not), before Round 1 results are interpreted.

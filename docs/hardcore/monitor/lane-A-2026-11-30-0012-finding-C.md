# Lane A finding A3 (minor) — 20 of 147 minimal pairs are SPLIT across post-F4 / quarantine probe; ingest-oracle vs standalone-oracle differ on the same file

- **Date/time:** 2026-11-30 ~00:12 IST (Sweep 1).
- **Monitor:** Lane A (corpus + gates), read-only verification. No training file edited.
- **Severity:** LOW — no filed number is wrong, but two facts below will bite if they are assumed away.

## 1. Minimal pairs split by the F4 quarantine

- **Claim context:** Lane F2 filed `pair_group` on 294 records in exactly 147 distinct values of 2 members each (merged corpus). Nothing filed states what the quarantine does to pairs.
- **Evidence (direct count):**
  - `merged.jsonl`: 147 distinct `pair_group` values, all of size 2 (294 records). ✓ matches F2.
  - `merged_post_f4.jsonl`: 142 distinct values — **122 of size 2 and 20 of size 1** (264 records). The 20 singletons are pairs whose other member was quarantined into `quarantine_probe.jsonl`.
  - Partition itself is exact: post_f4 (3,857) + probe (948) ids = merged (4,805), overlap 0; probe quarantine-question counts match the manifest exactly (Q-STR 355, Q-F5E2 262, Q-M6ii 250, Q-M2 81); per-cluster probe counts match the manifest exactly (482/75/155/170/66).
- **Correct value / consequence:** 20 minimal pairs are split across the train candidate (`merged_post_f4.jsonl`) and the probe set. If any future split, dedup, or pair-based check groups by `pair_group`, those 20 pairs are broken (one member trainable, one quarantined). If grouping is by `scenario_family_id` (the plan's grouping key), the split is harmless — but that must be the explicit choice, not an assumption. Flagged for the coordinator, not a gate failure.

## 2. Two different "oracle agrees" numbers exist for the same merged file — do not conflate

- **Evidence (both re-run by Lane A, both reproduce exactly):**
  - Standalone corpus-oracle runner (`docs/hardcore/oracle/run_corpus_oracle_v43.py` on `merged.jsonl`): exact **2,187 / 4,805 (45.52%)**; filed file `corpus_oracle_v43_post_fix.json` is byte-identical to my re-run on all 11 keys.
  - Ingest's internal oracle comparison (my full ingest re-run `/tmp/laneA_ingest/full/split_audit.json`, and Lane F3 §5): agrees **2,082** / disagrees 2,723 on the same file.
- **Cause (filed, not new):** different derivations — the standalone runner uses the OD-2 harness encoding with enums derived from the people table; ingest's comparison uses its own normalisation path (see `docs/hardcore/pg2-v43-change-log.md` §7 on the loader/oracle derivation gap). F3 already noted the shift; Lane A confirms both numbers reproduce on the current file.
- **Correct value:** both numbers are real measurements of different pipelines. Quote them with their method attached; neither replaces the other. The filed ceiling for the post-F4 corpus is the standalone runner's **2,035/3,857 (52.76%)**, which Lane A also re-ran byte-identically (all 11 keys match the filed file).

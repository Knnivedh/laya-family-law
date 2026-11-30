# Lane 8 (Path C training rounds) — prep status

- **Lane:** 8, Laya 10x accuracy push. **Time:** 2026-11-30 ~07:55 IST (02:25 UTC).
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`, local only.
- **Status: PREP DONE — BLOCKED ON REBUILD. No dataset created, no kernel pushed. Waiting for the rebuild lane.**

## Prep verification (all done this session)

| Item | Result |
|---|---|
| Notebook Path C edit | VERIFIED — `notebooks/hardcore-kernel/laya_v71_hardcore_train.ipynb` cell 2 resolves the tree from `/kaggle/input/laya-v71-hardcore-data/` (with cwd / `/kaggle/working` / any `/kaggle/input/*` fallback) and verifies the SHA manifest; cell 1 carries `SHA_MANIFEST = "packaged_sha_manifest.json"`. 23 cells. |
| `kernel-metadata.json` `dataset_sources` | VERIFIED — `["knnivedhbhat/laya-v71-hardcore-data"]`, id `knnivedhbhat/laya-v71-hardcore-train`, GPU on, private. |
| Kaggle quota (live re-check) | GPU **24.23h remaining / 30h**, used 5.77h, refresh 2026-12-05T00:00:00Z. Matches the 24.24h/24.23h filed before (rounding). |
| Round 1 state | v1 ERROR (cell 2, SHA manifest missing — CLI push sends notebook text only). Dataset `laya-v71-hardcore-data` was NEVER created (two approval-card timeouts). Nothing to reuse; v2 is a fresh create + push. |
| Packager | `docs/hardcore/package_kernel.py` — **FIXED by this lane (prep): added graph v4.4 to FILES.** The packager previously packaged only v4.2 + v4.3, but `src/laya_v7_graph.py` defaults to v4.4 (`GRAPH_V44_PATH`); without this fix `load_graph_v44()` would fail at runtime in the kernel. Syntax verified (`py_compile` OK). Packager NOT run yet — re-sync happens only after the rebuild lands. |
| Packager tail warning | The tail cross-check hard-asserts the OLD train/dev SHAs (`35d04e56…` / `cc3e4217…`). After the rebuild lands, the FILES entries and these asserts must be re-pointed at the rebuild output (`merged_post_10x.jsonl` / `train_10x` / `dev_10x`, or whatever the rebuild lane names them). Do not run the packager before that edit or it will fail the assert. |
| Notebook TRAIN/VAL constants | Still point at `data/synthetic_v8/train.jsonl` / `dev.jsonl` (old post-F4 split, 3,240/617). If the rebuild emits `train_10x.jsonl` / `dev_10x.jsonl` under those names, cell 1 must be edited to point at them before the push. Pending the rebuild lane's actual filenames — not guessed. |
| Dataset dir (`notebooks/hardcore-data/`) | STALE — Round 1 package (130 files, manifest generated 2026-11-29 20:34 UTC): old train/dev, v4.2+v4.3 only, no v4.4, no tier files. Must be re-synced after the rebuild; do NOT create the dataset from it. |

## Rebuild lane state — NOT DONE (as of 02:25 UTC / 07:55 IST)

- `data/synthetic_v8/merged_post_10x.jsonl` — **MISSING**
- `data/synthetic_v8/train_10x.jsonl` / `dev_10x.jsonl` — **MISSING**
- `docs/hardcore/gap-hunt-10x/fix-rebuild-10x.md` — **MISSING**
- No rebuild/merge script exists in `scripts/` (only `build_tier1_10x.py`, `verify_tier1_10x.py`).
- Tier inputs present and clean (written minutes before this check):
  - Tier 1: `tier1_10x.jsonl`, 4,200 records, 02:17 UTC, report `fix-p3.md` filed, all bars pass.
  - Tier 2: `tier2_10x.jsonl`, 2,230 records, 02:21 UTC, ids `LAYA8-FXT-*` — **no fix report filed yet**.
  - Tier 3 KN: `tier3_kn_10x.jsonl`, 150 records, 02:21 UTC, ids `LAYA8-FXK-*` — **no fix report filed yet**.
  - Id-disjointness verified this session: Tier 1/2/3 mutually disjoint (0 overlaps) and 0 overlap with `merged_post_f4.jsonl` (3,857) — clean merge inputs.
- Interpretation: the rebuild lane appears still active (Tier 2/3 files landed ~4 min before this check, with no reports yet). The merge + new group-disjoint split + new oracle ceiling have not landed.

## Next steps (in order, once the rebuild lands)

1. Verify rebuild output files + SHAs + new oracle ceiling (expect ≥59.04% v4.4 ceiling as the floor; rebuild lane to file the new number).
2. Edit packager FILES + SHA cross-check asserts to the rebuild filenames/SHAs; edit notebook cell 1 TRAIN_FILE/VAL_FILE if filenames changed.
3. Run the packager; verify SHAs against the rebuild manifest.
4. `kaggle datasets create -p notebooks/hardcore-data` (approval card expected — user awake).
5. `kaggle kernels push -p notebooks/hardcore-kernel --accelerator NvidiaTeslaT4`; verify RUNNING; check logs ~2 min for the SHA-manifest pass.
6. Monitor via CLI only; on completion measure per plan §2 (dev label-exact ≥70% primary; section-exact vs NEW ceiling; Kaanoon-28; G3 16-Q; G4 Brutal vs 210/230 harness ref); file in `results/hardcore-run-log.md`; run Lane B classifier measurement if a checkpoint lands.

## Guardrails honoured

- No dataset created from stale data. No kernel pushed. No `git commit`. No sealed text opened. No browser. Kaggle CLI only.

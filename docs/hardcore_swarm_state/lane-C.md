# Lane C — Smoke grouping → scenario_family_id — STATUS: DONE (grouping)

- **Lane:** C (smoke grouping)
- **Date:** 2026-11-29
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `b543919`
- **Files touched:** `scripts/smoke_backbones.py` (only code file), `tests/fixtures_v8/smoke_fixture.jsonl` (new fixture), this status file. No commits made. No sealed material opened. No Kaggle/GitHub push. No accuracy numbers claimed anywhere.

## The bug (confirmed, not assumed)

`scripts/smoke_backbones.py` Part (b) grouped by `tuple(sorted((r.get("meta") or {}).get("blocks", [])))`. Lane 2 deletes `meta.blocks` in v8, so every v8 record got the single empty signature `()`. Reproduced on the new fixture with the old grouping code: 1 distinct signature, dev = 72/72 records (the whole corpus). Lane 4 §3.1 (L3-2) confirmed.

## Change made (`scripts/smoke_backbones.py`, Part (b) only — Part (a) untouched)

New pure helpers (no torch/transformers, runnable on this VM):

- `scenario_family_id_of(record)` — reads `scenario_family_id` from the top level (swarm shared-state canonical shape) or from `meta.scenario_family_id` (Lane 2 §1.8); top level wins if both exist.
- `record_lang(record)` — `lang` or `language`.
- `group_key_of(record)` — `("scenario_family_id", id)` when present; else `("meta.blocks", signature)` for v7.1-shaped records; else `("record", id)` — a singleton group, so a record with neither key can never collapse a corpus into one bucket.
- `load_raw_jsonl(path)` and `split_grouped_holdout(records, n_train)` — deterministic grouped split: groups sorted largest-first with ties broken by key repr (fully deterministic, independent of file order); every 7th group to dev (same cadence as the old code); train capped at `n_train`. Returns the split plus grouping statistics.
- `part_b_smoke_f1` now groups via `split_grouped_holdout` on **raw** records and dumps subset files **verbatim** (v8 fields — `section_context`, `expected_sections`, `scenario_family_id` — survive the split). The torch check moved after grouping/dump, so a GPU-less run still returns the grouping numbers and subset files with an honest `error` ("torch not installed — grouping and subset files done, training not run, no scores computed") instead of failing before grouping. The old `n_dev_signatures_held_out` result key is kept as an alias of `n_dev_groups_held_out`.

Two deliberate design points:

1. Grouping runs on raw records, **not** on `load_corpus_jsonl` output. The current loader crashes on v8 records (`facts` list has no `.items()` — Lane B's fix, PG-1 item 1) and would drop a top-level `scenario_family_id`. Grouping must not depend on the loader.
2. Tie-breaking changed from the old code's file-order-dependent stable sort to `(-size, repr(key))`. Same every-7th cadence, but the v7.1 dev composition can differ from the old code when group sizes tie. Deterministic is the point: the same file must always give the same dev set.

Verified: `python3 -m py_compile` OK; `git diff -U0` shows changes only in the module docstring, the new helpers block, and `part_b_smoke_f1` — Part (a) (`part_a_tokenizer_audit`) is byte-identical. `--part a` still exits 2 ("CODE READY, RUN ON COLAB") as before — transformers is not installed on this VM.

## Acceptance — fixture grouping numbers

Fixture: `tests/fixtures_v8/smoke_fixture.jsonl` — 72 v8-shaped records (schema 8.0, Lane 2 §1.8), 12 scenario families × 6 records (2 en + 2 kn + 2 kn_roman per family), `meta.scenario_family_id` present, **no `meta.blocks` anywhere**, unique ids, 30–55 words per text, all span/evidence offsets computed mechanically (`str.find`) — 0 bad offsets verified. Texts are short layman narratives (several adapted from Lane 2 worked examples); this is a grouping test fixture, not training data.

| Check | Result |
|---|---|
| Total records | 72 |
| Grouping mode | `scenario_family_id` |
| Groups total | 12 families |
| Dev groups held out | 2 — `SF-CUST-0001`, `SF-MAINT-0004` |
| Dev set size | **12 (non-empty AND non-whole-corpus)** |
| Train set size | 60 |
| Per-language dev | en 4, kn 4, kn_roman 4 |
| Per-language train | en 20, kn 20, kn_roman 20 |
| Family split across train/dev? | None — whole families held out |
| Determinism | Two runs give identical dev group keys |
| `part_b_smoke_f1` end-to-end on fixture | Grouping + subset files produced (`/tmp/smoke_backbones_laneC/smoke_{train,dev}.jsonl`); subset files family-disjoint, v8 fields preserved; torch-missing reported, no scores |

**Per-language scores: NOT run, NOT claimed.** Scoring needs torch + GPU training (and, for a v8 file, Lane B's loader fix). No score is faked here; the grouping half of PG-1 item 4 is what this lane demonstrates. The full "Part (b) on a v8 file produces … per-language scores" acceptance can only be completed on GPU after Lane B lands — see "Needs from other lanes".

## Backward compatibility — v7.1 file

Grouping run on the existing `data/synthetic_v7_1/train.jsonl` (7,500 records, `meta.blocks`, zero `scenario_family_id`):

| Check | Result |
|---|---|
| Grouping mode | `meta.blocks` (fallback) |
| Groups total | 199 block signatures |
| Dev groups held out | 29 |
| Dev set size | **1,137 (non-empty, non-whole)** |
| Train set size | 2,000 (capped at `--n-train 2000`) |
| Per-language dev | en 524, kn 287, kn_roman 326 |
| Per-language train | en 935, kn 531, kn_roman 534 |
| Signature split across train/dev? | None |

## Needs from other lanes / coordinator

1. **Lane B (loader, PG-1 item 1) — blocking for any real Part (b) run on v8.** `part_b_smoke_f1` now writes faithful v8 subset files, but the train-script subprocess will fail loading them until `load_corpus_jsonl` accepts v8 `facts` lists. Until then every backbone on a v8 file reports NOT-RUN with the loader error (honest, no fake numbers). Also: the loader currently preserves `meta` as-is, so `meta.scenario_family_id` survives it — but a top-level `scenario_family_id` would be dropped by the loader; if the canonical v8 shape ends up top-level (per shared state) rather than in `meta` (per Lane 2), Lane B should preserve it in the normalised record too, or the grouping key must be re-derived from raw records at train time (it already is, in this script).
2. **Lane A (schema) — confirm the canonical home of `scenario_family_id`.** Lane 2 puts it in `meta`; the swarm shared state lists it top-level. This lane accepts both, but the corpus must pick one home; mixed-shape corpora still group correctly (per-record resolution) yet would be confusing to audit.
3. **Coordinator / Lane I+K — GPU run for the scoring half of PG-1 item 4.** Once Lane B lands, run `--part b` on a real v8 file on GPU and check the per-language section-exact scores appear; this lane's acceptance covers grouping only.
4. **Note for the merge:** the working tree already contains other lanes' concurrent uncommitted edits (Lane B's `src/laya_v7_classifier.py` / `scripts/train_v71_classifier.py`, `data/synthetic_v8/`, `tests/test_v8_loader.py`). This lane touched none of those; its diff is `scripts/smoke_backbones.py` + the two new files listed above.

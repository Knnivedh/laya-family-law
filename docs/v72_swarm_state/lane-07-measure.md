# Lane 07 — Measurement (roadmap §3) — lane doc

**Lane:** 07 (measurement) · **Status:** done for the CPU/human-spec part;
blocked-on-GPU and blocked-on-human-legal-review for the rest (see §3).
**Head:** `91769ce` (verified clean at lane start; working copy only, no push).
**Date:** 2026-11-28 ~19:10–19:45 IST.

## 1. What this lane built (new files only — C1)

| File | What it is |
|---|---|
| `scripts/v72_grouped_split.py` | Grouped-split builder: scenario-family grouping (explicit `scenario_family` / `template_family_id` / `family_id` / `scenario_id` when present; canonical (block signature, full label tuple) sibling keys otherwise), translation + paraphrase sibling tagging (`meta.v72_sibling_group` / `v72_sibling_langs` / `v72_sibling_kinds`), rare-first whole-component selection, `verify_split` that fails loudly on any shared sibling-group / family-key / block / text / id. Refuses frozen validation input and frozen-tree output. Pure python, no torch. |
| `scripts/v72_oracle_independent.py` | Four-way oracle runner (GG/GP/PG/PP + per-slice breakdown) on independent labels only. No gold file → exits 2 printing `NO INDEPENDENT LABELS`. Refuses Kaanoon and the synthetic corpus as gold (exit 2), refuses graph-derived provenance (TAUTOLOGY, exit 3). `--write-template` emits the annotation template (labels empty by design; the template itself fails gold validation). `--print-spec` prints the annotation spec. `--fit-thresholds-out` writes an UNFILLED skeleton only for a `development`-partition gold file; a test partition is refused. |
| `tests/test_v72_measurement.py` | 17 unit tests: split grouping (translation/paraphrase siblings, explicit family id, `kn_` canonicalisation, first-token stem NOT a key, sibling tags, leak detection, infeasible-layout failure) and oracle (no-labels failure ×2, template generation, graph-derived refusal, Kaanoon refusal, four-config run, ceiling reporting, threshold-fit refusal/skeleton). **17/17 pass on this VM (CPU only, no torch).** |
| `docs/v72_release_claims.md` | Per-slice acceptance table: every number measurable on CPU filled with a recomputed value + command; everything else marked UNVERIFIED / needs GPU / needs human legal review. Documents Kaanoon limits and the never-relabel-Kaanoon rule. |
| `docs/v72_swarm_state/lane-07-measure.md` | This file. |

## 2. What already existed (audited first — not rebuilt)

| Existing artefact | Finding / pointer |
|---|---|
| `docs/impl_phaseA_A5_split_audit.md` | Frozen split is leaky by construction (global shuffle; 500/500 block overlap, 500/500 cross-language siblings, 489/500 shared 8-gram). Frozen files left untouched; frozen validation sha re-verified: `7640d067…07e58e` ✓. |
| `scripts/build_grouped_family_split.py` + `tests/test_grouped_family_split.py` | Block-disjoint grouped split (exact block + exact normalized text components, rare-first selection, 4096 attempts). Basis for the v72 builder's selection strategy; v72 adds family-id keys, sibling keys, sibling tags. |
| `scripts/build_balanced_grouped_corpus.py` + `tests/test_balanced_grouped_corpus.py` + `data/synthetic_v7_1_balanced/manifest.json` | Balanced corpus: 8,084 train / 498 grouped_dev / 7,002 grouped train, seed 7102. **Anomaly found: all three manifest sha256 values do NOT match the files on disk at head 91769ce** (see §4). Grouped properties still hold on disk (0 shared blocks/texts/ids, re-verified). |
| `scripts/run_graph_oracle.py` | Four-way oracle harness (A2) with tautology checks and degraded 16-Q mode. Read in full; NOT edited. The v72 runner reuses its contract and adds the no-labels failure, Kaanoon/synthetic refusal, per-slice breakdown, and dev-only threshold rule. |
| `data/kaanoon_eval/README.md` + `heldout.jsonl` | 28 items, all `en`, 7 empty expected, labels graph-derived (router agreement). Verified by counts on disk (no text relied on for any claim). |
| `tests/recall_eval.py` (`run_evidence_eval`, `run_kaanoon_eval`) | CPU evidence-mode harness used for this lane's recomputations. |
| `results/grouped_dev_auto.json`, `results/laya_v71_muril_auto.json`, `results/v71-muril-10x-report.md` | Audit targets — see §4. |

## 3. Per-item status

| §3 item | Status | Evidence |
|---|---|---|
| Grouped-split builder (scenario-family grouping, sibling tagging) | **done** | `scripts/v72_grouped_split.py`; validated on the real train corpus: 93 components, dev 513 rows (target 500±25), 0 overlap on every check (independently re-verified from the /tmp output files, not just the manifest), all 11 issues + 3 languages in dev. Output was written to `/tmp/v72_grouped_split_test` only — no new corpus files added to the repo. |
| Grouped-dev audit (fee3c23 418/498 claim) | **done — UNVERIFIED** | §4. The claim cannot be recomputed on this VM. |
| Four-way oracle on independent labels | **blocked-on-human-legal-review** | No independent label set exists (searched: no `*dev-gold*` / `*independent*gold*` anywhere in the repo). Runner + spec + template delivered; runner fails loudly (`NO INDEPENDENT LABELS`, exit 2) until annotators produce a file. |
| Thresholds fit on dev only | **partial** | Runner enforces dev-only fitting and writes an UNFILLED skeleton; values themselves need grouped OOF folds (classifier lane) — no thresholds exist to fit against yet, because there is no dev gold. |
| Kaanoon limits + per-slice release claims | **done** | `docs/v72_release_claims.md` §§1–3; Kaanoon evidence-mode 14/28 reproduced exactly on CPU. |
| Frozen files untouched | **done** | No frozen file modified (see `git status` — only the 5 lane files are new). Sealed test-bank text never opened. No training, no torch (torch is not installed on this VM), no GitHub push. |

## 4. Grouped_dev claim audit (fee3c23: 418/498) — UNVERIFIED

**Verdict: UNVERIFIED — cannot be recomputed from primary files on this VM.**

What was checked:

1. `results/grouped_dev_auto.json` (committed in fee3c23) records
   n=498, exact=418 (83.94%), micro-F1 0.8386, P 0.8918 / R 0.7914,
   silent 38, Wilson 95% [0.8045, 0.869]. Its subtotals are
   **internally consistent**: per-language 215+102+101 = 418;
   per-cluster 123+49+59+43+49+30+28+37 = 418; failure tags
   418+38+16+9+11+6 = 498. Internal consistency is not verification.
2. The file carries **no provenance whatsoever**: no checkpoint, model
   name, command, git head, seed, or input sha (grep for
   checkpoint/model/muril/sha/generated/command/git/commit/seed/mode:
   all absent). There is **no per-item prediction file** to recompute
   the 418 from.
3. `results/laya_v71_muril_auto.json` (the sibling result file) has
   `"checkpoint": null`, `git_head: 2488d84`, `git_dirty: true`, and a
   recorded command that is a **Windows path**
   (`C:\Users\LOQ\.gemini\antigravity\scratch\...`), i.e. the run
   happened on another machine (RTX 5050 per the 10x report). It
   contains no grouped_dev section at all.
4. No torch / GPU on this VM (`import torch` fails), and no MuRIL
   checkpoint is recorded anywhere in the repo, so the classifier leg
   cannot be re-run here even in principle.
5. **Manifest SHA anomaly:** `data/synthetic_v7_1_balanced/manifest.json`
   sha256 values match **none** of the files on disk:

   | File | on disk | in manifest |
   |---|---|---|
   | balanced_train.jsonl | `0e20a66b8db28dece80b14392700ad7c1ec0ee009dbbcf7422413fc3c30aa6b9` | `cd4b7a5f83d766c39d94e1488e5a72a55fc6901dfe998bb576dcea70088371ef` |
   | grouped_dev.jsonl | `ba0d003b17bafe980d1b9413ec01510af5dec4f9a2b6efa0d5f60b92c47dab43` | `8051572d5696ed8793b5bd280a1d678cf2dcde191037fd30d26c393c28e14e4d` |
   | grouped_train.jsonl | `fd68eb4be36af2f820264416824ec87912232b5bc4783489e363428044ecafd9` | `cc849a0944234cd9dbadf834f809a9a3fdeeeedd87da5e0ca0b77bd7b38db4d5` |

   The grouped properties still hold on disk, so the split is intact —
   but the manifest cannot verify file integrity until regenerated.
   The 418/498 claim therefore cannot even be tied to a verified
   input file.
6. The same commit's Brutal claim (227/230) is UNVERIFIED for the same
   reasons (checkpoint null, dirty tree, Windows run, no per-item file
   for the hybrid mode).

**Do not repeat 418/498 or 227/230 as verified.** They are log-only
claims until a Colab GPU re-run with a recorded checkpoint reproduces
them against sha-verified inputs.

**Related CPU finding — the rule-based grouped_dev baseline does NOT
reproduce either.** The 10x report claims rule-based 314/498 (63.05%).
Recomputed on this VM at head 91769ce with `tests/recall_eval.py`
(evidence mode, CPU): **307/498 (61.65%)**, micro-F1 0.5734, silent
176. All three per-language subtotals reproduce the report's own
parenthetical baselines exactly (en 215/239, kn 50/131, kn_roman
42/128), so the 7-item gap is not a language-slice difference; cause
not established (code moved 2488d84-dirty → 91769ce, incl. statutory
guards). Cite **307/498** as the rule-based baseline.

## 5. CPU numbers measured by this lane (head 91769ce)

- Grouped dev evidence mode: **307/498 (61.6%)**, P 0.9164 / R 0.4172,
  micro-F1 0.5734, silent 176. Per-language en 90.0% / kn 38.2% /
  kn_roman 32.8%. Weakest requested-issue slice: custody 20/75
  (26.7%); top missing are the custody companions (54 each).
- Kaanoon-28 evidence mode: **14/28 (50.0%)**, micro-F1 0.6667,
  silent 6 — reproduces the filed 14/28 exactly.
- Corpus grouping measurements (train-7,500): 93 v72 components
  (largest 3,304 rows — stays in train whole); all 93 components span
  >1 language and >1 text (translation + paraphrase). First-token
  block-stem grouping collapses the corpus to **8 components, largest
  6,580 rows** — measured, so stems are audit tags only, never split
  keys. No explicit `scenario_family` / `template_family_id` exists in
  any of the 7,500 train rows.
- Frozen validation sha intact (`7640d067…07e58e`).

Full per-slice tables: `docs/v72_release_claims.md` §1.

## 6. What the coordinator still needs

**GPU runs (Colab — note: MEMORY.md records T4 became available and a
training retry started ~19:12 IST, after this lane's CPU work; no
results from it exist yet):**
1. Re-run the hybrid (`auto`) grouped_dev + Brutal evaluations on
   Colab with a **recorded checkpoint + per-item predictions file**,
   against sha-verified inputs (regenerate the balanced manifest
   first — §4.5), to settle 418/498 and 227/230 one way or the other.
2. Re-run the rule-based grouped_dev baseline from the same code
   state to settle the 307 vs 314 gap.
3. Once a classifier checkpoint exists, run the PP config of the
   oracle on the independent dev gold (when annotators deliver it).

**Human annotators (legal):**
4. Produce the independent dev gold per
   `scripts/v72_oracle_independent.py --print-spec` (template via
   `--write-template`): two annotators per item + adjudication,
   organised by statute / remedy / claimant / posture / date boundary
   / jurisdiction / language / negation, translations + paraphrases +
   multi-turn continuations in the same group, labels from written
   statutes + synthetic facts, never from graph output. This unblocks
   the oracle (GG/PG/GP/PP) and the dev-only threshold fitting.
5. Human legal review of every release slice for the five columns
   section-exact cannot measure: positive/negative safety errors,
   wrong governing law, wrong forum, unsupported citation — plus the
   zero-materially-unsafe-positives/misses bar.
6. Separately authored examples for every new v7.2 route (SMA, HMA
   §10/§13A, GWA, PWDVA §§21/23, HAMA, JJ, MWPSC, regime gaps) —
   never by re-labelling Kaanoon.

**Coordinator / repo hygiene:**
7. Regenerate `data/synthetic_v7_1_balanced/manifest.json` SHAs from
   the files on disk (or re-run the balanced builder) before any claim
   is cited against those files.
8. Future corpus builds should emit a real `template_family_id` /
   `scenario_family` per record at generation time (A5 recommendation)
   — the v72 builder already honours it as a hard key when present.

## 7. Guardrail compliance

- Only the 5 owned files created; no existing file edited; no frozen
  file touched; sealed text never opened; no training; no torch/GPU;
  no faked scores (every number above is either recomputed on this VM
  with the command recorded, or labelled UNVERIFIED with the reason);
  no GitHub push. Commit: `V72-L07: ` prefix, only the 5 lane files
  staged (never `git add -A`).

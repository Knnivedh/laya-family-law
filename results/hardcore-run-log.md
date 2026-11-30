# Hardcore run log — LAYA v7.1 brutal overnight training

Working copy: `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`
("Hardcore fine-tune Phase 1: v8 schema + loader + corpus (4805 recs) — GATES FAIL").
Working copy has uncommitted fix-lane changes on top of `a0a1ecb` (F1–F6).
Nothing committed or pushed to GitHub by the coordinator.

## PG-3 paragraph (filed — runbook §1 item, DEC-2 resolution adopted)

- Frozen-500 role: sanity-check ONLY, reported not gated. No gate number.
- Early stopping + selection file: the group-disjoint dev
  `data/synthetic_v8/dev.jsonl` (617 records, family-grouped).
- Calibration procedure: full-train 5-fold OOF (`scripts/calibrate_thresholds.py`),
  κ ∈ {50, 150, 300}. Calibration uses training records only, never the dev,
  never the frozen 500.
- The notebook (`notebooks/laya_v71_hardcore_train.ipynb`) implements this
  resolution (frozen-500 reported, not gated; early stopping on dev).
  The disputed 78% G1 bar is NOT used.

## Go / No-Go — GO WITH FALLBACK (2026-11-30 ~01:20 IST)

- (a) leakage 0/0/0 on the full corpus — F1; re-verified under F5's ingest
  (refs 8-gram PASS, 0 shared pairs, full corpus; refs cosine PASS max 0.7565).
- (b) ids unique 4,805/4,805 — F1.
- (c) minimums 16/24, only the filed shortfalls — F2.
- (d) verifier bar NOT met: sample 263/300 = 87.7% vs the 90% bar (dev
  3,211/3,557 = 90.3%); 0 adjudicated label errors. FALLBACK FILED:
  verifier as screen + machine-verified corpus, human 5% spot-check (B-07)
  OWED before any 70% claim is called verified.
- (e) oracle ceiling filed: 52.76% (2,035/3,857) post-F4 — F4.
- (f) split verified (per the §3.2 step-3 correction): train 3,240 / dev 617,
  no family crosses, no exact-text overlap; 8-gram overlap measured and filed
  (9,524 shared types; median dev record shares 90% of its 8-grams).
- (g) loader gate: bound supported 9,800 / denied 1,513 / unknown 325;
  `--check-data-only` exit 0 (`OK: train=3240 val=617`) — F6.

## Corpus SHAs (merge, 2026-11-30 ~01:15 IST)

- `data/synthetic_v8/merged_post_f4.jsonl`: 3,857 records,
  sha256 `b4e76d8dd84c00add0a798040e2eb6b29313ddb99d158e6bd87d5f06b201481e`
- `data/synthetic_v8/train.jsonl`: 3,240 records,
  sha256 `35d04e56f06f759fd98c24885196f427e685dcb8411c0116cfbecdac4695879b`
- `data/synthetic_v8/dev.jsonl`: 617 records,
  sha256 `cc3e4217e9dce3865bea81d735a383c6a8b1b633cb4400fff6568771241b1578`
- Split manifest: `data/synthetic_v8/train_dev_split_manifest.json`
  (seed 20261130; dev EN 215 / KN 215 / kn_roman 187).
- Merge ingest re-run (final ingest `lane-F5-v1.0`, post-F4 corpus):
  accepted 137 / rejected 3,720; spans 11,313/11,313; role-swap 3,702/40/115;
  verifier A 488/3,857; verifier B 3,488/3,857; oracle agrees 1,930;
  minimums 12/24; verdict FAIL (verifier/minimums, as filed).
- Graph: `graph/laya-crpc-bns-section-decision-tree-v4.3.json`
  (frozen v4.2 untouched).

## Quota

- 2026-11-29 23:12 IST, `kaggle quota`: GPU 5.76h used / **24.24h remaining** /
  30h, refresh 2026-12-05. Re-check before every push.

## BLOCKER — code delivery to the kernel (2026-11-30 ~01:14 IST, filed)

The kernel notebook clones `https://github.com/Knnivedh/laya-family-law`
and checks out branch `graph-10x` (notebook cell 1: `REPO_BRANCH = "graph-10x"`),
then asserts the checkout HEAD equals EXPECTED_HEAD. That path cannot work:

1. `origin/graph-10x` does NOT exist (`git ls-remote` returns only `main`
   at `b8b3f2f`). The branch is local-only (HEAD `a0a1ecb`).
2. `origin/main` has NO v8 files at all (`git ls-tree origin/main --
   data/synthetic_v8/` is empty). A clone of main would train on pre-v8 code.
3. `git push` from this VM is impossible: `fatal: could not read Username
   for 'https://github.com'` — no credentials; the working push route is
   browser upload, which a generic subagent cannot do.
4. The coordinator's brief forbids committing/pushing to GitHub without the
   parent saying so.

Consequence: pushing the kernel as the runbook describes would FAIL at the
clone/checkout cell (or, if REPO_BRANCH were changed to main, would train on
stale pre-v8 code and trip the EXPECTED_HEAD assert). **No kernel pushed.
No training round started. Round 1 is blocked on this decision, not on any
gate — all gates passed or were filed under fallback.**

Paths (parent to decide):
- **A (recommended for tonight) — package the working copy into the kernel
  push directory.** Copy the needed tree (scripts/ 2.4M, src/ 2.4M, graph/
  v4.3 0.9M, data/synthetic_v8/train.jsonl 12M + dev.jsonl 2.2M, plus
  test-bank/, data/kaanoon_eval/, ground-truth/, tests/ — total ~25–30M)
  into `notebooks/hardcore-kernel/` and edit the notebook's clone cell to
  use the packaged tree instead of cloning. No GitHub push, no browser.
  Provenance = filed SHA-256s (this log + the split manifest). The G0 HEAD
  assert is replaced by a SHA-manifest check. Deviation from the runbook's
  clone design, filed here.
- **B — push graph-10x to GitHub via browser upload** (parent arranges).
  ~100+ files (Phase 1 commit + all fix-lane changes). At 01:14 IST with a
  06:30 hard stop, this very likely kills the overnight loop on timing.
- **C — Kaggle dataset upload (CLI).** Create a versioned dataset from the
  working copy and have the notebook download it. Also needs a notebook edit
  + upload time (~30–45 min). Cleaner provenance than A, slower.

## PATH A delivery — packaged tree (2026-11-30 ~01:33 IST, overnight loop coordinator)

- Parent decision (30 Nov ~01:30 IST): PATH A. No GitHub push, no browser.
- Packager: `docs/hardcore/package_kernel.py` (idempotent; re-runnable for later rounds).
- Package: `notebooks/hardcore-kernel/` — 130 files, 22.0 MB.
  `scripts/` + `src/` + `tests/` (whole dirs, `__pycache__` excluded),
  `graph/` v4.2 + v4.3 JSONs, `data/synthetic_v7_1/` validation.jsonl + manifest.json,
  `data/synthetic_v8/` train.jsonl + dev.jsonl + schema_v8.json +
  train_dev_split_manifest.json + split_audit.json (F5 final ingest on the
  post-F4 corpus; verdict FAIL on the verifier/minimums gates — filed under
  GO WITH FALLBACK; cell 6 only raises on a non-empty violations list, which
  it has none of), `data/kaanoon_eval/heldout.jsonl`,
  `ground-truth/ground-truth-v2-hma27-A.json`,
  `test-bank/brutal-bank-v1-frozen.json` (ONLY that file from test-bank —
  `test-bank/sealed/` is NEVER packaged; manifest asserts no "sealed" path).
- Manifest: `notebooks/hardcore-kernel/packaged_sha_manifest.json`
  (local HEAD a0a1ecb + uncommitted F1–F6 changes; verified locally:
  all 130 SHAs match; train 35d04e56…, dev cc3e4217…, frozen val 7640d067…
  match the merge SHAs above).
- Notebook edits (master `notebooks/laya_v71_hardcore_train.ipynb`, kernel copy
  byte-identical, all code cells ast.parse OK): cell 1 — REPO_URL/REPO_BRANCH
  marked PATH A, EXPECTED_HEAD unused, SHA_MANIFEST constant added; cell 2 —
  clone/checkout replaced by packaged-tree resolution + SHA-manifest
  verification (fails the run on any missing/mismatched file); cell 3 —
  wording updated to packaged tree.
- Collision check (01:20 IST): no `laya-v71-hardcore-train` kernel exists
  (`kernels list` + `kernels status`); marker file
  `results/round1-push-in-progress.md` written before pushing.
- Quota before push (01:33 IST, `kaggle quota`): GPU 5.76h used / **24.24h remaining** / 30h.

## Round log

| Round | Data change | Kernel version | Train | Dev label-exact | Dev section-exact (+ceiling) | Kaanoon-28 | G3/G4 | Decision |
|---|---|---|---|---|---|---|---|---|
| 1 | fix pass (§3: F1–F6) → post-F4 corpus | v1 PUSHED 2026-11-30 ~01:34 IST — status RUNNING (verified 01:34 IST) — https://www.kaggle.com/code/knnivedhbhat/laya-v71-hardcore-train | — | — | — | — | — |
| 1 | v1 ERROR ~01:35 IST (cell 2, ~10s in): SHA manifest missing at /kaggle/working/packaged_sha_manifest.json. Root cause (proven): `kernels push` transmits ONLY the notebook text (`kaggle_api_extended.py: kernels_push` sends `request.text = script_body` only) — the 130 packaged files never left the VM (`kernels pull` returns only the .ipynb). PATH A is impossible via the CLI. Fix = PATH C (plan's path C): Kaggle dataset `knnivedhbhat/laya-v71-hardcore-data` (22 MB, 132 files, private) + notebook resolves the tree from the dataset mount `/kaggle/input/<slug>/` + `dataset_sources` in kernel-metadata.json. Packager updated (cell 2 now PATH C, dataset dir synced, monitor treats ERROR as terminal). **BLOCKED 02:04 IST: `kaggle datasets create` needs an approval card that timed out unanswered — dataset NOT created (verified: `datasets list` shows only kannada-tts; `datasets files` 403s). Awaiting parent/user approval to retry the dataset creation.** | v2 NOT pushed yet | — | — | — | — | — | — |

## Timing note (revised 2026-11-30 ~01:14 IST)

- F5 took 1h44m (spawned ~23:19, completed 01:03 IST). Realistic overnight
  yield is now **4 rounds**; a 5th is a stretch (starts by 05:30 IST, rounds
  1–4 averaging ≤65 min); the 6th is off the table. The user asked for
  minimum 5–6; the shortfall is caused by F5's duration.
- Hard stop 06:30 IST 2026-11-30. No new round starts after 05:30 IST.

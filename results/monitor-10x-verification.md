# Lane 10 (Monitoring) — 10x Accuracy Push Verification Log

Lane: 10 (monitoring). Working copy: `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only, no push).
Role: read-only on all training/corpus/graph files. Only writable file is this log. No `git commit`. No sealed material opened.

## Baseline (recorded 2026-11-30 ~07:53 IST, coordinator-verified, re-checked this sweep)

- Fix Lanes 1–4 done: P0 oracle fix, P1 graph v4.4 ceiling 59.04%, P2 49 keys, P3 Tier 1 4,200 records.
- Fix Lane 5 (Tier 2/3 + P5) still running: `data/synthetic_v8/tier2_10x.jsonl` and `tier3_kn_10x.jsonl` exist on disk; `docs/hardcore/gap-hunt-10x/fix-p4.md` does NOT exist yet.
- Kaggle: GPU quota 24.23h remaining / 30h (refresh 2026-12-05); dataset `laya-v71-hardcore-data` NOT created; kernel `laya-v71-hardcore-train` status ERROR (v1, PATH A failure).
- 10 new lanes launched incl. this one (monitoring).

---

## Sweep 1 — 2026-11-30 07:53–07:55 IST

### Kaggle state (via `~/workspace/custom-connectors/custom.kaggle/bin/kaggle` wrapper; bare `kaggle` is NOT on PATH)
- Quota: GPU used 5.77h, **remaining 24.23h / 30.00h**, refresh 2026-12-05T00:00:00Z. TPU 20.00h remaining. — NO CHANGE vs baseline.
- `datasets list --mine`: only kannada-tts-v2/v3/v4/v5. **`laya-v71-hardcore-data` NOT created.** — NO CHANGE.
- `kernels status knnivedhbhat/laya-v71-hardcore-train`: **`KernelWorkerStatus.ERROR`** — NO CHANGE (lastRunTime 2026-11-29 19:50:23).
- `kernels list --mine`: 5 kernels; notebookc0ca5cf1b2 last run 2026-11-28 17:22:27; no new kernel version.

### Fix-lane verification (recomputed from primary files this sweep)
- **P1 ceiling arithmetic:** 2,277/3,857 = 59.04% — matches fix-p1.md claim exactly. Prior 52.76% × 3,857 ≈ 2,035 records (consistent).
- **P3 Tier 1 (`data/synthetic_v8/tier1_10x.jsonl`): VERIFIED EXACT.**
  - Total 4,200 records — matches manifest.
  - Per-cluster (by `scenario_family_id` segment): multi_issue 900, silence 500, residence_triple 800, maintenance_pair 700, custody_triple 700, divorce 600 — all match manifest spec exactly.
  - Language (field is `language`, not `lang`): en 1,650 / kn 1,300 / kn_roman 1,250 — matches manifest EN/KN/Kanglish split exactly, including per-cluster splits (e.g. multi_issue 350/300/250).
  - Note for my own future sweeps: substring matching on `scenario_family_id` overcounts (e.g. `T1-SF-silence-divorce`, 80 records, is silence-cluster, not divorce-cluster). Always split on `-` and take segment [2].
  - fix-p3-verify.json spot-read: n=4,200, schema_errors=0; minimums mostly pass; known fails recorded honestly in the file itself (empty_expected 120 vs bar 150; 2+ proceedings 0 vs bar 150; third-party/quoted 62 vs bar 300; hypothetical NOT RUN — no modality field). No misrepresentation found in the headline claims.
- **Fix Lane 5 (Tier 2/3):** files present, report absent (as in baseline).
  - `tier2_10x.jsonl`: 2,230 lines, sha256 `573f61363f4cabd3a1bea253bbb92da18c8ac83671f3fcab51e684222d5bb6d3`
  - `tier3_kn_10x.jsonl`: 150 lines, sha256 `f4b85415f193ff897488fce6649a959091f5fb02047f0dc9ef244d45f425b48c`
  - No counts claimed yet (no fix-p4.md), so nothing to verify against — hashes recorded here as the baseline for future hash-compare.
- **New files since 02:19 IST:** only fix-p3.md, tier2_10x.jsonl, tier3_kn_10x.jsonl (+ a `__pycache__` .pyc). No new reports from the 10 fresh lanes yet at sweep time.

### Sealed-path watch
- No new sealed reference. Existing mentions in fix-p0/p1/p3, lane-d/e/f are guardrail statements ("no file under `test-bank/sealed/` opened") — NOT use. No flag.

### Re-training / split-identity watch
- No new train/dev split appeared this sweep. Nothing to hash-compare. Tier 2/3 hashes above are the baseline.

### Discrepancies
- **NONE this sweep.** No unreproducible claim found. No status change. No sealed-path flag.

### Next sweep
- Due ~08:15 IST. Watch for: fix-p4.md landing (then verify its Tier 2/3 counts against the hashes/counts above), dataset creation (needs user approval card), kernel status change, first reports from the 10 new lanes.

## Sweep 2 — 2026-11-30 07:55–07:56 IST

### Kaggle state (wrapper `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`)
- Quota: GPU used 5.77h, **remaining 24.23h / 30.00h**, refresh 2026-12-05T00:00:00Z. TPU 20.00h remaining. — NO CHANGE vs Sweep 1.
- `datasets list --mine`: only kannada-tts-v2/v3/v4/v5. **`laya-v71-hardcore-data` NOT created.** — NO CHANGE.
- `kernels status knnivedhbhat/laya-v71-hardcore-train`: **`KernelWorkerStatus.ERROR`** — NO CHANGE (lastRunTime 2026-11-29 19:50:23).
- `kernels list --mine`: 6 kernels, same as Sweep 1; no new kernel version.

### CHANGE — Fix Lane 5 still editing Tier 2 (during the sweep boundary)
- `tier2_10x.jsonl`: sha256 changed from Sweep 1 baseline `573f6136…` to **`b69fd713f926371c694d76cd8d3cee92cd9f0ea3b11491990217e048530b709c`**. Line count UNCHANGED at 2,230. mtime 2026-11-30 02:24:39 UTC (07:54:39 IST) — rewritten between Sweep 1 and Sweep 2. **New baseline hash is `b69fd713…`; use it for future hash-compare.**
- `tier3_kn_10x.jsonl`: rewritten at the same second (02:24:39 UTC) but sha256 UNCHANGED `f4b85415f193ff897488fce6649a959091f5fb02047f0dc9ef244d45f425b48c`, 150 lines — content identical, file re-emitted.
- `tier1_10x.jsonl`: untouched since 02:17 UTC; sha256 `4284e24070d41ac89605e48bfad245c27a946aa398310b7a92c1d5ad7af43d77` (recorded this sweep as baseline), 4,200 lines.
- `fix-p4.md` STILL ABSENT. Fix Lane 5 has filed no report yet; Tier 2/3 counts remain unverified against any claim (no claim exists yet).

### New lane report — Lane 8 (Path C training rounds) prep status, filed 07:55 IST (`results/lane8-prep-status.md`)
Verified each headline claim by recomputation this sweep:
- **Quota 24.23h remaining** — VERIFIED (my own live Kaggle check this sweep matches).
- **Notebook 23 cells** — VERIFIED (23 cells). Substance of the Path C claims VERIFIED with a numbering note: the dataset path `/kaggle/input/laya-v71-hardcore-data/` and `SHA_MANIFEST` are present in the notebook (3 `kaggle/input` occurrences; `SHA_MANIFEST` in code cells idx 1–2) — but under 1-based counting they sit in cells 2–3, not cells 1–2 as the report says. The lane appears to have counted 0-based. Content verified; numbering off by one. NOT a discrepancy in substance.
- **`kernel-metadata.json`** — VERIFIED: id `knnivedhbhat/laya-v71-hardcore-train`, `dataset_sources` `["knnivedhbhat/laya-v71-hardcore-data"]`, GPU on, private.
- **Old train/dev split 3,240/617** — VERIFIED (`train.jsonl` 3,240 lines, `dev.jsonl` 617 lines; sum 3,857 = merged_post_f4).
- **Tier 1/2/3 id-disjointness** — VERIFIED EXACT: 0 overlaps between any pair of tiers, and 0 overlap of any tier id with `merged_post_f4.jsonl` (3,857 ids). Counts re-verified: 4,200 / 2,230 / 150.
- **Tier 3 ids `LAYA8-FXK-*`** — VERIFIED (all 150).
- **Tier 2 ids** — MINOR NOTE: report says ids `LAYA8-FXT-*`; actual split is 2,100 × `LAYA8-FXT-` + **130 × `LAYA8-FXP-`** (5.8%). Count and disjointness unaffected; the `FXP` sub-batch is unlabelled in any report so far. Not flagged as a discrepancy — recorded for the rebuild lane to confirm what `FXP` is.
- **Packager v4.4 fix** — VERIFIED: `docs/hardcore/package_kernel.py` line 40 now includes v4.4 in FILES (comment attributes it to Lane 8). `py_compile` state consistent (fresh .pyc 02:24:10 UTC).
- **Dataset dir stale** — VERIFIED in substance: `notebooks/hardcore-data/` manifest dated 2026-11-29 20:34 UTC as claimed; recursive file count is **132**, vs the report's "130 files" (difference of 2; likely manifest/metadata excluded from their count). Minor count note only, not a discrepancy.
- **Rebuild NOT done** — VERIFIED: `merged_post_10x.jsonl`, `train_10x.jsonl`, `dev_10x.jsonl`, `docs/hardcore/gap-hunt-10x/fix-rebuild-10x.md` ALL STILL MISSING. No rebuild/merge script in `scripts/` beyond `build_tier1_10x.py` / `verify_tier1_10x.py`.

### Other file activity this sweep
- `graph/laya-crpc-bns-section-decision-tree-v4.2.json` rewritten 02:24:29 UTC but `git diff` vs HEAD is EMPTY — content identical, file re-emitted (cause unknown; no lane has claimed a v4.2 change). Recorded, not flagged.
- `docs/10x_swarm_state/` sealed mentions are all 2026-11-27 recall-swarm files (guardrail statements / refusal rules, e.g. "no sealed file was opened", "exporter NEVER reads `test-bank/sealed/*.json`") — NOT use. No flag.
- No other new reports from the 10 fresh lanes yet at sweep time (only Lane 8's prep status + this log).

### Sealed-path watch
- No new sealed reference. No sealed-path use. No flag.

### Re-training / split-identity watch
- No new train/dev split appeared. Nothing to hash-compare. Updated Tier 2 baseline hash above (`b69fd713…`).

### Discrepancies
- **NONE material this sweep.** Two minor notes only (Tier 2 `FXP` 130 ids; dataset-dir file count 132 vs 130 claimed; notebook cell numbering off by one under 1-based counting). No unreproducible headline claim. No Kaggle status change. No sealed-path flag.

### Next sweep
- Due ~08:16 IST. Watch for: fix-p4.md landing (then verify Tier 2/3 counts — including the 130 `FXP` ids — against the new `b69fd713…` hash), rebuild outputs (`merged_post_10x.jsonl`, `train_10x`/`dev_10x`, fix-rebuild-10x.md + new oracle ceiling — re-run the oracle myself), dataset creation (needs user approval card), kernel status change, further reports from the 10 new lanes.

## Sweep 3 — 2026-11-30 08:16–08:20 IST

### Kaggle state (wrapper `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`)
- Quota: GPU used 5.77h, **remaining 24.23h / 30.00h**, refresh 2026-12-05T00:00:00Z. TPU 20.00h remaining. — NO CHANGE vs Sweep 2.
- `datasets list --mine`: only kannada-tts-v2/v3/v4/v5. **`laya-v71-hardcore-data` NOT created.** — NO CHANGE.
- `kernels status knnivedhbhat/laya-v71-hardcore-train`: **`KernelWorkerStatus.ERROR`** — NO CHANGE (lastRunTime 2026-11-29 19:50:23).
- `kernels list --mine`: 6 kernels, same as Sweep 2; no new kernel version.

### Tier hash check (baselines from Sweep 2)
- tier1 `4284e240…` UNCHANGED, 4,200 lines. tier2 `b69fd713…` UNCHANGED, 2,230 lines. tier3 `f4b85415…` UNCHANGED, 150 lines.

### STATUS CHANGE — fix-p4.md LANDED (02:29 UTC / 07:59 IST) + rebuild LANDED
- `docs/hardcore/gap-hunt-10x/fix-p4.md` (391 lines) filed. `fix-verify-p4.md` (Lane 7 continued) also filed.
- Rebuild outputs landed: `merged_post_10x.jsonl`, `train_10x.jsonl`, `dev_10x.jsonl`, `train_dev_split_10x_manifest.json`, `merge_10x_manifest.json`, `merge_10x_reid_map.json`, `scripts/merge_post_10x.py`, `scripts/build_10x_train_dev_split.py`.
- `fix-rebuild-10x.md` STILL ABSENT — the merge manifest is currently the only rebuild record. No new oracle ceiling filed anywhere (grep: no `ceiling` claim in fix-p4.md, the merge manifest, or the merge script).

### Fix-p4 verification — ALL headline numbers recomputed by me this sweep: VERIFIED
Recomputed directly from `tier2_10x.jsonl` / `tier3_kn_10x.jsonl` (facts use field `fact_key`, not `key`):
- Counts: T2 2,230 (STR 500 / EGT 300 / NEG 400 / ADV 500 / HMA 400 / P5 130 — by `scenario_family_id` prefix); T3 150. Languages T2 EN 930 / KN 650 / kn_roman 650; T3 KN 100 / kn_roman 50. Clusters T2: joint_property_stridhan 969, scope_negation_role 515, custody_welfare 268, divorce_stage 228, maintenance_enforcement 224, residence_lockout 26 (sum 2,230). Empty-GT T2 655, T3 0.
- Facts: T2 6,251 / T3 801 — matches the filed ingest counters exactly.
- Invariants: `in_scope` +100/−255; `joint_property_claim` +326/−0; `family_court_established` +40/−60 (denied EN 24 / KN 18 / kn_roman 18); `demand_made` +469/−195/?50; `divorce_asked` +74/−156; `violence` +50/−50/?12; `proceeding_pending_hma` +240/−250; `being_filed` +100/−100; `succession_share` +59; `succession_will_validity` +96/−55; structural-conflicting records 100 (55 will-validity + 45 demand_made, all same-person P1); `pair_group` 300 records; generator versions T2 plain 1,561 / flagged 669, T3 100 / 50; distinct expected sections T2 15 (exact filed list), T3 9; `sma-23` expected 30; `hma-27` expected 200 (H1+H3 only).
- T3 shapes by expected sections: 51 / 50 / 49; polarity +752/−49/?0 — all as filed.
- **Two fix-verify-p4.md corrections CONFIRMED by my own recomputation:** (1) JPC EGT split is E1 13 / E2 13, all EN — fix-p4's "20/6" is wrong; (2) N2 untagged pairs differ in 3 facts for EN (20 pairs) but only 2 facts for KN/RM (30 pairs) — fix-p4's "three facts" reason is EN-only. Totals unaffected; the records verify as built.
- fix-verify-p4.md's remaining sections (refs gate re-run 0 shared 8-grams / max cosine 0.76; failing-test replication 15 rows; P5.6 keys 150/45; P5.3 already-applied note) are that lane's independent verification — I did not re-run those sub-checks this sweep; the headline totals they rest on match my recomputation above. Exclusion list noted: Tier 3 (150) stays out of training (pending native-speaker check); 50 N2 pairs are contrasts, not minimal pairs; P5.3 spec superseded; 669+50 stridhan-flagged records carry the undecided Q-STR/Q-F5E2 dependency.

### Merge verification — re-run DURING this sweep; both versions verified
- My sweep straddled a merge re-run: at 08:16 the file was the FIRST merge (9,932 lines, sha `d4c0dd9b…`, tier2 1,875 = 2,230 − 200 held hma27 − 155 held succession); at 08:17:44 the file had been rewritten (02:47:20 UTC) to **10,087 lines, sha `68414b37…`**, and the manifest rewritten to match (02:47:22 UTC). The re-run added the 155 succession records as "verified train as-is".
- **New merged file (10,087) re-verified against the new manifest — ALL MATCH:** per-source 3,857 + 4,200 + 2,030 = 10,087; tier2 ids present 2,030; held hma27 ids 0; tier3 ids 0; succession records 155; languages en 3,755 / kn 3,291 / kn_roman 3,041 (sum 10,087); empty expected 970; hma-27 expected 0; top-level `in_scope` true 10,012 / false 75; unique ids 10,087. Manifest input SHAs match my Sweep 2 baselines (tier1 `4284e240…`, tier2 `b69fd713…`, tier3 `f4b85415…`).
- **STALE — train/dev split:** `train_10x.jsonl` (9,330) + `dev_10x.jsonl` (602) = 9,932 and the split manifest still cites input 9,932 / sha `d4c0dd9b…` (the superseded merge). The split MUST be re-run against the 10,087 merged file before any packaging. Not a lane error — the merge changed underneath the split — but it is the current blocking state for Lane 8's next steps.

### Other new-lane reports verified this sweep
- **KN expansion (Lane 5):** `kn_expansion_10x.jsonl` 750 records — VERIFIED: langs kn 375 / kn_roman 375, 750 unique ids, 2,266 bound facts (as filed), all 750 carry `kannada_check_needed` in `generator_version`. Verify JSON: n=750, schema_errors 0, by-family sums 750, by-cluster sums 750. NOTE: these 750 are NOT in `merged_post_10x.jsonl` (merge inputs are f4+tier1+tier2 only) and are pending-verification like Tier 3 — whether they join the merge is the rebuild lane's call, not yet decided in any filed report.
- **Backbone smoke (Lane 4):** dry-run JSON verified in substance — grouped split on Tier 1: 4,200 records, 30 groups (I verified Tier 1 has exactly 30 distinct `scenario_family_id`), loader 12 issues / 64 facts / 7 enums, 0 encode failures. No GPU score claimed anywhere (report states this explicitly). The "perfect 200/200 / macro-F1 0.875" figures are dummy baselines with the small-slice quirk explained, not model scores. No discrepancy.
- **Calibration (Lane 3):** headline is a diagnosis (Run #1 thresholds were in-sample, not OOF) + new OOF fold builder and verifier scripts. The OOF fold files themselves do NOT exist yet in the tree (`data/synthetic_v8/oof_folds/` absent) — the report files the procedure/expected fold sizes (647–649), not a completed run. I did NOT independently re-derive the in-sample diagnosis this sweep (it rests on Run #1 artifacts under `~/workspace/kaggle-output-v1/`); recorded as carried from Lane 3, not monitor-verified.
- **Loader audit (Lane 2):** check 4 (packaged trees STALE — blocker for any Kaggle push) CONFIRMED by me: packaged classifier `FACTS=28 / ISSUES=11` vs working copy `64 / 12`; both packaged graph dirs hold only v4.2+v4.3 (no v4.4); Tier 1/2/3 absent from both packaged trees. Re-package + regenerate manifest required before any push — Lane 8's plan already says this; the audit confirms the packaged state is pre-fix-lane.
- **fix-verify.md (Lane 7, P0–P3):** read this sweep. Its P0-3 UNVERIFIED (52.76% not re-runnable in the current copy — temporal artefact) and P2-3 CORRECTED (48/195 registry keys carry a producer, not all) are recorded as that lane's findings, not re-derived by me. P1-6 is addressed separately below (DISCREPANCY).

### DISCREPANCY — Lane 7 fix-verify.md P1-6 correction does NOT reproduce
- Lane 7 filed (fix-verify.md §2, P1-6): "a fresh F4 re-run from the current copy gives bnss-144 adds **155, not 298**", attributing the change to P2's FACTS expansion (28→64) altering the runner's harness encoding. Corrected value stated: 155.
- **My fresh re-run this sweep contradicts it.** I ran `python3 docs/hardcore/oracle/run_corpus_oracle_v43.py --input data/synthetic_v8/merged_post_f4.jsonl --out /tmp/monitor-sweep3-oracle-rerun.json`: n=3,857, exact=**2,277**, agreement 0.5904, per-language 535/937/805, **bnss-144 adds = 298**. Full diff vs filed `corpus_oracle_v44_post_p1.json`: adds identical, drops identical, mismatch id set identical (1,580), per-language identical, agreement identical. The filed 298 reproduces exactly on the current copy.
- The exact count 2,277 (59.04% ceiling) is unaffected either way — both Lane 7 and I agree on it. But the 155 figure is not reproduced by my re-run, and Lane 7's report cites no output artifact for it, so I cannot identify what produced 155 (different runner/input, transient mid-edit state, or error). **Standing position: bnss-144 adds = 298 as filed; do not quote 155.** Flagged to the coordinator — Lane 7 should either produce the 155-generating artifact/command or withdraw P1-6.

### Sealed-path watch
- All sealed mentions in the new files are guardrail statements ("No sealed text opened", "never takes a sealed path", "Sealed check not run"). No sealed-path use. No flag. (`human-300-design.md` and `legal-briefs-10x.md` also landed; design/brief docs, no numeric training claims to verify this sweep.)

### Re-training / split-identity watch
- New split `train_10x`/`dev_10x` (9,330/602) appeared but is the OLD merge's split (see STALE note above) — it is not a re-train on identical data; it is an outdated split of a superseded merge. Hash-compare baseline for the CURRENT merged file: sha `68414b37…` (10,087 lines). When the split is re-run, verify the new train/dev SHAs against this merged hash, not `d4c0dd9b…`.

### Discrepancies
- **ONE (above): Lane 7 P1-6 "bnss-144 adds 155" not reproduced — my re-run gives 298, matching the filed artifact exactly.**
- No other unreproducible claim this sweep. No Kaggle status change. No sealed-path flag.

### Next sweep
- Due ~08:40 IST. Watch for: split re-run against the 10,087 merge (verify new train/dev SHAs + disjointness); fix-rebuild-10x.md landing (then check for a new oracle ceiling and re-run the oracle on the 10,087 merge myself); Lane 7's response on P1-6 (155 artifact or withdrawal); kn-expansion merge decision; dataset creation (needs user approval card); kernel status change.

## Sweep 4 — 2026-11-30 08:38–08:42 IST

### Kaggle state (wrapper `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`)
- Quota: GPU used 5.77h, **remaining 24.23h / 30.00h**, refresh 2026-12-05T00:00:00Z. TPU 20.00h remaining. — NO CHANGE vs Sweep 3.
- `datasets list --mine`: only kannada-tts-v2/v3/v4/v5. **`laya-v71-hardcore-data` NOT created.** — NO CHANGE.
- `kernels status knnivedhbhat/laya-v71-hardcore-train`: **`KernelWorkerStatus.ERROR`** — NO CHANGE (lastRunTime 2026-11-29 19:50:23).
- `kernels list --mine`: 6 kernels, same as Sweep 3; no new kernel version.

### Tier hash check (baselines from Sweeps 2–3)
- tier1 `4284e240…`, tier2 `b69fd713…`, tier3 `f4b85415…` — ALL UNCHANGED. Merged `68414b37…` (10,087) UNCHANGED since the Sweep 3 re-run.
- `kn_expansion_10x.jsonl` baseline hash recorded this sweep: `9e76befe315dd8e739851e577bc1f15cc75b410f511586628ebae84e958d17a1`, 750 lines.

### STATUS CHANGE — split RE-RUN (fixes Sweep 3 staleness) + fix-rebuild-10x.md LANDED
- `train_10x.jsonl` now **9,466** lines (sha `ab653a8f…`), `dev_10x.jsonl` **621** (sha `7dbe185d…`); split manifest re-pointed at input 10,087 / sha `68414b37…`.
- `docs/hardcore/gap-hunt-10x/fix-rebuild-10x.md` landed (02:56 UTC). `tier2_succession_held.jsonl` DELETED as reported (verified absent).

### New oracle ceiling — VERIFIED by my own re-run
- Filed: **5,914/10,087 = 58.63%** (old 2,277/3,857 = 59.04%), per-language EN 2,007/3,755, KN 2,032/3,291, kn_roman 1,875/3,041, mismatches 4,173.
- My re-run (`run_corpus_oracle_v43.py --input merged_post_10x.jsonl --out /tmp/monitor-sweep4-oracle-10x.json`): n=10,087, exact=**5,914**, agreement 0.5863, per-language identical, **adds identical, drops identical, mismatch id set identical (4,173)**. Ceiling VERIFIED exactly. bnss-144 adds on the new corpus: 672.
- HARNESS_FACTS pin present in the runner (lines 90, 102–103, 168; assert `tuple(FACTS[:28]) == HARNESS_FACTS`).

### DISCREPANCY RESOLVED — Sweep 3 P1-6 ("bnss-144 adds 155")
- fix-rebuild-10x.md §6 documents the mechanism (Lane 7 bisect): P2's FACTS expansion made the runner fill absent keys with the literal string `"unknown"`; `derive_dead_keys._str("issuing_forum")` treated it as a real forum, fabricating an `existing_orders` entry that engaged the double-recovery guard and dropped bnss-144 on exactly the 143 C3a records. The pin (28 v7.1 heads) was applied before the new-ceiling run, and the pinned re-run reproduces the filed v44 artifact exactly (bnss-144 adds back to 298). My Sweep 3 unpinned re-run also gave 298, so the 155 occurred under a transient state; the documented mechanism + pin + exact reproduction closes it. **Standing: bnss-144 adds = 298 on the old corpus. P1-6 closed, no longer flagged.**

### Split verification — ALL CHECKS RECOMPUTED: VERIFIED (1 prose typo)
- train/dev disjoint (0 shared ids), union == merged ids (10,087). Manifest SHAs match the files. Per-language train EN 3,540 / KN 3,086 / kn_roman 2,840; dev EN 215 / KN 205 / kn_roman 201 — all match the manifest and my recompute.
- Dev clusters: custody 184, residence 109, joint_property 104, maintenance 68, divorce 65, scope_negation 50, multi_issue 41, silence 0 — match. Dev families 88, train families 1,040 (sum 1,128 = manifest families; split units 1,120). Exact-text overlap 0. All six manifest checks True.
- P5 floors recomputed: `birth_cert_asked` 10 records (floor 10, exactly met), `in_scope` 30 (floor 25), `joint_property_claim` positive 27 (floor 25). A4D denied in dev: 0 (13 units train-only).
- **MINOR (prose typo):** fix-rebuild-10x.md §5's train per-language line reads "EN 3,540 / KN 3,104 / kn_roman 2,859" — those sum to 9,503, not 9,466. Manifest + my recompute agree on KN 3,086 / kn_roman 2,840. Dev line is correct. Manifest is the authority; report table only.

### Rebuild report — further numbers recomputed: VERIFIED (2 prose imprecisions)
- Merged P5 fact polarity: `birth_cert_asked` +15, `in_scope` +160/−255, `joint_property_claim` +126/−5 — exactly as filed.
- Conflicting counter 562: recomputed structurally on the merged file — 562 records (base MNT 5 + tier1 457 + tier2 FXP 100). Passes the ≥300 minimum as filed.
- Loader flat `in_scope` on merged (via `load_corpus_jsonl` + `derive_flat_facts_with_provenance`): unknown 9,607 / supported 150 / denied 330 — exactly as filed in §7 (330 = 255 bound negatives + 75 top-level-False).
- Tier 1 text sharing: 1,393/4,200 share a `question_text` (max multiplicity 23), 89 texts span >1 family, 30 distinct fact keys — all as filed.
- Tier 2: 569 families, singleton `SF-T2-ADV-A4P-003` — as filed. **MINOR (prose):** §1 says "569 families of size 5 (one singleton)" — only 363 of the 569 families are size 5; the total (569) and the singleton id are correct, the "of size 5" qualifier is not.
- Registry reconstruction (§10): 195 keys, alphabetical, no duplicates — verified. Producer fields: **51** (48 P2 + 3 FIX REGISTRY applied) — consistent with the filed account. The 10 FACTS keys missing from the registry are exactly the filed list. **MINOR (stale count in the report itself):** §10 says "147/195 registry entries have producer `None`" — that was the pre-fix count; after the 3 FIX REGISTRY applications it is 144/195. The 12 PRUNE-blocked / 7 KEEP+WIRE-deferred items are filed as coordinator decisions, not actions — not verified as actions (none taken).
- Full test suite re-run by me: **599 tests, OK** (12.976s) — matches the filed figure exactly.

### Lane 8 round-2 status — verified
- Cell 19 replacement: verified in the master notebook (0-based numbering as in Sweep 2). The single `--dump-predictions` in cell 19 is the per-fold dump (`oof-fold{k}/fold-preds.jsonl`); the old in-sample full-checkpoint dump is gone; the `hardcore-full/oof-preds.jsonl` path now carries the merged genuine-OOF output (merge step writes it; verify_oof/calibrate read it). Claim HOLDS. Cell 1 (idx 1) re-pointed to train_10x/dev_10x.
- Packager re-sync: **149 files in each packaged manifest; all 149 SHAs verified against disk in BOTH trees, 0 mismatches; the two manifests are identical.** train_10x `ab653a8f…`, dev_10x `7dbe185d…`, merged `68414b37…` all match disk. Old train/dev absent from the package; tier3 live absent; quarantined copy + held file present. Packaged vocab 12 issues / 64 FACTS in both trees; graphs include v4.4. **Loader-audit staleness (Sweep 3) is RESOLVED.**
- Smoke dry-run on the 10x corpus (`smoke_dry_run_cpu_10x.json`): 1,040 groups, 2,000 capped / 1,490 smoke dev, loader 9,466/621, 0 encode failures, Kaanoon loads 28 — matches the report. No GPU score exists (stated explicitly).
- Step 4 dataset create INTERRUPTED (exec restart mid-run, per the report) — substance confirmed by my sweep: dataset still does not exist. **MINOR (timestamp inconsistency):** the report is headed "~08:45 IST" with the step-4 attempt at "~08:50 IST", but the file's own mtime is 08:37:55 IST — the step-4 narrative is timestamped ~7–12 minutes in the future relative to when the file was written. The technical claim (no dataset) is independently confirmed by my Kaggle check; only the report's clock is off.
- New ceiling 58.63% carried in the report — verified above by my oracle re-run.

### Sealed-path watch
- No sealed-path use. fix-rebuild-10x.md §12 states `sealed_hash: not run` honestly (not claimed as passed). No flag.

### Re-training / split-identity watch
- The new train/dev split is a genuine re-split of the CURRENT merged file (input sha `68414b37…` in the manifest, SHAs match disk) — not a re-train on identical data. The superseded 9,330/602 split is gone from the working copy (train_10x/dev_10x overwritten). Current baselines: merged `68414b37…`, train `ab653a8f…`, dev `7dbe185d…`.

### Discrepancies
- **P1-6 RESOLVED (see above). No open discrepancy on the ceiling.**
- Minor prose-only notes this sweep (no number enters training wrong): (a) fix-rebuild §5 train per-language KN/kn_roman typo (3,104/2,859 vs correct 3,086/2,840); (b) "569 families of size 5" (only 363 are size 5); (c) registry "147/195 producer None" is now 144 after the 3 fixes; (d) Lane 8 round-2 report timestamps run ~7–12 min ahead of the file mtime.
- No Kaggle status change. No sealed-path flag.

### Next sweep
- Due ~09:02 IST. Watch for: dataset creation (Lane 8 step 4 retry — approval card expected; verify the dataset appears and its contents match the packaged manifest), kernel push → RUNNING, first training logs; OOF fold files appearing (`data/synthetic_v8/oof_folds/` — still absent); kn-expansion merge decision (750 records still outside the merge, pending-verification); any response on the open questions (Q-F5E2, PRUNE-vs-contract-tests, top-level-`in_scope: true` mapping).

## Sweep 5 — 2026-11-30 09:00–09:01 IST

### Kaggle state (wrapper `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`)
- Quota: GPU used 5.77h, **remaining 24.23h / 30.00h**, refresh 2026-12-05T00:00:00Z. TPU 20.00h remaining. — NO CHANGE vs Sweep 4.
- `datasets list --mine`: only kannada-tts-v2/v3/v4/v5. **`laya-v71-hardcore-data` NOT created.** — NO CHANGE (Lane 8's step-4 retry has not happened yet).
- `kernels status knnivedhbhat/laya-v71-hardcore-train`: **`KernelWorkerStatus.ERROR`** — NO CHANGE (lastRunTime 2026-11-29 19:50:23).
- `kernels list --mine`: 6 kernels, same as Sweep 4; no new kernel version.

### Hash check (all baselines from Sweeps 2–4)
- tier1 `4284e240…`, tier2 `b69fd713…`, tier3 `f4b85415…`, merged `68414b37…` (10,087), train_10x `ab653a8f…` (9,466), dev_10x `7dbe185d…` (621), kn_expansion `9e76befe…` (750) — ALL UNCHANGED.

### File activity
- Only one file changed since Sweep 4: `graph/laya-crpc-bns-section-decision-tree-v4.2.json`, rewritten 03:08:43 UTC (08:38:43 IST, during Sweep 4) with `git diff` EMPTY — content identical, file re-emitted again (same pattern as Sweep 2; cause unknown, no lane claims a v4.2 change). Recorded, not flagged.
- No new lane reports. No OOF fold files yet (`data/synthetic_v8/oof_folds/` still absent). No fix-rebuild follow-ups. No kn-expansion merge decision filed.

### Sealed-path watch
- No new sealed reference. No flag.

### Re-training / split-identity watch
- No new split or training output. Nothing to hash-compare.

### Discrepancies
- **NONE this sweep.** No unreproducible claim, no status change, no sealed-path flag. The pipeline is parked at: rebuild + split + packaging verified, dataset creation pending (Lane 8 step-4 retry awaits parent instruction).

### Next sweep
- Due ~09:21 IST. Watch for: dataset creation (retry — verify the dataset appears and its contents match the packaged manifest), kernel push → RUNNING, first training logs; OOF fold files appearing; kn-expansion merge decision; any response on the open questions (Q-F5E2, PRUNE-vs-contract-tests, top-level-`in_scope: true` mapping).

## Sweep 6 — 2026-11-30 09:21–09:22 IST

### Kaggle state (wrapper `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`)
- Quota: GPU used 5.77h, **remaining 24.23h / 30.00h**, refresh 2026-12-05T00:00:00Z. TPU 20.00h remaining. — NO CHANGE vs Sweep 5.
- `datasets list --mine`: only kannada-tts-v2/v3/v4/v5. **`laya-v71-hardcore-data` NOT created.** — NO CHANGE (Lane 8's step-4 retry has not happened yet).
- `kernels status knnivedhbhat/laya-v71-hardcore-train`: **`KernelWorkerStatus.ERROR`** — NO CHANGE (lastRunTime 2026-11-29 19:50:23).
- `kernels list --mine`: 6 kernels, same as Sweep 5; no new kernel version.

### Hash check (all baselines from Sweeps 2–5)
- tier1 `4284e240…`, tier2 `b69fd713…`, tier3 `f4b85415…`, merged `68414b37…` (10,087), train_10x `ab653a8f…` (9,466), dev_10x `7dbe185d…` (621), kn_expansion `9e76befe…` (750) — ALL UNCHANGED.

### File activity
- **NONE.** Zero files changed since Sweep 5 (find newer than 03:31 UTC returns nothing). No new lane reports. No OOF fold files yet (`data/synthetic_v8/oof_folds/` still absent). No kn-expansion merge decision filed.

### Sealed-path watch
- No new sealed reference. No flag.

### Re-training / split-identity watch
- No new split or training output. Nothing to hash-compare.

### Discrepancies
- **NONE this sweep.** Pipeline remains parked at: rebuild + split + packaging verified, dataset creation pending (Lane 8 step-4 retry awaits parent instruction).

### Next sweep
- Due ~09:42 IST. Watch for: dataset creation (retry — verify the dataset appears and its contents match the packaged manifest), kernel push → RUNNING, first training logs; OOF fold files appearing; kn-expansion merge decision; any response on the open questions (Q-F5E2, PRUNE-vs-contract-tests, top-level-`in_scope: true` mapping).

## Sweep 7 — 2026-11-30 09:41–09:42 IST

### Kaggle state (wrapper `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`)
- Quota: GPU used 5.77h, **remaining 24.23h / 30.00h**, refresh 2026-12-05T00:00:00Z. TPU 20.00h remaining. — NO CHANGE vs Sweep 6.
- `datasets list --mine`: only kannada-tts-v2/v3/v4/v5. **`laya-v71-hardcore-data` NOT created.** — NO CHANGE (Lane 8's step-4 retry has not happened yet).
- `kernels status knnivedhbhat/laya-v71-hardcore-train`: **`KernelWorkerStatus.ERROR`** — NO CHANGE (lastRunTime 2026-11-29 19:50:23).
- `kernels list --mine`: 6 kernels, same as Sweep 6; no new kernel version.

### Hash check (all baselines from Sweeps 2–6)
- tier1 `4284e240…`, tier2 `b69fd713…`, tier3 `f4b85415…`, merged `68414b37…` (10,087), train_10x `ab653a8f…` (9,466), dev_10x `7dbe185d…` (621), kn_expansion `9e76befe…` (750) — ALL UNCHANGED.

### File activity
- **NONE.** Zero files changed since Sweep 6. No new lane reports. No OOF fold files yet (`data/synthetic_v8/oof_folds/` still absent). No kn-expansion merge decision filed.

### Sealed-path watch
- No new sealed reference. No flag.

### Re-training / split-identity watch
- No new split or training output. Nothing to hash-compare.

### Discrepancies
- **NONE this sweep.** Second consecutive fully quiet sweep. Pipeline remains parked at: rebuild + split + packaging verified, dataset creation pending (Lane 8 step-4 retry awaits parent instruction).

### Next sweep
- Due ~10:02 IST. Watch for: dataset creation (retry — verify the dataset appears and its contents match the packaged manifest), kernel push → RUNNING, first training logs; OOF fold files appearing; kn-expansion merge decision; any response on the open questions (Q-F5E2, PRUNE-vs-contract-tests, top-level-`in_scope: true` mapping).

## Sweep 8 — 2026-11-30 10:01–10:02 IST

### Kaggle state (wrapper `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`)
- Quota: GPU used 5.77h, **remaining 24.23h / 30.00h**, refresh 2026-12-05T00:00:00Z. TPU 20.00h remaining. — NO CHANGE vs Sweep 7.
- `datasets list --mine`: only kannada-tts-v2/v3/v4/v5. **`laya-v71-hardcore-data` NOT created.** — NO CHANGE (Lane 8's step-4 retry has not happened yet).
- `kernels status knnivedhbhat/laya-v71-hardcore-train`: **`KernelWorkerStatus.ERROR`** — NO CHANGE (lastRunTime 2026-11-29 19:50:23).
- `kernels list --mine`: 6 kernels, same as Sweep 7; no new kernel version.

### Hash check (all baselines from Sweeps 2–7)
- tier1 `4284e240…`, tier2 `b69fd713…`, tier3 `f4b85415…`, merged `68414b37…` (10,087), train_10x `ab653a8f…` (9,466), dev_10x `7dbe185d…` (621), kn_expansion `9e76befe…` (750) — ALL UNCHANGED.

### File activity
- **Content: NONE.** Five files show new mtimes but `git diff` is EMPTY for all of them (byte-identical rewrites, same bulk-touch pattern as the v4.2 re-emissions): `docs/brutal-overnight-training-plan.md`, `docs/hardcore-finetune-plan.md`, `docs/post-training-diagnosis.md` (all 04:27:12 UTC), `docs/trained-checkpoints.md` (04:27:27 UTC), `graph/laya-crpc-bns-section-decision-tree-v4.2.json` (04:21:45 UTC). Spot-read of `trained-checkpoints.md` matches the known record (v7.1-classifier release, 180 assets, Run #1). No content change to verify; recorded, not flagged.
- No new lane reports. No OOF fold files yet (`data/synthetic_v8/oof_folds/` still absent). No kn-expansion merge decision filed.

### Sealed-path watch
- No new sealed reference. No flag.

### Re-training / split-identity watch
- No new split or training output. Nothing to hash-compare.

### Discrepancies
- **NONE this sweep.** Third consecutive fully quiet sweep on content. Pipeline remains parked at: rebuild + split + packaging verified, dataset creation pending (Lane 8 step-4 retry awaits parent instruction).

### Next sweep
- Due ~10:22 IST. Watch for: dataset creation (retry — verify the dataset appears and its contents match the packaged manifest), kernel push → RUNNING, first training logs; OOF fold files appearing; kn-expansion merge decision; any response on the open questions (Q-F5E2, PRUNE-vs-contract-tests, top-level-`in_scope: true` mapping).

## Sweep 9 — 2026-11-30 10:22–10:23 IST

### Kaggle state (wrapper `~/workspace/custom-connectors/custom.kaggle/bin/kaggle`)
- Quota: GPU used 5.77h, **remaining 24.23h / 30.00h**, refresh 2026-12-05T00:00:00Z. TPU 20.00h remaining. — NO CHANGE vs Sweep 8.
- `datasets list --mine`: only kannada-tts-v2/v3/v4/v5. **`laya-v71-hardcore-data` NOT created.** — NO CHANGE (Lane 8's step-4 retry has not happened yet).
- `kernels status knnivedhbhat/laya-v71-hardcore-train`: **`KernelWorkerStatus.ERROR`** — NO CHANGE (lastRunTime 2026-11-29 19:50:23).
- `kernels list --mine`: 6 kernels, same as Sweep 8; no new kernel version.

### Hash check (all baselines from Sweeps 2–8)
- tier1 `4284e240…`, tier2 `b69fd713…`, tier3 `f4b85415…`, merged `68414b37…` (10,087), train_10x `ab653a8f…` (9,466), dev_10x `7dbe185d…` (621), kn_expansion `9e76befe…` (750) — ALL UNCHANGED.

### File activity
- **NONE.** Zero files changed since Sweep 8. No new lane reports. No OOF fold files yet (`data/synthetic_v8/oof_folds/` still absent). No kn-expansion merge decision filed.

### Sealed-path watch
- No new sealed reference. No flag.

### Re-training / split-identity watch
- No new split or training output. Nothing to hash-compare.

### Discrepancies
- **NONE this sweep.** Fourth consecutive fully quiet sweep on content. Pipeline remains parked at: rebuild + split + packaging verified, dataset creation pending (Lane 8 step-4 retry awaits parent instruction).

### Next sweep
- Due ~10:43 IST. Watch for: dataset creation (retry — verify the dataset appears and its contents match the packaged manifest), kernel push → RUNNING, first training logs; OOF fold files appearing; kn-expansion merge decision; any response on the open questions (Q-F5E2, PRUNE-vs-contract-tests, top-level-`in_scope: true` mapping).

# Hardcore fine-tune — Phase 1 merge report (coordinator)

Date: 2026-11-29 ~22:30 IST. Working copy: `~/workspace/laya-v71-work`, branch `graph-10x`.
All 10 lanes complete and individually verified by the coordinator. This is the MERGE verdict.

## Verdict: PHASE 1 GATES FAIL — DO NOT PUSH TRAINING

The schema, loader, smoke grouping, oracle-19 reproduction, notebook and runbook are done and verified.
The corpus is BUILT (4,805 records) but NOT ACCEPTED: ingest accepts 45/4,805, the graph oracle
agrees with corpus labels on only 30% of records, and 3 records leak 8-grams into the 16-Q
regression set. No `train.jsonl`/`dev.jsonl` were created from this corpus and no kernel was pushed.

## What PASSES (coordinator re-ran each of these, not lane claims alone)

| Gate | Result | Evidence |
|---|---|---|
| Schema validates | PASS | `schema_v8.json` parses; `validate_sample.py` ALL CHECKS PASSED; 0 schema errors on all 4,805 corpus records (fresh jsonschema run) |
| Loader `--check-data-only` | PASS | 5/5 unit tests; exit 0 on v8 fixture (3/3) and on merged corpus: train=4,805 facts=14,922 bound=14,922 (4,000 with proceeding); v7.1 regression 7,500/500 |
| Smoke grouping | PASS | v8 fixture dev 12 (2 families), v7.1 dev 1,137; old-code bug (dev=whole corpus) reproduced |
| Oracle-19 reproduction | PASS | 11/19 v3_bundled (matches Lane 4 exactly); 10/19 statutory_primary (worse) |
| Spans | PASS | 14,597/14,597 exact, 0 failed (ingest mechanical check) |
| Backbone/VRAM prep | PASS | 3 backbones MIT/Apache-2.0/MIT; `vram_smoke_v8.py` py_compile OK, clean no-GPU exit |
| Kernel notebook + runbook | PASS | 23 cells, 17 code cells ast.parse OK; metadata parses (new slug, GPU+internet, private) |
| Kaggle quota | PASS | GPU 24.24h remaining / 30h week, refresh 2026-12-05 UTC (`kaggle quota`, re-run by coordinator) |
| No sealed material | PASS | No lane opened test-bank/sealed; ingest sealed-hash check NOT RUN (no index supplied) |

## What FAILS (numbers from `data/synthetic_v8/ingest_merged/split_audit.json`, run by coordinator on the merged 4,805-record corpus)

### F1. Dual-verifier round-trip rejects 99% of the corpus (accepted 45 / 4,805)
- Verifier A: 198/4,805 pass. Verifier B: 271/4,805 pass. Both must match 100% to accept.
- Diagnosis (sampled by coordinator, records LAYA8-MNT-0001/0002/0003): the failures are
  VERIFIER-SIDE, not label errors. MNT-0001 text says "He has never hit me" (gold: violence=denied);
  verifier A reads "our last big fight" as violence=supported and misses the explicit denial.
  MNT-0002 text says "He hit me last week and I needed stitches" (gold: violence=positive);
  verifier B misses it entirely. The deterministic verifiers' negation handling and anchor
  coverage (140 anchors, 27 keys) cannot validate this corpus. The corpus labels are NOT proven
  wrong by this — but they are also NOT independently verified. The gate as designed needs the
  LLM verifiers (Qwen2.5-32B / Mistral-Small-24B per the 70% plan), which this swarm did not have,
  or a major deterministic-verifier fix for negation + anchor coverage.
- Rejection breakdown: verifier_a 4,607 records, verifier_b 4,534, refs/referential 125,
  role_swap 130, duplicate (near-dup, trigram ≥0.55) 100. (One record can carry several reasons.)

### F2. Graph oracle agrees with corpus labels on only 30% (1,434 / 4,805)
- Oracle mismatches: 3,371. This is PG-2 at corpus scale, not the 8/19 worked examples.
- Graph ADDS (top): pwdva-20 ×963, hmga-1956-s6 ×853, pwdva-18 ×504, bnss-144 ×419,
  bns-316 ×340, pwdva-19 ×269, pwdva-22 ×250, pwdva-17 ×245.
- Graph DROPS (top): hma-27 ×355 (the graph emits hma-27 in ZERO of the 355 records that
  expect it), pwdva-20 ×190, gwa-1890 ×110, pwdva-17 ×96, hma-10 ×85, bnss-144-3 ×74,
  bnss-146 ×69, pwdva-18 ×65, bnss-144 ×65, hma-13 ×60.
- The EN stridhan→hma-27 cluster (290 records, OD-3) is inside this: the corpus expects hma-27
  where the graph emits nothing, and expects bns-316 nowhere where the graph emits it 340 times.
  Per the plan, the A2 oracle must reproduce `expected_sections` or the mismatch is filed as a
  known ceiling with clusters named — it is now filed as a known ceiling (see below), but a
  70% ceiling means backtest-against-expected-sections cannot pass either. PG-2 branch (a)/(b)
  is still undecided (user/legal reviewer).

### F3. Refs 8-gram leakage: 3 records share 8-grams with the 16-Q regression set
- LAYA8-CUS-0001, LAYA8-CUS-0131, LAYA8-MNT-0011 overlap ground-truth-v2-hma27-A.json.
  (Also the worked-example hit RES2-0001 vs brutal B-075, found by Lane E.)
  Brutal bank: 0 overlap. Kaanoon: 0. Refs cosine: PASS (max 0.7525 < 0.8).
  Fix: reword or drop those 3 records before any training (16-Q is a regression gate).

### F4. §2.8 minimums: 2/17 pass, 8 NOT RUN — part measurement artifact, part real gap
- MEASUREMENT ARTIFACTS (ingest minimums module was written for the Lane 2 shape and
  mis-measures the canonical shape — coordinator measured the true values directly):
  records ≥2 proceedings: ingest 0 vs ACTUAL 200; multi-issue pct: ingest 0.0 vs ACTUAL 54.5%
  (2,620 records with ≥2 expected sections); denied fact labels: ingest 10 vs ACTUAL 1,680
  negative-polarity facts; 8 minimums NOT RUN (no cluster/modality fields in the canonical
  shape — records carry no cluster label, so per-cluster minimums cannot be computed from
  the files; per-cluster counts in the manifests are lane-reported, not independently verified).
- REAL GAPS: conflicting labels 0 by ingest count / 5 strict by coordinator count (DEC-6, §2.8
  minimum 300 NOT MET); minimal pairs 2 by ingest count — records carry NO `pair_group`
  field, so the lanes' claimed pairs (EN 100, KN 246, Kanglish 212 = 558) are unverifiable
  from the corpus files; empty-expected 34 by ingest / 120 by coordinator count (definition
  differs); role-swap fails 130 ("no binding signal" — mostly single-claimant records where
  swapping roles changes nothing; test limitation as much as label issue); referential fails 125.

### F5. Corpus is inconsistent across languages on stridhan (OD-3)
- EN teaches stridhan-return → hma-27 (290 records, bns-316 excluded). KN/Kanglish route
  hma-27 ONLY via `joint_property_division` and stridhan to bns-316. Same question shape,
  opposite labels by language. The oracle must be measured per language, not just overall.

## Known ceiling filed (per plan §4.3 — mismatch filed, not silently fixed)
On the merged v8 corpus as it stands, with GOLD facts, the frozen graph reproduces the corpus's
`expected_sections` on 30% of records (1,434/4,805). Even a perfect classifier cannot score above
that ceiling on backtest-against-expected-sections. The ceiling is set by the graph, not the
classifier. Clusters named: maintenance (pwdva-20 over-emission ×963), custody (hmga-1956-s6
×853), residence/DV (pwdva-18/19/17/22 over-emission), hma-27 (dropped ×355), bnss-144/146
and gwa-1890 drops. No labels were changed to match the graph (no circular relabelling).

## Fixes required before training (in order)
1. **Verifier (owner: coordinator/next swarm):** LLM verifiers (Qwen2.5-32B + Mistral-Small-24B)
   per the 70% plan, OR a deterministic-verifier fix for negation + anchor coverage proven on
   the MNT-0001/0002/0003 class. Until a verifier passes a held-out sample of the corpus, the
   dual-verifier gate cannot pass and corpus labels stay unverified.
2. **PG-2 decision (owner: USER / legal reviewer — OD-3):** branch (a) change the graph vs
   branch (b) change the labels, per cluster, on the corpus-scale evidence above. Without it,
   the 30% oracle ceiling stands and no backtest gate can pass.
3. **Leakage (owner: corpus lanes):** reword or drop LAYA8-CUS-0001, LAYA8-CUS-0131,
   LAYA8-MNT-0011 (16-Q 8-gram overlap) + RES2-0001 (worked example vs brutal B-075).
4. **Ingest minimums (owner: coordinator):** fix the minimums module for the canonical shape
   (proceedings/multi-issue/denied counting; cluster attribution via bundle ids or a cluster
   field); mark minimal pairs on records (`pair_group`) so the 558 claimed pairs are verifiable.
5. **Role-swap/referential (owner: corpus lanes):** diagnose the 130 role-swap and 125
   referential failures; fix the records or the checks, with reasons filed.
6. **Then:** re-run ingest on the fixed corpus; re-run the corpus oracle; only then create
   `train.jsonl`/`dev.jsonl` (grouped by `scenario_family_id`, ~600 dev per DEC-2) and push
   the kernel per the runbook.

## Decisions filed during the swarm (docs/hardcore/decisions.md)
- DEC-1: View B formally deferred (View A alone is the Run #1 signal).
- DEC-2: PG-3 — frozen 500 is sanity-only; group-disjoint dev is the selection set; OOF calibration.
- DEC-3: Canonical v8 shape = Lane A schema; Lane 2 spellings are tolerated aliases only.
- DEC-4: F7/F8 generation deferred for Run #1 (3 PRODUCER_MISSING keys; fallback form).
- DEC-5: `separation_asked` → `judicial_separation_only`; `nullity_asked` PRODUCER_MISSING + deferred; worked examples Lane 2-shaped, reference-only.
- DEC-6: No `conflicting` polarity value; structural encoding; ≥300 minimum NOT MET (known gap).

## Corrections from Lane J independent verification (2026-11-29 ~22:40 IST — all re-verified by coordinator)

Lane J reproduced the verdict and found material errors in this report. All four are confirmed
by the coordinator's own re-runs and are corrected here; none rescues the FAIL.

1. **F3 leakage UNDERSTATED.** The ingest refs 8-gram check runs on the 45 *accepted* records
   only. Full-corpus re-check with ingest's exact tokenizer (`tokenize`/`ngrams`/`load_refs`):
   **227 records share 8-grams with 16-Q (not 3) and 65 with Brutal (not 0)**; Kaanoon 0
   confirmed. The colliding strings are generator template sentences ("going on in the family
   court i want" ×100, "i want my daughter to stay with me" ×78, "i want my daughter to live
   with me" ×30). Fix is TEMPLATE REWORDING, not dropping 3 records. The 3 named ids
   (LAYA8-CUS-0001, LAYA8-CUS-0131, LAYA8-MNT-0011) are genuinely among the sharers (1 gram each).
2. **F4 minimums measured on the wrong denominator.** `check_minimums(accepted)` runs on the
   45 accepted records. Direct corpus measurements (coordinator): ≥2 proceedings 200 (passes
   ≥150), multi-issue 54.5% (passes ≥40%), negative facts 1,680 (passes ≥800), language shares
   35.1/35.0/30.0 (on target). The gate STILL fails on real gaps: strict conflicting 5 vs 300,
   in-scope empty-expected 120 vs 150, minimal pairs unverifiable (0 `pair_group` fields),
   8 cluster minimums not run.
3. **OD-3 numbers were EN-only.** Corpus-wide: hma-27 expected in 617 records (not 355),
   bns-316 in 414 (not 85). Stridhan subset (320 records): hma-27 anywhere 290, exactly
   `['hma-27']` 135 (the merge report's "290 have expected == ['hma-27']" was wrong as stated),
   `stridhan_return` applies:false 50 (not corpus-wide 115 — that count is corpus-wide).
   Substantive cluster point stands.
4. **NEW DEFECT: 390 duplicate ids in merged.jsonl** (`LAYA8-RES-0001`…`0390` in both EN and
   KN, different texts); unique ids 4,415/4,805. Family ids do not collide, so grouped splitting
   is unaffected, but id-keyed audit joins are ambiguous. Needs re-id before training.
5. Minor: loader "train=4,805" is the corpus total (`--data` splits 4325/480);
   `oracle_results.json` still says corpus oracle NOT RUN (stale — the corpus oracle IS the
   ingest oracle comparison: agrees 1,434 / disagrees 3,371); Lane E's "Minimums: 1/25 pass"
   line is stale (audit: 2 pass / 15 fail / 8 not-run of 25).

## Files produced (all in ~/workspace/laya-v71-work, uncommitted)
- Schema, loader + tests, smoke grouping, generator prompt + 1,050 bundles, worked examples,
  ingest + verifier prompts, EN/KN/Kanglish corpora (1,685 + 1,680 + 1,440 = 4,805),
  oracle table + fixture + results, backbone smoke plan + VRAM smoke, kernel notebook + runbook,
  merged corpus `data/synthetic_v8/merged.jsonl`, ingest audit `data/synthetic_v8/ingest_merged/split_audit.json`,
  this report, `docs/hardcore_swarm_state.md`, `docs/hardcore/decisions.md`.
- NOT produced: `train.jsonl`/`dev.jsonl` (blocked on F1–F4), kernel push (blocked), any accuracy
  number (nothing trained; nothing claimed).

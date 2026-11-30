# Fix Lane 4 (P3) — Data Tier 1 — report

- **Lane:** Fix Lane 4 (P3 — Data Tier 1), Laya 10x accuracy push ordered 2026-11-30 ~06:23 IST
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only)
- **Status:** BUILT — 4,200 records, all task bars pass. No `git commit`. No sealed text opened. No existing corpus/graph/loader/generator file modified.
- **Outputs:**
  - `data/synthetic_v8/tier1_10x.jsonl` (4,200 records, schema v8)
  - `docs/hardcore/gap-hunt-10x/fix-p3-tier1-manifest.md` (build manifest)
  - `docs/hardcore/gap-hunt-10x/fix-p3-verify.json` (full measured verification)
  - `docs/hardcore/gap-hunt-10x/fix-p3-flags.json` (record id → undecided-question flags)
  - `scripts/build_tier1_10x.py` (deterministic builder, seed 20261130)
  - `scripts/verify_tier1_10x.py` (verifier; counts everything from the built file)

## 1. Per-cluster built counts vs spec

All counts measured from the built file (`fix-p3-verify.json`), not from the plan.

| Cluster (Lane D §6) | Spec | Built | EN / KN / Kanglish |
|---|---|---|---|
| 1. Multi-issue composition (G3) | 900 | **900** | 350 / 300 / 250 |
| 2. Silence (G7) | 500 | **500** | 200 / 150 / 150 |
| 3. Residence triple (G4) | 800 | **800** | 300 / 250 / 250 |
| 4. Maintenance-pair minimal pairs (G5) | 700 | **700** | 280 / 210 / 210 |
| 5. Custody triple (G2) | 700 | **700** | 280 / 210 / 210 |
| 6. Divorce (G8) | 600 | **600** | 240 / 180 / 180 |
| **Total** | **4,200** | **4,200** | **1,650 / 1,300 / 1,250** |

### Shape detail (built file)

- **C1:** DMC 252 (spec 250), RMC 200, SMD 150, MRD 149 (150), CRS 149 (150) — ±2 is rounding in the per-language split, totals exact. Short 451 (all ≤25 words), long 449 (all 40–120 words). Incidental-mention 150: 75 proceeding-incidental + 75 third-party-mention (17 of the 75 had custody in the sampled issues and had it removed from `expected_sections`). Every issue in every record is labelled requested/incidental/denied through its bound facts (requested = positive ask fact; incidental = `proceeding_pending_hma`/`being_filed`/`decree` facts; denied = explicit negative fact).
- **C2:** residence 120, maintenance pair 120, custody 120, divorce 80, stridhan 60; all 500 ≤25 words (max 25). Short real phrasings, fresh one-liners (e.g. lockout, "how much money" shapes reworded — never copied from H4/H9).
- **C3:** lockout 201, thrown-out 201, protection-order ask 199, stay-without-divorce 199 (spec 200 each). 100 minimal pairs (50 lockout + 50 thrown-out), violence present/absent, **100/100 flip pwdva-18**. `lockout_is_threat_only` bound on 606 records (65 positive threat-only, 541 negative completed-lockout); `protection_asked` positive on 398 records. pwdva-17/18/19 are separate labels throughout, never a block.
- **C4:** 350 pairs — (a) asked-vs-mentioned 120, (b) DV-vs-no-DV 120, (c) interim-HMA-vs-fresh 55, interim-DV-vs-fresh 55. **350/350 pairs have different `expected_sections`.** bnss-144 and pwdva-20 are independent heads (never bundled): (a) flips bnss-144 via `maintenance_asked` (120 negatives bound); (b) flips pwdva-20 via `injury_medical_cost` + `dv_injury_comp_asked` (175+/175−); (c) flips hma-24-vs-bnss-144 and pwdva-20 via `pending_dv_proceeding`/`interim_asked`. 120 (a)-members have empty `expected_sections` (maintenance merely mentioned) — in-scope, facts non-empty.
- **C5:** age-stated 250 (under-5 125 / over-5 125), mentioned-not-requested 150, pending-HMA → hma-26 150, third-party claimants 100, in-law interference 50. `minor_child_under_five` bound on all 1,372 child records in the file (638 positive / 734 negative); `child_age_band` enum on 1,272 records (638 under_five / 634 five_or_over).
- **C6:** contested 150, mutual-consent 150, contemplated-not-asked 75, judicial-separation 25, pending-H14 100, alimony pairs 50. `proceeding_pending_hma`/`being_filed` bound explicitly on the pending records (see §4 for the `being_filed` gap).

## 2. Invariants — measured values (built file, ingest's own counters)

| Invariant | Bar | Measured | Pass |
|---|---|---|---|
| Multi-issue by DERIVED requested issues (≥2 requested) | ≥40% | **54.0%** (2,268 / 4,200) | ✅ |
| Denied derived issues | ≥500 | **2,389** | ✅ |
| Denied bound facts | (ingest bar 800) | **5,472** | ✅ |
| Conflicting fact states (structural: same key, ≥2 persons, supported + denied) | ≥300 | **446 records** | ✅ |
| Shared 8-grams vs 16-Q / Brutal / Kaanoon | 0 | **0** (436 ref questions checked) | ✅ |
| Shared 8-grams vs fixtures (ingest DEFAULT_REFS extras) | 0 | **0** | ✅ |
| Shared 8-grams vs Lane A/B seed questions (extra guard) | 0 | **0** | ✅ |
| Max TF cosine vs any ref question (ingest bar <0.80) | <0.80 | **0.7746** (LAYA8-TIM-0015 vs Brutal B-116) | ✅ |
| C1 short ≤25 words | 450 | **451 / 451** (max 25) | ✅ |
| C1 long 40–120 words | 450 | **449 / 449** (min 40, max 120) | ✅ |
| C2 ≤25 words | 500 | **500 / 500** (max 25) | ✅ |
| C3 minimal pairs flipping pwdva-18 | 100 | **100 / 100** | ✅ |
| C4 pairs with different expected sections | 350 | **350 / 350** | ✅ |

Method: invariants computed with `scripts/ingest_v8.py` itself (`normalize_record`, `derive_issues_from_facts`, `check_minimums`, `check_disjointness` with `DEFAULT_REFS`) plus an independent 8-gram checker that reports actual shared token tuples (used to fix the three colliding phrases found in the first build: an H1 money phrasing, an H4 house-name phrasing, and an H5 divorce phrasing — all reworded, none copied).

## 3. Refs check + ingest result

- **Refs check (ingest `check_disjointness`, full-corpus scope, 4,200 records):** `refs_8gram: status pass, shared_record_pairs 0`; per-ref-file overlap 0 for all 7 files (16-Q 16, Brutal 230, Kaanoon 28, 4 fixtures); `refs_cosine: status pass, max_cosine 0.7746 < 0.80`.
- **JSON Schema + cross-field validation** (jsonschema + `validate_sample.py` rules: spans exact, `expected_sections` == applies:true, ≤1 applies:false, person/proceeding refs resolve, fact keys in the 68-key enum): **0 errors on all 4,200 records.**
- **Loader validation** (`python3 scripts/train_v71_classifier.py --train-file data/synthetic_v8/tier1_10x.jsonl --val-file data/synthetic_v8/dev.jsonl --check-data-only`): **OK: train=4200 val=617, 0 malformed facts** (22,702 bound facts loaded).
- **Oracle diagnostic (not a gate):** F4 runner on this file gives 2,144/4,200 = 51.05% exact. This is expected and honest: Tier 1 labels deliberately encode distinctions the v4.4 graph cannot express yet — all 430 `proceeding_pending_hma`+ records mismatch (graph routes pending-HMA to hma-24/hma-26 and drops bnss-144/gwa-1890; my labels keep the bank's rule), top extras are hmga-1956-s6 +594 (bundled-companion over-emission vs my age gate), pwdva-18 +555 (lockout limb), pwdva-22 +261 (I label pwdva-20, never pwdva-22). The oracle ceiling on this file is not a training target; the data exists to teach the classifier these distinctions.

## 4. What could not be built / gaps and dependencies

- **`being_filed` bound 0 times.** No Tier 1 shape needs it; the definite-will-file shape is Tier 2 cluster 11. Not invented. (File as NEEDS-PRODUCER-COVERAGE for Tier 2: the key has a producer; it needs data.)
- **PC-5 (hma-13b) UNDECIDED — 405 records flagged, none decided.** Filed convention followed: mutual consent → hma-13b as a distinct label (the existing corpus convention; 102 hma-13b records in the post-F4 corpus, all `[hma-13b]` alone). Flagged in `fix-p3-flags.json`: `PC-5-hma-13b` 150 (mutual-consent records), `PC-5-divorce-only` 230 (contested 150 + C2 divorce 80), `PC-5-hma-25` 25 (alimony-pair A members). If Option B (collapse to hma-13) is later decided, exactly these 405 records need relabelling — the flags name them.
- **Q-STR / Q-F5E2 (stridhan routing): 317 records flagged.** All stridhan records route per the D1-A convention + bns-316 demand gate (`demand_made` positive on every bns-316 record); hma-27 in 0 records. If Q-STR goes the other way, these 317 need review.
- **Q-LOCKOUT-18: 522 records flagged.** Lockout-alone records label [pwdva-17, pwdva-19] (no pwdva-18 without violence/protection ask). If the call goes the other way, these flip to the triple.
- **Q-THREAT-LOCKOUT: 65 records flagged** (threat-only lockout, `lockout_is_threat_only` positive).
- **Q-PROTECTION-ASK-KEY: 97 records flagged** (protection ask without violence → [pwdva-18] alone).
- **Q-GWA-HMA26: 150 records flagged** (pending-HMA custody → both gwa-1890 and hma-26, corpus convention).
- **Q-CHILD-AGE-KEY residue: 86 records flagged** (pending-HMA custody with an under-5 child, labelled without hmga-1956-s6 per the corpus convention).
- **Q-PENDING-HMA-13: 155 records flagged** (100 C6 pending + 55 C4 c-hma A members; none lists bnss-144 alongside hma-13).
- **Kannada native-speaker check still open.** KN/Kanglish text was written from attested corpus frames (fragment banks in the builder, not EN-template translation), but no native speaker has reviewed it — same caveat as Tier 3.
- **Whole-corpus gates that this file alone does not pass (expected — they are merged-corpus gates, not Tier-1 bars):** `empty_expected_records` 120/150, `records_with_2plus_proceedings` 0/150, `third_party_or_quoted_records` 62/300, cluster bars for the v8 clusters other than multi_issue (my Lane D names map to v8 names except silence, which omits `cluster` — see manifest §2). The rebuild lane's merged corpus is where these are judged.

## 5. Guardrails kept

- No file under `test-bank/sealed/` opened (sealed check not run — no sealed hash index exists in this copy; the ingest refs check reports it as not run, never claimed as passed).
- No training on test material: Kaanoon-28, Brutal-230, 16-Q and Lane A/B questions used only as refs/seed; 0 shared 8-grams verified, and no A/B question text appears verbatim in any record.
- No hma-27 training or relabelling; no silent label changes; no new keys by registration alone (all bound keys are P2-produced heads/enums; `being_filed` left unbound rather than invented).
- No `git commit`; no modification to the graph, loader, generators, or existing corpus files (all five lane files are new and untracked).

# Fix Lane 4 (P3) — Data Tier 1 build manifest

- **Lane:** Fix Lane 4 (P3 — Data Tier 1), Laya 10x accuracy push, ordered 2026-11-30 ~06:23 IST
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only)
- **Output file:** `data/synthetic_v8/tier1_10x.jsonl` — **4,200 records**, schema v8, 18.6 MB
- **Builder:** `scripts/build_tier1_10x.py` (deterministic, seed 20261130; re-running it regenerates the file byte-for-byte apart from RNG-independent ordering — same seed, same file)
- **Verifier:** `scripts/verify_tier1_10x.py` → `docs/hardcore/gap-hunt-10x/fix-p3-verify.json`
- **Flag sidecar:** `docs/hardcore/gap-hunt-10x/fix-p3-flags.json` (record id → undecided-question flags; NOT in the training records — the schema forbids extra top-level fields)
- **Report:** `docs/hardcore/gap-hunt-10x/fix-p3.md`
- **Status:** BUILT, all task bars pass (see §4). No `git commit`. No existing corpus/graph/loader/generator file modified (all five lane files are new, untracked).

## 1. Per-cluster built counts vs spec (counted from the built file)

| Cluster (Lane D §6) | Spec | Built | EN / KN / Kanglish (spec → built) |
|---|---|---|---|
| 1. Multi-issue composition (G3) | 900 | **900** | 350/300/250 → 350/300/250 |
| 2. Silence (G7) | 500 | **500** | 200/150/150 → 200/150/150 |
| 3. Residence triple (G4) | 800 | **800** | 300/250/250 → 300/250/250 |
| 4. Maintenance-pair minimal pairs (G5) | 700 (350 pairs) | **700 (350 pairs)** | 280/210/210 → 280/210/210 |
| 5. Custody triple (G2) | 700 | **700** | 280/210/210 → 280/210/210 |
| 6. Divorce (G8) | 600 | **600** | 240/180/180 → 240/180/180 |
| **Total** | **4,200** | **4,200** | EN 1,650 / KN 1,300 / Kanglish 1,250 |

### Per-shape counts (built file)

- **C1** — DMC 252 (spec 250), RMC 200 (200), SMD 150 (150), MRD 149 (150), CRS 149 (150). Short (≤25 w) 451, long (40–120 w) 449. Incidental-mention records 150: 75 proceeding-incidental (`proceeding_pending_hma` positive → divorce incidental) + 75 third-party-mention (sister's wish in prose, claimant's custody denied); 17 of the 75 had custody in the sampled issues and had it removed from `expected_sections`.
- **C2** — residence 120, maintenance pair 120, custody 120, divorce 80, stridhan 60. All 500 ≤25 words (max 25).
- **C3** — lockout 201, thrown-out 201, protection-order ask 199, stay-without-divorce 199 (spec 200 each; ±1 rounding). 100 minimal pairs (50 lockout + 50 thrown-out), violence present/absent; **100/100 flip pwdva-18**. Threat-only lockout records 65 (`lockout_is_threat_only` positive).
- **C4** — (a) asked-vs-mentioned 120 pairs, (b) DV-vs-no-DV 120 pairs, (c) interim-HMA-vs-fresh 55 pairs, interim-DV-vs-fresh 55 pairs. **350/350 pairs have different `expected_sections`**; bnss-144 and pwdva-20 are independent heads throughout (never a bundled pair).
- **C5** — age-stated 250 (under-5 125 / over-5 125 by construction), mentioned-not-requested 150, pending-HMA → hma-26 150, third-party claimants 100, in-law interference 50.
- **C6** — contested 150, mutual-consent 150, contemplated-not-asked 75, judicial-separation 25, pending-H14 100, alimony pairs 50 (25 hma-25-vs-hma-24, 25 hma-24-vs-bnss-144).

### P2 key bindings (bound facts in the built file, positive / negative)

| Key | + | − | Notes |
|---|---|---|---|
| `lockout_is_threat_only` | 65 | 541 | threat-only shapes vs completed lockout |
| `protection_asked` | 398 | 0 | protection-ask shapes (C3) |
| `pending_dv_proceeding` | 55 | 55 | C4 (c-dv) pairs only |
| `maintenance_asked` | 2,229 | 120 | incl. 120 mentioned-not-asked negatives |
| `injury_medical_cost` | 175 | 175 | C4 (b) + (c-dv) pairs |
| `minor_child_under_five` | 638 | 734 | bound wherever a child is present |
| `child_age_band` (enum) | 638 under_five / 634 five_or_over | — | record `enums` |
| `proceeding_pending_hma` | 430 | 80 | C1 incidental, C4 (c-hma), C5 pending, C6 pending/alimony |
| `being_filed` | 0 | 0 | **not bound** — belongs to Tier 2 cluster 11, no Tier 1 shape needs it |
| `judicial_separation_requested` | 25 | 0 | C6 JS records (→ hma-10) |
| `mutual_consent` | 300 | 687 | 150 mutual-consent records × 2 bindings each (agreement + lived-apart segments) |
| `lump_sum_settlement` | 175 | 0 | mutual-consent 150 + alimony 25 |
| `interim_asked` | 209 | 135 | pending/interim shapes + fresh-ask negatives |
| `marriage_solemnized_under_hma` | 175 | 0 | C6 contested 150 + JS 25 |
| `governing_act` (enum) | 325 hma | — | C6 HMA records |
| `lived_apart_duration` (enum) | 175 ge_1_year | — | mutual-consent 150 + JS 25 |

## 2. Label conventions followed (and what they depend on)

- **v4.4 routing throughout:** bns-316 never expected when `demand_made` is denied (all 317 bns-316 records bind `demand_made` positive); hma-25 only with `lump_sum_settlement` positive (175 records); hma-10 only via `judicial_separation_only` + `divorce_asked` denied (25 records); `child_maintenance_only` + `money_fact` → bnss-144 (C5 anti-shapes).
- **Custody:** under-5 → + hmga-1956-s6 (454 records expect it); over-5 / third-party claimant → no hmga-1956-s6. Pending-HMA custody → [gwa-1890, hma-26, welfare-principle] (corpus convention, 150 records).
- **Residence:** lockout/thrown-out without violence or protection ask → [pwdva-17, pwdva-19]; with violence or a protection ask → + pwdva-18. Threat-only → [pwdva-17, pwdva-19] + `lockout_is_threat_only`.
- **Stridhan:** D1-A convention + bns-316 demand gate; **hma-27 appears in 0 records**.
- **Divorce:** mutual consent → hma-13b as a distinct label (existing corpus convention); pending-HMA records never list bnss-144 alongside hma-13.
- **Cluster field:** schema v8 restricts `cluster` to the 7 v8 names, so Tier 1 records carry the v8 mapping (multi_issue, residence_lockout, maintenance_enforcement, custody_welfare, divorce_stage); **silence records omit `cluster`** (no v8 name fits; it is not a required field). The Lane D cluster is always recoverable from `scenario_family_id` (`T1-SF-<lane-cluster>-<shape>`), which the verifier uses for per-cluster counts.
- **Record ids:** `LAYA8-TIM/TIS/TIR/TMP/TIC/TID-####` (schema pattern `^LAYA8-[A-Z]+-[0-9]{4}$`; prefixes verified collision-free against the existing corpus).

## 3. What was NOT built (and why)

- **`being_filed` bindings (0):** no Tier 1 shape needs the being-filed fact; the definite-will-file shape is Tier 2 cluster 11 (HMA 27/26 prerequisite). Flagged as a gap for the Tier 2 lane, not silently invented here.
- **pwdva-22 labels (0):** the graph adds pwdva-22 on 261 of my records (oracle diagnostic), but pwdva-22 is M6ii/quarantine territory — I label DV compensation as pwdva-20 only, per Lane D §6. Not decided here.
- **SMA / non-HMA personal-law records (0):** Tier 1 is HMA-only by spec; `governing_act` is bound `hma` on 325 divorce records. G9 records belong to a later tier.
- **hma-27 (0 records):** per guardrails (Q-STR/Q-F5E2 undecided).
- **Kannada native-speaker check:** KN/Kanglish text here is fragment-bank Kannada written from attested corpus frames (not EN-template translation), but no native-speaker review has been done — the C13 `kannada_check_needed` caveat still stands for all new Kannada text, same as Tier 3.

## 4. Verification summary (all measured from the built file)

See `fix-p3.md` §3 for the full table. Headlines: schema errors 0; loader `--check-data-only` OK (train 4,200 / val 617, 0 malformed facts); refs 8-gram 0 shared (16-Q / Brutal / Kaanoon / fixtures); cosine max 0.7746 < 0.80; Lane A/B 8-gram 0; multi-issue 54.0% by derived requested issues; denied issues 2,389; denied facts 5,472; structural conflicting records 446; C3 pairs flip 100/100; C4 pairs differ 350/350.

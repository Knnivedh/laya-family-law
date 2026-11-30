# Lane 2 — Loader + training-encode audit (independent re-derivation)

- **Lane:** Lane 2 (loader + training-encode audit), Laya 10x accuracy push
  (ordered 2026-11-30 ~06:23 IST, escalated ~07:49 IST to 10+ lanes)
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`,
  HEAD `a0a1ecb` (local only — no GitHub push possible)
- **Read first:** `docs/hardcore/gap-hunt-10x/fix-p0.md` (Fix Lane 1),
  `docs/hardcore/training-encode-derivation.md` (Fix Lane 1's encode answer),
  `docs/hardcore/gap-hunt-10x/lane-f.md` §2 (oracle reconciliation),
  `docs/hardcore/gap-hunt-10x/fix-p2.md` (49 new keys)
- **Status:** AUDIT COMPLETE. No file modified except this report.
  No `git commit`. No file under `test-bank/sealed/` opened at any point.
- **Method:** every claim below was re-derived from the primary source
  (code read + fresh runs on this VM), not copied from Fix Lane 1.
  Where Fix Lane 1's numbers are reproduced, the recomputation is shown;
  where they differ or have moved since, the difference is stated.

## 0. Verdicts (one line each)

| # | Check | Verdict |
|---|---|---|
| 1 | Polarity→state in the training encode path | **CONFIRMED — Fix Lane 1 correct.** Training never touches the broken ingest path; the loader maps polarity→state at two independent points. The bug does NOT affect training. |
| 2 | `--check-data-only` on current split + tier1 + tier2 | **PASS, exit 0 on all three.** 0 malformed facts, 0 unknown keys/values everywhere. |
| 3 | New P2 keys through the loader | **ALL 64 FACTS + ALL 7 ENUMS encode, 0 failures.** Named-6 keys encode in both polarities; `governing_act` (enum) encodes directly and via the solemnized-under derivation. |
| 4 | Packaged notebook/loader copies vs working copy | **FAIL — STALE. BLOCKER for any Kaggle push.** Both packaged trees (`notebooks/hardcore-kernel/`, `notebooks/hardcore-data/`) hold the 2026-11-29 pre-fix-lane code: 28 FACTS / 11 issues / 3 enums, the un-fixed `flatten_facts`, v4.3 graph, 28-key schema. The 10 fix-lane-touched files differ. The packaged SHA manifest is self-consistent (0 mismatches against itself) so the notebook's cell-2 SHA check would PASS — and then train the old code. Tier1/2/3 files are absent from both packaged trees. **Re-package + regenerate the manifest before any Kaggle push.** |

---

## 1. End-to-end trace: polarity→state (independent re-derivation)

### 1.1 The two polarity→state maps (the only ones that matter)

**Ingest map — `scripts/ingest_v8.py` L218–220:**

```python
CANONICAL_POLARITY = {"positive": ("supported", "asserted"),
                      "negative": ("denied", "denied"),
                      "uncertain": ("unknown", "asserted")}
```

**Loader map — `src/laya_v7_classifier.py` L698–714
(`_canonical_polarity_map`)**: reads ingest's `CANONICAL_POLARITY`
at runtime (first element of each pair) and falls back to the literal
`{"positive": "supported", "negative": "denied", "uncertain": "unknown"}`
(L625–630 `_POLARITY_TO_STATE_FALLBACK`). The lockstep test
`test_f6_polarity_map_is_ingests_map` asserts the two are equal, so
drift fails loudly. I verified the runtime import path works: the
loader's `_ingest_v8()` loads `scripts/ingest_v8.py` by path and the
recomputed flat distribution below matches ingest's map exactly.

### 1.2 Step-by-step path (v8 record → training targets)

```
canonical v8 record: facts = [{fact_key, polarity, ...}]  (NO `state`, NO `issues`, NO `enums`)
  │
  ├─ (A) scripts/train_v71_classifier.py::load_splits (L279-287)
  │      --train-file/--val-file → load_corpus_jsonl each file.
  │      No encode here; pure delegation.
  │
  ├─ (B) src/laya_v7_classifier.py::load_corpus_jsonl (L1051+)
  │      for each bound fact in the list form:
  │        └─ _normalise_bound_fact (L994-1049)
  │             └─ _bound_fact_state (L982-991):  ← POLARITY→STATE POINT 1
  │                  explicit valid `state` wins (_normalise_label, L982);
  │                  otherwise _canonical_polarity_map().get(polarity, "unknown").
  │                  A polarity-only fact therefore arrives here WITH a real state.
  │      flat dict:
  │        └─ derive_flat_facts_with_provenance (L865-981), called at L1191-1200
  │             with {"facts": facts_bound, "scenario", "proceedings", "people"}.
  │             It re-normalises each bound fact via _normalise_bound_fact
  │             (comment at L918-922: "Lane F6: normalise here too, so a RAW
  │             canonical record derives real states even when called directly").
  │             ← POLARITY→STATE POINT 2 (defence in depth; same map).
  │             Tie-break per key (Lane 2 §1.3): named-proceeding →
  │             most-recent-proceeding → no-proceeding → first (L938-968).
  │             P2 backstop (L969-981): `minor_child_under_five` derived
  │             from `people[].age_band` when no bound fact carries it.
  │      issues: canonical records carry none → derived from the (now
  │      polarity-mapped) bound facts via _derive_issues_from_facts (L744-756),
  │      which delegates to ingest's derive_issues_from_facts (L1243-1253).
  │      enums: derived from people via derive_enums_from_people (L757-821,
  │      OD-2 rule + P2 `child_age_band`); raw record enums win per head when
  │      valid; P2 `governing_act` derived from the two solemnized-under
  │      heads (L1254-1263); new enum heads default to "unknown" (L1305-1312
  │      — the old "other" fallback would KeyError at encode time, fixed P2).
  │
  ├─ (C) ClauseDataset.__getitem__ → encode_labels (L1361-1457)
  │      fact  = [FACT_STATE_INDEX[record["facts"][n]] for n in FACTS]   (L1410)
  │      issue = [ISSUE_INTENT_INDEX[record["issues"][n]] for n in ISSUES] (L1409)
  │      enums = {head: ENUM_INDEX[head][record["enums"][head]] for head in ENUMS} (L1412-1414)
  │      clause-local targets are span-anchored from the same flat values (L1425-1455).
  │      encode_labels reads ONLY the loader-normalised record — it never
  │      sees raw polarity, never calls ingest, never calls flatten_facts.
  │
  └─ (D) Notebook: notebooks/laya_v71_hardcore_train.ipynb
       Cells 7 (G0 gates), 13/14/16/18 (nested-curve training) shell out to
       `scripts/train_v71_classifier.py` only. I extracted every code cell
       and searched for load_corpus / derive_flat / encode / flatten:
       no notebook cell contains any inline encode — the only `facts`
       mention is a run-summary dict. The notebook has no encode path of
       its own to diverge. (Same 23 cells in the packaged kernel copy;
       the two notebook files are byte-identical — see §4.)
```

### 1.3 The broken path training does NOT use (for contrast)

`scripts/ingest_v8.py::flatten_facts` (L1119–1165) is the function Lane E
found broken: pre-fix it did `flat[f["fact_key"]] = f.get("state")` and
canonical facts carry no `state`. **Training never calls it.**
It is called only by the oracle path (`run_oracle_on_target`, L4270+,
which Fix Lane 1 repaired to normalise first — see §1.4) and by the
F4 oracle runner via `normalize_record` (L769–813, which maps
polarity→state at L807–808 via `CANONICAL_POLARITY`). The loader path
(§1.2) and the oracle path are two separate derivations that happen to
agree — see §1.5.

### 1.4 Fix Lane 1's oracle fix, re-verified (not just re-read)

- `flatten_facts` now maps polarity→state when `state` is absent
  (ingest L1136–1141); normalised records untouched.
- `run_oracle_on_target` normalises polarity-only records first
  (ingest L4270–4284).
- Recomputed on this VM: `flatten_facts` on raw LAYA8-MNT-0001 =
  `{'money_fact': 'supported', 'violence': 'denied'}`;
  `run_oracle_on_target(raw)` = `(['bnss-144'], 'ok')`, identical to
  the normalised call. Matches fix-p0.md §1 exactly.

### 1.5 Empirical recomputation (Fix Lane 1's §2 numbers, re-run here)

| Quantity | Fix Lane 1 filed | This lane recomputed | Match? |
|---|---|---|---|
| `load_corpus_jsonl(merged_post_f4.jsonl)` n_ok / n_bound_facts / derived_issues / derived_enums | 3,857 / 11,638 / 3,772 / 3,857 | **3,857 / 11,638 / 3,772 / 3,857** | ✅ exact |
| Flat-state distribution, 28 heads (107,996 values) | supported 9,660 / denied 1,513 / unknown 96,823 | — (see note) | ✅ explained |
| Flat-state distribution, **64 heads** (246,848 values) | n/a (pre-P2) | **supported 10,311 / denied 2,403 / unknown 234,134** | — |
| LAYA8-MNT-0001 loads as | money_fact supported, violence denied | **same** (bound: money_fact supported/positive, violence denied/negative) | ✅ exact |
| Loader flat vs ingest flatten, first 200 records, 28 heads | 5,595/5,600 = 99.91% | **5,595/5,600 = 99.9107%**, same 5 mismatches (LAYA8-MNT-0042/0044/0046/0048/0050, all `money_fact`, loader denied vs ingest supported) | ✅ exact, same ids |
| Loader flat vs ingest flatten, first 200, all 64 heads | n/a | **12,795/12,800 = 99.9609%**, same 5 mismatches only | ✅ |

Notes:
- The 28-head distribution was not re-run as a separate 28-head count
  because the loader now has 64 heads; the 64-head numbers reconcile
  exactly with Fix Lane 1's: supported +651 and denied +890 are precisely
  the P2 `minor_child_under_five` backstop counts on this corpus
  (651 supported / 890 denied, fix-p2.md §5.1). The remaining 36 new
  heads contribute only `unknown` on the old corpus (no bound data yet),
  which is why unknown grows by 36 × 3,857 = 138,852 minus the 1,541
  backstop fills: 96,823 + 138,852 − 1,541 = 234,134. ✅ Arithmetic closes.
- The 5 tie-break mismatches are the documented loader-vs-ingest
  rule difference (Lane 2 §1.3 named/most-recent/no-proceeding/first
  vs ingest last-per-key-wins), all on `money_fact`, all in the
  MNT-004x even-numbered series. Not a polarity bug: both sides agree
  the polarity maps to a real state; they disagree on *which* bound
  fact wins. (My first comparison script counted ingest's absent keys
  as `None` instead of `unknown` and produced a spurious ~all-mismatch
  table; corrected to `.get(k, 'unknown')` it reproduces 5,595/5,600
  exactly. The error was in my scratch script, not in either derivation.)

**Encode-path verdict: CONFIRMED. Fix Lane 1's answer stands —
training uses the loader's `derive_flat_facts_with_provenance`
derivation, which maps polarity→state, so the flatten_facts bug does
NOT affect training.** The only movement since Fix Lane 1 is P2
(64 heads, backstop, enum derivations), all of which flow through the
same polarity-mapped path (§3).

### 1.6 Stale documentation found (file, don't fix — auditor role)

1. **F4 oracle runner docstring still stale** —
   `docs/hardcore/oracle/run_corpus_oracle_v43.py` L14–20 still says
   "the Lane B loader (`_normalise_bound_fact`) reads a `state` field
   that canonical v8 records do not carry … so the loader flattens
   every v8 fact to `unknown`" and "This oracle deliberately does NOT
   use the loader derivation." False at current HEAD (Lane F6 +
   this audit). This is the doc fix Fix Lane 1 already filed as owed
   (training-encode-derivation.md §4) and it is **still not done**.
   Doc-only; no code change needed.
2. **`encode_labels` docstring stale** — `src/laya_v7_classifier.py`
   L1364–1366 still says `Returns {issue: [11], fact: [28], …}` and
   `clause_issue: [n_clauses, 11], clause_fact: [n_clauses, 28]`.
   Code is 12 issues / 64 facts (L1409–1410 use `len(ISSUES)` /
   `len(FACTS)` via the tuples). Doc-only.
3. **`derive_flat_facts_with_provenance` docstring stale** — L865+
   says "flat is `{fact_key: state}` over the 28 known fact heads".
   Now 64. Doc-only.
4. `run_oracle_on_target` line number moved: fix-p0.md cites L4230
   (pre-fix); it is now L4270 (P2 insertions above it shifted it).
   Cosmetic; the function is the same.

---

## 2. `--check-data-only` results (exit 0 required)

Command form (all three runs):
`python3 scripts/train_v71_classifier.py --train-file <FILE> --val-file data/synthetic_v8/dev.jsonl --check-data-only`

| Input (train file) | Exit | train n_ok | val n_ok | bound facts (train) | malformed | unknown fact/issue/enum |
|---|---|---|---|---|---|---|
| Current split `data/synthetic_v8/train.jsonl` | **0** | 3,240 | 617 | 9,718 | 0 | {} / {} / {} |
| Tier 1 `data/synthetic_v8/tier1_10x.jsonl` | **0** | 4,200 | 617 | 22,702 | 0 | {} / {} / {} |
| Tier 2 `data/synthetic_v8/tier2_10x.jsonl` | **0** | 2,230 | 617 | 6,251 | 0 | {} / {} / {} |

Full per-file lines (verbatim from the runs):
- Current split: `train: records=3240 facts=9718 bound_facts=9718
  bound_facts_with_proceeding=1282 sections=5889 section_context=6814
  (v8=3240 v7.1=0)`; `val: records=617 facts=1920 bound_facts=1920
  bound_facts_with_proceeding=179 sections=1127 section_context=1281
  (v8=617 v7.1=0)`; `OK: train=3240 val=617 (torch NOT needed for this mode).`
- Tier 1: `train: records=4200 facts=22702 bound_facts=22702
  bound_facts_with_proceeding=510 sections=9676 section_context=13163
  (v8=4200 v7.1=0)`; val same 617 as above; `OK: train=4200 val=617`.
- Tier 2: `train: records=2230 facts=6251 bound_facts=6251
  bound_facts_with_proceeding=240 sections=2753 section_context=3863
  (v8=2230 v7.1=0)`; val same 617 as above; `OK: train=2230 val=617`.

Derived counts (from the same reports):
- Current split: derived_issues 3,161/3,240 train, 611/617 val;
  derived_enums 3,240/3,240 train, 617/617 val.
- Tier 1: derived_issues 4,200/4,200; derived_enums 4,200/4,200;
  `judicial_separation` issue seen on 25 records.
- Tier 2: derived_issues 1,977/2,230; derived_enums 2,230/2,230;
  `judicial_separation` issue seen on 30 records.

New-key bound counts seen by the loader (`facts_seen`) in the tiers:
- Tier 1 (11 new keys present): `minor_child_under_five` 1,372,
  `maintenance_asked` 2,349, `lockout_is_threat_only` 606,
  `harm_physical` 517, `protection_asked` 398, `injury_medical_cost` 350,
  `pending_dv_proceeding` 110, `marriage_solemnized_under_hma` 175,
  `marriage_solemnized_under_sma` 150, `harm_verbal_emotional` 150,
  `judicial_separation_requested` 25.
- Tier 2 (9 new keys present): `maintenance_asked` 596,
  `succession_share` 59, `succession_will_validity` 151,
  `protection_asked` 140, `family_court_established` 100,
  `judicial_separation_requested` 30, `marriage_solemnized_under_sma` 30,
  `marriage_solemnized_under_hma` 30, `governing_act_confirmed` 30.
- Current split: **zero** new-key bound facts (old corpus, pre-P2) —
  the only P2 signal there is the `minor_child_under_five` backstop
  (651/890, §1.5).

Tier 3: `data/synthetic_v8/tier3_kn_10x.jsonl` (150 records, kn 100 /
kn_roman 50) was **not** run through `--check-data-only` — it is
quarantined pending native-speaker check, per the task. Noted, not
run. Its on-disk SHA matches the monitor file
(`f4b85415f193ff897488fce6649a959091f5fb02047f0dc9ef244d45f425b48c`).
Spot counts from a read-only scan (no loader run): 801 bound facts
over 12 distinct keys; `protection_asked` 100 positive,
`maintenance_asked` 50 positive.

Provenance gap (not a loader failure): **no builder script or fix
report for tier2/tier3 exists in the working copy.** `tier2_10x.jsonl`
and `tier3_kn_10x.jsonl` (both 2026-11-30 02:23 UTC, ids `LAYA8-FXT-*` /
`LAYA8-FXK-*`) are attributed by `results/monitor-10x-verification.md`
and `results/lane8-prep-status.md` to "Fix Lane 5 (Tier 2/3 + P5),
still running" with `docs/hardcore/gap-hunt-10x/fix-p4.md` not yet
filed. The tiers load cleanly (§2 above), but until fix-p4 lands
there is no filed build manifest, seed, or per-cluster spec to audit
them against. Flagged for the coordinator, not scored as a failure.

Observation (not a failure): tier2 binds `succession_share` (59) and
`succession_will_validity` (151). Fix-p2.md §7 says those two keys
have "0 bound in-scope examples by design — no graph route exists
(Lane 1 M1/M2), so they cannot be trained in-scope until the route
lands." Tier 2 binding them does not break the loader, but the
coordinator should confirm whether tier2's succession records are
in-scope (contradicting fix-p2's design statement) or out-of-scope
prose (in which case ingest would reject non-empty facts on them —
check before training).

---

## 3. P2 keys through the loader (per-key encode table)

Vocab now: **FACTS 64** (28 + 36 P2 heads), **ENUMS 7** (3 + 4 P2),
**ISSUES 12** (11 + `judicial_separation`). Schema:
`data/synthetic_v8/schema_v8.json` `fact_key` enum **28 → 68**
(64 heads + 4 typed date keys; verified by direct read of the enum
list). The 4 date keys, 3 derivations and 1 route-supplied key are
deliberately NOT classifier heads (fix-p2.md §0) — see §3.3.

### 3.1 Method

Synthetic record `/tmp/lane2_encode_all.jsonl` (not in the repo):
one record carrying **all 64 FACTS** as polarity-only bound facts
(positive/negative/uncertain cycled by index) plus **all 7 enums**
as a raw `enums` dict (`governing_act: sma`, `child_age_band:
under_five`, `lived_apart_duration: ge_1_year`, `issuing_statute:
bnss-144`, `claimant_sex: F`, `claimant_role: spouse`,
`modality_time: present`), run through `load_corpus_jsonl` +
`encode_labels`. Result: `n_ok=1`, `unknown_fact_keys={}`,
`unknown_enum_values={}`, `malformed_facts=0`, fact vector length 64,
issue vector length 12, **0 fact-encode mismatches**
(encoded int == `FACT_STATE_INDEX[flat state]` for all 64 heads).
Enum indices: claimant_sex F→0, claimant_role spouse→0,
modality_time present→0, governing_act sma→5,
child_age_band under_five→0, lived_apart_duration ge_1_year→1,
issuing_statute bnss-144→0 — all inside their declared domains.

### 3.2 Named keys (from the task) — focused probes

Each row is a separate synthetic record through the same
load + encode path. `FACT_STATE_INDEX`: supported=0, denied=1,
unknown=2, conflicting=3.

| Key | Kind | positive polarity → flat → encoded | negative polarity → flat → encoded | Verdict |
|---|---|---|---|---|
| `minor_child_under_five` | fact head | supported → 0 | denied → 1 | ✅ encodes |
| `governing_act` | **enum head** (not a fact) | raw enum `sma` → 5; `hma` via heads → see §3.4 | n/a (enum) | ✅ encodes |
| `lockout_is_threat_only` | fact head | supported → 0 | denied → 1 | ✅ encodes |
| `protection_asked` | fact head | supported → 0 | denied → 1 | ✅ encodes |
| `maintenance_asked` | fact head | supported → 0 | denied → 1 | ✅ encodes |
| `judicial_separation_requested` | fact head | supported → 0 | denied → 1 | ✅ encodes |

Bound facts always win over derivations: in the all-positive probe
the record's people table also carried a `minor_0_5` child, and the
bound `minor_child_under_five` value was used, not the backstop.
The `judicial_separation` issue follows the fact: supported fact →
issue `requested`; denied fact → issue `denied` (verified in probe).

### 3.3 All 64 FACTS — encode table (summary; full probe in §3.1)

All 64 heads encoded with 0 mismatches. For the record (polarity
cycle positive/negative/uncertain by FACTS index), the flat states
were: every head took exactly its bound polarity's state
(positive→supported→0, negative→denied→1, uncertain→unknown→2),
including all 36 P2 heads. **Keys that do NOT encode: none.**

The 36 P2 heads, by group (all verified in the probe):
minor_child_under_five, marriage_solemnized_under_hma,
marriage_solemnized_under_sma, governing_act_confirmed,
lockout_is_threat_only, protection_asked, pending_dv_proceeding,
maintenance_asked, injury_medical_cost, marriage_void_asked,
annulment_fraud_asked, temporary_custody_asked,
judicial_separation_requested, harm_physical, harm_sexual,
harm_verbal_emotional, harm_economic, adoption_asked,
child_marriage_relief_asked, birth_registration_asked,
succession_share, succession_will_validity, family_court_established,
forum_aggrieved_resides, forum_cause_arose, forum_place_last_resided,
forum_place_marriage, forum_place_residence, forum_respondent_resides,
pending_at_commencement, legacy_order_procedure_verified,
reconciled_dates, dates_conflicting, issuing_forum,
existing_order_statute_bnss144, new_route_same_claimant.

The 7 ENUMS (all verified in the probe): claimant_sex, claimant_role,
modality_time, governing_act, child_age_band, lived_apart_duration,
issuing_statute.

**Not heads by design (do not appear in `encode_labels` fact/enum
vectors — this is correct, not a failure):**
- Typed date extractions (4): `filing_date`, `alleged_conduct_date`,
  `new_route_period_start`, `new_route_period_end` — ISO strings in
  `FactEvidence.value`, read by `laya_v72_dates`. They ARE in the
  schema `fact_key` enum (68) but NOT in `FACT_INDEX`.
- Derivations (3): `domestic_violence_prima_facie`,
  `void_voidable_ground`, `existing_orders` — computed at runtime.
- Route-supplied (1): `new_route_section`.
- Caveat: **no tier record binds any of these 8 keys as facts**
  (grep counts 0 in tier1 and tier2 for all 8), so the loader's
  behaviour if one ever were bound is untested by real data. By code
  reading (`load_corpus_jsonl` L1203–1211), a bound date key would be
  counted in `unknown_fact_keys` and dropped from the flat dict —
  harmless to `--check-data-only` (exit stays 0; unknown keys do not
  fail the check) but it would surface as noise in the report. If a
  future generator binds date keys, the loader should whitelist them
  explicitly or the check should expect them. Filed as a minor
  observation, not a bug.

### 3.4 `governing_act` derivation paths (no raw enum supplied)

| Case | Resulting `enums.governing_act` |
|---|---|
| `marriage_solemnized_under_hma` supported only | `hma` |
| `marriage_solemnized_under_sma` supported only | `sma` |
| both supported (conflict) | `unknown` (never guessed) |
| neither bound | `unknown` |
| raw enum `muslim` + hma head supported | `muslim` (raw enum wins per head) |

### 3.5 `minor_child_under_five` / `child_age_band` backstop paths

| People table | `minor_child_under_five` | `child_age_band` |
|---|---|---|
| a `minor_0_5` child | supported | under_five |
| minor `minor_6_12` only | denied | five_or_over |
| no minor child | unknown | unknown |

Matches fix-p2.md §1(1)/(10) and the ingest backstop lockstep
(`flatten_facts` L1143+). Loader-vs-ingest agreement on this key is
included in the 12,795/12,800 figure (§1.5).

---

## 4. Packaged-copy SHA comparison (BLOCKER)

### 4.1 Method

SHA-256 of every file under `notebooks/hardcore-kernel/{src,scripts}`
and `notebooks/hardcore-data/{src,scripts}` vs the working-copy
counterpart; the two notebook `.ipynb` files vs each other; the
packaged `packaged_sha_manifest.json` (generated 2026-11-29T20:34:59Z,
local head `a0a1ecb`) vs both the packaged files and the current
working copy; AST-counted `FACTS`/`ISSUES`/`ENUMS` in the packaged
classifier vs the working copy.

### 4.2 Result — packaged trees are stale (both of them, identically)

| Comparison | Result |
|---|---|
| `hardcore-kernel/{src,scripts}` vs working copy | 67 identical, **10 DIFFERENT**, 0 missing |
| `hardcore-data/{src,scripts}` vs working copy | 67 identical, **10 DIFFERENT**, 0 missing |
| Kernel notebook vs working-copy notebook | **IDENTICAL** (sha `c4225ba9e980…`) |
| Packaged files vs packaged manifest (130 entries) | **0 differ** — manifest is self-consistent |
| Working-copy files vs packaged manifest | **15 differ** (14 changed + `data/synthetic_v8/split_audit.json` absent in working copy) |

The 10 differing files (identical list in both packaged trees):

| File | What the packaged copy is missing |
|---|---|
| `src/laya_v7_classifier.py` | **P2 vocab (28→64 FACTS, 11→12 issues, 3→7 enums)**, JS fallback, minor_child backstop, child_age_band + governing_act derivations, new-enum "unknown" default fix |
| `scripts/ingest_v8.py` | **Fix Lane 1 oracle fix** (polarity→state fallback in `flatten_facts`, normalise-first in `run_oracle_on_target`), JS FACT_TO_ISSUE mapping, minor_child backstop |
| `src/laya_v7_graph.py` | **P1 graph v4.4** mechanical fixes + P2 `derive_dead_keys` additions |
| `src/laya_v7_evidence.py` | P2 evidence regexes/parsers + harm unknown-by-default + JS helper rule |
| `src/laya_integrated.py` | P2 bridge derivations (`void_voidable_ground`, `_enums_from_facts`) |
| `src/laya_schema_v71.py` | 14 P2 keys appended to `KNOWN_FACT_KEYS` |
| `src/laya_v72_integration.py` | `_parse_date` / `existing_orders_from_facts` value-unwrap |
| `scripts/gen_v8_en.py` / `scripts/gen_v8_kn.py` | 68-key vocab + P2K kernels + auto-bind |
| `scripts/build_balanced_grouped_corpus.py` | P2 denied-coverage specs |

AST counts confirm the gap: packaged classifier =
**ISSUES 11, FACTS 28, ENUMS 3**; working copy =
**ISSUES 12, FACTS 64, ENUMS 7**. Packaged classifier has no
`minor_child_under_five` and no `judicial_separation` issue;
packaged `flatten_facts` has no polarity fallback; packaged schema
`fact_key` enum is **28**, working copy is **68**.

What is NOT stale (identical in both packaged trees):
`scripts/train_v71_classifier.py` (the train script itself is
unchanged by the fix lanes), the notebook file itself,
`data/synthetic_v8/train.jsonl` and `dev.jsonl` (byte-identical to
the working copy — the current split data is already the packaged
data). The staleness is confined to the 10 code files above — but
those 10 include the loader, the ingest oracle path, the graph, and
the schema, i.e. everything the 10x push changed.

### 4.3 Why this is a blocker, not a cosmetic drift

1. **Kaggle uses the packaged copies.** Per the notebook's own
   header (cell 3 / markdown §"PUSH DEPENDENCY") and the manifest
   note, data arrives as an attached Kaggle dataset (PATH C — the CLI
   push transmits only the notebook text). The kernel imports the
   loader from the packaged tree (`REPO_ROOT` = packaged root, cell 2).
2. **The notebook's own SHA check would PASS and then train the old
   code.** Cell 2 verifies every packaged file against
   `packaged_sha_manifest.json` and raises only on mismatch — and
   there are 0 mismatches, because the manifest was generated from
   these same stale files on 2026-11-29. The check proves the tree is
   intact, not that it is current. A Kaggle run today would train
   28 heads / 11 issues / 3 enums on the v4.3 graph with the
   un-fixed oracle path — silently discarding P0, P1, P2 and the
   tier data.
3. **Tier data is absent from both packaged trees.** Neither
   packaged `data/synthetic_v8/` contains `tier1_10x.jsonl`,
   `tier2_10x.jsonl` or `tier3_kn_10x.jsonl` (packaged data dir holds
   only the 8 files listed in the manifest). Even a re-packaged code
   tree without the tier files cannot train the 10x corpus.
4. **Fix Lane 1's "packaged copies are byte-identical" claim is now
   false through no fault of Fix Lane 1** — it was true when filed
   (the packaged trees matched the working copy at that point, before
   the P1/P2 code changes landed). The packaged trees were simply
   never refreshed after the fix lanes changed the code. This audit
   corrects the record as of now; it does not dispute Fix Lane 1's
   finding at its own time.

**Fix (for the coordinator — not done by this lane, auditor role):**
re-copy the 10 files above (plus `data/synthetic_v8/schema_v8.json`,
which also differs) into both `notebooks/hardcore-kernel/` and
`notebooks/hardcore-data/`, add the tier files to the packaged data
tree (tier3 only after its quarantine clears), regenerate
`packaged_sha_manifest.json` from the refreshed trees, and re-run
this audit's §4 comparison to confirm 0 diffs before any Kaggle
push. There is no repackaging script in the working copy that I
could find (no script references the packaged trees as a build
target); the refresh is currently a manual copy + manifest
regeneration — worth scripting so it cannot go stale silently again.

Secondary note: `data/synthetic_v8/split_audit.json` is **absent**
from the working copy (it exists only under
`data/synthetic_v8/ingest_merged/`, `docs/hardcore_swarm_state/
lane-F5-work/ingest_post_f4/`, and the packaged trees). The notebook's
G0a cell requires `SPLIT_AUDIT` to exist in GPU mode. In a packaged
(Kaggle) run the packaged copy satisfies it; in a working-copy run
it would stop the run. Either restore it to the working-copy path or
confirm the packaged copy is the intended source of truth.

---

## 5. Discrepancies vs Fix Lane 1 (with evidence)

| # | Fix Lane 1 claim | This audit | Assessment |
|---|---|---|---|
| D1 | Training uses the loader's `derive_flat_facts_with_provenance`; polarity bug does NOT affect training | Re-derived end to end (§1.2–1.5); all numbers reproduced exactly (3,857/11,638/3,772/3,857; 5,595/5,600 with the same 5 ids) | **CONFIRMED, no discrepancy** |
| D2 | "The packaged copies under `notebooks/hardcore-data/` and `notebooks/hardcore-kernel/` are byte-identical to the working-copy files, so the Kaggle/Colab run uses this same path" | Now **FALSE**: 10 files differ in both trees; packaged classifier is 28/11/3 vs working 64/12/7 (§4) | **CORRECTED — stale since the P1/P2 code changes; BLOCKER, see §4.3** |
| D3 | F4 docstring fix "owed (not done by this lane)" | Still not done — docstring at `run_corpus_oracle_v43.py` L14–20 still makes the stale claim (§1.6.1) | **CONFIRMED still open** |
| D4 | `test_f6_no_key_all_unknown_after_fix` locks "all 28 keys were 100% unknown" pre-F6 | Still true for the original 28; fix-p2 scoped it to `FACTS[:28]` because new heads are legitimately all-unknown on the old corpus — verified: 36 new heads contribute only `unknown` on merged_post_f4 (§1.5) | **CONFIRMED, scope note carried** |

No other Fix Lane 1 claim was contradicted. The `training-encode-derivation.md`
§1 path diagram was re-walked line by line and every cited line number
still resolves (modulo the P2 insertions: `_bound_fact_state` L982,
`_normalise_bound_fact` L994, `derive_flat_facts_with_provenance`
L865, `load_corpus_jsonl` L1051, `encode_labels` L1361 — all as cited,
with the P2 additions inside those same functions).

---

## 6. Files / commands used (reproducibility)

- `python3 scripts/train_v71_classifier.py --train-file
  data/synthetic_v8/train.jsonl --val-file data/synthetic_v8/dev.jsonl
  --check-data-only` → exit 0 (full output: `/tmp/lane2_check_main.txt`)
- Same with `--train-file data/synthetic_v8/tier1_10x.jsonl` → exit 0
  (`/tmp/lane2_check_t1.txt`); with `tier2_10x.jsonl` → exit 0
  (`/tmp/lane2_check_t2.txt`).
- Recomputation scripts: inline Python via `load_corpus_jsonl`,
  `derive_flat_facts_with_provenance`, `encode_labels`,
  `ingest.flatten_facts`, `ingest.run_oracle_on_target` (scratch only,
  under `/tmp/lane2_*.jsonl` / `/tmp/lane2_case.jsonl` — nothing written
  to the repo except this report).
- SHA comparison: `hashlib.sha256` over both packaged trees vs working
  copy; AST counts of `FACTS`/`ISSUES`/`ENUMS` in both classifiers.

## 7. Open items for the coordinator

1. **BLOCKER — re-package before any Kaggle push** (§4.3): refresh
   both packaged trees + manifest; re-run this §4 comparison to 0 diffs.
2. Tier2/tier3 have no fix report yet (fix-p4 pending, Fix Lane 5
   still running) — audit their build manifests when filed; confirm
   the tier2 succession bindings are in-scope or out-of-scope (§2).
3. Doc-only fixes (§1.6): F4 runner docstring, `encode_labels`
   [11]/[28], `derive_flat_facts_with_provenance` "28 heads".
4. Decide the loader treatment if a future generator binds the 4 date
   keys as facts (§3.3 caveat).
5. `data/synthetic_v8/split_audit.json` missing from the working-copy
   path (§4.3 secondary note).

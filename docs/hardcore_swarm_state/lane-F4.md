# Lane F4 — PG-2 mechanical graph fixes + quarantine + corpus oracle re-run

- **Lane:** F4. Branch `graph-10x`, working copy `~/workspace/laya-v71-work`.
- **Task:** brutal-overnight-training-plan.md §3.0 Lane F4 / §4 PG-2 table.
  Branch-(a) mechanical fixes as versioned v4.3; M7 branch-(b) relabel;
  quarantine of undecided clusters; OD-2 encoding decision; oracle-19 +
  corpus-oracle re-runs with the new ceiling.
- **Status:** DONE — all acceptance items measured and filed (2026-11-29).
  No commits (coordinator commits).
- **Hard rules observed:** no sealed files opened; no edits to the frozen
  v4.2 JSON, the brutal bank, GT v2, or filed results; no accuracy claimed
  (oracle agreement only); no browser; no Kaggle push.

## 0. Final measured numbers

- **Oracle-19, v4.3:** 16/19 original expectations (baseline 11/19),
  **17/19** with the M7-relabeled F4-E3; full-28 harness encoding + M7
  relabel 16/19 (F2-E2 — §9 encoding sensitivity); `statutory_primary`
  13/19 (was 10/19). Remaining mismatches are both quarantined shapes:
  F1-E3 (+bnss-144, M2) and F4-E2 (+bnss-144, +pwdva-22; M6).
- **Corpus oracle, harness encoding (OD-2):** pre-fix (v4.2) 1,543/4,805
  = 32.11%; post-fix (v4.3, pre-quarantine) **2,187/4,805 = 45.52%**
  (EN 555/1,685; KN 878/1,680; Kanglish 754/1,440); **NEW CEILING
  post-F4: 2,035/3,857 = 52.76%** (EN 490/1,255 = 39.0%; KN 831/1,401
  = 59.3%; Kanglish 714/1,201 = 59.5%). Ingest control reproduces the
  merge report exactly: 1,434/4,805 = 29.8%.
- **Ceiling vs target: 52.76% is still below the 70% target — reported
  plainly.** Largest remaining item is the custody under-five residual
  (hmga-1956-s6 ×616), which needs a child-age fact key and/or a
  label-convention decision; no graph change inside the 28-key vocab
  can close it.
- **Full test suite: 550 tests OK** (before and after v4.3).
  Kaanoon GG check 28/28, exit 0 (tautology check only).
- **Quarantine: 948 records** (Q-STR 355, Q-F5E2 262, Q-M2 81, Q-M6ii
  250; overlaps 0; SMA 0). Post-quarantine total 3,857; train N after a
  ~600 dev split ≈ 3,257 **< 3,500 → the learning curve RE-STEPS to
  2k/full** (plan §2.2).
- **M7 relabel: 110 actor-verified records** (59 KN ಅತ್ತೆ, 51 KN-roman
  atte/atteyu stem match). The other 154 M7-shape records are
  husband-threat, NOT relabelled.

## 1. v4.3 gates (implemented, in `src/laya_v7_graph.py::evaluate_stage2_v7`)

- **pwdva-20** on a DV/s.12 signal (M1/M2/M3): violence, dv_comp ask,
  child_safety_risk, urgent_safety_risk, requested violence/dv_comp
  issue, or the strict-evidence harm finding (blocker denied —
  economic control). **Refinement:** a coercive lockout is NOT a
  pwdva-20 signal (116 lockout-only records do not expect it; 0
  expecting records rely on it alone). Gate cost on expected records: 0.
- **pwdva-18** on a protection-seeking signal (M5): lockout,
  stay-eviction pressure, dv_comp ask, residence claim, urgent-safety
  risk. **Refinements:** urgent_safety_risk added to both signals
  (fixed 3 test_pwdva_evidence failures); explicit_residence_order_only
  + violence counts as a protection signal (all 65 such records expect
  pwdva-18+19) while a NON-VIOLENT residence-only ask still yields
  17/19 only (B-189 safety guard kept — the first over-broad form of
  this refinement broke those tests and was narrowed).
- **Custody:** hmga-1956-s6 companion suppressed iff claimant_role ==
  "other" (M4/M8); welfare-principle unaffected; role "unknown" keeps
  the legacy companion. Harness default NOT flipped to
  statutory_primary (Lane H §4: 10/19, worse).
- **pwdva-17 on lockout alone:** all 96 lockout-without-residence-claim
  records expect pwdva-17 (0 counter-examples); pwdva-19 still needs a
  residence claim (only 30/96 expect it).
- Wiring: new `graph/laya-crpc-bns-section-decision-tree-v4.3.json`
  built by `scripts/build_graph_v43.py` (`--check-only` reproduces it
  byte-for-byte); `load_graph_v43()`; `validate_kept_against_graph`
  defaults to v4.3. One minimal harness change:
  `tests/test_graph10x_wiring.py:277` (graph_version v4.2 → v4.3).

## 2. Test fallout + Kaanoon re-derivation (all green again)

- 8 Category A tests updated with filed v4.3 comments (money alone /
  violence alone no longer keeps pwdva-20/18): test_v7_rules ×3,
  test_graph10x_wiring ×1, test_graph10x_oracle ×3,
  test_v72_measurement ×1. Full suite 550 OK.
- 5 Kaanoon items re-derived in `data/kaanoon_eval/build_heldout.py`
  (E02, E03, E05, E08, E28) + regenerated `heldout.jsonl`
  (VALIDATION PASSED). E08 carries a filed annotation gap (ongoing DV
  case in the text, no pending-DV-proceeding fact key); E28's expected
  set is now empty (direct consequence of M5).

## 3. Post-F4 corpus (built by `scripts/build_post_f4_corpus.py`)

- `data/synthetic_v8/merged_post_f4.jsonl` — 3,857 records (EN 1,255,
  KN 1,401, Kanglish 1,201). Source: `merged.jsonl` sha256
  `751a840b…8e10d62` (untouched).
- `data/synthetic_v8/quarantine_probe.jsonl` — 948 records, byte-identical
  to source apart from `quarantine_questions` / `quarantine_reason`
  (verified 0 differing). Manifest: `docs/hardcore/post_f4_manifest.json`.
- M7 relabel applied to 110 records (verified: all in post-F4 with
  [pwdva-17, pwdva-18, pwdva-19], none in the probe set).
- D1-2 correction: 329 drift entries in the full corpus; 67 corrected
  in post-F4 (meaning + conditions, key `meaning`); 262 preserved
  uncorrected inside the quarantined probe set. Sources corrected:
  `scripts/gen_v8_kn.py:199`, `lane-02-template.md` (F5-E1 + F5-E2
  meanings and conditions), `lane-01-keywords.md` keyword 8.
  (EN generator was already joint-only; lane-04-verification.md and
  oracle_table.md left as the historical record of the drift.)

## 4. Decisions filed

- `docs/hardcore/pg2-v43-change-log.md` — full change log (§0 headline
  numbers, §1 wiring, §2 gates + refinements, §3 test/Kaanoon fallout,
  §4 M7 pointer, §5 quarantine, §6 residuals, §7 loader bug, §8 SMA,
  §9 D1-2, §10 file list).
- `docs/hardcore/pg2-m7-relabel.md` — M7 evidence (pwdva-19 meaning has
  no actor condition; runtime + meaning agree; label outlier with no
  citation; s.19 proviso bars only removal orders against a woman) and
  scope (110 actor-verified; 154 husband-threat NOT relabelled).
- `docs/hardcore/pg2-legal-questions.md` — Q-STR, Q-F5E2, Q-M2, Q-M6ii
  (quarantined) + residual questions Q-LOCKOUT-S20, Q-LOCKOUT-18,
  Q-CHILD-S18, Q-RES17, Q-GWA-HMA26, Q-BNSS-SUBSECTION,
  Q-THREAT-LOCKOUT, Q-PROTECTION-ASK-KEY, Q-CHILD-AGE-KEY,
  Q-ECONOMIC-ABUSE-KEY, Q-DV-PROCEEDING-FACT.
- `docs/hardcore/pg2-encoding-decision.md` — OD-2: harness encoding
  (full 28 keys, absent = "unknown"), with the F2-E2 consequence and
  the loader-bug interaction stated.

## 5. Baselines measured BEFORE any code change (controls — retained)

- Full test suite: **550 tests OK**.
- Ingest-oracle control: **1,434/4,805 exact** — reproduces merge-report
  F2 exactly.
- F4 corpus oracle, pre-fix (harness encoding OD-2 + people-derived
  enums, v4.2 code): **1,543/4,805 = 32.11%** (EN 430/1,685; KN
  599/1,680; Kanglish 514/1,440). Adds top: hmga-1956-s6 ×853,
  pwdva-20 ×732, pwdva-18 ×504, bnss-144 ×439, bns-316 ×340,
  pwdva-19 ×269, pwdva-22 ×250, pwdva-17 ×245. Drops top: hma-27 ×355,
  pwdva-20 ×190, gwa-1890 ×110, pwdva-17 ×96, hma-10 ×85,
  bnss-144-3 ×74, bnss-146 ×69, bnss-144 ×67. The +109 vs the ingest
  control is the OD-2 difference (real sex/role enums; full-28
  "unknown" encoding).

## 6. Gate-design measurements (retained)

- **pwdva-20:** all 315 expecting records have `violence` supported.
- **pwdva-18:** 1,089 expect it; 929 have lockout/dv_comp/stay, 160
  violence-only (90 with residence_claim, 70 threat cases without).
- **Custody:** 990 custody_claim records; label expects hmga-1956-s6
  in only 137 (mother + child minor_0_5, 137/137), 75 further
  mother+0-5 records do NOT expect it; fathers 0/85, wives 0/131,
  aunt 0/85, grandmother 0/87.
- **M7 shape:** 264 records (lockout + residence_claim, expect
  [pwdva-17, pwdva-18]); 110 actor-verified MIL lockout; 154
  husband-threat (NOT relabelled).
- **STR:** hma-27 expected in 617 = 355 stridhan-linked + 262
  joint-property + pending-HMA (disjoint, overlaps 0). 414
  bns-316-via-stridhan records NOT quarantined (329 bns-316-only;
  85 both-sections already inside Q-STR).
- **M2:** 81. **M6(ii):** 250. **F5-E2:** 262.
- **SMA:** 0 records expect sma-36/37/38.

## 7. Loader finding (BLOCKS training — filed for coordinator, NOT fixed here)

`src/laya_v7_classifier.py::_normalise_bound_fact` reads a `state`
field. Canonical v8 records carry `polarity` only: **0/14,922 bound
facts have `state`**. Empirically, `load_corpus_jsonl` on
`merged.jsonl` returns every fact "unknown", every issue "uncertain",
and every enum defaulted (U/other/present) for all 4,805 records.
The corpus oracle in this lane uses ingest's normalize
(polarity→state), the only derivation that preserves gold labels.
Fix belongs to Lane B / coordinator. Filed in full in
`pg2-v43-change-log.md` §7. Related: live evidence path never emits
role "other", so the v4.3 custody gate's full effect needs the
classifier's role head (oracle ceiling is an upper bound there).

## 8. Residuals (post-F4 oracle — see change log §6 for detail)

- Adds: hmga-1956-s6 ×616 (under-five residual — child-age key
  and/or convention decision needed), pwdva-18 ×342 (lockout bundle
  split ~247 + child-violence SC-CUS-08 ×65 via the
  child_safety_risk→urgent_safety_risk dead-key derivation + 30),
  bnss-144 ×298 (144-3 ×74 / 146 ×69 granularity + DV-comp cases),
  pwdva-19 ×159, pwdva-17 ×95.
- Drops: gwa-1890 ×110 (labels list BOTH gwa-1890 and hma-26 in
  HMA-pending custody; graph supersedes gwa), hma-10 ×85,
  bnss-144-3 ×74, pwdva-18 ×70 (threat-only — needs a
  protection_asked key), bnss-146 ×69, bnss-144 ×67, hma-13 ×60,
  pwdva-12 ×30.

## 9. Open / for the coordinator and other lanes

- **Loader bug (§7) blocks training** — Lane B / coordinator.
- **Legal questions** (`pg2-legal-questions.md`) await Nivedh / a legal
  reviewer; the 948 probe records wait on those calls.
- **Child-age fact key + protection_asked / pending-DV-proceeding /
  economic_abuse keys** are schema decisions for the coordinator
  (they would move the ceiling; see §6/§8 and Q-CHILD-AGE-KEY etc.).
- Other lanes' concurrent uncommitted edits in this working copy
  (`scripts/gen_v8_en.py`, `scripts/gen_v8_kn.py`, `scripts/ingest_v8.py`,
  `scripts/lane_f2_attribute.py`) — do not touch; F4's `gen_v8_kn.py`
  edit is a single template string at line 199, outside F1's hunks.
- The MEMORY.md file on disk changed during this lane (external edit,
  trading section) — unrelated to this task; not acted on.

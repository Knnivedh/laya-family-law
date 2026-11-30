# PG-2 v4.3 change log — Lane F4 (2026-11-29)

Mechanical graph fixes (branch (a)), M7 relabel (branch (b)), quarantine,
encoding decision, and the new corpus-oracle ceiling for the brutal
overnight training fix phase. Spec: `brutal-overnight-training-plan.md`
§4 (PG-2 decision table) and §4.4 (quarantine rule). Evidence base:
`docs/hardcore/oracle/oracle_table.md` (Lane H, M1–M8), `docs/hardcore/
merge_report_phase1.md` §F2/§F5, `docs/hardcore/decisions.md` DEC-1..DEC-6
and OD-3. No accuracy is claimed anywhere in this file: every number is
an oracle-agreement count (graph output vs gold labels) or a test count,
measured by running the code.

## §0. Headline numbers (all measured, 2026-11-29)

| Measurement | Result |
|---|---|
| Oracle-19, v4.2 baseline (Lane H) | 11/19 exact |
| Oracle-19, v4.3, original expectations | **16/19** |
| Oracle-19, v4.3, with M7-relabeled F4-E3 | **17/19** |
| Oracle-19, v4.3, full-28 harness encoding + M7 relabel | 16/19 (F2-E2: empty kept_ids — §9 encoding sensitivity, unchanged) |
| Oracle-19, `statutory_primary`, v4.3 | 13/19 (was 10/19 under v4.2) |
| Corpus oracle, ingest control, v4.2 | 1,434/4,805 = 29.8% (reproduces merge-report F2 exactly) |
| Corpus oracle, harness encoding (OD-2), v4.2 | 1,543/4,805 = 32.11% |
| Corpus oracle, harness encoding, v4.3, pre-quarantine | **2,187/4,805 = 45.52%** (EN 555/1,685; KN 878/1,680; Kanglish 754/1,440) |
| Corpus oracle, harness encoding, v4.3, **post-F4 corpus** | **2,035/3,857 = 52.76% — THE NEW CEILING** (EN 490/1,255 = 39.0%; KN 831/1,401 = 59.3%; Kanglish 714/1,201 = 59.5%) |
| Full test suite | **550 tests OK** (before and after v4.3; see §3 for the fallout that was triaged) |
| Kaanoon GG check | 28/28, exit 0 (tautology check only, not a pass) |

**The new ceiling is 52.76% — still below the 70% target.** Per plan §2.2
the section gate is ≥90% of the post-fix ceiling; if the post-fix ceiling
is still <70% this is reported plainly (re-scope, not full stop). The
ceiling is an oracle-agreement ceiling (graph vs gold labels on the
post-F4 corpus), not model accuracy. The remaining gap is inventoried
in §6: the single largest item is the custody under-five residual
(hmga-1956-s6 ×616), which needs a child-age fact key and/or a
label-convention decision — no graph change can close it inside the
28-key vocab.

Post-quarantine total is 3,857. With a ~600-record dev split, train N
is ~3,257, **below the 3,500 threshold: the learning curve RE-STEPS to
2k/full** (plan §2.2). No train/dev split is made in this lane; the
coordinator splits `merged_post_f4.jsonl`.

## §1. Wiring — how v4.3 is versioned and loaded

- **New graph file:** `graph/laya-crpc-bns-section-decision-tree-v4.3.json`,
  built from the frozen v4.2 JSON by `scripts/build_graph_v43.py`
  (reproducible: `python3 scripts/build_graph_v43.py --check-only`
  reproduces the on-disk file byte-for-byte). Verified: sections
  identical to v4.2 except the three added `v43_change` fields;
  nodes/edges identical; counts 83 sections / 121 / 157; version
  `"v4.3"`. **The frozen v4.2 JSON and all frozen files are untouched**
  (the 7 frozen SHAs still pass — the full 550-test suite includes
  `tests/test_graph_v4.py`).
- **Loader:** `src/laya_v7_graph.py` gains `GRAPH_V43_PATH` and
  `load_graph_v43()`; `load_graph_v42()` is intact.
  `validate_kept_against_graph` now defaults to v4.3 (fallback
  `"v4.3"`). The three gates live in `evaluate_stage2_v7` as default
  behaviour, so the oracle runner and the scoring harnesses pick them
  up with no flag.
- **Minimal harness change:** `tests/test_graph10x_wiring.py:277`,
  one assertion `graph_version == "v4.2"` → `"v4.3"` (the only test
  asserting graph_version). No other harness change was needed.
- **Runners:** `docs/hardcore/oracle/run_oracle_v43.py` (oracle-19;
  output `docs/hardcore/oracle/oracle_results_v43.json`; Lane H's
  `oracle_results.json` NEVER overwritten) and
  `docs/hardcore/oracle/run_corpus_oracle_v43.py` (corpus oracle;
  outputs `corpus_oracle_v43_post_fix.json` for the pre-quarantine
  v4.3 run and `corpus_oracle_v43_post_f4.json` for the post-F4 run).

## §2. The three gates (branch (a)) — evidence and refinements

### (a) pwdva-20 gated on a domestic-violence / s.12-application signal (M1/M2/M3)

The graph's OWN pwdva-20 meaning applies where the aggrieved person
incurred expenses/losses "as a result of domestic violence", on a s.12
application. The v4.2 runtime added it on `money_fact` alone (reason
`pwdva_s20_monetary_relief`). Gate (maintenance slice, ~line 842):
pwdva-20 is kept only with a DV/s.12 signal — stated `violence`, a
`dv_injury_comp_asked`, a `child_safety_risk`, an `urgent_safety_risk`,
a requested `violence`/`dv_compensation` issue, or the strict-evidence
harm finding (`pwdva_monetary_basis_blocked` explicitly DENIED, which
covers economic control — taking wages / blocking bank access, DV under
PWDVA s.3 Expl. I(iv) — visible to the graph only via the denied
blocker, since no dedicated fact key exists). Otherwise inapplicable,
reason `pwdva_s20_gated_no_dv_or_s12_signal`. Kept-case reason code
unchanged.

Gate-design measurement: all 315 corpus records expecting pwdva-20
have `violence` supported (275 also `dv_injury_comp_asked`) — gate
cost on expected records: ZERO. Effect on the corpus oracle:
pwdva-20 adds 732 → 116 (pre-refinement; see below) → 0 in the top-8
after the lockout refinement.

**Refinement 1 (2026-11-29): a coercive lockout is NOT a pwdva-20
signal.** Measured: all 116 corpus records whose only signal limb was
a lockout do NOT expect pwdva-20 (they expect pwdva-17/18/19), and
zero records expecting pwdva-20 rely on a lockout alone. A lockout's
remedies route via s.17/18/19 (residence/protection), not s.20
monetary relief. Whether a lockout can ever trigger s.20 is filed as
a legal question (Q-LOCKOUT-S20 in `pg2-legal-questions.md`); if the
reviewer answers yes, the lockout limb goes back in.

### (b) pwdva-18 gated on a protection-seeking signal (M5)

The graph's OWN pwdva-18 meaning requires a s.12 application + prima
facie satisfaction that DV has taken place or is likely. The v4.2
runtime fired it on stated violence alone (reason
`protection_order_independent_pwdva18`). Gate (protection slice,
~line 1189): pwdva-18 is kept only with a protection-seeking signal —
coercive lockout, stay-under-eviction pressure, a DV-injury-comp
ask, a residence claim, or an urgent-safety risk (imminent danger,
e.g. a death threat today: s.18's "likely to take place" limb).
Otherwise inapplicable, reason `pwdva_18_gated_no_protection_ask`.
Kept-case reason keeps its historical name
(`protection_order_independent_pwdva18`, noted as historical in a
comment) for stability.

Gate-design measurement: 1,089 corpus records expect pwdva-18; 929
have lockout/dv_comp/stay, 160 are violence-only. Of the violence-only,
90 have `residence_claim`, 70 do not (threat cases — no distinguishing
fact exists). 197 violence-only records do NOT expect it. Effect:
pwdva-18 adds 504 → 372; drops 0 → 70 (the threat cases, residual §6).

**Refinement 2 (2026-11-29): `urgent_safety_risk` is in both signals.**
Added after the first test run: 3 `tests/test_pwdva_evidence.py`
failures — a death-threat case expects pwdva-18 (urgent danger), and
two economic-control cases expect pwdva-20 (wage-taking / bank-blocking
= PWDVA s.3 economic abuse, visible only via the denied blocker).
All 3 fixed by the refinement; the suite went back to green.

**Refinement 3 (2026-11-29): an explicit residence-order-only ask IS
a protection-seeking signal when stated violence is also present.**
Measured: all 65 `explicit_residence_order_only` records in the corpus
carry `residence_claim` + supported violence and expect pwdva-18 +
pwdva-19 (0 counter-examples). The s.12 application seeks the s.19
residence order together with the s.18 protection order; letting
`explicit_res_only` suppress the protection trigger dropped pwdva-18
from all 65. The suppression is kept exactly where the deliberate
safety guard needs it: a NON-VIOLENT residence-only ask (B-189 shape:
violence denied, lockout language grounding the residence claim;
`test_v7_rules` r_res: residence claim only, no violence) still yields
pwdva-17/19 only, no pwdva-18, no safety escalation. The first
(over-broad) form of this refinement — suppress only without a
residence claim — broke both of those deliberate tests; the narrowed
form (suppress only without violence) keeps them green. The
distinguishing fact is violence, not the residence-only wording.

**Refinement 4 (2026-11-29): a coercive lockout triggers pwdva-17
even without a residence claim.** Measured: all 96 corpus records with
a lockout and no residence claim expect pwdva-17 (0 counter-examples).
A lockout IS the violation of the s.17 right to reside in the shared
household, so requiring a residence claim for s.17 under-emitted it
(pwdva-17 drops 96 → 0). pwdva-19 is NOT extended to lockout alone:
only 30/96 of those records expect it (the other 66 expect no s.19),
so s.19 still needs a residence claim. The s.18 lockout limb is
unchanged (its label picture is split by bundle — ~500 expect it, 115
do not — residual §6, not a rule).

### (c) Custody vocabulary distinguishes third-party claimants (M4/M8)

The graph's OWN hmga-1956-s6 meaning is about the natural guardian
(father, then mother; mother for a child below five). A grandmother /
uncle / aunt is not a natural guardian. Fix (custody slice, ~line
1089): the `hmga-1956-s6` companion is suppressed iff
`claimant_role == "other"`, recorded inapplicable with reason
`v43_third_party_claimant_no_natural_guardian` + a gated_out note;
`welfare-principle` is unaffected; role `"unknown"` keeps the legacy
companion (the graph cannot tell a third party from an unlabelled
parent). The harness default was NOT flipped to `statutory_primary` —
Lane H §4 proves that gives 10/19 (worse), drops `welfare-principle`
from kept_ids, and breaks F2-E1.

Gate-design measurement: 990 custody_claim records; the label expects
hmga-1956-s6 in only 137 — exactly mother-claimant + child age_band
`minor_0_5` (137/137) — but 75 further mother+0-5 records do NOT
expect it (same SC-CUS- bundles); fathers 0/85, wives 0/131, aunt
0/85, grandmother 0/87. The under-five limb is NOT expressible in the
28-key vocab (no child-age fact), so the v4.3 role gate fixes only
the 172 third-party records. Effect: hmga-1956-s6 adds 853 → 681.
Residual 616 post-quarantine (mother 465, father 85, wife 66) needs a
child-age fact key and/or a label-convention decision — filed in §6,
NOT over-fitted to generator bundles.

**Live-evidence limitation (filed, not fixed here):** the live
evidence path (`src/laya_v7_evidence.py`) derives role as "parent" if
parent-claim, else "spouse" if sex known or spouse words, else
"unknown" — it NEVER emits "other" and has no third-party claimant
recognition. So the v4.3 custody gate's full effect needs the
classifier's role head (trained on enums derived from people); the
oracle ceiling is an upper bound on that front.

## §3. Test-suite fallout and Kaanoon re-derivation

The v4.3 gates changed 11 of 550 tests (all asserting v4.2 behaviour).
Triaged in two groups; the suite is green again (550 OK).

**Category A — 8 tests asserting old v4.2 behaviour, UPDATED with
filed v4.3 comments (money alone / violence alone no longer keeps
pwdva-20 / pwdva-18):**
- `tests/test_v7_rules.py:38` (`test_unknown_string_never_coerced_to_true`):
  kept {bnss-144, pwdva-20} → {bnss-144}.
- `tests/test_v7_rules.py:63` (`test_maintenance_applicability_matrix`,
  r1 wife standard): same change.
- `tests/test_v7_rules.py:237` (grounded-isolation batch, r_neg "He has
  never hit me. What I need is money for our 3-year-old daughter."):
  same change (pwdva-18 absence assertion still holds).
- `tests/test_graph10x_wiring.py:348`
  (`test_claimant_money_still_routes_the_wifes_own_maintenance`):
  `assertIn("pwdva-20")` → `assertNotIn("pwdva-20")` (the test's purpose
  is fact-binding; the bnss-144 assertion stays).
- `tests/test_graph10x_oracle.py:142` (`test_stage2_runs_on_gold_labels`),
  `:176` (`_gold_file` G1 fixture), `:201`
  (`test_generic_gold_scores_independent_fixture`, G1): expected
  [bnss-144, pwdva-20] → [bnss-144]; "documented behaviour" comments
  updated (the fixture explicitly says NOT an independent legal
  annotation).
- `tests/test_v72_measurement.py:176` (`_gold_file` G1 fixture, same
  pattern): expected [bnss-144, pwdva-20] → [bnss-144].

**Kaanoon heldout re-derivation — 5 of 28 items re-derived**
(`data/kaanoon_eval/build_heldout.py` specs; the file is GENERATED
from specs whose `expected_sections` are hand lists validated by
`validate_expected()` against live Stage 2; re-running regenerates
`heldout.jsonl` — this is re-derivation of graph-derived labels per
the file's own contract, NOT silent relabelling of independent
annotations; the build now passes VALIDATION PASSED and the
`--kaanoon-gg-check` is 28/28, exit 0):
- **KAN-E02** (custody, twin 5-year-olds, mental abuse + threats to
  take the kids): drop pwdva-18 → [gwa-1890, hmga-1956-s6,
  welfare-principle]. Its own note recorded that no protection order
  was expressly asked — the v4.2 rule that M5 replaces.
- **KAN-E03** (working wife left with 2-year-old due to unemployment +
  torture, wants custody): drop pwdva-18 → [gwa-1890, hmga-1956-s6,
  welfare-principle]. hmga-1956-s6 stays (mother, spouse role, child 2
  = under-five limb).
- **KAN-E05** (maternal grandparents claiming custody of 4-year-old
  orphan; role other): drop hmga-1956-s6 → [gwa-1890,
  welfare-principle] (third-party, M4/M8).
- **KAN-E08** ("interim maintenance in ongoing dv case"; money_fact +
  interim_asked, violence unknown): drop pwdva-20 → [bnss-144].
  ANNOTATION GAP (filed, not fixed here): the text says the DV case is
  already ongoing, which would be a s.12-application signal, but no
  fact key records a pending DV proceeding, so the facts carry no DV
  signal. If such a key is added, re-derive.
- **KAN-E28** (husband drinks and beats her, women's-cell counselling
  failed; no specific relief named): drop pwdva-18 → [] (empty
  expected set — the direct consequence of M5; if a protection_asked
  fact key is added, re-derive).

**Deliberate safety tests NOT changed:** the B-189 shape tests
(`test_graph10x_dates_safety.py`: non-violent residence-only ask with
lockout language → pwdva-17/19 only, no pwdva-18, safety level none)
and the `test_v7_rules` residence-only fixture (r_res → {pwdva-17,
pwdva-19}) still pass — refinement 3 was narrowed specifically to
keep them green (see §2(b)).

## §4. M7 relabel (branch (b)) — the ONE label change

See `docs/hardcore/pg2-m7-relabel.md` for the full decision with
evidence. Summary: pwdva-19 accepted for mother-in-law lockout
(F4-E3-shaped records). The graph's pwdva-19 meaning contains NO actor
condition; the runtime and the meaning agree; the label is the outlier
with no statutory citation. Scope: **110 actor-verified records**
only (59 KN with ಅತ್ತೆ, 51 KN-roman with atte/atteyu; bundle
SC-RES-03-S00 family), each recorded with its matched string in
`docs/hardcore/post_f4_manifest.json`. The other 154 records of the
264-record M7 shape are HUSBAND-THREAT records (threats to throw her
out, no actual lockout) — a different shape, NOT relabelled. The
oracle-19 F4-E3 expectation is relabelled in the runner only (fixture
untouched; both expectations recorded).

## §5. Quarantine (PG-2 §4.4) — 948 records into the probe set

Built by `scripts/build_post_f4_corpus.py` from
`data/synthetic_v8/merged.jsonl` (source sha256
`751a840b2ae4f6bd081f9b9dc1d5ea0a453009d46f207391030b2891d8e10d62`).
Phase-1 corpus files are untouched; the probe set is NEW files only
(parallel lanes F1/F2 also work on the Phase-1 corpus; the coordinator
merges). Probe records are byte-identical to source apart from the two
annotation fields (`quarantine_questions`, `quarantine_reason`) —
verified: 0 differing records.

| Question | Records | Definition (ingest normalize + flatten) |
|---|---|---|
| Q-STR | 355 | hma-27 expected AND stridhan_claim supported |
| Q-F5E2 | 262 | hma-27 expected AND joint_property_claim AND proceeding_pending_hma supported |
| Q-M2 | 81 | expected == [hma-24] AND proceeding_pending_hma AND interim_asked AND money_fact supported |
| Q-M6ii | 250 | dv_injury_comp_asked supported AND pwdva-20 expected AND pwdva-22 NOT expected |
| **Total** | **948** | Overlaps between the four shapes: **0** (asserted in the builder) |

Per-language: EN 430, KN 279, Kanglish 239. Per-cluster:
joint_property_stridhan 482, maintenance_enforcement 75,
residence_lockout 155, multi_issue 170, divorce_stage 66.
Output: `data/synthetic_v8/quarantine_probe.jsonl` (948) and
`data/synthetic_v8/merged_post_f4.jsonl` (3,857: EN 1,255, KN 1,401,
Kanglish 1,201; per-cluster maintenance_enforcement 382,
divorce_stage 644, custody_welfare 911, joint_property_stridhan 429,
residence_lockout 960, multi_issue 231, scope_negation_role 300).
Manifest: `docs/hardcore/post_f4_manifest.json` (per-question id lists,
M7 matched strings, D1-2 counts, source SHA).

SMA: 0 records expect sma-36/37/38 — nothing to exclude; filed as a
known gap (§8). The 414 bns-316-via-stridhan records are NOT
quarantined: 329 are bns-316-only (sold/withheld, no pending divorce —
D1-A-consistent); the 85 expecting BOTH bns-316 and hma-27 are already
inside Q-STR via the hma-27 rule.

Legal questions for Nivedh / a legal reviewer (with the §4-table
evidence attached): `docs/hardcore/pg2-legal-questions.md`.

## §6. Residuals — what still mismatches after v4.3 + quarantine

Post-F4 corpus oracle adds/drops (top items; full lists in
`docs/hardcore/oracle/corpus_oracle_v43_post_f4.json`):

**Adds (graph emits, labels don't):**
- hmga-1956-s6 ×616 — the under-five residual: mother 465, father 85,
  wife 66. Needs a child-age fact key and/or a label-convention
  decision. 75 mother+0-5 records do NOT expect it in the same bundles,
  so even a child-age key would not close all of it without a
  convention call.
- pwdva-18 ×342 — 247 lockout+residence_claim (bundle split: same fact
  shape expects pwdva-18 in ~500 records and not in ~115 — SC-RES-01 /
  05 / 09 / 10 / 12, SF-PR-06A, SF-MUL-01 on the no-18 side; no
  fact-level rule distinguishes them — label-convention question,
  Q-LOCKOUT-18); 65 violence-only — these are SC-CUS-08 child-violence
  records (husband beats the 3-year-old): the graph's dead-key
  derivation maps `child_safety_risk` → `urgent_safety_risk`, which
  fires the pwdva-18 signal, so violence against the CHILD routes to
  the claimant's s.18 protection order while the labels expect
  custody-only [gwa-1890, welfare-principle] (Q-CHILD-S18); 30
  violence+lockout+res_claim.
- bnss-144 ×298 — 74 expect bnss-144-3 only and 69 expect bnss-146
  only (graph emits the parent bnss-144 instead of the sub-section —
  a granularity gap, not a routing error; Q-BNSS-SUBSECTION); 35
  expect [pwdva-18, pwdva-20] and 25 expect [pwdva-18, pwdva-20,
  pwdva-22] (DV-comp cases where labels list no maintenance); 25
  expect [hma-13]; 20 expect [hma-13, hma-24, hma-26].
- pwdva-19 ×159, pwdva-17 ×95 — the residence-bundle residuals: 65
  res-only records expect [pwdva-18, pwdva-19] WITHOUT pwdva-17 while
  the graph emits 17 on every residence claim (label-convention
  question, Q-RES17); 30 utility-cutoff records (RES-0071..) expect
  pwdva-17+19 WITHOUT pwdva-18 despite violence+lockout.
- bns-316 ×70, hma-13b ×30, hma-25 ×25, welfare-principle ×20,
  pwdva-23 ×20, births-deaths-act-1969 ×15, hma-24 ×10.

**Drops (labels expect, graph doesn't emit):**
- gwa-1890 ×110 — ALL 110 expect [gwa-1890, hma-26,
  welfare-principle] and get [hma-26, hmga-1956-s6,
  welfare-principle]: HMA-pending custody cases where labels list BOTH
  gwa-1890 and hma-26, but the graph supersedes gwa-1890 with hma-26
  (`superseded_by_hma26_pending`). Label-convention question
  (Q-GWA-HMA26): does the label convention really list both, or is
  the graph's supersession right?
- hma-10 ×85, bnss-144-3 ×74, pwdva-18 ×70 (the threat-only cases —
  need a dedicated `protection_asked` key), bnss-146 ×69, bnss-144 ×67,
  hma-13 ×60, pwdva-12 ×30 (threat cases expecting a s.12 route the
  graph does not emit), sma-28 ×25, pwdva-21 ×20, hma-11 ×20,
  hma-12 ×20, hma-24 ×20, jj-adoption-s61 ×20, mwpsc-4 ×10,
  hama-19 ×10, pcma-2006-s3/s12 ×10 each, rbd-1969-s13/s15 ×10/5.
- The 70 threat cases + 30 utility-cutoff records + 154 husband-threat
  M7-shape records (threat annotated as lockout) are the same
  fact-annotation question in three places: the corpus annotates
  threats ("stop him threatening me", "he threatens to throw me out")
  as `coercive_eviction_or_lockout`, and no fact distinguishes a
  threat from an actual lockout (Q-THREAT-LOCKOUT).

**Not fixed by design:** the F8-E1 supplementary probe improved
(pwdva-20 misroute removed — now ['bnss-144'] only); the P-SMA-36 kept
set is now ['bnss-144'] only (was bnss-144 + pwdva-20) — wiring sma-36
without suppressing generic routes would now give TWO sections, not
three. The oracle-19 remaining mismatches are both quarantined shapes:
F1-E3 (+bnss-144, M2) and F4-E2 (+bnss-144, +pwdva-22; M6).

## §7. Loader finding (BLOCKS training — filed for the coordinator, NOT fixed in this lane)

`src/laya_v7_classifier.py::_normalise_bound_fact` reads a `state`
field. Canonical v8 records carry `polarity` only: **0/14,922 bound
facts have `state`**. Empirically, `load_corpus_jsonl` on
`merged.jsonl` returns every fact "unknown", every issue "uncertain",
and every enum defaulted (U/other/present) for all 4,805 records. The
merge report's loader PASS was counts-only and missed this: the loader
loads the corpus structure but drops ALL supervision. The corpus oracle
in this lane therefore uses ingest's normalize (polarity→state), the
only derivation that preserves gold labels. Fix belongs to Lane B /
coordinator (map polarity→state in the loader; derive issues + enums
from facts/people). Related: canonical v8 records carry no `enums`
field, so the loader defaults all to claimant_role="other" — which
interacts with the v4.3 custody gate (see §2(c) limitation).

## §8. SMA note

SMA probe (Lane H §6, re-verified under v4.3): sma-36/37/38 cannot be
emitted in kept_ids; predicates are eligible in staged_dispositions
only. 0 corpus records expect them, so nothing was quarantined for
SMA; they are filed as a known gap (un-emittable ids — un-passable by
construction for any training record that expected them). Plan §1.3
(no training record may expect sma-36/37/38) holds vacuously.

## §9. D1-2 meaning correction (hma-27 = jointly-owned property only)

The v4.2 JSON hma-27 meaning is already joint-only (no JSON change
needed there). The drift lived in the training meanings:
- **Corpus:** exactly 1 distinct drift string in 329 hma-27
  `section_context` entries (key `meaning`, not
  `section_meaning_plain`): "In a divorce or related case under the
  Act, the court can order how property owned jointly or by one spouse
  should be divided or returned." — corrected to joint-only wording
  ("...property owned jointly by both spouses should be divided or
  returned.") in the **67** entries that survive in the post-F4 corpus;
  the other 262 sit inside quarantined records and are preserved
  uncorrected in the probe set for review. The drift conditions
  ("the property is jointly owned or belongs to one spouse") were
  corrected the same way (67 entries).
- **Sources (so the next regeneration does not reintroduce the
  drift):** `scripts/gen_v8_kn.py` line 199 (the KN generator template
  string — 1 occurrence; the EN generator at `scripts/gen_v8_en.py:165`
  was already joint-only); `docs/hardcore-plan-lanes/lane-02-template.md`
  F5-E1 meaning ("return of property owned by one spouse but held by
  the other") + F5-E2 meaning ("jointly or by one spouse") + both
  conditions arrays; `docs/hardcore-plan-lanes/lane-01-keywords.md`
  keyword 8 — its first sentence was joint-only but its second sentence
  over-read ("In practice this is the civil route for getting back
  Stridhan..."), now qualified with the joint-only limitation and a
  pointer to oracle_table.md §5. `docs/hardcore-plan-lanes/
  lane-04-verification.md` (the verification report that DESCRIBES the
  drift) and `docs/hardcore/oracle/oracle_table.md` (filed evidence)
  are left as the historical record — they are not sources.
- F5-E2 itself (joint house, both names, divorce pending) is
  quarantined as Q-F5E2 (262 records) pending the legal call on
  property acquired after marriage; the text correction is independent
  of that call.

## §10. Files changed / written (this lane, all uncommitted — coordinator commits)

- `src/laya_v7_graph.py` — v4.3 gates + `load_graph_v43()` +
  `validate_kept_against_graph` default v4.3.
- `graph/laya-crpc-bns-section-decision-tree-v4.3.json` (new) +
  `scripts/build_graph_v43.py` (new builder, `--check-only`).
- `scripts/build_post_f4_corpus.py` (new builder for the post-F4
  corpus + probe set + manifest).
- `data/synthetic_v8/merged_post_f4.jsonl` (new, 3,857) +
  `data/synthetic_v8/quarantine_probe.jsonl` (new, 948) +
  `docs/hardcore/post_f4_manifest.json` (new).
- `docs/hardcore/oracle/run_corpus_oracle_v43.py` +
  `corpus_oracle_v43_post_fix.json` +
  `corpus_oracle_v43_post_f4.json` (new) +
  `docs/hardcore/oracle/run_oracle_v43.py` +
  `oracle_results_v43.json` (new).
- `docs/hardcore/pg2-v43-change-log.md` (this file),
  `docs/hardcore/pg2-m7-relabel.md`,
  `docs/hardcore/pg2-legal-questions.md`,
  `docs/hardcore/pg2-encoding-decision.md`.
- Tests updated (Category A, §3): `tests/test_v7_rules.py` (3),
  `tests/test_graph10x_wiring.py` (2: graph_version + money fixture),
  `tests/test_graph10x_oracle.py` (3), `tests/test_v72_measurement.py` (1).
- Kaanoon specs re-derived: `data/kaanoon_eval/build_heldout.py`
  (E02, E03, E05, E08, E28) + regenerated
  `data/kaanoon_eval/heldout.jsonl` (VALIDATION PASSED).
- D1-2 sources corrected: `scripts/gen_v8_kn.py` (1 string),
  `docs/hardcore-plan-lanes/lane-02-template.md` (2 meanings + 2
  conditions), `docs/hardcore-plan-lanes/lane-01-keywords.md`
  (keyword 8). NOTE: `scripts/gen_v8_en.py`, `scripts/gen_v8_kn.py`,
  `scripts/ingest_v8.py`, `scripts/lane_f2_attribute.py` also carry
  uncommitted edits from parallel lanes (F1/F2 areas) — do not touch.
- Phase-1 corpus files untouched: `data/synthetic_v8/merged.jsonl`
  (sha256 `751a840b…8e10d62`), the brutal bank, GT v2, filed results,
  the frozen v4.2 graph JSON, and Lane H's `oracle_results.json`.

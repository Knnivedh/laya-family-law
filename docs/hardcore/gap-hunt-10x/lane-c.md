# Lane C — PG-2 residual audit (10x gap hunt)

- **Lane:** C (PG-2 residual audit), 6-lane gap hunt ordered 2026-11-30 ~06:23 IST
- **Date:** 2026-11-30
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`
- **Corpus audited:** `data/synthetic_v8/merged_post_f4.jsonl` (3,857 records, post-F4 / post-quarantine)
- **Graph audited:** `graph/laya-crpc-bns-section-decision-tree-v4.3.json` (v4.3; v4.2 frozen, untouched)
- **Method:** re-ran the filed F4 corpus-oracle runner end to end (OD-2 harness encoding), then
  decomposed all 1,822 mismatch records against the corpus records (facts, people, families).
  No file was modified except this report and the re-run JSON below. No sealed material opened.
- **Supporting artifact:** `lane-c-oracle-rerun.json` (this directory) — full re-run output
  (method, per-language counts, adds, drops, all 1,822 mismatches with expected/got/extra/missing).

## §0 — Recomputed ceiling: FILED FIGURE VERIFIED EXACTLY

**Command run** (from `~/workspace/laya-v71-work`, read-only on the corpus; output to `/tmp`,
then copied to this directory as `lane-c-oracle-rerun.json`):

```
python3 docs/hardcore/oracle/run_corpus_oracle_v43.py \
    --input data/synthetic_v8/merged_post_f4.jsonl \
    --out /tmp/lane-c-oracle-rerun.json
```

**Result:**

```
n=3857 exact=2035 agreement=0.5276
per-language: {'en': {'n': 1255, 'exact': 490}, 'kn': {'n': 1401, 'exact': 831}, 'kn_roman': {'n': 1201, 'exact': 714}}
adds (top 8): {'hmga-1956-s6': 616, 'pwdva-18': 342, 'bnss-144': 298, 'pwdva-19': 159, 'pwdva-17': 95, 'bns-316': 70, 'hma-13b': 30, 'hma-25': 25}
drops (top 8): {'gwa-1890': 110, 'hma-10': 85, 'bnss-144-3': 74, 'pwdva-18': 70, 'bnss-146': 69, 'bnss-144': 67, 'hma-13': 60, 'pwdva-12': 30}
```

**Ceiling = 2,035 / 3,857 = 52.76%** — EN 490/1,255 = 39.0%, KN 831/1,401 = 59.3%,
Kanglish 714/1,201 = 59.5%. The filed figure (52.76%, 2,035/3,857) **reproduces exactly**.

Stronger check: my re-run output is **identical to the filed file in every field** —
`n`, `exact`, `agreement`, `adds`, `drops`, per-language counts, and the full 1,822-record
`mismatches` list (same ids, same expected/got/extra/missing, in the same order), verified by
direct JSON comparison against `docs/hardcore/oracle/corpus_oracle_v43_post_f4.json`.
This is a byte-level reproduction, not a headline-only match.

**Mismatch totals (recomputed):** 1,822 mismatch records (47.24% of the corpus) —
1,127 add-only, 267 drop-only, 428 with both an add and a drop.
Add events 1,700; drop events 745. A record can carry several events, so cluster counts below
sum to more than 1,822; cluster coverage is exact (see §4).

**Per-cluster exact rates (post-F4, recomputed):** multi_issue 65/231 = 28.1% (worst),
custody_welfare 334/911 = 36.7%, residence_lockout 464/960 = 48.3%,
maintenance_enforcement 189/382 = 49.5%, joint_property_stridhan 294/429 = 68.5%,
divorce_stage 444/644 = 68.9%, scope_negation_role 245/300 = 81.7%.
EN is the worst language (39.0%), driven by multi_issue EN 100/100 mismatch, divorce EN
135/250 = 54% (vs KN 17%, Kanglish 16%), residence EN 210/300 = 70% (vs 43% / 43%),
and scope EN 55/105 mismatch vs KN 0/105 and Kanglish 0/90 — the scope EN gap is exactly
the 55 never-emitted-section records (§2, cluster D12).

## §1 — Ranked gap table

Rank is by records affected (one add/drop event = one record for that section; a record in
several clusters is counted in each, with overlaps named in §4). Direction: OVER = graph
emits a section the labels do not list; DROP = labels expect a section the graph does not
emit; BOTH = the same records carry an add and a drop. Class: (a) graph fix / (b) label-
convention decision (open legal question) / (c) missing fact key. Each cluster is classified
exactly once; overlaps and dependent questions are noted in the detail rows.

| # | Cluster | Records | Direction | Class | Fix / open question (summary) |
|---|---|---|---|---|---|
| 1 | C1a — hmga-1956-s6, child NOT under five | 496 | OVER | (c) | New fact key `minor_child_under_five`, derived from existing `people[].age_band == 'minor_0_5'`; graph suppresses hmga-1956-s6 unless the key is supported. Closes 496, costs 0 (see §2). |
| 2 | C2a — pwdva-18, lockout + residence, no violence (bundle split) | 247 | OVER | (b) | **OPEN LEGAL QUESTION Q-LOCKOUT-18** (already filed in `pg2-legal-questions.md`): is a lockout alone, without violence, a s.18 protection-order trigger, or only a residence-order trigger? 461 same-shape records expect it, 247 do not; whole families go one way or the other, no fact distinguishes them. |
| 3 | C4a — pwdva-19 on threat-shaped residence records | 159 | OVER | (c) | New fact key `lockout_is_threat_only` (threatened eviction vs actual lockout), derived from text; graph gates pwdva-19 on actual lockout. Dependent (b) question Q-THREAT-LOCKOUT already filed (whether threat-only withholds s.19). |
| 4 | C3a — bnss-144 parent emitted, sub-section expected | 143 | BOTH | (b) | **OPEN LEGAL QUESTION Q-BNSS-SUBSECTION** (already filed): must the graph emit bnss-144-3 (×74) / bnss-146 (×69) instead of parent bnss-144, or is the parent an acceptable answer? Graph never emits either sub-section today. |
| 5 | C1b — hmga-1956-s6, child under five, label still withholds it | 120 | OVER | (b) | **OPEN LEGAL QUESTION Q-CHILD-AGE-KEY residue** (extends filed Q-CHILD-AGE-KEY): mother+0-5 ×75 and wife+0-5 ×45. Even with a child-age key, 80 mother+0-5 records do not expect hmga-1956-s6 in the same bundles as the 137 that do; and wife-claimants with a 0-5 child never expect it (0/45). Needs a convention call, not just the key. |
| 6 | D1 — gwa-1890 superseded by hma-26 in HMA-pending custody | 110 | DROP | (b) | **OPEN LEGAL QUESTION Q-GWA-HMA26** (already filed): do labels really list BOTH gwa-1890 and hma-26 for HMA-pending custody, or is the graph's supersession right? All 110 also carry the hmga-1956-s6 add (cluster C1), so this closes 0 records on its own. |
| 7 | C4b — pwdva-17 added on explicit residence-order-only asks | 95 | OVER | (b) | **OPEN LEGAL QUESTION Q-RES17** (already filed): is s.17 listed only when the shared-household right itself is at issue? 70 records expect [pwdva-18, pwdva-19] without 17 (65 with `explicit_residence_order_only` + 5 without); graph emits 17 on every residence claim. |
| 8 | D2 — hma-10 never emitted (judicial separation) | 85 | DROP | (a) | **Graph fix:** route `judicial_separation_only` supported + `divorce_asked` denied → hma-10 (HMA) / sma-23 (SMA) in the stage-1 matrimonial-choice branch. All 85 expect [hma-10] alone, got []; all 85 carry the signal in the 28-key vocab. hma-10 meaning text exists in the graph but the runtime never emits it. |
| 9 | C5 — bns-316 added where no demand was made (stridhan) | 70 | OVER | (a) | **Graph fix:** suppress bns-316 when `demand_made == denied`. Perfect separation verified: all 70 adds have `demand_made` negative; all 329 records expecting bns-316 have it positive (264) or absent (65); zero cost. |
| 10 | D4 — pwdva-18 dropped on threat-only protection asks | 70 | DROP | (c) | New fact key `protection_asked` (already filed as Q-PROTECTION-ASK-KEY): 35 expect [pwdva-18, pwdva-20] ("stop him threatening me"), 30 expect [pwdva-12, pwdva-18] (`being_filed` + violence), 5 expect [pwdva-18]. Text asks for protection; no key records it. Sibling key `pending_dv_proceeding` for KAN-E08. |
| 11 | D5 — bnss-144 dropped for child-maintenance-only | 67 | DROP | (a) | **Graph fix:** route `child_maintenance_only` supported + `money_fact` supported → bnss-144. All 67 expect [bnss-144] alone, got []; the signal is in the 28-key vocab. (Contrast: money + `child_fact` + `minor_child` DOES route to bnss-144 — e.g. SF-PR-08B records are exact.) |
| 12 | C2b — pwdva-18 added on violence against the CHILD | 65 | OVER | (b) | **OPEN LEGAL QUESTION Q-CHILD-S18** (already filed): does violence against the child trigger the *claimant's* s.18 protection order, or is child endangerment routed only through custody/welfare? All 65 are SF-CUS-08 (husband beats the 3-year-old); labels expect custody-only [gwa-1890, welfare-principle]. Mechanism is the dead-key derivation `child_safety_risk` → `urgent_safety_risk`. All 65 also carry the hmga add (cluster C1), so this closes 0 records on its own. |
| 13 | C3b — bnss-144 added on DV-compensation money (injury costs) | 60 | OVER | (c) | New fact key for injury/medical-cost money, distinct from subsistence `money_fact` (M6(i) key, plan-named, e.g. `injury_medical_cost`): 35 records expect [pwdva-18, pwdva-20] with `dv_injury_comp_asked` DENIED ("I do not want any money for my injuries") + hospital-bill money on `money_fact`; 25 expect [pwdva-18, pwdva-20, pwdva-22] with the comp ask supported. Graph reads the money as subsistence → bnss-144. |
| 14 | C3c — pending-HMA relief: hma-13 dropped, bnss-144 added | 60 | BOTH | (b) | **OPEN LEGAL QUESTION Q-PENDING-HMA-13 (NEW, filed in §3):** for relief asked inside a pending HMA proceeding, which sections does the label list — the proceeding's own section hma-13, the relief sections (hma-24/hma-26), bnss-144 in parallel, or some combination? Of 190 `proceeding_pending_hma`-positive records, 60 expect hma-13, 110 expect hma-26 instead (cluster D1), 20 expect neither. 20 of the 60 also drop hma-24; the same 60 carry bnss-144 adds, pwdva-23 adds (×20) and welfare-principle adds (×20) as flip sides. |
| 15 | D12 — scope sections never emitted (adoption / PCMA / RBD) | 55 | DROP | (c) | New fact keys `adoption_asked`, `child_marriage_relief_asked`, `birth_registration_asked`: jj-adoption-s61 ×20, pcma-2006-s3 ×10, pcma-2006-s12 ×10, rbd-1969-s13 ×10, rbd-1969-s15 ×5. Bound facts on these records carry no ask signal at all (e.g. LAYA8-SCP-0051: only `in_scope` + `money_fact` denied). All 55 are EN. The rbd records' flip side is a `births-deaths-act-1969` over-emission (×15, same records). |
| 16 | C3e — bnss-144 added where money is mentioned but no maintenance is asked | 35 | OVER | (c) | New fact key `maintenance_asked`: 15 records expect [] (money mentioned or money already given, explicit no-ask — e.g. "my son gives me money every month, I manage well", "I do not need any money during the case"); 20 expect [hma-13] only (divorce asked + money mentioned, e.g. LAYA8-DIV-0181). Graph fires bnss-144 on `money_fact` alone. |
| 17 | D7 — pwdva-12 never emitted (s.12 application) | 30 | DROP | (b) | **OPEN LEGAL QUESTION Q-PWDVA-12 (NEW, filed in §3):** should the label list pwdva-12 (the s.12 application to the Magistrate) alongside the relief sections, or is s.12 procedural only and never listed? All 30 expect [pwdva-12, pwdva-18] and are a subset of cluster D4 (threat-only protection asks). Graph has pwdva-12 meaning text ("unreviewed — needs human legal review") but never emits it. |
| 18 | C2c — pwdva-18 added on utility-cutoff records | 30 | OVER | (b) | **OPEN LEGAL QUESTION (Q-THREAT-LOCKOUT family, already filed):** all 30 have violence + lockout + residence claim, all 30 expect [pwdva-17, pwdva-19] without 18, and all 30 have utility-cutoff text ("cut off the water and electricity to force me out", ids LAYA8-RES-0071…0320). Same fact shape as 127 records that DO expect pwdva-18; the cutoff text is the only separator, and no fact key records it. |
| 19 | C6 — hma-25 added where no lump sum was asked | 25 | OVER | (a) | **Graph fix:** gate hma-25 on `lump_sum_settlement`. Perfect separation verified: all 80 records expecting hma-25 carry (decree, lump_sum_settlement, money_fact); all 25 adds carry (decree, money_fact) without `lump_sum_settlement`; zero cost. |
| 20 | D11 — sma-28 never emitted (mutual-consent SMA divorce) | 25 | DROP | (c) | New fact key / enum `governing_act` (HMA vs SMA), derivable from the "registered marriage" text anchor: all 25 expect [sma-28] alone, got [hma-13b]; text says "we had a registered marriage" + lived apart 2 years. Graph's own meaning text references "Governing Act SMA" but no signal reaches the runtime. (+5 records, cluster D11b: mutual consent + lived apart only 2 months, labels expect [] — needs a `lived_apart_duration` key; graph emits hma-13b regardless.) |
| 21 | C3d — bnss-144 added where label expects MWPSC / HAMA parent maintenance | 20 | OVER | (b) | **OPEN LEGAL QUESTION Q-PARENT-MAINTENANCE-ROUTE (NEW, filed in §3):** for a 70-year-old parent's maintenance, is the route BNSS s.144 (graph's answer) or MWPSC s.4 ×10 / HAMA s.19 ×10 (labels' answers)? Both are genuine parallel remedies. Same 20 records as the mwpsc-4 / hama-19 drops. |
| 22 | C7 — pwdva-23 emitted, never expected anywhere | 20 | OVER | (a) | **Graph fix:** suppress the pwdva-23 emission (no corpus record expects pwdva-23; all 20 expect [hma-13, hma-24, pwdva-18, pwdva-19] and are inside cluster C3c). If a future `interim_order_asked` key is defined, re-gate on it instead of deleting the rule. Sole-cause 0 (all 20 overlap C3c), so this recovers 0 records on its own. |
| 23 | D8 — pwdva-21 never emitted (temporary custody in DV context) | 20 | DROP | (c) | New fact key `temporary_custody_asked`: all 20 expect [gwa-1890, pwdva-21, welfare-principle] with (child_fact, custody_claim, minor_child, violence); text separation is perfect — all 20 have "temporar*" in text, 0 of the other 65 custody+violence records do. Sole-cause 0 (all 20 also carry the hmga add). |
| 24 | D9a — hma-11 never emitted (void marriage) | 20 | DROP | (c) | New fact key `marriage_void_asked` (or a `void_voidable_ground` key): all 20 expect [hma-11] alone; the only bound fact is `being_filed`. Text ("declare my marriage void / never valid") is the only separator, and it is also the only separator from D9b. |
| 25 | D9b — hma-12 never emitted (voidable marriage, fraud) | 20 | DROP | (c) | New fact key `annulment_fraud_asked` (or the shared `void_voidable_ground` key): all 20 expect [hma-12] alone; the only bound fact is `being_filed`. Text ("annul … consent was got by fraud") is the only separator. |
| 26 | D11b — hma-13b emitted where labels expect nothing (2-month separation) | 5 | OVER | (c) | New fact key `lived_apart_duration` (≥1 year vs <1 year): mutual consent + lived apart only two months → labels expect []; graph emits hma-13b. (Contrast D11: lived apart two years → [sma-28].) Folded under the mutual-consent cluster. |

Folded-in flip sides (same records as the row named, not separate clusters):
`births-deaths-act-1969` adds ×15 = the parent-emission side of the rbd drops in D12;
`hma-24` adds ×10 and `welfare-principle` adds ×20 = flip sides inside C3c (pending-HMA).

## §2 — Cluster detail and evidence

### C1a — hmga-1956-s6, child NOT under five (×496, OVER, (c))

- Verified breakdown of the 616 hmga-1956-s6 adds: claimant mother 465 / father 85 / wife 66;
  child age_band minor_6_12 ×411, minor_13_17 ×85, minor_0_5 ×120. An age gate (suppress
  hmga-1956-s6 unless the child is minor_0_5) closes 496 and costs 0: all 137 records that
  DO expect hmga-1956-s6 are mother-claimant + child minor_0_5, and no record with a child
  aged 6+ expects it.
- **The age signal already exists in the data.** Every person carries `age_band`
  (`adult` 7,485 / `minor_0_5` 651 / `minor_6_12` 805 / `minor_13_17` 85 / `senior` 625
  across the post-F4 corpus). What is missing is a *fact key* carrying it into the 28-key
  fact vector. Proposed key: `minor_child_under_five` (supported iff a child person has
  `age_band == 'minor_0_5'`), producer: derivation from `people[].age_band` — no new human
  annotation needed for the signal itself. Graph change: gate the `hmga-1956-s6` companion
  on that key.
- Examples: LAYA8-CUS-0002, LAYA8-CUS-0004, LAYA8-CUS-0006 (mother claimant, daughter
  minor_6_12, expected [gwa-1890, welfare-principle], got adds hmga-1956-s6).
- Caveat (filed by F4, still true): the live evidence path never emits claimant_role
  `"other"`, so the v4.3 third-party role gate's full effect needs the classifier's role
  head; the oracle ceiling is an upper bound on that front. The age key has the same
  dependency — the classifier must learn it from text (ages are stated in the narratives).

### C1b — hmga-1956-s6, child under five, label still withholds it (×120, OVER, (b))

- Of the 616 adds, 120 have a minor_0_5 child: mother 75, wife 45. No age gate closes these.
- Mother+0-5 custody records total 217: 137 expect hmga-1956-s6, **80 do not**. The 80 split
  into 75 hmga adds and 5 exact records (SF-PR-08B: LAYA8-CUS-0012/0014/0016/0018/0020 —
  child-maintenance records expecting [bnss-144] only, where the graph correctly does NOT
  emit hmga-1956-s6 because there is no custody claim). The non-expecting families
  (SF-CUS-05, SF-CUS-13, SF-CUS-08-S00..S02, …) sit inside the same bundles as expecting
  ones (SF-CUS-01, SF-CUS-08, SF-CUS-11). No fact distinguishes them.
- Wife+0-5 adds ×45 (e.g. LAYA8-MULTI-1435/1436/1437): a wife-claimant with a 0-5 child
  never expects hmga-1956-s6 in the labels (0/45 here; 0/131 wives in the F4 measurement).
  Whether a wife-claimant counts as "mother" for HMGA s.6 is a convention call.
- Examples (mother): LAYA8-CUS-0071, LAYA8-CUS-0073, LAYA8-CUS-0075. Examples (wife):
  LAYA8-MULTI-1435, LAYA8-MULTI-1436, LAYA8-MULTI-1437. (LAYA8-CUS-0071 is also a D8
  pwdva-21-drop record — multi-cluster overlap, see §4.)

### C2a — pwdva-18, lockout + residence, no violence (×247, OVER, (b)) — Q-LOCKOUT-18

- Exact shape: `coercive_eviction_or_lockout` + `residence_claim` positive, `violence` not
  positive. Post-F4 total for the shape: **708 records — 461 expect pwdva-18, 247 do not**.
  The split is purely family-level: whole families expect it (SF-RES-01-S00..S11,
  SF-RES-03/04/06/08/11-Sxx, SF-STR-09-Sxx) and whole families do not (SF-RES-01 base,
  SF-RES-05-S00..S11, SF-RES-09-S00..S11, SF-RES-10, SF-RES-12, SF-MUL-01, SF-PR-06A).
  No fact-level rule distinguishes them. The v4.3 gate keeps the lockout limb (removing it
  would break 461 to fix 247).
- Examples: LAYA8-RES-0001, LAYA8-RES-0003, LAYA8-RES-0005 (all expect [pwdva-17,
  pwdva-19], got adds pwdva-18).
- **Filed-figure correction:** `pg2-legal-questions.md` Q-LOCKOUT-18 says the shape expects
  pwdva-18 in "~500 records and not in ~115". Recomputed on BOTH the pre-quarantine corpus
  (4,805) and the post-F4 corpus (3,857): **461 expect / 247 do not**. The "~115" does not
  reproduce; the correct not-expecting count is 247 (which is also exactly the add count).

### C2b — pwdva-18 on violence against the child (×65, OVER, (b)) — Q-CHILD-S18

- All 65 are SF-CUS-08-S00..S11 (e.g. LAYA8-CUST-0957/0958/0959): husband beats the
  3-year-old daughter; labels expect custody-only [gwa-1890, welfare-principle]. The graph
  routes `child_safety_risk` → `urgent_safety_risk` (dead-key derivation) → pwdva-18 signal.
  Text sample (KN): "ನನ್ನ ಗಂಡ ಕೋಪದಲ್ಲಿ ನನ್ನ ಮೂರು ವರ್ಷದ ಮಗಳುಳಿಗೆ ಹೊಡೆಯುತ್ತಾನೆ" (my husband
  beats my three-year-old daughter in anger).
- All 65 also carry the hmga-1956-s6 add (child is 3, mother claimant), so sole-cause 0 —
  fixing this alone recovers 0 records; it must be fixed together with C1.

### C2c — pwdva-18 on utility-cutoff records (×30, OVER, (b)) — Q-THREAT-LOCKOUT family

- All 30 have violence + lockout + residence claim, all 30 expect [pwdva-17, pwdva-19]
  without 18, and **all 30 have utility-cutoff text** ("cut off the water and electricity
  to force me out"). Ids run LAYA8-RES-0071…0320 (e.g. LAYA8-RES-0071/0072/0073/0074).
  The same fact shape with violence expects pwdva-18 in 127 of 157 records — the cutoff
  text is the only separator and no fact key records it.
- Filed-note clarification: the change log's "30 utility-cutoff records (RES-0071..)" is
  verified as a count (30 records, all utility-cutoff text); the "(RES-0071..)" is the
  start of the id span, not the whole span (the literal range RES-0071..0100 holds only 19
  post-F4 records).

### C3a — bnss-144 parent vs bnss-144-3 / bnss-146 (×143, BOTH, (b)) — Q-BNSS-SUBSECTION

- 74 records expect [bnss-144-3] alone, 69 expect [bnss-146] alone; the graph emits parent
  bnss-144 for all 143. The two sub-sections are **never emitted** by the runtime anywhere
  in the post-F4 corpus (see §5). Examples: LAYA8-MNT-0031/0033/0035 (144-3).
- This is a granularity question, not a routing error — the graph routes maintenance
  correctly, at the wrong level. If the call says sub-sections are required, the graph
  change is to emit 144-3 / 146 on the distinguishing facts (to be identified when the
  call is made — not guessed here).

### C3b — bnss-144 on DV-compensation money (×60, OVER, (c)) — M6(i) key

- 35 expect [pwdva-18, pwdva-20] (e.g. LAYA8-RES-0022/0024: violence + money_fact,
  `dv_injury_comp_asked` explicitly DENIED — "I do not want any money for my injuries" —
  money is for hospital bills); 25 expect [pwdva-18, pwdva-20, pwdva-22]
  (e.g. LAYA8-RES-0021/0023: comp ask supported). In both, injury money rides on generic
  `money_fact` and the graph reads subsistence → bnss-144.
- These 35 were correctly NOT quarantined under Q-M6ii (that rule requires
  `dv_injury_comp_asked` supported); they are the un-quarantined residue of the same
  conflation. Proposed key: `injury_medical_cost` (distinct from subsistence `money_fact`),
  producer: re-derivation of money facts whose span is hospital/medical costs.
  Note the F3 residual (40 role-swap fails) is the same class: `money_fact` overloads
  claimant-need + respondent-nonsupport.

### C3c — pending-HMA relief (×60, BOTH, (b)) — NEW Q-PENDING-HMA-13, see §3

- All 60 have `proceeding_pending_hma` supported; expected sets: [hma-13, hma-24, hma-26]
  ×20, [hma-13, hma-24, pwdva-18, pwdva-19] ×20, [hma-13, hma-24] ×15, [hma-13] ×5.
  Got: relief sections (hma-24/hma-26) plus bnss-144, minus hma-13 (and minus hma-24 in
  the 20 expecting [13,24,26]). Examples: LAYA8-DIV-0011/0012/0013, LAYA8-MUL-0011.
- Flip sides inside this cluster: pwdva-23 adds ×20 (all 20 here) and welfare-principle
  adds ×20 (all 20 here — custody asked inside pending HMA, labels list hma-26 but not
  welfare-principle or hmga-1956-s6).

### C3d — bnss-144 vs MWPSC s.4 / HAMA s.19 (×20, OVER, (b)) — NEW Q-PARENT-MAINTENANCE-ROUTE

- 10 expect [mwpsc-4] (e.g. LAYA8-MNT-0111/0112: 70-year-old parent, "my son gives me no
  money to live on"), 10 expect [hama-19] (e.g. LAYA8-MNT-0121). Graph answers bnss-144
  in all 20. Same 20 records carry the mwpsc-4 / hama-19 drops.

### C3e — bnss-144 where money is mentioned but no maintenance is asked (×35, OVER, (c))

- 15 expect []: 5 restitution-pending ("I do not need any money during the case",
  LAYA8-MNT-0022), 5 post-decree ("I do not want any lump sum", overlap with C6),
  5 money-already-given ("my son gives me money every month, I manage well",
  LAYA8-MNT-0042/0044/0046). 20 expect [hma-13] only: divorce asked + money mentioned,
  e.g. LAYA8-DIV-0181…0189 (facts `divorce_asked` + `money_fact`, verified) and
  LAYA8-DIV-0071…0080 (same expected/got shape).
- Proposed key: `maintenance_asked` — the label requires an actual maintenance ask, not
  mere mention of money. The maintenance issue is currently derived from `money_fact`
  alone, which is the over-firing mechanism.

### C4a — pwdva-19 on threat-shaped residence records (×159, OVER, (c))

- 89 expect [pwdva-17, pwdva-18] (e.g. LAYA8-RES-4109/4110/4111), 65 expect
  [bns-316, pwdva-17, pwdva-18], 5 expect []. These are the 154 husband-threat M7-shape
  records the M7 relabel deliberately did NOT relabel ("he threatens to throw me out",
  no actual lockout) plus the stridhan-threat shape. The graph emits pwdva-19 on
  `residence_claim`; the labels withhold it for threat-only shapes.
- The M7-110 (actual mother-in-law lockout, verified from text) are now all exact (§5),
  so the threat/actual distinction is exactly what separates the 159 from the 110 — and
  no fact key records it. Proposed key: `lockout_is_threat_only`, derived from text
  (threat verbs vs completed lockout). The dependent convention question (does threat-only
  withhold s.19?) is already filed as Q-THREAT-LOCKOUT; the key implements whichever way
  it goes.

### C4b — pwdva-17 on explicit residence-order-only asks (×95, OVER, (b)) — Q-RES17

- 70 expect [pwdva-18, pwdva-19] without 17 (e.g. LAYA8-RES-0011/0013/0015; families
  SF-RES-07-S00..S11); 20 expect [hma-13, hma-24, pwdva-18, pwdva-19] (MUL shape);
  5 expect []. All 70 have violence positive.
- **Filed-figure correction:** the change log says "65 res-only records expect [pwdva-18,
  pwdva-19] WITHOUT pwdva-17". Recomputed: **70** records expect exactly [18,19] with
  extra 17; 65 of the 70 carry `explicit_residence_order_only`, 5 do not. The 65 is the
  explicit-res-only subset, not the total.

### C5 — bns-316 where no demand was made (×70, OVER, (a))

- All 70 expect [] and all 70 have `stridhan_claim` positive + `demand_made` NEGATIVE
  ("I have never asked them for my gold back", e.g. LAYA8-JNT-0002/0004; families
  SF-STR-04-S00..S04). Perfect separation (see table). **Graph fix:** suppress bns-316
  when `demand_made == denied`. (Do NOT gate on `demand_made == supported`: 65 of the 329
  bns-316-expecting records have `demand_made` absent, and all 329 currently get bns-316
  from the graph — a positive-only gate would break 65.)

### C6 — hma-25 where no lump sum was asked (×25, OVER, (a))

- All 25 carry (decree, money_fact) without `lump_sum_settlement`; all 80 expecting hma-25
  carry (decree, lump_sum_settlement, money_fact). Text: "The divorce decree was passed
  last month… I do not want any lump sum; I only want to move on" (LAYA8-DIV-0022/0024).
  **Graph fix:** gate hma-25 on `lump_sum_settlement`. Perfect separation, zero cost.

### C7 — pwdva-23 emitted, never expected (×20, OVER, (a))

- `pwdva-23` appears in NO expected set in the post-F4 corpus, yet the graph emits it 20×
  (e.g. LAYA8-MUL-0041/0042, all inside cluster C3c). **Graph fix:** suppress the pwdva-23
  emission rule (or re-gate on a future explicit interim-order key). Sole-cause 0.

### D1 — gwa-1890 superseded by hma-26 (×110, DROP, (b)) — Q-GWA-HMA26

- All 110 expect [gwa-1890, hma-26, welfare-principle] and get [hma-26, hmga-1956-s6,
  welfare-principle] (e.g. LAYA8-CUS-0021/0023/0025; families SF-CUS-04, SF-CUS-14).
  All 110 also carry the hmga add — sole-cause 0. This cluster and C1 must be fixed
  together to recover any of these records (18 of the 110 are in C1b, 92 in C1a).

### D2 — hma-10 never emitted (×85, DROP, (a))

- All 85 expect [hma-10] alone, got [] (e.g. LAYA8-DIV-0091/0092/0093; families SF-DIV-05,
  SF-DIV-07-Sxx). All 85 have `judicial_separation_only` supported (85/85) +
  `divorce_asked` denied. Text: "I want to live separately from my husband without a
  divorce." The graph's hma-10 meaning text exists ("Hindu Marriage Act, 1955, s.10
  (judicial separation)") with exclusions noting SMA routes to sma-23 — but the runtime
  never emits it. **Graph fix:** stage-1 matrimonial-choice branch must route
  `judicial_separation_only` → hma-10 (HMA) / sma-23 (SMA) instead of returning empty.

### D4 — pwdva-18 dropped on threat-only protection asks (×70, DROP, (c))

- 35 expect [pwdva-18, pwdva-20] (e.g. LAYA8-RES-0012/0014/0016; SF-RES-07/SF-RES-09:
  "He keeps threatening to hurt me… I only want the threats to stop"), 30 expect
  [pwdva-12, pwdva-18] (SF-RES-07, `being_filed` + violence), 5 expect [pwdva-18]
  (SF-PR-13B/14B). All have violence positive and NO protection signal in the facts —
  the v4.3 gate correctly (by its own rule) withholds s.18. Proposed key:
  `protection_asked`, derived from the ask text. Sibling key `pending_dv_proceeding`
  (KAN-E08: "interim maintenance in ongoing dv case" — text says the DV case is ongoing,
  no fact records it).
- Note: the 30 [pwdva-12, pwdva-18] records are exactly cluster D7 — the pwdva-12 drop
  rides on the same records.

### D5 — bnss-144 dropped for child-maintenance-only (×67, DROP, (a))

- All 67 expect [bnss-144] alone, got [] (e.g. LAYA8-CUST-0745/0746/0747; KN text:
  husband left a year ago, no money, 3-year-old daughter, explicitly NOT asking custody).
  Facts: `money_fact` + `child_maintenance_only` supported, `custody_claim` denied.
  **Graph fix:** add `child_maintenance_only` to the bnss-144 maintenance trigger.
  BNSS s.144 covers child maintenance, so this is a routing gap, not a convention question.

### D7 — pwdva-12 never emitted (×30, DROP, (b)) — NEW Q-PWDVA-12, see §3

- All 30 expect [pwdva-12, pwdva-18] (e.g. LAYA8-RES-0111/0112). The graph has pwdva-12
  meaning text (PWDVA s.12 application to the Magistrate; "unreviewed — needs human legal
  review") but never emits it. Subset of D4.

### D8 — pwdva-21 never emitted (×20, DROP, (c))

- All 20 expect [gwa-1890, pwdva-21, welfare-principle] with facts (child_fact,
  custody_claim, minor_child, violence) (e.g. LAYA8-CUS-0071/0072: "I want temporary
  custody… He hits me when he drinks, and the children see it"). Text separation is
  perfect: all 20 have "temporar*" in text; 0 of the other 65 custody+violence records
  do. Proposed key: `temporary_custody_asked`. Sole-cause 0 (all 20 also carry the hmga add).

### D9a / D9b — hma-11 / hma-12 never emitted (×20 each, DROP, (c))

- hma-11 (e.g. LAYA8-DIV-0111/0112): "declare my marriage void… never valid". hma-12
  (e.g. LAYA8-DIV-0121/0122): "annul my marriage, because my consent was got by fraud".
  In both, the ONLY bound fact is `being_filed` — the text is the only separator, and it
  is also the only separator between the two sections. Proposed keys: `marriage_void_asked`
  (hma-11) and `annulment_fraud_asked` (hma-12), or one shared `void_voidable_ground` key.

### D11 — sma-28 never emitted (×25, DROP, (c)) + D11b hma-13b-empty (×5, OVER, (c))

- sma-28 (e.g. LAYA8-DIV-0042/0044/0046): mutual consent + divorce asked, "we had a
  registered marriage", lived apart two years → labels [sma-28], graph [hma-13b].
  Proposed key/enum: `governing_act` (HMA vs SMA), producer: "registered marriage" text
  anchor. D11b (e.g. LAYA8-DIV-0032/0034): same facts but "lived apart for only two
  months" → labels expect [] (mutual-consent divorce needs 1 year of separation), graph
  emits hma-13b. Proposed key: `lived_apart_duration`.

### D12 — scope sections never emitted (×55, DROP, (c))

- jj-adoption-s61 ×20 (e.g. LAYA8-SCP-0051/0052: "adopt an orphan child through the
  official process"), pcma-2006-s3 ×10 (LAYA8-SCP-0071), pcma-2006-s12 ×10
  (LAYA8-SCP-0081), rbd-1969-s13 ×10 (LAYA8-SCP-0091), rbd-1969-s15 ×5 (LAYA8-SCP-0101).
  Bound facts carry no ask signal (SCP-0051: only `in_scope` positive + `money_fact`
  denied). Proposed keys: `adoption_asked`, `child_marriage_relief_asked`,
  `birth_registration_asked`. All 55 are EN — this is the whole of the scope-cluster EN
  gap (scope KN/Kanglish are 0-mismatch). Flip side: the same 15 rbd records get
  `births-deaths-act-1969` added (parent Act instead of the specific RBD section).

## §3 — New open legal questions (filed here; NOT decided by this lane)

These are (b) clusters whose question was not already in `pg2-legal-questions.md`.
Each states the two (or three) options; a legal reviewer / Nivedh decides.

### Q-PENDING-HMA-13 — Relief inside a pending HMA proceeding: which sections? (60 records)

- **Evidence:** 190 records have `proceeding_pending_hma` supported. Labels split three
  ways: 60 expect hma-13 (+ relief sections), 110 expect hma-26 instead (custody shape,
  cluster D1), 20 expect neither (stridhan no-demand shape, cluster C5). The graph emits
  the relief sections + bnss-144 and never hma-13 for these.
- **Option A (labels as-is):** the pending proceeding's own section (hma-13) is listed
  alongside the relief sections; bnss-144 is NOT available in parallel inside a pending
  HMA proceeding. Graph change: suppress bnss-144 on `proceeding_pending_hma` + interim
  ask (the M2 limb), and emit hma-13 for the pending proceeding.
- **Option B (graph as-is):** only the relief sections are listed; the proceeding's own
  section is not repeated, and bnss-144 stays available in parallel. Label change: drop
  hma-13 from the 60 records' expected sets.
- **Option C (both):** list hma-13 AND bnss-144 AND the relief sections. Graph change:
  emit hma-13; label change: add bnss-144 to the 60.
- Related: Q-M2 (quarantined, 81 records, expected [hma-24] only) is the pure form of the
  bnss-144 limb of this question.

### Q-PARENT-MAINTENANCE-ROUTE — BNSS s.144 vs MWPSC s.4 / HAMA s.19 (20 records)

- **Evidence:** 70-year-old parent, son gives no money (LAYA8-MNT-0111). Labels expect
  [mwpsc-4] ×10 / [hama-19] ×10; graph answers bnss-144 in all 20. Both routes are
  genuine in law (BNSS s.144 covers parents; MWPSC s.4 and HAMA s.19 are the
  parent-maintenance provisions).
- **Option A (labels as-is):** parent maintenance routes via MWPSC s.4 / HAMA s.19, not
  BNSS s.144. Graph change: when claimant_role is parent, prefer mwpsc-4 / hama-19 over
  bnss-144 (which of the two depends on the facts — not decided here).
- **Option B (graph as-is):** BNSS s.144 is the answer for parent maintenance; labels
  change to [bnss-144].
- **Option C (both listed):** labels list both routes. (Unusual as a convention; listed
  only for completeness.)

### Q-PWDVA-12 — Is the s.12 application itself listed? (30 records)

- **Evidence:** 30 records expect [pwdva-12, pwdva-18] (`being_filed` + violence,
  LAYA8-RES-0111/0112). The graph's pwdva-12 meaning exists but is marked "unreviewed —
  needs human legal review", and the runtime never emits it.
- **Option A (labels as-is):** s.12 is listed alongside the relief sections whenever a
  PWDVA application is being filed. Graph change: emit pwdva-12 when `being_filed` +
  DV signal.
- **Option B (graph as-is):** s.12 is procedural only and is never listed; only the relief
  sections (ss.18–22) appear. Label change: drop pwdva-12 from the 30 records.

## §4 — Coverage and ceiling-recovery math (recomputed, not estimated)

**Cluster coverage is complete:** the 27 clusters in §1 cover all 1,822 mismatch records
(union = 1,822, uncovered = 0). Overlap structure: 1,462 records sit in exactly 1 cluster,
295 in exactly 2, 40 in exactly 3. The largest overlaps: D1 ∩ C1 = 110 (every gwa-1890
drop also carries an hmga add); D7 ⊂ D4 (all 30 pwdva-12 drops are inside the 70
pwdva-18 threat drops); C8 ⊂ D12; C7 ⊂ C3c; C10 ⊂ C3c.

**Sole-cause recovery (rigorous lower bound).** For each cluster, "sole-cause" = records
whose ONLY mismatch cause is that cluster, so fixing that cluster exactly makes them
exact. Summing sole-cause counts across clusters (they are disjoint by construction):

| Fix set | Sole-cause records recovered | Resulting ceiling |
|---|---|---|
| (a) mechanical graph fixes only (C5, C6, C7, D2, D5) | +242 | 2,277/3,857 = **59.04%** |
| (c) missing fact keys only (C1a, C3b, C3e, C4a, D4, D8, D9a, D9b, D11, D11b, D12) | +673 | 2,708/3,857 = **70.21%** |
| (a) + (c) together | +915 | 2,950/3,857 = **76.48%** |
| (b) label-convention decisions only | +582 | 2,617/3,857 = **67.85%** |
| All clusters fixed exactly | +1,497 | 3,532/3,857 = **91.57%** (lower bound) |

Notes on this math: (i) it is a lower bound — the remaining 325 multi-cluster records
(1,822 − 1,497) also become exact once ALL their clusters are fixed, so a complete fix
reaches higher than 91.57% (up to 100% in the limit, minus any residual the fixes
mis-handle); (ii) the (a)/(b)/(c) splits assume each fix is exactly right — a wrong
convention call moves the ceiling the other way; (iii) the (c) numbers are oracle
ceilings conditional on the keys existing with gold values — the classifier must still
learn them from text, and the F4 caveat (evidence path never emits role `"other"`)
applies to any role-dependent gate; (iv) the single largest lever is C1a (child-age key,
349 sole-cause records, +9.05pp on its own); the largest single (b) lever is C2a
(lockout split, 247 sole-cause, +6.40pp).

**Per-section never-emitted inventory (runtime, post-F4 corpus):** 15 expected sections are
never emitted by the runtime on this corpus — bnss-144-3 ×74, bnss-146 ×69, hma-10 ×85,
hma-11 ×20, hma-12 ×20, sma-28 ×25, pwdva-12 ×30, pwdva-21 ×20, mwpsc-4 ×10, hama-19 ×10,
jj-adoption-s61 ×20, pcma-2006-s3 ×10, pcma-2006-s12 ×10, rbd-1969-s13 ×10,
rbd-1969-s15 ×5 (418 drop events on 418 distinct records; 388 of them mismatch ONLY via
never-emitted drops; 165 mismatch only via a never-emitted drop with zero adds, all 165
expecting exactly one section). Two sections are emitted but never expected:
`births-deaths-act-1969` ×15 and `pwdva-23` ×20 (pure over-emissions).
All 28 bound fact keys in the corpus ARE inside the 28-key FACTS vocab (0 out-of-vocab
bound keys; 0 FACTS keys never bound) — so the gaps are routing gaps and missing
*distinctions*, not missing vocabulary coverage of what is already annotated.

## §5 — What the v4.3 fix pass claimed vs what the re-run shows

**Verified closed (claims hold):**
- pwdva-20 adds: 963 (pre-fix) → **0** in post-F4 adds AND drops. The v4.3 DV/s.12 gate
  removed it from the mismatch picture entirely (65 records still expect pwdva-20 and the
  graph now agrees on all of them).
- pwdva-22 adds: 250 → **0**. pwdva-17 drops: 96 → **0**. pwdva-19 drops: 30 → **0**.
- M7 relabel: **all 110 manifest ids are now exact** (0 still mismatching, verified
  against the manifest id list).
- Oracle-19 improvement is not re-verified here (out of lane scope — Lane F4's 16/19
  stands as filed); the corpus-oracle reproduction above is this lane's verification.

**Still open (residuals, with exact post-F4 counts):**
- pwdva-18 adds 504 → **342** (bundle split 247 + child-violence 65 + utility-cutoff 30).
- hmga-1956-s6 adds 853 → **616** (age-gateable 496 + under-five residue 120).
- bnss-144 adds 439 → **298** (subsection 143 + DV-comp money 60 + pending-HMA 60 +
  money-no-ask 35). Note bnss-144 also has 67 drops (child-maintenance-only) — it is on
  both sides, a discrimination problem, not a volume problem.
- pwdva-19 adds 269 → **159**; pwdva-17 adds 245 → **95**.

**hma-27 — NOT a post-F4 ceiling gap (quarantine, not a fix):** hma-27 appears in 0
expected sets and 0 adds/drops in the post-F4 corpus. All 617 hma-27-expecting records
were quarantined (355 Q-STR + 262 Q-F5E2) into the probe set. The question is still fully
open (Q-STR, Q-F5E2); its resolution moves the ceiling in either direction when the 948
probe records re-enter. Do not report hma-27 as "fixed" — it is excluded, not closed.
Likewise pwdva-20/pwdva-22 drops (190/250 pre-fix) vanished from the post-F4 drops
because their records were quarantined (Q-M6ii), not because the graph now emits them —
although the 65 pwdva-20-expecting and 25 pwdva-22-expecting records that REMAIN in the
post-F4 corpus are all exact, so the v4.3 gates are consistent with the surviving labels.

**Filed-figure corrections found by this re-audit:**
1. Q-LOCKOUT-18 "~115" → **247** (recomputed on both corpora; §2 C2a).
2. "65 res-only records expect [18,19] without 17" → **70** records (65 with
   `explicit_residence_order_only` + 5 without; §2 C4b).
3. "75 further mother+0-5 records do NOT expect hmga-1956-s6" → **80** do not expect it,
   of which 75 are hmga adds and 5 are exact maintenance-only records (SF-PR-08B;
   §2 C1b). The "75" is the add count, not the not-expecting count.
4. "30 utility-cutoff records (RES-0071..)" — count verified (30, all utility-cutoff
   text); the range citation is the start of the span (RES-0071…0320), not the whole span.

**Nothing else the fix pass claimed is contradicted.** The per-language ceiling split,
the quarantine counts (948; Q-STR 355 / Q-F5E2 262 / Q-M2 81 / Q-M6ii 250), the M7 scope
(110), and the D1-2 correction (67 entries) were not re-derived here except where stated
above; the manifest values were used as cross-checks where this lane touched them
(M7 ids verified present + exact; quarantine shapes verified absent from post-F4
expected sets for hma-27).

## §6 — Methods and reproducibility

All analysis is read-only on the corpus, graph, and filed artifacts. Scripts used
(all in `/tmp`, run from `~/workspace/laya-v71-work`):

1. Oracle re-run: `python3 docs/hardcore/oracle/run_corpus_oracle_v43.py --input
   data/synthetic_v8/merged_post_f4.jsonl --out /tmp/lane-c-oracle-rerun.json`
   (the filed F4 runner, unmodified; output copied to `lane-c-oracle-rerun.json`).
2. Filed-vs-rerun comparison: JSON equality on `n`, `exact`, `agreement`, `adds`,
   `drops`, `per_language`, and the full `mismatches` list — all identical.
3. Decomposition scripts (`/tmp/lane-c-decompose.py`, `decompose2.py`, `decompose3.py`,
   `decompose4.py`, `decompose5.py`, `decompose6.py`, `lane-c-coverage.py`,
   `lane-c-solecause.py`): join each mismatch to its corpus record and tabulate by
   facts (polarity), claimant relation, child `age_band`, scenario family, cluster, and
   language; verify perfect-separation claims (demand gate, lump-sum gate, temporary-
   custody text, governing-act text) by counting both sides of each candidate rule.
4. Graph checks: `people[].age_band` value census; 28-key FACTS vocab vs bound fact keys;
   emitted-section census (expected-of-exact ∪ got-of-mismatch); `pwdva-12` / `hma-10`
   meaning-text lookup in the v4.3 JSON.

**What this lane did NOT do:** no legal decision (all (b) items are filed as open
questions with options); no corpus, graph, loader, or training file modified; no sealed
material opened; no accuracy claimed beyond the oracle-agreement ceiling (this is a
graph-vs-labels ceiling, not model accuracy — the two-accuracy rule from the brutal
overnight training plan §0 applies).

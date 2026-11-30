# Open legal questions — Laya 10x accuracy push (consolidated)

- **Lane:** Fix Lane 1 (P0), 2026-11-30
- **Status: NONE DECIDED.** This file consolidates the open questions
  from Lane F §6 (`docs/hardcore/gap-hunt-10x/lane-f.md`), Lane C §3,
  and the already-filed `docs/hardcore/pg2-legal-questions.md` (Lane F4,
  2026-11-29) into one list for Nivedh / a legal reviewer. **No
  decision, no relabelling, no graph change on any (b) cluster is made
  here or on the strength of this file.**
- **Why it matters:** the (b)-class clusters total **582 sole-cause
  records** — deciding them one way moves the oracle ceiling to
  **67.85%** (2,617/3,857) from 52.76%; deciding them the wrong way
  moves it the other way (Lane F §1.3 C12, partially verified — the
  arithmetic is verified, the full sole-cause assignment was not
  independently re-derived by Lane F). The four quarantined clusters
  (Q-STR / Q-F5E2 / Q-M2 / Q-M6ii, **948 records**) sit in
  `data/synthetic_v8/quarantine_probe.jsonl` and stay quarantined
  until decided.
- **Counts** are post-F4 corpus counts (`merged_post_f4.jsonl`,
  n=3,857) unless marked otherwise; "sole-cause" = records whose only
  mismatch cause is that cluster (Lane C §4).

---

## Q-LOCKOUT-18 — Lockout alone (no violence): pwdva-18 or not?

- **Affected:** **247** records (pwdva-18 adds, cluster C2a;
  sole-cause 247 — the largest single (b) lever, +6.40pp). The fact
  shape (lockout + residence claim, violence not positive) totals
  **708** records: **461 expect pwdva-18, 247 do not**. Whole families
  go one way or the other (expect: SF-RES-01-S00..S11, SF-RES-03/04/
  06/08/11-Sxx, SF-STR-09-Sxx; do not: SF-RES-01 base, SF-RES-05/
  S00..S11, SF-RES-09-S00..S11, SF-RES-10/12, SF-MUL-01, SF-PR-06A);
  no fact distinguishes them. E.g. LAYA8-RES-0001/0003/0005 (expect
  [pwdva-17, pwdva-19], got pwdva-18 added).
- **Option A (graph as-is):** a lockout alone IS a s.18
  protection-order trigger. Labels change: add pwdva-18 to the 247.
- **Option B (labels as-is):** a lockout alone is only a
  residence-order trigger (ss.17/19). Graph change: remove the lockout
  limb from the pwdva-18 signal (breaks 461 records to fix 247 — the
  v4.3 gate deliberately kept the limb for this reason).
- **Filed source:** `pg2-legal-questions.md` (filed figure corrected
  by Lane C: "~115" not-expecting → **247**, recomputed on both
  corpora); Lane C §2 C2a; Lane F §3 G4, §6.

## Q-CHILD-S18 — Violence against the child: the claimant's s.18?

- **Affected:** **65** records (pwdva-18 adds, cluster C2b;
  sole-cause 0 — all 65 also carry the hmga-1956-s6 add, so this
  closes nothing on its own and must be fixed together with C1).
  All 65 are SF-CUS-08-S00..S11 (e.g. LAYA8-CUST-0957/0958/0959):
  husband beats the 3-year-old daughter; labels expect custody-only
  [gwa-1890, welfare-principle]. Mechanism: the dead-key derivation
  `child_safety_risk` → `urgent_safety_risk` fires the pwdva-18
  signal.
- **Option A (graph as-is):** violence against the child triggers the
  *claimant's* s.18 protection order (child danger = urgent safety
  for the claimant). Labels change: add pwdva-18 to the 65.
- **Option B (labels as-is):** child endangerment routes only
  through custody/welfare, not the claimant's s.18. Graph change:
  stop the `child_safety_risk` → `urgent_safety_risk` derivation
  from firing the s.18 signal.
- **Filed source:** `pg2-legal-questions.md`; Lane C §2 C2b; Lane F
  §3 G4, §6.

## Q-THREAT-LOCKOUT — Threat-only: lockout for ss.18/19 purposes?

- **Affected:** three shapes sharing one annotation question —
  **159** records (cluster C4a: threat-only residence records where
  the graph emits pwdva-19; 89 expect [pwdva-17, pwdva-18], 65 expect
  [bns-316, pwdva-17, pwdva-18], 5 expect []; e.g.
  LAYA8-RES-4109/4110/4111, "he threatens to throw me out", no
  actual lockout) + **70** records (cluster D4: threat-only
  protection asks where the graph drops pwdva-18; 35 expect
  [pwdva-18, pwdva-20], 30 expect [pwdva-12, pwdva-18], 5 expect
  [pwdva-18]) + **30** records (cluster C2c: utility-cutoff records,
  LAYA8-RES-0071…0320, violence + lockout, all expect [pwdva-17,
  pwdva-19] WITHOUT pwdva-18; the same fact shape with violence
  expects pwdva-18 in 127 of 157 records — the cutoff text is the
  only separator and no fact key records it).
- **Option A:** a threat counts as a lockout (threat-only shapes get
  the lockout sections). The 30 utility-cutoff records' missing
  pwdva-18 still needs explaining under this option.
- **Option B:** a threat does NOT count as a lockout — threat-only
  withholds s.19 (and the s.18 treatment follows the D4 key). The
  proposed `lockout_is_threat_only` key implements whichever way
  this goes.
- **Filed source:** `pg2-legal-questions.md` (154 M7-shape + 70 + 30);
  Lane C §2 C4a / C2c / D4; Lane F §3 G4, §6.

## Q-RES17 — s.17 listed only when the shared-household right itself is at issue?

- **Affected:** **95** records (pwdva-17 adds, cluster C4b). **70**
  expect [pwdva-18, pwdva-19] without 17 (e.g. LAYA8-RES-0011/0013/
  0015; families SF-RES-07-S00..S11; 65 of the 70 carry
  `explicit_residence_order_only`, 5 do not); 20 expect [hma-13,
  hma-24, pwdva-18, pwdva-19]; 5 expect []. The graph emits 17 on
  every residence claim.
- **Option A (labels as-is):** s.17 is listed only when the
  shared-household right itself is at issue. Graph change: gate
  pwdva-17 on that distinction (NOT simply on
  `explicit_residence_order_only` — that would break B-189, which
  expects 17 present in a residence-only ask).
- **Option B (graph as-is):** s.17 accompanies every residence
  claim. Labels change: add pwdva-17 to the 70.
- **Filed source:** `pg2-legal-questions.md` (filed "65" corrected by
  Lane C to **70**); Lane C §2 C4b; Lane F §3 G4, §6.

## Q-BNSS-SUBSECTION — Parent bnss-144 vs bnss-144-3 / bnss-146

- **Affected:** **143** records (cluster C3a; BOTH adds + drops).
  **74** expect [bnss-144-3] alone, **69** expect [bnss-146] alone;
  the graph emits parent bnss-144 for all 143. Neither sub-section
  is ever emitted by the runtime anywhere in the post-F4 corpus.
  E.g. LAYA8-MNT-0031/0033/0035 (144-3).
- **Option A (labels as-is):** the sub-sections are required. Graph
  change: emit 144-3 / 146 on the distinguishing facts (to be
  identified when the call is made — not guessed here).
- **Option B (graph as-is):** the parent bnss-144 is an acceptable
  answer. Labels change: collapse the 143 to parent bnss-144.
- **Filed source:** `pg2-legal-questions.md`; Lane C §2 C3a; Lane F
  §3 G5, §6.

## Q-PENDING-HMA-13 — Relief inside a pending HMA proceeding: which sections?

- **Affected:** **60** records (cluster C3c; BOTH). Of 190
  `proceeding_pending_hma`-positive records: 60 expect hma-13 (+
  relief sections: [hma-13, hma-24, hma-26] ×20, [hma-13, hma-24,
  pwdva-18, pwdva-19] ×20, [hma-13, hma-24] ×15, [hma-13] ×5), 110
  expect hma-26 instead (cluster D1), 20 expect neither. The graph
  emits the relief sections + bnss-144 and never hma-13 for these.
  E.g. LAYA8-DIV-0011/0012/0013, LAYA8-MUL-0011.
- **Option A (labels as-is):** the pending proceeding's own section
  (hma-13) is listed alongside the relief sections; bnss-144 is NOT
  available in parallel inside a pending HMA proceeding. Graph
  change: suppress bnss-144 on `proceeding_pending_hma` + interim
  ask, emit hma-13.
- **Option B (graph as-is):** only the relief sections are listed;
  the proceeding's own section is not repeated, and bnss-144 stays
  available in parallel. Label change: drop hma-13 from the 60.
- **Option C (both):** list hma-13 AND bnss-144 AND the relief
  sections. Graph change: emit hma-13; label change: add bnss-144
  to the 60.
- **Related:** Q-M2 (quarantined, 81 records, expected [hma-24]
  only) is the pure form of the bnss-144 limb of this question.
- **Filed source:** Lane C §3 (NEW, filed by Lane C); Lane F §3 G5,
  §6.

## Q-PARENT-MAINTENANCE-ROUTE — BNSS s.144 vs MWPSC s.4 / HAMA s.19

- **Affected:** **20** records (cluster C3d; OVER). 10 expect
  [mwpsc-4] (e.g. LAYA8-MNT-0111/0112: 70-year-old parent, "my son
  gives me no money to live on"), 10 expect [hama-19] (e.g.
  LAYA8-MNT-0121). The graph answers bnss-144 in all 20. Both routes
  are genuine parallel remedies in law (BNSS s.144 covers parents;
  MWPSC s.4 and HAMA s.19 are the parent-maintenance provisions).
- **Option A (labels as-is):** parent maintenance routes via MWPSC
  s.4 / HAMA s.19, not BNSS s.144. Graph change: when the claimant
  role is parent, prefer mwpsc-4 / hama-19 over bnss-144 (which of
  the two depends on the facts — not decided here).
- **Option B (graph as-is):** BNSS s.144 is the answer for parent
  maintenance. Labels change to [bnss-144].
- **Option C (both listed):** labels list both routes. (Unusual as a
  convention; listed only for completeness.)
- **Filed source:** Lane C §3 (NEW, filed by Lane C); Lane F §3 G10,
  §6.

## Q-PWDVA-12 — Is the s.12 application itself listed?

- **Affected:** **30** records (cluster D7; DROP; a subset of D4).
  All 30 expect [pwdva-12, pwdva-18] (e.g. LAYA8-RES-0111/0112,
  `being_filed` + violence). The graph has pwdva-12 meaning text
  ("unreviewed — needs human legal review") but never emits it.
- **Option A (labels as-is):** s.12 is listed alongside the relief
  sections whenever a PWDVA application is being filed. Graph
  change: emit pwdva-12 when `being_filed` + DV signal.
- **Option B (graph as-is):** s.12 is procedural only and is never
  listed; only the relief sections (ss.18–22) appear. Label change:
  drop pwdva-12 from the 30.
- **Filed source:** Lane C §3 (NEW, filed by Lane C); Lane F §3 G10,
  §6.

## Q-GWA-HMA26 — Both gwa-1890 and hma-26 for HMA-pending custody?

- **Affected:** **110** records (cluster D1; DROP; sole-cause 0 —
  all 110 also carry the hmga-1956-s6 add, so this closes 0 records
  on its own and must be fixed together with C1). All 110 expect
  [gwa-1890, hma-26, welfare-principle] and get [hma-26,
  hmga-1956-s6, welfare-principle] (e.g. LAYA8-CUS-0021/0023/0025;
  families SF-CUS-04, SF-CUS-14).
- **Option A (labels as-is):** both sections are listed for
  HMA-pending custody. Graph change: stop superseding gwa-1890 with
  hma-26 (`superseded_by_hma26_pending`) when an HMA proceeding is
  pending.
- **Option B (graph as-is):** the supersession is right and the
  labels over-list. Labels change: drop gwa-1890 from the 110.
- **Filed source:** `pg2-legal-questions.md`; Lane C §2 D1; Lane F
  §3 G2, §6.

## Q-CHILD-AGE-KEY residue — mother+0–5 split families; wife-claimant 0/45

- **Affected:** **120** records (cluster C1b; OVER). Of the 616
  hmga-1956-s6 adds, 120 have a minor_0_5 child: mother 75, wife 45.
  No age gate closes these. Mother+0-5 custody records total 217:
  **137 expect hmga-1956-s6, 80 do not** (75 hmga adds + 5 exact
  records, SF-PR-08B: LAYA8-CUS-0012/0014/0016/0018/0020 —
  child-maintenance records expecting [bnss-144] only, where the
  graph correctly does NOT emit hmga-1956-s6 because there is no
  custody claim). The non-expecting families (SF-CUS-05, SF-CUS-13,
  SF-CUS-08-S00..S02, …) sit inside the same bundles as expecting
  ones (SF-CUS-01, SF-CUS-08, SF-CUS-11); no fact distinguishes
  them. Wife-claimant + 0-5 child: **0/45 expect** hmga-1956-s6
  here (0/131 wives in the F4 measurement). E.g. mother:
  LAYA8-CUS-0071/0073/0075; wife: LAYA8-MULTI-1435/1436/1437.
- **Option A:** the mother+0-5 split is a label-convention
  difference to be settled family by family (which bundles expect
  hmga-1956-s6 and which do not), and a wife-claimant counts / does
  not count as "mother" for HMGA s.6 — the call decides both.
- **Option B:** the split is a labelling error to be corrected one
  way across all 217 mother+0-5 records (uniform rule), with the
  wife-claimant question answered as part of the same rule.
- **Note:** the `minor_child_under_five` key (derived from
  `people[].age_band == 'minor_0_5'`) closes the other 496 hmga adds
  (C1a, sole-cause 349, +9.05pp) without any legal call; this
  question is only the 120-record residue. The key is (c), the
  residue is (b).
- **Filed source:** `pg2-legal-questions.md` Q-CHILD-AGE-KEY (filed
  "75 further mother+0-5 do NOT expect" corrected by Lane C to
  **80**); Lane C §2 C1a/C1b; Lane F §3 G2, §6.

## Q-STR — Stridhan → hma-27 vs bns-316 (QUARANTINED)

- **Affected:** **355** records in `quarantine_probe.jsonl` (of 617
  hma-27-expecting records quarantined in total; the other 262 are
  Q-F5E2). Stridhan (gold/cash/gifts given at marriage, held by the
  husband's family) sold or withheld AND an HMA proceeding pending.
  Includes 85 records expecting BOTH bns-316 and hma-27 (sold +
  pending divorce, all EN). The corpus expects hma-27 in 617
  records; hma-27 appears in **0** post-F4 expected sets.
- **Question:** does HMA s.27 apply alongside BNS s.316, or is
  s.316 alone the remedy? The graph's hma-27 meaning is joint-only
  (D1-2 correction), and its `meaning.exceptions` warns the record
  treats s.27 as the Stridhan-return remedy while the section text
  covers only property belonging JOINTLY to both spouses.
- **Option A:** solely-owned Stridhan is NOT within s.27's text.
  The 355 records' hma-27 expectations are wrong; the cluster
  re-enters training as bns-316-only.
- **Option B:** s.27 applies (on some reading) alongside bns-316.
  The cluster re-enters as labelled.
- **Settled boundary (not this question):** D1-A settles *when* s.27
  can be applied (application during pendency, verified from FAO
  (FC) 29/2022, HP HC, 31 Dec 2025) — not *what property* it covers.
  Also open in the same area: the corpus labels contradict by
  language (OD-3: EN routes stridhan→hma-27, KN/Kanglish→bns-316),
  and the live runtime routes stridhan to bns-316 even in English
  (Lane A: hma-27 fired 1/6 gold cases; Lane B: 0/13) — any
  resolution must also settle the cross-language routing, not just
  the section.
- **Filed source:** `pg2-legal-questions.md`; Lane C §5; Lane F §3
  G6, §6. **No hma-27 training or relabelling until decided**
  (Lane F §5 item 3).

## Q-F5E2 — "Property acquired after marriage" → hma-27? (QUARANTINED)

- **Affected:** **262** records in `quarantine_probe.jsonl`. A flat
  bought jointly during the marriage, both names on the papers, both
  paid; divorce pending; wife wants her share decided with the
  divorce. The label expects hma-27.
- **Question:** s.27 on its text covers property "presented at or
  about the time of marriage" — does property acquired DURING the
  marriage (not at/about the time of marriage) fall within it? The
  graph's hma-27 meaning (joint-only, corrected D1-2) fits the
  *joint* ownership, but the tension is about *acquisition time*.
- **Option A:** acquisition during the marriage is within s.27.
  The cluster re-enters as labelled.
- **Option B:** s.27 covers only property presented at/about the
  time of marriage. The 262 records' hma-27 expectations are wrong;
  the cluster re-enters without hma-27.
- **Filed source:** `pg2-legal-questions.md`; Lane C §5; Lane F §3
  G6, §6. **No hma-27 training or relabelling until decided.**

## Q-M2 — bnss-144 exclusivity for a pending-HMA interim ask (QUARANTINED)

- **Affected:** **81** records in `quarantine_probe.jsonl`.
  Expected == [hma-24] only, with a pending HMA proceeding +
  interim maintenance asked + money_fact. The runtime additionally
  emits bnss-144 (subsistence maintenance) — oracle-19 F1-E3 shows
  the same shape (+bnss-144).
- **Question:** is bnss-144 available in parallel with an
  interim-maintenance ask inside a pending HMA proceeding, or is
  hma-24 exclusive there?
- **Option A:** hma-24 is exclusive inside a pending HMA
  proceeding. Graph change: suppress bnss-144 on
  `proceeding_pending_hma` + interim ask.
- **Option B:** bnss-144 is available in parallel. Labels stay
  [hma-24] only only if the convention says the parallel route is
  not listed — otherwise labels add bnss-144.
- **Related:** Q-PENDING-HMA-13 (this is its pure bnss-144 limb).
- **Filed source:** `pg2-legal-questions.md`; Lane C §3/§5; Lane F
  §6.

## Q-M6ii — pwdva-22 vs pwdva-20 for injury-compensation asks (QUARANTINED)

- **Affected:** **250** records in `quarantine_probe.jsonl`.
  `dv_injury_comp_asked` supported; label expects pwdva-20
  (monetary relief) WITHOUT pwdva-22 (compensation for injuries
  from DV). The runtime emits both (pwdva-22 fires on violence +
  dv_comp ask). Oracle-19 F4-E2 shows the same shape (+bnss-144,
  +pwdva-22).
- **Question:** is pwdva-22 the correct companion whenever
  DV-injury compensation is asked, or is there a shape where s.20
  monetary relief is the remedy and s.22 compensation is not?
- **Option A:** pwdva-22 always accompanies a DV-injury
  compensation ask. Labels change: add pwdva-22 to the 250.
- **Option B:** s.20 alone is the remedy for some such shape.
  Graph change: gate pwdva-22 on the distinguishing facts (to be
  identified when the call is made).
- **Note:** M6(i) (the 70 threat cases / protection_asked gap) is a
  different, fact-key question — see Q-PROTECTION-ASK-KEY. The 35
  C3b records (injury money, `dv_injury_comp_asked` explicitly
  DENIED) were correctly NOT quarantined under Q-M6ii.
- **Filed source:** `pg2-legal-questions.md`; Lane C §2 C3b / §5;
  Lane F §6.

## PC-5 — hma-13b: distinct emittable section or variant of hma-13?

- **Affected:** no single corpus-cluster count; the confusion is
  measured on real sets. Classifier confusions: hma-13b→hma-13 ×3
  (Brutal); frozen synthetic sole miss SYN-VA-0105 is hma-13b
  predicted vs hma-13 expected; Kaanoon hma-13b missed 3, hma-13
  missed 4; Brutal hma-13 missed 12, hma-13b missed 4; 16-Q hma-13
  missed 2; gated-in-GT hma-13 ×9 (8 Brutal + H5). Lane D Tier 1
  cluster 6 (600 divorce records) is gated on this decision.
- **Question:** settle whether hma-13b is a distinct emittable
  section or a variant of hma-13, then relabel consistently.
- **Option A:** hma-13b is a distinct section (mutual-consent
  divorce). Keep it as a separate label; train the 13/13b
  distinction (contested vs mutual-consent shapes).
- **Option B:** hma-13b is a variant of hma-13. Collapse the labels
  to hma-13 (relabel all hma-13b expectations) and remove hma-13b
  as a separate emittable section.
- **Filed source:** Lane D §6 cluster 6 (diagnosis §8, still open);
  Lane F §3 G8, §4 P1/P3, §6. **Divorce data (600 records) must not
  be built until this is decided** (Lane F §4 P3 item 6).

## Q-PROTECTION-ASK-KEY — Dedicated `protection_asked` / pending-DV-proceeding key

- **Affected:** **70** records (cluster D4: threat-only protection
  asks where the graph drops pwdva-18; 35 expect [pwdva-18,
  pwdva-20], 30 expect [pwdva-12, pwdva-18], 5 expect [pwdva-18])
  + Kaanoon E28 (empty-expected-set) and KAN-E08 (text says the DV
  case is already ongoing, but no fact key records a pending DV
  proceeding, so pwdva-20 was gated out there).
- **Question (for the schema owner / coordinator, not a pure legal
  call):** add a `protection_asked` fact key (and sibling
  `pending_dv_proceeding` key)? The pwdva-18 gate's signal is
  currently a proxy (lockout / stay / dv_comp / residence claim /
  urgent safety) because no dedicated protection-ask or
  s.12-application key exists.
- **Option A:** add `protection_asked` (+ `pending_dv_proceeding`),
  derived from the ask text; the gate then keys on it.
- **Option B:** do not add the key; keep the proxy signal and accept
  the D4 drops as a known gap.
- **Filed source:** `pg2-legal-questions.md`; Lane C §2 D4; Lane F
  §3 G4, §6.

## A — `gwa-1890` companion convention (Lane A judgment call)

- **Affected:** Lane A authored set (32 questions, rule-based):
  `gwa-1890` is a false positive on **12/32** questions under Lane
  A's filed gold. Lane A's gold treats `gwa-1890` as the
  guardianship-appointment route (third-party / non-HMA /
  removal-abroad / interim), following Kaanoon E01 (plain parent
  custody in an HMA proceeding → no gwa-1890) and the v4.3
  role-distinguishing philosophy. The live graph instead emits it as
  a universal custody companion (v3_bundled: `gwa-1890` +
  `hmga-1956-s6` + `welfare-principle` for any `custody_claim`).
- **Option A (Lane A gold as-is):** the companion is wrong; exact
  rate **4/32 (12.5%)** stands.
- **Option B (companion convention adopted):** an extra `gwa-1890`
  is forgiven wherever custody is asked (extra forgiven only where
  it is not in gold — a naive remove-from-got gives 5, because
  A07/A27 have `gwa-1890` in gold). Exact rate **7/32 (21.9%)**.
- **Not convention-dependent:** the `hmga-1956-s6` extra on A04
  (grandmother) — the v4.3 meaning text itself excludes non-parent
  natural guardianship.
- **Filed source:** Lane A report (§ "gold convention" + per-question
  notes); Lane F §1.1 A9 (VERIFIED), §3 G2, §6. Lane A/B gold is
  authored gold, not ground truth — do not use it as training
  labels without legal review (Lane F §5 item 6).

## A — `pwdva-20` borderline calls (Lane A judgment calls, A02 / A19)

- **Affected:** 2 questions in the Lane A 32 (both counted as
  `pwdva-20` false positives under Lane A gold).
  - **A02:** violence present but no distinct monetary-relief ask
    in gold → `pwdva-20` filed as a borderline FP. (Same question
    also carries the H-STRIDHAN miss: hma-27 has no Stage-2
    disposition although `proceeding_pending_hma` +
    `stridhan_claim` are both supported; and bnss-144 emitted
    despite a pending HMA proceeding, against the graph's own
    exclusion.)
  - **A19:** child safety / violent father / sole custody /
    protection / interim maintenance — no distinct monetary ask in
    gold → `pwdva-20` filed as a borderline FP. (Same question also
    misses `pwdva-21`, which has no Stage-2 route.)
- **Question:** does violence + a maintenance/interim ask without a
  *distinct* monetary-relief ask warrant pwdva-20, or is a distinct
  monetary ask required?
- **Option A (Lane A gold as-is):** a distinct monetary ask is
  required; the two FPs stand.
- **Option B:** violence + the maintenance/interim ask suffices for
  pwdva-20; the two gold sets gain pwdva-20.
- **Related open read (not a decision item):** A25 — `pwdva-20`
  missed despite violence + hospital bill; unexplained from the
  saved trace, filed by Lane A as needing a Stage-2 read.
- **Filed source:** Lane A per-question notes (A02, A19) and §
  "limits"; Lane F §1.1 A5/A12 (VERIFIED as filed judgment calls),
  §6.

---

## Appendix — related open item (not a (b) cluster decision)

**M1–M6 section-id verification against India Code text** (Lane E /
Lane F §6): before any new section record is created, the section ids
must be verified against India Code text — especially HSA ss.6/8/10/15
(M1: zero mentions of the Hindu Succession Act in the v4.2 graph
JSON), bns-85 + Dowry Prohibition Act (M5), and pwdva-3 as a
definitional gate, never as a relief section (M6). M1/M2 have no graph
section records at all. This is a verification task for the reviewer,
not a convention call, and no id is to be invented before it is done.

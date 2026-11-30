# Lane F5 — Deterministic verifier fix (status)

**Verdict: GATE NOT PASSED.** Held-out sample agreement is **263/300 = 87.7%**,
below the §3.1 bar of ≥90%. Dev agreement is 3211/3557 = 90.3%, but the bar is
measured on the held-out sample, so the corpus does **NOT** pass the verifier
gate. Fallback applies: verifier-as-screen + machine-verified corpus with a
human 5% spot-check owed. All numbers below are measured, never predicted.

**Scope compliance:** no commits; sealed files never opened; brutal bank, GT v2
and filed results untouched; no corpus labels changed to match the graph. All
fixes are verifier-side, in `scripts/ingest_v8.py` (2,356 insertions /
227 deletions vs HEAD) plus §9 appends to `docs/hardcore/prompts/verifier_a.md`
(+36) and `verifier_b.md` (+34). `INGEST_VERSION` bumped to `lane-F5-v1.0`.

## 1. Sample (filed, held out)

- **Seed 20261129**, N=300, stratified by language × id family code,
  proportional, largest-remainder. Ids + allocation:
  `docs/hardcore_swarm_state/lane-F5-sample-ids.json`.
- Dev set = remaining **3,557** records of `data/synthetic_v8/merged_post_f4.jsonl`
  (3,857 records: EN 1,255; KN 1,401; kn_roman 1,201).
- Allocation: en|CUS 25, en|DIV 19, en|JNT 3, en|MNT 11, en|MUL 8, en|RES 23,
  en|SCP 8; kn|CUST 25, kn|DIV 16, kn|MAINT 10, kn|MULTI 6, kn|RES 28,
  kn|SCOPE 8, kn|STR 17; kn_roman|CUST 21, kn_roman|DIV 14, kn_roman|MAINT 8,
  kn_roman|MULTI 5, kn_roman|RES 24, kn_roman|SCOPE 7, kn_roman|STR 14.

**Protocol deviation (disclosed).** The sample was read 4 times total:
baseline, after Stage 2, after Stage 3, and the final read. No fix was ever
developed from sample failures — all mining and diagnosis used dev only.
No further sample reads were made after the final read; the 33 fixable
residuals in §5 are listed as follow-up work, not fixed here, because fixing
them from sample failures would be training on the test set. A re-run of the
gate needs a fresh sample.

## 2. The §3.1 metric (decision, reasoned from measurements)

**Metric = BOTH verifiers agree on facts+issues** (not including A's section
comparison). Proof: no fact-perfect verifier can pass a 90% section bar — the
v4.3 oracle ceiling on the post-F4 corpus is 52.76% (2,035/3,857), and A's
stub rule-table (`derive_sections_a`) agrees with gold `expected_sections`
on only ~13–14% of dev. Sections are graph outputs, not classifier labels
(facts + issues are the View A labels). The full ingest-style pass rate
(including A's sections) is still reported separately and honestly (§4).

## 3. Before/after agreement rates (facts+issues, both verifiers)

| Stage | Dev (n=3,557) | Sample (n=300) |
|---|---|---|
| Baseline (pre-fix) | 4.8% (171) | 5.7% (17) |
| Stage 1 (mechanics: negation flip, issue derivation, binding) | 6.0% (213) | 9.0% (27) |
| Stage 2 (EN anchors) | 19.7% (700) | 16.0% (48) |
| Stage 3 (mined KN/Kanglish n-grams, 331 anchors) | 69.0% (2,456) | 66.7% (200) |
| Stage 4 (audit + targeted fixes) | 71.5% (2,545) | — |
| Stage 5 (B segmentation + interim pk) | 73.4% (2,610) | — |
| Stage 5 round 2 (subject-matched miner, 48 anchors) | 85.0% (3,024) | — |
| Stage 6 (B "income of"/"given" flip fix + custody dedup exemption) | 86.6% (3,080) | — |
| Stage 7 (money binding, first version) | 86.2% (3,067) | — |
| Stage 8 (money "pending" mode + restitution-pending anchors) | 86.2% (3,067) | — |
| Stage 9 (simplified money rule) | 87.5% (3,114) | — |
| Stage 10 (B money rule: father-in-law payer, KN interim skip) | 88.3% (3,141) | — |
| Round 3 (B-miner, 4 anchors) | **90.3% (3,211)** | — |
| **Final (sample read)** | 90.3% (3,211) | **87.7% (263)** |

Final detail (sample): A facts 93.3% (280/300), A issues 98.7% (296/300),
A sections 12.7% (38/300); B facts 88.0% (264/300), B issues 98.7%
(296/300). Final detail (dev): A facts 94.7% (3,368), A issues 98.3%
(3,497), A sections 14.1% (501); B facts 90.6% (3,224), B issues 97.4%
(3,465). A full pass (facts+issues+sections) 12.6% dev / 12.0% sample;
B full pass (facts+issues) 90.6% dev / 88.0% sample.

## 4. Full ingest on the post-F4 corpus + test suite

- Command: `python3 scripts/ingest_v8.py --input
  data/synthetic_v8/merged_post_f4.jsonl --out
  docs/hardcore_swarm_state/lane-F5-work/ingest_post_f4`
  (audit: `ingest_post_f4/split_audit.json`).
- **Accepted 137/3,857; rejected 3,720; verdict FAIL.** Verifier A full pass
  488/3,857 (12.6% — capped by the section comparison); verifier B full
  pass 3,488/3,857 (90.4%; oracle agrees 1,930, disagrees 1,927).
  Role-swap: 3,702 pass / 40 fail / 115 na. Minimums: FAIL (12/24 pass;
  known corpus-side gaps, DEC-6 — e.g. conflicting_fact_labels 5/300,
  minimal_pairs 122/300, cluster_joint_property_stridhan 429/850; these are
  corpus properties, not verifier errors, and were not "fixed" by changing
  labels). Disjointness refs 8-gram/cosine pass.
- For comparison, F1's baseline on the pre-F4 corpus was 44/4,805 accepted.
  The post-F4 ingest baseline was not run before the fix (denominator
  differs: 3,857 records), so 137/3,857 is reported without a same-corpus
  before-number; the §3.1 metric in §3 is the before/after comparison.
- **Full test suite: 563 tests ran, OK** (`python3 -m unittest discover -s
  tests -p "test_*.py"`; 0 failures, 0 errors). Baseline was 550 OK per F4;
  the count differs by discovery pattern (pytest is not installed in this
  environment; the suite is unittest-style). No test pins the verifiers.

## 5. Adjudication of all 37 sample residuals

37 sample records fail A-facts or B-facts (A fails 20, B fails 36).
Adjudication: **33 verifier error, 4 genuine ambiguity, 0 label errors.**
Full per-record gold-vs-verifier diffs:
`docs/hardcore_swarm_state/lane-F5-work/adjudication_dump.txt`.

| # | Record | Lang | Fails | Residual | Adjudication | Fix direction (follow-up, NOT applied) |
|---|---|---|---|---|---|---|
| 1 | RES-0002 | en | A+B | coercive denied ("nobody locked me out"): A emits supported, B misses | Verifier error | "nobody" as negation marker / denied anchor |
| 2 | MNT-0014 | en | A+B | money (spouse, denied) "gives me money every month without fail": A emits (speaker, denied), B misses | Verifier error | "gives money without fail" → money denied (spouse); B denied-money emission |
| 3 | RES-0024 | en | A | dv_injury denied "I do not want any money for my injuries": A misses | Verifier error | A denied dv_injury anchor |
| 4 | DIV-0021 | en | A+B | money (speaker, UNBOUND): both bind to divorce | Verifier error | Subject-scope money binding: speaker money binds only to maintenance |
| 5 | JNT-0032 | en | A+B | demand_made + stridhan denied ("jewellery already back", "asked many times"): both miss both | Verifier error | Demand anchor "asked for my jewellery back many times"; stridhan-denied anchor "already back with me" |
| 6 | CUS-0026 | en | B | school_fees missed | Verifier error | EN school-fees fact paraphrases in B |
| 7 | CUS-0027 | en | B | school_fees missed | Verifier error | Same as 6 |
| 8 | CUS-0029 | en | B | school_fees missed | Verifier error | Same as 6 |
| 9 | RES-0049 | en | B | coercive (spouse) extra alongside in_law lockout | Verifier error | Suppress threat-coercive when an in-law lockout is present |
| 10 | RES-0050 | en | B | Same as 9 | Verifier error | Same as 9 |
| 11 | CUS-0184 | en | B | Quoted duplicate custody/minor facts ("He said, 'I will take her away'") | Verifier error | Quoted section votes must not emit duplicate facts |
| 12 | CUS-0213 | en | B | school_fees missed | Verifier error | Same as 6 |
| 13 | CUS-0222 | en | A+B | custody+violence bound to DV; no DV case named in text | Genuine ambiguity | None — binding not text-derivable |
| 14 | CUS-0229 | en | A+B | Same as 13 | Genuine ambiguity | None |
| 15 | CUS-0230 | en | A+B | Same as 13 | Genuine ambiguity | None |
| 16 | DIV-0151 | en | A+B | money (speaker, UNBOUND): both bind to divorce | Verifier error | Same as 4 |
| 17 | MUL-0130 | en | A+B | residence+violence bound to DV (2-proceeding record; DV not attested in text) | Genuine ambiguity | None |
| 18 | SCP-0001 | en | A+B | Relayed sister: money (speaker, supported) "she has no income of her own": A flips to denied, B misses | Verifier error | Third-person have-none anchor ("has no income of her own") + embedding |
| 19 | SCP-0003 | en | A+B | Same as 18 | Verifier error | Same as 18 |
| 20 | SCP-0101 | en | A+B | minor_child extra (birth-cert ask, no custody context) | Verifier error | Gate minor_child on custody/maintenance context |
| 21 | STR-0467 | kn | B | money (spouse) extra on stridhan-repayment clause | Verifier error | Suppress money rule when stridhan facts present (needs dev precision check) |
| 22 | CUST-0931 | kn | B | money (spouse) extra on child-maintenance-only record | Verifier error | Suppress money rule when child_maintenance_only present |
| 23 | CUST-0937 | kn | A+B | minor_child missed ("ಏಳು ವರ್ಷದ ಮಗ") | Verifier error | KN minor anchor, with the #20 context gate |
| 24 | CUST-0946 | kn | A+B | minor_child missed | Verifier error | Same as 23 |
| 25 | CUST-0956 | kn | B | money (spouse) extra on child-maintenance-only record | Verifier error | Same as 22 |
| 26 | MAINT-1342 | kn | B | money (spouse, maintenance) extra on existing-order-arrears record | Verifier error | Suppress money rule when existing_order_enforcement present |
| 27 | MAINT-1344 | kn | B | Same as 26 | Verifier error | Same as 26 |
| 28 | MAINT-1358 | kn | B | Same as 26 | Verifier error | Same as 26 |
| 29 | MULTI-1546 | kn | A+B | child_fact missed ("ಏಳು ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆ ಇದ್ದಾನೆ") | Verifier error | KN child_fact anchor |
| 30 | MULTI-1557 | kn | A+B | child_fact missed | Verifier error | Same as 29 |
| 31 | STR-5409 | kn_roman | B | money (spouse) extra on stridhan-repayment clause | Verifier error | Same as 21 |
| 32 | CUST-5807 | kn_roman | A+B | minor_child missed | Verifier error | Same as 23 |
| 33 | CUST-5810 | kn_roman | B | money (spouse) extra on child-maintenance-only record | Verifier error | Same as 22 |
| 34 | CUST-5817 | kn_roman | B | money (spouse) extra on child-maintenance-only record | Verifier error | Same as 22 |
| 35 | MAINT-6164 | kn_roman | B | money (spouse, maintenance) extra on existing-order-arrears record | Verifier error | Same as 26 |
| 36 | MAINT-6216 | kn_roman | A+B | child_fact + money (child) missed by A; child_fact missed by B ("nanna maga") | Verifier error | kn_roman child_fact anchor ("nanna maga") |
| 37 | MAINT-6221 | kn_roman | A+B | Same as 36 | Verifier error | Same as 36 |

**Zero adjudicated label errors.** The 4 genuine-ambiguity residuals are all
DV-proceeding bindings with no textual signal (the DV proceeding exists in
the record's proceedings list but the text never names a DV case); fixing
them would require reading `rec["proceedings"]`, which would be circular
(the binding check would no longer verify anything from text) — deliberately
not done.

## 6. What was fixed (design decisions, all measured on dev)

1. **Negation flip (both verifiers).** A negation marker before a supported
   anchor in the same segment flips it to denied; a marker at the anchor's
   own start does not flip. Record-wide denied suppression per
   (fact_key, subject). Existence facts exempt (gold has zero negative
   child_fact/minor_child in the corpus). Flip-embedding guard
   (`_embedding_map`): an anchor inside a longer same-key anchor is never
   flipped. `'would '` removed from hypothetical markers.
2. **Issues derived from extracted facts** for canonical records (gold
   issues ARE `derive_issues_from_facts(gold facts)`); B additionally votes
   issues from extracted facts.
3. **Proceeding binding** (`_bind_proceeding_kind`, shared): single-kind
   binding only for `_PK_PLAUSIBLE` pairs; `child_fact` never binds;
   `minor_child` binds to divorce only in Kannada CUST records.
   **Money convention** (measured on 1,020 supported money facts): money
   binds to the single attested kind, except being_filed-only divorce or
   arrears phrasing binds it to maintenance; denied money is always
   unbound. Stage 7/8 over-restricted this (86.2%) before Stage 9
   simplified it (87.5%).
4. **Mined anchors** (~400, precision ≥ 0.95, coverage ≥ 5 on dev):
   Stage 2 EN, Stage 3 KN/Kanglish n-grams (331), Stage 5 round 2 with
   subject-matched spans (48 — found the spouse-custody counter-claim
   anchors), Stage 10 round 3 B-miner (4). Round-3 A-miner found nothing
   new (11 candidates, all already anchored).
5. **B clause segmentation = A's `_segments`** (negation in one half of a
   sentence must not deny a phrase in the other half); **interim pk
   divorce → None** (the case in an interim ask can be restitution);
   **"still pending in the family court" pk → None** (it fired in
   restitution cases) with specific restitution-pending anchors added;
   **custody exempt from B's specific-vs-default dedup** (two custody
   subjects can coexist); **B money rule**: tiered (case-scoped skip incl.
   KN "ಕೇಸ್ ನಡೆಯುವಾಗ"/"case nadeyuvaga", need-denials, have-none,
   non-payment with payer-as-subject incl. father-in-law), and B's
   embedding map extended with the money rule's longer phrases.
6. **Stridhan generic co-occurrence** (bare "my gold" counts only if a
   specific claim anchor fired); **stridhan subject = speaker**;
   **"marriage is over" decree suppression**; **"come back and live with
   me" disambiguation** (son/daughter → custody, husband → restitution);
   **existing-order anchors attest maintenance**; **"All I need is" needs
   no anchor**.

## 7. Remaining verifier limitations

- **DV-proceeding binding (36 dev records, 4 sample residuals):** violence /
  residence / custody bound to `domestic_violence` in gold with no textual
  DV signal. Not fixable from text without circularity.
- **KN no-signal divorce money (61 dev records, 19 in A pk-only):** gold
  money binds to divorce in completed-decree KN records where the text
  names no proceeding; the decree anchor attests divorce in A (fixed 42
  of them) but B's decree paraphrases are thinner.
- **B money-rule over-firing (sample §5 rows 21/22/26):** the rule fires
  money_fact on stridhan-repayment, child-maintenance-only, and
  existing-order-arrears clauses where gold has no money_fact. Needs
  record-level suppression rules, each with a dev precision check.
- **Speaker-money binding not subject-scoped** (sample rows 4/16; dev
  money (speaker, divorce) extras 14): speaker money is unbound in gold
  under kinds={divorce} but the code binds it.
- **B miss-span 181 dev records** (30 distinct facts) vs A 82 (26): B's
  paraphrase tables are thinner than A's anchors; the B-miner found only
  4 more anchors in round 3.
- **A sections-only ~14%:** by design (see §2); the ingest full-pass gate
  for A will stay red until the section derivation is replaced (graph
  oracle, not the stub rule table) — out of F5 scope.
- **Two-proceeding records (48 dev: divorce+maintenance 29, divorce+DV
  19):** no binding fires; facts stay unbound.

## 8. Work files

- `docs/hardcore_swarm_state/lane-F5-work/` — `measure.py` (draw-sample,
  baseline, dev-only, dev-failures, final), `mine.py`, `ngram_mine.py`,
  `ngram_mine_b.py`, `insert_mined.py`, `fix_stage5.py`,
  `fix_stage6.py`, `fix_stage7.py`, `fix_stage8.py`, `fix_stage9.py`,
  `fix_stage10.py`, `adjudicate.py`, `adjudication_dump.txt`,
  `final_rates.json`, `sample_final_detail.json`, `dev_final_detail.json`,
  `mined_anchors_r2.json`, `mined_anchors_b_r1.json`, `mined_out_r2.txt`,
  `mined_out_b_r1.txt`, `mined_out_r3.txt`, `ingest_post_f4/` (accepted
  137, rejected 3,720, `split_audit.json`).
- `docs/hardcore_swarm_state/lane-F5-sample-ids.json` — sample ids + allocation.
- The `/tmp/laneF5/` scratch dir was wiped by runtime /tmp cleaning
  mid-session; all lane scripts were recreated durably under
  `lane-F5-work/` (the original `mined_anchors.json` was lost, but its
  anchors are already inserted in `scripts/ingest_v8.py`).

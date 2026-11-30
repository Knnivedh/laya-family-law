# Lane A — Complex layman EN gap hunt (10x accuracy push)

**Lane:** A (complex layman English). **Date:** 2026-11-30. **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only). **Graph:** v4.3 (live registry, 83 sections). **Schema:** v8 (28 fact keys).
**System under test:** the live integrated runtime, `src/laya_integrated.py::run_question(text, mode='rule-based')` — the same C1 entry point `tests/integrated_backtest.py` calls in-process. Classifier mode was NOT testable on this VM: no torch installed and no checkpoint exists (`models/` absent), so `mode='classifier'`/`'auto'` would fall back to rule-based anyway; rule-based is used explicitly and filed as such. No sealed / test-bank path was opened at any point. Nothing was modified except this report directory.
**Why not `integrated_backtest.py`:** it scores only its four fixed suites (validation / kaanoon / 16q / brutal) and has no one-off-question mode, so it cannot run authored questions. This lane ran the harness's own entry point directly instead; the runner is `lane-a-run.py` and the raw output is `lane-a-run.json` (recompute, don't trust this file's numbers).
## Headline (recomputed from `lane-a-run.json`, never estimated)

- **Questions:** 32 authored, all original (not copied from any test set).
- **Exact-match pass rate: 4/32 = 12.5%** (4 exact: A07, A23, A24, A27 — two of them are empty-gold no-answer cases).
- **Gold sections total:** 147 (avg 4.6/question). **System emitted:** 138 sections. **TP 95 / FP 43 / FN 52**.
- **Micro-precision 0.688 / micro-recall 0.646 / micro-F1 0.667** (section-set scoring, same convention as the harness).
- **Silent no-answer: 1/32** (A22 — gold 2 sections, system returned none). **Runtime errors: 0. Prose missing: 0/32** (prose was produced for every question, including the silent one).
- **Questions with ≥1 miss: 24/32. With ≥1 extra: 24/32.** Only 4/32 questions are clean on both sides.

### Honesty note (two accuracies, per the brutal plan §0)
This 12.5% is **end-to-end section-exact on my own authored gold** against the **rule-based extractor + frozen v4.3 graph**. It is NOT a classifier label accuracy and NOT a sealed number. It is consistent with the filed end-to-end ceiling: the post-fix oracle ceiling is 52.76% (2,035/3,857), so even a perfect classifier could not score above ~53% section-exact on corpus-style gold — and my layman gold is harder than corpus gold (multi-issue, non-HMA personal law, empty-gold cases). The 12.5% measures the *live rule-based pipeline*, whose extractor misses most of what the graph could in principle emit.

### Sensitivity: the gwa-1890 convention question
My gold treats `gwa-1890` as the guardianship-appointment route (third-party / non-HMA / removal-abroad / interim), following Kaanoon E01 (plain parent custody in an HMA proceeding → no gwa-1890) and the v4.3 role-distinguishing philosophy. The live graph instead emits it as a universal custody companion (v3_bundled). If that companion convention were adopted instead — i.e. an extra `gwa-1890` is forgiven wherever custody is asked — the exact rate would be **7/32 (21.9%)**, not 4/32. That is a convention decision for the coordinator / legal reviewer (PG-2 class), not a proven error; the 12.5% above is the number under my filed gold convention. The `hmga-1956-s6` extra on A04 (grandmother) is NOT convention-dependent: the v4.3 meaning text itself excludes non-parent natural guardianship.

## Gold conventions (filed before scoring, so the misses are auditable)
- Gold = substantive section ids only (no `proc-*` / `doc-*` ids, no `pwdva-12` application section), in Kaanoon-28 gold style.
- `hma-27` only when an HMA proceeding (ss.9–13/13B) is pending or being filed together with the claim (D1 Option A, user decision 2026-11-27). Where a proceeding exists, stridhan is golded via `hma-27` only; where no proceeding exists, via `bns-316` only. This is the convention the corpus itself violates (OD-3: EN routes stridhan→hma-27, KN/Kanglish→bns-316) — my gold applies the D1 rule uniformly.
- Parent custody: `hmga-1956-s6` + `welfare-principle` (+ `hma-26` if an HMA proceeding is pending; + `gwa-1890` if a guardianship route is in play). Third-party (non-parent) custody: `gwa-1890` + `welfare-principle`, never `hmga-1956-s6` (M4/M8 meaning).
- Wife maintenance: `bnss-144`. `mwpsc-5/9` (application/order) excluded; `mwpsc-4` only. `sma-36/37/38` are STAGED in v4.3 (not wired to `kept_ids`) and are golded where they apply, to expose the un-emittable gap.
- Two empty-gold questions (A23 succession, A24 name-change procedure) test correct no-answer behaviour; `pwdva-23` (A31) and `pwdva-20` in A02/A19 are filed gold-judgment calls (see the per-question notes).

## Failure table (all 52 missed + 43 extra, by section)

### Missed sections (FN = 52)
| Section | Missed × | Questions |
|---|---|---|
| `hma-27` | 5 | A02, A06, A20, A26, A30 |
| `pwdva-17` | 3 | A03, A16, A25 |
| `pwdva-19` | 3 | A03, A16, A25 |
| `pwdva-21` | 3 | A03, A19, A31 |
| `hma-11` | 2 | A05, A20 |
| `hma-24` | 2 | A10, A20 |
| `hma-26` | 2 | A10, A32 |
| `hma-9` | 2 | A10, A30 |
| `hma-10` | 2 | A11, A30 |
| `pwdva-18` | 2 | A22, A30 |
| `pwdva-20` | 2 | A25, A31 |
| `hma-13b` | 1 | A06 |
| `hma-25` | 1 | A06 |
| `bnss-144-3` | 1 | A08 |
| `bnss-146` | 1 | A08 |
| `dmma-1939-s2` | 1 | A12 |
| `mwpma-2019-s3` | 1 | A12 |
| `mwprda-1986-s3` | 1 | A12 |
| `mwprda-1986-s4` | 1 | A12 |
| `divorce-act-1869-s10` | 1 | A13 |
| `pmda-1936-s34` | 1 | A14 |
| `sma-27` | 1 | A15 |
| `sma-36` | 1 | A15 |
| `sma-37` | 1 | A15 |
| `sma-38` | 1 | A15 |
| `hama-19` | 1 | A16 |
| `mwpsc-4` | 1 | A17 |
| `gwa-12` | 1 | A18 |
| `jj-adoption-s61` | 1 | A21 |
| `pcma-2006-s3` | 1 | A22 |
| `hmga-1956-s6` | 1 | A26 |
| `welfare-principle` | 1 | A26 |
| `fma-1969-s18` | 1 | A29 |
| `pwdva-23` | 1 | A31 |
| `rbd-1969-s13` | 1 | A32 |

### Extra / wrong sections (FP = 43)
| Section | Extra × | Questions |
|---|---|---|
| `gwa-1890` | 12 | A01, A03, A05, A09, A11, A15, A16, A28, A29, A30, A31, A32 |
| `bnss-144` | 9 | A02, A06, A08, A12, A15, A16, A19, A20, A25 |
| `bns-316` | 6 | A02, A06, A20, A25, A26, A30 |
| `hmga-1956-s6` | 6 | A04, A12, A13, A14, A15, A31 |
| `hma-13` | 4 | A12, A13, A15, A29 |
| `pwdva-20` | 2 | A02, A19 |
| `births-deaths-act-1969` | 2 | A21, A32 |
| `pwdva-17` | 1 | A31 |
| `welfare-principle` | 1 | A31 |

### Failure categories (missed-section instances only; each of the 52 FNs assigned once)
| Category | Count | What it means |
|---|---|---|
| **C1 — Extractor misses the ask in plain words** | 24 | The issue/fact trigger never fires although the fact is stated plainly: mutual consent (A06), restitution (A10, A30), judicial separation (A11, A30), pending/being-filed proceeding (A06, A10, A20, A26, A30, A32), residence/lockout (A03, A16, A25), custody inside a settlement (A26), money fact (A31). One missed trigger collapses a whole branch (e.g. a missed proceeding fact kills hma-24 + hma-26 + hma-27 together). |
| **C2 — No vocabulary for the concept** | 17 | No fact key / governing-law signal exists in the 28-key vocab, so the concept is unreachable from layman text: personal law (Muslim A12 ×4, Christian A13, Parsi A14, SMA A15, Foreign Marriage A29), void/nullity (A05, A20), widowed daughter-in-law (A16), senior-citizen maintenance (A17), interim guardianship (A18), adoption (A21), delayed birth registration (A32), child marriage (A22). |
| **C3 — Graph gate / no Stage-2 route (facts present, section never emitted)** | 11 | `hma-27` A02 (no disposition at all in the trace although proceeding + stridhan were both supported); `bnss-144-3` + `bnss-146` A08 (CONDITIONAL by design, gated out); `pwdva-21` ×3 + `pwdva-23` (no Stage-2 disposition — forum-map refs only); `sma-36/37/38` (STAGED, not wired); `pwdva-20` A25 (gate unexplained from the saved trace). |
| **Silent no-answer** | 1 question (A22) | Got `[]` with gold 2 sections; `issues = {}`. Counted inside C2 above (its 2 FNs) and listed separately here. |
| **Wrong-section FPs** | 43 | `gwa-1890` ×12 (universal custody companion), `bnss-144` ×9 (fires on any money fact — incl. lump-sum-only A06, father-in-law claim A16, and alongside hma-24 despite the graph's own bnss-144 exclusion), `bns-316` ×6 (the mirror of the hma-27 miss: stridhan always routes criminal), `hmga-1956-s6` ×6 (incl. grandmother A04 and non-Hindu A12/A13/A15), `hma-13` ×4 (HMA default for non-Hindu marriages), `pwdva-20` ×2 (borderline, gold-convention), `births-deaths-act-1969` ×2 (wrong id — whole-Act id chosen over `rbd-1969-s13`), `pwdva-17` ×1, `welfare-principle` ×1. |

## Top findings (ranked by fix leverage)
1. **The extractor, not the graph, is the binding bottleneck on layman text (24/52 misses).** The 28-key rule-based extractor has no trigger for mutual consent, restitution, judicial separation, being-filed proceedings, residence/lockout phrasing ('threw me out' works in A02 but not A16; 'nowhere else to go' never works), or custody phrased as 'my son staying with me'. Every missed proceeding fact kills 3 sections at once. This is the same negation/anchor weakness the F1 verifier diagnosis found — now confirmed in the *live extractor*: 'we have no children' (A06) and 'no children' (A24) both yield `child_fact`/`minor_child` = **supported**, and `school_fees_fact` = supported with no school mentioned (A06).
2. **Non-HMA personal law is a dead zone (5/5 questions fail, 0/15 personal-law sections emitted).** Muslim (A12), Christian (A13), Parsi (A14), SMA (A15) and Foreign Marriage (A29) questions all default to HMA sections (`hma-13`, `hmga-1956-s6`) because the vocab has no governing-law signal. The graph *has* the sections (`dmma-1939-s2`, `mwprda-1986-s3/s4`, `mwpma-2019-s3`, `divorce-act-1869-s10`, `pmda-1936-s34`, `sma-27`, `fma-1969-s18`) but they are registry-only references with no Stage-2 disposition and no extractor route. A classifier trained on the current 28-key vocab cannot fix this either — the keys do not exist.
3. **Stridhan → `hma-27` is effectively unreachable in the live pipeline (1/6 gold cases).** `hma-27` fired only in A25, where `joint_property_claim` was also supported. In A02 the trace shows **no `hma-27` disposition at all** although `proceeding_pending_hma` and `stridhan_claim` were both supported. Hypothesis H-STRIDHAN: the Stage-2 `hma-27` route fires on `joint_property_claim`, not on `stridhan_claim`; stridhan alone always routes to `bns-316`. This matches the merge-report finding (graph emits `hma-27` in ZERO of the 355 stridhan records expecting it) and needs a Stage-2 code read by the fix lane to confirm.
4. **Whole sections are un-emittable by construction.** `bnss-144-3` / `bnss-146` (gated: prose template + BNSS-order statute check pending), `pwdva-21` / `pwdva-23` (no Stage-2 disposition), `sma-36/37/38` (STAGED, not wired), `mwpsc-4` / `hama-19` / `gwa-12` / `jj-adoption-s61` / `pcma-2006-s3` / `rbd-1969-s13` / `fma-1969-s18` / `divorce-act-1869-s10` / `pmda-1936-s34` / `dmma-1939-s2` / `mwprda-1986-s3/s4` / `mwpma-2019-s3` / `sma-27` / `hma-11` (registry/forum-map references only). Any gold containing them is an automatic miss for the rule-based pipeline, whatever the extractor does. Separately, **PWDVA s.31 (breach of a protection order) has no id in the 83-section registry at all** (A31) — a coverage gap, not just a routing gap.
5. **Systematic over-emission in the other direction.** `gwa-1890` fires on 12/32 questions where gold does not have it; `bnss-144` on 9; `bns-316` on 6; `hmga-1956-s6` on 6. The custody companion (`gwa-1890` + `hmga-1956-s6` + `welfare-principle` for any `custody_claim`) is the single largest FP source and directly produces the A04 grandmother error the v4.3 custody gate was built to prevent.
6. **Correct no-answer behaviour works — twice.** A23 (succession, no graph route) and A24 (out-of-scope procedure) both correctly returned `[]`. The system does not invent sections for empty golds; its failures are wrong/missing sections on real questions, not hallucinated sections on empty ones. The one silent failure (A22, child marriage) is a vocab hole, not an over-cautious gate.

## Per-question results

| ID | Gold (n) | Got (n) | TP | FP | FN | Exact | Missed | Extra |
|---|---|---|---|---|---|---|---|---|
| A01 | 4 | 5 | 4 | 1 | 0 | no | — | `gwa-1890` |
| A02 | 8 | 10 | 7 | 3 | 1 | no | `hma-27` | `bns-316`, `bnss-144`, `pwdva-20` |
| A03 | 9 | 7 | 6 | 1 | 3 | no | `pwdva-17`, `pwdva-19`, `pwdva-21` | `gwa-1890` |
| A04 | 2 | 3 | 2 | 1 | 0 | no | — | `hmga-1956-s6` |
| A05 | 6 | 6 | 5 | 1 | 1 | no | `hma-11` | `gwa-1890` |
| A06 | 3 | 2 | 0 | 2 | 3 | no | `hma-13b`, `hma-25`, `hma-27` | `bns-316`, `bnss-144` |
| A07 | 4 | 4 | 4 | 0 | 0 | YES | — | — |
| A08 | 2 | 1 | 0 | 1 | 2 | no | `bnss-144-3`, `bnss-146` | `bnss-144` |
| A09 | 5 | 6 | 5 | 1 | 0 | no | — | `gwa-1890` |
| A10 | 6 | 3 | 3 | 0 | 3 | no | `hma-24`, `hma-26`, `hma-9` | — |
| A11 | 5 | 5 | 4 | 1 | 1 | no | `hma-10` | `gwa-1890` |
| A12 | 6 | 5 | 2 | 3 | 4 | no | `dmma-1939-s2`, `mwpma-2019-s3`, `mwprda-1986-s3`, `mwprda-1986-s4` | `bnss-144`, `hma-13`, `hmga-1956-s6` |
| A13 | 8 | 9 | 7 | 2 | 1 | no | `divorce-act-1869-s10` | `hma-13`, `hmga-1956-s6` |
| A14 | 4 | 4 | 3 | 1 | 1 | no | `pmda-1936-s34` | `hmga-1956-s6` |
| A15 | 6 | 6 | 2 | 4 | 4 | no | `sma-27`, `sma-36`, `sma-37`, `sma-38` | `bnss-144`, `gwa-1890`, `hma-13`, `hmga-1956-s6` |
| A16 | 5 | 4 | 2 | 2 | 3 | no | `hama-19`, `pwdva-17`, `pwdva-19` | `bnss-144`, `gwa-1890` |
| A17 | 2 | 1 | 1 | 0 | 1 | no | `mwpsc-4` | — |
| A18 | 4 | 3 | 3 | 0 | 1 | no | `gwa-12` | — |
| A19 | 6 | 7 | 5 | 2 | 1 | no | `pwdva-21` | `bnss-144`, `pwdva-20` |
| A20 | 3 | 2 | 0 | 2 | 3 | no | `hma-11`, `hma-24`, `hma-27` | `bns-316`, `bnss-144` |
| A21 | 1 | 1 | 0 | 1 | 1 | no | `jj-adoption-s61` | `births-deaths-act-1969` |
| A22 | 2 | 0 | 0 | 0 | 2 | no | `pcma-2006-s3`, `pwdva-18` | — |
| A23 | 0 | 0 | 0 | 0 | 0 | YES | — | — |
| A24 | 0 | 0 | 0 | 0 | 0 | YES | — | — |
| A25 | 10 | 9 | 7 | 2 | 3 | no | `pwdva-17`, `pwdva-19`, `pwdva-20` | `bns-316`, `bnss-144` |
| A26 | 5 | 3 | 2 | 1 | 3 | no | `hma-27`, `hmga-1956-s6`, `welfare-principle` | `bns-316` |
| A27 | 4 | 4 | 4 | 0 | 0 | YES | — | — |
| A28 | 5 | 6 | 5 | 1 | 0 | no | — | `gwa-1890` |
| A29 | 4 | 5 | 3 | 2 | 1 | no | `fma-1969-s18` | `gwa-1890`, `hma-13` |
| A30 | 8 | 6 | 4 | 2 | 4 | no | `hma-10`, `hma-27`, `hma-9`, `pwdva-18` | `bns-316`, `gwa-1890` |
| A31 | 5 | 6 | 2 | 4 | 3 | no | `pwdva-20`, `pwdva-21`, `pwdva-23` | `gwa-1890`, `hmga-1956-s6`, `pwdva-17`, `welfare-principle` |
| A32 | 5 | 5 | 3 | 2 | 2 | no | `hma-26`, `rbd-1969-s13` | `births-deaths-act-1969`, `gwa-1890` |

## Questions, gold sections and cause hypotheses

Full question text as run (verbatim from `lane-a-questions.json`). Gold reasons are one line per section. Category: the failure class from the table above.

### A01 — maintenance, custody under-five, stridhan, no proceeding yet — FAIL (TP 4 / FP 1 / FN 0)
> I got married in 2016, Hindu marriage in Bengaluru. My husband left us in 2022 and since then he has not given a single rupee. I earn a little from tailoring work but it is not enough for me and my two children, my daughter is 4 and my son is 7. We are staying with my mother now. All my gold, about 8 lakh worth, and 3 lakh cash my parents gave at the wedding is kept with my husband's family and they refuse to return it. I have not filed any case so far. I want monthly money for us, I want my children to stay with me, and I want my gold and cash back. What can I do?
**Gold:**
- `bns-316` — Stridhan (gold + cash) held by husband's family and refused; no HMA proceeding pending, so the criminal breach-of-trust route, not HMA s.27.
- `bnss-144` — Wife + minor children unable to maintain themselves; husband with means neglecting/refusing for 2+ years, no HMA proceeding needed.
- `hmga-1956-s6` — Mother is natural guardian of the 4-year-old daughter (child below five); supports mother's custody standing.
- `welfare-principle` — Custody of both minor children decided on welfare as paramount.
**Got:** `bns-316`, `bnss-144`, `gwa-1890`, `hmga-1956-s6`, `welfare-principle`
**Missed:** — — **Extra:** `gwa-1890`
**Category:** wrong-section. **Cause hypothesis:** v3_bundled custody companion emits gwa-1890 for ANY custody_claim; gold treats GWA as the guardianship-appointment route only.
Issues detected as requested: custody, maintenance, stridhan.

### A02 — divorce pending, interim maintenance, custody, stridhan in proceeding, lockout/residence — FAIL (TP 7 / FP 3 / FN 1)
> My divorce case has been going on in the Family Court since 2023, I filed it because he used to abuse me. The case is still pending and I have no income of my own. In January this year he threw me out of our flat, changed the locks, and told me if I come back he will hit me. My son is 9 and daughter is 6, they are with me. I want money every month till the case ends, I want the children to stay with me, I want my stridhan back, and I want to go back and live in that flat. What are my rights?
**Gold:**
- `hma-24` — Interim maintenance pendente lite: HMA divorce proceeding pending, wife without sufficient income.
- `hma-26` — Custody of children in the pending matrimonial proceeding.
- `hma-27` — Disposal of property / stridhan return inside the pending HMA proceeding (D1 rule satisfied).
- `hmga-1956-s6` — Natural guardianship supporting the mother's custody claim.
- `pwdva-17` — Right to reside in the shared household (the flat).
- `pwdva-18` — Protection order: threats of violence if she returns.
- `pwdva-19` — Residence order: restrain dispossession / restore her to the flat after lockout.
- `welfare-principle` — Welfare of the minor children is paramount in custody.
**Got:** `bns-316`, `bnss-144`, `hma-24`, `hma-26`, `hmga-1956-s6`, `pwdva-17`, `pwdva-18`, `pwdva-19`, `pwdva-20`, `welfare-principle`
**Missed:** `hma-27` — **Extra:** `bns-316`, `bnss-144`, `pwdva-20`
**Category:** missed-section + wrong-section. **Cause hypothesis:** hma-27 has NO Stage-2 disposition in the trace despite proceeding_pending_hma + stridhan_claim both supported (verified) - stridhan routes only to bns-316. bnss-144 emitted despite a pending HMA proceeding, against the graph's own bnss-144 exclusion ('NOT for interim support inside a pending HMA proceeding - that is HMA s.24'). pwdva-20 is a borderline FP: violence present but no distinct monetary-relief ask in gold.
Issues detected as requested: custody, maintenance, residence, stridhan, violence.

### A03 — domestic violence, medical expenses, compensation, temporary custody, residence — FAIL (TP 6 / FP 1 / FN 3)
> Last month my husband beat me so badly my arm broke, I was in hospital for a week and the bill came to 1.5 lakh which I paid by borrowing from my brother. He has hit me many times before. I am scared to go back home but I have nowhere else to go, my two children, a 3-year-old and a 10-year-old, are with me. I want him to be stopped from hitting me, I want the hospital money back and monthly support, I want compensation for what he did to me, and I want my children to stay with me. I have not filed anything yet.
**Gold:**
- `bnss-144` — Monthly maintenance: wife unable to maintain herself, husband neglecting.
- `hmga-1956-s6` — Mother is natural guardian of the 3-year-old (below five); supports custody.
- `pwdva-17` — Right to reside in the shared household.
- `pwdva-18` — Protection order against further domestic violence.
- `pwdva-19` — Residence order securing her stay in the shared household.
- `pwdva-20` — Monetary relief: medical expenses and maintenance arising from domestic violence.
- `pwdva-21` — Temporary custody of the children within the domestic-violence relief.
- `pwdva-22` — Compensation for injuries and mental torture from domestic violence.
- `welfare-principle` — Welfare paramount for custody of both children.
**Got:** `bnss-144`, `gwa-1890`, `hmga-1956-s6`, `pwdva-18`, `pwdva-20`, `pwdva-22`, `welfare-principle`
**Missed:** `pwdva-17`, `pwdva-19`, `pwdva-21` — **Extra:** `gwa-1890`
**Category:** missed-section + wrong-section. **Cause hypothesis:** residence_claim and coercive_eviction_or_lockout both denied despite 'scared to go back home but I have nowhere else to go' - residence extraction needs explicit eviction wording. pwdva-21 has no Stage-2 disposition (forum-map refs only in laya_v7_graph.py). gwa-1890 as in A01.
Issues detected as requested: custody, dv_compensation, maintenance, violence.

### A04 — third-party custody, grandmother claimant, remarriage of mother, guardianship — FAIL (TP 2 / FP 1 / FN 0)
> My son died in a road accident two years ago. Since then his son, my grandson, who is 7 now, has been living with me and I have been looking after him fully. His mother, my daughter-in-law, remarried last year and now she has come asking to take the boy away. The boy says he wants to stay with me. I am his grandmother and I want the court to make me his guardian so she cannot just take him. What can I ask the court for?
**Gold:**
- `gwa-1890` — Guardianship: a non-parent (grandmother) seeking appointment as guardian of a minor goes under the Guardians and Wards Act.
- `welfare-principle` — Welfare of the 7-year-old is the paramount consideration; he has lived with the grandmother for 2 years.
Gold note: hmga-1956-s6 is DELIBERATELY ABSENT: grandmother is not a natural guardian (father, then mother only) per the v4.3 M4/M8 meaning. Any hmga-1956-s6 in the output is a false positive.
**Got:** `gwa-1890`, `hmga-1956-s6`, `welfare-principle`
**Missed:** — — **Extra:** `hmga-1956-s6`
**Category:** wrong-section. **Cause hypothesis:** v3_bundled custody companion adds hmga-1956-s6 for ANY custody claimant, including a grandmother - directly contradicts the v4.3 M4/M8 meaning (natural guardian = father, then mother). The v4.3 gate's full effect needs claimant_role 'other', which the extractor never emits (filed plan §3.0 F4 flag (i)).
Issues detected as requested: custody.

### A05 — second marriage/bigamy, void marriage, divorce, stridhan, custody under-five — FAIL (TP 5 / FP 1 / FN 1)
> I found out last month that my husband married another woman in 2024, while he is still married to me. We married in 2019. I have a 4-year-old daughter. He has stopped giving us money and my jewellery is all with his mother, she will not return it. I want to end this marriage, I want it to be clear that his second marriage is not valid, I want monthly money, my daughter to stay with me, and my jewellery back. I have not filed any case yet.
**Gold:**
- `bns-316` — Stridhan withheld by the mother-in-law; no HMA proceeding pending yet, so breach-of-trust route.
- `bnss-144` — Maintenance for wife and minor daughter; husband neglecting.
- `hma-11` — The second marriage is void: a marriage solemnised while a spouse of an earlier marriage is living.
- `hma-13` — Divorce: second marriage during subsistence of the first is a ground (cruelty/adultery) for dissolution.
- `hmga-1956-s6` — Mother is natural guardian of the 4-year-old (below five).
- `welfare-principle` — Welfare paramount for the daughter's custody.
**Got:** `bns-316`, `bnss-144`, `gwa-1890`, `hma-13`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `hma-11` — **Extra:** `gwa-1890`
**Category:** missed-section + wrong-section. **Cause hypothesis:** No void/nullity fact key exists in the 28-key vocab; 'his second marriage is not valid' detects no issue at all. gwa-1890 as in A01.
Issues detected as requested: custody, divorce, maintenance, stridhan.

### A06 — mutual consent, joint property, stridhan in proceeding, lump-sum settlement — FAIL (TP 0 / FP 2 / FN 3)
> My husband and I both agree our marriage is over, we married in 2019 and have no children. We bought a flat together in 2021 in both our names. My gold is with his mother. Instead of monthly money I want a one-time settlement of 20 lakh and my share of the flat, and my gold back. We want to finish everything together in one case if possible. How do we do this?
**Gold:**
- `hma-13b` — Divorce by mutual consent: both spouses agree the marriage has broken down.
- `hma-25` — Permanent alimony: one-time lump-sum settlement at/after the decree.
- `hma-27` — Disposal of property (flat share + stridhan) in the matrimonial proceeding being filed together with the claim (D1 rule satisfied).
**Got:** `bns-316`, `bnss-144`
**Missed:** `hma-13b`, `hma-25`, `hma-27` — **Extra:** `bns-316`, `bnss-144`
**Category:** missed-section + wrong-section. **Cause hypothesis:** mutual_consent, divorce_asked and being_filed ALL denied despite 'we both agree our marriage is over' and 'finish everything together in one case' - no mutual-consent/divorce trigger fired, so hma-13b, hma-25 and hma-27 all collapse (lump_sum_settlement WAS supported, but hma-25 needs the divorce route). Negation blindness: child_fact / minor_child / school_fees_fact all 'supported' although the text says 'we have no children'.
Issues detected as requested: joint_property, maintenance, stridhan.

### A07 — NRI husband, maintenance jurisdiction, custody, child removal abroad — EXACT (TP 4 / FP 0 / FN 0)
> My husband has been working in Dubai since 2023 and he has stopped sending money for the last 18 months. I live in Bengaluru with my 11-year-old son. Now he is saying he will come and take my son to Dubai with him, and my son does not want to go. I want monthly maintenance from him here in Bengaluru, I want my son to stay with me, and I want the court to stop him from taking my son abroad. He has already filed for divorce in Dubai, I do not know if that counts here.
**Gold:**
- `bnss-144` — Maintenance before the Magistrate where the wife resides (Bengaluru); husband with means neglecting.
- `gwa-1890` — Guardianship route to restrain removal of the minor child from the court's jurisdiction.
- `hmga-1956-s6` — Natural guardianship supporting the mother's custody claim for the 11-year-old.
- `welfare-principle` — Welfare paramount; the child does not want to be taken abroad.
**Got:** `bnss-144`, `gwa-1890`, `hmga-1956-s6`, `welfare-principle`
**Missed:** — — **Extra:** —
**Category:** pass. **Cause hypothesis:** Exact match. Maintenance jurisdiction + NRI custody + removal restraint all routed correctly.
Issues detected as requested: custody, maintenance.

### A08 — existing order, arrears enforcement, variation/increase — FAIL (TP 0 / FP 1 / FN 2)
> In 2024 the court ordered my husband to pay me 25,000 rupees every month as maintenance. He paid only for three months and then stopped. It is now 11 months of unpaid money, almost 2.75 lakh pending. Also his salary has doubled since the order was passed. I want the pending money recovered from him and I want the monthly amount increased because he earns much more now. What do I file?
**Gold:**
- `bnss-144-3` — Enforcement/recovery of maintenance arrears under the existing s.144 order (11 months unpaid).
- `bnss-146` — Alteration of the allowance: husband's income has doubled, so the monthly amount can be varied.
Gold note: bnss-144 itself is DELIBERATELY ABSENT: a fresh maintenance order is not the ask; the ask is enforcement + variation of an existing order.
**Got:** `bnss-144`
**Missed:** `bnss-144-3`, `bnss-146` — **Extra:** `bnss-144`
**Category:** missed-section + wrong-section. **Cause hypothesis:** GRAPH-SIDE HARD GATE: bnss-144-3 and bnss-146 are CONDITIONAL by design and gated out of kept_ids ('EN prose template + BNSS-order statute check pending', laya_v7_graph.py:981-1030). The facts WERE extracted (existing_order_enforcement, maintenance_variation_asked supported) - the sections are un-emittable by construction, not by extraction failure.
Issues detected as requested: maintenance.

### A09 — desertion, divorce, maintenance, stridhan, custody — FAIL (TP 5 / FP 1 / FN 0)
> My husband left home in 2022 without telling me anything and I have had no contact with him for three years now. Nobody in his family tells me where he is. I have an 8-year-old son with me and my gold is with his parents. I want a divorce because he has deserted me, I want monthly money, my son to stay with me, and my gold back. I have not gone to court before.
**Gold:**
- `bns-316` — Stridhan withheld by the husband's parents; no HMA proceeding pending, breach-of-trust route.
- `bnss-144` — Maintenance for wife and minor son; husband has neglected/refused.
- `hma-13` — Divorce on desertion: continuous desertion for 2+ years (here 3 years) is a ground.
- `hmga-1956-s6` — Natural guardianship supporting the mother's custody claim.
- `welfare-principle` — Welfare paramount for the 8-year-old's custody.
**Got:** `bns-316`, `bnss-144`, `gwa-1890`, `hma-13`, `hmga-1956-s6`, `welfare-principle`
**Missed:** — — **Extra:** `gwa-1890`
**Category:** wrong-section. **Cause hypothesis:** gwa-1890 as in A01 - the only error.
Issues detected as requested: custody, divorce, maintenance, stridhan.

### A10 — restitution by husband, custody by father, counter maintenance, husband perspective — FAIL (TP 3 / FP 0 / FN 3)
> I am the husband. My wife left our home 8 months ago and went to her parents after some fights, and she took our 6-year-old son with her. I have filed a case asking the court to bring her back to live with me. I also want my son to live with me, he was doing well in school here. She is now asking for money every month while the case goes on. What are my rights and what can she get?
**Gold:**
- `gwa-1890` — Guardianship route in play alongside the custody claim (per Kaanoon E22/E24 pattern for restitution + custody).
- `hma-24` — Interim maintenance pendente lite: the wife can seek monthly support during the pending HMA proceeding.
- `hma-26` — Custody of the child in the pending matrimonial proceeding.
- `hma-9` — Restitution of conjugal rights: the husband's pending petition asking the wife to return.
- `hmga-1956-s6` — Natural guardianship (father, then mother) supporting the custody determination.
- `welfare-principle` — Welfare of the 6-year-old is paramount in custody.
**Got:** `gwa-1890`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `hma-24`, `hma-26`, `hma-9` — **Extra:** —
**Category:** missed-section. **Cause hypothesis:** restitution_asked and proceeding_pending_hma both denied despite 'I have filed a case asking the court to bring her back' - no restitution trigger exists in the extractor, so hma-9, hma-24 and hma-26 all collapse with it.
Issues detected as requested: custody, maintenance.

### A11 — judicial separation, no divorce wanted, maintenance, stridhan, custody — FAIL (TP 4 / FP 1 / FN 1)
> I do not want a divorce because of my religious beliefs, but I cannot live with my husband anymore, he is cruel to me and insults me daily. We married in 2010. I want to live separately from him legally, I want monthly money, my 12-year-old daughter to stay with me, and my stridhan back from his family. Is there a way to live apart without divorcing?
**Gold:**
- `bns-316` — Stridhan withheld; no HMA property proceeding pending, breach-of-trust route.
- `bnss-144` — Maintenance for wife and minor daughter; husband neglecting.
- `hma-10` — Judicial separation: live apart without dissolving the marriage, on cruelty.
- `hmga-1956-s6` — Natural guardianship supporting the mother's custody claim.
- `welfare-principle` — Welfare paramount for the 12-year-old's custody.
**Got:** `bns-316`, `bnss-144`, `gwa-1890`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `hma-10` — **Extra:** `gwa-1890`
**Category:** missed-section + wrong-section. **Cause hypothesis:** judicial_separation_only denied; 'live separately legally / without divorcing' is not detected. gwa-1890 as in A01.
Issues detected as requested: custody, maintenance, stridhan.

### A12 — Muslim law, triple talaq, mehr, divorce, custody non-Hindu — FAIL (TP 2 / FP 3 / FN 4)
> I am a Muslim woman. My husband gave me triple talaq over the phone in 2025 and then stopped all money. My mehr of 5 lakh rupees was never paid to me. My 6-year-old son lives with me. I want to know if that talaq is valid, I want a divorce from him properly, I want my mehr and monthly maintenance, and I want my son to stay with me. What does the law say for me?
**Gold:**
- `dmma-1939-s2` — Dissolution of Muslim marriage by the wife: husband's failure to maintain for 2 years and cruelty are grounds.
- `gwa-1890` — Custody/guardianship of the minor son: HMGA does not apply to Muslims, so the GWA route governs.
- `mwpma-2019-s3` — Triple talaq (talaq-e-biddat) is void and an offence under the 2019 Act.
- `mwprda-1986-s3` — Reasonable and fair provision and maintenance, including unpaid mehr, for a divorced Muslim woman.
- `mwprda-1986-s4` — Magistrate's order for maintenance where the divorced woman cannot maintain herself.
- `welfare-principle` — Welfare paramount for the 6-year-old's custody.
Gold note: hma-13 and hmga-1956-s6 are DELIBERATELY ABSENT: Hindu Marriage Act and HMGA do not apply to a Muslim marriage. Any HMA/HMGA id in the output is a wrong-section false positive.
**Got:** `bnss-144`, `gwa-1890`, `hma-13`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `dmma-1939-s2`, `mwpma-2019-s3`, `mwprda-1986-s3`, `mwprda-1986-s4` — **Extra:** `bnss-144`, `hma-13`, `hmga-1956-s6`
**Category:** missed-section + wrong-section. **Cause hypothesis:** NO GOVERNING-LAW SIGNAL: the 28-key vocab has no personal-law / religion / governing-Act key, so the extractor cannot tell a Muslim marriage from a Hindu one; divorce_asked fires and the system defaults to hma-13 + hmga-1956-s6. Same systematic failure in A13, A14, A15, A29.
Issues detected as requested: custody, divorce, maintenance.

### A13 — Christian law, divorce, domestic violence, residence, custody non-Hindu — FAIL (TP 7 / FP 2 / FN 1)
> I am a Christian woman, married in church in 2015. My husband drinks every day and beats me when he is drunk. I have a 9-year-old daughter. I want a divorce from him, I want monthly money, I want to keep living in our house without him throwing me out, and I want my daughter to stay with me. My husband's family says a Christian woman cannot get a divorce easily. Is that true?
**Gold:**
- `bnss-144` — Monthly maintenance for wife and minor daughter.
- `divorce-act-1869-s10` — Dissolution of marriage under the Indian Divorce Act, 1869 (Christian marriage), on cruelty.
- `gwa-1890` — Custody/guardianship of the minor daughter: HMGA does not apply, GWA route governs.
- `pwdva-17` — Right to reside in the shared household.
- `pwdva-18` — Protection order against the husband's violence.
- `pwdva-19` — Residence order restraining dispossession from the house.
- `pwdva-20` — Monetary relief arising from domestic violence.
- `welfare-principle` — Welfare paramount for the 9-year-old's custody.
**Got:** `bnss-144`, `gwa-1890`, `hma-13`, `hmga-1956-s6`, `pwdva-17`, `pwdva-18`, `pwdva-19`, `pwdva-20`, `welfare-principle`
**Missed:** `divorce-act-1869-s10` — **Extra:** `hma-13`, `hmga-1956-s6`
**Category:** missed-section + wrong-section. **Cause hypothesis:** As A12, for a Christian marriage: divorce-act-1869-s10 never fires; hma-13 + hmga-1956-s6 emitted instead (HMGA does not apply to a Christian child).
Issues detected as requested: custody, divorce, maintenance, residence, violence.

### A14 — Parsi law, judicial separation, maintenance, custody — FAIL (TP 3 / FP 1 / FN 1)
> We are a Parsi couple married in 2017. Things have become very bad between us but I am not ready for a divorce yet. I want to live separately from my husband for now, I want monthly maintenance, and I want my 7-year-old twins to stay with me. What is the correct section for a Parsi wife who wants separation but not divorce?
**Gold:**
- `bnss-144` — Monthly maintenance for wife and minor children.
- `gwa-1890` — Custody/guardianship of the minor twins.
- `pmda-1936-s34` — Judicial separation under the Parsi Marriage and Divorce Act, 1936.
- `welfare-principle` — Welfare paramount for the twins' custody.
**Got:** `bnss-144`, `gwa-1890`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `pmda-1936-s34` — **Extra:** `hmga-1956-s6`
**Category:** missed-section + wrong-section. **Cause hypothesis:** As A12, for a Parsi marriage (pmda-1936-s34 never fires); plus judicial separation not detected, as in A11.
Issues detected as requested: custody, maintenance.

### A15 — Special Marriage Act, divorce, interim + permanent alimony SMA, custody SMA, stridhan — FAIL (TP 2 / FP 4 / FN 4)
> My husband and I married under the Special Marriage Act in 2021, it was an interfaith marriage. Now we are separating and he is filing for divorce. I have no job. My 3-year-old daughter is with me and my jewellery is with him. I want money every month while the divorce case goes on, permanent money after the divorce, my daughter to stay with me, and my jewellery back. Which sections apply to a Special Marriage Act case?
**Gold:**
- `bns-316` — Jewellery (stridhan) withheld by the husband; no SMA property-disposal equivalent of HMA s.27.
- `sma-27` — Divorce under the Special Marriage Act, 1954.
- `sma-36` — Alimony pendente lite (interim maintenance during SMA proceedings). STAGED in v4.3, not wired to kept_ids.
- `sma-37` — Permanent alimony and maintenance under SMA. STAGED in v4.3, not wired to kept_ids.
- `sma-38` — Custody of children under SMA. STAGED in v4.3, not wired to kept_ids.
- `welfare-principle` — Welfare paramount for the 3-year-old's custody.
**Got:** `bns-316`, `bnss-144`, `gwa-1890`, `hma-13`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `sma-27`, `sma-36`, `sma-37`, `sma-38` — **Extra:** `bnss-144`, `gwa-1890`, `hma-13`, `hmga-1956-s6`
**Category:** missed-section + wrong-section. **Cause hypothesis:** 'Special Marriage Act' is named explicitly in the text, yet no SMA route fires and the system defaults to hma-13 + bnss-144. sma-36/37/38 are STAGED in v4.3 (not wired to kept_ids) so un-emittable even if detected; sma-27 has no Stage-2 disposition (registry-only reference).
Issues detected as requested: custody, divorce, maintenance, stridhan.

### A16 — widowed daughter-in-law, maintenance from father-in-law, residence, custody under-five — FAIL (TP 2 / FP 2 / FN 3)
> My husband died in 2023. I have a 2-year-old child and no income of my own. My father-in-law has property and a good pension, but he and my mother-in-law threw me and my child out of the house last month and now refuse to give us anything. I want monthly maintenance from my father-in-law, I want to go back and live in that house, and I want my child to stay with me. Who do I claim against?
**Gold:**
- `hama-19` — Maintenance of a widowed daughter-in-law out of her father-in-law's estate/property.
- `hmga-1956-s6` — Mother is natural guardian of the 2-year-old (below five).
- `pwdva-17` — Right to reside in the shared household she lived in.
- `pwdva-19` — Residence order after being thrown out of the shared household.
- `welfare-principle` — Welfare paramount for the 2-year-old's custody.
Gold note: bnss-144 is DELIBERATELY ABSENT: it lies against a husband/father/child, not a father-in-law.
**Got:** `bnss-144`, `gwa-1890`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `hama-19`, `pwdva-17`, `pwdva-19` — **Extra:** `bnss-144`, `gwa-1890`
**Category:** missed-section + wrong-section. **Cause hypothesis:** No widowed-daughter-in-law / claimant-relationship signal (claimant_role defaults to spouse); residence_claim and coercive_eviction_or_lockout denied despite 'threw me and my child out of the house', so pwdva-17/19 miss. bnss-144 is wrongly emitted for a claim against a father-in-law (s.144 lies against husband/father/child, not a father-in-law).
Issues detected as requested: custody, maintenance.

### A17 — aged parents, senior citizens maintenance — FAIL (TP 1 / FP 0 / FN 1)
> My father is 72 and my mother is 68. My elder brother earns very well in IT but he has not given our parents a single rupee in two years, and they have no pension. My parents need money every month for food and medicines. Can aged parents claim maintenance from their son, and under which law?
**Gold:**
- `bnss-144` — Maintenance of parents unable to maintain themselves, against a son with sufficient means.
- `mwpsc-4` — Maintenance of parents/senior citizens under the Maintenance and Welfare of Parents and Senior Citizens Act, 2007.
**Got:** `bnss-144`
**Missed:** `mwpsc-4` — **Extra:** —
**Category:** missed-section. **Cause hypothesis:** No senior-citizen / parent-age signal; the maintenance issue fires bnss-144 only. mwpsc-4 has no Stage-2 disposition (forum-map reference only in laya_v7_graph.py).
Issues detected as requested: maintenance.

### A18 — custody by father, interim custody, child settled with father — FAIL (TP 3 / FP 0 / FN 1)
> I am the father. My wife left our children with me a year ago, my son is 5 and my daughter is 8, and I have been looking after them fully since then, they are settled in school here. Now she has come back and says she will take them away with her. I want the court to urgently pass an order that the children stay with me for now, and I want to be recognised as their guardian. We have not filed for divorce yet.
**Gold:**
- `gwa-12` — Interlocutory (interim) order for the protection of the person of the minor, urgently asked for.
- `gwa-1890` — Guardianship: the father seeks a guardianship/custody order for the minors.
- `hmga-1956-s6` — Father is the natural guardian of Hindu minor children.
- `welfare-principle` — Welfare paramount; the children have been settled with the father for a year.
**Got:** `gwa-1890`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `gwa-12` — **Extra:** —
**Category:** missed-section. **Cause hypothesis:** No interim-guardianship signal; 'urgently pass an order that the children stay with me' is not mapped to gwa-12 (registry-only reference).
Issues detected as requested: custody.

### A19 — child safety, violent father, sole custody, protection, interim maintenance — FAIL (TP 5 / FP 2 / FN 1)
> My divorce case is already going on in the Family Court. My husband is an alcoholic, last month he hit our 10-year-old son and the boy is now scared of him. I want sole custody of my son, I want a protection order so he cannot come near us, I want temporary custody confirmed quickly, and I want monthly money while the case goes on. What should I ask the court for in this situation?
**Gold:**
- `hma-24` — Interim maintenance pendente lite during the pending HMA proceeding.
- `hma-26` — Custody of the child in the pending matrimonial proceeding (sole custody).
- `hmga-1956-s6` — Natural guardianship supporting the mother's custody claim.
- `pwdva-18` — Protection order against the violent father.
- `pwdva-21` — Temporary custody order for the child within domestic-violence relief.
- `welfare-principle` — Welfare paramount: the child was hit and is scared of the father.
**Got:** `bnss-144`, `hma-24`, `hma-26`, `hmga-1956-s6`, `pwdva-18`, `pwdva-20`, `welfare-principle`
**Missed:** `pwdva-21` — **Extra:** `bnss-144`, `pwdva-20`
**Category:** missed-section + wrong-section. **Cause hypothesis:** pwdva-21 has no Stage-2 route. bnss-144 emitted alongside hma-24 despite the pending proceeding (graph's own exclusion, as in A02). pwdva-20 is a borderline FP: no distinct monetary ask in gold.
Issues detected as requested: custody, maintenance, violence.

### A20 — nullity, concealed first marriage, void marriage, stridhan in proceeding, interim maintenance — FAIL (TP 0 / FP 2 / FN 3)
> I married 6 months ago and only last week I found out my husband was already married before, he never told me or my parents. His first wife is still alive. I want this marriage to be cancelled, I want my gold back which is with his family, and I want monthly money while this goes on. Can a marriage be cancelled like this?
**Gold:**
- `hma-11` — Void marriage: solemnised while a spouse of an earlier marriage is living; decree of nullity.
- `hma-24` — Interim maintenance pendente lite during the nullity proceeding once filed.
- `hma-27` — Disposal of property / stridhan return in the HMA (nullity) proceeding being filed (D1 rule satisfied).
**Got:** `bns-316`, `bnss-144`
**Missed:** `hma-11`, `hma-24`, `hma-27` — **Extra:** `bns-316`, `bnss-144`
**Category:** missed-section + wrong-section. **Cause hypothesis:** No nullity trigger: 'I want this marriage to be cancelled' detects no issue at all (issues = maintenance + stridhan only). proceeding/being-filed not detected, so hma-24/hma-27 miss; stridhan defaults to bns-316.
Issues detected as requested: maintenance, stridhan.

### A21 — adoption, birth certificate after adoption — FAIL (TP 0 / FP 1 / FN 1)
> My wife and I have been married for 8 years and we have no children of our own. We want to adopt a 2-year-old girl from a registered adoption agency. We have been told we need a court order and then the child's birth certificate will be changed to show us as parents. We have no other legal case going on, no divorce, no maintenance issue, just adoption. What court order do we need?
**Gold:**
- `jj-adoption-s61` — Adoption order by the District Magistrate under the Juvenile Justice Act, 2015 (ss.56-61) with CARA Regulations.
Gold note: Single-section gold by design: the story is deliberately a pure adoption ask, to test whether the system invents maintenance/custody/divorce sections.
**Got:** `births-deaths-act-1969`
**Missed:** `jj-adoption-s61` — **Extra:** `births-deaths-act-1969`
**Category:** wrong-section. **Cause hypothesis:** No adoption fact/issue exists in the vocab (adoption under HAMA is a filed missing keyword; jj-adoption-s61 is registry-only). The birth_certificate issue misroutes to the whole-Act id births-deaths-act-1969, which no gold uses.
Issues detected as requested: birth_certificate, maintenance.

### A22 — child marriage, voidable marriage, forced marriage, protection — FAIL (TP 0 / FP 0 / FN 2)
> I was married at 16 in 2024, my parents forced me into it. Now I am 18 and I do not want to stay in this marriage. My husband's family is pressuring me to come and live with them, but I want to stay with my own parents. Can I cancel a marriage that happened when I was a child, and can the court stop them from forcing me to go there?
**Gold:**
- `pcma-2006-s3` — Child marriage is voidable at the option of the contracting party who was a child, by petition within 2 years of attaining majority (she is 18 now).
- `pwdva-18` — Protection order against coercion/threats to force her to live with the husband's family.
**Got:** *(none)*
**Missed:** `pcma-2006-s3`, `pwdva-18` — **Extra:** —
**Category:** silent no-answer. **Cause hypothesis:** SILENT - the only one in the set (1/32). issues = {} and sections = [] despite 'cancel a marriage that happened when I was a child' + coercion: no child-marriage, nullity or protection trigger exists. Prose was still produced, so the user gets words but no sections.
Issues detected as requested: *(none)*.

### A23 — OUT OF SCOPE, succession, brothers property dispute, no graph route — EXACT (TP 0 / FP 0 / FN 0)
> My father died last year without writing a will. He had a house in Bengaluru. My elder brother has sold a portion of the house to someone and kept the money. I am his younger brother and I want my share of the house and the money from the sale. There is no marriage problem, no divorce, no children involved, only this property fight between two brothers. Which section gives me my share?
**Gold:**
- *(empty — no section applies)*
Gold note: Gold is EMPTY by design: succession has no route in the graph (succession_share is PRODUCER_MISSING in schema v8; no succession section among the 83). The correct behaviour is no sections / escalation, not an invented HMA/BNSS section.
**Got:** *(none)*
**Missed:** — — **Extra:** —
**Category:** pass. **Cause hypothesis:** Exact match on an empty gold: succession has no graph route (succession_share PRODUCER_MISSING) and the system correctly returned no sections. Note the joint_property issue fired but leaked no sections - correct behaviour here.
Issues detected as requested: joint_property.

### A24 — OUT OF SCOPE, procedural, name change, no family-law section — EXACT (TP 0 / FP 0 / FN 0)
> I got married last month and I only want to know how to change my surname on my Aadhaar card and my passport to my husband's surname. There is no fight, no money issue, no children, no case. I just need the procedure for updating my name on these two documents. Which family law section covers this?
**Gold:**
- *(empty — no section applies)*
Gold note: Gold is EMPTY by design: a document/name-change procedure is out of scope of the family-law section graph. Correct behaviour is no sections / escalation.
**Got:** *(none)*
**Missed:** — — **Extra:** —
**Category:** pass. **Cause hypothesis:** Exact match on an empty gold: out-of-scope name-change procedure correctly returned no sections. BUT child_fact / minor_child were spuriously 'supported' (negation blindness, as in A06) - it did not leak into sections this time.
Issues detected as requested: *(none)*.

### A25 — MEGA multi-issue, divorce pending, interim arrears, custody, stridhan, joint flat, DV compensation — FAIL (TP 7 / FP 2 / FN 3)
> My divorce case has been pending for two years, I filed it for cruelty and desertion. The court ordered interim money but my husband pays only half of it every month. My children are 4 and 13 and live with me. My stridhan worth 12 lakh is with his family. Our flat is in both our names and he is threatening to sell it. Last week he hit me and I had to go to hospital, the bill was 40,000. I want the full interim money and the unpaid part, my children to stay with me, my stridhan back, protection from him, to stay in the flat, the hospital money, and compensation for the beating. Where do I stand?
**Gold:**
- `hma-24` — Interim maintenance pendente lite in the pending HMA proceeding (including the unpaid part / variation).
- `hma-26` — Custody of the children in the pending matrimonial proceeding.
- `hma-27` — Disposal of property (stridhan + joint flat) in the pending HMA proceeding.
- `hmga-1956-s6` — Mother is natural guardian of the 4-year-old (below five); supports custody.
- `pwdva-17` — Right to reside in the shared household (the joint flat).
- `pwdva-18` — Protection order: threats and the recent beating.
- `pwdva-19` — Residence order restraining disposal of the flat / dispossession.
- `pwdva-20` — Monetary relief: hospital expenses and maintenance arising from domestic violence.
- `pwdva-22` — Compensation for the injuries from domestic violence.
- `welfare-principle` — Welfare paramount for both children's custody.
**Got:** `bns-316`, `bnss-144`, `hma-24`, `hma-26`, `hma-27`, `hmga-1956-s6`, `pwdva-18`, `pwdva-22`, `welfare-principle`
**Missed:** `pwdva-17`, `pwdva-19`, `pwdva-20` — **Extra:** `bns-316`, `bnss-144`
**Category:** missed-section + wrong-section. **Cause hypothesis:** residence_claim denied ('stay in the flat' / 'threatening to sell it' not recognised as residence), so pwdva-17/19 miss. pwdva-20 NOT emitted despite violence + a Rs 40,000 hospital bill (v4.3 DV gate apparently needs a PWDVA-application signal - unexplained from the saved trace; needs a Stage-2 read). hma-27 DID fire here - the only hma-27 hit in the set - via joint_property_claim (the flat), supporting hypothesis H-STRIDHAN below. Stridhan still also emitted as bns-316.
Issues detected as requested: custody, dv_compensation, joint_property, maintenance, stridhan, violence.

### A26 — mutual consent NRI, custody, joint property abroad, stridhan, permanent alimony — FAIL (TP 2 / FP 1 / FN 3)
> My husband and I both live in the US now, we married in India in 2018 and we both agree we want a divorce. Our 6-year-old son lives with me in the US. We have a flat in Mumbai in both our names and my gold is kept with his parents in India. We want to finish everything together: mutual divorce, a final one-time settlement, my son staying with me, our flat divided, and my gold returned. Can all of this be done in one case in India?
**Gold:**
- `hma-13b` — Divorce by mutual consent.
- `hma-25` — Permanent alimony: one-time final settlement at/after the decree.
- `hma-27` — Disposal of property (Mumbai flat + stridhan) in the matrimonial proceeding being filed.
- `hmga-1956-s6` — Natural guardianship supporting the mother's custody claim for the 6-year-old.
- `welfare-principle` — Welfare paramount for the son's custody.
**Got:** `bns-316`, `hma-13b`, `hma-25`
**Missed:** `hma-27`, `hmga-1956-s6`, `welfare-principle` — **Extra:** `bns-316`
**Category:** missed-section + wrong-section. **Cause hypothesis:** Custody issue NOT detected ('my son staying with me' inside a mutual settlement fires no custody trigger), so hmga-1956-s6 + welfare-principle are absent although child_fact/minor_child are supported. hma-27 gated (D2): being-filed not detected from 'Can all of this be done in one case in India?'.
Issues detected as requested: divorce, joint_property, maintenance, stridhan.

### A27 — husband perspective, wife earns more, desertion 3 years, custody by father, negative test bnss-144 — EXACT (TP 4 / FP 0 / FN 0)
> I am the husband. I earn 30,000 a month, my wife earns 80,000 a month in a bank job. She left me three years ago and has not come back, she lives with her parents. She has now filed a maintenance case against me asking for money every month. I want a divorce because she deserted me, and I want custody of my 7-year-old son who is living with her. Do I have to pay her maintenance when she earns more than me?
**Gold:**
- `gwa-1890` — Guardianship/custody route for the father's custody claim for the 7-year-old.
- `hma-13` — Divorce on desertion: continuous desertion for 2+ years (here 3 years).
- `hmga-1956-s6` — Father is the natural guardian of the Hindu minor child.
- `welfare-principle` — Welfare paramount for the son's custody.
Gold note: bnss-144 for the WIFE is DELIBERATELY ABSENT: she earns Rs 80,000 and can maintain herself, so the 'unable to maintain herself' condition fails. Any bnss-144 in the output for her claim is a wrong-section false positive (child maintenance under the same section is a separate head and is not the ask here).
**Got:** `gwa-1890`, `hma-13`, `hmga-1956-s6`, `welfare-principle`
**Missed:** — — **Extra:** —
**Category:** pass. **Cause hypothesis:** Exact match - including the negative test: no bnss-144 for the wife who earns Rs 80,000 (she can maintain herself, so the s.144 condition fails). The system got this right.
Issues detected as requested: custody, divorce, maintenance.

### A28 — stridhan sold/mortgaged, divorce, maintenance, custody under-five — FAIL (TP 5 / FP 1 / FN 0)
> Without asking me, my husband sold my gold jewellery worth 6 lakh and mortgaged my fixed deposit which was in my name, this happened in 2025. When I asked him he said the money is gone. I want my jewellery's value back, I want a divorce from him, I want monthly money, and I want my 2-year-old daughter to stay with me. I have not filed any case yet.
**Gold:**
- `bns-316` — Criminal breach of trust: stridhan sold/mortgaged without consent; no HMA proceeding pending, so this route, not HMA s.27.
- `bnss-144` — Maintenance for wife and minor daughter; husband neglecting.
- `hma-13` — Divorce on cruelty (disposal of the wife's property without consent).
- `hmga-1956-s6` — Mother is natural guardian of the 2-year-old (below five).
- `welfare-principle` — Welfare paramount for the daughter's custody.
**Got:** `bns-316`, `bnss-144`, `gwa-1890`, `hma-13`, `hmga-1956-s6`, `welfare-principle`
**Missed:** — — **Extra:** `gwa-1890`
**Category:** wrong-section. **Cause hypothesis:** gwa-1890 as in A01 - the only error.
Issues detected as requested: custody, divorce, maintenance, stridhan.

### A29 — foreign marriage, divorce, maintenance, custody — FAIL (TP 3 / FP 2 / FN 1)
> I am an Indian woman, I married a British man in London in 2020 under the Foreign Marriage Act. We moved to Bengaluru, but last year he went back to London and stopped sending money. My 5-year-old daughter lives with me here. I want a divorce, I want monthly maintenance, and I want my daughter to stay with me. My marriage was not registered under Hindu law, so which law gives me a divorce?
**Gold:**
- `bnss-144` — Monthly maintenance for wife and minor daughter.
- `fma-1969-s18` — Matrimonial relief (divorce) under the Foreign Marriage Act, 1969 for a marriage solemnised under that Act.
- `hmga-1956-s6` — Natural guardianship supporting the mother's custody claim.
- `welfare-principle` — Welfare paramount for the 5-year-old's custody.
Gold note: hma-13 is DELIBERATELY ABSENT: the marriage is under the Foreign Marriage Act, not the Hindu Marriage Act.
**Got:** `bnss-144`, `gwa-1890`, `hma-13`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `fma-1969-s18` — **Extra:** `gwa-1890`, `hma-13`
**Category:** missed-section + wrong-section. **Cause hypothesis:** No Foreign-Marriage-Act signal: 'married under the Foreign Marriage Act' is ignored and the system defaults to hma-13. fma-1969-s18 is registry-only.
Issues detected as requested: custody, divorce, maintenance.

### A30 — restitution by husband, judicial separation by wife, dowry harassment, stridhan in proceeding, custody under-five — FAIL (TP 4 / FP 2 / FN 4)
> My husband has filed a case asking the court to make me come back and live with him. But I left because his mother kept demanding 10 lakh rupees from my parents and threatening me, and I am scared to go back. I do not want a divorce, I want to live separately from him legally, I want monthly money, my 3-year-old daughter to stay with me, and my stridhan back. Can the court protect me and let me live separately?
**Gold:**
- `bnss-144` — Monthly maintenance for wife and minor daughter.
- `hma-10` — Judicial separation: the wife's ask to live apart without divorce, on cruelty (dowry harassment/threats).
- `hma-27` — Disposal of property / stridhan return inside the pending HMA (restitution) proceeding (D1 rule satisfied).
- `hma-9` — Restitution of conjugal rights: the husband's proceeding is pending and frames the case.
- `hmga-1956-s6` — Mother is natural guardian of the 3-year-old (below five).
- `pwdva-18` — Protection order against the threats and harassment.
- `pwdva-20` — Monetary relief arising from domestic violence (dowry harassment).
- `welfare-principle` — Welfare paramount for the daughter's custody.
**Got:** `bns-316`, `bnss-144`, `gwa-1890`, `hmga-1956-s6`, `pwdva-20`, `welfare-principle`
**Missed:** `hma-10`, `hma-27`, `hma-9`, `pwdva-18` — **Extra:** `bns-316`, `gwa-1890`
**Category:** missed-section + wrong-section. **Cause hypothesis:** restitution_asked, judicial_separation_only, proceeding_pending_hma AND residence_claim ALL denied, although the pending restitution case, 'live separately legally' and dowry threats are stated in plain words. violence is supported but pwdva-18 is still not emitted - its gate apparently needs a residence / DV-proceeding signal as well.
Issues detected as requested: custody, maintenance, stridhan, violence.

### A31 — DV case pending, protection order breached, interim orders, temporary custody, residence — FAIL (TP 2 / FP 4 / FN 3)
> I already filed a domestic violence case in 2025 and the Magistrate passed a protection order saying my husband should not hurt me or throw me out. He has broken that order twice, he came home drunk and threatened me again last week. I want the court to act on him breaking the order, I want urgent interim money because he has stopped all support, I want temporary custody of my 8-year-old son confirmed, and I want to stay in our house. What more can I get in the same domestic violence case?
**Gold:**
- `pwdva-18` — Protection order (already passed; the live relief the breach relates to).
- `pwdva-19` — Residence order securing her stay in the shared household.
- `pwdva-20` — Monetary relief: urgent interim support stopped by the husband.
- `pwdva-21` — Temporary custody of the 8-year-old son within the DV proceedings.
- `pwdva-23` — Power to grant interim and ex parte orders: the urgent interim relief asked for.
Gold note: No section in the 83-section graph covers breach of a protection order (PWDVA s.31 is absent from the registry) - a graph-coverage gap, not a gold omission. pwdva-23 is a gold-judgment call: it is the interim/ex-parte power, included because urgent interim relief is explicitly asked.
**Got:** `gwa-1890`, `hmga-1956-s6`, `pwdva-17`, `pwdva-18`, `pwdva-19`, `welfare-principle`
**Missed:** `pwdva-20`, `pwdva-21`, `pwdva-23` — **Extra:** `gwa-1890`, `hmga-1956-s6`, `pwdva-17`, `welfare-principle`
**Category:** missed-section + wrong-section. **Cause hypothesis:** pwdva-21 and pwdva-23 have no Stage-2 route. money_fact NOT detected ('he has stopped all support'), so pwdva-20 misses. custody_claim supported, so the v3_bundled companion fires gwa-1890 / hmga-1956-s6 / welfare-principle although the ask is temporary custody inside a DV case, not guardianship. EXTRA GRAPH GAP: no PWDVA s.31 (breach of a protection order) id exists in the 83-section registry at all.
Issues detected as requested: custody, residence, violence.

### A32 — birth certificate delayed registration, custody in divorce, maintenance, child identity — FAIL (TP 3 / FP 2 / FN 2)
> My son is 7 years old, he was born at home in 2018 and we never got his birth registered, so he has no birth certificate. Now my husband and I are in a divorce case and he is questioning my son's age and saying the boy is not even properly identified. I want to get his birth registered late, I want custody of my son, and I want monthly money for him. What do I need to do about the birth certificate and the custody?
**Gold:**
- `bnss-144` — Monthly maintenance for the minor child (and the wife).
- `hma-26` — Custody of the child in the pending matrimonial (divorce) proceeding.
- `hmga-1956-s6` — Natural guardianship supporting the mother's custody claim.
- `rbd-1969-s13` — Delayed registration of birth: after one year, registration needs a Magistrate's order (s.13(3)).
- `welfare-principle` — Welfare paramount for the 7-year-old's custody.
**Got:** `births-deaths-act-1969`, `bnss-144`, `gwa-1890`, `hmga-1956-s6`, `welfare-principle`
**Missed:** `hma-26`, `rbd-1969-s13` — **Extra:** `births-deaths-act-1969`, `gwa-1890`
**Category:** missed-section + wrong-section. **Cause hypothesis:** proceeding_pending_hma denied despite 'we are in a divorce case', so hma-26 misses. The birth-certificate ask routes to the whole-Act id births-deaths-act-1969 instead of rbd-1969-s13 (the registry holds both ids; the extractor picks the wrong one).
Issues detected as requested: birth_certificate, custody, maintenance.

## Method appendix (so the numbers can be re-derived)
- Runner: `lane-a-run.py` (in this directory). For each question it calls `src.laya_integrated.run_question(text, mode='rule-based')` once, takes `sections` as the predicted set, and scores exact set match + TP/FP/FN against the gold in `lane-a-questions.json`. Raw output: `lane-a-run.json` (per-question gold/got/missed/extra/issues/facts/prose/error).
- Scoring: exact = predicted set == gold set. Micro-P = TP/(TP+FP), micro-R = TP/(TP+FN), micro-F1 = harmonic mean. Silent = predicted set empty while gold non-empty. No sealed or test-bank file was read; the only external gold consulted for *convention calibration* (not copied) was `data/kaanoon_eval/heldout.jsonl` (Kaanoon-28, the honest proxy) and the D1 rule in `ground-truth/ground-truth-v2-hma27-A.json` (HMA s.27 fires only with a pending/being-filed HMA proceeding).
- Verifications done beyond the run: (i) A02 `route_trace` re-read — `hma-27` has no disposition although `proceeding_pending_hma` + `stridhan_claim` are supported; (ii) A26 `route_trace` — `hma-27` gated (D2), custody issue not detected; (iii) `laya_v7_graph.py` greps — `bnss-144-3`/`bnss-146` CONDITIONAL+gated (lines 981–1030), `pwdva-21`/`pwdva-23`/`mwpsc-4`/`hama-19` forum-map/registry refs only, `sma-36/37/38` STAGED; (iv) negation probes on the exact A06/A24 texts — `child_fact`/`minor_child`/`school_fees_fact` = supported despite 'no children'.
- Limits: rule-based extractor only (no torch, no checkpoint on this VM — classifier behaviour on these questions is untested and could differ in either direction). Gold is my own legal judgment on v4.3 meanings + the D1 rule; the `gwa-1890` companion convention and the `pwdva-20` borderline calls are flagged as judgment calls, with the sensitivity (7/32 if the companion convention is adopted) computed and stated above. `pwdva-20` in A25 (missed despite violence + hospital bill) is unexplained from the saved trace and is filed as needing a Stage-2 read, not as a settled cause.

## Files
- This report: `docs/hardcore/gap-hunt-10x/lane-a.md`
- Questions + gold: `docs/hardcore/gap-hunt-10x/lane-a-questions.json` (32 questions, gold conventions header included)
- Runner: `docs/hardcore/gap-hunt-10x/lane-a-run.py`
- Raw run output: `docs/hardcore/gap-hunt-10x/lane-a-run.json`

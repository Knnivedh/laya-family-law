# Decision briefs — Laya 10x open legal questions (Lane 9)

- **Lane:** 9 (legal-questions decision briefs), 10x accuracy push ordered 2026-11-30 ~06:23 IST, escalated ~07:49 IST to 10+ concurrent lanes
- **Date:** 2026-11-30
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only)
- **Status: NONE OF THE 18 QUESTIONS IS DECIDED HERE.** Every brief below is written so a human legal reviewer can decide the question in one reading. No convention call, no relabelling instruction, and no graph change is made or recommended on the strength of this file.
- **Sources read:** `docs/hardcore/legal-questions-10x.md` (Fix Lane 1 consolidation of the 18 questions); `docs/hardcore/gap-hunt-10x/lane-f.md` §3 (merged gaps) and §6 (consolidated open-questions list); `docs/hardcore/gap-hunt-10x/lane-c.md` (per-cluster evidence, §§1–4); `docs/hardcore/gap-hunt-10x/lane-e.md` §6 (M1–M6); `docs/hardcore/gap-hunt-10x/lane-d.md` (PC-5 classifier evidence); `ground-truth/hma27-settlement-report.md` (the D1-A settlement, used here only as the model for how a decided question is filed).
- **Guardrails kept:** no file under `test-bank/sealed/` opened. No file modified except this report. No `git commit`. No case citation, statute text, or section number is invented anywhere below: where the text is not in front of the author, it is marked **TO-VERIFY** with the source to check.

## How to read a brief

Each brief has the same five parts:

1. **The question** — stated precisely, with the exact section ids and the fact pattern that triggers it.
2. **The options** — each in plain language, with the evidence for it (record counts, example record ids, what the graph currently does, what the corpus labels say) and what breaks if it is chosen wrongly.
3. **What the decision changes downstream** — ceiling effect, data effect, training effect.
4. **What the reviewer must decide** — the single sentence they need to answer — and **what evidence would settle it** (a judgment citation, India Code text, or textbook rule — the source to check is named; no citation is invented).
5. **Neutral recommendation** — the options are presented without picking one. Where one option is clearly safer as an interim default (usually the current runtime behaviour), it is labelled **"interim default, not a decision"**.

## Numbers the briefs share (read once, not repeated in full each time)

- **Corpus:** `data/synthetic_v8/merged_post_f4.jsonl`, n = 3,857 records (post-F4 / post-quarantine).
- **Oracle ceiling (graph vs corpus labels, F4 runner, independently re-run byte-identical by Lanes C and F):** **2,035 / 3,857 = 52.76%** (EN 490/1,255; KN 831/1,401; Kanglish 714/1,201). This is a graph-vs-labels ceiling, not model accuracy.
- **(b)-class total:** the label-convention clusters carry **582 sole-cause records** (Lane C §4). Deciding all of them one way moves the ceiling to **2,617 / 3,857 = 67.85%**; deciding them the wrong way moves it the other way. Lane F §1.3 C12: the arithmetic is verified; the full sole-cause assignment was **not** independently re-derived (Lane C's decomposition scripts were `/tmp` scratch and are not in the working copy). Per-question sole-cause figures are therefore given only where Lane C/Lane F filed them explicitly; elsewhere the brief gives the **cluster record count** and labels any percentage derived from it as an **upper bound**, not a sole-cause recovery.
- **Quarantine:** 948 records sit in `data/synthetic_v8/quarantine_probe.jsonl` (Q-STR 355 / Q-F5E2 262 / Q-M2 81 / Q-M6ii 250) and are **outside** the 3,857-record post-F4 corpus. Decisions on Q-STR, Q-F5E2, Q-M2, Q-M6ii do **not** move the 52.76% ceiling until those records re-enter; they decide whether the 948 re-enter as labelled or relabelled.
- **"Sole-cause"** = a record whose only mismatch cause is that cluster, so fixing that cluster exactly makes the record exact. **"Cluster count"** = records carrying that section add/drop, including records that also mismatch for other reasons.

## The model for a decided question (D1-A, HMA s.27 — already settled, not re-decided here)

D1-A is the template every decision below should be filed against. It was decided by the user on 2026-11-27 ~09:46 IST and recorded in `ground-truth/hma27-settlement-report.md`:

- **Question decided:** *when* HMA s.27 can be applied — an s.27 application must be made during the pendency of an HMA proceeding (or the proceeding being filed); a freestanding s.27 with no HMA proceeding ever filed is not available, the correct label then being the Family Court property suit under FCA s.7(1) Expl. (c) / CPC s.151.
- **Evidence that settled it:** *Astha Thakur v. Dhananjay Kanwar*, FAO (FC) No. 29 of 2022, Himachal Pradesh High Court, Division Bench, decided 31 December 2025, neutral citation 2025:HHC:46178 — verified from the judgment (Indian Kanoon fragment, paras 2, 14, 18, 20, 21) + LiveLaw report. **Scope limit stated in the settlement itself:** the s.27 application in *Astha Thakur* was filed *during pendency* (HMA Pet. No. 140/2016); the case does **not** decide a freestanding s.27 with no proceeding ever filed, is a single-HC Division Bench (not binding outside HP, not SC), and paras 3–13, 15–17, 19 were not read in full.
- **What was filed:** v2 ground truth frozen at 53 sections (57 → 53; HMA 27 removed from K0, H3, H10, H15 only; BNS 316 kept on all four), erratum filed, D2 gate patch built and validated (363 lines) and shipped **in the same logged change as the decision, never alone** — the settlement states explicitly that applying the gate alone under the old GT would make K0/H3/H10/H15 non-exact by HMA 27 false-negative.
- **What it did NOT decide (and why it matters here):** D1-A settles *when* s.27 applies, not *what property* it covers. Q-STR and Q-F5E2 below are the undecided property questions, and they must not be treated as settled by D1-A.

A decision on any of the 18 questions below should be filed the same way: the option chosen, the verifying source (citation or India Code text actually read), the scope limit of that source, the exact GT/label change, and the gate/graph change shipped in the same logged change.

---

# Brief 1 — Q-LOCKOUT-18: Lockout alone (no violence): PWDVA s.18 or not?

## 1. The question

Fact pattern: `coercive_eviction_or_lockout` supported + `residence_claim` supported, `violence` **not** positive. The claimant has been locked out of (or evicted from) the shared household and claims residence; no violence is alleged.

Precise question: **does a lockout alone, without violence, trigger a PWDVA s.18 protection order (`pwdva-18`), or is it only a residence-order trigger under ss.17/19 (`pwdva-17`, `pwdva-19`)?**

## 2. The options

**Option A — graph as-is: a lockout alone IS a s.18 trigger.**
- Plain language: being locked out is itself domestic violence of a kind that warrants a protection order, so s.18 is listed alongside ss.17/19.
- Evidence for it: the same fact shape expects `pwdva-18` in **461** records (families SF-RES-01-S00..S11, SF-RES-03/04/06/08/11-Sxx, SF-STR-09-Sxx). The v4.3 gate deliberately kept the lockout limb in the s.18 signal for exactly this reason.
- What the graph currently does: emits `pwdva-18` on the lockout limb — i.e. it already implements Option A.
- What breaks if it is chosen wrongly: the 247 records below would need `pwdva-18` added to their labels, and the graph would be right to keep emitting it; choosing A when B is correct means the system over-lists a protection order on every lockout-only case (a false protection-order answer on real questions, and 247 corpus records stay mismatching).

**Option B — labels as-is: a lockout alone is only a residence-order trigger (ss.17/19).**
- Plain language: a lockout without violence is a residence dispute, not a protection-order case; ss.17/19 are the answer and s.18 is not listed.
- Evidence for it: the same fact shape does **not** expect `pwdva-18` in **247** records (families SF-RES-01 base, SF-RES-05-S00..S11, SF-RES-09-S00..S11, SF-RES-10/12, SF-MUL-01, SF-PR-06A). E.g. LAYA8-RES-0001/0003/0005 expect `[pwdva-17, pwdva-19]` and get `pwdva-18` added by the graph.
- What breaks if it is chosen wrongly: removing the lockout limb from the s.18 signal breaks the **461** records that expect it, to fix 247 — the v4.3 gate kept the limb for this reason. Choosing B when A is correct means the system withholds a protection order from lockout victims who are entitled to one.

**Why this is hard:** the fact shape totals **708** records (461 expect, 247 do not) and **no fact distinguishes the two sides** — whole families go one way or the other. The filed figure "~115 not-expecting" in `pg2-legal-questions.md` was wrong; Lane C recomputed **247** on both corpora (pre-quarantine 4,805 and post-F4 3,857). There is no mechanical fix: any graph change or relabelling picks a side and breaks the other side's records.

## 3. What the decision changes downstream

- **Ceiling effect:** sole-cause **247** records — the largest single (b) lever, **+6.40pp** if decided the way the labels go (Option B, relabelling the graph side) — but only if the decision is right; the wrong call loses the 461-record side instead. (Lane C §4; Lane F §1.3 C12 arithmetic-verified.)
- **Data effect:** Option A → add `pwdva-18` to the 247 not-expecting records' expected sets. Option B → remove the lockout limb from the `pwdva-18` signal in the graph; no label change, but 461 records' expectations must then be checked against the new graph behaviour (they become the records at risk if the call is wrong).
- **Training effect:** the `pwdva-18` head / s.18 gate is the single most consequential gate in the residence family (342 `pwdva-18` adds in the post-F4 oracle: C2a 247 + C2b 65 + C2c 30). Whichever way this goes, the lockout limb's presence or absence in training labels must match the graph, or the classifier learns a contradiction. Also interacts with Q-THREAT-LOCKOUT (Brief 3) and Q-RES17 (Brief 4), which share the same ss.17/18/19 triple.

## 4. What the reviewer must decide

**Single sentence:** "A lockout (or eviction) from the shared household, with no violence alleged, does / does not by itself entitle the claimant to a protection order under PWDVA s.18."

**Evidence that would settle it:** the India Code text of PWDVA ss.3 (definition of domestic violence — TO-VERIFY whether eviction/lockout without violence falls within it), s.18 (protection orders — TO-VERIFY its trigger), and s.19 (residence orders); plus a judgment or textbook treatment of whether dispossession alone, without any act of violence, supports a s.18 order. Check in this order: (1) India Code text of PWDVA ss.3, 18, 19; (2) a reported decision on lockout/dispossession under PWDVA. Do not decide from the corpus split alone — the corpus is the thing in dispute.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the graph as-is (Option A — lockout limb stays in the s.18 signal). Reason: the v4.3 gate deliberately kept it, and removing it breaks 461 records to fix 247. This is a safety-of-default statement only — it preserves the status quo while the legal call is pending; it is not a finding that Option A is correct.

---

# Brief 2 — Q-CHILD-S18: Violence against the child: the claimant's s.18?

## 1. The question

Fact pattern: husband beats the claimant's 3-year-old daughter; the claimant (mother) asks for custody/protection. Labels expect custody-only `[gwa-1890, welfare-principle]`.

Precise question: **does violence against the child trigger the *claimant's own* PWDVA s.18 protection order (`pwdva-18`), or does child endangerment route only through custody/welfare (GWA + welfare principle), not through the claimant's s.18?**

## 2. The options

**Option A — graph as-is: violence against the child triggers the claimant's s.18.**
- Plain language: danger to the child is urgent-safety danger for the claimant household, so the claimant gets a protection order.
- Evidence for it: the graph derives `child_safety_risk` → `urgent_safety_risk` (a dead-key derivation in `src/laya_v7_graph.py`, `derive_dead_keys`) and that fires the s.18 signal. The mechanism is in the graph, not in any label.
- What breaks if it is chosen wrongly: the 65 records would need `pwdva-18` added; choosing A when B is correct means the system lists a protection order for the mother on facts that only support a custody remedy.

**Option B — labels as-is: child endangerment routes only through custody/welfare.**
- Plain language: the child's safety is protected by custody orders, not by giving the mother a s.18 order in her own name.
- Evidence for it: all **65** records are SF-CUS-08-S00..S11 (e.g. LAYA8-CUST-0957/0958/0959) and all expect custody-only `[gwa-1890, welfare-principle]`, with no `pwdva-18` in any expected set. Text sample (KN): "ನನ್ನ ಗಂಡ ಕೋಪದಲ್ಲಿ ನನ್ನ ಮೂರು ವರ್ಷದ ಮಗಳುಳಿಗೆ ಹೊಡೆಯುತ್ತಾನೆ" (my husband beats my three-year-old daughter in anger).
- What breaks if it is chosen wrongly: the graph change is to stop the `child_safety_risk` → `urgent_safety_risk` derivation from firing the s.18 signal; choosing B when A is correct withholds a protection order from a mother whose child is being beaten.

## 3. What the decision changes downstream

- **Ceiling effect:** sole-cause **0** — all 65 records also carry the `hmga-1956-s6` add (cluster C1; the child is 3, mother claimant), so fixing this alone recovers 0 records. It must be fixed together with the C1 age-gate work (Brief 10) to recover any of the 65.
- **Data effect:** Option A → add `pwdva-18` to the 65 records. Option B → no label change; graph change only (sever the derivation → s.18 link).
- **Training effect:** the `urgent_safety_risk` derivation is currently fed **only** by `child_safety_risk` (Lane E §3.2 — it is a partial derivation). Whichever way this goes, the derivation's inputs and the s.18 gate's inputs need to be written down, because the same derivation is the only route by which child-danger facts reach any PWDVA relief.

## 4. What the reviewer must decide

**Single sentence:** "Violence by the respondent against the claimant's minor child does / does not entitle the claimant herself to a protection order under PWDVA s.18, as distinct from a custody remedy for the child."

**Evidence that would settle it:** India Code text of PWDVA s.18 and s.3 (TO-VERIFY whether "domestic violence" against a child in the household supports an order in favour of the adult claimant, and whether s.18 relief can be sought for the protection of a child); a judgment or textbook treatment of s.18 orders sought on the basis of violence against a child. Note the related settled boundary: B-148 in the brutal bank (male claimant, empty GT) was adjudicated correct on PWDVA s.2(a) ("aggrieved person" is a woman) — the reviewer should confirm whether the same definitional route matters here.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the graph as-is (Option A behaviour) only because changing the derivation without the legal call would silently alter the s.18 gate for every record that carries `child_safety_risk`; the derivation is also the subject of the M6 definitional work (Appendix). This preserves the status quo; it is not a finding that Option A is correct.

---

# Brief 3 — Q-THREAT-LOCKOUT: Threat-only: lockout for ss.18/19 purposes?

## 1. The question

Three record shapes share one annotation question — does a **threat** to lock out / throw out count as a **lockout** for PWDVA ss.18/19 purposes?

- **Shape 1 (cluster C4a, 159 records):** threat-only residence records where the graph emits `pwdva-19`. 89 expect `[pwdva-17, pwdva-18]`, 65 expect `[bns-316, pwdva-17, pwdva-18]`, 5 expect `[]`. E.g. LAYA8-RES-4109/4110/4111, "he threatens to throw me out", no actual lockout.
- **Shape 2 (cluster D4, 70 records):** threat-only protection asks where the graph **drops** `pwdva-18`. 35 expect `[pwdva-18, pwdva-20]`, 30 expect `[pwdva-12, pwdva-18]`, 5 expect `[pwdva-18]`.
- **Shape 3 (cluster C2c, 30 records):** utility-cutoff records, LAYA8-RES-0071…0320, violence + lockout, all expect `[pwdva-17, pwdva-19]` **without** `pwdva-18`. The same fact shape with violence expects `pwdva-18` in 127 of 157 records — the cutoff text ("cut off the water and electricity to force me out") is the only separator and no fact key records it.

Precise question: **does a threat to evict/lock out count as a lockout for ss.18/19, and does a utility cutoff (deprivation of amenities to force the claimant out) count as a lockout for s.18?**

## 2. The options

**Option A — a threat counts as a lockout.**
- Plain language: threatening to throw the claimant out is the same wrong as doing it, for ss.18/19 purposes; threat-only shapes get the lockout sections.
- Evidence for it: the 70 D4 records' labels expect `pwdva-18` on threat-only facts (35 `[pwdva-18, pwdva-20]`, 30 `[pwdva-12, pwdva-18]`), i.e. the labels already treat a threat as enough for s.18 in the protection-ask shape. The brutal-bank adjudication (B-030, draft stands) treated *threatened* dispossession as economic abuse for `pwdva-18` + safety — a neighbouring precedent inside this project's own adjudicated record, not a court citation.
- What breaks if it is chosen wrongly: the 159 C4a records would need `pwdva-19` added (or the graph keeps emitting it and stays mismatching); the 30 utility-cutoff records' missing `pwdva-18` still needs explaining under this option — a threat counting as a lockout does not by itself explain why a cutoff *with* violence and lockout does not get s.18.

**Option B — a threat does NOT count as a lockout.**
- Plain language: ss.18/19 need an actual lockout (or actual dispossession); a threat alone withholds s.19, and the s.18 treatment follows the protection-ask key (Brief 16).
- Evidence for it: the 159 C4a records' labels withhold `pwdva-19` on threat-only shapes; these are the 154 husband-threat M7-shape records the M7 relabel deliberately did **not** relabel, plus the stridhan-threat shape. The M7-110 (actual mother-in-law lockout, verified from text) are now all exact — so the threat/actual distinction is exactly what separates the 159 from the 110.
- What breaks if it is chosen wrongly: the 70 D4 records would need their `pwdva-18` expectations removed (or the graph must learn a protection-ask route that does not depend on lockout); choosing B when A is correct withholds residence/protection relief from claimants who have only been threatened so far.

**Note on the utility-cutoff sub-shape:** neither option as stated settles the 30 C2c records. Under Option A they are an anomaly (violence + lockout + cutoff, yet no s.18 expected); under Option B they are consistent only if a cutoff is treated as *not* a lockout for s.18 while still being one for ss.17/19. The reviewer should answer the cutoff limb explicitly (see §4).

## 3. What the decision changes downstream

- **Ceiling effect:** raw family total **259** records (159 + 70 + 30). Sole-cause per sub-shape was **not** separately filed (Lane F §1.3 C12 partial); 259/3,857 = 6.71pp is an **upper bound**, not a recovery figure. The D4 70 are (c)-key-dependent (Brief 16) and the C4a 159 are (c)-key-dependent on `lockout_is_threat_only`; the (b) decision is what the key *implements*, so the ceiling moves only when decision + key land together.
- **Data effect:** whichever way it goes, the proposed `lockout_is_threat_only` key (threatened eviction vs actual lockout, derived from text) implements the decision; the 159 + 70 + 30 records' labels change only on the limbs the decision touches. The C2c 30 may additionally need a cutoff-distinguishing key if the reviewer treats cutoffs separately.
- **Training effect:** the residence triple (`pwdva-17/18/19`) is the largest discrimination problem in the system (Lane F G4: ~600 oracle events). Threat-vs-actual is the distinction the classifier must learn from text (threat verbs vs completed lockout); without the key, no training data can teach it, because the two shapes are textually near-identical except for tense/aspect.

## 4. What the reviewer must decide

**Single sentence (two limbs — answer both):** "(a) A threat to evict or lock out, with no actual lockout, does / does not count as a lockout for PWDVA ss.18/19; (b) cutting off water/electricity (or other amenities) to force the claimant out does / does not count as a lockout for s.18."

**Evidence that would settle it:** India Code text of PWDVA s.3 (TO-VERIFY whether threats and deprivation of amenities fall within the definition of domestic violence — in particular economic abuse) and ss.18/19; a judgment or textbook treatment of threatened dispossession and utility cutoff as domestic violence. The project's own adjudicated B-030 note (threatened dispossession as economic abuse) is a starting pointer only, not a legal authority.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the graph as-is (emits `pwdva-19` on `residence_claim`; withholds `pwdva-18` where no protection signal exists). Reason: the two limbs pull in opposite directions in the current labels (C4a withholds 19, D4 expects 18), so any interim graph change would prejudge one limb. The decision and the `lockout_is_threat_only` key must land together.

---

# Brief 4 — Q-RES17: s.17 listed only when the shared-household right itself is at issue?

## 1. The question

Fact pattern: residence claim with violence; the graph emits `pwdva-17` on every residence claim. 70 records expect `[pwdva-18, pwdva-19]` **without** 17 (e.g. LAYA8-RES-0011/0013/0015; families SF-RES-07-S00..S11); 65 of the 70 carry `explicit_residence_order_only`, 5 do not. A further 20 expect `[hma-13, hma-24, pwdva-18, pwdva-19]` (MUL shape) and 5 expect `[]`.

Precise question: **is PWDVA s.17 (right to reside in the shared household) listed only when the shared-household right itself is at issue, or does it accompany every residence claim?**

## 2. The options

**Option A — labels as-is: s.17 is listed only when the shared-household right itself is at issue.**
- Plain language: s.17 is the *right* to reside; where the claimant asks only for a residence *order* (ss.18/19 relief) without putting the underlying right in issue, s.17 is not listed.
- Evidence for it: 70 records expect `[pwdva-18, pwdva-19]` without 17, 65 of them carrying `explicit_residence_order_only`. (Filed figure "65" corrected by Lane C to **70** — the 65 is the explicit-res-only subset, not the total.)
- What breaks if it is chosen wrongly: the graph change is to gate `pwdva-17` on the "right itself at issue" distinction. It must **not** be gated simply on `explicit_residence_order_only` — that would break B-189, which expects 17 present in a residence-only ask. A wrong gate breaks B-189-shaped records and any record where the right is in issue but the key is absent.

**Option B — graph as-is: s.17 accompanies every residence claim.**
- Plain language: every residence claim invokes the shared-household right, so s.17 is always listed with ss.18/19.
- Evidence for it: the graph emits 17 on every residence claim; 95 `pwdva-17` adds in the post-F4 oracle is the count of records where the graph and labels disagree on this point.
- What breaks if it is chosen wrongly: labels change — add `pwdva-17` to the 70 records (and the 20 MUL-shape records' expectations would need review); choosing B when A is correct means the system lists a section the claimant never invoked, on every residence-only ask.

## 3. What the decision changes downstream

- **Ceiling effect:** cluster **95** records (`pwdva-17` adds). Sole-cause not separately filed; 95/3,857 = 2.46pp is an **upper bound**.
- **Data effect:** Option A → graph gate change; the distinguishing fact ("shared-household right itself at issue") needs a key or a derivation — it does not exist today, and `explicit_residence_order_only` is proven to be the wrong proxy (B-189). Option B → add `pwdva-17` to 70 (+20) records' expected sets.
- **Training effect:** the `pwdva-17` head learns "residence claim → 17" today; Option A requires training data in which the same surface shape (residence claim) splits on the underlying-right distinction, which is a new annotation dimension, not just a relabel.

## 4. What the reviewer must decide

**Single sentence:** "PWDVA s.17 is listed only when the claimant's right to reside in the shared household is itself in issue, and not on a residence-order-only ask — true or false — and if true, what fact marks the right as being in issue?"

**Evidence that would settle it:** India Code text of PWDVA s.17 (TO-VERIFY its wording — whether it confers a right or grants a remedy — and s.19); a judgment or textbook treatment distinguishing a s.17 right-to-reside claim from a s.19 residence order. The reviewer is also asked to say what *fact* distinguishes the two, since the corpus offers no clean proxy (B-189 blocks the obvious one).

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the graph as-is (Option B behaviour — 17 on every residence claim). Reason: Option A's gate cannot be built correctly today (no distinguishing key; the obvious proxy breaks B-189), so changing the graph now would trade a known over-listing for an uncharacterised under-listing. This is a buildability statement, not a legal finding.

---

# Brief 5 — Q-BNSS-SUBSECTION: Parent bnss-144 vs bnss-144-3 / bnss-146

## 1. The question

Fact pattern: maintenance records where the labels expect a BNSS s.144 **sub-section** alone — **74** expect `[bnss-144-3]` alone, **69** expect `[bnss-146]` alone (e.g. LAYA8-MNT-0031/0033/0035 for 144-3). The graph emits the parent `bnss-144` for all 143. Neither sub-section is ever emitted by the runtime anywhere in the post-F4 corpus.

Precise question: **must the answer cite the sub-section (bnss-144-3 / bnss-146), or is the parent bnss-144 an acceptable answer?**

## 2. The options

**Option A — labels as-is: the sub-sections are required.**
- Plain language: the correct answer names the exact sub-section that grants the relief; the parent section is not precise enough.
- Evidence for it: 143 records expect a sub-section alone, with no parent in the expected set; the split (74 vs 69) is a real distinction in the labels, not noise.
- What breaks if it is chosen wrongly: the graph change is to emit 144-3 / 146 on the distinguishing facts — **which have not been identified** and must not be guessed here. If the distinguishing facts cannot be identified from the records, Option A is unimplementable as a graph rule and becomes a labelling convention the classifier cannot learn.

**Option B — graph as-is: the parent bnss-144 is an acceptable answer.**
- Plain language: citing the parent section is a correct answer; the sub-section is a refinement, not a requirement.
- Evidence for it: the graph routes maintenance correctly at the parent level on all 143; this is a granularity question, not a routing error.
- What breaks if it is chosen wrongly: labels change — collapse the 143 records to parent `bnss-144`. Choosing B when A is correct means the system gives a coarser answer than the law requires on every sub-section case, and the 143 records' precision is lost.

## 3. What the decision changes downstream

- **Ceiling effect:** cluster **143** records (both adds and drops on the same records). Sole-cause not separately filed; 143/3,857 = 3.71pp is an **upper bound**. Second-largest (b) cluster by record count after Q-LOCKOUT-18.
- **Data effect:** Option A → no label change; graph must gain two new emission rules plus the distinguishing facts. Option B → relabel 143 records to `[bnss-144]`.
- **Training effect:** the classifier's maintenance head currently predicts the parent; Option A requires two new emittable labels (`bnss-144-3`, `bnss-146`) with training data that distinguishes them — the distinguishing facts are the missing piece, and no training record can be built until they are named. This also interacts with Brief 6 (pending-HMA) and Brief 7 (parent maintenance), which share the `bnss-144` head.

## 4. What the reviewer must decide

**Single sentence:** "For a maintenance answer under BNSS s.144, the parent section alone is / is not an acceptable citation, and if not, what fact distinguishes a bnss-144-3 case from a bnss-146 case?"

**Evidence that would settle it:** India Code text of BNSS s.144, including sub-section (3) and s.146 (TO-VERIFY the numbering, wording, and what each sub-section covers — the sub-section ids themselves must be verified against India Code text before any new section record is created; see Appendix M4). A textbook or commentary treatment of s.144's sub-sections.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the graph as-is (parent `bnss-144`). Reason: Option A cannot be implemented until the distinguishing facts are identified, and emitting 144-3/146 on a guessed distinction would be worse than the current coarse-but-correct routing. This is a buildability statement, not a legal finding.

---

# Brief 6 — Q-PENDING-HMA-13: Relief inside a pending HMA proceeding: which sections?

## 1. The question

Fact pattern: `proceeding_pending_hma` supported (190 records in total). Labels split three ways: **60** expect `hma-13` plus relief sections (`[hma-13, hma-24, hma-26]` ×20, `[hma-13, hma-24, pwdva-18, pwdva-19]` ×20, `[hma-13, hma-24]` ×15, `[hma-13]` ×5); **110** expect `hma-26` instead (cluster D1, Brief 9); **20** expect neither (stridhan no-demand shape, cluster C5). The graph emits the relief sections + `bnss-144` and never `hma-13` for these. E.g. LAYA8-DIV-0011/0012/0013, LAYA8-MUL-0011.

Precise question: **for relief asked inside a pending HMA proceeding, does the label list the proceeding's own section (`hma-13`), the relief sections, `bnss-144` in parallel — or some combination?**

## 2. The options

**Option A — labels as-is: the proceeding's own section is listed alongside the relief sections; `bnss-144` is NOT available in parallel.**
- Plain language: when a divorce proceeding is already pending, the answer names the proceeding (hma-13) and the relief, and maintenance must be sought inside that proceeding (hma-24), not by a parallel BNSS s.144 claim.
- Evidence for it: 60 records expect `hma-13` with relief sections; the graph's own exclusion (bnss-144 not available alongside hma-24 in a pending proceeding) is already stated in the graph but not enforced — Lane A A02 shows `bnss-144` emitted despite a pending HMA proceeding, against the graph's own exclusion.
- What breaks if it is chosen wrongly: graph change — suppress `bnss-144` on `proceeding_pending_hma` + interim ask, and emit `hma-13`. Choosing A when B/C is correct withholds a genuine parallel maintenance remedy from claimants in pending proceedings.

**Option B — graph as-is: only the relief sections are listed; the proceeding's own section is not repeated, and `bnss-144` stays available in parallel.**
- Plain language: the pending proceeding is background, not part of the answer; the answer is the relief, and BNSS maintenance remains available alongside it.
- Evidence for it: the graph's current behaviour (relief sections + bnss-144, no hma-13); 110 of the 190 pending-proceeding records expect `hma-26` instead of `hma-13`, and 20 expect neither — i.e. the labels themselves do not consistently repeat the proceeding's section.
- What breaks if it is chosen wrongly: label change — drop `hma-13` from the 60 records. Choosing B when A is correct means the system omits the proceeding that grounds the relief, and lists a parallel remedy that is not available.

**Option C — both: list `hma-13` AND `bnss-144` AND the relief sections.**
- Plain language: cite everything — the proceeding, the relief, and the parallel maintenance route.
- Evidence for it: none filed beyond completeness; listed so the reviewer is not forced into a binary.
- What breaks if it is chosen wrongly: graph change (emit `hma-13`) **and** label change (add `bnss-144` to the 60). This is the most expansive answer and the hardest to defend if either limb is wrong.

**Related:** Q-M2 (Brief 13, quarantined, 81 records, expected `[hma-24]` only) is the pure form of the `bnss-144` limb of this question — the two briefs must be decided consistently.

## 3. What the decision changes downstream

- **Ceiling effect:** cluster **60** records (both adds and drops). Sole-cause not separately filed; 60/3,857 = 1.56pp is an **upper bound**. Note the same 60 also carry `pwdva-23` adds (×20, cluster C7) and `welfare-principle` adds (×20) as flip sides — the full record only becomes exact when those are handled too.
- **Data effect:** Option A → graph change (suppress bnss-144, emit hma-13). Option B → drop `hma-13` from 60 records. Option C → both changes.
- **Training effect:** the `proceeding_pending_hma` head and the `bnss-144` head interact here: the classifier must learn *when* bnss-144 is suppressed, which is a conditional rule, not a section mapping. Lane D Tier 1 cluster 6 (600 divorce records) includes 100 pending-proceeding H14-shape records that cannot be built until this is decided (Lane F §4 P3 item 6). Also gates the H14 both-fail in Lane D (both systems miss only `hma-13` on a pending-proceeding question).

## 4. What the reviewer must decide

**Single sentence:** "Where relief is sought inside a pending HMA proceeding, the answer lists (a) the proceeding's own section hma-13, (b) only the relief sections, or (c) both hma-13 and a parallel bnss-144 claim — and bnss-144 is / is not available in parallel with an interim-maintenance ask inside that proceeding."

**Evidence that would settle it:** India Code text of HMA s.13 (TO-VERIFY — the proceeding's own section) and s.24 (maintenance pendente lite), and BNSS s.144 (TO-VERIFY whether it is available in parallel with a pending HMA proceeding or excluded by it); a judgment or textbook treatment of maintenance pendente lite vs BNSS s.144 during pendency. The reviewer should also confirm consistency with their answer to Brief 13 (Q-M2).

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the graph as-is (Option B behaviour). Reason: Lane F §5 item 5 forbids listing both hma-13 and bnss-144 in pending-HMA cases until this is decided, and the graph's own bnss-144 exclusion is unenforced today — changing either limb before the call would prejudge it. This preserves the status quo; it is not a finding that Option B is correct.

---

# Brief 7 — Q-PARENT-MAINTENANCE-ROUTE: BNSS s.144 vs MWPSC s.4 / HAMA s.19

## 1. The question

Fact pattern: a 70-year-old parent claims maintenance from an adult son ("my son gives me no money to live on"). **10** records expect `[mwpsc-4]` (e.g. LAYA8-MNT-0111/0112), **10** expect `[hama-19]` (e.g. LAYA8-MNT-0121). The graph answers `bnss-144` in all 20.

Precise question: **for a parent's maintenance claim, is the route BNSS s.144, MWPSC s.4 (Maintenance and Welfare of Parents and Senior Citizens Act), or HAMA s.19 — or more than one?**

## 2. The options

**Option A — labels as-is: parent maintenance routes via MWPSC s.4 / HAMA s.19, not BNSS s.144.**
- Plain language: a parent's claim goes through the parent-maintenance provisions, not the general maintenance section.
- Evidence for it: 20 records split evenly between the two parent provisions (10/10); both routes are genuine parallel remedies in law (BNSS s.144 covers parents; MWPSC s.4 and HAMA s.19 are the parent-maintenance provisions) — the labels treat the parent-specific route as the answer.
- What breaks if it is chosen wrongly: graph change — when the claimant role is parent, prefer `mwpsc-4` / `hama-19` over `bnss-144`. **Which of the two** depends on the facts and is expressly **not decided here** — the reviewer must answer that too (see §4). Choosing A when B is correct withholds the general maintenance route from elderly parents.

**Option B — graph as-is: BNSS s.144 is the answer for parent maintenance.**
- Plain language: the general maintenance section covers parents, and it is the answer.
- Evidence for it: the graph's current behaviour; BNSS s.144 does cover parents on its face.
- What breaks if it is chosen wrongly: labels change to `[bnss-144]` on all 20. Choosing B when A is correct means the system never mentions the parent-specific remedies that carry different forums, procedures, and (for MWPSC) tribunal routes.

**Option C — both listed.**
- Plain language: list both routes.
- Evidence for it: none beyond completeness; Lane C notes this is unusual as a convention and lists it only for completeness.
- What breaks if it is chosen wrongly: the answer becomes a multi-route list on every parent-maintenance question, which is the least defensible shape if the reviewer finds one route is the right one.

## 3. What the decision changes downstream

- **Ceiling effect:** cluster **20** records (over-emission of bnss-144; the same 20 carry the `mwpsc-4` / `hama-19` drops). Sole-cause not separately filed; 20/3,857 = 0.52pp is an **upper bound**.
- **Data effect:** Option A → graph change (parent-role routing) + the reviewer must state which of mwpsc-4 vs hama-19 applies on which facts, or the 10/10 split in the labels remains unexplained. Option B → relabel 20 records to `[bnss-144]`.
- **Training effect:** the `mwpsc-4` and `hama-19` labels are currently never emitted by the runtime (Lane C §4 never-emitted inventory) — they are in the 15 never-emitted sections. Whichever way this goes, the classifier needs training records for the chosen route(s) with the claimant role = parent; today there are none in the runnable label set. Also interacts with Lane E phrasing #27 (a 70-year-old parent mis-firing `child_fact`/`minor_child`/`school_fees_fact` — the age/role confusion that sits underneath this question).

## 4. What the reviewer must decide

**Single sentence (two limbs — answer both):** "(a) A parent's maintenance claim is answered under BNSS s.144, MWPSC s.4, HAMA s.19, or more than one of these; (b) if MWPSC s.4 and HAMA s.19 are both live routes, what fact decides between them?"

**Evidence that would settle it:** India Code text of BNSS s.144 (TO-VERIFY its coverage of parents), MWPSC s.4 (TO-VERIFY — the section id and text must be verified against India Code before any new section record is created), and HAMA s.19 (TO-VERIFY); a judgment or textbook treatment of parallel parent-maintenance remedies and whether they are alternatives or cumulative. Note: `mwpsc-4` and `hama-19` section ids are corpus labels, not verified India Code citations — verify before creating records.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the graph as-is (`bnss-144`). Reason: the parent-specific sections have no verified section records and no runtime emission path, so routing to them today would emit unverified ids. This is a verification-state statement, not a legal finding.

---

# Brief 8 — Q-PWDVA-12: Is the s.12 application itself listed?

## 1. The question

Fact pattern: `being_filed` + violence; a PWDVA application is being filed. All **30** records expect `[pwdva-12, pwdva-18]` (e.g. LAYA8-RES-0111/0112). The graph has `pwdva-12` meaning text ("unreviewed — needs human legal review") but never emits it. These 30 are a subset of the D4 threat-only protection asks (Brief 3, Shape 2).

Precise question: **is PWDVA s.12 (the application to the Magistrate) itself listed alongside the relief sections, or is s.12 procedural only and never listed?**

## 2. The options

**Option A — labels as-is: s.12 is listed alongside the relief sections whenever a PWDVA application is being filed.**
- Plain language: the application itself is part of the answer — the claimant is told which provision they apply under, as well as what relief they get.
- Evidence for it: 30 records expect `[pwdva-12, pwdva-18]` uniformly; `being_filed` + violence is a clean, verifiable trigger.
- What breaks if it is chosen wrongly: graph change — emit `pwdva-12` when `being_filed` + DV signal. Choosing A when B is correct adds a procedural citation to every filed PWDVA application answer, which the labels (under B) would treat as over-listing.

**Option B — graph as-is: s.12 is procedural only and is never listed; only the relief sections (ss.18–22) appear.**
- Plain language: the answer lists what the claimant *gets*, not the procedural provision they file under.
- Evidence for it: the graph's current behaviour (never emits it); the meaning text itself is marked "unreviewed — needs human legal review", i.e. the graph authors did not commit to it.
- What breaks if it is chosen wrongly: label change — drop `pwdva-12` from the 30 records. Choosing B when A is correct means the system omits the very provision the application is made under, on every filed-application question.

## 3. What the decision changes downstream

- **Ceiling effect:** cluster **30** records (drop). Sole-cause not separately filed (all 30 overlap D4); 30/3,857 = 0.78pp is an **upper bound**, and the true sole-cause recovery is lower because the same records carry the D4 `pwdva-18` drop.
- **Data effect:** Option A → graph change only (no label change). Option B → drop `pwdva-12` from 30 records.
- **Training effect:** `pwdva-12` is in the 15 never-emitted sections. Option A makes it emittable and needs training records keyed on `being_filed` + DV signal; Option B confirms it stays non-emittable and the 30 records become a pure D4 (Brief 3/16) problem. This decision also sets the precedent for how other procedural provisions are treated (cf. Brief 15, PC-5, on whether a procedural/variant section is a distinct emittable label).

## 4. What the reviewer must decide

**Single sentence:** "A PWDVA s.12 application is / is not itself listed as an answer section alongside the relief sections (ss.18–22) when a PWDVA application is being filed."

**Evidence that would settle it:** India Code text of PWDVA s.12 (TO-VERIFY — whether it is an application provision, what it entitles the applicant to, and whether it is cited as a relief in practice); the convention in reported PWDVA orders (whether s.12 is cited alongside the relief sections). A textbook treatment of PWDVA procedure.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the graph as-is (do not emit `pwdva-12`). Reason: Lane F §5 item 5 forbids emitting `pwdva-12` as a guess, and the meaning text is itself marked unreviewed. This is a "do not emit unverified sections" statement, not a legal finding.

---

# Brief 9 — Q-GWA-HMA26: Both gwa-1890 and hma-26 for HMA-pending custody?

## 1. The question

Fact pattern: custody claimed inside a pending HMA proceeding. All **110** records expect `[gwa-1890, hma-26, welfare-principle]` and get `[hma-26, hmga-1956-s6, welfare-principle]` (e.g. LAYA8-CUS-0021/0023/0025; families SF-CUS-04, SF-CUS-14). The graph supersedes `gwa-1890` with `hma-26` (`superseded_by_hma26_pending`) when an HMA proceeding is pending.

Precise question: **for custody inside a pending HMA proceeding, are both GWA s.1890 (Guardians and Wards Act) and HMA s.26 listed, or does hma-26 supersede gwa-1890?**

## 2. The options

**Option A — labels as-is: both sections are listed for HMA-pending custody.**
- Plain language: the custody answer cites both the guardianship route and the HMA proceeding's own custody provision.
- Evidence for it: 110 records expect both, uniformly; the brutal-bank freeze note records the same fork rule as binding for scoring (custody inside a pending/being-filed HMA proceeding → `hma-26`; custody with divorce merely asked/contemplated → `gwa-1890`) — but note that rule as written lists **one or the other**, not both, so it does not settle this question either way (see §4).
- What breaks if it is chosen wrongly: graph change — stop superseding `gwa-1890` with `hma-26` when an HMA proceeding is pending. Choosing A when B is correct over-lists a guardianship section on every pending-proceeding custody case.

**Option B — graph as-is: the supersession is right and the labels over-list.**
- Plain language: inside a pending HMA proceeding, custody is an hma-26 matter; the GWA route does not also apply.
- Evidence for it: the graph's current behaviour; the supersession rule is a deliberate design choice, not an accident.
- What breaks if it is chosen wrongly: labels change — drop `gwa-1890` from the 110 records. Choosing B when A is correct withholds the guardianship route from custody cases where it applies.

## 3. What the decision changes downstream

- **Ceiling effect:** sole-cause **0** — all 110 records also carry the `hmga-1956-s6` add (cluster C1), so fixing this alone recovers 0 records. It must be fixed together with C1 (Brief 10): 18 of the 110 are in C1b, 92 in C1a.
- **Data effect:** Option A → graph change only. Option B → drop `gwa-1890` from 110 records.
- **Training effect:** the custody companion (`gwa-1890` + `hmga-1956-s6` + `welfare-principle`) is the largest over-emission in the system (Lane F G2). This decision determines whether the companion's `gwa-1890` limb is conditional on proceeding status — a conditional rule the classifier must learn from `proceeding_pending_hma`, which is one of the fact heads Lane D flags as failing on plain phrasing ("I want a divorce" does not support it).

## 4. What the reviewer must decide

**Single sentence:** "Custody claimed inside a pending HMA proceeding is answered under both GWA s.1890 and HMA s.26, or under HMA s.26 alone (with GWA s.1890 superseded)?"

**Evidence that would settle it:** India Code text of HMA s.26 and GWA s.1890 (TO-VERIFY both — the GWA section id `gwa-1890` and its scope must be verified against the Act text); a judgment or textbook treatment of custody orders under HMA s.26 vs GWA proceedings during pendency. The reviewer should also reconcile their answer with the brutal-bank freeze-note fork rule (pending/being-filed → hma-26; merely asked → gwa-1890) and say whether that rule needs amending to "both" for the pending limb.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the graph as-is (supersession stands). Reason: the supersession is a deliberate rule, and removing it without the legal call would change the custody answer on 110 records plus every live pending-proceeding custody question. This preserves the status quo; it is not a finding that Option B is correct.

---

# Brief 10 — Q-CHILD-AGE-KEY residue: mother+0–5 split families; wife-claimant 0/45

## 1. The question

This is the residue left after the mechanical (c) fix for HMGA s.6. The key `minor_child_under_five` (derived from `people[].age_band == 'minor_0_5'`) closes the other 496 `hmga-1956-s6` adds (cluster C1a, sole-cause 349, +9.05pp) without any legal call. What remains is **120** records (cluster C1b) where a child under five exists and the labels still withhold `hmga-1956-s6`:

- **Mother + 0–5 child:** 217 mother-claimant + 0–5 records in total; **137 expect** `hmga-1956-s6`, **80 do not** (75 are `hmga-1956-s6` adds + 5 are exact records, SF-PR-08B: LAYA8-CUS-0012/0014/0016/0018/0020 — child-maintenance records expecting `[bnss-144]` only, where the graph correctly does NOT emit it because there is no custody claim). The non-expecting families (SF-CUS-05, SF-CUS-13, SF-CUS-08-S00..S02, …) sit inside the same bundles as expecting ones (SF-CUS-01, SF-CUS-08, SF-CUS-11). No fact distinguishes them. (Filed figure "75 further mother+0-5 do NOT expect" corrected by Lane C to **80** — the 75 is the add count, not the not-expecting count.) E.g. mother: LAYA8-CUS-0071/0073/0075.
- **Wife-claimant + 0–5 child:** **0/45 expect** `hmga-1956-s6` (0/131 wives in the F4 measurement). E.g. LAYA8-MULTI-1435/1436/1437.

Precise question: **(a) is the mother+0–5 split a family-by-family convention difference or a uniform labelling error, and (b) does a wife-claimant count as "mother" for HMGA s.6?**

## 2. The options

**Option A — the mother+0–5 split is a label-convention difference to be settled family by family (which bundles expect `hmga-1956-s6` and which do not), and a wife-claimant counts / does not count as "mother" for HMGA s.6 — the call decides both.**
- Plain language: the split is real and must be recorded bundle by bundle; the wife question is answered as part of the same call.
- Evidence for it: the split is family-level (whole bundles one way or the other), the same pattern as Q-LOCKOUT-18's family split — which suggests a convention difference in the source labelling, not random noise.
- What breaks if it is chosen wrongly: a family-by-family settlement is a large annotation task (217 mother+0–5 records to adjudicate bundle by bundle) and risks baking in an inconsistency if the underlying rule is actually uniform; a wrong wife-call either withholds s.6 from 45 wife-claimants or over-lists it on all of them.

**Option B — the split is a labelling error to be corrected one way across all 217 mother+0–5 records (uniform rule), with the wife-claimant question answered as part of the same rule.**
- Plain language: one rule for every mother+0–5 record; the wife question falls out of the same rule.
- Evidence for it: no fact distinguishes expecting from non-expecting families, which is what a labelling error looks like; a uniform rule is the only form a classifier can learn (a family-by-family convention is unlearnable from text).
- What breaks if it is chosen wrongly: a uniform rule applied the wrong way mislabels up to 137 records (if the rule says "never expect" and the truth is "expect") or 80 records (if the rule says "always expect" and the truth is "never"); the 5 exact SF-PR-08B records must be excluded from any uniform rule (they have no custody claim — the graph is already right there).

## 3. What the decision changes downstream

- **Ceiling effect:** cluster **120** records (75 mother adds + 45 wife adds). Sole-cause not separately filed for the residue alone; 120/3,857 = 3.11pp is an **upper bound**. Note the C1a key (349 sole-cause) is independent of this decision and should not be held hostage to it.
- **Data effect:** Option A → family-by-family adjudication list (which bundles expect, which do not) + a wife-claimant ruling; the labels change bundle by bundle. Option B → uniform relabelling of up to 217 records (minus the 5 exact SF-PR-08B records, which stay as-is).
- **Training effect:** this is the most learnability-sensitive (b) question: a family-by-family convention cannot be learned by a classifier from question text (the text does not carry the family id), so Option A would cap the classifier's achievable accuracy on these records even with perfect extraction, while Option B (either direction) is learnable. The reviewer should be told this before deciding — it does not favour either direction of the uniform rule, but it bears on whether Option A is a viable convention at all.

## 4. What the reviewer must decide

**Single sentence (two limbs — answer both):** "(a) The mother-with-a-child-under-five split (137 expect HMGA s.6, 80 do not, no distinguishing fact) is a family-by-family convention to be settled bundle by bundle, or a uniform labelling error to be corrected one way across all such records; (b) a wife-claimant with a child under five does / does not count as a 'mother' for HMGA s.6."

**Evidence that would settle it:** India Code text of HMGA s.6 (TO-VERIFY — who counts as a natural guardian, and whether "mother" is limited to the natural mother or extends to a wife-claimant in the fact pattern as labelled); the corpus's own family-bundle definitions (what distinguishes SF-CUS-01 from SF-CUS-05, if anything — to be inspected, not assumed). Note also the Lane A finding that the v4.3 meaning text itself excludes non-parent natural guardianship (A04 grandmother) — the reviewer should confirm the parent/non-parent boundary while answering (b).

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** apply the mechanical C1a key (`minor_child_under_five`) and leave the 120-record residue untouched. Reason: the key is a (c) fix that needs no legal call and recovers 349 sole-cause records; the residue is a (b) decision and must not be swept into the key's rollout. This is a sequencing statement, not a legal finding.

---

# Brief 11 — Q-STR: Stridhan → hma-27 vs bns-316 (QUARANTINED)

## 1. The question

Fact pattern: Stridhan (gold/cash/gifts given at marriage, held by the husband's family) sold or withheld, **and** an HMA proceeding pending. **355** records in `quarantine_probe.jsonl` (of 617 hma-27-expecting records quarantined in total; the other 262 are Q-F5E2, Brief 12). Includes **85** records expecting **both** `bns-316` and `hma-27` (sold + pending divorce, all EN). The corpus expects `hma-27` in 617 records; `hma-27` appears in **0** post-F4 expected sets.

Precise question: **does HMA s.27 apply alongside BNS s.316 for solely-owned Stridhan, or is s.316 alone the remedy?**

**Settled boundary (not this question):** D1-A settles *when* s.27 can be applied (application during pendency, verified from *Astha Thakur*, FAO (FC) 29/2022, HP HC, 31 Dec 2025) — **not** *what property* it covers. Do not treat D1-A as deciding this brief.

## 2. The options

**Option A — solely-owned Stridhan is NOT within s.27's text.**
- Plain language: s.27 covers only property belonging jointly to both spouses; a wife's own Stridhan is not joint property, so s.27 does not apply and s.316 (criminal breach of trust / misappropriation) is the remedy.
- Evidence for it: the graph's `hma-27` meaning is joint-only (D1-2 correction), and its `meaning.exceptions` warns the record treats s.27 as the Stridhan-return remedy while the section text covers only property belonging **jointly** to both spouses.
- What breaks if it is chosen wrongly: the 355 records' `hma-27` expectations are wrong; the cluster re-enters training as `bns-316`-only. Choosing A when B is correct removes the civil property remedy from every Stridhan case and leaves only the criminal route.

**Option B — s.27 applies (on some reading) alongside bns-316.**
- Plain language: s.27 can be invoked for Stridhan even though it is solely owned, alongside the criminal remedy.
- Evidence for it: the corpus labels expect `hma-27` in 617 records (355 in this cluster + 262 in Q-F5E2), including 85 expecting both sections — the labels treat the two as companions, not alternatives.
- What breaks if it is chosen wrongly: the cluster re-enters as labelled. Choosing B when A is correct teaches the classifier to cite a section whose text does not cover the property, on every Stridhan question.

**Cross-language contradiction (must be settled as part of either option):** the corpus labels contradict by language (OD-3: EN routes stridhan → `hma-27`, KN/Kanglish → `bns-316`), and the live runtime routes stridhan to `bns-316` even in English (Lane A: `hma-27` fired 1/6 gold cases; Lane B: 0/13). Any resolution must settle the cross-language routing, not just the section — otherwise the fix re-teaches OD-3.

## 3. What the decision changes downstream

- **Ceiling effect:** none on the current 52.76% — all 355 records are quarantined and outside the post-F4 corpus. The effect is on re-entry: 355 records re-enter as labelled (Option B) or as `bns-316`-only (Option A). Together with Q-F5E2, this decides the fate of 617 records (16.0% of the pre-quarantine corpus).
- **Data effect:** Option A → relabel 355 records (drop `hma-27`; the 85 both-expecting records become `bns-316`-only). Option B → re-enter as labelled; the OD-3 language split must also be resolved (EN vs KN/Kanglish routing) or the re-entry re-teaches the contradiction.
- **Training effect:** **no `hma-27` training or relabelling until decided** (Lane F §5 item 3). The runtime's Stridhan route today is `bns-316` via `stridhan_claim` (Stage 2 routes `hma-27` only on `joint_property_claim`, not on `stridhan_claim`); the graph's `hma-27` meaning, the `stridhan_safe_in_own_possession` / `stridhan_abandoned_or_undisputed` keys (hard-coded `False`, hollow — Lane E §3.2), and the post-F4 `joint_property_claim` wipe (5 records, all negative, was 327 positive) all sit downstream of this decision. Lane D Tier 2 cluster 7 (500 stridhan minimal pairs) cannot be built until it is decided.

## 4. What the reviewer must decide

**Single sentence (two limbs — answer both):** "(a) Solely-owned Stridhan (gold/cash/gifts given at marriage, held by the husband's family) is / is not property within HMA s.27, so that s.27 does / does not apply alongside BNS s.316; (b) the answer is the same in English, Kannada, and Roman Kannada (the OD-3 language split is resolved one way for all languages)."

**Evidence that would settle it:** India Code text of HMA s.27 (TO-VERIFY — the exact words on "property belonging jointly to both spouses" and "presented at or about the time of marriage"); India Code text of BNS s.316 (TO-VERIFY its scope for Stridhan misappropriation); a judgment on s.27 and Stridhan (TO-VERIFY — no citation is invented here; the reviewer should cite the authority they actually read). Note: *Astha Thakur* (cited in the D1-A settlement) does **not** settle this — it decides timing, not property coverage.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the 355 records quarantined and keep the runtime routing Stridhan to `bns-316` (current behaviour). Reason: the quarantine exists precisely because the labels contradict each other by language; re-entering either way before the call would teach a contradiction. This is a quarantine-preservation statement, not a legal finding.

---

# Brief 12 — Q-F5E2: "Property acquired after marriage" → hma-27? (QUARANTINED)

## 1. The question

Fact pattern: a flat bought **jointly during the marriage** — both names on the papers, both paid; divorce pending; the wife wants her share decided with the divorce. The label expects `hma-27`. **262** records in `quarantine_probe.jsonl`.

Precise question: **s.27 on its text covers property "presented at or about the time of marriage" — does property acquired DURING the marriage (not at/about the time of marriage) fall within it?**

Note the contrast with Brief 11: there the tension is about **ownership** (solely-owned vs joint); here the ownership fits the graph's joint-only meaning — the tension is about **acquisition time**.

## 2. The options

**Option A — acquisition during the marriage is within s.27.**
- Plain language: jointly-acquired marital property can be dealt with under s.27 even though it was not presented at or about the time of marriage.
- Evidence for it: the 262 records' labels expect `hma-27`; the graph's `hma-27` meaning (joint-only, corrected D1-2) fits the joint ownership of this shape.
- What breaks if it is chosen wrongly: the cluster re-enters as labelled. Choosing A when B is correct extends s.27 beyond its text to every jointly-acquired asset, which is a large expansion of the section's scope.

**Option B — s.27 covers only property presented at/about the time of marriage.**
- Plain language: a flat bought years into the marriage is not s.27 property, however jointly owned; the wife's share must be decided elsewhere.
- Evidence for it: the section text as paraphrased in the filed question ("presented at or about the time of marriage") — TO-VERIFY against India Code text (see §4).
- What breaks if it is chosen wrongly: the 262 records' `hma-27` expectations are wrong; the cluster re-enters without `hma-27` — and the reviewer should then say what (if anything) replaces it, or the records re-enter with an empty expectation on a real property question.

## 3. What the decision changes downstream

- **Ceiling effect:** none on the current 52.76% — all 262 records are quarantined. On re-entry, 262 records re-enter as labelled (Option A) or without `hma-27` (Option B).
- **Data effect:** Option B → relabel 262 records (drop `hma-27`); the replacement remedy, if any, must be named by the reviewer or the records become empty-expectation property questions. Option A → re-enter as labelled.
- **Training effect:** same gate as Brief 11 — **no `hma-27` training or relabelling until decided**. The two briefs interact: if the reviewer answers A here (timing is not a bar) but A in Brief 11 (sole ownership is a bar), the joint-acquisition shape is the *only* s.27 shape that survives, and the graph's `hma-27` meaning and gate must be written to say exactly that. The reviewer should answer both briefs before either is implemented.

## 4. What the reviewer must decide

**Single sentence:** "Property acquired jointly during the marriage (not presented at or about the time of marriage) is / is not within HMA s.27, and if it is not, what remedy (if any) decides the wife's share with the divorce?"

**Evidence that would settle it:** India Code text of HMA s.27 (TO-VERIFY — the exact words "presented at or about the time of marriage" and whether any other limb of the section covers after-acquired joint property); a judgment on s.27 and after-acquired property (TO-VERIFY — no citation is invented here).

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the 262 records quarantined. Reason: same as Brief 11 — the quarantine is the safe state until the property-coverage question is decided, and this brief must be decided together with Brief 11 before either is implemented. This is a quarantine-preservation statement, not a legal finding.

---

# Brief 13 — Q-M2: bnss-144 exclusivity for a pending-HMA interim ask (QUARANTINED)

## 1. The question

Fact pattern: expected == `[hma-24]` only, with a pending HMA proceeding + interim maintenance asked + `money_fact`. **81** records in `quarantine_probe.jsonl`. The runtime additionally emits `bnss-144` (subsistence maintenance). Oracle-19 F1-E3 shows the same shape (+`bnss-144`).

Precise question: **is bnss-144 available in parallel with an interim-maintenance ask inside a pending HMA proceeding, or is hma-24 exclusive there?**

This is the pure form of the `bnss-144` limb of Brief 6 (Q-PENDING-HMA-13) — the two briefs must be decided consistently.

## 2. The options

**Option A — hma-24 is exclusive inside a pending HMA proceeding.**
- Plain language: once a divorce proceeding is pending and interim maintenance is asked inside it, the answer is hma-24 alone; BNSS s.144 is not also available.
- Evidence for it: 81 records expect `[hma-24]` only, uniformly; the graph's own exclusion (bnss-144 not available alongside hma-24 in a pending proceeding) is already stated but not enforced.
- What breaks if it is chosen wrongly: graph change — suppress `bnss-144` on `proceeding_pending_hma` + interim ask. Choosing A when B is correct withholds a parallel maintenance remedy from 81 (and more, live) claimants in pending proceedings.

**Option B — bnss-144 is available in parallel.**
- Plain language: the claimant may seek maintenance under BNSS s.144 even while interim maintenance is pending inside the HMA proceeding.
- Evidence for it: the runtime's current behaviour (emits both); BNSS s.144 is a general maintenance provision that is not on its face excluded by pendency.
- What breaks if it is chosen wrongly: labels stay `[hma-24]` only **only if** the convention says the parallel route is not listed — otherwise labels add `bnss-144` to the 81. The reviewer must say which: "available but not listed" and "available and listed" are different conventions with different label effects. Choosing B when A is correct lists a remedy that is not available.

## 3. What the decision changes downstream

- **Ceiling effect:** none on the current 52.76% — all 81 records are quarantined. On re-entry, 81 records re-enter as `[hma-24]` only (Option A, or Option B with a "not listed" convention) or as `[hma-24, bnss-144]` (Option B with a "listed" convention).
- **Data effect:** Option A → graph change (suppress bnss-144 on pending-HMA + interim ask); no label change. Option B → graph stays; labels change only if the reviewer says the parallel route is listed.
- **Training effect:** the `bnss-144` head's suppression rule is conditional on `proceeding_pending_hma` + interim ask. The same suppression is the M2 limb of Brief 6 — implement once, for both briefs, after both are decided. Lane D's H14 both-fail (both systems miss only `hma-13` on a pending-proceeding question) sits next to this question but is not decided by it.

## 4. What the reviewer must decide

**Single sentence:** "BNSS s.144 is / is not available in parallel with an interim-maintenance ask (HMA s.24) inside a pending HMA proceeding, and if it is available, the parallel route is / is not listed in the answer."

**Evidence that would settle it:** India Code text of HMA s.24 and BNSS s.144 (TO-VERIFY both — whether s.144 is excluded during pendency, and whether maintenance pendente lite is exclusive); a judgment or textbook treatment of parallel maintenance claims during a pending divorce. Consistency check: the answer must match the reviewer's answer to Brief 6.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the 81 records quarantined and keep the runtime emitting `bnss-144` alongside `hma-24` (current behaviour). Reason: the quarantine is the safe state, and suppressing `bnss-144` before the call would prejudge Brief 6 as well. This is a quarantine-preservation statement, not a legal finding.

---

# Brief 14 — Q-M6ii: pwdva-22 vs pwdva-20 for injury-compensation asks (QUARANTINED)

## 1. The question

Fact pattern: `dv_injury_comp_asked` supported; the label expects `pwdva-20` (monetary relief) **without** `pwdva-22` (compensation for injuries from DV). **250** records in `quarantine_probe.jsonl`. The runtime emits both (`pwdva-22` fires on violence + DV-comp ask). Oracle-19 F4-E2 shows the same shape (+`bnss-144`, +`pwdva-22`).

Precise question: **is pwdva-22 the correct companion whenever DV-injury compensation is asked, or is there a shape where s.20 monetary relief is the remedy and s.22 compensation is not?**

**Not this question:** M6(i) (the 70 threat cases / protection-ask gap, Brief 16) is a different, fact-key question. The 35 C3b records (injury money, `dv_injury_comp_asked` explicitly **denied**) were correctly **not** quarantined under Q-M6ii — they are the un-quarantined residue of the same money conflation and are handled by the `injury_medical_cost` key, not by this decision.

## 2. The options

**Option A — pwdva-22 always accompanies a DV-injury compensation ask.**
- Plain language: whenever compensation for DV injuries is asked, s.22 is listed alongside s.20.
- Evidence for it: the runtime's current behaviour (emits both on violence + DV-comp ask); the two sections are companions in the PWDVA relief scheme.
- What breaks if it is chosen wrongly: labels change — add `pwdva-22` to the 250 records. Choosing A when B is correct lists a compensation section on 250 cases where the remedy is monetary relief only.

**Option B — s.20 alone is the remedy for some such shape.**
- Plain language: there is a shape of injury-compensation ask where s.20 is the answer and s.22 does not apply.
- Evidence for it: 250 records expect `pwdva-20` without `pwdva-22`, uniformly — the labels draw a line the graph does not.
- What breaks if it is chosen wrongly: graph change — gate `pwdva-22` on the distinguishing facts, **to be identified when the call is made** (not guessed here). If no distinguishing fact can be identified, Option B is unimplementable as a graph rule. Choosing B when A is correct withholds a compensation section from 250 injury cases.

## 3. What the decision changes downstream

- **Ceiling effect:** none on the current 52.76% — all 250 records are quarantined. On re-entry, 250 records re-enter as labelled (Option B) or with `pwdva-22` added (Option A).
- **Data effect:** Option A → add `pwdva-22` to 250 records. Option B → graph gate change; the distinguishing facts must be named by the reviewer.
- **Training effect:** `pwdva-22` is a guaranteed-miss risk area: it was **not** in the graph's 32-section label set at the time of the brutal-bank freeze (B-019, pre-run blocker — Lane D §1.4 D4 later verified both systems pass B-019 in Run #1, so the label-set gap was closed for the classifier path, but the runtime/graph treatment is still the open question here). The `pwdva-20`/`pwdva-22` pairing is also the pair the classifier over-fires on real text (Lane D: `pwdva-20` extra ×15 on Kaanoon, ×21 on Brutal) — the decision determines whether the classifier's pairing instinct is right or wrong on injury asks. Note the post-F4 corpus already shows `pwdva-22` adds 250 → **0** (Lane C §5) — that is because the records were quarantined, not because the graph now emits it correctly; do not quote it as a fix.

## 4. What the reviewer must decide

**Single sentence:** "Where compensation for injuries from domestic violence is asked, PWDVA s.22 is always listed alongside s.20, or there is a shape where s.20 alone is the remedy — and if so, what fact marks that shape?"

**Evidence that would settle it:** India Code text of PWDVA ss.20 and 22 (TO-VERIFY — what each section grants, and whether s.22 is a companion to s.20 or a distinct remedy with its own trigger); a judgment or textbook treatment distinguishing monetary relief (s.20) from compensation for injuries (s.22).

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep the 250 records quarantined and keep the runtime emitting both sections (current behaviour). Reason: the quarantine is the safe state; the 250 records' labels and the runtime disagree uniformly, so either side could be the error and no interim change is safer than the other. This is a quarantine-preservation statement, not a legal finding.

---

# Brief 15 — PC-5: hma-13b: distinct emittable section or variant of hma-13?

## 1. The question

Fact pattern: mutual-consent divorce vs contested divorce. The classifier confuses the two: `hma-13b` → `hma-13` ×3 (Brutal); the frozen synthetic sole miss SYN-VA-0105 is `hma-13b` predicted vs `hma-13` expected; Kaanoon `hma-13b` missed 3, `hma-13` missed 4; Brutal `hma-13` missed 12, `hma-13b` missed 4; 16-Q `hma-13` missed 2; gated-in-GT `hma-13` ×9 (8 Brutal + H5). Lane D Tier 1 cluster 6 (600 divorce records) is gated on this decision.

Precise question: **is HMA s.13B (mutual-consent divorce) a distinct emittable section, or a variant of HMA s.13 (contested divorce) — and should the labels be collapsed or kept apart?**

Note: this brief has **no single corpus-cluster count** — the confusion is measured on real sets (Kaanoon/Brutal/16-Q/frozen), not on the post-F4 corpus clusters. That is itself a fact the reviewer should know: the decision is driven by real-question behaviour, not by a synthetic-cluster count.

## 2. The options

**Option A — hma-13b is a distinct section (mutual-consent divorce).**
- Plain language: contested and mutual-consent divorce are different answers; the system must learn to tell them apart.
- Evidence for it: the labels keep them apart everywhere (Kaanoon, Brutal, 16-Q, frozen); the distinction (mutual consent vs contested) is a real fact about the question, stated in the text ("we both want a divorce" vs "I want a divorce").
- What breaks if it is chosen wrongly: keep `hma-13b` as a separate label; train the 13/13b distinction (contested vs mutual-consent shapes). Choosing A when B is correct forces the classifier to learn a distinction the law does not draw, and the 13/13b confusions (×3 Brutal, SYN-VA-0105) persist as errors.

**Option B — hma-13b is a variant of hma-13.**
- Plain language: mutual consent is a variant of divorce under s.13; one label covers both.
- Evidence for it: the confusion is systematic (the classifier collapses them in both directions, and the frozen sole miss is exactly this collision) — which is consistent with, though not proof of, a distinction the model cannot and need not draw.
- What breaks if it is chosen wrongly: collapse the labels to `hma-13` (relabel all `hma-13b` expectations) and remove `hma-13b` as a separate emittable section. Choosing B when A is correct destroys a real legal distinction and makes every mutual-consent answer coarser.

## 3. What the decision changes downstream

- **Ceiling effect:** not measurable on the post-F4 corpus clusters (no single cluster count). Measurable on real sets: Brutal `hma-13` missed 12 / `hma-13b` missed 4; Kaanoon 4 / 3; 16-Q `hma-13` missed 2; frozen sole miss is this collision. Collapsing the labels would remove the 13/13b confusion pairs from the error tables (×3 Brutal) but would also remove a distinction the frozen GT and brutal-bank GT currently carry (brutal bank has 5 `hma-13b` GT items; B-026's adjudication kept `[hma-13b, gwa-1890]`).
- **Data effect:** Option A → no relabelling; training data must include contested-vs-mutual-consent minimal pairs. Option B → relabel **all** `hma-13b` expectations across every set (frozen, Kaanoon, Brutal, 16-Q, corpus, brutal bank) and remove the label from the emittable set — a cross-set change, not a corpus-only change.
- **Training effect:** **divorce data (600 records, Lane D Tier 1 cluster 6) must not be built until this is decided** (Lane F §4 P3 item 6). The decision also interacts with Brief 6 (pending-HMA: `hma-13` is the proceeding's section) and Brief 9's D11/D11b shapes (mutual consent + lived-apart duration → `sma-28` vs `hma-13b` vs `[]`).

## 4. What the reviewer must decide

**Single sentence:** "HMA s.13B (mutual-consent divorce) is a distinct emittable section from HMA s.13, or a variant of s.13 to be collapsed into a single hma-13 label."

**Evidence that would settle it:** India Code text of HMA ss.13 and 13B (TO-VERIFY — whether 13B is a separate section with its own conditions, notably mutual consent and the lived-apart period, or a sub-species of s.13); a textbook treatment of mutual-consent vs contested divorce under HMA. The reviewer should also confirm the lived-apart duration element (1 year) while answering, since D11b (2 months → expect `[]`) turns on it.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep `hma-13b` as a distinct label (Option A behaviour) and do **not** build the 600 divorce records until decided. Reason: collapsing a label is destructive and hard to reverse (it touches every evaluation set), while keeping the distinction costs only continued confusion errors that are already measured. This is a reversibility statement, not a legal finding.

---

# Brief 16 — Q-PROTECTION-ASK-KEY: Dedicated `protection_asked` / pending-DV-proceeding key

## 1. The question

Fact pattern: **70** records (cluster D4) where the graph drops `pwdva-18` on threat-only protection asks — 35 expect `[pwdva-18, pwdva-20]` ("stop him threatening me"), 30 expect `[pwdva-12, pwdva-18]` (`being_filed` + violence), 5 expect `[pwdva-18]`. All have violence positive and **no protection signal in the facts** — the v4.3 gate correctly (by its own rule) withholds s.18. Also Kaanoon E28 (empty-expected-set) and KAN-E08 (text says the DV case is already ongoing, but no fact key records a pending DV proceeding, so `pwdva-20` was gated out there).

Precise question (for the **schema owner / coordinator**, not a pure legal call): **should a `protection_asked` fact key (and sibling `pending_dv_proceeding` key) be added?** The `pwdva-18` gate's signal is currently a proxy (lockout / stay / `dv_comp` / residence claim / urgent safety) because no dedicated protection-ask or s.12-application key exists.

## 2. The options

**Option A — add `protection_asked` (+ `pending_dv_proceeding`), derived from the ask text; the gate then keys on it.**
- Plain language: record explicitly when the claimant asks for protection (and when a DV proceeding is already pending), and let the s.18 gate use that instead of guessing from proxies.
- Evidence for it: the 70 D4 records are textually explicit ("He keeps threatening to hurt me… I only want the threats to stop"; SF-RES-07/SF-RES-09) — the ask is in the text, just not in the facts. KAN-E08 shows the same gap for the pending-proceeding sibling.
- What breaks if it is chosen wrongly: a new key means a new classifier head, generator support, and a corpus minimum (A1 gate) — the full key lifecycle, not a registration line. If the key is added but the legal call in Brief 3 goes the other way (threat-only does not count), the key must be wired to the decision, not to the labels as they stand.

**Option B — do not add the key; keep the proxy signal and accept the D4 drops as a known gap.**
- Plain language: live with the proxy and the 70 dropped s.18s.
- Evidence for it: the proxy is the v4.3 gate's deliberate design; adding keys has a real cost (head + generator + corpus minimum each).
- What breaks if it is chosen wrongly: the 70 records stay mismatching, and every live threat-only protection ask continues to get no s.18 — the same failure Lane B observed live (B-EN-03 misses `pwdva-18` with `violence` supported).

**Interaction warning:** this brief is a *schema* decision, not a *legal* decision — but it cannot be implemented correctly until Brief 3 (Q-THREAT-LOCKOUT) is decided, because the key's wiring depends on whether a threat-only protection ask triggers s.18 at all. Do not build the key first and decide later.

## 3. What the decision changes downstream

- **Ceiling effect:** cluster **70** records (drop). Sole-cause not separately filed for D4 alone (the 30 `[pwdva-12, pwdva-18]` records are also cluster D7 / Brief 8); 70/3,857 = 1.81pp is an **upper bound**. The (c) sole-cause total (673, → 70.21%) includes D4 among its components, but Lane F could not re-derive the D4 sole-cause share (§1.3 C12).
- **Data effect:** Option A → new key(s) in the schema (28 → 29+ keys), generator support, and re-annotation/derivation of the 70 records' facts (plus KAN-E08-shaped records). Option B → no data change.
- **Training effect:** the key needs a classifier head trained on protection-ask phrasing ("stop him threatening me", "protect me", "I only want the threats to stop") — phrasing that today has no head. This is also the key that would let the s.18 gate stop relying on the `urgent_safety_risk` derivation (Brief 2).

## 4. What the reviewer (schema owner / coordinator) must decide

**Single sentence:** "A dedicated `protection_asked` fact key (with sibling `pending_dv_proceeding`) is / is not added to the schema, derived from the ask text, and the pwdva-18 gate keys on it."

**Evidence that would settle it:** this is not settled by a statute text — it is settled by (a) the legal answer to Brief 3 (does a threat-only protection ask trigger s.18?), and (b) a check that the ask text is reliably distinguishable from a general violence narrative (the D4 texts are the test sample: SF-RES-07/SF-RES-09). The coordinator should confirm the key's producer (head vs derivation) and corpus minimum before approving Option A, per the A1 gate.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** do not add the key yet (Option B behaviour). Reason: the key's wiring depends on Brief 3, which is undecided; building the key first would bake in an assumption about the threat-only call. This is a sequencing statement, not a schema finding.

---

# Brief 17 — A: `gwa-1890` companion convention (Lane A judgment call)

## 1. The question

Fact pattern: Lane A authored set (32 questions, rule-based). `gwa-1890` is a false positive on **12/32** questions under Lane A's filed gold. Lane A's gold treats `gwa-1890` as the guardianship-appointment route (third-party / non-HMA / removal-abroad / interim), following Kaanoon E01 (plain parent custody in an HMA proceeding → no `gwa-1890`) and the v4.3 role-distinguishing philosophy. The live graph instead emits it as a universal custody companion (v3_bundled: `gwa-1890` + `hmga-1956-s6` + `welfare-principle` for any `custody_claim`).

Precise question: **is `gwa-1890` a universal custody companion (listed whenever custody is asked), or only the guardianship-appointment route for third-party / non-HMA / removal-abroad / interim custody?**

**Scope warning (Lane F §5 item 6):** Lane A/B gold is **authored gold, not ground truth** — do not use it as training labels without legal review. This brief decides a *convention for scoring and labelling*, not a fact about the world; its effect is confined to how the 32 Lane A questions (and future authored sets) are scored, unless the reviewer extends it to the corpus.

## 2. The options

**Option A — Lane A gold as-is: the companion is wrong.**
- Plain language: `gwa-1890` is not listed on plain parent custody; the 12 false positives stand as errors.
- Evidence for it: Kaanoon E01 (plain parent custody in an HMA proceeding → no `gwa-1890`); the v4.3 role-distinguishing philosophy; the graph's own meaning text excludes non-parent guardianship (A04 grandmother — **not** convention-dependent: the `hmga-1956-s6` extra on A04 stands regardless of this decision, because the v4.3 meaning text itself excludes it).
- What breaks if it is chosen wrongly: exact rate stays **4/32 (12.5%)**; the graph's universal-companion behaviour is scored as wrong on 12 questions, and any training data built on that behaviour is wrong in the same way.

**Option B — companion convention adopted: an extra `gwa-1890` is forgiven wherever custody is asked.**
- Plain language: listing `gwa-1890` on any custody ask is acceptable, even if the gold does not list it.
- Evidence for it: the graph's v3_bundled design treats the triple as a unit; forgiving the extra is a scoring convention, not a legal claim.
- What breaks if it is chosen wrongly: exact rate becomes **7/32 (21.9%)** — verified by Lane F with the correct forgiveness rule (extra `gwa-1890` forgiven **only** where it is not in gold; a naive remove-from-got gives 5, because A07/A27 have `gwa-1890` in gold). Choosing B when A is correct inflates the reported exact rate by forgiving a real over-listing, and the forgiveness would mask the same over-listing on real questions.

## 3. What the decision changes downstream

- **Ceiling effect:** none on the post-F4 corpus ceiling — this is a Lane A authored-set convention (32 questions), not a corpus cluster. Its effect is on reported Lane A exact rate: 4/32 vs 7/32.
- **Data effect:** Option B → the scoring rule for authored sets changes (forgive extra `gwa-1890` on custody asks); the corpus labels are untouched unless the reviewer extends the convention. Option A → no change; the 12 FPs stand.
- **Training effect:** if the convention is adopted for training data, the classifier learns "custody → always add gwa-1890", which is exactly the v3_bundled behaviour that Brief 9 (Q-GWA-HMA26) and Lane F G2 identify as the largest over-emission in the system. The reviewer should decide Briefs 9 and 17 together, or at least state whether the convention extends beyond scoring into training labels.

## 4. What the reviewer must decide

**Single sentence:** "`gwa-1890` is a universal custody companion listed whenever custody is asked, or only the guardianship-appointment route for third-party / non-HMA / removal-abroad / interim custody — and does the answer apply to scoring only, or to training labels as well?"

**Evidence that would settle it:** India Code text of GWA s.1890 (TO-VERIFY — the section id and what it provides); Kaanoon E01 (already in the record: plain parent custody in an HMA proceeding → no `gwa-1890`); the v4.3 role-distinguishing philosophy as written in the graph. The reviewer should also reconcile with Brief 9's answer (pending-HMA custody: both sections, or hma-26 alone?).

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep Lane A gold as-is (Option A) for scoring, and do **not** extend any forgiveness into training labels. Reason: authored gold is not ground truth (Lane F §5 item 6), and forgiving an over-listing in scoring would hide the exact behaviour (universal companion) that the corpus audit flags as the largest over-emission. This is a measurement-hygiene statement, not a legal finding.

---

# Brief 18 — A: `pwdva-20` borderline calls (Lane A judgment calls, A02 / A19)

## 1. The question

Fact pattern: two questions in the Lane A 32, both counted as `pwdva-20` false positives under Lane A gold.

- **A02:** violence present but **no distinct monetary-relief ask** in gold → `pwdva-20` filed as a borderline FP. (Same question also carries the H-STRIDHAN miss: `hma-27` has no Stage-2 disposition although `proceeding_pending_hma` + `stridhan_claim` are both supported; and `bnss-144` emitted despite a pending HMA proceeding, against the graph's own exclusion — both of those are separate gaps, not this brief.)
- **A19:** child safety / violent father / sole custody / protection / interim maintenance — **no distinct monetary ask** in gold → `pwdva-20` filed as a borderline FP. (Same question also misses `pwdva-21`, which has no Stage-2 route — also a separate gap, Brief 16's sibling key `temporary_custody_asked`.)

Precise question: **does violence + a maintenance/interim ask, without a *distinct* monetary-relief ask, warrant `pwdva-20`, or is a distinct monetary ask required?**

**Related open read (not a decision item):** A25 — `pwdva-20` missed despite violence + hospital bill; unexplained from the saved trace, filed by Lane A as needing a Stage-2 read. Do not decide A25 here; it needs a trace read first.

## 2. The options

**Option A — Lane A gold as-is: a distinct monetary ask is required; the two FPs stand.**
- Plain language: `pwdva-20` (monetary relief) needs the claimant to actually ask for money (beyond maintenance); violence + a maintenance/interim ask is not enough.
- Evidence for it: both A02 and A19 have violence and a maintenance/interim ask but no distinct monetary ask in gold; the graph's v4.3 gate for `pwdva-20` (gated on a DV/s.12 signal) does not by itself distinguish a monetary ask from a maintenance ask.
- What breaks if it is chosen wrongly: the two FPs stand; the `pwdva-20` head keeps being scored as over-firing on maintenance-adjacent questions, and any training data built on that behaviour over-lists s.20.

**Option B — violence + the maintenance/interim ask suffices for `pwdva-20`; the two gold sets gain `pwdva-20`.**
- Plain language: where violence is present and maintenance/interim relief is sought, monetary relief under s.20 is part of the answer even without a separately-worded money ask.
- Evidence for it: the runtime's current behaviour (emits `pwdva-20` on both); the practical overlap between maintenance and monetary relief in PWDVA cases.
- What breaks if it is chosen wrongly: the two gold sets gain `pwdva-20`; the distinction between `bnss-144`/`hma-24` (maintenance) and `pwdva-20` (monetary relief) blurs in the labels, which is exactly the maintenance-pair paradox (Lane F G5) that makes `pwdva-20` the top extra on Kaanoon (×15) and Brutal (×21).

## 3. What the decision changes downstream

- **Ceiling effect:** none on the post-F4 corpus ceiling — this is a Lane A authored-set convention (2 questions). Its effect is on Lane A scoring (2 FPs) and, more importantly, on the `pwdva-20` labelling convention for all future authored and training data.
- **Data effect:** Option A → no change to A02/A19 gold. Option B → add `pwdva-20` to both gold sets.
- **Training effect:** this is the labelling rule for the most over-fired section in the system. The `maintenance_asked` and `injury_medical_cost` keys (Lane F P2 item 5) are the mechanical companions: they exist to separate subsistence money, injury money, and monetary relief — but they cannot be wired correctly until this convention is settled, because the keys' definitions presuppose an answer to "what counts as a monetary ask". Decide this before wiring those keys.

## 4. What the reviewer must decide

**Single sentence:** "Violence plus a maintenance/interim ask, without a distinct monetary-relief ask, does / does not warrant PWDVA s.20 monetary relief."

**Evidence that would settle it:** India Code text of PWDVA s.20 (TO-VERIFY — what monetary relief covers, and whether it requires a distinct ask or follows from a maintenance/interim ask in a DV case); a judgment or textbook treatment of s.20's trigger. The reviewer should also read the A25 trace (violence + hospital bill, `pwdva-20` missed) before finalising, since it may show the same question from the other side.

## 5. Neutral recommendation

No option is picked here. **Interim default, not a decision:** keep Lane A gold as-is (Option A — distinct monetary ask required). Reason: the stricter convention is the safer default for a section that is already the top over-fired extra on real sets (Kaanoon ×15, Brutal ×21); loosening it before the `maintenance_asked` / `injury_medical_cost` keys exist would widen the over-firing. This is a measurement-hygiene statement, not a legal finding.

---

# Appendix — M1–M6 India Code verification checklist

**Purpose:** before any new section record is created (for M1–M6 or otherwise), the section ids must be verified against India Code text. This appendix is a **verification task for the reviewer, not a convention call**, and **no id is to be invented before it is done** (legal-questions-10x.md Appendix; Lane E §6; Lane F §6).

**Current state (verified by Lane E):** M1/M2 have **no graph section records at all** (M1: zero mentions of the Hindu Succession Act in the v4.2 graph JSON). `bns-85`: 0 mentions in the graph. `pwdva-3`: 0 mentions of "PWDVA s.3" in the graph. The graph's own `unverified_excluded` list states: "Any BNS section other than BNS s.316 — unverified — do not use as fact." Until that exclusion is lifted by verification, the correct behaviour for M5 is recognition + handoff, never a civil-section answer. 8 of the 9 missing-keyword ids have zero corpus records; only `succession_daughter_share` appears (×10, `applies:false` only).

**Keyword-group map (Lane E §6; plan counts 6 missing *groups* M1–M6, schema expands them to 9 keyword_ids):**

| Group | Keyword ids | Subject |
|---|---|---|
| M1 | `succession_intestate`, `succession_daughter_share`, `succession_will` | Succession / inheritance |
| M2 | `adoption_relative_child`, `adoption_single_parent` | Adoption under HAMA |
| M3 | `family_courts_act` | Family Courts Act |
| M4 | `transition_bnss_531` | Transition (BNSS s.531 / BNS s.358) |
| M5 | `cruelty_dowry_bns85` | Cruelty / dowry harassment |
| M6 | `dv_definition_pwdva3` | Definition of domestic violence |

## M1 — Succession / inheritance (Hindu Succession Act, 1956; also ISA 1925 / personal-law succession)

**Text to verify against India Code (TO-VERIFY — none of this text is in front of the author):**
- HSA s.6 (devolution of interest in coparcenary property — daughter's share; TO-VERIFY the post-2005-amendment text and whether it covers the corpus's `succession_daughter_share` shape).
- HSA s.8 (general rules of succession in the case of males — intestate; TO-VERIFY).
- HSA s.10 (distribution of property among heirs in Class I — TO-VERIFY).
- HSA s.15 (general rules of succession in the case of female Hindus; TO-VERIFY).
- Will/succession under ISA 1925 and personal-law succession (Muslim/Christian) where the corpus's `succession_governing_law` key requires a governing-law branch (TO-VERIFY which Act governs which claimant).

**Exact verification steps:**
1. Read HSA ss.6, 8, 10, 15 on India Code; record the exact section numbers and the class of heirs / property each covers. Do not create a section record from a paraphrase.
2. Confirm which sections are emittable answers (a share determination) vs definitional/background (e.g. who is a Class I heir) — only the former become section records.
3. Register producers for the 3 D1 keys first (`succession_share`, `succession_will_validity` — PRODUCER_MISSING, excluded from the enum — plus the `adoption_asked` sibling under M2) before any record is created.
4. Write the guardrail separating a succession share from HAMA s.22 dependant maintenance and from `joint_property_claim` (HMA s.27) — the F8 worked examples still carry `†` ids and must be rewritten to the fallback form before generation (plan §2.5).
5. Add the "no will" / intestate marker (no key can express will-absent today) and the ancestral-vs-self-acquired property distinction (plan §2.2.2 requires it in `scenario.ambiguity`).

**What breaks today:** phrasings 5, 18, 19, 20 (Lane E §4) — no issue, no fact, kept `[]`, in-scope, no handoff. The user gets silence, not even an escalation. Corpus: 10 records, all `succession_daughter_share` `applies:false`, `expected_sections: []`.

## M2 — Adoption under HAMA (Hindu Adoptions and Maintenance Act, ss.6–12)

**Text to verify against India Code (TO-VERIFY):**
- HAMA ss.6–12 (TO-VERIFY the exact section numbers: who may adopt, who may give in adoption, who may be adopted, ceremonies/registration, effects — and which section is the emittable answer for each ask shape).
- The JJ/CARA side: `jj-adoption-s61` (present in the graph, unreviewed; TO-VERIFY its text and the DM-order-since-2021 position).

**Exact verification steps:**
1. Read HAMA ss.6–12 on India Code; record the exact section numbers and what each covers. Do not create records from the plan's "ss.6–12" shorthand alone.
2. Decide the HAMA-vs-JJ/CARA route (plan §5 C-06) **before** any key is wired: phrasing 15 (sister's child) is HAMA; phrasing 16 (single woman, abandoned child) may be JJ/CARA. Record the decision with the fact pattern that triggers each route.
3. Register the producer for `adoption_asked` (D1, PRODUCER_MISSING) first, then emitters for `adopter_eligible_hama`, `adopter_hindu`, `adoption_path_hint`, and for the JJ/CARA side `child_legally_free`, `home_study_done`, `cara_registered`.
4. Create HAMA ss.6–12 section records (graph has HAMA only for ss.18–22 maintenance today); write the route node distinguishing HAMA adoption (Hindu-law, relative's child) from JJ/CARA adoption.

**What breaks today:** phrasings 15, 16 — no issue, kept `[]`, in-scope. Worse, phrasing 15 spuriously fires `hypothetical_or_joint_prop_fact_only`, which could misroute a real adoption ask into the hypothetical/joint-property branch.

## M3 — Family Courts Act, 1984 (ss.3/7/8)

**Text to verify against India Code (TO-VERIFY):**
- FCA s.3 (establishment of Family Courts; TO-VERIFY).
- FCA s.7 (jurisdiction — including s.7(1) Explanation (c) for spousal property disputes, already relied on in the D1-A settlement, and Explanation (g) for guardianship/custody/access; TO-VERIFY both).
- FCA s.8 (ouster — ordinary courts excluded where a Family Court exists; TO-VERIFY).

**Exact verification steps:**
1. Read FCA ss.3, 7, 8 on India Code; record exact numbers and wording. Note: the Act is mentioned 28 times in the graph JSON text and cited by forum nodes, but **no `family-courts-act-*` section record exists** — the citations are currently ungrounded.
2. Create FCA section records for ss.3/7/8 (with the s.7(1) Explanation limbs distinguished), wired as forum/jurisdiction records — not as relief sections.
3. Add emitters for `family_court_established` + the six `forum_*` keys (`forum_aggrieved_resides`, `forum_cause_arose`, `forum_place_last_resided`, `forum_place_marriage`, `forum_place_residence`, `forum_respondent_resides`) — all registered, none emitted — plus `location_checked` / `location_sufficient` for the territorial test.
4. Resolve the forum keyword (#26) citations: it cites `hma-19` and `sma-31`, which likewise have no section records — either add them (verified) or drop the citations (plan §5 C-07). Do not leave a citation pointing at a non-existent record.

**What breaks today:** phrasing 17 fires `procedure` + `forum_question_asked`, but the `procedure` issue is reverse-dead and no forum fact exists, so the answer can only come from static procedure nodes. Any "why Family Court / can the District Court still hear this" question has no grounded route.

## M4 — Transition (BNSS s.531 / BNS s.358; CrPC s.125 → BNSS s.144)

**Text to verify against India Code (TO-VERIFY):**
- BNSS s.531 (repeal and savings; TO-VERIFY — and note the §531 conflation was already fixed in graph-10x: BNSS s.531 vs BNS s.358 are **different** provisions and must not be conflated again).
- BNS s.358 (repeal and savings under BNS; TO-VERIFY).
- CrPC s.125 → BNSS s.144 alias mapping (`bnss-144`'s `old_equivalent` field already exists; TO-VERIFY the mapping).

**Exact verification steps:**
1. Read BNSS s.531 and BNS s.358 on India Code; record each separately, with what each saves (pending cases, existing orders, procedure). Do not merge them.
2. Create `bnss-531` / `bns-358` section records (s.531 appears 4 times in roadmap/notes only; s.358 zero times — neither is a record today).
3. Add emitters for the dates keys (`pending_at_commencement`, `filing_date`, `alleged_conduct_date`, `legacy_order_procedure_verified`, `new_route_section`, `new_route_period_start/end`, `new_route_same_claimant`, `issuing_statute`, `issuing_forum`, `existing_orders`, `existing_order_statute_bnss144`, `reconciled_dates`, `dates_conflicting`) — all registered, none emitted; the v7.2 dates module consumes them and `assess_dates` wiring is dormant until an emitter lands.
4. Test with a date-bearing question ("my maintenance case was filed in 2023, which law applies now?") before shipping — no phrasing in Lane E §4 tests this directly.

**What breaks today:** silent wrong-answer risk (not silent non-answer): any date-bearing question fires `money_fact`/`existing_order_enforcement` and gets the BNSS s.144 route with no savings check — pre-1-July-2024 orders and pending cases are answered as if the transition did not happen.

## M5 — Cruelty / dowry harassment (BNS s.85 + Dowry Prohibition Act, 1961)

**Text to verify against India Code (TO-VERIFY):**
- BNS s.85 (TO-VERIFY the exact text and scope — cruelty / dowry-related harassment).
- Dowry Prohibition Act, 1961 (TO-VERIFY the relevant sections — the section numbers are not in front of the author and must not be invented).

**Exact verification steps:**
1. Read BNS s.85 and the Dowry Prohibition Act on India Code; record exact section numbers and what each covers. **Do not create a `bns-85` record from the keyword id `cruelty_dowry_bns85` alone** — the keyword is a label, not a verified citation.
2. Lift the graph's `unverified_excluded` bar ("Any BNS section other than BNS s.316 — unverified — do not use as fact") **only** for the sections actually verified in step 1, in the same logged change as the verification. Until then, the correct behaviour is recognition + handoff, never a civil-section answer.
3. Add a new key for dowry demand / cruelty complaint (none exists in the 199 — `harm_economic` / `harm_verbal_emotional` are the nearest registered keys, no emitter), plus emitters for `harm_physical`, `harm_sexual`, `harm_verbal_emotional`, `harm_economic`, `domestic_violence_prima_facie`, `threat_of_harm`, `third_party_report`, `dv_injury`. Dowry demand must be distinguishable from Stridhan (property) and from generic violence.
4. Create the `bns-85` section record + Dowry Prohibition Act record(s) only after steps 1–3.

**What breaks today:** phrasing 8 — `violence` fires, but kept `[]` (`pwdva-18` gated on a protection ask). A woman reporting dowry harassment with no explicit "protect me" wording gets no section and no handoff. The phrasebook's unmapped term "dowry demand / dowry harassment" → "escalate to human lawyer" is the documented behaviour, but nothing in the live pipeline performs that escalation (kept `[]`, `oos_handoff: false`).

## M6 — Definition of domestic violence (PWDVA s.3, + s.2 definitions)

**Text to verify against India Code (TO-VERIFY):**
- PWDVA s.3 (definition of domestic violence — physical, sexual, verbal/emotional, economic abuse; harassment including dowry-related; TO-VERIFY the exact limbs).
- PWDVA s.2 definitions (including s.2(a) "aggrieved person", s.2(s) "shared household" — TO-VERIFY).

**Exact verification steps:**
1. Read PWDVA ss.2–3 on India Code; record the exact limbs of the s.3 definition and the s.2 definitions it depends on.
2. Create a `pwdva-3` **definitional record** (0 mentions of "PWDVA s.3" in the graph today) plus s.2 definition records, wired as a **prerequisite gate in front of the ss.17–22 reliefs — not as another relief section**. `pwdva-3` must never appear in an answer's relief list.
3. Add emitters for `domestic_violence_prima_facie` + the four `harm_*` keys + `domestic_relationship_former`, `shared_household_current/former` — the s.3/s.2(s) threshold test. These are the keys every PWDVA relief depends on.
4. Re-check the v4.3 gates after the keys land: the gates (pwdva-20 on a DV/s.12 signal, pwdva-18 on a protection-seeking signal) currently test for signals Stage 1 cannot emit — the gates get worse, not better, until the s.3 keys exist (Lane E §6 M6).

**What breaks today:** phrasings 6, 8, 29. The pipeline can fire `violence` but cannot judge *whether the alleged facts amount to DV*: economic abuse ("he controls all the money and won't let me work"), a single slap vs a pattern, constant insults — all reduce to the same `violence` bit. This is the most load-bearing hole (plan Lane 1 gap 2): every PWDVA relief routes through a definition that does not exist in the graph.

## M1–M6 verification gate (applies to all six groups)

No section record is created until **all** of the following hold for that record, in order:
1. The section number and text have been read on India Code (or a verified mirror where India Code is unreachable — record which one) and the exact wording is quoted in the verification note. TO-VERIFY items above are not closed by this brief.
2. The record states whether the section is an **emittable relief answer**, a **definitional gate** (M6 `pwdva-3` — never a relief), or a **forum/jurisdiction record** (M3 FCA — not a relief).
3. The fact keys the record depends on have named producers (head or derivation) in the registry — not registration alone (A1 gate).
4. The record's `meaning.exceptions` / exclusion notes are written at creation time (the D1-2 correction to `hma-27` is the model: the exception text is what later reviewers read).
5. The verification note is filed in the same logged change as the record (D1-A model: decision + evidence + scope limit + GT change + gate change, together, never alone).

---

# Summary for the parent (Lane 9 report-back)

- **18 briefs written**, one per open question, each with: precise question, options with evidence and failure modes, downstream effects (ceiling / data / training), the single sentence the reviewer must answer, the evidence that would settle it (named source, TO-VERIFY where the text is not in front of the author), and a neutral recommendation with an explicitly-labelled interim default where one exists.
- **3 questions blocking the most accuracy (by record count):**
  1. **Q-LOCKOUT-18 (Brief 1)** — 247 sole-cause records, +6.40pp, the largest single (b) lever (Lane C §4; sole-cause filed explicitly). Deciding it wrongly breaks the 461-record side.
  2. **Q-BNSS-SUBSECTION (Brief 5)** — 143 records (74 × bnss-144-3 + 69 × bnss-146); sole-cause not separately filed, so 3.71pp is an upper bound. Blocks two new emittable labels and the distinguishing facts are still unidentified.
  3. **Q-CHILD-AGE-KEY residue (Brief 10)** — 120 records (75 mother + 45 wife adds); sole-cause not separately filed, so 3.11pp is an upper bound. Note the C1a key (349 sole-cause, +9.05pp) is independent and should not wait for this decision.
  - **Held-out view (not ceiling, but absolute records):** the quarantined four block more records in total — Q-STR 355, Q-F5E2 262, Q-M6ii 250, Q-M2 81 (948 records) — but they sit outside the 52.76% ceiling until they re-enter, so they rank below the three above on *ceiling* effect and above them on *records held out of training*.
  - **Largest family by raw records:** Q-THREAT-LOCKOUT (Brief 3) totals 259 records across its three shapes (159 + 70 + 30), but spans (b) decisions and (c) keys, so its ceiling recovery cannot be stated as a single number.
- **M1–M6 verification checklist:** filed as the appendix above — per-group texts to verify on India Code (HSA ss.6/8/10/15; HAMA ss.6–12; FCA ss.3/7/8; BNSS s.531 / BNS s.358; BNS s.85 + Dowry Prohibition Act; PWDVA s.3 + s.2, as a **gate not a relief**), exact verification steps per group, and a five-point gate no record passes without.
- **Caveats for the parent:** (a) per-question sole-cause figures exist only where Lane C/Lane F filed them (Q-LOCKOUT-18: 247; Q-CHILD-S18: 0; Q-GWA-HMA26: 0; C1a key: 349); all other per-question percentages in the briefs are labelled upper bounds from cluster counts, because Lane F §1.3 C12 could not independently re-derive the full (b) 582 sole-cause assignment. (b) No citation was invented: every statute text not in front of the author is marked TO-VERIFY with the source to check; the only judgment cited is *Astha Thakur* (from the D1-A settlement record). (c) Nothing was decided, relabelled, or changed; no sealed material was opened; no `git commit` was run.

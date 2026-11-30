# Verifier B — clause-level voting + graph-oracle re-derivation (Lane E)

Status: deterministic reference implementation shipped in
`scripts/ingest_v8.py` (`verifier_b_extract`, `verify_b`,
`run_oracle_on_target`). This document is BOTH the specification for
the later LLM verifier and the specification of the deterministic
implementation. Verifier B is deliberately structured differently from
verifier A (§3): where A is sentence-level anchors, B is clause-level
section voting with default roles, plus an oracle re-derivation. The
two must agree independently; disagreement is a rejection, never a
tie-break.

## 0. Honest constraint (read first)

No external LLM API is available to this swarm, so verifier B is
implemented as a deterministic clause-voting extractor, not as an LLM
call. The LLM verifier this document specifies (per the 70% plan:
Mistral-Small-24B) MUST satisfy the same I/O contract and the same
pass rule; when it lands it supersedes this implementation without
changing the contract. Until then, everything below describes what the
shipped code does — including its coverage limits (§5) and its known
failure modes (§6). A record is never passed on the strength of a vote
table alone: both verifiers must match the target labels 100%.

## 1. Blind input

Input: the question text ONLY, plus the graph v4.2 JSON (used for
trigger/keyword votes, §3 step 1). The verifier never sees the
record's `issues`, `facts`, `expected_sections`, `section_context`,
`enums`, `spans`, `meta`, or provenance. (The implementation receives
only the `text` string and the loaded graph data; comparison against
target labels happens outside it, in `verify_b`.)

## 2. Output

- facts: `(fact_key, subject_role, about_role, proceeding_kind, state,
  polarity)` — same shape as verifier A (§2 of verifier_a.md). Roles
  here come from per-fact DEFAULTS (§3 step 3), not from per-anchor
  roles.
- issues: `{issue_key: intent}` for `requested` / `denied` /
  `incidental`.
- voted_sections: sorted list of sections voted by the paraphrase /
  trigger tables. NOTE: verifier B's extraction pass compares facts
  and issues only — voted sections are reported, not compared, because
  B's section votes are a means to facts/issues, not a section
  predictor. The section comparison lives in verifier A and in the
  oracle check below.
- oracle: `kept_ids` from running the graph oracle
  (`src/laya_v7_graph.py::evaluate_stage2_v7`) on the TARGET labels
  (gold issues + flattened target facts), and `oracle_agrees`
  (`kept_ids == expected_sections`).

Comparison is at role/kind level against the record's target labels.
For canonical-shape records the comparison drops the about-role
(`compare_about=False`).

## 3. Method (deterministic implementation)

1. Graph-trigger votes: sections whose graph trigger/keyword phrase
   occurs verbatim in the normalised text vote for that section.
   (Graph triggers almost never match layman text verbatim — they are
   legal phrases — so the paraphrase table below carries the layman
   coverage.)
2. Clause-by-clause paraphrase votes (`B_SECTION_PARAPHRASES`): a
   clause matching a section's layman paraphrases votes that section;
   the section maps to an issue (`B_SECTION_ISSUE`) and to canonical
   facts (`B_SECTION_FACTS`) with DEFAULT roles per fact.
3. Facts not tied to a section vote (`B_FACT_PARAPHRASES`): child
   facts, minor-child, safety-risk, money-in-bank, Kannada-script
   money, sold/mortgaged stridhan, demand, lump sum, child
   maintenance. Money special-case: a money word + a non-payment
   marker → `money_fact` supported (non-payment asserted); a money
   word + negation → `money_fact` denied. A bare "monthly money" vote
   does NOT by itself assert non-payment (cf. fixture R11: money IS
   paid).
4. Denied-form phrases (`B_DENIED_PHRASES`): surface forms that are
   denials ("don't/do not want a divorce", "not asking for a divorce",
   "will not agree", "not asking the court about where they live").
   A denied emission votes its issue denied (`B_DENIED_ISSUE`) and
   suppresses a supported emission of the same (fact_key, subject,
   about) from the section tables.
5. Proceeding facts (`B_PROCEEDING_PARAPHRASES`): `being_filed`
   ("filed for divorce"), `proceeding_pending_hma` ("divorce case is
   going on", "nadeyuttide"), `decree` ("divorce aagide"). These are
   NOT emitted by the hma-24 section vote: an interim-maintenance vote
   does not by itself prove which proceeding fact holds.
6. Specific beats default: a fact emitted by a specific paraphrase
   with different roles suppresses the section-default emission of the
   same fact key (in-law lockout, RES-0003: the specific
   "locked my room" → coercive/in_law beats the pwdva-17 default
   coercive/spouse).
7. Polarity: `hypothetical` / `quoted` (quote-span overlap or
   he/she/they said) take precedence; otherwise a denied fact yields
   polarity `denied` (same rule as A; "told me" alone is NOT a quoted
   marker). Quoted sentences spoken by a named third party re-bind
   the subject to `third_party`.
8. Issue votes are segment-level with positional negation (same
   scoping rule as A: negation counts only before the anchor phrase;
   divorce-only mention markers count only for divorce; a procedure
   question reported from a third party votes `incidental`).
   Additional issue-only rules (no fact emitted): "what is the
   process" / "process enu" → procedure requested; "where she should
   apply" → procedure incidental; "living with us" + "since then" →
   custody incidental; "divided equally" → joint_property requested;
   "divorce" + a mention marker with no divorce-request paraphrase →
   divorce incidental.
9. Single-proceeding heuristic (same as A) and the same role remaps
   (sibling counterparty; no-spouse text → in_law / third_party).
10. Oracle re-derivation: the oracle runs on the TARGET labels and
    its `kept_ids` are compared with `expected_sections`. The result
    is reported as `oracle_agrees` and does NOT reject by default
    (PG-2 / C6: graph-vs-labels calls are not lane decisions, and
    Lane 4 showed the oracle over-emits on 8/19 worked examples, all
    over-emissions — e.g. `pwdva-20` on `money_fact` alone, `pwdva-19`
    on lockout+residence regardless of actor, `hmga-1956-s6` for
    third-party claimants). CLI flag `--oracle-as-reject` makes an
    oracle mismatch reject.

## 4. Canonical records (no issue labels)

Canonical-shape records carry no `issues`. Verifier B compares
against issues DERIVED from the bound facts
(`derive_issues_from_facts`):

- An ask-like fact supported → its issue `requested`; denied →
  `denied`. Pending proceedings (`proceeding_pending_hma`,
  `being_filed`, `decree`) supported → divorce `incidental`.
- Child mentions (`child_fact`, `minor_child`, `school_fees_fact`,
  `child_safety_risk`) derive NO issue (Lane 2 R1: custody is
  `uncertain` despite `child_fact` + `minor_child`).
- Priority: requested > denied > incidental.
- Canonical polarity mapping: positive → supported/asserted,
  negative → denied/denied, uncertain → unknown (never active).
- The derivation is a stopgap: it cannot see the ask except through
  the facts. A canonical record whose ask lives only in
  `what_they_want.relief` (e.g. succession money with no maintenance
  ask) will mis-derive; that is a documented limitation, not a
  verifier bug. Lane A should always emit `what_they_want.relief`.

## 5. Coverage (paraphrase tables, 2026-11-29)

Paraphrases cover the Lane-2 worked-example phrasings (F1–F8), Lane
D's 24 worked examples, and the ingest fixture, in EN, kn_roman, and
Kannada script (same Kannada coverage as A). Unseen phrasings fail
closed. Structural differences from A that matter: B's roles are
defaults per fact (it cannot do A's per-anchor role distinctions —
e.g. an in-law stridhan holder — without a specific paraphrase); B's
issues come only from section votes plus the narrow issue-only rules
in §3 step 8; B never predicts sections for comparison.

## 6. Known limits and findings (do not work around by weakening)

- Same `child_fact` annotation inconsistency as A (§6 of
  verifier_a.md): B follows Lane 2.
- Same missing surface triggers: `stridhan` denied (STR-0002),
  `procedure` on "What share do I get?" / "Who is right?"
  (SUC-0001/SUC-0003).
- Same succession role-model limit (SUC-0003 money_fact
  parent/third_party/conflicting; SUC-0002 joint_property about-role
  needs the sibling remap, which B does apply).
- Oracle agreement on the worked examples is 15/24; the 9
  disagreements are the known PG-2 over-emission patterns (Lane 4).
  They are reported, not decided, by this lane.
- Refs 8-gram check: Lane D's RES2-0001 shares the 8-gram "him to
  come back and live with me" with brutal-bank B-075. The §2.6 rule
  is 0 shared 8-grams, so the check fails at corpus level; the phrase
  is generic layman wording, and the reword-or-adjudicate decision
  belongs to the coordinator, not to ingest.
- The 30–220 word floor rejects 5 of Lane D's 24 worked examples;
  same coordinator decision as in verifier_a.md §6.

## 7. Pass rule

A record passes verifier B only if extracted facts AND issues match
the target labels exactly (100%). Any missing or extra fact or issue
fails the record. The oracle comparison is reported separately and
rejects only with `--oracle-as-reject`. There is no partial credit
and no tie-break: disagreement between the verifiers, or between a
verifier and the target, is a rejection.

## 8. LLM supersession

The LLM verifier (Mistral-Small-24B per the 70% plan) takes the same
blind input (question text only; the graph JSON may be supplied as
reference, as in §1) and must return the same output shape (facts +
issues + voted sections, roles/kinds as in §2). It must be evaluated
against the same fixture and worked examples before it replaces this
implementation; the deterministic implementation remains the reference
for regression-testing it. The LLM version must NOT be given the
target labels, the record's structured fields, or any other record:
blindness is the point. The oracle step (§3 step 10) stays
mechanical in either version: it runs the frozen graph code on the
target labels, never on LLM output.

## 9. Lane F5 changes (2026-11-30, `INGEST_VERSION = "lane-F5-v1.0"`)

- **Negation handling.** Same per-segment flip as A, applied to fact
  paraphrases, section votes (a negated section vote emits the section's
  primary fact as denied), and proceeding paraphrases. Existence facts
  exempt; flip-embedding guard via `B_FACT_EMBEDDED` (extended with the
  money rule's longer phrases, since mined short anchors like "income
  of" / "given" sit inside them). `'would '` is not hypothetical.
- **Clause segmentation.** B now splits each sentence on em-dash /
  semicolon / "but" (A's `_segments`), carrying the sentence's quote
  flag — a negation in one half must not deny a phrase in the other
  half (CUS-0001 family, 53 records).
- **Issue derivation.** Issues are voted from the extracted facts by
  `FACT_TO_ISSUE` / `FACT_INCIDENTAL` (asserted-polarity facts only), on
  top of the section votes.
- **Money rule (tiered).** Case-scoped money talk ("during the case",
  "until the case ends", KN "ಕೇಸ್ ನಡೆಯುವಾಗ" / "case nadeyuvaga") is
  interim, not money_fact; need-denials → money denied (speaker);
  "have no money/income of my own" → supported (speaker); non-payment →
  supported with the payer as subject (son → other, in-law markers
  incl. father-in-law → in_law, KN ಮಗ/maga → child, else spouse).
  Money binding follows the same convention as A (§9 there).
  KNOWN GAPS (sample residuals): the rule fires money_fact on
  stridhan-repayment, child-maintenance-only, and existing-order-arrears
  clauses where gold has no money_fact; EN school-fees fact paraphrases
  are missing (CUS-0026 family); quoted section votes emit duplicate
  `quoted`-polarity facts (CUS-0184).
- **Custody exemption.** The specific-vs-default dedup exempts
  `custody_claim`: gold can hold two custody facts with different
  subjects (speaker's claim + spouse's counter-claim).
- **Measured rates** (see `docs/hardcore_swarm_state/lane-F5.md`): dev
  facts 90.6%, issues 97.4%; held-out 300-sample facts 88.0%, issues
  98.7%.

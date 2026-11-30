# Verifier A — rule/anchor-based extraction (Lane E)

Status: deterministic reference implementation shipped in
`scripts/ingest_v8.py` (`verifier_a_extract`, `verify_a`).
This document is BOTH the specification for the later LLM verifier
and the specification of the deterministic implementation.

## 0. Honest constraint (read first)

No external LLM API is available to this swarm, so verifier A is
implemented as a deterministic rule/anchor extractor, not as an LLM
call. The LLM verifier this document specifies (per the 70% plan:
Qwen2.5-32B-Instruct) MUST satisfy the same I/O contract and the same
pass rule; when it lands it supersedes this implementation without
changing the contract. Until then, everything below describes what the
shipped code does — including its coverage limits (§5) and its known
failure modes (§6). A record is never passed on the strength of an
anchor table alone: both verifiers must match the target labels 100%.

## 1. Blind input

Input: the question text ONLY. The verifier never sees the record's
`issues`, `facts`, `expected_sections`, `section_context`, `enums`,
`spans`, `meta`, or provenance. (The implementation receives only the
`text` string; the comparison against target labels happens outside it,
in `verify_a`.)

## 2. Output

A set of bound facts, issue intents, and derived sections:

- facts: `(fact_key, subject_role, about_role, proceeding_kind, state,
  polarity)` where roles are `speaker` / `spouse` / `in_law` /
  `third_party` / `child` / `parent`, proceeding_kind is `divorce` or
  `None`, state is `supported` / `denied`, polarity is `asserted` /
  `denied` / `hypothetical` / `quoted`.
- issues: `{issue_key: intent}` for intents `requested` / `denied` /
  `incidental` (never `uncertain` — an issue with no anchor hit is
  absent, not uncertain).
- sections: sorted list derived by the rule table (§4).

Comparison is at role/kind level against the record's target labels
(`active_facts`, `active_issues`, `target_sections` in ingest).
For canonical-shape records the comparison drops the about-role
(`compare_about=False`): canonical facts bind one `person_id` only.

## 3. Method (deterministic implementation)

1. Split the text into sentences (`sentences()`; splits after `.`/`!`/`?`
   including after a closing quote, and on newlines).
2. For each sentence, compute the base polarity: `hypothetical` if a
   hypothetical marker occurs (`if`, `what if`, `would`, `could i`,
   `should i`, `suppose`, `imagine`); else `quoted` if the sentence
   overlaps a double-quoted span or contains `he/she/they said`; else
   `asserted`. Polarity follows the anchor state for denied facts:
   a denied anchor in an asserted sentence yields polarity `denied`
   (Lane 2 §1.3: denied fact → polarity `denied`; verified against
   F1-E2, where `money_fact` is `denied`/`denied`).
3. Match `A_FACT_ANCHORS` (longest first) against the normalised
   sentence. Each anchor carries `(state, subject_role, about_role,
   proceeding_kind)` and maps to one fact key (`A_ANCHOR_FACT`).
   Within one sentence, a denied anchor for a fact key suppresses a
   supported anchor for the same key ("I don't want a divorce" must not
   also emit `divorce_asked`/supported via "want a divorce").
   A quoted sentence spoken by a named third party (reporting clause
   "a woman/man/person/... told me", "someone told me") re-binds the
   extracted fact's subject to `third_party` with polarity `quoted`.
   Possessive guard: "my daughter" / "my son" do not fire when followed
   by a possessive (`my daughter's school books` is a mention of
   belongings, not a fact about the child).
   Generic stridhan anchors ("my gold", "my jewellery") are suppressed
   in a sentence where a specific stridhan anchor fires (they conflate
   holding with claiming).
4. Issue votes are computed per SEGMENT (a sentence split on em-dash,
   semicolon, "but"), with POSITIONAL negation: a negation marker
   counts only when it occurs BEFORE the anchor phrase in the segment
   ("...not here" after the anchor does not deny it). Mention markers
   make the vote `incidental`; divorce-only mention markers (`divorce
   case`, `aagide`, `aada mele`, `nadeyuttide`, `going on`) count only
   for the divorce issue ("Divorce aada mele ... duddu kelabahuda?"
   asks for maintenance; it does not mention it). Priority across
   segments: `requested` > `denied` > `incidental`. A procedure
   question reported from a third party (quoted, or third-party
   reporting cue) votes `incidental`.
5. Single-proceeding heuristic: if exactly one proceeding kind is
   attested among the extracted facts, facts with no proceeding bind to
   it (a narrative with one pending case binds its facts to it).
6. Role remaps (text-level, applied after extraction):
   - sibling counterparty: if the text names a sibling and no spouse,
     `joint_property_claim`'s about-role `spouse` → `third_party`
     (succession claims).
   - no-spouse text: if no spouse marker occurs at all, an about-role
     of `spouse` is re-bound to `in_law` (in-law marker present) or
     `third_party` (STR-0001: only a mother-in-law exists).
7. Sections from the rule table (§4), with the non-parent custody flag
   (grandparent/uncle claimant markers: "daughter passed away",
   "brother died", "not able to look after", Kannada "ತೀರಿಕೊಂಡ") and
   the protection-ask flag ("stop him from", "stop beating", "protect
   me", Kannada "ನಿಲ್ಲಿಸಬೇಕು").

## 4. Section rule table (`derive_sections_a`)

- maintenance requested + decree → `hma-25`.
- maintenance requested + `interim_asked` + (`proceeding_pending_hma`
  or `being_filed`) → `hma-24`.
- maintenance requested (otherwise) → `bnss-144`, plus `pwdva-20` if
  `violence` or `dv_injury_comp_asked` is supported.
- divorce requested → `hma-13b` if `mutual_consent` supported, else
  `hma-13`.
- custody requested + `minor_child` → `gwa-1890` + `welfare-principle`,
  plus `hmga-1956-s6` UNLESS the claimant is a non-parent (flag §3.7).
- custody requested (no minor) → `gwa-1890`.
- residence requested → `pwdva-17`; plus `pwdva-18` if
  `coercive_eviction_or_lockout` supported; plus `pwdva-19` if an
  explicit residence order is supported OR the coercion is by the
  spouse (Lane 2 withholds s.19 where the lockout is by the
  mother-in-law — Lane 4; PROVISIONAL, needs Lane-1 confirmation).
- protection ask (flag §3.7) → `pwdva-18`. Bare stated violence does
  NOT trigger `pwdva-18` (DIV-0001: violence is divorce grounds, not a
  protection ask).
- stridhan requested → `bns-316`, plus `hma-27` if a divorce proceeding
  is pending.
- joint_property requested → `hma-27` ONLY with a divorce context
  (divorce requested/incidental, or a pending/filed proceeding);
  succession joint property (no divorce context) does NOT map to
  HMA s.27.
- restitution requested → `hma-9`; birth_certificate requested →
  `rbd-1969-s13`; dv_compensation requested → `pwdva-20`.
- `pwdva-22` is NOT emitted (no attested Lane-1 rule; Lane D's
  worked examples exclude it where the rule table once added it).

## 5. Coverage (anchor table, 2026-11-29)

Anchors cover the Lane-2 worked-example phrasings (F1–F8), Lane D's
24 worked examples, and the ingest fixture, in EN, kn_roman, and
Kannada script (violence `ಹೊಡೆಯುತ್ತಾನೆ`, compensation `ಆಸ್ಪತ್ರೆ ಖರ್ಚು`,
money `ರೂಪಾಯಿ`, custody `ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕ(ೆಂದು)`, minor `ವರ್ಷದ ಮಗ`,
joint property `ಸಮಾನ ಪಾಲು`, divorce `divorce aagide`, `aada mele`).
Unseen phrasings fail closed: a target active fact with no anchor hit
is a mismatch and the record is rejected. Known gaps (see §6) are
coverage limits of the deterministic implementation, not verdicts on
the records.

## 6. Known limits and findings (do not work around by weakening)

- `child_fact` is inconsistently annotated: Lane 2's F2 example has
  `child_fact` alongside `custody_claim`; Lane D's CUST-0001/CUST-0002
  omit it for equivalent mentions. The verifier follows Lane 2.
- No surface trigger exists for `stridhan` denied (STR-0002) or for
  the `procedure` issue on "What share do I get?" / "Who is right?"
  (SUC-0001/SUC-0003). A blind verifier cannot emit these.
- Succession records with parent/sibling counterparty roles
  (SUC-0003: `money_fact` subject `parent`, about `third_party`,
  state `conflicting`) are outside the verifier's role model, which
  assumes a speaker↔spouse(/in-law) frame.
- The 30–220 word floor (Lane 2 §1.8) rejects 5 of Lane D's 24 worked
  examples (18–28 words). If the coordinator accepts shorter
  examples, the floor must be lowered by decision, not by ingest.
- Polarity for denied facts is `denied` (F1-E2). An earlier fixture
  build wrote `asserted` for two denied facts; the fixture (not the
  verifier) was corrected.
- "told me" is NOT a quoted-polarity marker (indirect reported
  speech: "his mother told me to leave" is `asserted`). Quoted
  polarity comes from real quote spans and he/she/they said.

## 7. Pass rule

A record passes verifier A only if extracted facts, issues, AND
sections all match the target labels exactly (100%). Any missing or
extra fact, issue, or section fails the record. There is no partial
credit and no tie-break: disagreement between the verifiers, or
between a verifier and the target, is a rejection.

## 8. LLM supersession

The LLM verifier (Qwen2.5-32B-Instruct per the 70% plan) takes the
same blind input (question text only) and must return the same output
shape (facts + issues + sections, roles/kinds as in §2). It must be
evaluated against the same fixture and worked examples before it
replaces this implementation; the deterministic implementation remains
the reference for regression-testing it. The LLM version must NOT be
given the target labels, the record's structured fields, or any other
record: blindness is the point.

## 9. Lane F5 changes (2026-11-30, `INGEST_VERSION = "lane-F5-v1.0"`)

- **Negation handling.** A negation marker before a supported anchor in
  the same segment (segments split on em-dash / semicolon / "but") flips
  it to denied (state denied, polarity denied) when polarity is asserted;
  a marker at the anchor's own start does not flip it. A denial anywhere
  in the record beats a supported reading of the same (fact_key, subject).
  Existence facts (`child_fact`, `minor_child`) are exempt from the flip:
  gold has zero negative existence facts in the corpus. An anchor embedded
  in a longer same-key anchor is never flipped (`_embedding_map`).
  `'would '` is not a hypothetical marker (past-tense narration).
- **Issue derivation.** Canonical records carry no independent issue
  labels; issues are derived from the extracted facts by the same rule
  gold uses (`_derived_issues_from_facts`), skipping
  hypothetical-polarity facts. Lane-2 records keep anchor-based voting.
- **Proceeding binding** (`_bind_proceeding_kind`, shared with B). If
  exactly one kind is attested, a fact binds to it only for
  (fact_key, kind) pairs in `_PK_PLAUSIBLE`; `child_fact` never binds;
  `minor_child` binds to divorce only in Kannada CUST records. **Money
  convention** (measured on dev, 1,020 supported money facts): money
  binds to the single attested kind, except a being_filed-only divorce
  or arrears phrasing binds it to maintenance; denied money is always
  unbound. KNOWN GAP: speaker money under kinds={divorce} is unbound in
  gold (18 records) but the current code binds it — the binding is not
  yet subject-scoped (sample residuals DIV-0021 / DIV-0151).
- **Anchors.** ~400 mined EN/KN/Kanglish n-gram anchors added (precision
  ≥ 0.95, coverage ≥ 5 on the 3,557-record dev set), including the F1
  rewordings ("to remain with me" etc.) and spouse-custody counter-claims
  ("he says our daughter wants to live with him").
- **Measured rates** (see `docs/hardcore_swarm_state/lane-F5.md`): dev
  facts 94.7%, issues 98.3%; held-out 300-sample facts 93.3%, issues
  98.7%. Sections are still derived by the stub rule table and agree
  only ~14% — by design excluded from the §3.1 metric (the v4.3 oracle
  ceiling on this corpus is 52.76%, so no fact-perfect verifier could
  pass a 90% section bar).

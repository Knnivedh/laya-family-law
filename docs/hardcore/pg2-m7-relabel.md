# PG-2 M7 relabel decision — Lane F4 (2026-11-29)

**Decision: accept pwdva-19 for mother-in-law lockout (F4-E3-shaped
records).** This is the ONE place a label changes in the PG-2 phase,
and only with this decision filed. Nothing else is relabelled to match
the graph.

## The mismatch (oracle_table.md M7 / F4-E3)

- Worked example F4-E3: a mother-in-law locks the wife out of the
  shared household. The runtime emits pwdva-17 + pwdva-18 + pwdva-19;
  the gold label expects pwdva-17 + pwdva-18 only (no pwdva-19).
- Corpus scale: 264 records with lockout + residence_claim expecting
  [pwdva-17, pwdva-18] without pwdva-19, all KN/Kanglish.

## Evidence that the label is the outlier

1. **The graph's pwdva-19 meaning contains NO actor condition.** It
   states the residence-order remedy (restraining the respondent from
   dispossessing the aggrieved person from the shared household)
   without limiting the respondent to the spouse. A mother-in-law who
   locks the wife out is a respondent under the Act as much as a
   husband who does.
2. **The runtime and the meaning agree.** The runtime's residence
   branch emits pwdva-17 + pwdva-19 on a residence claim with PWDVA
   eligibility (female claimant in a domestic relationship); nothing
   in the code or the meaning conditions the residence order on the
   actor being the husband.
3. **The label has no statutory citation.** No section text, case, or
   annotation note is attached to the F4-E3 label or to the 264 corpus
   records explaining why pwdva-19 would be excluded when the
   mother-in-law is the lockout actor. The label is the outlier with
   no authority behind it.
4. **The s.19 proviso does not support the exclusion.** The proviso to
   PWDVA s.19 bars only a *removal* order against a woman (the court
   cannot direct removal of the respondent where the respondent is a
   woman); it does not bar a *dispossession-restraint* order against
   her. A residence order restraining a mother-in-law from locking
   the wife out is a restraint on dispossession, not a removal order,
   so the proviso is not engaged.
5. **Oracle-19 confirms the fix is isolated:** with the F4-E3
   expectation relabelled to [pwdva-17, pwdva-18, pwdva-19], the
   oracle-19 count goes 16/19 → 17/19, and no other example changes.
   (The fixture itself is untouched; both expectations are recorded
   in `docs/hardcore/oracle/oracle_results_v43.json`.)

## Scope — actor-verified records only (110)

The relabel applies ONLY to records where the lockout actor is
verified from the text to be the mother-in-law — NOT to the whole
264-record shape:

| Language | Count | Matched pattern |
|---|---|---|
| KN | 59 | Kannada ಅತ್ತೆ (substring — covers inflected ಅತ್ತೆಯು etc.) |
| KN-roman | 51 | Roman stem `atte` (`\batte\w*` — covers bare `atte` (41) and inflected `atteyu` (10)) |
| **Total** | **110** | |

Per-record evidence (id, language, pattern, matched string) is in
`docs/hardcore/post_f4_manifest.json` under `m7_relabel.records`.
Every matched record was cross-checked against its people table: all
110 have a mother-in-law person. The relabel was applied by
`scripts/build_post_f4_corpus.py` (expected [pwdva-17, pwdva-18] →
[pwdva-17, pwdva-18, pwdva-19]) and verified: all 110 manifest ids
are in `merged_post_f4.jsonl` with the new expected set, none in the
probe set. (Measurement note: an early word-boundary match
`\batte\b` gave 100; the 10 `atteyu` inflections are genuine
mother-in-law actors — `atte` + nominative `-yu` — and a bare
substring match would overcount via `matte`. The stem match is the
correct one; the earlier "110" figure in the lane notes was a
substring count that happened to land on the same total for the wrong
reason. The manifest records the verified per-record matches.)

## Explicitly NOT relabelled — the other 154 records

The remaining 154 records of the 264-record shape are HUSBAND-THREAT
records (e.g. "ನನ್ನ ಗಂಡ... ಬೆದರಿಸುತ್ತಾನೆ" — the husband threatens to
throw her out; bundles SC-RES-04 / SC-RES-11). They describe threats,
not an actual lockout, and name no mother-in-law. They are a different
shape and are NOT relabelled under M7. They are filed as a residual
fact-annotation question (Q-THREAT-LOCKOUT in
`pg2-legal-questions.md`): the corpus annotates threats as
`coercive_eviction_or_lockout`, and no fact distinguishes a threat
from an actual lockout. Also NOT relabelled: the 65 explicit-
residence-order-only records (expected [pwdva-18, pwdva-19]) — a
different expected set, handled by the v4.3 gate refinement, not by
relabeling.

## What would change this decision

If a legal reviewer produces a statutory citation or authority for
excluding pwdva-19 when the lockout actor is the mother-in-law (e.g.
a reading of the s.19 proviso that does bar dispossession-restraint
orders against a female respondent), the 110 relabels revert and the
question moves to the quarantine list. Until then the relabel stands
as filed here.

# Lane 04 — PROSE (G10X-L04) — State

Owner: Lane 04 PROSE. Branch: `graph-10x`. Working copy: `~/workspace/laya-v71-work`.
Status: DONE (templates + tests + commit). Remote head at finish: `91769ce` (unchanged).
Commit: (see "Commits" below — SHA recorded after commit).

## 1. The 47 ids (enumerated exactly from the v4.2-minus-v4.1 JSON diff)

Diff method: walked both
`graph/laya-crpc-bns-section-decision-tree-v4.1.json` (114 ids) and
`graph/laya-crpc-bns-section-decision-tree-v4.2.json` (161 ids), collected
every `id` string. New = 47, removed = 0. The new test
`tests/test_graph10x_prose.py::test_diff_enumerates_exactly_47` re-proves
this from the JSONs on every run.

| # | id | Act / section | Template | Verification status |
|---|----|---------------|----------|---------------------|
| 1 | bnss-147 | BNSS 2023 s.147 — enforcement of maintenance order | EN + KN | UNREVIEWED (record only) |
| 2 | divorce-act-1869-s10 | Indian Divorce Act 1869 s.10 dissolution (+ ss.18–19 nullity) | EN + KN | GAP — handoff only, no disposition |
| 3 | divorce-act-1869-s22 | Indian Divorce Act 1869 s.22 judicial separation | EN + KN (separation renderer) | GAP — handoff only, no disposition |
| 4 | dmma-1939-s2 | Dissolution of Muslim Marriages Act 1939 s.2 | EN + KN | GAP — handoff only, no disposition |
| 5 | fma-1969-s18 | Foreign Marriage Act 1969 s.18 matrimonial relief | EN + KN | GAP — handoff only, no disposition |
| 6 | gwa-7 | GWA 1890 s.7 guardianship order | EN + KN | UNREVIEWED (record only) |
| 7 | gwa-9 | GWA 1890 s.9 jurisdiction | EN + KN | UNREVIEWED (record only) |
| 8 | gwa-12 | GWA 1890 s.12 interim protection order | EN + KN | UNREVIEWED (record only) |
| 9 | gwa-17 | GWA 1890 s.17 welfare paramount | EN + KN | UNREVIEWED (record only) |
| 10 | hama-18 | HAMA 1956 s.18 maintenance of wife | EN + KN | UNREVIEWED; CONDITIONAL-ONLY by design (never eligible) |
| 11 | hama-19 | HAMA 1956 s.19 widowed daughter-in-law | EN + KN | UNREVIEWED; CONDITIONAL-ONLY by design (never eligible) |
| 12 | hama-20 | HAMA 1956 s.20 children / aged parents | EN + KN | UNREVIEWED (record only) |
| 13 | hama-21 | HAMA 1956 s.21 dependants defined | EN + KN | UNREVIEWED; definitional only, grants no maintenance |
| 14 | hama-22 | HAMA 1956 s.22 dependants' maintenance | EN + KN | UNREVIEWED (record only) |
| 15 | hma-10 | HMA 1955 s.10 judicial separation | EN pre-existing + KN new | UNREVIEWED (record only) |
| 16 | hma-11 | HMA 1955 s.11 void marriages | EN + KN | UNREVIEWED (record only) |
| 17 | hma-12 | HMA 1955 s.12 voidable marriages | EN + KN | UNREVIEWED (record only) |
| 18 | hmga-1956-s13 | HMGA 1956 s.13 welfare paramount | EN + KN | UNREVIEWED (record only) |
| 19 | jj-adoption-s61 | JJ Act 2015 ss.56–61, s.61 adoption orders (DM) | EN + KN | UNREVIEWED (record only) |
| 20 | mwpma-2019-s3 | Muslim Women (Marriage) Act 2019 ss.3–4 | EN + KN | GAP — handoff only, no disposition |
| 21 | mwprda-1986-s3 | Muslim Women (Divorce) Act 1986 s.3 (+ s.4) | EN + KN | GAP — handoff only, no disposition |
| 22 | mwprda-1986-s4 | Muslim Women (Divorce) Act 1986 s.4 | EN + KN | GAP — handoff only, no disposition |
| 23 | mwpsc-4 | MWPSC Act 2007 s.4 maintenance | EN + KN | UNREVIEWED (record only) |
| 24 | mwpsc-5 | MWPSC Act 2007 s.5 application | EN + KN | UNREVIEWED (record only) |
| 25 | mwpsc-9 | MWPSC Act 2007 s.9 order | EN + KN | UNREVIEWED; CONDITIONAL-ONLY by design (never eligible) |
| 26 | mwpsc-12 | MWPSC Act 2007 s.12 election (one forum) | EN + KN | UNREVIEWED (record only) |
| 27 | pcma-2006-s3 | PCMA 2006 s.3 voidable child marriage | EN + KN | UNREVIEWED (record only) |
| 28 | pcma-2006-s12 | PCMA 2006 s.12 void child marriage | EN + KN | UNREVIEWED (record only) |
| 29 | pmda-1936-s32 | Parsi Marriage and Divorce Act 1936 s.32 (+ s.30) | EN + KN | GAP — handoff only, no disposition |
| 30 | pmda-1936-s34 | Parsi Marriage and Divorce Act 1936 s.34 judicial separation | EN + KN (separation renderer) | GAP — handoff only, no disposition |
| 31 | pwdva-12 | PWDVA 2005 s.12 application to Magistrate | EN + KN | UNREVIEWED (record only) |
| 32 | pwdva-21 | PWDVA 2005 s.21 custody orders | EN + KN | UNREVIEWED (record only) |
| 33 | pwdva-23 | PWDVA 2005 s.23 interim / ex parte orders | EN + KN | UNREVIEWED (record only) |
| 34 | pwdva-26 | PWDVA 2005 s.26 relief in other proceedings | EN + KN | UNREVIEWED (record only) |
| 35 | pwdva-27 | PWDVA 2005 s.27 jurisdiction | EN + KN | UNREVIEWED (record only) |
| 36 | rbd-1969-s13 | RBD Act 1969 s.13 delayed registration | EN + KN | UNREVIEWED (record only) |
| 37 | rbd-1969-s15 | RBD Act 1969 s.15 correction / cancellation | EN + KN | UNREVIEWED (record only) |
| 38 | sma-22 | SMA 1954 s.22 restitution of conjugal rights | EN + KN | India Code PDF verified (Lane 04) |
| 39 | sma-23 | SMA 1954 s.23 judicial separation | EN pre-existing + KN new | UNREVIEWED (record only) |
| 40 | sma-24 | SMA 1954 s.24 void marriages | EN + KN | India Code PDF verified (Lane 04) |
| 41 | sma-25 | SMA 1954 s.25 voidable marriages | EN + KN | India Code PDF verified (Lane 04) |
| 42 | sma-27 | SMA 1954 s.27 divorce | EN + KN | India Code PDF verified (Lane 04) |
| 43 | sma-27a | SMA 1954 s.27A alternative relief | EN + KN | India Code PDF verified; CONDITIONAL-ONLY by design (never eligible) |
| 44 | sma-28 | SMA 1954 s.28 mutual-consent divorce | EN + KN | India Code PDF verified (Lane 04) |
| 45 | sma-36 | SMA 1954 s.36 alimony pendente lite | EN + KN | India Code PDF verified; STAGED, not wired to kept_ids |
| 46 | sma-37 | SMA 1954 s.37 permanent alimony | EN + KN | India Code PDF verified; STAGED, not wired to kept_ids |
| 47 | sma-38 | SMA 1954 s.38 custody of children | EN + KN | India Code PDF verified; STAGED, not wired to kept_ids |

Verification groups: 9 India-Code-verified (sma-22/24/25/27/27a/28/36/37/38 —
operative text verified from India Code PDF by Lane 04, human legal review
still required); 29 UNREVIEWED (meaning from the v4.2 graph record only —
title / prerequisites / exclusions; templates kept minimal, no statute text
invented); 9 GAP / handoff-only (Lane 06: no disposition ever — templates
state the handoff explicitly and route to a human lawyer).

## 2. Templates written

- EN: 45 new ids added to `KNOWN_SECTIONS` (20 → 65). 43 templates in
  `src/laya_prose_v2.py::V72_SECTION_TEMPLATES` + 2 new separation branches
  (`divorce-act-1869-s22`, `pmda-1936-s34`) in `_render_judicial_separation`
  (`hma-10`, `sma-23` already had that renderer). `TEMPLATE_VERSION`
  `v2.0-d1a-brutal` → `v2.1-g10x-l04`. Wired into `render_prose` after the
  birth-certificate paragraph.
- KN: 47 new ids added to `KNOWN_SECTIONS_KN` (20 → 67). 43 templates in
  `src/laya_prose_kn.py::V72_SECTION_TEMPLATES_KN` + 4 separation branches
  in `_render_judicial_separation_kn` (hma-10/sma-23 had NO Kannada template
  before this lane). `TEMPLATE_VERSION` → `v2.2-kn-g10x-l04-draft-p2.1-pending`.
  All KN templates are DRAFT — NEEDS P2.1 native-speaker verification, same
  as the pre-existing KN templates. Checklist items added for all 47 in
  `_CHECKLIST_ITEMS_KN`.
- Template rules (enforced by the checkers + new tests): each template cites
  ONLY its own section number + Act (never a companion section — e.g. hama-21
  never cites s.22, mwpsc-12 never cites BNSS s.144, bnss-147 never cites
  s.144); no question mark, no amount, no salary-slip / income-proof demand,
  no "your child" (flag B), no "a wife to claim" / "your husband's" (flag E).
  Conditional-only routes (hama-18/19, mwpsc-9, sma-27a) and handoff-only
  routes (the 9 gap ids) say so in the template itself.
- Fact gating (mirrors HMA s.13 / s.13B): contested-dissolution ids
  (sma-27, divorce-act-1869-s10, pmda-1936-s32, dmma-1939-s2) render only
  with `divorce_asked` or a pending proceeding; mutual-consent sma-28 only
  with `divorce_asked` AND `mutual_consent`. Otherwise they render nothing
  and raise the court-escalation failsafe. Nullity ids (hma-11/12, sma-24/25)
  render unconditionally when kept, mirroring hma-9 (Stage 2 verified the ask).
- IDs NOT templated: none. All 47 have EN + KN templates.

## 3. Verifier fixes required by the new templates (in my own files only)

- Flag C (pre-D1A HMA-27 leak) tightened EN + KN: a bare "Section 27" also
  matches SMA s.27 / PWDVA s.27, so the flag now requires the Hindu Marriage
  Act within 40 (EN) / 60 (KN) chars or the HMA abbreviation. The frozen
  addC mutants still fire (verified); sma-27 / pwdva-27 alone no longer
  false-fire.
- Bare-act item-7 patterns for GWA 1890 / RBD 1969 narrowed EN (fixed-width
  lookbehinds blocking "Section 7/9/12/17 of the …" / "Section 13/15 of
  the …") and KN (negative lookaheads blocking "… ರ ಸೆಕ್ಷನ್ 7/9/12/17" /
  "13/15"). Bare citations in the custody / birth-certificate renderers
  still fire item 7 (verified).
- `SECTION_PATTERNS` / `SECTION_PATTERNS_KN` extended with one pattern per
  new cited section (section number + its own Act; sma-27 uses a `(?!A)`
  lookahead so 27A maps to sma-27a, KN likewise with `27ಎ`).

## 4. Kannada coverage

47/47 new ids have Kannada templates (faithful translations of the verified
English templates). KN render check per id: status ok, draft banner present,
`p2_1_verified` False, no "?", >50 Kannada chars, own section number cited,
0 Fp hits, 0 quality flags, readability avg ≤ 22 words/sentence (with all 9
escalation kinds + forum note + checklist). KN-specific flags for P2.1:
"ಕೋಪಾರ್ಸೆನರಿ ಆಸ್ತಿ" (coparcenary property, hama-19) is a transliteration;
"sapinda" → "ಸಪಿಂಡ", "mehr" → "ಮೆಹರ್", "instant triple talaq" →
"ತಕ್ಷಣದ ತ್ರಿವಳಿ ತಲಾಖ್". One Devanagari slip in the hma-11 checklist line
was found by a script check and fixed to pure Kannada before committing
(remaining Devanagari chars in the file are only the intentional danda "।"
used by the readability splitter).

## 5. Tests

- NEW `tests/test_graph10x_prose.py` (7 test methods): diff enumerates
  exactly the 47; all 47 in EN + KN known sections; V72 dict covers the 43
  non-separation ids; each id renders clean EN (0 Fp hits, 0 flags, own
  section cited); each id renders clean KN (same + Kannada chars +
  readability); gated divorce ids stay silent without gate facts (EN + KN).
- UPDATED `tests/test_prose_kn_mutants.py` (not frozen): coverage counts
  20 → 67 (`test_67_sections_9_kinds`, `test_module_self_test`
  `sections_rendered` 67). The per-section clean-render test now covers
  all 67 KN sections.
- UPDATED `tests/test_v72_integration.py` (not frozen, coordinator-owned):
  the prose-gate test is re-asserted for the OPEN gate — eligible sma-27 is
  now IN `kept_ids` and `kept_statutory_ids` (was: recorded only). Module
  docstring rule updated. The children test still passes (verified: with
  its facts no new children section is eligible — all conditional /
  needs_fact / inapplicable — so the prose gate is no longer what holds
  them out) and is annotated to that effect.
- FROZEN files untouched: `tests/test_prose_renderer_v2.py`,
  `tests/test_graph_v4.py`, graph v2/v3 JSONs, ground-truth-v2, brutal
  bank, sealed sets (never opened).
- Full suite: `python3 -m unittest discover -s tests -p "test_*.py"` →
  545 tests, 1 failure (see §7). Frozen check:
  `python3 -m tests.test_graph_v4` → PASS (34 sections / 66 nodes /
  99 edges, 0 dangling, 7/7 frozen SHAs intact).

## 6. BLOCKED-ON-LANE-01 (fact keys)

`docs/graph10x_fact_key_registry.json` does not exist in the working copy
yet (Lane 01 in flight), so no key was invented. Keys this lane's templates
would use for precise gating if Lane 01 defines them (NOT blocking — the
templates render from kept_ids, which Stage 2 already verified):
- `nullity_asked` — gate hma-11/12, sma-24/25 prose like hma-13 (currently
  unconditional-when-kept, mirroring hma-9).
- `proceeding_pending_sma` — SMA-specific pending-proceeding fact (the
  divorce gate currently reuses `proceeding_pending_hma` /
  `proceeding_pending` as a proxy).
- `mwpsc_election` — the s.12 election value ('mwpsc' / 'bnss_144') named
  in the mwpsc-12 graph record.
- `child_legally_free`, `cara_registered`, `home_study_done` — jj-adoption-s61
  predicate facts (not prose-gated today).

## 7. Remaining failure / caveats (not mine)

- One suite failure remains, from another lane's in-flight work:
  `test_graph10x_fact_keys.ConsumerCoverageTests.test_every_code_consumed_key_is_in_registry`
  — keys `existing_order_enforcement`, `lump_sum_settlement` consumed by
  pre-existing modules (`laya_lang_pack`, `laya_v7_classifier`,
  `laya_legal_registry`, `laya_v7_student`, `laya_clarifier`,
  `laya_v7_evidence`) but missing from Lane 01's registry. Verified
  independent of this lane: the test scans only `src/laya_v72_*.py`, and
  none of my files contain either key (grep count 0). Lane 01 owns it.
- FROZEN-TEST CAVEAT (coordinator decision needed): `test_prose_renderer_v2.py`
  line 159 has a `__main__`-only `run_validation()` assert
  `len(KNOWN_SECTIONS) == 20`. No unittest test method calls `run_validation`,
  so the frozen file still passes under `unittest discover`, but running the
  file as a script now fails that assert (KNOWN_SECTIONS is 65 by design).
  The file is frozen so this lane could not update it.
- The "TAUTOLOGY: gold provenance…" line in suite stdout is expected output
  from a passing measurement test (`tests/test_v72_measurement.py` asserts
  it appears), not a failure.
- A stale `__pycache__` caused one transient false failure during this lane
  (old bytecode ran against new source); cleared with `find . -name
  "__pycache__" -exec rm -rf {} +`. If the coordinator sees odd stale-assert
  failures, clear `__pycache__` first.

## 8. Files changed (this lane only)

- `src/laya_prose_v2.py` — KNOWN_SECTIONS 20→65, V72 templates + renderer,
  SECTION_PATTERNS, flag-C tightening, bare-act guards, version bump.
- `src/laya_prose_kn.py` — KNOWN_SECTIONS_KN 20→67, KN V72 templates +
  renderers, SECTION_PATTERNS_KN, checklist items, flag-C tightening,
  bare-act guards, self-test counts, version bump.
- `tests/test_graph10x_prose.py` — NEW (7 test methods).
- `tests/test_prose_kn_mutants.py` — counts 20→67 only.
- `tests/test_v72_integration.py` — prose-gate test re-asserted for the open
  gate + docstring rule + children-test annotation.
- `docs/graph10x_swarm_state/lane-04-prose.md` — this file.

## 9. Commits

- `c3c18b2` — "G10X-L04: prose templates for all 47 v4.2 sections (EN + KN),
  verifier guards, tests" (6 files, +1471/−25). Only Lane 04 files were
  staged (`git add <exact paths>`); other lanes' uncommitted changes in the
  working copy were left untouched.
- `G10X-L04: record commit SHA in lane state file` — this SHA line (state
  file only).

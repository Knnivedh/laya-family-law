# Lane 01 — Governing Act & forum; HMA §10 + §13A

Status: **done** (predicates + tests + registry fragment). All routes
**unreviewed — needs human legal review** (see below).

## What I built (new files only)

- `src/laya_v72_governing.py` — pure predicates, Stage 2 contract
  (typed evidence in, disposition out; never reads raw question strings,
  item IDs, dataset names, or GT annotations). Public API:
  - `governing_act_state(facts)` → `"hma" | "sma" | "other" | "unknown" | "conflicting"`
  - `governing_act_confirmed(facts)` — confirmation flag OR a supported
    marriage record naming the same Act; an Act value alone never counts.
  - `unknown_prerequisites(facts)` / `governing_gate(facts, requires=...)` —
    typed unknown state; a negative/uncertain/contradicted prerequisite
    blocks a positive (`eligible`) disposition. Location blocks only when
    explicitly required (`requires=("location",)`), so a non-forum gate is
    not re-blocked by an unchecked location.
  - `sma_statement_blocks_hma_prompt`, `hma_confirmation_prompt_needed`,
    `confirmation_prompt_for` — explicit SMA statement NEVER leads to an
    HMA confirmation prompt.
  - `hma_forum` (HMA §19), `sma_forum` (SMA §31), `family_court_applies`
    (FCA §§3, 7, 8), `resolve_forum` — territorial link + location
    evidence + Family Court established/denied/unknown branching.
  - `judicial_separation_disposition(facts, issues=None)` — HMA §10 /
    SMA §23; eligible only on affirmative request + separation-only +
    confirmed Act; grounds are a reason code (`grounds_conditional` when
    unstated, never assumed).
  - `alternate_relief_13a_disposition(facts)` — HMA §13A; **never
    `eligible`** (court's discretion); conditional only inside a pending /
    asked HMA divorce proceeding; inapplicable for separation-only cases.
- `tests/test_v72_governing.py` — **67 tests, all passing on this VM**
  (`python3 -m unittest tests.test_v72_governing -v`, CPU only, no torch).
  Covers every predicate incl. unknown-state, SMA-never→HMA, forum,
  §10 affirmative-request, and §13A separation cases.
- `docs/v72_swarm_state/routes-lane-01.json` — 7 route entries
  (hma-10, sma-23, hma-13a, hma-19-forum, sma-31-forum, fca-3-7-8,
  governing-act-gate), each with provision, official source, effective
  period, jurisdiction, factual prerequisites, exclusions, forum rule,
  review status.

## What already existed at 91769ce (audit — not duplicated)

| Item | Pointer | Status in this lane |
|---|---|---|
| §10 Stage 2 disposition (eligible on `judicial_separation_act` + `judicial_separation_only` + requested issue) | `src/laya_v7_graph.py:565-568`, `JUDICIAL_SEPARATION_SECTIONS` / `SECTION_FORUM_AUTHORITY` (`laya_v7_graph.py:57-58,70-71`), `court_for_v7` (`:183-191`) | Already done; new module adds the confirmation gate, unknown/conflict states, SMA guard, §19 forum predicate, grounds-conditional codes. Existing Stage 2 behaviour intentionally NOT changed by this lane. |
| §10 prose template | `src/laya_prose_v2.py:263-266`, `KNOWN_SECTIONS` incl. hma-10/sma-23 | Already done. |
| §10 runtime + chat wiring, SMA detection, conflict review | `src/laya_runtime.py:633-661`, `src/laya_chat_api.py:295-302` (`_declared_marriage_acts`, `hma_applicable=False` on SMA, `conflicting_governing_marriage_law`) | Already done (SMA-never-HMA prompt already holds in HTTP intake); new module mirrors it as a pure Stage 2 predicate. |
| §10 tests | `tests/test_hma_judicial_separation.py`, `tests/test_laya_chat.py:97-142`, `tests/test_v7_rules.py:152,354` | Already done; my tests are additive only. |
| FCA §7(1) Family Court mapping; FCA §7(2)(a) BNSS note | `src/laya_v7_graph.py:32-55,62`, `src/laya_prose_kn.py:87` | Already done; new module adds the §3 establishment branching + unchecked-location gate. |
| Graph v4 nodes for hma-10 / sma-23 / hma-13a | — (none found; graph v4 has 66 nodes, no separation node) | **Missing** — graph record to add at integration (below). |
| HMA §13A anywhere | — (only roadmap + `docs/statutory-gaps-government-sources.md` mentions) | **Missing** — entirely new route. |
| HMA §19 / SMA §31 territorial criteria | — (only cited as authority strings) | **Missing** — new forum predicates. |

## Per-item status

| Item | Status |
|---|---|
| Typed unknown state (missing record, conflicting dates, unconfirmed law, unchecked location) | done |
| SMA statement never → HMA confirmation prompt | done (predicate + tests; HTTP intake already did this — see audit) |
| Forum rules HMA §19 / SMA §31 / FCA §§3, 7, 8 | done (predicates; **blocked-on-human-legal-review** for release — operative text not re-read) |
| HMA §10 affirmative request + Act confirmation + grounds-conditional | done |
| HMA §13A alternate relief, separate from §10 | done (conditional-only, never eligible) |
| Route registry fragment | done (7 entries, all unreviewed) |
| Graph v4.2 records, Stage 2 wiring, prose for hma-13a | **blocked-on-coordinator** (integration spec below; this lane owns no existing file) |
| Any GPU / training work | none needed; not applicable |

## Honesty notes

- **No operative statutory text was verified in this lane.** The roadmap
  cites India Code PDFs for HMA/SMA/FCA; I did not read the operative
  text, so every route is marked `"unreviewed — needs human legal review"`.
  In particular the §19/§31 territorial-link set (marriage / residence /
  last resided together) and the §13A 1976-amendment effective period are
  the roadmap's framing and must be checked by a human legal reviewer
  before any route is marked reviewed or released.
- The fee3c23 commit claims 227/230 Brutal / 418/498 grouped_dev are
  **UNVERIFIED** — not repeated here as verified. No scores are claimed
  in this lane; the only measured result is 67/67 unit tests passing.
- No frozen files touched; no sealed test-bank text opened; no GitHub push.

## EXACT integration spec for the coordinator

### 1. Wire the module into Stage 2 (`src/laya_v7_graph.py`, coordinator's file)

In `evaluate_stage2_v7`, replace the §10 block (lines ~565-568) with a call
to the new predicates, keeping the existing kept-id behaviour for the
already-covered cases:

```python
from .laya_v72_governing import (
    alternate_relief_13a_disposition,
    governing_gate,
    judicial_separation_disposition,
)
# --- 2. Matrimonial slice: judicial separation (Lane 01) ---
# Gate first: an unknown/conflicting governing Act must never yield a
# positive disposition. Only call the disposition when the gate passes
# for the governing prerequisites; the disposition itself still returns
# needs_fact/conditional for the remaining unknowns.
sep_disp = judicial_separation_disposition(facts, issues)
if sep_disp.status == "eligible":
    _add_disp(sep_disp.section_id, "eligible", sep_disp.reason_codes[0],
              forum=sep_disp.forum, forum_authority=sep_disp.forum_authority)
elif sep_disp.status in ("conditional", "needs_fact"):
    _add_disp(sep_disp.section_id, sep_disp.status, sep_disp.reason_codes[0],
              missing=sep_disp.missing_facts)
# NOTE: _add_disp currently sets forum/authority only when status ==
# "eligible" and takes a single reason string; pass reason_codes[0] and
# keep the extra codes (grounds_conditional / forum_conditional_...) in
# the disposition dict for prose. Do NOT add the "judicial-separation"
# placeholder section_id to kept_ids — it is not emittable.
```

- `judicial_separation_disposition` accepts the existing facts dict
  (it reads `judicial_separation_act`, `judicial_separation_requested`,
  `judicial_separation_only`, `divorce_asked`, `governing_act`,
  `governing_act_confirmed`, `marriage_record_present`,
  `marriage_record_act`, `governing_act_conflict`, `separation_grounds_stated`,
  plus forum facts) and the `issues` argument in Stage 2's existing
  shapes (dict of `IssueEvidence`/bool/dict, set/list of names).
  Back-compat: when the old facts (`judicial_separation_act` + issue
  `judicial_separation` requested + `judicial_separation_only`) are present
  but no `governing_act_confirmed` / record exists, the new disposition is
  **conditional, not eligible** — this is a deliberate tightening per the
  roadmap ("confirmation of the governing Act"). The coordinator must
  decide whether to (a) accept the tightening (recommended: it matches the
  roadmap release slice), or (b) treat a supported `judicial_separation_act`
  value as confirmation for legacy cases. If (b), set
  `facts["governing_act_confirmed"] = True` in the bridge when
  `judicial_separation_act` is supported — do NOT change the predicate.
  Existing tests to re-run after wiring:
  `tests/test_hma_judicial_separation.py` (expect: the default-runtime
  test still keeps legacy coverage; the HMA/SMA eligible tests may go
  conditional until the bridge supplies confirmation — flag, don't silently
  weaken the predicate), `tests/test_laya_chat.py`,
  `tests/test_v7_rules.py`, plus the frozen SHA checks.
- §13A: call `alternate_relief_13a_disposition(facts)` in the matrimonial
  slice. **Do NOT promote it to kept_ids yet**: there is no graph node,
  no EN/KN prose template, and no `SECTION_FORUM_AUTHORITY` entry for
  `hma-13a`. Record it as `conditional` in `dispositions` /
  `candidates_before_gate` only (same pattern as the v4.1 bnss-144-3 /
  bnss-146 conditional-only block in `laya_v7_graph.py`), until prose +
  graph records exist. New fact keys the extractor/bridge must supply:
  `alternate_relief_requested` (supported/denied/unknown).
- New fact keys the extractor/bridge must supply for full §10/forum
  coverage (all optional; absent == unknown, never coerced):
  `governing_act`, `governing_act_confirmed`, `governing_act_conflict`,
  `marriage_record_present`, `marriage_record_act`, `dates_conflicting`,
  `location_checked`, `location_sufficient`, `forum_place_marriage`,
  `forum_place_residence`, `forum_place_last_resided`,
  `family_court_established`, `judicial_separation_requested`,
  `separation_grounds_stated`, `alternate_relief_requested`.
  The HTTP intake (`src/laya_chat_api.py`) should additionally call
  `sma_statement_blocks_hma_prompt` / `hma_confirmation_prompt_needed`
  before inserting `HMA_QUESTION` — today it already achieves the same
  outcome via `hma_applicable=False` on SMA, so this is a hardening step,
  not a behaviour change.
- Forum: `resolve_forum(section_id, facts)` returns a
  `ForumDetermination` (not a `RemedyDisposition`, never a kept id).
  For `hma-10`/`sma-23` the existing `SECTION_FORUM_AUTHORITY` forum
  string ("Family Court or District Court (confirm local jurisdiction)")
  already matches the conditional case; the new predicate refines it to a
  settled "Family Court" / "District Court" when establishment is known.

### 2. Graph records to add for v4.2 (coordinator's graph edit)

Graph v4.1 has no separation nodes. Add, at minimum:

- Node `matrimonial:judicial-separation-choice` (choice): affirmative
  separation request vs divorce vs neither; `section_ids: ["hma-10",
  "sma-23"]`; next: `stage2:hma-10-leaf` / `stage2:sma-23-leaf` /
  clarify.
- Leaf `stage2:hma-10-leaf`, `section_set: ["hma-10"]` — "Judicial
  separation under HMA s.10: affirmative request, governing Act confirmed
  as HMA, grounds conditional; forum HMA s.19 / FCA ss.7-8."
- Leaf `stage2:sma-23-leaf`, `section_set: ["sma-23"]` — same under SMA
  s.23 / s.31.
- Leaf `stage2:hma-13a-leaf`, `section_set: ["hma-13a"]` — conditional
  only: "Alternate relief under HMA s.13A inside a divorce proceeding;
  court discretion; never a standalone route; separate from s.10."
  (Add only after a prose template exists; until then keep §13A
  conditional-only in Stage 2 dispositions, not in kept ids.)
- Add `"hma-10"`, `"sma-23"` to the graph's matrimonial section sets where
  the divorce gate currently lists only hma-13/13b, and record the
  governing-Act gate (`governing_gate`) as the pre-gate for the
  matrimonial lane.

### 3. Verification after integration (coordinator)

- `python3 -m unittest tests.test_v72_governing tests.test_hma_judicial_separation tests.test_laya_chat tests.test_v7_rules` — all green.
- Frozen SHA checks (`tests/test_graph_v4.py`, `tests/test_prose_renderer_v2.py`) untouched and passing.
- Rule-based backtests (frozen-500 / Kaanoon / 16-Q / Brutal) re-run on CPU;
  report per-slice acceptance; expect no change to the frozen-500 / 16-Q
  numbers from the §10 tightening unless the bridge supplies confirmation
  (see 1(b) above) — report whichever outcome, don't tune the predicate
  to preserve a number.
- Human legal review of all 7 routes in `routes-lane-01.json` before any
  route's `review_status` leaves `"unreviewed — needs human legal review"`.

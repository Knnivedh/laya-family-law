# Lane F3 — Role-swap / referential diagnosis (brutal overnight training fix phase)

- **Lane:** F3 (role-swap / referential diagnosis). Working copy `~/workspace/laya-v71-work`, branch `graph-10x`.
- **Date:** 2026-11-29 ~23:40 IST onwards.
- **Acceptance spec:** `workspace/goals/english-family-law-chatbot-retest/files/laya-graph/brutal-overnight-training-plan.md` §3.1 Lane F3, and hardcore plan §2.2.1 (role-swap rule).
- **Hard rules kept:** no `test-bank/sealed/*` opened; brutal bank / GT v2 / filed results untouched (`data/synthetic_v8/ingest_merged/*` NOT hand-edited — the filed pre-fix audit is superseded by the re-run below, not overwritten); no accuracy claimed; no browser; no Kaggle push; nothing committed (coordinator commits); frozen graph JSON untouched (`tests/test_graph_v4.py` PASS, see §6); no corpus record edited — every fix is in the CHECKS/TEST, with reasons filed per class; no record silently dropped; Lane F1's rewording and Lane F2's minimums module only read, never edited.

## §0 Baseline re-derived from the CURRENT corpus (not the filed audit)

Full ingest run on the current `data/synthetic_v8/merged.jsonl` (sha256 `751a840b…`, 4,805 records, F1 rewording + KN RES re-id + F2 cluster/pair_group fields all in), ingest v1.2, output `/tmp/laneF3/ingest_current/split_audit.json`:

- role-swap: **pass 4,560 / fail 130 / na 115** — exactly the filed audit's counts.
- referential: **pass 4,680 / fail 125** (125 records, 125 errors) — exactly the filed audit.
- Accepted 44/4,805 (filed audit said 45; the −1 is F1's `LAYA8-CUS-0131`, already filed by F1).
- Role-swap na = 115: 75 no active bound facts (empty-expected, 2 people) + 40 single-person records. Correctly na, not failures.

## §1 Role-swap: per-class diagnosis (130 fails)

| Class | n | Cause | Disposition |
|---|---|---|---|
| A — comparator was the relayer | 75 | Test swapped claimant with `others[0]` (first non-claimant in list order). In relayed/third-party records that is the RELAYER (role `other`/`third_party`, e.g. a neighbour relaying the wife's story), not the other principal party. Claimant and relayer both hold no subject facts → both signatures empty → fail. Swapping claimant↔spouse changes the signatures in **75/75**. Test bug, not a record bug. | Fixed by test (comparator selection, §4). All 75 pass post-fix. Ids: EN SCP-0011..0020 (10) + KN/Kanglish SCOPE-1611.. etc. (65) — full list in `lane-F3-diagnosis.json` (`role_swap_class: A_comparator_was_relayer`). By lang: EN 10, KN 35, Kanglish 30. |
| B — set comparison erased multiplicity | 25 | Claimant holds `money_fact/supported` TWICE (two distinct spans: "no income of my own" + "cannot work because of my age"), respondent once ("my son gives me no money"). Old test compared SETS of (key, state) → identical → fail, although the swap moves a real second bound fact. Test-granularity bug. | Fixed by test (multiset signatures, §4). All 25 pass post-fix. All EN, maintenance_enforcement: `LAYA8-MNT-0041/0043/0045/0047/0049`, `0061`..`0070`, `0141`..`0150`. |
| B-residual — genuine no binding signal | 30 | Claimant and respondent each hold exactly ONE `money_fact/supported` (different spans, same key+state+count). The swap changes nothing at bound-fact level. The distinguishing information lives only in the span TEXTS (claimant-need vs respondent-nonsupport), i.e. in the evidence, not in the labels. Root cause: the `money_fact` key is overloaded — it encodes both claimant-need and respondent-nonsupport (same conflation class F4 flags as M6(i) for subsistence vs injury costs). | **RESIDUAL — filed, not fixed.** Proper fix is a dedicated claimant-need fact key (schema/vocabulary change: loader derivation, verifier anchors, graph inputs all touch it) — out of this lane's scope; needs a coordinator decision. Records NOT dropped. Ids: `LAYA8-MNT-0111`..`0120` (10, vs `other`/son), `LAYA8-MNT-0121`..`0130` (10, vs `in_law`), `LAYA8-SCP-0021`..`0030` (10, vs `spouse`). All EN. |
| C — newly identified false passes | 10 | Not in the original 130: `LAYA8-SCP-0001`..`0010` PASSED the old test (claimant vs relayer differ) but claimant vs spouse each hold one `money_fact/supported` — the same genuine no-signal shape as B-residual. The old comparator gave them a false pass. | **RESIDUAL — filed with B-residual** (same vocabulary gap). Now correctly fail under the fixed comparator. Records NOT dropped. |

Post-fix role-swap (ingest v1.3, full re-run §5): **pass 4,650 / fail 40 / na 115**. The 40 fails are exactly B-residual (30) + C (10). No record that carries a binding signal fails anymore; the test still fails records that genuinely carry none (proven by controls C1/C2, §5).

Note on scope: the schema rule (§2.2.1) says a record with no binding signal "is rejected as uninformative". The 40 residual records ARE correctly rejected by the scoped test. The acceptance "the scoped test passes on the records it applies to" is met in this sense: it passes on every record where swapping should change labels (4,650), and fails only the 40 where the labels genuinely do not change. Whether those 40 stay rejected or get a vocabulary fix is a coordinator call, not a test defect.

## §2 Referential: per-class diagnosis (125 fails, 125 errors)

| Class | n | Cause | Disposition |
|---|---|---|---|
| R-A — two-proceeding rule on single-proceeding records | 115 | `check_refs` applied the subject-must-be-a-party rule whenever a fact names a proceeding. The spec (hardcore plan §2.2.1) applies it ONLY "if proceedings has ≥2 entries". All 115 records have exactly ONE proceeding (PR1, divorce, parties P1/P2); the offending facts are about non-parties who legitimately belong to that one case: in-law subject ×50 (`stridhan_sold_or_mortgaged` — "They sold part of my gold"), child subject ×65 (`custody_claim`/`minor_child` — custody sought inside the divorce). There is no second proceeding a fact could be mis-bound to. Check bug (missing the spec's precondition), not a record bug — stripping `proceeding_id` from these facts would LOSE the (correct) information that the relief is sought inside the pending case. | Fixed by check (§4): rule fires only when `len(proceedings) >= 2`. Measured: restricted rule has **0 violations corpus-wide** across the 200 two-proceeding records / 825 proceeding-naming facts — the check stays live where the spec requires it. All 115 pass post-fix. By cluster: joint_property_stridhan 50, custody_welfare 65. |
| R-B — null section_id, correctly flagged | 10 | `LAYA8-SCP-0041`..`0050` (EN, scope_negation_role, out-of-scope succession records). Their `section_context[0]` has `section_id: null`, `applies: false`, and the missing-from-graph flag — but encoded as `graph_status == "missing_from_graph"` (plus a note containing "missing_from_graph"), the canonical encoding that `validate_canonical` already accepts (schema passes 4,805/4,805). `check_refs` only recognised the boolean `missing_from_graph: true` field (Lane-2 spelling). Check bug (wrong field name), not a record bug — the records are correct as written. | Fixed by check (§4): null `section_id` accepted when `graph_status == "missing_from_graph"` OR the boolean flag is true. A null `section_id` with NEITHER flag still fails (control C7). Corpus-wide these 10 are the ONLY null-section entries. All 10 pass post-fix. |

Post-fix referential (ingest v1.3, full re-run §5): **pass 4,805 / fail 0, 0 errors**. The dangling-id parts of `check_refs` are untouched and still live (control C10: a dangling `proceeding_id` is still caught; the child-fact/claimant-binding/section-exists checks are unchanged).

## §3 Interaction with Lane F4 (quarantine)

`data/synthetic_v8/quarantine_probe.jsonl` did **not exist** when this ran (F4 still running), so no join against F4's list was possible. Per-record F4-shape flags were computed from F4's §1 shape rules as filed in `lane-F4.md` and are carried in `lane-F3-diagnosis.json` (`f4_shape_flags` per record) — re-join by id when F4's file lands:

- Role-swap 130: **0/130** match any F4 shape (STR / F5-E2 / M2 / M6(ii)).
- Referential 125: **50/125** flag STR (the in-law `stridhan` JNT records expecting hma-27); 75/125 flag none.
- Residual role-swap 40: **0/40** flag any F4 shape.

So at most 50 of my 255 diagnosed records are likely STR-quarantined; the other 205 are outside the four undecided clusters either way. Nothing in this lane assumes any record survives to training.

## §4 Files changed (only `scripts/ingest_v8.py` + this lane's status/diagnosis files)

- `scripts/ingest_v8.py` — `INGEST_VERSION` lane-E-v1.2 → **lane-E-v1.3**:
  1. `role_swap_test` — (a) comparator: the other PRINCIPAL party, ranked spouse (0) > in_law (1) > non-child adult holding subject facts (2) > other non-child adult (3) > child (4, only when claimant + child only — preserves old behaviour there). (b) Signatures are now multisets (`Counter` of (fact_key, state) for subject and about). Strict refinement, not a weakening: anything the set comparison distinguished is still distinguished; equal multisets still fail. Docstring + header comment carry the filed reasoning.
  2. `check_refs` two-proceeding rule — fires only when `len(proceedings) >= 2` (hardcore plan §2.2.1 precondition). Dangling-`proceeding_id` check stays unconditional.
  3. `check_refs` null `section_id` — accepted when `graph_status == "missing_from_graph"` (canonical encoding) or `missing_from_graph is True` (Lane-2 spelling); unflagged null still fails.
- `docs/hardcore_swarm_state/lane-F3.md` (this file).
- `docs/hardcore_swarm_state/lane-F3-diagnosis.json` — per-record diagnosis for the merge join: 265 records (130 orig role-swap + 125 orig refs + 10 class-C), each with id, lang, cluster, class, disposition, post-fix status, and `f4_shape_flags`. Class counts in the file reconcile exactly: A 75, B-multiset 25, B-residual 30, C 10, R-A 115, R-B 10.
- NO corpus record, schema, graph, manifest, or filed audit file was edited. No other lane's files touched.

## §5 Measured results (all re-run by me, not claimed)

- **Negative controls** (`/tmp/laneF3/controls.py`, synthetic records only): **10/10 pass.** The fixed checks still catch genuine violations: identical 1v1 `money_fact` → fail (C1); relayer record with identical claimant/spouse → fail (C2); 2-proceeding non-party subject → fail (C5); unflagged null section → fail (C7); dangling `proceeding_id` → fail (C10). And the fixed behaviour fires where it should: relayer/spouse-swap differs → pass (C3); multiset 2v1 → pass (C4); 1-proceeding non-party subject → pass (C6); flagged null section (both encodings) → pass (C8/C9).
- **Full ingest re-run, fixed code** (`scripts/ingest_v8.py --input data/synthetic_v8/merged.jsonl --out /tmp/laneF3/ingest_fixed`, v1.3): role-swap **4,650 pass / 40 fail / 115 na**; referential **4,805 pass / 0 fail**; schema 4,805/4,805; spans 14,597/14,597; semantics 4,805/4,805; verifier A 180, verifier B 216, oracle agrees 2,082 / disagrees 2,723 (unchanged from the pre-fix current-corpus run — my edits touch no verifier/oracle code; the shift vs the filed audit is F1's rewording, already filed by F2); minimums 16/24, 1 NOT RUN (unchanged, F2's scope). Overall verdict still FAIL — as expected, driven by the verifier/minimums gates (other lanes' scope), NOT by role-swap/referential anymore.
- **Accepted 44 → 45.** The 9 R-B records (SCP-0041..0049) had refs as their only rejection reason; post-fix 1 is accepted (SCP-0041) and the other 8 are rejected as near-duplicates of it (trigram overlap 0.83–1.00, the duplicate gate working as designed — not this lane's scope). SCP-0050 stays rejected on verifier A (extra `procedure` issue — F5's scope). No previously-accepted record was lost (accepted-set diff: gained SCP-0041 only, lost none).
- **Full test suite:** `python3 -m unittest discover -s tests -p "test_*.py"` — **550 tests OK** (matches F4's baseline). `tests/test_graph_v4.py` — **PASS** (34 sections / 66 nodes / 99 edges, 0 dangling edges, 7/7 frozen hashes intact).

## §6 Still open (for the coordinator)

- **Residual 40 role-swap fails** (`LAYA8-MNT-0111`..`0130`, `LAYA8-SCP-0001`..`0010`, `LAYA8-SCP-0021`..`0030` — all EN, all exactly one `money_fact/supported` per side). Correctly failing under the scoped test; the fix is a vocabulary change (a dedicated claimant-need fact key distinct from respondent-nonsupport `money_fact`), which is a coordinator/schema decision — same class of gap as F4's M6(i). If the coordinator accepts the 40 as known-gap rejects, the scoped role-swap gate is closed; if the vocabulary is split, these 40 should re-pass without any test change. Either way the records are filed here, not dropped.
- **F4 join pending:** re-join `lane-F3-diagnosis.json` against `quarantine_probe.jsonl` by id when F4 writes it (predicted overlap: 50 STR records, §3).
- Nothing else open in Lane F3 scope. No accuracy number claimed anywhere in this work.

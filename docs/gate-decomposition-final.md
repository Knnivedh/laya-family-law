# Gate Decomposition — Frozen `16q` and `brutal` Suites (Task 6)

Date: 2026-11-30. Sources: `results/chat_backtest_task_final_evidence.json`,
`results/chat_backtest_task_final_auto.clean.json`,
`results/chat_trace_task_final_evidence.json`, `results/chat_trace_task_final_auto.json`
(git_head `2aecaab0`). Frozen gold is `v2`-era labels; runtime graph is `v4.4`.
Drift rationale: `docs/label-drift-root-cause.md`. Legal-review path:
`docs/dev-cases-180-protocol.md`.

## 1. Brutal language split (n=230)

Split uses the trace `detected_lang` field (the frozen `lang` tag says `en` for all
230 rows — 16 of them are mis-tagged).

| Slice | n | ids | stop_stage breakdown (evidence / auto) |
|---|---|---|---|
| EN-detected | 214 | B-001..B-202, B-219..B-230 | evidence: ok 95, routing_gated_out 84, chat_held_back 35 — auto: identical (ok 95, gated 84, held 35) |
| KN-detected | 16 | B-203, B-204, B-205, B-206, B-207, B-208, B-209, B-210, B-211, B-212, B-213, B-214, B-215, B-216, B-217, B-218 | evidence: extraction_missing 15, ok 1 — auto: extraction_missing 3, ok 13 |

All 84 routing_gated_out misses live in the EN slice; all evidence-mode
extraction_missing misses live in the KN slice (auto extractor recovers 12 of 15).
`16q` is 16/16 EN.

## 2. Miss classification by stop_stage / category

### Evidence mode

| Suite (slice) | n | ok | extraction_missing | routing_gated_out — pwdva-20 s.12 | — pwdva-18 protection-ask | — bnss-144 double-recovery | — bns-316 demand_made | held (HMA applicability clarification) | extra_prediction |
|---|---|---|---|---|---|---|---|---|---|
| 16q (EN) | 16 | 7 | 0 | 7 | 1 | 0 | 2 | 0 | 0 |
| brutal EN | 214 | 95 | 0 | 69 | 8 | 5 | 3 | 35 | 0 |
| brutal KN | 16 | 1 | 15 | 0 | 0 | 0 | 0 | 0 | 0 |
| brutal total | 230 | 96 | 15 | 69 | 8 | 5 | 3 | 35 | 0 |

Gate-miss cases (unique): 16q `cases_with_any_gate_miss=9`,
`cases_with_only_gate_misses_and_no_extra=6`; brutal `84` / `74`
(a case can carry several gated sections; H10 carries pwdva-20 + bns-316).
Reason codes observed: `pwdva_s20_gated_no_dv_or_s12_signal` (69),
`pwdva_18_gated_no_protection_ask` (8), `double_recovery_guard_claimant_unknown` (5),
`v44_bns316_no_demand_made` (3); 16q: 7 / 1 / 0 / 2.
Held cases are `chat_held_back` with `questions=hma_applicable` (HMA applicability
clarification), not gate misses.

### Auto mode

Identical gate picture: 16q 7/1/0/2 (9 any-gate, 6 only-gate);
brutal EN 69/8/5/3 (84 any-gate, 74 only-gate), held 35; brutal KN
extraction_missing 3, ok 13. Auto also has 2 `routing_gated_out` +
extra_prediction in `validation` kn_roman, and 1 pwdva-18 gate miss in
`validation` — outside the frozen suites, noted for completeness.

## 3. Stale labels vs real defects (frozen v2 gold vs current v4.4 gates)

Per `docs/label-drift-root-cause.md`, the four v4.3/v4.4 gates
(`pwdva-20` DV/s.12 signal gate `src/laya_v7_graph.py:1024`, `pwdva-18`
protection-ask gate `:1401`, `bnss-144` double-recovery guard,
`bns-316` `demand_made` v4.4 check) were added deliberately and are applied
correctly by the current graph; the frozen Brutal/16q gold was adjudicated
under pre-v4.3 rules.

| Classification | 16q (evidence & auto) | brutal EN (evidence & auto) | brutal KN (evidence / auto) |
|---|---|---|---|
| STALE LABEL — deliberate v4.3/v4.4 statutory gate vs frozen v2 gold | 9 cases (7 pwdva-20, 1 pwdva-18, 2 bns-316; 6 only-gate-no-extra) | 84 cases (69 pwdva-20, 8 pwdva-18, 5 bnss-144, 3 bns-316; 74 only-gate-no-extra) | 0 / 0 |
| REAL defect — extraction_missing (no Stage-1 candidate) | 0 | 0 | 15 / 3 |
| REAL defect — extra_prediction | 0 | 0 | 0 |
| Held pending HMA clarification (by design, not a defect) | 0 | 35 | 0 |

Net: **all 9 (16q) and all 84 (brutal) gate misses are stale-label deltas, not
extractor or routing defects.** The only real defects in the frozen suites are
the KN-slice extraction misses (15 evidence / 3 auto). No gate miss was found
that is a genuine v4.4 routing bug.

## 4. Turn-1 vs Turn-2 (`hma_true`) accuracy per suite, both modes

Turn-1 = exact provision set (chat exact_with_answer); Turn-2 = among
`answerable_questions`, delivered after HMA confirmation.

| Suite | Mode | n | Turn-1 core_exact | Turn-1 exact set | T2 answerable | T2 turn1_delivered | T2 turn2_delivered (exact_with_answer) | T2 hma_confirmation |
|---|---|---|---|---|---|---|---|---|
| validation | evidence | 500 | 301 | 264 | 367 | 134 | 172 | 40 |
| validation | auto | 500 | 414 | 344 | 367 | 223 | 283 | 78 |
| kaanoon | evidence | 28 | 24 | 15 | 19 | 6 | 16 | 12 |
| kaanoon | auto | 28 | 24 | 15 | 19 | 6 | 16 | 12 |
| 16q | evidence | 16 | 7 | 7 | 15 | 6 | 6 | 2 |
| 16q | auto | 16 | 7 | 7 | 15 | 6 | 6 | 2 |
| brutal | evidence | 230 | 131 | 96 | 212 | 78 | 113 | 45 |
| brutal | auto | 230 | 143 | 108 | 212 | 90 | 125 | 46 |

Turn-2 lifts brutal delivered from 78 -> 113 (evidence) and 90 -> 125 (auto);
the residual gap vs frozen gold is exactly the stale-label gate set in section 3.

## 5. Statutory-gate handling — explicit statement

**No statutory gate may be silently reverted.** The `pwdva-20` s.12 gate
(and the sibling `pwdva-18`, `bnss-144` double-recovery, `bns-316`
demand_made gates) were deliberate v4.3/v4.4 legal tightenings; changing them
without legal sign-off would violate correctness. The `pwdva-20` s.12 gate
question — *is PWDVA s.20 monetary relief available without a fresh DV / s.12
signal?* — must go to **human legal review via
`docs/dev-cases-180-protocol.md`** (dev-180 set: two independent annotators +
reviewer-resolved gold in `data/dev180/dev180.jsonl`, graph-oracle comparison,
India Code verification), not to a code revert.

Candidate question ids that would flip if a lawyer adjudicates the
`pwdva-20` s.12 gate in favour of the frozen v2 label:

- `16q` (7): H1, H6, H8, H9, H10, H11, H14
- `brutal` (69): B-001, B-003, B-004, B-007, B-009, B-010, B-017, B-018, B-021,
  B-023, B-027, B-031, B-032, B-033, B-034, B-035, B-036, B-038, B-039, B-040,
  B-041, B-042, B-043, B-044, B-045, B-048, B-049, B-050, B-051, B-054, B-055,
  B-057, B-059, B-061, B-062, B-066, B-067, B-070, B-073, B-080, B-083, B-086,
  B-089, B-109, B-118, B-124, B-127, B-131, B-132, B-133, B-134, B-135, B-137,
  B-138, B-139, B-140, B-157, B-158, B-161, B-163, B-166, B-167, B-169, B-197,
  B-199, B-221, B-223, B-225, B-227

Related lawyer-adjudication items from `docs/label-drift-root-cause.md`:
`pwdva-18` explicit-protection-ask question (16q H5; brutal B-006, B-028, B-072,
B-087, B-136, B-142, B-155, B-159) and the Kaanoon KAN-E02/E03/E28/E05/E08 set.

# Graph 10x Swarm — Status Tracker

Branch: `graph-10x` (from 32f4ffa). Remote head at start: 91769ce. Nothing pushed.

| Lane | Name | Status | Commit | Tests | Notes |
|------|------|--------|--------|-------|-------|
| 01 | FACT-KEYS | DONE | 065f6fd | 492 run, 2 fail (not Lane 01's — other lanes' in-flight edits; proven by stash) | 179 keys in registry (62 verified / 117 unverified); KNOWN_FACT_KEYS 40→199; 10 new tests OK; no extractor emission yet |
| 02 | DEAD-KEYS + WIRING | DONE | 66a308b | 545 OK; frozen 7/7 PASS | All 8 dead keys wired (recall-path gap closed + 3 bridge semantic bugs fixed, incl. stridhan court-escalation suppression); PC-5 DECIDED (bare v4.1 = graph only; notebook variant = "v4.1-evidence-first"); runtime loading verdict: full declarative execution NOT feasible — cached loaders + kept-vs-graph cross-check instead; fact binding implemented (subject/beneficiary now set + read); baselines unchanged (16-Q 14/16, frozen 258/500, Kaanoon 14/28) |
| 03 | STATUTORY MEANING | DONE | ccf5648 + ad21d77 | 545 OK; frozen 7/7 PASS | 83/83 sections with meaning objects + conditions in v4.2 JSON (counts unchanged 83/121/157); 50 text-verified (mirror — NOT direct India Code, fetch failed), 13 partial, 4 unverified, 16 n/a; HMA s.10 now complete; HMA has NO ss.36–38 (ends s.29 — equivalents ss.24/25/26); top gap: HMA s.27 vs Stridhan (text covers jointly-owned property only); 4 sections with no text at all (BNS s.316, MWPSC s.12, PMDA s.34, FMA s.18); BNSS s.147 title corrected (coercive recovery = s.144(3)); builder fixed to carry over meaning/conditions on regeneration |
| 04 | PROSE | DONE | c3c18b2 + abbf80b | 545 run, 1 fail (Lane 01 registry gap — coordinator merge item) | 47/47 templates EN + KN (0 untemplated); KNOWN_SECTIONS 20→65, KN 20→67; 9 India-Code-verified, 29 UNREVIEWED, 9 gap/handoff-only; frozen 7/7 PASS |
| 05 | REVIEW PACK | DONE | e5232b5 | 462 OK | 71/71 routes; 43 verified heading+ (4 operative, 2 partial), 28 unverified; all UNREVIEWED; MD+JSON pack + state file |
| 06 | MEASUREMENT | DONE | 6bd2e04 + 1045a3e | oracle 20/20 OK; full 488/492 (4 fail = other lanes' in-flight edits); frozen 7/7 PASS | Grouped split v2: 7,470 train / 530 dev, 0 shared families; new dev 303/530 (57.2%) vs frozen 258/500 — composition, not leakage; oracle A2 built (16-Q GG 9/16, PP 14/16; Brutal PP 215/230; Brutal GG blocked — no gold inputs); Kaanoon 14/28 = agreement, not correctness |
| 07 | DATES + SAFETY | DONE | 9e69538 | 545 OK; frozen 7/7 PASS | assess_dates wired (guarded, dormant — extractor emits no date keys yet; all 9 in Lane 01 registry); §531 conflation FIXED (BNSS s.531 vs BNS s.358 split); double-recovery guard FAILS on bare fact → fixed as disclosure-without-gating (gating would regress 215→~208); B-189 guidance wrong, fixed in code (esc_kinds 152→153); B-148 GT wrong → GT-ERRATUM-CANDIDATE; baselines unchanged (16-Q 14/16, Brutal 215/230). Note: Lane 07's laya_v7_graph.py edits were swept into Lane 02's commit 66a308b (shared-copy attribution quirk, no action needed) |
| INT | Integration | DONE | (see log) | 545 OK; frozen 7/7 PASS | All 7 lanes merged; backtests at HEAD: frozen 258/500, grouped dev 307/498, grouped-v2 303/530, Kaanoon 14/28, 16-Q 14/16, Brutal 215/230 (esc_kinds 152→153, B-189); registry 179→181; report docs/graph10x_integration_report.md; nothing pushed |

## Baselines at 32f4ffa (must not regress)

- Unit suite: 462 OK; frozen check 7/7 SHAs; frozen-500 258/500; grouped_dev 307/498; Kaanoon-28 14/28; 16-Q 14/16; Brutal-230 rule-based 215/230.

## Open cross-lane items for the coordinator merge

- Lane 01 registry gap: keys `existing_order_enforcement`, `lump_sum_settlement` are consumed in `src/laya_v72_*.py` but missing from Lane 01's registry — Lane 01's own test fails on them. Fix at merge: add the 2 keys to the registry (Lane 01) or adjust the test.
- Frozen-test caveat: `tests/test_prose_renderer_v2.py:159` `run_validation()` asserts `len(KNOWN_SECTIONS) == 20` in `__main__`-only mode. Discovery passes (assert not called); script-mode now fails by design (KNOWN_SECTIONS is 65). File is frozen — coordinator decision: leave untouched, document as stale-by-design.
- Lane 04's BLOCKED-ON-LANE-01 note was written before Lane 01 committed the registry (it exists now at `docs/graph10x_fact_key_registry.json`). Gating keys for later: `nullity_asked`, `proceeding_pending_sma`, `mwpsc_election`, `child_legally_free`, `cara_registered`, `home_study_done`.

## Open blockers (carried in)

- ~100+ Stage 1 fact keys missing (Lane 01).
- 8 dead fact keys (Lane 02); PC-5 label collision undecided (Lane 02).
- Graph v4 JSON never loaded at runtime by laya_v7_graph.py (Lane 02).
- Fact binding missing — schema does not track WHOSE fact it is (Lane 02).
- 47 new v7.2 section ids have no prose templates (Lane 04); zero Kannada templates (Lane 04).
- All 71 v7.2 routes unreviewed by a human (Lane 05 builds the pack; review itself is a human step).
- Frozen split leaky (500/500 share block signature with train) (Lane 06); graph-oracle gate A2 not built (Lane 06).
- assess_dates unwired — fact keys do not exist (Lane 07, needs Lane 01); §531 conflation (Lane 07); B-189/B-148 safety-vs-GT mismatches (Lane 07).
- 70% unseen target NOT reached (last measured: frozen 258/500 = 51.6%, Kaanoon 14/28 = 50%, sealed Fresh-20 7/20, Kannada-8 4/8).

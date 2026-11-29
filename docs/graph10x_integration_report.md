# Graph 10x — Integration Report (coordinator)

Branch: `graph-10x` (from local HEAD 32f4ffa, v7.2 integration commit). Remote head at start and end: **91769ce** (re-checked by lanes; did not move). **Nothing pushed to GitHub.** Main untouched.

Final head after integration commit: see git log (12 commits on top of 32f4ffa: 11 lane commits + 1 integration commit).

## 1. What each lane delivered

| Lane | Commit(s) | Delivered |
|------|-----------|-----------|
| 01 FACT-KEYS | 065f6fd | Registry of 179 keys (62 verified / 117 unverified), `KNOWN_FACT_KEYS` 40 → 199, 10 new tests. Coverage mechanically verified: all 175 keys the v7.2 Stage 2 modules consume are in the registry. |
| 02 DEAD-KEYS + WIRING | 66a308b | All 8 dead keys wired via canonical `derive_dead_keys()` (recall-path gap closed + 3 bridge semantic bugs fixed, incl. a real stridhan court-escalation suppression bug). PC-5 DECIDED: bare "v4.1" = graph only; notebook variant = "v4.1-evidence-first". Runtime loading verdict: full declarative execution NOT feasible — cached loaders + kept-vs-graph cross-check instead. Fact binding implemented (subject/beneficiary now set + read). 25 new tests. |
| 03 STATUTORY MEANING | ccf5648, 093d35b, ad21d77 | 83/83 v4.2 sections with `meaning` objects + `conditions` lists (counts unchanged 83/121/157). 50 text-verified (mirror), 13 partial, 4 unverified, 16 n/a. HMA s.10 completed. Correction: HMA has NO ss.36–38 (ends s.29; equivalents ss.24/25/26). Top gap: HMA s.27 vs Stridhan (text covers jointly-owned property only). 4 sections with no text at all (BNS s.316, MWPSC s.12, PMDA s.34, FMA s.18). BNSS s.147 title corrected (coercive recovery = s.144(3)). |
| 04 PROSE | c3c18b2, abbf80b | Templates for all 47 new v7.2 section ids, EN + KN, 0 untemplated. `KNOWN_SECTIONS` 20 → 65, KN 20 → 67. 9 India-Code-verified, 29 UNREVIEWED, 9 gap/handoff-only. Verifier guards fixed (flag C HMA-s.27-only; GWA/RBD bare-act patterns). Prose v2.1-g10x-l04. |
| 05 REVIEW PACK | e5232b5 | Human-legal-review pack for all 71 v7.2 routes (MD + JSON), each with claim, statutory source, evidence, verification status, reviewer questions, blank sign-off. 43 verified at heading level or better (4 operative-verbatim, 2 partial), 28 unverified. **All 71 entries stay UNREVIEWED.** |
| 06 MEASUREMENT | 6bd2e04, 1045a3e | Truly grouped split v2: 7,470 train / 530 dev, 359 families, 0 shared family keys/texts/ids. Graph-oracle gate A2 (`scripts/graph10x_oracle.py`, 20 tests). Kaanoon correctness separated from router agreement (no correctness score derivable without new labels; re-annotation design documented). Baselines recomputed. |
| 07 DATES + SAFETY | 9e69538 | `assess_dates` wired (guarded, dormant — extractor emits no date keys yet). §531 conflation FIXED (BNSS s.531 vs BNS s.358 split). Double-recovery guard fails on bare fact → fixed as disclosure-without-gating (gating would regress 215 → ~208). B-189 guidance wrong, fixed in code. B-148 GT wrong → GT-ERRATUM-CANDIDATE. 21 new tests. |
| INT (coordinator) | (this commit) | Registry gap fix (2 keys added, 179 → 181), verification re-runs, this report. |

## 2. Coordinator verification (run by me on this VM, CPU)

- **Unit suite: 545 tests OK** (baseline 462 at 32f4ffa; +83 new tests, 0 failures).
- **Frozen check: PASS — 34 sections / 66 nodes / 99 edges, 0 dangling, 7/7 frozen SHAs intact.**
- **Graph v4.2 verified in HEAD: 83 sections, all 83 with `meaning`, all 83 with `conditions`; counts 83/121/157 unchanged.**
- Registry: 181 keys after the coordinator fix; `KNOWN_FACT_KEYS` 201 entries / 199 unique — no duplicates.
- No frozen files touched (graph v2/v3, GT v2, brutal bank, sealed sets, `tests/test_graph_v4.py`, `tests/test_prose_renderer_v2.py` — all intact per the frozen check).

## 3. Before / after backtests (evidence mode, CPU, this VM)

| Suite | Before (32f4ffa) | After (HEAD) | Delta / attribution |
|-------|------------------|--------------|---------------------|
| Frozen-500 synthetic | 258/500 (51.6%) | 258/500 (51.6%) | 0 |
| Old grouped dev | 307/498 (61.7%) | 307/498 (61.7%) | 0 |
| Grouped-v2 dev (new) | — (Lane 06: 303/530) | 303/530 (57.2%) | Reproduces Lane 06 exactly |
| Kaanoon-28 | 14/28 (50%) | 14/28 (50%) | 0 |
| 16-Q | 14/16 (F1 0.9808, court 13/16) | 14/16 (F1 0.9808, court 13/16, esc_kinds 10/16, Fb 7, rating 5.6) | 0 |
| Brutal-230 rule-based | 215/230 | 215/230 (F1 0.9651, court 215/230, silent 15, Fb 96, rating 0.0) | exact 0; **esc_kinds_strict 152 → 153 (+1, B-189 fix, Lane 07)** |

Why the aggregates did not move: the frozen-500 expected sections are derived by running Stage 2 on gold labels, so Stage-2-only changes move expected and predicted together (the recall harness itself prints the tautology warning). The honest Stage-2 measure is Lane 06's oracle: 16-Q GG-degraded 9/16, PP-evidence 14/16; Brutal-230 PP-evidence 215/230; Brutal GG blocked (no gold issues/facts/enums in the bank). The independent suites (16-Q, Brutal) use human-annotated GT, so they would show routing changes — they show only the B-189 kinds fix. The graph-10x work deepened meaning, prose, keys, and fixed specific bugs; it did not move aggregate exact-match.

## 4. Coordinator merge fixes

1. **Registry gap (fixed):** keys `existing_order_enforcement` and `lump_sum_settlement` are consumed by `src/laya_v7_graph.py` (post-order enforcement / hma-25 lump-sum routing) but were missing from Lane 01's registry. Lane 01's test scans only `src/laya_v72_*.py`, so it passed after Lane 07 moved those reads out of the v7.2 modules — but the registry was still incomplete. I added both entries (registry 179 → 181): `existing_order_enforcement` — BNSS s.144(3)/(s.146), verified via Lane 03's mirror reading; `lump_sum_settlement` — HMA s.25, verified via Lane 01's session read. Both were already in `KNOWN_FACT_KEYS` (lines 184–185); my first attempt to append them again created duplicates (201 entries / 199 unique) and failed the test — reverted; the registry addition alone is the fix. Verified: registry tests 10/10, full suite 545 OK.
2. **Frozen `run_validation()` count assert (decision, not a fix):** `tests/test_prose_renderer_v2.py:159` asserts `len(KNOWN_SECTIONS) == 20` in `__main__`-only mode. Confirmed failing as a script now (KNOWN_SECTIONS is 65 by design). The file is frozen, so it stays untouched. Under unittest discovery (the CI path) the assert is never called and the file passes. Documented as stale-by-design; if CI ever runs the file as a script, that assert needs a frozen-file amendment approved separately.

## 5. What is still unreviewed / unverified / blocked

**Unreviewed (human legal review outstanding):**
- All 71 v7.2 routes (review pack built, none signed off).
- Every section meaning in Lane 03's doc (50 mirror-verified, 13 partial, 4 unverified, 16 n/a).
- B-148 GT erratum candidate (male DV victim safety kinds) — needs human ratification; bank untouched.
- SMA ss.36–38 un-staging (wiring + prose + review).
- Lane 02's schema-bump question (distinct signals for stay-intent-without-lockout and imminent-danger language need new classifier heads + corpus labels).

**Unverified (statute text not confirmed from India Code):**
- 117/181 registry keys (incl. all of DMMA/MWPRDA/MWPMA/Divorce Act/Parsi/FMA/HSA/ISA/PCMA/RBD/FCA, HMA s.10/SMA s.23 operative text, PWDVA ss.12/19/20/22/23/26/27, BNS s.358).
- Lane 03's 50 "text-verified (mirror)" entries: verified against public bare-act reproductions only — direct India Code fetch failed in that lane (Akamai error from this VM); a direct India Code re-check is still owed for all 50 + 13 partial + 4 unverified.
- Lane 05's 28 unverified route sources (incl. all 6 HMA entries — HMA PDF fetch timed out).
- 4 sections with no text at all: BNS s.316, MWPSC s.12, PMDA s.34, FMA s.18 — must not appear in user-facing answers as verified.
- HSA/ISA citation defect: both routes cite the same India Code handle URL.
- Prabha Tyagi paras 58–62 not verified from the judgment.
- Lane 04's 29 UNREVIEWED prose templates (kept minimal) + 9 gap/handoff-only templates (route to a human lawyer).

**Blocked on implementation (not on humans):**
- **No extractor emission:** Stage 1 does not emit any of the 159 new fact keys (registration only makes them recognised). The `assess_dates` wiring and the 9 date keys are dormant on live cases until emitter work lands. This is the single biggest blocker to the graph-10x work having any live effect.
- `judicial_separation_requested` remains the sole uncovered key in the contract checker.
- Prose gating keys for later: `nullity_asked`, `proceeding_pending_sma`, `mwpsc_election`, `child_legally_free`, `cara_registered`, `home_study_done` (listed by Lane 04; not in the registry yet).
- Lane 02's runtime-loading verdict stands: full declarative execution from the JSON is NOT feasible (edge conditions are prose); the cached loaders + cross-check are the implemented alternative.

**Blocked on a GPU / humans:**
- 70% unseen target NOT reached and NOT moved by this swarm: frozen 258/500 (51.6%), Kaanoon 14/28 (50%), sealed Fresh-20 7/20, Kannada-8 4/8 (last measured, not re-run). No classifier training happened here (no GPU/torch on this VM).
- Full GG oracle needs human labels: independent gold Stage-1 inputs + expected sections for 16-Q re-annotation (cheapest), Kaanoon re-annotation (28 items), Brutal bank (230 items).
- 300-item independent human-written holdout not built; grouped-v2 repeat at 2–3 more seeds queued, not run.
- Kannada is the biggest recall gap (frozen kn 30/153 vs en 206/235; Brutal C13 1/16). All Kannada prose templates are DRAFT pending P2.1.

## 6. Honest remaining gap to a 10/10 graph

The graph is deeper and more accurate than the 7/10 the user rated: 83/83 sections now carry verified-or-flagged meanings, 47/47 new sections have prose in two languages, 181 fact keys are defined, the dead keys are wired, the §531 conflation is fixed, and the safety mismatches are resolved. But it is NOT 10/10, and no number in this report claims it is:

1. **~65% of the registry is unverified** (117/181) and **no section meaning has direct India Code verification** — the verification base is mirrors and prior-lane reads. A 10/10 graph needs India Code / Gazette confirmation + human legal sign-off on all 71 routes.
2. **The graph cannot yet act on its own depth:** Stage 1 emits none of the new keys, so the deeper graph is dormant on live questions. Until the emitter lands, the user-visible accuracy stays where it was (51.6% frozen / 50% Kaanoon).
3. **The accuracy gap is a recall/classifier problem, not a graph-meaning problem:** micro-precision is 1.0 everywhere (the pipeline under-predicts); 212/500 frozen items are silent. Graph depth does not fix silence — training the classifier (Colab T4 run, in flight separately) and the 300-item holdout are the next steps, plus the ~4,750 targeted records in the 70% plan.
4. **Kannada remains the weakest axis** (19.6% exact on frozen kn/kn_roman vs 87.7% en) and all Kannada prose is DRAFT.

**Bottom line:** graph-10x delivered the depth the user asked for (meanings, keys, prose, review pack, measurement, fixes) with zero regressions — 545 tests OK, 7/7 frozen SHAs, all backtests reproduced. The remaining work to 10/10 is human legal review + India Code verification + the Stage 1 emitter + classifier training. None of that is claimed done here.

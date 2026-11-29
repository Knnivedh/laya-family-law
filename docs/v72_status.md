# v7.2 Swarm Status Tracker

Baseline: remote head `91769ce`, working copy clean at launch (28 Nov ~19:07 IST).
Roadmap: `docs/family-law-coverage-roadmap.md` (treated as the v7.2 scope).

## Lanes

| Lane | Scope | Status | Notes |
|---|---|---|---|
| 01 governing | §1 Governing Act & forum; HMA §10 + §13A | done | commit da541f4; 67/67 tests pass; §10 disposition already existed at head — new: confirmation gate, unknown/conflict states, SMA guard, §19 forum; no graph v4 nodes for hma-10/sma-23/hma-13a; all 7 routes unreviewed |
| 02 safety | §1 Safety / DV / ordinary maintenance | done | commit ca745a9; 35/35 tests pass (77 combined with existing pwdva/v7 rules, no regressions); no §12/§26/§27 predicate existed — new; PWDVA text fetch failed (network), all 8 routes unreviewed; Prabha Tyagi paras unverified |
| 03 dates | §1 Effective dates & overlapping orders | done | commit 30d8da3; 34/34 tests pass; found 91769ce §531 guard conflates BNSS §531/BNS §358; graph §1 emits bnss-144 on bare existing_order without double-recovery guard; all 8 routes unreviewed |
| 04 sma-hma | §2 Matrimonial relief (SMA + HMA nullity) | done | commit 5d434b0; 67/67 tests pass; graph v4.1 has zero sma- occurrences; SMA text verified from India Code PDF (caught §27A, §29 bar, §§36–37 wife-only); HMA §§11–12 not re-verified; §§36–38 staged, not in kept_ids; all routes blocked-on-human-legal-review |
| 05 children | §2 Children & financial support | done | commit d7e8f78; 63/63 tests pass; PWDVA §21/§23, HAMA §§18–22, MWPSC §§4/5/9/12 did not exist — new; HMGA gate explicit; HAMA §20 scope verified from India Code text (minor children/aged-infirm parents/unmarried daughters only); all 17 routes unreviewed; 40 new Stage 1 fact keys needed |
| 06 gaps | §2 Regime gaps + adoption/succession/child marriage | done | commit 63db834; 36/36 tests pass; 19 routes; no HMA-by-analogy invariant proven; all routes unreviewed or gap-handoff only; 25+ new Stage 1 fact keys needed (no extractor facts yet) |
| 07 measure | §3 Generalisation vs legal correctness | done | commit 11b2ed8; 17/17 tests pass; grouped_dev 418/498 UNVERIFIED (zero provenance, checkpoint null, dirty tree); rule-based grouped_dev baseline does NOT reproduce (307/498 recomputed vs 314 claimed); Kaanoon 14/28 reproduced exactly; balanced manifest SHAs all mismatch disk; oracle blocked-on-human (no independent labels) |

## Coordinator queue (after lanes)

- [x] Merge 7 registry fragments → `docs/v72_route_registry.json` (71 entries, 47 new v4.2 records; dedupe sma-23/sma-31/hma-13a owned by Lane 01)
- [x] Wire v72 modules into Stage 2 (single integration commit) — `src/laya_v72_integration.py` + `src/laya_v7_graph.py` edits; §10 bridge, HMGA regime gate, §5b safety guards, §1/§1b dates guards (details-first only), new-routes merge with prose gate
- [x] Extend graph v4.1 → v4.2 with new records — 83 sections / 121 nodes / 157 edges, all 53 new nodes reachable, hma-13a deferred (no prose)
- [x] Full unit suite + frozen SHA checks + CPU rule-based backtests — 462 tests OK; frozen SHA 7/7 PASS; frozen-500 258/500, grouped_dev 307/498, Kaanoon 14/28, 16-Q 14/16 (rating 7.6→5.6, Fb +4 pwdva-21), Brutal 215/230 (esc_kinds −1 B-189, Fb +37 pwdva-21) — see `docs/v72_integration_report.md` §2 for attribution
- [x] Per-slice acceptance table + final report to main agent — `docs/v72_integration_report.md` §4
- [x] Check remote head before finishing; report if it moved — still `91769ce`, unchanged
- [x] Do NOT push to GitHub — nothing pushed; all work is local commits in the working copy only

## Integration outcome (2026-11-28, coordinator)

- Merged implementation complete in the working copy: all 7 lanes' changes + integration + graph v4.2 + 15 new integration tests + manifest SHA fix.
- Exact-match numbers UNCHANGED on every backtest (frozen-500, grouped_dev, Kaanoon, 16-Q, Brutal). Two metric-only deltas, both attributed in the report: 16-Q rating 7.6→5.6 (Fb +4 from the new pwdva-21 conditional gate) and Brutal esc_kinds 153→152 (B-189 safety guidance) with Fb +37 (pwdva-21).
- Two coordinator reversals, both measured and documented in the report: (1) the HMGA companion gate was first wired strict (block on unknown) — measured 16-Q 14→11, Kaanoon 14→10 — and rewired to regime-only (block only on affirmative inapplicability); (2) the v72 merge first put all dispositions in the main map (Fb pollution) and was narrowed to eligible/conditional only.
- Still blocked (not done here): ~100+ Stage 1 extractor fact keys; prose templates for all 47 new sections; human legal review of all 71 routes; GPU work (classifier training, sealed re-runs — parent's Colab run started ~19:12 IST, do not duplicate); 300-item holdout; independent dev gold for the oracle; District Court bucket in `court_for_v7`; strict HMGA gate once regime keys exist.

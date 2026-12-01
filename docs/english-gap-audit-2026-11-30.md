# English-first gap audit — 2026-11-30

Source: `results/chat_trace_task_final_evidence.json` (774 cases, git `2aecaab0`, evidence mode).
"English" = `detected_lang != 'kn'` (Kannada-script rows are out of scope per instruction; all kn_roman rows are included). 605 of 774 rows are English-detected.

## 1. English slice, per suite (evidence mode)

| Suite | EN n | core exact | rate | stop-stage breakdown of misses |
|---|---:|---:|---:|---|
| validation | 347 | **263** | **75.8%** | extraction_missing 78, extra_prediction 4, ok-but-not-exact 1, chat_held 1 |
| kaanoon (real users) | 28 | **24** | **85.7%** | extraction_missing 2, routing_gated 1, ok-but-not-exact 1 |
| 16q | 16 | **7** | **43.8%** | routing_gated_out **9** (all gate-driven, 0 extraction misses) |
| brutal | 214 | **130** | **60.7%** | routing_gated_out **84** (all gate-driven, 0 extraction misses) |

Turn-2 (after `hma_applicable=True` is delivered): validation +38, kaanoon +10, brutal +35 exact-with-answer; 16q +0 (its 9 holds are gate-driven, not HMA-clarification).

## 2. Root-cause classes (English misses)

| Class | Count | Detail |
|---|---:|---|
| **A. Stale-label vs deliberate v4.3/v4.4 gate** (NOT a defect) | **93** (84 brutal + 9 16q) | reason codes: `pwdva_s20_gated_no_dv_or_s12_signal`, `pwdva_18_gated_no_protection_ask`, `double_recovery_guard_claimant_unknown`, `v44_bns316_no_demand_made`. Frozen v2 labels predate the gates — see `docs/label-drift-root-cause.md`, `docs/gate-decomposition-final.md`. Legal-review path only. |
| **B. Extraction misses — real defects** | **80** (78 validation + 2 kaanoon) | Missing-section histogram: `bnss-144` ×34, `gwa-1890` ×11, `hma-9` ×9, `bns-316` ×9, `hma-13` ×9, `pwdva-18` ×7, `hma-27` ×6, `pwdva-17/19` ×5 each, `births-deaths-act-1969` ×4, `hma-24/26`, `pwdva-22`, `hma-25`, `hma-13b`. Dominant reason: `no_candidate_from_stage1(issues=none)` — Stage 1 finds **no issue at all** for these synthetic paraphrase rows. |
| **C. Extra predictions** | 4 | validation `SYN-VA` rows; tighten conflict-domain guards (`_conflicting_claims`). |
| **D. HMA applicability hold (expected behavior)** | 1 | deliberate Turn-1 clarification; measured at Turn-2. |

Where the class-B misses live: `src/laya_v7_evidence.py` anchors (bnss-144 cues without the maintained-list keywords; gwa-1890/custody phrasing; hma-9 restitution phrasing; stridhan without explicit "gold/jewellery" tokens). Each is an **anchor recall** problem, not a routing problem.

## 3. Realistic ceiling (if class B and C were fixed, holds delivered at Turn-2)

| Suite | Current EN core | Fix B+C only | + Turn-2 holds delivered |
|---|---:|---:|---:|
| validation (n=347) | 263 (75.8%) | **347 (100%)** | 347 (100%) |
| kaanoon (n=28) | 24 (85.7%) | 27 (96.4%) | 27–28 |
| brutal EN (n=214) | 130 (60.7%) | 130 (unchanged) | **214 (100%)** once the v4.3/4.4 gate question is adjudicated by a lawyer |
| 16q (n=16) | 7 (43.8%) | 7 (unchanged) | 16 (100%) after adjudication |

That is: **English extraction defects currently cost 80 cases (validation 78) and zero brutal/16q cases**; the brutal/16q shortfall is entirely the legal-gate/label question, which only human legal review can resolve. Fixing class B lifts validation EN to ~100% core and kaanoon to ~96%.

## 4. Kannada safety

Every proposed class-B fix is an *added* anchor/negative-guard in the English regex set (and neither the Kannada lexicon, the C13 code path, nor any `pwdva-*`/`bns-316` substantive gate is touched), so kn/kn_roman behavior is preserved; `test_v7_rules` and `test_pwdva_evidence` remain the regression gates, plus `--kaanoon-gg-check` must stay pinned on the same 5 drift items.
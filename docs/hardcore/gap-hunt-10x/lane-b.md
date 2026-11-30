# Lane B — Complex layman Kannada + Roman Kannada gap hunt (10x accuracy push)

- **Date:** 2026-11-30. **Lane:** B (Kannada script + Roman Kannada / Kanglish).
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`.
- **Authored questions:** 40 total — 16 Kannada script (B-KN-01…16), 16 Roman Kannada (B-RM-01…16), 8 English controls (B-EN-01…08, each an English translation of one KN/RM question with identical facts and gold). All 40 authored fresh for this lane; none copied from any test set, corpus record, Kaanoon item, 16-Q or Brutal item. No sealed file was opened.
- **Full data:** questions + gold + rationale in `lane-b-questions-part1.json` (KN) and `lane-b-questions-part2.json` (RM + EN); per-question outputs in `lane-b-results.json`; aggregates in `lane-b-stats.json`; runner in `lane-b-run.py`.

## 0. What was actually measured (honesty box)

- **Entry point:** `src/laya_integrated.py::run_question`, mode `rule-based` — the exact C1 function `tests/integrated_backtest.py` imports and calls once per question. The fixed-suite harness has no one-off mode (suites are fixed: validation / kaanoon / 16q / brutal), so one-off questions go through its underlying entry point. The harness itself was verified: `python3 tests/integrated_backtest.py --self-test` → **PASS (0 failures)**.
- **Mode limit, measured:** `mode="classifier"` / neural `auto` **cannot run on this VM** — no torch installed, and no checkpoint exists at `models/v71-classifier/best/model.pt` (verified absent). `mode="auto"` on a Kannada question falls back to the rule-based extractor with `fallback_reason: "no trained checkpoint found … using rule-based evidence extractor"` (verified on one KN question). **All numbers below are therefore rule-based-runtime numbers, not whole-system numbers.** The Kannada-capable path is the trained classifier (MuRIL) — the C13 bright spot in the record is classifier 13/16 vs rule-based 1/16 — and it needs a Colab/RTX run to measure. Nothing here contradicts C13; my harder multi-issue set gives rule-based 0/16 exact in Kannada, consistent with rule-based ≈1/16 on C13.
- **Metric:** end-to-end **section-exact** (got set == gold set) plus per-section micro-P/R/F1, computed from `lane-b-results.json`. This is section accuracy only — never conflated with classifier label-exact (two-accuracy rule, brutal plan §0). Gold = substantive v4.3 section ids only (no proc-/doc- companions). `welfare-principle` is NOT in gold (graph companion); its emission is tracked separately. `hma-27` is gold only when an HMA proceeding is pending or being filed AND joint property / stridhan division is asked. `bns-316` is gold when stridhan / joint property was sold, mortgaged or refused after demand with no HMA proceeding to carry s.27. `pwdva-12` is gold only when the story asks what DV case to file.

## 1. Headline results (recomputed from `lane-b-results.json`, n=40)

| Language | n | Exact | Silent (sections=[]) | Micro-P | Micro-R | Micro-F1 | TP / FP / FN |
|---|---|---|---|---|---|---|---|
| Kannada script (kn) | 16 | **0/16 (0.0%)** | **16/16 (100%)** | 0.000 | 0.000 | 0.000 | 0 / 0 / 50 |
| Roman Kannada (kn_roman) | 16 | **0/16 (0.0%)** | **13/16 (81.3%)** | 0.400 | 0.038 | 0.070 | 2 / 3 / 50 |
| English controls (en) | 8 | **1/8 (12.5%)** | **0/8 (0%)** | 0.606 | 0.667 | 0.635 | 20 / 13 / 10 |
| **Overall** | **40** | **1/40 (2.5%)** | **29/40 (72.5%)** | 0.579 | 0.167 | 0.259 | 22 / 16 / 110 |

The single exact match is B-EN-06 (mother-in-law lockout, English). No KN or Roman question got even one gold section right except two Roman `bnss-144` hits (B-RM-05, B-RM-10).
**Per-section gold recall (overall, gold n in brackets):** bnss-144 7/19, pwdva-17 3/11, hma-13 2/13, hma-26 2/10, bns-316 2/9, pwdva-19 2/7, hma-24 2/6, hmga-1956-s6 2/6, and **0% for everything else**: hma-27 0/13, pwdva-18 0/4, hma-11 0/3, mwprda-1986-s3 0/3, mwprda-1986-s4 0/3, sma-23 0/3, sma-27 0/3, pwdva-12 0/2, hma-13b 0/2, bnss-146 0/2, hma-10 0/2, hama-20 0/2, mwpsc-4 0/2, hama-19 0/2, hma-9 0/2, pwdva-20 0/1, pwdva-22 0/1, gwa-1890 0/1.

**Per-section gold recall, English controls only (n=8):** bns-316 2/2, bnss-144 5/5, hma-24 2/2, hma-26 2/2, hmga-1956-s6 2/2, pwdva-17 3/3, pwdva-19 2/2, hma-13 2/3 — versus hma-27 0/3, hma-11 0/1, pwdva-18 0/1, mwprda-1986-s3 0/1, mwprda-1986-s4 0/1, sma-23 0/1, sma-27 0/1. So even in English the extractor+graph only reliably fires the "core four" (maintenance / interim / custody-in-proceeding / residence); the long tail is dead in every language.

**False-positive frequency (all 40):** welfare-principle ×4, gwa-1890 ×2, hmga-1956-s6 ×2, pwdva-20 ×2, bnss-144 ×2, bns-316 ×1, pwdva-18 ×1, pwdva-19 ×1, hma-13 ×1. All 16 FPs come from the 11 non-silent questions (8 EN + 3 RM); KN produced zero FPs because it produced nothing at all.

**Prose:** `prose` is non-null in all 40 runs, but for the 29 silent questions it is generic escalation prose ("The court cannot be named… needs to be looked at by a human adviser"), not an answer — verified in the initial probe. Prose-present must not be read as answered.

## 2. The language-specific breakage (mechanism, verified by fragment probes)

The rule-based Stage-1 extractor is **English-anchor-only for Kannada input**. Verified facts:

1. `_rule_based_stage1` (`src/laya_integrated.py:532`) calls `extract_v7(mode="evidence")` with `locale="kn"` for KN/Roman input, and its own docstring states: *"in evidence mode no translation model is invoked, so this changes no extraction behaviour."* No NLLB translation runs in evidence mode (translation only happens in `laya`/`structured` modes, which need CUDA/models absent here).
2. The evidence module (`src/laya_v7_evidence.py`) carries exactly **two** Kannada string literals (`ಕೇಳಿಲ್ಲ|ಕೇಳಲಿಲ್ಲ`, demand-not-made) and no other Kannada anchors. The `[\u0c80-\u0cff]` matches elsewhere are the script-detection character class, not anchors.
3. `src/laya_lang_normalizer.py` HAS Kannada/Roman hint functions (`kannada_fact_hints`, `kannada_issue_hints` — mapping jeevanamsha / vichhedana / paalane / stridhan spellings to issue/fact keys), but their docstrings say they are *"verification-only… they never set an issue or fact on their own"*, and they are not wired into the rule-based Stage-1 path (only used in `laya_lang_pack.py` probes).
4. **Fragment probes through `extract_v7(mode="evidence")` (measured):**
   - Kannada script: `ನನಗೆ ಜೀವನಾಂಶ ಬೇಕು` / `ನನ್ನ ಮಗಳು ನನ್ನ ಜೊತೆ ಇರಬೇಕು` / `ನನ್ನ ಗಂಡ ನನ್ನನ್ನು ಹೊಡೆದನು` / `ನನ್ನ ಚಿನ್ನ ವಾಪಸ್ ಬೇಕು` → **zero facts** beyond the two defaults.
   - Roman native words: `jeevanamsha beku`, `nanna magalu 4 varshadawalu nanna jothe ide`, `manege duddu kottilla`, `magu nanna jothe ide`, `court ge hogabahude` → **zero facts** beyond the two defaults.
   - English loanwords only: `school fees kattalu aaguttilla` → money_fact + minor_child + school_fees_fact + maintenance issue; `magala custody vishayavu teermanavagbeku` → child_fact + custody_claim + custody issue; `Nanna ganda nange maintenance koduttilla` → money_fact + maintenance issue; `divorce beku` → claimant_role only (no divorce issue, no divorce_asked fact).
5. In all 16 KN runs the ONLY supported facts are `domestic_relationship` and `in_scope` — both fire on every input including bare fragments, i.e. they are unconditional defaults contributing zero information. Every issue is `uncertain` (confidence 0.0), every other fact `denied` with confidence 1.0, `claimant_sex`/`claimant_role` unknown. The extractor therefore asserts confident denials of facts that are plainly present in the text (e.g. `violence: denied, conf 1.0` on a beating story) — a silent-misleading failure, worse than an explicit "I don't understand."
6. Language detection itself works: all 16 KN detected `kn`, all 16 Roman detected `kn_roman`, all 8 EN detected `en`. Detection is not the break; extraction after detection is.

**Roman-Kannada partial-credit mechanism:** the 2 Roman TPs (both `bnss-144`) and the 3 Roman FPs come exclusively from English loanwords in my Roman texts (`school fees` in B-RM-05/B-RM-10 → money_fact; `custody` in B-RM-13 → child_fact/custody_claim). A Roman question with no English loanwords is exactly as silent as a Kannada-script one. Roman is therefore not "half working" — it is English-keyword leakage, and its hit rate depends on how many English words the speaker happens to borrow.

## 3. Per-question results

Format: `gold → got`. Category: SILENT / MISSED (some gold, no FP) / WRONG (FPs dominate) / PARTIAL-FP (gold partly right + extras) / EXACT.

### 3a. Kannada script (16/16 SILENT)

| ID | Gold | Got | Category |
|---|---|---|---|
| B-KN-01 | bnss-144, hma-24, hma-26, hma-27, hmga-1956-s6, pwdva-17, pwdva-19 | — | SILENT |
| B-KN-02 | pwdva-12, pwdva-18, pwdva-17, pwdva-20, pwdva-22 | — | SILENT |
| B-KN-03 | hma-13, hma-11, hma-27, bnss-144 | — | SILENT |
| B-KN-04 | gwa-1890, bnss-144 | — | SILENT |
| B-KN-05 | bnss-144, hma-13, hmga-1956-s6 | — | SILENT |
| B-KN-06 | bns-316, pwdva-18, hma-13 | — | SILENT |
| B-KN-07 | hma-13b, hma-27, hma-26 | — | SILENT |
| B-KN-08 | bnss-146, hma-10 | — | SILENT |
| B-KN-09 | bnss-144, mwprda-1986-s3, mwprda-1986-s4 | — | SILENT |
| B-KN-10 | hama-20, mwpsc-4 | — | SILENT |
| B-KN-11 | hama-19, pwdva-17, pwdva-19, bns-316 | — | SILENT |
| B-KN-12 | hma-9, hma-26 | — | SILENT |
| B-KN-13 | hma-24, hma-27, hma-13 | — | SILENT |
| B-KN-14 | hma-26 | — | SILENT |
| B-KN-15 | sma-23, sma-27 | — | SILENT |
| B-KN-16 | hma-13, bnss-144, pwdva-17, hma-27 | — | SILENT |

Supported facts in every KN row: only `domestic_relationship`, `in_scope`. All issues uncertain.

### 3b. Roman Kannada (13/16 SILENT, 2 MISSED, 1 WRONG)

| ID | Gold | Got | Category |
|---|---|---|---|
| B-RM-01 | pwdva-12, pwdva-18, pwdva-17, pwdva-19, bnss-144 | — | SILENT |
| B-RM-02 | hma-13, bnss-144, hmga-1956-s6, hma-27 | — | SILENT |
| B-RM-03 | bns-316, hma-27, hma-13, hma-24 | — | SILENT |
| B-RM-04 | hma-11, hma-13, bnss-144, hma-27 | — | SILENT |
| B-RM-05 | bnss-144, hmga-1956-s6 | bnss-144 | MISSED (hmga-1956-s6 missed; `school fees` fired money_fact) |
| B-RM-06 | pwdva-19, pwdva-17, bns-316, bnss-144 | — | SILENT |
| B-RM-07 | hma-13b, hma-27, hma-26 | — | SILENT |
| B-RM-08 | bnss-146, hma-13 | — | SILENT |
| B-RM-09 | hama-20, mwpsc-4 | — | SILENT |
| B-RM-10 | mwprda-1986-s3, mwprda-1986-s4, bnss-144 | bnss-144 | MISSED (both MWPRD sections missed; `school fees` fired money_fact) |
| B-RM-11 | hma-24, hma-26, pwdva-17 | — | SILENT |
| B-RM-12 | hma-10, bnss-144, bns-316 | — | SILENT |
| B-RM-13 | hma-9, hma-26 | gwa-1890, hmga-1956-s6, welfare-principle | WRONG (`custody` loanword fired child_fact/custody_claim; graph emitted guardian sections for a father claimant and a 6-year-old — both wrong) |
| B-RM-14 | hama-19, pwdva-17, pwdva-19, bns-316 | — | SILENT |
| B-RM-15 | sma-27, sma-23, bns-316 | — | SILENT |
| B-RM-16 | hma-13, bnss-144, hma-27, hma-26 | — | SILENT |

### 3c. English controls (1 EXACT, 3 PARTIAL-FP, 3 MISSED, 1 WRONG)

| ID (parallel) | Gold | Got | Category |
|---|---|---|---|
| B-EN-01 (KN-01) | bnss-144, hma-24, hma-26, hmga-1956-s6, hma-27, pwdva-17, pwdva-19 | bns-316, bnss-144, hma-24, hma-26, hmga-1956-s6, pwdva-17, pwdva-18, pwdva-19, pwdva-20, welfare-principle | PARTIAL-FP: hma-27 missed; FPs bns-316, pwdva-18, pwdva-20, welfare-principle |
| B-EN-02 (KN-03) | bnss-144, hma-13, hma-11, hma-27 | bnss-144, hma-13 | MISSED: hma-11, hma-27 |
| B-EN-03 (KN-06) | bns-316, pwdva-18, hma-13 | bns-316 | MISSED: pwdva-18, hma-13 (violence fact WAS supported, still no pwdva-18) |
| B-EN-04 (KN-09) | bnss-144, mwprda-1986-s3, mwprda-1986-s4 | bnss-144 | MISSED: both MWPRD sections |
| B-EN-05 (RM-02) | bnss-144, hma-13, hmga-1956-s6, hma-27 | bnss-144, gwa-1890, hma-13, hmga-1956-s6, welfare-principle | PARTIAL-FP: hma-27 missed; FPs gwa-1890, welfare-principle |
| B-EN-06 (RM-06) | bns-316, bnss-144, pwdva-17, pwdva-19 | bns-316, bnss-144, pwdva-17, pwdva-19 | **EXACT** |
| B-EN-07 (RM-11) | hma-24, hma-26, pwdva-17 | bnss-144, hma-24, hma-26, hmga-1956-s6, pwdva-17, pwdva-19, welfare-principle | PARTIAL-FP: all gold recalled, FPs bnss-144, hmga-1956-s6 (children are 8 and 11 — not under five), pwdva-19, welfare-principle |
| B-EN-08 (KN-15) | sma-23, sma-27 | bnss-144, hma-13, pwdva-20 | WRONG: "married under the Special Marriage Act" stated explicitly, yet HMA sections emitted and both SMA sections missed |

## 4. Failure table with cause hypotheses

| # | Category (n) | Where | Cause hypothesis (evidence) |
|---|---|---|---|
| F-B1 | SILENT no-answer — Stage-1 zero extraction (29/40) | KN 16/16, RM 13/16 | Rule-based extractor has English-only anchors; `locale="kn"` changes no behaviour (docstring, `laya_integrated.py:532`); no NLLB translation in evidence mode; KN hint functions exist but are verification-only and unwired. Fragment probes: native KN/Roman words fire nothing; only `domestic_relationship`/`in_scope` defaults fire. This is the single dominant break and it masks every downstream failure in KN/RM. |
| F-B2 | English-loanword leakage (Roman only) | RM-05, RM-10 (TPs), RM-13 (FPs) | Roman "works" only via borrowed English words (`school fees` → money_fact/minor_child/school_fees_fact; `custody` → child_fact/custody_claim; `maintenance` → money_fact). Hit rate is a function of the speaker's code-mixing, not of Kannada understanding. `divorce beku` fires `claimant_role` but no divorce issue — anchor gap even for the commonest loanword. |
| F-B3 | hma-27 never emitted (0/13 incl. 0/3 in EN) | All languages; EN-01/02/05 | Graph-side drop, not extractor-side: EN-01 had `stridhan_claim` + `stridhan_held_by_inlaws_refused` + `proceeding_pending_hma` all supported and still got no hma-27 (got bns-316 instead). Independently reproduces the corpus finding (graph emits hma-27 in ZERO of 617 records expecting it; drops ×355) on fresh questions. |
| F-B4 | pwdva-18 gate misfires both ways | EN-03 (miss), EN-01 (FP) | EN-03: `violence` fact supported, no pwdva-18 emitted. EN-01: no violence fact, pwdva-18 emitted as FP (lockout story). Suggests the pwdva-18 route does not actually condition on the violence fact — needs graph investigation, not more anchors. |
| F-B5 | SMA blindness — wrong-act routing | EN-08, KN-15, RM-15 (0/3 sma-23, 0/3 sma-27) | No SMA anchor/signal anywhere in the evidence extractor; "Special Marriage Act" in the text is ignored and the question is routed down HMA paths (hma-13 + bnss-144 + pwdva-20). A wrong-section failure, not a miss. |
| F-B6 | Muslim / parent / senior-citizen maintenance vocabulary absent | EN-04, KN-09, RM-10 (mwprda 0/3); KN-10, RM-09 (hama-20, mwpsc-4 0/2); KN-11, RM-14 (hama-19 0/2) | No anchors for iddat / mehr / talaq / aged-parent maintenance. EN-04 falls back to bnss-144 only. These sections are unreachable from layman phrasing in any language — the graph may contain them, but Stage-1 can never fire them. |
| F-B7 | Custody-companion over-emission | EN-01/05/07 + RM-13 (welfare-principle FP ×4); EN-05 + RM-13 (gwa-1890 FP ×2); EN-07 + RM-13 (hmga-1956-s6 FP ×2) | Graph emits `welfare-principle` with custody whenever any custody fact fires, and emits `gwa-1890` / `hmga-1956-s6` without checking claimant role or child age: gwa-1890 fired for a mother claimant (EN-05); hmga-1956-s6 fired for children aged 8/11 (EN-07) and a 6-year-old with a father claimant (RM-13). Same over-emission family as the corpus adds (hmga-1956-s6 ×853). |
| F-B8 | pwdva-20 over-emission | EN-01, EN-08 (FP ×2) | pwdva-20 emitted with no DV-expenses claim in the text. Same direction as the corpus adds (pwdva-20 ×963, v4.3 gate notwithstanding). |
| F-B9 | Whole issue families undetected even in EN | hma-11 0/3, hma-13b 0/2, bnss-146 0/2, hma-10 0/2, pwdva-12 0/2, hma-9 0/2, pwdva-22 0/1, gwa-1890(gold) 0/1 | Second marriage, mutual consent ("both agree"), arrears/enforcement, judicial separation, DV-application-asking, restitution, DV-injury compensation, third-party guardianship: none has a working paraphrase anchor in the evidence extractor. Multi-issue stories expose this because each story needs 3–5 sections and the tail is where the extra issues live. |
| F-B10 | Confident false denials | All 32 KN/RM rows | Every non-default fact is returned `denied` with confidence 1.0 and source `translated_text` even though no translation ran. The system asserts the absence of facts it never looked for — the output looks certain while being empty. (Affects trust, not the score.) |

## 5. EN vs KN vs Roman KN — where the system breaks by language

- **Kannada script: breaks at Stage 1, totally.** 0/50 gold sections, 100% silent. Nothing downstream (graph, gates, prose) ever gets a signal. The failure is upstream of every graph issue filed in the merge report — PG-2, the 52.76% ceiling, hma-27 drops — none of those are even reachable in Kannada script under the rule-based runtime.
- **Roman Kannada: breaks at Stage 1, almost totally, with loanword noise.** 2/52 gold sections, 81% silent. The only signal is English borrowing. This creates a deceptive pattern: a Roman question with `school fees` / `custody` / `maintenance` looks "partially working" while a purer-Kannada Roman question is fully silent — same language, different luck. It also produces the only Roman wrong-section case (RM-13), where a single loanword (`custody`) fired a custody fact and the graph then hallucinated guardian sections.
- **English: breaks at Stage 1-tail + graph gates.** 20/30 gold sections, 0% silent, but exact only 1/8: recall is carried by the core four (bnss-144, hma-24, hma-26, pwdva-17/19) while the tail (hma-27, sma, mwprda, hama, hma-11, hma-13b, bnss-146, hma-10, pwdva-12/18/22, hma-9) is dead or mis-gated, and companion over-emission (welfare-principle, gwa-1890, hmga-1956-s6, pwdva-20) spoils precision. English is the only language where graph-level fixes (F-B3…F-B9) would move the number; in KN/RM they would move nothing until Stage-1 understands Kannada.
- **The KN/RM vs EN gap is therefore not a graph gap — it is an extraction gap.** Fix order implied: (1) wire Kannada understanding into Stage 1 (the trained classifier is the existing vehicle; alternatively wire the `kannada_issue_hints`/`kannada_fact_hints` maps into the evidence path as real signals, or run NLLB translation before evidence extraction on CPU); (2) only then do graph fixes (hma-27, pwdva-18 gate, SMA routing, custody-companion conditions) show up in KN/RM numbers.
- **Cross-language stridhan note (OD-3):** untestable in this run. The corpus inconsistency (EN stridhan→hma-27 vs KN/Kanglish→bns-316) cannot be observed here because KN/RM produce no sections at all and EN produces hma-27 in 0/3 cases (it produced bns-316 instead). The live runtime currently routes stridhan to bns-316 in English too — i.e. the EN side of OD-3 does not reproduce at runtime either. This needs a classifier-path run to adjudicate.

## 6. The 40 questions (verbatim, with gold)

Full text + per-section rationale are in `lane-b-questions-part1.json` / `lane-b-questions-part2.json`. Condensed here: ID, language, story, gold.

**Kannada script** — B-KN-01: pending HMA divorce (Mar 2025), husband changed locks, 20-sovereign gold with mother-in-law refused, 4yo daughter with mother, no money since Jan 2026 → bnss-144, hma-24, hma-26, hma-27, hmga-1956-s6, pwdva-17, pwdva-19. B-KN-02: weekly beating, broken hand, ₹80,000 hospital bill, wants protection + stay + expenses + injury compensation, no case filed → pwdva-12, pwdva-18, pwdva-17, pwdva-20, pwdva-22. B-KN-03: husband deserted Jun 2023, second marriage 2025, joint Bengaluru flat, 10yo son → hma-13, hma-11, hma-27, bnss-144. B-KN-04: 68yo grandmother, daughter dead 2y, 7yo grandson with her, alcoholic father wants him back, school fees → gwa-1890, bnss-144. B-KN-05: NRI husband Dubai, no money 8 months, Bengaluru, kids 8 and 4, school fees + rent unpaid, wants divorce + kids stay → bnss-144, hma-13, hmga-1956-s6. B-KN-06: husband mortgaged/sold wedding gold for business loan without asking, beats her when drunk → bns-316, pwdva-18, hma-13. B-KN-07: mutual consent, 6yo daughter with mother + father visitation, joint flat + ₹25 lakh lump sum agreed → hma-13b, hma-27, hma-26. B-KN-08: BNSS-144 order ₹15,000/month (2025), 6 months unpaid, husband filed restitution to harass, wants arrears + separation → bnss-146, hma-10. B-KN-09: Muslim woman, triple talaq by phone 2025, iddat over, no maintenance, 2 kids, mehr unpaid → bnss-144, mwprda-1986-s3, mwprda-1986-s4. B-KN-10: 72yo mother Mysuru alone, son in America earns well, nothing in 3y, son wants to sell her house → hama-20, mwpsc-4. B-KN-11: husband died 2024, in-laws threw widow + 3yo son out, kept stridhan, wants maintenance from father-in-law's property → hama-19, pwdva-17, pwdva-19, bns-316. B-KN-12: husband speaking; wife left 1y ago with 8yo son to parents' home, he pays maintenance, wants her back + visitation + custody decided → hma-9, hma-26. B-KN-13: divorce pending, husband about to sell joint flat secretly, wants interim maintenance + stop sale + share → hma-24, hma-27, hma-13. B-KN-14: 2023 custody order gave son to mother; she now moves him to Chennai where new husband drinks; school in Bengaluru; visitation denied 4 months → hma-26. B-KN-15: Special Marriage Act interfaith couple, daily fighting/beating, no money for expenses, no children → sma-23, sma-27. B-KN-16: husband left 2y ago, lives with another woman; wife in in-laws' house (shared household); mother-in-law refused gold when asked last month → hma-13, bnss-144, pwdva-17, hma-27.

**Roman Kannada** — B-RM-01: daily beating, thrown out at night, kids 9/6, no food/money, wants protection + house + maintenance, no case filed → pwdva-12, pwdva-18, pwdva-17, pwdva-19, bnss-144. B-RM-02: husband silent since 2024, no money, 4yo daughter with mother, joint Hubballi plot → hma-13, bnss-144, hmga-1956-s6, hma-27. B-RM-03: divorce pending since 2025, husband sold/mortgaged wedding gold for loan, fake signature on bank papers → bns-316, hma-27, hma-13, hma-24. B-RM-04: husband's second marriage (learned 2025), first marriage not dissolved, joint house, no maintenance → hma-11, hma-13, bnss-144, hma-27. B-RM-05: husband in Canada, no money 1y, Bengaluru, 4yo son, school fees + rent → bnss-144, hmga-1956-s6. B-RM-06: husband in Gulf, mother-in-law locked house, threw wife + 3yo daughter out, kept gold, refused → pwdva-19, pwdva-17, bns-316, bnss-144. B-RM-07: mutual consent, 7yo son with mother, weekend visitation for father, joint flat + ₹20 lakh lump sum → hma-13b, hma-27, hma-26. B-RM-08: maintenance order ₹12,000 (2025), 8 months unpaid, husband remarried → bnss-146, hma-13. B-RM-09: 75yo father Belagavi alone, two earning sons, nothing in 2y, medicine/food costs → hama-20, mwpsc-4. B-RM-10: Muslim woman divorced 2024, iddat over, no maintenance, 6yo son, school fees → mwprda-1986-s3, mwprda-1986-s4, bnss-144. B-RM-11: husband filed divorce (pending), kids 8/11 with mother, no house money, told to leave house → hma-24, hma-26, pwdva-17. B-RM-12: wife left after drunken beating to father's home, wants separation without divorce, gold left behind and refused → hma-10, bnss-144, bns-316. B-RM-13: husband speaking; wife took 6yo daughter to parents' home, won't return, he pays monthly, wants her back + visitation + custody decided → hma-9, hma-26. B-RM-14: husband died 2024, in-laws threw widow + 5yo son out, kept gold, wants maintenance from father-in-law + return to house → hama-19, pwdva-17, pwdva-19, bns-316. B-RM-15: Special Marriage Act, cruelty, no household money, gold kept by husband, no children → sma-27, sma-23, bns-316. B-RM-16: husband deserted 4y, lives with another woman, 9yo daughter with mother, joint shop → hma-13, bnss-144, hma-27, hma-26.

**English controls** — B-EN-01 = KN-01, B-EN-02 = KN-03, B-EN-03 = KN-06, B-EN-04 = KN-09, B-EN-05 = RM-02, B-EN-06 = RM-06, B-EN-07 = RM-11, B-EN-08 = KN-15 (same facts, same gold; full texts in part2 JSON).

## 7. What this means for the 10x push (recommendations, not fixes — no files changed)

1. **Rule-based KN/RM is a 0% floor, not a tuning problem.** No threshold or anchor tweak in English fixes it; Stage 1 needs Kannada signal. Fastest available vehicle is the trained classifier (the C13 bright spot) — measure THESE 40 questions through the classifier on Colab/RTX; that is the number that decides whether KN is actually broken or only rule-based is broken.
2. **Cheapest CPU fallback if the classifier is unavailable:** run NLLB translation before evidence extraction, or promote `kannada_issue_hints`/`kannada_fact_hints` from verification-only to real Stage-1 signals. Either is a design decision for the coordinator, not a Lane B edit.
3. **Graph fixes that English proves are needed regardless of language:** hma-27 never emits (F-B3); pwdva-18 gate misfires both ways (F-B4); SMA routing absent (F-B5); custody companions unchecked by role/age (F-B7); pwdva-20 over-emission (F-B8). These are worth fixing — but note they will not move KN/RM numbers until (1) lands.
4. **Gold-quality caveat (filed, not hidden):** gold sections are my own legal-authoring judgement on my own stories, not lawyer-verified ground truth. The sharpest judgement calls: hma-27 vs bns-316 split by proceeding status (per D1-A), pwdva-12 as gold only for explicit DV-filing asks, and exclusion of `welfare-principle` from gold. If a legal reviewer re-golds any item, the affected per-section recalls move — but the KN/RM 0% / 100%-silent headline cannot move, because those rows contain no signal at all.
5. **Do not report any number from this lane as "Laya accuracy".** Report it as: rule-based runtime, section-exact, on 40 self-authored multi-issue questions — KN 0/16, Roman 0/16, EN 1/8.

## 8. Reproduction

```bash
cd ~/workspace/laya-v71-work
python3 tests/integrated_backtest.py --self-test   # PASS (0 failures)
python3 docs/hardcore/gap-hunt-10x/lane-b-run.py   # 40 questions, writes lane-b-results.json + lane-b-stats.json
```

Runner imports `src.laya_integrated.run_question` (contract C1) with `mode="rule-based"`, latency 3.5–38.9 ms/question on this VM. No file outside `docs/hardcore/gap-hunt-10x/` was modified; corpus, graph, loader and training files untouched. No sealed/test-bank path opened.

# Human-300 — held-out set design (Lane 6, 10x gap hunt)

- **Lane:** 6 (eval harness + Human-300 design), 10x accuracy push ordered 2026-11-30 ~06:23 IST, escalated ~07:49 IST to 10+ concurrent lanes
- **Date:** 2026-11-30
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only)
- **Status: DESIGN ONLY.** The set does not exist. No question in it has been written. No file under `data/human300/` exists. No sealed file was opened. Nothing here is a claim that any gate passes.
- **What this document is:** the complete build specification for the Human-300 — the 300-item human-written holdout that gate G5 needs before any sealed run (G6) may be spent. It answers, in order: what the set is (§1–§2), who writes and annotates it (§3–§4), how it is kept clean (§5), how it is scored and what it gates (§6), and what blocks it (§7).
- **Sources:** `docs/70-percent-plan.md` §5 (Phase D — the 300-item design this refines, incl. the ≥80%-per-language gate and its Wilson basis); `workspace/goals/english-family-law-chatbot-retest/files/laya-graph/brutal-overnight-training-plan.md` §0–§2 (Human-300 does not exist; G5 cannot run without it; the pre-sealed gate is ≥80% exact per language); `docs/hardcore/gap-hunt-10x/lane-f.md` §4 P6 (re-measure order — sealed sets are never touched before the gates pass); `lane-a.md` + `lane-b.md` (authoring conventions this design learns from); `lane-d.md` (failure analysis the stratification is justified from); `docs/hardcore/pg2-legal-questions.md` (the 18 open legal questions); `tests/recall_eval.py::score_predictions` and `tests/integrated_backtest.py` (the scoring/entry-point contracts the harness reuses).

## §0 — The one rule everything else serves

The Human-300 is a **locked holdout**. It is touched only for the pre-sealed evaluation (G5). It is never training data, never tuning data, never threshold-calibration data, and never a seed for generated records. If it is ever used for model selection or threshold tuning, it ceases to be a holdout and a fresh confirmation set is required (70% plan §5, lock rule; hardcore plan §3.7 G5). Every rule in this document — independence, leakage bars, the burn rule in §6.5 — exists to keep that one rule true.

A second, equally binding rule: **a Human-300 pass is not a sealed pass.** G5 passing authorises the sealed re-run (G6); it does not authorise any ">70% on unseen questions" claim. That claim is measured only by the sealed re-run, in a separate session, on a frozen checkpoint.

## §1 — What the set is

| Field | Decision |
|---|---|
| Size | **300 gate items + 30 reserves = 330 authored.** The reserves (10 per language) replace quarantined or burned items (§4.4, §6.5) so each language still gates on exactly 100 decidable items. Reserves are authored and annotated to the same standard, at the same time, by the same process — never improvised later. |
| Languages | **100 EN + 100 Kannada script + 100 Roman Kannada (Kanglish)**, each an independent sample. |
| Independence across languages | **The 300 are NOT 100 scenarios × 3 translations.** The 70% plan forbids treating translations of the same 100 scenarios as 300 independent observations. Each language's 100 items are authored natively, from language-unique scenario briefs (§3.2). A scenario brief id is never reused across languages (enforced by join, §5.3). |
| Parallel diagnostic (separate) | A **30-item cross-language diagnostic** (10 scenarios × 3 languages) may be built alongside, for the ≥90% cross-language agreement check named in the 70% plan. It is scored **separately**, never folded into the 300 gate counts, and its items are not part of the 300. Building it is optional and must not delay the 300. |
| Authorship | Bilingual human contributors writing from bare fact tuples (§3). **Not templates, not the v8 generators, not machine translation, not paraphrases of existing questions.** |
| Gold | Human legal annotation (§4): gold issues + gold facts + gold `expected_sections` with act + section + rationale per section. |
| Storage (reserved path, file does not exist) | `data/human300/human300.jsonl` (300 gate items) + `data/human300/human300_reserves.jsonl` (30) + `data/human300/human300_quarantine.jsonl` (quarantined items, §4.4) + `data/human300/manifest.json` (counts, SHAs, annotator agreement, leakage report). The directory does not exist yet; creating it with anything but the finished, leakage-checked set is forbidden. The set is never placed under `test-bank/` (that directory carries the sealed refusal) and never under `data/synthetic_v8/` (it must never be ingestible as training data). |
| Version | v1.0 on delivery; any later correction is a new version with a changelog, never a silent edit to v1.0. |

### §1.1 Why 100 per language (statistical basis, from the 70% plan)

An observed **80/100 gives a two-sided 95% Wilson lower bound of 71.1%**; 70/100 gives only 60.4%. That is why the ≥80%-per-language gate stands and the ≥75%-overall / ≥70%-per-language relaxation was rejected. A simultaneous (Bonferroni-adjusted) gate across three languages would need ~81/100 per language — the design keeps the filed 80/100 bar and reports the Wilson interval per language alongside the count, so the statistical strength is visible rather than assumed. The sealed sets are too small to establish a population-level 70% guarantee (Fresh-20 14/20 → Wilson 48.1–85.5%; Kannada-8 6/8 → 40.9–92.9%); the Human-300 gate partly addresses that, and partly is all it claims to do.

## §2 — Stratification (per language, n = 100)

### §2.1 Primary strata (per language)

Adapted from the 70% plan §5 composition (single 35 / multi 25 / indirect 15 / contrasts 15 / out-of-scope 10), re-weighted on Lane D's measured failure analysis — multi-issue is the dominant failure mode, so it takes the largest share.

| Stratum | n/lang | Shape | Justification (Lane D / A / B — all verified by Lane F) |
|---|---|---|---|
| S1 — Single-issue, direct ask | 25 | One relief, plain words, ≤25 words typical | The system is reliable here (16-Q passes are all single-issue/≤3 sections; Brutal C2/C4 15/20). This stratum is the floor: if S1 fails, nothing else matters. |
| S2 — Multi-issue narrative | 35 | 2–4 requested issues, 40–120 words, backstory + facts | **Largest failure cluster.** Brutal C1 25/30 fail; 16-Q 8/8 fails are multi-section (5/8 GT≥4); Kaanoon 10/22 fails multi-GT; Brutal GT≥3 fails 41 vs passes 9, GT≥4 fails 25 vs 1. Lane A gold averages 4.6 sections/question. |
| S3 — Indirect / colloquial / paraphrase | 15 | The ask in layman words with **no legal keyword** for at least one issue ("stay with me", "they changed the lock", "how much money can I get every month?") | Brutal C14 paraphrase 8/12 fail (fails avg 28.2 words vs 12.2 passes); only 2/116 Brutal fails contain the literal word "custody" vs 6 passes — the model keys on the word, not the concept. Lane A C1: 24/52 misses are extractor misses on plain phrasing. |
| S4 — Contrast shapes | 15 | Negation, role reversal, proceeding-mention, incidental mention, quantum-only (see §2.3 quotas) | Brutal C7 negation 10/16 fail; C8 role reversal 8/12; proceeding-mention predicts failure 30/116 fails vs 8/114 passes (Lane F correction of Lane D's 26/7); C9 incidental money/gold 8/16; C12 quantum 6/8. Kaanoon: proceeding mentioned in 10/22 fails vs 0/6 passes; mean words 125.0 fails vs 51.0 passes. |
| S5 — Out-of-scope / genuinely ambiguous / no relief sought | 10 | General legal-information questions, hypotheticals, someone else's case, succession/procedure asks with no family-law remedy | Kaanoon empty-GT: classifier 2/7, rule-based 4/7 — the model over-fires on "mentions family law, requests nothing". Brutal C10 out-of-scope 12/12 (classifier) shows the shape is learnable. Lane A A23/A24 correctly return [] — the set must keep rewarding that. |

Sums to 100 per language. Strata are assigned by the **authoring brief**, not post-hoc by the question text: the brief states the stratum, and the coverage audit (§5.4) verifies the delivered counts from the briefs, not from a classifier's reading of the text.

### §2.2 Issue-appearance targets (appearances, not items — one item carries several issues)

Minimum appearances per language, and overall (×3). Coverage across all 11 legal issues is required; the table is the floor, not the exact count.

| Issue family | Per lang (min) | Overall (min) | Why this weight |
|---|---|---|---|
| Maintenance (incl. interim hma-24, enforcement bnss-144-3/146, variation) | 30 | 90 | Most-missed on Brutal (bnss-144 missed 24, pwdva-20 missed 23) and most over-fired on Kaanoon (each extra ×15, never a miss). The pair paradox (Lane F G5) must be measurable per language. |
| Custody (incl. third-party, under-five, interim) | 25 | 75 | Kaanoon custody 0/5; all 5 Kaanoon silences expect the custody triple; Brutal gwa-1890 missed 17. |
| Residence / lockout / protection (pwdva-17/18/19) | 25 | 75 | Most-missed section family: Brutal 18+22+18 = 58 section-misses; 16-Q 13; H4 (19 words, pure residence triple) silent. |
| Divorce (contested, mutual consent, judicial separation, nullity, restitution) | 25 | 75 | Kaanoon divorce 1/5; gated-in-GT hma-13 ×9 (divorce_asked not supported though the question says "I want a divorce"); hma-13b→hma-13 confusion ×3; frozen sole miss is the same collision. |
| Stridhan / joint property | 20 | 60 | Brutal C3 8/20 fail (miss bns-316 7); Lane A hma-27 fired 1/6 gold cases; Lane B hma-27 0/13. Cross-language routing consistency is itself a measured property (OD-3). |
| Domestic violence: protection, monetary relief, compensation (pwdva-18/20/22) | 20 | 60 | pwdva-20/pwdva-22 boundary is quarantined (Q-M6ii); pwdva-18 gate misfires both ways (Lane B F-B4). |
| Personal law, non-HMA (Muslim / Christian / Parsi / SMA / FMA) | 10 | 30 | **Dangerous failure, not just silence:** Lane A 0/11 personal-law sections emitted (Lane F correction of 0/15), all 5 questions defaulting to HMA sections; Lane B SMA 0/3 with explicit "Special Marriage Act" in the text. Wrong-act routing must be counted, not averaged away. |
| Parent / senior-citizen maintenance; adoption; child marriage; birth registration (scope sections) | 10 | 30 | Lane F G10: 55 oracle drops + 20; Lane A FN jj-adoption-s61, pcma-2006-s3, rbd-1969-s13, mwpsc-4, hama-19; 34 sections never expected in the corpus. |
| Out-of-scope / no-relief (S5) | 10 | 30 | = S5. Gold is empty (`expected_sections: []`) with an explicit no-requested-issue label. |

Check: appearances sum to 240 per language across 100 items → mean 2.4 issues/item, consistent with S2 at 35% × ~3 issues plus singles. If the delivered set averages <2.0 issues/item, the multi-issue stratum was under-authored and the set is rejected at audit (§5.4).

Per-section floors (overall, 300 items): every section that appears in Lane A/B gold or in the top-missed tables must appear ≥5 times as gold across the 300 (bnss-144, pwdva-17/18/19/20/22, hma-13/13b/24/25/26/27, hmga-1956-s6, gwa-1890, bns-316, welfare-principle); rare-but-real sections (hma-9/10/11, bnss-144-3/146, sma-23/27, mwprda-1986-s3/s4, hama-19/20, mwpsc-4, jj-adoption-s61, pcma-2006-s3, rbd-1969-s13) ≥3 times each. Sections that are un-emittable by construction today (pwdva-21/23, sma-36/37/38 STAGED, pwdva-31 absent from the registry — Lane A finding 4) may still be gold where they apply: they measure the ceiling, and golding them is how the set proves the gap instead of hiding it. Their counts are reported separately as "gold-unemittable" items.

### §2.3 Cross-cutting shape quotas (per language — these overlap the strata, they do not add to 100)

Each quota is a minimum count of items carrying that shape, counted from the briefs:

| Shape (the system currently fails) | Min/lang | Evidence |
|---|---|---|
| Proceeding mentioned (pending / filed / being filed / order / decree / in court) | 15 | Proceeding-mention predicts failure ~3.7× (30/116 vs 8/114, Lane F corrected); Kaanoon 10/22 fails vs 0/6 passes mention one; gated-in-GT misses are all proceeding-fact failures (`divorce_asked`, `proceeding_pending_hma`, `being_filed`). At least 5 of the 15 must be "being filed / will file" (the D1-A boundary), 5 pending, 5 existing-order/enforcement. |
| Paraphrase without legal keywords (≥1 issue expressed with no legal term) | 15 | = S3. At least 5 must be custody-without-"custody" ("stay with me / remain with me / take my child"). |
| Negation / contrast ("I do not want a divorce", "we have no children", "not yet filed", "I want X, not Y") | 10 | C7 10/16 fail; Lane A negation blindness verified (A06/A24: `child_fact`/`minor_child`/`school_fees_fact` supported on "no children"). At least 3 must be divorce-negation (H6 shape). |
| Role reversal (male claimant; third-party claimant — grandmother/uncle/father-in-law as claimant or respondent) | 8 | C8 8/12 fail (male claimant read as female; extra pwdva-20 ×5); Lane A A04 grandmother, A10/A18 father claimant; v4.3 custody gate needs claimant_role "other", which no extractor emits. |
| Incidental mention (an issue mentioned but NOT requested — e.g. "my sister also wants custody") | 8 | C9 8/16 fail; Lane D Tier-1 spec requires 150 such records in training — the holdout must be able to measure whether that training worked. |
| Quantum-only ("how much money can I get every month?") | 5 | C12 6/8 fail; H9 (11 words, pure maintenance pair) silent. Short is not easy. |
| Long narrative, 61–120 words, with dates + third parties + backstory | 20 | Kaanoon-shaped: fails mean 125.0 words vs passes 51.0; >60 words in 15/22 fails vs 1/6 passes. (The other 80 per language split short ≤25 words: 30, medium 26–60: 50 — Brutal shows short questions fail too, 46/116 fails ≤20 words, so short items are not free passes.) |
| Child age stated explicitly (under-5 vs over-5) | 10 | The hmga-1956-s6 under-five residual is the largest oracle gap (616 adds; 349 sole-cause, +9.05pp — Lane F §1.3 C12). At least 5 under-5, 5 over-5, across claimant roles. |
| Demand made vs not-yet-made (stridhan) | 5 | C5 perfect separation in the corpus (all 70 bns-316 adds have `demand_made` denied); the holdout must test the distinction in layman words, not in the corpus's annotation. |

### §2.4 Difficulty tiers (reported, not a separate stratum)

Report exact-match per language sliced by tier, so a gate pass cannot hide a tier collapse:

- **T1 — Direct:** S1 items. Expectation: highest exact rate; a T1 failure is an extractor failure.
- **T2 — Composed:** S2 items. Expectation: the binding tier (see §2.1).
- **T3 — Adversarial:** S3 + S4 items. Expectation: lowest exact rate; the diagnostic tier.
- **T4 — Out-of-scope:** S5 items. Scored as exact (empty prediction on empty gold) plus a separate empty-GT FP rate (§6.3).

No tier has its own pass bar — the bar is per language overall (§6.4) — but a per-language pass with any tier below 50% exact must be flagged in the G5 report as a qualified pass, with the tier named.

## §3 — Authoring plan

### §3.1 Who writes (and who does not)

| Role | Who | Count / cap |
|---|---|---|
| EN authors | Bilingual contributors writing native English layman questions (Karnataka context) | ≥3 authors; no author writes >25 items of a language's 100 |
| Kannada-script authors | Native Kannada speakers writing in Kannada script | ≥3 authors; same 25-item cap |
| Roman Kannada authors | People who actually text/chat in Roman Kannada (not transliterators) | ≥3 authors; same 25-item cap. **Roman items must be authored directly in Roman Kannada, never transliterated from Kannada script** — transliteration produces a register nobody speaks, and the v8 F5 finding already shows EN/KN label routing diverging by language. |
| Legal annotators | §4 | ≥2 per question, independent |
| Adjudicator / legal reviewer | One qualified reviewer (see §4.3) | 1 (+ panel fallback) |
| Coordinator (owns the build) | Parent orchestrator / merge-lane owner | 1 |

**Who does not write:** the training pipeline, the v8 generators, any LLM, the agent that built the corpus, Nivedh himself (he is the requester, not an independent author), and anyone who has seen the sealed sets, the training templates, or the classifier's predictions. Authors must not have seen the v8 templates, the Kaanoon/Brutal/16-Q questions, or the Lane A/B questions (§5.2). If an author has seen any of those, they are excluded or, at minimum, their items are leakage-checked harder (§5.1) and the exposure is filed.

**Recruitment is the critical path** (§7). No authoring starts until ≥2 authors per language are contracted; the third per language may join during authoring, but their items are still capped at 25.

### §3.2 Method: briefs first, prose second (learned from Lanes A/B)

Lanes A and B authored the right way round: a story with concrete facts, then gold with a one-line rationale per section, then a cause hypothesis. This design keeps that shape and formalises it:

1. **The coordinator issues scenario briefs** — bare fact tuples, one per item: requested issues (2–4 for S2, 1 for S1), facts (claimant/respondent roles and relations, child ages, amounts in ₹, durations, proceeding status, polarity of each key fact, incidental mentions, the stratum and shapes from §2), and the language. A brief is ~10 lines. Briefs are the unit of stratification: the quota audit counts briefs, not post-hoc readings of prose.
2. **The author writes the question from the brief only** — in layman voice, as the person would actually ask it (a message to a helpline, a question to a lawyer friend, a forum post). The author never sees the gold sections; the brief contains facts, not section ids.
3. **The author returns:** the question text + a one-line "what I was asking for" note (in their own words, for the annotators to sanity-check intent — not a label).
4. **Briefs are language-unique.** A brief id (e.g. `BR-EN-014`) belongs to one language. The parallel diagnostic (§1) uses its own brief ids (`BR-PAR-01…10`), never the gate briefs.

### §3.3 Authoring guidelines (the sheet given to every author)

- **Layman voice, always.** Write as the person, not as a lawyer. No act names, no section numbers, no legal terms in the text — **except** (a) the personal-law stratum, where naming the Act/marriage ("married under the Special Marriage Act", "I am a Muslim woman") is the point of the item, capped at the §2.2 quota; (b) words a layperson would actually use ("divorce", "maintenance" as a plain word is allowed; "restitution of conjugal rights", "stridhan", "shared household", "welfare principle" are not — they are the banned list for the paraphrase stratum, §3.4).
- **Concrete facts, always.** Every question must state enough facts to decide it: who is asking (relation, sex where it matters), child ages in years, money amounts in ₹ (or "no income", "earns X"), durations ("left 2 years ago", "married in 2019"), proceeding status ("case going on since 2023", "not filed anything yet"), place (Bengaluru / Mysuru / Hubballi / Belagavi / Mangaluru — Karnataka settings, matching the user base), and what the person wants, in their words.
- **Fictional, always.** Invented names, invented facts, no real person's case, no real litigant, no case details copied from news or from any question bank. If a story resembles a real case the author knows, it is rewritten until only the legal shape remains.
- **Length bands per brief:** short ≤25 words (30/lang), medium 26–60 (50/lang), long 61–120 (20/lang). No item over 150 words — beyond that the item tests reading stamina, not law.
- **One question per item.** No multi-part lists of sub-questions; the ask must be a single coherent request (even when multi-issue — Lane A A25 is the model: one story, many wants, one question).
- **Negation and modality must be explicit in the text** where the brief requires them ("I do not want a divorce", "he has not given a single rupee", "we have no children", "I might file") — the annotators gold the polarity from the text, and the text must actually carry it.
- **Roman Kannada:** write as you text — natural code-mixing with English loanwords is allowed and expected (that is how Roman Kannada is actually used), but an item must not depend on a single English loanword for its only signal; at least one issue per Roman item must be expressed in native Roman words. (Lane B showed loanword-only signal is luck, not understanding.)
- **Kannada script:** full sentences, natural register; no transliterated English legal terms in Kannada script where a Kannada word exists.

### §3.4 Ban-list rotation (paraphrase discipline)

For **≥40% of items** (all of S3, plus a rotating share of S1/S2/S4), the brief forbids the canonical term for at least one issue in the item: `custody`, `maintenance`, `divorce`, `stridhan`, `restitution`, `shared household`, `welfare`, `alimony`, `guardian`. The author must express that issue in plain words ("my children should stay with me", "money every month for us", "end this marriage", "my gold back"). The ban is recorded per item in the manifest (`banned_terms: [...]`) so the paraphrase quota is auditable. The other ≤60% may use ordinary layman legal words ("divorce", "maintenance") — banning them everywhere would make the set unrepresentative of how people actually ask.

### §3.5 Throughput and owner

| Phase | Effort estimate | Owner |
|---|---|---|
| Brief writing (330 briefs, ~10 lines each) | ~25–35 coordinator-hours (briefs are the stratification; rushing them breaks the quotas) | Coordinator |
| Authoring (330 items, 20–30 min each incl. revision) | ~110–165 author-hours total; with 9 authors at ~5 h/week → **3–4 weeks** | Authors; coordinator QA |
| Author QA + revision round (every item read once by the coordinator for guideline compliance — not for gold) | ~15–20 coordinator-hours | Coordinator |
| Annotation (§4) | ~10–15 min per annotator per item → ~110–165 annotator-hours total (2 annotators × 330) → **2–3 weeks** at ~10 h/week each | Annotators |
| Adjudication (§4.3) | ~2–4 h/week for 2–3 weeks, concentrated on disagreements | Legal reviewer |
| Leakage + manifest + lock (§5) | ~1–2 agent-days once the set is delivered (scripted checks + manual review of hits) | Coordinator / agent |
| **Total calendar time, realistic** | **5–7 weeks from recruitment to locked v1.0** (authoring and annotation overlap by language: EN can annotate while KN is still authoring) | — |

Throughput is an estimate for planning, not a promise: the first 30 items (10/language) are a **pilot batch**, reviewed end-to-end (brief → text → annotation → agreement) before the remaining 300 are authorised. If pilot agreement (§4.5) misses its target, the guidelines and briefs are fixed first — the pilot's items are re-briefed or dropped, not carried forward with known defects.

## §4 — Legal annotation plan

### §4.1 What is annotated (per question, by each annotator independently)

| Field | Content |
|---|---|
| Gold issues | The 11 issue intents, each `requested` / `incidental` / `denied` / `uncertain` — requested vs incidental is a first-class distinction (Lane D: clause supervision is the known risk; the question-level label must never be copied onto all clauses). |
| Gold facts | The 28 v8 fact keys, each `supported` / `denied` / `unknown`, with an evidence span (character offsets into the question text) for every `supported`/`denied` fact. A fact without a span is not gold — this is the same discipline the v8 schema enforces, and it is what makes the gold auditable. |
| Gold `expected_sections` | Substantive section ids only (Kaanoon gold style: no `proc-*` / `doc-*` companions), each with **act + section + one-line rationale** ("hma-27 — disposal of property/stridhan inside the pending HMA proceeding, D1-A satisfied"). |
| `section_context` | Per section, the `applies: true/false` context entry the v8 schema requires — a section in `expected_sections` without a matching context entry (or vice versa) is a schema error, not a judgement call. |
| Empty-gold items | `expected_sections: []` + `no_relief_sought: true` + rationale (why no section applies). Empty gold is a deliberate, counted outcome (§2.1 S5), never a default for "hard to annotate". |
| Ambiguity flag | `ambiguous: true` + note, where the text genuinely does not determine the answer (e.g. proceeding status unclear). Ambiguous items are adjudicated (§4.3); if still ambiguous after adjudication, the item is quarantined (§4.4), not forced. |

**Annotators are blind:** they never see classifier predictions, rule-based outputs, or each other's annotations. They work from the question text + the author's "what I was asking for" note only. They do not see the scenario brief (the brief states the intended facts; the gold must be derivable from the text as written — if the text does not carry a brief fact, the gold follows the text, and the item is flagged for re-briefing or rewrite).

### §4.2 Annotators

- **≥2 independent legal annotators per question.** "Independent" means no shared draft, no discussion before both annotations are filed. Annotators should be legally qualified (law graduates / practitioners / family-law researchers) — a layperson cannot gold sections. At least one annotator per language must read that language natively (Kannada-script and Roman Kannada annotation cannot be done from an English translation — that would re-introduce the translation-sibling problem).
- **Gold conventions ratified BEFORE annotation starts** (filed in the manifest, not decided per item). Decided conventions (adopted from the lanes, to be ratified by the legal reviewer):
  - **D1-A:** `hma-27` only when an HMA proceeding is pending or being filed together with the claim (user decision 2026-11-27, verified from FAO (FC) 29/2022). Lane A/B gold follow this uniformly.
  - **`gwa-1890` convention:** adopt the Lane A convention — `gwa-1890` is the guardianship-appointment route (third-party / non-HMA / removal-abroad / interim), **not** a universal custody companion. (Sensitivity filed by Lane A: 7/32 vs 4/32 exact depending on the convention. The reviewer ratifies or replaces this before annotation; either way the choice is filed and applied uniformly.)
  - **`welfare-principle`:** included in gold where custody is decided on welfare (Kaanoon gold style; Lane A convention). Lane B excluded it — the reviewer picks one, files it, and all annotators follow it.
  - **`pwdva-12`:** gold only when the story explicitly asks what DV case/application to file (Lane B convention).
  - **Parent vs sub-section:** `bnss-144` vs `bnss-144-3`/`bnss-146` granularity follows Q-BNSS-SUBSECTION until decided (§4.4) — items turning on it are quarantined, not golded by guess.
- **Annotator calibration:** before the main batch, both annotators independently annotate the same 15 pilot items; disagreements are discussed with the adjudicator and the conventions are clarified in writing. The pilot agreement is the first IAA measurement (§4.5).

### §4.3 Adjudication procedure

1. **Agree → gold.** If both annotators produce identical `expected_sections` (and agree on issues/facts to the §4.5 tolerance), the annotation is gold. Minor rationale wording differences are not disagreements.
2. **Disagree → adjudicator.** A qualified legal reviewer (not one of the two annotators) reads the question + both annotations + rationales and decides: picks one, merges them (e.g. A has the sections right, B has a fact polarity right), or writes new gold with a rationale. The adjudicator's decision + reasoning is filed per item (`adjudicated: true`, `adjudicator_note`).
3. **Adjudicator disagrees with both → panel.** Both annotators + adjudicator confer; if they converge, that is gold with a panel note; if they do not converge, the item is **quarantined** (§4.4).
4. **No silent changes.** Every adjudicated item keeps all three versions (A, B, final) in the manifest record. Gold is never edited after locking without a version bump and a changelog entry.
5. **Throughput guard:** if >30% of items in any language need adjudication, annotation stops — the conventions or briefs are unclear, and fixing them is cheaper than adjudicating 100 items one by one. (The pilot batch is the early warning for this.)

### §4.4 The 18 open legal questions — quarantine, never force

Any Human-300 item whose gold depends on an undecided question is **quarantined, not forced**: it is tagged `gold_status: "quarantined-<qid>"`, moved to `human300_quarantine.jsonl`, excluded from the 100/language gate counts, and replaced by a fresh reserve item on a decided shape. When the question is later decided, the quarantined item is re-golded under the decision (or dropped if the decision makes it unanswerable) and may enter a future version — never silently into v1.0.

The 18 (4 quarantined clusters from `docs/hardcore/pg2-legal-questions.md` + 10 residual questions from the same file + 4 from Lane F §6):

| # | Question | Quarantine trigger (an item is quarantined if its gold turns on…) |
|---|---|---|
| Q-STR | Stridhan (solely-owned) within HMA s.27 at all, or bns-316 alone? (355 corpus records quarantined) | stridhan + pending HMA proceeding, where s.27 vs s.316 is the decision |
| Q-F5E2 | Property acquired *during* marriage within s.27 ("presented at or about the time of marriage")? (262 records) | joint property acquired during (not at) marriage + pending proceeding |
| Q-M2 | bnss-144 in parallel with hma-24 interim maintenance inside a pending HMA proceeding? (81 records) | interim maintenance asked inside a pending HMA proceeding |
| Q-M6ii | pwdva-20 without pwdva-22 when DV-injury compensation is asked? (250 records) | DV-injury compensation asked (s.20 vs s.22 boundary) |
| Q-LOCKOUT-18 | Lockout alone (no violence) → pwdva-18, or residence-only? | lockout + residence, no violence, where s.18 is the decision |
| Q-CHILD-S18 | Violence against the child → claimant's s.18, or custody/welfare only? | violence against the child (not the claimant) |
| Q-THREAT-LOCKOUT | Threat of lockout annotated as lockout? | threat-only lockout ("he threatens to throw me out", no actual lockout) |
| Q-RES17 | s.17 listed only when the shared-household right itself is at issue? | residence-only ask where s.17's presence is the decision |
| Q-GWA-HMA26 | Both gwa-1890 and hma-26 for HMA-pending custody, or supersession? | custody inside a pending HMA proceeding where both sections are candidates |
| Q-BNSS-SUBSECTION | Parent bnss-144 acceptable, or must the sub-section (144(3)/146) be emitted? | arrears enforcement / variation of an existing maintenance order |
| Q-PENDING-HMA-13 | Reliefs inside a pending HMA proceeding: hma-13 + reliefs + bnss-144 in parallel? | any relief asked inside a pending HMA proceeding where parallel bnss-144 is the decision |
| Q-PARENT-MAINTENANCE-ROUTE | Parent maintenance: bnss-144 vs mwpsc-4 / hama-19? | maintenance claimed by/for a parent (not a spouse/child) |
| Q-PWDVA-12 | s.12 application listed as a section? | a DV application/filing ask where s.12's listing is the decision |
| Q-LOCKOUT-S20 | Can a lockout ever trigger pwdva-20? | lockout as the sole signal for monetary relief |
| Q-PROTECTION-ASK-KEY | `protection_asked` / pending-DV-proceeding fact key (schema question) | protection asked with no violence/lockout signal in the text |
| Q-CHILD-AGE-KEY | Child-age fact key + mother+0–5 convention (137 expect / 80 do not) | custody of a child under five where hmga-1956-s6 is the decision |
| Q-ECONOMIC-ABUSE-KEY | Dedicated economic-abuse fact key (PWDVA s.3 Expl. I(iv))? | economic control (wages taken / bank access blocked) as the DV signal |
| PC-5 | Is hma-13b a distinct emittable section or a variant of hma-13? | mutual-consent divorce (hma-13b vs hma-13) |

**Design consequence:** the briefs must be written so the *majority* of items avoid these triggers — the set is a measurement instrument, not a referendum on undecided law. Target: **≤10 quarantined items per language** (≤30 total); if quarantine exceeds that, the briefs were written too close to the open questions and are re-balanced. Quarantined items are not failures of the set — they are the set correctly refusing to pretend the law is settled.

**Also quarantined (not one of the 18, but the same rule):** any item whose gold would require a section id that does not exist in the 83-section registry (e.g. PWDVA s.31 — Lane A finding 4), or a section that is STAGED/unwired (sma-36/37/38) *where the wiring, not the law, is the question*. Where the law is clear and only the wiring is missing (sma-36/37/38 for an SMA interim ask), the item is golded with the section and flagged `gold_unemittable: true` (§2.2) — it measures the ceiling. Where the *law* is undecided, it is quarantined. The distinction is filed per item.

### §4.5 Inter-annotator agreement targets

Measured on the pilot (15 items) and then on the full set, **before adjudication**:

| Measure | Target | Action if missed |
|---|---|---|
| Section-set exact agreement (both annotators' `expected_sections` identical) | ≥80% of items | Below 80%: stop, clarify conventions, re-annotate the pilot; do not proceed to the main batch on a 70% agreement. |
| Mean per-section Cohen's κ (over sections appearing ≥3 times) | ≥0.75; no section below 0.60 | A section below 0.60 κ is a convention problem — adjudicator writes a ruling for that section before further annotation. |
| Issue-level agreement (requested vs not) | ≥85% per issue | Below: the briefs are ambiguous about what is requested vs incidental; fix the briefs. |
| Critical errors | **0 tolerated** in final gold (wrong person, flipped polarity, wrong Act, wrong section where the law is settled) | Any critical error found in audit fails the whole scenario family (all items from that brief family are re-annotated, not patched one by one) — the hardcore plan B-07 rule, applied here. |
| Adjudication rate | ≤30% of items per language (§4.3 step 5) | Above: stop and fix conventions/briefs. |

Agreement is computed by script from the filed A/B annotations (part of the manifest build, §5.4) and reported in the G5 pre-run report. Post-adjudication agreement is 100% by construction and is never reported as IAA.

### §4.6 Dual-verifier / oracle check on gold (not a gold override)

After adjudication, every item is run through the graph oracle on its gold labels (the F4 runner path, `run_corpus_oracle_v43.py` conventions: OD-2 harness encoding, `normalize_record` polarity→state). Items where oracle output ≠ gold are flagged `oracle_mismatch: true` with the diff — **they are kept**. The mismatch is a graph-gap measurement, not an annotation error: the oracle ceiling on corpus labels is 52.76%, so a substantial mismatch rate is expected and informative. What the check *does* catch: gold that is internally inconsistent (a section with no supporting fact, a fact with no span, an `expected_sections` entry with no `section_context`). Those are fixed before locking. The oracle-mismatch rate is reported in the manifest as a property of the set, never used to edit gold to match the graph (Lane F §5 rule 1: no silent label changes to match the graph).

## §5 — De-duplication and leakage rules

The bar is the same as the corpus ingest bar (hardcore plan §2.8 / §2.9), applied to the holdout in both directions — the holdout must be clean *of* the training data and the training data must stay clean *of* the holdout.

### §5.1 The checks (all must pass before the set locks)

| Check | Bar | Tool / method | Vs what |
|---|---|---|---|
| Word 8-gram overlap | **0 shared 8-grams** | `scripts/check_ngram_leakage.py` (ingest tokenizer: split on whitespace/punctuation, lowercased — Kannada-safe, see that script's note on why `\w` shreds Kannada) | Train/dev files (`data/synthetic_v8/train.jsonl`, `dev.jsonl`, post-F4 corpus) |
| Word 8-gram overlap | **0 shared 8-grams** | Same script, refs extended to include the holdout | Kaanoon-28, Brutal-230, 16-Q |
| Word 8-gram overlap | **0 shared 8-grams** | Same script, refs extended | **Lanes A/B authored questions (72 items)** — they are seed/evaluation material, and a Human-300 item that re-uses one is not independent |
| Word 8-gram overlap, within-set | **0 shared 8-grams** between any two Human-300 items | Same script, holdout vs itself | Prevents two authors writing the same question twice |
| Cosine similarity (TF-IDF) | **max < 0.80** (the stricter ingest bar; the G0 bar is 0.90 — 0.80 governs) | Same script | Every pair above; any hit ≥0.80 is manually reviewed and one item rewritten |
| Sealed overlap | **0 shared 8-grams, hash-only** | `scripts/check_ngram_leakage.py --sealed-index <index>` | The sealed blind hash index — **never opening sealed text**. The index is built once by a trusted operator (coordinator) from the sealed files; if the index file does not exist, the sealed check is reported QUEUED (exit 2) and the set is **not locked** until the trusted run completes. Lane agents never build the index. |
| Scenario-family leakage | **0 violations by id join** | Brief-id join (§5.3) | No Human-300 brief id, scenario id, or (family + lang + label tuple) appears in train/dev |
| Near-duplicate paraphrases | **trigram overlap < 0.55** across items sharing a scenario family | Same as the corpus rule (hardcore plan §2.8) | Within-set; also vs train/dev paraphrase siblings |
| Translation-sibling leakage | **0** | Brief-id join + manual review | No item is a translation of another Human-300 item in another language (§5.3) |

**Disposition of a hit:** the item is **rewritten from a new brief** (new facts, new wording), never patched by swapping a word to dodge the 8-gram. A rewritten item is re-annotated and re-checked. The leakage report in the manifest lists every hit found and its disposition — a clean report with zero hits is expected; a report that was never run is a failed gate.

### §5.2 Author-exposure rule

Authors must not see the training templates, the Kaanoon/Brutal/16-Q questions, the Lane A/B questions, or the sealed sets. The coordinator records a per-author exposure declaration in the manifest (`seen_templates: false`, etc.). If an author has seen any reference set, their items are flagged and receive manual near-duplicate review against that set even if the mechanical checks pass. This is a trust rule with a mechanical backstop, not a mechanical rule alone.

### §5.3 Brief-id discipline (the join that makes independence checkable)

- Every Human-300 item carries `scenario_brief_id` (e.g. `BR-EN-014`). Brief ids are unique per language and never reused across languages.
- The manifest build joins brief ids against train/dev `scenario_family_id` / `scenario_bundle_id` — any join hit is a leakage failure, not a warning.
- Translation-sibling check: for every pair of items in different languages with the same issue multiset and the same stratum, a bilingual reviewer confirms they are independent scenarios (different facts, different story), not translations. The check is sampled (all pairs sharing ≥3 gold sections) rather than exhaustive — full pairwise review of 10,000 cross-language pairs is not feasible, and the brief-id discipline is the primary guard.

### §5.4 Lock audit (before v1.0 is declared)

The manifest build verifies and files: 300 + 30 counts by language/stratum/issue/shape (§2 quotas, all met or explicitly waived by the coordinator with reasons); IAA numbers (§4.5); leakage report (§5.1, all bars pass or QUEUED-sealed resolved); quarantine list with per-item qid (§4.4); gold-convention sheet (§4.2); oracle-mismatch rate (§4.6); author-exposure declarations (§5.2). **If any quota is missed by >2 items in a language, or any leakage bar fails, v1.0 does not lock** — the set is repaired (rewrite/replace from reserves) and re-audited.

## §6 — Eval integration

### §6.1 Where it plugs in: a sibling harness, not a change to the sealed refusal

- **Do not modify `tests/integrated_backtest.py`'s sealed refusal** (it refuses any sealed suite/path; `tests/recall_eval.py` refuses any path containing `sealed`/`test-bank`). The Human-300 harness is a **sibling**: `tests/human300_backtest.py` (to be built at G5 time by the coordinator — not in this design lane), which:
  - imports the contract-C1 entry point `src.laya_integrated.run_question` (the same function `integrated_backtest.py` calls once per question, and the function Lanes A/B ran their authored questions through);
  - reuses `tests/recall_eval.py::score_predictions` for section-set scoring (exact = predicted set == expected set; it already handles `_expected_sections`, per-language and per-issue exact rates, per-section FP/FN counters, and silence counts);
  - reads the holdout from a path supplied on the command line (default `data/human300/human300.jsonl`), and **refuses to run if the file is absent** (exit 2, "Human-300 not yet delivered — see docs/hardcore/gap-hunt-10x/human-300-design.md"), rather than inventing a path or falling back to another set;
  - **never references a sealed path** — no sealed suite, no sealed file, no sealed hash index is loaded by the eval harness (the sealed *leakage* check is a separate, trusted-operator step in §5.1, not part of scoring).
- **Scaffold shipped with this design:** `scripts/human300_eval_scaffold.py` — a minimal, dependency-free (stdlib-only) validator + scorer. It does **not** run the model: it validates a holdout file's schema and quota counts (`--validate`), and it scores a predictions file (`--score predictions.jsonl`, rows `{id, predicted_sections}`) into the §6.3 metrics with the §6.4 gates and exit codes. It exists so the metric definitions and gate logic are testable before the full harness is built, and so the G5 report format is fixed in advance. It contains no sealed path and no model call.
- **Modes:** the harness runs `--mode rule-based` on this VM and `--mode classifier|auto` on Colab/RTX with a frozen checkpoint (Lane B: classifier mode cannot run on this VM — no torch, no checkpoint; the G5 gate run is a GPU run, like the sealed run, and its checkpoint must be frozen before the run). Both modes are reported; the gate is evaluated on the **deployed mode** (the mode that would ship), with the other mode reported for diagnosis.
- **CLI (sibling harness, specified here so the G5 run is reproducible):**
  `python3 tests/human300_backtest.py --mode {rule-based,classifier,auto} --checkpoint PATH --lang {en,kn,kn_roman,all} --out results/human300_<mode>_<date>.json`
  Output: per-row `{id, lang, expected, predicted, exact, missing, extra, silent, latency_ms}` + the §6.3 summary + the gate verdict + git head + checkpoint SHA + holdout manifest SHA. The output file is the G5 evidence; a verbal "80/100" without the output file is not a gate pass.

### §6.2 What the harness must NOT do

- Never load, list, hash (at eval time), or print sealed text or sealed ids.
- Never tune thresholds, select a checkpoint, or pick a prompt based on Human-300 output (§6.5).
- Never write into `data/human300/` (the set is read-only at eval time; outputs go to `results/`).
- Never score the reserves as gate items (reserves are scored only in a separate, clearly-labelled diagnostic run if at all).

### §6.3 Metrics reported (every G5 report carries all of them)

| Metric | Definition |
|---|---|
| Exact per language | n/100 per language (the gate numbers) + overall n/300 |
| Wilson 95% interval per language | Lower bound alongside each count (§1.1) |
| Micro-P / micro-R / micro-F1 per language and overall | From `score_predictions` (TP/FP/FN over section sets) |
| Per-issue recall | Exact rate on items where the issue is `requested` (the `score_predictions` `issue_stats` convention) — reported for all 11 issues, per language where n ≥ 10 |
| Per-section FN/FP tables | Top-10 missed and top-10 extra sections, per language (Lane A/B format — the same tables that made the gap lanes actionable) |
| Silence rate | Empty prediction on non-empty gold, per language and overall (gate: ≤1.0% overall) |
| Empty-GT FP rate | Non-empty prediction on empty gold (S5 items), per language |
| Per-stratum / per-tier exact | §2.1 strata and §2.4 tiers, per language |
| Per-shape exact | Proceeding-mention, paraphrase, negation, role-reversal, incidental, quantum, personal-law, long-narrative slices (§2.3 quotas) |
| Fan-out fact recall | Recall ≥0.88 individually on `joint_property`, `coercive_eviction_or_lockout`, `residence_claim`, `custody_claim`, `minor_child` (70% plan §5 pre-sealed gate) — measured from Stage-1 head outputs on the G5 run, which requires the per-head prediction dump (Lane D §9: Run #1 dumped section outputs only, so head attribution was inferred, not measured — the G5 run must dump per-head predictions) |
| Latency | Mean per-question time (GPU run only; 15 s gate per the hardcore plan §3.7 G6 re-run list) |

### §6.4 Gates (G5 — ALL must pass before any sealed run is spent)

From the 70% plan §5 pre-sealed checklist and hardcore plan §3.7 G5 (the Val-500 ≥80% vs G1 ≥78% discrepancy in the hardcore plan is a frozen-set role dispute, already settled by DEC-2: frozen-500 is sanity-only, never a gate — it does not affect the Human-300 gates below):

| # | Gate | Bar |
|---|---|---|
| G5-1 | Exact per language | **≥80/100 in EACH of EN, KN, Kanglish** (no averaging across languages; no relaxation) |
| G5-2 | Overall exact | ≥80% (240/300) — implied by G5-1, stated for the report |
| G5-3 | Micro-R / micro-P | Micro-R ≥0.90 and micro-P ≥0.92 per language (micro-F1 ≥0.91) |
| G5-4 | Silence | ≤1.0% overall (≤3 silent items in 300) |
| G5-5 | Out-of-scope / negated-clause FP rate | ≤5.0% (on S5 + negation items) |
| G5-6 | Fan-out fact recall | ≥0.88 individually on the five high-fan-out facts (§6.3) |
| G5-7 | Graph oracle on validated scenarios | 100% exact on supported, unambiguous cases (the 70% plan evaluation hierarchy step — oracle on gold labels, §4.6) |
| G5-8 | Pre-sealed checklist order | Graph oracle → grouped OOF ≥75% exact → named contrast diagnostics → Human-300 → sealed. G5 is the last step before G6; a G5 run that skips an earlier step is not a valid gate run. |

**On failure:** no sealed run is spent. The failure report is filed (per-language counts, per-section tables, per-shape slices). The team fixes the *system* (data, extractor, graph — per the Lane F fix plan order, P0→P5), not the set. A G5 re-run after a fix is a new gate run on the same locked v1.0 — allowed, but see §6.5 for what it may not be used for.

### §6.5 The lock rule, operationalised (what "do not tune against it" means in practice)

- **Diagnosis is allowed, optimisation against it is not.** After a failed G5 run, the team may read the per-question miss list to *understand* failure classes (e.g. "residence triple missed on paraphrase items") and may fix the corresponding *system* capability in training data / the extractor / the graph, in the general form Lane D §6 specifies. The team may **not** add training records that paraphrase, answer, or target a specific Human-300 item; may not adjust a threshold to flip a specific Human-300 item; and may not change a prompt because a Human-300 item failed.
- **Item-level burn rule.** If a fix is ever targeted at a specific Human-300 item (its wording, its facts, its gold), that item is **burned**: removed from the gate set, replaced by a reserve item, and the burn is filed in the manifest changelog. The gate is then re-run on the repaired 300.
- **Set-level burn rule.** If thresholds, checkpoint selection, or data are tuned against Human-300 results as a whole (e.g. repeated G5 runs with a fix after each run, keeping the best), the set is burned as a holdout and a **fresh confirmation set** is required before G6. Practical guard: **at most two G5 gate runs per fix round, and a fix round must be justified by a failure class, not by the G5 score alone.** The coordinator enforces this; the run log (§6.1 output files) is the evidence.
- **Reserve replacement does not reset the lock.** Reserves were authored and annotated with the set, under the same process — swapping one in is not new tuning. But a reserve item that has itself been inspected during diagnosis is burned the same way.

### §6.6 Re-measure order (Lane F P6, with G5 inserted)

1. Re-run the F4 oracle after P1+P2 graph/fact-key fixes (expect 59.04% after P1 alone; 76.48% after P1+P2 if the (c) keys land with gold values).
2. Re-run Lane A (32) + Lane B (40) through the **classifier** path on Colab/RTX, plus Kaanoon-28, Brutal-230, 16-Q with per-head prediction dumps.
3. **G5: Human-300 gate run** (this document) — only after steps 1–2 and the pre-sealed checklist (G5-8) pass.
4. **Only then** re-touch the sealed sets (G6) — never before; the sealed 70% claim cannot come from the corpus-oracle run alone.

## §7 — Risks and blockers

### §7.1 What is needed before authoring can start (blockers)

| # | Blocker | Owner | Status |
|---|---|---|---|
| B1 | **Authors not recruited.** ≥6 bilingual contributors (≥2/language to start, 9 target) who have not seen the templates or reference sets. No authoring without them — the set cannot be written by the agent, the pipeline, or an LLM and still be a holdout. | Nivedh approves recruitment/budget; coordinator recruits | **Open — the critical path** |
| B2 | **Legal annotators not recruited.** ≥2 legally qualified annotators, at least one natively reading Kannada (script + Roman). | Nivedh / coordinator | **Open** |
| B3 | **Legal reviewer / adjudicator not appointed** — for adjudication (§4.3) and, critically, for the 18 open questions (§4.4). Until the reviewer exists, every item touching an open question is quarantined by default, and the set's effective size shrinks. | Nivedh / coordinator | **Open** |
| B4 | **Gold conventions not ratified** (§4.2: gwa-1890, welfare-principle, pwdva-12). Annotators cannot start without them; the pilot cannot calibrate without them. | Legal reviewer | **Open — decided in the pilot week, before the main batch** |
| B5 | **Sealed hash index not built.** The §5.1 sealed leakage check needs the blind index; only a trusted operator may build it. If it is missing, the set cannot lock (QUEUED). | Coordinator (trusted run) | **Open** |
| B6 | **GPU run for the G5 gate.** The classifier-mode G5 run needs a frozen checkpoint + Colab/RTX (no torch on this VM). Rule-based mode can be measured here, but the gate is on the deployed mode. | Nivedh (RTX) / coordinator (Colab) | **Open — needed at G5 time, not at authoring time** |
| B7 | **Kannada native-speaker check pipeline.** Every Kannada/Roman item needs a native-speaker read for naturalness (the C13 `kannada_check_needed` precedent, still open for the bank). This is part of author QA (§3.5), not a separate later step — but the checker must be a different person from the author. | Coordinator | **Open** |

### §7.2 Risks (even with the blockers cleared)

| Risk | Likelihood / impact | Mitigation in this design |
|---|---|---|
| Authors converge on the same few story shapes (e.g. every maintenance item is "husband stopped sending money") | High / medium — collapses the set's diversity and the §2 quotas become nominal | Briefs are the diversity mechanism (§3.2): 330 distinct briefs, written first, with per-brief shape quotas; the lock audit counts briefs; the pilot batch is the early check |
| Annotator disagreement is high on the quarantined-adjacent shapes (lockout/residence/stridhan boundaries) | High / high — the 18 questions exist precisely because these boundaries are unsettled | Quarantine, not force (§4.4); ≤10 quarantined/language target; conventions ratified in the pilot; adjudication-rate stop rule (§4.3 step 5) |
| Roman Kannada items drift into English-with-Kannada-words (Lane B's loanword-luck problem) | Medium / high — would make the Roman gate measure English leakage | §3.3 rule: at least one issue per Roman item in native Roman words; native-speaker QA; loanword-dependence flagged in the manifest |
| Leakage false positives from template sentences (Lane J: "i want my daughter to stay with me" ×78 in the corpus) | Medium / low — a Human-300 item sharing an 8-gram with a *template* is not leakage of the item's legal content, but the bar is 0 and the bar stands | Rewrite from a new brief (§5.1 disposition) — do not weaken the bar (the overnight plan §3.0 Lane F1 keeps the 0-shared-8-gram rule as-is for the same reason) |
| The set is used for tuning despite the lock rule (adaptive overfitting by repeated G5 runs) | Medium / high — silently converts the holdout into dev data and voids G6's meaning | §6.5 burn rules + run-count guard + run-log evidence; the coordinator, not the training lane, owns G5 runs |
| Authoring takes longer than 5–7 weeks (recruitment is slow, annotation is the bottleneck) | Medium / medium — delays G6, not a correctness risk | Pilot batch first; languages proceed in parallel and independently; EN can lock while KN is still annotating (per-language lock, with the gate run only when all three lock) |
| Gold includes sections the current graph cannot emit (pwdva-21/23, sma-36/37/38) and the G5 number looks "unfair" | Certain / low — it is the point: the set measures the ceiling | `gold_unemittable` flag (§2.2); report the exact rate with and without unemittable-gold items, but gate on the full count — excluding them would hide the gap |

### §7.3 What can be prepared now (no humans needed)

| Item | Status in this lane |
|---|---|
| This design document | **Done** (this file) |
| Author brief template + authoring-guidelines sheet (§3.2–§3.3) | Ready to draft from §3 — coordinator to produce the one-page author sheet + the 330-brief skeleton (stratum/shape quotas per brief id) |
| Annotation form / record schema (§4.1 + Appendix A) | Specified here; the JSONL schema + manifest fields are fixed — a form can be built from them without waiting for authors |
| Harness scaffold (`scripts/human300_eval_scaffold.py`) | **Done** — validate + score + gates, stdlib-only, no sealed paths, no model calls |
| Leakage wiring | `scripts/check_ngram_leakage.py` already supports refs + `--sealed-index`; the only change needed at delivery time is adding the holdout + Lane A/B questions to its ref list (a coordinator edit, not this lane's) |
| Pilot-batch plan (§3.5) | Specified: 30 items (10/language) → full pipeline review → then the remaining 300 |
| Per-head prediction dump requirement (§6.3) | Specified for the next training run (Lane D §9) — the runbook must dump per-head predictions or the G5 fan-out gate (G5-6) cannot be measured |
| Recruitment brief (who/what/pay — for Nivedh's approval) | Needs Nivedh's decision on sourcing + budget — **the single action that unblocks B1–B3** |

## Appendix A — Record schema (JSONL, one record per line)

```jsonc
{
  "id": "H300-EN-001",                 // H300-<EN|KN|RM>-<001..100>; reserves H300-<lang>-R<01..10>
  "lang": "en",                        // "en" | "kn" | "kn_roman"
  "text": "…",                         // the question, verbatim as authored
  "scenario_brief_id": "BR-EN-014",    // unique per language; never reused across languages
  "stratum": "S2",                     // S1..S5 (§2.1)
  "shapes": ["proceeding_mentioned", "paraphrase_no_keyword", "long_narrative"],
  "difficulty_tier": "T2",             // T1..T4 (§2.4)
  "banned_terms": ["custody"],         // §3.4 rotation, [] if none
  "gold": {
    "issues": {"maintenance": "requested", "custody": "requested", "...": "incidental|denied|uncertain"},
    "facts": {"money_fact": {"state": "supported", "span": [12, 45]}, "...": {"state": "denied|unknown", "span": null}},
    "expected_sections": ["bnss-144", "hma-26"],
    "section_context": {"bnss-144": {"applies": true, "rationale": "…"}, "hma-26": {"applies": true, "rationale": "…"}},
    "no_relief_sought": false
  },
  "gold_status": "final",              // "final" | "quarantined-<qid>" | "adjudicated"
  "gold_unemittable": false,           // §2.2: gold contains a section the current graph cannot emit
  "oracle_mismatch": false,            // §4.6: oracle(gold labels) != gold sections
  "annotators": {"a": "ann-01", "b": "ann-02", "adjudicator": "rev-01|null", "agreement_exact": true},
  "provenance": {"source": "human_written", "author": "auth-en-02", "created": "2026-12-..", "version": "1.0"}
}
```

Manifest (`data/human300/manifest.json`): counts by language/stratum/issue/shape; per-language IAA (§4.5); leakage report (§5.1, incl. sealed-index status and SHA); quarantine list with qids; gold-convention sheet (§4.2); oracle-mismatch rate; author-exposure declarations; file SHAs; version + changelog.

## Appendix B — Numbers this design rests on (all verified by Lane F, not re-derived here)

- Run #1 classifier: frozen 499/500, Kaanoon 6/28, Brutal 114/230, 16-Q 8/16; rule-based in the same harness: 258/500, 14/28, 215/230, 14/16. Real-set fails 146; classifier-only 128; both-fail 18; RB-only 13.
- Silence: 60/146 classifier fails (41%); Brutal silent 53, Kaanoon 5, 16-Q 2.
- Kaanoon: fails mean 125.0 words vs passes 51.0; proceeding in 10/22 fails vs 0/6 passes; 18/22 fails have zero TP (Lane F correction of Lane D's 15/22).
- Brutal: GT≥3 fails 41 vs passes 9; GT≥4 fails 25 vs 1; proceeding-mention 30/116 fails vs 8/114 passes (Lane F correction); C14 paraphrase fails avg 28.2 words vs 12.2 passes.
- Lane A (32 EN): 4/32 exact; gold 147 sections (avg 4.6); TP 95 / FP 43 / FN 52; personal law 0/11 (Lane F correction); hma-27 1/6.
- Lane B (40): KN 0/16 exact, 16/16 silent; Roman 0/16, 13/16 silent; EN 1/8; hma-27 0/13.
- Oracle ceiling (post-F4 corpus labels): 52.76% (2,035/3,857) — EN 39.0%, KN 59.3%, Kanglish 59.5%. The 30% pre-fix figure is a broken-feed lower bound (Lane F §2) and is never quoted as a ceiling.
- 70% target: NOT reached (sealed Fresh-20 7/20, Kannada-8 4/8). G5 (this set, ≥80% per language) is the gate before G6 (sealed re-run) may be spent.

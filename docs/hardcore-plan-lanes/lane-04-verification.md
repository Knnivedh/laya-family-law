# Lane 4 — Independent Verification (Laya Hardcore Fine-Tuning Plan)

- **Lane:** 4 (Independent Verification) — verification only. No lane file was edited. No training, no pushes, no accuracy claim.
- **Date:** 2026-11-29
- **Verifier method:** every claim below was checked by reading the file or running a check on this VM (grep / Python / `--help` / live Kaggle status). Sealed files were not opened (only their names, already stated in the task brief, were listed). No credential or API key appears in this report.
- **Sources:** `graph/laya-crpc-bns-section-decision-tree-v4.2.json` (83 sections / 121 nodes / 157 edges, `counts` field — reproduced), `data/synthetic_v7_1/schema.json`, sample train records, `src/laya_v7_classifier.py`, `src/laya_v7_graph.py` (`evaluate_stage2_v7`), `tests/recall_eval.py`, `tests/integrated_backtest.py`, all scripts named by Lane 3, the Kaggle wrapper + kernel directory.
- **Headline:** Lane 1 is the strongest lane (presence/missing calls reproduce almost exactly). Lane 2's examples are structurally sound but fail the graph-oracle test in 8 of 19 cases and have 0/79 correct span offsets. Lane 3's commands/flags/paths reproduce almost exactly, but its runbook cannot execute on Lane 2's v8 corpus as written — the loader and the smoke grouping both assume the v7.1 template shape Lane 2 deletes. Three of Lane 3's open items are closed by this verification (temperature scaling; see §3.5).

## Verdict counts (verified vs disagreed)

| Area | Checked | Agree | Disagree / flag |
|---|---|---|---|
| Lane 1 keyword presence/missing (33 keywords, 71 claimed ids + 6 missing) | 33 keywords | 33 presence/missing calls correct | 4 substantive flags, 2 minor (see §1) |
| Lane 1 meanings/conditions (spot-check) | 6 keywords | 5 match the graph | 1 drifts (hma-27, §1.3) |
| Lane 2 examples: expected-section ids exist | 24 examples | 19 real ids exist; 5 correctly flagged provisional | 1 mixed example (F7-E3, §2.1) |
| Lane 2 examples: graph actually emits the expected set (oracle run, §2.2) | 19 non-provisional | 11 exact | 8 over-emit extra sections |
| Lane 2 examples: span offsets | 79 spans (24 records) | 0 exact | 79 wrong (0/79 exact, 24/24 records affected) |
| Lane 2 schema fields vs v7.1 schema + classifier code | 15 top-level fields | field inventory confirmed | `keyword_id` remap target does not exist; `facts` array un-loadable (see §2.4, §3.1) |
| Lane 3 paths/commands/flags | 9 scripts, 2 harnesses, kernel dir, wrapper, frozen SHA, grouped files | all exist; all cited flags/defaults confirmed | 1 code gap blocks execution on v8 (loader, §3.1); 1 open item closed (temperature, §3.5); inherited numbers not re-verified (§3.6) |
| Cross-lane consistency | 6 checks | 2 consistent (F7/F8 ↔ M1/M2 direction; gate order names) | 4 inconsistencies (§4) |

---

## 1. Keywords (Lane 1)

### 1.1 Presence / missing — all 33 calls reproduce

I checked all 71 section/node ids Lane 1 claims as PRESENT against `graph/...v4.2.json` `sections[]`: **71/71 exist** (as `sections[]` records; `proc-court-*` are procedure records inside `sections[]`, not `nodes[]` — that is how the graph stores them, and Lane 1's ids are correct). I checked all 6 MISSING claims: **6/6 confirmed absent** — no `family-courts-act-*`, `bnss-531`, `bns-358`, `bns-85`, `pwdva-3`, or HAMA adoption (`hama-6`…`hama-12`) record exists, and no `succession` record exists. Full-text counts reproduce Lane 1 exactly: "Hindu Succession" 0, "BNS s.85" 0, "PWDVA s.3" 0, "s.358" 0, "Dowry Prohibition Act" 3, "s.531" 4, "Family Courts Act" 28.

Id-level verification tally (my count, whole claimed set of 71 ids): 15 carry `verification_status = "verified — 2026-11-26 fresh English retest"`, 2 more carry other "verified — …" wording (`bnss-144-3`, `bnss-146`), 29 are `unreviewed`, 9 `operative-text verified, review required` (SMA ids), 9 `gap-identified — handoff only`, 2 `added in v3, statute verified, no live test` (`pwdva-22`, `hma-9`), 3 have **no `verification_status` field at all** (`hma-13`, `hma-13b`, `births-deaths-act-1969`). Lane 1's own per-entry statuses match these in every case I checked.

### 1.2 Disagreement D1-1 — the "13 verified / 14 partial" header tally is undefined (ambiguous, not false)

Lane 1's header says "27 present (13 verified, 14 partial)". Reproducible only under one reading: **13 keywords contain at least one verified-retest id** (keywords 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 26). But keywords 4–7 are mixed (e.g. keyword 7: 3 of 8 ids verified, 5 unreviewed) and Lane 1's own entries describe them as partial — so a keyword can be counted "verified" in the header while being partial in its entry. The tally is not wrong under that reading, but the reading is never stated. The coordinator should define it: recommend counting at **id level** instead — 17/71 claimed ids carry any verified status, 54/71 do not. Do not carry "13 verified" into the final plan without the definition.

### 1.3 Disagreement D1-2 — hma-27 meaning drifts from the graph's own caution (SUBSTANTIVE)

Lane 1 keyword 8 says s.27 is "in practice … the civil route for getting back Stridhan — the wife's gold, cash and gifts". The graph record's own `meaning.exceptions` says the opposite as a warning: *"BIGGEST MEANING GAP IN THIS LANE: the record treats s.27 as the Stridhan-return remedy, but the section text covers only property belonging JOINTLY to both spouses. Property belonging solely to the wife (her Stridhan) is, on the text, outside s.27."* Lane 1 does not carry that caveat into keyword 8 (it notes only the demand-inference point). The training meaning for hma-27 must include the joint-only limitation, or the corpus will teach the exact over-reading the graph itself flags. Lane 2's F5-E1/F5-E2 meanings repeat the drift (F5-E1: "the court can order the return of property owned by one spouse but held by the other"; F5-E2: "property owned jointly or by one spouse") — both contradict the graph's joint-only text.

### 1.4 Disagreement D1-3 — `births-deaths-act-1969` called "verified" (MINOR, but a real overstatement)

Lane 1 keyword 27 says the Act-level record is "(Act-level record, verified)". The record has **no top-level `verification_status` field** (one of only 3 such records, with `hma-13`/`hma-13b`, which Lane 1 correctly reports as having none). Its nested `meaning.verification_status` is `"partial"`, with a note that ss.12/s.17(3) rest on secondary summary only. Correct status: partial / no top-level verification — not "verified".

### 1.5 Disagreement D1-4 — meanings cite section ids that have no graph record (MINOR)

- Keyword 26 (forum) meaning cites **HMA s.19, SMA s.31 and Family Courts Act s.7** as the filing criteria, but no `hma-19`, `sma-31`, or Family Courts Act section record exists (the FCA gap is Lane 1's own M3; `hma-19`/`sma-31` are not listed anywhere as missing). The forum meaning therefore leans on three ungrounded citations.
- Keyword 23 meaning cites **Divorce Act ss.18–19 (nullity)**; no `divorce-act-1869-s18`/`s19` record exists. Only `s10`/`s22` are in the graph.
- These do not change the presence calls, but the final plan's keyword file should either add these ids to the missing list or drop the citations.

### 1.6 Disagreement D1-5 — SMA ss.36–38 "staged, not wired to kept_ids": confirmed as record wording, NOT structurally verifiable (UNRESOLVED EITHER WAY)

The three records' `verification_status` does say "wiring deferred (staged)" and the leaf nodes say "(STAGED, not wired to kept_ids)" — Lane 1 is faithfully quoting the graph. But `kept_ids` is **not a structure in the graph JSON** (it appears 30 times only inside prose strings); it is a runtime list computed by `src/laya_v7_graph.py::evaluate_stage2_v7`. And the JSON *does* contain `stage2:sma-36/37/38-leaf` nodes with incoming edges from `matrimonial:v72-sma-hma-choice` — i.e. a route exists in the graph file. Whether the runtime actually emits `sma-36/37/38` was not settled by either lane. The final plan must not assert "cannot be emitted" or "can be emitted" on this evidence; it needs one runtime probe (feed SMA maintenance facts through `evaluate_stage2_v7` and read `kept_ids`).

### 1.7 Meaning / conditions spot-checks (6 keywords vs the graph's own `meaning`/`conditions`)

| Keyword | Verdict |
|---|---|
| 1. BNSS s.144 | MATCH — claimant classes (incl. divorced-not-remarried wife), conditions, and the bars (adultery / refusal without reason / mutual consent; "husband cannot claim self-maintenance") all reproduce from the graph record. |
| 2. HMA s.24 | MATCH — either spouse, no independent income, pending proceeding, interim-only. |
| 8. HMA s.27 | DRIFT — see D1-2. Conditions list itself matches; the *meaning* over-reads the text. |
| 10. PWDVA s.17 | MATCH — domestic relationship + shared household + right irrespective of title. |
| 14. HMA s.13 | MATCH — grounds incl. 2-year desertion, 7-year absence, s.13(2) wife-only grounds; `status: live_if_divorce_asked` confirmed; no `verification_status` field, as Lane 1 states. |
| 21. MWPSC s.12 | MATCH — graph `conditions` is verbatim "No conditions can be stated — the section text was NOT retrieved in this lane." Lane 1's warning to train only the election principle is the correct handling. |

Also confirmed in passing: `bnss-144.old_equivalent = "CrPC s.125"` (Lane 1 M4's alias point is grounded); `pwdva-12` conditions include the three-day first hearing (Lane 1 keyword 13 is correct); `hma-13b` conditions include 1-year separation and the 6–18-month second-motion window (keyword 15 correct).

### 1.8 Lane 1 caveat confirmed

`docs/post-training-diagnosis.md` does **not** exist in this working copy (checked; `docs/` has `70-percent-plan.md` and `family-law-coverage-roadmap.md` but no diagnosis file). Lane 1's statement of this is correct, and its diagnosis figures (58/7,500, 0 mentioning "section") are inherited from the task brief, not re-derived here either.

---

## 2. Template examples (Lane 2)

### 2.1 Expected-section ids — 19 real, 5 provisional, 1 mixed

All 24 JSON example blocks parse. Every `expected_sections` id in families F1–F6 (18 examples) exists in the graph. The 5 provisional examples are correctly flagged by Lane 2 itself: F7-E1, F7-E2, F8-E1, F8-E2, F8-E3 all carry `expected_sections: ["† PENDING LANE 1 CONFIRMATION — do not train"]` and `†` section ids. **Mixed case — F7-E3:** its `expected_sections` (`gwa-1890`, `welfare-principle`) are real, but its `section_context` also carries a third, `applies: false` entry with a `†` id. A mechanical "strip all † records" pass would leave F7-E3 trainable, but a naive "drop all records containing †" pass would drop a trainable guardianship example. The merge lane must strip at *entry* level, not record level. All fact keys used across the 24 examples are among the 28 in `data/synthetic_v7_1/schema.json`; all issue keys are among the 11.

### 2.2 The graph does NOT emit Lane 2's expected sets in 8 of 19 cases (SUBSTANTIVE — the largest Lane 2 finding)

I ran the actual runtime, `src/laya_v7_graph.py::evaluate_stage2_v7` (default `custody_vocab="v3_bundled"`, the same default the scoring harnesses use — §2.3), on each example's gold issues + flat facts. The flattening is exact, not approximate: no example repeats a `fact_key`, so Lane 2's derivation rule (prefer the proceeding-bound fact) cannot change any flat value. Result: **11/19 exact, 8/19 mismatch — and in all 8 the graph OVER-emits extra sections; it never under-emits.**

| Example | Lane 2 expects | Graph actually emits (extra in bold) | Why it matters |
|---|---|---|---|
| F1-E1 (MAINT-0001) | `bnss-144` | `bnss-144`, **pwdva-20** | Lane 2 teaches "maintenance + no violence → bnss-144 only". The graph adds pwdva-20 on `money_fact` alone. The minimal-pair lesson and the graph disagree. |
| F1-E3 (MAINT-0003) | `hma-24` | `hma-24`, **bnss-144**, **pwdva-20** | Same cause: interim maintenance inside a pending divorce case also fires the standalone maintenance sections in the runtime. Lane 2's "hma-24 only" label will fail the A2 oracle. |
| F2-E2 (CUST-0002) | `bnss-144` | `bnss-144`, **pwdva-20** | Same pwdva-20 over-fire; the custody minimal pair is contaminated by the maintenance-pair problem. |
| F2-E3 (CUST-0003) | `gwa-1890`, `welfare-principle` | + **`hmga-1956-s6`** | v3_bundled custody vocab adds hmga-1956-s6 for any Hindu minor custody. Lane 2 deliberately excludes it for a grandmother claimant; the runtime does not make that distinction. |
| F3-E1 (DIV-0001) | `hma-13` | `hma-13`, **pwdva-18** | Violence stated (but no protection asked) fires pwdva-18 in the runtime. Lane 2's "violence is stated, no protection asked" teaching point is exactly the case the graph over-fires on. |
| F4-E2 (RES-0002) | `pwdva-18`, `pwdva-20` | `pwdva-18`, `pwdva-20`, **bnss-144**, **pwdva-22** | `money_fact` (₹5,000 hospital cost) fires bnss-144; injury comp fires pwdva-22 as well as pwdva-20. Lane 2's pwdva-20-vs-22 distinction is not what the runtime does. |
| F4-E3 (RES-0003) | `pwdva-17`, `pwdva-18` | `pwdva-17`, `pwdva-18`, **pwdva-19** | Lane 2 withholds s.19 (the enforcing order) where the lockout is by the mother-in-law; the runtime emits it on `residence_claim` + lockout regardless of actor. |
| F7-E3 (ADP-0003) | `gwa-1890`, `welfare-principle` | + **`hmga-1956-s6`** | Same custody-vocab cause as F2-E3 (uncle claimant, not a parent). |
| F8-E1 (SUC-0001) | † (provisional) | `bnss-144`, `pwdva-20` | A succession question is scored as maintenance by the graph, because the record reuses `money_fact` for estate money. This *supports* Lane 2's own warning that succession needs dedicated fact keys — and shows the cost of not having them: the graph will misroute F8-shaped records until the keys exist. |

Exact matches (11): F1-E2, F2-E1, F3-E2, F3-E3, F4-E1, F5-E1, F5-E2, F5-E3, F6-E1, F6-E2, F6-E3. Note F5-E2 (hma-27 for a jointly-bought flat) matches the runtime — but the graph's own `meaning.exceptions` for hma-27 say s.27 "does not cover property acquired after marriage", and the flat was bought during the marriage. So the runtime and the graph's meaning text disagree with each other here; Lane 2 sides with the runtime. That tension needs a human legal call, not a lane decision.

**Consequence:** Lane 2's §5.3/§5.2 step 6 requires the graph oracle (A2) to reproduce `expected_sections` on the generated corpus, and Lane 3's G0 runs that oracle as a gate. On Lane 2's own worked examples the oracle would fail 8/19. The final plan must resolve, before generation, whether (a) the graph is changed to match these labels (pwdva-20 gating, pwdva-18-on-violence, pwdva-19 scope, custody vocab / third-party rule), or (b) the labels are changed to match the graph. Training a classifier on labels the frozen graph systematically contradicts will cap the pipeline at the oracle ceiling on exactly the clusters Phase C targets most (maintenance pair, residence, custody triple).

### 2.3 Custody-vocab contradiction is structural, not a labelling slip

Lane 2's F2-E3 and F7-E3 labels assume the `statutory_primary` custody vocabulary (only `gwa-1890`/`hma-26` kept, companions recorded separately). The scoring path hardcodes the other one: `tests/integrated_backtest.py` passes `custody_vocab="v3_bundled"` at four call sites, and `tests/recall_eval.py:146` sets `CUSTODY_VOCAB_DEFAULT = "v3_bundled"`. Under the harness that will score the hardcore run, those two examples are wrong by construction. The merge lane must pick one vocab and relabel, or change the harness default — it cannot keep both.

### 2.4 Span offsets: 0/79 exact (SUBSTANTIVE in scale, admitted in kind)

Lane 2 admits the offsets are "hand-written/illustrative". Measured against each example's own `text` (`text.find(span_text)`): **0 of 79 spans are exactly right** (55 issue/fact evidence spans across 24 records — 24 `spans[]` entries + 55 fact `evidence_span`s). 10 are off by ≤1 character (usually an end-off-by-one), 68 are off by more (typically the start is displaced by a whole preceding phrase, e.g. F1-E1 `spans[0]` claimed 149–172, true 161–185), and 1 span's text does not occur verbatim at all (F1-E2 `divorce_asked`: "we just want…" vs text "We just want…" — case difference). **24/24 records have at least one wrong offset.** The caveat covers the *kind* of error but understates the scale: no example can be used as-is for any span validation, and the ingest verifier Lane 2 specifies (§1.6, substring-match rejection) would reject all 24. Offsets must be regenerated mechanically from the text, never hand-written — and the generator prompt must not be trusted to emit them.

### 2.5 Schema field comparison (v8 proposed vs v7.1 `schema.json` + `src/laya_v7_classifier.py`)

Verified against the actual v7.1 record shape (`{id, lang, text, issues{}, facts{}, enums{}, spans[], meta{cluster, blocks, split}}`; classifier `ISSUES` 11, `FACTS` 28 — exactly the schema order, `ENUMS` 3 heads):

| v8 field | Status |
|---|---|
| `id`, `lang`, `text`, `issues` (same 11 keys / 4 intents) | Already present, unchanged |
| `enums` (3 heads) | Already present; `claimant_person_id` is genuinely new |
| `facts` | RESHAPED, not renamed: flat 28-key dict → array of bound fact objects. The current loader (`laya_v7_classifier.py::load_corpus_jsonl`) iterates `(raw["facts"] or {}).items()` — a v8 list has no `.items()`, so the train script will crash on v8 records (see §3.1). |
| `spans` | EXTENDED: base `{start, end, text, key, kind}` already present; `person_id` / `proceeding_id` are new — and the loader silently drops them (it keeps only start/end/text/key/kind/clause_idx/label), so binding is lost at load time even if the records carry it. |
| `meta` | CHANGED: `blocks` deleted (real change — see §3.2 for the consequence); `scenario_family_id`, `language_group` new; `cluster`/`split` already present — but v7.1 `cluster` values are `hn_h/combo/core/…`, not Lane 2's Phase C names, so "reuses the Phase C cluster names" is a rename, and any code reading `cluster` must be updated. |
| `schema_version`, `scenario`, `people`, `proceedings`, `section_context`, `expected_sections`, `provenance` | Genuinely new (none exist in v7.1 records or the loader) |
| `section_context[].keyword_id` | NEW, but the remap target does not exist: Lane 2 uses 18 invented slugs (`maintenance_monthly`, `custody_welfare`, `divorce_mutual_consent`, …) and says "Lane 1's keyword id (e.g. `maintenance_monthly`…)" / "a mechanical remap pass renames them when Lane 1 ships". **Lane 1 has shipped and defines no `keyword_id` slugs at all** — its entries are numbered 1–27 / M1–M6 with section ids. There is nothing to remap *to*. The merge lane must either adopt Lane 2's slugs as the canonical ids (Lane 1's catalogue retrofitted) or define a mapping table; "mechanical remap when Lane 1 lands" is no longer an available plan. |
| `expected_sections` | New, and independently annotated as designed — but see §2.2: independence from the graph is precisely what makes 8/19 fail the oracle. |

Also: Lane 2 §7.4 / F8-E2 note require "Lane 1's new fact keys" (a dedicated succession key) — **Lane 1 defines no fact keys at all**. The succession-key gap has no owner. Until a `succession_share`-type key is registered in the schema with a named producer (classifier head or derivation), F8 records cannot be generated in v8 shape at all — Lane 2's own §5.3 rejection rules would reject them.

### 2.6 Lane 2 numbers inherited, not verified

§0 figures (frozen 499/500, Kaanoon 6/28, Brutal 114/230, "500/500 val share a block signature", state shares 87.2/11.7/1.0/0.1%) are quoted from the diagnosis, whose file does not exist in this working copy (§1.8). I did not re-derive them; they are carried, not verified. The §3 statement "If Lane 1 finds adoption/succession outside the 83-section graph, those families are generated as `expected_sections: []` + `applies: false` context entries only, or deferred" is now directly applicable — see §4.1.

---

## 3. Training-run commands (Lane 3)

### 3.1 Paths, commands, flags — everything cited exists and behaves as stated, except the v8 gap

All scripts Lane 3 names exist and their `--help` was run: `scripts/train_v71_classifier.py`, `calibrate_thresholds.py`, `smoke_backbones.py`, `vram_smoke.py`, `check_ngram_leakage.py`, `check_clause_supervision.py`, `run_graph_oracle.py`, `check_graph_contract.py`, `tests/integrated_backtest.py`, `tests/recall_eval.py`. `scripts/backtest_laya.py` does **not** exist — Lane 3's correction to `tests/integrated_backtest.py` is right. `docs/kaggle-cli-api.md` does **not** exist — Lane 3's sourcing from the connector doc is right. Human-300 does not exist anywhere under `data/` or `test-bank/` (searched) — Lane 3's G5 blocker is right. No sealed-capable eval script exists: `integrated_backtest.py --help` says "'sealed' is refused outright" and `recall_eval.py` has `FORBIDDEN_PATH_SUBSTRINGS = ("sealed", "test-bank")` (line 152) — Lane 3's §9.4 is right.

Flag/default verification (all from `--help` + argparse defaults + source): `--loss {weighted_ce, focal_ce}` (ASL absent — Lane 3's correction is right); `--class-weights` with `--loss-beta` default 0.999, `--loss-unknown-weight` 0.25, `--loss-max-weight` 8.0; `--loss-weights` default exactly `"issue:0.30,fact:0.30,enum:0.15,gate:0.10,span:0.05,clause:0.10"`; `--patience` 2, `--min-delta` 0.001, `--lr` 2e-5, `--head-lr` 1e-4, `--batch-size` 8, `--grad-accum` 2, `--max-seq-len` 320, `--max-clauses` 8, `--seed` 42, `--epochs` default 4 with >4 refused; `--check-data-only` (ran: `OK: train=7500 val=500`); `--eval-checkpoint`, `--dump-predictions`, `--freeze-backbone`, `--lora`, `--merge-lora` all present; `--kappas` default `50,150,300`, `--precision-floor` 0.91, `--max-passes` 3; `check_ngram_leakage.py` has `--sealed-index` and `--build-hash-index`; `src/laya_integrated.py --self-test` exists (argparse line 809).

Corpus/Kaggle facts reproduced: frozen SHA `7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e` (ran `sha256sum`, matches); train 7,500 / val 500 lines; grouped files 7,470 / 530 lines; `kernel-metadata.json` exactly as Lane 3 states (`knnivedhbhat/notebookc0ca5cf1b2`, private, GPU + internet on); both notebooks 21 cells; repo notebook cell 1 `CPU_SMOKE_TEST = True`, kernel notebook `= False` (the diff Lane 3 describes); live Kaggle check just now: `knnivedhbhat/notebookc0ca5cf1b2` status `KernelWorkerStatus.COMPLETE`. G0 reference files exist (`ground-truth/ground-truth-v2-hma27-A.json`, `test-bank/brutal-bank-v1-frozen.json`); `results/` exists.

**Disagreement L3-1 — the runbook cannot execute on Lane 2's v8 corpus (BLOCKER).** Lane 3 §0 dependency 2 says "substitute Lane 2's train/val paths" — path substitution alone is insufficient:
- The train-script loader expects `facts` as a dict; v8 `facts` is a list → `AttributeError` on `.items()` (verified in source, §2.5).
- The loader drops `person_id`/`proceeding_id` from spans and ignores `scenario`/`people`/`proceedings`/`section_context`/`expected_sections`/`provenance` entirely.
- There is no section-prediction head for Lane 2's View B auxiliary loss, and no bound-fact→flat-fact derivation function exists in the pipeline (Lane 2 §1.3 says it "lives in the training pipeline" — it does not live anywhere yet).
Lane 3 lists no loader/model change as a dependency or work item. The final plan must add one (owner + acceptance: `--check-data-only` passing on a v8 file) before the §3 curve can start.

**Disagreement L3-2 — smoke Part (b) grouping collapses on v8 (BLOCKER, confirms Lane 3's own conditional warning).** `scripts/smoke_backbones.py:202` groups by `tuple(sorted((r.get("meta") or {}).get("blocks", [])))`. Lane 2 deletes `meta.blocks`, so every v8 record gets the single empty signature `()`; "hold out every 7th signature as dev" then yields either an empty or whole-corpus dev set. Lane 3 §2 warned this "must be re-checked" if Lane 2 changed the grouping — the re-check result is: it is broken for v8 and needs a `scenario_family_id` grouping rewrite before Part (b) can run on the new corpus. (Part (b)'s other cited details check out: `--batch-size 4 --grad-accum 2 --lr 2e-5 --max-seq-len 320 --max-clauses 8 --fp16 --grad-checkpoint --seed 42` are in source; `MAX_SEQ_LEN = 320`; the `--fp16`-vs-`--bf16` discrepancy Lane 3 notes is real.)

### 3.5 Open item CLOSED — temperature scaling is internal and automatic

Lane 3 §9.5 left open whether temperature scaling happens inside `calibrate_thresholds.py` or is a separate manual step. **Resolved by source inspection: it is internal, unconditional, and automatic.** `calibrate_thresholds.py:10` docstring ("Temperature scaling FIRST: one temperature per head family"), `:119–130` `apply_temperature` + NLL, `:313–316` grid-searches `temp_issue`/`temp_fact` on OOF NLL before any threshold work, and `:440–441` records both temperatures in `thresholds.json`. There is no `--temperature` flag because none is needed. The coordinator can close §9.5 and delete the "execution agent must confirm" step.

### 3.6 What Lane 3 gets right that I independently confirmed (for the record)

- ASL absent from `--loss` (verified); loss-weights default string exact; VRAM gate `PEAK_MEMORY_TARGET_GB = 6.5` in `vram_smoke.py:70`; smoke Part (a)/(b) structure; the Colab-vs-Kaggle route conflict is real (the notebook's cell 0 still says Colab/T4 and the 70% plan says Colab-only — Lane 3 follows the 2026-11-29 Kaggle instruction and flags the conflict for the coordinator, which is the correct handling).
- `check_graph_contract.py` runs (graph file + classifier vocab header confirmed); `calibrate_thresholds.py` refuses validation files (FROZEN_VAL_PATH guard + docstring, verified in source).

### 3.7 Not re-verified by this lane (inherited, stated as such)

Run #1's numbers (2k/4k/7.5k macro-F1, frozen/Kaanoon/16-Q/Brutal scores), the G3 bar "rule-based 14/16", the G4 harness reference "210/230", the VRAM §4.2 GB table (Lane 3 already labels it ESTIMATE — agreed, measurement still owed from `vram_smoke.py` on GPU), GPU quota remaining, and the §1.2 `lastRunTime 2026-11-28 17:22:27 UTC` (status COMPLETE re-verified live; the timestamp itself was not re-checked). No eval was re-run here; re-running them is execution work, not verification of the plan.

---

## 4. Cross-lane consistency

### 4.1 CONSISTENT in direction, INCONSISTENT in execution — F7/F8 vs Lane 1's missing flags

Lane 2 §3 says: "If Lane 1 finds adoption/succession outside the 83-section graph, those families are generated as `expected_sections: []` + `applies: false` context entries only, or deferred — never with invented section ids." Lane 1 HAS now found exactly that: HAMA adoption is M2 (missing) and succession is M1 (missing). But Lane 2's F7-E1/E2 and F8-E1/E2/E3 as written carry `applies: true` with `†` ids, not `[]` + `applies: false`. The fallback rule was written before Lane 1's verdict; the verdict has now arrived and the examples have not been updated to follow it. **Required:** rewrite F7-E1/E2 + F8-E1/E2/E3 to the `[]` + `applies: false` form (or defer them) before generation. Separate point: Lane 2's adoption family never uses `jj-adoption-s61` — the one adoption section that IS in the graph (Lane 1 keyword 24). F7-E2 (single woman, prospective adoption) is arguably a JJ/CARA case, not a HAMA case; nobody has decided which route its `section_context` should carry. That decision belongs to the merge lane with Lane 1.

### 4.2 INCONSISTENT — `keyword_id` has no producer (see §2.5)

Lane 2 depends on "Lane 1's keyword id"; Lane 1 defines none. The 18 slugs are Lane 2 inventions with no mapping table. This is the same class of gap as §4.1: Lane 2 was written as if Lane 1 were still pending, and Lane 1 landed without the field Lane 2 needs.

### 4.3 INCONSISTENT — gate order and frozen-val status

- Lane 3's order (G1 frozen → G2 Kaanoon → G3 16-Q → G4 Brutal → G5 Human-300 → G6 sealed) matches Lane 2's §4.4 pre-sealed list in *sequence*, but not in *thresholds or roles*: Lane 3 G1 bars frozen exact ≥78% (390/500); Lane 2 §4.4 requires "Val-500 ≥ 80% exact" pre-sealed. Pick one number.
- Deeper: Lane 2 §4.2 says the frozen 500 "is never a gate, never tuned against, never used for calibration" and that the group-disjoint dev (≈600) is "the only dev set used for model selection, threshold calibration … and early stopping". Lane 3's training early-stops on `--val-file` (mean val macro-F1, patience 2) — i.e. on the frozen val — and gates on it as G1. Both cannot be the plan. If Lane 2's rule stands, Lane 3 must early-stop and select on the group-disjoint dev, not the frozen file; if Lane 3's stands, Lane 2 §4.2 must be rewritten. This is a merge-lane decision, not a typo.
- Lane 2 §4.2 also says calibration uses "a 500-record fold cut from train" while Lane 3 §5 calibrates on full-train OOF predictions. Those are compatible in spirit (both train-only) but different procedures; the final plan should name one.

### 4.4 INCONSISTENT — Lane 2's corpus-acceptance gates have no owner in Lane 3's runbook

Lane 2 §6 sets mechanical minimums (conflicting ≥300, denied-issue ≥500, denied-fact ≥800, empty-expected ≥150, multi-issue ≥40%, ≥2 people ≥60%, ≥2 proceedings ≥150, third-party ≥300, hypothetical ≥200, high-fan-out ≥100 scenarios each, per-cluster counts) and §4.3 sets ingest disjointness checks with a `split_audit.json`. Lane 3's G0 pre-flight checks none of them (only `--check-data-only`, leakage, contract, oracle, clause supervision, self-test). Either G0 gains a corpus-acceptance step that reads `split_audit.json` + §6 counts, or the §6 gates are unenforced. Similarly Lane 1's headline warning — 14/27 keywords unreviewed/gap-identified, only 17/71 ids verified — appears nowhere in Lane 3's gates: nothing stops training on unverified meanings. The final plan should add a per-keyword verification flag carried into training labels (Lane 1 §"Most important gaps" point 5 asks for exactly this; nobody owns it).

### 4.5 INCONSISTENT (minor) — corpus size vs the learning curve

Lane 2 §5.1 totals ≈4,800 new narratives; §4.2 holds out ≈600 as group-disjoint dev, leaving a train file of ≈4,200. Lane 3 §3 handles "N < 4,000 → curve collapses to 2k / full-N" but does not handle N ≈ 4,200, where the 4k step is ~95% of the full set and the 4k→full slope is meaningless. The curve should be re-stepped for N ≈ 4,200 (e.g. 2k / 3k / full) or the dev carve-out reconsidered. Also Lane 2 §3's F3-E1 note leaves "the PC-5 rename/merge decision on hma-13 vs hma-13b" open with no owner in Lane 1 or Lane 3.

### 4.6 What IS consistent

- Lane 1 delivered 33 keywords against Lane 3's "minimum 20+" dependency — exceeded, not just met.
- Lane 2's cluster allocation (§5.1) targets exactly the failure clusters Lane 3's G2–G4 watch (maintenance pair, residence, custody triple, stridhan).
- All three lanes agree Human-300 does not exist, sealed needs a separate mechanism, and no sealed material was opened.

---

## 5. What the coordinator must carry into the final plan (blockers, in order)

1. **The v8 code gap blocks the whole run (Lane 2 × Lane 3).** The train-script loader crashes on v8 `facts` (list vs dict), drops span binding, ignores `section_context`/`expected_sections`, and there is no View B section head; the smoke Part (b) grouping collapses to one signature because `meta.blocks` is deleted. No Lane 3 command can run on Lane 2's corpus until a loader + derivation-function + (for View B) section-head change lands and `--check-data-only` passes on a v8 file. Add it as a Phase A work item with an owner; do not schedule the Kaggle push before it.
2. **The graph and Lane 2's labels disagree on the core clusters (8/19 oracle failures, all over-emissions).** `pwdva-20` fires on `money_fact` alone (F1-E1/E3, F2-E2, F4-E2), `pwdva-18` fires on stated violence without a protection ask (F3-E1), `pwdva-19` fires on any lockout+residence claim (F4-E3), and the v3_bundled custody vocab adds `hmga-1956-s6` for third-party claimants (F2-E3, F7-E3) — while the scoring harness hardcodes that same vocab. Decide before generation: change the graph (and the harness default, if statutory_primary is chosen) or change the labels. Training on labels the frozen graph contradicts caps the pipeline on the exact clusters Phase C targets.
3. **Frozen-val role and threshold must be settled (Lane 2 vs Lane 3).** Lane 2 forbids the frozen 500 as a gate / model-selection / early-stopping set; Lane 3 early-stops on it and gates G1 at ≥78%, while Lane 2's pre-sealed list demands ≥80%. Pick one role and one number, and name the group-disjoint dev as the selection set if Lane 2's rule stands.
4. **F7/F8 must be rewritten to Lane 2's own fallback rule now that Lane 1 has ruled (M1/M2 missing).** F7-E1/E2 and F8-E1/E2/E3 currently carry `applies: true` with `†` ids; per Lane 2 §3 they should be `expected_sections: []` + `applies: false` (or deferred). Also decide the JJ/CARA route for F7-E2 and the succession fact key (no owner today), and define the `keyword_id` mapping (Lane 1 defines no slugs).
5. **Span offsets must be regenerated mechanically (0/79 exact, 24/24 records affected)** and the hma-27 meaning must carry the graph's joint-only caveat (§1.3) before any record carrying it is generated. Close Lane 3 §9.5 (temperature scaling is internal/automatic — verified in source) and add Lane 2's §6 minimums + `split_audit.json` to Lane 3's G0, with a per-keyword verification flag, so unverified meanings cannot silently become training labels.

## Appendix — checks run (for audit)

- Graph JSON: all 71 claimed ids + 6 missing + full-text counts + verification-status tally + `kept_ids` provenance (prose-only) + leaf-node/edge check for sma-36/37/38 + `old_equivalent` for bnss-144 + `meaning`/`conditions` reads for bnss-144, hma-24, hma-27, pwdva-17, hma-13, mwpsc-4/mwpsc-12, pwdva-12, hma-13b.
- Oracle: `evaluate_stage2_v7` on all 24 Lane 2 examples (gold issues + flat facts; flattening exact — no duplicate fact keys in any example).
- Spans: `text.find()` comparison for all 79 spans.
- Schema/code: `schema.json` (11 issues / 28 facts / 3 enums) vs `laya_v7_classifier.py` ISSUES/FACTS/ENUMS (exact match) and `load_corpus_jsonl` span/fact handling; v7.1 `meta.cluster` values enumerated.
- Lane 3: `--help` on all 9 scripts + 2 harnesses; `--check-data-only` run (OK 7500/500); frozen SHA; grouped line counts; kernel metadata; 21-cell counts; `CPU_SMOKE_TEST` assignments; live `kernels status` (COMPLETE); source greps for temperature scaling, `--fp16`, `PEAK_MEMORY_TARGET_GB`, `FORBIDDEN_PATH_SUBSTRINGS`, `CUSTODY_VOCAB_DEFAULT`, `meta.blocks` grouping, argparse defaults.
- Not opened: `test-bank/sealed/*.json` (listed only). No accuracy is claimed anywhere in this report.

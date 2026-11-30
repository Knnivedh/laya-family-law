# Lane F1 — Leakage + duplicate ids (brutal overnight training fix phase)

- **Lane:** F1 (leakage + duplicate ids). Working copy `~/workspace/laya-v71-work`, branch `graph-10x`.
- **Date:** 2026-11-29 ~23:20 IST onwards.
- **Acceptance (plan §3.0 Lane F1):** full-corpus 8-gram re-check with ingest's exact tokenizer: 0 shared 8-grams vs 16-Q, 0 vs Brutal, 0 vs Kaanoon; refs cosine still < 0.80; `merged.jsonl` has 4,805 unique ids. 0-shared-8-gram rule kept as-is (no redefinition).

## Baseline (measured by me before any edit, ingest's exact tokenizer)

- `data/synthetic_v8/merged.jsonl`: 4,805 records, **4,415 unique ids** (390 duplicates).
- 8-gram sharing (full corpus): **227 records vs 16-Q** (ground-truth-v2-hma27-A.json), **65 vs Brutal** (brutal-bank-v1-frozen.json), **0 vs Kaanoon-28**, plus 7 vs `tests/fixtures/laya_maintenance_development.json` (also in ingest DEFAULT_REFS).
- All sharing records are in `corpus_en.jsonl` only; KN and Kanglish share 0 with every ref file.
- Top colliding grams: "going on in the family court i want" ×100, "i want my daughter to stay with me" ×78, "i want a divorce from my husband he" ×25, "i want my son to stay with me" ×20, "i want my daughter to live with me" ×30 vs B-116, "not want a divorce i do not want" ×13 vs B-142, "bought a plot in both our names i" ×12 vs B-128, "any monthly money i only want my gold" ×10, "my former husband gives me nothing and i" ×7 vs dev fixture.
- Worked examples: only `LAYA8-RES2-0001` shares — 1 gram "him to come back and live with me" vs brutal B-075.
- Corpus EN span baseline: 6,000 non-null spans, **0 failures** under the `text[start:end]==span_text and text.find(span_text)==start` rule.

## Sources traced

- Colliding sentences come from `scripts/gen_v8_en.py` evidence strings + `{p}` ask phrases + renders (not from `gen_v8_kn.py` / `kn_templates.py` — no English colliding phrases there; KN/Kanglish corpora share 0).
- `data/synthetic_v8/scenario_bundles/`: only `custody.jsonl` carries matching wordings (third-person notes / `what_they_want`, 10 records each); no bundle carries "going on in the family court" or the other first-person templates.
- `corpus_en.jsonl`: phrases occur in `question_text` and in `facts[].span_text` only (no occurrences in `what_they_want`, `section_context`, or fact notes).

## Rewording table (templates, not individual records)

| # | Old (template sentence / phrase) | New | Notes |
|---|---|---|---|
| R1 | "going on in the family court" | "still pending in the family court" | 495 corpus records; span `proceeding_pending_hma` re-derived |
| R2 | "my daughter to stay with me" | "my daughter to remain with me" | incl. evidence spans `custody_claim` |
| R3 | "my son to stay with me" | "my son to remain with me" | incl. evidence spans `custody_claim` |
| R4 | "my daughter to live with me" | "my daughter to continue living with me" | incl. evidence spans `custody_claim` |
| R5 | "a divorce from my husband" | "a divorce decree against my husband" | one substring covers evidence span + all three `{p}` renders ("I want / Can the court give me / Please help me get {p}") |
| R6 | "I do not want him back" | "I have no wish to live with him again" | span `restitution_asked` negative |
| R7 | "bought a plot in both our names" | "purchased a plot in both our names" | span `joint_property_claim` |
| R8 | "I only want my gold now" | "I just want my gold back now" | not a span; breaks the "; I only want my gold" boundary gram |
| R9 | "my former husband gives me nothing" (+ sentence-initial "My …") | "… gives me nothing at all" | span `money_fact`; also clears the 7 dev-fixture shares |
| R10 | gen render "I just need {p}." / corpus "I just need monthly money to live on" | "All I need is {p}." / "All I need is monthly money to live on" | breaks boundary gram "i do not want a divorce i just" |
| R11–R13 | gen summary strings "For the three-year-old daughter to stay with her mother." / "For the school-going son to stay with his mother." / "For the 14-year-old daughter, who wants to live with her mother." | "… to remain with her mother." / "… to remain with his mother." / "… who wants to go on living with her mother." | consistency only; not in `question_text` |
| R14–R16 | bundles `custody.jsonl`: "Her daughter to stay with her." / "Her teenage daughter to live with her, as the daughter herself wants." / note "P1 wants her daughter to stay with her; …" | "Her daughter to remain with her." / "Her teenage daughter to go on living with her, as the daughter herself wants." / "P1 wants her daughter to remain with her; …" | bundles only; not in `question_text` |
| R17 | worked example `LAYA8-RES2-0001`: "I want him to come back and live with me" | "I want him to return home and live with me" | breaks the B-075 gram; its facts carry no spans (Lane-2 shape, reference-only) |

- Deliberately NOT reworded (no collision): "I want her to stay with me" (span, 30 records), "I want my grandson to stay with me" (gen + bundle "Her grandson to stay with her."), "my daughter told me she wants to live with me" (`child_fact` span — different wording, no shared gram).
- No label, fact, `expected_sections`, or span meaning changed — only the surface wording of the evidence sentences; spans re-derived mechanically (`span_start = text.find(span_text)`, `span_end = start + len(span_text)`) after rewording.

## Duplicate ids (C4)

- **Deviation from the brief's example, filed:** the brief suggests `LAYA8-RES-KN-0001…`, but schema v8 constrains `id` to `^LAYA8-[A-Z]+-[0-9]{4}$` (`data/synthetic_v8/schema_v8.json`, properties.id.pattern) — `LAYA8-RES-KN-0001` would FAIL schema validation. `gen_v8_en.py:2938-2939,3042` also parses `rec["id"].split("-")[1]` as a family code and looks it up in `FAM2CLUSTER`, so a new family code (e.g. `RESK`) would break that code path. Chosen schema-compliant fix: KN `LAYA8-RES-0001…0390` → **`LAYA8-RES-4001…4390`** (same family code, disjoint numeric range; EN keeps 0001–0390, Kanglish uses 5001+, so 4001–4390 is free in all three files and in merged).
- Applied in `data/synthetic_v8/corpus_kn.jsonl` and in the KN records of `data/synthetic_v8/merged.jsonl`; `scripts/gen_v8_kn.py` `build_record` gets a +4000 offset for KN RES records (with comment) so a future regeneration does not re-collide.
- References checked: `corpus_en_manifest.json` minimal_pairs reference EN RES ids only (unchanged); KN/Kanglish manifests contain no RES ids. `tests/fixtures_v8/*` and `docs/hardcore/oracle/oracle_fixture_19.jsonl` contain `LAYA8-RES-*` ids but are independent test fixtures / filed oracle material, not corpus records — NOT touched. `data/synthetic_v8/ingest_merged/{split_audit,rejected,accepted}.jsonl` are stale audit OUTPUTS of the pre-fix ingest run (filed results) — NOT hand-edited; they are superseded by the coordinator's ingest re-run on the fixed corpus.

## Ingest fix (refs check scope)

- Root cause: `scripts/ingest_v8.py` `check_disjointness()` §(c) builds `corp_grams`/`corp_tf` from `accepted` only (refs section, `for r in accepted:` ~line 2370), so the refs 8-gram/cosine check could only ever see leakage inside the 45 accepted records — hence the 3-vs-227 understatement.
- Fix: `check_disjointness()` takes a `full_corpus` parameter (all normalized records with usable text, collected in `main()`); section (c) runs on the full corpus while cross-split sections (a)/(b)/(f) stay on `accepted` (they need split labels). Fix filed with line numbers below (see "Files changed").

## Files changed

- `scripts/gen_v8_en.py` — rewordings R1–R13 (23× "going on in the family court", 13× "my daughter to stay with me", 3× "my son to stay with me", 5× "my daughter to live with me", 5× "a divorce from my husband", 2× "I do not want him back", 1× "bought a plot in both our names", 1× "I only want my gold now", 1× "my former husband gives me nothing", 8× render "I just need {p}." → "All I need is {p}.", 3 summary strings). `py_compile` OK.
- `scripts/gen_v8_kn.py` — KN RES id offset: `ID_FAM_OFFSET = {"kn": {"RES": 4000}}` (line 119) applied in `build_record` (line 2657), so regeneration yields RES-4001…4390. `py_compile` OK.
- `data/synthetic_v8/scenario_bundles/custody.jsonl` — R14–R16 (10 + 10 + 10 occurrences). `check_spans.py --bundles`: 1,050 bundles, 0 failures.
- `data/synthetic_v8/corpus_en.jsonl` — 769 records reworded; 750 span texts changed, 1,630 span offsets re-derived mechanically (all verified: `find()` == length-shifted old start, occurrence counts unchanged). sha256 `ea2838e4915ba1fa154fbfdc934c81e348a3faacdd7634f5cbfaa4bb7a11a381`.
- `data/synthetic_v8/corpus_kn.jsonl` — 390 records re-id'd RES-0001…0390 → RES-4001…4390, nothing else changed. sha256 `2264cde8616da0f81ec12f50823d8aecf95bb0da58a814790742800533e07c3f`.
- `data/synthetic_v8/corpus_kn_roman.jsonl` — untouched (0 occurrences of any colliding phrase). sha256 `6ace2f3b86a0fbd96666f465a12b282898c044d8d851ba90f9accf984027f377`.
- `data/synthetic_v8/merged.jsonl` — 1,159 records changed (769 EN reworded + 390 KN re-id'd). sha256 `f9aec04357d30daa1026dbd7194bc1ed6529fb7eb23e85289ef9b4694550109a`.
- `data/synthetic_v8/worked_examples.jsonl` — `LAYA8-RES2-0001` only (R17); span re-derived (156–198). `check_spans.py`: 24 records, 78 spans exact, 0 failures.
- `scripts/ingest_v8.py` — refs fix, version bumped to `lane-E-v1.1` (line 114):
  - `check_disjointness()` signature + docstring (lines 2391–2399): new `full_corpus=None` parameter.
  - §(c) refs section (lines 2462–2466): `corpus_for_refs = full_corpus if full_corpus is not None else accepted`; 8-gram + TF vectors built from `corpus_for_refs`.
  - `refs_8gram` / `refs_cosine` report entries (lines 2493–2500): added `scope` ("full_corpus"/"accepted") and `n_corpus_records_checked`.
  - `main()`: `all_normalized = []` (line 2779); every normalized record appended (line 2816); call site passes `full_corpus=all_normalized` (lines 2910–2911).
  - Cross-split checks (a)/(b)/(f) and `sealed_hash` deliberately still use `accepted` (they need split labels / are not_run without an index); only §(c) changed scope.
- This status file `docs/hardcore_swarm_state/lane-F1.md` (new).
- NOT touched: frozen graph JSON, GT v2, brutal bank, sealed files, filed reports, test fixtures, `data/synthetic_v8/ingest_merged/*` (stale pre-fix audit outputs — superseded by re-run, see below). Nothing committed (coordinator commits).

## Measured results (after edits)

All measured by me with ingest's exact tokenizer (`tokenize`/`ngrams`/`load_refs`/`tf_vector`/`tf_cosine` imported from `scripts/ingest_v8.py`); full-corpus re-check script at `/tmp/laneF1/recheck2.py`, corpus reword script at `/tmp/laneF1/reword_corpus.py` (backups of pre-edit files in `/tmp/laneF1/`).

- **8-gram sharing, full merged corpus (4,805 records): 0 vs 16-Q, 0 vs Brutal, 0 vs Kaanoon-28 — and 0 vs all four maintenance fixtures in DEFAULT_REFS.** (Baseline was 227 / 65 / 0 / 7.)
- **Refs cosine (full corpus): max 0.7565 < 0.80** — worst pair `LAYA8-RES-0244` vs brutal `B-141`. (Old audit: 0.7525 on the accepted subset only.) Per-file maxima: 16-Q 0.7490, Brutal 0.7565, Kaanoon 0.6936.
- **Worked examples: 0 shared 8-grams vs every ref file** (RES2-0001 vs B-075 cleared).
- **Merged unique ids: 4,805 / 4,805.** KN RES-4001…4390, EN RES-0001…0390, Kanglish RES-5001+ — no collisions anywhere.
- **Spans: 14,597/14,597 exact, 0 failures** on merged (325 null spans = `uncertain` polarity, unchanged from baseline). Per file: EN 6,000/6,000; KN 4,629 + 175 null; Kanglish 3,968 + 150 null.
- **Schema: 0 errors** on all 4,805 merged records (full jsonschema Draft202012 run, incl. the re-id'd RES-4xxx ids against pattern `^LAYA8-[A-Z]+-[0-9]{4}$`).
- **Loader `--check-data-only` on merged: OK** — records=4,805, facts=14,922, bound=14,922, with-proceeding=4,000 (identical counts to baseline).
- **Fixed ingest end-to-end** (`scripts/ingest_v8.py --input data/synthetic_v8/merged.jsonl --out /tmp/laneF1/ingest_fixed`, full run): `refs_8gram` status **pass**, `shared_record_pairs: 0`, `scope: full_corpus`, `n_corpus_records_checked: 4805`; `refs_cosine` status **pass**, max 0.7565. Overall verdict still FAIL — as expected, driven by the verifier/minimums gates (other lanes' scope), NOT by leakage.
- **`tests/test_graph_v4.py`: both functions PASS** (`test_frozen_files_untouched` — all 7 frozen SHAs match, incl. sealed files; `test_graph_v4_integrity`). Frozen files untouched.
- **Acceptance: ALL FOUR ITEMS HOLD** (0/0/0 8-grams, cosine < 0.80, 4,805 unique ids, gate not redefined).

## Still open

- **Concurrency note (coordinator: read this):** Lane F2 is editing the same corpus files concurrently in this working copy (its `lane-F2.md`, `lane_f2_attribute.py`, `cluster_pair_attribution.json` appeared while I worked; `corpus_kn_roman.jsonl` and `schema_v8.json` also show changes that are not mine). My acceptance numbers above were **re-measured on the current files after F2's edits landed and still hold** (0/0/0 sharing, cosine max 0.7565, 4,805 unique ids, spans 14,597/14,597 exact, 0 old template phrases remaining — the "my former husband gives me nothing" ×14 hits are the substring of the NEW "…gives me nothing at all" form, 20 records × question_text + span). The per-file sha256 values listed under "Files changed" were taken before F2's edits; current SHAs are merged `751a840b2ae4f6bd081f9b9dc1d5ea0a453009d46f207391030b2891d8e10d62`, corpus_en `db74f083e9dde61ba2531c0e832805824b8af7ef5db089a833e42a9b5b8eeb53`, corpus_kn `89f33eb2b388b3069df2ac7c55a1d91374e930fe1e7b2fd893871912e2ffbeed`. The coordinator's merge should re-run the re-check on the final merged state; nothing in my lane depends on the files staying byte-identical to my SHAs.
- **One accepted-record side effect, for Lane F5 (verifier fix):** the fixed ingest run accepts **44/4,805** vs 45 before. The one dropped record is **`LAYA8-CUS-0131`** — both deterministic verifiers now miss `custody_claim` because their anchor tables match the OLD phrasing "I want my daughter to stay with me" and do not yet recognise the new "I want my daughter to remain with me". The record's gold labels, spans and `expected_sections` are intact and correct (verified by hand: "I want my daughter to remain with me. She is only two years old…" with custody_claim/minor_child/child_fact spans). No other record changed acceptance status (gained: none). **Lane F5 must add anchors for the new phrasings** ("remain with me", "continue living with me", "divorce decree against my husband", "still pending in the family court", "purchased a plot", "gives me nothing at all", "All I need is", "no wish to live with him again", "return home and live with me") when it fixes verifier coverage — this is a verifier-coverage gap, not a label error.
- **Stale audit outputs:** `data/synthetic_v8/ingest_merged/{split_audit,rejected,accepted}.jsonl` still describe the pre-fix corpus (old sha256, old RES ids, refs measured on 45 accepted). They were NOT hand-edited (filed results). The coordinator's ingest re-run on the fixed corpus supersedes them; my `/tmp/laneF1/ingest_fixed/split_audit.json` is the preview of that re-run (refs section only — the rest of its verdict is the known F1/F4 failure state).
- Nothing else open in Lane F1 scope. No accuracy number claimed anywhere in this work.

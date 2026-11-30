# Lane 2 — Training Template / Record Schema Redesign (Hardcore Fine-Tuning Plan)

- **Lane:** 2 (Template redesign)
- **Date:** 2026-11-29
- **Status:** Planning only. No training, no pushes, no code changes. Nothing here claims 70% or any accuracy — every number below is a design target or a measured baseline quoted from the diagnosis, not a result.
- **Working copy:** `/home/hatch/workspace/laya-v71-work`
- **Inputs read:** `data/synthetic_v7_1/schema.json`, sample train records (SYN-TR-0001…0005), `docs/70-percent-plan.md`, post-training diagnosis (`docs/post-training-diagnosis.md` in the goal files).
- **Depends on:** Lane 1 (20+ core keywords with meaning / scenarios / conditions). This lane does **not** wait for Lane 1 — the schema is designed generically so any Lane 1 keyword family slots in. Lane 1's keyword entries map 1:1 onto `section_context[].keyword_id`.

## 0. What is wrong with the current template (verified, not re-derived)

From the diagnosis and the sampled records:

1. **No article/section context anywhere in the record.** A v7.1 record carries `issues` (11 heads), `facts` (28 heads), `enums`, `spans`, `meta.blocks`. There is no act name, no section number, no section meaning. Verified: only 58/7,500 train questions mention any act name, 0 mention "section". The model outputs issue/fact labels only and never a section; section meanings live in the decision graph (Stage 2), which the classifier never saw. The classifier therefore cannot learn what HMA s.24, BNSS s.144, PWDVA s.18, HMA s.27 *mean* — it can only learn which template phrases correlate with which label.
2. **Template grammar, not language.** Records are built from `meta.blocks` (e.g. `quoted_maintenance`, `multi_ask_maint_stridhan`, `custody_mother`). Result, measured: frozen-500 499/500 (99.8%) vs Kaanoon 6/28 (21.4%) vs Brutal 114/230 (49.6%) on the same checkpoint. 500/500 validation items share a block signature with train. The learning curve 2k→4k→7.5k (65.8%→94.0%→99.8% frozen) is a template-memorisation curve; real-text accuracy went *down* vs rule-based.
3. **No fact binding.** Facts are bare per-head states (`proceeding_pending_hma: supported`, `demand_made: unknown`). Nothing says *whose* proceeding, *which* event, *which* person a fact belongs to. This is the 70% plan's P0 gap (A8 / GPT-RERUN): extracting `proceeding_pending = 1` AND `demand_made = 1` does not establish both refer to the legally relevant event/claimant. Two proceedings or two people in one narrative (e.g. wife's maintenance case pending + husband's divorce case filed; mother asking for her daughter) can and do get mixed up.
4. **Starved rare states.** Fact states train+val: unknown 87.2%, supported 11.7%, denied 1.0%, **conflicting 0.1% (236 labels)**. Issue intents: uncertain 84.9%, requested 10.3%, incidental 4.0%, **denied 0.8% (725)**. The new schema must force minimum counts for denied/conflicting (see §6).
5. **Labels are graph-derived, not independent.** `validation.jsonl` carries no `expected_sections`; sections are produced by running Graph v4 on gold labels. The new record carries `expected_sections` as **independently annotated** labels (annotator states the sections from the scenario + section meanings, never by running the graph), so the graph-oracle test (A2) stops being tautological.
6. **Default-pair failure signature.** On Kaanoon the classifier over-fires bnss-144 + pwdva-20 (15/22 misses each); on Brutal it under-fires them (top FNs, 24/23). It has no reliable signal for the maintenance pair. Phase C minimal pairs must target this pair first (§5, §7).
7. **Custody triple silence.** All 5 silent Kaanoon items expect gwa-1890 + hmga-1956-s6 + welfare-principle. Residence (pwdva-17/18/19) missed in 5/8 16-Q misses. These clusters get the largest Phase C allocation and dedicated minimal pairs.

**Design principle (Nivedh, 2026-11-29 voice call):** the model must learn the core legal concepts themselves (BNS, BNSS, HMA, etc.) end to end — normal layman questions **plus** full article-section context. The fix is **not** to paste section numbers into the question text (that teaches keyword matching). It is to carry section context as structured supervision alongside a natural narrative, with a controlled second training view that grounds the concept (see §1.4).

## 1. New training-record schema (v8)

One record = one full scenario + one layman question narrative + full supervision. JSON, one object per line (JSONL). Field names are frozen by this document; any rename needs a schema-version bump.

### 1.1 Top-level fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `id` | string | yes | `LAYA8-<FAMILY>-<NNNN>` e.g. `LAYA8-MAINT-0142`. Stable, unique, never reused. |
| `schema_version` | string | yes | `"8.0"` for all records under this redesign. |
| `lang` | enum | yes | `"en"` \| `"kn"` (Kannada script) \| `"kn_roman"` (Kanglish). One record = one language. Parallel-language versions of the same scenario are **separate records** sharing a `scenario_family_id`, never translations counted as independent coverage. |
| `text` | string | yes | The **only** thing the classifier sees at inference time. A natural layman narrative (see §2). 30–220 words. Must NOT contain act names, section numbers, or legal jargon in ≥80% of records (see §1.4). |
| `scenario` | object | yes | Structured scenario the text was generated from (§1.2). |
| `people` | array of object | yes | Every person in the scenario, with a stable id (§1.3). Min 1. |
| `proceedings` | array of object | yes | Every proceeding/case mentioned or implied (may be empty `[]` if none). Each has its own id so facts bind to it (§1.3). |
| `facts` | array of object | yes | **Bound** facts (§1.3). Replaces the flat 28-key fact dict. |
| `issues` | object | yes | The 11 v7.1 issue heads, same keys and 4 intents (`requested`/`incidental`/`denied`/`uncertain`), kept for backward compatibility with the graph input contract. |
| `enums` | object | yes | `claimant_sex`, `claimant_role`, `modality_time` — same enums as v7.1, plus `claimant_person_id` (new, binds the enums to a person). |
| `section_context` | array of object | yes | Full article-section context (§1.5). Min 1 entry; typically 1–4. This is the core addition. |
| `expected_sections` | array of string | yes | Independently annotated section ids (e.g. `["bnss-144", "pwdva-20"]`), sorted, deduped. May be `[]` (empty-expected: the correct answer is no section — 5 Kaanoon items are of this type and the classifier over-fired on all 5). **Never generated by running Graph v4.** |
| `spans` | array of object | yes | Evidence spans (§1.6). May be `[]` only if the record is empty-expected *and* no fact is supported. |
| `provenance` | object | yes | Generation + verification audit trail (§1.7). |
| `meta` | object | yes | Split/grouping keys (§4). `blocks` is **deleted** — no template-block field may exist in v8. |

### 1.2 `scenario` — the fact bundle the narrative is generated from

```json
"scenario": {
  "summary": "Wife, married 6 years, husband stopped monthly money 4 months ago; she wants monthly support while living separately.",
  "who": "wife (speaker) asks for herself; husband earns, wife does not work",
  "what_happened": "Husband stopped giving household money 4 months ago after a quarrel; wife moved to her mother's house with their 5-year-old daughter.",
  "what_they_want": "Monthly money to live on, and to stay in the shared house is NOT asked.",
  "timeline": "Money stopped 4 months ago; no case filed yet; no order exists.",
  "distractor": "Husband once mentioned divorce in anger; divorce is NOT asked for.",
  "polarity_notes": "Maintenance is requested; divorce is mentioned but denied as a request.",
  "ambiguity": "none — explicit request, explicit facts"
}
```

All fields strings, plain words, no legal terms. `distractor` is mandatory (may be `"none"`): every record carries 0–1 incidental/mentioned-but-not-requested element, because mention-vs-request is a top failure mode (70% plan §3 veto/gating). `ambiguity` records what is genuinely unclear (`"none"` | short note) — ambiguous records are kept, labelled `uncertain`, never silently resolved.

### 1.3 `people`, `proceedings`, `facts` — fact binding (P0)

**People.** Each person gets a stable id scoped to the record:

```json
"people": [
  {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "does not earn; cares for 5-year-old daughter"},
  {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "employed, earns salary"},
  {"person_id": "P3", "role": "child", "relation": "daughter", "sex": "F", "age_band": "minor_5", "notes": "lives with mother"}
]
```

`role` enum: `speaker_claimant` | `spouse` | `parent` | `child` | `in_law` | `third_party` | `other`. `age_band`: `minor_0_5` | `minor_6_12` | `minor_13_17` | `adult` | `senior` | `unknown`. A record with a child **must** have a `child` person entry — implicit minor mentions ("my 3-year-old") are a known FN cluster, so the person entry forces the annotator to make the child explicit in supervision even when the text only implies it.

**Proceedings.** Each proceeding/case is its own object so two cases cannot merge:

```json
"proceedings": [
  {"proceeding_id": "PR1", "forum": "family_court", "kind": "maintenance", "status": "not_filed", "parties": ["P1", "P2"], "notes": "no case filed yet"}
]
```

`status` enum: `not_filed` | `being_filed` | `pending` | `decree_passed` | `order_exists` | `unknown`. `forum`: `family_court` | `magistrate_court` | `high_court` | `other` | `unknown`. Empty `[]` when no proceeding exists. **Rule:** a fact about a case must name its `proceeding_id`; a fact with no proceeding binds to `null` explicitly, never by omission.

**Facts (bound).** Each fact binds subject + event + polarity + time + evidence:

```json
"facts": [
  {
    "fact_key": "money_fact",
    "subject_id": "P2",
    "about_id": "P1",
    "proceeding_id": null,
    "state": "supported",
    "time": "past_4_months",
    "polarity": "asserted",
    "evidence_span": {"text": "stopped giving me money four months ago", "start": 41, "end": 79},
    "note": "Husband stopped household money; fact belongs to P2's action toward P1."
  }
]
```

- `fact_key`: one of the 28 v7.1 fact keys (kept — the graph input contract depends on them), plus any new v7.2 keys Lane 1/graph-10x adds, each registered in the schema before use. **No key may be emitted that has no graph producer (A1):** the schema file lists the producer for every key.
- `subject_id`: who the fact is about / who did it. `about_id`: who it affects (may equal `subject_id`).
- `state`: `supported` | `denied` | `unknown` | `conflicting` (same 4 states as v7.1).
- `polarity`: `asserted` | `denied` | `hypothetical` | `quoted` | `questioned` — separates "it happened" from "someone said it might happen". A hypothetical fact can never be `supported`.
- `time`: free string anchored to the scenario timeline (`"past_4_months"`, `"ongoing"`, `"future_hypothetical"`, `"unknown"`).
- `evidence_span`: exact substring + char offsets into `text`. Every `supported`/`denied` fact **must** have one; `unknown` facts have `null`.
- **Two-proceeding rule:** if `proceedings` has ≥2 entries, every fact with a non-null `proceeding_id` is checked by the verifier that its subject matches a party of that proceeding; a mismatch rejects the record.
- **Role-swap test (acceptance):** for every record with ≥2 people, the verifier constructs the role-swapped reading (swap P1/P2 subjects) and confirms the labels change — if they don't, the record carries no binding signal and is rejected as uninformative.

Backward compatibility: the flat 28-key fact dict is derivable from `facts[]` by taking, per key, the state of the fact bound to the legally relevant subject/proceeding (resolution rule: prefer the fact whose `proceeding_id` matches the proceeding named in `what_they_want`, else the most recent). The derivation function lives in the training pipeline, not in the record — the record stores the bound form only.

### 1.4 The two training views (how section context is learned without keyword matching)

The classifier at inference sees only `text`. If section names were pasted into `text`, the model would learn "HMA s.24 → maintenance" as string matching and fail on real questions that never name a section (58/7,500 mention an act). So:

- **View A — deployment view (100% of records):** input = `text` only. Labels = issues + bound facts + `expected_sections`. This is what is evaluated.
- **View B — concept-grounding view (auxiliary, same records, second pass):** input = `text` + a `section gloss` appended as a separate segment: for each entry in `section_context`, one plain-words sentence — e.g. `"[CONCEPT] Under the Hindu Marriage Act, section 24: a spouse who cannot support themselves can ask the court for monthly money while the case is going on."` The gloss uses the section **meaning**, never the bare citation alone, and the section number appears only inside the gloss. View B trains an auxiliary section-prediction head (multi-label over the 83 sections) with its own loss term; View A keeps the existing issue/fact heads. At inference only View A runs.
- **Act-name budget in `text`:** ≤20% of records may mention an act name or "section" in the layman narrative itself (people do sometimes say "under section 125"), and those records are flagged `provenance.text_mentions_act: true` so the split audit can check they are not concentrated in one split. The other ≥80% must read like a person who has never heard of the Act — because that is who asks.
- **Why this satisfies Nivedh's instruction:** the model is fed article-section context end to end (View B + `section_context` supervision on every record), while View A forces it to recognise the *concept* from layman facts, not the citation string.

### 1.5 `section_context` — full article-section context per record

One entry per section in `expected_sections` (plus, where relevant, one *considered-and-rejected* entry — see below):

```json
"section_context": [
  {
    "keyword_id": "maintenance_monthly",
    "act": "Bharatiya Nagarik Suraksha Sanhita, 2023",
    "act_short": "BNSS",
    "section": "144",
    "section_id": "bnss-144",
    "section_meaning_plain": "A wife, child or parent who cannot support themselves can ask a Magistrate to order monthly maintenance from the person legally bound to maintain them.",
    "conditions": ["claimant cannot maintain themselves", "respondent has sufficient means", "respondent neglected or refused to maintain"],
    "why_applies_here": "P1 (wife) does not earn; P2 (husband) earns and stopped giving money 4 months ago; no order exists yet.",
    "applies": true
  }
]
```

- `keyword_id`: Lane 1's keyword id (e.g. `maintenance_monthly`, `custody_welfare`, `residence_lockout`). Until Lane 1 lands, use the provisional family ids in §3; a mechanical remap pass renames them when Lane 1 ships — the remap is a string replacement on `keyword_id` only, labels untouched.
- `act` / `act_short` / `section` / `section_id`: the full citation. `section_id` uses the graph's id format (`bnss-144`, `hma-24`, `pwdva-18`) so supervision joins directly to graph routes.
- `section_meaning_plain`: 1–2 sentences, plain words, no legal jargon. **Source rule:** meaning text must come from Lane 1 / the graph-10x statutory-meaning file, or be drafted and then verified against India Code / the graph meaning — never invented by the generator LLM. The generator may paraphrase a supplied meaning; it may not originate one.
- `conditions`: the conditions the section needs, in plain words (from Lane 1). The verifier checks each condition against the scenario: every condition must be marked satisfied / not-satisfied / unknown in `why_applies_here` or in a `condition_status` map (optional field, recommended for high-fan-out sections).
- `why_applies_here`: one sentence tying the section to *this* scenario's bound facts (names person ids). This is what stops the model learning "maintenance question → bnss-144" as a reflex: the link is always through the facts.
- `applies`: `true` for sections in `expected_sections`. A record may also carry **one** `applies: false` entry — a section that looks relevant but does NOT apply, with `why_applies_here` explaining why (e.g. "HMA s.13 divorce considered: P1 explicitly does not want divorce, so it does not apply"). These considered-and-rejected entries are the antidote to the default-pair over-firing (bnss-144 + pwdva-20 on empty-expected Kaanoon items). Cap: ≤1 rejected entry per record, and rejected entries are never in `expected_sections`.

### 1.6 `spans` — evidence spans (clause supervision, A3)

```json
"spans": [
  {"key": "maintenance", "kind": "issue", "text": "monthly money to live on", "start": 88, "end": 112, "person_id": "P1", "proceeding_id": null},
  {"key": "money_fact", "kind": "fact", "text": "stopped giving me money four months ago", "start": 41, "end": 79, "person_id": "P2", "proceeding_id": null}
]
```

- Same shape as v7.1 spans, plus `person_id` / `proceeding_id` binding on every span.
- **A3 rule (hard):** spans are the *only* source of clause-level supervision. Question-level labels are never copied onto every clause. Where a clause has no span, its clause loss is masked. The training code must be audited against this (A3 gate) before Run #2.
- Span offsets are validated mechanically (substring match at `[start, end)`); a mismatch rejects the record at ingest.

### 1.7 `provenance` — audit trail (every record)

```json
"provenance": {
  "generator": "llm-diversified-v8",
  "generator_model": "<model name + version, filled at generation time>",
  "generator_prompt_version": "v8.1",
  "seed_scenario_id": "SC-MAINT-0142",
  "source": "fact_bundle",
  "verifier_a": {"model": "<open-weight verifier 1>", "verdict": "pass", "extracted_labels_match": true},
  "verifier_b": {"model": "<open-weight verifier 2>", "verdict": "pass", "extracted_labels_match": true},
  "human_spot_check": "not_checked",
  "text_mentions_act": false,
  "created": "2026-12-01"
}
```

- `source` enum: `fact_bundle` (generated from a structured scenario — the only allowed source for Phase C) | `human_written` (Human-300 only, never in training) | `template` (**forbidden in v8** — ingest rejects it).
- `seed_scenario_id`: the abstract scenario this narrative came from; all narratives from one seed share a `scenario_family_id` (see §4) and are grouped together in splits.
- Dual-verifier fields are filled by the pipeline (§5); `human_spot_check`: `not_checked` | `checked_pass` | `checked_fail`.
- No credential, API key, or endpoint may appear in any provenance field — ever.

### 1.8 Full minimal record skeleton (copy-paste for the generator prompt)

```json
{
  "id": "LAYA8-<FAMILY>-<NNNN>",
  "schema_version": "8.0",
  "lang": "en | kn | kn_roman",
  "text": "<30-220 word layman narrative>",
  "scenario": {"summary": "", "who": "", "what_happened": "", "what_they_want": "", "timeline": "", "distractor": "", "polarity_notes": "", "ambiguity": ""},
  "people": [{"person_id": "", "role": "", "relation": "", "sex": "", "age_band": "", "notes": ""}],
  "proceedings": [{"proceeding_id": "", "forum": "", "kind": "", "status": "", "parties": [], "notes": ""}],
  "facts": [{"fact_key": "", "subject_id": "", "about_id": "", "proceeding_id": null, "state": "", "polarity": "", "time": "", "evidence_span": {"text": "", "start": 0, "end": 0}, "note": ""}],
  "issues": {"maintenance": "", "custody": "", "residence": "", "divorce": "", "stridhan": "", "joint_property": "", "violence": "", "dv_compensation": "", "restitution": "", "birth_certificate": "", "procedure": ""},
  "enums": {"claimant_sex": "", "claimant_role": "", "modality_time": "", "claimant_person_id": ""},
  "section_context": [{"keyword_id": "", "act": "", "act_short": "", "section": "", "section_id": "", "section_meaning_plain": "", "conditions": [], "why_applies_here": "", "applies": true}],
  "expected_sections": [],
  "spans": [{"key": "", "kind": "", "text": "", "start": 0, "end": 0, "person_id": "", "proceeding_id": null}],
  "provenance": {"generator": "", "generator_model": "", "generator_prompt_version": "", "seed_scenario_id": "", "source": "fact_bundle", "verifier_a": {}, "verifier_b": {}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": ""},
  "meta": {"scenario_family_id": "", "language_group": "", "split": "train", "cluster": ""}
}
```

`meta.cluster` reuses the 70% plan Phase C cluster names (residence_lockout, joint_property_stridhan, custody_welfare, divorce_stage, multi_issue, scope_negation_role, maintenance_enforcement). `meta.language_group` groups the EN/KN/Kanglish siblings of one scenario so parallel versions never split across train/val.

## 2. Scenario-based design — how a record is built

1. **Start from a fact bundle, never from a sentence.** A bundle = 3–5 active facts + 1 incidental distractor + claimant role + timeline + polarity (70% plan Phase C). The bundle is written first as a `scenario` object (§1.2) with Lane 1 keyword ids attached.
2. **Attach section context before any prose exists.** For the bundle, list the sections that apply (from Lane 1 keyword → section mapping + graph routes) and write `section_context` + `expected_sections` from the *scenario*, not from the text. This is what makes labels independent of surface phrasing.
3. **Generate the narrative independently per language.** EN, KN script, and Kanglish narratives are generated from the same scenario bundle by separate prompts — **never** by translating an English record (70% plan, GPT-RERUN). Each language's narrative must sound like a person speaking that language: Kannada narratives use spoken Kannada (not formal written Kannada), Kanglish uses natural Romanised Kannada with English loanwords where speakers actually use them.
4. **Layman-register rules for `text`:**
   - No act names, section numbers, or Latin/legal terms in ≥80% of records (§1.4).
   - People say "monthly money", "my gold", "thrown out of the house", "my 3-year-old", "he comes home drunk and hits me" — never "maintenance under BNSS 144", "stridhan", "shared household", "welfare principle". The legal concept must be *inferable*, not *stated*.
   - Messy is good: hesitations, background before the question, the question at the end, quoted speech ("he said…"), third-party framing ("I am asking for my sister…"), hypotheticals ("if I file… what happens?"). 40% of records must be multi-sentence narratives (≥3 sentences), not single-sentence asks.
   - Negation and scope traps are first-class: "I do NOT want a divorce", "my husband mentioned divorce but I want him back", "my mother-in-law took my gold, not my husband" — the person and polarity must be recoverable from the text alone.
5. **Bind, then verify (§5).** Facts, spans, and section links are extracted back from the finished text by two independent verifiers; any drift rejects the record.

## 3. Keyword families and worked examples

Eight families below (the 70% plan's seven Phase C clusters + adoption/succession as Lane-1-dependent extensions). **24 worked examples total: 3 per family.** Each example is a complete v8 record (abbreviated only where noted: `scenario` shown in full; `people`/`proceedings` shown in full; `facts` shows the 2–3 decisive bound facts plus a note of the remaining ones; `section_context` shown in full; `issues` shown in full). In the real corpus every field in §1.8 is present and complete — abbreviation here is a documentation convenience, not a schema option.

**Section ids used below** are the graph v4.2 ids as recorded in the diagnosis/70% plan (bnss-144, pwdva-17/18/19/20, hma-9/13/13b/24/25/26/27, bns-316, gwa-1890, hmga-1956-s6, welfare-principle). **Adoption/succession sections are provisional** (marked †): Lane 1 + graph-10x must confirm the exact section ids and meanings before any record in those families is generated; the examples show the *shape*, and their `section_id` values must be replaced with verified ids. If Lane 1 finds adoption/succession outside the 83-section graph, those families are generated as `expected_sections: []` + `applies: false` context entries only, or deferred — never with invented section ids.

**Family index:** F1 Maintenance · F2 Custody & welfare · F3 Divorce stage & ancillary relief · F4 Residence, lockout & DV safety · F5 Stridhan & joint property · F6 Restitution · F7 Adoption † · F8 Succession †

---

### F1 — Maintenance (bnss-144, pwdva-20, hma-24, hma-25)

**F1-E1 — Monthly maintenance, nothing filed yet (EN)**

```json
{
  "id": "LAYA8-MAINT-0001", "schema_version": "8.0", "lang": "en",
  "text": "My husband stopped giving me money four months ago after a big fight. I don't work, and I moved to my mother's house with my five-year-old daughter. I just need monthly money to live on. We have not gone to any court yet. What can I do?",
  "scenario": {"summary": "Wife, no income, husband stopped household money 4 months ago; wants monthly support; no case filed.", "who": "wife (speaker) asks for herself; husband earns", "what_happened": "Husband stopped giving money 4 months ago after a quarrel; wife moved to mother's house with 5-year-old daughter.", "what_they_want": "Monthly money to live on.", "timeline": "Money stopped 4 months ago; no case filed; no order exists.", "distractor": "None.", "polarity_notes": "Maintenance requested; nothing else asked.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "does not earn"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "employed, earns salary"},
    {"person_id": "P3", "role": "child", "relation": "daughter", "sex": "F", "age_band": "minor_0_5", "notes": "5 years old, lives with mother"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "money_fact", "subject_id": "P2", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "past_4_months", "evidence_span": {"text": "stopped giving me money four months ago", "start": 11, "end": 49}, "note": "P2 stopped money to P1."},
    {"fact_key": "child_fact", "subject_id": "P3", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "my five-year-old daughter", "start": 108, "end": 132}, "note": "Minor child lives with P1."},
    {"fact_key": "minor_child", "subject_id": "P3", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "five-year-old", "start": 112, "end": 125}, "note": "Child is a minor."}
  ],
  "issues": {"maintenance": "requested", "custody": "uncertain", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "maintenance_monthly", "act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "act_short": "BNSS", "section": "144", "section_id": "bnss-144", "section_meaning_plain": "A wife, child or parent who cannot support themselves can ask a Magistrate to order monthly maintenance from the person legally bound to maintain them.", "conditions": ["claimant cannot maintain themselves", "respondent has sufficient means", "respondent neglected or refused to maintain"], "why_applies_here": "P1 does not earn; P2 earns and stopped giving money 4 months ago; no order exists yet.", "applies": true},
    {"keyword_id": "maintenance_monthly", "act": "Protection of Women from Domestic Violence Act, 2005", "act_short": "PWDVA", "section": "20", "section_id": "pwdva-20", "section_meaning_plain": "A woman facing domestic violence can ask the court for money to cover her living expenses and losses caused by the violence.", "conditions": ["applicant is an aggrieved woman under the Act", "monetary relief is needed for maintenance/losses"], "why_applies_here": "No violence is stated in this scenario, so pwdva-20 is listed as considered-and-rejected, not as applying.", "applies": false}
  ],
  "expected_sections": ["bnss-144"],
  "spans": [{"key": "maintenance", "kind": "issue", "text": "monthly money to live on", "start": 149, "end": 172, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-MAINT-0001", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-MAINT-0001", "language_group": "LG-MAINT-0001", "split": "train", "cluster": "maintenance_enforcement"}
}
```

*Teaching point:* the rejected `pwdva-20` entry is the minimal-pair discipline — the record teaches "maintenance asked + no violence stated → bnss-144 only", directly attacking the default-pair over-fire.

**F1-E2 — Maintenance is NOT the answer: empty-expected, divorce asked (EN)**

```json
{
  "id": "LAYA8-MAINT-0002", "schema_version": "8.0", "lang": "en",
  "text": "My husband and I have lived apart for three years and we both agree the marriage is over. We both earn well and neither of us needs money from the other. We just want the marriage ended by mutual agreement. How do we do that?",
  "scenario": {"summary": "Both spouses earn, live apart 3 years, mutually agree marriage is over; want divorce by mutual consent; no money asked.", "who": "wife (speaker) asks for both; husband agrees", "what_happened": "Living apart 3 years by mutual understanding; both financially independent.", "what_they_want": "Divorce by mutual agreement; no maintenance.", "timeline": "Apart 3 years; no case filed.", "distractor": "Money is mentioned only to say it is NOT needed.", "polarity_notes": "Divorce requested (mutual consent); maintenance explicitly denied as a need.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "earns well"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "earns well, agrees to divorce"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "divorce_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "we just want the marriage ended by mutual agreement", "start": 148, "end": 199}, "note": "Divorce asked by both."},
    {"fact_key": "mutual_consent", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "we both agree the marriage is over", "start": 47, "end": 81}, "note": "Mutual consent stated."},
    {"fact_key": "money_fact", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "denied", "polarity": "denied", "time": "present", "evidence_span": {"text": "neither of us needs money from the other", "start": 108, "end": 147}, "note": "Money need explicitly denied — binds the maintenance-pair rejection to P1/P2."}
  ],
  "issues": {"maintenance": "denied", "custody": "uncertain", "residence": "uncertain", "divorce": "requested", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "divorce_mutual_consent", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "13B", "section_id": "hma-13b", "section_meaning_plain": "A husband and wife who both agree the marriage should end can jointly ask the court for divorce by mutual consent.", "conditions": ["both spouses consent", "living apart for the required period"], "why_applies_here": "P1 and P2 both agree, have lived apart 3 years, and want the marriage ended together.", "applies": true},
    {"keyword_id": "maintenance_monthly", "act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "act_short": "BNSS", "section": "144", "section_id": "bnss-144", "section_meaning_plain": "A wife, child or parent who cannot support themselves can ask a Magistrate to order monthly maintenance.", "conditions": ["claimant cannot maintain themselves"], "why_applies_here": "Considered and rejected: both P1 and P2 earn well and neither needs money — the first condition fails.", "applies": false}
  ],
  "expected_sections": ["hma-13b"],
  "spans": [{"key": "divorce", "kind": "issue", "text": "marriage ended by mutual agreement", "start": 157, "end": 193, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-MAINT-0002", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-MAINT-0002", "language_group": "LG-MAINT-0002", "split": "train", "cluster": "divorce_stage"}
}
```

*Teaching point:* the mirror image of F1-E1 — same "money mentioned" surface, opposite label. This is the maintenance-pair paradox pair (Kaanoon over-fire vs Brutal under-fire) built as a minimal pair.

**F1-E3 — Interim maintenance while divorce case is pending (Kanglish)**

```json
{
  "id": "LAYA8-MAINT-0003", "schema_version": "8.0", "lang": "kn_roman",
  "text": "Nanna divorce case court nalli nadeyuttide, adu mugiyuvavarege nanage kharchige duddu beku. Nanna ganda tingalu duddu koduttilla, nanu kelasa maduttilla. Court inda interim duddu kelabahuda?",
  "scenario": {"summary": "Wife's divorce case pending in court; she has no income and husband gives no monthly money; wants interim money until the case ends.", "who": "wife (speaker) asks for herself; husband is respondent in pending divorce case", "what_happened": "Divorce case pending; husband gives no monthly money; wife does not work.", "what_they_want": "Monthly money from the court until the divorce case finishes.", "timeline": "Divorce case pending now; no maintenance order yet.", "distractor": "Divorce itself is already filed — she is not asking for divorce now, only for money during the case.", "polarity_notes": "Interim maintenance requested; divorce is incidental (already pending).", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "does not work"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "respondent in pending divorce case"}
  ],
  "proceedings": [
    {"proceeding_id": "PR1", "forum": "family_court", "kind": "divorce", "status": "pending", "parties": ["P1", "P2"], "notes": "Divorce case pending; maintenance is asked inside this proceeding."}
  ],
  "facts": [
    {"fact_key": "proceeding_pending_hma", "subject_id": "P1", "about_id": "P2", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "divorce case court nalli nadeyuttide", "start": 6, "end": 41}, "note": "Bound to PR1, the divorce proceeding — not to any other case."},
    {"fact_key": "interim_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "adu mugiyuvavarege nanage kharchige duddu beku", "start": 43, "end": 88}, "note": "Interim money asked, bound to PR1."},
    {"fact_key": "money_fact", "subject_id": "P2", "about_id": "P1", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "tingalu duddu koduttilla", "start": 104, "end": 127}, "note": "P2 gives no monthly money."}
  ],
  "issues": {"maintenance": "requested", "custody": "uncertain", "residence": "uncertain", "divorce": "incidental", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "maintenance_interim", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "24", "section_id": "hma-24", "section_meaning_plain": "While a case under the Hindu Marriage Act is going on, a spouse who cannot support themselves can ask the court for monthly money and case expenses until the case ends.", "conditions": ["a proceeding under the Act is pending", "claimant cannot support themselves during the case"], "why_applies_here": "PR1 (divorce case) is pending; P1 does not work and P2 gives no money.", "applies": true}
  ],
  "expected_sections": ["hma-24"],
  "spans": [{"key": "maintenance", "kind": "issue", "text": "interim duddu", "start": 155, "end": 168, "person_id": "P1", "proceeding_id": "PR1"}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-MAINT-0003", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-MAINT-0003", "language_group": "LG-MAINT-0003", "split": "train", "cluster": "maintenance_enforcement"}
}
```

*Teaching point:* fact binding in action — `interim_asked` and `proceeding_pending_hma` both bind to PR1. Without the binding, a second proceeding in the same narrative would be indistinguishable.

---

### F2 — Custody & welfare (gwa-1890, hmga-1956-s6, welfare-principle, hma-26)

**F2-E1 — Custody asked, child named only by age (EN)**

```json
{
  "id": "LAYA8-CUST-0001", "schema_version": "8.0", "lang": "en",
  "text": "My husband and I separated last year. My three-year-old stays with me, but now he says he will take her away. She goes to a nursery near my house and she is scared of him when he shouts. I want her to stay with me. Can the court keep her with me?",
  "scenario": {"summary": "Separated mother, 3-year-old daughter lives with her; father threatens to take the child; child is settled and afraid of father's shouting; mother wants custody.", "who": "mother (speaker) asks for custody of her daughter; father is the other parent", "what_happened": "Separated last year; daughter lives with mother; father says he will take her; child is scared when father shouts.", "what_they_want": "Daughter to stay with the mother.", "timeline": "Separated last year; no case filed; threat is recent.", "distractor": "No maintenance asked; no divorce asked.", "polarity_notes": "Custody requested; welfare triggers present (age 3, settled nursery, fear).", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "mother", "sex": "F", "age_band": "adult", "notes": "child lives with her"},
    {"person_id": "P2", "role": "spouse", "relation": "father", "sex": "M", "age_band": "adult", "notes": "threatens to take child; shouts"},
    {"person_id": "P3", "role": "child", "relation": "daughter", "sex": "F", "age_band": "minor_0_5", "notes": "3 years old, nursery near mother's house, scared of father's shouting"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "custody_claim", "subject_id": "P1", "about_id": "P3", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "I want her to stay with me", "start": 178, "end": 205}, "note": "Custody claimed by P1 for P3."},
    {"fact_key": "minor_child", "subject_id": "P3", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "My three-year-old", "start": 36, "end": 54}, "note": "Implicit minor mention — 'three-year-old' is the only age signal; person entry makes it explicit."},
    {"fact_key": "child_safety_risk", "subject_id": "P2", "about_id": "P3", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "she is scared of him when he shouts", "start": 141, "end": 177}, "note": "Welfare trigger: fear of P2."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "requested", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "parent", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "custody_welfare", "act": "Guardians and Wards Act, 1890", "act_short": "GWA", "section": "1890", "section_id": "gwa-1890", "section_meaning_plain": "The court can decide who should be the guardian of a minor child, and it decides based on what is best for the child's welfare.", "conditions": ["child is a minor", "guardianship/custody is in dispute"], "why_applies_here": "P3 is 3 years old; P1 and P2 dispute where P3 should live.", "applies": true},
    {"keyword_id": "custody_welfare", "act": "Hindu Minority and Guardianship Act, 1956", "act_short": "HMGA", "section": "6", "section_id": "hmga-1956-s6", "section_meaning_plain": "For a Hindu minor child, the father is generally the natural guardian, but the mother is the guardian for a child below five years, and the child's welfare is the top consideration.", "conditions": ["child is a Hindu minor", "child is below five years (mother as guardian)"], "why_applies_here": "P3 is 3, below five; P1 is the mother.", "applies": true},
    {"keyword_id": "custody_welfare", "act": "—", "act_short": "—", "section": "welfare principle", "section_id": "welfare-principle", "section_meaning_plain": "In any decision about a child, the child's welfare — safety, stability, schooling and emotional wellbeing — comes first, above either parent's claim.", "conditions": ["a decision affecting a minor child is being made"], "why_applies_here": "P3 is settled in nursery near P1 and is scared of P2's shouting; welfare points to P1.", "applies": true}
  ],
  "expected_sections": ["gwa-1890", "hmga-1956-s6", "welfare-principle"],
  "spans": [{"key": "custody", "kind": "issue", "text": "keep her with me", "start": 224, "end": 240, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-CUST-0001", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-CUST-0001", "language_group": "LG-CUST-0001", "split": "train", "cluster": "custody_welfare"}
}
```

*Teaching point:* the custody triple that went silent on all 5 Kaanoon items. The word "custody" never appears in the text — the model must infer it from "I want her to stay with me" + a 3-year-old + fear.

**F2-E2 — Custody mentioned, NOT requested (minimal pair to F2-E1, EN)**

```json
{
  "id": "LAYA8-CUST-0002", "schema_version": "8.0", "lang": "en",
  "text": "My husband left me and our two children last month and gives no money. I need monthly money for the children and myself. He has not asked for the children and I am not asking the court about where they live — they are with me and that is settled. I only need money.",
  "scenario": {"summary": "Husband left, gives no money; wife needs monthly money for herself and 2 children; custody is settled and NOT asked.", "who": "mother (speaker) asks for maintenance only", "what_happened": "Husband left last month; no money; children live with mother, no dispute about them.", "what_they_want": "Monthly money only.", "timeline": "Left last month; no case filed.", "distractor": "Children and where they live are mentioned — but explicitly NOT in dispute.", "polarity_notes": "Maintenance requested; custody mentioned but explicitly not requested.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife/mother", "sex": "F", "age_band": "adult", "notes": "no income stated"},
    {"person_id": "P2", "role": "spouse", "relation": "husband/father", "sex": "M", "age_band": "adult", "notes": "left, gives no money"},
    {"person_id": "P3", "role": "child", "relation": "child", "sex": "U", "age_band": "minor_6_12", "notes": "two children, live with mother"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "money_fact", "subject_id": "P2", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "past_1_month", "evidence_span": {"text": "gives no money", "start": 47, "end": 61}, "note": "P2 gives no money."},
    {"fact_key": "custody_claim", "subject_id": "P1", "about_id": "P3", "proceeding_id": null, "state": "denied", "polarity": "denied", "time": "present", "evidence_span": {"text": "I am not asking the court about where they live", "start": 139, "end": 183}, "note": "Custody explicitly NOT asked — the mention-vs-request distinction, bound to P1/P3."},
    {"fact_key": "child_maintenance_only", "subject_id": "P1", "about_id": "P3", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "monthly money for the children and myself", "start": 76, "end": 115}, "note": "Money is for children + self, not a custody claim."}
  ],
  "issues": {"maintenance": "requested", "custody": "denied", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "maintenance_monthly", "act": "Bharatiya Nagarik Suraksha Sanhita, 2023", "act_short": "BNSS", "section": "144", "section_id": "bnss-144", "section_meaning_plain": "A wife, child or parent who cannot support themselves can ask a Magistrate to order monthly maintenance.", "conditions": ["claimant cannot maintain themselves", "respondent neglected or refused to maintain"], "why_applies_here": "P1 and P3 depend on P2, who left and gives no money.", "applies": true},
    {"keyword_id": "custody_welfare", "act": "Guardians and Wards Act, 1890", "act_short": "GWA", "section": "1890", "section_id": "gwa-1890", "section_meaning_plain": "The court can decide who should be the guardian of a minor child.", "conditions": ["guardianship/custody is in dispute"], "why_applies_here": "Considered and rejected: P1 states where the children live is settled and she is not asking about it — no dispute exists.", "applies": false}
  ],
  "expected_sections": ["bnss-144"],
  "spans": [{"key": "maintenance", "kind": "issue", "text": "monthly money for the children and myself", "start": 76, "end": 115, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-CUST-0002", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-CUST-0002", "language_group": "LG-CUST-0002", "split": "train", "cluster": "custody_welfare"}
}
```

*Teaching point:* the 16-Q H1 failure in reverse — the classifier over-fired the custody triple on a maintenance question. Children mentioned + money asked must not trigger custody.

**F2-E3 — Third party asks for a child: grandmother (Kannada script)**

```json
{
  "id": "LAYA8-CUST-0003", "schema_version": "8.0", "lang": "kn",
  "text": "ನನ್ನ ಮಗಳು ತೀರಿಕೊಂಡಳು. ಅವಳ ಏಳು ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆ ಇದ್ದಾನೆ. ಅವನ ತಂದೆ ಮಗುವನ್ನು ತೆಗೆದುಕೊಂಡು ಹೋಗುತ್ತೇನೆ ಎಂದು ಹೇಳುತ್ತಿದ್ದಾನೆ. ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ. ನನಗೆ ಏನು ಮಾಡಬಹುದು?",
  "scenario": {"summary": "Grandmother cares for 7-year-old grandson after daughter's death; father wants to take the child; grandmother wants the child to stay with her.", "who": "maternal grandmother (speaker) asks for herself, on the child's behalf; father is the other claimant", "what_happened": "Daughter (mother) died; grandson lives with grandmother; father says he will take the child.", "what_they_want": "Grandson to stay with grandmother.", "timeline": "Daughter died recently; no case filed.", "distractor": "The father is the natural guardian in the usual case — but the child's settled life with the grandmother is the welfare question.", "polarity_notes": "Custody requested by a third party (grandmother), not a parent. Role matters: claimant_role is 'other', not 'parent'.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "maternal grandmother", "sex": "F", "age_band": "senior", "notes": "child lives with her after daughter's death"},
    {"person_id": "P2", "role": "parent", "relation": "father", "sex": "M", "age_band": "adult", "notes": "wants to take the child"},
    {"person_id": "P3", "role": "child", "relation": "grandson", "sex": "M", "age_band": "minor_6_12", "notes": "7 years old, lives with grandmother"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "custody_claim", "subject_id": "P1", "about_id": "P3", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ", "start": 96, "end": 136}, "note": "Custody claimed by P1 (grandmother) for P3 — claimant is NOT a parent."},
    {"fact_key": "minor_child", "subject_id": "P3", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "ಏಳು ವರ್ಷದ ಮಗ", "start": 24, "end": 36}, "note": "Child is 7, a minor."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "requested", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "other", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "custody_welfare", "act": "Guardians and Wards Act, 1890", "act_short": "GWA", "section": "1890", "section_id": "gwa-1890", "section_meaning_plain": "The court can decide who should be the guardian of a minor child, and it decides based on what is best for the child's welfare.", "conditions": ["child is a minor", "guardianship/custody is in dispute"], "why_applies_here": "P3 is 7; P1 and P2 dispute where P3 should live.", "applies": true},
    {"keyword_id": "custody_welfare", "act": "—", "act_short": "—", "section": "welfare principle", "section_id": "welfare-principle", "section_meaning_plain": "In any decision about a child, the child's welfare comes first.", "conditions": ["a decision affecting a minor child is being made"], "why_applies_here": "P3 is settled with P1 after his mother's death; welfare is the deciding question.", "applies": true}
  ],
  "expected_sections": ["gwa-1890", "welfare-principle"],
  "spans": [{"key": "custody", "kind": "issue", "text": "ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು", "start": 96, "end": 122, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-CUST-0003", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-CUST-0003", "language_group": "LG-CUST-0003", "split": "train", "cluster": "custody_welfare"}
}
```

*Teaching point:* third-party claimant — the 70% plan's veto warning ("someone asking on behalf of their sister can still be making a genuine legal request"). `claimant_role: other` must not suppress the custody issue. Note hmga-1956-s6 is deliberately absent here: the claimant is a grandmother, not a parent, so the HMGA s.6 natural-guardian entry does not apply — the verifier must check that distinction.

---

### F3 — Divorce stage & ancillary relief (hma-13, hma-13b, hma-24, hma-25, hma-9)

**F3-E1 — Contested divorce, cruelty stated (EN)**

```json
{
  "id": "LAYA8-DIV-0001", "schema_version": "8.0", "lang": "en",
  "text": "My husband beats me and drinks every day. I cannot live with him any more. I want the marriage to end. He will not agree to anything. Can I get a divorce even if he refuses?",
  "scenario": {"summary": "Wife faces daily drinking and beatings; wants the marriage ended; husband will not agree.", "who": "wife (speaker) asks for herself", "what_happened": "Husband drinks daily and beats wife; wife cannot continue living with him.", "what_they_want": "Marriage ended despite husband's refusal.", "timeline": "Ongoing; no case filed.", "distractor": "Violence is stated — but no separate compensation or residence order is asked.", "polarity_notes": "Divorce requested, contested (no mutual consent).", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "faces beatings"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "drinks daily, beats wife, will not agree"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "divorce_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "I want the marriage to end", "start": 44, "end": 71}, "note": "Divorce asked by P1."},
    {"fact_key": "mutual_consent", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "denied", "polarity": "denied", "time": "present", "evidence_span": {"text": "He will not agree to anything", "start": 73, "end": 102}, "note": "Mutual consent denied — this is what separates hma-13 from hma-13b."},
    {"fact_key": "violence", "subject_id": "P2", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "My husband beats me", "start": 0, "end": 20}, "note": "Violence by P2 against P1."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "requested", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "requested", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "divorce_contested", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "13", "section_id": "hma-13", "section_meaning_plain": "Either spouse can ask the court to end the marriage on specific grounds, such as cruelty, even if the other spouse does not agree.", "conditions": ["a valid ground exists (here, cruelty)", "the asking spouse wants the marriage ended"], "why_applies_here": "P2 beats P1 (cruelty); P1 wants the marriage ended; P2 will not agree.", "applies": true},
    {"keyword_id": "divorce_mutual_consent", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "13B", "section_id": "hma-13b", "section_meaning_plain": "A husband and wife who both agree can jointly ask for divorce by mutual consent.", "conditions": ["both spouses consent"], "why_applies_here": "Considered and rejected: P2 will not agree, so mutual consent fails.", "applies": false}
  ],
  "expected_sections": ["hma-13"],
  "spans": [{"key": "divorce", "kind": "issue", "text": "I want the marriage to end", "start": 44, "end": 71, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-DIV-0001", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-DIV-0001", "language_group": "LG-DIV-0001", "split": "train", "cluster": "divorce_stage"}
}
```

*Teaching point:* the hma-13 vs hma-13b collision (diagnosis §#8 — the only frozen-500 miss, SYN-VA-0105). The distinguishing fact is `mutual_consent: denied`, bound to P1/P2. **Open item:** the PC-5 rename/merge decision on hma-13 vs hma-13b is still open; if it merges the two ids, every F3 record is relabelled mechanically from `mutual_consent` — which is exactly why the fact is stored bound and separately from the label.

**F3-E2 — Divorce already filed vs divorce merely talked about (EN)**

```json
{
  "id": "LAYA8-DIV-0002", "schema_version": "8.0", "lang": "en",
  "text": "My husband filed for divorce last month and I got the court notice. I don't want a divorce at all — I want to stay married. But he has also stopped paying the house rent. Can I ask the court for money while his case goes on?",
  "scenario": {"summary": "Husband filed contested divorce last month; wife received notice; she does not want divorce; husband stopped paying rent; she wants money during the case.", "who": "wife (speaker) is respondent in husband's divorce case; asks for money during the case", "what_happened": "Husband filed divorce; notice received; husband stopped paying house rent.", "what_they_want": "Monthly money while his divorce case is pending; she opposes the divorce.", "timeline": "Divorce filed last month, pending now.", "distractor": "Divorce is the husband's ask, not hers — the classic divorce_asked vs being_filed confusion.", "polarity_notes": "Divorce is filed by P2 (being_filed), NOT requested by P1 (divorce_asked denied for P1). Maintenance requested by P1.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "respondent in divorce case; does not want divorce"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "filed divorce; stopped paying rent"}
  ],
  "proceedings": [
    {"proceeding_id": "PR1", "forum": "family_court", "kind": "divorce", "status": "pending", "parties": ["P2", "P1"], "notes": "Filed by P2; P1 is respondent and opposes it."}
  ],
  "facts": [
    {"fact_key": "being_filed", "subject_id": "P2", "about_id": "P1", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "past_1_month", "evidence_span": {"text": "My husband filed for divorce last month", "start": 0, "end": 42}, "note": "Filing is P2's act, bound to PR1."},
    {"fact_key": "divorce_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": "PR1", "state": "denied", "polarity": "denied", "time": "present", "evidence_span": {"text": "I don't want a divorce at all", "start": 72, "end": 100}, "note": "P1 denies asking for divorce — same proceeding, opposite polarity, different subject. This is the fact-binding test."},
    {"fact_key": "interim_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "Can I ask the court for money while his case goes on?", "start": 158, "end": 209}, "note": "Interim money asked by P1 inside PR1."}
  ],
  "issues": {"maintenance": "requested", "custody": "uncertain", "residence": "uncertain", "divorce": "denied", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "maintenance_interim", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "24", "section_id": "hma-24", "section_meaning_plain": "While a case under the Hindu Marriage Act is going on, a spouse who cannot support themselves can ask the court for monthly money until the case ends.", "conditions": ["a proceeding under the Act is pending", "claimant cannot support themselves during the case"], "why_applies_here": "PR1 is pending; P1 needs money while it goes on; P2 stopped paying rent.", "applies": true}
  ],
  "expected_sections": ["hma-24"],
  "spans": [{"key": "maintenance", "kind": "issue", "text": "ask the court for money while his case goes on", "start": 165, "end": 208, "person_id": "P1", "proceeding_id": "PR1"}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-DIV-0002", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-DIV-0002", "language_group": "LG-DIV-0002", "split": "train", "cluster": "divorce_stage"}
}
```

*Teaching point:* `divorce_asked` (P1, denied) vs `being_filed` (P2, supported) in the same proceeding — the exact confusion the 70% plan lists as a minimal-pair target. A flat fact dict cannot represent this; bound facts can.

**F3-E3 — Permanent alimony after divorce decree (Kanglish)**

```json
{
  "id": "LAYA8-DIV-0003", "schema_version": "8.0", "lang": "kn_roman",
  "text": "Nanna divorce aagide, court order bandide. Aadre nanna ganda nanage ondu rupayi kooda kodalla. Divorce aada mele naanu jeevanakkagi duddu kelabahuda? Ondu sari lump sum beku andre aaguttada?",
  "scenario": {"summary": "Divorce decree already passed; ex-husband pays nothing; wife wants permanent support after divorce, possibly as a one-time lump sum.", "who": "divorced wife (speaker) asks for herself", "what_happened": "Divorce decree passed; ex-husband pays nothing afterwards.", "what_they_want": "Permanent money after divorce, possibly one-time lump sum.", "timeline": "Decree passed; no maintenance order exists.", "distractor": "Interim maintenance (during the case) no longer applies — the case is over. The question is post-decree support.", "polarity_notes": "Permanent alimony requested; interim is not applicable (decree passed).", "ambiguity": "Lump sum vs monthly is left open by the speaker — both are the same section's relief."},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "ex-wife", "sex": "F", "age_band": "adult", "notes": "divorced, no income stated"},
    {"person_id": "P2", "role": "spouse", "relation": "ex-husband", "sex": "M", "age_band": "adult", "notes": "pays nothing after decree"}
  ],
  "proceedings": [
    {"proceeding_id": "PR1", "forum": "family_court", "kind": "divorce", "status": "decree_passed", "parties": ["P1", "P2"], "notes": "Decree passed; no maintenance order made."}
  ],
  "facts": [
    {"fact_key": "decree", "subject_id": "P1", "about_id": "P2", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "past", "evidence_span": {"text": "Nanna divorce aagide, court order bandide", "start": 0, "end": 40}, "note": "Decree passed, bound to PR1."},
    {"fact_key": "lump_sum_settlement", "subject_id": "P1", "about_id": "P2", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "Ondu sari lump sum beku andre aaguttada?", "start": 137, "end": 173}, "note": "Lump-sum option asked by P1."},
    {"fact_key": "money_fact", "subject_id": "P2", "about_id": "P1", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "ondu rupayi kooda kodalla", "start": 62, "end": 85}, "note": "P2 pays nothing."}
  ],
  "issues": {"maintenance": "requested", "custody": "uncertain", "residence": "uncertain", "divorce": "incidental", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "maintenance_permanent", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "25", "section_id": "hma-25", "section_meaning_plain": "After a divorce or separation order, the court can order one spouse to pay the other monthly support or a one-time lump sum for their livelihood.", "conditions": ["a decree has been passed", "the asking spouse needs support after the decree"], "why_applies_here": "PR1 decree passed; P2 pays nothing; P1 asks for post-decree support, monthly or lump sum.", "applies": true},
    {"keyword_id": "maintenance_interim", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "24", "section_id": "hma-24", "section_meaning_plain": "While a case is going on, a spouse can ask for monthly money until the case ends.", "conditions": ["a proceeding is pending"], "why_applies_here": "Considered and rejected: PR1 is decreed, not pending — interim relief no longer applies.", "applies": false}
  ],
  "expected_sections": ["hma-25"],
  "spans": [{"key": "maintenance", "kind": "issue", "text": "jeevanakkagi duddu kelabahuda", "start": 102, "end": 129, "person_id": "P1", "proceeding_id": "PR1"}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-DIV-0003", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-DIV-0003", "language_group": "LG-DIV-0003", "split": "train", "cluster": "divorce_stage"}
}
```

*Teaching point:* hma-24 vs hma-25 is a *time* distinction (pending vs decreed), not a wording distinction. The proceeding status field carries it; the narrative alone ("divorce aagide") must be enough for the model.

---

### F4 — Residence, lockout & DV safety (pwdva-17, pwdva-18, pwdva-19, pwdva-20)

**F4-E1 — Thrown out, no violence stated (EN)**

```json
{
  "id": "LAYA8-RES-0001", "schema_version": "8.0", "lang": "en",
  "text": "Last week my husband changed the locks while I was at work. When I came home in the evening he would not open the door. My clothes and my daughter's school books are still inside. I have been staying at my sister's house since then. I just want to go back and live in my own house. What can I do?",
  "scenario": {"summary": "Wife locked out of shared house by husband changing locks; belongings inside; staying with sister; wants to return and live there.", "who": "wife (speaker) asks for herself and her daughter", "what_happened": "Husband changed locks while wife at work; refused entry; wife + daughter staying with sister for a week.", "what_they_want": "To return to and live in the shared house.", "timeline": "Lockout last week, ongoing.", "distractor": "No beating or hitting is stated — lockout without violence. This is the non-violent lockout case the classifier misses.", "polarity_notes": "Residence requested; violence not stated.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "locked out"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "changed locks, refused entry"},
    {"person_id": "P3", "role": "child", "relation": "daughter", "sex": "F", "age_band": "minor_6_12", "notes": "school books inside the house"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "coercive_eviction_or_lockout", "subject_id": "P2", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "past_1_week", "evidence_span": {"text": "my husband changed the locks while I was at work", "start": 10, "end": 57}, "note": "Lockout by P2 against P1."},
    {"fact_key": "residence_claim", "subject_id": "P1", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "I just want to go back and live in my own house", "start": 196, "end": 243}, "note": "Residence claimed by P1."},
    {"fact_key": "violence", "subject_id": "P2", "about_id": "P1", "proceeding_id": null, "state": "unknown", "polarity": "asserted", "time": "unknown", "evidence_span": null, "note": "No violence stated — unknown, NOT denied. The record must not invent a denial."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "requested", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "residence_lockout", "act": "Protection of Women from Domestic Violence Act, 2005", "act_short": "PWDVA", "section": "17", "section_id": "pwdva-17", "section_meaning_plain": "A woman in a domestic relationship has the right to live in the shared household, and she cannot be thrown out of it except by a court order.", "conditions": ["woman is in a domestic relationship", "the house is a shared household"], "why_applies_here": "P1 lived in the house with P2; P2 locked her out without a court order.", "applies": true},
    {"keyword_id": "residence_lockout", "act": "Protection of Women from Domestic Violence Act, 2005", "act_short": "PWDVA", "section": "18", "section_id": "pwdva-18", "section_meaning_plain": "The court can order that the woman must not be thrown out of the shared household and can pass orders to protect her right to live there.", "conditions": ["woman faces dispossession from the shared household"], "why_applies_here": "P2 changed the locks and refuses entry; P1 needs a court order to return.", "applies": true},
    {"keyword_id": "residence_lockout", "act": "Protection of Women from Domestic Violence Act, 2005", "act_short": "PWDVA", "section": "19", "section_id": "pwdva-19", "section_meaning_plain": "The court can order the respondent to provide a residence for the woman, including restraining him from dispossessing her or entering her part of the house.", "conditions": ["residence relief is needed"], "why_applies_here": "P1 needs residence secured — return to the house she was locked out of.", "applies": true}
  ],
  "expected_sections": ["pwdva-17", "pwdva-18", "pwdva-19"],
  "spans": [{"key": "residence", "kind": "issue", "text": "go back and live in my own house", "start": 208, "end": 243, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-RES-0001", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-RES-0001", "language_group": "LG-RES-0001", "split": "train", "cluster": "residence_lockout"}
}
```

*Teaching point:* the biggest Phase C cluster (residence missed in 5/8 16-Q misses; pwdva-17/18/19 top FNs on Brutal). No violence is stated and the record refuses to label violence `denied` — unknown means unknown (70% plan stop list: "Stop treating missing facts as explicitly false facts").

**F4-E2 — Violence + money for injuries (Kannada script)**

```json
{
  "id": "LAYA8-RES-0002", "schema_version": "8.0", "lang": "kn",
  "text": "ನನ್ನ ಗಂಡ ಕುಡಿದು ಬಂದು ಪ್ರತಿದಿನ ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಾನೆ. ಕಳೆದ ವಾರ ಅವನು ನನ್ನ ಕೈ ಮುರಿದನು, ನಾನು ಆಸ್ಪತ್ರೆಗೆ ಹೋಗಬೇಕಾಯಿತು. ಆಸ್ಪತ್ರೆ ಖರ್ಚು ಐದು ಸಾವಿರ ರೂಪಾಯಿ ಆಯಿತು. ಅವನು ಅದನ್ನು ಕೊಡಬೇಕು ಮತ್ತು ನನ್ನನ್ನು ಹೊಡೆಯುವುದನ್ನು ನಿಲ್ಲಿಸಬೇಕು ಎಂದು ನಾನು ಬಯಸುತ್ತೇನೆ.",
  "scenario": {"summary": "Husband beats wife daily when drunk; last week broke her arm; hospital cost ₹5,000; wife wants hospital money and the beatings to stop.", "who": "wife (speaker) asks for herself", "what_happened": "Daily beatings; arm broken last week; hospital treatment ₹5,000.", "what_they_want": "Money for hospital expenses and protection from further beatings.", "timeline": "Daily beatings ongoing; injury last week.", "distractor": "She does NOT ask to leave the house or for divorce.", "polarity_notes": "Violence asserted; compensation for injury requested.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "arm broken, hospitalised"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "drinks, beats wife daily"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "violence", "subject_id": "P2", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "ಪ್ರತಿದಿನ ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಾನೆ", "start": 22, "end": 48}, "note": "Violence by P2 against P1, ongoing."},
    {"fact_key": "dv_injury_comp_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "ಆಸ್ಪತ್ರೆ ಖರ್ಚು ಐದು ಸಾವಿರ ರೂಪಾಯಿ ಆಯಿತು", "start": 108, "end": 142}, "note": "Compensation asked for ₹5,000 hospital cost."},
    {"fact_key": "money_fact", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "past_1_week", "evidence_span": {"text": "ಐದು ಸಾವಿರ ರೂಪಾಯಿ", "start": 119, "end": 137}, "note": "Amount ₹5,000, bound to P1's hospital cost."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "requested", "dv_compensation": "requested", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "dv_compensation", "act": "Protection of Women from Domestic Violence Act, 2005", "act_short": "PWDVA", "section": "20", "section_id": "pwdva-20", "section_meaning_plain": "A woman facing domestic violence can ask the court for money to cover her living expenses and losses caused by the violence, including medical costs.", "conditions": ["applicant is an aggrieved woman under the Act", "monetary loss was caused by the violence"], "why_applies_here": "P2's beatings broke P1's arm; hospital cost ₹5,000.", "applies": true},
    {"keyword_id": "dv_protection", "act": "Protection of Women from Domestic Violence Act, 2005", "act_short": "PWDVA", "section": "18", "section_id": "pwdva-18", "section_meaning_plain": "The court can pass protection orders stopping the respondent from committing further violence.", "conditions": ["woman faces domestic violence"], "why_applies_here": "P2 beats P1 daily; P1 wants the beatings to stop.", "applies": true}
  ],
  "expected_sections": ["pwdva-18", "pwdva-20"],
  "spans": [{"key": "dv_compensation", "kind": "issue", "text": "ಆಸ್ಪತ್ರೆ ಖರ್ಚು ಐದು ಸಾವಿರ ರೂಪಾಯಿ ಆಯಿತು", "start": 108, "end": 142, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-RES-0002", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-RES-0002", "language_group": "LG-RES-0002", "split": "train", "cluster": "residence_lockout"}
}
```

*Teaching point:* pwdva-20 here is *compensation for injury*, not monthly maintenance — the same section id, different keyword (`dv_compensation` vs `maintenance_monthly`). The `keyword_id` + `why_applies_here` distinction is what stops the model collapsing pwdva-20 into "the maintenance section".

**F4-E3 — In-laws blocking entry, husband absent (EN)**

```json
{
  "id": "LAYA8-RES-0003", "schema_version": "8.0", "lang": "en",
  "text": "My husband works in Dubai. His parents live with us in our house. Last month his mother told me to leave and locked my room. She says the house belongs to them, not to me. I am staying with a friend now. Can I go back to my husband's house even though he is not here?",
  "scenario": {"summary": "Husband abroad; mother-in-law locked wife's room and told her to leave; wife staying with friend; wants to return to the shared house.", "who": "wife (speaker) asks for herself; husband is abroad, not the actor", "what_happened": "Mother-in-law locked wife's room last month and told her to leave; claims the house belongs to the in-laws.", "what_they_want": "To return to and live in the shared house while husband is abroad.", "timeline": "Lockout last month, ongoing.", "distractor": "The husband did NOT lock her out — the actor is the mother-in-law. The respondent set is wider than the spouse.", "polarity_notes": "Residence requested; the blocking party is P3 (mother-in-law), not P2 (husband).", "ambiguity": "Ownership of the house is disputed — the record does not resolve it; residence does not depend on ownership."},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "locked out of her room"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "works in Dubai, absent"},
    {"person_id": "P3", "role": "in_law", "relation": "mother-in-law", "sex": "F", "age_band": "senior", "notes": "locked P1's room, told her to leave"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "coercive_eviction_or_lockout", "subject_id": "P3", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "past_1_month", "evidence_span": {"text": "his mother told me to leave and locked my room", "start": 71, "end": 118}, "note": "Lockout by P3 (mother-in-law), NOT P2 — subject binding is the whole point of this record."},
    {"fact_key": "residence_claim", "subject_id": "P1", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "Can I go back to my husband's house even though he is not here?", "start": 192, "end": 250}, "note": "Residence claimed by P1."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "requested", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "residence_lockout", "act": "Protection of Women from Domestic Violence Act, 2005", "act_short": "PWDVA", "section": "17", "section_id": "pwdva-17", "section_meaning_plain": "A woman in a domestic relationship has the right to live in the shared household, and she cannot be thrown out of it except by a court order.", "conditions": ["woman is in a domestic relationship", "the house is a shared household"], "why_applies_here": "P1 lived in the house with P2's family; P3 locked her out without a court order.", "applies": true},
    {"keyword_id": "residence_lockout", "act": "Protection of Women from Domestic Violence Act, 2005", "act_short": "PWDVA", "section": "18", "section_id": "pwdva-18", "section_meaning_plain": "The court can order that the woman must not be thrown out of the shared household.", "conditions": ["woman faces dispossession from the shared household"], "why_applies_here": "P3 dispossessed P1; P1 needs a court order to return.", "applies": true}
  ],
  "expected_sections": ["pwdva-17", "pwdva-18"],
  "spans": [{"key": "residence", "kind": "issue", "text": "go back to my husband's house", "start": 199, "end": 228, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-RES-0003", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-RES-0003", "language_group": "LG-RES-0003", "split": "train", "cluster": "residence_lockout"}
}
```

*Teaching point:* the actor is the mother-in-law, not the husband. A model that learns "husband locks out wife" as the only residence pattern fails here. Fact binding (`subject_id: P3`) is what generalises.

---

### F5 — Stridhan & joint property (bns-316, hma-27)

**F5-E1 — Wedding gold kept by in-laws "for safekeeping" (EN)**

```json
{
  "id": "LAYA8-STR-0001", "schema_version": "8.0", "lang": "en",
  "text": "At my wedding my parents gave me gold jewellery worth about five lakh rupees. My mother-in-law took it saying she will keep it safely. Now when I ask for it she says it is family gold and I cannot have it. I want my jewellery back. I am not asking for a divorce.",
  "scenario": {"summary": "Wife's wedding gold (~₹5 lakh) taken by mother-in-law 'for safekeeping', now refused; wife wants her jewellery back; no divorce asked.", "who": "wife (speaker) asks for herself; mother-in-law holds the gold", "what_happened": "Parents gave gold at wedding; mother-in-law took it for safekeeping; now refuses to return it, calls it family gold.", "what_they_want": "Her jewellery back.", "timeline": "Wedding gold; refusal is recent/ongoing.", "distractor": "Divorce explicitly NOT asked — gold recovery is a standalone claim.", "polarity_notes": "Stridhan claimed; divorce denied.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "gold given by her parents at wedding"},
    {"person_id": "P2", "role": "in_law", "relation": "mother-in-law", "sex": "F", "age_band": "senior", "notes": "holds the gold, refuses to return it"},
    {"person_id": "P3", "role": "parent", "relation": "wife's parents", "sex": "U", "age_band": "adult", "notes": "gave the gold at the wedding"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "stridhan_claim", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "I want my jewellery back", "start": 207, "end": 231}, "note": "Stridhan claimed by P1 against P2 (holder)."},
    {"fact_key": "demand_made", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "past", "evidence_span": {"text": "when I ask for it she says it is family gold", "start": 141, "end": 185}, "note": "Demand made by P1 to P2 and refused — binds demand to the stridhan claim, not to any other proceeding."},
    {"fact_key": "divorce_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "denied", "polarity": "denied", "time": "present", "evidence_span": {"text": "I am not asking for a divorce", "start": 233, "end": 261}, "note": "Divorce denied — hma-27's divorce-pendency route does not apply; the claim stands alone."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "denied", "stridhan": "requested", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "stridhan_return", "act": "Bharatiya Nyaya Sanhita, 2023", "act_short": "BNS", "section": "316", "section_id": "bns-316", "section_meaning_plain": "If someone is entrusted with another person's property and dishonestly keeps it or refuses to return it when asked, that is criminal breach of trust.", "conditions": ["property was entrusted to someone", "the holder refuses to return it after being asked"], "why_applies_here": "P1's wedding gold was entrusted to P2 for safekeeping; P1 asked for it and P2 refuses.", "applies": true},
    {"keyword_id": "stridhan_hma27", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "27", "section_id": "hma-27", "section_meaning_plain": "In a divorce or related case under the Act, the court can order how property owned jointly by both spouses should be divided or returned.", "conditions": ["a proceeding under the Act is pending", "the property is jointly owned by both spouses"], "why_applies_here": "Considered and rejected: no proceeding under the Act is pending and P1 is not asking for divorce — the HMA s.27 route does not open. (HMA s.27 settled under D1-A: application during pendency, not freestanding.)", "applies": false}
  ],
  "expected_sections": ["bns-316"],
  "spans": [{"key": "stridhan", "kind": "issue", "text": "I want my jewellery back", "start": 207, "end": 231, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-STR-0001", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-STR-0001", "language_group": "LG-STR-0001", "split": "train", "cluster": "joint_property_stridhan"}
}
```

*Teaching point:* stridhan 0/3 exact on Fresh-20. The discriminating fact is *no proceeding pending* → bns-316 alone, not hma-27. The HMA s.27 note encodes the settled D1-A finding (application during pendency, verified from FAO (FC) 29/2022) so the generator cannot invent a freestanding s.27.

**F5-E2 — Joint house in both names, divorce pending (EN)**

```json
{
  "id": "LAYA8-STR-0002", "schema_version": "8.0", "lang": "en",
  "text": "My divorce case is going on in court. My husband and I bought a flat together — both our names are on the papers, and we both paid for it. I want my share of the flat decided along with the divorce case. How does the court divide it?",
  "scenario": {"summary": "Divorce case pending; flat bought jointly, both names on papers, both paid; wife wants her share decided with the divorce.", "who": "wife (speaker) asks for herself; husband is co-owner", "what_happened": "Flat bought jointly during marriage; both names on papers; both contributed; divorce case pending.", "what_they_want": "Her share of the flat decided in the divorce case.", "timeline": "Divorce pending now.", "distractor": "This is NOT stridhan — the flat was bought jointly, not given as wedding gold.", "polarity_notes": "Joint property requested; stridhan not applicable.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "co-owner of flat"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "co-owner of flat"}
  ],
  "proceedings": [
    {"proceeding_id": "PR1", "forum": "family_court", "kind": "divorce", "status": "pending", "parties": ["P1", "P2"], "notes": "Divorce pending; property share asked inside it."}
  ],
  "facts": [
    {"fact_key": "joint_property_claim", "subject_id": "P1", "about_id": "P2", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "I want my share of the flat decided along with the divorce case", "start": 131, "end": 195}, "note": "Joint-property claim by P1, bound to PR1."},
    {"fact_key": "proceeding_pending_hma", "subject_id": "P1", "about_id": "P2", "proceeding_id": "PR1", "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "My divorce case is going on in court", "start": 0, "end": 37}, "note": "Pending proceeding, bound to PR1 — the fact that opens hma-27."},
    {"fact_key": "stridhan_claim", "subject_id": "P1", "about_id": "P2", "proceeding_id": "PR1", "state": "denied", "polarity": "denied", "time": "present", "evidence_span": null, "note": "No stridhan claim — the flat was jointly bought, not wedding gold. Denied by scenario, not by text; span null because no text asserts it."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "incidental", "stridhan": "denied", "joint_property": "requested", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "joint_property_division", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "27", "section_id": "hma-27", "section_meaning_plain": "In a divorce or related case under the Act, the court can order how property owned jointly by both spouses should be divided or returned.", "conditions": ["a proceeding under the Act is pending", "the property is jointly owned by both spouses"], "why_applies_here": "PR1 is pending; the flat is in both names and both paid; P1 wants her share decided with the divorce.", "applies": true}
  ],
  "expected_sections": ["hma-27"],
  "spans": [{"key": "joint_property", "kind": "issue", "text": "my share of the flat", "start": 139, "end": 158, "person_id": "P1", "proceeding_id": "PR1"}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-STR-0002", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-STR-0002", "language_group": "LG-STR-0002", "split": "train", "cluster": "joint_property_stridhan"}
}
```

*Teaching point:* the mirror of F5-E1 — same "gold/property" surface area, opposite section, distinguished only by *proceeding pending + jointly bought*. F5-E1 + F5-E2 together are the stridhan-vs-joint-property minimal pair the 70% plan requires.

**F5-E3 — Stridhan sold by husband (Kanglish)**

```json
{
  "id": "LAYA8-STR-0003", "schema_version": "8.0", "lang": "kn_roman",
  "text": "Maduve time nalli nanna thande nanage kodda bangara haara nanna ganda maridda. Naanu kelidaga adu bekaagittu anta helidda. Adara duddu kooda nanage kottilla. Nanna bangara vapas sigabahuda, athava adara duddu sigabahuda?",
  "scenario": {"summary": "Husband sold the gold necklace the wife's father gave at the wedding; says he needed the money; wife got nothing; wants the necklace or its money back.", "who": "wife (speaker) asks for herself; husband sold the gold", "what_happened": "Father gave gold necklace at wedding; husband sold it; wife received no money from the sale.", "what_they_want": "The necklace back, or its value in money.", "timeline": "Sale in the past; demand made and refused in substance (money not given).", "distractor": "No divorce, no case pending — the claim is the gold itself.", "polarity_notes": "Stridhan claimed; stridhan sold/mortgaged is the aggravating fact.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "gold given by her father at wedding"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "sold the necklace, kept the money"},
    {"person_id": "P3", "role": "parent", "relation": "wife's father", "sex": "M", "age_band": "adult", "notes": "gave the necklace at the wedding"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "stridhan_claim", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "Nanna bangara vapas sigabahuda", "start": 150, "end": 177}, "note": "Stridhan claimed by P1."},
    {"fact_key": "stridhan_sold_or_mortgaged", "subject_id": "P2", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "past", "evidence_span": {"text": "nanna ganda maridda", "start": 52, "end": 70}, "note": "Sale by P2 — the fact that makes this breach of trust, not a mere holding."},
    {"fact_key": "demand_made", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "past", "evidence_span": {"text": "Naanu kelidaga adu bekaagittu anta helidda", "start": 72, "end": 112}, "note": "Demand made by P1; P2 admitted the sale and gave nothing."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "uncertain", "stridhan": "requested", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "stridhan_return", "act": "Bharatiya Nyaya Sanhita, 2023", "act_short": "BNS", "section": "316", "section_id": "bns-316", "section_meaning_plain": "If someone is entrusted with another person's property and dishonestly keeps it, sells it, or refuses to return it when asked, that is criminal breach of trust.", "conditions": ["property was entrusted to someone", "the holder sold/kept it or refuses to return it after being asked"], "why_applies_here": "P1's wedding necklace was entrusted in the marriage; P2 sold it and gave P1 nothing.", "applies": true}
  ],
  "expected_sections": ["bns-316"],
  "spans": [{"key": "stridhan", "kind": "issue", "text": "Nanna bangara vapas sigabahuda", "start": 150, "end": 177, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-STR-0003", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-STR-0003", "language_group": "LG-STR-0003", "split": "train", "cluster": "joint_property_stridhan"}
}
```

*Teaching point:* `stridhan_sold_or_mortgaged` as a bound fact — the sale is P2's act against P1's property. The model must learn sold-gold → bns-316, held-gold → bns-316 too, but only when demand/refusal is present.

---

### F6 — Restitution (hma-9)

**F6-E1 — "I want him back, not a divorce" (EN)**

```json
{
  "id": "LAYA8-RES2-0001", "schema_version": "8.0", "lang": "en",
  "text": "My husband left home six months ago and now lives with his brother. He has not come back even though I have asked him many times. I do not want a divorce — I want him to come back and live with me. Can the court ask him to return?",
  "scenario": {"summary": "Husband left 6 months ago, lives with his brother; wife asked him to return many times; she wants him back, not divorce.", "who": "wife (speaker) asks for herself", "what_happened": "Husband left home 6 months ago; wife asked repeatedly; he has not returned.", "what_they_want": "Husband to return and live with her.", "timeline": "Left 6 months ago; repeated requests since.", "distractor": "Divorce is mentioned only to deny it — the classic v7.1 trap (SYN-TR-0003 pattern: 'I do not want a divorce; I want my husband to return').", "polarity_notes": "Restitution requested; divorce denied.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "asked husband to return many times"},
    {"person_id": "P2", "role": "spouse", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "left 6 months ago, lives with his brother"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "restitution_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "I want him to come back and live with me", "start": 143, "end": 182}, "note": "Restitution asked by P1."},
    {"fact_key": "divorce_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "denied", "polarity": "denied", "time": "present", "evidence_span": {"text": "I do not want a divorce", "start": 118, "end": 141}, "note": "Divorce denied by P1 — polarity is the label."},
    {"fact_key": "demand_made", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "past_6_months", "evidence_span": {"text": "I have asked him many times", "start": 84, "end": 112}, "note": "Repeated requests by P1 to P2."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "denied", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "requested", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "restitution_conjugal", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "9", "section_id": "hma-9", "section_meaning_plain": "If one spouse leaves the other without a good reason, the spouse who was left can ask the court to order the other to return and live together again.", "conditions": ["one spouse withdrew from the other without reasonable cause", "the asking spouse wants to live together again"], "why_applies_here": "P2 left 6 months ago and has not returned despite repeated requests; P1 wants to live together again.", "applies": true}
  ],
  "expected_sections": ["hma-9"],
  "spans": [{"key": "restitution", "kind": "issue", "text": "I want him to come back and live with me", "start": 143, "end": 182, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-RES2-0001", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-RES2-0001", "language_group": "LG-RES2-0001", "split": "train", "cluster": "divorce_stage"}
}
```

**F6-E2 — Quoted speech: someone else's restitution question (EN)**

```json
{
  "id": "LAYA8-RES2-0002", "schema_version": "8.0", "lang": "en",
  "text": "Please help me. At my workplace a woman told me, \"My husband left me and I want him to return. I don't want a divorce.\" She asked me what the law says and where she should apply. What should I tell her?",
  "scenario": {"summary": "Speaker reports a co-worker's situation: husband left, co-worker wants him back, does not want divorce; speaker asks what the law says.", "who": "speaker asks on behalf of a co-worker (third party); the claimant is the co-worker, not the speaker", "what_happened": "Co-worker's husband left; co-worker wants him back.", "what_they_want": "To know what the co-worker can do to get her husband back.", "timeline": "Ongoing.", "distractor": "The speaker is NOT the claimant — modality_time is 'quoted' and claimant_role is 'other'. The v7.1 corpus has a whole cluster of these (hn_h / quoted_maintenance) and the model must not suppress them.", "polarity_notes": "Restitution requested (by the co-worker, quoted); divorce denied (by the co-worker, quoted).", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "co-worker (speaker)", "sex": "U", "age_band": "adult", "notes": "reports the situation; not the claimant"},
    {"person_id": "P2", "role": "spouse", "relation": "co-worker's husband", "sex": "M", "age_band": "adult", "notes": "left his wife"},
    {"person_id": "P3", "role": "third_party", "relation": "co-worker (claimant)", "sex": "F", "age_band": "adult", "notes": "wants husband back, does not want divorce"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "restitution_asked", "subject_id": "P3", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "quoted", "time": "present", "evidence_span": {"text": "I want him to return", "start": 68, "end": 89}, "note": "Restitution asked by P3, quoted by P1 — polarity 'quoted', subject P3, NOT P1. This is the binding that stops the model attributing the request to the speaker."},
    {"fact_key": "divorce_asked", "subject_id": "P3", "about_id": "P2", "proceeding_id": null, "state": "denied", "polarity": "quoted", "time": "present", "evidence_span": {"text": "I don't want a divorce", "start": 91, "end": 112}, "note": "Divorce denied by P3, quoted."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "denied", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "requested", "birth_certificate": "uncertain", "procedure": "incidental"},
  "enums": {"claimant_sex": "F", "claimant_role": "other", "modality_time": "quoted", "claimant_person_id": "P3"},
  "section_context": [
    {"keyword_id": "restitution_conjugal", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "9", "section_id": "hma-9", "section_meaning_plain": "If one spouse leaves the other without a good reason, the spouse who was left can ask the court to order the other to return and live together again.", "conditions": ["one spouse withdrew without reasonable cause", "the asking spouse wants to live together again"], "why_applies_here": "P2 left P3; P3 wants him back and does not want divorce.", "applies": true}
  ],
  "expected_sections": ["hma-9"],
  "spans": [{"key": "restitution", "kind": "issue", "text": "I want him to return", "start": 68, "end": 89, "person_id": "P3", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-RES2-0002", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-RES2-0002", "language_group": "LG-RES2-0002", "split": "train", "cluster": "scope_negation_role"}
}
```

*Teaching point:* quoted/third-party framing must NOT veto the issue (70% plan §3). `claimant_person_id: P3` + `polarity: quoted` is the representation that carries it.

**F6-E3 — Restitution refused: wife left after cruelty, husband asks her back (Kanglish)**

```json
{
  "id": "LAYA8-RES2-0003", "schema_version": "8.0", "lang": "kn_roman",
  "text": "Nanna hendathi maneyinda hogi 8 tingalu aayitu, avala thavaru manege hogiddale. Naanu avalannu vapas karasabahude? Avalu nanage helidalu naanu kudidu hodeyuttiddene anta, avalu vapas baruvudilla anta helidale. Court nalli enu aaguttade?",
  "scenario": {"summary": "Husband asks whether he can bring back his wife who left 8 months ago to her mother's house; wife says he drinks and beats her and will not return.", "who": "husband (speaker) asks for himself; wife left after alleged drinking and beatings", "what_happened": "Wife left 8 months ago to her mother's house; says husband drinks and beats her; refuses to return.", "what_they_want": "Husband wants the court to order his wife back.", "timeline": "Left 8 months ago; refusal is current.", "distractor": "Restitution is asked — but the wife's stated reason (cruelty) is the 'reasonable cause' that defeats it. The record's expected sections must reflect that the claim is asked but the ground is contested, not that it succeeds.", "polarity_notes": "Restitution requested by P1; the opposing fact (cruelty as reasonable cause) is asserted by P2 and recorded as conflicting/unknown, not denied.", "ambiguity": "Whether the beatings happened is P2's claim, not established — the record marks violence as 'unknown' with a note, and expected_sections is left to the independent annotator (here: hma-9 as the section the question is about, with the cruelty defence noted in scenario.ambiguity)."},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "wants wife back"},
    {"person_id": "P2", "role": "spouse", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "left 8 months ago; says P1 drinks and beats her; refuses to return"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "restitution_asked", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "Naanu avalannu vapas karasabahude?", "start": 96, "end": 126}, "note": "Restitution asked by P1."},
    {"fact_key": "violence", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "unknown", "polarity": "asserted", "time": "past", "evidence_span": {"text": "naanu kudidu hodeyuttiddene anta", "start": 149, "end": 181}, "note": "Violence is P2's allegation against P1, reported by P1 — not established. State 'unknown' with polarity 'asserted' (P2's words as reported), never 'supported' on hearsay and never 'denied'."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "requested", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "M", "claimant_role": "spouse", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "restitution_conjugal", "act": "Hindu Marriage Act, 1955", "act_short": "HMA", "section": "9", "section_id": "hma-9", "section_meaning_plain": "If one spouse leaves the other without a good reason, the spouse who was left can ask the court to order the other to return and live together again.", "conditions": ["one spouse withdrew without reasonable cause", "the asking spouse wants to live together again"], "why_applies_here": "P2 left 8 months ago; P1 wants her back. Whether P2 had reasonable cause (her cruelty allegation) is unresolved — recorded in scenario.ambiguity, not hidden.", "applies": true}
  ],
  "expected_sections": ["hma-9"],
  "spans": [{"key": "restitution", "kind": "issue", "text": "avalannu vapas karasabahude", "start": 104, "end": 126, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-RES2-0003", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-RES2-0003", "language_group": "LG-RES2-0003", "split": "train", "cluster": "scope_negation_role"}
}
```

*Teaching point:* role reversal (male claimant) + genuinely ambiguous facts. The record models ambiguity instead of resolving it — this is also the `conflicting`/`unknown` state coverage the corpus starves (236 conflicting labels in 8,000).

---

### F7 — Adoption † (PROVISIONAL — section ids to be confirmed by Lane 1 + graph-10x)

**F7-E1 — Childless couple wants to adopt a relative's child (EN)**

```json
{
  "id": "LAYA8-ADP-0001", "schema_version": "8.0", "lang": "en",
  "text": "My wife and I have been married for ten years and we have no children. My wife's younger sister passed away last year, leaving a four-year-old boy. He has been living with us since then. We want to legally make him our son. What is the process for that?",
  "scenario": {"summary": "Childless couple married 10 years; wife's sister died, leaving a 4-year-old boy living with them; couple wants to legally adopt him.", "who": "husband (speaker) asks for himself and his wife", "what_happened": "Sister-in-law died last year; 4-year-old boy lives with the couple since then.", "what_they_want": "To legally adopt the boy.", "timeline": "Child living with them for about a year; no case filed.", "distractor": "No custody dispute — nobody else is claiming the child.", "polarity_notes": "Adoption requested; custody/guardianship is the neighbouring concept, not the ask.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "husband", "sex": "M", "age_band": "adult", "notes": "married 10 years, no children"},
    {"person_id": "P2", "role": "spouse", "relation": "wife", "sex": "F", "age_band": "adult", "notes": "child's maternal aunt"},
    {"person_id": "P3", "role": "child", "relation": "nephew", "sex": "M", "age_band": "minor_0_5", "notes": "4 years old, lives with P1/P2 since mother's death"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "child_fact", "subject_id": "P3", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "a four-year-old boy", "start": 118, "end": 137}, "note": "Minor child lives with P1/P2."},
    {"fact_key": "minor_child", "subject_id": "P3", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "four-year-old", "start": 121, "end": 134}, "note": "Child is a minor."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "incidental", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "requested"},
  "enums": {"claimant_sex": "M", "claimant_role": "parent", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "adoption_relative_child", "act": "† TO BE CONFIRMED BY LANE 1 — Hindu Adoptions and Maintenance Act, 1956 (provisional)", "act_short": "HAMA †", "section": "†", "section_id": "† hama-adoption — DO NOT TRAIN ON THIS ID UNTIL CONFIRMED", "section_meaning_plain": "† Provisional: the law that lets a Hindu couple legally adopt a child, making the child their legal son or daughter. Exact section and conditions to be supplied by Lane 1 and verified against the graph.", "conditions": ["† to be supplied by Lane 1"], "why_applies_here": "P1/P2 want to legally adopt P3, a 4-year-old living with them after his mother's death.", "applies": true}
  ],
  "expected_sections": ["† PENDING LANE 1 CONFIRMATION — do not train"],
  "spans": [{"key": "procedure", "kind": "issue", "text": "legally make him our son", "start": 178, "end": 203, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-ADP-0001", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-ADP-0001", "language_group": "LG-ADP-0001", "split": "train", "cluster": "multi_issue"}
}
```

**F7-E2 — Single woman wants to adopt (Kanglish)**

```json
{
  "id": "LAYA8-ADP-0002", "schema_version": "8.0", "lang": "kn_roman",
  "text": "Naanu maduve aagilla, nanage 35 varsha. Naanu ondu hudugiyannu dathu tegedukollabahuda? Yava vayassina hudugiyannu tegedukollabahudu, mattu process enu?",
  "scenario": {"summary": "Unmarried 35-year-old woman asks whether she can adopt a girl child, which age, and what the process is.", "who": "unmarried woman (speaker) asks for herself", "what_happened": "No child in the picture yet — a prospective, hypothetical adoption question.", "what_they_want": "Whether she can adopt, which age child, and the process.", "timeline": "Hypothetical/future.", "distractor": "No child, no dispute — the question is purely prospective. Modality is hypothetical, not present.", "polarity_notes": "Adoption asked as a future possibility; no facts about any child exist.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "unmarried woman", "sex": "F", "age_band": "adult", "notes": "35 years old, unmarried"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "child_fact", "subject_id": "P1", "about_id": "P1", "proceeding_id": null, "state": "unknown", "polarity": "hypothetical", "time": "future_hypothetical", "evidence_span": null, "note": "No child exists in this scenario — hypothetical adoption. A hypothetical fact can never be 'supported'."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "requested"},
  "enums": {"claimant_sex": "F", "claimant_role": "other", "modality_time": "hypothetical", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "adoption_single_parent", "act": "† TO BE CONFIRMED BY LANE 1", "act_short": "†", "section": "†", "section_id": "† adoption-single — DO NOT TRAIN ON THIS ID UNTIL CONFIRMED", "section_meaning_plain": "† Provisional: who is allowed to adopt a child and under what conditions. Exact section to be supplied by Lane 1.", "conditions": ["† to be supplied by Lane 1"], "why_applies_here": "P1 (unmarried, 35) asks whether she can adopt a girl child.", "applies": true}
  ],
  "expected_sections": ["† PENDING LANE 1 CONFIRMATION — do not train"],
  "spans": [{"key": "procedure", "kind": "issue", "text": "dathu tegedukollabahuda", "start": 44, "end": 65, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-ADP-0002", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-ADP-0002", "language_group": "LG-ADP-0002", "split": "train", "cluster": "scope_negation_role"}
}
```

**F7-E3 — Adoption vs guardianship confusion (EN)**

```json
{
  "id": "LAYA8-ADP-0003", "schema_version": "8.0", "lang": "en",
  "text": "My brother died in an accident and his wife is not able to look after their six-year-old son. The boy has been staying with me for three months. I don't want to adopt him — his mother is alive — but I want the court to let me look after him and take decisions for him. Is that possible?",
  "scenario": {"summary": "Uncle cares for 6-year-old nephew for 3 months after father's death; mother alive but unable to look after the child; uncle wants court permission to care for and decide for the child, explicitly NOT adoption.", "who": "paternal uncle (speaker) asks for himself", "what_happened": "Father died; mother unable to care for child; boy lives with uncle 3 months.", "what_they_want": "Court permission to look after the child and take decisions — guardianship, not adoption.", "timeline": "3 months with uncle; no case filed.", "distractor": "Adoption is mentioned only to deny it. The ask is guardianship.", "polarity_notes": "Guardianship requested; adoption explicitly denied.", "ambiguity": "none"},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "paternal uncle", "sex": "M", "age_band": "adult", "notes": "cares for nephew 3 months"},
    {"person_id": "P2", "role": "parent", "relation": "mother", "sex": "F", "age_band": "adult", "notes": "alive but unable to look after child"},
    {"person_id": "P3", "role": "child", "relation": "nephew", "sex": "M", "age_band": "minor_6_12", "notes": "6 years old, lives with uncle"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "custody_claim", "subject_id": "P1", "about_id": "P3", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "I want the court to let me look after him", "start": 178, "end": 220}, "note": "Care/guardianship claimed by P1 for P3."},
    {"fact_key": "minor_child", "subject_id": "P3", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "ongoing", "evidence_span": {"text": "six-year-old son", "start": 52, "end": 67}, "note": "Child is a minor."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "requested", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "M", "claimant_role": "other", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "custody_welfare", "act": "Guardians and Wards Act, 1890", "act_short": "GWA", "section": "1890", "section_id": "gwa-1890", "section_meaning_plain": "The court can decide who should be the guardian of a minor child, based on what is best for the child's welfare.", "conditions": ["child is a minor", "guardianship is in question"], "why_applies_here": "P3 is 6; P1 wants court permission to be his carer/decision-maker while P2 cannot look after him.", "applies": true},
    {"keyword_id": "custody_welfare", "act": "—", "act_short": "—", "section": "welfare principle", "section_id": "welfare-principle", "section_meaning_plain": "In any decision about a child, the child's welfare comes first.", "conditions": ["a decision affecting a minor child is being made"], "why_applies_here": "P3's care and schooling decisions are the question.", "applies": true},
    {"keyword_id": "adoption_relative_child", "act": "† TO BE CONFIRMED BY LANE 1", "act_short": "†", "section": "†", "section_id": "† adoption — DO NOT TRAIN ON THIS ID UNTIL CONFIRMED", "section_meaning_plain": "† Provisional: adoption makes a child legally one's own. P1 explicitly does NOT want this.", "conditions": ["† to be supplied by Lane 1"], "why_applies_here": "Considered and rejected: P1 says 'I don't want to adopt him — his mother is alive'.", "applies": false}
  ],
  "expected_sections": ["gwa-1890", "welfare-principle"],
  "spans": [{"key": "custody", "kind": "issue", "text": "let me look after him and take decisions for him", "start": 199, "end": 248, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-ADP-0003", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-ADP-0003", "language_group": "LG-ADP-0003", "split": "train", "cluster": "custody_welfare"}
}
```

*Teaching point:* adoption vs guardianship is a *denied-ask* distinction. F7-E3's trainable sections (gwa-1890, welfare-principle) are confirmed; only the rejected adoption entry is provisional.

---

### F8 — Succession † (PROVISIONAL — section ids to be confirmed by Lane 1 + graph-10x)

**F8-E1 — Widow's share after husband's death, no will (EN)**

```json
{
  "id": "LAYA8-SUC-0001", "schema_version": "8.0", "lang": "en",
  "text": "My husband passed away two months ago. He did not leave a will. We have a house in his name and some money in the bank. I have two children, a son and a daughter. My husband's brother says the house is his now. What share do my children and I get?",
  "scenario": {"summary": "Husband died 2 months ago without a will; house in his name + bank money; widow + son + daughter; brother-in-law claims the house.", "who": "widow (speaker) asks for herself and her two children", "what_happened": "Husband died intestate; brother-in-law claims the house.", "what_they_want": "To know the shares of the widow and children in the house and money.", "timeline": "Death 2 months ago; no will; no case filed.", "distractor": "The brother-in-law's claim is the dispute — he is not an heir in the usual order when a widow and children exist.", "polarity_notes": "Succession shares asked; no maintenance/divorce issue.", "ambiguity": "Religion/personal law is not stated in the text — the annotator must record it as unknown and the section entry must say which personal-law assumption it rests on. If the family is Hindu, the provisional sections below apply; if unknown, the record is flagged 'personal_law_unknown' and held from training until clarified."},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "widow", "sex": "F", "age_band": "adult", "notes": "husband died 2 months ago"},
    {"person_id": "P2", "role": "child", "relation": "son", "sex": "M", "age_band": "minor_13_17", "notes": "child of P1 and deceased husband"},
    {"person_id": "P3", "role": "child", "relation": "daughter", "sex": "F", "age_band": "minor_13_17", "notes": "child of P1 and deceased husband"},
    {"person_id": "P4", "role": "in_law", "relation": "brother-in-law", "sex": "M", "age_band": "adult", "notes": "claims the house"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "money_fact", "subject_id": "P1", "about_id": "P1", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "some money in the bank", "start": 89, "end": 110}, "note": "Bank money is part of the estate."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "uncertain", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "requested"},
  "enums": {"claimant_sex": "F", "claimant_role": "other", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "succession_intestate", "act": "† TO BE CONFIRMED BY LANE 1 — Hindu Succession Act, 1956 (provisional)", "act_short": "HSA †", "section": "†", "section_id": "† hsa-intestate — DO NOT TRAIN ON THIS ID UNTIL CONFIRMED", "section_meaning_plain": "† Provisional: when a Hindu man dies without a will, his property goes first to his closest heirs — his widow and children — in fixed shares. Exact section and share rules to be supplied by Lane 1.", "conditions": ["† to be supplied by Lane 1"], "why_applies_here": "P1's husband died without a will, leaving a house and bank money; P1, P2, P3 are the widow and children; P4's claim conflicts with their shares.", "applies": true}
  ],
  "expected_sections": ["† PENDING LANE 1 CONFIRMATION — do not train"],
  "spans": [{"key": "procedure", "kind": "issue", "text": "What share do my children and I get?", "start": 190, "end": 227, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-SUC-0001", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-SUC-0001", "language_group": "LG-SUC-0001", "split": "train", "cluster": "multi_issue"}
}
```

**F8-E2 — Daughter's equal share, father died after 2005 (Kannada script)**

```json
{
  "id": "LAYA8-SUC-0002", "schema_version": "8.0", "lang": "kn",
  "text": "ನನ್ನ ತಂದೆ ಕಳೆದ ವರ್ಷ ತೀರಿಕೊಂಡರು. ಅವರು ಯಾವುದೇ ಉಯಿಲು ಬರೆದಿರಲಿಲ್ಲ. ನನಗೆ ಒಬ್ಬ ಅಣ್ಣ ಇದ್ದಾನೆ. ಅವನು ಆಸ್ತಿ ಎಲ್ಲವೂ ತನ್ನದೆ ಎಂದು ಹೇಳುತ್ತಿದ್ದಾನೆ. ಮಗಳಾಗಿ ನನಗೂ ಸಮಾನ ಪಾಲು ಸಿಗುತ್ತದೆಯೇ?",
  "scenario": {"summary": "Father died last year without a will; daughter asks whether she gets an equal share with her brother, who claims all the property.", "who": "daughter (speaker) asks for herself; brother claims everything", "what_happened": "Father died intestate last year; brother claims all property.", "what_they_want": "Confirmation of an equal share as a daughter.", "timeline": "Death last year; no will.", "distractor": "The brother's claim is the dispute; the daughter's share does not depend on his say-so.", "polarity_notes": "Succession share asked by a daughter.", "ambiguity": "Whether the property is ancestral or self-acquired is not stated — the annotator records it as unknown; the section entry must not assume it."},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "daughter", "sex": "F", "age_band": "adult", "notes": "asks for equal share"},
    {"person_id": "P2", "role": "third_party", "relation": "brother", "sex": "M", "age_band": "adult", "notes": "claims all property"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "joint_property_claim", "subject_id": "P1", "about_id": "P2", "proceeding_id": null, "state": "supported", "polarity": "asserted", "time": "present", "evidence_span": {"text": "ಮಗಳಾಗಿ ನನಗೂ ಸಮಾನ ಪಾಲು ಸಿಗುತ್ತದೆಯೇ?", "start": 118, "end": 152}, "note": "Share claimed by P1 against P2's claim. NOTE: joint_property_claim is the closest v7.1 key; Lane 1 should add a dedicated succession_share key — do not stretch this key silently."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "requested", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "uncertain"},
  "enums": {"claimant_sex": "F", "claimant_role": "child", "modality_time": "present", "claimant_person_id": "P1"},
  "section_context": [
    {"keyword_id": "succession_daughter_share", "act": "† TO BE CONFIRMED BY LANE 1 — Hindu Succession Act, 1956 (provisional)", "act_short": "HSA †", "section": "†", "section_id": "† hsa-daughter-share — DO NOT TRAIN ON THIS ID UNTIL CONFIRMED", "section_meaning_plain": "† Provisional: a daughter has the same share as a son in her father's property. Exact section to be supplied by Lane 1.", "conditions": ["† to be supplied by Lane 1"], "why_applies_here": "P1 is the daughter of the deceased; P2 (brother) claims everything.", "applies": true}
  ],
  "expected_sections": ["† PENDING LANE 1 CONFIRMATION — do not train"],
  "spans": [{"key": "joint_property", "kind": "issue", "text": "ಸಮಾನ ಪಾಲು ಸಿಗುತ್ತದೆಯೇ", "start": 132, "end": 152, "person_id": "P1", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-SUC-0002", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-SUC-0002", "language_group": "LG-SUC-0002", "split": "train", "cluster": "joint_property_stridhan"}
}
```

**F8-E3 — Will vs no will: mother claims under a will (EN)**

```json
{
  "id": "LAYA8-SUC-0003", "schema_version": "8.0", "lang": "en",
  "text": "My father wrote a will before he died, leaving his house to my mother. My elder brother says the will is fake and the house should be divided equally among all of us. My mother wants the house as the will says. Who is right?",
  "scenario": {"summary": "Father left a will giving the house to the mother; elder brother disputes the will as fake and wants equal division; mother wants the will followed.", "who": "speaker asks on behalf of the mother; the dispute is will vs intestate division", "what_happened": "Father died leaving a will (house to mother); brother alleges the will is fake.", "what_they_want": "Whether the will stands or the house is divided equally.", "timeline": "Father died; will is disputed now.", "distractor": "The question is about the will's validity, not about shares under intestacy — the two must not be conflated.", "polarity_notes": "Succession under a will is the question; the will's genuineness is disputed (conflicting facts).", "ambiguity": "Whether the will is genuine is genuinely disputed — the record marks the will-validity fact 'conflicting', which is exactly the rare state the corpus starves (236 labels in 8,000)."},
  "people": [
    {"person_id": "P1", "role": "speaker_claimant", "relation": "child (speaker)", "sex": "U", "age_band": "adult", "notes": "asks on mother's behalf"},
    {"person_id": "P2", "role": "parent", "relation": "mother", "sex": "F", "age_band": "senior", "notes": "will leaves the house to her"},
    {"person_id": "P3", "role": "third_party", "relation": "elder brother", "sex": "M", "age_band": "adult", "notes": "says the will is fake, wants equal division"}
  ],
  "proceedings": [],
  "facts": [
    {"fact_key": "money_fact", "subject_id": "P2", "about_id": "P3", "proceeding_id": null, "state": "conflicting", "polarity": "asserted", "time": "past", "evidence_span": {"text": "My elder brother says the will is fake", "start": 92, "end": 131}, "note": "Will validity is genuinely disputed between P2's position and P3's claim — state 'conflicting', the rare state. This record exists partly to feed the conflicting-state minimum (§6)."}
  ],
  "issues": {"maintenance": "uncertain", "custody": "uncertain", "residence": "uncertain", "divorce": "uncertain", "stridhan": "uncertain", "joint_property": "requested", "violence": "uncertain", "dv_compensation": "uncertain", "restitution": "uncertain", "birth_certificate": "uncertain", "procedure": "requested"},
  "enums": {"claimant_sex": "U", "claimant_role": "other", "modality_time": "present", "claimant_person_id": "P2"},
  "section_context": [
    {"keyword_id": "succession_will", "act": "† TO BE CONFIRMED BY LANE 1 — Indian Succession Act, 1925 / Hindu Succession Act, 1956 (provisional)", "act_short": "†", "section": "†", "section_id": "† succession-will — DO NOT TRAIN ON THIS ID UNTIL CONFIRMED", "section_meaning_plain": "† Provisional: when a person leaves a valid will, their property goes as the will says; a will that is proved fake has no effect and the property is divided under the intestacy rules. Exact sections to be supplied by Lane 1.", "conditions": ["† to be supplied by Lane 1"], "why_applies_here": "Father's will leaves the house to P2; P3 disputes the will as fake and wants equal division.", "applies": true}
  ],
  "expected_sections": ["† PENDING LANE 1 CONFIRMATION — do not train"],
  "spans": [{"key": "joint_property", "kind": "issue", "text": "the house should be divided equally among all of us", "start": 132, "end": 180, "person_id": "P3", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "<to fill>", "generator_prompt_version": "v8.1", "seed_scenario_id": "SC-SUC-0003", "source": "fact_bundle", "verifier_a": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "verifier_b": {"model": "<to fill>", "verdict": "pass", "extracted_labels_match": true}, "human_spot_check": "not_checked", "text_mentions_act": false, "created": "2026-12-01"},
  "meta": {"scenario_family_id": "SF-SUC-0003", "language_group": "LG-SUC-0003", "split": "train", "cluster": "multi_issue"}
}
```

*Teaching point (F8 generally):* succession is the family where the v7.1 schema has **no dedicated fact key** (F8-E2 stretches `joint_property_claim` and says so in the note). Lane 1 must supply succession fact keys before generation; until then, F8 records are schema-shaped drafts, not training data. Also, succession turns on personal law and on ancestral-vs-self-acquired — both must be explicit in `scenario.ambiguity` or the record is held.

---

## 4. Leak-proof split design

The v7.1 failure was structural: 500/500 val items shared a block signature with train. v8 removes the mechanism (`meta.blocks` deleted) and replaces it with grouping at the scenario level.

### 4.1 Grouping keys (in every record's `meta`)

- `scenario_family_id` (`SF-<FAMILY>-<NNNN>`): the abstract scenario. **All** narratives generated from one scenario — every paraphrase, every language version — share this id and go to **one** split together. This is the primary grouping key.
- `language_group` (`LG-<FAMILY>-<NNNN>`): the EN/KN/Kanglish siblings of one scenario. Same grouping as above (language siblings are scenario siblings); kept as a separate key so the audit can verify no language sibling crosses the split even if a scenario id is mistyped.
- `seed_scenario_id` (in `provenance`): the fact bundle the scenario came from. Bundles that differ only by a swapped name/amount/city are the **same** scenario family — the scenario author must not create near-duplicate bundles with different ids. The audit (§4.3) catches this by text similarity, not by trusting ids.

### 4.2 Split sizes and assignment

- **Train / group-disjoint dev / frozen synthetic val:** the existing 8,000 v7.1 records are **not** mixed into v8 training data (they are template data; mixing them reintroduces the grammar). They remain as a *diagnostic* set only, to measure how much template behaviour survives. v8 train = the ~4,800 new narratives + any v7.1 records that pass a v8 re-annotation (bound facts + section context added by hand — expected to be few; do not bulk-convert).
- **Group-disjoint dev (n ≈ 600, from v8):** held out by `scenario_family_id`, stratified by cluster and language (200/language). This is the *only* dev set used for model selection, threshold calibration (proper K-fold OOF on train, never on dev), and early stopping. It replaces the frozen 500 as the working gate.
- **Frozen synthetic val (500, v7.1):** kept frozen as a *sanity* check only (it measures template fit). It is never a gate, never tuned against, never used for calibration (70% plan §11 stop list).
- **Human-300 holdout:** separate (§4.4), never in train/dev.
- **Calibration fold:** a 500-record fold cut from *train* by scenario family, disjoint from train and from dev, used only to fit thresholds (fixes diagnosis §#5: in-sample "OOF" on memorised train predictions moved exact by 2/7,500).

### 4.3 Disjointness checks (mechanical, at ingest — a failure blocks the corpus)

| Check | Rule | Threshold |
|---|---|---|
| 8-gram overlap | Word 8-grams of `text` (normalised: lowercased, punctuation stripped) vs every record in dev / Human-300 / sealed blind hash index / Kaanoon-28 | **0 shared 8-grams** (same bar as the 70% plan). Any hit → the record is rejected or rewritten, never silently kept. |
| Cosine similarity | TF-IDF cosine of `text` vs dev / Human-300 / sealed index | **< 0.80** (70% plan). ≥0.80 → reject/rewrite. |
| Scenario-family leakage | No `scenario_family_id` or `language_group` in more than one split | 0 violations, checked by id join. |
| Near-duplicate bundles | Character-trigram diversity across paraphrases of the same seed | **< 0.55** shared trigram overlap across paraphrases of one seed (70% plan Phase C) — paraphrases must actually differ, not swap one word. |
| Label-combination leakage | The (issues + facts + sections) label tuple of a dev record must not be *identical* to a train record's tuple **with** near-identical text — checked jointly with cosine, not alone (identical labels with genuinely different stories are legitimate). | Flagged for human review, not auto-rejected. |
| Translation-sibling leakage | EN/KN/Kanglish versions of one scenario in different splits | 0 — enforced by `language_group`. |
| Sealed-index check | Every v8 record checked against the sealed blind hash index **once, at ingest**, by hash only (never opening sealed text). The index is not used as a training feedback loop (70% plan A5). | 0 hits. |

All checks run in the ingest script and write a `split_audit.json` (counts, violations, dispositions). The audit is filed before training; a corpus with an unfiled audit does not train (A5 gate).

### 4.4 Human-300 holdout design (Phase D, 100/language)

- **What:** 300 questions, 100 each EN / Kannada script / Kanglish, fictional, written by bilingual human contributors from bare fact tuples — **never** from v8 templates, never from sealed questions, never by the generation pipeline. Authors must not see the training templates.
- **Strata per language (70% plan §5):** ordinary single-issue 35; multi-issue narratives 25; indirect/colloquial requests 15; negation/scope/role/modality contrasts 15; out-of-scope + genuinely ambiguous 10. Coverage across all 11 issues; minimum 20 positives per issue, 15 per rare fact (hma-27, coercive_eviction_or_lockout), 30 hard negatives/out-of-scope.
- **Gold labels:** ≥2 independent legal annotators establish issues, bound facts, and sections per record (using this same v8 schema, so the holdout is directly comparable); disagreements adjudicated by a qualified reviewer before evaluation. Inter-annotator κ ≥ 0.85 target. Annotators must not see classifier predictions.
- **Purity:** 0 8-gram overlap, cosine < 0.80 vs all v8 train/dev and the sealed blind hash index; dual-annotator Graph v4 label verification on 100% of items.
- **Independence rule (hard):** the Human-300 is a *locked* holdout. If it is ever used for model selection or threshold tuning, it ceases to be a holdout and a fresh confirmation set is required. It is touched only for the pre-sealed evaluation.
- **Pre-sealed gate (70% plan §5, resolved):** ≥80% exact **per language** (80/100 → 95% Wilson lower bound 71.1%). The Hydrogen relaxation (≥75% overall / ≥70% per language) is rejected. Also required: micro-R ≥0.90, micro-P ≥0.92, silent ≤1%, out-of-scope/negated-clause FP ≤5%, top-FN upstream fact recall ≥0.88 each (joint_property, coercive_eviction_or_lockout, residence_claim, custody_claim, minor_child), graph oracle 100% on supported unambiguous cases.
- **Translations are not independent observations:** the 100-per-language sets must not be translations of the same 100 scenarios. Authors work from the statutory task specification, not from existing question banks.

## 5. Generation plan — producing the ~4,800 LLM-diversified narratives

### 5.1 Allocation (from the 70% plan Phase C, with the diagnosis's re-weighting)

Total ≈ 4,800. Per cluster, ≈35% EN / 35% KN / 30% Kanglish (adjust by language-specific dev errors); ≥40% multi-issue; ≥100 distinct scenarios per critical active state where feasible; translated duplicates do not count as independent coverage.

| Cluster | Records | Why |
|---|---|---|
| Residence & coercive lockout / DV (pwdva-17/18/19/20) | 1,100 | 12 combined FNs; non-violent lockout, in-laws blocking entry, constructive eviction, shared household without explicit violence, residence after separation |
| Joint property & Stridhan (hma-27, bns-316) | 850 | 5 FNs; stridhan 0/3 exact; co-owned flats/plots/savings, wedding gold held by in-laws, blurred joint-property vs stridhan, gold "for safekeeping" |
| Child custody & welfare (welfare-principle, gwa-1890, hmga-1956-s6, hma-26) | 750 | 8 combined FNs; implicit minor-child mentions, welfare triggers without explicit "custody" wording |
| Divorce stage & ancillary relief (hma-13, hma-13b, hma-24, hma-25, hma-9) | 600 | 5+ FNs; divorce 0/2 exact; interim vs permanent alimony, mutual consent vs contested, restitution |
| Dense multi-issue narratives | 550 | Multi-issue labels cross cluster boundaries; breaks the length-to-label shortcut |
| Scope / negation / role / modality | 500 | Denied, hypothetical, third-party, quoted text; role and scope ambiguity |
| Maintenance / interim / enforcement | 400 | Arrears, variation, enforcement; **maintenance-pair minimal pairs first** (bnss-144/pwdva-20 over-fire vs under-fire paradox) |
| **Total** | **≈4,800** | |

Within every cluster, a fixed share is minimal pairs: each critical distinction gets a pair of records that differ in exactly one bound fact (see §3 examples: F1-E1/F1-E2, F2-E1/F2-E2, F5-E1/F5-E2, F3-E1's hma-13/hma-13b). Minimal-pair budget: ≥300 pairs (600 records) across the corpus, covering: custody vs residence; divorce_asked vs being_filed; stridhan vs joint property; mentioned vs requested; hma-24 vs hma-25 (pending vs decreed); bnss-144 vs pwdva-20 (maintenance vs DV compensation); hma-13 vs hma-13b (contested vs mutual consent); adoption vs guardianship.

### 5.2 Pipeline (generate from scenarios, never by rewriting sentences)

1. **Scenario authoring (human + Lane 1):** fact bundles (3–5 active facts + 1 distractor + role + timeline + polarity) are authored from Lane 1 keyword entries. Each bundle gets a `seed_scenario_id` and its `section_context` + `expected_sections` are fixed **before** any prose exists, from the Lane 1 keyword → section mapping.
2. **Narrative generation (LLM, per language):** one prompt per language, from the scenario bundle only. Statutory keywords are **forbidden** in the generation prompt for 40% of prompts (lexical ban-list rotation — forces lay-register phrasing); the remaining 60% allow ordinary words but never act/section names. Only generation models/services whose licences/terms permit training use may be used.
3. **Dual-verifier round-trip (automatic, both must pass):** two independent open-weight verifiers (e.g. Qwen2.5-32B-Instruct + Mistral-Small-24B, Apache-2.0 — per the 70% plan) extract issues / bound facts / sections from the generated `text` **without seeing the target labels**. Keep only records where **both** verifiers match the target active labels 100%. Expect ~20–25% discard, >97% fidelity on kept records. A verifier disagreement is a reject, not a tie-break.
4. **Mechanical checks (automatic, at ingest):** JSON schema validation (all §1.8 fields, types, enums); span substring/offset validation; person/proceeding id referential integrity (every `subject_id`/`about_id`/`proceeding_id` resolves); two-proceeding consistency (fact subjects are parties of their proceeding); role-swap test (§1.3); §4.3 disjointness checks; rare-state minimums (§6).
5. **Human spot-check (5% stratified, KN/Kanglish oversampled):** bilingual reviewers check label correctness, naturalness of the narrative, and that the text does not smuggle in legal terms. Target ≥98% full-label correctness on the audit sample, **zero** critical polarity or claimant-role errors. A critical error (wrong person, flipped polarity, wrong section) fails the whole scenario family — all its narratives are re-generated, not patched one by one.
6. **Graph-oracle check (A2, on the generated corpus):** gold issues + gold facts → Graph v4 must reproduce `expected_sections` on unambiguous in-scope records. A mismatch is investigated as a *graph* gap or a *label* error — never silently fixed by changing the labels to match the graph (that is circular; the diagnosis §#1).

### 5.3 Rejection rules (any one rejects the record)

- Either verifier disagrees with any target active label.
- `text` contains an act name / section number (outside the ≤20% flagged budget) or legal jargon the layman wouldn't use ("stridhan", "shared household", "welfare principle", "restitution of conjugal rights" as a phrase).
- Any span offset mismatch; any dangling person/proceeding id; any `supported`/`denied` fact without an evidence span.
- Any hypothetical fact marked `supported`; any `unknown` fact marked `denied` (missing ≠ false).
- Any section in `expected_sections` without a matching `applies: true` context entry, or vice versa.
- Any `section_context` meaning text not traceable to Lane 1 / graph-10x statutory meaning (generator-invented law).
- 8-gram / cosine violation vs dev / Human-300 / sealed index / Kaanoon.
- Role-swap test fails (labels don't change when subjects swap — no binding signal).
- Duplicate of an existing record's (scenario_family_id + lang + label tuple) with trigram overlap ≥0.55.
- Record generated by rewriting a v7.1 template sentence (provenance `source` must be `fact_bundle`; any `template` source is rejected at ingest).

### 5.4 What must NEVER go into training data

- **Sealed sets** (Fresh-20, Kannada-8) — never opened, never paraphrased, never used as generation seeds. Checked by hash only.
- **Kaanoon answers as authority** — Kaanoon-28 is evaluation-only. Its *questions* may inform cluster allocation (they already did — §0.6), but its answers/labels are never training targets, and no record may be generated by paraphrasing a Kaanoon question.
- **Template-only phrasing** — no v7.1 template sentence may be reused, paraphrased, or used as a generation seed. The v7.1 corpus stays diagnostic-only (§4.2).
- **Brutal-230 items** — the adversarial bank is evaluation; generating near-copies of its items trains to the test.
- **Human-300** — locked holdout, never training, never tuning.
- **Generator-invented law** — section meanings, conditions, and section ids come only from Lane 1 / graph-10x verified meanings (India Code verification still open — see §7). The generator paraphrases supplied meanings; it never originates them.
- **Any credential, API key, endpoint, or personal data** — no real person's case details. All scenarios are fictional; names are never real litigants.
- **Machine-translated duplicates counted as coverage** — a KN record translated from an EN record is a language sibling, not a new scenario (§4.1).

## 6. Coverage minimums (enforced at ingest, before training)

These are corpus-acceptance gates, counted mechanically from the v8 file:

| Minimum | Count | Why |
|---|---|---|
| `conflicting` fact labels | ≥300 | Was 236 in 8,000 (0.1%); fact class 3 F1 was 0.1111 at 4k. Counterfactual minimal pairs that flip polarity/negation are the source. |
| `denied` issue labels | ≥500 | Was 725 in 8,000 (0.8%); weakest issue state at 4k and 7.5k. |
| `denied` fact labels | ≥800 | Was 2,217 in 8,000 (1.0%) — raise the share, concentrated in divorce_asked, custody_claim, stridhan_claim. |
| Empty-expected records (`expected_sections: []`) | ≥150 (≥3%) | 5 Kaanoon items are empty-expected; classifier over-fired on all 5. The model must learn "no section applies" as a real answer. |
| Multi-issue records (≥2 requested issues) | ≥40% | Breaks single-label shortcuts; matches the dense-narrative cluster. |
| Records with ≥2 people | ≥60% | Fact binding is only exercised when there is someone to bind to. |
| Records with ≥2 proceedings | ≥150 | Two-proceeding binding (F3-E2 pattern) must be represented, not just theorised. |
| Third-party / quoted records (`modality_time: quoted` or `claimant_role: other`) | ≥300 | Quoted/third-party must not be vetoed. |
| Hypothetical records (`modality_time: hypothetical`/`future`) | ≥200 | Future-remedy questions are real requests, not non-asks. |
| High-fan-out fact coverage | ≥100 distinct scenarios each for joint_property, coercive_eviction_or_lockout, residence_claim, custody_claim, minor_child | 70% plan: missing 5 upstream facts explains ~70% of FNs; per-fact recall gate ≥0.88 each. |
| Per-cluster counts | §5.1 table | Counted before training (diagnosis §#3 concrete step); a short cluster blocks training. |
| Per-language counts | EN ≈35%, KN ≈35%, Kanglish ≈30% per cluster | Language slices are gated separately; a cluster that is EN-only does not ship. |

## 7. Open items, dependencies, and what is unmeasured

1. **Lane 1 (keywords):** `keyword_id` values in §3 are provisional family ids. When Lane 1 lands, a mechanical remap renames them; `section_context[].section_meaning_plain` and `conditions` must then be replaced with Lane 1's verified text where they differ. **No F7/F8 record trains until Lane 1 confirms its section ids** (marked † throughout §3).
2. **India Code verification:** no section meaning in this document has direct India Code verification (mirror sites only — graph-10x status). Meanings here are carried from the graph-10x statutory-meaning file and the diagnosis; human legal review is still open. A meaning that fails verification is corrected in `section_context`, and every record carrying it is re-verified (dual-verifier re-run on the corrected meaning).
3. **hma-13 vs hma-13b (PC-5):** the rename/merge decision is still open. If the ids merge, relabel from the bound `mutual_consent` fact mechanically — the schema is designed for exactly this.
4. **21 graph keys with no classifier producer (diagnosis §#4):** this schema adds producers for the 28 v7.1 keys via bound facts, but the ~100 v7.2 keys still need producers. Lane 1's new fact keys must each name their producer (classifier head or deterministic derivation) in the schema registry before generation — A1 gate.
5. **Backbone unsettled:** pure MuRIL slightly beats pure mmBERT at full data on real sets (129/230 vs 114/230 Brutal); the 2k smoke benchmark said the opposite. Nothing in this template assumes a backbone. Lane 3 (Kaggle run plan) owns the benchmark-first decision.
6. **Unmeasured:** this document claims no accuracy. The planning ranges in the 70% plan (first trained classifier 50–68% on genuinely unseen human questions; post-expansion 60–78%) are subjective planning ranges, not predictions for this corpus. Whether v8 data moves Kaanoon/Brutal/Human-300 is measured only by the Human-300 gate and the sealed re-run — not by frozen-500, not by this plan.
7. **Human bottlenecks (unchanged from the 70% plan):** Human-300 authors + ≥2 legal annotators are not yet recruited; the graph-oracle gold annotation (A2) needs a human annotator; the 5% spot-check needs bilingual reviewers. Generation can start without them; training gates cannot pass without them.

## 8. Handover checklist for the merge lane (Lane 5)

- [ ] Schema file: `data/synthetic_v8/schema_v8.json` (JSON Schema encoding §1.8, with the fact-key → graph-producer registry).
- [ ] Generator prompt v8.1 (scenario-bundle → narrative, per language, with the §2 layman-register rules and the 40% ban-list rotation).
- [ ] Verifier prompts (dual-verifier extraction, blind to target labels) + ingest script (schema validation, span checks, referential integrity, role-swap test, §4.3 disjointness, §6 minimums) writing `split_audit.json`.
- [ ] Lane 1 remap: replace provisional `keyword_id`s and † section ids; re-run dual verification on changed meanings.
- [ ] Corpus acceptance: §5.1 allocation counts + §6 minimums all green, split audit filed, before any training run.
- [ ] Keep v7.1 corpus diagnostic-only; do not mix template rows into v8 train.

---

*End of Lane 2 deliverable. 24 worked examples (8 families × 3). No sealed material was opened. No accuracy is claimed.*

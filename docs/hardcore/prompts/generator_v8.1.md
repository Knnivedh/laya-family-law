# Generator Prompt v8.1 — Scenario Bundle → Narrative (Laya Hardcore Fine-Tune)

- **Version:** v8.1
- **Lane:** D (generator prompt + scenario bundles)
- **Date:** 2026-11-29
- **Status:** Planning / generation input. No training, no accuracy claim.
- **Sources:** Lane 1 keywords (`docs/hardcore-plan-lanes/lane-01-keywords.md`),
  Lane 2 template (`docs/hardcore-plan-lanes/lane-02-template.md` §§1–2, 5),
  merged plan §2 (`files/laya-graph/hardcore-finetune-plan.md`).
- **Input:** one scenario bundle from `data/synthetic_v8/scenario_bundles/*.jsonl`.
- **Output:** one complete v8 record (Lane 2 §1.8 shape) **except span offsets** —
  see rule 5 below. One record = one language. Never translate an English record
  to make the KN/Kanglish versions; generate each language independently from the
  same bundle.

## 0. The order of operations (non-negotiable)

1. **Read the bundle.** The bundle's `section_context` + `expected_sections` are
   already fixed — they were decided from the Lane 1 keyword → section mapping
   **before any prose existed**. You do not choose, add, or remove sections.
2. **Read the bound facts.** Each `active_facts[]` entry names its `person_id`
   (and `about_id`) and its `proceeding_id` (or `null`). The facts, the people,
   and the proceedings are the only ground truth for the narrative.
3. **Write the narrative (`text`)** from the bundle, in the requested language,
   following the layman-register rules (§1) and the ban-list rotation (§2).
4. **Fill the record fields** (`scenario`, `people`, `proceedings`, `facts`,
   `issues`, `enums`, `section_context`, `expected_sections`, `provenance`,
   `meta`) by copying them from the bundle — never by re-deriving them from the
   prose you just wrote. Labels come from the bundle, not from the text.
5. **Do NOT emit span offsets.** Leave every `evidence_span` and every `spans[]`
   entry with its `text` field filled and its `start`/`end` set to `null`.
   Offsets are computed mechanically afterwards by `text.find()`
   (`data/synthetic_v8/check_spans.py`); a generator-emitted offset is wrong
   essentially every time (Lane 2's hand-written offsets were 0/79 exact — Lane 4).
   A record whose offsets were filled by the generator is rejected at ingest.

## 1. Layman-register rules for `text` (Lane 2 §2.4)

- **30–220 words.** 40% of records must be multi-sentence narratives (≥3 sentences),
  not single-sentence asks.
- **How a real person talks, not legal text.** People say "monthly money",
  "my gold", "thrown out of the house", "my 3-year-old", "he comes home drunk
  and hits me" — never "maintenance under BNSS 144", "stridhan", "shared
  household", "welfare principle", "restitution of conjugal rights".
  The legal concept must be *inferable*, not *stated*.
- **Messy is good:** hesitations, background before the question, the question at
  the end, quoted speech ("he said…"), third-party framing ("I am asking for my
  sister…"), hypotheticals ("if I file… what happens?").
- **Negation and scope traps are first-class:** "I do NOT want a divorce",
  "my husband mentioned divorce but I want him back", "my mother-in-law took my
  gold, not my husband" — the person and the polarity must be recoverable from
  the text alone.
- **Unknown means unknown.** If the bundle marks a fact `unknown`, do not write
  the narrative as if it were true *or* false. Missing ≠ false: never write a
  denial the bundle does not state.
- **A hypothetical fact can never be `supported`.** Hypothetical/future questions
  ("if I file…", "after divorce, can I…") are real requests, not non-asks —
  write them as questions about the future, and keep the bundle's
  `polarity: hypothetical` / `state: unknown` on those facts.
- **Fact binding in the prose.** When two people or two proceedings are in the
  bundle, the narrative must make clear *who* did *what* to *whom* and *in which
  case*. "My husband filed for divorce" (his act) vs "I don't want a divorce"
  (her denial) must stay distinguishable. Do not merge two proceedings into one.
- **Children are explicit people.** If the bundle has a `child` person entry,
  the narrative must give the child's age or age-signal ("my 3-year-old",
  "my 7-year-old son") — implicit minor mentions are a known failure cluster.
- **All scenarios are fictional.** Use the bundle's fictional names/cities/amounts.
  Never use a real litigant's name or a real case's details.

### Per-language rules (generate independently, never translate)

- **EN (`en`):** plain spoken Indian English. Natural code-mixing is fine where
  speakers actually use it ("he stopped giving money", "I want my jewellery back").
- **KN (`kn`, Kannada script):** **spoken** Kannada, not formal written Kannada.
  The way a person from Bengaluru/Mysuru actually speaks — not textbook prose.
- **Kanglish (`kn_roman`):** natural Romanised Kannada with English loanwords
  where speakers actually use them ("court nalli", "divorce case", "interim
  duddu"). Do not transliterate formal Kannada word-for-word; write what a
  Kanglish speaker would type in a chat message.

## 2. The 40% ban-list rotation (Lane 2 §5.2)

Statutory keywords are **forbidden in the generation prompt for 40% of prompts**
(lexical ban-list rotation — this forces lay-register phrasing). The remaining
60% allow ordinary words but **never** act/section names in `text`.

**Ban list (never in `text` except inside the ≤20% flagged budget, §4):**
act names and short forms (BNS, BNSS, HMA, PWDVA, HMGA, GWA, HAMA, SMA, DMMA,
MWPRDA, MWPMA, MWPSC, PCMA, RBD, JJ Act, CARA as a statute name is allowed only
as "the adoption office/process" — never "JJ Act s.61"), section numbers
("section 144", "s.24", "125", "13B", "498A"), and legal terms
("maintenance", "stridhan", "shared household", "welfare principle",
"restitution of conjugal rights", "pendente lite", "alimony", "interim",
"decree", "void/voidable", "guardianship", "natural guardian", "iddat",
"mahr" as a legal term — say "the money promised at marriage" instead,
"mutual consent" as a phrase — say "we both agree").

**Rotation schedule (by `seed_scenario_id` number):** bundles whose number ends
in 0–3 (40%) run under the **strict ban** — the prompt given to the generator
contains no act name, no section number, and no banned term at all, only the
plain-words bundle fields. Bundles ending in 4–9 (60%) run under the **ordinary**
ban — banned terms are still forbidden in the output `text`, but the prompt may
contain ordinary words. The rotation is mechanical (by id number), never a
judgement call, so the audit can verify it.

**If a banned term slips into `text`:** the record is rejected at ingest unless
it is inside the ≤20% flagged budget (§4) — do not try to "fix" it by editing
the labels; regenerate the narrative.

## 3. What the bundle gives you (and what it does not)

Each bundle carries, already fixed:

| Bundle field | Meaning for the generator |
|---|---|
| `active_facts[3–5]` | The facts the narrative must express, each bound to a `person_id` (+ `about_id`) and a `proceeding_id` (or `null`), with `state` (`supported`/`denied`/`unknown`/`conflicting`) and `polarity` (`asserted`/`denied`/`hypothetical`/`quoted`/`questioned`). Express all of them. Do not add a fact the bundle does not carry. |
| `distractor_fact` | One fact that is **present in the story but NOT actionable** (mentioned, not requested; or belonging to the other party). Write it into the narrative as a mention — and make sure the narrative does NOT ask for it. This is the mention-vs-request test. |
| `people[]` | Every person, with `person_id`, `role`, `relation`, `sex`, `age_band`, `notes`. Copy into the record; use the notes (names, ages, amounts, cities) for the narrative. |
| `proceedings[]` | Every proceeding, with `proceeding_id`, `type`/`kind`, `forum`, `status`, `parties`. Copy into the record. A fact about a case must name its proceeding; if two proceedings exist, keep them apart in the prose. |
| `section_context[]` | One entry per section in `expected_sections` (plus at most one considered-and-rejected entry, `applies: false`). Each entry carries `keyword_id`, `act`, `section`, `meaning` (plain words), `conditions`, `why_applies_here`, and `applies`. **Copy verbatim into the record.** The meaning text comes from Lane 1 / the graph — you may paraphrase it only inside the View B gloss (§4); you may never originate a meaning. |
| `expected_sections[]` | Independently annotated section ids, sorted, deduped. May be `[]` (empty-expected: the correct answer is no section — write the narrative so that no section applies, and do not smuggle a request in). **Never generate this by running the graph.** |
| `what_they_want` | The ask, in plain words. The narrative's question must match it exactly — same person, same ask, same polarity. |
| `role` / `timeline` / `polarity_notes` | Claimant role, the timeline, and the polarity/ambiguity notes. If `polarity_notes` says something is genuinely ambiguous or unknown, the narrative must preserve the ambiguity, not resolve it. |
| `pair_group` | Minimal-pair family (or `null`). Bundles sharing a `pair_group` differ in exactly one bound fact — generate them so the *one* differing fact is the *only* difference in the ask. Do not "help" by making the pair members sound alike in other ways. |

**What the bundle does NOT give you:** span offsets (rule 5), the `text` itself,
and any section meaning beyond what `section_context` carries. If a bundle's
`section_context` has an entry with `missing_from_graph: true`, that entry is
**never** in `expected_sections` and its `section_id` is `null` — do not invent
an id for it, do not write the missing section's number into the narrative, and
do not answer the missing part from another section. The record teaches
recognition of the gap (and, for the present sections in the same bundle, the
grounded answer) — nothing more.

## 4. The two training views, the act-name budget, and verification flags

- **View A (deployment, 100% of records):** the classifier sees only `text`.
  Labels = issues + bound facts + `expected_sections`. This is what is evaluated.
- **View B (concept grounding, auxiliary, same records):** the training pipeline
  appends a `[CONCEPT]` gloss per `section_context` entry — one plain-words
  sentence using the section **meaning**, never the bare citation alone, e.g.
  `"[CONCEPT] Under the Hindu Marriage Act, section 24: a spouse who cannot
  support themselves can ask the court for monthly money while the case is
  going on."` The generator does **not** write View B; the pipeline builds it
  from `section_context`. Do not paste glosses into `text`.
- **Act-name budget in `text`:** ≤20% of records may mention an act name or
  "section" in the layman narrative itself (people do sometimes say "under
  section 125"), flagged `provenance.text_mentions_act: true`. The other ≥80%
  must read like a person who has never heard of the Act. The CrPC-125-alias
  bundles (bundle note: user cites the old number) are the *only* bundles where
  an act/section mention is expected — and even there the narrative must use the
  speaker's own words ("under 125"), never a corrected citation.
- **Verification flags travel with the meaning.** Every `section_context` entry
  carries `verification_status`. The generator must not upgrade it: an
  `UNREVIEWED` section stays unreviewed; a `PARTIAL — gap-identified, handoff
  only` section (Muslim/Christian/Parsi/FMA routes) is recognition + handoff,
  never a confident disposition — write the narrative so the question is
  recognisable, and let the handoff be the answer; a `STAGED, not wired`
  section (SMA ss.36–38) is taught, never presented as a live route.
- **`provenance`:** `generator: "llm-diversified-v8"`, `generator_model: <model
  name + version, filled at generation time>`, `generator_prompt_version: "v8.1"`,
  `seed_scenario_id` (from the bundle), `source: "fact_bundle"`,
  `text_mentions_act` (true/false per the budget above), `created` (date).
  No credential, API key, or endpoint may appear in any provenance field — ever.

## 5. Hard corrections baked into every bundle (do not re-litigate)

- **HMA s.27 is joint-only (plan §1.2 D1-2, settled).** s.27 covers ONLY
  property belonging **jointly** to both spouses. Property belonging solely to
  the wife (her Stridhan) is **outside** s.27 — even when a divorce case is
  pending. Solely-owned Stridhan goes to BNS s.316 (criminal breach of trust)
  when entrusted + demanded + refused. A bundle whose `section_context` marks
  hma-27 `applies: false` with the joint-only reason must be generated so the
  narrative shows the property is solely owned (or no proceeding is pending).
  Never write s.27 as "the court orders return of the wife's gold".
- **HMA s.13 vs s.13B is a consent fact, not a wording choice.** Contested
  divorce (s.13) vs mutual consent (s.13B) turns on the bound `mutual_consent`
  fact. If the bundle says `mutual_consent: denied` (including withdrawn
  consent), the narrative must state the refusal/withdrawal plainly.
- **HMA s.24 vs s.25 is a time fact.** Interim (s.24) needs a *pending*
  proceeding; permanent alimony (s.25) needs a *decree passed*. The bundle's
  proceeding `status` carries it — write the narrative so the status is
  recoverable ("my divorce case is going on" vs "my divorce is done, the court
  order came").
- **PWDVA s.17 (right) vs s.19 (order) are different things.** s.17 is the
  right to reside; s.19 is the order that enforces it. A bundle with both
  expects a narrative that asks for the *order* (make him leave / stop the sale
  / give rent), not just a statement of the right.
- **BNSS s.144 vs PWDVA s.20 is the maintenance-pair trap.** Monthly
  maintenance with **no violence stated** → bnss-144 only. Money for injuries /
  losses **caused by violence** → pwdva-20 (and the bundle will usually also
  carry pwdva-18). If the bundle marks pwdva-20 `applies: false`, the narrative
  must contain **no** violence, no injury, no medical cost — otherwise the
  minimal pair is destroyed.
- **Custody triple (gwa-1890 + hmga-1956-s6 + welfare-principle).** The word
  "custody" must **never** appear in a custody-triple narrative unless the bundle
  is the rare one where the speaker actually says it. The model must infer it
  from "I want her to stay with me" + a minor child + a welfare trigger
  (age under five, settled schooling, fear). Conversely, a bundle that marks
  the custody sections `applies: false` must have the narrative state plainly
  that custody is settled / not asked — children merely being mentioned does not
  make it a custody question.

## 6. Keyword-id map (Lane 2 slugs as canonical — plan §4 PG-1 C-04)

Lane 1 defines keywords by number (1–27, M1–M6) and gives no slugs; Lane 2's
slugs are adopted as the canonical `keyword_id`s. Use exactly these slugs in
`section_context[].keyword_id`. New slugs added by Lane D are marked †.

| keyword_id | Lane 1 # | Sections |
|---|---|---|
| `maintenance_monthly` | 1 | bnss-144 |
| `maintenance_interim` | 2 | hma-24 |
| `maintenance_permanent` | 3 | hma-25 |
| `dv_compensation` | 4 | pwdva-20, pwdva-22 |
| `maintenance_enforcement` | 5 | bnss-144-3, bnss-146, bnss-147 |
| `custody_welfare` | 6, 7 | hma-26, pwdva-21, hmga-1956-s6, gwa-1890, gwa-7, welfare-principle, hmga-1956-s13 |
| `stridhan_hma27` † | 8 | hma-27 (joint-only, corrected) |
| `stridhan_return` | 9 | bns-316 |
| `joint_property_division` † | 8 | hma-27 (joint-only, corrected) |
| `residence_lockout` | 10, 11, 12 | pwdva-17, pwdva-18, pwdva-19 |
| `dv_protection` † | 11 | pwdva-18 |
| `pwdva_procedure` † | 13 | pwdva-12, pwdva-23, pwdva-26, pwdva-27 |
| `divorce_contested` | 14 | hma-13 |
| `divorce_mutual_consent` | 15 | hma-13b |
| `divorce_judicial_separation` † | 16 | hma-10 |
| `restitution_conjugal` | 17 | hma-9 |
| `divorce_nullity_void` † | 18 | hma-11 |
| `divorce_nullity_voidable` † | 18 | hma-12 |
| `divorce_sma` † | 19 | sma-22–sma-28, sma-27a, sma-36, sma-37, sma-38 |
| `maintenance_hama` † | 20 | hama-18, hama-19, hama-20, hama-22 |
| `maintenance_senior` † | 21 | mwpsc-4, mwpsc-5, mwpsc-12 |
| `divorce_muslim` † | 22 | dmma-1939-s2, mwprda-1986-s3, mwprda-1986-s4, mwpma-2019-s3 |
| `divorce_christian_parsi_foreign` † | 23 | divorce-act-1869-s10, pmda-1936-s32, fma-1969-s18 |
| `adoption_jj_cara` † | 24 | jj-adoption-s61 |
| `child_marriage` † | 25 | pcma-2006-s3, pcma-2006-s12 |
| `birth_registration` † | 27 | rbd-1969-s13, rbd-1969-s15 |
| `forum_family_courts_act` † | M3 (missing) | — (no graph id) |
| `adoption_hama` † | M2 (missing) | — (no graph id) |
| `succession_intestate` † | M1 (missing) | — (no graph id) |
| `succession_daughter_share` † | M1 (missing) | — (no graph id) |
| `succession_will` † | M1 (missing) | — (no graph id) |
| `transition_bnss_531` † | M4 (missing) | — (no graph id) |
| `cruelty_bns_85` † | M5 (missing) | — (no graph id) |
| `dowry_prohibition_act` † | M5 (missing) | — (no graph id) |
| `dv_definition_pwdva_3` † | M6 (missing) | — (no graph id) |

**New fact keys (flagged for Lane A — schema registry + producer required, plan
§4 PG-1 C-05):** `adoption_asked`, `nullity_asked`, `separation_asked`,
`succession_share`. These appear in bundles with an explicit note. Until Lane A
registers them with a named producer, records carrying them are held from
training. Do **not** silently substitute a different key (e.g. do not stretch
`joint_property_claim` to mean a succession share — Lane 2 F8-E2 already flags
that stretch).

## 7. Rejection rules (any one rejects the record — Lane 2 §5.3)

- Either dual verifier disagrees with any target active label.
- `text` contains an act name / section number (outside the ≤20% flagged budget)
  or legal jargon from the §2 ban list.
- Any span offset mismatch (offsets are mechanical — see rule 5); any dangling
  person/proceeding id; any `supported`/`denied` fact without an evidence span.
- Any hypothetical fact marked `supported`; any `unknown` fact marked `denied`
  (missing ≠ false).
- Any section in `expected_sections` without a matching `applies: true` context
  entry, or vice versa.
- Any `section_context` meaning text not traceable to Lane 1 / graph-10x
  statutory meaning (generator-invented law).
- 8-gram / cosine violation vs dev / Human-300 / sealed index / Kaanoon.
- Role-swap test fails (labels don't change when subjects swap — no binding signal).
- Duplicate of an existing record's (scenario_family_id + lang + label tuple)
  with trigram overlap ≥0.55.
- Record generated by rewriting a v7.1 template sentence (`source` must be
  `fact_bundle`; any `template` source is rejected at ingest).

**Never into training data:** sealed sets (Fresh-20, Kannada-8) — never opened,
never paraphrased, never used as generation seeds (checked by hash only);
Kaanoon answers as authority (evaluation-only; never paraphrase a Kaanoon
question); template-only phrasing (no v7.1 template sentence reused,
paraphrased, or used as a generation seed); Brutal-230 items (evaluation —
generating near-copies trains to the test); Human-300 (locked holdout, never
training, never tuning); generator-invented law; any credential, API key,
endpoint, or personal data (all scenarios fictional).

## 8. Worked prompt examples (one per language, from real keyword entries)

Each example shows: the bundle (input, abbreviated to the decisive fields),
the generator prompt for that language, and the narrative it must produce.
The full v8 records for F1-E1 / F2-E3 / F1-E3 live in
`data/synthetic_v8/worked_examples.jsonl` — these examples are the *prompts*,
not the records.

### Example 1 — EN: monthly maintenance, nothing filed yet (Lane 1 #1, bnss-144)

**Bundle (input):** cluster `maintenance`; language `en`; people P1 wife
(speaker, does not earn), P2 husband (employed), P3 daughter (5, minor_0_5);
proceedings `[]`; active facts: `money_fact` P2→P1 supported ("husband stopped
household money 4 months ago"), `minor_child` P3 supported,
`being_filed` denied; distractor: `divorce_asked` denied; what they want:
"Monthly money to live on."; section_context: bnss-144 `applies: true`
(meaning: "A wife, child or parent who cannot support themselves can ask a
Magistrate to order monthly maintenance…"), pwdva-20 `applies: false`
("Considered and rejected: no violence is stated in this scenario");
expected_sections `["bnss-144"]`. **Ban rotation: strict** (bundle number ends
in 1, inside the 0–3 strict band).

**Prompt (EN):**
> You are writing a question a real person would type to a legal-help chatbot.
> The situation is: a wife who does not work, married 6 years, whose husband
> stopped giving her household money 4 months ago after a quarrel. She moved to
> her mother's house with her 5-year-old daughter. She wants monthly money to
> live on. No case has been filed; no order exists. She is NOT asking for a
> divorce. Write 3–5 sentences in plain spoken English, background first, the
> question at the end. Do NOT use any act name, section number, or legal term
> (no "maintenance", no "section", no "Magistrate", no "court order" as a legal
> phrase — say "court" only if the speaker would). Do NOT mention violence —
> none is stated. Do NOT emit span offsets or any labels. Output only the
> narrative text.

**Narrative it must produce (target shape, cf. worked example LAYA8-MAINT-0001):**
> "My husband stopped giving me money four months ago after a big fight. I don't
> work, and I moved to my mother's house with my five-year-old daughter. I just
> need monthly money to live on. We have not gone to any court yet. What can I do?"
> Teaching point: the rejected pwdva-20 entry is the minimal-pair discipline —
> "maintenance asked + no violence stated → bnss-144 only".

### Example 2 — KN (Kannada script): third-party custody, grandmother (Lane 1 #7, gwa-1890 + welfare-principle)

**Bundle (input):** cluster `custody`; language `kn`; people P1 maternal
grandmother (speaker, senior, child lives with her after daughter's death),
P2 father (wants to take the child), P3 grandson (7, minor_6_12);
proceedings `[]`; active facts: `custody_claim` P1→P3 supported, `minor_child`
P3 supported, `being_filed` denied; distractor: `money_fact` unknown;
what they want: "Her grandson to stay with her."; section_context: gwa-1890
`applies: true`, welfare-principle `applies: true`, hmga-1956-s6
`applies: false` ("Considered and rejected: the claimant is a grandmother,
not a parent, so the HMGA s.6 natural-guardian entry does not apply here");
expected_sections `["gwa-1890", "welfare-principle"]`. **Ban rotation: ordinary.**

**Prompt (KN):**
> ನೀವು ಒಬ್ಬ ನಿಜವಾದ ವ್ಯಕ್ತಿ ಕಾನೂನು ಸಹಾಯ ಚಾಟ್‌ಬಾಟ್‌ಗೆ ಟೈಪ್ ಮಾಡುವ ಪ್ರಶ್ನೆಯನ್ನು ಬರೆಯುತ್ತಿದ್ದೀರಿ.
> ಪರಿಸ್ಥಿತಿ: ಒಬ್ಬ ಅಜ್ಜಿ — ಅವಳ ಮಗಳು ತೀರಿಕೊಂಡಳು, ಏಳು ವರ್ಷದ ಮೊಮ್ಮಗ ಅವಳ ಜೊತೆ ಇದ್ದಾನೆ.
> ಮಗುವಿನ ತಂದೆ ಮಗುವನ್ನು ತೆಗೆದುಕೊಂಡು ಹೋಗುತ್ತೇನೆ ಎಂದು ಹೇಳುತ್ತಿದ್ದಾನೆ. ಅಜ್ಜಿ ಮಗು ತನ್ನ
> ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ಬಯಸುತ್ತಾಳೆ. ಯಾವುದೇ ಕೇಸು ಹಾಕಿಲ್ಲ. ಮಾತನಾಡುವ ಕನ್ನಡದಲ್ಲಿ
> (ಔಪಚಾರಿಕ ಬರವಣಿಗೆಯ ಕನ್ನಡ ಅಲ್ಲ) 3–4 ವಾಕ್ಯಗಳನ್ನು ಬರೆಯಿರಿ — ಹಿನ್ನೆಲೆ ಮೊದಲು, ಪ್ರಶ್ನೆ
> ಕೊನೆಯಲ್ಲಿ. ಯಾವುದೇ ಕಾಯಿದೆ ಹೆಸರು, ಸೆಕ್ಷನ್ ಸಂಖ್ಯೆ, ಅಥವಾ ಕಾನೂನು ಪದವನ್ನು ಬಳಸಬೇಡಿ
> ("ಕಸ್ಟಡಿ", "ಗಾರ್ಡಿಯನ್" ಎಂಬ ಪದಗಳನ್ನೂ ಬಳಸಬೇಡಿ — "ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು"
> ಎಂದು ಹೇಳಿ). ಸ್ಪ್ಯಾನ್ ಆಫ್‌ಸೆಟ್‌ಗಳನ್ನು ಅಥವಾ ಲೇಬಲ್‌ಗಳನ್ನು ಕೊಡಬೇಡಿ. ನಿರೂಪಣೆಯ
> ಪಠ್ಯವನ್ನು ಮಾತ್ರ ಕೊಡಿ.
> (Translation of the instruction: write the question in *spoken* Kannada, not
> formal written Kannada; background first, question last; no act names,
> section numbers, or legal terms — not even "custody"/"guardian", say "the
> child should stay with me"; no span offsets or labels; output only the
> narrative text.)

**Narrative it must produce (target shape, cf. worked example LAYA8-CUST-0003):**
> "ನನ್ನ ಮಗಳು ತೀರಿಕೊಂಡಳು. ಅವಳ ಏಳು ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆ ಇದ್ದಾನೆ. ಅವನ ತಂದೆ ಮಗುವನ್ನು
> ತೆಗೆದುಕೊಂಡು ಹೋಗುತ್ತೇನೆ ಎಂದು ಹೇಳುತ್ತಿದ್ದಾನೆ. ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ನಾನು
> ಬಯಸುತ್ತೇನೆ. ನನಗೆ ಏನು ಮಾಡಬಹುದು?"
> Teaching point: third-party claimant — `claimant_role: other` must not
> suppress the custody issue, and hmga-1956-s6 is deliberately absent because
> the claimant is a grandmother, not a parent.

### Example 3 — Kanglish: interim maintenance while the divorce case is pending (Lane 1 #2, hma-24)

**Bundle (input):** cluster `maintenance`; language `kn_roman`; people P1 wife
(speaker, does not work), P2 husband (respondent in pending divorce case);
proceedings PR1 divorce `pending` (family_court, parties P1/P2); active facts:
`proceeding_pending_hma` P1→P2/PR1 supported, `interim_asked` P1→P2/PR1
supported, `money_fact` P2→P1/PR1 supported ("gives no monthly money");
distractor: `divorce_asked` unknown (divorce already filed — she is not asking
for divorce now, only for money during the case); what they want: "Monthly
money from the court until the divorce case finishes."; section_context:
hma-24 `applies: true` (meaning: "While a case under the Hindu Marriage Act
is going on, a spouse who cannot support themselves can ask the court for
monthly money and case expenses until the case ends"); expected_sections
`["hma-24"]`. **Ban rotation: strict.**

**Prompt (Kanglish):**
> Write a question a real person would type to a legal-help chatbot, in
> Kanglish — natural Romanised Kannada with the English words speakers actually
> use ("court", "divorce case", "interim duddu"). The situation: her divorce
> case is going on in court; her husband gives no monthly money; she does not
> work; she wants money for expenses until the case finishes. She is NOT asking
> for a divorce now — that case is already filed. Write 3–4 sentences, background
> first, question at the end. Do NOT use any act name, section number, or legal
> term (no "HMA", no "section 24", no "pendente lite", no "interim maintenance"
> as a phrase — say "interim duddu" the way she would). The money and the pending
> case must both be tied to the same proceeding in your wording. Do NOT emit span
> offsets or labels. Output only the narrative text.

**Narrative it must produce (target shape, cf. worked example LAYA8-MAINT-0003):**
> "Nanna divorce case court nalli nadeyuttide, adu mugiyuvavarege nanage kharchige
> duddu beku. Nanna ganda tingalu duddu koduttilla, nanu kelasa maduttilla. Court
> inda interim duddu kelabahuda?"
> Teaching point: fact binding in action — `interim_asked` and
> `proceeding_pending_hma` both bind to PR1. Without the binding, a second
> proceeding in the same narrative would be indistinguishable.

## 9. Output format

One JSON object per record (JSONL), Lane 2 §1.8 shape:

```json
{
  "id": "LAYA8-<FAMILY>-<NNNN>", "schema_version": "8.0",
  "lang": "en | kn | kn_roman", "text": "<30-220 word layman narrative>",
  "scenario": {"summary": "", "who": "", "what_happened": "", "what_they_want": "",
               "timeline": "", "distractor": "", "polarity_notes": "", "ambiguity": ""},
  "people": [{"person_id": "", "role": "", "relation": "", "sex": "", "age_band": "", "notes": ""}],
  "proceedings": [{"proceeding_id": "", "forum": "", "kind": "", "status": "", "parties": [], "notes": ""}],
  "facts": [{"fact_key": "", "subject_id": "", "about_id": "", "proceeding_id": null,
             "state": "", "polarity": "", "time": "",
             "evidence_span": {"text": "", "start": null, "end": null}, "note": ""}],
  "issues": {"maintenance": "", "custody": "", "residence": "", "divorce": "", "stridhan": "",
             "joint_property": "", "violence": "", "dv_compensation": "", "restitution": "",
             "birth_certificate": "", "procedure": ""},
  "enums": {"claimant_sex": "", "claimant_role": "", "modality_time": "", "claimant_person_id": ""},
  "section_context": [{"keyword_id": "", "act": "", "act_short": "", "section": "",
                       "section_id": "", "section_meaning_plain": "", "conditions": [],
                       "why_applies_here": "", "applies": true}],
  "expected_sections": [],
  "spans": [{"key": "", "kind": "", "text": "", "start": null, "end": null, "person_id": "", "proceeding_id": null}],
  "provenance": {"generator": "llm-diversified-v8", "generator_model": "", "generator_prompt_version": "v8.1",
                 "seed_scenario_id": "", "source": "fact_bundle",
                 "verifier_a": {}, "verifier_b": {}, "human_spot_check": "not_checked",
                 "text_mentions_act": false, "created": ""},
  "meta": {"scenario_family_id": "", "language_group": "", "split": "train", "cluster": ""}
}
```

Notes on the shape: `evidence_span.start`/`end` and `spans[].start`/`end` are
**`null` at generation time** — the ingest pipeline fills them mechanically
from `text.find()` and rejects the record on any mismatch. `meta.cluster` uses
the Phase C cluster names (`residence_lockout`, `joint_property_stridhan`,
`custody_welfare`, `divorce_stage`, `multi_issue`, `scope_negation_role`,
`maintenance_enforcement`); bundle files use the Lane D file names, and the
mapping is: `residence_lockout`→`residence_lockout`,
`joint_property_stridhan`→`joint_property_stridhan`, `custody`→`custody_welfare`,
`divorce_ancillary`→`divorce_stage`, `maintenance`→`maintenance_enforcement`,
`dense_multi_issue`→`multi_issue`, `scope_negation`→`scope_negation_role`.
`meta.blocks` is **deleted** — no template-block field may exist in v8.
Parallel-language versions of one scenario are **separate records** sharing a
`scenario_family_id`, never translations counted as independent coverage.

## 10. Open items / what this prompt does not decide

1. **Lane 1 remap:** `keyword_id`s above are Lane 2's slugs adopted as canonical
   (plan §4 PG-1 C-04). If the coordinator chooses a different mapping table,
   rename mechanically — labels are untouched.
2. **New fact keys** (`adoption_asked`, `nullity_asked`, `separation_asked`,
   `succession_share`) need Lane A registry + producer before training (C-05).
3. **SMA proceeding fact key:** bundles use `proceeding_pending_hma` for SMA
   proceedings too; a generic proceeding-pending key is needed (Lane A, C-05).
4. **F7/F8 held records:** adoption-under-HAMA and succession records carry
   `expected_sections: []` + `applies: false` + `missing_from_graph` until graph
   records exist (plan §2.5). The JJ/CARA route decision for single/relative
   adoption (F7-E2) is open (PG-1 C-05).
5. **India Code verification:** no section meaning in the bundles has direct
   India Code verification (mirror sites only — graph-10x status). A meaning that
   fails verification is corrected in `section_context` and every record carrying
   it is re-verified (dual-verifier re-run on the corrected meaning).
6. **hma-13 vs hma-13b (PC-5):** the rename/merge decision is still open. If the
   ids merge, relabel mechanically from the bound `mutual_consent` fact.

*End of generator prompt v8.1. No sealed material was opened. No accuracy is claimed.*

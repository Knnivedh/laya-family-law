# Lane F2 — Independent verification of the Phase 1 merge verdict (minimums / pairs / clusters)

- **Lane:** F2 (minimums module + minimal-pair marking + cluster attribution).
- **Date:** 2026-11-29 ~23:00 IST onwards.
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`.
- **Acceptance spec:** `workspace/goals/english-family-law-chatbot-retest/files/laya-graph/brutal-overnight-training-plan.md`
  §1.2 row F4 and §3.0 Lane F2. Root cause per Lane J C2:
  `check_minimums(accepted)` (`scripts/ingest_v8.py:2555`, called at `:2893`).
- **Hard rules kept:** no `test-bank/sealed/*` opened; brutal bank / GT v2 / filed
  results untouched; no accuracy claimed; no browser; no Kaggle push; nothing
  committed (coordinator commits); frozen graph JSON untouched
  (`tests/test_graph_v4.py` re-run after every change — baseline PASS, see §0).

## §0 Baseline (before any F2 change)

- `tests/test_graph_v4.py`: **PASS** — "GRAPH V4 + FROZEN SHA TEST PASS: 34 sections /
  66 nodes / 99 edges, 0 dangling edges, 7/7 frozen hashes intact."
  (Re-run after all F2 changes: **still PASS**, same line.)
- `data/synthetic_v8/merged.jsonl` is byte-for-byte the concatenation of
  `corpus_en.jsonl` + `corpus_kn.jsonl` + `corpus_kn_roman.jsonl` (verified as
  parsed JSON, same order) — so all four files must be updated consistently.
- Corpus: 4,805 records (EN 1,685 / KN 1,680 / Kanglish 1,440). 0 records carry
  `cluster`, 0 carry `pair_group` (Lane J §4).
- `schema_v8.json` has top-level `additionalProperties: false` — a `cluster` /
  `pair_group` field on records REQUIRES a schema amendment (optional
  properties, not required), or records would fail validation. The amendment
  is part of this lane's change, not a silent side effect.

## §0.1 Post-change verification (all re-run by this lane, 2026-11-29 ~23:30 IST)

- Schema validation (fresh jsonschema Draft202012 run): **0 errors on all
  4,805 records** after the amendment + field additions.
- `cluster` present on 4,805/4,805 records; `pair_group` present on 294
  records in exactly 147 distinct values of 2 members each.
- Loader `--check-data-only`: **OK** — records=4,805, facts=14,922, all bound
  (train=4,325 val=480) — unchanged from the Phase 1 numbers.
- Full ingest re-run on the fixed corpus (`--no-refs`,
  `data/synthetic_v8/ingest_f2_minimums/split_audit.json`, ingest v1.2):
  minimums **16/24 evaluated items pass, 1 NOT RUN** (hypothetical); the 8
  fails are exactly the gaps filed in §1/§2/§3/§4. Audit records
  `measured_on: "corpus (all normalised input records, accepted + rejected)"`,
  `n_corpus: 4805`, `n_accepted: 44`.
- Attribution script re-run in dry-run mode on the final corpus files:
  same result (147 verified pairs, same cluster totals) — the marking is
  stable, and the ingest count from the on-disk `pair_group` fields (147)
  agrees with the independent re-derivation (147).
- **Concurrency note:** Lane F1 worked in this same copy during this lane:
  F1 reworded 769 `question_text`s (+ span re-derivation, 719 records) and
  re-numbered the 390 KN RES ids (`LAYA8-RES-0001` → `LAYA8-RES-4001`) and
  edited `ingest_v8.py` (v1.1, full-corpus refs scope) BEFORE this lane's
  apply — this lane's changes compose with F1's (separate hunks; F2 reused
  F1's `all_normalized` list). F1's changes are also why this lane's ingest
  re-run shows different verifier/oracle numbers from the filed audit
  (verifier A 180 vs 198, B 216 vs 271, oracle agrees 2,082 vs 1,434):
  the corpus text changed under F1's rewording. That shift is F1's corpus
  change, NOT an F2 effect — F2 touches no verifier/oracle code and no
  record text, labels, facts (key/person/polarity), or spans; the only
  F2 corpus change is the two added fields (verified field-by-field vs
  HEAD: pre-existing fields differ only by F1's rewording/re-id).
  The filed `ingest_merged/split_audit.json` was NOT overwritten.

## §1 What the minimums module got wrong (measured, not assumed)

Re-measured directly on the full 4,805-record corpus with ingest's own
`normalize_record` / `derive_issues_from_facts` (scripts `/tmp/f2_measure*.py`):

| Item (§6) | Old audit (45 accepted) | True corpus value | Min | Verdict |
|---|---|---|---|---|
| records_with_2plus_proceedings | 0 | **200** | 150 | PASS |
| denied_fact_labels | 10 | **1,680** | 800 | PASS |
| denied_issue_labels (derived) | 10 | **1,343** | 500 | PASS |
| records_with_2plus_people_pct | 100.0% | **99.2%** | 60% | PASS |
| lang shares EN/KN/Kanglish | 24.4/53.3/22.2 | **35.1/35.0/30.0** | ~35/35/30 ±10pp | PASS |
| multi_issue_records_pct (≥2 requested issues, §6) | 0.0 | **30.2% (1,450)** | 40% | **FAIL** |
| empty_expected_records (in-scope) | 34 | **120** (195 incl. out-of-scope) | 150 | **FAIL** |
| conflicting_fact_labels (DEC-6 strict) | 0 | **5** | 300 | **FAIL — known gap per DEC-6** |
| third_party_or_quoted_records | 0 | **296** (proxy, lower bound — see §4) | 300 | **FAIL** (by 4 on the proxy) |
| distinct_scenarios joint_property_claim | 0 | **53** | 100 | **FAIL** |
| distinct_scenarios coercive_eviction_or_lockout | 0 | **155** | 100 | PASS |
| distinct_scenarios residence_claim | 0 | **172** | 100 | PASS |
| distinct_scenarios custody_claim | 3 | **156** | 100 | PASS |
| distinct_scenarios minor_child | 6 | **161** | 100 | PASS |
| minimal_pairs (verified, pair_group) | 2 | **147** (see §3) | 300 | **FAIL** |
| cluster minimums (7) | NOT RUN ×7 | computed — 5 pass, 2 fail (see §2) | §5.1 | **FAIL (multi_issue 401/550, scope 300/500)** |
| hypothetical_records | NOT RUN | NOT RUN (no modality field in canonical shape) | 200 | NOT RUN |

### §1.1 CORRECTION to the acceptance spec (material — read first)

The plan §3.0 Lane F2 acceptance line says multi-issue "54.5% ≥ 40%" still
passes. **That is wrong under the §6 definition, and this lane does NOT
certify it.** 54.5% (2,620 records) is the share with **≥2 expected
sections** — a different quantity, used by the merge report F4 and Lane J C2
as a proxy. The §6 minimum is "**Multi-issue records (≥2 requested
issues)**", and ingest's own `derive_issues_from_facts` (fact → issue heads;
`child_fact`/`minor_child`/`school_fees_fact`/`child_safety_risk` map to no
issue) gives **30.2% (1,450/4,805)** — a real FAIL, not a measurement
artifact. Most records are single-ask even when they carry several sections
(e.g. one custody ask → `gwa-1890` + `hmga-1956-s6` + `welfare-principle` =
3 sections, 1 issue). The rewritten `check_minimums` reports the §6 value
(30.2%) as the gated number and carries the 54.5% ≥2-sections share in the
note as context, so both numbers stay visible and neither is passed off as
the other. The coordinator's acceptance line needs updating to match.

### §1.2 Other measurement artifacts found (fixed in the rewrite)

- `distinct_scenarios_joint_property`: the old code looked for fact key
  `joint_property`, which matches NO canonical fact key (the real key is
  `joint_property_claim`) — it read 0 by construction. Corrected key reads
  **53** distinct families (332 records) — still below 100, a real gap.
- `empty_expected_records`: old code counted ALL empty-expected records. The
  §6 intent (and Lane J's framing) is the in-scope "no section applies"
  answer: **120** in-scope vs 150. The 75 out-of-scope empties are the DEC-4
  fallback form, a different lesson. Gated value is in-scope 120; total 195
  is carried in the note.
- `conflicting_fact_labels`: old code counted a `conflicting` state value,
  which the canonical polarity enum cannot express (DEC-6). Rewritten to the
  DEC-6 structural definition (same fact key, different person, supported vs
  denied): **5** records. The ≥300 minimum stays a KNOWN GAP, recorded not
  passed.

## §2 Cluster attribution (computed from the corpus files, not lane-reported)

Rule (implemented in `scripts/lane_f2_attribute.py`, verified against the
three manifests' `counts_per_cluster` — totals must match exactly or the
script errors):

- **EN:** family code from the record id (`LAYA8-<CODE>-NNNN`) via the
  generator's `CLUSTER_FAMILY` (`RES`/`CUS`/`JNT`/`DIV`/`MNT`/`MUL`/`SCP`).
  `PR` records (200, the minimal-pair records) carry no cluster in their id;
  their cluster comes from the EN manifest's pair links (`pair_id` →
  `cluster`, each pair's two records in exactly one pair — asserted).
- **KN / Kanglish:** family code from `scenario_family_id` (`SF-<CODE>-…`):
  `RES`→residence_lockout, `STR`→joint_property_stridhan,
  `CUS`→custody_welfare, `DIV`→divorce_stage, `MNT`→maintenance_enforcement,
  `MUL`→multi_issue, `SCO`→scope_negation_role. (EN uses `JNT`/`SCP` for the
  same two clusters; both normalise to the ingest `CLUSTER_TARGETS` keys.)
- The Lane D bundle files (`data/synthetic_v8/scenario_bundles/`, 1,050
  bundles) do NOT join to the corpus: no record `scenario_bundle_id` matches
  any bundle `seed_scenario_id` (0/4,805), so bundle ids cannot be the
  attribution source. Family codes + manifest pair links are.
- Every record gets a top-level `cluster` field (schema amended to allow it,
  §5). Attribution artifact: `data/synthetic_v8/cluster_pair_attribution.json`.

Measured cluster totals (corpus, independently recomputed — match the summed
manifest counts exactly):

| Cluster | EN | KN | Kanglish | Total | §5.1 target | Verdict |
|---|---|---|---|---|---|---|
| residence_lockout | 390 | 390 | 335 | **1,115** | 1,100 | PASS |
| joint_property_stridhan | 320 | 318 | 273 | **911** | 850 | PASS |
| custody_welfare | 320 | 318 | 273 | **911** | 750 | PASS |
| divorce_stage | 250 | 248 | 212 | **710** | 600 | PASS |
| multi_issue | 140 | 141 | 120 | **401** | 550 | **FAIL (−149)** |
| scope_negation_role | 105 | 105 | 90 | **300** | 500 | **FAIL (−200)** |
| maintenance_enforcement | 160 | 160 | 137 | **457** | 400 | PASS |

The multi/scope shortfalls are generation shortfalls, not measurement: the
per-language generator targets themselves sum below §5.1 for those two
clusters (EN 140/105, KN 141/105, Kanglish 120/90). Filed as gaps; no
records invented to fill them.

## §3 Minimal pairs — mechanical verification (V1 rule)

**V1 rule (stated before marking, applied identically in the attribution
script and in the rewritten `check_minimums`):** a claimed pair verifies iff
the two records' bound-fact maps — `(fact_key, person_id) → polarity`,
which correctly handles duplicate keys bound to different people (EN PR-20
carries three `money_fact` entries) — differ in **exactly one** key, and
(EN only, where one is named) that key is the claimed flipped fact. Whether
`expected_sections` also differ is RECORDED per pair but is NOT a
verification condition: the task's rule is the one-bound-fact difference,
and a fact-level contrast (e.g. `violence` uncertain vs positive) is real
training signal for the View A fact heads even when the section label is
unchanged. `pair_group` (`{lang}:{pair_id}`) is added ONLY to verified
members (294 records).

| Language | Claimed | Verified & marked | Withdrawn | Withdrawal reasons |
|---|---|---|---|---|
| EN | 100 | **80** | 20 | PR-03 ×5: 0 bound-fact diffs — the flip is the child's `age_band` only (person attribute, not a bound fact); PR-16 ×5: 0 diffs — separation duration lives in prose only ("lived apart for only two months", no bound fact); PR-19 ×5: 0 diffs — registered-marriage (SMA) lives in prose only ("we had a registered marriage", no bound fact); PR-08 ×5: 2 bound-fact diffs (`custody_claim` + `money_fact`). All 80 verified EN pairs also differ in `expected_sections` (section-contrastive). |
| KN | 246 | **36** | 210 | Only P-RES-LOCK verifies (1 bound-fact diff each: `violence` uncertain vs positive). All other groups differ in 3–6 bound facts: P-CUS-MENTION 6, P-MNT-PAIR 6, P-STR-GOLD 5, P-DIV-2425 4, P-DIV-FILED 4 (and identical `expected_sections`, hma-24 both), P-DIV-13 3. The KN lane's own definition ("differing in exactly the paired fact set", manifest) is a looser contrastive-scenario definition, not the one-fact rule. Pair reconstruction (archetype slices from manifest `counts_per_archetype` key order + pair-group→archetype mapping parsed from `scripts/gen_v8_kn.py`) reproduces the manifest's per-group claimed counts exactly (36/36/35/35/32/36/36), so the pairing is right and the multi-fact diffs are real. **Caveat on the 36 verified KN pairs: they are fact-level contrasts only — `expected_sections` are IDENTICAL in all 36** (`pwdva-17/18/19` both; the violence flip changes no section because pwdva-18/19 already apply via the lockout). They teach the violence fact head, not a section contrast. |
| Kanglish | 212 | **31** | 181 | Same pattern as KN (P-RES-LOCK only; per-group counts reproduced exactly, 31/31/30/30/28/31/31). The 31 verified pairs are likewise fact-level contrasts only (`expected_sections` identical). |
| **Total** | **558** | **147 pairs (294 records)** | **411** | Of the 147 verified, **80 are section-contrastive (all EN)** and **67 are fact-only contrasts (KN 36 + Kanglish 31)**. |

**Consequence:** the §6 minimal-pairs minimum (≥300 pairs) is **NOT MET
(147 < 300)** — filed as a known gap, not fudged. The corpus has far fewer
true one-fact contrasts than §6 requires; this is the same contrastive-signal
shortage behind the bnss-144/pwdva-20 over-/under-fire inversion noted in
plan §2.3. Closing it needs a new data round that generates one-fact pairs
(the KN/Kanglish archetype pairs would need re-authoring to flip one fact,
not whole fact sets), not relabelling.

## §4 Third-party / quoted (296 vs 300 — proxy, lower bound, NOT passed)

§6 defines this by fields the canonical shape does not carry
(`modality_time: quoted`, `claimant_role: other`). The rewritten
`check_minimums` therefore measures the closest corpus-grounded composite
and states the rule in the code: a record counts iff (a) any person has role
`third_party` (65 — incl. KN behalf speakers, whose P1 role IS `third_party`),
or (b) the claimant's relation is `maternal grandmother`/`aunt` (172 —
third-party custody claimants), or (c) the text contains direct quoted speech
(59 EN — `said, '…'` / `'Capitalised…'` proxy). Union = **296**.
Deliberately NOT counted: role `other` respondents (110 — e.g. the son in
senior-maintenance records; a respondent is not third-party framing — adding
them would lift the union to 307, which would be definition-shopping to pass).
The 296 is a LOWER BOUND: the quoted leg is prose-only and the text proxy
misses relayed-without-quotes modality (EN lane F reports 177 quoted/relayed
template records; only 59 carry detectable quote punctuation). True count is
plausibly ≥300 but UNVERIFIED from the corpus — so the item is filed FAIL
(by 4 on the proxy), not passed.

## §5 Files changed (so far / planned)

- `scripts/lane_f2_attribute.py` (NEW) — cluster attribution + pair
  verification + corpus rewrite (dry-run default; `--apply` writes).
  Re-run in dry-run mode on the final corpus: same result (147 pairs).
- `data/synthetic_v8/cluster_pair_attribution.json` (NEW) — per-record
  cluster, verified pairs (147, with `expected_sections_differ` per pair),
  withdrawn pairs (411, with reasons).
- `data/synthetic_v8/schema_v8.json` — ADD optional `cluster` (enum of the 7
  `CLUSTER_TARGETS` keys) and `pair_group` (string) properties; `required`
  unchanged; `additionalProperties` stays `false`. Edit preserves the file's
  original single-line compact format (one-line diff).
- `data/synthetic_v8/merged.jsonl`, `corpus_en.jsonl`, `corpus_kn.jsonl`,
  `corpus_kn_roman.jsonl` — `cluster` on all 4,805 records; `pair_group` on
  the 294 verified-pair records only. Nothing else in any record changes
  (verified field-by-field vs HEAD apart from Lane F1's concurrent
  rewording/re-id, §0.1).
- `scripts/ingest_v8.py` — `check_minimums` rewritten (see §6); call site
  changed to measure the corpus; `normalize_record` propagates `cluster` /
  `pair_group`; `INGEST_VERSION` bumped lane-E-v1.1 → **lane-E-v1.2**
  (composes with Lane F1's v1.1 hunks; no F1 line touched).
- `data/synthetic_v8/ingest_f2_minimums/` (NEW) — fresh ingest run output for
  the fixed minimums (the filed `ingest_merged/split_audit.json` is NOT
  overwritten). Run with `--no-refs` (refs are Lane F1's scope; the
  minimums do not depend on them).

## §6 `check_minimums` rewrite (filed with line numbers)

- Old: `def check_minimums(accepted)` at `scripts/ingest_v8.py:2545`
  (pre-F1 numbering), `n = len(accepted)`, called at `:2893` as
  `check_minimums(accepted)`.
- New: `def check_minimums(corpus_records)` at `scripts/ingest_v8.py:2571`,
  called at `:3018` as `check_minimums(all_normalized)` (reusing Lane F1's
  `all_normalized` list); audit records `measured_on: "corpus"` and
  `n_corpus`/`n_accepted` (`audit["minimums"]`, `:3059`).
- `normalize_record` propagates the fields: canonical branch
  `meta.cluster` (`:831`) + top-level `pair_group` (`:832`); lane2 branch
  `pair_group` (`:859`).
- Item-name change forced by a fix: `distinct_scenarios_joint_property`
  is now `distinct_scenarios_joint_property_claim` (the old key matched no
  fact key; the item is the same §6 row, correctly keyed).
- Fixes inside the function (each with a comment citing the source):
  conflicting → DEC-6 structural definition; empty-expected → in-scope gated
  value with total in note; multi-issue → §6 ≥2-requested-issues (kept) with
  the ≥2-sections share (54.5%) in the note as context, not as the value;
  distinct_scenarios `joint_property` → `joint_property_claim` (old key
  matched nothing); minimal_pairs → counted from `pair_group` fields and
  re-verified mechanically (same V1 rule as §3), no brute-force
  cluster+lang scan; clusters → read from `meta.cluster` (populated by
  `normalize_record` from the record's `cluster` field); third_party →
  composite proxy of §4 with the lower-bound caveat in the note;
  hypothetical → stays NOT RUN (no modality field), with the reason stated.
- The conflicting-300 gap stays a KNOWN GAP per DEC-6 (recorded, not passed).
- Measured end-to-end (ingest v1.2, `--no-refs`, on the fixed corpus):
  **16/24 evaluated items pass, 1 NOT RUN** — the 8 fails are the filed gaps
  (§1/§2/§3/§4), reproduced exactly by the standalone re-run and by the
  independent measurements in §1.

## §7 Empty-expected gap — FILED, not filled (120 vs 150)

Per the task's allowed alternative, the shortfall is filed as a known gap
rather than generating 30 records: generating would mean changing generator
targets mid-swarm while Lane F1 is rewording templates and Lane F4 is
quarantining clusters, and the new records would need the full
schema/span/verifier pass. **Consequence:** the model sees fewer "no section
applies" examples than §6 requires (120 vs 150 in-scope); Kaanoon has 5 such
items and Run #1's classifier over-fired on all 5 — the same failure mode is
expected to persist on empty-expected items until the gap is closed in a
later data round. NOT invented by hand; NOT counted as met.

## §8 Still open (for the coordinator's §3.2 go/no-go — all filed, none fudged)

- DONE this lane: minimums module rewritten + re-run (16/24 pass, 1 NOT RUN);
  cluster attribution on all 4,805 records; 147 minimal pairs verified +
  marked (294 records); schema amended; loader + graph tests still pass.
- Gaps filed, not closed:
  conflicting 5/300 (DEC-6 known gap); empty-expected in-scope 120/150;
  minimal pairs 147/300 (only 80 section-contrastive); multi-issue 30.2%/40%
  (the plan's "54.5% passes" line is corrected in §1.1 — do NOT carry it);
  third-party/quoted 296/300 (proxy lower bound); distinct_scenarios
  joint_property_claim 53/100; clusters multi_issue 401/550,
  scope_negation_role 300/500; hypothetical NOT RUN (no modality field).
- **Acceptance vs spec:** the plan §3.0 Lane F2 acceptance requires "the
  previously-passing items still pass (… multi-issue 54.5% ≥ 40% …)".
  Proceedings 200, denied facts 1,680 and language shares 35.1/35.0/30.0
  re-verify as passing. Multi-issue does NOT: the true §6 value is 30.2%
  and fails. This lane reports the correction rather than certifying the
  spec line. Cluster minimums ARE computed (not NOT RUN) as required;
  pair_group IS present and mechanically verifiable on the 147 marked pairs;
  the conflicting-300 gap stays a KNOWN GAP per DEC-6.
- The coordinator's §3.2 go/no-go item (c) ("minimums true values filed with
  no unfiled shortfall except DEC-6 conflicting and any explicitly filed
  empty-expected shortfall") is NOT satisfiable as written: the multi-issue,
  minimal-pairs, third-party, joint_property-scenarios and two cluster
  shortfalls are now explicitly filed here, so the coordinator must either
  accept them as filed known gaps (like DEC-6/empty-expected) or send them
  back for a data round. No training gate should treat them as passed.
- Nothing committed by this lane (coordinator commits).

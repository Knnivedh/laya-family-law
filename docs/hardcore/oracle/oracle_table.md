# Lane H — Graph Oracle Table (Laya hardcore fine-tune swarm)

- **Lane:** H (graph oracle). Read-only on graph code/files. No commits.
- **Date:** 2026-11-29
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `b543919`
- **Fixture:** `docs/hardcore/oracle/oracle_fixture_19.jsonl` — 19 records reconstructed
  from `docs/hardcore-plan-lanes/lane-02-template.md` worked examples F1–F6 + F7-E3
  (gold issues + flat facts + enums + `expected_sections`). No test-bank / sealed
  material was opened or copied. Lane D had not written
  `data/synthetic_v8/worked_examples.jsonl` at run time, so the fixture was
  reconstructed from lane-02 (the source Lane 4 used).
- **Runner:** `docs/hardcore/oracle/run_oracle.py` (re-runnable);
  raw output: `docs/hardcore/oracle/oracle_results.json`
- **Method:** gold issues + flat facts fed through
  `tests/recall_eval.py::predict_sections_from_stage1` — the scoring harness's own
  conversion (enum `M/F/U` → `male/female/unknown`; `negated_issues` derived from
  `denied` issues) — into `src/laya_v7_graph.py::evaluate_stage2_v7`.
  Flat-fact derivation is exact: no example repeats a `fact_key`, so the bound→flat
  resolution rule cannot change any flat value. F6-E2's `restitution_asked` has
  polarity `quoted` in lane-02; the flat derivation carries the state (`supported`)
  only — polarity is not a flat-fact input to the runtime. That is a known
  limitation of this oracle, not a finding.
- **No accuracy is claimed here.** These are oracle-agreement counts (graph output
  vs Lane 2 labels), not model accuracy.

## 1. Headline — reproduction of Lane 4 §2.2

| Run | Exact | Mismatch |
|---|---|---|
| `custody_vocab="v3_bundled"` (harness default) | **11/19** | **8/19** |
| `custody_vocab="statutory_primary"` | **10/19** | **9/19** |
| `v3_bundled`, full 28-key facts with absent keys = `"unknown"` (harness shape) | **11/19** | **8/19** (same count, different F2-E2 shape — see §4) |
| `statutory_primary`, full 28-key facts | **10/19** | **9/19** |

**Reproduction: MATCHES Lane 4 exactly.** Same 11 exact, same 8 mismatches, same
extra sections on every mismatch, and in all 8 the graph OVER-emits (never
under-emits) under the listed-facts encoding. No forcing was applied.

Exact matches (11, `v3_bundled`): F1-E2, F2-E1, F3-E2, F3-E3, F4-E1, F5-E1, F5-E2,
F5-E3, F6-E1, F6-E2, F6-E3. (F5-E2 is exact only in the runtime-vs-label sense —
see the hma-27 tension in §5: the graph's own meaning text disputes it.)

## 2. Full table — `v3_bundled` (harness default)

| Example | Lane 2 expects | Graph emits | Extra | Missing | Verdict |
|---|---|---|---|---|---|
| F1-E1 (MAINT-0001) | `bnss-144` | `bnss-144`, `pwdva-20` | `pwdva-20` | — | MISMATCH |
| F1-E2 (MAINT-0002) | `hma-13b` | `hma-13b` | — | — | EXACT |
| F1-E3 (MAINT-0003) | `hma-24` | `bnss-144`, `hma-24`, `pwdva-20` | `bnss-144`, `pwdva-20` | — | MISMATCH |
| F2-E1 (CUST-0001) | `gwa-1890`, `hmga-1956-s6`, `welfare-principle` | same | — | — | EXACT |
| F2-E2 (CUST-0002) | `bnss-144` | `bnss-144`, `pwdva-20` | `pwdva-20` | — | MISMATCH |
| F2-E3 (CUST-0003) | `gwa-1890`, `welfare-principle` | `gwa-1890`, `hmga-1956-s6`, `welfare-principle` | `hmga-1956-s6` | — | MISMATCH |
| F3-E1 (DIV-0001) | `hma-13` | `hma-13`, `pwdva-18` | `pwdva-18` | — | MISMATCH |
| F3-E2 (DIV-0002) | `hma-24` | `hma-24` | — | — | EXACT |
| F3-E3 (DIV-0003) | `hma-25` | `hma-25` | — | — | EXACT |
| F4-E1 (RES-0001) | `pwdva-17`, `pwdva-18`, `pwdva-19` | same | — | — | EXACT |
| F4-E2 (RES-0002) | `pwdva-18`, `pwdva-20` | `bnss-144`, `pwdva-18`, `pwdva-20`, `pwdva-22` | `bnss-144`, `pwdva-22` | — | MISMATCH |
| F4-E3 (RES-0003) | `pwdva-17`, `pwdva-18` | `pwdva-17`, `pwdva-18`, `pwdva-19` | `pwdva-19` | — | MISMATCH |
| F5-E1 (STR-0001) | `bns-316` | `bns-316` | — | — | EXACT |
| F5-E2 (STR-0002) | `hma-27` | `hma-27` | — | — | EXACT † |
| F5-E3 (STR-0003) | `bns-316` | `bns-316` | — | — | EXACT |
| F6-E1 (RES2-0001) | `hma-9` | `hma-9` | — | — | EXACT |
| F6-E2 (RES2-0002) | `hma-9` | `hma-9` | — | — | EXACT |
| F6-E3 (RES2-0003) | `hma-9` | `hma-9` | — | — | EXACT |
| F7-E3 (ADP-0003) | `gwa-1890`, `welfare-principle` | `gwa-1890`, `hmga-1956-s6`, `welfare-principle` | `hmga-1956-s6` | — | MISMATCH |

† F5-E2: exact against the runtime only; the graph's own `hma-27` meaning text
disputes the label — see §5.

## 3. Per-mismatch entries (classification + evidence)

Nothing below was silently relabelled. Each mismatch is filed as a question for
the user / legal reviewer under PG-2 (branch (a) change-graph vs branch (b)
change-labels is NOT a lane decision).

### M1 — F1-E1: extra `pwdva-20` — GRAPH-GAP CANDIDATE

- **Triggering input:** `maintenance: requested`, `money_fact: supported`,
  no violence stated anywhere, no PWDVA s.12 application in the facts.
- **Runtime evidence:** disposition reason `pwdva_s20_monetary_relief`
  (`src/laya_v7_graph.py` maintenance slice: once `bnss-144` is kept for a
  female claimant on `money_fact`, `pwdva-20` is added as eligible unless the
  claimant is male / role is `child` / the monetary-basis block fires). There is
  no domestic-violence signal in the gate.
- **Graph-meaning evidence (against the runtime):** the `pwdva-20` record's own
  `meaning.applies_when` says it applies "where the aggrieved person … has
  incurred expenses or suffered losses **as a result of domestic violence**",
  on an application under s.12. Neither condition holds in F1-E1.
- **Label evidence:** Lane 2's `section_context` for F1-E1 carries `pwdva-20` as
  an explicit considered-and-rejected entry ("No violence is stated in this
  scenario").
- **Question:** gate `pwdva-20` on a domestic-violence / s.12-application signal
  (branch a), or accept `pwdva-20` alongside `bnss-144` for any maintenance ask
  and relabel the minimal pair (branch b)? The label matches the graph's own
  meaning text; the runtime does not.

### M2 — F1-E3: extra `bnss-144`, `pwdva-20` — GRAPH-GAP CANDIDATE

- **Triggering input:** `maintenance: requested`, `proceeding_pending_hma:
  supported`, `interim_asked: supported`, `money_fact: supported`.
- **Runtime evidence:** `hma-24` kept (`pending_hma_interim`), AND `bnss-144`
  (`subsistence_maintenance_bnss144`) AND `pwdva-20` (`pwdva_s20_monetary_relief`).
  The maintenance slice never treats a pending-HMA interim route as exclusive
  of the standalone routes.
- **Label evidence:** Lane 2 teaches "interim maintenance inside a pending
  divorce case → `hma-24` only".
- **Note for the reviewer (two-sided):** `bnss-144` is a genuine parallel remedy
  in law — a wife can seek BNSS s.144 maintenance while a divorce case is
  pending. So the label's exclusivity is a teaching simplification, not a
  statutory exclusion; the reviewer may instead rule the label too narrow
  (branch b) rather than the graph too broad. The `pwdva-20` extra is the same
  gap as M1 (no DV signal).
- **Question:** should a pending-HMA interim ask suppress the standalone
  `bnss-144`/`pwdva-20` routes, or should the label accept all three?

### M3 — F2-E2: extra `pwdva-20` (encoding-sensitive) — GRAPH-GAP CANDIDATE

- **Triggering input:** `maintenance: requested`, `custody: denied`,
  `money_fact: supported`, `child_maintenance_only: supported`,
  `custody_claim: denied`.
- **Runtime evidence (listed-facts encoding):** `bnss-144`
  (`subsistence_maintenance_bnss144`) + `pwdva-20` (`pwdva_s20_monetary_relief`)
  — same cause as M1.
- **Encoding sensitivity (new finding, §4):** under the harness's own full-28
  encoding (absent keys = `"unknown"`), the graph emits **nothing** for F2-E2:
  `bnss-144` is gated out as `adult_able_child_ineligible`, because
  `minor_child_verified = proved_true(facts, "minor_child", default=True)` is
  True when the key is absent but False when it is explicitly `"unknown"`.
  Either way the graph disagrees with the label — but the *direction* of the
  disagreement depends on the fact encoding. The `pwdva-20` gap is the same as
  M1 in both encodings.
- **Question:** same as M1 for `pwdva-20`; plus a coordinator decision on which
  fact encoding the corpus oracle uses (absent vs explicit `"unknown"`), since
  it changes this example's outcome.

### M4 — F2-E3: extra `hmga-1956-s6` — GRAPH-GAP CANDIDATE

- **Triggering input:** `custody: requested`, `custody_claim: supported`,
  `minor_child: supported`, claimant is the maternal **grandmother**
  (`claimant_role: other`), child aged 7.
- **Runtime evidence:** `hmga-1956-s6` kept with reason
  `v3_bundled_custody_companion` — the `v3_bundled` vocab adds it for any Hindu
  minor custody, with no claimant-role distinction.
- **Graph-meaning evidence (for the label):** the `hmga-1956-s6` record's own
  meaning is about the **natural guardian** (father, then mother; mother for a
  child below five). A grandmother claimant is not a natural guardian under
  s.6, and the child here is 7, so neither the role nor the under-five limb
  supports the emission.
- **Label evidence:** Lane 2 deliberately excludes `hmga-1956-s6` for the
  grandmother claimant ("the claimant is a grandmother, not a parent, so the
  HMGA s.6 natural-guardian entry does not apply").
- **Question:** make the custody vocab distinguish third-party claimants
  (grandmother/uncle) from parents (branch a), or relabel third-party custody
  to include `hmga-1956-s6` (branch b)?

### M5 — F3-E1: extra `pwdva-18` — GRAPH-GAP CANDIDATE

- **Triggering input:** `divorce: requested`, `violence: requested`,
  `violence: supported`, `mutual_consent: denied`. No protection order asked.
- **Runtime evidence:** `pwdva-18` kept with reason
  `protection_order_independent_pwdva18` — stated violence alone fires it.
- **Graph-meaning evidence (against the runtime):** the `pwdva-18` record's own
  meaning requires an application under s.12 before the Magistrate *and* the
  Magistrate prima facie satisfied that domestic violence has taken place or is
  likely. Neither an application nor a protection ask is in the example.
- **Label evidence:** Lane 2's teaching point is exactly "violence is stated,
  no protection asked" → `hma-13` only.
- **Question:** gate `pwdva-18` on a protection ask / s.12 application
  (branch a), or accept `pwdva-18` whenever violence is stated and relabel
  (branch b)?

### M6 — F4-E2: extra `bnss-144`, `pwdva-22` — GRAPH-GAP CANDIDATE

- **Triggering input:** `violence: supported`, `dv_injury_comp_asked:
  supported`, `money_fact: supported` (₹5,000 hospital cost).
- **Runtime evidence:** `bnss-144` (`subsistence_maintenance_bnss144`) —
  the ₹5,000 hospital cost, carried on the generic `money_fact` key, is read as
  subsistence maintenance; `pwdva-22` (`dv_injury_compensation_pwdva22`) fires
  alongside `pwdva-20` (`pwdva_s20_monetary_relief`) with no distinguishing
  condition between them in the runtime.
- **Label evidence:** Lane 2 teaches `pwdva-20` here as *compensation for
  injury* (medical costs), not monthly maintenance, and withholds both
  `bnss-144` and `pwdva-22`.
- **Question:** (i) does `money_fact` need to distinguish subsistence money
  from injury costs (a dedicated fact key — the same class of gap as the
  missing succession key)? (ii) what, if anything, distinguishes `pwdva-22`
  from `pwdva-20` for injury compensation — is the label's s.20-only call
  right, or should both fire?

### M7 — F4-E3: extra `pwdva-19` — LABEL-ERROR CANDIDATE

- **Triggering input:** `residence: requested`, `coercive_eviction_or_lockout:
  supported` (actor: the **mother-in-law**, P3 — not the husband),
  `residence_claim: supported`.
- **Runtime evidence:** `pwdva-19` kept with reason `residence_order_pwdva19`
  — the runtime emits it on `residence_claim` + lockout regardless of actor.
- **Graph-meaning evidence (for the runtime, against the label):** the
  `pwdva-19` record's own meaning contains **no actor condition** — it is "an
  enforcement mechanism for the s.17 right to reside", restraining "the
  respondent" from dispossessing the aggrieved person. A PWDVA respondent is
  not limited to the spouse, and the s.19 proviso the label might be leaning on
  only bars a *removal* order against a person who is a woman — not a
  dispossession restraint. On the graph's own text, the runtime and the meaning
  agree with each other here and the label is the outlier.
- **Label evidence:** Lane 2 withholds s.19 "where the lockout is by the
  mother-in-law", on the ground that s.19 is the enforcing order. No statutory
  citation for the actor distinction is given in the example.
- **Question:** is there a legal basis for withholding s.19 when the
  dispossessor is the mother-in-law? If yes, it must be stated (and the graph
  gated on actor); if no, the label should accept `pwdva-19` (branch b).
  This is the one mismatch where the evidence currently favours the graph.

### M8 — F7-E3: extra `hmga-1956-s6` — GRAPH-GAP CANDIDATE

- Same cause and evidence as M4, with an **uncle** claimant (`claimant_role:
  other`, child aged 6, mother alive but unable to care for the child).
- Runtime reason again `v3_bundled_custody_companion`; the label excludes
  `hmga-1956-s6` because the claimant is not a parent. The `hmga-1956-s6`
  meaning (natural guardian: father, then mother) does not cover an uncle.
- **Question:** same as M4.

### Mismatch class counts

| Class | Count | Examples |
|---|---|---|
| Graph-gap candidate | 7 | F1-E1, F1-E3, F2-E2, F2-E3, F3-E1, F4-E2, F7-E3 |
| Label-error candidate | 1 | F4-E3 |
| **Total mismatches** | **8** | |

## 4. `statutory_primary` comparison (same fixture, same method)

| Example | Expected | `v3_bundled` | `statutory_primary` |
|---|---|---|---|
| F1-E1 | `bnss-144` | + `pwdva-20` | + `pwdva-20` (unchanged) |
| F1-E3 | `hma-24` | + `bnss-144`, `pwdva-20` | + `bnss-144`, `pwdva-20` (unchanged) |
| F2-E1 | `gwa-1890`, `hmga-1956-s6`, `welfare-principle` | EXACT | **`gwa-1890` only** — loses `hmga-1956-s6` AND `welfare-principle` from `kept_ids` (they move to `applied_principles` / companions only) |
| F2-E2 | `bnss-144` | + `pwdva-20` | + `pwdva-20` (unchanged) |
| F2-E3 | `gwa-1890`, `welfare-principle` | + `hmga-1956-s6` | **`gwa-1890` only** — extra gone, but `welfare-principle` now missing from `kept_ids` |
| F3-E1 | `hma-13` | + `pwdva-18` | + `pwdva-18` (unchanged) |
| F4-E2 | `pwdva-18`, `pwdva-20` | + `bnss-144`, `pwdva-22` | unchanged |
| F4-E3 | `pwdva-17`, `pwdva-18` | + `pwdva-19` | unchanged |
| F7-E3 | `gwa-1890`, `welfare-principle` | + `hmga-1956-s6` | **`gwa-1890` only** — extra gone, but `welfare-principle` now missing |
| All other 10 examples | — | EXACT | EXACT (unchanged) |

**Result: `statutory_primary` gives 10/19, worse than `v3_bundled`'s 11/19.**
Switching vocab fixes *neither* F2-E3 nor F7-E3 in `kept_ids` terms — it removes
the extra `hmga-1956-s6` but also drops `welfare-principle` out of `kept_ids`
(the `statutory_primary` docstring says it "keeps only `gwa-1890`/`hma-26` in
kept_ids while recording companions in applied_principles"). And it *breaks*
F2-E1, the one custody example that currently passes, by the same mechanism.
So the custody-vocab contradiction is NOT resolved by flipping the harness
default: under `statutory_primary` the labels would need `welfare-principle`
(and `hmga-1956-s6` for F2-E1) removed from `expected_sections` too — i.e. the
labels would have to change to a "primary-only" convention, which is a branch
(b) decision with wider consequences than the two third-party examples. The
scoring harnesses hardcode `v3_bundled` (`tests/integrated_backtest.py` at four
call sites; `tests/recall_eval.py:146` `CUSTODY_VOCAB_DEFAULT = "v3_bundled"`).

## 5. F5-E2 / hma-27 tension — NEEDS A HUMAN LEGAL CALL (not an oracle exact)

F5-E2 counts as EXACT (runtime emits `hma-27`, label expects `hma-27`), but the
runtime and the label **both** disagree with the graph's own meaning text:

- **Scenario:** flat bought jointly during the marriage, both names on the
  papers, both paid; divorce case pending; wife wants her share decided with
  the divorce.
- **Graph `hma-27` meaning:** `applies_when` — "property presented **at or
  about the time of marriage** which belongs **jointly** to both husband and
  wife"; conditions include "the property was presented at or about the time
  of the marriage" and "the property belongs jointly to both husband and
  wife". `exceptions` state explicitly: **"s.27 does not cover property
  acquired after marriage or property belonging solely to one spouse"** and
  "BIGGEST MEANING GAP … the section text covers only property belonging
  JOINTLY to both spouses."
- **The tension:** the flat was bought *during* the marriage (acquired after
  marriage), so on the meaning text s.27 does not cover it — yet the runtime
  emits `hma-27` (it checks pending proceeding + joint-property claim only, no
  acquisition-time check) and the label expects it.
- **Also note:** Lane 1 keyword 8 and Lane 2's F5-E1/F5-E2 meanings repeat the
  drift ("property owned jointly or by one spouse") against the joint-only text
  (Lane 4 D1-2).
- **Question for the human legal reviewer:** does HMA s.27 cover jointly-owned
  property acquired *after* marriage (the flat), or only property presented at
  or about the time of marriage? The answer decides whether F5-E2's label
  stands, whether the runtime needs an acquisition-time gate, and whether the
  `hma-27` meaning text itself needs correction. Do NOT treat F5-E2's oracle
  "exact" as settling this — it is exact only because two possibly-wrong sides
  agree.

## 6. SMA ss.36–38 runtime probe (PG-2 / Lane 4 D1-5)

**Question:** can SMA maintenance be emitted by the runtime
(`evaluate_stage2_v7` → `kept_ids`)?

**Answer: NO — not in `kept_ids`.** The predicates exist and evaluate
correctly, but they live only in `v72.staged_dispositions`, which is
deliberately excluded from `kept_ids`. The graph JSON records say "STAGED, not
wired to kept_ids", and the runtime confirms it. (No `sma-36/37/38` branch
exists in `evaluate_stage2_v7`'s kept-ids path; the only SMA section the
runtime can keep is `sma-23`, via the judicial-separation disposition when
`judicial_separation_act == "sma"`.)

Probe inputs and outputs (full decision dicts read directly; probe script in
`run_oracle.py`):

| Probe | Input (facts) | `kept_ids` | `v72.staged_dispositions` for sma-36/37/38 |
|---|---|---|---|
| P-SMA-36 | SMA wife, registered marriage (`governing_act: "sma"`, `marriage_registered_under_sma`), SMA Ch V/VI proceeding pending, wife no independent income, interim maintenance + `money_fact` asked | `bnss-144`, `pwdva-20` (the HMA-agnostic routes — the probe is **not** routed to SMA at all in `kept_ids`) | `sma-36`: **eligible** (`wife_no_independent_income_in_sma_proceeding`); `sma-37`: conditional (`no_sma_decree_for_permanent_alimony`, missing `sma_decree_passed`); `sma-38`: inapplicable (`custody_not_asked`) |
| P-SMA-37 | SMA wife, registered marriage, SMA decree passed, permanent alimony / lump sum asked | `bnss-144`, `pwdva-20` | `sma-37`: **eligible** (`sma_decree_for_permanent_alimony`); `sma-36`: conditional (`no_sma_chapter_v_vi_proceeding`); `sma-38`: inapplicable |
| P-SMA-38 | SMA marriage, SMA proceeding pending, custody of minor child asked | `gwa-1890`, `hmga-1956-s6`, `welfare-principle` | `sma-38`: **eligible** (`minor_child_in_sma_proceeding`); `sma-36`/`sma-37`: inapplicable (`maintenance_not_asked`) |
| P-SMA-36-NOREGIME (control) | Same maintenance facts as P-SMA-36 but **no** `governing_act` / SMA facts | `bnss-144`, `pwdva-20` | all three: `needs_fact` (`governing_act_unknown`, missing `governing_act`) |

**Implications filed (not decided):**

1. The staged predicates are *correctly gated* — they return `eligible` exactly
   on the right fact patterns and `needs_fact` when the regime is unknown.
   The wiring gap is the only thing standing between them and `kept_ids`.
2. Wiring them is NOT free: the P-SMA-36 probe shows the same facts currently
   keep `bnss-144` + `pwdva-20`. If `sma-36` were wired without suppressing
   the generic routes, an SMA wife would get three maintenance sections; if the
   generic routes were suppressed for SMA-regime cases, the HMA-agnostic
   fallback changes. That is a PG-2 branch decision, not a probe result.
3. The plan must no longer assert either "cannot be emitted" or "can be
   emitted" without qualification. Precise statement: **SMA ss.36–38 cannot be
   emitted in `kept_ids` by the current runtime; their predicates evaluate to
   `eligible` on the right facts and are reported in
   `v72.staged_dispositions` only.**
4. Source anchors: `src/laya_v72_sma_hma.py` (`sma_36_alimony_pendente_lite`,
   `sma_37_permanent_alimony`, `sma_38_custody` — each docstringed "STAGED, not
   yet wired to kept_ids"); `src/laya_v7_graph.py:1119` (`_v72 =
   evaluate_v72_routes(...)`) and the return dict's `v72.staged_dispositions`
   (kept_ids built only from `kept_stat`); `tests/test_v72_integration.py:60-64`
   asserts `sma-36/37/38` are in staged keys and NOT in `kept_ids`.

## 7. Supplementary probe — F8-E1 (provisional, NOT in the 19)

Lane 4 §2.2 ran this as an extra probe; reproduced here for completeness.
F8-E1 (succession: widow, husband died intestate, house + bank money;
`money_fact: supported` reused for estate money; `procedure: requested`):

- Graph emits (`v3_bundled`): **`bnss-144`, `pwdva-20`** (reasons:
  `subsistence_maintenance_bnss144`, `pwdva_s20_monetary_relief`).
- Expected: provisional (†, pending Lane 1) — no scored comparison is made.
- Supports Lane 2's own warning: succession needs dedicated fact keys. Until a
  `succession_share`-type key exists, the graph misroutes F8-shaped records as
  maintenance. Filed as evidence, not as a mismatch.

## 8. Corpus oracle — NOT RUN

No `data/synthetic_v8/corpus_*.jsonl` files exist at run time
(`data/synthetic_v8/` does not exist; Lanes F/G have not written corpus files
yet; `docs/hardcore/` does not exist yet either). A glob for
`data/synthetic_v8/corpus_*.jsonl` returned zero files, so the corpus oracle
was **NOT RUN**. It must be re-run by the coordinator (or a later Lane H pass)
once Lanes F/G land files, using the same runner (`run_oracle.py` — corpus
function currently reports NOT RUN; the sampling/oracle code for corpus records
will need the v8 record shape from Lane A + the bound→flat derivation from
Lane B, neither of which exists yet).

Note (added after the run, other lanes landing in parallel): by the end of
this lane's run, `data/synthetic_v8/` contained only Lane A/B artefacts —
`schema_v8.json`, `build_samples.py`, and four single-record samples
(`samples/sample_en.json`, `sample_kn.json`, `sample_kn_roman.json`,
`sample_oos_en.json`). These are **not** `corpus_*.jsonl` files and carry no
`issues` head (only bound `facts[]` + `expected_sections`), so they cannot be
oracle-run without inventing issue labels — which this lane will not do. The
corpus verdict therefore remains NOT RUN.

## 9. Encoding-sensitivity note (new finding — needs a coordinator decision)

`proved_true(facts, key, default)` returns the `default` **only when the key is
absent** (`src/laya_v7_schema.py:113`); an explicit `"unknown"` string returns
False. The runtime uses `default=True` for `minor_child`
(`minor_child_verified = proved_true(facts, "minor_child", default=True)`).
Consequence, measured: F2-E2 under the listed-facts encoding (absent keys
omitted, as Lane 4 ran it) gives `bnss-144` + `pwdva-20` (over-emit); under the
harness's full-28 encoding (absent keys = `"unknown"`, as `recall_eval.py`
builds records) it gives **empty** `kept_ids` — `bnss-144` gated out as
`adult_able_child_ineligible`. Headline counts are unaffected (11/19 either
way), but the F2-E2 mismatch *shape* flips. The corpus oracle (Lane 2 §5.2
step 6 / Lane 3 G0) must state which encoding it uses, or its result will not
be comparable to this table. Recommended: the harness encoding (full 28 keys,
explicit `"unknown"`), since that is what scores the run — but that is the
coordinator's call, and it changes F2-E2's filed shape.

## 10. Files delivered (all under `docs/hardcore/oracle/`)

- `oracle_fixture_19.jsonl` — the 19-example fixture (reconstructed from lane-02).
- `run_oracle.py` — the reproduction + SMA-probe + F8-E1-probe runner.
- `oracle_results.json` — machine-readable full results (per-example kept sets,
  reason codes, gated-out notes, both vocabs, both fact encodings, SMA probes).
- `oracle_table.md` — this file.
- Status: `docs/hardcore_swarm_state/lane-H.md`.

## 11. What Lane H needs from other lanes / the coordinator

1. **Coordinator (PG-2):** branch (a)/(b) decisions per mismatch cluster
   (M1–M8 above) + the F5-E2/hma-27 legal call + the custody-vocab decision
   (note §4: flipping the default to `statutory_primary` does not fix F2-E3 /
   F7-E3 and breaks F2-E1 — the decision is about the `expected_sections`
   convention, not just the flag).
2. **Coordinator:** which fact encoding the corpus oracle uses (absent vs
   explicit `"unknown"`, §9) — it changes F2-E2's shape.
3. **Lanes F/G:** corpus files (`data/synthetic_v8/corpus_*.jsonl`) so the
   corpus oracle can run (currently NOT RUN).
4. **Lanes A/B:** the v8 record shape + bound→flat derivation, so the corpus
   oracle can consume v8 records (the derivation rule in lane-02 §1.3 does not
   exist in code yet — Lane 4 §3.1).
5. **Lane 1 / legal reviewer:** the hma-27 meaning correction (joint-only) and
   the F5-E2 legal call; the F4-E3 actor-basis question if the label is to
   stand.

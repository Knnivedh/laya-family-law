# Lane 01 — FACT-KEYS (graph-10x swarm)

Status: **done (registry + known-keys registration + tests)**. Branch `graph-10x`.
Nothing here is human-legal-reviewed; no key is release-eligible on this
registry alone.

## Deliverables

| File | What |
|---|---|
| `docs/graph10x_fact_key_registry.json` | 179 keys: key, meaning, fires_when, statutory_basis, verification, source (+ verification_note / values where applicable) |
| `src/laya_schema_v71.py` | `KNOWN_FACT_KEYS` extended 40 → 199 (159 new keys registered) |
| `tests/test_graph10x_fact_keys.py` | 10 tests — all passing |
| `docs/graph10x_swarm_state/lane-01-fact-keys.md` | This file |

## Keys defined: 179

- **62 verified / 117 unverified.** "Verified" means the cited provision's
  existence + subject was confirmed by reading Act text in this session
  (2026-11-28) or by a prior v7.2 lane's India Code read. "Unverified"
  means the operative text was not re-read — each such entry carries a
  `verification_note` with the reason. Nothing was presented as verified
  that was not actually read.
- Coverage: every key the v7.2 Stage 2 modules consume (175 keys, extracted
  mechanically from `proved_true`/`is_denied`/`fact_value`/`_subject`/
  `_as_enum` call sites in `src/laya_v72_*.py`, plus the harm map,
  `facts.get("existing_orders")`, and the typed dates-evidence fields) is
  in the registry — zero missing. Plus the 40-key Lane 05 list and the
  25+ key Lane 06 list from the brief, and 4 registry-only keys that are
  in the lane lists / pre-existing Stage 1 keys (`adopter_eligible_hama`,
  `home_study_done`, `maintenance_asked`, `restitution_asked`).
- All 11 task-named keys are defined: `governing_act_confirmed`,
  `governing_regime`, `hmga_applicable`, `existing_orders`,
  `shared_household_former`, `pwdva_application_pending`, `harm_physical`,
  `harm_sexual`, `harm_verbal_emotional`, `harm_economic`, `minor_child`,
  `child_age_band`.

## Verification actually done in this session

- **PWDVA 2005** — s.2(a)/(b)/(c)/(d)/(f)/(q), s.3(a) four abuse
  categories, s.17, s.18 read verbatim (concordant PRS / WHO / Wikisource
  copies). Direct India Code PDF fetch **timed out** — re-check against
  the India Code copy before release. Keys verified on this basis:
  harm_* (4), violence, domestic_relationship(+former),
  aggrieved_person_identified, shared_household_* (s.2(s) not re-read,
  noted), domestic_violence_prima_facie, threat_of_harm, third_party_report,
  temporary_custody_asked, urgent_safety_risk, child_safety_risk,
  minor_child, claimant_sex.
- **HMA 1955** — arrangement of sections + ss.13/13A/24/25 text read
  (concordant copies). Verified: divorce_asked, mutual_consent (titles),
  alternate_relief_requested (s.13A verbatim), marriage_less_than_one_year
  (s.14 title), custody_claim, minor_child. HMA s.10 (judicial separation)
  text was **not** re-read — those keys are unverified.
- **SMA 1954** — arrangement of sections read. Verified (titles):
  marriage_registered_under_sma, marriage_registered_chapter_iii.
  Operative text of ss.4/22/23/24/25/27/27A/29/31/36/37 not re-read —
  those keys are unverified.
- **GWA 1890 / HMGA 1956** — ss.7/9/12/17 (GWA) and ss.6/13 (HMGA)
  confirmed via two concordant secondary sources. Direct India Code GWA
  PDF fetch **timed out** (not retried) — re-check before release.
  Verified: guardianship_*, gwa_application_pending,
  interim_protection_needed, welfare_assessment, natural_guardian_claim,
  child_age_band.
- **HAMA 1956** — ss.20-22 operative text + s.19(2) bars + s.21 nine
  categories read from India Code by **v7.2 Lane 05** (cited as source).
  Verified: father_in_law_coparcenary_means, remarried,
  child/aged-parent/unmarried-daughter maintenance_asked,
  claimant_unable_to_maintain_self, respondent_is_parent, deceased_hindu,
  hama_dependant_category, estate_inherited_by_heirs,
  dependant_no_share_in_estate. ss.18/19(1) operative text not re-read —
  unverified.
- **MWPSC Act 2007** — ss.4/5/9/12 confirmed via two concordant secondary
  sources (Lane 05's India Code fetch had timed out). Verified:
  mwpsc_* (6), respondent_has_sufficient_means, bnss_144_claim_parallel,
  senior_citizens_election. No quantum figure is asserted anywhere in the
  registry (the s.9 cap question stays with Lane 05's caution).
- **BNSS 2023** — s.144 (maintenance) and s.531 (proceedings savings)
  confirmed via secondary source. Verified: money_fact, claimant_role,
  filing_date, pending_at_commencement, issuing_statute, issuing_forum,
  legacy_order_procedure_verified, existing_order_statute_bnss144,
  new_route_section. **BNS s.358 text not re-read** — `existing_orders`
  and `alleged_conduct_date` are unverified for that reason.
- **JJ Act 2015** — Ch. VIII arrangement (ss.56-61) + s.58 home-study
  text read. Verified: child_legally_free (title), home_study_done.
- **Unverified in full** (operative text not re-read anywhere): DMMA s.2,
  MWPRDA ss.3-4, MWPMA ss.3-4, Divorce Act ss.10/18/19/22, Parsi
  ss.30/32/34, FMA s.18, HSA ss.8-15, ISA 1925, PCMA ss.2/3/12, RBD
  ss.13/15 (state procedures also unvalidated), FCA ss.3/7/8, HMA s.10,
  HMA s.5/s.12 conditions, SMA ss.4/22-31 operative text, PWDVA
  ss.12/19/20/22/23/26/27, HAMA ss.2/18/19(1), HMGA s.3, HAMA s.2.
  These are the bulk of the 117 unverified entries; each names its reason.

## Tests

`python3 -m unittest tests.test_graph10x_fact_keys` → **10 tests OK**.
Checks: no duplicate keys; every key has meaning + fires_when + basis +
source; verification is exactly verified|unverified and every unverified
entry carries a reason; every registry key is in `KNOWN_FACT_KEYS`;
every key the v7.2 modules consume is in the registry; enum `values`
match the consuming code's domains (13 enums checked); all 11
task-named keys present.

## Still missing / blocked

- **No extractor emission yet.** Registration in `KNOWN_FACT_KEYS` only
  makes the keys recognised; Stage 1 (`laya_v7_extractor.py`) does not
  emit any of the 159 new keys yet. That is extractor work (Lane 02 /
  coordinator), not this lane.
- **117/179 keys unverified.** Needs India Code / Gazette reads — the
  India Code PDF fetch timed out in this session, and the PWDVA/HMA/SMA/
  HMGA/MWPSC/JJ confirmations above rest on concordant non-India-Code
  copies. A human legal review pass is still required before release for
  every key (verified ones included).
- **HMA s.10 / SMA s.23 operative text** not re-read — the judicial
  separation keys (`judicial_separation_only`,
  `judicial_separation_requested`, `separation_grounds_stated`,
  `judicial_separation_act`) stay unverified until then.
- **BNS s.358** text not re-read — the dates-lane savings keys that turn
  on it (`existing_orders`, `alleged_conduct_date`) stay unverified.
- **State RBD procedures** unvalidated (Lane 06 open item) — the RBD keys
  stay unverified.
- `negated_issues` (read by `laya_v72_sma_hma.py`) is an internal Stage 2
  input, not a Stage 1 fact key — deliberately excluded from the registry.

## Full unit suite

`python3 -m unittest discover -s tests -p "test_*.py"` → **492 tests, 2 failures**
(baseline 462 OK at 32f4ffa; this lane adds 10 tests, all passing; the other
20 extra tests are other lanes' in-flight work). The 2 failures are NOT
this lane's: `test_laya_chat.IntegratedAuditTests.test_pre_july_2024_savings_and_rbd_subroute_metadata`
(BNSS s.531 vs BNS s.358 savings note) and
`test_v72_integration.V72IntegrationTests.test_prose_gate_sma_divorce_recorded_never_kept`
(`sma-27` in kept_ids). Both fail identically with this lane's
`laya_schema_v71.py` change stashed (verified by stash test), and neither
test references `KNOWN_FACT_KEYS` — they come from other lanes'
uncommitted edits to `src/laya_chat_api.py`, `src/laya_prose_v2.py`,
`src/laya_v72_dates.py`, `src/laya_v72_safety.py`. Re-run once near the end
per the brief: same 2 failures on the second run.

## Remote head check

`git ls-remote https://github.com/Knnivedh/laya-family-law HEAD` → 91769ce (unchanged from lane start).

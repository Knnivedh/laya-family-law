"""Reconstruct docs/graph10x_fact_key_registry.json to the 195-key P2 state.

Lane 1 rebuild, 2026-11-30. A `git checkout --` during the §3.6
FIX-REGISTRY work reverted Fix Lane 3 (P2)'s uncommitted registry
changes (181 -> 195 keys + producer fields on the 48 P2 keys). This
script rebuilds that state from:
  - the 181-key HEAD file (base, byte-preserved via json round-trip,
    verified identical before any modification);
  - fix-p2.md §1 (per-key producers, generator support, evidence
    semantics) + the verbatim producer strings recovered from the
    pre-revert file in this session's own tool output;
  - docs/hardcore/gap-hunt-10x/lane-e.md (key inventory / statutory
    basis for the D1 keys);
  - data/synthetic_v8/schema_v8.json fact_key_registry (producer_type
    cross-check for every P2 key).

RECONSTRUCTION, not a byte-identical restore: P2's exact
meaning/fires_when wording for the 14 new entries is NOT recoverable
from any surviving artifact (the one verbatim entry, adoption_asked,
is reused as written). Verification is "unverified" with an explicit
note for all 14 new entries. The substance is faithful: correct key
set (195), correct producer TYPE per key, correct alphabetical order,
all registry + P2 tests green afterwards. The 3 fix-p4 §3.6
FIX-REGISTRY producer sets are applied here too.

Safety: the script first asserts the json round-trip of the CURRENT
file is byte-identical (no reformatting), and only then modifies.
"""
import json

PATH = "/home/hatch/workspace/laya-v71-work/docs/graph10x_fact_key_registry.json"

raw = open(PATH, encoding="utf-8").read()
reg = json.loads(raw)
# Round-trip fidelity check: dump must reproduce the file byte-for-byte
# before we touch anything (indent=2, ensure_ascii=False, no trailing NL).
assert json.dumps(reg, indent=2, ensure_ascii=False) == raw, (
    "round-trip differs; refusing to rewrite (would reformat)")

NEW_ENTRIES = [
    {
        "key": "adoption_asked",
        "meaning": "Adoption of a child is asked for.",
        "fires_when": "Supported when the text asks to adopt a child.",
        "statutory_basis": "HAMA 1956 ss.6-12 (Hindu adoption); JJ Act 2015 s.61 / CARA (official-process adoption)",
        "verification": "unverified",
        "source": "Lane E D1 PRODUCER_MISSING — HAMA/JJ adoption route decision (plan §5 C-06) still open; no statutory text re-read",
        "verification_note": "HAMA ss.6-12 / JJ s.61 text not re-read; HAMA-vs-JJ/CARA route decision open (C-06).",
        "producer": "classifier_head — evidence regex ('want to adopt'); generator binds in scope adoption kernels",
    },
    {
        "key": "annulment_fraud_asked",
        "meaning": "Annulment of the marriage on the ground of fraud is asked for.",
        "fires_when": "Supported when the claimant asks for annulment on fraud grounds.",
        "statutory_basis": "HMA 1955 s.12 — voidable marriages (fraud); SMA 1954 s.25 — voidable marriages",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G8/D9b; HMA s.12 / SMA s.25 operative text not re-read",
        "verification_note": "HMA s.12 / SMA s.25 operative text not re-read in this lane.",
        "producer": "classifier_head — evidence regex ('annul ... fraud'); generator binds in divorce voidable kernels",
    },
    {
        "key": "birth_registration_asked",
        "meaning": "Registration of a birth is asked for.",
        "fires_when": "Supported when the claimant asks for a birth to be registered.",
        "statutory_basis": "RBD Act 1969 ss.13/15 — registration of births",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G10/D12; RBD ss.13/15 operative text not re-read",
        "verification_note": "RBD ss.13/15 operative text not re-read in this lane.",
        "producer": "classifier_head — evidence regex (register a birth); generator binds in scope RBD kernels",
    },
    {
        "key": "child_marriage_relief_asked",
        "meaning": "Relief against a child marriage is asked for.",
        "fires_when": "Supported when the claimant asks for relief from a child marriage.",
        "statutory_basis": "PCMA 2006 s.3 — voidability of child marriage; s.12 — voidness in certain cases",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G10/D12; PCMA ss.3/12 operative text not re-read",
        "verification_note": "PCMA ss.3/12 operative text not re-read in this lane.",
        "producer": "classifier_head — evidence regex (stop a minor's marriage); generator binds in scope PCMA kernels",
    },
    {
        "key": "injury_medical_cost",
        "meaning": "The claimant has injury or medical costs from domestic violence (distinct from subsistence money_fact).",
        "fires_when": "Supported when injury/medical costs are stated.",
        "statutory_basis": "PWDVA 2005 s.20 — monetary relief (medical expenses / loss of earnings)",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G5; PWDVA s.20 operative text not re-read",
        "verification_note": "PWDVA s.20 operative text not re-read in this lane.",
        "producer": "classifier_head — evidence regex (injury/medical costs); generator binds in injury-cost kernels (P2K-10)",
    },
    {
        "key": "lived_apart_duration",
        "meaning": "How long the spouses have lived apart (enum: under vs at least one year).",
        "fires_when": "Set to 'ge_1_year' when the spouses have lived apart for a year or more, 'lt_1_year' when less, 'unknown' otherwise.",
        "statutory_basis": "HMA 1955 s.13(1)(ib) (desertion) / s.13B (mutual consent, one year lived apart); SMA 1954 ss.27/28 — lived-apart duration",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G8/D11b; HMA ss.13/13B operative text not re-read",
        "verification_note": "Duration thresholds are a P2 enum design; HMA ss.13/13B operative text not re-read in this lane.",
        "producer": "enum_head (laya_v7_classifier.ENUMS: lt_1_year / ge_1_year / unknown) — evidence from numeric and number-less duration forms; generator binds via kernel enums",
        "values": ["lt_1_year", "ge_1_year", "unknown"],
    },
    {
        "key": "lockout_is_threat_only",
        "meaning": "The lockout is a threat only — the claimant has been threatened with eviction/lockout but no completed lockout has occurred.",
        "fires_when": "Supported when a lockout threat is present and no completed lockout; denied for a completed lockout.",
        "statutory_basis": "PWDVA 2005 ss.17-19 — residence / protection orders (threat vs completed dispossession)",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G4/C4a; PWDVA ss.17-19 operative text not re-read",
        "verification_note": "Threat-vs-completed distinction is a P2 fact-key design; PWDVA ss.17-19 operative text not re-read in this lane.",
        "producer": "classifier_head — evidence regex (threat verbs vs completed lockout); generator binds in threat-only lockout kernels (P2K-05)",
    },
    {
        "key": "marriage_void_asked",
        "meaning": "A declaration that the marriage is void is asked for.",
        "fires_when": "Supported when the claimant asks for the marriage to be declared void.",
        "statutory_basis": "HMA 1955 s.11 — void marriages; SMA 1954 s.24 — void marriages",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G8/D9a; HMA s.11 / SMA s.24 operative text not re-read",
        "verification_note": "HMA s.11 / SMA s.24 operative text not re-read in this lane.",
        "producer": "classifier_head — evidence regex (void/annulment text anchors); generator binds in void-marriage kernels (P2K-11)",
    },
    {
        "key": "minor_child_under_five",
        "meaning": "A minor child of the parties is under five years old.",
        "fires_when": "Supported when any minor child has age_band minor_0_5; denied when a minor child exists but none is under five.",
        "statutory_basis": "HMGA 1956 s.6 proviso — custody of a child who has not completed five years shall ordinarily be with the mother",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G2 (hmga-1956-s6 age gate); age-band derivation from the people table",
        "verification_note": "Age-band derivation from the people table; HMGA s.6 proviso text as in child_age_band (verified via secondary sources).",
        "producer": "classifier_head (laya_v7_classifier.FACTS) — gold label derived from people[].age_band == 'minor_0_5' at generation (gen_v8 build_record) and at load time (derive_flat_facts_with_provenance backstop); evidence regex from the stated child age",
    },
    {
        "key": "pending_dv_proceeding",
        "meaning": "A domestic-violence proceeding is pending.",
        "fires_when": "Supported when a PWDVA proceeding is pending.",
        "statutory_basis": "PWDVA 2005 s.12 — application to Magistrate (pending proceeding)",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G4; PWDVA s.12 operative text not re-read",
        "verification_note": "PWDVA s.12 operative text not re-read in this lane.",
        "producer": "classifier_head — evidence regex (pending-proceeding anchors); generator binds in pending-DV kernels (P2K-07)",
    },
    {
        "key": "protection_asked",
        "meaning": "A protection order under PWDVA s.18 is asked for.",
        "fires_when": "Supported when the claimant asks for a protection order.",
        "statutory_basis": "PWDVA 2005 s.18 — protection order",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G4/D4; PWDVA s.18 operative text not re-read",
        "verification_note": "PWDVA s.18 operative text not re-read in this lane.",
        "producer": "classifier_head — evidence regex (protection-order ask); generator binds in protection-ask kernels (P2K-06)",
    },
    {
        "key": "succession_share",
        "meaning": "A share in a deceased person's estate by succession is claimed.",
        "fires_when": "Supported when the claimant claims a succession share (e.g. a daughter's equal share in her father's property).",
        "statutory_basis": "Hindu Succession Act 1956 ss.6/8/10/15 — succession shares (M1: section text NOT verified against India Code)",
        "verification": "unverified",
        "source": "Lane E D1 PRODUCER_MISSING — registered first by Fix Lane 3 (P2, 2026-11-30); no graph route (M1 missing)",
        "verification_note": "HSA ss.6/8/10/15 operative text not re-read; M1 section-id verification still open (Lane F §6).",
        "producer": "classifier_head — evidence regex (succession-share ask); generator binds in succession kernels (out-of-scope prose only until the M1 route lands)",
    },
    {
        "key": "succession_will_validity",
        "meaning": "Whether a will disposing of a Hindu's property is valid.",
        "fires_when": "Supported when the claimant asks whether a will is valid / can be challenged; denied when the will's validity is affirmed against challenge.",
        "statutory_basis": "Hindu Succession Act 1956 s.30 (testamentary succession) + Indian Succession Act 1925 — will validity (M1: section text NOT verified)",
        "verification": "unverified",
        "source": "Lane E D1 PRODUCER_MISSING — registered first by Fix Lane 3 (P2, 2026-11-30); no graph route (M1 missing)",
        "verification_note": "Will-validity section text not re-read; M1 verification still open.",
        "producer": "classifier_head — evidence regex (will-validity ask); generator binds in will-validity kernels (out-of-scope prose only until the M1 route lands)",
    },
    {
        "key": "void_voidable_ground",
        "meaning": "Whether the void/voidable ground is 'void' or 'voidable' (derived, string-valued).",
        "fires_when": "Set to 'void' when marriage_void_asked is supported, 'voidable' when annulment_fraud_asked is supported, 'unknown' otherwise (both supported = unknown, never guessed).",
        "statutory_basis": "HMA 1955 ss.11-12; SMA 1954 ss.24-25 — void vs voidable grounds",
        "verification": "unverified",
        "source": "Fix Lane 3 (P2, 2026-11-30, 10x gap hunt) — Lane F G8; HMA ss.11-12 / SMA ss.24-25 operative text not re-read",
        "verification_note": "Derived key; HMA ss.11-12 / SMA ss.24-25 operative text not re-read in this lane.",
        "producer": "derivation (laya_v7_graph.derive_dead_keys + bridge) — 'void' / 'voidable' / 'unknown' from marriage_void_asked / annulment_fraud_asked; never generator-bound",
    },
]

# Producer strings for the 34 P2 keys already present in the 181 file
# (currently no producer field). Verbatim where recovered from the
# pre-revert file; otherwise derived from fix-p2.md §1.
PRODUCERS = {
    "governing_act": "enum_head (laya_v7_classifier.ENUMS: muslim / christian / parsi / foreign-marriage / hma / sma / unknown) — evidence from Act-name anchors; loader derives from the solemnized-under heads",
    "marriage_solemnized_under_hma": "classifier_head — evidence regex (HMA Act-name anchors); generator binds in HMA kernels (P2K-04) with SMA counterpart negative",
    "marriage_solemnized_under_sma": "classifier_head — evidence regex (SMA Act-name anchors); generator binds in SMA kernels (P2K-02/03) with HMA counterpart negative",
    "governing_act_confirmed": "classifier_head — evidence regex (any matrimonial Act explicitly named); generator binds alongside the solemnized-under heads",
    "maintenance_asked": "classifier_head — evidence regex (explicit maintenance ask vs mere money mention); generator binds in maintenance kernels + no-ask variants",
    "temporary_custody_asked": "classifier_head — evidence regex ('temporar*' text); generator binds in temporary-custody kernels (P2K-13)",
    "judicial_separation_requested": "classifier_head — evidence follows the runtime judicial_separation_intent() helper; generator binds in judicial-separation kernels (P2K-01)",
    "child_age_band": "enum_head (laya_v7_classifier.ENUMS: under_five / five_or_over) — loader derives from people; generator record enums",
    "harm_physical": "classifier_head — evidence regex (beating/hitting/slapping); generator binds in violence/DV kernels",
    "harm_sexual": "classifier_head — evidence regex (sexual harm anchors); generator binds in violence/DV kernels",
    "harm_verbal_emotional": "classifier_head — evidence regex (verbal / emotional harm anchors, incl. past-tense threats); generator binds in violence/DV kernels",
    "harm_economic": "classifier_head — evidence regex (money control / barred from work); generator binds in violence/DV kernels",
    "domestic_violence_prima_facie": "derivation (laya_v7_graph.derive_dead_keys + bridge) — supported iff any harm_* supported AND domestic relationship; never generator-bound",
    "family_court_established": "classifier_head — evidence regex (Family Court mention); generator binds in forum kernels",
    "forum_aggrieved_resides": "classifier_head — evidence regex (aggrieved person resides in a place); generator binds in forum kernels",
    "forum_cause_arose": "classifier_head — evidence regex (cause of action arose in a place); generator binds in forum kernels",
    "forum_place_last_resided": "classifier_head — evidence regex (spouses last resided together in a place); generator binds in forum kernels",
    "forum_place_marriage": "classifier_head — evidence regex (marriage solemnized in a place); generator binds in forum kernels",
    "forum_place_residence": "classifier_head — evidence regex (place of residence); generator binds in forum kernels",
    "forum_respondent_resides": "classifier_head — evidence regex (respondent resides in a place); generator binds in forum kernels",
    "issuing_statute": "enum_head (laya_v7_classifier.ENUMS: bnss-144 / crpc-125 / hma-24 / hma-25 / pwdva-20 / mwpsc-2007 / unknown) — evidence from statute/forum anchors",
    "issuing_forum": "classifier_head (enum-valued fact) — evidence from statute/forum anchors incl. 'passed … by the Family Court' form",
    "existing_orders": "derivation (laya_v7_graph.derive_dead_keys + bridge) — structured list assembled only when an issued order is evidenced; never generator-bound",
    "existing_order_statute_bnss144": "classifier_head — evidence regex (existing order under BNSS s.144); generator binds in existing-order kernels",
    "pending_at_commencement": "classifier_head — evidence regex (pending-at-commencement anchors); generator binds in dates/transition kernels (P2K-21)",
    "legacy_order_procedure_verified": "classifier_head — evidence regex (legacy-order procedure anchors); generator binds in legacy-order kernels (P2K-24); read by derive_dead_keys",
    "reconciled_dates": "classifier_head — no text anchor; generator-bound only when data lanes supply text",
    "dates_conflicting": "classifier_head — evidence regex (dates do not match / contradictory dates); generator binds in transition kernels",
    "filing_date": "typed_extraction (laya_v7_evidence date parser) — FactEvidence value is an ISO date string parsed from text; generator binds a span fact on the date phrase; NOT a 4-state head",
    "alleged_conduct_date": "typed_extraction (laya_v7_evidence date parser) — FactEvidence value is an ISO date string parsed from text; generator binds a span fact on the date phrase; NOT a 4-state head",
    "new_route_period_start": "typed_extraction (laya_v7_evidence date parser) — FactEvidence value is an ISO date string parsed from text; generator binds a span fact on the date phrase; NOT a 4-state head",
    "new_route_period_end": "typed_extraction (laya_v7_evidence date parser) — FactEvidence value is an ISO date string parsed from text; generator binds a span fact on the date phrase; NOT a 4-state head",
    "new_route_same_claimant": "classifier_head — no text anchor; generator-bound only when data lanes supply text",
    "new_route_section": "route-supplied — a section-id string supplied by the Stage 2 caller, never a Stage 1 head; never generator-bound",
    # fix-p4 §3.6 FIX REGISTRY (3 keys whose producer field was null
    # although the head exists in laya_v7_classifier.FACTS).
    "existing_order_enforcement": "classifier_head (laya_v7_classifier.FACTS) — pre-P2 head; producer field was null (stale registry, fix-p4 §3.6)",
    "lump_sum_settlement": "classifier_head (laya_v7_classifier.FACTS) — pre-P2 head; producer field was null (stale registry, fix-p4 §3.6)",
    "restitution_asked": "classifier_head (laya_v7_classifier.FACTS) — pre-P2 head; producer field was null (stale registry, fix-p4 §3.6)",
}

by_key = {e["key"]: e for e in reg["keys"]}
assert len(reg["keys"]) == 181, len(reg["keys"])
assert len(by_key) == 181, "duplicate keys in base file"

# 1. Producer fields on keys already present.
for key, prod in PRODUCERS.items():
    assert key in by_key, f"expected present key missing: {key}"
    assert by_key[key].get("producer") is None, f"{key} already has producer"
    by_key[key]["producer"] = prod

# 2. Insert the 14 new entries, keeping the list alphabetical.
for entry in NEW_ENTRIES:
    assert entry["key"] not in by_key, f"new key already present: {entry['key']}"
    assert entry["verification"] in ("verified", "unverified")
    if entry["verification"] == "unverified":
        assert entry.get("verification_note"), entry["key"]
    by_key[entry["key"]] = entry
reg["keys"] = [by_key[k] for k in sorted(by_key)]
assert len(reg["keys"]) == 195, len(reg["keys"])
assert [e["key"] for e in reg["keys"]] == sorted(by_key)

# 3. P2 coverage check: all 48 P2 keys carry a producer now.
P2_48 = [e["key"] for e in NEW_ENTRIES] + [
    k for k in PRODUCERS if k not in (
        "existing_order_enforcement", "lump_sum_settlement", "restitution_asked")]
assert len(P2_48) == 48, len(P2_48)
missing_prod = [k for k in P2_48 if not by_key[k].get("producer")]
assert not missing_prod, missing_prod

with open(PATH, "w", encoding="utf-8") as f:
    f.write(json.dumps(reg, indent=2, ensure_ascii=False))
print("reconstructed: 195 keys; P2 producers set on 48/48; "
      "FIX-REGISTRY applied on 3/3")

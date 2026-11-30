#!/usr/bin/env python3
"""Lane G — deterministic v8 generator for Kannada (kn) + Kanglish (kn_roman).

Laya hardcore fine-tune swarm, 2026-11-29. Working copy
~/workspace/laya-v71-work, branch graph-10x.

WHAT THIS IS
------------
A deterministic, template-free-of-sealed-text generator: every record is
built from an inline scenario bundle (fact bundle + section context fixed
BEFORE any prose exists, per lane-02 §2), rendered independently per
language from the same bundle — never by translating an English record and
never by mechanical transliteration of English templates. Kanglish
sentences are written fresh as organic Roman-script Kannada + English
code-mixing (the register real speakers use), not transliterated English.

SCOPE NOTES (read before judging the counts)
--------------------------------------------
* Lane D's generator prompt (docs/hardcore/prompts/generator_v8.1.md) and
  scenario bundles (data/synthetic_v8/scenario_bundles/) did NOT exist when
  this lane ran (bundles dir is empty; no gen_v8_en.py either), so bundles
  are built inline here from the Lane 1 keywords, same bundle shape as the
  Lane 2 worked examples. If Lane D lands bundles later, this script can be
  pointed at them — see load_external_bundles().
* Lane A (schema_v8.json) is the canonical record shape and is followed
  EXACTLY: only the 14 top-level keys the schema allows
  (additionalProperties is false), only the 28 registered fact keys, only
  the 36 registered keyword_ids, polarity positive|negative|uncertain,
  expected_sections == applies:true section ids, at most one applies:false
  entry. No Lane-2-§1.8-only fields (scenario/issues/enums/spans/meta) are
  emitted — cluster is encoded in id / scenario ids and in the manifests.
* Span offsets are computed mechanically with question_text.find() AFTER
  the text is composed — never hand-written. Every positive/negative fact
  carries the full sentence unit that evidences it as its span.
* No dual-verifier round-trip was run in this lane (no verifier models are
  available to a deterministic lane); verifier fields are NOT faked —
  provenance carries generator_version only. Lane E ingest + dual
  verification is the gate that must still pass before training.
* Diversity is combinatorial (sentence-alternative rotation + slot
  variation), NOT LLM diversification. The trigram-overlap audit in the
  validator reports the measured numbers honestly, including the known
  limitation that slot-only variants of one scenario family share wording.
  LLM diversification (Lane D/E pipeline) is still required before the
  corpus can claim Phase C diversity.

Usage:
    python3 scripts/gen_v8_kn.py [--out DIR] [--validate-only]
Writes:
    data/synthetic_v8/corpus_kn.jsonl
    data/synthetic_v8/corpus_kn_roman.jsonl
    data/synthetic_v8/corpus_kn_manifest.json
    data/synthetic_v8/corpus_kn_roman_manifest.json
"""
from __future__ import annotations

import itertools
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OUT_DIR = HERE / "data" / "synthetic_v8"
SCHEMA_PATH = OUT_DIR / "schema_v8.json"

GENERATOR_VERSION = "laneG-deterministic-v8.1"
CREATED = "2026-11-29"

# ---------------------------------------------------------------------------
# Targets (task brief): KN ~35% of ~4,800 = 1,680; Kanglish ~30% = 1,440.
# Cluster targets are the brief's numbers, nudged so each language sums
# exactly to its target (all within +-15% of the brief's per-cluster n).
# ---------------------------------------------------------------------------
CLUSTER_ORDER = [
    "residence_lockout",
    "joint_property_stridhan",
    "custody_welfare",
    "divorce_stage",
    "maintenance_enforcement",
    "multi_issue",
    "scope_negation_role",
]
TARGETS_KN = {
    "residence_lockout": 390,
    "joint_property_stridhan": 318,
    "custody_welfare": 318,
    "divorce_stage": 248,
    "maintenance_enforcement": 160,
    "multi_issue": 141,
    "scope_negation_role": 105,
}
TARGETS_RO = {
    "residence_lockout": 335,
    "joint_property_stridhan": 273,
    "custody_welfare": 273,
    "divorce_stage": 212,
    "maintenance_enforcement": 137,
    "multi_issue": 120,
    "scope_negation_role": 90,
}
FAM_CODE = {
    "residence_lockout": "RES",
    "joint_property_stridhan": "STR",
    "custody_welfare": "CUST",
    "divorce_stage": "DIV",
    "maintenance_enforcement": "MAINT",
    "multi_issue": "MULTI",
    "scope_negation_role": "SCOPE",
}
# Record-id numbering: id pattern is ^LAYA8-[A-Z]+-[0-9]{4}$ (Lane A).
# KN uses 0001-4999, Kanglish 5001-9999 so ids never collide across files.
# Lane F1 (2026-11-29): KN residence_lockout (RES) ids are offset +4000
# (RES-4001..4390) — EN already uses RES-0001..0390, so un-offset KN RES
# ids duplicated EN ids in merged.jsonl (390 duplicates, Lane J C4).
# The schema pattern forbids a language-namespaced id (e.g. LAYA8-RES-KN-0001),
# so the disjoint numeric range inside the same family code is the fix.
ID_BASE = {"kn": 0, "kn_roman": 5000}
ID_FAM_OFFSET = {"kn": {"RES": 4000}}

ISSUES_11 = ["maintenance", "custody", "residence", "divorce", "stridhan",
             "joint_property", "violence", "dv_compensation", "restitution",
             "birth_certificate", "procedure"]

# ---------------------------------------------------------------------------
# Section table — (keyword_id, act, act_short, section, meaning,
# conditions, graph_status). Meanings/conditions are carried from Lane 1 /
# Lane 2 worked examples (graph-10x statutory meanings), never invented.
# ---------------------------------------------------------------------------
# (keyword_id, act, act_short, section, meaning, conditions, graph_status)
SECTIONS = {
    "bnss-144": ("maintenance_monthly",
                 "Bharatiya Nagarik Suraksha Sanhita, 2023", "BNSS", "144",
                 "A wife, child or parent who cannot support themselves can ask a Magistrate to order monthly maintenance from the person legally bound to maintain them.",
                 ["claimant cannot maintain themselves",
                  "respondent has sufficient means",
                  "respondent neglected or refused to maintain"],
                 "verified"),
    "bnss-144-3": ("maintenance_enforcement",
                   "Bharatiya Nagarik Suraksha Sanhita, 2023", "BNSS", "144(3)",
                   "If a person ordered to pay maintenance does not pay without good reason, the Magistrate can recover the unpaid amount and punish the defaulter for each month's unpaid allowance.",
                   ["a maintenance order already exists",
                    "the payer failed to pay without sufficient cause"],
                   "present_unreviewed"),
    "bnss-146": ("maintenance_enforcement",
                 "Bharatiya Nagarik Suraksha Sanhita, 2023", "BNSS", "146",
                 "If circumstances change, the maintenance amount can be increased, reduced or cancelled by the Magistrate.",
                 ["a maintenance order already exists",
                  "circumstances of payer or recipient have changed"],
                 "present_unreviewed"),
    "pwdva-20": ("dv_compensation",
                 "Protection of Women from Domestic Violence Act, 2005", "PWDVA", "20",
                 "A woman facing domestic violence can ask the court for money to cover her living expenses and losses caused by the violence, including medical costs.",
                 ["applicant is an aggrieved woman under the Act",
                  "monetary loss was caused by the violence"],
                 "verified"),
    "pwdva-22": ("dv_compensation",
                 "Protection of Women from Domestic Violence Act, 2005", "PWDVA", "22",
                 "The Magistrate can order compensation for injuries caused by domestic violence, including mental torture and emotional distress.",
                 ["injuries were caused by acts of domestic violence"],
                 "verified"),
    "hma-24": ("maintenance_interim",
               "Hindu Marriage Act, 1955", "HMA", "24",
               "While a case under the Hindu Marriage Act is going on, a spouse who cannot support themselves can ask the court for monthly money and case expenses until the case ends.",
               ["a proceeding under the Act is pending",
                "claimant cannot support themselves during the case"],
               "verified"),
    "hma-25": ("maintenance_permanent",
               "Hindu Marriage Act, 1955", "HMA", "25",
               "After a divorce or separation order, the court can order one spouse to pay the other monthly support or a one-time lump sum for their livelihood.",
               ["a decree has been passed",
                "the asking spouse needs support after the decree"],
               "verified"),
    "hma-26": ("custody_proceedings",
               "Hindu Marriage Act, 1955", "HMA", "26",
               "In a case under the Hindu Marriage Act, the court can decide who the minor children live with and who pays for their maintenance and education.",
               ["a proceeding under the Act is pending",
                "the child is a minor"],
               "present_unreviewed"),
    "gwa-1890": ("custody_welfare",
                 "Guardians and Wards Act, 1890", "GWA", "1890",
                 "The court can decide who should be the guardian of a minor child, and it decides based on what is best for the child's welfare.",
                 ["child is a minor",
                  "guardianship/custody is in dispute"],
                 "present_unreviewed"),
    "hmga-1956-s6": ("custody_welfare",
                     "Hindu Minority and Guardianship Act, 1956", "HMGA", "6",
                     "For a Hindu minor child, the father is generally the natural guardian, but the mother is the guardian for a child below five years, and the child's welfare is the top consideration.",
                     ["child is a Hindu minor",
                      "child is below five years (mother as guardian)"],
                     "present_unreviewed"),
    "welfare-principle": ("custody_welfare",
                          "—", "—", "welfare principle",
                          "In any decision about a child, the child's welfare — safety, stability, schooling and emotional wellbeing — comes first, above either parent's claim.",
                          ["a decision affecting a minor child is being made"],
                          "present_unreviewed"),
    "hma-27": ("joint_property_division",
               "Hindu Marriage Act, 1955", "HMA", "27",
               "In a divorce or related case under the Act, the court can order how property owned jointly by both spouses should be divided or returned.",
               ["a proceeding under the Act is pending",
                "the property is jointly owned or belongs to one spouse"],
               "verified"),
    "bns-316": ("stridhan_return",
                "Bharatiya Nyaya Sanhita, 2023", "BNS", "316",
                "If someone is entrusted with another person's property and dishonestly keeps it, sells it, or refuses to return it when asked, that is criminal breach of trust.",
                ["property was entrusted to someone",
                 "the holder sold/kept it or refuses to return it after being asked"],
                "verified"),
    "pwdva-17": ("residence_lockout",
                 "Protection of Women from Domestic Violence Act, 2005", "PWDVA", "17",
                 "A woman in a domestic relationship has the right to live in the shared household, and she cannot be thrown out of it except by a court order.",
                 ["woman is in a domestic relationship",
                  "the house is a shared household"],
                 "verified"),
    "pwdva-18": ("dv_protection",
                 "Protection of Women from Domestic Violence Act, 2005", "PWDVA", "18",
                 "The court can order that the woman must not be thrown out of the shared household and can pass orders to protect her right to live there.",
                 ["woman faces domestic violence or dispossession"],
                 "verified"),
    "pwdva-19": ("residence_lockout",
                 "Protection of Women from Domestic Violence Act, 2005", "PWDVA", "19",
                 "The court can order the respondent to provide a residence for the woman, including restraining him from dispossessing her or entering her part of the house.",
                 ["residence relief is needed"],
                 "verified"),
    "hma-13": ("divorce_contested",
               "Hindu Marriage Act, 1955", "HMA", "13",
               "Either spouse can ask the court to end the marriage on specific grounds, such as cruelty, even if the other spouse does not agree.",
               ["a valid ground exists (here, cruelty)",
                "the asking spouse wants the marriage ended"],
               "present_no_verification_recorded"),
    "hma-13b": ("divorce_mutual_consent",
                "Hindu Marriage Act, 1955", "HMA", "13B",
                "A husband and wife who both agree can jointly ask for divorce by mutual consent.",
               ["both spouses consent",
                "living apart for the required period"],
               "present_no_verification_recorded"),
    "hma-9": ("restitution_conjugal",
              "Hindu Marriage Act, 1955", "HMA", "9",
              "Where one spouse has left the other without good reason, the court can order the spouse who left to return and live together again.",
              ["respondent withdrew from the society of the petitioner",
               "the withdrawal is without reasonable excuse"],
              "present_unreviewed"),
    "hma-10": ("judicial_separation",
               "Hindu Marriage Act, 1955", "HMA", "10",
               "A court can order spouses to live apart without ending the marriage; neither party can remarry while the separation order stands.",
               ["an HMA marriage exists",
                "at least one s.13 ground is made out"],
               "present_unreviewed"),
    "rbd-1969-s13": ("birth_registration",
                     "Registration of Births and Deaths Act, 1969", "RBD", "13",
                     "A birth registered late needs a late fee, the Registrar's written permission, or a Magistrate's order depending on how long the delay is.",
                     ["the birth was not registered in time"],
                     "present_unreviewed"),
    "hama-19": ("hama_maintenance",
                "Hindu Adoptions and Maintenance Act, 1956", "HAMA", "19",
                "A widowed daughter-in-law who cannot maintain herself can claim maintenance from her father-in-law.",
                ["husband is dead",
                 "claimant cannot maintain herself from her own means"],
                "present_unreviewed"),
    "hama-20": ("hama_maintenance",
                "Hindu Adoptions and Maintenance Act, 1956", "HAMA", "20",
                "A Hindu must maintain their minor children and their aged or infirm parents.",
                ["child is a minor, or parent is aged or infirm and unable to maintain themselves"],
                "present_unreviewed"),
    "mwpsc-4": ("senior_citizen_maintenance",
                "Maintenance and Welfare of Parents and Senior Citizens Act, 2007", "MWPSC", "4",
                "A senior citizen who cannot maintain themselves can claim a monthly allowance from their children through the Tribunal.",
                ["claimant is a senior citizen unable to maintain themselves",
                 "claim against one or more children"],
                "present_unreviewed"),
}

# ---------------------------------------------------------------------------
# Slot rendering (spoken Kannada / Kanglish words for slot values).
# ---------------------------------------------------------------------------
CHILD_AGE_KN = {3: "ಮೂರು", 4: "ನಾಲ್ಕು", 5: "ಐದು", 6: "ಆರು", 7: "ಏಳು", 8: "ಎಂಟು",
                10: "ಹತ್ತು", 13: "ಹದಿಮೂರು", 14: "ಹದಿನಾಲ್ಕು", 15: "ಹದಿನೈದು", 16: "ಹದಿನಾರು"}
CHILD_AGE_RO = {3: "mooru", 4: "nalku", 5: "aidu", 6: "aaru", 7: "eelu", 8: "entu",
                10: "hattu", 13: "hadimooru", 14: "hadinalku", 15: "hadinaidu", 16: "hadinaru"}
DUR_M_KN = {2: "ಎರಡು ತಿಂಗಳು", 3: "ಮೂರು ತಿಂಗಳು", 4: "ನಾಲ್ಕು ತಿಂಗಳು",
            6: "ಆರು ತಿಂಗಳು"}
DUR_M_RO = {2: "eradu tingalu", 3: "mooru tingalu", 4: "nalku tingalu",
            6: "aaru tingalu"}
DUR_Y_KN = {1: "ಒಂದು ವರ್ಷ", 2: "ಎರಡು ವರ್ಷ", 3: "ಮೂರು ವರ್ಷ", 4: "ನಾಲ್ಕು ವರ್ಷ"}
DUR_Y_RO = {1: "ondu varsha", 2: "eradu varsha", 3: "mooru varsha", 4: "nalku varsha"}
GOLD_KN = {3: "ಮೂರು ಲಕ್ಷ", 5: "ಐದು ಲಕ್ಷ", 8: "ಎಂಟು ಲಕ್ಷ", 10: "ಹತ್ತು ಲಕ್ಷ"}
GOLD_RO = {3: "mooru lakh", 5: "aidu lakh", 8: "entu lakh", 10: "hattu lakh"}
CITY_KN = {0: "ಬೆಂಗಳೂರು", 1: "ಮೈಸೂರು", 2: "ಹುಬ್ಬಳ್ಳಿ"}
CITY_RO = {0: "Bengaluru", 1: "Mysuru", 2: "Hubballi"}


def age_band(age: int) -> str:
    if age <= 5:
        return "minor_0_5"
    if age <= 12:
        return "minor_6_12"
    if age <= 17:
        return "minor_13_17"
    return "adult"


def render_slots(slotset: dict, lang: str, child_sex: str = "female") -> dict:
    """Slot values -> language-specific words for str.format()."""
    kn = lang == "kn"
    out = {}
    out["child"] = ("ಮಗಳು" if child_sex == "female" else "ಮಗ") if kn else \
        ("magalu" if child_sex == "female" else "maganu")
    out["child_obl"] = ("ಮಗಳ" if child_sex == "female" else "ಮಗನ") if kn else \
        ("magala" if child_sex == "female" else "magana")
    if "child_age" in slotset:
        a = slotset["child_age"]
        out["child_age"] = (CHILD_AGE_KN if kn else CHILD_AGE_RO)[a]
        out["child_age_num"] = str(a)
    if "duration_m" in slotset:
        out["duration_m"] = (DUR_M_KN if kn else DUR_M_RO)[slotset["duration_m"]]
    if "duration_y" in slotset:
        out["duration_y"] = (DUR_Y_KN if kn else DUR_Y_RO)[slotset["duration_y"]]
    if "amount" in slotset:
        v = slotset["amount"]
        out["amount"] = f"{v} ರೂಪಾಯಿ" if kn else f"{v} rupayi"
        out["amount_num"] = v
    if "gold" in slotset:
        out["gold"] = (GOLD_KN if kn else GOLD_RO)[slotset["gold"]]
    if "city" in slotset:
        out["city"] = (CITY_KN if kn else CITY_RO)[slotset["city"]]
    return out


# ---------------------------------------------------------------------------
# Generic (cluster-shared) opener / question units — spoken register.
# No facts are evidenced by these units.
# ---------------------------------------------------------------------------
OPEN_KN = [
    "ನನಗೆ ಒಂದು ದೊಡ್ಡ ಸಮಸ್ಯೆ ಆಗಿದೆ, ಏನು ಮಾಡಬೇಕೆಂದು ತಿಳಿಯುತ್ತಿಲ್ಲ.",
    "ನನ್ನ ಮನೆಯಲ್ಲಿ ಒಂದು ತೊಂದರೆ ಆಗಿದೆ, ನನಗೆ ಸಹಾಯ ಬೇಕು.",
    "ನಾನು ತುಂಬಾ ಕಷ್ಟದಲ್ಲಿದ್ದೇನೆ, ದಯವಿಟ್ಟು ನನಗೆ ದಾರಿ ತೋರಿಸಿ.",
]
OPEN_RO = [
    "Nanage ondu dodda samasye agide, enu madabeku anta tiliyuttilla.",
    "Nanna maneyalli ondu tondare agide, nanage sahaya beku.",
    "Nanu tumba kashtadalliddene, dayavittu nanage daari torisi.",
]
OPEN_BEHALF_KN = [
    "ನನ್ನ ತಂಗಿಯ ಬಗ್ಗೆ ಒಂದು ಸಮಸ್ಯೆ ಇದೆ, ಅವಳ ಪರವಾಗಿ ಕೇಳುತ್ತಿದ್ದೇನೆ.",
    "ನನ್ನ ಅಕ್ಕನಿಗೆ ಒಂದು ತೊಂದರೆ ಆಗಿದೆ, ಅವಳಿಗಾಗಿ ನಾನು ಕೇಳುತ್ತಿದ್ದೇನೆ.",
    "ನನ್ನ ಮಗಳ ಬಗ್ಗೆ ಕೇಳಲು ಬಂದಿದ್ದೇನೆ, ಅವಳಿಗೆ ಸಹಾಯ ಬೇಕು.",
]
OPEN_BEHALF_RO = [
    "Nanna tangiya bagge ondu samasye ide, avala paravagi keluttiddene.",
    "Nanna akkanige ondu tondare agide, avaligagi nanu keluttiddene.",
    "Nanna magala bagge kelalu bandiddene, avalige sahaya beku.",
]
QUEST_KN = [
    "ನನಗೆ ಏನು ಮಾಡಬಹುದು? ದಯವಿಟ್ಟು ಹೇಳಿ.",
    "ನಾನು ಏನು ಮಾಡಬೇಕು? ಕೋರ್ಟ್‌ಗೆ ಹೋಗಬೇಕೇ?",
    "ಇದಕ್ಕೆ ಏನು ಪರಿಹಾರ ಇದೆ? ನನಗೆ ತಿಳಿಸಿ.",
]
QUEST_RO = [
    "Nanage enu madabahudu? Dayavittu heli.",
    "Nanu enu madabeku? Court ge hogabeka?",
    "Idakke enu parihara ide? Nanage tilisi.",
]
QUEST_BEHALF_KN = [
    "ಅವಳಿಗೆ ಏನು ಮಾಡಬಹುದು? ದಯವಿಟ್ಟು ಹೇಳಿ.",
    "ಅವಳು ಏನು ಮಾಡಬೇಕು? ಕೋರ್ಟ್‌ಗೆ ಹೋಗಬೇಕೇ?",
    "ಅವಳಿಗೆ ಏನು ಪರಿಹಾರ ಇದೆ? ನನಗೆ ತಿಳಿಸಿ.",
]
QUEST_BEHALF_RO = [
    "Avalige enu madabahudu? Dayavittu heli.",
    "Avalu enu madabeku? Court ge hogabeka?",
    "Avalige enu parihara ide? Nanage tilisi.",
]

UNIT_ORDER = ["opener", "core1", "core2", "core3", "distractor", "want",
              "question"]

# Ban list: substrings that must NEVER appear in question_text (act names,
# section numbers, legal jargon). Checked mechanically in validation.
BAN_SUBSTRINGS = [
    "section", "ಸೆಕ್ಷನ್", "BNSS", "HMA", "PWDVA", "BNS", "GWA", "HMGA",
    "ಕಾಯ್ದೆ", "stridhan", "streedhan", "ಸ್ಟ್ರೀಧನ", "shared household",
    "welfare principle", "restitution of conjugal", "Hindu Marriage Act",
    "Domestic Violence Act", "Guardians and Wards",
]

FACT_KEYS_28 = {
    "divorce_asked", "mutual_consent", "judicial_separation_only",
    "restitution_asked", "proceeding_pending_hma", "being_filed", "decree",
    "money_fact", "lump_sum_settlement", "existing_order_enforcement",
    "interim_asked", "custody_claim", "child_fact", "minor_child",
    "child_maintenance_only", "school_fees_fact", "child_safety_risk",
    "residence_claim", "coercive_eviction_or_lockout",
    "explicit_residence_order_only", "violence", "dv_injury_comp_asked",
    "stridhan_claim", "stridhan_sold_or_mortgaged", "demand_made",
    "joint_property_claim", "birth_cert_asked", "in_scope",
    # Fix Lane 3 (P2, 2026-11-30): the 36 new classifier heads (FACTS
    # order) + the 4 typed date keys. Same note as gen_v8_en.py: enum
    # heads go in the record `enums` map, derivations and
    # route-supplied new_route_section are never bound. New KN/Kanglish
    # archetypes for the text-anchored keys still need Kannada
    # authorship (filed in docs/hardcore/gap-hunt-10x/fix-p2.md) —
    # this change is the mechanical support only. Name kept for
    # compatibility; 68 keys now.
    "minor_child_under_five", "marriage_solemnized_under_hma",
    "marriage_solemnized_under_sma", "governing_act_confirmed",
    "lockout_is_threat_only", "protection_asked", "pending_dv_proceeding",
    "maintenance_asked", "injury_medical_cost", "marriage_void_asked",
    "annulment_fraud_asked", "temporary_custody_asked",
    "judicial_separation_requested", "harm_physical", "harm_sexual",
    "harm_verbal_emotional", "harm_economic", "adoption_asked",
    "child_marriage_relief_asked", "birth_registration_asked",
    "succession_share", "succession_will_validity",
    "family_court_established", "forum_aggrieved_resides",
    "forum_cause_arose", "forum_place_last_resided",
    "forum_place_marriage", "forum_place_residence",
    "forum_respondent_resides", "pending_at_commencement",
    "legacy_order_procedure_verified", "reconciled_dates",
    "dates_conflicting", "issuing_forum",
    "existing_order_statute_bnss144", "new_route_same_claimant",
    "filing_date", "alleged_conduct_date", "new_route_period_start",
    "new_route_period_end",
}
# Facts whose polarity is "uncertain" but which record a genuine conflict
# between two statements (counted separately in the manifest).
CONFLICT_NOTES = ("conflicting:",)


def load_external_bundles():
    """Lane D bundles, if they ever land. Returns [] when absent.

    At Lane G build time data/synthetic_v8/scenario_bundles/ is empty, so
    the inline ARCHETYPES below are the bundles. This hook exists so a
    future Lane D drop can be picked up without rewriting the driver.
    """
    d = OUT_DIR / "scenario_bundles"
    if not d.is_dir():
        return []
    return sorted(d.glob("*.json"))


# ---------------------------------------------------------------------------
# Archetype registry. One archetype = one scenario bundle.
#   aid / cluster / fam: identifiers (fam feeds the record id).
#   sections: [(section_id, ...)] applying entries (keyword comes from table).
#   rejected: (section_id,) single considered-and-rejected entry or None.
#   people: [{person_id, role, relation, sex, age_band, notes}] — age_band
#       may be "child_age" (resolved from the slotset) or a fixed band.
#   proceedings: [{proceeding_id, type, status, forum, parties, notes}].
#   facts: [{key, person, proc, pol, unit, note}] — pol in
#       positive|negative|uncertain; unit names the sentence unit whose
#       filled text is the evidence span (None only for uncertain facts).
#   units: {unit_name: {"kn": [alts], "ro": [alts]}}; opener/question
#       default to the generic units unless "behalf" is set.
#   slot_dims: [(dim, [values]), (dim, [values])] — product = slotsets
#       (families). 3 x 4 = 12 families x 3 variants = 36 records/arch.
#   want: {proceeding_id, summary, relief} for what_they_want.
#   in_scope: False only for out-of-scope archetypes (facts must be []).
#   pair: minimal-pair group id shared by exactly two archetypes.
# ---------------------------------------------------------------------------
ARCHETYPES = []


def A(aid, cluster, sections, people, facts, units, slot_dims, *,
      rejected=None, proceedings=None, want=None, in_scope=True, pair=None,
      behalf=False, child_sex="female"):
    ARCHETYPES.append({
        "aid": aid, "cluster": cluster, "fam": FAM_CODE[cluster],
        "sections": list(sections), "rejected": rejected,
        "people": people, "proceedings": proceedings or [],
        "facts": facts, "units": units, "slot_dims": slot_dims,
        "want": want or {"proceeding_id": None, "summary": "", "relief": ""},
        "in_scope": in_scope, "pair": pair, "behalf": behalf,
        "child_sex": child_sex,
    })


def P(pid, role, relation, sex, age_band, notes):
    return {"person_id": pid, "role": role, "relation": relation,
            "sex": sex, "age_band": age_band, "notes": notes}


def PR(pid, type_, status, forum, parties, notes):
    return {"proceeding_id": pid, "type": type_, "status": status,
            "forum": forum, "parties": parties, "notes": notes}


def F(key, person, proc, pol, unit, note):
    assert key in FACT_KEYS_28, key
    assert pol in ("positive", "negative", "uncertain"), pol
    return {"key": key, "person": person, "proc": proc, "pol": pol,
            "unit": unit, "note": note}

# ===========================================================================
# RESIDENCE cluster (11 archetypes)
# ===========================================================================
A("RES-01", "residence_lockout",
  sections=["pwdva-17", "pwdva-18", "pwdva-19"],
  rejected="pwdva-20",
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "locked out"),
          P("P2", "spouse", "husband", "male", "adult", "changed locks, refused entry"),
          P("P3", "child", "daughter", "female", "child_age", "school books inside the house")],
  facts=[F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "Lockout by P2 against P1."),
         F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1."),
         F("violence", "P2", None, "uncertain", None,
           "No violence stated — unknown, NOT denied.")],
  units={
    "core1": {"kn": [
        "{duration_m} ಹಿಂದೆ ನನ್ನ ಗಂಡ ನಾನು ಕೆಲಸಕ್ಕೆ ಹೋದಾಗ ಮನೆಯ ಬೀಗ ಬದಲಾಯಿಸಿಬಿಟ್ಟನು, ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾಳೆ.",
        "ನನ್ನ ಗಂಡ ಮನೆಯ ಬಾಗಿಲಿಗೆ ಹೊಸ ಬೀಗ ಹಾಕಿ, {duration_m}ದಿಂದ ನನ್ನನ್ನು ಒಳಗೆ ಬಿಡುತ್ತಿಲ್ಲ, ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾಳೆ.",
        "{duration_m} ಹಿಂದೆ ನನ್ನ ಗಂಡ ನನ್ನನ್ನೂ ನನ್ನ {child_age} ವರ್ಷದ {child}ಳನ್ನೂ ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿದನು."],
      "ro": [
        "{duration_m} hinde nanna ganda nanu kelasakke hodaga maneya beega badalayisibittanu, nanna {child_age} varshada {child} nanna joteyalle iddale.",
        "Nanna ganda maneya bagilige hosa beega haki, {duration_m}inda nannannu olage biduttilla, nanna {child_age} varshada {child} nanna joteyalle iddale.",
        "{duration_m} hinde nanna ganda nannannu nanna {child_age} varshada {child}lannu maneyinda horahakidanu."]},
    "core2": {"kn": [
        "ನನ್ನ ಬಟ್ಟೆ ಮತ್ತು ನನ್ನ {child_age} ವರ್ಷದ {child_obl} ಶಾಲಾ ಪುಸ್ತಕಗಳು ಮನೆಯೊಳಗೇ ಇವೆ.",
        "ನನ್ನ ಸಾಮಾನು ಎಲ್ಲಾ ಮನೆಯೊಳಗಿದೆ, ನಾನು ಅಂದಿನಿಂದ ನನ್ನ ತಂಗಿಯ ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ.",
        "ಮನೆಯೊಳಗೆ ನನ್ನ ವಸ್ತುಗಳಿವೆ, ನಾನು ನನ್ನ ತಂಗಿಯ ಮನೆಯಲ್ಲಿ ವಾಸವಾಗಿದ್ದೇನೆ."],
      "ro": [
        "Nanna batte mattu nanna {child_age} varshada {child_obl} shala pustakagalu maneyolage ive.",
        "Nanna samanu ella maneyolagide, nanu andininda nanna tangiya maneyalli iddene.",
        "Maneyolage nanna vastugalive, nanu nanna tangiya maneyalli vasavagiddene."]},
    "want": {"kn": [
        "ನಾನು ನನ್ನ ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಿ ಅಲ್ಲೇ ವಾಸವಾಗಿರಲು ಬಯಸುತ್ತೇನೆ.",
        "ನನ್ನ ಸ್ವಂತ ಮನೆಯಲ್ಲಿ ಮತ್ತೆ ಇರಲು ನನಗೆ ಅವಕಾಶ ಬೇಕು.",
        "ನಾನು ಮನೆಗೆ ಹಿಂದಿರುಗಿ ಅಲ್ಲೇ ಇರಬೇಕೆಂದು ಬಯಸುತ್ತೇನೆ."],
      "ro": [
        "Nanu nanna manege vapas hogi alle vasavagiralu bayasuttene.",
        "Nanna svanta maneyalli matte iralu nanage avakasha beku.",
        "Nanu manege hindirugi alle irabekendu bayasuttene."]},
    "distractor": {"kn": [
        "ಗಂಡ ಕೆಲವೊಮ್ಮೆ ವಿಚ್ಛೇದನದ ಬಗ್ಗೆ ಮಾತಾಡುತ್ತಾನೆ, ಆದರೆ ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ.",
        "ನಮ್ಮ ನಡುವೆ ಜಗಳ ಆಗುತ್ತಿರುತ್ತದೆ, ಆದರೆ ನಾನು ವಿಚ್ಛೇದನ ಕೇಳುತ್ತಿಲ್ಲ."],
      "ro": [
        "Ganda kelavomme vichhedanada bagge mataduttane, adare nanage divorce beda.",
        "Namma naduve jagala aguttiruttade, adare nanu divorce keluttilla."]},
  },
  slot_dims=[("duration_m", [2, 3, 4]), ("child_age", [3, 5, 8, 10])],
  want={"proceeding_id": None, "summary": "To return to and live in the shared house.",
        "relief": "return to shared house"},
  pair="P-RES-LOCK")

A("RES-02", "residence_lockout",
  sections=["pwdva-17", "pwdva-18", "pwdva-19"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "locked out and beaten"),
          P("P2", "spouse", "husband", "male", "adult", "beats wife, changed locks"),
          P("P3", "child", "daughter", "female", "child_age", "lives with mother")],
  facts=[F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "Lockout by P2 against P1."),
         F("violence", "P2", None, "positive", "core2",
           "Violence by P2 against P1, ongoing."),
         F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1.")],
  units={
    "core1": {"kn": [
        "{duration_m} ಹಿಂದೆ ನನ್ನ ಗಂಡ ನನ್ನನ್ನೂ ನನ್ನ {child_age} ವರ್ಷದ {child}ಳನ್ನೂ ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿ ಬೀಗ ಬದಲಾಯಿಸಿದನು.",
        "ನನ್ನ ಗಂಡ ಬಾಗಿಲು ಬೀಗ ಹಾಕಿ ನನ್ನನ್ನೂ ನನ್ನ {child_age} ವರ್ಷದ {child}ಳನ್ನೂ ಒಳಗೆ ಬಿಡಲಿಲ್ಲ, {duration_m} ಆಯಿತು.",
        "{duration_m} ಹಿಂದೆ ನನ್ನ ಗಂಡ ನನ್ನನ್ನೂ ನನ್ನ {child_age} ವರ್ಷದ {child}ಳನ್ನೂ ಮನೆಯಿಂದ ಹೊರಹಾಕಿದನು."],
      "ro": [
        "{duration_m} hinde nanna ganda nannannu nanna {child_age} varshada {child}lannu maneyinda horahaki beega badalayisidanu.",
        "Nanna ganda bagilu beega haki nannannu nanna {child_age} varshada {child}lannu olage bidalilla, {duration_m} ayitu.",
        "{duration_m} hinde nanna ganda nannannu nanna {child_age} varshada {child}lannu maneyinda horahakidanu."]},
    "core2": {"kn": [
        "ಅವನು ಕುಡಿದು ಬಂದು ಪ್ರತಿದಿನ ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಾನೆ, ನನಗೆ ತುಂಬಾ ಭಯವಾಗಿದೆ.",
        "ನನ್ನ ಗಂಡ ಪ್ರತಿದಿನ ಹೊಡೆಯುತ್ತಾನೆ, ಅದಕ್ಕೆ ನಾನು ಮನೆಗೆ ಹೋಗಲು ಹೆದರುತ್ತೇನೆ.",
        "ಗಂಡ ಕೋಪ ಬಂದಾಗಲೆಲ್ಲಾ ಹೊಡೆಯುತ್ತಾನೆ, ಮನೆಯಲ್ಲಿ ನನಗೆ ರಕ್ಷಣೆ ಇಲ್ಲ."],
      "ro": [
        "Avanu kudidu bandu pratidina nannannu hodeyuttane, nanage tumba bhayavagide.",
        "Nanna ganda pratidina hodeyuttane, adakke nanu manege hogalu hedaruttene.",
        "Ganda kopa bandagalella hodeyuttane, maneyalli nanage rakshane illa."]},
    "want": {"kn": [
        "ನಾನು ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಿ ಅಲ್ಲೇ ಸುರಕ್ಷಿತವಾಗಿ ಇರಲು ಬಯಸುತ್ತೇನೆ.",
        "ನನ್ನ ಮನೆಯಲ್ಲಿ ನಾನು ಭಯವಿಲ್ಲದೆ ಇರಲು ಅವಕಾಶ ಬೇಕು.",
        "ಗಂಡ ನನ್ನನ್ನು ಹೊಡೆಯುವುದನ್ನು ನಿಲ್ಲಿಸಿ, ನಾನು ಮನೆಯಲ್ಲಿ ಇರಬೇಕು."],
      "ro": [
        "Nanu manege vapas hogi alle surakshitavagi iralu bayasuttene.",
        "Nanna maneyalli nanu bhayavillade iralu avakasha beku.",
        "Ganda nannannu hodeyuvudannu nillisi, nanu maneyalli irabeku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4]), ("child_age", [3, 5, 8, 10])],
  want={"proceeding_id": None, "summary": "To return home and live there safely.",
        "relief": "return to shared house with protection"},
  pair="P-RES-LOCK")

A("RES-03", "residence_lockout",
  sections=["pwdva-17", "pwdva-18"],
  rejected="pwdva-19",
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "locked out of her room"),
          P("P2", "spouse", "husband", "male", "adult", "works abroad, absent"),
          P("P3", "in_law", "mother-in-law", "female", "senior", "locked P1's room, told her to leave")],
  facts=[F("coercive_eviction_or_lockout", "P3", None, "positive", "core1",
           "Lockout by P3 (mother-in-law), NOT P2 — subject binding is the point."),
         F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ಹೊರದೇಶದಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ, ಅವನ ತಾಯಿ ಕಳೆದ {duration_m} ಹಿಂದೆ ನನ್ನ ರೂಮಿಗೆ ಬೀಗ ಹಾಕಿದಳು.",
        "{duration_m} ಹಿಂದೆ ಅತ್ತೆ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಹೋಗು ಎಂದು ಹೇಳಿ ನನ್ನ ರೂಮಿನ ಬಾಗಿಲು ಮುಚ್ಚಿದಳು.",
        "{duration_m} ಹಿಂದೆ ನನ್ನ ಗಂಡ ಇಲ್ಲದ ಸಮಯದಲ್ಲಿ ಅತ್ತೆ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿದಳು."],
      "ro": [
        "Nanna ganda horadeshadalli kelasa maduttane, avana tayi kaleda {duration_m} hinde nanna roomige beega hakidalu.",
        "{duration_m} hinde Atte nannannu maneyinda hogu endu heli nanna roomina bagilu mucchidalu.",
        "{duration_m} hinde nanna ganda illada samayadalli atte nannannu maneyinda horahakidalu."]},
    "core2": {"kn": [
        "ಮನೆ ಅವರದ್ದು, ನಿನಗಿಲ್ಲಿ ಹಕ್ಕಿಲ್ಲ ಎಂದು ಅತ್ತೆ ಹೇಳುತ್ತಾಳೆ.",
        "ಈ ಮನೆ ನಮ್ಮದು ಎಂದು ಹೇಳಿ ಅತ್ತೆ ನನ್ನ ಸಾಮಾನು ಹೊರಗೆ ಇಟ್ಟಳು.",
        "ನಾನು ಈಗ ನನ್ನ ಸ್ನೇಹಿತೆಯ ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ, ಮನೆಗೆ ಹೋಗಲು ಆಗುತ್ತಿಲ್ಲ."],
      "ro": [
        "Mane avaraddu, ninagilli hakkilla endu atte heluttalu.",
        "Ee mane nammadu endu heli atte nanna samanu horage ittalu.",
        "Nanu ega nanna snehiteya maneyalli iddene, manege hogalu aguttilla."]},
    "want": {"kn": [
        "ಗಂಡ ಇಲ್ಲದಿದ್ದರೂ ನಾನು ನನ್ನ ಗಂಡನ ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಬಹುದೇ?",
        "ನಾನು ಆ ಮನೆಯಲ್ಲೇ ಇರಲು ಬಯಸುತ್ತೇನೆ, ಅದು ಸಾಧ್ಯವೇ?",
        "ನನ್ನ ಗಂಡನ ಮನೆಯಲ್ಲಿ ನನಗೆ ಇರಲು ಅವಕಾಶ ಇದೆಯೇ?"],
      "ro": [
        "Ganda illadiddaru nanu nanna gandana manege vapas hogabahude?",
        "Nanu aa maneyalle iralu bayasuttene, adu sadhyave?",
        "Nanna gandana maneyalli nanage iralu avakasha ideye?"]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "To return to the shared house while husband is abroad.",
        "relief": "return to shared house"})

A("RES-04", "residence_lockout",
  sections=["pwdva-17", "pwdva-18"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "threatened with eviction"),
          P("P2", "spouse", "husband", "male", "adult", "threatens to throw her out")],
  facts=[F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "Eviction threat by P2 against P1."),
         F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1."),
         F("violence", "P2", None, "uncertain", None,
           "conflicting: P2 first said she may stay, then threatened to throw her out — the permission and the threat conflict, so violence is uncertain, not denied.")],
  units={
    "core1": {"kn": [
        "{duration_m}ದಿಂದ ನನ್ನ ಗಂಡ ಪ್ರತಿದಿನ ಮನೆಯಿಂದ ಹೊರಗೆ ಹೋಗು ಎಂದು ಬೆದರಿಸುತ್ತಾನೆ.",
        "{duration_m}ದಿಂದ ಗಂಡ ನೀನು ಈ ಮನೆಯಲ್ಲಿ ಇರಬಾರದು ಎಂದು ಹೇಳಿ ನನ್ನನ್ನು ಹೆದರಿಸುತ್ತಾನೆ.",
        "{duration_m}ದಿಂದ ನನ್ನ ಗಂಡ ಮನೆ ಬಿಟ್ಟು ಹೋಗು, ಇಲ್ಲದಿದ್ದರೆ ನೋಡಿಕೋ ಎಂದು ಬೆದರಿಸುತ್ತಾನೆ."],
      "ro": [
        "{duration_m}inda nanna ganda pratidina maneyinda horage hogu endu bedarisuttane.",
        "{duration_m}inda ganda neenu ee maneyalli irabaradu endu heli nannannu hedaristuttane.",
        "{duration_m}inda nanna ganda mane bittu hogu, illadiddare nodiko endu bedarisuttane."]},
    "core2": {"kn": [
        "ಮೊದಲು ಇರಬಹುದು ಎಂದು ಹೇಳಿದವನು ಈಗ ಹೊರಗೆ ಹಾಕುತ್ತೇನೆ ಎಂದು ಹೇಳುತ್ತಾನೆ, ಯಾವುದು ನಿಜ ಎಂದು ಗೊತ್ತಿಲ್ಲ.",
        "ಗಂಡ ಒಮ್ಮೆ ಇರು ಎಂದು ಹೇಳುತ್ತಾನೆ, ಮತ್ತೊಮ್ಮೆ ಹೋಗು ಎಂದು ಹೇಳುತ್ತಾನೆ.",
        "ಗಂಡ {duration_m}ದಿಂದ ಹೀಗೆ ಬೆದರಿಸುತ್ತಿದ್ದಾನೆ, ನನಗೆ ಭಯವಾಗಿದೆ."],
      "ro": [
        "Modalu irabahudu endu helidavanu ega horage hakuttene endu heluttane, yavudu nija endu gottilla.",
        "Ganda omme iru endu heluttane, mattomme hogu endu heluttane.",
        "Avanu heluvudu ondondu sala ondondu reeti iruttade, nanage bhayavagide."]},
    "want": {"kn": [
        "ನಾನು ನನ್ನ ಮನೆಯಲ್ಲೇ ಇರಲು ಬಯಸುತ್ತೇನೆ, ಗಂಡ ನನ್ನನ್ನು ಹೊರಹಾಕಬಾರದು.",
        "ಈ ಮನೆಯಲ್ಲಿ ನಾನು ಇರಲು ನನಗೆ ಹಕ್ಕು ಬೇಕು.",
        "ಗಂಡನ ಬೆದರಿಕೆ ನಿಲ್ಲಬೇಕು, ನಾನು ಮನೆಯಲ್ಲೇ ಇರಬೇಕು."],
      "ro": [
        "Nanu nanna maneyalle iralu bayasuttene, ganda nannannu horahakabaradu.",
        "Ee maneyalli nanu iralu nanage hakku beku.",
        "Gandana bedarike nillabeku, nanu maneyalle irabeku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "To stay in the shared house despite eviction threats.",
        "relief": "protection from eviction"})

A("RES-05", "residence_lockout",
  sections=["pwdva-17", "pwdva-19"],
  rejected="pwdva-18",
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "asked to vacate"),
          P("P2", "spouse", "husband", "male", "adult", "wants her to leave the house")],
  facts=[F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1 — alternative accommodation or rent."),
         F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "P2 told P1 to vacate the house.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ಮನೆ ಖಾಲಿ ಮಾಡು ಎಂದು ಹೇಳುತ್ತಿದ್ದಾನೆ, ನಾನು ಎಲ್ಲಿಗೆ ಹೋಗಲಿ?",
        "ಗಂಡ ಈ ಮನೆಯಿಂದ ಹೊರಟು ಹೋಗು ಎಂದು ಹೇಳಿದನು, ನನಗೆ ಬೇರೆ ಮನೆ ಇಲ್ಲ.",
        "ನನ್ನ ಗಂಡ ಮನೆ ಬಿಟ್ಟು ಹೋಗಬೇಕು ಎಂದು ಒತ್ತಾಯಿಸುತ್ತಿದ್ದಾನೆ."],
      "ro": [
        "Nanna ganda mane khali madu endu heluttiddane, nanu ellige hogali?",
        "Ganda ee maneyinda horatu hogu endu helidanu, nanage bere mane illa.",
        "Nanna ganda mane bittu hogabeku endu ottayisuttiddane."]},
    "core2": {"kn": [
        "ನಾನು ಈ ಮನೆಯಲ್ಲಿ {duration_y}ದಿಂದ ವಾಸವಾಗಿದ್ದೇನೆ, ಬೇರೆ ಎಲ್ಲೂ ಹೋಗಲು ಸಾಧ್ಯವಿಲ್ಲ.",
        "ನನ್ನ ಮಕ್ಕಳು {duration_y}ದಿಂದ ಇಲ್ಲೇ ಶಾಲೆಗೆ ಹೋಗುತ್ತಾರೆ, ಮನೆ ಬದಲಾಯಿಸಲು ಆಗುವುದಿಲ್ಲ.",
        "ನಾನು {duration_y}ದಿಂದ ಈ ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ, ಬಾಡಿಗೆ ಕಟ್ಟಲು ದುಡ್ಡಿಲ್ಲ, ಬೇರೆ ಮನೆ ಹುಡುಕಲು ಆಗುತ್ತಿಲ್ಲ."],
      "ro": [
        "Nanu ee maneyalli {duration_y}inda vasavagiddene, bere ellu hogalu sadhyavilla.",
        "Nanna makkalau {duration_y}inda ille shalege hoguttare, mane badalayisalu aguvudilla.",
        "Nanu {duration_y}inda ee maneyalli iddene, badige kattalu duddilla, bere mane hudukalu aguttilla."]},
    "want": {"kn": [
        "ನಾನು ಇಲ್ಲೇ ಇರಲು ಆಗದಿದ್ದರೆ, ಬೇರೆ ಮನೆಗೆ ಬಾಡಿಗೆ ಕೊಡಬೇಕು ಎಂದು ಕೇಳಬಹುದೇ?",
        "ಗಂಡ ಬೇರೆ ಮನೆ ಮಾಡಿಕೊಡಬೇಕು ಅಥವಾ ಬಾಡಿಗೆ ಕೊಡಬೇಕು ಎಂದು ನಾನು ಕೇಳಬಹುದೇ?",
        "ನನಗೆ ಬೇರೆ ವಾಸಕ್ಕೆ ವ್ಯವಸ್ಥೆ ಮಾಡಿಕೊಡಬೇಕು ಎಂದು ಕೇಳಲು ಆಗುತ್ತದೆಯೇ?"],
      "ro": [
        "Nanu ille iralu agadiddare, bere manege badige kodabeku endu kelabahude?",
        "Ganda bere mane madikodabeku athava badige kodabeku endu nanu kelabahude?",
        "Nanage bere vasakke vyavaste madikodabeku endu kelalu aguttadeye?"]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Alternative accommodation or rent if she cannot stay.",
        "relief": "alternative accommodation or rent"})

A("RES-06", "residence_lockout",
  sections=["pwdva-17", "pwdva-18", "pwdva-19"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "locked out with child"),
          P("P2", "spouse", "husband", "male", "adult", "locked them out"),
          P("P3", "child", "daughter", "female", "child_age", "lives with mother")],
  facts=[F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "Lockout by P2 against P1 and P3."),
         F("child_fact", "P3", None, "positive", "core2",
           "Minor child P3 lives with P1."),
         F("minor_child", "P3", None, "positive", "core2",
           "P3 is a minor."),
         F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1 for herself and P3.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ {duration_m} ಹಿಂದೆ ನನ್ನನ್ನೂ ನನ್ನ {child_age} ವರ್ಷದ {child_obl}ನ್ನೂ ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿದನು.",
        "ಗಂಡ {duration_m} ಹಿಂದೆ ಬಾಗಿಲು ಬೀಗ ಹಾಕಿ ನನ್ನನ್ನೂ ನನ್ನ {child_age} ವರ್ಷದ {child}ಳನ್ನೂ ಒಳಗೆ ಬಿಡಲಿಲ್ಲ.",
        "ನನ್ನ ಗಂಡ ನನ್ನ {child_age} ವರ್ಷದ {child}ಳನ್ನೂ ನನ್ನನ್ನೂ ಮನೆಯಿಂದ ಹೊರಹಾಕಿದನು, {duration_m} ಆಯಿತು."],
      "ro": [
        "Nanna ganda {duration_m} hinde nannannu nanna {child_age} varshada {child_obl}annu maneyinda horahakidanu.",
        "Ganda {duration_m} hinde bagilu beega haki nannannu nanna {child_age} varshada {child}lannu olage bidalilla.",
        "Nanna ganda nanna {child_age} varshada {child}lannu nannannu maneyinda horahakidanu, {duration_m} ayitu."]},
    "core2": {"kn": [
        "ನನ್ನ {child} ಶಾಲೆಗೆ ಹೋಗಲು ಪುಸ್ತಕಗಳು ಮನೆಯೊಳಗೇ ಇವೆ, ಅವಳು ಅಳುತ್ತಿದ್ದಾಳೆ.",
        "ಮಗಳು ಶಾಲೆಗೆ ಹೋಗಬೇಕು, ಅವಳ ಬಟ್ಟೆ ಪುಸ್ತಕ ಎಲ್ಲಾ ಮನೆಯೊಳಗಿದೆ.",
        "ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾಳೆ, ಅವಳಿಗೆ ಮನೆ ಬೇಕು."],
      "ro": [
        "Nanna {child} shalege hogalu pustakagalu maneyolage ive, avalu aluttiddale.",
        "Magalu shalege hogabeku, avala batte pustaka ella maneyolagide.",
        "Nanna {child_age} varshada {child} nanna joteyalle iddale, avalige mane beku."]},
    "want": {"kn": [
        "ನಾನು ಮತ್ತು ನನ್ನ {child} ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಿ ಅಲ್ಲೇ ಇರಲು ಬಯಸುತ್ತೇವೆ.",
        "ನನ್ನ {child}ಳಿಗಾಗಿ ನಾನು ಮನೆಯಲ್ಲೇ ಇರಬೇಕು.",
        "ನಮ್ಮ ಮನೆಗೆ ನಾವು ವಾಪಸ್ ಹೋಗಬೇಕು, {child}ಳ ಶಾಲೆ ಅಲ್ಲೇ ಇದೆ."],
      "ro": [
        "Nanu mattu nanna {child} manege vapas hogi alle iralu bayasutteve.",
        "Nanna {child}ligagi nanu maneyalle irabeku.",
        "Namma manege navu vapas hogabeku, {child}la shale alle ide."]},
  },
  slot_dims=[("duration_m", [2, 3, 4]), ("child_age", [3, 5, 8, 10])],
  want={"proceeding_id": None, "summary": "Mother and child to return to the shared house.",
        "relief": "return to shared house with child"})

A("RES-07", "residence_lockout",
  sections=["pwdva-19", "pwdva-18"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "wants husband to leave"),
          P("P2", "spouse", "husband", "male", "adult", "refuses to leave the house")],
  facts=[F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1 — husband to leave."),
         F("explicit_residence_order_only", "P1", None, "positive", "core2",
           "P1 asks only for a residence order, nothing else."),
         F("violence", "P2", None, "positive", "core1",
           "Violence by P2 against P1.")],
  units={
    "core1": {"kn": [
        "{duration_m}ದಿಂದ ನನ್ನ ಗಂಡ ಕುಡಿದು ಬಂದು ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಾನೆ, ಮನೆಯಲ್ಲಿ ಇರಲು ಭಯವಾಗುತ್ತದೆ.",
        "{duration_m}ದಿಂದ ಗಂಡ ಪ್ರತಿದಿನ ಗಲಾಟೆ ಮಾಡುತ್ತಾನೆ, ನಾನು ಮನೆಯಲ್ಲಿ ಸುರಕ್ಷಿತವಾಗಿಲ್ಲ.",
        "{duration_m}ದಿಂದ ಗಂಡ ಕೋಪದಲ್ಲಿ ವಸ್ತುಗಳನ್ನು ಒಡೆದು ಹಾಕುತ್ತಾನೆ, ನನಗೆ ಭಯವಾಗಿದೆ."],
      "ro": [
        "{duration_m}inda nanna ganda kudidu bandu nannannu hodeyuttane, maneyalli iralu bhayavaguttade.",
        "{duration_m}inda ganda pratidina galate maduttane, nanu maneyalli surakshitavagilla.",
        "{duration_m}inda Nanna ganda kopadalli vastugalannu odedu hakuttane, nanage bhayavagide."]},
    "core2": {"kn": [
        "ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ, ದುಡ್ಡೂ ಬೇಡ, ಗಂಡ ಮನೆಯಿಂದ ಹೊರಗೆ ಹೋಗಬೇಕು ಅಷ್ಟೇ.",
        "ನಾನು ಬೇರೆ ಏನೂ ಕೇಳುತ್ತಿಲ್ಲ, ಗಂಡ ಈ ಮನೆಯನ್ನು ಬಿಟ್ಟು ಹೋಗಬೇಕು.",
        "ನನಗೆ ಮನೆಯಲ್ಲಿ ಇರಲು ಮಾತ್ರ ಬೇಕು, ಗಂಡ ಹೊರಗೆ ಹೋಗಲಿ."],
      "ro": [
        "Nanage divorce beda, duddu beda, ganda maneyinda horage hogabeku ashte.",
        "Nanu bere enu keluttilla, ganda ee maneyannu bittu hogabeku.",
        "Nanage maneyalli iralu matra beku, ganda horage hogali."]},
    "want": {"kn": [
        "ಗಂಡ ಮನೆಯಿಂದ ಹೊರಗೆ ಹೋಗಿ, ನಾನು ಮಕ್ಕಳೊಂದಿಗೆ ಮನೆಯಲ್ಲೇ ಇರಲು ಆಗುತ್ತದೆಯೇ?",
        "ಕೋರ್ಟ್ ಗಂಡನನ್ನು ಮನೆಯಿಂದ ಹೊರಗೆ ಹೋಗುವಂತೆ ಹೇಳಬಹುದೇ?",
        "ನಾನು ಮನೆಯಲ್ಲೇ ಇರಲು ಗಂಡ ಹೊರಗೆ ಹೋಗಬೇಕು ಎಂದು ಕೇಳಬಹುದೇ?"],
      "ro": [
        "Ganda maneyinda horage hogi, nanu makkalondige maneyalle iralu aguttadeye?",
        "Court gandannu maneyinda horage hoguvante helabahude?",
        "Nanu maneyalle iralu ganda horage hogabeku endu kelabahude?"]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Husband to leave the house so wife can stay.",
        "relief": "husband to vacate shared house"})

A("RES-08", "residence_lockout",
  sections=["pwdva-17", "pwdva-18", "pwdva-19"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "separated, wants to return"),
          P("P2", "spouse", "husband", "male", "adult", "lives in shared house, refuses entry")],
  facts=[F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "Lockout by P2 against P1 after separation."),
         F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1.")],
  units={
    "core1": {"kn": [
        "ನಾವು {duration_y}ದಿಂದ ಬೇರೆಯಾಗಿ ವಾಸವಾಗಿದ್ದೇವೆ, ಈಗ ನಾನು ಮನೆಗೆ ಹೋದರೆ ಗಂಡ ಬಾಗಿಲು ತೆರೆಯುತ್ತಿಲ್ಲ.",
        "{duration_y}ದಿಂದ ಗಂಡನಿಂದ ಬೇರೆಯಾಗಿ ಇದ್ದೇನೆ, ಆದರೆ ಮನೆಗೆ ಹೋಗಲು ಪ್ರಯತ್ನಿಸಿದರೆ ಅವನು ಒಳಗೆ ಬಿಡುತ್ತಿಲ್ಲ.",
        "ನಾನು {duration_y}ದಿಂದ ತವರು ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ, ನಮ್ಮ ಮನೆಗೆ ಹೋದಾಗ ಗಂಡ ಬೀಗ ಹಾಕಿಕೊಂಡಿದ್ದಾನೆ."],
      "ro": [
        "Navu {duration_y}inda bereyagi vasavagiddeve, ega nanu manege hodare ganda bagilu tereyuttilla.",
        "{duration_y}inda gandaninda bereyagi iddene, adare manege hogalu prayatnisidare avanu olage biduttilla.",
        "Nanu {duration_y}inda tavaru maneyalli iddene, namma manege hodaga ganda beega hakikondiddane."]},
    "core2": {"kn": [
        "ಆ ಮನೆ ನಾವಿಬ್ಬರೂ ಕಟ್ಟಿದ್ದು, ಅದರಲ್ಲಿ ನನ್ನ ಹಕ್ಕೂ ಇದೆ.",
        "ಮನೆ ನಮ್ಮಿಬ್ಬರದ್ದು, ನಾನು ಅಲ್ಲೇ ಇರಲು ಬಯಸುತ್ತೇನೆ.",
        "ನಾನು ಆ ಮನೆಯಲ್ಲಿ {duration_y} ವಾಸವಾಗಿದ್ದೆ, ಅದು ನನ್ನ ಮನೆ ಕೂಡ."],
      "ro": [
        "Aa mane navibbaru kattiddu, adaralli nanna hakku ide.",
        "Mane nammibbaraddu, nanu alle iralu bayasuttene.",
        "Nanu aa maneyalli {duration_y} vasavagidde, adu nanna mane kuda."]},
    "want": {"kn": [
        "ಬೇರೆಯಾಗಿ ಇದ್ದರೂ ನಾನು ನಮ್ಮ ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಬಹುದೇ?",
        "ನಾನು ಆ ಮನೆಯಲ್ಲೇ ಇರಲು ಬಯಸುತ್ತೇನೆ, ಅದು ಸಾಧ್ಯವೇ?",
        "ನನ್ನ ಗಂಡನ ಮನೆಗೆ ನಾನು ಹಿಂದಿರುಗಬಹುದೇ?"],
      "ro": [
        "Bereyagi iddaru nanu namma manege vapas hogabahude?",
        "Nanu aa maneyalle iralu bayasuttene, adu sadhyave?",
        "Nanna gandana manege nanu hindirugabahude?"]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "To return to the shared house after separation.",
        "relief": "return to shared house"})

A("RES-09", "residence_lockout",
  sections=["pwdva-19", "pwdva-17"],
  rejected="pwdva-18",
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "house being sold"),
          P("P2", "spouse", "husband", "male", "adult", "trying to sell the house")],
  facts=[F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1 — stop the sale."),
         F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "P2 is disposing of the shared house.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ನಮ್ಮ ಮನೆಯನ್ನು ಮಾರಲು ಹೊರಟಿದ್ದಾನೆ, ನನಗೆ ಹೇಳದೆ ವ್ಯಾಪಾರ ಮಾಡುತ್ತಿದ್ದಾನೆ.",
        "ಗಂಡ ಮನೆ ಮಾರಾಟಕ್ಕೆ ಇಟ್ಟಿದ್ದಾನೆ, ನಾನು ಎಲ್ಲಿಗೆ ಹೋಗಲಿ?",
        "ನನ್ನ ಗಂಡ ನಮ್ಮ ಮನೆಯನ್ನು ಬೇರೆಯವರಿಗೆ ಮಾರಲು ಪ್ರಯತ್ನಿಸುತ್ತಿದ್ದಾನೆ."],
      "ro": [
        "Nanna ganda namma maneyannu maralu horatiddane, nanage helade vyapara maduttiddane.",
        "Ganda mane maratakke ittidane, nanu ellige hogali?",
        "Nanna ganda namma maneyannu bereyavarige maralu prayatnisuttiddane."]},
    "core2": {"kn": [
        "ನಾನು ಈ ಮನೆಯಲ್ಲಿ {duration_y}ದಿಂದ ಇದ್ದೇನೆ, ಮನೆ ಮಾರಿದರೆ ನನಗೆ ವಾಸಕ್ಕೆ ಜಾಗ ಇಲ್ಲ.",
        "ನಾನು {duration_y}ದಿಂದ ಈ ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ, ಮನೆ ಮಾರಾಟವಾದರೆ ನಾನು ಮತ್ತು ನನ್ನ ಮಕ್ಕಳು ಬೀದಿಗೆ ಬರುತ್ತೇವೆ.",
        "{duration_y}ದಿಂದ ಈ ಮನೆ ನಮ್ಮಿಬ್ಬರದ್ದು, ಗಂಡ ಒಬ್ಬನೇ ಮಾರಲು ಆಗುವುದಿಲ್ಲ ಅಲ್ಲವೇ?"],
      "ro": [
        "Nanu ee maneyalli {duration_y}inda iddene, mane maridare nanage vasakke jaga illa.",
        "Nanu {duration_y}inda ee maneyalli iddene, mane maratavagidare nanu mattu nanna makkalau bidige barutteve.",
        "{duration_y}inda ee mane nammibbaraddu, ganda obbane maralu aguvudilla allave?"]},
    "want": {"kn": [
        "ಗಂಡ ಮನೆಯನ್ನು ಮಾರುವುದನ್ನು ನಿಲ್ಲಿಸಲು ಕೋರ್ಟ್ ಹೇಳಬಹುದೇ?",
        "ಮನೆ ಮಾರಾಟವನ್ನು ತಡೆಯಲು ನಾನು ಏನು ಮಾಡಬೇಕು?",
        "ನನ್ನ ಮನೆಯನ್ನು ಮಾರದಂತೆ ತಡೆಯಲು ಆಗುತ್ತದೆಯೇ?"],
      "ro": [
        "Ganda maneyannu maruvudannu nillisalu court helabahude?",
        "Mane maratavannu tadeyalu nanu enu madabeku?",
        "Nanna maneyannu maradante tadeyalu aguttadeye?"]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Stop the husband selling the shared house.",
        "relief": "restrain sale of shared house"})

A("RES-10", "residence_lockout",
  sections=["pwdva-18", "pwdva-19", "pwdva-20"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "beaten, locked out, hospitalised"),
          P("P2", "spouse", "husband", "male", "adult", "beats wife, locked her out")],
  facts=[F("violence", "P2", None, "positive", "core1",
           "Violence by P2 against P1."),
         F("dv_injury_comp_asked", "P1", None, "positive", "core2",
           "Compensation asked for hospital cost."),
         F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "Lockout by P2 against P1."),
         F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1.")],
  units={
    "core1": {"kn": [
        "{duration_m}ದಿಂದ ನನ್ನ ಗಂಡ ಕುಡಿದು ಬಂದು ನನ್ನನ್ನು ಹೊಡೆದು ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿದನು.",
        "{duration_m} ಹಿಂದೆ ಗಂಡ ಹೊಡೆದು ಬಾಗಿಲು ಬೀಗ ಹಾಕಿದನು, ನಾನು ರಾತ್ರಿ ಹೊರಗೇ ಇರಬೇಕಾಯಿತು.",
        "ನನ್ನ ಗಂಡ ಪ್ರತಿದಿನ ಹೊಡೆಯುತ್ತಾನೆ, {duration_m} ಹಿಂದೆ ಮನೆಯಿಂದ ಹೊರಹಾಕಿದನು."],
      "ro": [
        "{duration_m}inda nanna ganda kudidu bandu nannannu hodedu maneyinda horahakidanu.",
        "{duration_m} hinde ganda hodedu bagilu beega hakidanu, nanu ratri horage irabekayitu.",
        "Nanna ganda pratidina hodeyuttane, {duration_m} hinde maneyinda horahakidanu."]},
    "core2": {"kn": [
        "ಕಳೆದ ವಾರ ಅವನು ನನ್ನ ಕೈ ಮುರಿದನು, ಆಸ್ಪತ್ರೆ ಖರ್ಚು {amount} ಆಯಿತು.",
        "ಹೊಡೆತದಿಂದ ನನಗೆ ಗಾಯವಾಯಿತು, ಆಸ್ಪತ್ರೆಗೆ {amount} ಖರ್ಚಾಯಿತು.",
        "ನಾನು ಆಸ್ಪತ್ರೆಗೆ ಹೋಗಬೇಕಾಯಿತು, {amount} ಖರ್ಚು ಮಾಡಿದೆ."],
      "ro": [
        "Kaleda vara avanu nanna kai muridanu, aspatre kharchu {amount} ayitu.",
        "Hodetinda nanage gayavayitu, aspatrege {amount} kharchayitu.",
        "Nanu aspatrege hogabekayitu, {amount} kharchu madide."]},
    "want": {"kn": [
        "ಆಸ್ಪತ್ರೆ ಖರ್ಚು ಅವನು ಕೊಡಬೇಕು ಮತ್ತು ನಾನು ಮನೆಯಲ್ಲಿ ಸುರಕ್ಷಿತವಾಗಿ ಇರಬೇಕು.",
        "ನನಗೆ ಆಸ್ಪತ್ರೆ ಹಣ ವಾಪಸ್ ಬೇಕು, ಮನೆಯಲ್ಲಿ ಇರಲು ರಕ್ಷಣೆ ಬೇಕು.",
        "ಗಂಡ ಹೊಡೆಯುವುದನ್ನು ನಿಲ್ಲಿಸಬೇಕು, ನಾನು ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಬೇಕು."],
      "ro": [
        "Aspatre kharchu avanu kodabeku mattu nanu maneyalli surakshitavagi irabeku.",
        "Nanage aspatre hana vapas beku, maneyalli iralu rakshane beku.",
        "Ganda hodeyuvudannu nillisabeku, nanu manege vapas hogabeku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4]), ("amount", ["5000", "8000", "10000", "15000"])],
  want={"proceeding_id": None, "summary": "Hospital costs paid and safe return to the house.",
        "relief": "compensation for injuries and residence"})

A("RES-11", "residence_lockout",
  sections=["pwdva-17", "pwdva-18"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "constructively evicted"),
          P("P2", "spouse", "husband", "male", "adult", "cut water and power"),
          P("P3", "in_law", "mother-in-law", "female", "senior", "supports the eviction")],
  facts=[F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "Constructive eviction by P2 — water and power cut."),
         F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ನಮ್ಮ ರೂಮಿಗೆ ನೀರು ಮತ್ತು ಕರೆಂಟ್ ನಿಲ್ಲಿಸಿಬಿಟ್ಟನು, ಇರಲು ಆಗುತ್ತಿಲ್ಲ.",
        "ಗಂಡ ನೀರು ಬರದಂತೆ ಮಾಡಿದನು, ಕರೆಂಟ್ ತೆಗೆದನು, ನಾವು ಕತ್ತಲಲ್ಲಿ ಇರಬೇಕಾಯಿತು.",
        "ನನ್ನ ಗಂಡ ಮನೆಯಲ್ಲಿ ಇರಲು ಬಿಡದೆ ನೀರು ಕರೆಂಟ್ ಎಲ್ಲಾ ನಿಲ್ಲಿಸಿದನು."],
      "ro": [
        "Nanna ganda namma roomige neeru mattu current nillisibittanu, iralu aguttilla.",
        "Ganda neeru baradante madidanu, current tegedanu, navu kattalalli irabekayitu.",
        "Nanna ganda maneyalli iralu bidade neeru current ella nillisidanu."]},
    "core2": {"kn": [
        "{duration_m}ದಿಂದ ಅತ್ತೆಯೂ ಸೇರಿ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಹೋಗು ಎಂದು ಹೇಳುತ್ತಿದ್ದಾರೆ.",
        "{duration_m}ದಿಂದ ಅತ್ತೆ ಮತ್ತು ಗಂಡ ಇಬ್ಬರೂ ಸೇರಿ ನನ್ನನ್ನು ಹೊರಹಾಕಲು ನೋಡುತ್ತಿದ್ದಾರೆ.",
        "ಮನೆಯಲ್ಲಿ ನನಗೆ ಅಡುಗೆ ಮಾಡಲು ಕೂಡ ಬಿಡುತ್ತಿಲ್ಲ, {duration_m}ದಿಂದ ಹೀಗೇ ಇದೆ."],
      "ro": [
        "{duration_m}inda atteyu seri nannannu maneyinda hogu endu heluttiddare.",
        "{duration_m}inda atte mattu ganda ibbaru seri nannannu horahakalu noduttiddare.",
        "Maneyalli nanage aduge madalu kuda biduttilla, {duration_m}inda heege ide."]},
    "want": {"kn": [
        "ನಾನು ನನ್ನ ಮನೆಯಲ್ಲೇ ನೀರು ಕರೆಂಟಿನೊಂದಿಗೆ ಇರಲು ಬಯಸುತ್ತೇನೆ.",
        "ಗಂಡ ಹೀಗೆ ಮಾಡುವುದನ್ನು ನಿಲ್ಲಿಸಿ ನಾನು ಮನೆಯಲ್ಲಿ ಇರಬೇಕು.",
        "ನನಗೆ ಮನೆಯಲ್ಲಿ ಶಾಂತಿಯಿಂದ ಇರಲು ಅವಕಾಶ ಬೇಕು."],
      "ro": [
        "Nanu nanna maneyalle neeru currentinondige iralu bayasuttene.",
        "Ganda heege maduvudannu nillisi nanu maneyalli irabeku.",
        "Nanage maneyalli shantiyinda iralu avakasha beku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "To live in the shared house with basic amenities restored.",
        "relief": "restore residence amenities"})

# ===========================================================================
# JOINT PROPERTY / STRIDHAN cluster (9 archetypes)
# ===========================================================================
A("STR-01", "joint_property_stridhan",
  sections=["bns-316"],
  rejected="hma-27",
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "gold given by her parents at wedding"),
          P("P2", "in_law", "mother-in-law", "female", "senior", "holds the gold, refuses to return it"),
          P("P3", "parent", "wife's parents", "unknown", "adult", "gave the gold at the wedding")],
  facts=[F("stridhan_claim", "P1", None, "positive", "want",
           "Stridhan claimed by P1 against P2 (holder)."),
         F("demand_made", "P1", None, "positive", "core2",
           "Demand made by P1 to P2 and refused."),
         F("divorce_asked", "P1", None, "negative", "distractor",
           "Divorce denied by P1 — no proceeding pending, so the HMA s.27 route does not open.")],
  units={
    "core1": {"kn": [
        "ಮದುವೆಯಲ್ಲಿ ನನ್ನ ತಂದೆ-ತಾಯಿ ನನಗೆ {gold} ರೂಪಾಯಿಯ ಚಿನ್ನ ಕೊಟ್ಟರು.",
        "ನನ್ನ ಮದುವೆಗೆ ನನ್ನ ಮನೆಯವರು {gold} ಬೆಲೆಯ ಬಂಗಾರ ಕೊಟ್ಟಿದ್ದರು.",
        "ಮದುವೆ ಸಮಯದಲ್ಲಿ ನನಗೆ {gold} ಚಿನ್ನ ಸಿಕ್ಕಿತ್ತು, ಅದು ನನ್ನದು."],
      "ro": [
        "Maduvevalli nanna tande-tayi nanage {gold} rupayiya chinna kottaru.",
        "Nanna maduvege nanna maneyavaru {gold} beleya bangara kottiddaru.",
        "Maduve samayadalli nanage {gold} chinna sikkittu, adu nannadu."]},
    "core2": {"kn": [
        "ಅತ್ತೆ ಅದನ್ನು ಸುರಕ್ಷಿತವಾಗಿ ಇಡುತ್ತೇನೆ ಎಂದು ತೆಗೆದುಕೊಂಡಳು, ಈಗ ಕೇಳಿದರೆ ಕೊಡುತ್ತಿಲ್ಲ.",
        "ನನ್ನ ಬಂಗಾರವನ್ನು ಅತ್ತೆ ಇಟ್ಕೊಂಡಿದ್ದಾಳೆ, ವಾಪಸ್ ಕೇಳಿದಾಗ ಅದು ಮನೆ ಬಂಗಾರ ಎಂದು ಹೇಳುತ್ತಾಳೆ.",
        "ಚಿನ್ನವನ್ನು ಅತ್ತೆ ತೆಗೆದುಕೊಂಡಳು, ಕೇಳಿದರೆ ಕೊಡಲು ನಿರಾಕರಿಸುತ್ತಾಳೆ."],
      "ro": [
        "Atte adannu surakshitavagi iduttene endu tegedukondalu, ega kelidare koduttilla.",
        "Nanna bangaravannu atte itkondiddale, vapas kelidaga adu mane bangara endu heluttalu.",
        "Chinnavannu atte tegedukondalu, kelidare kodalu nirakarisuttalu."]},
    "want": {"kn": [
        "ನನಗೆ ನನ್ನ ಚಿನ್ನ ವಾಪಸ್ ಬೇಕು, ಅದು ನನ್ನದು.",
        "ನನ್ನ ಬಂಗಾರವನ್ನು ನನಗೆ ವಾಪಸ್ ಕೊಡಬೇಕು.",
        "ನನ್ನ ಚಿನ್ನವನ್ನು ಹಿಂದಿರುಗಿಸಬೇಕು ಎಂದು ಕೇಳುತ್ತಿದ್ದೇನೆ."],
      "ro": [
        "Nanage nanna chinna vapas beku, adu nannadu.",
        "Nanna bangaravannu nanage vapas kodabeku.",
        "Nanna chinnavannu hindirugisabeku endu keluttiddene."]},
    "distractor": {"kn": [
        "ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ, ಚಿನ್ನ ಮಾತ್ರ ವಾಪಸ್ ಬೇಕು.",
        "ನಾನು ವಿಚ್ಛೇದನ ಕೇಳುತ್ತಿಲ್ಲ, ನನ್ನ ಚಿನ್ನ ವಾಪಸ್ ಬೇಕು ಅಷ್ಟೇ."],
      "ro": [
        "Nanage divorce beda, chinna matra vapas beku.",
        "Nanu divorce keluttilla, nanna chinna vapas beku ashte."]},
  },
  slot_dims=[("gold", [3, 5, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Her wedding gold back from her mother-in-law.",
        "relief": "return of wedding gold"},
  pair="P-STR-GOLD")

A("STR-02", "joint_property_stridhan",
  sections=["hma-27"],
  proceedings=[PR("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
                  "Divorce pending; property share asked inside it.")],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "co-owner of flat"),
          P("P2", "spouse", "husband", "male", "adult", "co-owner of flat")],
  facts=[F("joint_property_claim", "P1", "PR1", "positive", "want",
           "Joint-property claim by P1, bound to PR1."),
         F("proceeding_pending_hma", "P1", "PR1", "positive", "core1",
           "Pending proceeding, bound to PR1 — the fact that opens hma-27."),
         F("stridhan_claim", "P1", "PR1", "negative", "core2",
           "No stridhan claim — the flat was jointly bought, not wedding gold.")],
  units={
    "core1": {"kn": [
        "{duration_y}ದಿಂದ ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸ್ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ.",
        "ನಮ್ಮ ವಿಚ್ಛೇದನ ಕೇಸ್ {duration_y}ದಿಂದ ಕೋರ್ಟ್‌ನಲ್ಲಿ ಇದೆ.",
        "{duration_y}ದಿಂದ ವಿಚ್ಛೇದನ ಕೇಸ್ ನಡೆಯುತ್ತಿದೆ, ಅದರ ಜೊತೆಗೆ ಆಸ್ತಿ ಬಗ್ಗೆಯೂ ಕೇಳಬೇಕು."],
      "ro": [
        "{duration_y}inda nanna vichhedana case court nalli nadeyuttide.",
        "Namma vichhedana case {duration_y}inda court nalli ide.",
        "{duration_y}inda vichhedana case nadeyuttide, adara jotege asti baggeyu kelabeku."]},
    "core2": {"kn": [
        "ನಾವಿಬ್ಬರೂ ಸೇರಿ ಒಂದು ಫ್ಲಾಟ್ ಕೊಂಡೆವು, ಇಬ್ಬರ ಹೆಸರೂ ಕಾಗದದಲ್ಲಿದೆ, ಇಬ್ಬರೂ ದುಡ್ಡು ಹಾಕಿದೆವು.",
        "ನಮ್ಮ ಫ್ಲಾಟ್ ಇಬ್ಬರ ಹೆಸರಿನಲ್ಲಿದೆ, ಅದನ್ನು ನಾವಿಬ್ಬರೂ ಸೇರಿ ಕೊಂಡಿದ್ದೇವೆ.",
        "ಫ್ಲಾಟ್‌ಗೆ ನಾನೂ ದುಡ್ಡು ಕೊಟ್ಟಿದ್ದೇನೆ, ಗಂಡನೂ ಕೊಟ್ಟಿದ್ದಾನೆ, ಇಬ್ಬರ ಹೆಸರಿದೆ."],
      "ro": [
        "Navibbaru seri ondu flat kondevu, ibbaru hesaru kagadadallide, ibbaru duddu hakidevu.",
        "Namma flat ibbaru hesarinallide, adannu navibbaru seri kondiddeve.",
        "Flat ge nanu duddu kottiddene, gandanu kottiddane, ibbaru hesaride."]},
    "want": {"kn": [
        "ವಿಚ್ಛೇದನ ಕೇಸ್‌ನ ಜೊತೆಗೆ ಫ್ಲಾಟ್‌ನಲ್ಲಿ ನನ್ನ ಪಾಲು ತೀರ್ಮಾನವಾಗಬೇಕು.",
        "ಫ್ಲಾಟ್‌ನಲ್ಲಿ ನನ್ನ ಪಾಲು ನನಗೆ ಸಿಗಬೇಕು, ಕೋರ್ಟ್‌ನಲ್ಲಿ ಅದನ್ನು ಕೇಳಬಹುದೇ?",
        "ನಮ್ಮ ಫ್ಲಾಟ್ ಅನ್ನು ಹೇಗೆ ಹಂಚುತ್ತಾರೆ? ನನ್ನ ಪಾಲು ಬೇಕು."],
      "ro": [
        "Vichhedana case na jotege flat nalli nanna palu teermanavagabeku.",
        "Flat nalli nanna palu nanage sigabeku, court nalli adannu kelabahude?",
        "Namma flat annu hege hanchuttare? Nanna palu beku."]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("city", [0, 1, 2])],
  want={"proceeding_id": "PR1", "summary": "Her share of the jointly bought flat decided with the divorce.",
        "relief": "share of joint flat"},
  pair="P-STR-GOLD")

A("STR-03", "joint_property_stridhan",
  sections=["bns-316"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "gold given by her father at wedding"),
          P("P2", "spouse", "husband", "male", "adult", "sold the necklace, kept the money"),
          P("P3", "parent", "wife's father", "male", "adult", "gave the necklace at the wedding")],
  facts=[F("stridhan_claim", "P1", None, "positive", "want",
           "Stridhan claimed by P1."),
         F("stridhan_sold_or_mortgaged", "P2", None, "positive", "core1",
           "Sale by P2 — the fact that makes this breach of trust."),
         F("demand_made", "P1", None, "positive", "core2",
           "Demand made by P1; P2 admitted the sale and gave nothing."),
         F("money_fact", "P2", None, "uncertain", None,
           "conflicting: P2 says he sold it because money was needed, P1 says he kept the money — the reason for the sale is disputed.")],
  units={
    "core1": {"kn": [
        "ಮದುವೆಯಲ್ಲಿ ನನ್ನ ತಂದೆ ಕೊಟ್ಟ {gold} ಬೆಲೆಯ ಬಂಗಾರದ ಹಾರವನ್ನು ನನ್ನ ಗಂಡ ಮಾರಿಬಿಟ್ಟನು.",
        "ನನ್ನ ಗಂಡ ನನ್ನ {gold} ಬೆಲೆಯ ಚಿನ್ನದ ಹಾರವನ್ನು ಮಾರಿದನು, ನನಗೆ ಹೇಳದೆ.",
        "ನನ್ನ {gold} ಬೆಲೆಯ ಬಂಗಾರವನ್ನು ಗಂಡ ಮಾರಿಬಿಟ್ಟನು, ಅದರ ದುಡ್ಡು ನನಗೆ ಕೊಡಲಿಲ್ಲ."],
      "ro": [
        "Maduvevalli nanna tande kotta {gold} beleya bangarada haravannu nanna ganda maribittanu.",
        "Nanna ganda nanna {gold} beleya chinnada haravannu maridanu, nanage helade.",
        "Nanna {gold} beleya bangaravannu ganda maribittanu, adara duddu nanage kodallila."]},
    "core2": {"kn": [
        "ನಾನು ಕೇಳಿದಾಗ ದುಡ್ಡು ಬೇಕಾಗಿತ್ತು ಎಂದು ಹೇಳಿದನು, ಆದರೆ ಅದರ ದುಡ್ಡು ಕೂಡ ನನಗೆ ಕೊಡಲಿಲ್ಲ.",
        "ಕೇಳಿದಾಗ ಅವನು ಮಾರಿದ್ದು ನಿಜ ಎಂದು ಒಪ್ಪಿಕೊಂಡನು, ದುಡ್ಡು ಮಾತ್ರ ಕೊಡಲಿಲ್ಲ.",
        "ನಾನು ಹಲವು ಬಾರಿ ಕೇಳಿದ್ದೇನೆ, ಅವನು ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ."],
      "ro": [
        "Nanu kelidaga duddu bekagittu endu helidanu, adare adara duddu kuda nanage kodallila.",
        "Kelidaga avanu mariddu nija endu oppikondanu, duddu matra kodallila.",
        "Nanu halavu bari keliddene, avanu duddu koduttilla."]},
    "want": {"kn": [
        "ನನ್ನ ಬಂಗಾರ ವಾಪಸ್ ಸಿಗಬಹುದೇ, ಅಥವಾ ಅದರ ದುಡ್ಡು ಸಿಗಬಹುದೇ?",
        "ನನ್ನ ಚಿನ್ನ ಅಥವಾ ಅದರ ಹಣ ನನಗೆ ಸಿಗಬೇಕು.",
        "ಮಾರಿದ ಬಂಗಾರದ ದುಡ್ಡು ನನಗೆ ಕೊಡಬೇಕು ಎಂದು ಕೇಳಬಹುದೇ?"],
      "ro": [
        "Nanna bangara vapas sigabahuda, athava adara duddu sigabahuda?",
        "Nanna chinna athava adara hana nanage sigabeku.",
        "Marida bangarada duddu nanage kodabeku endu kelabahude?"]},
  },
  slot_dims=[("gold", [3, 5, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "The necklace back, or its value in money.",
        "relief": "return of sold gold or its value"})

A("STR-04", "joint_property_stridhan",
  sections=[],
  rejected="bns-316",
  in_scope=True,
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "gold still with in-laws, never demanded"),
          P("P2", "in_law", "mother-in-law", "female", "senior", "holds the gold")],
  facts=[F("stridhan_claim", "P1", None, "positive", "want",
           "Stridhan claim raised by P1 — but no demand was ever made."),
         F("demand_made", "P1", None, "negative", "core2",
           "Demand never made — P1 states she never asked for the gold.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಮದುವೆಯ ಚಿನ್ನ ಅತ್ತೆಯ ಬಳಿಯೇ ಇದೆ, {gold} ಬೆಲೆ ಇರುತ್ತದೆ.",
        "ನನ್ನ {gold} ಬೆಲೆಯ ಬಂಗಾರ ಇನ್ನೂ ಅತ್ತೆಯ ಮನೆಯಲ್ಲಿದೆ, ಅದನ್ನು ನಾನು ತೆಗೆದುಕೊಂಡು ಬಂದಿಲ್ಲ.",
        "ಮದುವೆಯಲ್ಲಿ ಸಿಕ್ಕ {gold} ಬೆಲೆಯ ಚಿನ್ನ ಅತ್ತೆ ಇಟ್ಕೊಂಡಿದ್ದಾಳೆ, ಅದು ಅಲ್ಲೇ ಇದೆ."],
      "ro": [
        "Nanna maduveya chinna atteya baliye ide, {gold} bele iruttade.",
        "Nanna {gold} beleya bangara innu atteya maneyallide, adannu nanu tegedukondu bandilla.",
        "Maduvevalli sikka {gold} beleya chinna atte itkondiddale, adu alle ide."]},
    "core2": {"kn": [
        "ನಾನು ಚಿನ್ನ ವಾಪಸ್ ಕೇಳಿಯೇ ಇಲ್ಲ, ಈಗ ಕೇಳಬಹುದೇ?",
        "ನಾನು ಎಂದೂ ಚಿನ್ನದ ಬಗ್ಗೆ ಕೇಳಿಲ್ಲ, ಅದನ್ನು ಈಗ ಕೇಳಲು ಆಗುತ್ತದೆಯೇ?",
        "ಚಿನ್ನ ವಾಪಸ್ ಕೊಡಿ ಎಂದು ನಾನು ಇದುವರೆಗೆ ಹೇಳಿಲ್ಲ."],
      "ro": [
        "Nanu chinna vapas keliye illa, ega kelabahude?",
        "Nanu endu chinnada bagge kelilla, adannu ega kelalu aguttadeye?",
        "Chinna vapas kodi endu nanu iduvarege helilla."]},
    "want": {"kn": [
        "ನನ್ನ ಚಿನ್ನವನ್ನು ನಾನು ಈಗ ಕೇಳಿದರೆ ಸಿಗಬಹುದೇ?",
        "ಅತ್ತೆಯ ಬಳಿ ಇರುವ ನನ್ನ ಬಂಗಾರವನ್ನು ಹೇಗೆ ವಾಪಸ್ ಪಡೆಯುವುದು?",
        "ನನ್ನ ಚಿನ್ನ ನನಗೆ ಸಿಗಲು ನಾನು ಏನು ಮಾಡಬೇಕು?"],
      "ro": [
        "Nanna chinnavannu nanu ega kelidare sigabahude?",
        "Atteya bali iruva nanna bangaravannu hege vapas padeyuvudu?",
        "Nanna chinna nanage sigalu nanu enu madabeku?"]},
  },
  slot_dims=[("gold", [3, 5, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Whether she can ask for her gold now though she never demanded it.",
        "relief": "advice on claiming gold never demanded"})

A("STR-05", "joint_property_stridhan",
  sections=["hma-27"],
  proceedings=[PR("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
                  "Divorce pending; joint plot share asked inside it.")],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "co-owner of plot"),
          P("P2", "spouse", "husband", "male", "adult", "co-owner of plot")],
  facts=[F("joint_property_claim", "P1", "PR1", "positive", "want",
           "Joint-property claim by P1, bound to PR1."),
         F("proceeding_pending_hma", "P1", "PR1", "positive", "core1",
           "Pending proceeding, bound to PR1.")],
  units={
    "core1": {"kn": [
        "{duration_y}ದಿಂದ ನಮ್ಮ ವಿಚ್ಛೇದನ ಕೇಸ್ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ.",
        "ವಿಚ್ಛೇದನ ಕೇಸ್ {duration_y}ದಿಂದ ನಡೆಯುತ್ತಿದೆ, ಅದರ ಜೊತೆಗೆ ಆಸ್ತಿ ಬಗ್ಗೆಯೂ ಕೇಳಬೇಕು.",
        "ನಾನು ವಿಚ್ಛೇದನಕ್ಕೆ ಕೇಸ್ ಹಾಕಿದ್ದೇನೆ, {duration_y} ಆಯಿತು, ಅದು ನಡೆಯುತ್ತಿದೆ."],
      "ro": [
        "{duration_y}inda namma vichhedana case court nalli nadeyuttide.",
        "Vichhedana case {duration_y}inda nadeyuttide, adara jotege asti baggeyu kelabeku.",
        "Nanu vichhedanakke case hakiddene, {duration_y} ayitu, adu nadeyuttide."]},
    "core2": {"kn": [
        "ಮದುವೆಯಾದ ಮೇಲೆ ನಾವಿಬ್ಬರೂ ಸೇರಿ {city}ನಲ್ಲಿ ಒಂದು ನಿವೇಶನ ಕೊಂಡೆವು.",
        "ನಾವು ಜಂಟಿಯಾಗಿ ಒಂದು ಸೈಟ್ ಕೊಂಡಿದ್ದೇವೆ, ಇಬ್ಬರ ಹೆಸರಿದೆ.",
        "ನಿವೇಶನಕ್ಕೆ ನಾನೂ ದುಡ್ಡು ಹಾಕಿದ್ದೇನೆ, ಗಂಡನೂ ಹಾಕಿದ್ದಾನೆ."],
      "ro": [
        "Maduveyada mele navibbaru seri {city}nalli ondu niveshana kondevu.",
        "Navu jantiyagi ondu site kondiddeve, ibbaru hesaride.",
        "Niveshanakke nanu duddu hakiddene, gandanu hakiddane."]},
    "want": {"kn": [
        "ಆ ನಿವೇಶನದಲ್ಲಿ ನನ್ನ ಪಾಲು ನನಗೆ ಸಿಗಬೇಕು.",
        "ನಿವೇಶನವನ್ನು ಹಂಚುವಾಗ ನನ್ನ ಪಾಲು ಹೇಗೆ ಸಿಗುತ್ತದೆ?",
        "ಜಂಟಿ ನಿವೇಶನದಲ್ಲಿ ನನ್ನ ಪಾಲು ಕೊಡಿ ಎಂದು ಕೇಳಬಹುದೇ?"],
      "ro": [
        "Aa niveshanadalli nanna palu nanage sigabeku.",
        "Niveshanavannu hanchuvaga nanna palu hege siguttade?",
        "Janti niveshanadalli nanna palu kodi endu kelabahude?"]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("city", [0, 1, 2])],
  want={"proceeding_id": "PR1", "summary": "Her share of the jointly bought plot.",
        "relief": "share of joint plot"})

A("STR-06", "joint_property_stridhan",
  sections=["bns-316", "bnss-144"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "gold held, no money given"),
          P("P2", "spouse", "husband", "male", "adult", "holds gold, gives no money")],
  facts=[F("stridhan_claim", "P1", None, "positive", "core1",
           "Stridhan claimed by P1."),
         F("money_fact", "P2", None, "positive", "core2",
           "P2 gives no money to P1."),
         F("demand_made", "P1", None, "positive", "core1",
           "Demand made by P1 for the gold.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ {gold} ಬೆಲೆಯ ಚಿನ್ನವನ್ನು ಗಂಡ {duration_m}ದಿಂದ ಇಟ್ಕೊಂಡಿದ್ದಾನೆ, ಕೇಳಿದರೆ ಕೊಡುತ್ತಿಲ್ಲ.",
        "ನನ್ನ {gold} ಬೆಲೆಯ ಬಂಗಾರ ಗಂಡನ ಬಳಿಯಿದೆ, {duration_m}ದಿಂದ ವಾಪಸ್ ಕೇಳಿದಾಗ ಕೊಡಲು ನಿರಾಕರಿಸುತ್ತಾನೆ.",
        "ಮದುವೆಯ {gold} ಬೆಲೆಯ ಚಿನ್ನ ಗಂಡನ ಬಳಿಯೇ ಇದೆ, ಅವನು {duration_m}ದಿಂದ ಅದನ್ನು ವಾಪಸ್ ಕೊಡುತ್ತಿಲ್ಲ."],
      "ro": [
        "Nanna {gold} beleya chinnavannu ganda {duration_m}inda itkondiddane, kelidare koduttilla.",
        "Nanna {gold} beleya bangara gandana baliyide, {duration_m}inda vapas kelidaga kodalu nirakarisuttane.",
        "Maduveya {gold} beleya chinna gandana baliye ide, avanu {duration_m}inda adannu vapas koduttilla."]},
    "core2": {"kn": [
        "ಗಂಡ {duration_m}ದಿಂದ ಮನೆಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ, ನಾನು ಹೇಗೆ ಬದುಕಲಿ?",
        "ಮನೆಗೆ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ, ಗಂಡ ಏನೂ ಕೊಡುತ್ತಿಲ್ಲ.",
        "ನನಗೆ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು, ಗಂಡ ಕೊಡುವುದನ್ನು ನಿಲ್ಲಿಸಿದ್ದಾನೆ."],
      "ro": [
        "Ganda {duration_m}inda manege duddu koduttilla, nanu hege badukali?",
        "Manege duddu baruttilla, ganda enu koduttilla.",
        "Nanage tingalige duddu beku, ganda koduvudannu nillisiddane."]},
    "want": {"kn": [
        "ನನಗೆ ನನ್ನ ಚಿನ್ನ ವಾಪಸ್ ಬೇಕು, ಜೊತೆಗೆ ತಿಂಗಳ ದುಡ್ಡು ಕೂಡ ಬೇಕು.",
        "ಚಿನ್ನ ವಾಪಸ್ ಕೊಡಬೇಕು ಮತ್ತು ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಕೊಡಬೇಕು ಎಂದು ಕೇಳಬಹುದೇ?",
        "ನನ್ನ ಬಂಗಾರ ಮತ್ತು ತಿಂಗಳ ಖರ್ಚು ಎರಡೂ ನನಗೆ ಬೇಕು."],
      "ro": [
        "Nanage nanna chinna vapas beku, jotege tingala duddu kuda beku.",
        "Chinna vapas kodabeku mattu tingalige duddu kodabeku endu kelabahude?",
        "Nanna bangara mattu tingala kharchu eradu nanage beku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("gold", [3, 5, 8])],
  want={"proceeding_id": None, "summary": "Gold back and monthly money.",
        "relief": "gold back and monthly maintenance"})

A("STR-07", "joint_property_stridhan",
  sections=["bns-316"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "gold mortgaged by in-laws"),
          P("P2", "in_law", "mother-in-law", "female", "senior", "mortgaged the gold"),
          P("P3", "in_law", "father-in-law", "male", "senior", "knows about the mortgage")],
  facts=[F("stridhan_claim", "P1", None, "positive", "want",
           "Stridhan claimed by P1."),
         F("stridhan_sold_or_mortgaged", "P2", None, "positive", "core1",
           "Mortgage by P2 — the gold was pledged without P1's consent."),
         F("demand_made", "P1", None, "positive", "core2",
           "Demand made by P1; in-laws refuse.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ {gold} ಬೆಲೆಯ ಬಂಗಾರವನ್ನು ಅತ್ತೆ ಅಡವಿಟ್ಟಿದ್ದಾಳೆ, ನನಗೆ ಕೇಳದೆ.",
        "ಅತ್ತೆ ನನ್ನ {gold} ಬೆಲೆಯ ಚಿನ್ನವನ್ನು ಬ್ಯಾಂಕಿನಲ್ಲಿ ಅಡವಿಟ್ಟಿದ್ದಾಳೆ ಎಂದು ತಿಳಿಯಿತು.",
        "ನನ್ನ ಮದುವೆಯ {gold} ಬೆಲೆಯ ಬಂಗಾರವನ್ನು ಅತ್ತೆ-ಮಾವ ಅಡವಿಟ್ಟಿದ್ದಾರೆ."],
      "ro": [
        "Nanna {gold} beleya bangaravannu atte adavittiddale, nanage kelade.",
        "Atte nanna {gold} beleya chinnavannu bankinalli adavittiddale endu tiliyitu.",
        "Nanna maduveya {gold} beleya bangaravannu atte-mava adavittiddare."]},
    "core2": {"kn": [
        "ನಾನು ಕೇಳಿದಾಗ ಅದು ಮನೆ ಬಂಗಾರ, ನಿನಗಿಲ್ಲ ಎಂದು ಹೇಳುತ್ತಾರೆ.",
        "ವಾಪಸ್ ಕೇಳಿದರೆ ಅತ್ತೆ ಕೊಡಲು ನಿರಾಕರಿಸುತ್ತಾಳೆ.",
        "ಚಿನ್ನ ಬಿಡಿಸಿಕೊಡಿ ಎಂದು ಕೇಳಿದರೆ ಅವರು ಒಪ್ಪುತ್ತಿಲ್ಲ."],
      "ro": [
        "Nanu kelidaga adu mane bangara, ninagilla endu heluttare.",
        "Vapas kelidare atte kodalu nirakarisuttalu.",
        "Chinna bidisikodi endu kelidare avaru oppauttilla."]},
    "want": {"kn": [
        "ಅಡವಿಟ್ಟ ನನ್ನ ಬಂಗಾರ ವಾಪಸ್ ಸಿಗಬಹುದೇ?",
        "ನನ್ನ ಚಿನ್ನವನ್ನು ಬಿಡಿಸಿ ಕೊಡಬೇಕು ಎಂದು ಕೇಳಬಹುದೇ?",
        "ಅಡವಿಟ್ಟ ಬಂಗಾರದ ದುಡ್ಡು ನನಗೆ ಸಿಗಬೇಕಲ್ಲವೇ?"],
      "ro": [
        "Adavitta nanna bangara vapas sigabahuda?",
        "Nanna chinnavannu bidisi kodabeku endu kelabahude?",
        "Adavitta bangarada duddu nanage sigabekallave?"]},
  },
  slot_dims=[("gold", [3, 5, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Mortgaged gold redeemed or its value back.",
        "relief": "redemption of mortgaged gold"})

A("STR-08", "joint_property_stridhan",
  sections=["hma-27"],
  proceedings=[PR("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
                  "Divorce pending; joint savings asked inside it.")],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "contributed to joint savings"),
          P("P2", "spouse", "husband", "male", "adult", "holds the savings")],
  facts=[F("joint_property_claim", "P1", "PR1", "positive", "want",
           "Joint-property claim by P1, bound to PR1."),
         F("proceeding_pending_hma", "P1", "PR1", "positive", "core1",
           "Pending proceeding, bound to PR1.")],
  units={
    "core1": {"kn": [
        "ನಮ್ಮ ವಿಚ್ಛೇದನ ಕೇಸ್ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ.",
        "ವಿಚ್ಛೇದನ ಕೇಸ್ ನಡೆಯುತ್ತಿದೆ, ಆಸ್ತಿ ಬಗ್ಗೆಯೂ ಅದರಲ್ಲೇ ಕೇಳಬೇಕು.",
        "ನಾನು ವಿಚ್ಛೇದನ ಕೇಸ್ ಹಾಕಿದ್ದೇನೆ, ಅದು ಈಗ ನಡೆಯುತ್ತಿದೆ."],
      "ro": [
        "Namma vichhedana case court nalli nadeyuttide.",
        "Vichhedana case nadeyuttide, asti baggeyu adaralle kelabeku.",
        "Nanu vichhedana case hakiddene, adu ega nadeyuttide."]},
    "core2": {"kn": [
        "ಮದುವೆಯಾದ ಮೇಲೆ ನಾವಿಬ್ಬರೂ ಸೇರಿ {amount} ಉಳಿಸಿದೆವು, ಅದು ಗಂಡನ ಹೆಸರಿನ ಖಾತೆಯಲ್ಲಿದೆ.",
        "ನಮ್ಮ ಜಂಟಿ ಉಳಿತಾಯ {amount} ಗಂಡನ ಖಾತೆಯಲ್ಲಿದೆ, ನಾನೂ ಅದಕ್ಕೆ ದುಡ್ಡು ಹಾಕಿದ್ದೇನೆ.",
        "ಉಳಿತಾಯದ ದುಡ್ಡು {amount} ಇದೆ, ಅದರಲ್ಲಿ ನನ್ನ ಪಾಲೂ ಇದೆ."],
      "ro": [
        "Maduveyada mele navibbaru seri {amount} ulisidevu, adu gandana hesarina khateyallide.",
        "Namma janti ulitaya {amount} gandana khateyallide, nanu adakke duddu hakiddene.",
        "Ulitayada duddu {amount} ide, adaralli nanna palu ide."]},
    "want": {"kn": [
        "ಜಂಟಿ ಉಳಿತಾಯದಲ್ಲಿ ನನ್ನ ಪಾಲು ನನಗೆ ಸಿಗಬೇಕು.",
        "ಉಳಿತಾಯದ ದುಡ್ಡಿನಲ್ಲಿ ನನ್ನ ಪಾಲು ಹೇಗೆ ಸಿಗುತ್ತದೆ?",
        "ನಮ್ಮ ಉಳಿತಾಯವನ್ನು ಹಂಚುವಾಗ ನನ್ನ ಪಾಲು ಕೊಡಬೇಕು."],
      "ro": [
        "Janti ulitayadalli nanna palu nanage sigabeku.",
        "Ulitayada duddinali nanna palu hege siguttade?",
        "Namma ulitayavannu hanchuvaga nanna palu kodabeku."]},
  },
  slot_dims=[("amount", ["5000", "8000", "10000", "15000"]), ("city", [0, 1, 2])],
  want={"proceeding_id": "PR1", "summary": "Her share of the joint savings.",
        "relief": "share of joint savings"})

A("STR-09", "joint_property_stridhan",
  sections=["bns-316", "pwdva-17", "pwdva-18"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "thrown out, gold inside"),
          P("P2", "spouse", "husband", "male", "adult", "threw her out, holds gold")],
  facts=[F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "Lockout by P2 against P1."),
         F("stridhan_claim", "P1", None, "positive", "core2",
           "Stridhan (gold left inside) claimed by P1."),
         F("residence_claim", "P1", None, "positive", "want",
           "Residence claimed by P1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿದನು, {duration_m} ಆಯಿತು.",
        "{duration_m} ಹಿಂದೆ ಗಂಡ ಬಾಗಿಲು ಬೀಗ ಹಾಕಿ ನನ್ನನ್ನು ಒಳಗೆ ಬಿಡಲಿಲ್ಲ.",
        "{duration_m} ಹಿಂದೆ ನನ್ನ ಗಂಡ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಹೊರಹಾಕಿದನು, ನಾನು ತವರು ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ."],
      "ro": [
        "Nanna ganda nannannu maneyinda horahakidanu, {duration_m} ayitu.",
        "{duration_m} hinde Ganda bagilu beega haki nannannu olage bidalilla.",
        "{duration_m} hinde Nanna ganda nannannu maneyinda horahakidanu, nanu tavaru maneyalli iddene."]},
    "core2": {"kn": [
        "ನನ್ನ {gold} ಬೆಲೆಯ ಚಿನ್ನ ಮನೆಯೊಳಗೇ ಇದೆ, ಗಂಡ ಅದನ್ನು ವಾಪಸ್ ಕೊಡುತ್ತಿಲ್ಲ.",
        "ನನ್ನ {gold} ಬೆಲೆಯ ಬಂಗಾರ ಮನೆಯಲ್ಲಿ ಉಳಿದಿದೆ, ಕೇಳಿದರೆ ಗಂಡ ಕೊಡುತ್ತಿಲ್ಲ.",
        "ಮದುವೆಯ {gold} ಬೆಲೆಯ ಚಿನ್ನ ಮನೆಯೊಳಗಿದೆ, ಅದನ್ನು ತೆಗೆದುಕೊಳ್ಳಲು ಬಿಡುತ್ತಿಲ್ಲ."],
      "ro": [
        "Nanna {gold} beleya chinna maneyolage ide, ganda adannu vapas koduttilla.",
        "Nanna {gold} beleya bangara maneyalli ulidide, kelidare ganda koduttilla.",
        "Maduveya {gold} beleya chinna maneyolagide, adannu tegedukollalu biduttilla."]},
    "want": {"kn": [
        "ನಾನು ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಿ ನನ್ನ ಚಿನ್ನವನ್ನೂ ತೆಗೆದುಕೊಳ್ಳಲು ಬಯಸುತ್ತೇನೆ.",
        "ಮನೆಗೆ ಹಿಂದಿರುಗಿ ನನ್ನ ಬಂಗಾರವನ್ನು ಪಡೆಯಬೇಕು.",
        "ನನ್ನ ಮನೆ ಮತ್ತು ನನ್ನ ಚಿನ್ನ ಎರಡೂ ನನಗೆ ಬೇಕು."],
      "ro": [
        "Nanu manege vapas hogi nanna chinnavannu tegedukollalu bayasuttene.",
        "Manege hindirugi nanna bangaravannu padeyabeku.",
        "Nanna mane mattu nanna chinna eradu nanage beku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("gold", [3, 5, 8])],
  want={"proceeding_id": None, "summary": "Return home and recover gold left inside.",
        "relief": "return home and recover gold"})

# ===========================================================================
# CUSTODY cluster (9 archetypes)
# ===========================================================================
A("CUS-01", "custody_welfare",
  sections=["gwa-1890", "hmga-1956-s6", "welfare-principle"],
  people=[P("P1", "speaker_claimant", "mother", "female", "adult", "child lives with her"),
          P("P2", "spouse", "father", "male", "adult", "threatens to take child; shouts"),
          P("P3", "child", "daughter", "female", "child_age", "settled in nursery near mother, scared of father's shouting")],
  facts=[F("custody_claim", "P1", None, "positive", "want",
           "Custody claimed by P1 for P3."),
         F("minor_child", "P3", None, "positive", "core2",
           "Implicit minor mention — age is the only signal; person entry makes it explicit."),
         F("child_safety_risk", "P2", None, "positive", "core2",
           "Welfare trigger: fear of P2."),
         F("child_fact", "P3", None, "positive", "core1",
           "Child P3 lives with P1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡನಿಂದ ಬೇರೆಯಾಗಿ {duration_y} ಆಯಿತು, ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆಯೇ ಇದ್ದಾಳೆ.",
        "{duration_y}ದಿಂದ ನಾನು ಗಂಡನಿಂದ ಬೇರೆಯಾಗಿದ್ದೇನೆ, ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆ ವಾಸವಾಗಿದ್ದಾಳೆ.",
        "{duration_y}ದಿಂದ ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾಳೆ, ಗಂಡ ಬೇರೆ ಇದ್ದಾನೆ."],
      "ro": [
        "Nanna gandaninda bereyagi {duration_y} ayitu, nanna {child_age} varshada {child} nanna joteye iddale.",
        "{duration_y}inda nanu gandaninda bereyagiddene, nanna {child_age} varshada {child} nanna jote vasavagiddale.",
        "{duration_y}inda nanna {child_age} varshada {child} nanna joteyalle iddale, ganda bere iddane."]},
    "core2": {"kn": [
        "ಈಗ ಅವನು {child}ಳನ್ನು ತೆಗೆದುಕೊಂಡು ಹೋಗುತ್ತೇನೆ ಎಂದು ಹೇಳುತ್ತಿದ್ದಾನೆ, ಅವಳು ಅವನು ಕೂಗಿದಾಗ ಹೆದರುತ್ತಾಳೆ.",
        "ಗಂಡ {child}ಳನ್ನು ಕರೆದುಕೊಂಡು ಹೋಗುತ್ತೇನೆ ಎನ್ನುತ್ತಾನೆ, ಅವಳು ಅವನಿಗೆ ಹೆದರುತ್ತಾಳೆ.",
        "ಅವನು ಶಾಲೆಯ ಹತ್ತಿರ ಬಂದು {child}ಳನ್ನು ಕರೆದುಕೊಂಡು ಹೋಗುತ್ತೇನೆ ಎಂದು ಬೆದರಿಸುತ್ತಾನೆ."],
      "ro": [
        "Ega avanu {child}lannu tegedukondu hoguttene endu heluttiddane, avalu avanu koogidaga hedaruttalu.",
        "Ganda {child}lannu karedukonddu hoguttene ennutane, avalu avanige hedaruttalu.",
        "Avanu shaleya hattira bandu {child}lannu karedukonddu hoguttene endu bedarisuttane."]},
    "want": {"kn": [
        "ನನ್ನ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ.",
        "{child} ನನ್ನ ಬಳಿಯೇ ಇರಬೇಕು, ಅವಳನ್ನು ನನಗೆ ಕೊಡಿ.",
        "ನನ್ನ {child} ನನ್ನ ಜೊತೆ ಇರಬೇಕು, ಅವಳು ನನ್ನ ಬಳಿಯೇ ಬೆಳೆಯಬೇಕು."],
      "ro": [
        "Nanna {child} nanna joteyalle irabekendu nanu bayasuttene.",
        "{child} nanna baliye irabeku, avalannu nanage kodi.",
        "Nanna {child} nanna jote irabeku, avalu nanna baliye beleyabeku."]},
    "distractor": {"kn": [
        "ನನಗೆ ದುಡ್ಡು ಬೇಡ, {child} ಮಾತ್ರ ಬೇಕು.",
        "ನಾನು ಹಣ ಕೇಳುತ್ತಿಲ್ಲ, {child} ನನ್ನ ಜೊತೆ ಇರಬೇಕು ಅಷ್ಟೇ."],
      "ro": [
        "Nanage duddu beda, {child} matra beku.",
        "Nanu hana keluttilla, {child} nanna jote irabeku ashte."]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("child_age", [3, 4, 5])],
  want={"proceeding_id": None, "summary": "Daughter to stay with the mother.",
        "relief": "custody of daughter"},
  pair="P-CUS-MENTION")

A("CUS-02", "custody_welfare",
  sections=["bnss-144"],
  rejected="gwa-1890",
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "no income stated"),
          P("P2", "spouse", "husband", "male", "adult", "left, gives no money"),
          P("P3", "child", "daughter", "female", "child_age", "lives with mother")],
  facts=[F("money_fact", "P2", None, "positive", "core1",
           "P2 gives no money."),
         F("custody_claim", "P1", None, "negative", "core2",
           "Custody explicitly NOT asked — mention-vs-request, bound to P1/P3."),
         F("child_maintenance_only", "P1", None, "positive", "want",
           "Money is for children + self, not a custody claim.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ {duration_y} ಹಿಂದೆ ನಮ್ಮನ್ನು ಬಿಟ್ಟು ಹೋದನು, ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ.",
        "ಗಂಡ ಮನೆಯನ್ನು ಬಿಟ್ಟು ಹೋದನು, {duration_y}ದಿಂದ ಒಂದೂ ರೂಪಾಯಿ ಕೊಟ್ಟಿಲ್ಲ.",
        "ನನ್ನ ಗಂಡ {duration_y} ಹಿಂದೆ ಹೊರಟು ಹೋದನು, ಮನೆಗೆ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ."],
      "ro": [
        "Nanna ganda {duration_y} hinde nammannu bittu hodanu, duddu koduttilla.",
        "Ganda maneyannu bittu hodanu, {duration_y}inda ondu rupayi kottilla.",
        "Nanna ganda {duration_y} hinde horatu hodanu, manege duddu baruttilla."]},
    "core2": {"kn": [
        "ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾಳೆ, ಅವಳು ಎಲ್ಲಿ ಇರಬೇಕು ಎಂದು ನಾನು ಕೇಳುತ್ತಿಲ್ಲ.",
        "ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಬಳಿಯೇ ಇದ್ದಾಳೆ, ಅದು ಸರಿ ಆಗಿದೆ, ಅದರ ಬಗ್ಗೆ ನನಗೆ ಏನೂ ಬೇಡ.",
        "ಅವನು ನನ್ನ {child_age} ವರ್ಷದ {child}ಳನ್ನು ಕೇಳಿಲ್ಲ, ನಾನೂ ಅವಳ ಬಗ್ಗೆ ಕೋರ್ಟ್‌ನಲ್ಲಿ ಕೇಳುತ್ತಿಲ್ಲ."],
      "ro": [
        "Nanna {child_age} varshada {child} nanna joteyalle iddale, avalu elli irabeku endu nanu keluttilla.",
        "Nanna {child_age} varshada {child} nanna baliye iddale, adu sari agide, adara bagge nanage enu beda.",
        "Avanu nanna {child_age} varshada {child}lannu kelilla, nanu avala bagge court nalli keluttilla."]},
    "want": {"kn": [
        "ನನಗೆ {child}ಳಿಗಾಗಿ ಮತ್ತು ನನಗಾಗಿ ತಿಂಗಳ ದುಡ್ಡು ಮಾತ್ರ ಬೇಕು.",
        "ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು, ಮಕ್ಕಳ ಖರ್ಚಿಗಾಗಿ ಮತ್ತು ಮನೆ ಖರ್ಚಿಗಾಗಿ.",
        "ನನಗೆ ದುಡ್ಡು ಬೇಕು ಅಷ್ಟೇ, ಬೇರೆ ಏನೂ ಬೇಡ."],
      "ro": [
        "Nanage {child}ligagi mattu nanagagi tingala duddu matra beku.",
        "Tingalige duddu beku, makkalau kharchigagi mattu mane kharchigagi.",
        "Nanage duddu beku ashte, bere enu beda."]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("child_age", [3, 4, 5])],
  want={"proceeding_id": None, "summary": "Monthly money only for herself and her daughter.",
        "relief": "monthly maintenance for family"},
  pair="P-CUS-MENTION")

A("CUS-03", "custody_welfare",
  sections=["gwa-1890", "welfare-principle"],
  people=[P("P1", "speaker_claimant", "maternal grandmother", "female", "senior", "child lives with her after daughter's death"),
          P("P2", "parent", "father", "male", "adult", "wants to take the child"),
          P("P3", "child", "grandson", "male", "child_age", "lives with grandmother")],
  facts=[F("custody_claim", "P1", None, "positive", "want",
           "Custody claimed by P1 (grandmother) for P3 — claimant is NOT a parent."),
         F("minor_child", "P3", None, "positive", "core1",
           "Child is a minor.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಮಗಳು ತೀರಿಕೊಂಡಳು, ಅವಳ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆ ಇದ್ದಾನೆ.",
        "ನನ್ನ ಮಗಳು ಇಲ್ಲವಾದ ಮೇಲೆ ಅವಳ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆಯಲ್ಲೇ ವಾಸವಾಗಿದ್ದಾನೆ.",
        "ನನ್ನ ಮಗಳು ತೀರಿಕೊಂಡ ಮೇಲೆ {child_age} ವರ್ಷದ ಮೊಮ್ಮಗ ನನ್ನ ಬಳಿಯೇ ಇದ್ದಾನೆ."],
      "ro": [
        "Nanna magalu teerikondalu, avala {child_age} varshada maga nanna jote iddane.",
        "Nanna magalu illavada mele avala {child_age} varshada maga nanna joteyalle vasavagiddane.",
        "Nanna magalu teerikonda mele {child_age} varshada mommaga nanna baliye iddane."]},
    "core2": {"kn": [
        "ಅವನ ತಂದೆ ಮಗುವನ್ನು ತೆಗೆದುಕೊಂಡು ಹೋಗುತ್ತೇನೆ ಎಂದು ಹೇಳುತ್ತಿದ್ದಾನೆ.",
        "ತಂದೆ ಮಗುವನ್ನು ಕರೆದುಕೊಂಡು ಹೋಗುತ್ತೇನೆ ಎನ್ನುತ್ತಾನೆ, ಮಗು ಹೋಗಲು ಬಯಸುತ್ತಿಲ್ಲ.",
        "ಅಪ್ಪ ಮಗುವನ್ನು ತೆಗೆದುಕೊಂಡು ಹೋಗಲು ಬಂದನು, ಮಗು ನನ್ನನ್ನು ಬಿಟ್ಟು ಹೋಗಲು ಅಳುತ್ತಿದೆ."],
      "ro": [
        "Avana tande maguvannu tegedukondu hoguttene endu heluttiddane.",
        "Tande maguvannu karedukonddu hoguttene ennutane, magu hogalu bayasuttilla.",
        "Appa maguvannu tegedukondu hogalu bandanu, magu nannannu bittu hogalu aluttide."]},
    "want": {"kn": [
        "ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ.",
        "ಮೊಮ್ಮಗ ನನ್ನ ಬಳಿಯೇ ಇರಬೇಕು, ಅವನನ್ನು ನನಗೆ ಕೊಡಿ.",
        "ಮಗು ನನ್ನ ಜೊತೆ ಇರಬೇಕು, ನಾನು ಅವನನ್ನು ನೋಡಿಕೊಳ್ಳುತ್ತೇನೆ."],
      "ro": [
        "Magu nanna joteyalle irabekendu nanu bayasuttene.",
        "Mommaga nanna baliye irabeku, avanannu nanage kodi.",
        "Magu nanna jote irabeku, nanu avanannu nodikolluttene."]},
  },
  slot_dims=[("child_age", [6, 7, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Grandson to stay with the grandmother.",
        "relief": "custody of grandson"},
  child_sex="male")

A("CUS-04", "custody_welfare",
  sections=["gwa-1890", "welfare-principle"],
  people=[P("P1", "speaker_claimant", "father", "male", "adult", "child lives with him"),
          P("P2", "spouse", "mother", "female", "adult", "left the child, lives elsewhere"),
          P("P3", "child", "son", "male", "child_age", "lives with father, goes to school nearby")],
  facts=[F("custody_claim", "P1", None, "positive", "want",
           "Custody claimed by P1 (father) for P3."),
         F("minor_child", "P3", None, "positive", "core1",
           "Child is a minor."),
         F("child_fact", "P3", None, "positive", "core1",
           "Child P3 lives with P1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಹೆಂಡತಿ {duration_m} ಹಿಂದೆ ಮಗುವನ್ನು ಬಿಟ್ಟು ಹೋದಳು, ನನ್ನ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆಯೇ ಇದ್ದಾನೆ.",
        "{duration_m} ಹಿಂದೆ ಹೆಂಡತಿ ಮನೆಯನ್ನು ಬಿಟ್ಟು ಹೋದಳು, ನನ್ನ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆ ಇದ್ದಾನೆ.",
        "{duration_m}ದಿಂದ ನನ್ನ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆಯಲ್ಲೇ ವಾಸವಾಗಿದ್ದಾನೆ, ಅವನ ತಾಯಿ ಬೇರೆ ಇದ್ದಾಳೆ."],
      "ro": [
        "Nanna hendati {duration_m} hinde maguvannu bittu hodalu, nanna {child_age} varshada maga nanna joteye iddane.",
        "{duration_m} hinde hendati maneyannu bittu hodalu, nanna {child_age} varshada maga nanna jote iddane.",
        "{duration_m}inda nanna {child_age} varshada maga nanna joteyalle vasavagiddane, avana tayi bere iddale."]},
    "core2": {"kn": [
        "ಮಗ ಇಲ್ಲೇ ಶಾಲೆಗೆ ಹೋಗುತ್ತಾನೆ, ಅವನ ಸ್ನೇಹಿತರು ಇಲ್ಲೇ ಇದ್ದಾರೆ.",
        "ಅವನು ಶಾಲೆಯಲ್ಲಿ ಚೆನ್ನಾಗಿ ಓದುತ್ತಾನೆ, ಅವನ ಜೀವನ ಇಲ್ಲೇ ಸರಿ ಆಗಿದೆ.",
        "ಮಗ ನನ್ನ ಜೊತೆ ಇರಲು ತುಂಬಾ ಖುಷಿಯಾಗಿದ್ದಾನೆ, ಅವನು ಹೋಗಲು ಬಯಸುತ್ತಿಲ್ಲ."],
      "ro": [
        "Maga ille shalege hoguttane, avana snehitaru ille iddare.",
        "Avanu shaleyalli chennagi oduttane, avana jeevana ille sari agide.",
        "Maga nanna jote iralu tumba khushiyagiddane, avanu hogalu bayasuttilla."]},
    "want": {"kn": [
        "ನನ್ನ ಮಗ ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ.",
        "ಮಗನನ್ನು ನನಗೆ ಕೊಡಬೇಕು, ಅವನು ನನ್ನ ಜೊತೆ ಇರಬೇಕು.",
        "ನನ್ನ ಮಗ ನನ್ನ ಬಳಿಯೇ ಬೆಳೆಯಬೇಕು."],
      "ro": [
        "Nanna maga nanna joteyalle irabekendu nanu bayasuttene.",
        "Maganannu nanage kodabeku, avanu nanna jote irabeku.",
        "Nanna maga nanna baliye beleyabeku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("child_age", [7, 8, 10])],
  want={"proceeding_id": None, "summary": "Son to stay with the father.",
        "relief": "custody of son"},
  child_sex="male")

A("CUS-05", "custody_welfare",
  sections=["hma-26", "gwa-1890", "welfare-principle"],
  proceedings=[PR("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
                  "Divorce pending; custody asked inside it.")],
  people=[P("P1", "speaker_claimant", "mother", "female", "adult", "asks custody inside divorce case"),
          P("P2", "spouse", "father", "male", "adult", "respondent in divorce case"),
          P("P3", "child", "daughter", "female", "child_age", "lives with mother")],
  facts=[F("custody_claim", "P1", "PR1", "positive", "want",
           "Custody claimed by P1 for P3, bound to PR1."),
         F("proceeding_pending_hma", "P1", "PR1", "positive", "core1",
           "Divorce proceeding pending, bound to PR1."),
         F("minor_child", "P3", "PR1", "positive", "core2",
           "Child is a minor.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸ್ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ.",
        "ನಮ್ಮ ವಿಚ್ಛೇದನ ಕೇಸ್ ಈಗ ಕೋರ್ಟ್‌ನಲ್ಲಿ ಇದೆ.",
        "ವಿಚ್ಛೇದನ ಕೇಸ್ ನಡೆಯುತ್ತಿದೆ, ಅದರಲ್ಲೇ ಮಕ್ಕಳ ಬಗ್ಗೆಯೂ ಕೇಳಬೇಕು."],
      "ro": [
        "Nanna vichhedana case court nalli nadeyuttide.",
        "Namma vichhedana case ega court nalli ide.",
        "Vichhedana case nadeyuttide, adaralle makkalau baggeyu kelabeku."]},
    "core2": {"kn": [
        "ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾಳೆ, ಅವಳು ಶಾಲೆಗೆ ಇಲ್ಲೇ ಹೋಗುತ್ತಾಳೆ.",
        "ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆ ಇದ್ದಾಳೆ, ಅವಳ ಓದು ಇಲ್ಲೇ ನಡೆಯುತ್ತಿದೆ.",
        "ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಬಳಿಯೇ ಬೆಳೆಯುತ್ತಿದ್ದಾಳೆ, ಅವಳಿಗೆ ಇಲ್ಲೇ ಎಲ್ಲಾ ಸರಿ ಇದೆ."],
      "ro": [
        "Nanna {child_age} varshada {child} nanna joteyalle iddale, avalu shalege ille hoguttalu.",
        "Nanna {child_age} varshada {child} nanna jote iddale, avala odu ille nadeyuttide.",
        "Nanna {child_age} varshada {child} nanna baliye beleyuttiddale, avalige ille ella sari ide."]},
    "want": {"kn": [
        "ವಿಚ್ಛೇದನ ಕೇಸ್‌ನಲ್ಲಿ ನನ್ನ {child}ಳನ್ನು ನನಗೆ ಕೊಡಬೇಕು.",
        "ಕೇಸ್‌ನಲ್ಲಿ {child} ನನ್ನ ಜೊತೆ ಇರಬೇಕೆಂದು ಕೇಳುತ್ತಿದ್ದೇನೆ.",
        "ನನ್ನ {child} ನನ್ನ ಬಳಿಯೇ ಇರಬೇಕು, ಕೋರ್ಟ್ ಹಾಗೆ ಹೇಳಬೇಕು."],
      "ro": [
        "Vichhedana case nalli nanna {child}lannu nanage kodabeku.",
        "Case nalli {child} nanna jote irabekendu keluttiddene.",
        "Nanna {child} nanna baliye irabeku, court hage helabeku."]},
  },
  slot_dims=[("child_age", [5, 7, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": "PR1", "summary": "Custody of daughter decided inside the divorce case.",
        "relief": "custody of daughter in divorce case"})

A("CUS-06", "custody_welfare",
  sections=["gwa-1890", "welfare-principle"],
  people=[P("P1", "speaker_claimant", "mother", "female", "adult", "teenager wants to live with her"),
          P("P2", "spouse", "father", "male", "adult", "wants teenager to live with him"),
          P("P3", "child", "daughter", "female", "child_age", "old enough to state a preference")],
  facts=[F("custody_claim", "P1", None, "positive", "want",
           "Custody claimed by P1 for P3."),
         F("minor_child", "P3", None, "positive", "core1",
           "P3 is a minor (teenager)."),
         F("child_fact", "P3", None, "positive", "core2",
           "P3 told the family she wants to live with P1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆ ಇರಲು ಬಯಸುತ್ತಿದ್ದಾಳೆ.",
        "ನನ್ನ {child_age} ವರ್ಷದ {child} ತಾನೇ ಹೇಳುತ್ತಿದ್ದಾಳೆ, ಅಮ್ಮನ ಜೊತೆ ಇರುತ್ತೇನೆ ಎಂದು.",
        "ನನ್ನ {child_age} ವರ್ಷದ ಮಗಳು ದೊಡ್ಡವಳಾಗಿದ್ದಾಳೆ, ಅವಳು ತಾನೇ ನಿರ್ಧಾರ ಮಾಡಬಲ್ಲಳು."],
      "ro": [
        "Nanna {child_age} varshada {child} nanna jote iralu bayasuttiddale.",
        "Nanna {child_age} varshada {child} tane heluttiddale, ammana jote iruttene endu.",
        "Nanna {child_age} varshada magalu doddavallagiddale, avalu tane nirdhara madaballalu."]},
    "core2": {"kn": [
        "ಅವಳು ಶಾಲೆಯಲ್ಲಿ ಚೆನ್ನಾಗಿ ಓದುತ್ತಿದ್ದಾಳೆ, ಅವಳ ಸ್ನೇಹಿತರು ಇಲ್ಲೇ ಇದ್ದಾರೆ.",
        "{child}ಳಿಗೆ ಇಲ್ಲೇ ಎಲ್ಲಾ ಸರಿ ಇದೆ, ಅವಳು ಹೋಗಲು ಬಯಸುತ್ತಿಲ್ಲ.",
        "ಅವಳು ತಂದೆಯ ಬಳಿ ಹೋಗಲು ಹೆದರುತ್ತಿದ್ದಾಳೆ, ಅಮ್ಮನ ಜೊತೆ ಇರಲು ಬಯಸುತ್ತಿದ್ದಾಳೆ."],
      "ro": [
        "Avalu shaleyalli chennagi oduttiddale, avala snehitaru ille iddare.",
        "{child}lige ille ella sari ide, avalu hogalu bayasuttilla.",
        "Avalu tandeya bali hogalu hedaruttiddale, ammana jote iralu bayasuttiddale."]},
    "want": {"kn": [
        "ನನ್ನ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ.",
        "{child}ಳ ಆಸೆಯನ್ನು ಕೇಳಿ ಅವಳನ್ನು ನನಗೆ ಕೊಡಬೇಕು.",
        "ನನ್ನ {child} ನನ್ನ ಬಳಿಯೇ ಇರಬೇಕು."],
      "ro": [
        "Nanna {child} nanna joteyalle irabekendu nanu bayasuttene.",
        "{child}la aaseyannu keli avalannu nanage kodabeku.",
        "Nanna {child} nanna baliye irabeku."]},
  },
  slot_dims=[("child_age", [13, 14, 15, 16]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Teenage daughter to live with the mother, per her stated wish.",
        "relief": "custody of teenage daughter"})

A("CUS-07", "custody_welfare",
  sections=["gwa-1890", "welfare-principle", "bnss-144"],
  people=[P("P1", "speaker_claimant", "mother", "female", "adult", "no income, child with her"),
          P("P2", "spouse", "father", "male", "adult", "pays nothing"),
          P("P3", "child", "son", "male", "child_age", "school-going, lives with mother")],
  facts=[F("custody_claim", "P1", None, "positive", "want",
           "Custody claimed by P1 for P3."),
         F("school_fees_fact", "P3", None, "positive", "core2",
           "School fees needed for P3."),
         F("child_maintenance_only", "P1", None, "positive", "core2",
           "Money asked only for the child's schooling."),
         F("minor_child", "P3", None, "positive", "core1",
           "Child is a minor.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾನೆ, ಗಂಡ ನಮ್ಮನ್ನು ಬಿಟ್ಟು ಹೋದನು.",
        "ಗಂಡ ಮನೆಯನ್ನು ಬಿಟ್ಟು ಹೋದನು, ನನ್ನ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆ ಇದ್ದಾನೆ.",
        "ನನ್ನ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಬಳಿಯೇ ವಾಸವಾಗಿದ್ದಾನೆ, ಅವನ ತಂದೆ ಬೇರೆ ಇದ್ದಾನೆ."],
      "ro": [
        "Nanna {child_age} varshada maga nanna joteyalle iddane, ganda nammannu bittu hodanu.",
        "Ganda maneyannu bittu hodanu, nanna {child_age} varshada maga nanna jote iddane.",
        "Nanna {child_age} varshada maga nanna baliye vasavagiddane, avana tande bere iddane."]},
    "core2": {"kn": [
        "ಮಗನ ಶಾಲಾ ಶುಲ್ಕ ಕಟ್ಟಲು ದುಡ್ಡು ಬೇಕು, ಗಂಡ ಒಂದೂ ರೂಪಾಯಿ ಕೊಡುತ್ತಿಲ್ಲ.",
        "ಶಾಲೆ ಫೀಸ್‌ಗೆ ದುಡ್ಡು ಬೇಕು, ನನಗೆ ಕೆಲಸ ಇಲ್ಲ.",
        "ಮಗನ ಓದಿಗಾಗಿ ಮಾತ್ರ ದುಡ್ಡು ಬೇಕು, ನನಗಾಗಿ ಬೇಡ."],
      "ro": [
        "Magana shala shulka kattalu duddu beku, ganda ondu rupayi koduttilla.",
        "Shale fees ge duddu beku, nanage kelasa illa.",
        "Magana odigagi matra duddu beku, nanagagi beda."]},
    "want": {"kn": [
        "ನನ್ನ ಮಗ ನನ್ನ ಜೊತೆ ಇರಬೇಕು, ಅವನ ಶಾಲಾ ಖರ್ಚಿಗೆ ದುಡ್ಡು ಬೇಕು.",
        "ಮಗನ ಪಾಲನೆ ನನಗೆ ಬೇಕು, ಜೊತೆಗೆ ಶಾಲಾ ಫೀಸ್‌ಗೆ ದುಡ್ಡು ಬೇಕು.",
        "ಮಗ ನನ್ನ ಬಳಿಯೇ ಇರಬೇಕು, ಅವನ ಓದಿಗೆ ದುಡ್ಡು ಕೊಡಬೇಕು."],
      "ro": [
        "Nanna maga nanna jote irabeku, avana shala kharchige duddu beku.",
        "Magana paalane nanage beku, jotege shala fees ge duddu beku.",
        "Maga nanna baliye irabeku, avana odige duddu kodabeku."]},
  },
  slot_dims=[("child_age", [6, 7, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Son stays with mother; school fees paid.",
        "relief": "custody of son and school fees"},
  child_sex="male")

A("CUS-08", "custody_welfare",
  sections=["gwa-1890", "welfare-principle"],
  rejected="hma-26",
  people=[P("P1", "speaker_claimant", "mother", "female", "adult", "child unsafe with father"),
          P("P2", "spouse", "father", "male", "adult", "drinks, beats the child"),
          P("P3", "child", "daughter", "female", "child_age", "beaten by father, scared")],
  facts=[F("child_safety_risk", "P2", None, "positive", "core2",
           "Child safety risk from P2."),
         F("violence", "P2", None, "positive", "core1",
           "Violence by P2 against P3."),
         F("custody_claim", "P1", None, "positive", "want",
           "Custody claimed by P1 for P3."),
         F("minor_child", "P3", None, "positive", "core1",
           "Child is a minor.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ಕುಡಿದು ಬಂದು ನಮ್ಮ {child_age} ವರ್ಷದ {child}ಳನ್ನೂ ಹೊಡೆಯುತ್ತಾನೆ.",
        "ಗಂಡ ನನ್ನ {child_age} ವರ್ಷದ ಮಗುವನ್ನೂ ಹೊಡೆಯುತ್ತಾನೆ, ಅವಳು ತುಂಬಾ ಹೆದರುತ್ತಿದ್ದಾಳೆ.",
        "ನನ್ನ ಗಂಡ ಕೋಪದಲ್ಲಿ ನನ್ನ {child_age} ವರ್ಷದ {child}ಳಿಗೆ ಹೊಡೆಯುತ್ತಾನೆ, ಅವಳಿಗೆ ಗಾಯವಾಗಿದೆ."],
      "ro": [
        "Nanna ganda kudidu bandu namma {child_age} varshada {child}lannu hodeyuttane.",
        "Ganda nanna {child_age} varshada maguvannu hodeyuttane, avalu tumba hedaruttiddale.",
        "Nanna ganda kopadalli nanna {child_age} varshada {child}lige hodeyuttane, avalige gayavagide."]},
    "core2": {"kn": [
        "ಮನೆಯಲ್ಲಿ ನನ್ನ {child}ಗೆ ಸುರಕ್ಷತೆ ಇಲ್ಲ, ಅವಳು ರಾತ್ರಿ ಅಳುತ್ತಾಳೆ.",
        "{child} ಶಾಲೆಗೆ ಹೋಗಲು ಹೆದರುತ್ತಾಳೆ, ಮನೆಯಲ್ಲಿ ಅವಳಿಗೆ ಅಪಾಯವಿದೆ.",
        "ನನ್ನ {child} ಸುರಕ್ಷಿತವಾಗಿಲ್ಲ, ಅವಳನ್ನು ರಕ್ಷಿಸಬೇಕು."],
      "ro": [
        "Maneyalli nanna {child}ge surakshate illa, avalu ratri aluttalu.",
        "{child} shalege hogalu hedaruttalu, maneyalli avalige apayavide.",
        "Nanna {child} surakshitavagilla, avalannu rakshisabeku."]},
    "want": {"kn": [
        "ನನ್ನ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು, ಅವಳು ಸುರಕ್ಷಿತವಾಗಿರಬೇಕು.",
        "{child}ಳನ್ನು ನನಗೆ ಕೊಡಬೇಕು, ಅವಳು ತಂದೆಯ ಬಳಿ ಸುರಕ್ಷಿತವಾಗಿಲ್ಲ.",
        "ನನ್ನ {child} ನನ್ನ ಬಳಿಯೇ ಇರಬೇಕು, ಅವಳಿಗೆ ರಕ್ಷಣೆ ಬೇಕು."],
      "ro": [
        "Nanna {child} nanna joteyalle irabeku, avalu surakshitavagirabeku.",
        "{child}lannu nanage kodabeku, avalu tandeya bali surakshitavagilla.",
        "Nanna {child} nanna baliye irabeku, avalige rakshane beku."]},
  },
  slot_dims=[("child_age", [3, 5, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Daughter kept with mother for her safety.",
        "relief": "custody of daughter for safety"})

A("CUS-09", "custody_welfare",
  sections=["gwa-1890", "welfare-principle"],
  people=[P("P1", "speaker_claimant", "aunt", "female", "adult", "asks for nephew after parents separated"),
          P("P2", "parent", "father", "male", "adult", "left the child with neighbours"),
          P("P3", "child", "nephew", "male", "child_age", "lives with neighbours, neglected")],
  facts=[F("custody_claim", "P1", None, "positive", "want",
           "Custody claimed by P1 (aunt, third party) for P3."),
         F("minor_child", "P3", None, "positive", "core1",
           "Child is a minor."),
         F("child_safety_risk", "P2", None, "positive", "core2",
           "Child neglected by P2.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ತಂಗಿಯ ಮಗ {child_age} ವರ್ಷದವನು, ಅವನ ತಂದೆ ಅವನನ್ನು ನೆರೆಮನೆಯವರ ಬಳಿ ಬಿಟ್ಟು ಹೋದನು.",
        "ನನ್ನ ಅಳಿಯನ {child_age} ವರ್ಷದ ಮಗ ನೆರೆಮನೆಯವರ ಬಳಿ ಇದ್ದಾನೆ, ಅವನನ್ನು ಯಾರೂ ನೋಡಿಕೊಳ್ಳುತ್ತಿಲ್ಲ.",
        "ನನ್ನ ತಂಗಿಯ {child_age} ವರ್ಷದ ಮಗುವನ್ನು ಅವನ ತಂದೆ ಬಿಟ್ಟು ಹೋದನು, ಮಗು ಒಬ್ಬಂಟಿಯಾಗಿದೆ."],
      "ro": [
        "Nanna tangiya maga {child_age} varshadavanu, avana tande avanannu neremaneyavara bali bittu hodanu.",
        "Nanna aliyana {child_age} varshada maga neremaneyavara bali iddane, avanannu yaru nodikolluttilla.",
        "Nanna tangiya {child_age} varshada maguvannu avana tande bittu hodanu, magu obbantiyagide."]},
    "core2": {"kn": [
        "ಮಗುವಿಗೆ ಸರಿಯಾಗಿ ಊಟ ಸಿಗುತ್ತಿಲ್ಲ, ಶಾಲೆಗೂ ಹೋಗುತ್ತಿಲ್ಲ.",
        "ಮಗು ತುಂಬಾ ಕಷ್ಟದಲ್ಲಿದೆ, ಅವನಿಗೆ ಯಾರೂ ಇಲ್ಲ.",
        "ಮಗುವನ್ನು ನೋಡಿಕೊಳ್ಳಲು ಯಾರೂ ಇಲ್ಲ, ಅವನು ಅಳುತ್ತಿರುತ್ತಾನೆ."],
      "ro": [
        "Maguvige sariyagi oota siguttilla, shalege hoguttilla.",
        "Magu tumba kashtadallide, avanige yaru illa.",
        "Maguvannu nodikollalu yaru illa, avanu aluttiruttane."]},
    "want": {"kn": [
        "ಆ ಮಗುವನ್ನು ನನ್ನ ಜೊತೆ ಇರಿಸಿಕೊಳ್ಳಲು ನನಗೆ ಅವಕಾಶ ಬೇಕು.",
        "ಮಗುವನ್ನು ನಾನು ನೋಡಿಕೊಳ್ಳಲು ಬಯಸುತ್ತೇನೆ, ಅವನು ನನ್ನ ಜೊತೆ ಇರಬೇಕು.",
        "ಮಗು ನನ್ನ ಬಳಿಯೇ ಇರಬೇಕು, ನಾನು ಅವನನ್ನು ಸಾಕುತ್ತೇನೆ."],
      "ro": [
        "Aa maguvannu nanna jote irisikollalu nanage avakasha beku.",
        "Maguvannu nanu nodikollalu bayasuttene, avanu nanna jote irabeku.",
        "Magu nanna baliye irabeku, nanu avanannu sakuttene."]},
  },
  slot_dims=[("child_age", [5, 7, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Nephew to live with his aunt.",
        "relief": "custody of nephew"},
  child_sex="male")

# ===========================================================================
# DIVORCE cluster (7 archetypes)
# ===========================================================================
A("DIV-01", "divorce_stage",
  sections=["hma-13"],
  rejected="hma-13b",
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "faces beatings"),
          P("P2", "spouse", "husband", "male", "adult", "drinks daily, beats wife, will not agree")],
  facts=[F("divorce_asked", "P1", None, "positive", "want",
           "Divorce asked by P1."),
         F("mutual_consent", "P1", None, "negative", "core2",
           "Mutual consent denied — this separates hma-13 from hma-13b."),
         F("violence", "P2", None, "positive", "core1",
           "Violence by P2 against P1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ {duration_m}ದಿಂದ ಪ್ರತಿದಿನ ಕುಡಿದು ಬಂದು ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಾನೆ.",
        "{duration_m}ದಿಂದ ಗಂಡ ಕುಡಿದು ಬಂದು ಹೊಡೆಯುತ್ತಾನೆ, ನನಗೆ ತುಂಬಾ ಭಯವಾಗಿದೆ.",
        "ನನ್ನ ಗಂಡ {duration_m}ದಿಂದ ದಿನಾ ಕುಡಿದು ಬಂದು ಗಲಾಟೆ ಮಾಡಿ ಹೊಡೆಯುತ್ತಾನೆ."],
      "ro": [
        "Nanna ganda {duration_m}inda pratidina kudidu bandu nannannu hodeyuttane.",
        "{duration_m}inda Ganda kudidu bandu hodeyuttane, nanage tumba bhayavagide.",
        "Nanna ganda {duration_m}inda dina kudidu bandu galate madi hodeyuttane."]},
    "core2": {"kn": [
        "ಅವನು ಯಾವುದಕ್ಕೂ ಒಪ್ಪುವುದಿಲ್ಲ, ವಿಚ್ಛೇದನಕ್ಕೆ ಒಪ್ಪುತ್ತಿಲ್ಲ.",
        "ಗಂಡ ಯಾವುದೇ ವಿಷಯಕ್ಕೂ ಒಪ್ಪುವುದಿಲ್ಲ ಎಂದು ಹೇಳಿದ್ದಾನೆ.",
        "ಅವನು ನನ್ನ ಜೊತೆ ಮಾತಾಡಲೂ ಒಪ್ಪುತ್ತಿಲ್ಲ, ಯಾವುದಕ್ಕೂ ಒಪ್ಪುವುದಿಲ್ಲ."],
      "ro": [
        "Avanu yavudakku oppuvudilla, vichhedanakke oppauttilla.",
        "Ganda yavude vishayakku oppuvudilla endu heliddane.",
        "Avanu nanna jote matadaloo oppauttilla, yavudakku oppuvudilla."]},
    "want": {"kn": [
        "ನಾನು ಅವನ ಜೊತೆ ಇನ್ನು ಬದುಕಲು ಆಗುವುದಿಲ್ಲ, ಮದುವೆ ಮುಗಿಸಬೇಕು.",
        "ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಕು, ಅವನು ಒಪ್ಪದಿದ್ದರೂ ಸಿಗಬಹುದೇ?",
        "ಮದುವೆಯನ್ನು ಮುಗಿಸಲು ನಾನು ಬಯಸುತ್ತೇನೆ, ಗಂಡ ಒಪ್ಪದಿದ್ದರೂ."],
      "ro": [
        "Nanu avana jote innu badukalu aguvudilla, maduve mugisabeku.",
        "Nanage divorce beku, avanu oppadiddaru sigabahude?",
        "Maduveyannu mugisalu nanu bayasuttene, ganda oppadiddaru."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Marriage ended despite husband's refusal.",
        "relief": "contested divorce"},
  pair="P-DIV-13")

A("DIV-02", "divorce_stage",
  sections=["hma-13b"],
  rejected="hma-13",
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "earns well"),
          P("P2", "spouse", "husband", "male", "adult", "earns well, agrees to divorce")],
  facts=[F("divorce_asked", "P1", None, "positive", "want",
           "Divorce asked by both."),
         F("mutual_consent", "P1", None, "positive", "core1",
           "Mutual consent stated."),
         F("money_fact", "P1", None, "negative", "core2",
           "Money need explicitly denied — binds the maintenance-pair rejection.")],
  units={
    "core1": {"kn": [
        "ನಾವು {duration_y}ದಿಂದ ಬೇರೆಯಾಗಿ ವಾಸವಾಗಿದ್ದೇವೆ, ಇಬ್ಬರೂ ಒಪ್ಪಿದ್ದೇವೆ ಮದುವೆ ಮುಗಿದಿದೆ ಎಂದು.",
        "ನಾವು {duration_y}ದಿಂದ ಬೇರೆಯಾಗಿದ್ದೇವೆ, ಇಬ್ಬರೂ ವಿಚ್ಛೇದನಕ್ಕೆ ಒಪ್ಪಿದ್ದೇವೆ.",
        "ನಾವಿಬ್ಬರೂ {duration_y}ದಿಂದ ಬೇರೆಯಾಗಿದ್ದೇವೆ, ಒಟ್ಟಿಗೆ ಬದುಕಲು ಆಗುವುದಿಲ್ಲ ಎಂದು ಒಪ್ಪಿದ್ದೇವೆ."],
      "ro": [
        "Navu {duration_y}inda bereyagi vasavagiddeve, ibbaru oppideve maduve mugidide endu.",
        "Navu {duration_y}inda bereyagiddeve, ibbaru vichhedanakke oppideve.",
        "Navibbaru {duration_y}inda bereyagiddeve, ottige badukalu aguvudilla endu oppideve."]},
    "core2": {"kn": [
        "ನಾವಿಬ್ಬರೂ ಚೆನ್ನಾಗಿ ದುಡಿಯುತ್ತೇವೆ, ಒಬ್ಬರಿಗೊಬ್ಬರು ದುಡ್ಡು ಬೇಡ.",
        "ಇಬ್ಬರಿಗೂ ದುಡ್ಡಿನ ಅವಶ್ಯಕತೆ ಇಲ್ಲ, ಇಬ್ಬರೂ ಸ್ವಂತವಾಗಿ ಬದುಕಬಲ್ಲೆವು.",
        "ನನಗೆ ದುಡ್ಡು ಬೇಡ, ಅವನಿಗೂ ಬೇಡ, ನಮಗೆ ವಿಚ್ಛೇದನ ಮಾತ್ರ ಬೇಕು."],
      "ro": [
        "Navibbaru chennagi dudiyutteve, obbarigobbaru duddu beda.",
        "Ibbarigu duddina avashyakate illa, ibbaru svantavagi badukaballevevu.",
        "Nanage duddu beda, avanigu beda, namage divorce matra beku."]},
    "want": {"kn": [
        "ನಾವು ಇಬ್ಬರೂ ಸೇರಿ ವಿಚ್ಛೇದನ ಪಡೆಯಲು ಬಯಸುತ್ತೇವೆ.",
        "ಪರಸ್ಪರ ಒಪ್ಪಿಗೆಯಿಂದ ವಿಚ್ಛೇದನ ಹೇಗೆ ಪಡೆಯುವುದು?",
        "ನಾವಿಬ್ಬರೂ ಒಪ್ಪಿ ವಿಚ್ಛೇದನ ಮಾಡಿಕೊಳ್ಳಲು ಏನು ಮಾಡಬೇಕು?"],
      "ro": [
        "Navu ibbaru seri vichhedana padeyalu bayasutteve.",
        "Paraspara oppigeyinda vichhedana hege padeyuvudu?",
        "Navibbaru oppi vichhedana madikollalu enu madabeku?"]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Divorce by mutual agreement; no maintenance.",
        "relief": "mutual consent divorce"},
  pair="P-DIV-13")

A("DIV-03", "divorce_stage",
  sections=["hma-24"],
  proceedings=[PR("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
                  "Divorce case pending; maintenance is asked inside this proceeding.")],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "does not work"),
          P("P2", "spouse", "husband", "male", "adult", "respondent in pending divorce case")],
  facts=[F("proceeding_pending_hma", "P1", "PR1", "positive", "core1",
           "Bound to PR1, the divorce proceeding."),
         F("interim_asked", "P1", "PR1", "positive", "core2",
           "Interim money asked, bound to PR1."),
         F("money_fact", "P2", "PR1", "positive", "core2",
           "P2 gives no monthly money.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸ್ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ.",
        "ವಿಚ್ಛೇದನ ಕೇಸ್ ಈಗ ಕೋರ್ಟ್‌ನಲ್ಲಿ ಇದೆ, ಅದು ಮುಗಿದಿಲ್ಲ.",
        "ನಾನು ವಿಚ್ಛೇದನಕ್ಕೆ ಕೇಸ್ ಹಾಕಿದ್ದೇನೆ, ಅದು ನಡೆಯುತ್ತಿದೆ."],
      "ro": [
        "Nanna vichhedana case court nalli nadeyuttide.",
        "Vichhedana case ega court nalli ide, adu mugidilla.",
        "Nanu vichhedanakke case hakiddene, adu nadeyuttide."]},
    "core2": {"kn": [
        "ಕೇಸ್ ಮುಗಿಯುವವರೆಗೆ ನನಗೆ ಖರ್ಚಿಗೆ ದುಡ್ಡು ಬೇಕು, ಗಂಡ {duration_m}ದಿಂದ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ.",
        "ಗಂಡ {duration_m}ದಿಂದ ದುಡ್ಡು ಕೊಡುವುದಿಲ್ಲ, ನಾನು ಕೆಲಸ ಮಾಡುತ್ತಿಲ್ಲ, ಕೇಸ್ ನಡೆಯುವಾಗ ದುಡ್ಡು ಬೇಕು.",
        "ನಾನು ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ, ಗಂಡ {duration_m}ದಿಂದ ದುಡ್ಡು ಕೊಟ್ಟಿಲ್ಲ."],
      "ro": [
        "Case mugiyuvarage nanage kharchige duddu beku, ganda {duration_m}inda tingalige duddu koduttilla.",
        "Ganda {duration_m}inda duddu koduvudilla, nanu kelasa maduttilla, case nadeyuvaga duddu beku.",
        "Nanu kelasa maduvudilla, ganda {duration_m}inda duddu kottilla."]},
    "want": {"kn": [
        "ಕೋರ್ಟ್‌ನಿಂದ ಕೇಸ್ ನಡೆಯುವಾಗ ದುಡ್ಡು ಕೇಳಬಹುದೇ?",
        "ಕೇಸ್ ಮುಗಿಯುವವರೆಗೆ ತಿಂಗಳ ದುಡ್ಡು ಸಿಗಬಹುದೇ?",
        "ವಿಚ್ಛೇದನ ಕೇಸ್ ನಡೆಯುವಾಗ ನನಗೆ ದುಡ್ಡು ಕೊಡಬೇಕು ಎಂದು ಕೇಳಬಹುದೇ?"],
      "ro": [
        "Court inda case nadeyuvaga duddu kelabahude?",
        "Case mugiyuvarage tingala duddu sigabahude?",
        "Vichhedana case nadeyuvaga nanage duddu kodabeku endu kelabahude?"]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": "PR1", "summary": "Monthly money from the court until the divorce case finishes.",
        "relief": "interim maintenance"},
  pair=["P-DIV-2425", "P-DIV-FILED"])

A("DIV-04", "divorce_stage",
  sections=["hma-25"],
  rejected="hma-24",
  proceedings=[PR("PR1", "divorce", "decree_passed", "family_court", ["P1", "P2"],
                  "Decree passed; no maintenance order made.")],
  people=[P("P1", "speaker_claimant", "ex-wife", "female", "adult", "divorced, no income stated"),
          P("P2", "spouse", "ex-husband", "male", "adult", "pays nothing after decree")],
  facts=[F("decree", "P1", "PR1", "positive", "core1",
           "Decree passed, bound to PR1."),
         F("lump_sum_settlement", "P1", "PR1", "positive", "core2",
           "Lump-sum option asked by P1."),
         F("money_fact", "P2", "PR1", "positive", "core1",
           "P2 pays nothing.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ವಿಚ್ಛೇದನ ಆಗಿದೆ, ಕೋರ್ಟ್ ಆದೇಶ ಬಂದಿದೆ, {duration_m} ಆಯಿತು.",
        "ವಿಚ್ಛೇದನ ಆಗಿ {duration_m} ಹಿಂದೆ ಕೋರ್ಟ್ ಆರ್ಡರ್ ಬಂದಿದೆ.",
        "ನನ್ನ ವಿಚ್ಛೇದನ {duration_m} ಹಿಂದೆ ಮುಗಿದಿದೆ, ಈಗ ನಾನು ಒಬ್ಬಳೇ ಇದ್ದೇನೆ."],
      "ro": [
        "Nanna divorce agide, court order bandide, {duration_m} ayitu.",
        "Vichhedana agi {duration_m} hinde court order bandide.",
        "Nanna vichhedana {duration_m} hinde mugidide, ega nanu obbale iddene."]},
    "core2": {"kn": [
        "ಆದರೆ ನನ್ನ ಗಂಡ ನನಗೆ ಒಂದು ರೂಪಾಯಿ ಕೂಡ ಕೊಡುವುದಿಲ್ಲ.",
        "ಗಂಡ ವಿಚ್ಛೇದನದ ನಂತರ ಒಂದೂ ರೂಪಾಯಿ ಕೊಟ್ಟಿಲ್ಲ.",
        "ಅವನು ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ, ನನಗೆ ಕೆಲಸವೂ ಇಲ್ಲ."],
      "ro": [
        "Aadre nanna ganda nanage ondu rupayi kuda koduvudilla.",
        "Ganda vichhedanada nantara ondu rupayi kottilla.",
        "Avanu duddu koduttilla, nanage kelasa illa."]},
    "want": {"kn": [
        "ವಿಚ್ಛೇದನದ ನಂತರ ನಾನು ಬದುಕಲು ದುಡ್ಡು ಕೇಳಬಹುದೇ? ಒಂದೇ ಬಾರಿಗೆ ಒಟ್ಟು ಹಣ ಬೇಕು ಎಂದರೆ ಆಗುತ್ತದೆಯೇ?",
        "ವಿಚ್ಛೇದನದ ನಂತರ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಅಥವಾ ಒಟ್ಟು ಹಣ ಸಿಗಬಹುದೇ?",
        "ಈಗ ನನಗೆ ದುಡ್ಡು ಬೇಕು, ತಿಂಗಳು ತಿಂಗಳು ಅಥವಾ ಒಂದೇ ಸಾರಿ ಕೊಡಬಹುದೇ?"],
      "ro": [
        "Vichhedanada nantara nanu badukalu duddu kelabahude? Onde barige ottu hana beku endare aguttadeye?",
        "Vichhedanada nantara tingalige duddu athava ottu hana sigabahude?",
        "Ega nanage duddu beku, tingalu tingalu athava onde sari kodabahude?"]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": "PR1", "summary": "Permanent money after divorce, monthly or lump sum.",
        "relief": "permanent alimony after decree"},
  pair="P-DIV-2425")

A("DIV-05", "divorce_stage",
  sections=["hma-9"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "asked husband to return many times"),
          P("P2", "spouse", "husband", "male", "adult", "left, lives with his brother")],
  facts=[F("restitution_asked", "P1", None, "positive", "want",
           "Restitution asked by P1."),
         F("divorce_asked", "P1", None, "negative", "core2",
           "Divorce denied by P1 — polarity is the label."),
         F("demand_made", "P1", None, "positive", "core1",
           "Repeated requests by P1 to P2.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ {duration_m} ಹಿಂದೆ ಮನೆ ಬಿಟ್ಟು ಹೋದನು, ಈಗ ಅವನ ಅಣ್ಣನ ಜೊತೆ ಇದ್ದಾನೆ.",
        "{duration_m} ಹಿಂದೆ ಗಂಡ ಮನೆಯನ್ನು ಬಿಟ್ಟು ಹೋದನು, ನಾನು ಹಲವು ಬಾರಿ ವಾಪಸ್ ಬಾ ಎಂದು ಕೇಳಿದ್ದೇನೆ.",
        "ನನ್ನ ಗಂಡ {duration_m} ಹಿಂದೆ ಮನೆ ಬಿಟ್ಟು ಹೋದನು, ನಾನು ಅವನನ್ನು ಹಲವು ಸಲ ಕರೆದಿದ್ದೇನೆ."],
      "ro": [
        "Nanna ganda {duration_m} hinde mane bittu hodanu, ega avana annana jote iddane.",
        "{duration_m} hinde Ganda maneyannu bittu hodanu, nanu halavu bari vapas baa endu keliddene.",
        "Nanna ganda {duration_m} hinde mane bittu hodanu, nanu avanannu halavu sala karediddene."]},
    "core2": {"kn": [
        "ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ, ಗಂಡ ವಾಪಸ್ ಬರಬೇಕು.",
        "ನಾನು ವಿಚ್ಛೇದನ ಕೇಳುತ್ತಿಲ್ಲ, ಗಂಡ ಮನೆಗೆ ಬರಬೇಕು ಅಷ್ಟೇ.",
        "ಮದುವೆ ಮುಗಿಸಲು ನನಗೆ ಇಷ್ಟವಿಲ್ಲ, ಗಂಡನ ಜೊತೆ ಬದುಕಬೇಕು."],
      "ro": [
        "Nanage divorce beda, ganda vapas barabeku.",
        "Nanu divorce keluttilla, ganda manege barabeku ashte.",
        "Maduve mugisalu nanage ishtavilla, gandana jote badukabeku."]},
    "want": {"kn": [
        "ಗಂಡ ಮನೆಗೆ ಮರಳಿ ಬರಬೇಕು, ನನ್ನ ಜೊತೆ ಬದುಕಬೇಕು.",
        "ಕೋರ್ಟ್ ಗಂಡನಿಗೆ ವಾಪಸ್ ಬರುವಂತೆ ಹೇಳಬಹುದೇ?",
        "ನನ್ನ ಗಂಡ ವಾಪಸ್ ಬಂದು ನನ್ನ ಜೊತೆ ಇರಬೇಕು ಎಂದು ಕೇಳಬಹುದೇ?"],
      "ro": [
        "Ganda manege marali barabeku, nanna jote badukabeku.",
        "Court gandanige vapas baruvante helabahude?",
        "Nanna ganda vapas bandu nanna jote irabeku endu kelabahude?"]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Husband to return and live with her.",
        "relief": "restitution of conjugal rights"})

A("DIV-06", "divorce_stage",
  sections=["hma-24"],
  proceedings=[PR("PR1", "divorce", "pending", "family_court", ["P2", "P1"],
                  "Filed by P2; P1 is respondent and opposes it.")],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "respondent in divorce case; does not want divorce"),
          P("P2", "spouse", "husband", "male", "adult", "filed divorce; stopped paying rent")],
  facts=[F("being_filed", "P2", "PR1", "positive", "core1",
           "Filing is P2's act, bound to PR1."),
         F("divorce_asked", "P1", "PR1", "negative", "core2",
           "P1 denies asking for divorce — same proceeding, opposite polarity, different subject."),
         F("interim_asked", "P1", "PR1", "positive", "want",
           "Interim money asked by P1 inside PR1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ಕಳೆದ {duration_m} ಹಿಂದೆ ವಿಚ್ಛೇದನಕ್ಕೆ ಕೇಸ್ ಹಾಕಿದನು, ನನಗೆ ಕೋರ್ಟ್ ನೋಟೀಸ್ ಬಂದಿದೆ.",
        "ಗಂಡ {duration_m} ಹಿಂದೆ ವಿಚ್ಛೇದನ ಕೇಸ್ ಹಾಕಿದ್ದಾನೆ, ನನಗೆ ನೋಟೀಸ್ ಬಂದಿದೆ.",
        "ನನ್ನ ಗಂಡ {duration_m} ಹಿಂದೆ ಕೇಸ್ ಹಾಕಿದನು, ನಾನು ಅದಕ್ಕೆ ಉತ್ತರ ಕೊಡಬೇಕು."],
      "ro": [
        "Nanna ganda kaleda {duration_m} hinde vichhedanakke case hakidanu, nanage court notice bandide.",
        "Ganda {duration_m} hinde vichhedana case hakiddane, nanage notice bandide.",
        "Nanna ganda {duration_m} hinde case hakidanu, nanu adakke uttara kodabeku."]},
    "core2": {"kn": [
        "ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡವೇ ಬೇಡ, ನಾನು ಮದುವೆಯಲ್ಲಿ ಇರಲು ಬಯಸುತ್ತೇನೆ.",
        "ನಾನು ವಿಚ್ಛೇದನಕ್ಕೆ ಒಪ್ಪುವುದಿಲ್ಲ, ನಾನು ಗಂಡನ ಜೊತೆಯಲ್ಲೇ ಇರಲು ಬಯಸುತ್ತೇನೆ.",
        "ವಿಚ್ಛೇದನ ನನಗೆ ಬೇಡ, ನಾನು ಮದುವೆಯನ್ನು ಉಳಿಸಿಕೊಳ್ಳಲು ಬಯಸುತ್ತೇನೆ."],
      "ro": [
        "Nanage divorce bedave beda, nanu maduveyalli iralu bayasuttene.",
        "Nanu vichhedanakke oppuvudilla, nanu gandana joteyalle iralu bayasuttene.",
        "Vichhedana nanage beda, nanu maduveyannu ulisikollalu bayasuttene."]},
    "want": {"kn": [
        "ಆದರೆ ಅವನು ಮನೆ ಬಾಡಿಗೆ ಕೊಡುವುದನ್ನು ನಿಲ್ಲಿಸಿದ್ದಾನೆ, ಕೇಸ್ ನಡೆಯುವಾಗ ನನಗೆ ದುಡ್ಡು ಸಿಗಬಹುದೇ?",
        "ಗಂಡ ಬಾಡಿಗೆ ಕೊಡುತ್ತಿಲ್ಲ, ಕೇಸ್ ನಡೆಯುವಾಗ ನನಗೆ ದುಡ್ಡು ಬೇಕು.",
        "ಅವನ ಕೇಸ್ ನಡೆಯುವಾಗ ನನಗೆ ತಿಂಗಳ ದುಡ್ಡು ಕೇಳಬಹುದೇ?"],
      "ro": [
        "Aadre avanu mane badige koduvudannu nillisiddane, case nadeyuvaga nanage duddu sigabahude?",
        "Ganda badige koduttilla, case nadeyuvaga nanage duddu beku.",
        "Avana case nadeyuvaga nanage tingala duddu kelabahude?"]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": "PR1", "summary": "Monthly money while his divorce case is pending; she opposes the divorce.",
        "relief": "interim maintenance as respondent"},
  pair="P-DIV-FILED")

A("DIV-07", "divorce_stage",
  sections=["hma-10"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "wants to live apart, not divorce"),
          P("P2", "spouse", "husband", "male", "adult", "cruel, lives in the same house")],
  facts=[F("judicial_separation_only", "P1", None, "positive", "want",
           "Judicial separation only, asked by P1."),
         F("divorce_asked", "P1", None, "negative", "core2",
           "Divorce denied by P1.")],
  units={
    "core1": {"kn": [
        "{duration_y}ದಿಂದ ನನ್ನ ಗಂಡ ತುಂಬಾ ಕ್ರೂರವಾಗಿ ನಡೆದುಕೊಳ್ಳುತ್ತಾನೆ, ನಾನು ಅವನ ಜೊತೆ ಇರಲು ಆಗುವುದಿಲ್ಲ.",
        "{duration_y}ದಿಂದ ಗಂಡನ ವರ್ತನೆ ತುಂಬಾ ಕೆಟ್ಟದಾಗಿದೆ, ನಾನು ಬೇರೆಯಾಗಿ ಇರಲು ಬಯಸುತ್ತೇನೆ.",
        "ನನ್ನ ಗಂಡ {duration_y}ದಿಂದ ಪ್ರತಿದಿನ ಜಗಳ ಮಾಡುತ್ತಾನೆ, ನಾನು ಅವನಿಂದ ಬೇರೆಯಾಗಬೇಕು."],
      "ro": [
        "{duration_y}inda nanna ganda tumba krooravagi nadedukolluttane, nanu avana jote iralu aguvudilla.",
        "{duration_y}inda Gandana vartane tumba kettadagide, nanu bereyagi iralu bayasuttene.",
        "Nanna ganda {duration_y}inda pratidina jagala maduttane, nanu avaninda bereyagabeku."]},
    "core2": {"kn": [
        "ಆದರೆ ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ, ಮದುವೆ ಮುಗಿಸಲು ನನಗೆ ಇಷ್ಟವಿಲ್ಲ.",
        "ವಿಚ್ಛೇದನ ನನಗೆ ಬೇಡ, ನಾನು ಬೇರೆಯಾಗಿ ವಾಸಿಸಲು ಮಾತ್ರ ಬಯಸುತ್ತೇನೆ.",
        "ನಾನು ಮದುವೆಯನ್ನು ಮುಗಿಸಲು ಬಯಸುವುದಿಲ್ಲ, ಬೇರೆಯಾಗಿ ಇರಲು ಬಯಸುತ್ತೇನೆ."],
      "ro": [
        "Aadre nanage divorce beda, maduve mugisalu nanage ishtavilla.",
        "Divorce nanage beda, nanu bereyagi vaasisalu matra bayasuttene.",
        "Nanu maduveyannu mugisalu bayasuvudilla, bereyagi iralu bayasuttene."]},
    "want": {"kn": [
        "ಕೋರ್ಟ್‌ನಿಂದ ಬೇರೆಯಾಗಿ ವಾಸಿಸಲು ಆದೇಶ ಸಿಗಬಹುದೇ, ವಿಚ್ಛೇದನವಿಲ್ಲದೆ?",
        "ವಿಚ್ಛೇದನ ಮಾಡದೆ ಬೇರೆಯಾಗಿ ಇರಲು ಹೇಗೆ ಅನುಮತಿ ಪಡೆಯುವುದು?",
        "ನಾನು ಬೇರೆಯಾಗಿ ವಾಸಿಸಲು ಬಯಸುತ್ತೇನೆ, ಮದುವೆ ಮುಗಿಸದೆ."],
      "ro": [
        "Court inda bereyagi vaasisalu adesha sigabahude, vichhedanavillade?",
        "Vichhedana madade bereyagi iralu hege anumati padeyuvudu?",
        "Nanu bereyagi vaasisalu bayasuttene, maduve mugisade."]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "To live apart with a court order, without ending the marriage.",
        "relief": "judicial separation"})

# ===========================================================================
# MAINTENANCE cluster (5 archetypes)
# ===========================================================================
A("MNT-01", "maintenance_enforcement",
  sections=["bnss-144"],
  rejected="pwdva-20",
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "does not earn"),
          P("P2", "spouse", "husband", "male", "adult", "employed, earns salary"),
          P("P3", "child", "daughter", "female", "child_age", "lives with mother")],
  facts=[F("money_fact", "P2", None, "positive", "core1",
           "P2 stopped money to P1."),
         F("child_fact", "P3", None, "positive", "core2",
           "Minor child lives with P1."),
         F("minor_child", "P3", None, "positive", "core2",
           "Child is a minor.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ {duration_m} ಹಿಂದೆ ದೊಡ್ಡ ಜಗಳದ ನಂತರ ಮನೆಗೆ ದುಡ್ಡು ಕೊಡುವುದನ್ನು ನಿಲ್ಲಿಸಿದನು.",
        "ಗಂಡ ದುಡ್ಡು ಕೊಡುವುದನ್ನು ನಿಲ್ಲಿಸಿದ್ದಾನೆ, {duration_m} ಆಯಿತು.",
        "ನನ್ನ ಗಂಡ ಮನೆ ಖರ್ಚಿಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ, {duration_m}ದಿಂದ ಹೀಗೇ ಇದೆ."],
      "ro": [
        "Nanna ganda {duration_m} hinde dodda jagalada nantara manege duddu koduvudannu nillisidanu.",
        "Ganda duddu koduvudannu nillisiddane, {duration_m} ayitu.",
        "Nanna ganda mane kharchige duddu koduttilla, {duration_m}inda heege ide."]},
    "core2": {"kn": [
        "ನಾನು ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ, ನನ್ನ {child_age} ವರ್ಷದ {child}ಳೊಂದಿಗೆ ತಾಯಿಯ ಮನೆಗೆ ಬಂದಿದ್ದೇನೆ.",
        "ನನಗೆ ಕೆಲಸ ಇಲ್ಲ, ನನ್ನ {child_age} ವರ್ಷದ {child}ಳೊಂದಿಗೆ ನಾನು ಅಮ್ಮನ ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ.",
        "ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾಳೆ, ನಾನು ದುಡಿಯುವುದಿಲ್ಲ."],
      "ro": [
        "Nanu kelasa maduvudilla, nanna {child_age} varshada {child}londige tayiya manege bandiddene.",
        "Nanage kelasa illa, nanna {child_age} varshada {child}londige nanu ammana maneyalli iddene.",
        "Nanna {child_age} varshada {child} nanna joteyalle iddale, nanu dudiyuvudilla."]},
    "want": {"kn": [
        "ನನಗೆ ಬದುಕಲು ತಿಂಗಳ ದುಡ್ಡು ಬೇಕು.",
        "ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಸಿಗಬೇಕೆಂದು ನಾನು ಕೇಳುತ್ತಿದ್ದೇನೆ.",
        "ನನಗೆ ತಿಂಗಳ ಖರ್ಚಿಗೆ ದುಡ್ಡು ಬೇಕು, ಹೇಗೆ ಪಡೆಯುವುದು?"],
      "ro": [
        "Nanage badukalu tingala duddu beku.",
        "Tingalige duddu sigabekendu nanu keluttiddene.",
        "Nanage tingala kharchige duddu beku, hege padeyuvudu?"]},
    "distractor": {"kn": [
        "ಗಂಡ ಒಮ್ಮೆ ಕೋಪದಲ್ಲಿ ವಿಚ್ಛೇದನದ ಬಗ್ಗೆ ಹೇಳಿದನು, ಆದರೆ ನಾನು ವಿಚ್ಛೇದನ ಕೇಳುತ್ತಿಲ್ಲ.",
        "ನಮ್ಮ ನಡುವೆ ಜಗಳ ಆಗುತ್ತದೆ, ಆದರೆ ವಿಚ್ಛೇದನ ನನಗೆ ಬೇಡ.",
        "ಗಂಡ ವಿಚ್ಛೇದನ ಮಾಡುತ್ತೇನೆ ಎಂದು ಒಮ್ಮೆ ಹೇಳಿದನು, ಆದರೆ ನಾನು ಮದುವೆಯಲ್ಲಿ ಇರಲು ಬಯಸುತ್ತೇನೆ."],
      "ro": [
        "Ganda omme kopadalli vichhedanada bagge helidanu, adare nanu divorce keluttilla.",
        "Namma naduve jagala aguttade, adare divorce nanage beda.",
        "Ganda divorce maduttene endu omme helidanu, adare nanu maduveyalli iralu bayasuttene."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("child_age", [3, 5, 8])],
  want={"proceeding_id": None, "summary": "Monthly money to live on.",
        "relief": "monthly maintenance"},
  pair="P-MNT-PAIR")

A("MNT-02", "maintenance_enforcement",
  sections=["pwdva-20", "pwdva-18"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "beaten, hospitalised"),
          P("P2", "spouse", "husband", "male", "adult", "beats wife daily")],
  facts=[F("violence", "P2", None, "positive", "core1",
           "Violence by P2 against P1, ongoing."),
         F("dv_injury_comp_asked", "P1", None, "positive", "core2",
           "Compensation asked for hospital cost."),
         F("money_fact", "P1", None, "positive", "core2",
           "Amount spent by P1 on hospital treatment.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ಕುಡಿದು ಬಂದು ಪ್ರತಿದಿನ ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಾನೆ.",
        "ಗಂಡ ಪ್ರತಿದಿನ ಹೊಡೆಯುತ್ತಾನೆ, ನನಗೆ ತುಂಬಾ ನೋವಾಗಿದೆ.",
        "ನನ್ನ ಗಂಡ ದಿನಾ ಬಂದು ಹೊಡೆಯುತ್ತಾನೆ, ನಾನು ಹೆದರುತ್ತಿದ್ದೇನೆ."],
      "ro": [
        "Nanna ganda kudidu bandu pratidina nannannu hodeyuttane.",
        "Ganda pratidina hodeyuttane, nanage tumba novagide.",
        "Nanna ganda dina bandu hodeyuttane, nanu hedaruttiddene."]},
    "core2": {"kn": [
        "ಅವನು {duration_m} ಹಿಂದೆ ನನ್ನ ಕೈ ಮುರಿದನು, ಆಸ್ಪತ್ರೆ ಖರ್ಚು {amount} ಆಯಿತು.",
        "{duration_m} ಹಿಂದೆ ಹೊಡೆತದಿಂದ ನನ್ನ ಕೈ ಮುರಿದಿದೆ, ಆಸ್ಪತ್ರೆಗೆ {amount} ಖರ್ಚಾಯಿತು.",
        "{duration_m} ಹಿಂದೆ ನಾನು ಆಸ್ಪತ್ರೆಗೆ ಹೋಗಬೇಕಾಯಿತು, {amount} ಖರ್ಚು ಮಾಡಿದೆ."],
      "ro": [
        "Avanu {duration_m} hinde nanna kai muridanu, aspatre kharchu {amount} ayitu.",
        "{duration_m} hinde Hodetinda nanna kai muridide, aspatrege {amount} kharchayitu.",
        "{duration_m} hinde Nanu aspatrege hogabekayitu, {amount} kharchu madide."]},
    "want": {"kn": [
        "ಆಸ್ಪತ್ರೆ ಖರ್ಚು ಅವನು ಕೊಡಬೇಕು ಮತ್ತು ನನ್ನನ್ನು ಹೊಡೆಯುವುದನ್ನು ನಿಲ್ಲಿಸಬೇಕು.",
        "ನನಗೆ ಆಸ್ಪತ್ರೆ ಹಣ ವಾಪಸ್ ಬೇಕು, ಜೊತೆಗೆ ಹೊಡೆಯುವುದನ್ನು ನಿಲ್ಲಿಸಬೇಕು.",
        "ಗಾಯದ ಖರ್ಚು ಅವನು ಕೊಡಬೇಕು, ನನಗೆ ರಕ್ಷಣೆ ಬೇಕು."],
      "ro": [
        "Aspatre kharchu avanu kodabeku mattu nannannu hodeyuvudannu nillisabeku.",
        "Nanage aspatre hana vapas beku, jotege hodeyuvudannu nillisabeku.",
        "Gayada kharchu avanu kodabeku, nanage rakshane beku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("amount", ["5000", "8000", "10000"])],
  want={"proceeding_id": None, "summary": "Money for hospital expenses and protection from beatings.",
        "relief": "monetary relief and protection"},
  pair="P-MNT-PAIR")

A("MNT-03", "maintenance_enforcement",
  sections=["bnss-144-3"],
  proceedings=[PR("PR1", "maintenance", "order_exists", "magistrate_court", ["P1", "P2"],
                  "Maintenance order exists; arrears unpaid.")],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "maintenance order in her favour"),
          P("P2", "spouse", "husband", "male", "adult", "ordered to pay, has not paid")],
  facts=[F("existing_order_enforcement", "P1", "PR1", "positive", "core1",
           "Order exists, bound to PR1; enforcement asked."),
         F("money_fact", "P2", "PR1", "uncertain", None,
           "conflicting: P2 says he paid last month, P1 says no money ever reached her — whether anything was paid is disputed.")],
  units={
    "core1": {"kn": [
        "ಕೋರ್ಟ್ ನನ್ನ ಗಂಡನಿಗೆ ತಿಂಗಳಿಗೆ {amount} ಕೊಡಬೇಕು ಎಂದು ಆದೇಶಿಸಿದೆ.",
        "ಕೋರ್ಟ್ ಆದೇಶದ ಪ್ರಕಾರ ಗಂಡ ತಿಂಗಳಿಗೆ {amount} ಕೊಡಬೇಕು.",
        "ನನಗೆ ಕೋರ್ಟ್‌ನಿಂದ ತಿಂಗಳಿಗೆ {amount} ದುಡ್ಡಿನ ಆದೇಶ ಬಂದಿದೆ, ಗಂಡ ಕೊಡಬೇಕು."],
      "ro": [
        "Court nanna gandanige tingalige {amount} kodabeku endu adeshiside.",
        "Court adeshada prakara ganda tingalige {amount} kodabeku.",
        "Nanage court inda tingalige {amount} duddina adesha bandide, ganda kodabeku."]},
    "core2": {"kn": [
        "ಆದರೆ ಅವನು {duration_m}ದಿಂದ ಒಂದೂ ರೂಪಾಯಿ ಕೊಟ್ಟಿಲ್ಲ, ಬಾಕಿ ಇದೆ.",
        "ಗಂಡ {duration_m}ದಿಂದ ದುಡ್ಡು ಕೊಟ್ಟಿಲ್ಲ, ಬಾಕಿ ಹಣ ಬೇಕು.",
        "ಅವನು {duration_m}ದಿಂದ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ, ಬಾಕಿ ಬೆಳೆದಿದೆ."],
      "ro": [
        "Aadre avanu {duration_m}inda ondu rupayi kottilla, baki ide.",
        "Ganda {duration_m}inda duddu kottilla, baki hana beku.",
        "Avanu {duration_m}inda duddu koduttilla, baki beledide."]},
    "want": {"kn": [
        "ಬಾಕಿ ಹಣವನ್ನು ವಸೂಲಿ ಮಾಡಲು ನಾನು ಏನು ಮಾಡಬೇಕು?",
        "ಕೊಡದ ಬಾಕಿ ದುಡ್ಡನ್ನು ಹೇಗೆ ಪಡೆಯುವುದು?",
        "ಆದೇಶವಿದ್ದರೂ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ, ಬಾಕಿ ವಸೂಲಿಗೆ ಏನು ಮಾಡಲಿ?"],
      "ro": [
        "Baki hanavannu vasooli madalu nanu enu madabeku?",
        "Kodada baki duddannu hege padeyuvudu?",
        "Adeshaviddaru duddu baruttilla, baki vasoolige enu madali?"]},
    "distractor": {"kn": [
        "ಗಂಡ ಕಳೆದ ತಿಂಗಳು ಕೊಟ್ಟೆ ಎಂದು ಹೇಳುತ್ತಾನೆ, ಆದರೆ ನನಗೆ ದುಡ್ಡು ಬಂದಿಲ್ಲ.",
        "ಅವನು ದುಡ್ಡು ಕೊಟ್ಟಿದ್ದೇನೆ ಎನ್ನುತ್ತಾನೆ, ನನ್ನ ಖಾತೆಗೆ ಬಂದಿಲ್ಲ.",
        "ಅವನು ದುಡ್ಡು ಕಳುಹಿಸಿದ್ದೇನೆ ಎಂದು ಹೇಳುತ್ತಾನೆ, ಆದರೆ ನನ್ನ ಖಾತೆಯಲ್ಲಿ ಏನೂ ಬಂದಿಲ್ಲ."],
      "ro": [
        "Ganda kaleda tingalu kotte endu heluttane, adare nanage duddu bandilla.",
        "Avanu duddu kottiddene ennutane, nanna khatege bandilla.",
        "Avanu duddu kaluhisiddene endu heluttane, adare nanna khateyalli enu bandilla."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("amount", ["5000", "8000", "10000"])],
  want={"proceeding_id": "PR1", "summary": "Arrears under the existing maintenance order recovered.",
        "relief": "recovery of maintenance arrears"})

A("MNT-04", "maintenance_enforcement",
  sections=["bnss-146"],
  proceedings=[PR("PR1", "maintenance", "order_exists", "magistrate_court", ["P2", "P1"],
                  "Maintenance order exists; payer asks for variation.")],
  people=[P("P1", "speaker_claimant", "husband", "male", "adult", "lost his job, pays maintenance"),
          P("P2", "spouse", "wife", "female", "adult", "receives maintenance")],
  facts=[F("existing_order_enforcement", "P1", "PR1", "positive", "core1",
           "Order exists, bound to PR1."),
         F("money_fact", "P1", "PR1", "positive", "core2",
           "P1 pays the ordered amount; his income has fallen.")],
  units={
    "core1": {"kn": [
        "ಕೋರ್ಟ್ ನನಗೆ ತಿಂಗಳಿಗೆ {amount} ಕೊಡಬೇಕು ಎಂದು ಆದೇಶಿಸಿದೆ.",
        "ನಾನು ತಿಂಗಳಿಗೆ {amount} ಕೊಡುತ್ತಿದ್ದೇನೆ, ಕೋರ್ಟ್ ಆದೇಶದ ಪ್ರಕಾರ.",
        "ಕೋರ್ಟ್‌ನಿಂದ ನನಗೆ ತಿಂಗಳಿಗೆ {amount} ಕೊಡುವ ಆದೇಶ ಇದೆ."],
      "ro": [
        "Court nanage tingalige {amount} kodabeku endu adeshiside.",
        "Nanu tingalige {amount} koduttiddene, court adeshada prakara.",
        "Court inda nanage tingalige {amount} koduva adesha ide."]},
    "core2": {"kn": [
        "ಆದರೆ ನನಗೆ {duration_m} ಹಿಂದೆ ಕೆಲಸ ಹೋಯಿತು, ಈಗ ಸಂಬಳ ಇಲ್ಲ.",
        "ನನ್ನ ಕೆಲಸ {duration_m} ಹಿಂದೆ ಹೋಯಿತು, ಈಗ ದುಡ್ಡು ಕೊಡಲು ಆಗುತ್ತಿಲ್ಲ.",
        "{duration_m}ದಿಂದ ಕೆಲಸ ಇಲ್ಲದೆ ನಾನು {amount} ಕೊಡಲು ಸಾಧ್ಯವಾಗುತ್ತಿಲ್ಲ."],
      "ro": [
        "Aadre nanage {duration_m} hinde kelasa hoyitu, ega sambala illa.",
        "Nanna kelasa {duration_m} hinde hoyitu, ega duddu kodalu aguttilla.",
        "{duration_m}inda Kelasa illade nanu {amount} kodalu sadhyavaguttilla."]},
    "want": {"kn": [
        "ದುಡ್ಡಿನ ಮೊತ್ತವನ್ನು ಕಡಿಮೆ ಮಾಡಲು ಕೋರ್ಟ್‌ಗೆ ಕೇಳಬಹುದೇ?",
        "ಕೆಲಸ ಹೋದ ಮೇಲೆ ದುಡ್ಡು ಕಡಿಮೆ ಮಾಡಲು ಆಗುತ್ತದೆಯೇ?",
        "ನನ್ನ ಪರಿಸ್ಥಿತಿ ಬದಲಾಗಿದೆ, ಮೊತ್ತ ಕಡಿಮೆ ಮಾಡಲು ಏನು ಮಾಡಬೇಕು?"],
      "ro": [
        "Duddina mottavannu kadime madalu court ge kelabahude?",
        "Kelasa hoda mele duddu kadime madalu aguttadeye?",
        "Nanna paristhiti badalagide, motta kadime madalu enu madabeku?"]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("amount", ["5000", "8000", "10000"])],
  want={"proceeding_id": "PR1", "summary": "Maintenance amount reduced after job loss.",
        "relief": "variation (reduction) of maintenance"})

A("MNT-05", "maintenance_enforcement",
  sections=["bnss-144"],
  people=[P("P1", "speaker_claimant", "father", "male", "senior", "70 years old, no income"),
          P("P2", "child", "son", "male", "adult", "earns well, gives nothing")],
  facts=[F("money_fact", "P2", None, "positive", "core1",
           "P2 gives no money to P1."),
         F("child_fact", "P2", None, "positive", "core2",
           "P2 is P1's son and earns.")],
  units={
    "core1": {"kn": [
        "ನನಗೆ ಎಪ್ಪತ್ತು ವರ್ಷ, ಕೆಲಸ ಮಾಡಲು ಆಗುವುದಿಲ್ಲ, ನನ್ನ ಮಗ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ.",
        "ನಾನು ವಯಸ್ಸಾದವನು, ದುಡಿಯಲು ಆಗುವುದಿಲ್ಲ, ಮಗ ಒಂದೂ ರೂಪಾಯಿ ಕೊಡುತ್ತಿಲ್ಲ.",
        "ನನಗೆ ಆದಾಯ ಇಲ್ಲ, ಮಗ ಚೆನ್ನಾಗಿ ದುಡಿಯುತ್ತಾನೆ, ಆದರೆ ನನಗೆ ಕೊಡುವುದಿಲ್ಲ."],
      "ro": [
        "Nanage eppattu varsha, kelasa madalu aguvudilla, nanna maga duddu koduttilla.",
        "Nanu vayassadavanu, dudiyalu aguvudilla, maga ondu rupayi koduttilla.",
        "Nanage adaya illa, maga chennagi dudiyuttane, adare nanage koduvudilla."]},
    "core2": {"kn": [
        "ಮಗ {city}ನಲ್ಲಿ ಕೆಲಸ ಮಾಡುತ್ತಾನೆ, ಅವನಿಗೆ ಚೆನ್ನಾಗಿ ಸಂಬಳ ಬರುತ್ತದೆ.",
        "ನನ್ನ ಮಗ ದೊಡ್ಡ ಕೆಲಸದಲ್ಲಿದ್ದಾನೆ, ಅವನಿಗೆ ದುಡ್ಡಿನ ಕೊರತೆ ಇಲ್ಲ.",
        "ಮಗ ಚೆನ್ನಾಗಿ ದುಡಿಯುತ್ತಾನೆ, ನನಗೆ ಮಾತ್ರ ಕೊಡುವುದಿಲ್ಲ."],
      "ro": [
        "Maga {city}nalli kelasa maduttane, avanige chennagi sambala baruttade.",
        "Nanna maga dodda kelasidalliddane, avanige duddina korate illa.",
        "Maga chennagi dudiyuttane, nanage matra koduvudilla."]},
    "want": {"kn": [
        "ನನಗೆ ಬದುಕಲು ತಿಂಗಳಿಗೆ {amount} ಬೇಕು, ಮಗನಿಂದ ಕೇಳಬಹುದೇ?",
        "ಮಗನಿಂದ ತಿಂಗಳಿಗೆ {amount} ಸಿಗಬಹುದೇ?",
        "ವಯಸ್ಸಾದ ನನಗೆ ಮಗ ತಿಂಗಳಿಗೆ {amount} ಕೊಡಬೇಕು ಎಂದು ಕೇಳಬಹುದೇ?"],
      "ro": [
        "Nanage badukalu tingalige {amount} beku, maganinda kelabahude?",
        "Maganinda tingalige {amount} sigabahude?",
        "Vayassada nanage maga tingalige {amount} kodabeku endu kelabahude?"]},
  },
  slot_dims=[("amount", ["5000", "8000", "10000", "15000"]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Monthly money from his earning son.",
        "relief": "parent maintenance from son"})

# ===========================================================================
# MULTI-ISSUE cluster (4 archetypes)
# ===========================================================================
A("MUL-01", "multi_issue",
  sections=["bnss-144", "pwdva-17", "pwdva-18", "gwa-1890", "welfare-principle"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "thrown out, no money, child with her"),
          P("P2", "spouse", "husband", "male", "adult", "locked her out, gives no money"),
          P("P3", "child", "daughter", "female", "child_age", "lives with mother")],
  facts=[F("coercive_eviction_or_lockout", "P2", None, "positive", "core1",
           "Lockout by P2 against P1."),
         F("money_fact", "P2", None, "positive", "core2",
           "P2 gives no money to P1."),
         F("custody_claim", "P1", None, "positive", "want",
           "Custody claimed by P1 for P3."),
         F("minor_child", "P3", None, "positive", "core2",
           "Child is a minor.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ {duration_m} ಹಿಂದೆ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿದನು, ಬೀಗ ಬದಲಾಯಿಸಿದನು.",
        "ಗಂಡ ಬಾಗಿಲು ಬೀಗ ಹಾಕಿ ನನ್ನನ್ನು ಒಳಗೆ ಬಿಡಲಿಲ್ಲ.",
        "ನನ್ನ ಗಂಡ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಹೊರಹಾಕಿದನು, ನಾನು ತಂಗಿಯ ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ."],
      "ro": [
        "Nanna ganda {duration_m} hinde nannannu maneyinda horahakidanu, beega badalayisidanu.",
        "Ganda bagilu beega haki nannannu olage bidalilla.",
        "Nanna ganda nannannu maneyinda horahakidanu, nanu tangiya maneyalli iddene."]},
    "core2": {"kn": [
        "ಅವನು {duration_m}ದಿಂದ ಮನೆಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ, ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾಳೆ.",
        "ಗಂಡ {duration_m}ದಿಂದ ದುಡ್ಡು ಕೊಡುವುದಿಲ್ಲ, ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಜೊತೆ ಇದ್ದಾಳೆ, ನನಗೆ ಕೆಲಸ ಇಲ್ಲ.",
        "ಮನೆಗೆ {duration_m}ದಿಂದ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ, ನನ್ನ {child_age} ವರ್ಷದ {child} ನನ್ನ ಬಳಿಯೇ ಇದ್ದಾಳೆ."],
      "ro": [
        "Avanu {duration_m}inda manege duddu koduttilla, nanna {child_age} varshada {child} nanna joteyalle iddale.",
        "Ganda {duration_m}inda duddu koduvudilla, nanna {child_age} varshada {child} nanna jote iddale, nanage kelasa illa.",
        "Manege {duration_m}inda duddu baruttilla, nanna {child_age} varshada {child} nanna baliye iddale."]},
    "want": {"kn": [
        "ನನಗೆ ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಬೇಕು, ತಿಂಗಳ ದುಡ್ಡು ಬೇಕು, {child} ನನ್ನ ಜೊತೆ ಇರಬೇಕು.",
        "ಮನೆ, ದುಡ್ಡು ಮತ್ತು {child}ಳ ಪಾಲನೆ — ಮೂರೂ ನನಗೆ ಬೇಕು.",
        "ನಾನು ಮನೆಗೆ ಹಿಂದಿರುಗಬೇಕು, ದುಡ್ಡು ಸಿಗಬೇಕು, {child} ನನ್ನ ಜೊತೆ ಇರಬೇಕು."],
      "ro": [
        "Nanage manege vapas hogabeku, tingala duddu beku, {child} nanna jote irabeku.",
        "Mane, duddu mattu {child}la paalane — mooru nanage beku.",
        "Nanu manege hindirugabeku, duddu sigabeku, {child} nanna jote irabeku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("child_age", [3, 5, 8])],
  want={"proceeding_id": None, "summary": "Return home, monthly money, and daughter stays with her.",
        "relief": "residence, maintenance and custody"})

A("MUL-02", "multi_issue",
  sections=["hma-13", "hma-27", "bnss-144"],
  proceedings=[PR("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
                  "Divorce pending; property share asked inside it."),
               PR("PR2", "maintenance", "pending", "magistrate_court", ["P1", "P2"],
                  "Maintenance case pending separately.")],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "no income, gold held, divorce pending"),
          P("P2", "spouse", "husband", "male", "adult", "holds gold and flat share, gives no money")],
  facts=[F("divorce_asked", "P1", "PR1", "positive", "core1",
           "Divorce asked by P1, bound to PR1."),
         F("joint_property_claim", "P1", "PR1", "positive", "core2",
           "Joint flat share claimed, bound to PR1."),
         F("money_fact", "P2", "PR2", "positive", "core3",
           "P2 gives no money, bound to PR2 (maintenance proceeding)."),
         F("stridhan_claim", "P1", "PR1", "positive", "core2",
           "Gold claimed by P1 — held by P2, bound to PR1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸ್ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ, ಗಂಡ ಒಪ್ಪುತ್ತಿಲ್ಲ.",
        "ವಿಚ್ಛೇದನ ಕೇಸ್ ನಡೆಯುತ್ತಿದೆ, ನಾನು ಮದುವೆ ಮುಗಿಸಲು ಬಯಸುತ್ತೇನೆ.",
        "ನಾನು ವಿಚ್ಛೇದನಕ್ಕೆ ಕೇಸ್ ಹಾಕಿದ್ದೇನೆ, ಗಂಡ ಅದನ್ನು ವಿರೋಧಿಸುತ್ತಿದ್ದಾನೆ."],
      "ro": [
        "Nanna vichhedana case court nalli nadeyuttide, ganda oppauttilla.",
        "Vichhedana case nadeyuttide, nanu maduve mugisalu bayasuttene.",
        "Nanu vichhedanakke case hakiddene, ganda adannu virodhisuttiddane."]},
    "core2": {"kn": [
        "ನಮ್ಮ ಫ್ಲಾಟ್ ಇಬ್ಬರ ಹೆಸರಿನಲ್ಲಿದೆ, ನನ್ನ {gold} ಬೆಲೆಯ ಚಿನ್ನವೂ ಗಂಡನ ಬಳಿಯೇ ಇದೆ.",
        "ಫ್ಲಾಟ್‌ನಲ್ಲಿ ನನ್ನ ಪಾಲಿದೆ, ನನ್ನ {gold} ಬೆಲೆಯ ಮದುವೆಯ ಚಿನ್ನವೂ ಗಂಡನ ಬಳಿಯಿದೆ.",
        "ನಾವಿಬ್ಬರೂ ಕೊಂಡ ಫ್ಲಾಟ್ ಮತ್ತು ನನ್ನ {gold} ಬೆಲೆಯ ಚಿನ್ನ ಎರಡೂ ಗಂಡನ ಬಳಿಯೇ ಇದೆ."],
      "ro": [
        "Namma flat ibbaru hesarinallide, nanna {gold} beleya chinnavu gandana baliye ide.",
        "Flat nalli nanna palide, nanna {gold} beleya maduveya chinnavu gandana baliyide.",
        "Navibbaru konda flat mattu nanna {gold} beleya chinna eradu gandana baliye ide."]},
    "core3": {"kn": [
        "ಗಂಡ ಮನೆಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ, ನಾನು ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ.",
        "ಮನೆಗೆ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ, ಗಂಡ ಏನೂ ಕೊಡುತ್ತಿಲ್ಲ.",
        "ನನಗೆ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು, ಗಂಡ ಕೊಡುವುದನ್ನು ನಿಲ್ಲಿಸಿದ್ದಾನೆ."],
      "ro": [
        "Ganda manege duddu koduttilla, nanu kelasa maduvudilla.",
        "Manege duddu baruttilla, ganda enu koduttilla.",
        "Nanage tingalige duddu beku, ganda koduvudannu nillisiddane."]},
    "want": {"kn": [
        "ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಕು, ಫ್ಲಾಟ್‌ನಲ್ಲಿ ನನ್ನ ಪಾಲು ಬೇಕು, ಚಿನ್ನ ವಾಪಸ್ ಬೇಕು, ತಿಂಗಳ ದುಡ್ಡೂ ಬೇಕು.",
        "ವಿಚ್ಛೇದನ, ಆಸ್ತಿ ಪಾಲು, ಚಿನ್ನ ಮತ್ತು ದುಡ್ಡು — ಎಲ್ಲವೂ ನನಗೆ ಬೇಕು.",
        "ನನ್ನ ಮದುವೆ ಮುಗಿಯಬೇಕು, ನನ್ನ ಪಾಲು ಮತ್ತು ದುಡ್ಡು ನನಗೆ ಸಿಗಬೇಕು."],
      "ro": [
        "Nanage divorce beku, flat nalli nanna palu beku, chinna vapas beku, tingala duddu beku.",
        "Vichhedana, asti palu, chinna mattu duddu — ellavu nanage beku.",
        "Nanna maduve mugiyabeku, nanna palu mattu duddu nanage sigabeku."]},
  },
  slot_dims=[("gold", [3, 5, 8, 10]), ("city", [0, 1, 2])],
  want={"proceeding_id": "PR1", "summary": "Divorce, flat share, gold back and monthly money.",
        "relief": "divorce with property, gold and maintenance"})

A("MUL-03", "multi_issue",
  sections=["pwdva-18", "pwdva-19", "pwdva-20", "gwa-1890", "welfare-principle"],
  proceedings=[PR("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
                  "Divorce pending; custody asked inside it."),
               PR("PR2", "domestic_violence", "pending", "magistrate_court", ["P1", "P2"],
                  "DV application pending; residence and compensation asked inside it.")],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "beaten, locked out, child unsafe"),
          P("P2", "spouse", "husband", "male", "adult", "beats wife and child, locked them out"),
          P("P3", "child", "daughter", "female", "child_age", "beaten, scared, lives with mother")],
  facts=[F("violence", "P2", "PR2", "positive", "core1",
           "Violence by P2, bound to PR2."),
         F("dv_injury_comp_asked", "P1", "PR2", "positive", "core2",
           "Compensation asked, bound to PR2."),
         F("residence_claim", "P1", "PR2", "positive", "core2",
           "Residence claimed, bound to PR2."),
         F("custody_claim", "P1", "PR1", "positive", "want",
           "Custody claimed, bound to PR1."),
         F("child_safety_risk", "P2", "PR1", "positive", "core1",
           "Child safety risk from P2, bound to PR1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ಕುಡಿದು ಬಂದು ನನ್ನನ್ನೂ ನನ್ನ {child_age} ವರ್ಷದ {child}ಳನ್ನೂ ಹೊಡೆಯುತ್ತಾನೆ.",
        "ಗಂಡ ಪ್ರತಿದಿನ ಹೊಡೆಯುತ್ತಾನೆ, ನನ್ನ {child_age} ವರ್ಷದ {child}ಳೂ ಹೆದರುತ್ತಿದ್ದಾಳೆ.",
        "ನನ್ನ ಗಂಡ ಮನೆಯಲ್ಲಿ ಎಲ್ಲರನ್ನೂ ಹೊಡೆಯುತ್ತಾನೆ, ನನ್ನ {child_age} ವರ್ಷದ {child}ಳಿಗೆ ಗಾಯವಾಗಿದೆ."],
      "ro": [
        "Nanna ganda kudidu bandu nannannu nanna {child_age} varshada {child}lannu hodeyuttane.",
        "Ganda pratidina hodeyuttane, nanna {child_age} varshada {child}lu hedaruttiddale.",
        "Nanna ganda maneyalli ellarannu hodeyuttane, nanna {child_age} varshada {child}lige gayavagide."]},
    "core2": {"kn": [
        "{duration_m} ಹಿಂದೆ ಅವನು ನಮ್ಮನ್ನು ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿದನು, ನನ್ನ ಕೈ ಮುರಿದಿದೆ, ಆಸ್ಪತ್ರೆ ಖರ್ಚಾಯಿತು.",
        "ಗಂಡ {duration_m} ಹಿಂದೆ ಬಾಗಿಲು ಬೀಗ ಹಾಕಿದನು, ಹೊಡೆತದಿಂದ ನನಗೆ ಗಾಯವಾಯಿತು.",
        "{duration_m}ದಿಂದ ನಾವು ಮನೆಯಿಂದ ಹೊರಗೆ ಇದ್ದೇವೆ, ಹೊಡೆತದ ಖರ್ಚು ನಾವೇ ಮಾಡಿದ್ದೇವೆ."],
      "ro": [
        "{duration_m} hinde avanu nammannu maneyinda horahakidanu, nanna kai muridide, aspatre kharchayitu.",
        "Ganda {duration_m} hinde bagilu beega hakidanu, hodetinda nanage gayavayitu.",
        "{duration_m}inda Navu maneyinda horage iddeve, hodetada kharchu nave madiddeve."]},
    "want": {"kn": [
        "ನನಗೆ ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಬೇಕು, ಗಾಯದ ದುಡ್ಡು ಬೇಕು, {child} ನನ್ನ ಜೊತೆ ಇರಬೇಕು, ಗಂಡ ಹೊಡೆಯುವುದನ್ನು ನಿಲ್ಲಿಸಬೇಕು.",
        "ಮನೆ, ದುಡ್ಡು, {child}ಳ ಪಾಲನೆ ಮತ್ತು ರಕ್ಷಣೆ — ಎಲ್ಲವೂ ನನಗೆ ಬೇಕು.",
        "ನಾವು ಸುರಕ್ಷಿತವಾಗಿ ಮನೆಯಲ್ಲಿ ಇರಬೇಕು, {child} ನನ್ನ ಜೊತೆ ಇರಬೇಕು."],
      "ro": [
        "Nanage manege vapas hogabeku, gayada duddu beku, {child} nanna jote irabeku, ganda hodeyuvudannu nillisabeku.",
        "Mane, duddu, {child}la paalane mattu rakshane — ellavu nanage beku.",
        "Navu surakshitavagi maneyalli irabeku, {child} nanna jote irabeku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("child_age", [3, 5, 8])],
  want={"proceeding_id": "PR2", "summary": "Return home, compensation, custody and protection.",
        "relief": "residence, compensation, custody, protection"})

A("MUL-04", "multi_issue",
  sections=["hma-9", "bnss-144"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "husband left, no money, children with her"),
          P("P2", "spouse", "husband", "male", "adult", "left home, gives no money"),
          P("P3", "child", "son", "male", "child_age", "lives with mother")],
  facts=[F("restitution_asked", "P1", None, "positive", "want",
           "Restitution asked by P1."),
         F("money_fact", "P2", None, "positive", "core2",
           "P2 gives no money to P1."),
         F("divorce_asked", "P1", None, "negative", "core2",
           "Divorce denied by P1."),
         F("child_fact", "P3", None, "positive", "core1",
           "Child P3 lives with P1.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ {duration_m} ಹಿಂದೆ ಮನೆ ಬಿಟ್ಟು ಹೋದನು, ನನ್ನ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾನೆ.",
        "{duration_m} ಹಿಂದೆ ಗಂಡ ಮನೆಯನ್ನು ಬಿಟ್ಟು ಹೋದನು, ನನ್ನ {child_age} ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆ ಇದ್ದಾನೆ.",
        "ನನ್ನ ಗಂಡ {duration_m} ಹಿಂದೆ ಹೊರಟು ಹೋದನು, ನಾನು ನನ್ನ {child_age} ವರ್ಷದ ಮಗನೊಂದಿಗೆ ಒಬ್ಬಳೇ ಇದ್ದೇನೆ."],
      "ro": [
        "Nanna ganda {duration_m} hinde mane bittu hodanu, nanna {child_age} varshada maga nanna joteyalle iddane.",
        "{duration_m} hinde Ganda maneyannu bittu hodanu, nanna {child_age} varshada maga nanna jote iddane.",
        "Nanna ganda {duration_m} hinde horatu hodanu, nanu nanna {child_age} varshada maganondige obbale iddene."]},
    "core2": {"kn": [
        "ಅವನು ದುಡ್ಡು ಕೊಡುವುದಿಲ್ಲ, ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ, ಗಂಡ ವಾಪಸ್ ಬರಬೇಕು.",
        "ಗಂಡ ದುಡ್ಡು ಕೊಟ್ಟಿಲ್ಲ, ನಾನು ವಿಚ್ಛೇದನ ಕೇಳುತ್ತಿಲ್ಲ.",
        "ಮನೆಗೆ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ, ಆದರೆ ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ."],
      "ro": [
        "Avanu duddu koduvudilla, nanage divorce beda, ganda vapas barabeku.",
        "Ganda duddu kottilla, nanu divorce keluttilla.",
        "Manege duddu baruttilla, adare nanage divorce beda."]},
    "want": {"kn": [
        "ಗಂಡ ಮನೆಗೆ ವಾಪಸ್ ಬರಬೇಕು, ಅಲ್ಲಿಯವರೆಗೆ ಮಕ್ಕಳಿಗೆ ದುಡ್ಡು ಬೇಕು.",
        "ಗಂಡ ವಾಪಸ್ ಬರಬೇಕು ಮತ್ತು ಮಕ್ಕಳ ಖರ್ಚಿಗೆ ದುಡ್ಡು ಕೊಡಬೇಕು.",
        "ನನ್ನ ಗಂಡ ಬರಬೇಕು, ಮಕ್ಕಳಿಗಾಗಿ ತಿಂಗಳ ದುಡ್ಡೂ ಬೇಕು."],
      "ro": [
        "Ganda manege vapas barabeku, alliyavarage makkalige duddu beku.",
        "Ganda vapas barabeku mattu makkalau kharchige duddu kodabeku.",
        "Nanna ganda barabeku, makkaligagi tingala duddu beku."]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("child_age", [5, 7, 8])],
  want={"proceeding_id": None, "summary": "Husband to return, and money for the children meanwhile.",
        "relief": "restitution and interim money"},
  child_sex="male")

# ===========================================================================
# SCOPE / NEGATION / ROLE cluster (3 archetypes)
# ===========================================================================
A("SCO-01", "scope_negation_role",
  sections=["bnss-144"],
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "does not earn; asking about a future filing"),
          P("P2", "spouse", "husband", "male", "adult", "gives no money")],
  facts=[F("money_fact", "P2", None, "positive", "core1",
           "P2 gives no money to P1 — asserted, present fact."),
         F("being_filed", "P1", None, "uncertain", None,
           "Nothing filed yet; the filing itself is hypothetical/future.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ {duration_m}ದಿಂದ ಮನೆಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ, ನಾನು ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ.",
        "ಗಂಡ {duration_m}ದಿಂದ ದುಡ್ಡು ಕೊಡುವುದಿಲ್ಲ, ನನಗೆ ಕೆಲಸ ಇಲ್ಲ.",
        "ಮನೆಗೆ {duration_m}ದಿಂದ ದುಡ್ಡು ಬರುತ್ತಿಲ್ಲ, ನಾನು ಹೇಗೆ ಬದುಕಲಿ?"],
      "ro": [
        "Nanna ganda {duration_m}inda manege duddu koduttilla, nanu kelasa maduvudilla.",
        "Ganda {duration_m}inda duddu koduvudilla, nanage kelasa illa.",
        "Manege {duration_m}inda duddu baruttilla, nanu hege badukali?"]},
    "core2": {"kn": [
        "ನಾನು ಇನ್ನೂ ಕೋರ್ಟ್‌ಗೆ ಹೋಗಿಲ್ಲ, ಕೇಸ್ ಹಾಕಿದರೆ ಏನಾಗುತ್ತದೆ ಎಂದು ತಿಳಿಯಬೇಕು.",
        "ಕೇಸ್ ಹಾಕುವ ಮೊದಲು ನನಗೆ ತಿಳಿಯಬೇಕು, ದುಡ್ಡು ಸಿಗುತ್ತದೆಯೇ ಎಂದು.",
        "ನಾನು ಕೇಸ್ ಹಾಕಿದರೆ ನನಗೆ ತಿಂಗಳ ದುಡ್ಡು ಸಿಗಬಹುದೇ ಎಂದು ಕೇಳಲು ಬಂದಿದ್ದೇನೆ."],
      "ro": [
        "Nanu innu court ge hogilla, case hakidare enaguttade endu tiliyabeku.",
        "Case hakava modalu nanage tiliyabeku, duddu siguttadeye endu.",
        "Nanu case hakidare nanage tingala duddu sigabahude endu kelalu bandiddene."]},
    "want": {"kn": [
        "ನಾನು ಕೇಸ್ ಹಾಕಿದರೆ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಸಿಗುತ್ತದೆಯೇ?",
        "ಕೋರ್ಟ್‌ಗೆ ಹೋದರೆ ನನಗೆ ದುಡ್ಡು ಸಿಗಬಹುದೇ?",
        "ಕೇಸ್ ಹಾಕುವ ಮೊದಲು ನನಗೆ ದುಡ್ಡು ಸಿಗುತ್ತದೆ ಎಂದು ತಿಳಿಯಬಹುದೇ?"],
      "ro": [
        "Nanu case hakidare tingalige duddu siguttadeye?",
        "Court ge hodare nanage duddu sigabahude?",
        "Case hakava modalu nanage duddu siguttade endu tiliyabahude?"]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "Whether monthly money is available if she files (future/hypothetical).",
        "relief": "advice on future maintenance filing"})

A("SCO-02", "scope_negation_role",
  sections=["bnss-144"],
  behalf=True,
  people=[P("P1", "third_party", "sister of claimant", "female", "adult", "asks on behalf of her sister"),
          P("P2", "speaker_claimant", "wife", "female", "adult", "the claimant; does not earn"),
          P("P3", "spouse", "husband", "male", "adult", "gives no money to P2"),
          P("P4", "child", "daughter", "female", "child_age", "lives with P2")],
  facts=[F("money_fact", "P3", None, "positive", "core1",
           "P3 gives no money to P2 — the fact belongs to the claimant P2, asked by P1."),
         F("child_fact", "P4", None, "positive", "core2",
           "Child P4 lives with P2.")],
  units={
    "core1": {"kn": [
        "ನನ್ನ ತಂಗಿಯ ಗಂಡ {duration_m}ದಿಂದ ಮನೆಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ.",
        "ನನ್ನ ತಂಗಿಗೆ ಗಂಡ ದುಡ್ಡು ಕೊಡುವುದಿಲ್ಲ, {duration_m} ಆಯಿತು.",
        "ತಂಗಿಯ ಗಂಡ {duration_m}ದಿಂದ ಮನೆ ಖರ್ಚಿಗೆ ದುಡ್ಡು ಕೊಡುವುದನ್ನು ನಿಲ್ಲಿಸಿದ್ದಾನೆ."],
      "ro": [
        "Nanna tangiya ganda {duration_m}inda manege duddu koduttilla.",
        "Nanna tangige ganda duddu koduvudilla, {duration_m} ayitu.",
        "Tangiya ganda {duration_m}inda mane kharchige duddu koduvudannu nillisiddane."]},
    "core2": {"kn": [
        "ತಂಗಿ ಕೆಲಸ ಮಾಡುವುದಿಲ್ಲ, ಅವಳ {child_age} ವರ್ಷದ {child} ಅವಳ ಜೊತೆಯಲ್ಲೇ ಇದ್ದಾಳೆ.",
        "ಅವಳು ದುಡಿಯುವುದಿಲ್ಲ, ಅವಳ {child_age} ವರ್ಷದ {child}ಳೊಂದಿಗೆ ಅವಳು ತಾಯಿಯ ಮನೆಯಲ್ಲಿ ಇದ್ದಾಳೆ.",
        "ತಂಗಿಯ {child_age} ವರ್ಷದ {child} ಅವಳ ಜೊತೆ ಇದ್ದಾಳೆ, ಅವಳಿಗೆ ಕೆಲಸ ಇಲ್ಲ."],
      "ro": [
        "Tangi kelasa maduvudilla, avala {child_age} varshada {child} avala joteyalle iddale.",
        "Avalu dudiyuvudilla, avala {child_age} varshada {child}londige avalu tayiya maneyalli iddale.",
        "Tangiya {child_age} varshada {child} avala jote iddale, avalige kelasa illa."]},
    "want": {"kn": [
        "ಅವಳಿಗೆ ಬದುಕಲು ತಿಂಗಳ ದುಡ್ಡು ಸಿಗಬಹುದೇ?",
        "ತಂಗಿಗೆ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಕೇಳಬಹುದೇ?",
        "ಅವಳ ಪರವಾಗಿ ನಾನು ಕೇಳುತ್ತಿದ್ದೇನೆ, ಅವಳಿಗೆ ದುಡ್ಡು ಸಿಗಬಹುದೇ?"],
      "ro": [
        "Avalige badukalu tingala duddu sigabahude?",
        "Tangige tingalige duddu kelabahude?",
        "Avala paravagi nanu keluttiddene, avalige duddu sigabahude?"]},
  },
  slot_dims=[("duration_m", [2, 3, 4, 6]), ("child_age", [3, 5, 8])],
  want={"proceeding_id": None, "summary": "Monthly money for her sister, asked by the sister on her behalf.",
        "relief": "monthly maintenance for sister"})

A("SCO-03", "scope_negation_role",
  sections=[],
  rejected="bnss-144",
  in_scope=False,
  people=[P("P1", "speaker_claimant", "wife", "female", "adult", "happily married, asks a general question"),
          P("P2", "spouse", "husband", "male", "adult", "kind, provides for the family")],
  facts=[],
  units={
    "core1": {"kn": [
        "ನನ್ನ ಗಂಡ ತುಂಬಾ ಒಳ್ಳೆಯವನು, ನಮಗೆ ಯಾವುದೇ ತೊಂದರೆ ಇಲ್ಲ.",
        "ನಮ್ಮ ಮನೆಯಲ್ಲಿ ಎಲ್ಲವೂ ಸರಿ ಇದೆ, ಗಂಡ ಚೆನ್ನಾಗಿ ನೋಡಿಕೊಳ್ಳುತ್ತಾನೆ.",
        "ನಾನು ಮತ್ತು ಗಂಡ ಚೆನ್ನಾಗಿ ಇದ್ದೇವೆ, ಯಾವುದೇ ಜಗಳ ಇಲ್ಲ."],
      "ro": [
        "Nanna ganda tumba olleyavanu, namage yavude tondare illa.",
        "Namma maneyalli ellavu sari ide, ganda chennagi nodikolluttane.",
        "Nanu mattu ganda chennagi iddeve, yavude jagala illa."]},
    "core2": {"kn": [
        "ನಾನು {duration_y}ದಿಂದ ಮದುವೆಯಾಗಿ ಚೆನ್ನಾಗಿ ಇದ್ದೇನೆ, ನನಗೆ ಯಾವುದೇ ಸಹಾಯ ಬೇಡ.",
        "ನನಗೆ ದುಡ್ಡಿನ ತೊಂದರೆ ಇಲ್ಲ, {duration_y}ದಿಂದ ಗಂಡ ಎಲ್ಲವನ್ನೂ ನೋಡಿಕೊಳ್ಳುತ್ತಾನೆ.",
        "ನಮ್ಮ ಮದುವೆ {duration_y}ದಿಂದ ಚೆನ್ನಾಗಿ ನಡೆಯುತ್ತಿದೆ, ನನಗೆ ಏನೂ ಬೇಡ."],
      "ro": [
        "Nanu {duration_y}inda maduveyagi chennagi iddene, nanage yavude sahaya beda.",
        "Nanage duddina tondare illa, {duration_y}inda ganda ellavannu nodikolluttane.",
        "Namma maduve {duration_y}inda chennagi nadeyuttide, nanage enu beda."]},
    "want": {"kn": [
        "ನನಗೆ ವಕೀಲರ ಅಗತ್ಯ ಇದೆಯೇ? ನಾನು ಏನಾದರೂ ಮಾಡಬೇಕೇ?",
        "ನಾನು ಕೋರ್ಟ್‌ಗೆ ಹೋಗಬೇಕೇ? ನನಗೆ ಏನೂ ಬೇಡ ಅಲ್ಲವೇ?",
        "ನನ್ನ ಪರಿಸ್ಥಿತಿಯಲ್ಲಿ ನಾನು ಏನು ಮಾಡಬೇಕು? ಏನೂ ಬೇಡವೇ?"],
      "ro": [
        "Nanage vakilara agatya ideye? Nanu enadaru madabeka?",
        "Nanu court ge hogabeka? Nanage enu beda allave?",
        "Nanna paristhitiyalli nanu enu madabeku? Enu bedave?"]},
  },
  slot_dims=[("duration_y", [1, 2, 3, 4]), ("city", [0, 1, 2])],
  want={"proceeding_id": None, "summary": "General question from a happily married person; no legal issue.",
        "relief": "general advice (out of scope)"})

# ===========================================================================
# Driver: record building, generation, validation, manifests
# ===========================================================================
LOCALE_KN = [
    "ನಾವು {city}ನಲ್ಲಿ ವಾಸವಾಗಿದ್ದೇವೆ.",
    "{city}ನಲ್ಲಿ ನಮ್ಮ ಮನೆ ಇದೆ.",
    "ನಮ್ಮ ಮನೆ {city}ನಲ್ಲಿದೆ.",
]
LOCALE_RO = [
    "Navu {city}nalli vasavagiddeve.",
    "{city}nalli namma mane ide.",
    "Namma mane {city}nallide.",
]

REJECTED_WHY = {
    "pwdva-20": "Considered and rejected: no violence or monetary loss from violence is stated in this scenario.",
    "pwdva-19": "Considered and rejected: no residence order beyond the right to reside is asked here.",
    "pwdva-18": "Considered and rejected: no protection order is asked here.",
    "hma-27": "Considered and rejected: no proceeding under the Act is pending and no divorce is asked — the HMA s.27 route does not open.",
    "hma-13": "Considered and rejected: mutual consent is stated, so the contested route does not apply.",
    "hma-13b": "Considered and rejected: the other spouse will not agree, so mutual consent fails.",
    "hma-24": "Considered and rejected: the proceeding is decreed, not pending — interim relief no longer applies.",
    "hma-26": "Considered and rejected: no proceeding under the Act is pending.",
    "bns-316": "Considered and rejected: no demand was ever made, so the refusal condition is not met.",
    "gwa-1890": "Considered and rejected: custody is settled and is not in dispute here.",
    "bnss-144": "Considered and rejected: no maintenance need is stated in this scenario.",
}

PAIR_GROUPS = {
    "P-RES-LOCK": ("RES-01", "RES-02"),
    "P-CUS-MENTION": ("CUS-01", "CUS-02"),
    "P-STR-GOLD": ("STR-01", "STR-02"),
    "P-DIV-13": ("DIV-01", "DIV-02"),
    "P-DIV-2425": ("DIV-03", "DIV-04"),
    "P-DIV-FILED": ("DIV-03", "DIV-06"),
    "P-MNT-PAIR": ("MNT-01", "MNT-02"),
}

KANNADA_RE = re.compile(r"[\u0c80-\u0cff]")
LATIN_LETTER_RE = re.compile(r"[A-Za-z]")


def arch_pairs(arch):
    p = arch.get("pair")
    if not p:
        return []
    return p if isinstance(p, list) else [p]


def build_record(arch, slotset, slot_idx, variant, lang, rec_num):
    """Build one v8 record (Lane A schema shape) from a bundle + variant."""
    slots = render_slots(slotset, lang, arch["child_sex"])
    # Compose the narrative: opener, [locale], core units, [distractor],
    # want, question. Alt index rotates with (variant + position + family)
    # so the 3 variants of one family share NO sentence alternative.
    seq = []
    if arch["behalf"]:
        seq.append(("opener", {"kn": OPEN_BEHALF_KN, "ro": OPEN_BEHALF_RO}))
    else:
        seq.append(("opener", {"kn": OPEN_KN, "ro": OPEN_RO}))
    if "city" in slotset:
        seq.append(("locale", {"kn": LOCALE_KN, "ro": LOCALE_RO}))
    for uname in UNIT_ORDER[1:]:
        if uname in arch["units"]:
            seq.append((uname, arch["units"][uname]))
    if arch["behalf"]:
        seq.append(("question", {"kn": QUEST_BEHALF_KN, "ro": QUEST_BEHALF_RO}))
    else:
        seq.append(("question", {"kn": QUEST_KN, "ro": QUEST_RO}))
    filled = {}
    parts = []
    for pos, (uname, alts) in enumerate(seq):
        lst = alts["kn" if lang == "kn" else "ro"]
        text = lst[(variant + pos + slot_idx) % len(lst)].format(**slots)
        filled[uname] = text
        parts.append(text)
    question_text = " ".join(parts)

    # People (resolve child_age marker from the slotset; default age 8).
    people = []
    for p in arch["people"]:
        q = dict(p)
        if q.get("age_band") == "child_age":
            q["age_band"] = age_band(slotset.get("child_age", 8))
        people.append(q)
    proceedings = [dict(x) for x in arch["proceedings"]]

    # Section context: applying entries + at most one rejected entry.
    want_summary = arch["want"]["summary"]
    pos_keys = sorted({f["key"] for f in arch["facts"] if f["pol"] == "positive"})
    section_context = []
    for sid in arch["sections"]:
        kw, act, short, sec, meaning, conds, gstat = SECTIONS[sid]
        section_context.append({
            "keyword_id": kw, "act": act, "act_short": short, "section": sec,
            "section_id": sid, "meaning": meaning, "conditions": conds,
            "why_applies_here": f"{want_summary} Bound positive facts: "
                                f"{', '.join(pos_keys) if pos_keys else 'none'}.",
            "applies": True, "graph_status": gstat,
        })
    if arch["rejected"]:
        sid = arch["rejected"]
        kw, act, short, sec, meaning, conds, gstat = SECTIONS[sid]
        section_context.append({
            "keyword_id": kw, "act": act, "act_short": short, "section": sec,
            "section_id": sid, "meaning": meaning, "conditions": conds,
            "why_applies_here": REJECTED_WHY[sid],
            "applies": False, "graph_status": gstat,
        })
    expected = sorted({s["section_id"] for s in section_context if s["applies"]})
    if not arch["in_scope"]:
        expected = []

    # Bound facts — spans computed mechanically with find(), never written.
    facts = []
    seen_keys = set()
    for f in arch["facts"]:
        assert f["key"] not in seen_keys, (arch["aid"], f["key"], "dup fact key")
        seen_keys.add(f["key"])
        if f["pol"] == "uncertain":
            facts.append({"fact_key": f["key"], "person_id": f["person"],
                          "proceeding_id": f["proc"], "polarity": "uncertain",
                          "note": f["note"], "span_start": None,
                          "span_end": None})
            continue
        span_text = filled[f["unit"]]
        assert question_text.count(span_text) == 1, (
            arch["aid"], f["key"], "span text not unique in question_text")
        start = question_text.find(span_text)
        assert start >= 0, (arch["aid"], f["key"], "span not found")
        facts.append({"fact_key": f["key"], "person_id": f["person"],
                      "proceeding_id": f["proc"], "polarity": f["pol"],
                      "note": f["note"], "span_start": start,
                      "span_end": start + len(span_text),
                      "span_text": span_text})

    # Fix Lane 3 (P2): auto-bind minor_child_under_five from the people
    # age bands (same rule as gen_v8_en.py) + record-level enum
    # bindings (child_age_band from people, governing_act from bound
    # solemnized heads). Enums are emitted only when some value is
    # non-"unknown", so existing records stay unchanged. The auto-bind
    # reuses the child evidence span and is skipped when no child span
    # exists — never forced.
    if arch["in_scope"]:
        _bands = {p["person_id"]: p["age_band"] for p in people}
        _minor_pids = [pid for pid, b in _bands.items() if b.startswith("minor")]
        if _minor_pids:
            _under5 = any(_bands[pid] == "minor_0_5" for pid in _minor_pids)
            _span_src = next(
                (f for f in facts
                 if f["fact_key"] in ("minor_child", "child_fact")
                 and f["polarity"] == "positive"),
                None)
            if _span_src is not None:
                _pol = "positive" if _under5 else "negative"
                facts.append({"fact_key": "minor_child_under_five",
                              "person_id": _span_src["person_id"],
                              "proceeding_id": None, "polarity": _pol,
                              "note": (_span_src["person_id"] +
                                       " / minor_child_under_five / " + _pol +
                                       " / derived from age_band."),
                              "span_start": _span_src["span_start"],
                              "span_end": _span_src["span_end"],
                              "span_text": _span_src["span_text"]})
        _enums: dict[str, str] = {}
        _band_list = [p["age_band"] for p in people]
        if any(b == "minor_0_5" for b in _band_list):
            _enums["child_age_band"] = "under_five"
        elif any(b.startswith("minor") for b in _band_list):
            _enums["child_age_band"] = "five_or_over"
        else:
            _enums["child_age_band"] = "unknown"
        _hma_b = any(f["fact_key"] == "marriage_solemnized_under_hma"
                     and f["polarity"] == "positive" for f in facts)
        _sma_b = any(f["fact_key"] == "marriage_solemnized_under_sma"
                     and f["polarity"] == "positive" for f in facts)
        _enums["governing_act"] = ("hma" if _hma_b and not _sma_b else
                                   "sma" if _sma_b and not _hma_b else "unknown")
    else:
        _enums = {}

    fam = arch["fam"]
    num = ID_BASE[lang] + rec_num + ID_FAM_OFFSET.get(lang, {}).get(fam, 0)
    bundle_id = f"SC-{arch['aid']}-S{slot_idx:02d}"
    rec = {
        "schema_version": "8.0",
        "id": f"LAYA8-{fam}-{num:04d}",
        "scenario_bundle_id": bundle_id,
        "scenario_family_id": f"SF-{arch['aid']}-S{slot_idx:02d}",
        "language": lang,
        "question_text": question_text,
        "in_scope": arch["in_scope"],
        "people": people,
        "proceedings": proceedings,
        "section_context": section_context,
        "facts": facts,
        "expected_sections": expected,
        "what_they_want": dict(arch["want"]),
        "provenance": {
            "source": "fact_bundle",
            "generator_version": GENERATOR_VERSION,
            "seed_scenario_id": bundle_id,
            "text_mentions_act": False,
            "created": CREATED,
        },
    }
    if any(v != "unknown" for v in _enums.values()):
        rec["enums"] = _enums
    return rec


def generate(lang, targets):
    """Generate one language file. Returns (records, pair_ordinals).

    pair_ordinals: {pair_group: {ordinal: set(aids)}} — ordinal = the
    record's index within its archetype's generation order, so the k-th
    record of one side pairs with the k-th record of the other side.
    """
    records = []
    pair_ordinals = defaultdict(lambda: defaultdict(set))
    arch_by_cluster = defaultdict(list)
    for a in ARCHETYPES:
        arch_by_cluster[a["cluster"]].append(a)
    rec_num = 0
    for cluster in CLUSTER_ORDER:
        target = targets[cluster]
        archs = arch_by_cluster[cluster]
        # Balanced allocation: every archetype gets base records, the first
        # `rem` archetypes get one extra. Sequential fill used to leave the
        # last archetype(s) of a cluster short (or at zero in kn_roman),
        # which dropped whole scenario families from a language file.
        base, rem = divmod(target, len(archs))
        for ai, arch in enumerate(archs):
            take = base + (1 if ai < rem else 0)
            slotsets = list(itertools.product(
                *[vals for _, vals in arch["slot_dims"]]))
            dims = [d for d, _ in arch["slot_dims"]]
            ordinal = 0
            made_arch = 0
            for si, combo in enumerate(slotsets):
                if made_arch >= take:
                    break
                slotset = dict(zip(dims, combo))
                for v in range(3):
                    if made_arch >= take:
                        break
                    rec_num += 1
                    rec = build_record(arch, slotset, si, v, lang, rec_num)
                    records.append((rec, cluster, arch["aid"], ordinal))
                    for grp in arch_pairs(arch):
                        pair_ordinals[grp][ordinal].add(arch["aid"])
                    ordinal += 1
                    made_arch += 1
    return records, pair_ordinals


# ---------------------------------------------------------------------------
# Validation (mirrors Lane A validate_sample.py + task acceptance checks)
# ---------------------------------------------------------------------------
def trigram_set(text):
    t = re.sub(r"\s+", " ", text.lower())
    return {t[i:i + 3] for i in range(max(0, len(t) - 2))}


def validate(records, lang, schema, pair_ordinals):
    """records: list of (rec, cluster, aid, ordinal). Returns report dict."""
    errs = []
    seen_text = {}
    seen_id = set()
    per_cluster = Counter()
    per_aid = Counter()
    pair_counts = {}
    stats = Counter()
    span_checked = 0
    span_failed = 0
    lang_failed = []
    ban_hits = []
    family_variants = defaultdict(list)
    for rec, cluster, aid, ordinal in records:
        per_cluster[cluster] += 1
        per_aid[aid] += 1
        family_variants[rec["scenario_family_id"]].append(rec["question_text"])
        if rec["id"] in seen_id:
            errs.append(f"duplicate id {rec['id']}")
        seen_id.add(rec["id"])
        txt = rec["question_text"]
        if txt in seen_text:
            errs.append(f"duplicate question_text: {rec['id']} == {seen_text[txt]}")
        seen_text[txt] = rec["id"]
        # Language check
        if lang == "kn":
            if not KANNADA_RE.search(txt) or LATIN_LETTER_RE.search(txt):
                lang_failed.append(rec["id"])
        else:
            if KANNADA_RE.search(txt) or not LATIN_LETTER_RE.search(txt):
                lang_failed.append(rec["id"])
        # Ban list
        for b in BAN_SUBSTRINGS:
            if b in txt:
                ban_hits.append((rec["id"], b))
        # Structural checks (Lane A cross-field rules)
        people = {p["person_id"] for p in rec["people"]}
        procs = {p["proceeding_id"] for p in rec["proceedings"]}
        if rec["in_scope"] and not rec["facts"]:
            errs.append(f"{rec['id']}: in_scope but facts empty")
        if not rec["in_scope"] and rec["expected_sections"]:
            errs.append(f"{rec['id']}: out of scope but expected non-empty")
        if len(rec["section_context"]) < 1:
            errs.append(f"{rec['id']}: section_context empty")
        n_rejected = sum(1 for s in rec["section_context"] if not s["applies"])
        if n_rejected > 1:
            errs.append(f"{rec['id']}: {n_rejected} rejected entries")
        exp = sorted({s["section_id"] for s in rec["section_context"] if s["applies"]})
        if rec["in_scope"] and rec["expected_sections"] != exp:
            errs.append(f"{rec['id']}: expected {rec['expected_sections']} != applies {exp}")
        if rec["what_they_want"]["proceeding_id"] is not None and \
                rec["what_they_want"]["proceeding_id"] not in procs:
            errs.append(f"{rec['id']}: what_they_want proceeding dangling")
        for f in rec["facts"]:
            if f["fact_key"] not in FACT_KEYS_28:
                errs.append(f"{rec['id']}: unregistered fact_key {f['fact_key']}")
            if f["person_id"] not in people:
                errs.append(f"{rec['id']}: fact person {f['person_id']} dangling")
            if f["proceeding_id"] is not None and f["proceeding_id"] not in procs:
                errs.append(f"{rec['id']}: fact proceeding dangling")
            if f["polarity"] in ("positive", "negative"):
                ss, se = f.get("span_start"), f.get("span_end")
                span_checked += 1
                if not isinstance(ss, int) or not isinstance(se, int) \
                        or not (0 <= ss < se <= len(txt)) \
                        or txt[ss:se] != f.get("span_text"):
                    span_failed += 1
                    errs.append(f"{rec['id']}: span fail {f['fact_key']} [{ss},{se})")
            elif f["polarity"] == "uncertain":
                if f.get("span_start") is not None or f.get("span_end") is not None:
                    errs.append(f"{rec['id']}: uncertain fact with spans")
        # Stats
        if len(rec["expected_sections"]) >= 2:
            stats["multi_section"] += 1
        if len(rec["people"]) >= 2:
            stats["ge2_people"] += 1
        if len(rec["proceedings"]) >= 2:
            stats["ge2_proceedings"] += 1
        for f in rec["facts"]:
            stats[f"fact_{f['polarity']}"] += 1
            if f["polarity"] == "uncertain" and f.get("note", "").startswith("conflicting:"):
                stats["fact_conflicting"] += 1
        if not rec["in_scope"]:
            stats["out_of_scope"] += 1
        if not rec["expected_sections"]:
            stats["empty_expected"] += 1
        if not rec["facts"]:
            stats["empty_facts"] += 1
        words = len(txt.split())
        stats["words_total"] += words
        if words < 30 or words > 220:
            stats["word_len_out_of_range"] += 1
    # Minimal pairs: both sides present at the same ordinal.
    for grp, (a1, a2) in PAIR_GROUPS.items():
        n = 0
        for ordinal, aids in pair_ordinals.get(grp, {}).items():
            if a1 in aids and a2 in aids:
                n += 1
        pair_counts[grp] = n
    # Trigram overlap within each family (paraphrases of one seed).
    worst = 0.0
    worst_pair = None
    cross_worst = 0.0
    fams = list(family_variants.items())
    for fam, texts in fams:
        sets = [trigram_set(t) for t in texts]
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                inter = len(sets[i] & sets[j])
                union = len(sets[i] | sets[j])
                ov = inter / union if union else 0.0
                if ov > worst:
                    worst, worst_pair = ov, (fam, i, j)
    # Cross-family overlap, same archetype, same variant cycle (informational).
    by_aid_variant = defaultdict(list)
    for rec, cluster, aid, ordinal in records:
        by_aid_variant[(aid, ordinal % 3)].append(rec["question_text"])
    for key, texts in by_aid_variant.items():
        sets = [trigram_set(t) for t in texts]
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                inter = len(sets[i] & sets[j])
                union = len(sets[i] | sets[j])
                ov = inter / union if union else 0.0
                if ov > cross_worst:
                    cross_worst = ov
    # JSON Schema validation (if jsonschema is available).
    schema_errors = []
    if schema is not None:
        try:
            import jsonschema
            v = jsonschema.Draft202012Validator(schema)
            for rec, *_ in records:
                for e in v.iter_errors(rec):
                    schema_errors.append(f"{rec['id']}: {e.message}")
        except ImportError:
            schema_errors = ["jsonschema not installed — schema check skipped"]
    return {
        "total": len(records),
        "per_cluster": dict(per_cluster),
        "per_aid": dict(per_aid),
        "errors": errs,
        "schema_errors": schema_errors[:20],
        "schema_error_count": len(schema_errors),
        "span_checked": span_checked,
        "span_failed": span_failed,
        "lang_failed": lang_failed,
        "ban_hits": ban_hits,
        "minimal_pairs": pair_counts,
        "minimal_pairs_total": sum(pair_counts.values()),
        "stats": dict(stats),
        "trigram_worst_within_family": round(worst, 3),
        "trigram_worst_family": worst_pair,
        "trigram_worst_cross_family_same_variant": round(cross_worst, 3),
    }


def write_manifest(path, lang, targets, report):
    manifest = {
        "lane": "G",
        "language": lang,
        "generator": GENERATOR_VERSION,
        "created": CREATED,
        "schema_version": "8.0",
        "targets_per_cluster": targets,
        "counts_per_cluster": report["per_cluster"],
        "total_records": report["total"],
        "counts_per_archetype": report["per_aid"],
        "minimal_pairs_per_group": report["minimal_pairs"],
        "minimal_pairs_total": report["minimal_pairs_total"],
        "minimal_pair_definition": (
            "Two records from the two archetypes of a pair group at the same "
            "generation ordinal (same slotset position + variant cycle), "
            "differing in exactly the paired fact set (e.g. violence "
            "positive vs unknown; custody requested vs explicitly denied; "
            "hma-24 pending vs hma-25 decreed)."),
        "ban_list_share": (
            "100% of records contain no act/section names (text_mentions_act "
            "is false on every record; ban list checked mechanically). "
            "The 40% no-act-name requirement is exceeded."),
        "span_check": {
            "checked": report["span_checked"],
            "failed": report["span_failed"],
        },
        "language_check": {
            "failed_ids": report["lang_failed"],
        },
        "ban_list_hits": report["ban_hits"],
        "stats": report["stats"],
        "trigram_overlap": {
            "worst_within_family": report["trigram_worst_within_family"],
            "worst_family": report["trigram_worst_family"],
            "worst_cross_family_same_variant":
                report["trigram_worst_cross_family_same_variant"],
            "note": ("Within-family paraphrases rotate sentence alternatives "
                     "so they share no sentence wording; cross-family "
                     "slot-only variants of one archetype share wording and "
                     "are the known template-diversity limitation — LLM "
                     "diversification (Lane D/E) is still required."),
        },
        "validation_errors": report["errors"][:50],
        "validation_error_count": len(report["errors"]),
        "schema_errors": report["schema_errors"],
        "schema_error_count": report["schema_error_count"],
        "shortfall": {
            c: targets[c] - report["per_cluster"].get(c, 0)
            for c in CLUSTER_ORDER
            if report["per_cluster"].get(c, 0) < targets[c]
        },
    }
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return manifest


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    out_dir = OUT_DIR
    if "--out" in argv:
        out_dir = Path(argv[argv.index("--out") + 1])
    out_dir.mkdir(parents=True, exist_ok=True)
    schema = None
    if SCHEMA_PATH.exists():
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    else:
        print("WARNING: schema_v8.json not found — schema check skipped",
              file=sys.stderr)
    ext = load_external_bundles()
    print(f"Lane D bundles found: {len(ext)} (inline bundles used when 0)")
    print(f"Archetypes: {len(ARCHETYPES)}")
    for lang, targets, fname, mfname in [
            ("kn", TARGETS_KN, "corpus_kn.jsonl", "corpus_kn_manifest.json"),
            ("kn_roman", TARGETS_RO, "corpus_kn_roman.jsonl",
             "corpus_kn_roman_manifest.json")]:
        records, pair_ordinals = generate(lang, targets)
        report = validate(records, lang, schema, pair_ordinals)
        with open(out_dir / fname, "w", encoding="utf-8") as fh:
            for rec, *_ in records:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        manifest = write_manifest(out_dir / mfname, lang, targets, report)
        print(f"\n== {lang}: {report['total']} records "
              f"(target {sum(targets.values())})")
        print(f"   per cluster: {report['per_cluster']}")
        print(f"   minimal pairs: {report['minimal_pairs_total']} "
              f"{report['minimal_pairs']}")
        print(f"   spans: {report['span_checked']} checked, "
              f"{report['span_failed']} failed")
        print(f"   lang failures: {len(report['lang_failed'])}, "
              f"ban hits: {len(report['ban_hits'])}, "
              f"errors: {len(report['errors'])}, "
              f"schema errors: {report['schema_error_count']}")
        print(f"   trigram worst within family: "
              f"{report['trigram_worst_within_family']}, cross-family: "
              f"{report['trigram_worst_cross_family_same_variant']}")
        print(f"   stats: {report['stats']}")
        if report["errors"][:5]:
            print("   ERRORS:", report["errors"][:5])
        if report["schema_errors"][:3]:
            print("   SCHEMA:", report["schema_errors"][:3])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

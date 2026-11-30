#!/usr/bin/env python3
"""Lane F — deterministic English v8 corpus generator (Laya hardcore fine-tune).

Deterministic bundle-driven generator: scenario bundles are authored inline
below (Lane D's generator_v8.1.md prompt and scenario_bundles/ were NOT present
when this lane ran — scenario_bundles/ is empty — so bundles were built here
from docs/hardcore-plan-lanes/lane-01-keywords.md (33 keywords) and
docs/hardcore-plan-lanes/lane-02-template.md (v8 record design, §2 layman
rules, §5.1 allocation, §6 minimums).

Every record is emitted against Lane A's schema
(data/synthetic_v8/schema_v8.json, additionalProperties:false): ONLY the
canonical top-level keys are emitted (id, schema_version, scenario_bundle_id,
scenario_family_id, language, question_text, in_scope, people, proceedings,
section_context, facts, expected_sections, what_they_want, provenance).
Lane 2's fuller skeleton fields (issues/enums/spans/meta/scenario/text) are
NOT emitted — the coordinator canonical shape governs (Lane A divergence note).

Rules honoured here:
- section_context + expected_sections are fixed in the bundle BEFORE any prose
  is composed; prose is then rendered from the bundle (never the reverse).
- Span offsets are computed mechanically with str.find() AFTER the text is
  composed; a missing span raises (record rejected, never guessed).
- Every fact carries person_id + proceeding_id (null stated explicitly).
- Polarity: positive = asserted/supported, negative = explicitly denied,
  uncertain = unknown/hypothetical. Lane A has NO "conflicting" polarity, so
  genuinely disputed facts are encoded as TWO bound facts on the same key with
  different person_ids (one per account); see CONFLICT note in the manifest.
- Layman register: >=80% of records contain no act/section names
  (text_mentions_act=false); the rest may carry one natural lay mention
  ("someone told me about section 125") and are flagged.
- 10 surface templates per cluster; >=40% multi-sentence narratives.
- No sealed material opened; no Kaanoon/Brutal item paraphrased; no accuracy
  claimed. Dual-verifier round-trip + LLM diversification are Lane D/E
  pipeline steps and are NOT done here (provenance.generator_version names
  this deterministic script, so downstream can tell).

Usage: python3 scripts/gen_v8_en.py  (writes corpus_en.jsonl + manifest)
"""
import copy
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "synthetic_v8" / "corpus_en.jsonl"
MANIFEST_PATH = ROOT / "data" / "synthetic_v8" / "corpus_en_manifest.json"
SCHEMA_PATH = ROOT / "data" / "synthetic_v8" / "schema_v8.json"
BUNDLES_DIR = ROOT / "data" / "synthetic_v8" / "scenario_bundles"

SEED = 20261129
CREATED = "2026-11-29"
GENERATOR_VERSION = "gen_v8_en-1.0-deterministic-bundles"

# Cluster targets (task brief): ~35% of ~4,800 total ~= 1,680 EN records.
TARGETS = {
    "residence_lockout": 390,
    "joint_property_stridhan": 320,
    "custody_welfare": 320,
    "divorce_stage": 250,
    "maintenance_enforcement": 160,
    "multi_issue": 140,
    "scope_negation": 105,
    # Fix Lane 3 (P2, 2026-11-30): one kernel per ask family, 30 records
    # each (3 variants x 10 templates) -> 24 kernels x 30 = 720.
    "p2_fact_keys": 720,
}
CLUSTER_FAMILY = {
    "residence_lockout": "RES",
    "joint_property_stridhan": "JNT",
    "custody_welfare": "CUS",
    "divorce_stage": "DIV",
    "maintenance_enforcement": "MNT",
    "multi_issue": "MUL",
    "scope_negation": "SCP",
    "p2_fact_keys": "PFK",
}
FAM2CLUSTER = {v: k for k, v in CLUSTER_FAMILY.items()}
TOTAL_TARGET = sum(TARGETS.values())  # 1685

# ---------------------------------------------------------------------------
# Section library — meanings/conditions/why from Lane 1 keywords + Lane 2 §3.
# keyword_id and graph_status follow Lane A's canonical keyword_registry in
# data/synthetic_v8/schema_v8.json (Lane 1's per-section notes disagreed with
# the registry on 9 sections; the registry governs — see manifest notes).
#   verified = registry keyword-level status verified
#   present_unreviewed = present, needs human legal review
#   present_staged_not_wired = staged, not wired into the graph
#   present_no_verification_recorded = Lane 1 records no verification_status
#     verified but unreviewed, e.g. hma-9, pwdva-22, SMA sections)
# ---------------------------------------------------------------------------
SECTIONS = {
    "bnss-144": dict(keyword_id="maintenance_monthly", act="Bharatiya Nagarik Suraksha Sanhita, 2023",
        act_short="BNSS", section="144", graph_status="verified",
        meaning="A wife, child or parent who cannot support themselves can ask a Magistrate to order monthly maintenance from the person legally bound to maintain them.",
        conditions=["claimant cannot maintain themselves", "respondent has sufficient means", "respondent neglected or refused to maintain"],
        why="{C} cannot maintain themselves; {R} has means and has stopped giving money; no order exists yet.",
        why_no="The claimant earns enough and needs no money from the respondent, so the first maintenance condition fails."),
    "hma-24": dict(keyword_id="maintenance_interim", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="24", graph_status="verified",
        meaning="While a case under the Hindu Marriage Act is going on, a spouse who cannot support themselves can ask the court for monthly money and case expenses until the case ends.",
        conditions=["a proceeding under the Act is pending", "claimant cannot support themselves during the case"],
        why="The proceeding {PR} is pending; {C} does not earn enough to live on while it runs.",
        why_no="No proceeding under the Act is pending, so interim maintenance during a case cannot apply."),
    "hma-25": dict(keyword_id="maintenance_permanent", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="25", graph_status="verified",
        meaning="At or after a divorce, judicial separation or nullity decree, the court can order a lump sum or monthly maintenance for life, looking at both spouses' income, property and conduct.",
        conditions=["an HMA decree is being passed or has already been passed", "application to the court under the Act"],
        why="A decree has been passed in {PR}; {C} asks for a lump sum or monthly maintenance settled with the decree.",
        why_no="{C} states no lump sum or permanent maintenance is wanted, so this section does not apply."),
    "pwdva-20": dict(keyword_id="dv_compensation", act="Protection of Women from Domestic Violence Act, 2005",
        act_short="PWDVA", section="20", graph_status="verified",
        meaning="A woman facing domestic violence can ask the court for money to cover her living expenses and losses caused by the violence, such as medical bills and lost earnings.",
        conditions=["applicant is an aggrieved woman under the Act", "expenses or losses resulted from the domestic violence"],
        why="{C} suffered losses from {R}'s violence and asks for that money back.",
        why_no="No violence is stated, so monetary relief for losses caused by violence does not apply."),
    "pwdva-22": dict(keyword_id="dv_compensation", act="Protection of Women from Domestic Violence Act, 2005",
        act_short="PWDVA", section="22", graph_status="verified",
        meaning="A woman who suffered injuries from domestic violence, including mental torture and emotional distress, can ask the court for compensation for that harm.",
        conditions=["injuries caused by acts of domestic violence"],
        why="{C} was hurt by {R}'s violence and asks for compensation for those injuries.",
        why_no="{C} states no compensation for injuries is wanted, so this section does not apply."),
    "bnss-144-3": dict(keyword_id="maintenance_enforcement", act="Bharatiya Nagarik Suraksha Sanhita, 2023",
        act_short="BNSS", section="144(3)", graph_status="present_unreviewed",
        meaning="If a person ordered to pay maintenance does not pay without good reason, the Magistrate can recover the unpaid amount by warrant and can order imprisonment for each month not paid.",
        conditions=["a maintenance order exists", "failure to comply without sufficient cause"],
        why="An order exists in {PR} and {R} has not paid for months without good reason, so {C} asks for the arrears to be recovered.",
        why_no="No maintenance order exists yet, so enforcement of an order cannot apply."),
    "bnss-146": dict(keyword_id="maintenance_enforcement", act="Bharatiya Nagarik Suraksha Sanhita, 2023",
        act_short="BNSS", section="146", graph_status="present_unreviewed",
        meaning="If circumstances change, the amount of maintenance ordered can be increased, reduced or cancelled.",
        conditions=["a maintenance order exists", "change in the circumstances of payer or recipient"],
        why="An order exists in {PR} and circumstances have changed, so the amount is asked to be changed.",
        why_no="No maintenance order exists yet, so variation of an order cannot apply."),
    "hma-26": dict(keyword_id="custody_proceedings", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="26", graph_status="present_unreviewed",
        meaning="Inside a matrimonial case, the court can decide who the children live with and who pays for their maintenance and education, during the case and in the decree.",
        conditions=["an HMA proceeding is pending or being filed", "the child is a minor"],
        why="The proceeding {PR} is pending and {C} asks the court to decide where {K} lives.",
        why_no="No matrimonial proceeding is pending, so custody inside such a proceeding does not apply."),
    "pwdva-21": dict(keyword_id="custody_proceedings", act="Protection of Women from Domestic Violence Act, 2005",
        act_short="PWDVA", section="21", graph_status="present_unreviewed",
        meaning="Inside a domestic violence case, the Magistrate can grant temporary custody of the children to the woman and fix visitation for the other side.",
        conditions=["a PWDVA application is being heard", "the child is a minor"],
        why="A domestic violence application is being heard and {C} asks for temporary custody of {K}.",
        why_no="No domestic violence application is being heard, so temporary custody inside one does not apply."),
    "hmga-1956-s6": dict(keyword_id="custody_welfare", act="Hindu Minority and Guardianship Act, 1956",
        act_short="HMGA", section="6", graph_status="present_unreviewed",
        meaning="For a Hindu minor child, the father is generally the natural guardian, but the mother is the guardian for a child below five years, and the child's welfare is the top consideration.",
        conditions=["child is a Hindu minor", "child is below five years (mother as guardian)"],
        why="{K} is below five years old and {C} is the mother, so the under-five rule points to her.",
        why_no="{K} is over five years old, so the under-five mother-as-guardian rule does not apply."),
    "gwa-1890": dict(keyword_id="custody_welfare", act="Guardians and Wards Act, 1890",
        act_short="GWA", section="1890", graph_status="present_unreviewed",
        meaning="The court can decide who should be the guardian of a minor child, and it decides based on what is best for the child's welfare.",
        conditions=["child is a minor", "guardianship or custody is in dispute"],
        why="{K} is a minor and {C} and {R} dispute where {K} should live, so the court must decide by welfare.",
        why_no="Where {K} lives is settled and nobody disputes it, so guardianship is not in question."),
    "welfare-principle": dict(keyword_id="custody_welfare", act="—",
        act_short="—", section="welfare principle", graph_status="present_unreviewed",
        meaning="In any decision about a child, the child's welfare — safety, stability, schooling and emotional wellbeing — comes first, above either parent's claim.",
        conditions=["a decision affecting a minor child is being made"],
        why="The decision about {K} must turn on welfare: settled schooling and safety point to {C}.",
        why_no="No decision about a minor child is being asked for, so the welfare principle is not engaged."),
    "hma-27": dict(keyword_id="stridhan_hma27", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="27", graph_status="verified",
        meaning="Property presented at or about the time of the marriage that belongs jointly to husband and wife can be dealt with by the court in the decree in a matrimonial case.",
        conditions=["an HMA proceeding is pending", "property was presented at or about the time of the marriage", "property belongs jointly to both"],
        why="The property was given at the time of the marriage, belongs jointly, and a matrimonial proceeding is on, so {C} asks the court to deal with it in the decree.",
        why_no="{C} has never asked for the property back, so the demand the section needs is missing."),
    "bns-316": dict(keyword_id="stridhan_return", act="Bharatiya Nyaya Sanhita, 2023",
        act_short="BNS", section="316", graph_status="verified",
        meaning="Where property entrusted to a person, such as a wife's gold entrusted to her husband or in-laws, is dishonestly kept, sold or used for their own benefit, it is criminal breach of trust.",
        conditions=["entrustment of property", "dishonest misappropriation, conversion or use in violation of law"],
        why="{C}'s gold was entrusted to {R} and was dishonestly sold or kept for their own use.",
        why_no="Nothing was sold or dishonestly used; the property is only being held, so breach of trust does not apply."),
    "pwdva-17": dict(keyword_id="residence_lockout", act="Protection of Women from Domestic Violence Act, 2005",
        act_short="PWDVA", section="17", graph_status="verified",
        meaning="Every woman in a domestic relationship has the right to live in the shared household, whether or not she owns any share in it, and she cannot be thrown out except as the law allows.",
        conditions=["woman in a domestic relationship", "premises are a shared household"],
        why="{C} lives in the shared household and is being kept out of it, though she owns no share in it.",
        why_no="{C} still lives in the house and has not been kept out, so the right to reside is not in question."),
    "pwdva-18": dict(keyword_id="dv_protection", act="Protection of Women from Domestic Violence Act, 2005",
        act_short="PWDVA", section="18", graph_status="verified",
        meaning="The court can order a person to stop domestic violence and stop threatening, harassing or contacting the woman, and to stay away from places she goes to.",
        conditions=["application under the Act before the Magistrate", "Magistrate prima facie satisfied domestic violence has taken place or is likely"],
        why="{R} threatens and harasses {C}, so {C} asks the court to order him to stop.",
        why_no="No threats or violence are stated, so a protection order does not apply."),
    "pwdva-19": dict(keyword_id="residence_lockout", act="Protection of Women from Domestic Violence Act, 2005",
        act_short="PWDVA", section="19", graph_status="verified",
        meaning="The court can order the respondent to leave the shared household, stop selling it, or pay rent for alternative accommodation of the same standard for the woman.",
        conditions=["domestic violence established in the proceeding", "one of the listed residence directions is sought"],
        why="{C} asks for a residence direction: the respondent must leave, or stop the sale, or pay rent for another place.",
        why_no="{C} asks only for protection from threats, not for any residence direction, so this section does not apply."),
    "pwdva-12": dict(keyword_id="pwdva_procedure", act="Protection of Women from Domestic Violence Act, 2005",
        act_short="PWDVA", section="12", graph_status="present_unreviewed",
        meaning="A woman, a Protection Officer, or someone on her behalf can apply to the Magistrate for relief under the domestic violence law; the first hearing is ordinarily fixed within three days.",
        conditions=["application by the aggrieved person, Protection Officer or another on her behalf"],
        why="{C} has applied under this provision and asks how the case will proceed.",
        why_no="No application under this provision has been made, so it does not apply."),
    "hma-13": dict(keyword_id="divorce_contested", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="13", graph_status="present_no_verification_recorded",
        meaning="Either spouse can ask the court to end a Hindu marriage by divorce on a proved ground such as cruelty, desertion for two years, adultery or conversion.",
        conditions=["valid HMA marriage", "at least one proved ground", "divorce actually asked for"],
        why="{C} asks for divorce on a proved ground and the other side does not agree.",
        why_no="Divorce is not asked for here, so this section does not apply."),
    "hma-13b": dict(keyword_id="divorce_mutual_consent", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="13B", graph_status="present_no_verification_recorded",
        meaning="A husband and wife who both agree the marriage should end, and have lived apart for a year or more, can jointly ask the court for divorce by mutual consent.",
        conditions=["both spouses consent", "living apart for one year or more", "mutual agreement to dissolve"],
        why="{C} and {R} both agree, have lived apart for over a year, and want the marriage ended together.",
        why_no="Both spouses do not agree, or they have not lived apart long enough, so mutual-consent divorce does not apply."),
    "hma-10": dict(keyword_id="judicial_separation", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="10", graph_status="present_unreviewed",
        meaning="A court can order spouses to live apart without ending the marriage; neither party can remarry while the separation decree stands.",
        conditions=["HMA marriage", "at least one ground as for divorce", "petition to the District Court"],
        why="{C} wants to live apart from {R} but does not want a divorce.",
        why_no="{C} wants a divorce, not merely to live apart, so separation alone does not apply."),
    "hma-9": dict(keyword_id="restitution_conjugal", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="9", graph_status="present_unreviewed",
        meaning="Where one spouse has left the other without a good reason, the spouse left behind can ask the court to order the other to come back and live together again.",
        conditions=["valid marriage", "respondent withdrew from the society of the petitioner", "withdrawal without reasonable excuse"],
        why="{R} left {C} without a good reason and {C} wants him to come back and live together again.",
        why_no="{C} does not want the other spouse to come back, so restitution does not apply."),
    "hma-11": dict(keyword_id="nullity_void_voidable", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="11", graph_status="present_unreviewed",
        meaning="A marriage that breaks the basic validity rules, for example where one spouse was already married, is void and can be declared never to have been valid.",
        conditions=["contravention of the validity conditions", "either party may petition"],
        why="The marriage breaks a basic validity rule, so {C} asks for it to be declared void.",
        why_no="{C} asks for divorce, not for the marriage to be declared void, so this section does not apply."),
    "hma-12": dict(keyword_id="nullity_void_voidable", act="Hindu Marriage Act, 1955",
        act_short="HMA", section="12", graph_status="present_unreviewed",
        meaning="A marriage can be annulled where, for example, it was never consummated, consent was got by fraud or force, or the wife was pregnant by another man at the time of marriage.",
        conditions=["one of the voidable grounds", "petition by the aggrieved party"],
        why="A voidable ground exists, so {C} asks for the marriage to be annulled.",
        why_no="No voidable ground is stated, so annulment does not apply."),
    "sma-28": dict(keyword_id="sma_matrimonial", act="Special Marriage Act, 1954",
        act_short="SMA", section="28", graph_status="present_staged_not_wired",
        meaning="A couple married under the Special Marriage Act who both agree the marriage should end, and have lived apart for a year or more, can jointly ask the court for divorce by mutual consent.",
        conditions=["marriage under the Special Marriage Act", "both spouses consent", "living apart for one year or more"],
        why="{C} and {R} had a registered marriage, both agree, and have lived apart for over a year.",
        why_no="The marriage was not under the Special Marriage Act, so this section does not apply."),
    "sma-27": dict(keyword_id="sma_matrimonial", act="Special Marriage Act, 1954",
        act_short="SMA", section="27", graph_status="present_staged_not_wired",
        meaning="Either spouse to a marriage under the Special Marriage Act can ask the court for divorce on a proved ground such as cruelty or desertion for two years.",
        conditions=["marriage under the Special Marriage Act", "at least one proved ground", "divorce actually asked for"],
        why="{C} asks for divorce from a registered marriage on a proved ground.",
        why_no="The marriage was not under the Special Marriage Act, so this section does not apply."),
    "hama-18": dict(keyword_id="hama_maintenance", act="Hindu Adoptions and Maintenance Act, 1956",
        act_short="HAMA", section="18", graph_status="present_unreviewed",
        meaning="A Hindu wife is entitled to be maintained by her husband during her lifetime, and may live separately without losing her claim on grounds such as cruelty or desertion.",
        conditions=["claimant is a Hindu wife", "separate-living ground shown where she lives apart"],
        why="{C} is a Hindu wife living apart for a lawful reason and asks her husband for maintenance.",
        why_no="{C} is not claiming as a Hindu wife under this provision, so it does not apply."),
    "hama-19": dict(keyword_id="hama_maintenance", act="Hindu Adoptions and Maintenance Act, 1956",
        act_short="HAMA", section="19", graph_status="present_unreviewed",
        meaning="A widowed daughter-in-law who cannot maintain herself may claim maintenance from her father-in-law.",
        conditions=["husband dead", "claimant unable to maintain herself from her own means, her husband's estate, or her parents or children"],
        why="{C} is a widowed daughter-in-law with no income and asks {R}, her father-in-law, for maintenance.",
        why_no="{C} is not a widowed daughter-in-law claiming from a father-in-law, so this section does not apply."),
    "hama-20": dict(keyword_id="hama_maintenance", act="Hindu Adoptions and Maintenance Act, 1956",
        act_short="HAMA", section="20", graph_status="present_unreviewed",
        meaning="A Hindu must maintain their minor children and their aged or infirm parents who cannot maintain themselves.",
        conditions=["child is a minor, or parent aged or infirm and unable to maintain themselves"],
        why="{C} is an aged parent who cannot maintain themselves and asks their earning child for maintenance.",
        why_no="The claimant is neither a minor child nor an aged or infirm parent, so this section does not apply."),
    "mwpsc-4": dict(keyword_id="senior_citizen_maintenance", act="Maintenance and Welfare of Parents and Senior Citizens Act, 2007",
        act_short="MWPSC", section="4", graph_status="present_unreviewed",
        meaning="A senior citizen aged sixty or above who cannot maintain themselves from their own earnings or property can claim a monthly allowance from their children before a Tribunal.",
        conditions=["claimant is a senior citizen of 60 or above", "unable to maintain themselves", "application against children"],
        why="{C} is over sixty, has no income of their own, and asks their earning child for a monthly allowance.",
        why_no="{C} is below sixty, so the senior-citizen route does not apply."),
    "jj-adoption-s61": dict(keyword_id="adoption_jj_cara", act="Juvenile Justice (Care and Protection of Children) Act, 2015",
        act_short="JJ Act", section="61", graph_status="present_unreviewed",
        meaning="Adoption of an orphan, abandoned or surrendered child goes through the central adoption authority process, and since 2021 the adoption order is made by the District Magistrate.",
        conditions=["child is orphan, abandoned or surrendered", "adoption follows the authority process"],
        why="{C} wants to adopt a child who has no parents to care for them, through the official adoption process.",
        why_no="This is not an adoption of an orphan, abandoned or surrendered child, so this section does not apply."),
    "pcma-2006-s3": dict(keyword_id="child_marriage", act="Prohibition of Child Marriage Act, 2006",
        act_short="PCMA", section="3", graph_status="present_unreviewed",
        meaning="A person married as a child can ask for the marriage to be annulled, within two years of becoming an adult.",
        conditions=["petitioner was a child at the time of the marriage", "petition within two years after attaining majority"],
        why="{C} was married as a child and now, as an adult, asks for the marriage to be annulled in time.",
        why_no="The marriage was not a child marriage, so annulment under this provision does not apply."),
    "pcma-2006-s12": dict(keyword_id="child_marriage", act="Prohibition of Child Marriage Act, 2006",
        act_short="PCMA", section="12", graph_status="present_unreviewed",
        meaning="A child marriage is void, not merely voidable, where the child was taken or enticed away, compelled or induced by deceit, or sold or trafficked for the purpose of marriage.",
        conditions=["enticement, compulsion, deceit, sale or trafficking for the purpose of marriage"],
        why="{C} was sold for the purpose of marriage as a child, so the marriage is void.",
        why_no="No enticement, compulsion, deceit, sale or trafficking is stated, so voidness under this provision does not apply."),
    "rbd-1969-s13": dict(keyword_id="birth_registration", act="Registration of Births and Deaths Act, 1969",
        act_short="RBD Act", section="13", graph_status="present_unreviewed",
        meaning="A birth that was never registered can still be registered late: a late fee within 30 days, the Registrar's written permission from 30 days to one year, and a First-Class Magistrate's order after one year.",
        conditions=["birth was not registered in time", "delay stage decides whose permission is needed"],
        why="{C} needs {K}'s birth registered late and asks whose permission is needed at this delay.",
        why_no="The birth was registered in time, so late registration does not apply."),
    "rbd-1969-s15": dict(keyword_id="birth_registration", act="Registration of Births and Deaths Act, 1969",
        act_short="RBD Act", section="15", graph_status="present_unreviewed",
        meaning="An entry in the birth register can be corrected or cancelled by the Registrar after inquiry.",
        conditions=["entry is wrong", "correction only by Registrar inquiry"],
        why="{K}'s birth certificate has the wrong date of birth and {C} asks how to get it corrected.",
        why_no="The birth entry is not wrong, so correction does not apply."),
}

# Missing-from-graph entry (Lane 1 M1 succession): section_id MUST be null,
# applies false, note contains 'missing_from_graph' (Lane A schema rule).
MISSING_ENTRY = dict(keyword_id="succession_daughter_share",
    act="Hindu Succession Act, 1956", act_short="HSA", section="6", section_id=None,
    meaning="A daughter has the same share as a son in her father's property. Exact section and share rules to be verified against the statute before any training use.",
    conditions="To be supplied from verified statute text; no conditions are asserted here.",
    why_applies_here="P1 is the daughter of the deceased; P2 (brother) claims everything. The section would apply, but the graph has no record for it, so this record is out-of-scope for the v8 classifier.",
    applies=False, graph_status="missing_from_graph",
    note="missing_from_graph — no section record exists for this keyword in graph v4.2 (Lane 1 M1); no section id is fabricated; record is out-of-scope for training until a verified record exists.")

FACT_KEYS_28 = ["divorce_asked", "mutual_consent", "judicial_separation_only",
    "restitution_asked", "proceeding_pending_hma", "being_filed", "decree",
    "money_fact", "lump_sum_settlement", "existing_order_enforcement",
    "interim_asked", "custody_claim", "child_fact", "minor_child",
    "child_maintenance_only", "school_fees_fact", "child_safety_risk",
    "residence_claim", "coercive_eviction_or_lockout",
    "explicit_residence_order_only", "violence", "dv_injury_comp_asked",
    "stridhan_claim", "stridhan_sold_or_mortgaged", "demand_made",
    "joint_property_claim", "birth_cert_asked", "in_scope",
    # Fix Lane 3 (P2, 2026-11-30): the 36 new classifier heads (FACTS
    # order) + the 4 typed date keys. Enum heads (governing_act,
    # child_age_band, lived_apart_duration, issuing_statute) are NOT
    # bound facts — they go in the record `enums` map. Derivations
    # (domestic_violence_prima_facie, existing_orders,
    # void_voidable_ground) and route-supplied new_route_section are
    # NOT bound either. Name kept for compatibility; 68 keys now.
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
    "new_route_period_end"]

# Fact key -> coarse domain (for multi-issue statistics only; not emitted).
FACT_DOMAIN = {
    "divorce_asked": "divorce", "mutual_consent": "divorce",
    "judicial_separation_only": "divorce", "restitution_asked": "divorce",
    "proceeding_pending_hma": "procedure", "being_filed": "procedure",
    "decree": "procedure", "money_fact": "maintenance",
    "lump_sum_settlement": "maintenance", "existing_order_enforcement": "maintenance",
    "interim_asked": "maintenance", "custody_claim": "custody",
    "child_fact": "custody", "minor_child": "custody",
    "child_maintenance_only": "maintenance", "school_fees_fact": "custody",
    "child_safety_risk": "custody", "residence_claim": "residence",
    "coercive_eviction_or_lockout": "residence",
    "explicit_residence_order_only": "residence", "violence": "violence",
    "dv_injury_comp_asked": "violence", "stridhan_claim": "stridhan",
    "stridhan_sold_or_mortgaged": "stridhan", "demand_made": "stridhan",
    "joint_property_claim": "stridhan", "birth_cert_asked": "procedure",
    "in_scope": "procedure",
    # Fix Lane 3 (P2) domains for the new keys.
    "minor_child_under_five": "custody", "marriage_solemnized_under_hma": "divorce",
    "marriage_solemnized_under_sma": "divorce", "governing_act_confirmed": "divorce",
    "lockout_is_threat_only": "residence", "protection_asked": "violence",
    "pending_dv_proceeding": "procedure", "maintenance_asked": "maintenance",
    "injury_medical_cost": "violence", "marriage_void_asked": "divorce",
    "annulment_fraud_asked": "divorce", "temporary_custody_asked": "custody",
    "judicial_separation_requested": "divorce", "harm_physical": "violence",
    "harm_sexual": "violence", "harm_verbal_emotional": "violence",
    "harm_economic": "violence", "adoption_asked": "custody",
    "child_marriage_relief_asked": "custody", "birth_registration_asked": "procedure",
    "succession_share": "procedure", "succession_will_validity": "procedure",
    "family_court_established": "procedure", "forum_aggrieved_resides": "procedure",
    "forum_cause_arose": "procedure", "forum_place_last_resided": "procedure",
    "forum_place_marriage": "procedure", "forum_place_residence": "procedure",
    "forum_respondent_resides": "procedure", "pending_at_commencement": "procedure",
    "legacy_order_procedure_verified": "maintenance", "reconciled_dates": "procedure",
    "dates_conflicting": "procedure", "issuing_forum": "maintenance",
    "existing_order_statute_bnss144": "maintenance", "new_route_same_claimant": "procedure",
    "filing_date": "procedure", "alleged_conduct_date": "procedure",
    "new_route_period_start": "maintenance", "new_route_period_end": "maintenance",
}

SLOT_POOLS = {
    "d": ["two months ago", "three months ago", "four months ago", "six months ago",
          "eight months ago", "last year", "a year ago", "five months ago"],
    "amt": ["₹8,000", "₹10,000", "₹12,000", "₹15,000", "₹20,000", "₹25,000"],
    "city": ["Bengaluru", "Mysuru", "Hubballi", "Mangaluru", "Belagavi", "Davangere"],
    "name": ["Lakshmi", "Divya", "Anitha", "Rekha", "Suma", "Kavya", "Meena", "Ashwini"],
    "yr": ["2018", "2019", "2020", "2021"],
    "yrs": ["three", "four", "five", "six", "seven"],
}

OPENERS = ["", "I need some guidance. ", "Please help me understand what I can do. ",
           "I am writing because I do not know where to turn. ",
           "This has been going on for a while now. ", "I do not know what to do. "]
CLOSERS = ["What can I do?", "What are my options?", "Can the court help me with this?",
           "Is there anything I can do legally?", "What should I do next?",
           "Please tell me what steps I can take."]
HYPO_CLOSERS = ["If I file a case, what will happen?", "If I go to court, will I get help?",
                "What would happen if I file a case?"]
PROC_CLOSERS = ["Where do I file for this, and how long does it usually take?",
                "Which court do I go to for this, and what papers do I need?"]
EXTRA_CLOSER = "I would be grateful for any guidance."

# ---------------------------------------------------------------------------
# Kernel registry. A kernel is a scenario bundle: sections + facts are fixed
# BEFORE prose; prose is rendered from it by the templates below.
#   facts: (key, person_id, proceeding_id, polarity, ev, [sentence variants])
#     ev = the exact evidence phrase; every sentence variant contains {ev}.
#   ask: (ask_phrase, [ask variants containing {p}])
#   ppl: (person_id, role, relation, sex, age_band, notes)
#   prc: (proceeding_id, type, status, forum, parties, notes)
# ---------------------------------------------------------------------------
KERNELS = []
PAIRS = []  # (pair_id, base_kernel, flipped_kernel, flipped_fact_key, cluster)


def _norm_facts(facts):
    """Canonical fact = (key, person_id, proceeding_id, polarity, ev,
    sentences, about). Kernel tuples written as (key, subject, ABOUT,
    polarity, ev, sentences) have the about-person moved to slot 6 and
    proceeding_id set to None; Lane A has no about_id field (the note
    carries it)."""
    out = []
    for f in facts:
        key, person, proc, pol, ev, sents = f[0], f[1], f[2], f[3], f[4], f[5]
        about = f[6] if len(f) > 6 else None
        if proc in ("P1", "P2", "P3", "P4"):
            about = proc
            proc = None
        assert proc in (None, "PR1", "PR2"), f"bad proceeding_id {proc!r} in {f}"
        out.append((key, person, proc, pol, ev, sents, about))
    return out


def K(code, cluster, sec, ppl, prc, facts, ask, want, relief, tl,
      sum_=None, happened=None, dist=None, pol=None, rej=None, quote=None,
      act=None, lead=None, amb="none", age_choices=None, wtw_proc=None,
      oos=False, rej_why=None, relay_ok=True, keyword_override=None,
      enums=None):
    """Register one scenario bundle (kernel).

    enums: Fix Lane 3 (P2) — kernel-declared record enum bindings
    (lived_apart_duration / issuing_statute); child_age_band and
    governing_act are auto-derived in build_record.
    """
    facts = _norm_facts(facts)
    k = dict(code=code, cluster=cluster, sec=list(sec), rej=list(rej or []),
             ppl=list(ppl), prc=list(prc), facts=list(facts), ask=ask,
             want=want, relief=relief, tl=tl,
             sum_=sum_ or want, happened=happened or want, dist=dist or "None.",
             pol=pol or "", quote=quote, act=act, lead=lead, amb=amb,
             age_choices=age_choices, wtw_proc=wtw_proc, oos=oos,
             rej_why=rej_why or {}, relay_ok=relay_ok,
             keyword_override=keyword_override or {},
             enums=dict(enums or {}))
    KERNELS.append(k)
    return k


def with_fact(kernel, key, polarity=None, ev=None, sentences=None):
    """Deep-copy a kernel replacing one named fact's polarity/ev/sentences."""
    k = copy.deepcopy(kernel)
    for i, f in enumerate(k["facts"]):
        if f[0] == key:
            nf = list(f)
            if polarity is not None:
                nf[3] = polarity
            if ev is not None:
                nf[4] = ev
            if sentences is not None:
                nf[5] = sentences
            k["facts"][i] = tuple(nf)
            return k
    raise KeyError(f"fact {key} not in kernel {kernel['code']}")


def with_sec(kernel, sec, rej=None):
    k = copy.deepcopy(kernel)
    k["sec"] = list(sec)
    k["rej"] = list(rej or [])
    return k


def set_field(kernel, **kw):
    k = copy.deepcopy(kernel)
    k.update(kw)
    return k


# ---------------------------------------------------------------------------
# Text assembly — 10 surface templates per cluster.
# ---------------------------------------------------------------------------
def draw_slots(k, rng):
    slots = {name: rng.choice(pool) for name, pool in SLOT_POOLS.items()}
    if k.get("age_choices"):
        phrase, band = rng.choice(k["age_choices"])
        slots["age"] = phrase
        slots["age_num"] = phrase.split("-")[0]
        slots["band"] = band
    return slots


def fmt(s, slots, ev=None, p=None):
    kw = dict(slots)
    if ev is not None:
        kw["ev"] = ev
    if p is not None:
        kw["p"] = p
    return s.format(**kw)


def assemble(k, tidx, rng, slots):
    """Return (question_text, modality, ask_phrase)."""
    fact_sents, fact_evs = [], []
    if k.get("prose"):
        # Out-of-scope kernels: prose-only sentences; no facts are emitted.
        fact_sents = [fmt(x, slots) for x in k["prose"]]
        fact_evs = []
    for f in k["facts"]:
        ev = fmt(f[4], slots)
        sent = fmt(rng.choice(f[5]), slots, ev=ev)
        # Double-subject guard: variants like "My husband {ev}" with an ev
        # starting "he ..." render as "My husband he ...". Strip the leading
        # subject word; the ev itself carries the subject.
        sent = re.sub(r"^(My husband|My wife|My son|My daughter|My mother-in-law|"
                      r"My father-in-law|He|She|They) (he|she|they|it|my|her|his|their|I|we) ",
                      r"\2 ", sent, count=1)
        # Sentence-initial evidence: capitalise so the sentence reads
        # correctly; the span phrase is capitalised identically.
        if sent.startswith(ev):
            sent = sent[0].upper() + sent[1:]
            ev = ev[0].upper() + ev[1:]
        fact_evs.append(ev)
        fact_sents.append(sent)
    ask_phrase = fmt(k["ask"][0], slots)
    ask_sent = fmt(rng.choice(k["ask"][1]), slots, p=ask_phrase)
    opener = rng.choice(OPENERS)
    closer = rng.choice(CLOSERS)
    modality = "present"
    denied_idx = [i for i, f in enumerate(k["facts"]) if f[3] == "negative"]

    if tidx == 0:  # standard
        text = opener + " ".join(fact_sents) + " " + ask_sent + " " + closer
    elif tidx == 1:  # question-first
        text = ask_sent + " " + " ".join(fact_sents) + " " + closer
    elif tidx == 2:  # timeline lead
        lead = (fmt(k["lead"], slots) + " ") if k.get("lead") else opener
        text = lead + " ".join(fact_sents) + " " + ask_sent + " " + closer
    elif tidx == 3:  # quoted speech
        q = fmt(k["quote"], slots) + " " if k.get("quote") else opener
        text = q + " ".join(fact_sents) + " " + ask_sent + " " + closer
    elif tidx == 4:  # relayed by a relative (quoted modality)
        if k.get("relay_ok", True):
            text = ("I am asking for my sister. She told me this in her own words: "
                    + " ".join(fact_sents) + " " + ask_sent + " " + closer)
            modality = "quoted"
        else:
            text = opener + " ".join(fact_sents) + " " + ask_sent + " " + closer
    elif tidx == 5:  # hypothetical
        text = " ".join(fact_sents) + " " + ask_sent + " " + rng.choice(HYPO_CLOSERS)
        modality = "hypothetical"
    elif tidx == 6:  # short direct
        text = " ".join(fact_sents) + " " + ask_sent
    elif tidx == 7:  # long narrative, facts reversed
        text = (opener + " ".join(reversed(fact_sents)) + " " + ask_sent + " "
                + closer + " " + EXTRA_CLOSER)
    elif tidx == 8:  # negation-led
        if denied_idx:
            i = denied_idx[0]
            rest = [s for j, s in enumerate(fact_sents) if j != i]
            text = fact_sents[i] + " " + " ".join(rest) + " " + ask_sent + " " + closer
        else:
            text = opener + " ".join(fact_sents) + " " + ask_sent + " " + closer
    else:  # procedural
        text = (" ".join(fact_sents) + " " + ask_sent + " "
                + rng.choice(PROC_CLOSERS))
    return re.sub(r"\s+", " ", text).strip(), modality, ask_phrase, fact_evs


def span_of(text, phrase, what):
    i = text.find(phrase)
    if i < 0:
        raise ValueError(f"span not found for {what}: {phrase!r} in {text!r}")
    return i, i + len(phrase), phrase


def build_section_context(k, claimant="P1", respondent="P2", child="P3", proc="PR1"):
    ctx = []
    for sid in k["sec"]:
        s = SECTIONS[sid]
        why = s["why"].format(C=claimant, R=respondent, K=child, PR=proc)
        ctx.append({
            "keyword_id": k.get("keyword_override", {}).get(sid, s["keyword_id"]),
            "act": s["act"], "act_short": s["act_short"],
            "section": s["section"], "section_id": sid, "meaning": s["meaning"],
            "conditions": list(s["conditions"]), "why_applies_here": why,
            "applies": True, "graph_status": s["graph_status"],
        })
    for sid in k["rej"][:1]:  # at most ONE considered-and-rejected entry
        s = SECTIONS[sid]
        why = k["rej_why"].get(sid) or ("Considered and rejected: " + s["why_no"])
        ctx.append({
            "keyword_id": k.get("keyword_override", {}).get(sid, s["keyword_id"]),
            "act": s["act"], "act_short": s["act_short"],
            "section": s["section"], "section_id": sid, "meaning": s["meaning"],
            "conditions": list(s["conditions"]), "why_applies_here": why,
            "applies": False, "graph_status": s["graph_status"],
        })
    return ctx


def build_record(k, tidx, vidx, seq, counter, seed_tag=None):
    """Build one v8 record (canonical Lane A shape) from a kernel.

    seed_tag: when given (minimal pairs), both members share one seed so
    slots/sentence choices match and only the flipped fact differs.
    """
    rng = random.Random(f"{SEED}:{seed_tag or k['code']}:{tidx}:{vidx}")
    slots = draw_slots(k, rng)
    text, modality, ask_phrase, fact_evs = assemble(k, tidx, rng, slots)
    words = len(text.split())
    if not (30 <= words <= 220):
        raise ValueError(f"{k['code']} t{tidx} v{vidx}: {words} words (need 30-220): {text!r}")

    # Act-mention rotation: ~15% of records whose kernel offers a lay mention.
    mentions_act = False
    if k.get("act") and counter % 20 in (0, 1, 2):
        text = re.sub(r"\s+", " ", (text + " " + fmt(k["act"], slots)).strip())
        mentions_act = True

    fam = CLUSTER_FAMILY[k["cluster"]]
    rec_id = f"LAYA8-{fam}-{seq:04d}"
    bundle_id = f"SC-{k['code']}-{vidx}"
    family_id = f"SF-{k['code']}"

    # People (sex mapped to Lane A enum; age_band from the drawn age choice).
    people = []
    for (pid, role, relation, sex, band, notes) in k["ppl"]:
        people.append({
            "person_id": pid, "role": role, "relation": relation, "sex": sex,
            "age_band": fmt(band, slots), "notes": fmt(notes, slots),
        })

    proceedings = []
    for (pid, ptype, status, forum, parties, notes) in k["prc"]:
        proceedings.append({
            "proceeding_id": pid, "type": ptype, "status": status,
            "forum": forum, "parties": list(parties), "notes": fmt(notes, slots),
        })

    if k.get("oos"):
        # Out-of-scope pattern (Lane A sample_oos_en.json): facts [], expected [],
        # one missing_from_graph entry, in_scope false.
        return {
            "id": rec_id, "schema_version": "8.0",
            "scenario_bundle_id": bundle_id, "scenario_family_id": family_id,
            "language": "en", "question_text": text, "in_scope": False,
            "people": people, "proceedings": proceedings,
            "section_context": [copy.deepcopy(MISSING_ENTRY)],
            "facts": [], "expected_sections": [],
            "what_they_want": {"proceeding_id": None,
                               "summary": fmt(k["want"], slots),
                               "relief": fmt(k["relief"], slots)},
            "provenance": {"source": "fact_bundle",
                           "generator_version": GENERATOR_VERSION,
                           "seed_scenario_id": bundle_id,
                           "text_mentions_act": mentions_act, "created": CREATED},
        }, modality, mentions_act

    facts = []
    for f, ev in zip(k["facts"], fact_evs):
        key, person_id, proc_id, polarity = f[0], f[1], f[2], f[3]
        if polarity in ("positive", "negative"):
            ss, se, st = span_of(text, ev, f"fact {key}")
            facts.append({"fact_key": key, "person_id": person_id,
                          "proceeding_id": proc_id, "polarity": polarity,
                          "span_start": ss, "span_end": se, "span_text": st,
                          "note": (f"{person_id} / {key} / {polarity}" +
                                   (f" / about {f[6]}." if len(f) > 6 and f[6] else "."))})
        else:  # uncertain: spans must be null
            facts.append({"fact_key": key, "person_id": person_id,
                          "proceeding_id": proc_id, "polarity": "uncertain",
                          "span_start": None, "span_end": None,
                          "note": (f"{person_id} / {key} / uncertain" +
                                   (f" / about {f[6]}." if len(f) > 6 and f[6] else "."))})

    # Fix Lane 3 (P2): auto-bind minor_child_under_five from the people
    # age bands. Positive iff any minor child is minor_0_5; negative iff
    # a minor child exists but none is under five. Reuses the child
    # evidence span (minor_child / child_fact); skipped when no child
    # span exists — never forced (span_of raises on a missing phrase).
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
                          "span_start": _span_src["span_start"],
                          "span_end": _span_src["span_end"],
                          "span_text": _span_src["span_text"],
                          "note": (_span_src["person_id"] +
                                   " / minor_child_under_five / " + _pol +
                                   " / derived from age_band.")})

    # Fix Lane 3 (P2): record-level enum bindings. child_age_band and
    # governing_act are derived here from people / bound facts; the
    # kernel may declare lived_apart_duration / issuing_statute (its
    # declaration wins). Emitted only when the kernel declares enums
    # or some value is non-"unknown", so existing records stay unchanged.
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
    _enums.update(k.get("enums") or {})

    ctx = build_section_context(k)
    expected = sorted(sid for sid in k["sec"])
    wtw_proc = k.get("wtw_proc")
    rec = {
        "id": rec_id, "schema_version": "8.0",
        "scenario_bundle_id": bundle_id, "scenario_family_id": family_id,
        "language": "en", "question_text": text, "in_scope": True,
        "people": people, "proceedings": proceedings,
        "section_context": ctx, "facts": facts,
        "expected_sections": expected,
        "what_they_want": {"proceeding_id": wtw_proc,
                           "summary": fmt(k["want"], slots),
                           "relief": fmt(k["relief"], slots)},
        "provenance": {"source": "fact_bundle",
                       "generator_version": GENERATOR_VERSION,
                       "seed_scenario_id": bundle_id,
                       "text_mentions_act": mentions_act, "created": CREATED},
    }
    if k.get("enums") or any(v != "unknown" for v in _enums.values()):
        rec["enums"] = _enums
    return rec, modality, mentions_act


# ---------------------------------------------------------------------------
# Validation (mechanical; mirrors Lane A validate_sample.py + Lane 2 §5.2.4)
# ---------------------------------------------------------------------------
def validate_record(rec, schema):
    errs = []
    text = rec["question_text"]
    people = {p["person_id"] for p in rec["people"]}
    procs = {p["proceeding_id"] for p in rec["proceedings"]}
    for i, f in enumerate(rec["facts"]):
        tag = f"facts[{i}] ({f['fact_key']})"
        if f["fact_key"] not in FACT_KEYS_28:
            errs.append(f"{tag}: fact_key not in 28-key enum")
        if f["person_id"] not in people:
            errs.append(f"{tag}: person_id not in people[]")
        if f["proceeding_id"] is not None and f["proceeding_id"] not in procs:
            errs.append(f"{tag}: proceeding_id not in proceedings[]")
        ss, se = f.get("span_start"), f.get("span_end")
        if f["polarity"] in ("positive", "negative"):
            if not isinstance(ss, int) or not isinstance(se, int):
                errs.append(f"{tag}: needs int spans")
            elif not (0 <= ss < se <= len(text)):
                errs.append(f"{tag}: span [{ss},{se}) out of bounds (len={len(text)})")
            elif text[ss:se] != f.get("span_text"):
                errs.append(f"{tag}: span_text mismatch {text[ss:se]!r} != {f.get('span_text')!r}")
        elif f["polarity"] == "uncertain":
            if ss is not None or se is not None:
                errs.append(f"{tag}: uncertain fact must have null spans")
    if rec["what_they_want"]["proceeding_id"] is not None and \
            rec["what_they_want"]["proceeding_id"] not in procs:
        errs.append("what_they_want.proceeding_id not in proceedings[]")
    applies_true = sorted(e["section_id"] for e in rec["section_context"]
                          if e["applies"] and e.get("section_id"))
    if sorted(rec["expected_sections"]) != applies_true:
        errs.append(f"expected {rec['expected_sections']} != applies:true {applies_true}")
    if sum(1 for e in rec["section_context"] if not e["applies"]) > 1:
        errs.append("more than one applies:false entry")
    if len(rec["section_context"]) < 1:
        errs.append("section_context empty")
    if rec["in_scope"] and not rec["facts"]:
        errs.append("in_scope true but facts[] empty")
    if not rec["in_scope"] and rec["expected_sections"]:
        errs.append("in_scope false but expected_sections non-empty")
    if schema is not None:
        try:
            import jsonschema
            v = jsonschema.Draft202012Validator(schema)
            errs += [f"schema: {e.message} (at {list(e.absolute_path)})"
                     for e in sorted(v.iter_errors(rec), key=lambda e: e.path)]
        except ImportError:
            pass
    return errs


def trigram_set(text):
    toks = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(toks[i:i + 3]) for i in range(max(0, len(toks) - 2))}


def eightgram_set(text):
    toks = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(toks[i:i + 8]) for i in range(max(0, len(toks) - 7))}

# ===========================================================================
# KERNELS — scenario bundles (sections + facts fixed BEFORE prose)
# People shorthands (tuples: person_id, role, relation, sex, age_band, notes)
# ===========================================================================
WIFE = ("P1", "speaker_claimant", "wife", "female", "adult", "does not earn")
WIFE_EARNS = ("P1", "speaker_claimant", "wife", "female", "adult", "earns well")
HUSB = ("P2", "spouse", "husband", "male", "adult", "employed, earns salary")
MIL = ("P3", "in_law", "mother-in-law", "female", "senior", "lives in the shared house")
FIL = ("P3", "in_law", "father-in-law", "male", "senior", "lives in the shared house")
MOTHER = ("P1", "speaker_claimant", "mother", "female", "adult", "child lives with her")
FATHER = ("P2", "spouse", "father", "male", "adult", "threatens to take the child")


def CHILD(sex="female", rel="daughter"):
    return ("P3", "child", rel, sex, "{band}", "{age} old, lives with mother")


def DIV_PENDING():
    return [("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
             "Divorce case pending; other relief is asked inside it.")]


# ---------------------------------------------------------------------------
# Residence & lockout / DV (12 kernels)
# ---------------------------------------------------------------------------
K("RES-01", "residence_lockout", ["pwdva-17", "pwdva-19"], [WIFE, HUSB], [],
  [("coercive_eviction_or_lockout", "P2", None, "positive",
    "changed the locks while I was away",
    ["My husband {ev}.", "He {ev} last week, and now I cannot get into my own house.",
     "When I came back from my mother's house, I found he had {ev}."]),
   ("residence_claim", "P1", None, "positive", "I want to live in my own house",
    ["{ev}, the house I have lived in since our marriage.",
     "All I ask is that {ev} again.", "I have nowhere else to go, and {ev}."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want to go back home.", "To be clear, {ev}.",
     "{ev} — I just want my home back."])],
  ("stay in my own house",
   ["I want to {p}.", "All I want is to {p}.", "Can the court help me {p}?"]),
  "To go back and live in the shared house.", "return to the shared household",
  "Locked out last week; no case filed.",
  sum_="Wife locked out of the shared house by her husband; wants to return.",
  happened="Husband changed the locks while she was away; she cannot enter her own house.",
  dist="Divorce is mentioned only to say it is NOT wanted.",
  pol="Residence requested; divorce explicitly denied.",
  rej=["pwdva-18"], quote="He told me, 'This is my house, do not come back.'",
  act="Someone told me there is a domestic violence law. Does it cover my situation?",
  lead="We married in {yr}, and I have lived in that house ever since.")

K("RES-02", "residence_lockout", ["pwdva-17", "pwdva-18", "pwdva-19"], [WIFE, HUSB, MIL], [],
  [("coercive_eviction_or_lockout", "P3", None, "positive",
    "bolted the door and would not let me in",
    ["My mother-in-law {ev}.", "She {ev} when I came back from the market.",
     "Yesterday my mother-in-law {ev}."]),
   ("violence", "P2", None, "positive", "he keeps threatening to throw me out",
    ["My husband {ev}.", "{ev} every time we argue.",
     "He shouts at me and {ev}."]),
   ("residence_claim", "P1", None, "positive", "I want to stay in the house I live in",
    ["{ev} without being harassed.", "All I ask is that {ev}.",
     "{ev}, and I want the threats to stop."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want to live in peace in my house.", "To be clear, {ev}."])],
  ("live in my own house without fear",
   ["I want to {p}.", "All I ask is to {p}.", "Can the court help me {p}?"]),
  "To stay in the shared house without threats.", "stay in the shared household",
  "Bolted out yesterday; threats ongoing; no case filed.",
  sum_="Mother-in-law bolted the wife out; husband threatens to throw her out.",
  happened="In-laws bolted the door; husband threatens eviction daily.",
  dist="Divorce is mentioned only to say it is NOT wanted.",
  pol="Residence and protection requested; divorce denied.",
  quote="My mother-in-law said, 'You do not belong in this house any more.'",
  act="Someone told me there is a domestic violence law. Does it cover my situation?")

K("RES-03", "residence_lockout", ["pwdva-17", "pwdva-18", "pwdva-19"],
  [WIFE, HUSB, CHILD()], [],
  [("coercive_eviction_or_lockout", "P2", None, "positive",
    "threw my bags out onto the street",
    ["My husband {ev}.", "He {ev} yesterday evening.",
     "After a fight he {ev} and told me never to come back."]),
   ("violence", "P2", None, "positive", "he shouted that I should never come back",
    ["{ev} in front of our neighbours.", "He {ev}.",
     "He was shouting, and {ev}."]),
   ("residence_claim", "P1", None, "positive",
    "I want him to leave the house so I can stay",
    ["{ev} with my daughter.", "All I ask is that {ev}.", "{ev}."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}, and she saw everything happen."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}, and she is scared."]),
   ("custody_claim", "P1", None, "negative",
    "I am not asking the court about where my daughter lives",
    ["{ev}; she is with me and that is settled.", "{ev}."])],
  ("make him leave the house",
   ["I want the court to {p}.", "Can the court {p}?", "Please help me {p}."]),
  "For the husband to leave so she and her daughter can stay.",
  "make the husband leave the shared household",
  "Thrown out yesterday; no case filed.",
  sum_="Husband threw wife's bags out; she wants him to leave the house.",
  happened="Husband threw her bags out and shouted at her to never return.",
  dist="Custody is mentioned only to say where the child lives is settled.",
  pol="Residence requested; custody explicitly not requested.",
  age_choices=[("six-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12"),
               ("nine-year-old", "minor_6_12")],
  quote="He shouted, 'Take your bags and never come back.'",
  act="Someone told me there is a domestic violence law. Does it cover my situation?")

K("RES-04", "residence_lockout", ["pwdva-17", "pwdva-19"], [WIFE, HUSB], [],
  [("residence_claim", "P1", None, "positive", "stop him from selling our house",
    ["I want the court to {ev}.", "He is trying to sell the house, and I want to {ev}.",
     "I need help to {ev} while we are still married."]),
   ("violence", "P2", None, "negative", "he has never hit me",
    ["{ev}, but he is selling the house behind my back.", "{ev}."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want the house to stay.", "To be clear, {ev}."])],
  ("stop the sale of our house",
   ["I want to {p}.", "Can the court {p}?", "Please help me {p}."]),
  "To stop the husband selling the shared house.", "stop sale of the shared household",
  "Sale threatened this week; no case filed.",
  sum_="Husband is trying to sell the shared house; wife wants the sale stopped.",
  happened="Husband is showing the house to buyers without telling her.",
  dist="No violence is stated; divorce is NOT wanted.",
  pol="Residence order requested; violence explicitly denied.",
  rej=["pwdva-18"],
  rej_why={"pwdva-18": "Considered and rejected: the threat is to sell the house, not to harm her, so a protection order does not apply."},
  act="My neighbour said the court can stop a house sale. Is that true?")

K("RES-05", "residence_lockout", ["pwdva-17", "pwdva-19"],
  [WIFE, HUSB, CHILD()], [],
  [("coercive_eviction_or_lockout", "P2", None, "positive",
    "he cut off the water and electricity to force me out",
    ["My husband {ev}.", "He {ev} last month.", "{ev}, so I cannot live there any more."]),
   ("violence", "P2", None, "positive", "he shouts at me and pushes me around",
    ["{ev} almost every day.", "He {ev}.", "At home {ev}."]),
   ("residence_claim", "P1", None, "positive",
    "I need rent for another house of the same standard",
    ["{ev} for my daughter and me.", "All I ask is that {ev}.", "{ev}."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."])],
  ("rent for another house to live in",
   ["I need {p}.", "Can the court order {p}?", "All I ask is {p}."]),
  "Rent for alternative accommodation of the same standard.",
  "rent for alternative accommodation",
  "Utilities cut off last month; living at mother's house now.",
  sum_="Husband made the house unliveable; wife needs rent for another place.",
  happened="Husband cut off water and electricity to force her out.",
  dist="She does not ask to return to the house, only for rent elsewhere.",
  pol="Residence order (rent) requested.",
  age_choices=[("four-year-old", "minor_0_5"), ("three-year-old", "minor_0_5"),
               ("five-year-old", "minor_0_5")],
  quote="He said, 'If you want water, go and live with your mother.'")

K("RES-06", "residence_lockout", ["pwdva-17", "pwdva-18", "pwdva-19", "pwdva-20"],
  [WIFE, HUSB], [],
  [("violence", "P2", None, "positive", "he beat me badly last week",
    ["My husband {ev}.", "Last week {ev}.", "{ev}, and I had to go to hospital."]),
   ("coercive_eviction_or_lockout", "P2", None, "positive",
    "he threw me out of the house the same night",
    ["{ev} after beating me.", "After that {ev}.", "{ev}."]),
   ("dv_injury_comp_asked", "P1", None, "positive", "I need money for my hospital bills",
    ["{ev} after the beating.", "All I ask is that {ev}.", "{ev}."]),
   ("residence_claim", "P1", None, "positive", "I want to go back to my house",
    ["{ev} once it is safe.", "All I ask is that {ev}.", "{ev}."])],
  ("my hospital bills paid",
   ["I need to get {p}.", "Can the court order {p}?", "Please help me get {p}."]),
  "Hospital bills paid and return to the house safely.",
  "money for hospital bills and return to the house",
  "Beaten and thrown out last week; no case filed.",
  sum_="Wife beaten and thrown out; needs hospital bills and her house back.",
  happened="Husband beat her badly and threw her out the same night.",
  dist="Divorce is not asked; only safety, money and the house.",
  pol="Protection, residence and monetary relief requested.",
  quote="He shouted, 'Get out of my house.'",
  act="Someone told me there is a domestic violence law. Does it cover my situation?")

K("RES-07", "residence_lockout", ["pwdva-18", "pwdva-20"], [WIFE, HUSB], [],
  [("violence", "P2", None, "positive",
    "he takes all my earnings and gives me nothing",
    ["My husband {ev}.", "He {ev} and does not let me keep any money.",
     "{ev}, and he does not let me work outside the house."]),
   ("money_fact", "P2", None, "positive", "I have no money of my own to live on",
    ["{ev}.", "He gives me nothing, so {ev}.", "{ev}, and I depend on him for everything."]),
   ("residence_claim", "P1", None, "negative",
    "I still live in our house; nobody has thrown me out",
    ["{ev}.", "To be clear, {ev}."])],
  ("monthly money to live on",
   ["All I need is {p}.", "What I need is {p}.", "Can the court order {p}?"]),
  "Monthly money to live on while still in the house.",
  "monthly money to live on",
  "Money controlled for months; no case filed.",
  sum_="Husband controls all money and will not let wife work; she needs money.",
  happened="Husband takes her earnings and gives her nothing to live on.",
  dist="She has NOT been thrown out; residence is not in question.",
  pol="Protection and monetary relief requested; residence explicitly not claimed.",
  rej=["pwdva-17"],
  rej_why={"pwdva-17": "Considered and rejected: she still lives in the house and has not been kept out, so the right to reside is not in question."},
  quote="He said, 'You will not work, and you will not keep any money.'",
  act="I heard there is a domestic violence law. Does controlling all the money count?")

K("RES-08", "residence_lockout", ["pwdva-18", "pwdva-20"], [WIFE, HUSB], [],
  [("violence", "P2", None, "positive", "he comes home drunk and hits me",
    ["My husband {ev}.", "Almost every night {ev}.", "{ev} when he has been drinking."]),
   ("dv_injury_comp_asked", "P1", None, "positive",
    "I need money for the medicines I had to buy",
    ["{ev} after he hit me.", "All I ask is that {ev}.", "{ev}."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev} yet; I only want the beatings to stop.", "To be clear, {ev}."])],
  ("stop him from coming near me",
   ["I want the court to {p}.", "Can the court {p}?", "Please help me {p}."]),
  "Protection from beatings and money for medicines.",
  "protection order and money for medicines",
  "Beatings ongoing for months; no case filed.",
  sum_="Drunk husband hits wife; she wants protection and medicine money.",
  happened="Husband comes home drunk and hits her almost every night.",
  dist="Divorce is NOT wanted; only safety and medicine money.",
  pol="Protection and monetary relief requested; divorce denied.",
  quote="He told my neighbour, 'I will teach her a lesson.'",
  act="Someone told me there is a domestic violence law. Does it cover my situation?")

K("RES-09", "residence_lockout", ["pwdva-12", "pwdva-18"], [WIFE, HUSB],
  [("PR1", "domestic_violence", "pending", "magistrate_court", ["P1", "P2"],
    "Domestic violence application pending; urgent protection is asked.")],
  [("being_filed", "P1", "PR1", "positive", "I have already filed a domestic violence case",
    ["{ev} in the magistrate's court.", "{ev} last month.", "{ev}."]),
   ("violence", "P2", "PR1", "positive", "he keeps coming to my house and threatening me",
    ["{ev} even after I filed the case.", "He {ev}.", "{ev} every other day."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want protection.", "To be clear, {ev}."])],
  ("urgent protection before the next hearing",
   ["I need {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Urgent interim protection in the pending domestic violence case.",
  "urgent interim protection",
  "Case filed last month; threats continue; next hearing soon.",
  sum_="Domestic violence case pending; husband still threatens her.",
  happened="She filed a domestic violence case; he keeps coming and threatening her.",
  dist="Divorce is NOT wanted; only urgent protection.",
  pol="Procedure and protection requested; divorce denied.",
  wtw_proc="PR1",
  act="Someone told me there is a domestic violence law. Does it cover my situation?")

K("RES-10", "residence_lockout", ["pwdva-17", "pwdva-19"], [WIFE, HUSB], [],
  [("residence_claim", "P1", None, "positive",
    "I want to go back to the house I lived in after my marriage",
    ["{ev}.", "All I ask is that {ev}.", "{ev}, where all my things are."]),
   ("coercive_eviction_or_lockout", "P2", None, "positive",
    "my husband will not let me come back",
    ["{ev}.", "He says the house is his, and {ev}.", "{ev} even though we are still married."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want to go home.", "To be clear, {ev}."])],
  ("go back to my own house",
   ["I want to {p}.", "Can the court help me {p}?", "All I ask is to {p}."]),
  "To return to the shared house after separation.",
  "return to the shared household",
  "Living at mother's house for months; husband refuses return.",
  sum_="Separated wife wants to return to the shared house.",
  happened="She left for her mother's house after a fight; husband will not let her back.",
  dist="Divorce is NOT wanted.",
  pol="Residence requested; divorce denied.",
  lead="I left for my mother's house {d} after a fight.",
  act="Someone told me there is a domestic violence law. Does it cover my situation?")

K("RES-11", "residence_lockout", ["pwdva-17", "pwdva-19", "hma-27"],
  [WIFE, HUSB, MIL], DIV_PENDING(),
  [("coercive_eviction_or_lockout", "P3", None, "positive",
    "my in-laws locked me out of the house",
    ["{ev} last month.", "After a quarrel {ev}.", "{ev}, and my things are still inside."]),
   ("stridhan_claim", "P1", "PR1", "positive", "my gold is still with my mother-in-law",
    ["{ev}.", "All my wedding gold is there, and {ev}.", "{ev} since I left."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked them many times to return my gold",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but they refuse."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}, and I want my gold and my house dealt with in it."])],
  ("my gold back and my house back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Gold back and return to the house, inside the divorce case.",
  "return of gold and the shared household",
  "Locked out last month; divorce case pending.",
  sum_="Locked out by in-laws; gold held; divorce case pending.",
  happened="In-laws locked her out; her wedding gold is with her mother-in-law.",
  dist="Maintenance is not asked; only gold and the house.",
  pol="Residence and stridhan requested inside a pending divorce case.",
  wtw_proc="PR1",
  quote="My mother-in-law said, 'Your gold stays here.'")

K("RES-12", "residence_lockout", ["pwdva-17", "pwdva-19", "bnss-144"],
  [WIFE, HUSB],
  [("PR1", "maintenance", "pending", "magistrate_court", ["P1", "P2"],
    "Maintenance application pending; residence relief is also asked."),
   ("PR2", "divorce", "being_filed", "family_court", ["P1", "P2"],
    "Divorce case being filed; maintenance case already pending.")],
  [("money_fact", "P2", "PR1", "positive", "he has not given me any money for months",
    ["{ev}.", "Since I left, {ev}.", "{ev}, and I have no income."]),
   ("coercive_eviction_or_lockout", "P2", None, "positive",
    "he changed the locks and threw me out",
    ["{ev} last month.", "After I asked for money, {ev}.", "{ev}."]),
   ("residence_claim", "P1", None, "positive", "I want to stay in my house",
    ["{ev} while the case goes on.", "All I ask is that {ev}.", "{ev}."]),
   ("being_filed", "P1", "PR2", "positive", "I have also started a divorce case",
    ["{ev}.", "{ev}, while my maintenance case goes on.", "{ev}."])],
  ("stay in my house and get my monthly money",
   ["I want to {p}.", "Can the court help me {p}?", "Please help me {p}."]),
  "Stay in the house and monthly money while the maintenance case runs.",
  "residence and monthly maintenance",
  "Maintenance case pending; locked out last month.",
  sum_="Maintenance case pending; husband locked her out after she asked for money.",
  happened="She filed for maintenance; he then changed the locks and threw her out.",
  dist="Divorce is not asked; only money and the house.",
  pol="Maintenance and residence requested.",
  wtw_proc="PR1",
  act="Someone told me about section 125. Is that the right law for this?")


# ---------------------------------------------------------------------------
# Joint property & Stridhan (14 kernels)
# ---------------------------------------------------------------------------
K("JNT-01", "joint_property_stridhan", ["hma-27"], [WIFE, HUSB, MIL], DIV_PENDING(),
  [("stridhan_claim", "P1", "PR1", "positive", "my gold is with my mother-in-law",
    ["{ev}.", "All my wedding gold is there, and {ev}.", "{ev} since I left the house."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked them many times to return my gold",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but they refuse."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}, and I want my gold dealt with in it."])],
  ("my gold back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Return of wedding gold held by the mother-in-law.", "return of wedding gold",
  "Gold held for months; divorce case pending; demand made many times.",
  sum_="Wedding gold held by mother-in-law; wife asked many times; divorce pending.",
  happened="Her wedding gold is with her mother-in-law, who refuses to return it.",
  dist="No dishonest sale is stated; only holding.",
  pol="Stridhan requested; criminal breach of trust not alleged.",
  rej=["bns-316"], wtw_proc="PR1",
  quote="My mother-in-law said, 'The gold stays with this family.'",
  act="My neighbour said the court can order my gold back in the divorce case. Is that true?")

K("JNT-02", "joint_property_stridhan", ["hma-27", "bns-316"], [WIFE, HUSB, MIL],
  DIV_PENDING(),
  [("stridhan_claim", "P1", "PR1", "positive", "my gold was given to me at my wedding",
    ["{ev}.", "All of it was mine, and {ev}.", "{ev}, and now some of it is gone."]),
   ("stridhan_sold_or_mortgaged", "P3", "PR1", "positive",
    "they sold part of my gold without telling me",
    ["My in-laws {ev}.", "I found out that {ev}.", "{ev} to pay for a function."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked them to return what is left",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but they refuse."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my gold back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Return of the remaining gold after part was sold.", "return of remaining gold",
  "Part of gold sold; divorce case pending; demand made.",
  sum_="In-laws sold part of the wife's wedding gold; she wants the rest back.",
  happened="Her in-laws sold part of her wedding gold without telling her.",
  dist="Maintenance is not asked; only the gold.",
  pol="Stridhan and breach of trust both engaged.",
  wtw_proc="PR1",
  quote="My mother-in-law said, 'We needed the money.'")

K("JNT-03", "joint_property_stridhan", ["bns-316", "hma-27"], [WIFE, HUSB], DIV_PENDING(),
  [("stridhan_claim", "P1", "PR1", "positive",
    "my fixed deposits were given to me at our wedding",
    ["{ev}.", "The deposits are in my name, and {ev}.", "{ev}, and he controls them now."]),
   ("stridhan_sold_or_mortgaged", "P2", "PR1", "positive",
    "he used my fixed deposits for his business without asking me",
    ["My husband {ev}.", "I found out that {ev}.", "{ev} last year."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked him to return my money",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but he refuses."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my fixed deposit money back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Return of wedding fixed deposits used for the husband's business.",
  "return of fixed deposit money",
  "Deposits used last year; divorce case pending; demand made.",
  sum_="Husband used wife's wedding fixed deposits for his business.",
  happened="Her wedding fixed deposits were used by her husband without her consent.",
  dist="Maintenance is not asked; only the deposit money.",
  pol="Stridhan and breach of trust both engaged.",
  wtw_proc="PR1")

K("JNT-04", "joint_property_stridhan", ["hma-27"], [WIFE, HUSB], DIV_PENDING(),
  [("joint_property_claim", "P1", "PR1", "positive",
    "we bought a flat together in both our names",
    ["{ev}.", "The flat is ours, and {ev}.", "{ev} with our joint savings."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}, and the flat must be divided in it."]),
   ("money_fact", "P1", None, "negative", "I do not need any monthly money",
    ["{ev}; I only want my share of the flat.", "To be clear, {ev}."])],
  ("my share of the flat we bought together",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Division of the jointly bought flat in the divorce case.",
  "division of the jointly bought flat",
  "Flat bought together; divorce case pending.",
  sum_="Jointly bought flat to be divided in the divorce case.",
  happened="They bought a flat together in both names; now divorcing.",
  dist="Monthly money is explicitly NOT needed.",
  pol="Joint property requested; maintenance explicitly denied.",
  wtw_proc="PR1",
  act="My neighbour said the court can divide our flat in the divorce case. Is that true?")

K("JNT-05", "joint_property_stridhan", ["hma-27"], [WIFE, HUSB], DIV_PENDING(),
  [("stridhan_claim", "P1", "PR1", "positive", "my jewellery is still in the house I left",
    ["{ev}.", "All my jewellery is there, and {ev}.", "{ev} since I left."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked for my jewellery back",
    ["{ev} many times.", "I have asked and asked, and {ev}.", "{ev}, but they refuse."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my jewellery back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Return of jewellery left behind in the house.", "return of jewellery left behind",
  "Jewellery left behind months ago; divorce case pending; demand made.",
  sum_="Wife left the house; her jewellery is still there.",
  happened="She left the matrimonial home; her jewellery stayed behind.",
  dist="No sale is alleged; only return is asked.",
  pol="Stridhan requested.",
  wtw_proc="PR1")

K("JNT-06", "joint_property_stridhan", ["hma-27"], [WIFE, HUSB, MIL], DIV_PENDING(),
  [("stridhan_claim", "P1", "PR1", "positive",
    "I gave my gold to my mother-in-law for safekeeping",
    ["{ev}.", "I trusted her, and {ev}.", "{ev} when I went to my mother's house."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked her to return it many times",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but she refuses."]),
   ("stridhan_sold_or_mortgaged", "P3", "PR1", "negative",
    "she has not sold it; she only refuses to give it back",
    ["{ev}.", "To be clear, {ev}.", "{ev}, so I only want it returned."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my gold back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Return of gold given for safekeeping.", "return of gold given for safekeeping",
  "Gold kept for safekeeping; demand made many times; divorce pending.",
  sum_="Gold given to mother-in-law for safekeeping; she refuses to return it.",
  happened="She gave her gold for safekeeping; it was never returned.",
  dist="Nothing was sold; only return is asked.",
  pol="Stridhan requested; sale explicitly denied.",
  rej=["bns-316"], wtw_proc="PR1",
  quote="My mother-in-law said, 'It is safe with me.'")

K("JNT-07", "joint_property_stridhan", ["bns-316", "hma-27"], [WIFE, HUSB], DIV_PENDING(),
  [("stridhan_sold_or_mortgaged", "P2", "PR1", "positive",
    "he mortgaged my gold with a moneylender without telling me",
    ["My husband {ev}.", "I found out that {ev}.", "{ev} last month."]),
   ("stridhan_claim", "P1", "PR1", "positive", "my gold was given to me at my wedding",
    ["{ev}.", "All of it was mine, and {ev}.", "{ev}, and now it is mortgaged."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked him to get my gold back",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but he refuses."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my gold back from the moneylender",
   ["I want {p}.", "Can the court help me get {p}?", "Please help me get {p}."]),
  "Return of gold mortgaged with a moneylender.", "return of mortgaged gold",
  "Gold mortgaged last month; divorce case pending; demand made.",
  sum_="Husband mortgaged wife's wedding gold without telling her.",
  happened="Her wedding gold was mortgaged with a moneylender behind her back.",
  dist="Maintenance is not asked; only the gold.",
  pol="Stridhan and breach of trust both engaged.",
  wtw_proc="PR1")

K("JNT-08", "joint_property_stridhan", ["hma-27"], [WIFE, HUSB], DIV_PENDING(),
  [("joint_property_claim", "P1", "PR1", "positive",
    "he took all the money out of our joint account",
    ["My husband {ev}.", "Last month {ev}.", "{ev} without telling me."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked him to return my share",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but he refuses."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my share of our joint savings back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Return of her share of joint savings.", "return of joint savings share",
  "Joint account emptied last month; divorce case pending.",
  sum_="Husband emptied the joint account; wife wants her share back.",
  happened="He took all the money out of their joint account.",
  dist="Monthly money is not asked; only the savings share.",
  pol="Joint property requested.",
  wtw_proc="PR1")

K("JNT-09", "joint_property_stridhan", ["hma-13"], [WIFE, HUSB], [],
  [("divorce_asked", "P1", None, "positive", "I want a divorce decree against my husband",
    ["{ev}.", "I have decided that {ev}.", "{ev} after years of unhappiness."]),
   ("demand_made", "P1", None, "negative", "I have never asked for my gold back",
    ["{ev}, even though my gold is with my in-laws.", "To be clear, {ev}.",
     "{ev}; I only want the divorce."]),
   ("money_fact", "P1", None, "negative", "I earn well and need no money",
    ["{ev}.", "I have a good job, so {ev}.", "{ev} from him."])],
  ("a divorce decree against my husband",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Divorce only; gold never demanded.", "divorce only",
  "Marriage broken for years; no case filed; gold never demanded.",
  sum_="Wife wants divorce; her gold is with in-laws but she never asked for it.",
  happened="Marriage broke down; gold sits with in-laws, never demanded.",
  dist="Gold is mentioned only to say it was never asked for.",
  pol="Divorce requested; stridhan demand explicitly denied; maintenance denied.",
  rej=["hma-27"],
  rej_why={"hma-27": "Considered and rejected: she has never asked for the gold back, so the demand the section needs is missing."},
  lead="We married in {yr}, and we have lived apart for years now.",
  act="Someone told me about section 125. Is that the right law for this?")

K("JNT-10", "joint_property_stridhan", ["hma-27"], [WIFE, HUSB], DIV_PENDING(),
  [("joint_property_claim", "P1", "PR1", "positive", "we purchased a plot in both our names",
    ["{ev}.", "The plot is ours, and {ev}.", "{ev} with our savings."]),
   ("demand_made", "P1", "PR1", "positive", "I have told him not to sell the plot",
    ["{ev}.", "I have told him clearly, and {ev}.", "{ev}, but he is showing it to buyers."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("stop him from selling our plot",
   ["I want to {p}.", "Can the court {p}?", "Please help me {p}."]),
  "Stop the husband selling the jointly owned plot.", "stop sale of joint plot",
  "Plot bought together; husband showing it to buyers; divorce pending.",
  sum_="Jointly owned plot; husband is trying to sell it alone.",
  happened="They bought a plot in both names; he is now selling it without her consent.",
  dist="Monthly money is not asked; only the plot.",
  pol="Joint property requested.",
  wtw_proc="PR1")

K("JNT-11", "joint_property_stridhan", ["hma-27"], [WIFE, HUSB, MIL], DIV_PENDING(),
  [("stridhan_claim", "P1", "PR1", "positive",
    "two lakh rupees in cash given at my wedding is with my husband's family",
    ["{ev}.", "The cash was mine, and {ev}.", "{ev} since the wedding."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked them to return my cash",
    ["{ev} many times.", "I have asked and asked, and {ev}.", "{ev}, but they refuse."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my wedding cash back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Return of wedding cash held by the husband's family.", "return of wedding cash",
  "Cash held since the wedding; divorce case pending; demand made.",
  sum_="Wedding cash of two lakh rupees held by the husband's family.",
  happened="Cash given at the wedding is still with her husband's family.",
  dist="No sale is alleged; only return is asked.",
  pol="Stridhan requested.",
  wtw_proc="PR1")

K("JNT-12", "joint_property_stridhan", ["bns-316", "hma-27"], [WIFE, HUSB], DIV_PENDING(),
  [("stridhan_sold_or_mortgaged", "P2", "PR1", "positive",
    "he sold my gold to pay his own debts",
    ["My husband {ev}.", "I found out that {ev}.", "{ev} last year."]),
   ("stridhan_claim", "P1", "PR1", "positive", "my gold was given to me at my wedding",
    ["{ev}.", "All of it was mine, and {ev}.", "{ev}, and now it is gone."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked him to return the value of my gold",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but he refuses."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my gold back and a complaint against him for selling it",
   ["I want {p}.", "Can the court help me with {p}?", "Please help me get {p}."]),
  "Gold sold for his debts; wants it back and a complaint filed.",
  "return of gold and complaint for selling it",
  "Gold sold last year; divorce case pending; demand made.",
  sum_="Husband sold wife's wedding gold to pay his own debts.",
  happened="Her wedding gold was sold by her husband for his debts.",
  dist="Maintenance is not asked; only the gold and a complaint.",
  pol="Stridhan and breach of trust both engaged.",
  wtw_proc="PR1",
  quote="He said, 'I needed the money.'")

K("JNT-13", "joint_property_stridhan", ["hma-27"], [WIFE, HUSB], DIV_PENDING(),
  [("stridhan_claim", "P1", "PR1", "positive", "the gold was given to me at my wedding",
    ["{ev}.", "Everyone at the wedding saw that {ev}.", "{ev}, and it is mine."]),
   ("stridhan_claim", "P2", "PR1", "positive", "the gold was a gift to him",
    ["My husband says {ev}.", "He claims that {ev}, so he can keep it.",
     "He told the family that {ev}."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked for my gold back many times",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but they refuse."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my gold back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Gold ownership disputed: wife says wedding gift to her, husband says to him.",
  "return of disputed wedding gold",
  "Gold ownership disputed; divorce case pending; demand made.",
  sum_="Spouses dispute who the wedding gold was gifted to.",
  happened="Wife says the gold was her wedding gift; husband says it was gifted to him.",
  dist="No sale is alleged; ownership itself is disputed.",
  pol="Stridhan requested; accounts conflict (two bound facts, one per account).",
  wtw_proc="PR1")
KERNELS[-1]["conflict"] = True

K("JNT-14", "joint_property_stridhan", ["hma-27"], [WIFE, HUSB, MIL], DIV_PENDING(),
  [("stridhan_claim", "P1", "PR1", "positive", "my gold is with my mother-in-law",
    ["{ev}.", "All my wedding gold is there, and {ev}.", "{ev} since I left the house."]),
   ("demand_made", "P1", "PR1", "positive",
    "I have asked for my gold back before the divorce ends",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but they say wait till the divorce."]),
   ("money_fact", "P1", None, "negative", "I do not need any monthly money",
    ["{ev}; I just want my gold back now.", "To be clear, {ev}."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my gold back now, before the divorce ends",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Gold back now, not after the divorce.", "return of gold before divorce ends",
  "Gold held; family says wait till divorce; case pending.",
  sum_="Family will return gold only after divorce; wife wants it now.",
  happened="Her gold is with her mother-in-law, who says wait till the divorce ends.",
  dist="Monthly money is explicitly NOT needed.",
  pol="Stridhan requested; maintenance denied.",
  wtw_proc="PR1")

# ---------------------------------------------------------------------------
# Custody & welfare (15 kernels)
# ---------------------------------------------------------------------------
K("CUS-01", "custody_welfare", ["gwa-1890", "hmga-1956-s6", "welfare-principle"],
  [MOTHER, FATHER, CHILD()], [],
  [("custody_claim", "P1", None, "positive", "I want her to stay with me",
    ["{ev}.", "I have looked after her since birth, and {ev}.", "{ev}, please."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}, and she needs her mother."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}, and she goes to a nursery near my house."]),
   ("child_safety_risk", "P2", "P3", "positive", "she is scared of him when he shouts",
    ["{ev}.", "My daughter told me that {ev}.", "{ev}, and she cries."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want my daughter to remain with me.", "To be clear, {ev}."])],
  ("my daughter to remain with me",
   ["I want {p}.", "Can the court keep {p}?", "Please help me keep {p}."]),
  "For the three-year-old daughter to remain with her mother.",
  "custody of the daughter with the mother",
  "Separated last year; father threatens to take the child; no case filed.",
  sum_="Separated mother; 3-year-old lives with her; father threatens to take her.",
  happened="They separated last year; the father now says he will take the child.",
  dist="Divorce is NOT wanted; only custody.",
  pol="Custody requested; welfare triggers present (age 3, fear).",
  age_choices=[("three-year-old", "minor_0_5"), ("four-year-old", "minor_0_5"),
               ("five-year-old", "minor_0_5")],
  quote="He said, 'I will take her away from you.'",
  act="Someone told me the court always decides for the child. Is that true?")

K("CUS-02", "custody_welfare", ["gwa-1890", "welfare-principle"],
  [MOTHER, FATHER, CHILD("male", "son")], [],
  [("custody_claim", "P1", None, "positive", "I want my son to remain with me",
    ["{ev}.", "I have looked after him since birth, and {ev}.", "{ev}, please."]),
   ("minor_child", "P3", "P1", "positive", "he is only {age_num} years old",
    ["{ev}.", "{ev}, and he is settled here."]),
   ("child_fact", "P3", "P1", "positive",
    "my {age} son goes to a school near my house and is doing well",
    ["{ev}.", "{ev}.", "{ev}, and all his friends are here."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want my son to remain with me.", "To be clear, {ev}."])],
  ("my son to remain with me",
   ["I want {p}.", "Can the court keep {p}?", "Please help me keep {p}."]),
  "For the school-going son to remain with his mother.",
  "custody of the son with the mother",
  "Separated; father wants the child; no case filed.",
  sum_="Father wants custody of the 7-year-old; mother wants him to stay.",
  happened="Father says he will take the boy; the boy is settled in school near the mother.",
  dist="Divorce is NOT wanted; only custody.",
  pol="Custody requested; child over five, so the under-five rule does not apply.",
  rej=["hmga-1956-s6"],
  age_choices=[("seven-year-old", "minor_6_12"), ("six-year-old", "minor_6_12"),
               ("nine-year-old", "minor_6_12")],
  quote="He said, 'A son should live with his father.'")

K("CUS-03", "custody_welfare", ["gwa-1890", "welfare-principle"],
  [MOTHER, FATHER, CHILD()], [],
  [("custody_claim", "P1", None, "positive", "I want my daughter to continue living with me",
    ["{ev}.", "She told me herself that {ev}.", "{ev}, please."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}, and she can say what she wants."]),
   ("child_fact", "P3", "P1", "positive",
    "my daughter told me she wants to live with me",
    ["{ev}.", "Last week {ev}.", "{ev}, and she is unhappy with her father."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want my daughter to continue living with me.", "To be clear, {ev}."])],
  ("my daughter to continue living with me",
   ["I want {p}.", "Can the court order {p}?", "Please help me with {p}."]),
  "For the 14-year-old daughter, who wants to go on living with her mother.",
  "custody of the daughter with the mother",
  "Separated; daughter states her preference; no case filed.",
  sum_="Fourteen-year-old tells the court she wants to live with her mother.",
  happened="The daughter told her mother she wants to live with her.",
  dist="Divorce is NOT wanted; only custody.",
  pol="Custody requested; child old enough to state a preference.",
  rej=["hmga-1956-s6"],
  age_choices=[("fourteen-year-old", "minor_13_17")],
  quote="My daughter said, 'I want to stay with my mother.'")

K("CUS-04", "custody_welfare", ["hma-26", "gwa-1890", "welfare-principle"],
  [MOTHER, FATHER, CHILD()], DIV_PENDING(),
  [("custody_claim", "P1", "PR1", "positive", "I want custody of my daughter",
    ["{ev}.", "In the divorce case {ev}.", "{ev}, please."]),
   ("school_fees_fact", "P1", "PR1", "positive", "I need money for my daughter's school fees",
    ["{ev}.", "Her school fees are due, and {ev}.", "{ev} every term."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}, and she goes to school near my house."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}, and custody must be decided in it."])],
  ("custody of my daughter and her school fees",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Custody and school fees inside the pending divorce case.",
  "custody and school fees in the divorce case",
  "Divorce case pending; custody and school fees asked inside it.",
  sum_="Divorce pending; mother asks custody plus school-fee money.",
  happened="Divorce case is pending; she wants custody and school fees decided in it.",
  dist="Monthly maintenance for herself is not asked; only the child's fees.",
  pol="Custody requested inside a pending matrimonial case.",
  wtw_proc="PR1",
  age_choices=[("eight-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12"),
               ("nine-year-old", "minor_6_12")])

K("CUS-05", "custody_welfare", ["pwdva-21", "gwa-1890", "welfare-principle"],
  [MOTHER, FATHER, CHILD()], 
  [("PR1", "domestic_violence", "pending", "magistrate_court", ["P1", "P2"],
    "Domestic violence application pending; temporary custody is asked inside it.")],
  [("custody_claim", "P1", "PR1", "positive", "I want temporary custody of my children",
    ["{ev}.", "In the case {ev}.", "{ev} until things settle."]),
   ("violence", "P2", "PR1", "positive", "he hits me when he drinks",
    ["My husband {ev}.", "At night {ev}.", "{ev}, and the children see it."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}, and she is scared."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."])],
  ("temporary custody of my children",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Temporary custody inside the domestic violence case.",
  "temporary custody in the domestic violence case",
  "Domestic violence case pending; temporary custody asked.",
  sum_="Domestic violence case pending; mother asks temporary custody.",
  happened="She filed a domestic violence case; he hits her when he drinks.",
  dist="Divorce is not asked; only temporary custody.",
  pol="Temporary custody requested inside a PWDVA application.",
  wtw_proc="PR1",
  age_choices=[("five-year-old", "minor_0_5"), ("four-year-old", "minor_0_5"),
               ("six-year-old", "minor_6_12")])

K("CUS-06", "custody_welfare", ["gwa-1890", "welfare-principle"],
  [MOTHER, FATHER, CHILD("male", "son")], [],
  [("custody_claim", "P1", None, "positive", "I want my son to come back and live with me",
    ["{ev}.", "He is unhappy there, and {ev}.", "{ev}, please."]),
   ("child_fact", "P3", "P1", "positive", "my {age} son lives with his father",
    ["{ev}.", "{ev} since we separated."]),
   ("minor_child", "P3", "P1", "positive", "he is only {age_num} years old",
    ["{ev}.", "{ev}."]),
   ("child_safety_risk", "P2", "P3", "positive", "my son cries every time I leave him there",
    ["{ev}.", "When I visit, {ev}.", "{ev}, and it breaks my heart."])],
  ("my son back with me",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "For the son living with the father to come back to the mother.",
  "custody of the son with the mother",
  "Separated; son lives with father; mother wants him back; no case filed.",
  sum_="Son lives with father and is unhappy; mother wants him back.",
  happened="After separation the son stayed with the father; he cries when the mother leaves.",
  dist="Divorce is not asked; only custody.",
  pol="Custody requested; welfare trigger is the child's distress.",
  age_choices=[("six-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12"),
               ("eight-year-old", "minor_6_12")])

K("CUS-07", "custody_welfare", ["gwa-1890", "welfare-principle"],
  [("P1", "speaker_claimant", "maternal grandmother", "female", "senior",
    "grandson lives with her after daughter's death"),
   ("P2", "other", "father", "male", "adult", "wants to take the child"),
   ("P3", "child", "grandson", "male", "{band}", "{age} old, lives with grandmother")], [],
  [("custody_claim", "P1", None, "positive", "I want my grandson to stay with me",
    ["{ev}.", "He has lived with me since his mother died, and {ev}.", "{ev}, please."]),
   ("child_fact", "P3", "P1", "positive", "my {age} grandson lives with me",
    ["{ev}.", "{ev}, and he goes to school near my house."]),
   ("minor_child", "P3", "P1", "positive", "he is only {age_num} years old",
    ["My grandson {ev}.", "{ev}."])],
  ("my grandson to stay with me",
   ["I want {p}.", "Can the court keep {p}?", "Please help me keep {p}."]),
  "For the grandson to stay with his grandmother after his mother's death.",
  "custody of the grandson with the grandmother",
  "Daughter died recently; father wants the child; no case filed.",
  sum_="Grandmother cares for grandson after daughter's death; father wants him.",
  happened="Her daughter died; the grandson lives with her; the father says he will take him.",
  dist="The father is the natural guardian in the usual case — but the settled life matters.",
  pol="Custody requested by a third party (grandmother), not a parent.",
  age_choices=[("seven-year-old", "minor_6_12"), ("eight-year-old", "minor_6_12"),
               ("six-year-old", "minor_6_12")],
  relay_ok=False)

K("CUS-08", "custody_welfare", ["gwa-1890", "hmga-1956-s6", "welfare-principle"],
  [MOTHER, FATHER, CHILD()], [],
  [("custody_claim", "P1", None, "positive", "I want my daughter to remain with me",
    ["{ev}.", "She is safe with me, and {ev}.", "{ev}, please."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}, and she needs her mother."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}."]),
   ("child_safety_risk", "P2", "P3", "positive",
    "my daughter is scared of her father when he drinks",
    ["{ev}.", "At night {ev}.", "{ev}, and she hides."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want my daughter to remain with me.", "To be clear, {ev}."])],
  ("my daughter to remain with me",
   ["I want {p}.", "Can the court keep {p}?", "Please help me keep {p}."]),
  "For the four-year-old daughter to stay with her mother.",
  "custody of the daughter with the mother",
  "Father drinks and frightens the child; no case filed.",
  sum_="Alcoholic father frightens the 4-year-old; mother wants custody.",
  happened="The father drinks and shouts; the little girl is scared of him.",
  dist="Divorce is NOT wanted; only custody.",
  pol="Custody requested; welfare triggers present (age 4, fear).",
  age_choices=[("four-year-old", "minor_0_5"), ("three-year-old", "minor_0_5"),
               ("five-year-old", "minor_0_5")])

K("CUS-09", "custody_welfare", ["bnss-144"], 
  [("P1", "speaker_claimant", "wife/mother", "female", "adult", "no income stated"),
   ("P2", "spouse", "husband/father", "male", "adult", "left, gives no money"),
   ("P3", "child", "children", "unknown", "minor_6_12", "two children, live with mother")], [],
  [("money_fact", "P2", None, "positive", "he gives no money",
    ["My husband {ev}.", "Since he left, {ev}.", "{ev}, and I cannot manage."]),
   ("child_maintenance_only", "P1", None, "positive",
    "monthly money for the children and myself",
    ["I need {ev}.", "What I need is {ev}.", "All I ask is {ev}."]),
   ("custody_claim", "P1", None, "negative",
    "I am not asking the court about where they live",
    ["{ev}; they are with me and that is settled.", "{ev}."]),
   ("child_fact", "P3", "P1", "positive", "my two children live with me",
    ["{ev}.", "Both of them are with me, and {ev}.", "{ev}, and I look after them."])],
  ("monthly money for my children and me",
   ["I need {p}.", "What I need is {p}.", "Can the court order {p}?"]),
  "Monthly money only; where the children live is settled.",
  "monthly maintenance for mother and children",
  "Husband left last month; no money; no case filed.",
  sum_="Husband left; wife needs money for herself and two children; custody settled.",
  happened="Husband left last month and gives no money; children live with the mother.",
  dist="Children are mentioned — but where they live is explicitly NOT in dispute.",
  pol="Maintenance requested; custody mentioned but explicitly not requested.",
  rej=["gwa-1890"],
  rej_why={"gwa-1890": "Considered and rejected: where the children live is settled and she is not asking about it — no dispute exists."},
  act="Someone told me about section 125. Is that the right law for this?")

K("CUS-10", "custody_welfare", ["gwa-1890", "welfare-principle"],
  [("P1", "speaker_claimant", "aunt", "female", "adult", "wants to be guardian"),
   ("P2", "other", "paternal uncle", "male", "adult", "also wants the child"),
   ("P3", "child", "niece", "female", "{band}", "{age} old, both parents dead")], [],
  [("custody_claim", "P1", None, "positive", "I want to be the guardian of my niece",
    ["{ev}.", "Both her parents are gone, and {ev}.", "{ev}, please."]),
   ("child_fact", "P3", "P1", "positive", "my {age} niece lives with me",
    ["{ev}.", "{ev} since her parents died."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["My niece {ev}.", "{ev}."])],
  ("guardianship of my niece",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Guardianship of the orphaned niece by her aunt.",
  "guardianship of the orphaned niece",
  "Both parents dead; aunt cares for the child; no case filed.",
  sum_="Both parents dead; aunt applies to be guardian of the minor.",
  happened="Both parents died; the niece lives with her aunt; the uncle also wants her.",
  dist="No parent is alive to claim custody.",
  pol="Guardianship requested by a third party (aunt).",
  age_choices=[("nine-year-old", "minor_6_12"), ("eight-year-old", "minor_6_12"),
               ("seven-year-old", "minor_6_12")],
  relay_ok=False)

K("CUS-11", "custody_welfare", ["gwa-1890", "hmga-1956-s6", "welfare-principle"],
  [MOTHER, FATHER, CHILD()], [],
  [("custody_claim", "P1", None, "positive", "I want my daughter to remain with me",
    ["{ev}.", "She has lived with me since birth, and {ev}.", "{ev}, please."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}, and she needs her mother."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter has lived with me since birth",
    ["{ev}.", "{ev}.", "{ev}, and her father was never around."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only want my daughter to remain with me.", "To be clear, {ev}."])],
  ("my daughter to remain with me",
   ["I want {p}.", "Can the court keep {p}?", "Please help me keep {p}."]),
  "For the two-year-old daughter to stay with her mother.",
  "custody of the daughter with the mother",
  "Father never involved; no case filed.",
  sum_="Two-year-old has lived with the mother since birth; father never involved.",
  happened="The father was never around; the little girl has always lived with the mother.",
  dist="Divorce is NOT wanted; only custody.",
  pol="Custody requested; child below five.",
  age_choices=[("two-year-old", "minor_0_5"), ("three-year-old", "minor_0_5")])

K("CUS-12", "custody_welfare", ["gwa-1890", "welfare-principle", "bnss-144"],
  [MOTHER, FATHER, CHILD("male", "son")], [],
  [("custody_claim", "P1", None, "positive", "I want custody of my son",
    ["{ev}.", "He is settled with me, and {ev}.", "{ev}, please."]),
   ("money_fact", "P2", None, "positive", "he gives no money for our son",
    ["My husband {ev}.", "Since he left, {ev}.", "{ev}, and I cannot manage."]),
   ("child_maintenance_only", "P1", None, "positive", "monthly money for my son and me",
    ["I need {ev}.", "What I need is {ev}.", "All I ask is {ev}."]),
   ("minor_child", "P3", "P1", "positive", "he is only {age_num} years old",
    ["{ev}.", "{ev}."]),
   ("child_fact", "P3", "P1", "positive", "my {age} son lives with me",
    ["{ev}.", "{ev}, and he goes to school near my house."])],
  ("custody of my son and monthly money for us",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Custody of the son plus monthly money for mother and son.",
  "custody and monthly maintenance",
  "Husband left; no money; no case filed.",
  sum_="Mother asks custody of her 8-year-old son and monthly money.",
  happened="Husband left and gives no money; the boy lives with the mother.",
  dist="Divorce is not asked; only custody and money.",
  pol="Custody and maintenance both requested.",
  age_choices=[("eight-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12"),
               ("nine-year-old", "minor_6_12")],
  act="Someone told me about section 125. Is that the right law for this?")

K("CUS-13", "custody_welfare", ["gwa-1890", "welfare-principle"],
  [MOTHER, FATHER, CHILD()], [],
  [("custody_claim", "P1", None, "positive", "I want my daughter to remain with me",
    ["{ev}.", "She is safe with me, and {ev}.", "{ev}, please."]),
   ("custody_claim", "P2", None, "positive", "he says our daughter wants to live with him",
    ["My husband says {ev}.", "He claims that {ev}, but she cries when he takes her.",
     "He told the family that {ev}."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}."]),
   ("child_safety_risk", "P2", "P3", "positive", "she cries whenever he takes her",
    ["{ev}.", "When he takes her away, {ev}.", "{ev}, and she comes back upset."])],
  ("my daughter to remain with me",
   ["I want {p}.", "Can the court keep {p}?", "Please help me keep {p}."]),
  "Parents disagree: father says the child wants him, mother says she is scared.",
  "custody of the daughter with the mother",
  "Separated; parents give opposite accounts of the child's wishes; no case filed.",
  sum_="Parents dispute custody with opposite accounts of what the child wants.",
  happened="Father says the girl wants to live with him; mother says she cries when he takes her.",
  dist="Divorce is not asked; only custody.",
  pol="Custody requested; accounts conflict (two bound facts, one per account).",
  age_choices=[("six-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12"),
               ("five-year-old", "minor_0_5")])
KERNELS[-1]["conflict"] = True

K("CUS-14", "custody_welfare", ["hma-26", "gwa-1890", "welfare-principle"],
  [("P1", "speaker_claimant", "father", "male", "adult", "wants custody of daughter"),
   ("P2", "spouse", "mother", "female", "adult", "has the child now"),
   ("P3", "child", "daughter", "female", "{band}", "{age} old, lives with mother")],
  DIV_PENDING(),
  [("custody_claim", "P1", "PR1", "positive", "I want custody of my daughter",
    ["{ev}.", "In the divorce case {ev}.", "{ev}, please."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with her mother",
    ["{ev}.", "{ev} now, but I want her with me."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}, and custody must be decided in it."])],
  ("custody of my daughter",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Father asks custody of his daughter inside the divorce case.",
  "custody of the daughter with the father",
  "Divorce case pending; father asks custody.",
  sum_="Father asks for custody of his 6-year-old daughter in the divorce case.",
  happened="Divorce case is pending; the girl lives with the mother; the father wants custody.",
  dist="Maintenance is not asked; only custody.",
  pol="Custody requested by the father inside a pending matrimonial case.",
  wtw_proc="PR1",
  age_choices=[("six-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12")])

K("CUS-15", "custody_welfare", ["gwa-1890", "welfare-principle"],
  [MOTHER, FATHER, CHILD()], [],
  [("custody_claim", "P1", None, "positive", "I want my daughter to continue living with me",
    ["{ev}.", "I am her mother, and {ev}.", "{ev}, please."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with her father",
    ["{ev}.", "{ev} since we separated."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."]),
   ("child_safety_risk", "P2", "P3", "negative", "she is happy and safe with her father",
    ["{ev}.", "To be fair, {ev}.", "{ev}, and her school is near his house."])],
  ("my daughter to continue living with me",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Mother wants the daughter, but the child is settled and safe with the father.",
  "custody of the daughter with the mother",
  "Separated; daughter settled with father; no case filed.",
  sum_="Mother asks custody, but the child is settled and safe with the father.",
  happened="After separation the girl stayed with the father, where she is happy and settled.",
  dist="No safety risk is alleged; the welfare facts favour the father.",
  pol="Custody requested; safety risk explicitly denied.",
  age_choices=[("eight-year-old", "minor_6_12"), ("nine-year-old", "minor_6_12"),
               ("seven-year-old", "minor_6_12")])


# ---------------------------------------------------------------------------
# Divorce stage & ancillary relief (11 kernels)
# ---------------------------------------------------------------------------
K("DIV-01", "divorce_stage", ["hma-13"], [WIFE, HUSB], [],
  [("divorce_asked", "P1", None, "positive", "I want a divorce decree against my husband",
    ["{ev}.", "I have decided that {ev}.", "{ev} after years of cruelty."]),
   ("violence", "P2", None, "positive", "he insults me and beats me when he is angry",
    ["My husband {ev}.", "At home {ev}.", "{ev}, and I cannot take it any more."]),
   ("money_fact", "P1", None, "negative", "I earn well and need no money",
    ["{ev}.", "I have a good job, so {ev}.", "{ev} from him."])],
  ("a divorce decree against my husband",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Divorce on cruelty grounds.", "divorce on cruelty grounds",
  "Cruelty for years; no case filed.",
  sum_="Wife wants divorce after years of cruelty; she earns well.",
  happened="Husband insults and beats her; she wants the marriage ended.",
  dist="Monthly money is explicitly NOT needed.",
  pol="Divorce requested; maintenance denied.",
  lead="We married in {yr}, and things have only got worse since.",
  quote="He said, 'You cannot leave me.'",
  act="My neighbour said the Hindu Marriage Act covers divorce. Is that true?")

K("DIV-02", "divorce_stage", ["hma-13b"], [WIFE, HUSB], [],
  [("divorce_asked", "P1", None, "positive", "we both want the marriage to end",
    ["{ev}.", "My husband and I agree that {ev}.", "{ev}, and we want it done properly."]),
   ("mutual_consent", "P1", "P2", "positive", "we both agree the marriage is over",
    ["{ev}.", "We talked it over, and {ev}.", "{ev}, and neither of us wants to fight."]),
   ("money_fact", "P1", None, "negative", "neither of us needs money from the other",
    ["{ev}.", "We both earn well, so {ev}.", "{ev}, and we have no money dispute."])],
  ("a divorce by mutual agreement",
   ["We want {p}.", "Can the court give us {p}?", "Please help us get {p}."]),
  "Divorce by mutual consent after two years apart.", "divorce by mutual consent",
  "Living apart two years; both agree; no case filed.",
  sum_="Both spouses agree the marriage is over; apart two years; both earn.",
  happened="They have lived apart for two years and both agree the marriage should end.",
  dist="Money is mentioned only to say it is NOT needed.",
  pol="Divorce requested (mutual consent); maintenance explicitly denied.",
  lead="We have lived apart for two years now.",
  act="My neighbour said a mutual divorce needs both of us to agree. Is that right?")

K("DIV-03", "divorce_stage", ["hma-13"], [WIFE, HUSB], [],
  [("divorce_asked", "P1", None, "positive",
    "my husband left me three years ago and never came back",
    ["{ev}.", "I have waited, and {ev}.", "{ev}, so I want a divorce."]),
   ("money_fact", "P2", None, "positive", "he sends no money",
    ["My husband {ev}.", "Since he left, {ev}.", "{ev}, and I manage on my own."]),
   ("mutual_consent", "P1", "P2", "negative", "he will not agree to anything",
    ["{ev}.", "I have tried talking to him, but {ev}.", "{ev}, so I must ask the court alone."])],
  ("a divorce because he deserted me",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Divorce after three years of desertion.", "divorce on desertion grounds",
  "Deserted three years ago; no case filed.",
  sum_="Husband deserted the wife three years ago; she wants divorce.",
  happened="He left three years ago, sends no money, and will not agree to anything.",
  dist="Mutual consent is explicitly refused by the husband.",
  pol="Divorce requested (contested); consent denied.",
  lead="He walked out three years ago.",
  quote="He said, 'Do what you want, I am not coming back.'")

K("DIV-04", "divorce_stage", ["hma-13"], [WIFE, HUSB], [],
  [("divorce_asked", "P1", None, "positive",
    "I found out my husband married another woman",
    ["{ev}.", "Last month {ev}.", "{ev}, while he was still married to me."]),
   ("mutual_consent", "P1", "P2", "negative", "he will not agree to a divorce",
    ["{ev}.", "I asked him, but {ev}.", "{ev}, so I must ask the court alone."]),
   ("money_fact", "P1", None, "negative", "I earn well and need no money",
    ["{ev}.", "I have a good job, so {ev}.", "{ev} from him."])],
  ("a divorce because he married again",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Divorce because the husband married again while married to her.",
  "divorce on bigamy grounds",
  "Second marriage discovered last month; no case filed.",
  sum_="Husband married another woman while still married; wife wants divorce.",
  happened="She discovered last month that her husband married another woman.",
  dist="Monthly money is explicitly NOT needed.",
  pol="Divorce requested; consent denied; maintenance denied.",
  rej=["hma-11"],
  rej_why={"hma-11": "Considered and rejected: she asks for divorce, not for the marriage to be declared void."},
  act="My neighbour said the Hindu Marriage Act covers divorce. Is that true?")

K("DIV-05", "divorce_stage", ["hma-10"], [WIFE, HUSB], [],
  [("judicial_separation_only", "P1", None, "positive",
    "I want to live separately from my husband without a divorce",
    ["{ev}.", "I have decided that {ev}.", "{ev} for now."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}.", "To be clear, {ev}.", "{ev} for personal reasons."]),
   ("violence", "P2", None, "positive", "he is cruel to me and I cannot live with him",
    ["My husband {ev}.", "At home {ev}.", "{ev}, so I need to live apart."])],
  ("a separation order without ending the marriage",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Live apart without divorce.", "judicial separation without divorce",
  "Cruelty ongoing; wants separation, not divorce; no case filed.",
  sum_="Wife wants to live apart from a cruel husband but not divorce.",
  happened="Husband is cruel; she wants a separation order, not a divorce.",
  dist="Divorce is explicitly NOT wanted.",
  pol="Judicial separation requested; divorce explicitly denied.",
  lead="We married in {yr}, and I cannot live with him any more.",
  act="My neighbour said I can live separately without a divorce. Is that true?")

K("DIV-06", "divorce_stage", ["hma-9"], [WIFE, HUSB], [],
  [("restitution_asked", "P1", None, "positive",
    "I want my husband to come back and live with me",
    ["{ev}.", "He left without a reason, and {ev}.", "{ev}, please."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I want him back.", "To be clear, {ev}.", "{ev}, I want us to live together again."])],
  ("my husband to come back and live with me",
   ["I want the court to order {p}.", "Can the court make {p}?",
    "Please help me get {p}."]),
  "Husband to return and live together again.", "restitution of conjugal rights",
  "Husband left months ago without reason; no case filed.",
  sum_="Husband left without reason; wife wants him back, not a divorce.",
  happened="He left the house months ago without any reason.",
  dist="Divorce is explicitly NOT wanted.",
  pol="Restitution requested; divorce explicitly denied.",
  lead="My husband left our house {d}.",
  quote="He said, 'I am going, do not look for me.'")

K("DIV-07", "divorce_stage", ["hma-11"], [WIFE, HUSB], [],
  [("being_filed", "P1", None, "positive",
    "I want to file a case to declare my marriage void",
    ["{ev}.", "I have decided that {ev}.", "{ev}, because he was already married."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I want the marriage declared never valid.", "To be clear, {ev}."]),
   ("restitution_asked", "P1", None, "negative", "I have no wish to live with him again",
    ["{ev}.", "To be clear, {ev}.", "{ev}; I only want the marriage declared void."])],
  ("my marriage declared void",
   ["I want {p}.", "Can the court have {p}?", "Please help me get {p}."]),
  "Marriage declared void (husband already married).", "declaration that marriage is void",
  "Discovered husband was already married; no case filed.",
  sum_="Woman discovers her husband was already married when he married her.",
  happened="She found out he had a living wife when he married her.",
  dist="Divorce and restitution are both explicitly NOT wanted.",
  pol="Nullity (void) requested; divorce and restitution denied.",
  lead="We married in {yr}, and last month I found out the truth.",
  act="My neighbour said a marriage like this was never valid. Is that true?")

K("DIV-08", "divorce_stage", ["hma-12"], [WIFE, HUSB], [],
  [("being_filed", "P1", None, "positive", "I want to file a case to annul my marriage",
    ["{ev}.", "I have decided that {ev}.", "{ev}, because my consent was got by fraud."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I want the marriage annulled.", "To be clear, {ev}."]),
   ("restitution_asked", "P1", None, "negative", "I have no wish to live with him again",
    ["{ev}.", "To be clear, {ev}.", "{ev}; I only want the marriage annulled."])],
  ("my marriage annulled",
   ["I want {p}.", "Can the court have {p}?", "Please help me get {p}."]),
  "Marriage annulled (consent got by fraud).", "annulment of the marriage",
  "Fraud discovered recently; no case filed.",
  sum_="Woman asks for annulment because her consent was obtained by fraud.",
  happened="She found out the marriage was built on fraud about the ceremony.",
  dist="Divorce and restitution are both explicitly NOT wanted.",
  pol="Nullity (voidable) requested; divorce and restitution denied.",
  lead="We married in {yr}, and I found out the truth only recently.")

K("DIV-09", "divorce_stage", ["sma-28"], [WIFE, HUSB], [],
  [("divorce_asked", "P1", None, "positive", "we both want our registered marriage to end",
    ["{ev}.", "My husband and I agree that {ev}.", "{ev}, and we want it done properly."]),
   ("mutual_consent", "P1", "P2", "positive", "we both agree the marriage is over",
    ["{ev}.", "We talked it over, and {ev}.", "{ev}, and neither of us wants to fight."]),
   ("money_fact", "P1", None, "negative", "neither of us needs money from the other",
    ["{ev}.", "We both earn well, so {ev}.", "{ev}, and we have no money dispute."])],
  ("a divorce by mutual agreement for our registered marriage",
   ["We want {p}.", "Can the court give us {p}?", "Please help us get {p}."]),
  "Mutual-consent divorce for a registered (Special Marriage Act) marriage.",
  "divorce by mutual consent for a registered marriage",
  "Registered marriage; apart two years; both agree; no case filed.",
  sum_="Couple with a registered marriage both agree to end it; apart two years.",
  happened="They had a registered marriage and have lived apart for two years.",
  dist="Money is mentioned only to say it is NOT needed.",
  pol="Divorce requested (mutual consent, SMA); maintenance denied.",
  lead="We had a registered marriage in {yr}.",
  act="My neighbour said a registered marriage has its own divorce law. Is that true?")

K("DIV-10", "divorce_stage", ["hma-13", "hma-24"], [WIFE, HUSB], DIV_PENDING(),
  [("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}, and it will take a long time."]),
   ("interim_asked", "P1", "PR1", "positive", "I need monthly money until the case ends",
    ["{ev}.", "While the case goes on, {ev}.", "{ev}, because I do not work."]),
   ("money_fact", "P2", "PR1", "positive", "he gives me no money",
    ["My husband {ev}.", "Since the case started, {ev}.", "{ev}, and I have no income."])],
  ("monthly money until my divorce case ends",
   ["I need {p}.", "Can the court order {p}?", "Please help me get {p}."]),
  "Monthly money while the divorce case runs.", "interim maintenance during the case",
  "Divorce case pending; no money; no maintenance order yet.",
  sum_="Divorce pending; wife with no income needs money until the case ends.",
  happened="Divorce case is pending; husband gives no money; wife does not work.",
  dist="The divorce itself is already filed; only money during the case is asked.",
  pol="Interim maintenance requested; divorce incidental (already pending).",
  wtw_proc="PR1",
  act="Someone told me about section 125. Is that the right law for this?")

K("DIV-11", "divorce_stage", ["hma-25"], [WIFE, HUSB],
  [("PR1", "divorce", "decree_passed", "family_court", ["P1", "P2"],
    "Divorce decree passed; permanent alimony is asked now.")],
  [("decree", "P1", "PR1", "positive", "the divorce decree was passed last month",
    ["{ev}.", "Last month {ev}.", "{ev}, and the marriage is over now."]),
   ("lump_sum_settlement", "P1", "PR1", "positive",
    "I want a lump sum settlement instead of monthly payments",
    ["{ev}.", "Now that the divorce is over, {ev}.", "{ev}, so I can start afresh."]),
   ("money_fact", "P1", None, "positive", "I have no income of my own",
    ["{ev}.", "I do not work, so {ev}.", "{ev}, and I have no property."])],
  ("a lump sum settlement now that the divorce is over",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Lump sum settlement after the divorce decree.", "permanent alimony as a lump sum",
  "Decree passed last month; no alimony settled yet.",
  sum_="Divorce decree passed; wife with no income wants a lump sum.",
  happened="The divorce decree was passed last month; no alimony was settled.",
  dist="Monthly payments are NOT wanted; only a lump sum.",
  pol="Permanent alimony requested after the decree.",
  wtw_proc="PR1",
  act="My neighbour said I can get a lump sum after divorce. Is that true?")

# ---------------------------------------------------------------------------
# Maintenance / interim / enforcement (8 kernels)
# ---------------------------------------------------------------------------
K("MNT-01", "maintenance_enforcement", ["bnss-144"], [WIFE, HUSB, CHILD()], [],
  [("money_fact", "P2", None, "positive", "stopped giving me money {d}",
    ["My husband {ev}.", "He {ev} after our last big fight.",
     "After a quarrel, he {ev}."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}, and I look after her alone."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I only need money to live on.", "To be clear, {ev}."])],
  ("monthly money to live on",
   ["All I need is {p}.", "What I need is {p}.", "Can the court order {p}?"]),
  "Monthly money to live on.", "monthly maintenance",
  "Money stopped months ago; no case filed.",
  sum_="Wife, no income, husband stopped household money; wants monthly support.",
  happened="Husband stopped giving money after a quarrel; wife moved to her mother's house.",
  dist="Divorce is explicitly NOT wanted.",
  pol="Maintenance requested; nothing else asked.",
  rej=["pwdva-20"],
  age_choices=[("five-year-old", "minor_0_5"), ("four-year-old", "minor_0_5"),
               ("three-year-old", "minor_0_5")],
  act="Someone told me about section 125. Is that the right law for this?")

K("MNT-02", "maintenance_enforcement", ["bnss-144"],
  [("P1", "speaker_claimant", "mother", "female", "senior", "no income"),
   ("P2", "other", "son", "male", "adult", "employed, earns salary")], [],
  [("money_fact", "P2", None, "positive", "my son gives me no money",
    ["{ev}.", "My son earns well, but {ev}.", "{ev}, and I cannot manage."]),
   ("money_fact", "P1", None, "positive", "I have no income of my own",
    ["{ev}.", "I am old, and {ev}.", "{ev}, and I depend on my son."]),
   ("money_fact", "P1", None, "positive", "I cannot work any more because of my age",
    ["{ev}.", "I am old, and {ev}.", "{ev}, so I depend on my son."])],
  ("monthly money to live on",
   ["All I need is {p}.", "What I need is {p}.", "Can the court order {p}?"]),
  "Monthly money for an aged mother from her earning son.",
  "monthly maintenance for a parent",
  "Son gives nothing for months; no case filed.",
  sum_="Mother with no income asks her earning son for monthly maintenance.",
  happened="Son earns a salary but gives his old mother nothing.",
  dist="No other relief is asked.",
  pol="Maintenance requested by a parent.",
  act="Someone told me about section 125. Is that the right law for this?")

K("MNT-03", "maintenance_enforcement", ["bnss-144"], [WIFE, HUSB], [],
  [("money_fact", "P2", None, "positive", "my former husband gives me nothing at all",
    ["{ev}.", "Since the divorce, {ev}.", "{ev}, and I have no income."]),
   ("decree", "P1", None, "positive", "the divorce decree was passed last year",
    ["{ev}.", "We divorced, and {ev}.", "{ev}, and I have not remarried."]),
   ("divorce_asked", "P1", None, "negative", "I do not want anything more from the divorce",
    ["{ev}; I only need monthly money.", "To be clear, {ev}."])],
  ("monthly money to live on",
   ["All I need is {p}.", "What I need is {p}.", "Can the court order {p}?"]),
  "Monthly money for a divorced woman who has not remarried.",
  "monthly maintenance after divorce",
  "Divorced last year; no money since; no case filed.",
  sum_="Divorced woman, not remarried, claims maintenance from former husband.",
  happened="Divorce decree passed last year; former husband gives nothing.",
  dist="Nothing more from the divorce is wanted; only monthly money.",
  pol="Maintenance requested by a divorced woman.",
  act="Someone told me about section 125. Is that the right law for this?")

K("MNT-04", "maintenance_enforcement", ["bnss-144-3"], [WIFE, HUSB],
  [("PR1", "maintenance", "order_exists", "magistrate_court", ["P1", "P2"],
    "Maintenance order exists; husband has paid nothing for six months.")],
  [("existing_order_enforcement", "P2", "PR1", "positive",
    "he was ordered to pay {amt} a month",
    ["The court said {ev}.", "Last year {ev}, but he never paid.",
     "The magistrate ordered that {ev}."]),
   ("money_fact", "P2", "PR1", "positive", "he has paid nothing for six months",
    ["{ev}.", "Since the order, {ev}.", "{ev}, and I cannot manage."])],
  ("the unpaid money recovered",
   ["I want {p}.", "Can the court get {p}?", "Please help me get {p}."]),
  "Arrears recovered after six months of non-payment.", "recovery of maintenance arrears",
  "Order passed last year; nothing paid for six months.",
  sum_="Husband ordered to pay monthly maintenance; paid nothing for six months.",
  happened="Court ordered monthly maintenance last year; he has paid nothing since.",
  dist="No new maintenance is asked; only recovery of arrears.",
  pol="Enforcement of an existing order requested.",
  wtw_proc="PR1",
  act="Someone told me the court can recover unpaid maintenance. Is that true?")

K("MNT-05", "maintenance_enforcement", ["bnss-146"],
  [("P1", "speaker_claimant", "husband", "male", "adult", "lost his job"),
   ("P2", "spouse", "wife", "female", "adult", "receives maintenance")],
  [("PR1", "maintenance", "order_exists", "magistrate_court", ["P1", "P2"],
    "Maintenance order exists; payer lost his job and asks for reduction.")],
  [("existing_order_enforcement", "P1", "PR1", "positive",
    "I was ordered to pay {amt} a month",
    ["The court said {ev}.", "Last year {ev}.", "The magistrate ordered that {ev}."]),
   ("money_fact", "P1", "PR1", "positive", "I lost my job {d} and cannot pay that much",
    ["{ev}.", "My factory closed, and {ev}.", "{ev}, so I need the amount reduced."]),
   ("money_fact", "P1", "PR1", "positive", "I have no savings left to pay from",
    ["{ev}.", "I spent my savings, and {ev}.", "{ev}, so I need the amount reduced."])],
  ("the monthly amount reduced",
   ["I want {p}.", "Can the court have {p}?", "Please help me get {p}."]),
  "Reduction of maintenance after losing his job.", "reduction of maintenance amount",
  "Order passed last year; job lost months ago.",
  sum_="Husband who lost his job asks for the maintenance amount to be reduced.",
  happened="He was ordered to pay monthly maintenance; then he lost his job.",
  dist="He does not ask to cancel the order, only to reduce it.",
  pol="Variation of an existing order requested.",
  wtw_proc="PR1")

K("MNT-06", "maintenance_enforcement", ["hma-24"], [WIFE, HUSB],
  [("PR1", "restitution", "pending", "family_court", ["P1", "P2"],
    "Restitution case pending; interim maintenance is asked inside it.")],
  [("proceeding_pending_hma", "P1", "PR1", "positive",
    "my restitution case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}, and it will take a long time."]),
   ("interim_asked", "P1", "PR1", "positive", "I need monthly money until the case ends",
    ["{ev}.", "While the case goes on, {ev}.", "{ev}, because I do not work."]),
   ("money_fact", "P2", "PR1", "positive", "he gives me no money",
    ["My husband {ev}.", "Since the case started, {ev}.", "{ev}, and I have no income."])],
  ("monthly money until my case ends",
   ["I need {p}.", "Can the court order {p}?", "Please help me get {p}."]),
  "Monthly money while the restitution case runs.", "interim maintenance during the case",
  "Restitution case pending; no money; no maintenance order yet.",
  sum_="Restitution case pending; wife with no income needs money until it ends.",
  happened="She filed for restitution; husband gives no money; she does not work.",
  dist="Restitution itself is already filed; only money during the case is asked.",
  pol="Interim maintenance requested; restitution incidental (already pending).",
  wtw_proc="PR1",
  act="Someone told me about section 125. Is that the right law for this?")

K("MNT-07", "maintenance_enforcement", ["mwpsc-4"],
  [("P1", "speaker_claimant", "father", "male", "senior", "70 years old, no income"),
   ("P2", "other", "son", "male", "adult", "employed, earns salary")], [],
  [("money_fact", "P2", None, "positive", "my son gives me no money to live on",
    ["{ev}.", "My son earns well, but {ev}.", "{ev}, and I am old."]),
   ("money_fact", "P1", None, "positive", "I have no income of my own",
    ["{ev}.", "I am seventy years old, and {ev}.", "{ev}, and I depend on my son."])],
  ("monthly money to live on",
   ["All I need is {p}.", "What I need is {p}.", "Can the court order {p}?"]),
  "Monthly money for a 70-year-old father from his earning son.",
  "monthly maintenance for a senior citizen",
  "Son gives nothing for months; no case filed.",
  sum_="Seventy-year-old father with no income asks his earning son for maintenance.",
  happened="Son earns a salary but gives his old father nothing.",
  dist="No other relief is asked.",
  pol="Senior-citizen maintenance requested.",
  rej=["bnss-144"],
  rej_why={"bnss-144": "Considered and rejected: he is claiming before the senior-citizen Tribunal, so he must elect one forum — the Tribunal route is chosen."})

K("MNT-08", "maintenance_enforcement", ["hama-19"],
  [("P1", "speaker_claimant", "daughter-in-law", "female", "adult",
    "widowed, no income"),
   ("P2", "in_law", "father-in-law", "male", "senior", "has property and income")], [],
  [("money_fact", "P2", None, "positive", "my father-in-law gives me nothing",
    ["{ev}.", "Since my husband died, {ev}.", "{ev}, and I cannot manage."]),
   ("money_fact", "P1", None, "positive", "I have no income of my own",
    ["{ev}.", "I do not work, and {ev}.", "{ev}, and my husband is gone."])],
  ("monthly money to live on",
   ["All I need is {p}.", "What I need is {p}.", "Can the court order {p}?"]),
  "Monthly money for a young widow from her father-in-law.",
  "monthly maintenance for a widowed daughter-in-law",
  "Husband died last year; father-in-law gives nothing; no case filed.",
  sum_="Young widow with no income asks her father-in-law for maintenance.",
  happened="Her husband died last year; her father-in-law gives her nothing.",
  dist="No other relief is asked.",
  pol="Maintenance requested by a widowed daughter-in-law.")


# ---------------------------------------------------------------------------
# Dense multi-issue narratives (8 kernels)
# ---------------------------------------------------------------------------
K("MUL-01", "multi_issue", ["pwdva-17", "pwdva-19", "bnss-144"],
  [WIFE, HUSB, CHILD()], [],
  [("coercive_eviction_or_lockout", "P2", None, "positive",
    "he changed the locks and threw me out",
    ["My husband {ev}.", "Last week {ev}.", "{ev} after I asked for money."]),
   ("money_fact", "P2", None, "positive", "he gives me no money",
    ["{ev}.", "Since I left, {ev}.", "{ev}, and I have no income."]),
   ("residence_claim", "P1", None, "positive", "I want to stay in my house",
    ["{ev} with my daughter.", "All I ask is that {ev}.", "{ev}."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."])],
  ("stay in my house and get monthly money for my daughter and me",
   ["I want to {p}.", "Can the court help me {p}?", "Please help me {p}."]),
  "House, money and child — all three together.", "residence, maintenance and child",
  "Thrown out last week; no money; no case filed.",
  sum_="Thrown out, no money, young daughter — residence, maintenance, child together.",
  happened="Husband changed the locks and threw her out; he gives no money.",
  dist="Divorce is not asked; only house, money and the child.",
  pol="Residence, maintenance and child facts all engaged.",
  age_choices=[("five-year-old", "minor_0_5"), ("four-year-old", "minor_0_5"),
               ("six-year-old", "minor_6_12")],
  quote="He said, 'No money, no house — go to your mother.'",
  act="Someone told me there is a domestic violence law. Does it cover my situation?")

K("MUL-02", "multi_issue", ["hma-13", "hma-26", "hma-24"],
  [MOTHER, FATHER, CHILD()], DIV_PENDING(),
  [("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}, and I need custody and money decided in it."]),
   ("custody_claim", "P1", "PR1", "positive", "I want custody of my daughter",
    ["{ev}.", "In the case {ev}.", "{ev}, please."]),
   ("interim_asked", "P1", "PR1", "positive", "I need monthly money until the case ends",
    ["{ev}.", "While the case goes on, {ev}.", "{ev}, because I do not work."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
    ["{ev}.", "{ev}."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."])],
  ("custody of my daughter and money until the case ends",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Divorce, custody and interim money together.", "divorce, custody and interim money",
  "Divorce case pending; custody and money asked inside it.",
  sum_="Divorce pending; mother asks custody and interim money inside it.",
  happened="Divorce case is pending; she wants custody and money until it ends.",
  dist="The divorce itself is already filed; custody and money are asked now.",
  pol="Divorce incidental; custody and interim maintenance requested.",
  wtw_proc="PR1",
  age_choices=[("eight-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12"),
               ("nine-year-old", "minor_6_12")])

K("MUL-03", "multi_issue", ["hma-27", "hma-13", "pwdva-19", "bnss-144"],
  [WIFE, HUSB, MIL],
  [("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
    "Divorce case pending; gold and residence are asked inside it."),
   ("PR2", "maintenance", "pending", "magistrate_court", ["P1", "P2"],
    "Maintenance application pending; monthly money is asked inside it.")],
  [("stridhan_claim", "P1", "PR1", "positive", "my gold is with my mother-in-law",
    ["{ev}.", "All my wedding gold is there, and {ev}.", "{ev} since I left."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked them many times to return my gold",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but they refuse."]),
   ("divorce_asked", "P1", "PR1", "positive", "I want a divorce decree against my husband",
    ["{ev}.", "I have decided that {ev}.", "{ev} after years of unhappiness."]),
   ("residence_claim", "P1", None, "positive", "he will not let me into the house",
    ["{ev}.", "My husband {ev}.", "{ev}, and my things are inside."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."]),
   ("money_fact", "P2", "PR2", "positive", "he gives me no money",
    ["{ev}.", "Since I left, {ev}.", "{ev}, and I have no income."])],
  ("my gold back, a divorce, and monthly money",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Gold, divorce and the house together.", "gold, divorce and residence",
  "Gold held; divorce pending; locked out.",
  sum_="Gold held by in-laws, divorce wanted, locked out of the house.",
  happened="Her gold is with her mother-in-law and her husband will not let her in.",
  dist="Monthly money is not asked.",
  pol="Stridhan, divorce and residence all requested.",
  wtw_proc="PR1")

K("MUL-04", "multi_issue", ["pwdva-18", "pwdva-20", "pwdva-22"], [WIFE, HUSB], [],
  [("violence", "P2", None, "positive", "he beats me and threatens to kill me",
    ["My husband {ev}.", "Last week {ev}.", "{ev}, and I am scared for my life."]),
   ("money_fact", "P2", None, "positive", "I need money for my hospital bills",
    ["{ev} after the beating.", "The hospital cost a lot, and {ev}.", "{ev}."]),
   ("dv_injury_comp_asked", "P1", None, "positive",
    "I want compensation for the mental torture I suffered",
    ["{ev}.", "Months of threats broke me, and {ev}.", "{ev}, please."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev} yet; I only want safety and money.", "To be clear, {ev}."])],
  ("protection, my hospital bills paid, and compensation for what I suffered",
   ["I need {p}.", "Can the court order {p}?", "Please help me get {p}."]),
  "Protection, medical money and compensation together.",
  "protection, medical money and compensation",
  "Beaten badly last week; hospital bills; months of threats; no case filed.",
  sum_="Beaten wife needs protection, hospital bills and compensation for torture.",
  happened="Husband beats and threatens her; she has hospital bills and months of fear.",
  dist="Divorce is explicitly NOT wanted.",
  pol="Protection, monetary relief and compensation all requested.",
  quote="He said, 'If you tell anyone, I will kill you.'",
  act="Someone told me there is a domestic violence law. Does it cover my situation?")

K("MUL-05", "multi_issue", ["hma-13", "hma-24", "pwdva-18", "pwdva-19"],
  [WIFE, HUSB],
  [("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
    "Divorce case pending; interim money is asked inside it."),
   ("PR2", "domestic_violence", "pending", "magistrate_court", ["P1", "P2"],
    "Domestic violence application pending; protection and residence asked inside it.")],
  [("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."]),
   ("interim_asked", "P1", "PR1", "positive", "I need monthly money until the case ends",
    ["{ev}.", "While the case goes on, {ev}.", "{ev}, because I do not work."]),
   ("violence", "P2", "PR2", "positive", "he keeps threatening to hurt me",
    ["{ev} even after I filed the case.", "He {ev}.", "{ev} every other day."]),
   ("residence_claim", "P1", "PR2", "positive", "I want him to leave the house",
    ["{ev} so I can live there in peace.", "All I ask is that {ev}.", "{ev}."])],
  ("money until the divorce ends and him out of the house",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Two cases at once: divorce (money) and domestic violence (protection, house).",
  "interim money and residence across two cases",
  "Divorce pending; domestic violence case pending; threats continue.",
  sum_="Two proceedings at once: divorce and domestic violence.",
  happened="Divorce case is pending and so is a domestic violence case; he still threatens her.",
  dist="The two cases must not be mixed up: money belongs to PR1, protection to PR2.",
  pol="Interim money (PR1) and protection plus residence (PR2) requested.",
  wtw_proc="PR1",
  act="Someone told me there is a domestic violence law. Does it cover my situation?")

K("MUL-06", "multi_issue", ["bnss-144", "gwa-1890", "welfare-principle"],
  [MOTHER, FATHER, CHILD("male", "son")], [],
  [("money_fact", "P2", None, "positive", "he gives no money for our son",
    ["My husband {ev}.", "Since he left, {ev}.", "{ev}, and I cannot manage."]),
   ("custody_claim", "P1", None, "positive", "I want custody of my son",
    ["{ev}.", "He is settled with me, and {ev}.", "{ev}, please."]),
   ("school_fees_fact", "P1", None, "positive", "I need money for my son's school fees",
    ["{ev}.", "His school fees are due, and {ev}.", "{ev} every term."]),
   ("minor_child", "P3", "P1", "positive", "he is only {age_num} years old",
    ["{ev}.", "{ev}."]),
   ("child_fact", "P3", "P1", "positive", "my {age} son lives with me",
    ["{ev}.", "{ev}, and he goes to school near my house."])],
  ("custody of my son and monthly money for us",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Custody, school fees and monthly money together.",
  "custody, school fees and maintenance",
  "Husband left; no money; no case filed.",
  sum_="Mother asks custody, school fees and monthly money for her son.",
  happened="Husband left and gives no money; the boy lives with the mother.",
  dist="Divorce is not asked; only custody, fees and money.",
  pol="Custody and maintenance both requested.",
  age_choices=[("eight-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12"),
               ("nine-year-old", "minor_6_12")],
  act="Someone told me about section 125. Is that the right law for this?")

K("MUL-07", "multi_issue", ["hma-9", "hma-24", "hma-27"], [WIFE, HUSB, MIL],
  [("PR1", "restitution", "pending", "family_court", ["P1", "P2"],
    "Restitution case pending; interim money and gold are asked inside it.")],
  [("restitution_asked", "P1", "PR1", "positive",
    "I want my husband to come back and live with me",
    ["{ev}.", "He left without a reason, and {ev}.", "{ev}, please."]),
   ("interim_asked", "P1", "PR1", "positive", "I need monthly money until the case ends",
    ["{ev}.", "While the case goes on, {ev}.", "{ev}, because I do not work."]),
   ("stridhan_claim", "P1", "PR1", "positive", "my gold is with my mother-in-law",
    ["{ev}.", "All my wedding gold is there, and {ev}.", "{ev} since I left."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked them many times to return my gold",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but they refuse."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my restitution case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("my husband back, money till the case ends, and my gold",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Restitution, interim money and gold together.", "restitution, interim money and gold",
  "Restitution case pending; no money; gold held.",
  sum_="Restitution pending; wife wants him back, interim money and her gold.",
  happened="She filed for restitution; he gives no money; her gold is with his mother.",
  dist="Divorce is explicitly NOT wanted.",
  pol="Restitution, interim maintenance and stridhan all requested.",
  wtw_proc="PR1")

K("MUL-08", "multi_issue", ["bnss-144", "hma-27"], [WIFE, HUSB, MIL], DIV_PENDING(),
  [("money_fact", "P1", "PR1", "positive", "I never received any money from him",
    ["{ev}.", "He claims he sends it, but {ev}.", "{ev} in the last six months."]),
   ("money_fact", "P2", "PR1", "positive", "he sends money every month",
    ["My husband says {ev}.", "He claims that {ev}, but nothing reaches me.",
     "He told the family that {ev}."]),
   ("stridhan_claim", "P1", "PR1", "positive", "my gold is with my mother-in-law",
    ["{ev}.", "All my wedding gold is there, and {ev}.", "{ev} since I left."]),
   ("demand_made", "P1", "PR1", "positive", "I have asked them many times to return my gold",
    ["{ev}.", "I have asked and asked, and {ev}.", "{ev}, but they refuse."]),
   ("proceeding_pending_hma", "P1", "PR1", "positive",
    "my divorce case is still pending in the family court",
    ["{ev}.", "Right now {ev}.", "{ev}."])],
  ("monthly money and my gold back",
   ["I want {p}.", "Can the court give me {p}?", "Please help me get {p}."]),
  "Money disputed (he says he pays, she says nothing arrives) plus gold held.",
  "maintenance and return of gold",
  "Money disputed for six months; gold held; divorce pending.",
  sum_="Spouses dispute whether maintenance was paid; gold also held.",
  happened="He says he sends money every month; she says she never received any.",
  dist="No violence is stated; only money and gold.",
  pol="Maintenance and stridhan requested; money accounts conflict (two bound facts).",
  wtw_proc="PR1")
KERNELS[-1]["conflict"] = True


# ---------------------------------------------------------------------------
# Scope / negation / role / modality (13 kernels)
# ---------------------------------------------------------------------------
K("SCP-01", "scope_negation", ["bnss-144"],
  [("P1", "other", "sister", "female", "adult", "speaking for her younger sister"),
   ("P2", "speaker_claimant", "wife", "female", "adult", "does not earn; sister speaks for her"),
   ("P3", "spouse", "husband", "male", "adult", "employed, earns salary")], [],
  [("money_fact", "P3", None, "positive", "her husband stopped giving her money {d}",
    ["{ev}.", "{ev}.", "After a fight, {ev}."]),
   ("money_fact", "P2", None, "positive", "she has no income of her own",
    ["{ev}.", "My sister does not work, and {ev}.", "{ev}, and she depends on him."])],
  ("monthly money for my sister to live on",
   ["My sister needs {p}.", "Can the court order {p}?", "Please help my sister get {p}."]),
  "Monthly money for the younger sister, asked by her elder sister.",
  "monthly maintenance for the sister",
  "Money stopped months ago; sister asks on her behalf; no case filed.",
  sum_="Elder sister asks for monthly money on behalf of her younger sister.",
  happened="The younger sister's husband stopped giving her money; she cannot come herself.",
  dist="The speaker is NOT the claimant; the claimant is her sister.",
  pol="Maintenance requested by a third party for the claimant.",
  relay_ok=False)
KERNELS[-1]["quoted_kernel"] = True

K("SCP-02", "scope_negation", ["bnss-144"],
  [("P1", "other", "neighbour", "female", "adult", "relaying what the wife told her"),
   ("P2", "speaker_claimant", "wife", "female", "adult", "does not earn"),
   ("P3", "spouse", "husband", "male", "adult", "employed, earns salary"),
   ("P4", "child", "daughter", "female", "{band}", "{age} old, lives with mother")], [],
  [("money_fact", "P3", None, "positive", "her husband stopped giving her money {d}",
    ["{ev}.", "{ev}.", "After a fight, {ev}."]),
   ("child_fact", "P4", "P2", "positive", "her {age} daughter lives with her",
    ["{ev}.", "{ev}, and she looks after her alone."]),
   ("minor_child", "P4", "P2", "positive", "she is only {age_num} years old",
    ["Her daughter {ev}.", "{ev}."])],
  ("monthly money for her and her daughter to live on",
   ["She needs {p}.", "Can the court order {p}?", "Please help her get {p}."]),
  "Monthly money for the neighbour's friend, relayed by the neighbour.",
  "monthly maintenance relayed by a neighbour",
  "Money stopped months ago; neighbour relays the wife's account; no case filed.",
  sum_="Neighbour relays a wife's account: no money, young daughter.",
  happened="The wife told her neighbour her husband stopped giving money.",
  dist="The speaker is NOT the claimant; the account is relayed speech.",
  pol="Maintenance requested; account is quoted/relayed.",
  quote="She told me, 'My husband stopped giving me money, and I do not know what to do.'",
  age_choices=[("five-year-old", "minor_0_5"), ("four-year-old", "minor_0_5")],
  relay_ok=False)
KERNELS[-1]["quoted_kernel"] = True

K("SCP-03", "scope_negation", ["bnss-144"], [WIFE, HUSB], [],
  [("money_fact", "P2", None, "positive", "my husband gives me very little money",
    ["{ev}.", "{ev}, barely enough for food.", "{ev}, and I cannot manage."]),
   ("money_fact", "P1", None, "positive", "I have no income of my own",
    ["{ev}.", "I do not work, and {ev}.", "{ev}, and I depend on him."])],
  ("monthly money if I file a case",
   ["If I file a case, will I get {p}?", "If I go to court, can I ask for {p}?",
    "What happens if I file — will I get {p}?"]),
  "Whether she would get monthly money if she files.",
  "monthly maintenance if she files",
  "Very little money for months; no case filed; asking hypothetically.",
  sum_="Wife asks hypothetically what would happen if she files for maintenance.",
  happened="Husband gives very little money; she has not filed anything yet.",
  dist="No case is filed; the question is hypothetical.",
  pol="Maintenance asked as a hypothetical.",
  lead="If I go to court, I want to know what happens.",
  act="Someone told me about section 125. Is that the right law for this?")

K("SCP-04", "scope_negation", [], [WIFE], [],
  [("in_scope", "P1", None, "positive", "I only want to know where the family court in {city} is",
    ["{ev}.", "I have no case, and {ev}.", "{ev}, that is all I want to know."])],
  ("where the family court in {city} is",
   ["Can you tell me {p}?", "I only want to know {p}.", "Please tell me {p}."]),
  "Only the address of the family court.", "location of the family court",
  "No case, no dispute; only an address is asked.",
  sum_="Woman asks only where the family court is; no relief sought.",
  happened="She has no case and no dispute; she only needs the court's address.",
  dist="No remedy is asked at all.",
  pol="Procedure only; no section applies.",
  rej=["pwdva-12"],
  rej_why={"pwdva-12": "Considered and rejected: she asks only where the court is, not for any relief under the Act."})

K("SCP-05", "scope_negation", [], 
  [("P1", "speaker_claimant", "daughter", "female", "adult", "claims equal share"),
   ("P2", "other", "brother", "male", "adult", "claims the whole house")], [],
  [],
  ("an equal share of my father's house",
   ["As his daughter, do I get {p}?", "Can I claim {p}?", "Please tell me if I get {p}."]),
  "Equal share of father's house after his death without a will.",
  "succession share (out of scope for v8)",
  "Father died last month without a will; brother claims everything.",
  sum_="Father died without a will; brother says the whole house is his.",
  happened="Father died last month without leaving a will; brother claims everything.",
  dist="Succession has no graph record (Lane 1 M1); out of scope for v8.",
  pol="No section applies in the v8 label space; recognition + handoff only.",
  oos=True)
KERNELS[-1]["prose"] = [
    "My father died last month without leaving a will.",
    "My brother says the whole house is his because he is the son.",
    "As his daughter, do I get an equal share of my father's house?",
]

K("SCP-06", "scope_negation", ["jj-adoption-s61"],
  [("P1", "speaker_claimant", "wife", "female", "adult", "wants to adopt"),
   ("P2", "spouse", "husband", "male", "adult", "wants to adopt")], [],
  [("in_scope", "P1", None, "positive", "we want to adopt an orphan child",
    ["{ev}.", "My husband and I have decided that {ev}.", "{ev} through the official process."]),
   ("money_fact", "P1", None, "negative", "we earn well and need no money",
    ["{ev}.", "We both work, so {ev}.", "{ev} from anyone."]),
   ("in_scope", "P1", None, "positive", "we have already registered with the adoption authority",
    ["{ev}.", "We registered, and {ev}.", "{ev}, and now we wait."])],
  ("how to adopt an orphan child legally",
   ["Can you tell us {p}?", "We want to know {p}.", "Please tell us {p}."]),
  "How to legally adopt an orphan child.", "adoption of an orphan child",
  "Couple wants to adopt; no case filed.",
  sum_="Couple asks how to legally adopt an orphan child.",
  happened="They want to adopt an orphan child through the official process.",
  dist="Money is explicitly NOT needed.",
  pol="Adoption (JJ/CARA route) asked; maintenance denied.",
  relay_ok=False)

K("SCP-07", "scope_negation", ["jj-adoption-s61"],
  [("P1", "speaker_claimant", "woman", "female", "adult", "single, wants to adopt")], [],
  [("in_scope", "P1", None, "positive", "I want to adopt an abandoned child as a single woman",
    ["{ev}.", "I am single, and {ev}.", "{ev} through the official process."]),
   ("money_fact", "P1", None, "negative", "I earn well and need no money",
    ["{ev}.", "I have a good job, so {ev}.", "{ev} from anyone."])],
  ("how a single woman can adopt an abandoned child",
   ["Can you tell me {p}?", "I want to know {p}.", "Please tell me {p}."]),
  "Adoption of an abandoned child by a single woman.", "adoption by a single woman",
  "Single woman wants to adopt; no case filed.",
  sum_="Single woman asks about adopting an abandoned child.",
  happened="She is single and wants to adopt an abandoned child.",
  dist="Money is explicitly NOT needed.",
  pol="Adoption (JJ/CARA route) asked; maintenance denied.",
  relay_ok=False)

K("SCP-08", "scope_negation", ["pcma-2006-s3"], [WIFE], [],
  [("in_scope", "P1", None, "positive", "I was married when I was sixteen",
    ["{ev}.", "My parents married me off, and {ev}.", "{ev}, and now I am nineteen."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I want the marriage annulled.", "To be clear, {ev}."])],
  ("my child marriage annulled",
   ["Can I get {p}?", "I want {p}.", "Please tell me if I can get {p}."]),
  "Annulment of a marriage contracted at sixteen, now aged nineteen.",
  "annulment of a child marriage",
  "Married at 16, now 19; within two years of attaining majority.",
  sum_="Girl married at 16, now 19, asks whether she can annul the marriage.",
  happened="She was married as a child at sixteen; she is nineteen now.",
  dist="Divorce is explicitly NOT wanted; annulment is asked.",
  pol="Child-marriage annulment requested; divorce denied.",
  relay_ok=False)

K("SCP-09", "scope_negation", ["pcma-2006-s12"], [WIFE], [],
  [("in_scope", "P1", None, "positive", "I was sold for marriage when I was a child",
    ["{ev}.", "My family took money, and {ev}.", "{ev}, and I want to know if the marriage is valid."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}; I want to know if the marriage is even valid.", "To be clear, {ev}."])],
  ("whether my marriage is valid",
   ["Can you tell me {p}?", "I want to know {p}.", "Please tell me {p}."]),
  "Whether a marriage she was sold into as a child is valid.",
  "validity of a marriage by sale of a child",
  "Sold for marriage as a child; no case filed.",
  sum_="Woman sold for marriage as a child asks whether the marriage is valid.",
  happened="She was sold for the purpose of marriage when she was a child.",
  dist="Divorce is explicitly NOT wanted; validity is asked.",
  pol="Child-marriage voidness asked; divorce denied.",
  relay_ok=False)

K("SCP-10", "scope_negation", ["rbd-1969-s13"],
  [MOTHER, CHILD()], [],
  [("birth_cert_asked", "P1", None, "positive", "my daughter's birth was never registered",
    ["{ev}.", "We never registered it, and {ev}.", "{ev}, and now her school needs a certificate."]),
   ("child_fact", "P3", "P1", "positive", "my {age} daughter needs a birth certificate for school",
    ["{ev}.", "{ev}.", "{ev}, but we have no certificate."]),
   ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
    ["{ev}.", "{ev}."])],
  ("a birth certificate for my daughter",
   ["I need {p}.", "How do I get {p}?", "Please tell me how to get {p}."]),
  "Late birth registration for the 8-year-old daughter.",
  "late birth registration",
  "Birth never registered; school needs a certificate; child is 8.",
  sum_="Mother needs a birth certificate for her 8-year-old; birth never registered.",
  happened="The birth was never registered; now the school asks for a certificate.",
  dist="No maintenance or custody is asked; only the certificate.",
  pol="Birth registration requested.",
  age_choices=[("eight-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12")],
  relay_ok=False)

K("SCP-11", "scope_negation", ["rbd-1969-s15"],
  [MOTHER, CHILD("male", "son")], [],
  [("birth_cert_asked", "P1", None, "positive",
    "my son's birth certificate has the wrong date of birth",
    ["{ev}.", "The date is wrong, and {ev}.", "{ev}, and his school pointed it out."]),
   ("child_fact", "P3", "P1", "positive", "my {age} son needs his certificate corrected",
    ["{ev}.", "{ev}.", "{ev} for his school admission."])],
  ("the date of birth on my son's certificate corrected",
   ["I need {p}.", "How do I get {p}?", "Please tell me how to get {p}."]),
  "Correction of the wrong date of birth on the certificate.",
  "correction of birth certificate",
  "Certificate has the wrong date; school admission needs it fixed.",
  sum_="Birth certificate has the wrong date of birth; parent asks how to correct it.",
  happened="The certificate shows the wrong date; the school needs it corrected.",
  dist="No maintenance or custody is asked; only the correction.",
  pol="Birth-certificate correction requested.",
  age_choices=[("six-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12")],
  relay_ok=False)

K("SCP-12", "scope_negation", [],
  [WIFE, HUSB], [],
  [("divorce_asked", "P1", None, "positive", "we both want the marriage to end",
    ["{ev}.", "My husband and I agree that {ev}.", "{ev}, and we want it done properly."]),
   ("mutual_consent", "P1", "P2", "positive", "we both agree the marriage is over",
    ["{ev}.", "We talked it over, and {ev}.", "{ev}."]),
   ("mutual_consent", "P1", "P2", "positive", "we have lived apart for only two months",
    ["{ev}.", "We moved apart recently, and {ev}.", "{ev}, not a year."])],
  ("a divorce by mutual agreement now",
   ["We want {p}.", "Can the court give us {p}?", "Please tell us if we can get {p}."]),
  "Mutual-consent divorce asked too soon (apart only two months).",
  "divorce by mutual consent too soon",
  "Apart only two months; both agree; no case filed.",
  sum_="Both agree to divorce but have lived apart only two months.",
  happened="They both agree the marriage is over, but apart only two months.",
  dist="The one-year separation condition for mutual consent is not met.",
  pol="Divorce asked, but the mutual-consent conditions fail — no section applies.",
  rej=["hma-13b"],
  rej_why={"hma-13b": "Considered and rejected: they have lived apart for only two months, not a year, so mutual-consent divorce does not apply yet."},
  lead="We have lived apart for only two months.")

K("SCP-13", "scope_negation", [], [WIFE, HUSB], [],
  [("in_scope", "P1", None, "positive", "I only want to know how to save my marriage",
    ["{ev}.", "Things are bad, but {ev}.", "{ev}, not a court case."]),
   ("restitution_asked", "P1", None, "negative", "I do not want a court order",
    ["{ev}.", "To be clear, {ev}.", "{ev}; I only want us to live together again."])],
  ("how to save my marriage",
   ["Can you tell me {p}?", "I only want to know {p}.", "Please tell me {p}."]),
  "How to save the marriage; no legal remedy asked.",
  "saving the marriage without a court order",
  "Marriage in trouble; no case; only advice asked.",
  sum_="Wife asks how to save her marriage; no court order wanted.",
  happened="The marriage is in trouble; she wants to save it, not go to court.",
  dist="Restitution by court order is explicitly NOT wanted.",
  pol="No legal remedy asked; no section applies.",
  rej=["hma-9"],
  rej_why={"hma-9": "Considered and rejected: she asks how to save the marriage, not for a court order to bring him back."})

# ---------------------------------------------------------------------------
# Minimal pairs — 20 archetypes x 5 variants = 100 pairs (200 records).
# Each pair shares template + slots + all non-decisive facts; exactly ONE
# decisive bound fact is flipped and expected_sections change with it.
#   strict: the ask sentence is IDENTICAL in both members.
#   ask-following: the ask is rewritten to follow the flipped fact
#     (e.g. no money needed -> no money asked); the decisive fact is still one.
# Pair members get distinct families (SF-PR-xxA / SF-PR-xxB) so the pair
# never leaks across a split; the pair link lives ONLY in the manifest.
# ---------------------------------------------------------------------------
CODE2K = {k["code"]: k for k in KERNELS}
# HMA s.27 keyword split (Lane A registry, Lane 1 #8 / D1-A): the same section
# is joint_property_division when jointly-bought property is being divided
# (flat in both names, joint savings, plot in both names) and stridhan_hma27
# when Stridhan return is considered-and-rejected. Default in SECTIONS is
# stridhan_hma27; the three joint-property kernels override it here.
for _code in ("JNT-04", "JNT-08", "JNT-10"):
    CODE2K[_code]["keyword_override"] = {"hma-27": "joint_property_division"}


def PK(code, cluster, sec, ppl, prc, facts, ask, want, relief, tl, **kw):
    """Build a pair-base kernel dict WITHOUT registering it (pairs only)."""
    d = dict(code=code, cluster=cluster, sec=list(sec), rej=list(kw.pop("rej", [])),
             ppl=list(ppl), prc=list(prc), facts=_norm_facts(facts), ask=ask,
             want=want, relief=relief, tl=tl,
             sum_=kw.pop("sum_", want), happened=kw.pop("happened", want),
             dist=kw.pop("dist", "None."), pol=kw.pop("pol", ""),
             quote=kw.pop("quote", None), act=kw.pop("act", None),
             lead=kw.pop("lead", None), amb=kw.pop("amb", "none"),
             age_choices=kw.pop("age_choices", None), wtw_proc=kw.pop("wtw_proc", None),
             oos=False, rej_why=kw.pop("rej_why", {}), relay_ok=kw.pop("relay_ok", True))
    d.update(kw)
    return d


def add_fact(kernel, fact, index=None):
    k = copy.deepcopy(kernel)
    if index is None:
        k["facts"].append(fact)
    else:
        k["facts"].insert(index, fact)
    return k


def rebind(k, old_proc, new_proc):
    """Rebind every fact's proceeding_id old->new (used by P18)."""
    k = copy.deepcopy(k)
    k["facts"] = [tuple([f[0], f[1],
                         new_proc if f[2] == old_proc else f[2],
                         f[3], f[4], f[5]] + list(f[6:])) for f in k["facts"]]
    return k


def pair(pid, base, flip, fact_key, cluster, strict):
    PAIRS.append((pid, base, flip, fact_key, cluster, strict))


# P01 — violence decides pwdva-20 (maintenance). Dedicated base.
_p01 = PK("PR-01A", "maintenance_enforcement", ["bnss-144"], [WIFE, HUSB], [],
    [("money_fact", "P2", None, "positive", "stopped giving me money {d}",
      ["My husband {ev}.", "He {ev} after our last big fight.", "After a quarrel, he {ev}."]),
     ("violence", "P2", None, "negative", "he has never hit me",
      ["{ev}.", "To be clear, {ev}.", "{ev}, and there has been no violence."])],
    ("monthly money to live on",
     ["All I need is {p}.", "What I need is {p}.", "Can the court order {p}?"]),
    "Monthly money to live on.", "monthly maintenance",
    "Money stopped months ago; no violence; no case filed.",
    sum_="Wife needs monthly money; no violence stated.",
    happened="Husband stopped giving money; he never hit her.",
    dist="Violence is explicitly denied.",
    pol="Maintenance requested; violence denied.",
    rej=["pwdva-20"])
_p01f = with_fact(_p01, "violence", polarity="positive",
    ev="he hit me last week and I needed stitches",
    sentences=["{ev}.", "Last week {ev}.", "{ev}, and I had to go to hospital."])
_p01f = with_sec(_p01f, ["bnss-144", "pwdva-20"], [])
_p01f = set_field(_p01f, code="PR-01B",
    ask=("monthly money and my hospital bills",
         ["I need {p}.", "Can the court order {p}?", "Please help me get {p}."]))
pair("PR-01", _p01, _p01f, "violence", "maintenance_enforcement", strict=False)

# P02 — mutual consent decides hma-13b vs hma-13. Base: DIV-02.
_p02 = set_field(copy.deepcopy(CODE2K["DIV-02"]), code="PR-02A")
_p02f = with_fact(_p02, "mutual_consent", polarity="negative",
    ev="he will not agree to a divorce",
    sentences=["{ev}.", "I asked him, but {ev}.", "{ev}, so I must ask the court alone."])
_p02f = with_sec(_p02f, ["hma-13"], [])
_p02f = set_field(_p02f, code="PR-02B")
pair("PR-02", _p02, _p02f, "mutual_consent", "divorce_stage", strict=True)

# P03 — child under five decides hmga-1956-s6. Base: CUS-01.
_p03 = set_field(copy.deepcopy(CODE2K["CUS-01"]), code="PR-03A")
_p03f = set_field(copy.deepcopy(_p03), code="PR-03B",
    age_choices=[("seven-year-old", "minor_6_12"), ("eight-year-old", "minor_6_12"),
                 ("nine-year-old", "minor_6_12")])
_p03f = with_sec(_p03f, ["gwa-1890", "welfare-principle"], ["hmga-1956-s6"])
pair("PR-03", _p03, _p03f, "minor_child", "custody_welfare", strict=True)

# P04 — demand decides hma-27. Base: JNT-01.
_p04 = set_field(copy.deepcopy(CODE2K["JNT-01"]), code="PR-04A")
_p04f = with_fact(_p04, "demand_made", polarity="negative",
    ev="I have never asked them for my gold back",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}; I only want the divorce to finish."])
_p04f = with_sec(_p04f, [], ["hma-27"])
_p04f = set_field(_p04f, code="PR-04B",
    rej_why={"hma-27": "Considered and rejected: she has never asked for the gold back, so the demand the section needs is missing."})
pair("PR-04", _p04, _p04f, "demand_made", "joint_property_stridhan", strict=True)

# P05 — interim maintenance decides hma-24. Base: DIV-10.
_p05 = set_field(copy.deepcopy(CODE2K["DIV-10"]), code="PR-05A")
_p05f = with_fact(_p05, "interim_asked", polarity="negative",
    ev="I do not need any money during the case",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}; I only want the divorce to finish."])
_p05f = with_sec(_p05f, ["hma-13"], [])
_p05f = set_field(_p05f, code="PR-05B",
    ask=("the divorce to be finished soon",
         ["I want {p}.", "Can the court help with {p}?", "Please help me get {p}."]))
pair("PR-05", _p05, _p05f, "interim_asked", "divorce_stage", strict=False)

# P06 — lockout decides pwdva-17/19. Base: RES-01.
_p06 = set_field(copy.deepcopy(CODE2K["RES-01"]), code="PR-06A")
_p06f = with_fact(_p06, "coercive_eviction_or_lockout", polarity="negative",
    ev="I left on my own; nobody locked me out",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}, and I only want to go home."])
_p06f = with_sec(_p06f, [], ["pwdva-17"])
_p06f = set_field(_p06f, code="PR-06B",
    rej_why={"pwdva-17": "Considered and rejected: she left on her own and nobody kept her out, so no residence relief is engaged."})
pair("PR-06", _p06, _p06f, "coercive_eviction_or_lockout", "residence_lockout", strict=True)

# P07 — sale decides bns-316. Base: JNT-02.
_p07 = set_field(copy.deepcopy(CODE2K["JNT-02"]), code="PR-07A")
_p07f = with_fact(_p07, "stridhan_sold_or_mortgaged", polarity="negative",
    ev="they have not sold any of my gold",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}; they only refuse to return it."])
_p07f = with_sec(_p07f, ["hma-27"], ["bns-316"])
_p07f = set_field(_p07f, code="PR-07B")
pair("PR-07", _p07, _p07f, "stridhan_sold_or_mortgaged", "joint_property_stridhan", strict=True)

# P08 — custody asked vs settled decides the custody triple. Dedicated base.
_p08 = PK("PR-08A", "custody_welfare", ["gwa-1890", "hmga-1956-s6", "welfare-principle"],
    [MOTHER, FATHER, CHILD()], [],
    [("custody_claim", "P1", None, "positive", "I want my daughter to remain with me",
      ["{ev}.", "I have looked after her since birth, and {ev}.", "{ev}, please."]),
     ("minor_child", "P3", "P1", "positive", "she is only {age_num} years old",
      ["{ev}.", "{ev}, and she needs her mother."]),
     ("child_fact", "P3", "P1", "positive", "my {age} daughter lives with me",
      ["{ev}.", "{ev}."]),
     ("money_fact", "P1", None, "negative", "I do not need any monthly money",
      ["{ev}; I only want my daughter to remain with me.", "To be clear, {ev}."])],
    ("my daughter to remain with me",
     ["I want {p}.", "Can the court keep {p}?", "Please help me keep {p}."]),
    "For the daughter to stay with her mother.", "custody of the daughter with the mother",
    "Separated; father threatens to take the child; no case filed.",
    sum_="Custody asked; money explicitly not needed.",
    happened="Father threatens to take the little girl; mother wants her to stay.",
    dist="Money is explicitly NOT needed.",
    pol="Custody requested; maintenance denied.",
    age_choices=[("three-year-old", "minor_0_5"), ("four-year-old", "minor_0_5"),
                 ("five-year-old", "minor_0_5")])
_p08f = with_fact(_p08, "custody_claim", polarity="negative",
    ev="I am not asking the court about where my daughter lives",
    sentences=["{ev}; she is with me and that is settled.", "{ev}."])
_p08f = with_fact(_p08f, "money_fact", polarity="positive",
    ev="I need monthly money for my daughter and me",
    sentences=["{ev}.", "What I need is {ev}.", "All I ask is {ev}."])
_p08f = with_sec(_p08f, ["bnss-144"], ["gwa-1890"])
_p08f = set_field(_p08f, code="PR-08B",
    rej_why={"gwa-1890": "Considered and rejected: where the child lives is settled and she is not asking about it — no dispute exists."},
    ask=("monthly money for my daughter and me",
         ["I need {p}.", "What I need is {p}.", "Can the court order {p}?"]))
pair("PR-08", _p08, _p08f, "custody_claim", "custody_welfare", strict=False)

# P09 — regular payment decides bnss-144. Base: MNT-01.
_p09 = set_field(copy.deepcopy(CODE2K["MNT-01"]), code="PR-09A")
_p09f = with_fact(_p09, "money_fact", polarity="negative",
    ev="he gives me money every month without fail",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}, and I manage well on it."])
# MNT-01's first fact is the money fact (P2); the child facts stay untouched.
_p09f = with_sec(_p09f, [], ["bnss-144"])
_p09f = set_field(_p09f, code="PR-09B",
    ask=("whether I need to file any case at all",
         ["Can you tell me {p}?", "I only want to know {p}.", "Please tell me {p}."]),
    rej_why={"bnss-144": "Considered and rejected: he pays every month without fail, so there is nothing to claim."})
pair("PR-09", _p09, _p09f, "money_fact", "maintenance_enforcement", strict=False)

# P10 — interim maintenance decides hma-24 (restitution case). Base: MNT-06.
_p10 = set_field(copy.deepcopy(CODE2K["MNT-06"]), code="PR-10A")
_p10f = with_fact(_p10, "interim_asked", polarity="negative",
    ev="I do not need any money during the case",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}; I only want the case to finish."])
_p10f = with_sec(_p10f, [], ["hma-24"])
_p10f = set_field(_p10f, code="PR-10B",
    ask=("whether I need to do anything more while my case goes on",
         ["Can you tell me {p}?", "I only want to know {p}.", "Please tell me {p}."]))
pair("PR-10", _p10, _p10f, "interim_asked", "maintenance_enforcement", strict=False)

# P11 — joint ownership decides hma-27. Base: JNT-04.
_p11 = set_field(copy.deepcopy(CODE2K["JNT-04"]), code="PR-11A")
_p11f = with_fact(_p11, "joint_property_claim", polarity="negative",
    ev="the flat is in his name alone; I have no share in it",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}, so I claim nothing in it."])
_p11f = with_sec(_p11f, [], ["hma-27"])
_p11f = set_field(_p11f, code="PR-11B",
    ask=("the divorce to be finished soon",
         ["I want {p}.", "Can the court help with {p}?", "Please help me get {p}."]))
pair("PR-11", _p11, _p11f, "joint_property_claim", "joint_property_stridhan", strict=False)

# P12 — an order decides bnss-144-3. Base: MNT-04.
_p12 = set_field(copy.deepcopy(CODE2K["MNT-04"]), code="PR-12A")
_p12f = with_fact(_p12, "existing_order_enforcement", polarity="negative",
    ev="there is no court order yet because I have never gone to court",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}, so there is nothing to enforce."])
_p12f = with_sec(_p12f, ["bnss-144"], ["bnss-144-3"])
_p12f = set_field(_p12f, code="PR-12B",
    ask=("monthly money to live on",
         ["All I need is {p}.", "What I need is {p}.", "Can the court order {p}?"]),
    rej_why={"bnss-144-3": "Considered and rejected: no maintenance order exists yet, so enforcement of an order cannot apply."})
pair("PR-12", _p12, _p12f, "existing_order_enforcement", "maintenance_enforcement", strict=False)

# P13 — residence asked vs protection only decides pwdva-19. Dedicated base.
_p13 = PK("PR-13A", "residence_lockout", ["pwdva-18", "pwdva-19"], [WIFE, HUSB], [],
    [("violence", "P2", None, "positive", "he keeps threatening to hurt me",
      ["My husband {ev}.", "He {ev} every other day.", "{ev}, and I am scared."]),
     ("residence_claim", "P1", None, "positive", "I want him to leave the house",
      ["{ev} so I can live there in peace.", "All I ask is that {ev}.", "{ev}."]),
     ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
      ["{ev}; I only want safety.", "To be clear, {ev}."])],
    ("make him leave the house",
     ["I want the court to {p}.", "Can the court {p}?", "Please help me {p}."]),
    "For the husband to leave the house after threats.",
    "make the husband leave the shared household",
    "Threats ongoing; she still lives in the house; no case filed.",
    sum_="Husband threatens her; she wants him to leave the house.",
    happened="He keeps threatening to hurt her; she wants him out of the house.",
    dist="Divorce is NOT wanted.",
    pol="Protection and residence both requested.")
_p13f = with_fact(_p13, "residence_claim", polarity="negative",
    ev="I do not want him to leave the house; I only want the threats to stop",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}, and that is all I ask."])
_p13f = with_sec(_p13f, ["pwdva-18"], ["pwdva-19"])
_p13f = set_field(_p13f, code="PR-13B",
    ask=("stop him from threatening me",
         ["I want the court to {p}.", "Can the court {p}?", "Please help me {p}."]),
    rej_why={"pwdva-19": "Considered and rejected: she still lives in the house and asks only for protection from threats, not for any residence direction."})
pair("PR-13", _p13, _p13f, "residence_claim", "residence_lockout", strict=False)

# P14 — injury compensation decides pwdva-22. Base: MUL-04.
_p14 = PK("PR-14A", "residence_lockout", ["pwdva-18", "pwdva-20", "pwdva-22"], [WIFE, HUSB], [],
    [("violence", "P2", None, "positive", "he beats me and threatens to kill me",
      ["{ev}.", "Last week {ev}.", "{ev}, and I am scared for my life."]),
     ("money_fact", "P2", None, "positive", "I need money for my hospital bills",
      ["{ev} after the beating.", "The hospital cost a lot, and {ev}.", "{ev}."]),
     ("dv_injury_comp_asked", "P1", None, "positive",
      "I want compensation for the mental torture I suffered",
      ["{ev}.", "Months of threats broke me, and {ev}.", "{ev}, please."]),
     ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
      ["{ev} yet; I only want safety and money.", "To be clear, {ev}."])],
    ("protection, my hospital bills paid, and compensation for what I suffered",
     ["I need {p}.", "Can the court order {p}?", "Please help me get {p}."]),
    "Protection, medical money and compensation together.",
    "protection, medical money and compensation",
    "Beaten badly last week; hospital bills; months of threats; no case filed.",
    sum_="Beaten wife needs protection, hospital bills and compensation for torture.",
    happened="Husband beats and threatens her; she has hospital bills and months of fear.",
    dist="Divorce is explicitly NOT wanted.",
    pol="Protection, monetary relief and compensation all requested.",
    quote="He said, 'If you tell anyone, I will kill you.'",
    act="Someone told me there is a domestic violence law. Does it cover my situation?")
_p14f = with_fact(_p14, "dv_injury_comp_asked", polarity="negative",
    ev="I do not want any money for my injuries",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}; I only want safety and my bills paid."])
_p14f = with_sec(_p14f, ["pwdva-18", "pwdva-20"], ["pwdva-22"])
_p14f = set_field(_p14f, code="PR-14B",
    ask=("protection and my hospital bills paid",
         ["I need {p}.", "Can the court order {p}?", "Please help me get {p}."]))
pair("PR-14", _p14, _p14f, "dv_injury_comp_asked", "residence_lockout", strict=False)

# P15 — lump sum decides hma-25. Base: DIV-11.
_p15 = set_field(copy.deepcopy(CODE2K["DIV-11"]), code="PR-15A")
_p15f = with_fact(_p15, "lump_sum_settlement", polarity="negative",
    ev="I do not want any lump sum",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}; I only want to move on."])
_p15f = with_sec(_p15f, [], ["hma-25"])
_p15f = set_field(_p15f, code="PR-15B",
    ask=("whether I need to do anything more now that the divorce is over",
         ["Can you tell me {p}?", "I only want to know {p}.", "Please tell me {p}."]))
pair("PR-15", _p15, _p15f, "lump_sum_settlement", "divorce_stage", strict=False)

# P16 — one-year separation decides hma-13b. Base: DIV-02.
_p16 = set_field(copy.deepcopy(CODE2K["DIV-02"]), code="PR-16A")
_p16f = with_fact(_p16, "mutual_consent", polarity="positive",
    ev="we both agree the marriage is over, but we have lived apart for only two months",
    sentences=["{ev}.", "{ev}, and that is why we must wait.", "{ev}."])
_p16f = with_sec(_p16f, [], ["hma-13b"])
_p16f = set_field(_p16f, code="PR-16B",
    rej_why={"hma-13b": "Considered and rejected: they have lived apart for only two months, not a year, so mutual-consent divorce does not apply yet."})
pair("PR-16", _p16, _p16f, "mutual_consent", "divorce_stage", strict=True)

# P17 — gold already returned decides hma-27. Base: JNT-05.
_p17 = set_field(copy.deepcopy(CODE2K["JNT-05"]), code="PR-17A")
_p17f = with_fact(_p17, "stridhan_claim", polarity="negative",
    ev="my jewellery is already back with me",
    sentences=["{ev}.", "They returned it last month, and {ev}.", "{ev}, so I claim nothing now."])
_p17f = with_sec(_p17f, [], ["hma-27"])
_p17f = set_field(_p17f, code="PR-17B",
    ask=("the divorce to be finished soon",
         ["I want {p}.", "Can the court help with {p}?", "Please help me get {p}."]))
pair("PR-17", _p17, _p17f, "stridhan_claim", "joint_property_stridhan", strict=False)

# P18 — a pending HMA case decides hma-26. Base: CUS-04.
_p18 = set_field(copy.deepcopy(CODE2K["CUS-04"]), code="PR-18A")
_p18f = with_fact(_p18, "proceeding_pending_hma", polarity="negative",
    ev="no case has been filed yet",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}, and I have not gone to any court."])
_p18f = rebind(_p18f, "PR1", None)
_p18f = set_field(_p18f, code="PR-18B", prc=[], wtw_proc=None)
_p18f = with_sec(_p18f, ["gwa-1890", "welfare-principle"], ["hma-26"])
pair("PR-18", _p18, _p18f, "proceeding_pending_hma", "custody_welfare", strict=True)

# P19 — registered (SMA) vs Hindu marriage decides sma-28 vs hma-13b. Base: DIV-02.
_p19 = set_field(copy.deepcopy(CODE2K["DIV-02"]), code="PR-19A")
_p19f = with_fact(_p19, "mutual_consent", polarity="positive",
    ev="we both agree the marriage is over; we had a registered marriage",
    sentences=["{ev}.", "{ev}.", "{ev}."])
_p19f = with_sec(_p19f, ["sma-28"], ["hma-13b"])
_p19f = set_field(_p19f, code="PR-19B",
    rej_why={"hma-13b": "Considered and rejected: the marriage was registered under the Special Marriage Act, not the Hindu Marriage Act."})
pair("PR-19", _p19, _p19f, "mutual_consent", "divorce_stage", strict=True)

# P20 — regular payment decides bnss-144 (parent). Base: MNT-02.
_p20 = set_field(copy.deepcopy(CODE2K["MNT-02"]), code="PR-20A")
_p20f = with_fact(_p20, "money_fact", polarity="negative",
    ev="my son gives me money every month",
    sentences=["{ev}.", "To be clear, {ev}.", "{ev}, and I manage well on it."])
# MNT-02's first fact is the son's money fact (P2); the mother's own fact stays.
_p20f = with_sec(_p20f, [], ["bnss-144"])
_p20f = set_field(_p20f, code="PR-20B",
    ask=("whether I need to file any case at all",
         ["Can you tell me {p}?", "I only want to know {p}.", "Please tell me {p}."]),
    rej_why={"bnss-144": "Considered and rejected: her son pays every month, so there is nothing to claim."})
pair("PR-20", _p20, _p20f, "money_fact", "maintenance_enforcement", strict=False)


# ---------------------------------------------------------------------------
# P2 fact keys (Fix Lane 3, 2026-11-30) — one kernel per ask family.
# Expected sections are the legally-correct labels per Lane C clusters,
# not what the current graph emits. Succession keys have no graph route
# (Lane 1 M1): P2K-19 is out-of-scope prose (canonical rule: facts[]
# must be empty when in_scope is False), so those two keys get 0 bound
# examples here and are filed NEEDS-DATA. Derivations
# (domestic_violence_prima_facie, existing_orders, void_voidable_ground)
# are never bound — their inputs are bound by these kernels instead.
# ---------------------------------------------------------------------------
K("P2K-01", "p2_fact_keys", ["hma-10"], [WIFE, HUSB], [],
  [("judicial_separation_requested", "P1", None, "positive",
    "I want to live separately from my husband under a court order without ending the marriage",
    ["{ev}.", "We have lived apart for two years, and {ev}.",
     "{ev}, but I do not want a divorce."]),
   ("judicial_separation_only", "P1", None, "positive",
    "I only want a judicial separation, not a divorce",
    ["{ev}.", "To be clear, {ev}."]),
   ("divorce_asked", "P1", None, "negative", "I do not want a divorce",
    ["{ev}.", "To be clear, {ev}."])],
  ("live separately under a court order without a divorce",
   ["Can the court help me {p}?", "I want to {p}.", "Please tell me how I can {p}."]),
  "To live apart from her husband under a court order, without divorce.",
  "judicial separation",
  "Married {yr}; living apart for two years; no case filed.",
  sum_="Wife wants judicial separation after two years apart; divorce refused.",
  happened="Spouses married in {yr} and have lived apart for two years; she wants to stay separated without divorce.",
  dist="Divorce is mentioned only to say it is NOT wanted.",
  pol="Judicial separation requested; divorce denied.",
  enums={"lived_apart_duration": "ge_1_year"})

K("P2K-02", "p2_fact_keys", ["sma-27"], [WIFE, HUSB], [],
  [("marriage_solemnized_under_sma", "P1", None, "positive",
    "we had a registered marriage under the Special Marriage Act",
    ["{ev}.", "Ours was a registered marriage, and {ev}.", "{ev}."]),
   # Fix Lane 3 (P2): SMA-positive kernels deny the HMA counterpart,
   # so the classifier sees denied examples for solemnised-under-HMA
   # in-scope (the balanced builder has no SMA-marriage record).
   ("marriage_solemnized_under_hma", "P1", None, "negative",
    "we did not marry under the Hindu Marriage Act",
    ["{ev}.", "Ours was a registered marriage, and {ev}.", "{ev}, our marriage was registered."]),
   ("divorce_asked", "P1", None, "positive",
    "I want a divorce from my husband",
    ["{ev}.", "I have decided that {ev}.", "{ev}, and I cannot live with him any more."]),
   ("violence", "P2", None, "positive",
    "he beats me and insults me every day",
    ["{ev}.", "At home {ev}.", "{ev}, and I am scared."])],
  ("a divorce from my registered marriage",
   ["Can the court grant me {p}?", "I want {p}.", "Please help me get {p}."]),
  "Divorce from a registered marriage on cruelty.",
  "divorce",
  "Registered marriage {yr}; cruelty; no case filed.",
  sum_="Registered-marriage wife seeks divorce for cruelty.",
  happened="They had a registered marriage in {yr}; he beats and insults her daily.",
  dist="Governing Act is SMA, not HMA.",
  pol="Divorce requested under SMA; cruelty ground stated.")

K("P2K-03", "p2_fact_keys", ["sma-28"], [WIFE, HUSB], [],
  [("marriage_solemnized_under_sma", "P1", None, "positive",
    "we had a registered marriage",
    ["{ev}.", "Ours was a registered marriage, and {ev}.", "{ev} under the Special Marriage Act."]),
   # Fix Lane 3 (P2): SMA-positive kernels deny the HMA counterpart
   # (see P2K-02).
   ("marriage_solemnized_under_hma", "P1", None, "negative",
    "we did not marry under the Hindu Marriage Act",
    ["{ev}.", "Ours was a registered marriage, and {ev}.", "{ev}, our marriage was registered."]),
   ("mutual_consent", "P1", None, "positive",
    "we both agree the marriage is over",
    ["{ev}.", "We have lived apart for over a year, and {ev}.", "{ev}, and we both want to move on."]),
   ("divorce_asked", "P1", None, "positive",
    "we both want a divorce by mutual consent",
    ["{ev}.", "{ev}, and we agree on everything.", "{ev}."])],
  ("a divorce by mutual consent",
   ["Can the court grant us {p}?", "We want {p}.", "Please tell us how to get {p}."]),
  "Divorce by mutual consent from a registered marriage.",
  "divorce by mutual consent",
  "Registered marriage {yr}; both agree; apart over a year; no case filed.",
  sum_="Registered-marriage couple jointly seek mutual-consent divorce.",
  happened="They had a registered marriage, both agree it is over, and have lived apart for over a year.",
  dist="Both spouses consent; no contested ground.",
  pol="Mutual consent divorce under SMA.",
  enums={"lived_apart_duration": "ge_1_year"})

K("P2K-04", "p2_fact_keys", ["hma-13"], [WIFE, HUSB], [],
  [("marriage_solemnized_under_hma", "P1", None, "positive",
    "we were married under the Hindu Marriage Act",
    ["{ev}.", "{ev} in {yr}.", "Our marriage was solemnized, and {ev}."]),
   # Fix Lane 3 (P2): HMA-positive kernels deny the SMA counterpart
   # (mirror of the P2K-02/03 HMA denial).
   ("marriage_solemnized_under_sma", "P1", None, "negative",
    "we did not marry under the Special Marriage Act",
    ["{ev}.", "{ev}, our marriage was under the Hindu Marriage Act.", "Our marriage was solemnized, and {ev}."]),
   ("governing_act_confirmed", "P1", None, "positive",
    "the Hindu Marriage Act governs our marriage",
    ["{ev}.", "I was told that {ev}.", "{ev}, so I am asking under that Act."]),
   ("divorce_asked", "P1", None, "positive",
    "I want a divorce from my husband",
    ["{ev}.", "I have decided that {ev}.", "{ev}, and I cannot live with him any more."]),
   ("violence", "P2", None, "positive",
    "he beats me",
    ["{ev}.", "At home {ev} when he drinks.", "{ev}, and I am scared."])],
  ("a divorce under the Hindu Marriage Act",
   ["Can the court grant me {p}?", "I want {p}.", "Please help me get {p}."]),
  "Divorce under the Hindu Marriage Act on cruelty.",
  "divorce",
  "HMA marriage {yr}; cruelty; no case filed.",
  sum_="HMA wife seeks divorce for cruelty; Act confirmed.",
  happened="They married under the Hindu Marriage Act in {yr}; he beats her.",
  dist="Governing Act is HMA, not SMA.",
  pol="Divorce requested under HMA; Act named.")

K("P2K-05", "p2_fact_keys", ["pwdva-17", "pwdva-19"], [WIFE, HUSB], [],
  [("lockout_is_threat_only", "P2", None, "positive",
    "he keeps threatening to throw me out of the house",
    ["{ev}.", "Every time we argue, {ev}.", "{ev}, but he has not done it yet."]),
   ("coercive_eviction_or_lockout", "P2", None, "negative",
    "he has not locked me out yet",
    ["{ev}.", "To be clear, {ev}.", "{ev}; the threats are what scare me."]),
   ("residence_claim", "P1", None, "positive",
    "I want to keep living in my own house",
    ["{ev}.", "All I ask is that {ev} without fear.", "{ev}, and I have nowhere else to go."]),
   ("violence", "P2", None, "positive",
    "he shouts at me and threatens me",
    ["{ev}.", "At home {ev} every day.", "{ev}."])],
  ("keep living in my house without being threatened",
   ["Can the court help me {p}?", "I want to {p}.", "Please tell me how I can {p}."]),
  "To stay in the shared house; threats only, no completed lockout.",
  "stay in the shared household",
  "Threats to throw her out; still living in the house; no case filed.",
  sum_="Wife threatened with eviction but not yet locked out; wants to stay.",
  happened="Husband threatens daily to throw her out; she still lives in the house.",
  dist="No completed lockout — threat only; pwdva-18 is NOT asserted here.",
  pol="Residence requested; lockout is threat-only.")

K("P2K-06", "p2_fact_keys", ["pwdva-18"], [WIFE, HUSB], [],
  [("protection_asked", "P1", None, "positive",
    "I want a protection order against my husband",
    ["{ev}.", "I am scared, and {ev}.", "{ev} so he cannot hurt me again."]),
   ("violence", "P2", None, "positive",
    "he beats me",
    ["{ev}.", "At home {ev} when he drinks.", "{ev}, and I am scared."]),
   ("harm_physical", "P2", None, "positive",
    "he hits me and slaps me",
    ["{ev}.", "Last week {ev} in front of the children.", "{ev} almost every day."])],
  ("a protection order against my husband",
   ["Can the court give me {p}?", "I need {p}.", "Please help me get {p}."]),
  "Protection order against a violent husband.",
  "protection order",
  "Beaten regularly; protection asked; no case filed.",
  sum_="Beaten wife asks for a protection order.",
  happened="Husband beats her regularly; she wants the court to stop him.",
  dist="Only protection is asked; no money or residence direction.",
  pol="Protection requested; physical harm stated.")

K("P2K-07", "p2_fact_keys", ["bnss-144"], [WIFE, HUSB],
  [("PR1", "dv", "pending", "magistrate_court", ["P1", "P2"],
    "Domestic violence case already pending before the Magistrate.")],
  [("pending_dv_proceeding", "P1", "PR1", "positive",
    "my domestic violence case is already pending before the court",
    ["{ev}.", "Right now {ev}.", "{ev}, and I am asking for maintenance inside it."]),
   ("maintenance_asked", "P1", None, "positive",
    "I want monthly maintenance from my husband",
    ["{ev}.", "{ev} while the case goes on.", "{ev}, because I cannot support myself."]),
   ("money_fact", "P2", None, "positive",
    "he gives me no money for food and rent",
    ["{ev}.", "Since the case started, {ev}.", "{ev}, and I borrow from my mother."])],
  ("monthly maintenance while my domestic violence case is pending",
   ["Can I get {p}?", "I need {p}.", "Please tell me if I can ask for {p}."]),
  "Monthly maintenance inside an already-pending DV case.",
  "monthly maintenance",
  "DV case pending; no money for food and rent; maintenance asked.",
  sum_="Wife with a pending DV case asks for monthly maintenance in it.",
  happened="Her domestic violence case is pending; her husband gives her no money.",
  dist="The DV case itself is background; the ask is maintenance.",
  pol="Maintenance requested; DV proceeding pending.",
  wtw_proc="PR1")

K("P2K-08", "p2_fact_keys", ["bnss-144"], [WIFE, HUSB], [],
  [("maintenance_asked", "P1", None, "positive",
    "I want maintenance every month",
    ["{ev}.", "{ev} because I cannot support myself.", "{ev}, and he earns well."]),
   ("money_fact", "P2", None, "positive",
    "he gives me no money at all",
    ["{ev}.", "Since he left, {ev}.", "{ev}, and I borrow from my mother."]),
   ("divorce_asked", "P1", None, "negative",
    "I do not want a divorce",
    ["{ev}; I only want money to live on.", "To be clear, {ev}."])],
  ("monthly maintenance from my husband",
   ["Can the court order {p}?", "I need {p}.", "Please help me get {p}."]),
  "Monthly maintenance; divorce not wanted.",
  "monthly maintenance",
  "No money at all; maintenance asked; no case filed.",
  sum_="Wife with no income asks for monthly maintenance.",
  happened="Husband gives her no money at all; she cannot support herself.",
  dist="Divorce is mentioned only to say it is NOT wanted.",
  pol="Maintenance requested; divorce denied.")

K("P2K-09", "p2_fact_keys", ["hmga-1956-s6", "gwa-1890"],
  [MOTHER, FATHER, CHILD()], [],
  [("custody_claim", "P1", None, "positive",
    "I want custody of my {age} daughter",
    ["{ev}.", "I have looked after her since birth, and {ev}.", "{ev}, please."]),
   ("minor_child", "P3", None, "positive",
    "she is only {age_num} years old",
    ["{ev}.", "{ev}, and she needs her mother."]),
   ("maintenance_asked", "P1", None, "negative",
    "I do not need any money from him",
    ["{ev}.", "To be clear, {ev}.", "{ev}; I only want my daughter."]),
   ("money_fact", "P1", None, "negative",
    "I manage well on my own income",
    ["{ev}.", "{ev}, and I need nothing from him."])],
  ("custody of my daughter",
   ["Can the court give me {p}?", "I want {p}.", "Please help me keep {p}."]),
  "Custody of the young daughter; no maintenance wanted.",
  "custody of the daughter with the mother",
  "Separated; young child with mother; no money wanted; no case filed.",
  sum_="Mother seeks custody of her young daughter; explicitly wants no money.",
  happened="They separated; the young daughter lives with her mother, who earns enough.",
  dist="Maintenance is explicitly NOT wanted — the no-ask case.",
  pol="Custody requested; maintenance denied.",
  age_choices=[("three-year-old", "minor_0_5"), ("four-year-old", "minor_0_5"),
               ("five-year-old", "minor_0_5")])

K("P2K-10", "p2_fact_keys", ["pwdva-20", "pwdva-22"], [WIFE, HUSB], [],
  [("injury_medical_cost", "P1", None, "positive",
    "I need money for my hospital bills after the beating",
    ["{ev}.", "The hospital cost a lot, and {ev}.", "{ev}."]),
   ("dv_injury_comp_asked", "P1", None, "positive",
    "I want compensation for the injuries he caused",
    ["{ev}.", "{ev}, please.", "Months of beatings broke me, and {ev}."]),
   ("violence", "P2", None, "positive",
    "he beats me",
    ["{ev}.", "At home {ev} when he drinks.", "{ev}, and I am scared."]),
   ("harm_physical", "P2", None, "positive",
    "he hit me so hard I had to go to hospital",
    ["{ev}.", "Last week {ev}.", "{ev}, and the doctor kept me overnight."])],
  ("my hospital bills paid and compensation for my injuries",
   ["Can the court order {p}?", "I need {p}.", "Please help me get {p}."]),
  "Medical costs and compensation for injuries from violence.",
  "medical money and compensation",
  "Beaten badly; hospital bills; compensation asked; no case filed.",
  sum_="Beaten wife needs hospital bills paid and compensation.",
  happened="Husband beats her; she was hospitalised and has large bills.",
  dist="Money is for injuries, not monthly maintenance.",
  pol="Injury costs and compensation requested; physical harm stated.")

K("P2K-11", "p2_fact_keys", ["hma-11"], [WIFE, HUSB], [],
  [("marriage_void_asked", "P1", None, "positive",
    "I want the court to declare my marriage void",
    ["{ev}.", "He was already married when he married me, so {ev}.",
     "{ev}, because the marriage was never valid."]),
   ("divorce_asked", "P1", None, "negative",
    "I do not want a divorce",
    ["{ev}; I want the marriage declared void, not ended.", "To be clear, {ev}."])],
  ("my marriage declared void",
   ["Can the court grant me {p}?", "I want {p}.", "Please tell me how to get {p}."]),
  "Declaration that the marriage was never valid.",
  "declaration of nullity",
  "Husband already married at the time; voidness asked; no case filed.",
  sum_="Wife seeks voidness where the husband was already married.",
  happened="She found out her husband was already married when he married her.",
  dist="Voidness, not divorce, is asked.",
  pol="Void marriage requested; divorce denied.")

K("P2K-12", "p2_fact_keys", ["hma-12"], [WIFE, HUSB], [],
  [("annulment_fraud_asked", "P1", None, "positive",
    "I want my marriage annulled because my consent was got by fraud",
    ["{ev}.", "He lied about his job and his first marriage, so {ev}.",
     "{ev}, because I was cheated into marrying him."]),
   ("divorce_asked", "P1", None, "negative",
    "I do not want a divorce",
    ["{ev}; I want the marriage annulled, not ended.", "To be clear, {ev}."])],
  ("my marriage annulled for fraud",
   ["Can the court grant me {p}?", "I want {p}.", "Please tell me how to get {p}."]),
  "Annulment of the marriage for fraud.",
  "annulment",
  "Consent got by fraud; annulment asked; no case filed.",
  sum_="Wife seeks annulment where consent was got by fraud.",
  happened="He lied about his job and his first marriage; she was cheated into the marriage.",
  dist="Annulment for fraud, not divorce, is asked.",
  pol="Annulment requested; divorce denied.")

K("P2K-13", "p2_fact_keys", ["hmga-1956-s6", "gwa-1890"],
  [MOTHER, FATHER, CHILD()], [],
  [("temporary_custody_asked", "P1", None, "positive",
    "I want temporary custody of my daughter until the case ends",
    ["{ev}.", "{ev}, because he keeps threatening to take her away.",
     "While the case goes on, {ev}."]),
   ("custody_claim", "P1", None, "positive",
    "I want custody of my {age} daughter",
    ["{ev}.", "I have looked after her since birth, and {ev}.", "{ev}, please."]),
   ("minor_child", "P3", None, "positive",
    "she is only {age_num} years old",
    ["{ev}.", "{ev}, and she needs her mother."])],
  ("temporary custody of my daughter until the case ends",
   ["Can the court give me {p}?", "I need {p}.", "Please help me get {p}."]),
  "Temporary custody of the young daughter during the case.",
  "temporary custody of the daughter",
  "Separated; father threatens to take the young child; no case filed.",
  sum_="Mother seeks temporary custody of her young daughter.",
  happened="They separated; the father threatens to take the young daughter away.",
  dist="Temporary custody only — not a final custody order.",
  pol="Temporary custody requested.",
  age_choices=[("three-year-old", "minor_0_5"), ("four-year-old", "minor_0_5"),
               ("five-year-old", "minor_0_5")])

K("P2K-14", "p2_fact_keys", ["hmga-1956-s6"], [MOTHER, FATHER, CHILD()], [],
  [("minor_child", "P3", None, "positive",
    "she is only {age_num} years old",
    ["{ev}.", "{ev}, and she needs her mother."]),
   ("child_fact", "P3", None, "positive",
    "my {age} daughter lives with me",
    ["{ev}.", "{ev}, and she goes to a nursery near my house."]),
   ("custody_claim", "P1", None, "positive",
    "I want custody of my {age} daughter",
    ["{ev}.", "I have looked after her since birth, and {ev}.", "{ev}, please."])],
  ("custody of my young daughter",
   ["Can the court give me {p}?", "I want {p}.", "Please help me keep {p}."]),
  "Custody of the under-five daughter with the mother.",
  "custody of the daughter with the mother",
  "Separated; under-five child with mother; no case filed.",
  sum_="Mother seeks custody of her under-five daughter.",
  happened="They separated; the under-five daughter lives with her mother.",
  dist="Under-five rule points to the mother.",
  pol="Custody requested; child under five.",
  age_choices=[("three-year-old", "minor_0_5"), ("four-year-old", "minor_0_5"),
               ("five-year-old", "minor_0_5")])

K("P2K-15", "p2_fact_keys", ["gwa-1890"], [MOTHER, FATHER, CHILD("male", "son")], [],
  [("minor_child", "P3", None, "positive",
    "he is only {age_num} years old",
    ["{ev}.", "{ev}, and he needs both parents."]),
   ("child_fact", "P3", None, "positive",
    "my {age} son lives with me",
    ["{ev}.", "{ev}, and he goes to school near my house."]),
   ("custody_claim", "P1", None, "positive",
    "I want custody of my {age} son",
    ["{ev}.", "I have looked after him since birth, and {ev}.", "{ev}, please."])],
  ("custody of my son",
   ["Can the court give me {p}?", "I want {p}.", "Please help me keep {p}."]),
  "Custody of the school-age son; under-five rule does not apply.",
  "custody of the son with the mother",
  "Separated; school-age child with mother; no case filed.",
  sum_="Mother seeks custody of her school-age son.",
  happened="They separated; the school-age son lives with his mother.",
  dist="Child is over five, so the under-five rule does not apply.",
  pol="Custody requested; child over five.",
  rej=["hmga-1956-s6"],
  rej_why={"hmga-1956-s6": "Considered and rejected: the child is over five years old, so the under-five mother-as-guardian rule does not apply."},
  age_choices=[("six-year-old", "minor_6_12"), ("seven-year-old", "minor_6_12"),
               ("eight-year-old", "minor_6_12")])

K("P2K-16", "p2_fact_keys", ["jj-adoption-s61"], [WIFE, HUSB], [],
  [("adoption_asked", "P1", None, "positive",
    "we want to adopt an orphan child",
    ["{ev}.", "My husband and I have decided that {ev}.", "{ev} through the official process."]),
   ("in_scope", "P1", None, "positive",
    "we have already registered with the adoption authority",
    ["{ev}.", "We registered, and {ev}.", "{ev}, and now we wait."]),
   ("money_fact", "P1", None, "negative",
    "we earn well and need no money",
    ["{ev}.", "We both work, so {ev}.", "{ev} from anyone."])],
  ("how to adopt an orphan child legally",
   ["Can you tell us {p}?", "We want to know {p}.", "Please tell us {p}."]),
  "How to legally adopt an orphan child.",
  "adoption of an orphan child",
  "Couple wants to adopt; registered already; no money wanted.",
  sum_="Couple seeks to adopt an orphan child through the official process.",
  happened="They have decided to adopt and have registered with the adoption authority.",
  dist="No money is wanted; only the adoption process.",
  pol="Adoption requested; in scope.")

K("P2K-17", "p2_fact_keys", ["pcma-2006-s3"], [WIFE, HUSB], [],
  [("child_marriage_relief_asked", "P1", None, "positive",
    "I was married when I was fifteen and now I want that marriage annulled",
    ["{ev}.", "I was only fifteen when they married me off, and {ev}.",
     "{ev}, because I never agreed to it."]),
   ("divorce_asked", "P1", None, "negative",
    "I do not want a divorce",
    ["{ev}; I want the child marriage annulled, not ended.", "To be clear, {ev}."])],
  ("my child marriage annulled",
   ["Can the court grant me {p}?", "I want {p}.", "Please tell me how to get {p}."]),
  "Annulment of a marriage entered into as a child.",
  "annulment of a child marriage",
  "Married at fifteen; now an adult; annulment asked; no case filed.",
  sum_="Woman married as a child seeks annulment as an adult.",
  happened="She was married at fifteen and never agreed to the marriage.",
  dist="Annulment of a child marriage, not divorce, is asked.",
  pol="Child-marriage relief requested; divorce denied.")

K("P2K-18", "p2_fact_keys", ["rbd-1969-s13"], [MOTHER, FATHER, CHILD()], [],
  [("birth_registration_asked", "P1", None, "positive",
    "my daughter's birth was never registered and I want it registered now",
    ["{ev}.", "{ev}; the hospital never gave us a certificate.", "{ev}."]),
   ("minor_child", "P3", None, "positive",
    "she is only {age_num} years old",
    ["{ev}.", "{ev}, and she needs her mother."]),
   ("child_fact", "P3", None, "positive",
    "my {age} daughter lives with me",
    ["{ev}.", "{ev}, and she needs her birth registered for school."])],
  ("my daughter's birth registered late",
   ["Can you tell me how to get {p}?", "I need {p}.", "Please help me get {p}."]),
  "Late registration of the child's birth.",
  "late birth registration",
  "Birth never registered; child needs it for school; no case filed.",
  sum_="Mother seeks late registration of her daughter's birth.",
  happened="Her daughter's birth was never registered; school needs the certificate.",
  dist="Registration, not correction of an entry, is asked.",
  pol="Birth registration requested.",
  age_choices=[("three-year-old", "minor_0_5"), ("four-year-old", "minor_0_5"),
               ("five-year-old", "minor_0_5")])

K("P2K-19", "p2_fact_keys", [], 
  [("P1", "speaker_claimant", "daughter", "female", "adult", "questions father's will"),
   ("P2", "other", "brother", "male", "adult", "named in the will")], [],
  [],
  ("whether my father's will is valid",
   ["Can you tell me {p}?", "I only want to know {p}.", "Please tell me {p}."]),
  "Whether her father's will is valid.",
  "will validity (out of scope for v8)",
  "Father died; will leaves everything to the brother; validity doubted.",
  sum_="Father's will leaves everything to the brother; daughter doubts its validity.",
  happened="Father died leaving a will; the daughter thinks he was too ill to sign it.",
  dist="Will validity has no graph record; out of scope for v8.",
  pol="No section applies in the v8 label space; recognition + handoff only.",
  oos=True)
KERNELS[-1]["prose"] = [
    "My father died last month and left a will giving everything to my brother.",
    "I think the will is not valid because my father was very ill when he signed it.",
    "Is my father's will valid, and can I challenge it?",
]

K("P2K-20", "p2_fact_keys", ["hma-13"], [WIFE, HUSB], [],
  [("divorce_asked", "P1", None, "positive",
    "I want a divorce from my husband",
    ["{ev}.", "I have decided that {ev}.", "{ev}, and I cannot live with him any more."]),
   ("forum_place_marriage", "P1", None, "positive",
    "we were married in Bengaluru",
    ["{ev}.", "{ev} in {yr}.", "Our wedding was in Bengaluru, and {ev}."]),
   ("forum_aggrieved_resides", "P1", None, "positive",
    "I live in Mysuru now",
    ["{ev}.", "After we separated, {ev}.", "{ev}, and I work here."]),
   ("forum_cause_arose", "P1", None, "positive",
    "the cruelty happened in Mysuru",
    ["{ev}.", "{ev} where we lived together.", "{ev}."]),
   ("forum_place_last_resided", "P1", None, "positive",
    "we last lived together in Hubballi",
    ["{ev}.", "{ev} before I left him.", "{ev}."]),
   ("forum_place_residence", "P1", None, "positive",
    "my husband's residence is in Bengaluru",
    ["{ev}.", "{ev}, and he works there.", "{ev}."]),
   ("forum_respondent_resides", "P2", None, "positive",
    "my husband lives in Bengaluru",
    ["{ev}.", "{ev}, and he has not moved.", "{ev}."]),
   ("family_court_established", "P1", None, "positive",
    "there is a Family Court in Mysuru",
    ["{ev}.", "I was told that {ev}.", "{ev}, so I can file there."])],
  ("a divorce, and where I should file for it",
   ["Can the court grant me {p}?", "I want {p}.", "Please tell me about {p}."]),
  "Divorce; asks where to file given the places involved.",
  "divorce and forum",
  "Married in Bengaluru; lived in Hubballi; now in Mysuru; divorce asked.",
  sum_="Wife seeks divorce and asks where to file; places span three cities.",
  happened="They married in Bengaluru, last lived together in Hubballi, and she now lives in Mysuru.",
  dist="Forum facts are stated alongside the divorce ask.",
  pol="Divorce requested; forum facts stated.")

K("P2K-21", "p2_fact_keys", ["bnss-144"], [WIFE, HUSB], [],
  [("money_fact", "P2", None, "positive",
    "he gives me no money for food and rent",
    ["{ev}.", "Since he left, {ev}.", "{ev}, and I borrow from my mother."]),
   ("filing_date", "P1", None, "positive",
    "I filed the case on 12 March 2024",
    ["{ev}.", "{ev}, and it is still pending.", "{ev}."]),
   ("alleged_conduct_date", "P2", None, "positive",
    "on 5 January 2024 he beat me and threw me out",
    ["{ev}.", "{ev}, and that was when I left the house.", "{ev}."]),
   ("new_route_period_start", "P1", None, "positive",
    "1 January 2024",
    ["I want maintenance for the period from {ev} to 31 December 2024.",
     "The period I am claiming starts on {ev}.", "{ev} is when the maintenance should start."]),
   ("new_route_period_end", "P1", None, "positive",
    "31 December 2024",
    ["I want maintenance for the period from 1 January 2024 to {ev}.",
     "The period I am claiming runs to {ev}.", "{ev} is when the maintenance should end."]),
   ("pending_at_commencement", "P1", None, "positive",
    "my case was filed before the new law came into force in July 2024",
    ["{ev}.", "{ev}, and it is still going on.", "{ev}."]),
   ("dates_conflicting", "P1", None, "negative",
    "the dates on my papers all match",
    ["{ev}.", "I have checked, and {ev}.", "{ev}, there is no confusion."])],
  ("monthly maintenance from my husband",
   ["Can the court order {p}?", "I need {p}.", "Please help me get {p}."]),
  "Monthly maintenance with stated filing and conduct dates.",
  "monthly maintenance",
  "Filed 12 March 2024; beaten 5 January 2024; period claimed for 2024.",
  sum_="Wife claims maintenance; filing and conduct dates stated; period 2024.",
  happened="He beat her on 5 January 2024; she filed on 12 March 2024 and claims maintenance for 2024.",
  dist="Dates are stated, not in dispute.",
  pol="Maintenance requested; dates stated.")

K("P2K-22", "p2_fact_keys", ["bnss-144-3"], [WIFE, HUSB],
  [("PR1", "maintenance", "order_passed", "magistrate_court", ["P1", "P2"],
    "Maintenance order passed; husband has not paid.")],
  [("existing_order_enforcement", "P1", "PR1", "positive",
    "there is already a maintenance order and he has not paid for six months",
    ["{ev}.", "{ev}, and I cannot feed my children.", "{ev}."]),
   ("existing_order_statute_bnss144", "P1", "PR1", "positive",
    "the maintenance order was passed under BNSS 144",
    ["{ev}.", "{ev}, and he still does not pay.", "{ev}."]),
   ("issuing_forum", "P1", "PR1", "positive",
    "the Family Court passed the order",
    ["{ev}.", "{ev} last year.", "{ev}, and he ignores it."]),
   ("dates_conflicting", "P1", None, "negative",
    "the dates on my papers all match",
    ["{ev}.", "I have checked, and {ev}.", "{ev}, there is no confusion."])],
  ("the unpaid maintenance recovered from my husband",
   ["Can the court help me get {p}?", "I need {p}.", "Please help me get {p}."]),
  "Enforcement of an unpaid BNSS 144 maintenance order.",
  "recovery of arrears",
  "Order under BNSS 144; six months unpaid; enforcement asked.",
  sum_="Wife seeks recovery of six months of unpaid BNSS 144 maintenance.",
  happened="A maintenance order was passed under BNSS 144; he has not paid for six months.",
  dist="An order already exists; this is enforcement, not a fresh claim.",
  pol="Enforcement requested; order under BNSS 144.",
  enums={"issuing_statute": "bnss-144"},
  wtw_proc="PR1")

K("P2K-23", "p2_fact_keys", ["pwdva-18", "pwdva-22"], [WIFE, HUSB], [],
  [("violence", "P2", None, "positive",
    "he beats me and threatens to kill me",
    ["{ev}.", "Last week {ev}.", "{ev}, and I am scared for my life."]),
   ("harm_verbal_emotional", "P2", None, "positive",
    "he insults me and shouts at me every day",
    ["{ev}.", "At home {ev}.", "{ev}, and I cry myself to sleep."]),
   ("harm_economic", "P2", None, "positive",
    "he controls all the money and will not let me work",
    ["{ev}.", "{ev}, and I have to beg for food money.", "{ev}."]),
   ("harm_sexual", "P2", None, "positive",
    "he forces me to have sex with him",
    ["{ev}.", "{ev}, even when I say no.", "{ev}."]),
   ("protection_asked", "P1", None, "positive",
    "I want a protection order",
    ["{ev}.", "I am scared, and {ev}.", "{ev} so he cannot hurt me again."])],
  ("a protection order and compensation for what I suffered",
   ["Can the court give me {p}?", "I need {p}.", "Please help me get {p}."]),
  "Protection and compensation across all harm categories.",
  "protection and compensation",
  "Beaten, insulted, economically controlled, sexually forced; protection asked.",
  sum_="Wife faces physical, verbal, economic and sexual harm; seeks protection.",
  happened="Husband beats her, insults her, controls all money, and forces sex.",
  dist="All four harm categories are stated in one narrative.",
  pol="Protection requested; all harm categories stated.")

K("P2K-24", "p2_fact_keys", ["bnss-144-3"], [WIFE, HUSB],
  [("PR1", "maintenance", "order_passed", "magistrate_court", ["P1", "P2"],
    "Order passed under the old CrPC 125; husband has not paid.")],
  [("existing_order_enforcement", "P1", "PR1", "positive",
    "there is already a maintenance order and he has not paid for months",
    ["{ev}.", "{ev}, and I cannot feed my children.", "{ev}."]),
   ("legacy_order_procedure_verified", "P1", "PR1", "positive",
    "the old order was passed under CrPC 125",
    ["{ev}.", "{ev} before the new law came.", "{ev}, and it is still valid."]),
   ("issuing_forum", "P1", "PR1", "positive",
    "the Magistrate's Court passed the order",
    ["{ev}.", "{ev} years ago.", "{ev}, and he ignores it."])],
  ("the unpaid maintenance recovered from my husband",
   ["Can the court help me get {p}?", "I need {p}.", "Please help me get {p}."]),
  "Enforcement of an unpaid legacy CrPC 125 maintenance order.",
  "recovery of arrears",
  "Old CrPC 125 order; months unpaid; enforcement asked.",
  sum_="Wife seeks recovery of unpaid maintenance under a legacy CrPC 125 order.",
  happened="An order was passed under the old CrPC 125; he has not paid for months.",
  dist="The order predates the new law; this is enforcement, not a fresh claim.",
  pol="Enforcement requested; legacy order under CrPC 125.",
  enums={"issuing_statute": "crpc-125"},
  wtw_proc="PR1")


# ---------------------------------------------------------------------------
# Generation driver
# ---------------------------------------------------------------------------
def load_external_bundles():
    """Lane D bundles (data/synthetic_v8/scenario_bundles/) if present.

    Returns a list of kernel dicts in this script's kernel shape. Lane D had
    not written any bundles when this lane ran (directory empty), so this
    normally returns [] and the inline bundles above are used.
    """
    found = []
    if BUNDLES_DIR.is_dir():
        for path in sorted(BUNDLES_DIR.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001 - report and continue
                print(f"WARN: cannot read bundle {path.name}: {exc}")
                continue
            items = data if isinstance(data, list) else data.get("bundles", [])
            for item in items:
                if isinstance(item, dict) and "code" in item and "facts" in item:
                    found.append(item)
    return found


def generate():
    ext = load_external_bundles()
    print(f"external Lane D bundles found: {len(ext)} "
          f"(0 expected — directory was empty; inline bundles used)")
    if ext:
        print("NOTE: external bundles are logged, not merged — their shape is "
              "Lane D's generator format, not this script's kernel shape; "
              "merging them without Lane D's prompt risks label drift.")

    records, seen_texts = [], set()
    pair_links, skipped = [], {"duplicate": 0, "build_error": 0}
    counter = [0]  # global record counter (act-mention rotation)
    seq = Counter()  # per-cluster sequence numbers
    tpl_used = Counter()  # (cluster, template index) -> records committed
    modality_used = Counter()  # modality -> records committed
    quoted_kernel_fams = {k["code"] for k in KERNELS if k.get("quoted_kernel")}

    # Build without committing: a record only enters the corpus (and consumes
    # a sequence number / act-rotation step) once commit() runs. This keeps a
    # minimal pair atomic — if either member fails, neither is emitted.
    def try_build(k, tidx, vidx, seed_tag=None, fam_seq=None):
        if fam_seq is None:
            fam_seq = seq[k["cluster"]] + 1
        try:
            rec, modality, mentions = build_record(
                k, tidx, vidx, fam_seq, counter[0], seed_tag=seed_tag)
        except ValueError as exc:
            skipped["build_error"] += 1
            print(f"SKIP build error {k['code']} t{tidx} v{vidx}: {exc}")
            return None
        if rec["question_text"] in seen_texts:
            skipped["duplicate"] += 1
            return None
        return rec, modality, mentions, k["code"]

    def commit(built, tidx):
        rec, modality, mentions, code = built
        cluster = FAM2CLUSTER[rec["id"].split("-")[1]]
        seq[cluster] = int(rec["id"].split("-")[2])
        counter[0] += 1
        seen_texts.add(rec["question_text"])
        records.append(rec)
        tpl_used[(cluster, tidx)] += 1
        modality_used[modality] += 1
        if code in quoted_kernel_fams:
            modality_used["quoted_kernel"] += 1

    # --- minimal pairs first (5 variants each; templates 0-4; v=5 backup) ---
    for pid, base, flip, fact_key, cluster, strict in PAIRS:
        assert base["cluster"] == cluster and flip["cluster"] == cluster, \
            f"{pid}: pair cluster {cluster} != kernel cluster " \
            f"{base['cluster']}/{flip['cluster']}"
        done = 0
        for v in range(6):  # v=5 is a backup variant if one render fails
            if done >= 5:
                break
            tidx = v % 10
            a_seq = seq[cluster] + 1
            a = try_build(base, tidx, v, seed_tag=pid, fam_seq=a_seq)
            b = try_build(flip, tidx, v, seed_tag=pid, fam_seq=a_seq + 1)
            if a and b:
                commit(a, tidx)
                commit(b, tidx)
                pair_links.append({
                    "pair_id": f"{pid}-V{v}", "archetype": pid,
                    "record_a": a[0]["id"], "record_b": b[0]["id"],
                    "flipped_fact": fact_key, "cluster": cluster,
                    "strict_ask_identical": bool(strict),
                    "expected_a": a[0]["expected_sections"],
                    "expected_b": b[0]["expected_sections"],
                })
                done += 1
        if done < 5:
            print(f"WARN: pair {pid} rendered {done}/5 variants")
    pair_records = Counter(l["cluster"] for l in pair_links for _ in (0, 1))
    print(f"minimal pairs rendered: {len(pair_links)} "
          f"({sum(1 for l in pair_links if l['strict_ask_identical'])} strict, "
          f"{sum(1 for l in pair_links if not l['strict_ask_identical'])} ask-following)")

    # --- regular kernels: fill each cluster to target ---
    by_cluster = defaultdict(list)
    for k in KERNELS:
        by_cluster[k["cluster"]].append(k)
    for cluster, target in TARGETS.items():
        need = target - pair_records.get(cluster, 0)
        made = 0
        combos = [(v, k, t) for v in (1, 2, 3)
                  for k in by_cluster[cluster] for t in range(10)]
        for vidx, k, tidx in combos:
            if made >= need:
                break
            built = try_build(k, tidx, vidx)
            if built is not None:
                commit(built, tidx)
                made += 1
        print(f"cluster {cluster}: target {target}, pairs {pair_records.get(cluster, 0)}, "
              f"regular {made}, total {pair_records.get(cluster, 0) + made}")
        if made < need:
            print(f"WARN: cluster {cluster} short by {need - made} "
                  f"(combos exhausted)")
    return records, pair_links, skipped, tpl_used, modality_used


def main():
    schema = None
    if SCHEMA_PATH.exists():
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    records, pair_links, skipped, tpl_used, modality_used = generate()

    # --- validation: every record, mechanically ---
    n_span_checked, n_span_failed = 0, 0
    errors = []
    seen_ids = set()
    for rec in records:
        if rec["id"] in seen_ids:
            errors.append(f"duplicate id {rec['id']}")
        seen_ids.add(rec["id"])
        errs = validate_record(rec, schema)
        if errs:
            errors.append(f"{rec['id']}: " + "; ".join(errs))
        # independent span re-check with text.find()
        for f in rec["facts"]:
            if f["polarity"] in ("positive", "negative"):
                n_span_checked += 1
                i = rec["question_text"].find(f["span_text"])
                if i != f["span_start"] or \
                        rec["question_text"][f["span_start"]:f["span_end"]] != f["span_text"]:
                    n_span_failed += 1
                    errors.append(f"{rec['id']}: span mismatch {f['fact_key']}")
        words = len(rec["question_text"].split())
        if not (30 <= words <= 220):
            errors.append(f"{rec['id']}: {words} words (need 30-220)")

    # --- statistics ---
    counts = Counter()
    for rec in records:
        counts[rec["scenario_family_id"].split("-")[1]] += 1
    # cluster is recoverable from the id family code
    fam2cluster = {v: k for k, v in CLUSTER_FAMILY.items()}
    per_cluster = Counter()
    for rec in records:
        per_cluster[fam2cluster[rec["id"].split("-")[1]]] += 1
    n = len(records)
    n_mentions = sum(1 for r in records if r["provenance"]["text_mentions_act"])
    n_empty = sum(1 for r in records if r["expected_sections"] == [] and r["in_scope"])
    n_oos = sum(1 for r in records if not r["in_scope"])
    n_multi_sec = sum(1 for r in records if len(r["expected_sections"]) >= 2)
    n_multi_dom = 0
    n_two_people = sum(1 for r in records if len(r["people"]) >= 2)
    n_two_proc = sum(1 for r in records if len(r["proceedings"]) >= 2)
    n_conflict = 0
    conflict_fams = {k["code"] for k in KERNELS if k.get("conflict")}
    for r in records:
        doms = {FACT_DOMAIN.get(f["fact_key"], "?") for f in r["facts"]}
        if len(doms) >= 2:
            n_multi_dom += 1
        fam = r["scenario_family_id"][3:]
        if fam in conflict_fams:
            n_conflict += 1
    pol = Counter(f["polarity"] for r in records for f in r["facts"])
    sec_counts = Counter(s for r in records for s in r["expected_sections"])
    word_lens = [len(r["question_text"].split()) for r in records]
    # template usage tracked at commit time in generate() (tpl_used).
    templates_used = {}
    for cluster in TARGETS:
        used = sorted(t for (c, t) in tpl_used if c == cluster)
        templates_used[cluster] = {"templates_used": used,
                                   "n_templates": len(used),
                                   "counts": {str(t): tpl_used[(cluster, t)]
                                              for t in used}}
    # 8-gram / trigram overlap
    gram_to_recs = defaultdict(set)
    rec_grams = []
    for i, r in enumerate(records):
        g8 = eightgram_set(r["question_text"])
        rec_grams.append(g8)
        for g in g8:
            gram_to_recs[g].add(i)
    n_share_8 = sum(1 for i in range(n)
                    if any(len(gram_to_recs[g]) > 1 for g in rec_grams[i]))
    fams = defaultdict(list)
    for i, r in enumerate(records):
        fams[r["scenario_family_id"]].append(i)
    tri_overlaps = []
    for fam, idxs in fams.items():
        if len(idxs) < 2:
            continue
        sets = [trigram_set(records[i]["question_text"]) for i in idxs]
        for a in range(len(sets)):
            for b in range(a + 1, len(sets)):
                u = sets[a] | sets[b]
                tri_overlaps.append(len(sets[a] & sets[b]) / max(1, len(u)))
    mean_tri = sum(tri_overlaps) / max(1, len(tri_overlaps))
    max_tri = max(tri_overlaps) if tri_overlaps else 0.0

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    manifest = {
        "generator": GENERATOR_VERSION,
        "created": CREATED,
        "schema": "data/synthetic_v8/schema_v8.json (Lane A; additionalProperties:false)",
        "sources": {
            "lane_01_keywords": "docs/hardcore-plan-lanes/lane-01-keywords.md",
            "lane_02_template": "docs/hardcore-plan-lanes/lane-02-template.md",
            "lane_D_prompt": "NOT PRESENT at generation time (docs/hardcore/prompts/ "
                             "did not exist; scenario_bundles/ empty) — bundles authored "
                             "inline in this script from Lane 1/2; see notes.",
            "lane_D_bundles_found": 0,
        },
        "targets": dict(TARGETS),
        "total_target": TOTAL_TARGET,
        "total_generated": n,
        "counts_per_cluster": {c: per_cluster.get(c, 0) for c in TARGETS},
        "counts_per_cluster_vs_target": {
            c: {"target": TARGETS[c], "actual": per_cluster.get(c, 0),
                "delta": per_cluster.get(c, 0) - TARGETS[c]} for c in TARGETS},
        "minimal_pairs": {
            "count": len(pair_links),
            "strict_ask_identical": sum(1 for l in pair_links if l["strict_ask_identical"]),
            "ask_following": sum(1 for l in pair_links if not l["strict_ask_identical"]),
            "definition": "Pair members share template + slots + all non-decisive "
                          "facts; exactly one decisive bound fact is flipped and "
                          "expected_sections change with it. STRICT pairs keep the "
                          "ask sentence identical; ASK-FOLLOWING pairs rewrite the ask "
                          "to follow the flipped fact (e.g. no money needed -> no money "
                          "asked). Pair members have distinct scenario families "
                          "(SF-PR-xxA / SF-PR-xxB) so a pair never splits across "
                          "train/val; the link lives only here.",
            "pairs": pair_links,
        },
        "ban_list_no_act_names": {
            "count": n - n_mentions,
            "share": round((n - n_mentions) / max(1, n), 4),
            "mentions_act_count": n_mentions,
            "mentions_act_share": round(n_mentions / max(1, n), 4),
            "note": "Task requires >=40% with no act/section names; Lane 2 allows "
                    "<=20% to mention an act. This corpus is at "
                    f"{round(100 * (n - n_mentions) / max(1, n), 1)}% ban-list.",
        },
        "span_check": {"checked": n_span_checked, "exact": n_span_checked - n_span_failed,
                       "failed": n_span_failed,
                       "method": "text.find() after composition, re-verified "
                                 "independently in main(); never hand-written."},
        "word_counts": {"min": min(word_lens), "max": max(word_lens),
                        "mean": round(sum(word_lens) / max(1, n), 1)},
        "fact_polarity_counts": dict(pol),
        "multi_section_records_ge2": {"count": n_multi_sec,
                                      "share": round(n_multi_sec / max(1, n), 4)},
        "multi_domain_records_ge2": {"count": n_multi_dom,
                                     "share": round(n_multi_dom / max(1, n), 4)},
        "records_with_ge2_people": {"count": n_two_people,
                                    "share": round(n_two_people / max(1, n), 4)},
        "records_with_ge2_proceedings": n_two_proc,
        "empty_expected_in_scope": n_empty,
        "out_of_scope_records": n_oos,
        "conflicting_account_records": {
            "count": n_conflict,
            "note": "Lane A polarity enum has NO 'conflicting' value, so genuinely "
                    "disputed facts are encoded as TWO bound facts on the same key "
                    "with different person_ids (one per account), e.g. JNT-13 / "
                    "CUS-13 / MUL-08. The Lane 2 §6 minimum (>=300 'conflicting' "
                    "fact labels corpus-wide) cannot be expressed under this schema "
                    "and needs a Lane A / coordinator decision."},
        "section_distribution": dict(sec_counts),
        "templates_per_cluster": templates_used,
        "modality_counts": {"quoted_template_T4": modality_used.get("quoted", 0),
                            "hypothetical_template_T5": modality_used.get("hypothetical", 0),
                            "present": modality_used.get("present", 0),
                            "quoted_kernel_records": modality_used.get("quoted_kernel", 0),
                            "note": "Modality is carried by the prose only — the Lane A schema has no modality field. T4 = relayed by a relative (quoted); T5 = hypothetical. quoted_kernel = records from the two kernels flagged quoted_kernel (SCP-01 elder sister relay, SCP-02 neighbour relay); that count overlaps with the template counts."},
        "skipped": dict(skipped),
        "self_overlap": {
            "records_sharing_at_least_one_8gram": n_share_8,
            "share": round(n_share_8 / max(1, n), 4),
            "mean_within_family_trigram_overlap": round(mean_tri, 4),
            "max_within_family_trigram_overlap": round(max_tri, 4),
            "note": "8-gram sharing is expected: same-family paraphrases reuse "
                    "evidence phrases (e.g. 'stopped giving me money'). Lane 2 §5.2.4 "
                    "caps shared TRIGRAM overlap across paraphrases of one seed at "
                    "<0.55; mean within-family trigram overlap is reported here. "
                    "The MAX is driven by minimal-pair members, which are near-identical "
                    "by design (one flipped fact only) — they are contrastive pairs, not "
                    "paraphrases. No record is an exact duplicate (deduped by question_text).",
        },
        "validation_errors": errors[:50],
        "validation_error_count": len(errors),
        "notes": [
            "Deterministic generator (seed 20261129): same script + same inputs "
            "reproduce the same corpus byte-for-byte.",
            "No LLM was used for diversification here; LLM-diversified paraphrases "
            "and the dual-verifier round-trip are Lane D/E pipeline steps still to "
            "run on this corpus (provenance.generator_version names this script).",
            "No sealed material opened; no Kaanoon/Brutal item paraphrased; no "
            "accuracy claimed anywhere.",
            "Out-of-scope records (succession, Lane 1 M1) follow Lane A's "
            "sample_oos_en.json pattern exactly: in_scope=false, facts=[], "
            "expected=[], one missing_from_graph entry with section_id null.",
            "what_they_want.proceeding_id is set only when the ask is inside a "
            "named proceeding (Lane B derivation rule); otherwise null.",
            f"Modality (quoted/hypothetical) is carried by the prose only — the "
            "Lane A schema has no enums/modality field. Template 4 renders are "
            f"relayed (quoted): {modality_used.get('quoted', 0)} records; template 5 "
            f"renders are hypothetical: {modality_used.get('hypothetical', 0)} records "
            "(see modality_counts).",
            "keyword_id and graph_status follow Lane A's canonical keyword_registry "
            "(schema_v8.json), not Lane 1's per-section notes: the registry disagreed "
            "with Lane 1 on 9 sections (bnss-144-3, bnss-146, hma-26: verified -> "
            "present_unreviewed; pwdva-22: present_unreviewed -> verified; sma-27/28: "
            "present_unreviewed -> present_staged_not_wired; hmga-1956-s6, gwa-1890, "
            "welfare-principle: verified -> present_unreviewed) and the registry "
            "governs. 16 keyword_ids were remapped to the registry enum (incl. "
            "mwpsc-4 senior_maintenance -> senior_citizen_maintenance), and HMA s.27 "
            "is split by scenario: joint_property_division (70 records: JNT-04/08/10 "
            "+ pair P11) vs stridhan_hma27 (320 records).",
            "Keyword coverage gaps in this EN corpus (not errors): muslim_personal_law "
            "and non_hindu_divorce (both present_handoff_only in the registry) and "
            "forum_family_court have no EN records; the 6 verified-missing Lane 1 "
            "keywords (M1-M6) appear only as applies:false entries per the registry's "
            "representation rule — M1 succession in the 10 out-of-scope records.",
        ],
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False),
                             encoding="utf-8")

    print("=" * 70)
    print(f"TOTAL: {n} records (target {TOTAL_TARGET}) -> {OUT_PATH}")
    print(f"per-cluster: {dict(per_cluster)}")
    print(f"minimal pairs: {len(pair_links)} "
          f"({sum(1 for l in pair_links if l['strict_ask_identical'])} strict)")
    print(f"ban-list (no act names): {n - n_mentions} "
          f"({100 * (n - n_mentions) / max(1, n):.1f}%)")
    print(f"span check: {n_span_checked - n_span_failed}/{n_span_checked} exact, "
          f"{n_span_failed} failed")
    print(f"empty-expected (in scope): {n_empty}; out-of-scope: {n_oos}")
    print(f"multi-section (>=2): {n_multi_sec} ({100 * n_multi_sec / max(1, n):.1f}%); "
          f"multi-domain: {n_multi_dom} ({100 * n_multi_dom / max(1, n):.1f}%)")
    print(f">=2 people: {n_two_people}; >=2 proceedings: {n_two_proc}")
    print(f"fact polarities: {dict(pol)}")
    print(f"8-gram sharing: {n_share_8} records ({100 * n_share_8 / max(1, n):.1f}%); "
          f"mean within-family trigram overlap {mean_tri:.3f} (max {max_tri:.3f})")
    print(f"skipped: {dict(skipped)}")
    print(f"validation errors: {len(errors)}")
    for e in errors[:20]:
        print(f"  ERR: {e}")
    print(f"manifest -> {MANIFEST_PATH}")
    if errors:
        print("VALIDATION FAILED")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())

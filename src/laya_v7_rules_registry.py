"""Declarative live rule registry and trace helpers for LAYA Stage 2 routing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .laya_v7_classifier import ENUMS, FACTS, ISSUES
from .laya_v7_schema import FactEvidence

DERIVED_FACT_PRODUCERS: dict[str, str] = {
    "domestic_relationship": "normaliser_default",
    "in_scope": "classifier_or_evidence",
    "negated_issues": "issue_denial_projection",
    "open_fact_markers": "evidence_runtime",
    "arrears_recovery_asked": "bridge_or_evidence",
    "custody_negated": "bridge_or_evidence",
    "first_demand_never_made": "bridge_or_evidence",
    "forum_question_asked": "bridge_or_evidence",
    "hypothetical_or_joint_prop_fact_only": "derived_dead_key",
    "interim_only_asked": "bridge_or_evidence",
    "interim_unpaid_with_joint_or_parallel": "bridge_or_evidence",
    "judicial_separation_act": "runtime_or_evidence",
    "maintenance_negated": "bridge_or_evidence",
    "maintenance_variation_asked": "bridge_or_evidence",
    "money_fact_child_or_parallel": "derived_dead_key",
    "no_dispute_empty": "bridge_or_evidence",
    "post_decree_lump_sum_enforcement": "bridge_or_evidence",
    "procedure_how_to_asked": "bridge_or_evidence",
    "pwdva_monetary_basis_blocked": "evidence_runtime",
    "residence_negated": "bridge_or_evidence",
    "stay_in_house_under_eviction_pressure": "derived_dead_key",
    "stridhan_abandoned_or_undisputed": "derived_dead_key",
    "stridhan_held_by_inlaws_refused": "derived_dead_key",
    "stridhan_held_or_disposed": "normaliser_derived",
    "stridhan_negated": "bridge_or_evidence",
    "stridhan_safe_in_own_possession": "derived_dead_key",
    "urgent_safety_risk": "derived_dead_key",
    "violence_negated": "bridge_or_evidence",
    "domestic_violence_prima_facie": "derived_dead_key",
    "existing_orders": "derived_dead_key",
    "void_voidable_ground": "bridge_or_evidence",
    "filing_date": "evidence_runtime",
    "alleged_conduct_date": "evidence_runtime",
    "new_route_period_start": "evidence_runtime",
    "new_route_period_end": "evidence_runtime",
    "proceeding_pending": "legacy_stage2_input",
    "marriage_registered_under_sma": "typed_stage2_input",
    "marriage_less_than_one_year": "typed_stage2_input",
    "court_leave_exceptional_hardship": "typed_stage2_input",
    "living_separately_one_year_or_more": "typed_stage2_input",
    "unable_to_live_together": "typed_stage2_input",
    "mutual_agreement_to_dissolve": "typed_stage2_input",
    "guardianship_asked": "typed_stage2_input",
    "guardianship_subject": "typed_stage2_input",
    "welfare_assessment": "typed_stage2_input",
    "pwdva_application_pending": "typed_stage2_input",
}


def resolve_fact_producer(fact_key: str) -> str:
    """Return the canonical producer label for a Stage 2 input fact key."""
    if fact_key in ENUMS:
        return "classifier_enum_or_evidence"
    if fact_key in FACTS:
        return "classifier_fact_or_evidence"
    return DERIVED_FACT_PRODUCERS.get(fact_key, "unknown")


@dataclass(frozen=True)
class RuleDefinition:
    """Declarative metadata describing one executable Stage 2 routing rule."""

    rule_id: str
    slice: str
    issue: str | None
    section_ids: tuple[str, ...]
    input_facts: tuple[str, ...]
    condition: str
    outcomes: tuple[str, ...]
    reason_codes: tuple[str, ...]
    source_refs: tuple[str, ...]

    def fact_producers(self) -> dict[str, str]:
        return {k: resolve_fact_producer(k) for k in self.input_facts}

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "slice": self.slice,
            "issue": self.issue,
            "section_ids": list(self.section_ids),
            "input_facts": self.fact_producers(),
            "condition": self.condition,
            "outcomes": list(self.outcomes),
            "reason_codes": list(self.reason_codes),
            "source_refs": list(self.source_refs),
        }


STAGE2_RULES: tuple[RuleDefinition, ...] = (
    RuleDefinition(
        rule_id="oos_in_scope_denied",
        slice="oos",
        issue=None,
        section_ids=(),
        input_facts=("in_scope", "urgent_safety_risk", "violence", "child_safety_risk"),
        condition="in_scope is denied -> suppress legal sections and preserve independent safety escalation if present.",
        outcomes=("escalate", "inapplicable"),
        reason_codes=("out_of_scope",),
        source_refs=(),
    ),
    RuleDefinition(
        rule_id="maint_hma25_decree_or_lump_sum",
        slice="maintenance",
        issue="maintenance",
        section_ids=("hma-25",),
        input_facts=("decree", "lump_sum_settlement", "divorce_asked", "proceeding_pending_hma", "being_filed"),
        condition="HMA s.25 requires lump_sum_settlement supported alongside decree or active HMA divorce/proceeding (v4.4 gate).",
        outcomes=("eligible", "conditional", "inapplicable"),
        reason_codes=("decree_or_lump_sum_settlement", "v44_hma25_no_lump_sum_settlement", "lump_sum_without_decree_or_hma_proceeding"),
        source_refs=("hma-25", "hma-19"),
    ),
    RuleDefinition(
        rule_id="maint_bnss144_post_decree",
        slice="maintenance",
        issue="maintenance",
        section_ids=("bnss-144",),
        input_facts=("decree", "money_fact", "claimant_sex", "minor_child", "child_maintenance_only"),
        condition="Post-decree ongoing maintenance (decree without lump sum) routes to BNSS s.144 when eligible.",
        outcomes=("eligible",),
        reason_codes=("post_decree_ongoing_maintenance",),
        source_refs=("bnss-144", "bnss-145"),
    ),
    RuleDefinition(
        rule_id="maint_parent_mwpsc",
        slice="maintenance",
        issue="maintenance",
        section_ids=("bnss-144", "pwdva-20"),
        input_facts=("claimant_role", "money_fact", "lump_sum_settlement"),
        condition="Dependent parent maintenance routes to BNSS s.144; PWDVA s.20 is marked inapplicable for parent claimants.",
        outcomes=("eligible", "inapplicable"),
        reason_codes=("dependent_parent_bnss144", "parent_routed_bnss144_only"),
        source_refs=("bnss-144", "pwdva-20"),
    ),
    RuleDefinition(
        rule_id="maint_male_spouse",
        slice="maintenance",
        issue="maintenance",
        section_ids=("hma-24", "bnss-144", "pwdva-20"),
        input_facts=("claimant_sex", "child_maintenance_only", "minor_child", "proceeding_pending_hma", "being_filed", "interim_asked"),
        condition="Male spouse cannot claim self-maintenance under BNSS s.144/PWDVA s.20 (gets HMA s.24 if HMA active), but can seek child-only BNSS s.144 for a minor child.",
        outcomes=("eligible", "inapplicable"),
        reason_codes=(
            "male_spouse_pending_hma_interim",
            "husband_self_claim_excluded_bnss144",
            "father_child_only_bnss144",
            "pending_hma_interim",
            "pwdva_s2a_woman_only",
        ),
        source_refs=("hma-24", "bnss-144", "pwdva-20"),
    ),
    RuleDefinition(
        rule_id="maint_existing_order",
        slice="maintenance",
        issue="maintenance",
        section_ids=("hma-24", "bnss-144"),
        input_facts=("existing_order_enforcement", "proceeding_pending_hma", "money_fact_child_or_parallel", "interim_unpaid_with_joint_or_parallel"),
        condition="Existing order enforcement routes to HMA s.24 duration or BNSS s.144 magistrate enforcement/variation.",
        outcomes=("eligible",),
        reason_codes=("existing_hma24_order_duration", "parallel_bnss144_support", "existing_magistrate_order_enforcement_or_vary"),
        source_refs=("hma-24", "bnss-144", "bnss-147"),
    ),
    RuleDefinition(
        rule_id="maint_subsistence_and_pending_hma",
        slice="maintenance",
        issue="maintenance",
        section_ids=("bnss-144", "hma-24"),
        input_facts=("money_fact", "child_maintenance_only", "minor_child", "proceeding_pending_hma", "being_filed", "interim_asked", "interim_only_asked"),
        condition="Subsistence maintenance selects BNSS s.144 independently (unless adult child-only or interim-only); pending/being-filed HMA independently adds HMA s.24.",
        outcomes=("eligible", "inapplicable"),
        reason_codes=("adult_able_child_ineligible", "pending_hma_interim", "subsistence_maintenance_bnss144"),
        source_refs=("bnss-144", "hma-24", "bnss-145"),
    ),
    RuleDefinition(
        rule_id="maint_pwdva20_monetary",
        slice="maintenance",
        issue="maintenance",
        section_ids=("pwdva-20",),
        input_facts=(
            "money_fact",
            "child_maintenance_only",
            "claimant_sex",
            "claimant_role",
            "domestic_relationship",
            "violence",
            "dv_injury_comp_asked",
            "child_safety_risk",
            "urgent_safety_risk",
            "pwdva_monetary_basis_blocked",
        ),
        condition="PWDVA s.20 monetary relief requires woman aggrieved person in domestic relationship PLUS observable DV/s.12 signal (not suppressed by broad denial).",
        outcomes=("eligible", "conditional", "inapplicable"),
        reason_codes=("pwdva_s20_monetary_relief", "pwdva_s20_gated_no_dv_or_s12_signal", "pwdva_monetary_basis_needs_review"),
        source_refs=("pwdva-20", "pwdva-12", "pwdva-3", "pwdva-27"),
    ),
    RuleDefinition(
        rule_id="maint_v72_double_recovery_and_dates",
        slice="maintenance",
        issue="maintenance",
        section_ids=("bnss-144", "bns-316"),
        input_facts=(
            "existing_orders",
            "filing_date",
            "alleged_conduct_date",
            "new_route_period_start",
            "new_route_period_end",
            "pending_at_commencement",
            "legacy_order_procedure_verified",
            "dates_conflicting",
            "reconciled_dates",
            "new_route_same_claimant",
        ),
        condition="Applies v7.2 double-recovery guard and BNSS s.531 / BNS s.358 1-July-2024 transitional savings checks.",
        outcomes=("conditional", "needs_fact", "inapplicable"),
        reason_codes=(
            "double_recovery_same_order",
            "double_recovery_disclosure_required",
            "double_recovery_guard_claimant_unknown",
            "existing_order_disclosure_required",
            "overlapping_maintenance_period_disclose_for_adjustment",
            "senior_citizens_election_mwpsc12",
            "mwpsc_election_required",
            "proceeding_saved_bnss531_crpc_continues",
            "contradictory_paperwork_dates",
            "legacy_order_procedure_unverified",
            "offence_saved_bns358_ipc_continues",
        ),
        source_refs=("bnss-144", "bnss-531", "bns-316", "bns-358", "mwpsc-12"),
    ),
    RuleDefinition(
        rule_id="maint_v41_post_order_subroutes",
        slice="maintenance",
        issue="maintenance",
        section_ids=("bnss-144-3", "bnss-146"),
        input_facts=("arrears_recovery_asked", "maintenance_variation_asked", "existing_orders", "issuing_statute", "existing_order_statute_bnss144", "legacy_order_procedure_verified"),
        condition="Arrears recovery (BNSS s.144(3)) and variation (BNSS s.146) remain conditional pending BNSS issuing-order verification.",
        outcomes=("conditional", "needs_fact", "inapplicable"),
        reason_codes=(
            "arrears_recovery_asked_post_order",
            "maintenance_variation_asked_post_order",
            "existing_order_classification",
            "existing_order_bnss144_post_order_routes_available",
            "legacy_crpc125_order_bnss531_savings",
            "legacy_crpc125_order_procedure_unverified",
            "existing_order_other_statute_bnss_post_order_not_attached",
            "existing_order_issuing_statute_unknown",
        ),
        source_refs=("bnss-144-3", "bnss-146", "bnss-147", "bnss-531"),
    ),
    RuleDefinition(
        rule_id="matrimonial_judicial_separation_v72",
        slice="matrimonial",
        issue="judicial_separation",
        section_ids=("hma-10", "sma-23"),
        input_facts=("judicial_separation_requested", "judicial_separation_only", "judicial_separation_act", "governing_act", "governing_act_confirmed", "divorce_asked"),
        condition="Judicial separation routes via Lane 01 Act-confirmed disposition (HMA s.10 / SMA s.23) or v4.4 D2 fallback when divorce_asked is denied.",
        outcomes=("eligible", "conditional", "needs_fact", "inapplicable"),
        reason_codes=("judicial_separation", "v44_judicial_separation_only_no_divorce_asked"),
        source_refs=("hma-10", "sma-23", "hma-19", "sma-31"),
    ),
    RuleDefinition(
        rule_id="matrimonial_divorce_hma",
        slice="matrimonial",
        issue="divorce",
        section_ids=("hma-13", "hma-13b"),
        input_facts=("divorce_asked", "mutual_consent", "judicial_separation_only"),
        condition="Express non-JS divorce asks route to HMA s.13B when mutual_consent holds else HMA s.13.",
        outcomes=("eligible", "conditional", "inapplicable"),
        reason_codes=("mutual_consent_divorce", "superseded_by_mutual_consent_13b", "contested_divorce_asked", "no_mutual_consent", "divorce_not_expressly_asked"),
        source_refs=("hma-13", "hma-13b", "hma-19"),
    ),
    RuleDefinition(
        rule_id="matrimonial_restitution_hma9",
        slice="matrimonial",
        issue="restitution",
        section_ids=("hma-9",),
        input_facts=("restitution_asked", "divorce_asked", "judicial_separation_only", "judicial_separation_act"),
        condition="Conjugal cohabitation request without competing divorce/JS routes to HMA s.9.",
        outcomes=("eligible",),
        reason_codes=("restitution_of_conjugal_rights",),
        source_refs=("hma-9", "hma-19"),
    ),
    RuleDefinition(
        rule_id="custody_proceeding_choice",
        slice="custody",
        issue="custody",
        section_ids=("hma-26", "gwa-1890"),
        input_facts=("custody_claim", "proceeding_pending_hma", "being_filed"),
        condition="Custody request selects HMA s.26 when HMA proceeding is pending/being filed, else standalone GWA 1890.",
        outcomes=("eligible", "conditional", "inapplicable"),
        reason_codes=("custody_inside_hma_proceeding", "superseded_by_hma26_pending", "standalone_guardianship_custody", "no_pending_or_being_filed_hma"),
        source_refs=("hma-26", "gwa-1890", "gwa-7", "gwa-9"),
    ),
    RuleDefinition(
        rule_id="custody_companions_hmga_welfare",
        slice="custody",
        issue="custody",
        section_ids=("hmga-1956-s6", "welfare-principle"),
        input_facts=("custody_claim", "claimant_role", "governing_act", "marriage_solemnized_under_hma", "marriage_solemnized_under_sma"),
        condition="Custody companions attach welfare-principle unconditionally and HMGA s.6 unless third-party claimant or non-Hindu governing regime.",
        outcomes=("eligible", "inapplicable"),
        reason_codes=("v3_bundled_custody_companion", "v43_third_party_claimant_no_natural_guardian", "hmga_gate_inapplicable"),
        source_refs=("hmga-1956-s6", "hmga-1956-s13", "gwa-17"),
    ),
    RuleDefinition(
        rule_id="stridhan_bns316_entrustment",
        slice="stridhan",
        issue="stridhan",
        section_ids=("bns-316",),
        input_facts=("stridhan_claim", "stridhan_held_or_disposed", "demand_made", "domestic_relationship", "claimant_sex"),
        condition="Stridhan recovery under BNS s.316 requires female claimant in domestic relationship with held/disposed stridhan and demand_made not denied.",
        outcomes=("eligible", "inapplicable"),
        reason_codes=(
            "v44_bns316_no_demand_made",
            "stridhan_withheld_or_disposed_criminal_trust",
            "male_claimant_no_stridhan_bns316",
            "stridhan_safe_or_no_domestic_entrustment",
        ),
        source_refs=("bns-316", "bns-358", "bnss-173"),
    ),
    RuleDefinition(
        rule_id="joint_property_hma27",
        slice="joint_property",
        issue="joint_property",
        section_ids=("hma-27",),
        input_facts=("joint_property_claim", "proceeding_pending_hma", "being_filed"),
        condition="Joint matrimonial property settlement under HMA s.27 is eligible only inside an active/being-filed HMA proceeding.",
        outcomes=("eligible", "conditional"),
        reason_codes=("d2_joint_property_in_hma_proceeding", "d2_no_hma_pending_or_being_filed"),
        source_refs=("hma-27", "hma-19"),
    ),
    RuleDefinition(
        rule_id="pwdva_17_shared_household",
        slice="pwdva",
        issue="residence",
        section_ids=("pwdva-17",),
        input_facts=("residence_claim", "coercive_eviction_or_lockout", "claimant_sex", "domestic_relationship"),
        condition="PWDVA s.17 shared-household right fires independently on residence_claim or coercive lockout for eligible woman claimant.",
        outcomes=("eligible", "conditional", "needs_fact", "inapplicable"),
        reason_codes=("shared_household_right_pwdva17", "domestic_relationship_unknown", "pwdva_s2a_eligibility_failed", "former_shared_household_needs_legal_review"),
        source_refs=("pwdva-17", "pwdva-12", "pwdva-27"),
    ),
    RuleDefinition(
        rule_id="pwdva_19_residence_order",
        slice="pwdva",
        issue="residence",
        section_ids=("pwdva-19",),
        input_facts=("residence_claim", "claimant_sex", "domestic_relationship"),
        condition="PWDVA s.19 residence order fires on supported residence_claim for eligible woman claimant.",
        outcomes=("eligible", "conditional", "needs_fact", "inapplicable"),
        reason_codes=("residence_order_pwdva19", "domestic_relationship_unknown", "pwdva_s2a_eligibility_failed", "former_shared_household_needs_legal_review"),
        source_refs=("pwdva-19", "pwdva-12", "pwdva-27"),
    ),
    RuleDefinition(
        rule_id="pwdva_18_protection_order",
        slice="pwdva",
        issue="violence",
        section_ids=("pwdva-18",),
        input_facts=(
            "protection_asked",
            "violence",
            "coercive_eviction_or_lockout",
            "stay_in_house_under_eviction_pressure",
            "explicit_residence_order_only",
            "harm_physical",
            "harm_sexual",
            "harm_verbal_emotional",
            "harm_economic",
            "domestic_violence_prima_facie",
            "urgent_safety_risk",
            "claimant_sex",
            "domestic_relationship",
        ),
        condition="PWDVA s.18 protection order honors explicit protection_asked + harm/violence, while respecting explicit denial or non-violent residence-only asks.",
        outcomes=("eligible", "needs_fact", "inapplicable"),
        reason_codes=(
            "protection_order_independent_pwdva18",
            "pwdva_18_explicitly_denied",
            "pwdva_18_gated_no_protection_ask",
            "harm_denied_no_current_risk",
            "domestic_relationship_unknown",
            "pwdva_s2a_eligibility_failed",
        ),
        source_refs=("pwdva-18", "pwdva-3", "pwdva-12", "pwdva-27"),
    ),
    RuleDefinition(
        rule_id="pwdva_22_compensation",
        slice="pwdva",
        issue="dv_compensation",
        section_ids=("pwdva-22",),
        input_facts=("violence", "dv_injury_comp_asked", "claimant_sex", "domestic_relationship"),
        condition="PWDVA s.22 compensation fires when both violence and explicit dv_injury_comp_asked hold for eligible woman claimant.",
        outcomes=("eligible", "needs_fact", "inapplicable"),
        reason_codes=("dv_injury_compensation_pwdva22", "domestic_relationship_unknown", "pwdva_s2a_eligibility_failed"),
        source_refs=("pwdva-22", "pwdva-12", "pwdva-27"),
    ),
    RuleDefinition(
        rule_id="birth_registration_rbd1969",
        slice="birth_registration",
        issue="birth_certificate",
        section_ids=("births-deaths-act-1969",),
        input_facts=("birth_cert_asked",),
        condition="Active birth registration / correction request routes to Births and Deaths Registration Act 1969.",
        outcomes=("eligible",),
        reason_codes=("birth_registration_act_1969",),
        source_refs=("births-deaths-act-1969", "rbd-1969-s13", "rbd-1969-s15"),
    ),
    RuleDefinition(
        rule_id="v72_sma28_mutual_consent",
        slice="matrimonial",
        issue="divorce",
        section_ids=("sma-28",),
        input_facts=(
            "governing_act", "marriage_solemnized_under_sma", "marriage_registered_under_sma",
            "marriage_solemnized_under_hma", "divorce_asked", "mutual_consent", "negated_issues",
            "marriage_less_than_one_year", "court_leave_exceptional_hardship",
            "living_separately_one_year_or_more", "unable_to_live_together",
            "mutual_agreement_to_dissolve",
        ),
        condition="Evaluate mutual-consent divorce under the Special Marriage Act when its governing Act and joint petition prerequisites are supported.",
        outcomes=("eligible", "conditional", "needs_fact", "inapplicable"),
        reason_codes=(
            "mutual_consent_conditions_proved", "mutual_consent_conditions_unproved",
            "s29_one_year_bar_no_leave", "s29_one_year_bar_leave_unknown",
            "governing_act_conflict", "governing_act_unknown", "regime_not_sma",
            "mutual_consent_divorce_not_asked", "divorce_negated", "conflicting_relief_requests",
        ),
        source_refs=("sma-28", "sma-31"),
    ),
    RuleDefinition(
        rule_id="v72_gwa_guardianship",
        slice="custody",
        issue="custody",
        section_ids=("gwa-7", "gwa-17"),
        input_facts=("minor_child", "guardianship_asked", "custody_claim", "guardianship_subject", "welfare_assessment"),
        condition="Evaluate appointment of a guardian and the accompanying welfare assessment when custody or guardianship of a minor is requested.",
        outcomes=("eligible", "conditional", "needs_fact", "inapplicable"),
        reason_codes=(
            "gwa_s7_no_minor", "gwa_s7_guardianship_not_asked", "gwa_s7_ask_unknown",
            "gwa_s7_subject_unknown", "gwa_s7_welfare_not_assessed", "gwa_s7_guardian_of_person",
            "gwa_s7_guardian_of_property", "gwa_s7_guardian_of_person_and_property",
            "gwa_s17_no_minor", "gwa_s17_no_guardianship_ask", "gwa_s17_welfare_paramount",
            "gwa_s17_welfare_not_assessed",
        ),
        source_refs=("gwa-7", "gwa-17"),
    ),
    RuleDefinition(
        rule_id="v72_pwdva21_temporary_custody",
        slice="custody",
        issue="custody",
        section_ids=("pwdva-21",),
        input_facts=(
            "claimant_sex", "domestic_relationship", "minor_child", "custody_claim",
            "temporary_custody_asked", "pwdva_application_pending", "proceeding_pending",
        ),
        condition="Evaluate temporary custody of a minor for an eligible claimant in a pending domestic violence application.",
        outcomes=("eligible", "conditional", "inapplicable"),
        reason_codes=(
            "pwdva_s2a_eligibility_failed", "pwdva_s21_no_minor", "pwdva_s21_custody_not_asked",
            "pwdva_s21_temporary_custody_pending_application", "pwdva_s21_no_pending_application",
        ),
        source_refs=("pwdva-12", "pwdva-21"),
    ),
    RuleDefinition(
        rule_id="v72_routes_extension",
        slice="v72_routes",
        issue=None,
        section_ids=(
            "pwdva-12", "pwdva-23", "pwdva-26", "pwdva-27", "bnss-147",
            "hma-11", "hma-12", "hma-13a",
            "sma-22", "sma-24", "sma-25", "sma-27", "sma-27a", "sma-36", "sma-37", "sma-38",
            "gwa-9", "gwa-12", "hmga-1956-s13",
            "hama-18", "hama-19", "hama-20", "hama-21", "hama-22",
            "mwpsc-4", "mwpsc-5", "mwpsc-9", "mwpsc-12",
            "dmma-1939-s2", "mwprda-1986-s3", "mwprda-1986-s4", "mwpma-2019-s3",
            "divorce-act-1869-s10", "divorce-act-1869-s22",
            "pmda-1936-s32", "pmda-1936-s34", "fma-1969-s18",
            "jj-adoption-s61", "pcma-2006-s3", "pcma-2006-s12",
            "rbd-1969-s13", "rbd-1969-s15",
        ),
        input_facts=(
            "governing_act",
            "governing_act_confirmed",
            "marriage_solemnized_under_hma",
            "marriage_solemnized_under_sma",
            "marriage_void_asked",
            "annulment_fraud_asked",
            "void_voidable_ground",
            "lived_apart_duration",
            "minor_child_under_five",
            "child_age_band",
            "temporary_custody_asked",
            "pending_dv_proceeding",
            "maintenance_asked",
            "injury_medical_cost",
            "adoption_asked",
            "child_marriage_relief_asked",
            "birth_registration_asked",
            "succession_share",
            "succession_will_validity",
            "forum_aggrieved_resides",
            "forum_respondent_resides",
            "forum_cause_arose",
            "forum_place_marriage",
            "forum_place_last_resided",
            "forum_place_residence",
            "family_court_established",
        ),
        condition="Extended v7.2 statutory & personal-law handoff routes evaluated under strict prose-gate protection.",
        outcomes=("eligible", "conditional", "needs_fact", "inapplicable"),
        reason_codes=("v44_pwdva23_suppressed_no_corpus_expectation", "alternate_relief_turns_on_court_discretion"),
        source_refs=("fca-7",),
    ),
)

RULES_BY_ID: dict[str, RuleDefinition] = {rule.rule_id: rule for rule in STAGE2_RULES}

_REASON_TO_RULE: dict[tuple[str | None, str], str] = {}
for _rule in STAGE2_RULES:
    for _rc in _rule.reason_codes:
        if _rule.section_ids:
            for _sec in _rule.section_ids:
                _REASON_TO_RULE.setdefault((_sec, _rc), _rule.rule_id)
        else:
            _REASON_TO_RULE.setdefault((None, _rc), _rule.rule_id)


def resolve_rule_id(section_id: str | None, reason_code: str) -> str:
    """Resolve the declarative rule ID governing a (section_id, reason_code) event."""
    if (section_id, reason_code) in _REASON_TO_RULE:
        return _REASON_TO_RULE[(section_id, reason_code)]
    for rule in STAGE2_RULES:
        if section_id and section_id in rule.section_ids:
            return rule.rule_id
    return "v72_routes_extension"


def _serialize_matched_facts(
    facts: dict[str, Any],
    keys: tuple[str, ...],
) -> dict[str, Any]:
    matched: dict[str, Any] = {}
    for key in keys:
        if key not in facts:
            continue
        raw = facts[key]
        if isinstance(raw, FactEvidence):
            entry: dict[str, Any] = {
                "status": raw.status,
                "value": sorted(raw.value) if isinstance(raw.value, set) else raw.value,
                "source": raw.source,
                "producer": resolve_fact_producer(key),
            }
            if raw.span is not None:
                entry["span"] = raw.span.to_dict()
            matched[key] = entry
        elif isinstance(raw, dict) and "status" in raw:
            entry = {
                "status": raw.get("status"),
                "value": raw.get("value"),
                "source": raw.get("source", "dict"),
                "producer": resolve_fact_producer(key),
            }
            if raw.get("span") is not None:
                entry["span"] = raw["span"]
            matched[key] = entry
        else:
            val = sorted(raw) if isinstance(raw, set) else raw
            matched[key] = {
                "status": "supported" if val is True else ("denied" if val is False else "value"),
                "value": val,
                "source": "plain",
                "producer": resolve_fact_producer(key),
            }
    return matched


def build_rule_trace_entry(
    section_id: str | None,
    status: str,
    reason_code: str,
    facts: dict[str, Any],
    *,
    rule_id: str | None = None,
    missing_facts: list[str] | None = None,
) -> dict[str, Any]:
    """Build a structured runtime rule-trace entry backed by STAGE2_RULES."""
    resolved_id = rule_id or resolve_rule_id(section_id, reason_code)
    rule = RULES_BY_ID[resolved_id]
    return {
        "rule_id": resolved_id,
        "slice": rule.slice,
        "issue": rule.issue,
        "section_id": section_id,
        "status": status,
        "reason_code": reason_code,
        "missing_facts": list(missing_facts or []),
        "matched_facts": _serialize_matched_facts(facts, rule.input_facts),
        "source_refs": list(rule.source_refs),
    }


def validate_registry_metadata() -> list[str]:
    """Check registry definitions for duplicate IDs, unknown facts/issues, or empty fields."""
    errors: list[str] = []
    seen_ids: set[str] = set()
    valid_issues = set(ISSUES)
    for rule in STAGE2_RULES:
        if rule.rule_id in seen_ids:
            errors.append(f"duplicate rule_id: {rule.rule_id}")
        seen_ids.add(rule.rule_id)
        if rule.issue is not None and rule.issue not in valid_issues:
            errors.append(f"rule {rule.rule_id} references unknown issue: {rule.issue}")
        for fk in rule.input_facts:
            if resolve_fact_producer(fk) == "unknown":
                errors.append(f"rule {rule.rule_id} references unknown fact: {fk}")
        if not rule.condition.strip():
            errors.append(f"rule {rule.rule_id} has empty condition")
        if not rule.outcomes:
            errors.append(f"rule {rule.rule_id} has empty outcomes")
    return errors

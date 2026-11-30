"""Unified v7.1 data contracts for the LAYA multi-turn runtime (10x plan §2.2).

This module is the single source of truth for provenance, turn records and
session state. It re-exports the v7 evidence types (FactEvidence,
IssueEvidence, TextSpan, RemedyDisposition) from ``laya_v7_schema`` so the
unified runtime and the legacy runtimes share one type identity — no parallel
``FactEvidence`` copy is introduced here.

Provenance precedence (lowest number wins; ties break by newer turn):
    1 user_confirmation        explicit answer to a clarification / --confirm
    2 user_text_verified_span  literal current/recent user span (non-hypothetical)
    3 translated_verified_span span grounded after permissive translation
    4 model_calibrated_high    P >= tau_high(key)
    5 model_uncertain          tau_low <= P < tau_high -> asks clarification
    6 default                  unresolved / unknown
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

# Re-export / compat: one shared identity with src/laya_v7_schema.py.
from .laya_v7_schema import (  # noqa: F401  (re-exported for runtime consumers)
    DISPOSITION_STATUSES,
    ESCALATION_KINDS,
    FACT_STATUSES,
    ISSUE_INTENTS,
    FactEvidence,
    FactStatus,
    IssueEvidence,
    IssueIntent,
    RemedyDisposition,
    TextSpan,
    fact_value,
    is_denied,
    proved_true,
)

ProvenanceSource = Literal[
    "user_confirmation",           # Precedence 1: explicit answer to clarification or --confirm
    "user_text_verified_span",     # Precedence 2: literal current/recent user span (non-hypothetical)
    "translated_verified_span",    # Precedence 3: span grounded after permissive translation
    "model_calibrated_high",       # Precedence 4: P >= tau_high(key)
    "model_uncertain",             # Precedence 5: tau_low <= P < tau_high -> asks clarification
    "default",                     # Precedence 6: unresolved / unknown
]

PROVENANCE_SOURCES: tuple[str, ...] = (
    "user_confirmation",
    "user_text_verified_span",
    "translated_verified_span",
    "model_calibrated_high",
    "model_uncertain",
    "default",
)

#: Lower number = stronger provenance. Ties are broken by recency (newer turn wins).
PROVENANCE_PRECEDENCE: dict[str, int] = {
    "user_confirmation": 1,
    "user_text_verified_span": 2,
    "translated_verified_span": 3,
    "model_calibrated_high": 4,
    "model_uncertain": 5,
    "default": 6,
}

#: Legacy / free-form source strings mapped onto the v7.1 provenance lattice.
#: Anything unrecognised falls back to "model_uncertain" (never silently
#: promoted to a verified span).
LEGACY_SOURCE_MAP: dict[str, ProvenanceSource] = {
    "user_confirmation": "user_confirmation",
    "user_text": "user_text_verified_span",
    "user_text_verified_span": "user_text_verified_span",
    "translated": "translated_verified_span",
    "translated_text": "translated_verified_span",
    "translated_verified_span": "translated_verified_span",
    "model": "model_calibrated_high",
    "model_calibrated_high": "model_calibrated_high",
    "model_suggestion": "model_uncertain",
    "model_uncertain": "model_uncertain",
    "default": "default",
    "unresolved": "default",
}


def provenance_rank(source: str | None) -> int:
    """Precedence rank for a provenance source string (1 strongest, 6 weakest)."""
    if source is None:
        return PROVENANCE_PRECEDENCE["default"]
    mapped = LEGACY_SOURCE_MAP.get(str(source), None)
    if mapped is not None:
        return PROVENANCE_PRECEDENCE[mapped]
    # Unknown source strings are treated as uncertain model output, never as
    # verified user text.
    return PROVENANCE_PRECEDENCE["model_uncertain"]


def canonical_provenance(source: str | None) -> ProvenanceSource:
    """Normalise any legacy source string onto the 6-level lattice."""
    if source is None:
        return "default"
    return LEGACY_SOURCE_MAP.get(str(source), "model_uncertain")


@dataclass
class TurnRecord:
    turn_id: int
    raw_text: str
    lang: str
    script: str
    extracted_facts: dict[str, FactEvidence] = field(default_factory=dict)
    extracted_issues: dict[str, IssueEvidence] = field(default_factory=dict)
    confirmations: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "turn_id": self.turn_id,
            "raw_text": self.raw_text,
            "lang": self.lang,
            "script": self.script,
            "extracted_facts": {k: v.to_dict() for k, v in self.extracted_facts.items()},
            "extracted_issues": {k: v.to_dict() for k, v in self.extracted_issues.items()},
            "confirmations": dict(self.confirmations),
        }


@dataclass
class SessionState:
    session_id: str
    turns: list[TurnRecord] = field(default_factory=list)
    fact_history: dict[str, list[FactEvidence]] = field(default_factory=dict)
    active_facts: dict[str, FactEvidence] = field(default_factory=dict)
    active_issues: dict[str, IssueEvidence] = field(default_factory=dict)
    override_log: list[dict[str, Any]] = field(default_factory=list)
    pending_clarifications: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "turns": [t.to_dict() for t in self.turns],
            "fact_history": {k: [e.to_dict() for e in v] for k, v in self.fact_history.items()},
            "active_facts": {k: v.to_dict() for k, v in self.active_facts.items()},
            "active_issues": {k: v.to_dict() for k, v in self.active_issues.items()},
            "override_log": [dict(e) for e in self.override_log],
            "pending_clarifications": [dict(q) for q in self.pending_clarifications],
        }


def new_session(session_id: str) -> SessionState:
    """Create an empty session. Session ids are caller-supplied (UUID or test id)."""
    return SessionState(session_id=session_id)


#: Fact keys the v7.1 runtime recognises for generic bi-directional override.
#: Kept deliberately broad: every key Stage 0/1 can emit plus the procedural
#: keys Stage 2 gates on. Unknown confirmation keys are still accepted by
#: resolve_turn_state (stored as facts) but are not mapped to an issue.
#: Graph 10x Lane 01 extends this set with every key in
#: docs/graph10x_fact_key_registry.json; the registry (not this tuple) is
#: the contract for meaning / fires_when / statutory basis / verification.
KNOWN_FACT_KEYS: tuple[str, ...] = (
    "divorce_asked",
    "mutual_consent",
    "judicial_separation_only",
    "restitution_asked",
    "money_fact",
    "custody_claim",
    "residence_claim",
    "violence",
    "stridhan_claim",
    "stridhan_held_or_disposed",
    "stridhan_sold_or_mortgaged",
    "stridhan_held_by_inlaws_refused",
    "stridhan_safe_in_own_possession",
    "joint_property_claim",
    "proceeding_pending_hma",
    "being_filed",
    "decree",
    "demand_made",
    "first_demand_never_made",
    "bnss_order",
    "pre_bnss_order",
    "existing_order_enforcement",
    "lump_sum_settlement",
    "interim_asked",
    "interim_only_asked",
    "child_fact",
    "minor_child",
    "child_maintenance_only",
    "child_safety_risk",
    "urgent_safety_risk",
    "coercive_eviction_or_lockout",
    "explicit_residence_order_only",
    "dv_injury_comp_asked",
    "birth_cert_asked",
    "domestic_relationship",
    "in_scope",
    "no_dispute_empty",
    "claimant_sex",
    "claimant_role",
    "hypothetical_or_joint_prop_fact_only",
    # --- Graph 10x Lane 01 (2026-11-28) -------------------------------------
    # Every key in docs/graph10x_fact_key_registry.json, registered here so
    # Stage 1 / the runtime recognise them instead of silently dropping them.
    # Verified vs unverified status lives in the registry, not here.
    # PWDVA / harm (safety lane):
    "harm_physical",
    "harm_sexual",
    "harm_verbal_emotional",
    "harm_economic",
    "domestic_relationship_former",
    "aggrieved_person_identified",
    "shared_household_current",
    "shared_household_former",
    "domestic_violence_prima_facie",
    "threat_of_harm",
    "third_party_report",
    "temporary_custody_asked",
    "pwdva_application_pending",
    "ex_parte_posture",
    "dv_injury",
        "monetary_loss_linked",
    "pwdva_monetary_basis_blocked",
            "forum_aggrieved_resides",
    "forum_respondent_resides",
    "forum_cause_arose",
    "proceeding_pending_other",
    # Governing Act / regime (governing lane):
    "governing_act",
    "governing_act_confirmed",
    "governing_act_conflict",
    "governing_regime",
    "judicial_separation_act",
    "judicial_separation_requested",
    "alternate_relief_requested",
    "separation_grounds_stated",
    "family_court_established",
    "location_checked",
    "location_sufficient",
    "forum_place_last_resided",
    "forum_place_marriage",
    "forum_place_residence",
    "marriage_record_act",
    "marriage_record_present",
    "dates_conflicting",
    "proceeding_pending",
    # HMA / SMA grounds, conditions, forum (sma-hma lane):
    "maintenance_asked",
        "spouse_living_at_marriage",
    "unsoundness_incapacity_at_marriage",
    "mental_disorder_at_marriage",
    "mental_disorder_unfit_at_marriage",
    "recurrent_insanity_at_marriage",
    "below_minimum_age_at_marriage",
    "prohibited_relationship",
    "sapinda_relationship",
    "custom_permits_prohibited_relationship",
    "consent_by_coercion_or_fraud",
    "intercourse_after_discovery_with_consent",
    "lived_together_after_knowledge_free_consent",
    "petitioner_knew_pregnancy_at_marriage",
    "pregnant_by_other_at_marriage",
    "impotence_at_marriage",
    "impotence_at_institution",
    "non_consummation_wilful_refusal",
    "ground_not_heard_alive_seven_years",
    "respondent_not_heard_seven_years",
    "marriage_less_than_one_year",
    "court_leave_exceptional_hardship",
    "rcr_decree_non_compliance",
    "reasonable_excuse_for_withdrawal",
    "withdrawn_without_reasonable_excuse",
    "marriage_solemnized_under_hma",
    "marriage_solemnized_under_sma",
    "marriage_registered_under_sma",
    "marriage_registered_chapter_iii",
    "wife_no_independent_income",
    "sma_decree_passed",
    "sma_decree_being_passed",
    "sma_proceeding_pending",
    "wife_petitioner_resides_in_district",
    "petitioner_resides_in_district",
    "respondent_resides_in_district",
    "parties_last_resided_together_in_district",
    "marriage_solemnized_in_district",
    "wife_domiciled_three_years_resident",
    "husband_not_resident_in_india",
    "respondent_outside_india",
    "voidable_time_limit_expired",
    # GWA / HMGA (children lane):
    "guardianship_asked",
    "guardianship_subject",
    "minor_ordinary_residence_known",
    "gwa_application_pending",
    "interim_protection_needed",
    "welfare_assessment",
    "hmga_applicable",
    "natural_guardian_claim",
    "child_age_band",
    # HAMA (children lane):
    "hama_applicable",
    "claimant_hindu",
    "wife_maintenance_asked",
    "husband_alive",
    "widowed_daughter_in_law_claim",
    "father_in_law_coparcenary_means",
    "remarried",
    "child_maintenance_asked",
    "aged_parent_maintenance_asked",
    "unmarried_daughter_maintenance_asked",
    "claimant_unable_to_maintain_self",
    "respondent_is_parent",
    "deceased_hindu",
    "hama_dependant_category",
    "estate_inherited_by_heirs",
    "dependant_no_share_in_estate",
    # MWPSC (children lane):
    "mwpsc_claimant_category",
    "respondent_has_sufficient_means",
    "mwpsc_application_asked",
    "mwpsc_application_pending",
    "bnss_144_claim_parallel",
    "mwpsc_election",
    # Regime gaps / adoption / succession / child marriage / RBD (gaps lane):
    "triple_talaq_alleged",
    "relief_sought",
    "state_law_applies",
    "state_law_identified",
    "state_name",
    "state_provision",
    "adoption_path_hint",
    "adopter_hindu",
    "child_hindu",
    "adopter_eligible_hama",
    "child_legally_free",
    "cara_registered",
    "home_study_done",
    "succession_governing_law",
    "will_exists",
    "date_of_death_known",
    "date_of_death",
    "relationship_to_deceased",
    "property_type",
    "party_age_at_marriage",
    "party_sex",
    "marriage_date_known",
    "marriage_date",
    "voidability_limitation_expired",
    "minor_currently_at_risk",
    "coercion_or_trafficking",
    "registration_delay",
    "correction_needed",
    "entry_exists",
    # Dates / existing orders (dates lane):
    "existing_orders",
    "alleged_conduct_date",
    "filing_date",
    "pending_at_commencement",
    "issuing_statute",
    "issuing_forum",
    "paperwork_contradictory",
    "legacy_order_procedure_verified",
    "existing_order_statute_bnss144",
    "existing_order_issuing_statute",
    "existing_order_claimant_match",
    "existing_order_disclosure_adjustment",
    "senior_citizens_election",
    "reconciled_dates",
    "new_route_same_claimant",
    "new_route_period_start",
    "new_route_period_end",
    "new_route_section",
    # Fix Lane 3 (P2, 2026-11-30, 10x gap hunt): keys the P2 producers emit.
    # Appended, never inserted: Lane E's "159 new keys = KNOWN_FACT_KEYS[40:]"
    # analysis depends on the first 40 entries keeping their order.
    # adoption_asked / succession_share / succession_will_validity were
    # PRODUCER_MISSING in the v8 schema registry but absent here entirely.
    "minor_child_under_five",
    "lockout_is_threat_only",
    "protection_asked",
    "pending_dv_proceeding",
    "injury_medical_cost",
    "marriage_void_asked",
    "annulment_fraud_asked",
    "void_voidable_ground",
    "lived_apart_duration",
    "adoption_asked",
    "child_marriage_relief_asked",
    "birth_registration_asked",
    "succession_share",
    "succession_will_validity",
)

#: Fact key -> issue name for the bi-directional override sync in
#: resolve_turn_state. Keys absent here (procedural / gating-only keys such
#: as proceeding_pending_hma, decree, demand_made) update the fact only.
FACT_KEY_TO_ISSUE: dict[str, str] = {
    "divorce_asked": "divorce",
    "restitution_asked": "restitution",
    "money_fact": "maintenance",
    "custody_claim": "custody",
    "residence_claim": "residence",
    "violence": "violence",
    "stridhan_claim": "stridhan",
    "joint_property_claim": "joint_property",
    "dv_injury_comp_asked": "dv_compensation",
    "birth_cert_asked": "birth_certificate",
}

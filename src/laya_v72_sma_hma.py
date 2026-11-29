"""Lane 04 (v7.2): SMA matrimonial relief + HMA nullity predicates.

Scope: roadmap docs/family-law-coverage-roadmap.md section 2, "Matrimonial
relief" — a separately tested SMA path (ss.22-23 restitution / judicial
separation, ss.24-25 nullity, ss.27-28 divorce, s.27A alternate relief,
s.31 forum), SMA ss.36-38 staged separately, and the HMA nullity branches
(ss.11-12). HMA s.13A alternate relief is NOT built here: Lane 01 owns
HMA s.10 / s.13A wiring (see docs/v72_swarm_state/lane-04-sma-hma.md).

Stage 2 contract (C4): every predicate is pure — typed evidence in,
disposition out. Predicates never read raw question strings, item IDs,
dataset names, or ground-truth annotations.

Regime rule (binding): the marriage regime is established ONLY by explicit
typed evidence — ``governing_act`` ("hma" / "sma" / "other" / "unknown"),
``marriage_solemnized_under_sma`` / ``marriage_solemnized_under_hma``, or
``marriage_registered_under_sma``. A ceremony, a name, or a state of
residence NEVER establishes the regime: this module reads no such fact,
and the tests prove that evidence containing only those signals leaves the
regime "unknown" and yields no eligible disposition.

Sources verified in this lane (read from the India Code PDF linked in the
roadmap, crawled copy 2025-07-29): SMA ss.4, 22-29, 31, 34, 36-38,
including s.27A alternate relief, the s.29 one-year restriction on divorce
petitions, the s.31(1)(iiia) wife-petitioner forum, and the s.25 provisos.
HMA ss.11-12 operative text was NOT re-verified in this lane (taken from
the established s.5/s.12 structure); those routes stay "unreviewed — needs
human legal review". No route in this module is release-eligible until a
human legal review signs it off.
"""

from __future__ import annotations

from typing import Any

from .laya_v7_schema import RemedyDisposition, fact_value, is_denied, proved_true

SMA_SOURCE = "https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf"
HMA_SOURCE = "https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf"

SMA_FORUM = "District Court (SMA s.31; Family Court where established, FCA ss.7-8)"
HMA_FORUM = "District Court / Family Court (HMA s.19; FCA ss.7-8)"

# SMA s.27(1) divorce grounds, keyed by clause.
SMA_DIVORCE_GROUNDS = (
    "ground_adultery",  # s.27(1)(a) voluntary sexual intercourse with another
    "ground_desertion_two_years",  # s.27(1)(b) desertion >= 2 years
    "ground_imprisonment_seven_years",  # s.27(1)(c) imprisonment >= 7 years
    "ground_cruelty",  # s.27(1)(d) cruelty
    "ground_unsoundness_incurable",  # s.27(1)(e) incurably of unsound mind / mental disorder
    "ground_venereal_disease",  # s.27(1)(f) venereal disease, communicable form
    "ground_leprosy",  # s.27(1)(g) leprosy not contracted from petitioner
    "ground_not_heard_alive_seven_years",  # s.27(1)(h) not heard of alive >= 7 years
)

# SMA s.27(1A) wife-only additional divorce grounds.
SMA_WIFE_ONLY_DIVORCE_GROUNDS = (
    "ground_wife_husband_sexual_offence",  # s.27(1A)(i) husband guilty of rape/sodomy/bestiality
    "ground_wife_maintenance_order_no_cohabitation",  # s.27(1A)(ii) maintenance decree/order + no cohabitation resumed >= 1 year
)

# SMA s.27(2) breakdown grounds (either party).
SMA_BREAKDOWN_GROUNDS = (
    "ground_no_cohabitation_after_separation_decree_one_year",  # s.27(2)(i)
    "ground_no_restitution_after_rcr_decree_one_year",  # s.27(2)(ii)
)


def _disp(
    section_id: str,
    status: str,
    reason: str,
    missing: list[str] | None = None,
    forum: str | None = None,
    authority: str | None = None,
) -> RemedyDisposition:
    return RemedyDisposition(
        section_id=section_id,
        status=status,  # type: ignore[arg-type]
        reason_codes=[reason],
        missing_facts=missing or [],
        forum=forum if status == "eligible" else None,
        forum_authority=authority if status == "eligible" else None,
    )


def _wanted(issues: Any, name: str) -> bool:
    """True when a typed issue is requested (set/list/dict accepted)."""
    if issues is None:
        return False
    if isinstance(issues, dict):
        val = issues.get(name)
        if hasattr(val, "intent"):
            return val.intent == "requested"
        if isinstance(val, dict):
            return val.get("intent", "requested") == "requested"
        return bool(val)
    return name in issues


def _negated(facts: dict[str, Any], name: str) -> bool:
    negated = facts.get("negated_issues") or set()
    return name in negated or is_denied(facts, f"{name}_negated")


def resolve_regime(facts: dict[str, Any]) -> str:
    """Resolve the marriage regime from explicit typed evidence only.

    Returns "sma", "hma", "other", "unknown", or "conflict". No other fact
    key is consulted here — in particular nothing about a ceremony, a
    name, or a place of residence can move this result.
    """
    declared = fact_value(facts, "governing_act", default=None)
    if isinstance(declared, str):
        declared = declared.strip().lower()
    else:
        declared = None
    under_sma = proved_true(facts, "marriage_solemnized_under_sma") or proved_true(
        facts, "marriage_registered_under_sma"
    )
    under_hma = proved_true(facts, "marriage_solemnized_under_hma")
    if under_sma and under_hma:
        return "conflict"
    if declared in ("sma", "hma", "other"):
        if declared == "sma" and under_hma:
            return "conflict"
        if declared == "hma" and under_sma:
            return "conflict"
        return declared
    if under_sma:
        return "sma"
    if under_hma:
        return "hma"
    return "unknown"


def _regime_gate(
    facts: dict[str, Any], target: str, section_id: str
) -> RemedyDisposition | None:
    """Return a disposition when the regime alone decides the outcome.

    Returns None when the regime matches the target and the predicate
    should continue to its own prerequisites.
    """
    regime = resolve_regime(facts)
    if regime == "conflict":
        return _disp(section_id, "needs_fact", "governing_act_conflict", ["governing_act"])
    if regime == "unknown":
        return _disp(section_id, "needs_fact", "governing_act_unknown", ["governing_act"])
    if regime != target:
        return _disp(section_id, "inapplicable", f"regime_not_{target}")
    return None


def _relief_asked(facts: dict[str, Any], issues: Any, issue: str, *fact_keys: str) -> bool:
    return _wanted(issues, issue) or any(proved_true(facts, k) for k in fact_keys)


# ---------------------------------------------------------------- SMA s.22

def sma_22_restitution(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.22 restitution of conjugal rights.

    Eligible: SMA marriage + spouse withdrew from society without
    reasonable excuse + restitution asked. Withdrawal WITH a reasonable
    excuse is a bar (s.22, burden on the withdrawing party).
    """
    gate = _regime_gate(facts, "sma", "sma-22")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "restitution", "restitution_asked"):
        return _disp("sma-22", "inapplicable", "restitution_not_asked")
    if _negated(facts, "restitution"):
        return _disp("sma-22", "inapplicable", "restitution_negated")
    if proved_true(facts, "reasonable_excuse_for_withdrawal"):
        return _disp("sma-22", "inapplicable", "reasonable_excuse_for_withdrawal")
    if proved_true(facts, "withdrawn_without_reasonable_excuse"):
        return _disp("sma-22", "eligible", "withdrawn_without_reasonable_excuse",
                     forum=SMA_FORUM, authority="SMA s.22 / s.31")
    return _disp("sma-22", "conditional", "withdrawal_facts_unknown",
                 ["withdrawn_without_reasonable_excuse"])


# ---------------------------------------------------------------- SMA s.23

def sma_23_judicial_separation(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.23 judicial separation.

    Grounds: any s.27(1)/(1A) divorce ground, or failure to comply with a
    decree for restitution of conjugal rights. (Stage 2 today routes
    sma-23 from ``judicial_separation_act`` alone, with no grounds check;
    this predicate closes that gap. It does NOT replace Lane 01's
    HMA s.10 wiring.)
    """
    gate = _regime_gate(facts, "sma", "sma-23")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "judicial_separation",
                         "judicial_separation_asked", "judicial_separation_only"):
        return _disp("sma-23", "inapplicable", "judicial_separation_not_asked")
    if _negated(facts, "judicial_separation"):
        return _disp("sma-23", "inapplicable", "judicial_separation_negated")
    if proved_true(facts, "rcr_decree_non_compliance"):
        return _disp("sma-23", "eligible", "failure_to_comply_with_rcr_decree",
                     forum=SMA_FORUM, authority="SMA s.23(1)(b) / s.31")
    grounds = [g for g in SMA_DIVORCE_GROUNDS + SMA_WIFE_ONLY_DIVORCE_GROUNDS
               if proved_true(facts, g)]
    if grounds:
        return _disp("sma-23", "eligible", "s27_ground_for_judicial_separation",
                     forum=SMA_FORUM, authority="SMA s.23(1)(a) / s.31")
    return _disp("sma-23", "conditional", "no_s27_ground_proved",
                 ["s27_ground_or_rcr_decree_non_compliance"])


# ---------------------------------------------------------------- SMA s.24

def sma_24_void(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.24 void marriages (decree of nullity).

    Void if any s.4(a)-(d) condition was unfulfilled at solemnization, or
    the respondent was impotent at marriage and at institution. Excluded:
    marriages deemed solemnized under s.18 (Chapter III registration) —
    s.24(2) — where only the registration may be declared of no effect.
    Note s.4 has no sapinda condition (that is HMA s.5(v)); a custom
    permitting a prohibited-relationship marriage defeats the s.4(d) limb.
    """
    gate = _regime_gate(facts, "sma", "sma-24")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "nullity", "nullity_asked"):
        return _disp("sma-24", "inapplicable", "nullity_not_asked")
    if _negated(facts, "nullity"):
        return _disp("sma-24", "inapplicable", "nullity_negated")
    if proved_true(facts, "marriage_registered_chapter_iii"):
        return _disp("sma-24", "inapplicable",
                     "s24_excluded_chapter_iii_registered_marriage")
    void_facts = []
    if proved_true(facts, "spouse_living_at_marriage"):
        void_facts.append("s4a_spouse_living")
    if proved_true(facts, "unsoundness_incapacity_at_marriage"):
        void_facts.append("s4b_i_unsoundness_incapacity")
    if proved_true(facts, "mental_disorder_unfit_at_marriage"):
        void_facts.append("s4b_ii_mental_disorder_unfit")
    if proved_true(facts, "recurrent_insanity_at_marriage"):
        void_facts.append("s4b_iii_recurrent_insanity")
    if proved_true(facts, "below_minimum_age_at_marriage"):
        void_facts.append("s4c_below_minimum_age")
    if proved_true(facts, "prohibited_relationship") and not proved_true(
        facts, "custom_permits_prohibited_relationship"
    ):
        void_facts.append("s4d_prohibited_relationship")
    if proved_true(facts, "impotence_at_marriage") and proved_true(
        facts, "impotence_at_institution"
    ):
        void_facts.append("s24_ii_impotence")
    if void_facts:
        return _disp("sma-24", "eligible", "void_condition_proved:" + ",".join(void_facts),
                     forum=SMA_FORUM, authority="SMA s.24 / s.31")
    if proved_true(facts, "impotence_at_marriage") and not proved_true(
        facts, "impotence_at_institution"
    ):
        return _disp("sma-24", "conditional", "impotence_at_institution_unproved",
                     ["impotence_at_institution"])
    return _disp("sma-24", "conditional", "no_void_condition_proved",
                 ["s4_condition_or_impotence"])


# ---------------------------------------------------------------- SMA s.25

def sma_25_voidable(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.25 voidable marriages (decree of nullity).

    Grounds: (i) non-consummation by wilful refusal; (ii) respondent
    pregnant by another at marriage; (iii) consent by coercion/fraud.
    Provisos: (ii) needs petitioner ignorant at marriage + proceedings
    within one year of marriage + no consensual intercourse since
    discovery; (iii) needs proceedings within one year after coercion
    ceased / fraud discovered + no free-consent cohabitation afterwards.
    """
    gate = _regime_gate(facts, "sma", "sma-25")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "nullity", "nullity_asked"):
        return _disp("sma-25", "inapplicable", "nullity_not_asked")
    if _negated(facts, "nullity"):
        return _disp("sma-25", "inapplicable", "nullity_negated")
    if proved_true(facts, "non_consummation_wilful_refusal"):
        return _disp("sma-25", "eligible", "non_consummation_wilful_refusal",
                     forum=SMA_FORUM, authority="SMA s.25(i) / s.31")
    if proved_true(facts, "pregnant_by_other_at_marriage"):
        if proved_true(facts, "petitioner_knew_pregnancy_at_marriage"):
            return _disp("sma-25", "inapplicable", "petitioner_knew_of_pregnancy_at_marriage")
        if proved_true(facts, "voidable_time_limit_expired"):
            return _disp("sma-25", "inapplicable", "pregnancy_ground_time_barred_s25_proviso")
        if proved_true(facts, "intercourse_after_discovery_with_consent"):
            return _disp("sma-25", "inapplicable", "intercourse_after_discovery_with_consent")
        missing = [k for k in ("petitioner_ignorant_of_pregnancy_at_marriage",
                               "proceedings_within_one_year_of_marriage")
                   if not proved_true(facts, k)]
        if missing:
            return _disp("sma-25", "conditional", "pregnancy_ground_provisos_unproved", missing)
        return _disp("sma-25", "eligible", "pregnant_by_other_provisos_satisfied",
                     forum=SMA_FORUM, authority="SMA s.25(ii) / s.31")
    if proved_true(facts, "consent_by_coercion_or_fraud"):
        if proved_true(facts, "voidable_time_limit_expired"):
            return _disp("sma-25", "inapplicable", "coercion_fraud_ground_time_barred_s25_proviso")
        if proved_true(facts, "lived_together_after_knowledge_free_consent"):
            return _disp("sma-25", "inapplicable", "lived_together_after_coercion_fraud_knowledge")
        missing = [k for k in ("proceedings_within_one_year_after_coercion_or_discovery",)
                   if not proved_true(facts, k)]
        if missing:
            return _disp("sma-25", "conditional", "coercion_fraud_ground_provisos_unproved", missing)
        return _disp("sma-25", "eligible", "consent_by_coercion_or_fraud_provisos_satisfied",
                     forum=SMA_FORUM, authority="SMA s.25(iii) / s.31")
    return _disp("sma-25", "conditional", "no_voidable_ground_proved",
                 ["voidable_ground_s25"])


# ------------------------------------------------------- SMA ss.27 / 27A / 28

def _s29_gate(facts: dict[str, Any], section_id: str) -> RemedyDisposition | None:
    """SMA s.29: no divorce petition within one year of the marriage
    certificate entry, unless the court allows it for exceptional
    hardship / exceptional depravity. Returns a blocking disposition, or
    None when the gate does not bite."""
    if proved_true(facts, "marriage_less_than_one_year"):
        if proved_true(facts, "court_leave_exceptional_hardship"):
            return None
        if is_denied(facts, "court_leave_exceptional_hardship"):
            return _disp(section_id, "inapplicable", "s29_one_year_bar_no_leave")
        return _disp(section_id, "conditional", "s29_one_year_bar_leave_unknown",
                     ["court_leave_exceptional_hardship"])
    return None


def sma_27_divorce(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.27 divorce (contested). Grounds: s.27(1)(a)-(h), s.27(1A)
    wife-only grounds, and s.27(2) breakdown grounds. Mutual consent
    belongs to s.28, not here. Gated by s.29 (one-year bar)."""
    gate = _regime_gate(facts, "sma", "sma-27")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "divorce", "divorce_asked"):
        return _disp("sma-27", "inapplicable", "divorce_not_asked")
    if _negated(facts, "divorce"):
        return _disp("sma-27", "inapplicable", "divorce_negated")
    if proved_true(facts, "mutual_consent"):
        return _disp("sma-27", "inapplicable", "mutual_consent_belongs_to_s28")
    s29 = _s29_gate(facts, "sma-27")
    if s29 is not None:
        return s29
    grounds = [g for g in SMA_DIVORCE_GROUNDS + SMA_BREAKDOWN_GROUNDS
               if proved_true(facts, g)]
    if grounds:
        return _disp("sma-27", "eligible", "s27_ground_proved:" + ",".join(grounds),
                     forum=SMA_FORUM, authority="SMA s.27 / s.31")
    sex = fact_value(facts, "claimant_sex", default=None)
    role = fact_value(facts, "claimant_role", default=None)
    wife_claimant = (isinstance(sex, str) and sex.lower() == "female") or (
        isinstance(role, str) and role.lower() == "wife"
    )
    if wife_claimant:
        wife_grounds = [g for g in SMA_WIFE_ONLY_DIVORCE_GROUNDS if proved_true(facts, g)]
        if wife_grounds:
            return _disp("sma-27", "eligible",
                         "s27_1a_wife_ground_proved:" + ",".join(wife_grounds),
                         forum=SMA_FORUM, authority="SMA s.27(1A) / s.31")
    return _disp("sma-27", "conditional", "no_s27_ground_proved", ["s27_ground"])


def sma_27a_alternate_relief(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.27A alternate relief in divorce proceedings.

    In a divorce proceeding (except on the s.27(1)(h) "not heard of alive"
    ground) the court MAY pass a judicial-separation decree instead if it
    considers it just. Because the outcome turns on judicial discretion,
    this predicate is conditional-only: it never returns "eligible".
    It is the SMA counterpart of HMA s.13A; HMA s.13A itself is Lane 01's.
    """
    gate = _regime_gate(facts, "sma", "sma-27a")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "divorce", "divorce_asked"):
        return _disp("sma-27a", "inapplicable", "no_divorce_proceeding")
    if proved_true(facts, "ground_not_heard_alive_seven_years") and not any(
        proved_true(facts, g) for g in SMA_DIVORCE_GROUNDS if g != "ground_not_heard_alive_seven_years"
    ):
        return _disp("sma-27a", "inapplicable", "s27a_excluded_for_s27_1h_ground_only")
    return _disp("sma-27a", "conditional", "alternate_relief_turns_on_court_discretion",
                 ["court_considers_alternate_relief_just"])


def sma_28_mutual_consent(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.28 divorce by mutual consent.

    Both parties together, living separately >= 1 year, unable to live
    together, mutually agreed the marriage should be dissolved. The
    second motion (6-18 months after presentation) is a procedural step
    for the court, not a Stage 2 eligibility fact; it is recorded as a
    missing fact only when the petition stage is all that is evidenced.
    """
    gate = _regime_gate(facts, "sma", "sma-28")
    if gate is not None:
        return gate
    if not (_relief_asked(facts, issues, "divorce", "divorce_asked")
            and proved_true(facts, "mutual_consent")):
        return _disp("sma-28", "inapplicable", "mutual_consent_divorce_not_asked")
    if _negated(facts, "divorce"):
        return _disp("sma-28", "inapplicable", "divorce_negated")
    s29 = _s29_gate(facts, "sma-28")
    if s29 is not None:
        return s29
    missing = [k for k in ("living_separately_one_year_or_more",
                           "unable_to_live_together",
                           "mutual_agreement_to_dissolve")
               if not proved_true(facts, k)]
    if missing:
        return _disp("sma-28", "conditional", "mutual_consent_conditions_unproved", missing)
    return _disp("sma-28", "eligible", "mutual_consent_conditions_proved",
                 forum=SMA_FORUM, authority="SMA s.28 / s.31")


# ---------------------------------------------------------------- SMA s.31

def sma_31_forum(facts: dict[str, Any]) -> dict[str, Any]:
    """SMA s.31 forum: which District Court a Chapter V/VI petition goes
    to. Returns a plain dict (not a RemedyDisposition): forum is derived,
    not a remedy. ``status`` is "eligible" when at least one s.31(1)
    limb is proved, "needs_fact" when none is, "inapplicable" outside SMA.
    """
    regime = resolve_regime(facts)
    if regime == "conflict":
        return {"section_id": "sma-31", "status": "needs_fact",
                "forum": None, "basis": [], "missing_facts": ["governing_act"],
                "reason_codes": ["governing_act_conflict"]}
    if regime == "unknown":
        return {"section_id": "sma-31", "status": "needs_fact",
                "forum": None, "basis": [], "missing_facts": ["governing_act"],
                "reason_codes": ["governing_act_unknown"]}
    if regime != "sma":
        return {"section_id": "sma-31", "status": "inapplicable",
                "forum": None, "basis": [],
                "missing_facts": [], "reason_codes": ["regime_not_sma"]}
    basis: list[str] = []
    if proved_true(facts, "marriage_solemnized_in_district"):
        basis.append("s31_1_i_marriage_solemnized")
    if proved_true(facts, "respondent_resides_in_district"):
        basis.append("s31_1_ii_respondent_resides")
    if proved_true(facts, "parties_last_resided_together_in_district"):
        basis.append("s31_1_iii_last_resided_together")
    if proved_true(facts, "wife_petitioner_resides_in_district"):
        basis.append("s31_1_iiia_wife_petitioner_resides")
    if proved_true(facts, "petitioner_resides_in_district") and (
        proved_true(facts, "respondent_outside_india")
        or proved_true(facts, "respondent_not_heard_seven_years")
    ):
        basis.append("s31_1_iv_petitioner_resides_respondent_absent")
    if (proved_true(facts, "wife_domiciled_three_years_resident")
            and proved_true(facts, "husband_not_resident_in_india")):
        basis.append("s31_2_wife_domiciled_three_years")
    if basis:
        return {"section_id": "sma-31", "status": "eligible",
                "forum": SMA_FORUM, "basis": basis, "missing_facts": [],
                "reason_codes": ["s31_forum_limb_proved"]}
    return {"section_id": "sma-31", "status": "needs_fact",
            "forum": None, "basis": [],
            "missing_facts": ["s31_forum_limb"],
            "reason_codes": ["no_s31_forum_limb_proved"]}


# ------------------------------------------------- SMA ss.36-38 (STAGED)

def sma_36_alimony_pendente_lite(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.36 alimony pendente lite — STAGED, not yet wired to kept_ids.

    Wife-only (unlike HMA s.24, which covers either spouse): in a Chapter
    V/VI proceeding, where the wife has no independent income sufficient
    for her support and the expenses of the proceeding, the court may
    order the husband to pay proceeding expenses and a weekly/monthly sum.
    """
    gate = _regime_gate(facts, "sma", "sma-36")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "maintenance", "maintenance_asked",
                         "alimony_pendente_lite_asked"):
        return _disp("sma-36", "inapplicable", "maintenance_not_asked")
    sex = fact_value(facts, "claimant_sex", default=None)
    role = fact_value(facts, "claimant_role", default=None)
    wife_claimant = (isinstance(sex, str) and sex.lower() == "female") or (
        isinstance(role, str) and role.lower() == "wife"
    )
    if isinstance(sex, str) and sex.lower() == "male":
        return _disp("sma-36", "inapplicable", "s36_wife_only")
    if not proved_true(facts, "sma_proceeding_pending"):
        return _disp("sma-36", "conditional", "no_sma_chapter_v_vi_proceeding",
                     ["sma_proceeding_pending"])
    if not wife_claimant:
        return _disp("sma-36", "conditional", "claimant_sex_or_role_unknown",
                     ["claimant_sex"])
    if proved_true(facts, "wife_no_independent_income"):
        return _disp("sma-36", "eligible", "wife_no_independent_income_in_sma_proceeding",
                     forum=SMA_FORUM, authority="SMA s.36 / s.31")
    return _disp("sma-36", "conditional", "wife_income_facts_unknown",
                 ["wife_no_independent_income"])


def sma_37_permanent_alimony(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.37 permanent alimony and maintenance — STAGED.

    At the time of passing any decree, or subsequently, the court may
    order the husband to secure to the wife maintenance/support (gross
    sum or monthly/periodical payment, for a term not exceeding her life),
    having regard to her property, his property and ability, conduct, and
    other circumstances. Needs a decree (passed or being passed).
    """
    gate = _regime_gate(facts, "sma", "sma-37")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "maintenance", "maintenance_asked",
                         "permanent_alimony_asked"):
        return _disp("sma-37", "inapplicable", "maintenance_not_asked")
    sex = fact_value(facts, "claimant_sex", default=None)
    if isinstance(sex, str) and sex.lower() == "male":
        return _disp("sma-37", "inapplicable", "s37_wife_only")
    if proved_true(facts, "sma_decree_passed") or proved_true(facts, "sma_decree_being_passed"):
        return _disp("sma-37", "eligible", "sma_decree_for_permanent_alimony",
                     forum=SMA_FORUM, authority="SMA s.37 / s.31")
    return _disp("sma-37", "conditional", "no_sma_decree_for_permanent_alimony",
                 ["sma_decree_passed"])


def sma_38_custody(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """SMA s.38 custody of children — STAGED.

    In any Chapter V/VI proceeding the District Court may pass interim
    orders and decree provisions on custody, maintenance, and education
    of minor children, consistently with their wishes wherever possible.
    Coordinate with Lane 05 (children) before wiring to kept_ids.
    """
    gate = _regime_gate(facts, "sma", "sma-38")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "custody", "custody_asked", "custody_claim"):
        return _disp("sma-38", "inapplicable", "custody_not_asked")
    if _negated(facts, "custody"):
        return _disp("sma-38", "inapplicable", "custody_negated")
    if not proved_true(facts, "sma_proceeding_pending"):
        return _disp("sma-38", "conditional", "no_sma_chapter_v_vi_proceeding",
                     ["sma_proceeding_pending"])
    if proved_true(facts, "minor_child"):
        return _disp("sma-38", "eligible", "minor_child_in_sma_proceeding",
                     forum=SMA_FORUM, authority="SMA s.38 / s.31")
    if is_denied(facts, "minor_child"):
        return _disp("sma-38", "inapplicable", "no_minor_child")
    return _disp("sma-38", "conditional", "minor_child_unknown", ["minor_child"])


# ---------------------------------------------------------------- HMA ss.11-12

def hma_11_void(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """HMA s.11 void marriages (decree of nullity).

    Void if the marriage contravenes s.5(i) (spouse living), s.5(iv)
    (prohibited relationship), or s.5(v) (sapinda relationship). Operative
    text NOT re-verified in this lane — route stays unreviewed.
    """
    gate = _regime_gate(facts, "hma", "hma-11")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "nullity", "nullity_asked"):
        return _disp("hma-11", "inapplicable", "nullity_not_asked")
    if _negated(facts, "nullity"):
        return _disp("hma-11", "inapplicable", "nullity_negated")
    void_facts = []
    if proved_true(facts, "spouse_living_at_marriage"):
        void_facts.append("s5i_spouse_living")
    if proved_true(facts, "prohibited_relationship"):
        void_facts.append("s5iv_prohibited_relationship")
    if proved_true(facts, "sapinda_relationship"):
        void_facts.append("s5v_sapinda_relationship")
    if void_facts:
        return _disp("hma-11", "eligible", "void_condition_proved:" + ",".join(void_facts),
                     forum=HMA_FORUM, authority="HMA s.11 / s.19")
    return _disp("hma-11", "conditional", "no_void_condition_proved",
                 ["s5_condition"])


def hma_12_voidable(facts: dict[str, Any], issues: Any = None) -> RemedyDisposition:
    """HMA s.12 voidable marriages (decree of nullity).

    Grounds: (a) impotence at marriage and at institution; (b)
    contravention of s.5(ii) (mental-disorder conditions); (c) consent
    obtained by force or fraud (petition within one year of discovery;
    barred if petitioner lived with respondent with full knowledge after
    the force ceased / fraud was discovered); (d) respondent pregnant by
    another at marriage (petition within one year of marriage; petitioner
    ignorant at marriage; no intercourse since discovery). Operative text
    NOT re-verified in this lane — route stays unreviewed.
    """
    gate = _regime_gate(facts, "hma", "hma-12")
    if gate is not None:
        return gate
    if not _relief_asked(facts, issues, "nullity", "nullity_asked"):
        return _disp("hma-12", "inapplicable", "nullity_not_asked")
    if _negated(facts, "nullity"):
        return _disp("hma-12", "inapplicable", "nullity_negated")
    if proved_true(facts, "impotence_at_marriage"):
        if proved_true(facts, "impotence_at_institution"):
            return _disp("hma-12", "eligible", "impotence_at_marriage_and_institution",
                         forum=HMA_FORUM, authority="HMA s.12(1)(a) / s.19")
        return _disp("hma-12", "conditional", "impotence_at_institution_unproved",
                     ["impotence_at_institution"])
    if proved_true(facts, "mental_disorder_at_marriage"):
        return _disp("hma-12", "eligible", "s5ii_mental_disorder_condition_contravened",
                     forum=HMA_FORUM, authority="HMA s.12(1)(b) / s.19")
    if proved_true(facts, "consent_by_coercion_or_fraud"):
        if proved_true(facts, "voidable_time_limit_expired"):
            return _disp("hma-12", "inapplicable", "force_fraud_ground_time_barred_s12_2")
        if proved_true(facts, "lived_together_after_knowledge_free_consent"):
            return _disp("hma-12", "inapplicable", "lived_together_after_force_fraud_knowledge")
        missing = [k for k in ("proceedings_within_one_year_after_coercion_or_discovery",)
                   if not proved_true(facts, k)]
        if missing:
            return _disp("hma-12", "conditional", "force_fraud_ground_provisos_unproved", missing)
        return _disp("hma-12", "eligible", "consent_by_force_or_fraud_provisos_satisfied",
                     forum=HMA_FORUM, authority="HMA s.12(1)(c) / s.19")
    if proved_true(facts, "pregnant_by_other_at_marriage"):
        if proved_true(facts, "petitioner_knew_pregnancy_at_marriage"):
            return _disp("hma-12", "inapplicable", "petitioner_knew_of_pregnancy_at_marriage")
        if proved_true(facts, "voidable_time_limit_expired"):
            return _disp("hma-12", "inapplicable", "pregnancy_ground_time_barred_s12_2")
        if proved_true(facts, "intercourse_after_discovery_with_consent"):
            return _disp("hma-12", "inapplicable", "intercourse_after_discovery_with_consent")
        missing = [k for k in ("petitioner_ignorant_of_pregnancy_at_marriage",
                               "proceedings_within_one_year_of_marriage")
                   if not proved_true(facts, k)]
        if missing:
            return _disp("hma-12", "conditional", "pregnancy_ground_provisos_unproved", missing)
        return _disp("hma-12", "eligible", "pregnant_by_other_provisos_satisfied",
                     forum=HMA_FORUM, authority="HMA s.12(1)(d) / s.19")
    return _disp("hma-12", "conditional", "no_voidable_ground_proved",
                 ["voidable_ground_s12"])


# ------------------------------------------------------------- aggregator

CORE_PREDICATES = (
    sma_22_restitution,
    sma_23_judicial_separation,
    sma_24_void,
    sma_25_voidable,
    sma_27_divorce,
    sma_27a_alternate_relief,
    sma_28_mutual_consent,
    hma_11_void,
    hma_12_voidable,
)

STAGED_PREDICATES = (
    sma_36_alimony_pendente_lite,
    sma_37_permanent_alimony,
    sma_38_custody,
)

ALL_PREDICATES = CORE_PREDICATES + STAGED_PREDICATES


def evaluate_v72_sma_hma(facts: dict[str, Any], issues: Any = None) -> dict[str, Any]:
    """Run all Lane 04 predicates over typed evidence.

    Returns kept_ids (core eligible sections only — sma-27a is
    conditional-only by design and ss.36-38 are staged, so neither ever
    appears in kept_ids), dispositions (core), staged_dispositions
    (ss.36-38, kept separate for the coordinator / Lane 05), the s.31
    forum result, and gated_out notes. Conflicting simultaneous
    divorce + judicial-separation asks downgrade both to conditional.
    """
    facts = dict(facts)
    regime = resolve_regime(facts)
    dispositions: dict[str, dict[str, Any]] = {}
    staged: dict[str, dict[str, Any]] = {}
    kept: list[str] = []
    gated_out: list[str] = []
    for fn in CORE_PREDICATES:
        d = fn(facts, issues)
        dispositions[d.section_id] = d.to_dict()
        if d.status == "eligible":
            kept.append(d.section_id)
    for fn in STAGED_PREDICATES:
        d = fn(facts, issues)
        staged[d.section_id] = d.to_dict()
    if ("sma-27" in kept and "sma-23" in kept) or ("sma-27" in kept and "sma-28" in kept):
        for sec in ("sma-23", "sma-27", "sma-28"):
            if sec in kept:
                kept.remove(sec)
                dispositions[sec]["status"] = "conditional"
                dispositions[sec]["reason_codes"] = ["conflicting_relief_requests"]
                dispositions[sec]["missing_facts"] = ["single_relief_clarification"]
                dispositions[sec]["forum"] = None
                dispositions[sec]["forum_authority"] = None
        gated_out.append("sma-23/sma-27/sma-28: gated (conflicting relief requests)")
    forum = sma_31_forum(facts)
    return {
        "regime": regime,
        "kept_ids": kept,
        "dispositions": dispositions,
        "staged_dispositions": staged,
        "forum": forum,
        "gated_out": gated_out,
    }

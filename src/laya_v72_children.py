"""LAYA v7.2 Lane 05 — children & financial support predicates.

Roadmap §2 "Children and financial support" (docs/family-law-coverage-roadmap.md):
  GWA §§7, 9, 12, 17; HMGA §§6, 13 (gated); PWDVA §§21, 23;
  HAMA §§18–22; Maintenance and Welfare of Parents and Senior
  Citizens Act, 2007 §§4, 5, 9, 12.

Stage 2 contract (shared state C4): every predicate is pure — typed
evidence in, RemedyDisposition out. Never reads raw question strings,
item IDs, dataset names, or ground-truth annotations.

Verification status (honest — see docs/v72_swarm_state/routes-lane-05.json):
  * HAMA §§20–22 operative text was read from the India Code copy of
    the Act (crawled 2026-08-18) in this session; s.24 (claimant must
    be a Hindu) and s.2 (application) likewise. Gazette / case-law
    check and human legal review are still outstanding, so every route
    still carries review status "unreviewed — needs human legal review"
    (HAMA §§20–22 note the source text that was read).
  * GWA, HMGA, PWDVA and MWPSC operative text was NOT re-read in this
    session. Those predicates encode only the coarse, safe conditions
    (applicability gates, posture, missing facts) and return
    conditional / needs_fact wherever operative detail is unverified.
    HAMA §§18–19 and MWPSC §9 are conditional-only BY DESIGN for the
    same reason — they can never return "eligible" from this module.
  * HMGA is NEVER applied by analogy: hmga_section_6 / hmga_section_13
    return "inapplicable" whenever the governing regime is a non-Hindu
    regime or hmga_applicable is denied, even if the facts otherwise fit.

New fact keys (Stage 1 must learn to emit them; see lane doc §5):
  guardianship_asked, guardianship_subject, minor_ordinary_residence_known,
  gwa_application_pending, interim_protection_needed, welfare_assessment,
  hmga_applicable, governing_regime, natural_guardian_claim, child_age_band,
  pwdva_application_pending, temporary_custody_asked,
  domestic_violence_prima_facie, ex_parte_posture,
  hama_applicable, claimant_hindu, wife_maintenance_asked, husband_alive,
  widowed_daughter_in_law_claim, father_in_law_coparcenary_means, remarried,
  child_maintenance_asked, aged_parent_maintenance_asked,
  unmarried_daughter_maintenance_asked, claimant_unable_to_maintain_self,
  respondent_is_parent, deceased_hindu, hama_dependant_category,
  estate_inherited_by_heirs, dependant_no_share_in_estate,
  mwpsc_claimant_category, respondent_has_sufficient_means,
  mwpsc_application_asked, mwpsc_application_pending,
  bnss_144_claim_parallel, mwpsc_election.
Reused existing fact keys: minor_child, custody_claim, domestic_relationship,
claimant_sex, violence, interim_asked, urgent_safety_risk, proceeding_pending.

Pure Python, no torch, no GPU, no network.
"""

from __future__ import annotations

from typing import Any

from .laya_v7_schema import (
    RemedyDisposition,
    fact_value,
    is_denied,
    proved_true,
)

# ---------------------------------------------------------------------------
# Section IDs (new). "hmga-1956-s6" is REUSED — it already exists as a
# custody companion id in laya_v7_graph.py; do not create a second id.
# ---------------------------------------------------------------------------

SECTION_IDS: tuple[str, ...] = (
    "gwa-7",
    "gwa-9",
    "gwa-12",
    "gwa-17",
    "hmga-1956-s6",
    "hmga-1956-s13",
    "pwdva-21",
    "pwdva-23",
    "hama-18",
    "hama-19",
    "hama-20",
    "hama-21",
    "hama-22",
    "mwpsc-4",
    "mwpsc-5",
    "mwpsc-9",
    "mwpsc-12",
)

FORUMS: dict[str, tuple[str, str]] = {
    "gwa-7": ("District Court", "GWA s.7 / FCA ss.7–8 (Family Court where established)"),
    "gwa-9": ("District Court", "GWA s.9 (minor's ordinary residence) / FCA ss.7–8"),
    "gwa-12": ("District Court", "GWA s.12 / FCA ss.7–8"),
    "gwa-17": ("District Court", "GWA s.17 / FCA ss.7–8"),
    "hmga-1956-s6": ("Family Court", "HMGA s.6 / FCA s.7(1)"),
    "hmga-1956-s13": ("Family Court", "HMGA s.13 / FCA s.7(1)"),
    "pwdva-21": ("Magistrate", "PWDVA s.27 / JMFC"),
    "pwdva-23": ("Magistrate", "PWDVA s.27 / JMFC"),
    "hama-18": ("District Court", "HAMA s.18 (forum unreviewed — confirm local jurisdiction)"),
    "hama-19": ("District Court", "HAMA s.19 (forum unreviewed — confirm local jurisdiction)"),
    "hama-20": ("District Court", "HAMA s.20 (forum unreviewed — confirm local jurisdiction)"),
    "hama-21": ("District Court", "HAMA s.21 (forum unreviewed — confirm local jurisdiction)"),
    "hama-22": ("District Court", "HAMA s.22 (forum unreviewed — confirm local jurisdiction)"),
    "mwpsc-4": ("Maintenance Tribunal", "MWPSC ss.4, 7"),
    "mwpsc-5": ("Maintenance Tribunal", "MWPSC ss.5, 7"),
    "mwpsc-9": ("Maintenance Tribunal", "MWPSC ss.7, 9"),
    "mwpsc-12": ("Maintenance Tribunal", "MWPSC s.12"),
}

# Regimes to which the Hindu Minority and Guardianship Act, 1956 can
# never be applied by analogy. HMGA s.2 application is to Hindus
# (incl. Buddhist / Jaina / Sikh); anything else gates it out.
NON_HINDU_REGIMES = frozenset({"muslim", "christian", "parsi", "sma", "foreign"})

# HAMA s.21 dependant categories (operative text read from India Code).
HAMA_DEPENDANT_CATEGORIES = frozenset({
    "father",
    "mother",
    "widow",
    "minor_son",
    "unmarried_daughter",
    "widowed_daughter",
    "sons_widow",
    "minor_illegitimate_son",
    "illegitimate_daughter",
})


def _disp(
    section_id: str,
    status: str,
    reason: str,
    missing: tuple[str, ...] = (),
    principles: tuple[str, ...] = (),
) -> RemedyDisposition:
    forum, authority = FORUMS[section_id]
    return RemedyDisposition(
        section_id=section_id,
        status=status,  # type: ignore[arg-type]
        reason_codes=[reason],
        missing_facts=list(missing),
        forum=forum,
        forum_authority=authority,
        applied_principles=list(principles),
    )


def _subject(facts: dict[str, Any], key: str) -> str:
    v = fact_value(facts, key)
    return v.strip().lower() if isinstance(v, str) else ""


# ---------------------------------------------------------------------------
# Guardians and Wards Act, 1890 — §§7, 9, 12, 17
# Operative text NOT re-read this session: predicates encode only the
# coarse conditions below; welfare is required for an eligible s.7.
# ---------------------------------------------------------------------------

def gwa_section_7(facts: dict[str, Any]) -> RemedyDisposition:
    """GWA s.7 — appointment / declaration of a guardian.

    Person vs property is kept distinct via `guardianship_subject`:
    "person", "property" or "both". Eligible only when the minor, the
    ask, the subject AND a welfare consideration are all present;
    welfare is the s.17 companion, so a missing welfare assessment
    degrades to conditional rather than emitting an eligible route.
    """
    if not proved_true(facts, "minor_child"):
        return _disp("gwa-7", "inapplicable", "gwa_s7_no_minor")
    if is_denied(facts, "guardianship_asked") and not proved_true(facts, "custody_claim"):
        return _disp("gwa-7", "inapplicable", "gwa_s7_guardianship_not_asked")
    if not (proved_true(facts, "guardianship_asked") or proved_true(facts, "custody_claim")):
        return _disp("gwa-7", "needs_fact", "gwa_s7_ask_unknown",
                     missing=("guardianship_asked",))
    subject = _subject(facts, "guardianship_subject")
    if subject not in ("person", "property", "both"):
        return _disp("gwa-7", "conditional", "gwa_s7_subject_unknown",
                     missing=("guardianship_subject",))
    if not proved_true(facts, "welfare_assessment"):
        return _disp("gwa-7", "conditional", "gwa_s7_welfare_not_assessed",
                     missing=("welfare_assessment",))
    reason = (
        "gwa_s7_guardian_of_person" if subject == "person"
        else "gwa_s7_guardian_of_property" if subject == "property"
        else "gwa_s7_guardian_of_person_and_property"
    )
    return _disp("gwa-7", "eligible", reason, principles=("welfare-principle",))


def gwa_section_9(facts: dict[str, Any]) -> RemedyDisposition:
    """GWA s.9 — territorial jurisdiction: the District Court within
    whose jurisdiction the minor ordinarily resides.

    Unknown ordinary residence is a needs_fact outcome, never a guess:
    the forum cannot be stated without it.
    """
    if not proved_true(facts, "minor_child"):
        return _disp("gwa-9", "inapplicable", "gwa_s9_no_minor")
    if not (proved_true(facts, "guardianship_asked") or proved_true(facts, "custody_claim")):
        return _disp("gwa-9", "inapplicable", "gwa_s9_no_guardianship_ask")
    if proved_true(facts, "minor_ordinary_residence_known"):
        return _disp("gwa-9", "eligible", "gwa_s9_forum_minor_ordinary_residence")
    return _disp("gwa-9", "needs_fact", "gwa_s9_residence_unknown",
                 missing=("minor_ordinary_residence_known",))


def gwa_section_12(facts: dict[str, Any]) -> RemedyDisposition:
    """GWA s.12 — interim / interlocutory protection of the person or
    property of the minor while a guardianship application is pending.

    No pending application -> conditional (the interim power rides on
    the pending application). No risk to person/property -> inapplicable.
    """
    if not proved_true(facts, "minor_child"):
        return _disp("gwa-12", "inapplicable", "gwa_s12_no_minor")
    if not proved_true(facts, "interim_protection_needed"):
        return _disp("gwa-12", "inapplicable", "gwa_s12_no_interim_risk")
    if proved_true(facts, "gwa_application_pending") or proved_true(facts, "proceeding_pending"):
        return _disp("gwa-12", "eligible", "gwa_s12_interim_protection_pending_application")
    return _disp("gwa-12", "conditional", "gwa_s12_no_pending_application",
                 missing=("gwa_application_pending",))


def gwa_section_17(facts: dict[str, Any]) -> RemedyDisposition:
    """GWA s.17 — welfare of the minor is the paramount consideration
    in appointing / declaring a guardian.

    This is a consideration, not a standalone remedy: it is eligible
    only as a companion to an eligible s.7 route, conditional while the
    welfare assessment is missing, and inapplicable where no
    guardianship is in play at all.
    """
    if not proved_true(facts, "minor_child"):
        return _disp("gwa-17", "inapplicable", "gwa_s17_no_minor")
    if not (proved_true(facts, "guardianship_asked") or proved_true(facts, "custody_claim")):
        return _disp("gwa-17", "inapplicable", "gwa_s17_no_guardianship_ask")
    if proved_true(facts, "welfare_assessment"):
        return _disp("gwa-17", "eligible", "gwa_s17_welfare_paramount",
                     principles=("welfare-principle",))
    return _disp("gwa-17", "conditional", "gwa_s17_welfare_not_assessed",
                 missing=("welfare_assessment",))


# ---------------------------------------------------------------------------
# Hindu Minority and Guardianship Act, 1956 — §§6, 13 (GATED)
# ---------------------------------------------------------------------------

def hmga_gate(facts: dict[str, Any]) -> tuple[str, str]:
    """The HMGA applicability gate. Returns (verdict, reason).

    "applicable"   — hmga_applicable supported and no non-Hindu regime.
    "inapplicable" — hmga_applicable denied, OR the governing regime is
                     one HMGA cannot cover (never apply by analogy).
    "needs_fact"   — applicability not established either way.
    """
    if is_denied(facts, "hmga_applicable"):
        return "inapplicable", "hmga_gate_applicability_denied"
    regime = _subject(facts, "governing_regime")
    if regime in NON_HINDU_REGIMES:
        return "inapplicable", "hmga_gate_other_regime_never_by_analogy"
    if proved_true(facts, "hmga_applicable"):
        return "applicable", "hmga_gate_applicable"
    return "needs_fact", "hmga_gate_applicability_unknown"


def hmga_section_6(facts: dict[str, Any]) -> RemedyDisposition:
    """HMGA s.6 — natural guardians of a Hindu minor.

    Father is the natural guardian, after him the mother; custody of a
    child below five is ordinarily with the mother. The age band must
    be known for an eligible disposition — an unknown age degrades to
    conditional instead of guessing which parent the under-five rule
    favours.
    """
    verdict, reason = hmga_gate(facts)
    if verdict == "inapplicable":
        return _disp("hmga-1956-s6", "inapplicable", reason)
    if verdict == "needs_fact":
        return _disp("hmga-1956-s6", "needs_fact", reason,
                     missing=("hmga_applicable", "governing_regime"))
    if not proved_true(facts, "minor_child"):
        return _disp("hmga-1956-s6", "inapplicable", "hmga_s6_no_minor")
    if not proved_true(facts, "natural_guardian_claim"):
        return _disp("hmga-1956-s6", "needs_fact", "hmga_s6_claim_unknown",
                     missing=("natural_guardian_claim",))
    age_band = _subject(facts, "child_age_band")
    if age_band == "under_five":
        return _disp("hmga-1956-s6", "eligible", "hmga_s6_mother_custody_under_five")
    if age_band == "five_or_over":
        return _disp("hmga-1956-s6", "eligible", "hmga_s6_natural_guardian_father_then_mother")
    return _disp("hmga-1956-s6", "conditional", "hmga_s6_age_band_unknown",
                 missing=("child_age_band",))


def hmga_section_13(facts: dict[str, Any]) -> RemedyDisposition:
    """HMGA s.13 — welfare of the minor is the paramount consideration
    in appointing / declaring any guardian.

    Companion to s.6: eligible only when the gate passes and a welfare
    assessment is present; otherwise conditional / gated out with the
    gate's own reason.
    """
    verdict, reason = hmga_gate(facts)
    if verdict == "inapplicable":
        return _disp("hmga-1956-s13", "inapplicable", reason)
    if verdict == "needs_fact":
        return _disp("hmga-1956-s13", "needs_fact", reason,
                     missing=("hmga_applicable", "governing_regime"))
    if not proved_true(facts, "minor_child"):
        return _disp("hmga-1956-s13", "inapplicable", "hmga_s13_no_minor")
    if proved_true(facts, "welfare_assessment"):
        return _disp("hmga-1956-s13", "eligible", "hmga_s13_welfare_paramount",
                     principles=("welfare-principle",))
    return _disp("hmga-1956-s13", "conditional", "hmga_s13_welfare_not_assessed",
                 missing=("welfare_assessment",))


# ---------------------------------------------------------------------------
# Protection of Women from Domestic Violence Act, 2005 — §§21, 23
# Operative text NOT re-read this session: posture-gated only.
# ---------------------------------------------------------------------------

def _pwdva_eligible(facts: dict[str, Any]) -> bool:
    """PWDVA s.2(a) eligibility, as in existing Stage 2: the claimant
    is a woman in a domestic relationship."""
    sex = _subject(facts, "claimant_sex")
    return sex != "male" and proved_true(facts, "domestic_relationship", default=True)


def pwdva_section_21(facts: dict[str, Any]) -> RemedyDisposition:
    """PWDVA s.21 — temporary custody of a child (and visitation) at
    any stage of a pending application under the Act.

    Posture matters: without a pending PWDVA application this is
    conditional, never eligible; without a custody ask it is
    inapplicable.
    """
    if not _pwdva_eligible(facts):
        return _disp("pwdva-21", "inapplicable", "pwdva_s2a_eligibility_failed")
    if not proved_true(facts, "minor_child"):
        return _disp("pwdva-21", "inapplicable", "pwdva_s21_no_minor")
    if not (proved_true(facts, "temporary_custody_asked") or proved_true(facts, "custody_claim")):
        return _disp("pwdva-21", "inapplicable", "pwdva_s21_custody_not_asked")
    if proved_true(facts, "pwdva_application_pending") or proved_true(facts, "proceeding_pending"):
        return _disp("pwdva-21", "eligible", "pwdva_s21_temporary_custody_pending_application")
    return _disp("pwdva-21", "conditional", "pwdva_s21_no_pending_application",
                 missing=("pwdva_application_pending",))


def pwdva_section_23(facts: dict[str, Any]) -> RemedyDisposition:
    """PWDVA s.23 — interim and ex parte orders (ss.18–22 relief) on a
    prima facie case of domestic violence.

    No prima facie domestic violence -> inapplicable (the section
    requires it). Ex parte needs the ex-parte posture fact; without it
    the disposition is interim-only, never ex parte.
    """
    if not _pwdva_eligible(facts):
        return _disp("pwdva-23", "inapplicable", "pwdva_s2a_eligibility_failed")
    if not (proved_true(facts, "domestic_violence_prima_facie") or proved_true(facts, "violence")):
        return _disp("pwdva-23", "inapplicable", "pwdva_s23_no_prima_facie_dv")
    if not proved_true(facts, "interim_asked"):
        return _disp("pwdva-23", "needs_fact", "pwdva_s23_interim_not_asked",
                     missing=("interim_asked",))
    if proved_true(facts, "ex_parte_posture"):
        return _disp("pwdva-23", "eligible", "pwdva_s23_ex_parte_order_prima_facie_dv")
    return _disp("pwdva-23", "eligible", "pwdva_s23_interim_order_prima_facie_dv")


# ---------------------------------------------------------------------------
# Hindu Adoptions and Maintenance Act, 1956 — §§18–22
# §§20–22 operative text read from the India Code copy this session:
#   s.20(1) Hindu bound to maintain legitimate/illegitimate children
#           and aged/infirm parents; s.20(2) child may claim from
#           father/mother so long as a minor; s.20(3) aged/infirm
#           parent or unmarried daughter, only so far as unable to
#           maintain self from own earnings/property; "parent"
#           includes a childless stepmother.
#   s.21 dependants of a deceased Hindu (9 categories).
#   s.22 heirs bound to maintain dependants out of the inherited
#           estate; no share obtained -> entitled from those who take
#           the estate; liability in proportion to share taken.
#   s.24 claimant must be a Hindu (no claim after conversion).
#   s.2 application: Hindu / Buddhist / Jaina / Sikh (and others not
#           Muslim/Christian/Parsi/Jew unless proved otherwise);
#           Scheduled Tribes excluded unless notified.
# §§18–19: headings + s.19(2) (coparcenary means; ceases on remarriage)
#   read; s.18 operative conditions and s.19(1) NOT re-read — both are
#   conditional-only by design and can never return "eligible".
# ---------------------------------------------------------------------------

def _hama_gate(facts: dict[str, Any]) -> tuple[str, str]:
    """HAMA applicability gate (s.2 + s.24): the claimant must be a
    Hindu to whom the Act applies."""
    if is_denied(facts, "hama_applicable") or is_denied(facts, "claimant_hindu"):
        return "inapplicable", "hama_gate_claimant_not_hindu"
    if proved_true(facts, "hama_applicable") and proved_true(facts, "claimant_hindu"):
        return "applicable", "hama_gate_applicable"
    if proved_true(facts, "hama_applicable") or proved_true(facts, "claimant_hindu"):
        return "needs_fact", "hama_gate_partly_proved"
    return "needs_fact", "hama_gate_applicability_unknown"


def hama_section_18(facts: dict[str, Any]) -> RemedyDisposition:
    """HAMA s.18 — maintenance of wife. CONDITIONAL-ONLY by design:
    the operative disqualifiers in s.18 were not re-verified against
    the Act text in this session, so no fact pattern can make this
    "eligible" here. A wife's maintenance claim in parallel routes
    (BNSS s.144 / HMA ss.24–25) is unaffected by this route's status.
    """
    verdict, reason = _hama_gate(facts)
    if verdict == "inapplicable":
        return _disp("hama-18", "inapplicable", reason)
    if verdict == "needs_fact":
        return _disp("hama-18", "needs_fact", reason,
                     missing=("hama_applicable", "claimant_hindu"))
    if not proved_true(facts, "wife_maintenance_asked"):
        return _disp("hama-18", "inapplicable", "hama_s18_not_asked")
    if is_denied(facts, "husband_alive"):
        return _disp("hama-18", "inapplicable", "hama_s18_husband_not_alive")
    return _disp("hama-18", "conditional", "hama_s18_conditional_unverified_disqualifiers",
                 missing=("hama_s18_disqualifiers_checked",))


def hama_section_19(facts: dict[str, Any]) -> RemedyDisposition:
    """HAMA s.19 — maintenance of a widowed daughter-in-law.
    CONDITIONAL-ONLY by design (s.19(1) not re-read). Two verified
    s.19(2) bars ARE enforced: no coparcenary means -> inapplicable;
    remarriage -> inapplicable.
    """
    verdict, reason = _hama_gate(facts)
    if verdict == "inapplicable":
        return _disp("hama-19", "inapplicable", reason)
    if verdict == "needs_fact":
        return _disp("hama-19", "needs_fact", reason,
                     missing=("hama_applicable", "claimant_hindu"))
    if not proved_true(facts, "widowed_daughter_in_law_claim"):
        return _disp("hama-19", "inapplicable", "hama_s19_not_asked")
    if proved_true(facts, "remarried"):
        return _disp("hama-19", "inapplicable", "hama_s19_ceased_on_remarriage")
    if is_denied(facts, "father_in_law_coparcenary_means"):
        return _disp("hama-19", "inapplicable", "hama_s19_no_coparcenary_means")
    return _disp("hama-19", "conditional", "hama_s19_conditional_unverified_s19_1",
                 missing=("hama_s19_1_conditions_checked", "father_in_law_coparcenary_means"))


def hama_section_20(facts: dict[str, Any]) -> RemedyDisposition:
    """HAMA s.20 — maintenance of children and aged parents
    (operative text verified from India Code this session).

    Eligible for (a) a minor child (legitimate or illegitimate)
    claiming from father/mother, (b) an aged/infirm parent unable to
    maintain self from own earnings/property, or (c) an unmarried
    daughter unable to maintain herself. An adult child who can
    maintain self is inapplicable. This route runs in parallel with
    BNSS s.144 — no election bar applies here (contrast MWPSC s.12).
    """
    verdict, reason = _hama_gate(facts)
    if verdict == "inapplicable":
        return _disp("hama-20", "inapplicable", reason)
    if verdict == "needs_fact":
        return _disp("hama-20", "needs_fact", reason,
                     missing=("hama_applicable", "claimant_hindu"))
    if proved_true(facts, "child_maintenance_asked") and proved_true(facts, "minor_child"):
        if proved_true(facts, "respondent_is_parent"):
            return _disp("hama-20", "eligible", "hama_s20_minor_child_from_parent")
        return _disp("hama-20", "conditional", "hama_s20_respondent_not_parent",
                     missing=("respondent_is_parent",))
    if proved_true(facts, "aged_parent_maintenance_asked"):
        if proved_true(facts, "claimant_unable_to_maintain_self"):
            return _disp("hama-20", "eligible", "hama_s20_aged_parent_unable_to_maintain_self")
        return _disp("hama-20", "conditional", "hama_s20_parent_self_maintenance_unknown",
                     missing=("claimant_unable_to_maintain_self",))
    if proved_true(facts, "unmarried_daughter_maintenance_asked"):
        if proved_true(facts, "claimant_unable_to_maintain_self"):
            return _disp("hama-20", "eligible", "hama_s20_unmarried_daughter_unable_to_maintain_self")
        return _disp("hama-20", "conditional", "hama_s20_daughter_self_maintenance_unknown",
                     missing=("claimant_unable_to_maintain_self",))
    if proved_true(facts, "child_maintenance_asked") and not proved_true(facts, "minor_child"):
        return _disp("hama-20", "inapplicable", "hama_s20_child_not_minor")
    return _disp("hama-20", "inapplicable", "hama_s20_no_child_or_parent_claim")


def hama_section_21(facts: dict[str, Any]) -> RemedyDisposition:
    """HAMA s.21 — "dependants" defined (relatives of a deceased Hindu).
    Definitional gate for s.22: eligible when the claimant's category
    matches one of the nine verified categories; needs_fact when the
    category is unstated; inapplicable when the deceased was not a
    Hindu or the category does not match.
    """
    if not proved_true(facts, "deceased_hindu"):
        if is_denied(facts, "deceased_hindu"):
            return _disp("hama-21", "inapplicable", "hama_s21_deceased_not_hindu")
        return _disp("hama-21", "needs_fact", "hama_s21_deceased_unknown",
                     missing=("deceased_hindu",))
    category = _subject(facts, "hama_dependant_category")
    if category in HAMA_DEPENDANT_CATEGORIES:
        return _disp("hama-21", "eligible", f"hama_s21_dependant_{category}")
    if not category:
        return _disp("hama-21", "needs_fact", "hama_s21_category_unknown",
                     missing=("hama_dependant_category",))
    return _disp("hama-21", "inapplicable", "hama_s21_not_a_dependant_category")


def hama_section_22(facts: dict[str, Any]) -> RemedyDisposition:
    """HAMA s.22 — maintenance of dependants out of the estate of a
    deceased Hindu, from the heirs who took the estate.
    Requires the s.21 dependant status, heirs having inherited the
    estate, and the dependant having obtained no share in it.
    """
    dep = hama_section_21(facts)
    if dep.status == "inapplicable":
        return _disp("hama-22", "inapplicable", "hama_s22_not_a_dependant")
    if dep.status == "needs_fact":
        return _disp("hama-22", "needs_fact", "hama_s22_dependant_status_unknown",
                     missing=tuple(dep.missing_facts))
    if not proved_true(facts, "estate_inherited_by_heirs"):
        return _disp("hama-22", "conditional", "hama_s22_estate_unknown",
                     missing=("estate_inherited_by_heirs",))
    if is_denied(facts, "dependant_no_share_in_estate"):
        return _disp("hama-22", "inapplicable", "hama_s22_dependant_obtained_share")
    if proved_true(facts, "dependant_no_share_in_estate"):
        return _disp("hama-22", "eligible", "hama_s22_dependant_maintenance_from_estate")
    return _disp("hama-22", "conditional", "hama_s22_share_status_unknown",
                 missing=("dependant_no_share_in_estate",))


# ---------------------------------------------------------------------------
# Maintenance and Welfare of Parents and Senior Citizens Act, 2007
# — §§4, 5, 9, 12. Operative text NOT re-read this session (India Code
# fetch timed out); predicates encode only the coarse route shape and
# the §12 election, which already exists as a chat question in
# laya_chat_api.py (SENIOR_CITIZENS_QUESTION). No amount cap is
# asserted anywhere in this module (s.9 quantum unverified).
# ---------------------------------------------------------------------------

def mwpsc_section_4(facts: dict[str, Any]) -> RemedyDisposition:
    """MWPSC s.4 — maintenance of parents / senior citizens: a parent
    or senior citizen unable to maintain self may claim from a child /
    relative with sufficient means."""
    category = _subject(facts, "mwpsc_claimant_category")
    if category not in ("parent", "senior_citizen"):
        if not category:
            return _disp("mwpsc-4", "needs_fact", "mwpsc_s4_claimant_category_unknown",
                         missing=("mwpsc_claimant_category",))
        return _disp("mwpsc-4", "inapplicable", "mwpsc_s4_not_parent_or_senior_citizen")
    if not proved_true(facts, "claimant_unable_to_maintain_self"):
        return _disp("mwpsc-4", "conditional", "mwpsc_s4_self_maintenance_unknown",
                     missing=("claimant_unable_to_maintain_self",))
    if not proved_true(facts, "respondent_has_sufficient_means"):
        return _disp("mwpsc-4", "conditional", "mwpsc_s4_respondent_means_unknown",
                     missing=("respondent_has_sufficient_means",))
    return _disp("mwpsc-4", "eligible", f"mwpsc_s4_{category}_maintenance")


def mwpsc_section_5(facts: dict[str, Any]) -> RemedyDisposition:
    """MWPSC s.5 — application for maintenance to the Tribunal.
    Rides on the s.4 entitlement; eligible only when the entitlement
    facts hold and an application is asked for / filed."""
    ent = mwpsc_section_4(facts)
    if ent.status == "inapplicable":
        return _disp("mwpsc-5", "inapplicable", "mwpsc_s5_no_s4_entitlement")
    if ent.status in ("needs_fact", "conditional"):
        return _disp("mwpsc-5", "needs_fact", "mwpsc_s5_entitlement_unproved",
                     missing=tuple(ent.missing_facts))
    if proved_true(facts, "mwpsc_application_asked"):
        return _disp("mwpsc-5", "eligible", "mwpsc_s5_application_to_tribunal")
    return _disp("mwpsc-5", "needs_fact", "mwpsc_s5_application_not_asked",
                 missing=("mwpsc_application_asked",))


def mwpsc_section_9(facts: dict[str, Any]) -> RemedyDisposition:
    """MWPSC s.9 — order for maintenance by the Tribunal.
    CONDITIONAL-ONLY by design: the order is the Tribunal's
    discretion and the quantum / cap were not verified in this
    session, so no fact pattern can make this "eligible" here.
    """
    app = mwpsc_section_5(facts)
    if app.status == "inapplicable":
        return _disp("mwpsc-9", "inapplicable", "mwpsc_s9_no_application_route")
    if app.status in ("needs_fact", "conditional"):
        return _disp("mwpsc-9", "needs_fact", "mwpsc_s9_application_unproved",
                     missing=tuple(app.missing_facts))
    if proved_true(facts, "mwpsc_application_pending"):
        return _disp("mwpsc-9", "conditional", "mwpsc_s9_tribunal_order_discretionary",
                     missing=("tribunal_order_facts",))
    return _disp("mwpsc-9", "conditional", "mwpsc_s9_application_not_pending",
                 missing=("mwpsc_application_pending",))


def mwpsc_section_12(facts: dict[str, Any]) -> RemedyDisposition:
    """MWPSC s.12 — election: a claimant entitled under both this Act
    and BNSS s.144 (Chapter IX CrPC) must elect ONE forum, not both.

    Election made for this Act  -> eligible (route proceeds).
    Election made for BNSS s.144 -> inapplicable (route barred).
    Parallel BNSS claim + no election -> needs_fact (ask the question;
      the chat layer already asks it — SENIOR_CITIZENS_QUESTION).
    No parallel claim -> inapplicable (no election to make).
    """
    election = _subject(facts, "mwpsc_election")
    if election == "mwpsc":
        return _disp("mwpsc-12", "eligible", "mwpsc_s12_elected_mwpsc_forum")
    if election == "bnss_144":
        return _disp("mwpsc-12", "inapplicable", "mwpsc_s12_elected_bnss_forum")
    if proved_true(facts, "bnss_144_claim_parallel"):
        return _disp("mwpsc-12", "needs_fact", "mwpsc_s12_election_required",
                     missing=("mwpsc_election",))
    return _disp("mwpsc-12", "inapplicable", "mwpsc_s12_no_parallel_claim")


# ---------------------------------------------------------------------------
# Evaluator — runs every Lane 05 predicate over one typed-evidence dict.
# Optional `issues` (IssueEvidence dict) applies the roadmap §1
# acceptance rule: a denied issue cannot produce a positive disposition.
# ---------------------------------------------------------------------------

_PREDICATES: tuple[tuple[str, Any], ...] = (
    ("gwa-7", gwa_section_7),
    ("gwa-9", gwa_section_9),
    ("gwa-12", gwa_section_12),
    ("gwa-17", gwa_section_17),
    ("hmga-1956-s6", hmga_section_6),
    ("hmga-1956-s13", hmga_section_13),
    ("pwdva-21", pwdva_section_21),
    ("pwdva-23", pwdva_section_23),
    ("hama-18", hama_section_18),
    ("hama-19", hama_section_19),
    ("hama-20", hama_section_20),
    ("hama-21", hama_section_21),
    ("hama-22", hama_section_22),
    ("mwpsc-4", mwpsc_section_4),
    ("mwpsc-5", mwpsc_section_5),
    ("mwpsc-9", mwpsc_section_9),
    ("mwpsc-12", mwpsc_section_12),
)

_CUSTODY_SECTIONS = ("gwa-7", "gwa-9", "gwa-12", "gwa-17",
                     "hmga-1956-s6", "hmga-1956-s13", "pwdva-21")
_MAINTENANCE_SECTIONS = ("hama-18", "hama-19", "hama-20", "hama-21",
                         "hama-22", "mwpsc-4", "mwpsc-5", "mwpsc-9", "mwpsc-12")


def evaluate_v72_children(
    facts: dict[str, Any],
    issues: dict[str, Any] | None = None,
) -> dict[str, RemedyDisposition]:
    """Run all Lane 05 predicates. Returns {section_id: disposition}.

    If `issues` is given, a denied "custody" issue forces the custody
    sections inapplicable, a denied "maintenance" issue forces the
    maintenance sections inapplicable, and a denied "violence" issue
    forces pwdva-23 inapplicable (no prima facie domestic violence).
    """
    denied: set[str] = set()
    for name, ev in (issues or {}).items():
        intent = getattr(ev, "intent", None)
        if intent is None and isinstance(ev, dict):
            intent = ev.get("intent")
        if intent == "denied":
            denied.add(name)
    out: dict[str, RemedyDisposition] = {}
    for section_id, fn in _PREDICATES:
        disp = fn(facts)
        if disp.status in ("eligible", "conditional", "needs_fact"):
            if section_id in _CUSTODY_SECTIONS and "custody" in denied:
                disp = _disp(section_id, "inapplicable", "v72_custody_issue_denied")
            elif section_id in _MAINTENANCE_SECTIONS and "maintenance" in denied:
                disp = _disp(section_id, "inapplicable", "v72_maintenance_issue_denied")
            elif section_id == "pwdva-23" and "violence" in denied:
                disp = _disp(section_id, "inapplicable", "v72_violence_issue_denied")
        out[section_id] = disp
    return out

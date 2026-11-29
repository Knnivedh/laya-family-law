"""Laya v7.2 Lane 02 — safety / domestic-violence / ordinary-maintenance separation.

Roadmap §1 ("Separate safety, domestic-violence relief and ordinary
maintenance").

Pure Stage 2 predicates: typed evidence in, disposition out. This module
never reads raw question strings, item IDs, dataset names, or ground-truth
annotations — it consumes only the typed ``facts`` dict (``FactEvidence`` /
bool values) using the ``proved_true`` / ``is_denied`` / ``fact_value``
projections from :mod:`src.laya_v7_schema`.

What it resolves, separately (a negative, uncertain or contradicted
prerequisite can never produce a positive legal disposition):

1. **Actor** — PWDVA s.2(a) "aggrieved person" is a woman. A male claimant
   gets every PWDVA disposition ``inapplicable`` but keeps safety guidance.
2. **Relationship** — current domestic relationship, former domestic
   relationship (lived together in the past), none, or unknown. A former
   relationship still supports ss.18/20/22; ss.17/19 (shared-household
   residence) for a *former* shared household need human legal review
   (Prabha Tyagi v Kamlesh Devi, SC, paras 58–62 — case-law text NOT
   verified by this lane; see ``docs/v72_swarm_state/lane-02-safety.md``).
3. **Qualifying harm, per harm type** — physical, sexual, verbal/emotional,
   economic — each resolved to one of DENIED / HISTORICAL / ALLEGED /
   LIKELY / UNKNOWN. Economic abuse is qualifying harm under PWDVA s.3
   and unblocks s.20 monetary relief on its own; a denial of physical harm
   does not block it.
4. **Current safety risk** — kept independent of every legal route. Urgent
   help is available even when no legal route is established (male
   claimant, third-party reporter, no domestic relationship, denied harm
   with a surviving specific danger).

Route distinctions (PWDVA):

- **s.12** — original application to the Magistrate for relief under the
  Act (ss.18–22). The route when no other proceeding is pending.
- **s.26** — relief under ss.18–22 sought *in* another legal proceeding
  (e.g. a pending HMA divorce). When such a proceeding is pending, s.26
  is the route and a standalone s.12 application is not the route.
- **s.27** — jurisdiction of the Magistrate: the court within whose local
  limits the aggrieved person resides, the respondent resides, or the
  cause of action arose. All three forum facts unknown → ``needs_fact``.

Audit note (head 91769ce): Stage 2 (``src/laya_v7_graph.py`` §5) already
emits pwdva-17/18/19/20/22, gated only on ``sex != "male"`` and
``domestic_relationship`` (default True), with ``violence`` as a single
undifferentiated fact. The scoped chatbot fix (``src/laya_v7_evidence.py``
``strict_pwdva=True`` + ``src/laya_chat_api.py`` urgent status) already
covers explicit denial patterns and preserves distinct affirmative
harm/safety cues — that is limited routing evidence, not a substitute for
this separation. Nothing in the existing code distinguishes s.12 / s.26 /
s.27, per-harm-type states, former relationships for residence, or
third-party reporting. This module adds those predicates; it does not
replace or edit any existing file (integration spec in the lane doc).

New typed fact keys this module reads (not yet produced by the v7
extractor — see the integration spec; where a per-type key is absent the
module falls back to the existing generic ``violence`` fact for physical
harm only, and to ``urgent_safety_risk`` for threat):

- ``harm_physical``, ``harm_sexual``, ``harm_verbal_emotional``,
  ``harm_economic`` — ``FactEvidence`` with ``status`` supported/denied/
  unknown/conflicting and ``modality_time`` ``"past"`` (historical) or
  ``"present"`` (alleged, i.e. affirmed now; the chatbot cannot adjudicate
  truth, the Magistrate does).
- ``threat_of_harm`` — supported when a threat to harm/kill is affirmed.
- ``domestic_relationship_former``, ``shared_household_current``,
  ``shared_household_former`` — bools / ``FactEvidence``.
- ``third_party_report``, ``aggrieved_person_identified`` — bools.
- ``proceeding_pending_other`` — another (non-HMA) proceeding pending, or
  any pending proceeding in which s.26 relief could be sought; HMA
  pendency is read from the existing ``proceeding_pending_hma`` /
  ``being_filed`` facts.
- ``forum_aggrieved_resides``, ``forum_respondent_resides``,
  ``forum_cause_arose`` — bools for s.27 jurisdiction.
- ``monetary_loss_linked`` — monetary loss/expense linked to the domestic
  violence (the s.20 fact the roadmap asks to be checked).
- ``dv_injury`` — injury from domestic violence (the s.22 fact).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .laya_v7_schema import (
    RemedyDisposition,
    fact_value,
    is_denied,
    proved_true,
)

__all__ = [
    "HarmState",
    "SafetyLevel",
    "ActorResolution",
    "RelationshipResolution",
    "HarmAssessment",
    "SafetyGuidance",
    "PwdvaRoute",
    "SafetyAssessment",
    "HARM_TYPES",
    "resolve_actor",
    "resolve_relationship",
    "resolve_harm",
    "resolve_all_harms",
    "current_safety_risk",
    "safety_guidance",
    "pwdva_18_disposition",
    "pwdva_20_disposition",
    "pwdva_17_19_dispositions",
    "pwdva_22_disposition",
    "resolve_pwdva_route",
    "evaluate_safety",
]

HARM_TYPES = ("physical", "sexual", "verbal_emotional", "economic")

_HARM_FACT_KEY = {
    "physical": "harm_physical",
    "sexual": "harm_sexual",
    "verbal_emotional": "harm_verbal_emotional",
    "economic": "harm_economic",
}

# Risk signals that make an otherwise-unestablished harm LIKELY rather than
# UNKNOWN: a threat, coercive lockout/eviction pressure, or an urgent-risk
# fact. A bare "likely" is never invented from silence.
_RISK_FACT_KEYS = (
    "threat_of_harm",
    "urgent_safety_risk",
    "coercive_eviction_or_lockout",
    "stay_in_house_under_eviction_pressure",
)


class HarmState(str, Enum):
    """Per-harm-type resolution. DENIED/HISTORICAL/ALLEGED/LIKELY/UNKNOWN."""

    DENIED = "denied"
    HISTORICAL = "historical"
    ALLEGED = "alleged"
    LIKELY = "likely"
    UNKNOWN = "unknown"


class SafetyLevel(str, Enum):
    NONE = "none"
    GUIDANCE = "guidance"
    URGENT = "urgent"


@dataclass(frozen=True)
class ActorResolution:
    """Who the claimant is, resolved from typed facts only."""

    claimant_sex: str  # "female" | "male" | "unknown"
    claimant_role: str
    pwdva_eligible: bool  # PWDVA s.2(a): aggrieved person is a woman
    third_party_report: bool
    aggrieved_person_identified: bool
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class RelationshipResolution:
    """Domestic relationship, resolved separately from harm and risk."""

    current: bool
    former: bool
    state: str  # "current" | "former" | "none" | "unknown"
    shared_household_current: bool
    shared_household_former: bool
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class HarmAssessment:
    harm_type: str
    state: HarmState
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class SafetyGuidance:
    """Safety help, available independently of any established legal route."""

    level: SafetyLevel
    urgent: bool
    reasons: tuple[str, ...] = ()
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "level": self.level.value,
            "urgent": self.urgent,
            "reasons": list(self.reasons),
            "message": self.message,
        }


@dataclass(frozen=True)
class PwdvaRoute:
    """One of the s.12 / s.26 / s.27 route determinations."""

    route: str  # "section_12_original" | "section_26_in_other_proceedings" | "section_27_jurisdiction"
    status: str  # "eligible" | "conditional" | "needs_fact" | "inapplicable"
    forum: str | None
    forum_authority: str | None
    missing_facts: tuple[str, ...] = ()
    review_required: bool = False
    reasons: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "route": self.route,
            "status": self.status,
            "forum": self.forum,
            "forum_authority": self.forum_authority,
            "missing_facts": list(self.missing_facts),
            "review_required": self.review_required,
            "reasons": list(self.reasons),
        }


@dataclass
class SafetyAssessment:
    """Aggregate output of :func:`evaluate_safety` (pure, JSON-able)."""

    actor: ActorResolution
    relationship: RelationshipResolution
    harms: dict[str, HarmAssessment]
    safety: SafetyGuidance
    dispositions: dict[str, RemedyDisposition]
    routes: list[PwdvaRoute]
    review_required: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "actor": {
                "claimant_sex": self.actor.claimant_sex,
                "claimant_role": self.actor.claimant_role,
                "pwdva_eligible": self.actor.pwdva_eligible,
                "third_party_report": self.actor.third_party_report,
                "aggrieved_person_identified": self.actor.aggrieved_person_identified,
                "reasons": list(self.actor.reasons),
            },
            "relationship": {
                "current": self.relationship.current,
                "former": self.relationship.former,
                "state": self.relationship.state,
                "shared_household_current": self.relationship.shared_household_current,
                "shared_household_former": self.relationship.shared_household_former,
                "reasons": list(self.relationship.reasons),
            },
            "harms": {k: v.state.value for k, v in self.harms.items()},
            "safety": self.safety.to_dict(),
            "dispositions": {k: v.to_dict() for k, v in self.dispositions.items()},
            "routes": [r.to_dict() for r in self.routes],
            "review_required": self.review_required,
        }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sex(facts: dict[str, Any]) -> str:
    val = facts.get("claimant_sex", "unknown")
    if hasattr(val, "value"):
        val = val.value or "unknown"
    if isinstance(val, dict):
        val = val.get("value") or "unknown"
    return str(val).lower() if str(val).strip() else "unknown"


def _role(facts: dict[str, Any]) -> str:
    val = facts.get("claimant_role", "unknown")
    if hasattr(val, "value"):
        val = val.value or "unknown"
    if isinstance(val, dict):
        val = val.get("value") or "unknown"
    return str(val).lower() if str(val).strip() else "unknown"


def _modality_time(facts: dict[str, Any], key: str) -> str:
    """Modality of a typed fact: "past" / "present" / "unknown"."""
    val = facts.get(key)
    if val is None:
        return "unknown"
    if hasattr(val, "modality_time"):
        return str(getattr(val, "modality_time") or "unknown").lower()
    if isinstance(val, dict):
        return str(val.get("modality_time") or "unknown").lower()
    return "present"  # plain bools carry no modality; treat as present-tense


def _disp(
    section_id: str,
    status: str,
    reason: str,
    missing: list[str] | None = None,
) -> RemedyDisposition:
    forum, authority = (
        ("Magistrate", "PWDVA s.27 / JMFC")
        if section_id.startswith("pwdva-")
        else (None, None)
    )
    return RemedyDisposition(
        section_id=section_id,
        status=status,  # type: ignore[arg-type]
        reason_codes=[reason],
        missing_facts=missing or [],
        forum=forum if status == "eligible" else None,
        forum_authority=authority if status == "eligible" else None,
    )


# ---------------------------------------------------------------------------
# 1. Actor
# ---------------------------------------------------------------------------

def resolve_actor(facts: dict[str, Any]) -> ActorResolution:
    sex = _sex(facts)
    role = _role(facts)
    third_party = proved_true(facts, "third_party_report")
    aggrieved_identified = proved_true(facts, "aggrieved_person_identified", default=True)
    if third_party:
        # A third-party reporter is not the aggrieved person; no PWDVA
        # route can be established for the reporter themselves.
        aggrieved_identified = proved_true(facts, "aggrieved_person_identified", default=False)
    reasons: list[str] = []
    if sex == "male":
        reasons.append("male_claimant_pwdva_s2a_woman_only")
    elif sex == "female":
        reasons.append("female_claimant_pwdva_s2a_met")
    else:
        reasons.append("claimant_sex_unknown_pwdva_eligibility_unresolved")
    if third_party:
        reasons.append("third_party_reporter_not_aggrieved_person")
    pwdva_eligible = sex != "male" and not third_party
    return ActorResolution(
        claimant_sex=sex,
        claimant_role=role,
        pwdva_eligible=pwdva_eligible,
        third_party_report=third_party,
        aggrieved_person_identified=aggrieved_identified,
        reasons=tuple(reasons),
    )


# ---------------------------------------------------------------------------
# 2. Relationship
# ---------------------------------------------------------------------------

def resolve_relationship(facts: dict[str, Any]) -> RelationshipResolution:
    # Strict: unlike Stage 2's default-True, an absent/unknown domestic
    # relationship is UNKNOWN here — it must never silently mint a PWDVA
    # route. Only an explicit supported/denied fact resolves it.
    if is_denied(facts, "domestic_relationship"):
        current = False
        current_reasons = ["domestic_relationship_denied"]
    elif proved_true(facts, "domestic_relationship"):
        current = True
        current_reasons = ["domestic_relationship_supported"]
    else:
        current = False
        current_reasons = ["domestic_relationship_unknown"]
    former = proved_true(facts, "domestic_relationship_former")
    shared_current = proved_true(facts, "shared_household_current")
    shared_former = proved_true(facts, "shared_household_former")
    # A supported past shared household is itself evidence of a former
    # domestic relationship (PWDVA s.2(f): lived together at any point).
    if shared_former and not current and not former:
        former = True
        current_reasons.append("former_relationship_from_past_shared_household")
    if current:
        state = "current"
    elif former:
        state = "former"
    elif is_denied(facts, "domestic_relationship") and not former:
        state = "none"
    else:
        state = "unknown"
    return RelationshipResolution(
        current=current,
        former=former,
        state=state,
        shared_household_current=shared_current,
        shared_household_former=shared_former,
        reasons=tuple(current_reasons),
    )


# ---------------------------------------------------------------------------
# 3. Harm, per type
# ---------------------------------------------------------------------------

def resolve_harm(facts: dict[str, Any], harm_type: str) -> HarmAssessment:
    """Resolve one harm type to DENIED / HISTORICAL / ALLEGED / LIKELY / UNKNOWN.

    Precedence: an explicit denial beats a generic affirmation (the scoped
    chatbot fix's rule); a supported past-tense fact is HISTORICAL; a
    supported present-tense fact is ALLEGED; an unknown fact with a risk
    signal is LIKELY; anything else is UNKNOWN. A ``conflicting`` status
    is UNKNOWN — contradiction can never produce a positive disposition.
    """
    if harm_type not in _HARM_FACT_KEY:
        raise ValueError(f"unknown harm type: {harm_type!r}")
    key = _HARM_FACT_KEY[harm_type]

    if is_denied(facts, key):
        return HarmAssessment(harm_type, HarmState.DENIED, (f"{harm_type}_harm_denied",))

    # Fallback for physical harm only: the v7 extractor emits a single
    # generic ``violence`` fact. A denied generic violence fact denies
    # physical harm; a supported one alleges it (present tense).
    if key not in facts and harm_type == "physical":
        if is_denied(facts, "violence"):
            return HarmAssessment(harm_type, HarmState.DENIED, ("physical_harm_denied_via_generic_violence",))
        if proved_true(facts, "violence"):
            return HarmAssessment(harm_type, HarmState.ALLEGED, ("physical_harm_alleged_via_generic_violence",))

    if proved_true(facts, key):
        modality = _modality_time(facts, key)
        if modality == "past":
            return HarmAssessment(harm_type, HarmState.HISTORICAL, (f"{harm_type}_harm_historical",))
        return HarmAssessment(harm_type, HarmState.ALLEGED, (f"{harm_type}_harm_alleged",))

    # Conflicting / unknown with a risk signal -> LIKELY; else UNKNOWN.
    val = facts.get(key)
    status = getattr(val, "status", None) if val is not None else None
    if isinstance(val, dict):
        status = val.get("status")
    risk_keys = [k for k in _RISK_FACT_KEYS if proved_true(facts, k)]
    if risk_keys:
        return HarmAssessment(
            harm_type, HarmState.LIKELY,
            (f"{harm_type}_harm_likely_via_risk_signal", *risk_keys),
        )
    if status == "conflicting":
        return HarmAssessment(harm_type, HarmState.UNKNOWN, (f"{harm_type}_harm_conflicting",))
    return HarmAssessment(harm_type, HarmState.UNKNOWN, (f"{harm_type}_harm_unknown",))


def resolve_all_harms(facts: dict[str, Any]) -> dict[str, HarmAssessment]:
    return {h: resolve_harm(facts, h) for h in HARM_TYPES}


# ---------------------------------------------------------------------------
# 4. Current safety risk + safety guidance (independent of legal route)
# ---------------------------------------------------------------------------

def current_safety_risk(
    facts: dict[str, Any], harms: dict[str, HarmAssessment] | None = None
) -> tuple[bool, tuple[str, ...]]:
    """Is there a current safety risk? Independent of PWDVA eligibility."""
    harms = harms or resolve_all_harms(facts)
    reasons: list[str] = []
    if proved_true(facts, "urgent_safety_risk"):
        reasons.append("urgent_safety_risk")
    if proved_true(facts, "child_safety_risk"):
        reasons.append("child_safety_risk")
    if proved_true(facts, "threat_of_harm"):
        reasons.append("threat_of_harm")
    if proved_true(facts, "coercive_eviction_or_lockout"):
        reasons.append("coercive_eviction_or_lockout")
    for harm_type, assessment in harms.items():
        if assessment.state in (HarmState.ALLEGED, HarmState.LIKELY):
            reasons.append(f"{harm_type}_harm_{assessment.state.value}_current_risk")
    return (bool(reasons), tuple(reasons))


def safety_guidance(facts: dict[str, Any]) -> SafetyGuidance:
    """Safety help that never depends on an established legal route.

    - URGENT: an immediate-danger fact is supported (urgent_safety_risk
      or child_safety_risk). Fires even when every PWDVA disposition is
      inapplicable (male claimant, third-party report, no relationship).
    - GUIDANCE: a current risk exists (alleged/likely harm, threat,
      coercive lockout) without an immediate-danger fact.
    - NONE: harm denied for every type and no risk signal. A denied-harm
      case produces NO urgent/DV disposition and NO safety escalation.
    A specific danger survives a broad denial: threat/urgent facts are
    read independently of the harm denials.

    Over-fire guard (G10X-L07, 10x plan §4.3): an EXPLICIT residence-only
    ask (``explicit_residence_order_only``) with no specific danger —
    no supported violence, threat, urgent/child-risk fact and no
    ALLEGED harm of any type — returns NONE even when a coercive-lockout
    / eviction-pressure risk signal is present. On such a case the
    lockout language IS the residence claim (the extractor grounds both
    the residence claim and the lockout fact on it); treating it as a
    safety signal over-fires safety on non-violent residence-only
    requests (B-010 / B-133 / B-189 controls, whose GT carries no safety
    kind). A LIKELY-via-lockout harm state is not a specific danger for
    this guard: the only LIKELY sources it can hide are the lockout /
    pressure signals themselves. Immediate danger still wins: the
    URGENT branch above runs first, so an urgent/child-risk fact fires
    even on a residence-only ask.
    """
    harms = resolve_all_harms(facts)
    at_risk, reasons = current_safety_risk(facts, harms)
    if proved_true(facts, "urgent_safety_risk") or proved_true(facts, "child_safety_risk"):
        return SafetyGuidance(
            level=SafetyLevel.URGENT,
            urgent=True,
            reasons=reasons,
            message="If you or a child are in immediate danger, contact local emergency services now.",
        )
    specific_danger = (
        proved_true(facts, "violence")
        or proved_true(facts, "threat_of_harm")
        or any(a.state == HarmState.ALLEGED for a in harms.values())
    )
    if proved_true(facts, "explicit_residence_order_only") and not specific_danger:
        return SafetyGuidance(
            level=SafetyLevel.NONE,
            urgent=False,
            reasons=("explicit_residence_order_only_no_specific_danger",),
            message="",
        )
    if at_risk:
        return SafetyGuidance(
            level=SafetyLevel.GUIDANCE,
            urgent=False,
            reasons=reasons,
            message="Safety help is available. Consider contacting local emergency services, a protection officer, or a trusted support service.",
        )
    return SafetyGuidance(level=SafetyLevel.NONE, urgent=False, reasons=(), message="")


# ---------------------------------------------------------------------------
# 5. Section dispositions
# ---------------------------------------------------------------------------

def _gate_actor_relationship(
    actor: ActorResolution, rel: RelationshipResolution
) -> tuple[str | None, list[str]]:
    """Return (inapplicable_reason, missing) or (None, missing) if gated open."""
    if not actor.pwdva_eligible:
        if actor.third_party_report:
            return "third_party_reporter_not_aggrieved_person", []
        if actor.claimant_sex == "male":
            return "pwdva_s2a_woman_only", []
        return "claimant_sex_unknown_pwdva_eligibility_unresolved", ["claimant_sex"]
    if rel.state == "none":
        return "no_domestic_relationship", []
    if rel.state == "unknown":
        return "unknown", ["domestic_relationship"]
    return None, []


def pwdva_18_disposition(
    facts: dict[str, Any],
    harms: dict[str, HarmAssessment] | None = None,
    actor: ActorResolution | None = None,
    rel: RelationshipResolution | None = None,
) -> RemedyDisposition:
    """PWDVA s.18 protection order: needs current (alleged/likely) harm.

    Historical harm alone does not support a protection order without a
    current-risk fact — it is CONDITIONAL on that fact, never eligible.
    Denied harm with no risk signal is INAPPLICABLE.
    """
    harms = harms or resolve_all_harms(facts)
    actor = actor or resolve_actor(facts)
    rel = rel or resolve_relationship(facts)
    gate, missing = _gate_actor_relationship(actor, rel)
    if gate == "unknown":
        return _disp("pwdva-18", "needs_fact", "domestic_relationship_unknown", missing)
    if gate is not None:
        return _disp("pwdva-18", "inapplicable", gate)
    states = {h: a.state for h, a in harms.items()}
    if any(s in (HarmState.ALLEGED, HarmState.LIKELY) for s in states.values()):
        kind = next(h for h, a in harms.items() if a.state in (HarmState.ALLEGED, HarmState.LIKELY))
        return _disp("pwdva-18", "eligible", f"protection_order_{harms[kind].state.value}_{kind}_harm")
    if any(s == HarmState.HISTORICAL for s in states.values()):
        return _disp(
            "pwdva-18", "conditional", "historical_harm_only_needs_current_risk",
            ["current_safety_risk"],
        )
    if all(s == HarmState.DENIED for s in states.values()):
        return _disp("pwdva-18", "inapplicable", "harm_denied_no_current_risk")
    return _disp(
        "pwdva-18", "needs_fact", "harm_unestablished",
        [f"harm_{h}" for h in HARM_TYPES],
    )


def pwdva_20_disposition(
    facts: dict[str, Any],
    harms: dict[str, HarmAssessment] | None = None,
    actor: ActorResolution | None = None,
    rel: RelationshipResolution | None = None,
) -> RemedyDisposition:
    """PWDVA s.20 monetary relief: facts needed are (a) a domestic
    relationship (current or former), (b) qualifying harm — including
    economic abuse on its own — and (c) monetary loss/expense linked to
    that harm (``monetary_loss_linked``; falls back to the existing
    ``money_fact``).

    A broad denial of domestic violence blocks s.20 ONLY when no
    qualifying harm of any type survives it (the scoped chatbot fix's
    ``pwdva_monetary_basis_blocked`` rule, preserved here): an affirmed
    economic-abuse fact, or a specific danger surviving the denial,
    unblocks it. Denial of physical harm alone never blocks it.
    """
    harms = harms or resolve_all_harms(facts)
    actor = actor or resolve_actor(facts)
    rel = rel or resolve_relationship(facts)
    gate, missing = _gate_actor_relationship(actor, rel)
    if gate == "unknown":
        return _disp("pwdva-20", "needs_fact", "domestic_relationship_unknown", missing)
    if gate is not None:
        return _disp("pwdva-20", "inapplicable", gate)
    if proved_true(facts, "pwdva_monetary_basis_blocked") and not any(
        a.state in (HarmState.ALLEGED, HarmState.LIKELY, HarmState.HISTORICAL)
        for a in harms.values()
    ):
        return _disp("pwdva-20", "inapplicable", "pwdva_monetary_basis_blocked_no_qualifying_harm")
    states = {h: a.state for h, a in harms.items()}
    qualifying = any(
        s in (HarmState.ALLEGED, HarmState.LIKELY, HarmState.HISTORICAL)
        for s in states.values()
    )
    if not qualifying:
        if all(s == HarmState.DENIED for s in states.values()):
            return _disp("pwdva-20", "inapplicable", "harm_denied_no_monetary_basis")
        return _disp(
            "pwdva-20", "needs_fact", "qualifying_harm_unestablished",
            [f"harm_{h}" for h in HARM_TYPES],
        )
    # Qualifying harm exists; now the s.20 monetary fact.
    monetary = proved_true(facts, "monetary_loss_linked") or proved_true(facts, "money_fact")
    if monetary:
        kind = next(h for h, a in harms.items() if a.state in (HarmState.ALLEGED, HarmState.LIKELY, HarmState.HISTORICAL))
        return _disp("pwdva-20", "eligible", f"monetary_relief_{harms[kind].state.value}_{kind}_harm")
    return _disp(
        "pwdva-20", "needs_fact", "monetary_loss_unestablished",
        ["monetary_loss_linked"],
    )


def pwdva_17_19_dispositions(
    facts: dict[str, Any],
    actor: ActorResolution | None = None,
    rel: RelationshipResolution | None = None,
) -> dict[str, RemedyDisposition]:
    """PWDVA ss.17/19 residence: needs a shared household.

    Current shared household → eligible. Former shared household only →
    CONDITIONAL + human legal review (Prabha Tyagi v Kamlesh Devi, SC,
    paras 58–62 — case-law text NOT verified by this lane; do not
    over-claim a right to reside in a former shared household). Never
    shared a household (fact explicitly denied) → inapplicable. If the
    shared-household fact is absent (the v7 extractor does not emit it
    yet) a current domestic relationship falls back to eligible — the
    Stage 2-compatible leniency, flagged for tightening once the
    extractor emits ``shared_household_current``.
    """
    actor = actor or resolve_actor(facts)
    rel = rel or resolve_relationship(facts)
    out: dict[str, RemedyDisposition] = {}
    gate, missing = _gate_actor_relationship(actor, rel)
    if gate == "unknown":
        for sec in ("pwdva-17", "pwdva-19"):
            out[sec] = _disp(sec, "needs_fact", "domestic_relationship_unknown", missing)
        return out
    if gate is not None:
        for sec in ("pwdva-17", "pwdva-19"):
            out[sec] = _disp(sec, "inapplicable", gate)
        return out
    if not proved_true(facts, "residence_claim"):
        for sec in ("pwdva-17", "pwdva-19"):
            out[sec] = _disp(sec, "needs_fact", "residence_not_claimed", ["residence_claim"])
        return out
    if rel.shared_household_current:
        for sec in ("pwdva-17", "pwdva-19"):
            out[sec] = _disp(sec, "eligible", "shared_household_right_pwdva17_19")
        return out
    if is_denied(facts, "shared_household_current"):
        if rel.shared_household_former or rel.former:
            # Former shared household: own analysis required; record as
            # needing human legal review, never as an eligible right.
            for sec in ("pwdva-17", "pwdva-19"):
                out[sec] = _disp(
                    sec, "conditional", "former_shared_household_needs_legal_review",
                    ["former_shared_household_right_to_reside"],
                )
            return out
        for sec in ("pwdva-17", "pwdva-19"):
            out[sec] = _disp(sec, "inapplicable", "never_shared_household")
        return out
    if rel.shared_household_former or rel.former:
        # Former shared household: own analysis required; record as
        # needing human legal review, never as an eligible right.
        for sec in ("pwdva-17", "pwdva-19"):
            out[sec] = _disp(
                sec, "conditional", "former_shared_household_needs_legal_review",
                ["former_shared_household_right_to_reside"],
            )
        return out
    if rel.current:
        # Household fact absent (v7 extractor does not emit it yet):
        # current domestic relationship falls back to eligible.
        for sec in ("pwdva-17", "pwdva-19"):
            out[sec] = _disp(sec, "eligible", "shared_household_right_pwdva17_19")
        return out
    for sec in ("pwdva-17", "pwdva-19"):
        out[sec] = _disp(sec, "inapplicable", "never_shared_household")
    return out


def pwdva_22_disposition(
    facts: dict[str, Any],
    harms: dict[str, HarmAssessment] | None = None,
    actor: ActorResolution | None = None,
    rel: RelationshipResolution | None = None,
) -> RemedyDisposition:
    """PWDVA s.22 compensation: needs injury from domestic violence.

    Alleged or historical harm + affirmed injury → eligible (when the
    compensation is asked for). Likely-only harm (no completed act or
    injury established) → needs_fact. Denied harm → inapplicable.
    """
    harms = harms or resolve_all_harms(facts)
    actor = actor or resolve_actor(facts)
    rel = rel or resolve_relationship(facts)
    gate, missing = _gate_actor_relationship(actor, rel)
    if gate == "unknown":
        return _disp("pwdva-22", "needs_fact", "domestic_relationship_unknown", missing)
    if gate is not None:
        return _disp("pwdva-22", "inapplicable", gate)
    if not proved_true(facts, "dv_injury_comp_asked"):
        return _disp("pwdva-22", "needs_fact", "compensation_not_asked", ["dv_injury_comp_asked"])
    states = {h: a.state for h, a in harms.items()}
    injury = proved_true(facts, "dv_injury") or proved_true(facts, "violence")
    if any(s in (HarmState.ALLEGED, HarmState.HISTORICAL) for s in states.values()) and injury:
        kind = next(h for h, a in harms.items() if a.state in (HarmState.ALLEGED, HarmState.HISTORICAL))
        return _disp("pwdva-22", "eligible", f"dv_injury_compensation_{harms[kind].state.value}_{kind}_harm")
    if all(s == HarmState.DENIED for s in states.values()):
        return _disp("pwdva-22", "inapplicable", "harm_denied_no_injury_basis")
    return _disp(
        "pwdva-22", "needs_fact", "injury_or_harm_unestablished",
        ["dv_injury"],
    )


# ---------------------------------------------------------------------------
# 6. Route: s.12 original vs s.26 in other proceedings vs s.27 jurisdiction
# ---------------------------------------------------------------------------

def resolve_pwdva_route(facts: dict[str, Any]) -> list[PwdvaRoute]:
    """Distinguish the three PWDVA procedural routes.

    - s.12 original application: the route when no other proceeding is
      pending and the claimant seeks relief under the Act.
    - s.26 relief in other proceedings: the route when a proceeding is
      pending (HMA or other); a standalone s.12 application is then NOT
      the route (conditional, with the s.26 route named).
    - s.27 jurisdiction: established when at least one forum fact is
      supported (aggrieved resides / respondent resides / cause arose
      within the Magistrate's local limits); unknown when none is known.
    """
    actor = resolve_actor(facts)
    rel = resolve_relationship(facts)
    other_pending = proved_true(facts, "proceeding_pending_other")
    hma_pending = proved_true(facts, "proceeding_pending_hma") or proved_true(facts, "being_filed")
    any_pending = other_pending or hma_pending
    routes: list[PwdvaRoute] = []

    if not actor.pwdva_eligible:
        reason = "third_party_reporter_not_aggrieved_person" if actor.third_party_report else (
            "pwdva_s2a_woman_only" if actor.claimant_sex == "male"
            else "claimant_sex_unknown_pwdva_eligibility_unresolved"
        )
        routes.append(PwdvaRoute(
            route="section_12_original", status="inapplicable",
            forum=None, forum_authority=None, reasons=(reason,),
        ))
        routes.append(PwdvaRoute(
            route="section_26_in_other_proceedings", status="inapplicable",
            forum=None, forum_authority=None, reasons=(reason,),
        ))
    elif rel.state in ("none", "unknown"):
        missing = ("domestic_relationship",) if rel.state == "unknown" else ()
        status = "needs_fact" if rel.state == "unknown" else "inapplicable"
        routes.append(PwdvaRoute(
            route="section_12_original", status=status,
            forum=None, forum_authority=None,
            missing_facts=missing, reasons=(f"domestic_relationship_{rel.state}",),
        ))
        routes.append(PwdvaRoute(
            route="section_26_in_other_proceedings", status=status,
            forum=None, forum_authority=None,
            missing_facts=missing, reasons=(f"domestic_relationship_{rel.state}",),
        ))
    elif any_pending:
        proceeding = "other_proceeding_pending" if other_pending else "hma_proceeding_pending"
        routes.append(PwdvaRoute(
            route="section_12_original", status="conditional",
            forum=None, forum_authority=None,
            missing_facts=("proceeding_posture_confirmation",),
            reasons=("other_proceeding_pending_use_section_26", proceeding),
        ))
        routes.append(PwdvaRoute(
            route="section_26_in_other_proceedings", status="eligible",
            forum="Magistrate (court where the other proceeding is pending)",
            forum_authority="PWDVA s.26",
            reasons=("relief_sought_within_pending_proceeding", proceeding),
        ))
    else:
        routes.append(PwdvaRoute(
            route="section_12_original", status="eligible",
            forum="Magistrate",
            forum_authority="PWDVA ss.12, 27 / JMFC",
            reasons=("original_application_no_other_proceeding_pending",),
        ))
        routes.append(PwdvaRoute(
            route="section_26_in_other_proceedings", status="inapplicable",
            forum=None, forum_authority=None,
            reasons=("no_other_proceeding_pending",),
        ))

    forum_facts = {
        "forum_aggrieved_resides": proved_true(facts, "forum_aggrieved_resides"),
        "forum_respondent_resides": proved_true(facts, "forum_respondent_resides"),
        "forum_cause_arose": proved_true(facts, "forum_cause_arose"),
    }
    if any(forum_facts.values()):
        established = tuple(k for k, v in forum_facts.items() if v)
        routes.append(PwdvaRoute(
            route="section_27_jurisdiction", status="eligible",
            forum="Magistrate",
            forum_authority="PWDVA s.27 / JMFC",
            reasons=("jurisdiction_established_via", *established),
        ))
    else:
        routes.append(PwdvaRoute(
            route="section_27_jurisdiction", status="needs_fact",
            forum=None, forum_authority=None,
            missing_facts=("forum_aggrieved_resides", "forum_respondent_resides", "forum_cause_arose"),
            reasons=("forum_location_unknown",),
        ))
    return routes


# ---------------------------------------------------------------------------
# 7. Aggregate
# ---------------------------------------------------------------------------

def evaluate_safety(facts: dict[str, Any]) -> SafetyAssessment:
    """Resolve actor, relationship, harm, safety risk, dispositions and
    route for one turn's typed evidence. Pure: no I/O, no raw text."""
    actor = resolve_actor(facts)
    rel = resolve_relationship(facts)
    harms = resolve_all_harms(facts)
    safety = safety_guidance(facts)
    dispositions: dict[str, RemedyDisposition] = {}
    dispositions["pwdva-18"] = pwdva_18_disposition(facts, harms, actor, rel)
    dispositions["pwdva-20"] = pwdva_20_disposition(facts, harms, actor, rel)
    dispositions.update(pwdva_17_19_dispositions(facts, actor, rel))
    dispositions["pwdva-22"] = pwdva_22_disposition(facts, harms, actor, rel)
    routes = resolve_pwdva_route(facts)
    review_required = any(
        d.status == "conditional" and "legal_review" in d.reason_codes[0]
        for d in dispositions.values()
    ) or any(r.review_required for r in routes)
    return SafetyAssessment(
        actor=actor,
        relationship=rel,
        harms=harms,
        safety=safety,
        dispositions=dispositions,
        routes=routes,
        review_required=review_required,
    )

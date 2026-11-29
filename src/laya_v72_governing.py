"""LAYA v7.2 Lane 01 — Governing Act, forum, HMA s.10 and HMA s.13A predicates.

Roadmap scope: ``docs/family-law-coverage-roadmap.md`` §1 "Governing Act and
forum" and the "Executable coverage" HMA §10 paragraph.

Stage 2 contract (same as ``src/laya_v7_graph.py``): every predicate here is
pure — typed evidence in, disposition out. No predicate reads raw question
strings, item IDs, dataset names, or ground-truth annotations. Facts follow
``src/laya_v7_schema.py`` conventions (``FactEvidence`` with status
supported / denied / unknown / conflicting, plain bools, or the tri-state
strings ``"supported"`` / ``"denied"`` / ``"unknown"``); ``"unknown"`` is
never coerced to True (``proved_true`` / ``fact_value`` / ``is_denied``).

Typed unknown state (roadmap §1 acceptance): a negative, uncertain or
contradicted prerequisite must never produce a positive legal disposition.
``governing_gate`` / ``unknown_prerequisites`` are the enforcement points:
callers must treat a non-empty missing list as a block on emitting a
positive (``eligible``) disposition for the route that needs that fact.

Fact keys consumed (all optional; absent == unknown unless noted):

Governing Act
  ``governing_act``            FactEvidence/``str`` value in
                               {"hma", "sma", "muslim", "christian",
                               "parsi", "foreign"}; status supported /
                               unknown / conflicting. Absent: falls back to
                               ``judicial_separation_act`` (the existing
                               Stage 2 key) and then to ``marriage_record_act``
                               when ``marriage_record_present`` is supported.
  ``governing_act_confirmed``  supported == the governing Act has been
                               confirmed (record, court papers, or an
                               explicit user confirmation). A supported
                               marriage record naming the Act also counts
                               as confirmation (see ``governing_act_confirmed``).
  ``governing_act_conflict``   supported == contradictory governing-law
                               statements are on record.
  ``marriage_record_present``  supported / denied / unknown.
  ``marriage_record_act``      Act named by the marriage record, same values
                               as ``governing_act``.
  ``dates_conflicting``        supported == the dates on record conflict.
  ``location_checked``         supported == the territorially relevant
                               location has been checked.
  ``location_sufficient``      supported == a territorially relevant place
                               (see forum facts) is established.

Forum (HMA s.19 / SMA s.31 / FCA ss.3, 7, 8)
  ``forum_place_marriage``          supported == marriage solemnised here.
  ``forum_place_residence``         supported == a spouse resides here.
  ``forum_place_last_resided``      supported == spouses last resided together here.
  ``family_court_established``     supported / denied / unknown for the place.
  ``proceeding_pending`` / ``proceeding_pending_hma``  supported == a
                               matrimonial proceeding is pending.
  ``pending_proceeding_act``        Act of the pending proceeding ("hma"/"sma").

Judicial separation (HMA s.10 / SMA s.23)
  ``judicial_separation_requested`` supported / denied / unknown — the
                               affirmative request for a separation decree.
  ``judicial_separation_only``      supported == separation only, no divorce.
  ``judicial_separation_act``       existing Stage 2 key, "hma" / "sma".
  ``divorce_asked``                 supported == divorce expressly asked.
  ``separation_grounds_stated``    supported == at least one statutory
                               ground has been stated. Unstated grounds do
                               NOT block the route: the disposition stays
                               eligible with the reason code
                               ``grounds_conditional`` (conditional language
                               around statutory grounds, per the roadmap).

Alternate relief (HMA s.13A)
  ``alternate_relief_requested``    supported == alternate relief asked for
                               inside a divorce proceeding.
  ``proceeding_pending_hma``        supported == an HMA proceeding is pending.

Review status: NONE of the operative statutory text in this module was
verified against the Gazette / India Code text in this lane — the roadmap
cites the official sources, but the lane did not read the operative text.
Every route in ``routes-lane-01.json`` is therefore marked
``"unreviewed — needs human legal review"``. Do not mark a route reviewed
until a human legal reviewer has checked the cited source text.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from .laya_v7_schema import (
    RemedyDisposition,
    fact_value,
    is_denied,
    proved_true,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

GOVERNING_ACTS = ("hma", "sma", "muslim", "christian", "parsi", "foreign")
HMA_SMA_ACTS = ("hma", "sma")

#: Section IDs this lane can emit as Stage 2 dispositions. ``hma-13a`` is
#: NEW (no Stage 2 disposition, graph node, or prose template exists yet —
#: see the integration spec in docs/v72_swarm_state/lane-01-governing.md).
JUDICIAL_SEPARATION_SECTIONS = {"hma": "hma-10", "sma": "sma-23"}
ALTERNATE_RELIEF_SECTION = "hma-13a"

#: HMA sections whose forum is governed by HMA s.19 (via FCA ss.7-8 where a
#: Family Court is established). SMA s.23 is governed by SMA s.31.
HMA_SECTIONS = frozenset({
    "hma-9", "hma-10", "hma-13", "hma-13a", "hma-13b",
    "hma-24", "hma-25", "hma-26", "hma-27",
})
SMA_SECTIONS = frozenset({"sma-23"})

#: Sections the Family Courts Act 1984 s.7(1) routes to the Family Court
#: where one is established (mirrors FAMILY_COURT_SECTIONS in
#: laya_v7_graph.py, plus the s.10/s.23 separation sections that the
#: existing SECTION_FORUM_AUTHORITY already maps to the separation forum).
FCA_COVERED_SECTIONS = frozenset({
    "hma-9", "hma-10", "hma-13", "hma-13a", "hma-13b",
    "hma-24", "hma-25", "hma-26", "hma-27",
    "sma-23", "gwa-1890", "hmga-1956-s6", "welfare-principle",
})

#: PWDVA / BNSS maintenance forum note already in Stage 2: FCA s.7(2)(a)
#: gives the Family Court JMFC maintenance jurisdiction where established.
#: Kept here only so the dispatcher can name the authority; the Magistrate
#: routing itself is unchanged and owned by existing Stage 2 code.

GoverningActState = Literal["hma", "sma", "other", "unknown", "conflicting"]
ForumStatus = Literal["eligible", "conditional", "needs_fact", "inapplicable"]


@dataclass
class ForumDetermination:
    """A forum determination under HMA s.19 / SMA s.31 / FCA ss.3, 7, 8.

    This is NOT a remedy disposition and must never be added to
    ``kept_statutory_ids``. ``forum`` is None unless the determination is
    positive (eligible / conditional with a named forum).
    """

    section_id: str
    status: ForumStatus
    forum: str | None = None
    forum_authority: str | None = None
    reason_codes: list[str] = field(default_factory=list)
    missing_facts: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Helpers (typed evidence only)
# ---------------------------------------------------------------------------

def _act_value(facts: dict[str, Any], key: str) -> str | None:
    """Read an Act enum value without coercing unknown/denied to a value."""
    val = fact_value(facts, key, default=None)
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in GOVERNING_ACTS:
            return norm
    return None


def _issue_requested(issues: Any, name: str) -> bool | None:
    """Tri-state issue intent: True requested, False denied, None other/absent.

    Accepts the same shapes Stage 2 accepts (set/list of names, dict of
    IssueEvidence/bool/dict). Never reads raw text.
    """
    if issues is None:
        return None
    if isinstance(issues, (set, list, tuple)):
        for item in issues:
            if isinstance(item, str) and item == name:
                return True
            if hasattr(item, "issue") and getattr(item, "issue") == name:
                return getattr(item, "intent", None) == "requested"
        return None
    if isinstance(issues, dict):
        ev = issues.get(name)
        if ev is None:
            return None
        if isinstance(ev, bool):
            return ev
        if hasattr(ev, "intent"):
            intent = getattr(ev, "intent")
            if intent == "requested":
                return True
            if intent == "denied":
                return False
            return None
        if isinstance(ev, dict):
            intent = ev.get("intent")
            if intent == "requested":
                return True
            if intent == "denied":
                return False
            return None
    return None


def _disp(section_id: str, status: str, reason: str,
          missing: list[str] | None = None,
          forum: str | None = None,
          authority: str | None = None) -> RemedyDisposition:
    return RemedyDisposition(
        section_id=section_id,
        status=status,  # type: ignore[arg-type]
        reason_codes=[reason],
        missing_facts=missing or [],
        forum=forum if status == "eligible" else None,
        forum_authority=authority if status == "eligible" else None,
    )


# ---------------------------------------------------------------------------
# Governing Act — typed unknown state
# ---------------------------------------------------------------------------

def governing_act_state(facts: dict[str, Any]) -> GoverningActState:
    """Resolve the governing marriage Act from typed evidence only.

    Precedence: an explicit conflict flag, then a supported ``governing_act``
    value, then the existing ``judicial_separation_act`` key, then the Act
    named by a supported marriage record. Anything else is ``"unknown"``;
    a non-HMA/non-SMA Act collapses to ``"other"`` (its own regime — Lane 06
    scope — never HMA by analogy).
    """
    if proved_true(facts, "governing_act_conflict"):
        return "conflicting"
    act = _act_value(facts, "governing_act")
    if act is None:
        act = _act_value(facts, "judicial_separation_act")
    if act is None and proved_true(facts, "marriage_record_present"):
        act = _act_value(facts, "marriage_record_act")
    if act is None:
        return "unknown"
    if act in HMA_SMA_ACTS:
        return act  # type: ignore[return-value]
    return "other"


def governing_act_confirmed(facts: dict[str, Any]) -> bool:
    """True only when the governing Act is known AND confirmed.

    Confirmation is a supported ``governing_act_confirmed`` flag, or a
    supported marriage record naming the same Act. An unconfirmed Act value
    (e.g. merely mentioned) never counts as confirmed.
    """
    state = governing_act_state(facts)
    if state in ("unknown", "conflicting", "other"):
        return False
    if proved_true(facts, "governing_act_confirmed"):
        return True
    if proved_true(facts, "marriage_record_present"):
        return _act_value(facts, "marriage_record_act") == state
    return False


def unknown_prerequisites(facts: dict[str, Any]) -> list[str]:
    """Typed unknown state: every prerequisite that is missing / uncertain /
    contradicted. Empty means the governing prerequisites are all settled.

    - ``marriage_record`` — no marriage record on file (absent or denied
      are both "not established"; only supported counts as present).
    - ``governing_act`` — governing Act unknown, conflicting, or another
      personal-law regime (not HMA/SMA).
    - ``dates`` — conflicting dates on record.
    - ``location`` — location not checked, or checked but not sufficient.
    """
    missing: list[str] = []
    # A missing marriage record is a typed unknown — but it stops being a
    # blocker when the governing Act is confirmed by another route (an
    # explicit confirmation flag), so a confirmed Act is not re-blocked by
    # the absence of the record alone.
    if not proved_true(facts, "marriage_record_present") and not proved_true(
        facts, "governing_act_confirmed"
    ):
        missing.append("marriage_record")
    state = governing_act_state(facts)
    if state in ("unknown", "conflicting"):
        missing.append("governing_act")
    elif state == "other":
        missing.append("governing_act_not_hma_or_sma")
    elif not governing_act_confirmed(facts):
        missing.append("governing_act_unconfirmed")
    if proved_true(facts, "dates_conflicting"):
        missing.append("dates_conflicting")
    if not proved_true(facts, "location_checked") or not proved_true(facts, "location_sufficient"):
        missing.append("location")
    return missing


def governing_gate(facts: dict[str, Any], *, requires: tuple[str, ...] = ()) -> tuple[bool, list[str]]:
    """Gate: (may_emit_positive_disposition, blocking_missing_facts).

    ``requires`` names prerequisites from ``unknown_prerequisites`` plus the
    optional ``"location"`` (already included there). A negative, uncertain
    or contradicted prerequisite blocks a positive disposition — the caller
    must not emit ``eligible`` for a route that needs a blocked fact.
    ``requires=()`` checks the governing prerequisites only (record, Act,
    dates); pass ``requires=("location",)`` when the route also needs a
    specific forum.
    """
    missing = unknown_prerequisites(facts)
    if requires:
        missing = [m for m in missing if m in set(requires) or m in
                   ("marriage_record", "governing_act", "governing_act_unconfirmed",
                    "governing_act_not_hma_or_sma", "dates_conflicting")]
        # "location" is only blocking when explicitly required.
        if "location" not in requires and "location" in missing:
            missing.remove("location")
    else:
        missing = [m for m in missing if m != "location"]
    return (len(missing) == 0, missing)


# ---------------------------------------------------------------------------
# SMA-never-HMA confirmation rule
# ---------------------------------------------------------------------------

def sma_statement_blocks_hma_prompt(facts: dict[str, Any]) -> bool:
    """True when an explicit SMA statement is on record.

    An explicit SMA statement must NEVER lead to an HMA confirmation prompt
    (roadmap §1). This is the hard guard: check it before offering any
    HMA-applicability question.
    """
    return governing_act_state(facts) == "sma"


def hma_confirmation_prompt_needed(facts: dict[str, Any]) -> bool:
    """True only when an HMA confirmation question may legitimately be asked.

    False when the Act is already confirmed HMA (nothing to ask), when an
    SMA / other-regime statement is on record, when the Act conflicts, or
    when the Act is confirmed by the marriage record already.
    """
    state = governing_act_state(facts)
    if state in ("sma", "other", "conflicting"):
        return False
    if state == "hma":
        return not governing_act_confirmed(facts)
    # Unknown Act: a prompt is allowed only if no SMA/other statement and no
    # conflict is on record — both already excluded above.
    return True


def confirmation_prompt_for(facts: dict[str, Any], act: str) -> bool:
    """Whether a confirmation prompt for ``act`` ("hma" / "sma") is allowed."""
    if act == "hma":
        return hma_confirmation_prompt_needed(facts)
    if act == "sma":
        state = governing_act_state(facts)
        if state == "sma":
            return not governing_act_confirmed(facts)
        return state == "unknown"
    return False


# ---------------------------------------------------------------------------
# Forum — HMA s.19, SMA s.31, FCA ss.3, 7, 8
# ---------------------------------------------------------------------------

def _territorial_links(facts: dict[str, Any]) -> list[str]:
    links = []
    if proved_true(facts, "forum_place_marriage"):
        links.append("forum_place_marriage")
    if proved_true(facts, "forum_place_residence"):
        links.append("forum_place_residence")
    if proved_true(facts, "forum_place_last_resided"):
        links.append("forum_place_last_resided")
    return links


def _family_court_forum_name(facts: dict[str, Any]) -> tuple[str | None, str, list[str]]:
    """(forum, status, missing) for the FCA establishment question alone."""
    if proved_true(facts, "family_court_established"):
        return "Family Court", "eligible", []
    if is_denied(facts, "family_court_established"):
        return "District Court", "eligible", []
    return None, "conditional", ["family_court_established"]


def hma_forum(facts: dict[str, Any]) -> ForumDetermination:
    """Forum for an HMA petition under HMA s.19, with FCA ss.7-8 overlay.

    Needs at least one supported s.19 territorial link (place of marriage,
    place of residence, or place where the spouses last resided together)
    plus sufficient location evidence. Where a Family Court is established
    (FCA s.3/s.7) the forum is the Family Court; where it is denied, the
    District Court; where establishment is unknown, the forum is
    conditional on confirming local establishment.
    """
    links = _territorial_links(facts)
    if not proved_true(facts, "location_checked") or not proved_true(facts, "location_sufficient"):
        return ForumDetermination(
            section_id="hma-19", status="needs_fact", forum=None,
            forum_authority="HMA s.19",
            reason_codes=["location_not_established"],
            missing_facts=["location_checked", "location_sufficient"],
        )
    if not links:
        return ForumDetermination(
            section_id="hma-19", status="needs_fact", forum=None,
            forum_authority="HMA s.19",
            reason_codes=["no_section_19_territorial_link"],
            missing_facts=["forum_place_marriage", "forum_place_residence",
                           "forum_place_last_resided"],
        )
    forum, fc_status, fc_missing = _family_court_forum_name(facts)
    if fc_status == "eligible":
        return ForumDetermination(
            section_id="hma-19", status="eligible", forum=forum,
            forum_authority="HMA s.19 / FCA ss.7-8",
            reason_codes=["section_19_territorial_link", "family_court_status_known"],
        )
    return ForumDetermination(
        section_id="hma-19", status="conditional",
        forum="Family Court or District Court (confirm local jurisdiction)",
        forum_authority="HMA s.19 / FCA ss.7-8",
        reason_codes=["section_19_territorial_link", "family_court_establishment_unknown"],
        missing_facts=fc_missing,
    )


def sma_forum(facts: dict[str, Any]) -> ForumDetermination:
    """Forum for an SMA petition under SMA s.31, with FCA ss.7-8 overlay.

    Same territorial-link + location-evidence structure as ``hma_forum``;
    the filing provision differs (SMA s.31, not HMA s.19). An SMA petition
    is never routed through an HMA forum rule.
    """
    links = _territorial_links(facts)
    if not proved_true(facts, "location_checked") or not proved_true(facts, "location_sufficient"):
        return ForumDetermination(
            section_id="sma-31", status="needs_fact", forum=None,
            forum_authority="SMA s.31",
            reason_codes=["location_not_established"],
            missing_facts=["location_checked", "location_sufficient"],
        )
    if not links:
        return ForumDetermination(
            section_id="sma-31", status="needs_fact", forum=None,
            forum_authority="SMA s.31",
            reason_codes=["no_section_31_territorial_link"],
            missing_facts=["forum_place_marriage", "forum_place_residence",
                           "forum_place_last_resided"],
        )
    forum, fc_status, fc_missing = _family_court_forum_name(facts)
    if fc_status == "eligible":
        return ForumDetermination(
            section_id="sma-31", status="eligible", forum=forum,
            forum_authority="SMA s.31 / FCA ss.7-8",
            reason_codes=["section_31_territorial_link", "family_court_status_known"],
        )
    return ForumDetermination(
        section_id="sma-31", status="conditional",
        forum="Family Court or District Court (confirm local jurisdiction)",
        forum_authority="SMA s.31 / FCA ss.7-8",
        reason_codes=["section_31_territorial_link", "family_court_establishment_unknown"],
        missing_facts=fc_missing,
    )


def family_court_applies(facts: dict[str, Any], section_id: str) -> ForumDetermination:
    """FCA ss.3, 7, 8: does the Family Court hear ``section_id`` here?

    - Section outside FCA s.7 coverage -> ``inapplicable``.
    - Family Court established (s.3) -> Family Court, eligible.
    - Establishment denied -> District Court (the ordinary forum), eligible.
    - Establishment unknown -> conditional; a specific forum requires
      sufficient location + proceeding evidence, so no forum is named as
      settled — the conditional forum string is the existing Stage 2
      separation-forum wording, kept for continuity.
    """
    if section_id not in FCA_COVERED_SECTIONS:
        return ForumDetermination(
            section_id=section_id, status="inapplicable", forum=None,
            forum_authority="FCA s.7",
            reason_codes=["section_not_within_family_court_jurisdiction"],
        )
    if not proved_true(facts, "location_checked"):
        return ForumDetermination(
            section_id=section_id, status="needs_fact", forum=None,
            forum_authority="FCA ss.3, 7-8",
            reason_codes=["location_not_checked"],
            missing_facts=["location_checked", "family_court_established"],
        )
    forum, fc_status, fc_missing = _family_court_forum_name(facts)
    if fc_status == "eligible":
        return ForumDetermination(
            section_id=section_id, status="eligible", forum=forum,
            forum_authority="FCA ss.7-8",
            reason_codes=["family_court_status_known"],
        )
    return ForumDetermination(
        section_id=section_id, status="conditional",
        forum="Family Court or District Court (confirm local jurisdiction)",
        forum_authority="FCA ss.7-8",
        reason_codes=["family_court_establishment_unknown"],
        missing_facts=fc_missing,
    )


def resolve_forum(section_id: str, facts: dict[str, Any]) -> ForumDetermination:
    """Dispatcher: the filing forum for an HMA/SMA section.

    HMA sections -> HMA s.19 (+ FCA overlay); SMA s.23 -> SMA s.31 (+ FCA
    overlay); any other section -> ``inapplicable`` (this lane does not own
    its forum; existing Stage 2 ``SECTION_FORUM_AUTHORITY`` governs).
    """
    if section_id in HMA_SECTIONS:
        return hma_forum(facts)
    if section_id in SMA_SECTIONS:
        return sma_forum(facts)
    return ForumDetermination(
        section_id=section_id, status="inapplicable", forum=None,
        forum_authority=None,
        reason_codes=["forum_not_owned_by_governing_lane"],
    )


# ---------------------------------------------------------------------------
# Judicial separation — HMA s.10 / SMA s.23
# ---------------------------------------------------------------------------

def judicial_separation_disposition(
    facts: dict[str, Any], issues: Any = None,
) -> RemedyDisposition:
    """Disposition for a judicial-separation decree (HMA s.10 / SMA s.23).

    Requires, per the roadmap release slice: (1) an affirmative request for
    a separation decree, (2) confirmation of the governing Act, and
    (3) conditional language around statutory grounds (grounds are a reason
    code, never a silent assumption — unstated grounds keep the route
    eligible with ``grounds_conditional``).

    Status map:
    - ``eligible`` — affirmative request + separation-only + governing Act
      confirmed (HMA -> hma-10, SMA -> sma-23, never crossed).
    - ``conditional`` — affirmative request + Act known but unconfirmed.
    - ``needs_fact`` — request uncertain / Act unknown or conflicting /
      divorce also asked without separation-only (conflicting intents).
    - ``inapplicable`` — request denied, or governing Act is another
      personal-law regime, or divorce is the (only) relief sought.
    """
    requested_fact = proved_true(facts, "judicial_separation_requested")
    requested_issue = _issue_requested(issues, "judicial_separation")
    denied_fact = is_denied(facts, "judicial_separation_requested")
    if requested_issue is False:
        denied_fact = True
    requested = requested_fact or requested_issue is True
    js_only = proved_true(facts, "judicial_separation_only")
    divorce_asked = proved_true(facts, "divorce_asked")

    state = governing_act_state(facts)
    section = JUDICIAL_SEPARATION_SECTIONS.get(state)  # type: ignore[arg-type]
    placeholder = "judicial-separation"  # not emittable; Act unknown

    if denied_fact or (requested_issue is False and not requested_fact):
        return _disp(section or placeholder, "inapplicable",
                     "judicial_separation_not_requested")
    if divorce_asked and not js_only:
        # Divorce is the relief sought; separation is not the route. (If
        # both are asked, that is a conflicting-intent clarification case,
        # handled by the needs_fact branch below via js_only.)
        if not requested:
            return _disp(section or placeholder, "inapplicable",
                         "divorce_asked_not_separation")
    if state == "other":
        return _disp(placeholder, "inapplicable",
                     "governing_act_not_hma_or_sma")
    if state == "conflicting":
        return _disp(placeholder, "needs_fact", "conflicting_governing_act",
                     ["governing_act"])
    if requested and divorce_asked and not js_only:
        return _disp(section or placeholder, "needs_fact",
                     "conflicting_separation_and_divorce_intents",
                     ["judicial_separation_only"])
    if not requested:
        return _disp(section or placeholder, "needs_fact",
                     "judicial_separation_not_affirmatively_requested",
                     ["judicial_separation_requested"])
    # Affirmative request is established from here on.
    assert section is not None or state == "unknown"
    if state == "unknown":
        return _disp(placeholder, "needs_fact",
                     "governing_act_unknown", ["governing_act"])
    if not governing_act_confirmed(facts):
        return _disp(section, "conditional",  # type: ignore[arg-type]
                     "governing_act_unconfirmed",
                     ["governing_act_confirmed"])
    forum_det = hma_forum(facts) if state == "hma" else sma_forum(facts)
    forum = forum_det.forum if forum_det.status in ("eligible", "conditional") else None
    authority = forum_det.forum_authority
    disp = _disp(
        section, "eligible",  # type: ignore[arg-type]
        "affirmative_separation_request_governing_act_confirmed",
        forum=forum, authority=authority,
    )
    disp.reason_codes.append(
        "grounds_stated" if proved_true(facts, "separation_grounds_stated")
        else "grounds_conditional"
    )
    if forum_det.status == "conditional":
        disp.reason_codes.append("forum_conditional_confirm_local_jurisdiction")
        disp.missing_facts.extend(forum_det.missing_facts)
    return disp


# ---------------------------------------------------------------------------
# Alternate relief — HMA s.13A (in a divorce proceeding, separate from s.10)
# ---------------------------------------------------------------------------

def alternate_relief_13a_disposition(facts: dict[str, Any]) -> RemedyDisposition:
    """Disposition for HMA s.13A alternate relief in a divorce proceeding.

    s.13A is alternative relief *in* a divorce proceeding: it is never a
    standalone route and never a separation decree. It is kept strictly
    separate from s.10 — a separation-only case is ``inapplicable`` here.

    Status map (never ``eligible``: alternate relief is granted at the
    court's discretion, not as an entitlement):
    - ``conditional`` — HMA governing Act + divorce proceeding pending or
      expressly asked + alternate relief requested.
    - ``needs_fact`` — alternate relief requested but no divorce proceeding
      is pending or asked (nothing for s.13A to attach to), or the
      governing Act is unknown/conflicting.
    - ``inapplicable`` — separation-only case, governing Act is SMA or
      another regime, or alternate relief not requested.
    """
    state = governing_act_state(facts)
    if proved_true(facts, "judicial_separation_only"):
        return _disp(ALTERNATE_RELIEF_SECTION, "inapplicable",
                     "separation_only_not_alternate_relief_in_divorce")
    if state in ("sma", "other"):
        return _disp(ALTERNATE_RELIEF_SECTION, "inapplicable",
                     "alternate_relief_13a_is_hma_only")
    if state == "conflicting":
        return _disp(ALTERNATE_RELIEF_SECTION, "needs_fact",
                     "conflicting_governing_act", ["governing_act"])
    if not proved_true(facts, "alternate_relief_requested"):
        return _disp(ALTERNATE_RELIEF_SECTION, "inapplicable",
                     "alternate_relief_not_requested")
    divorce_proceeding = proved_true(facts, "divorce_asked") or proved_true(
        facts, "proceeding_pending_hma") or proved_true(facts, "proceeding_pending")
    if state == "unknown":
        return _disp(ALTERNATE_RELIEF_SECTION, "needs_fact",
                     "governing_act_unknown", ["governing_act"])
    if not divorce_proceeding:
        return _disp(ALTERNATE_RELIEF_SECTION, "needs_fact",
                     "alternate_relief_needs_divorce_proceeding",
                     ["divorce_asked", "proceeding_pending_hma"])
    return _disp(ALTERNATE_RELIEF_SECTION, "conditional",
                 "alternate_relief_in_divorce_proceeding_court_discretion")

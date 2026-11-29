"""LAYA v7.2 Lane 03 — Effective dates and overlapping orders.

Roadmap: ``docs/family-law-coverage-roadmap.md`` §1 "Effective dates and
overlapping orders".

Pure functions only: typed evidence in, disposition out. This module never
reads raw question strings, item IDs, dataset names, or ground-truth
annotations (contract C4).

What this module does
---------------------
1. Keeps the five date/forum fields SEPARATE, as the roadmap requires:
   alleged conduct date, filing date, pendency at commencement, issuing
   statute, issuing forum. No field is ever inferred from another.
2. Classifies dates against the 1 July 2024 commencement boundary
   (BNSS / BNS commencement notifications, e-Gazette 2024) and routes the
   two savings provisions SEPARATELY — BNSS s.531 (pending proceedings
   under the CrPC, 1973) and BNS s.358 (offences committed before
   commencement, under the IPC, 1860). They are never conflated into one
   "pre-July-2024 savings" flag.
3. Captures existing maintenance applications and awards so a new route
   never implies automatic double recovery (Rajnesh v. Neha disclosure
   direction, maintenance only — see ``legal/verified_authorities.json``:
   that authority is ``unverified`` there, so every route in this module
   ships as "unreviewed — needs human legal review").
4. Routes missing dates, contradictory paperwork, and unverified legacy
   order procedures to clarification / legal review — never to a positive
   disposition (roadmap §1 Acceptance: a negative, uncertain or
   contradicted prerequisite cannot produce a positive legal disposition).

What already existed at head 91769ce (NOT duplicated here)
----------------------------------------------------------
- ``src/laya_chat_api.py`` (91769ce): a single regex
  (``_PRE_JULY_2024_SAVINGS_RE``) plus one combined note that said
  "Proceedings initiated or offences committed before 1 July 2024 remain
  saved under CrPC 1973 / IPC 1860 per BNSS s.531 and BNS s.358." That
  guard CONFLATED the two savings provisions and carried no typed date
  evidence. This module is the typed replacement for that logic; the
  chat-API note was split by G10X-L07 (graph-10x Lane 07) into two
  separate regexes/notes (``_PRE_JULY_2024_PROCEEDING_RE`` → BNSS s.531,
  ``_PRE_JULY_2024_OFFENCE_RE`` → BNS s.358) rather than extended.
- ``src/laya_v7_graph.py`` §1b: ``bnss-144-3`` / ``bnss-146`` are
  conditional-only, gated on the missing fact
  ``existing_order_statute_bnss144``. The graph comment names this lane as
  the supplier of the statute fact (BNSS s.144 order vs pre-1 Jul 2024
  CrPC s.125 order under BNSS s.531 savings). This module supplies exactly
  that classification via :func:`classify_existing_order` and
  :func:`assess_dates`.
- ``src/laya_family.py`` (~line 257): Rajnesh disclosure as a practice
  authority ("Disclose earlier maintenance proceedings and orders so the
  court can consider adjustments"). This module models the same direction
  as a typed guard (:func:`assess_double_recovery`), it does not re-state
  the authority.

Review status
-------------
No operative text was verified against the Gazette in this lane. The
commencement date (1 July 2024), the section numbers, and the
proceeding/offence split of the two savings provisions are taken from the
roadmap's cited sources, not from a fresh reading of the Gazette or the
Acts. Every disposition this module emits therefore carries review status
"unreviewed — needs human legal review" in the route registry
(``docs/v72_swarm_state/routes-lane-03.json``), and every
legacy/savings path is conditional or needs_fact — never eligible — until
a human legal review confirms the operative text.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from .laya_v7_schema import RemedyDisposition

# Commencement date of the BNSS, 2023 and the BNS, 2023 (e-Gazette
# notifications cited in the roadmap). A date ON 1 July 2024 is
# post-boundary: the new codes were in force from that day. This
# boundary-day reading is itself unreviewed — see module docstring.
COMMENCEMENT_DATE = date(2024, 7, 1)

DateBoundary = Literal["pre_boundary", "boundary_day", "post_boundary", "unknown"]

# Issuing statutes an existing maintenance order can cite. "unknown" is a
# real, typed state — never defaulted to BNSS s.144 or CrPC s.125.
IssuingStatute = Literal[
    "bnss-144",  # BNSS, 2023 s.144 order (on/after 1 Jul 2024)
    "crpc-125",  # CrPC, 1973 s.125 order (before 1 Jul 2024)
    "hma-24",  # HMA s.24 interim maintenance order
    "hma-25",  # HMA s.25 permanent alimony / maintenance order
    "pwdva-20",  # PWDVA s.20 monetary relief order
    "mwpsc-2007",  # Parents & Senior Citizens Act, 2007 maintenance order
    "unknown",
]

REVIEW_MISSING_FACT = "human_legal_review"


@dataclass(frozen=True)
class DateFields:
    """The five separate date/forum fields (roadmap §1).

    Each field is independent: a missing filing date is never filled in
    from the conduct date, and pendency is never inferred from a date.
    """

    alleged_conduct_date: date | None = None
    filing_date: date | None = None
    # True: a proceeding was pending on 1 Jul 2024. False: no proceeding
    # was pending then (e.g. already decided, or not yet filed).
    # None: unknown — the typed unknown state, never coerced to False.
    pending_at_commencement: bool | None = None
    issuing_statute: IssuingStatute = "unknown"
    issuing_forum: str | None = None
    # True when the paperwork itself contradicts (e.g. two different filing
    # dates on two documents, or an order dated before the application it
    # decides). Contradiction is a fact about the evidence, not a date.
    paperwork_contradictory: bool = False
    # True only when the procedure under which a legacy (pre-1 Jul 2024)
    # order was made has been verified against the record. None = unverified.
    legacy_order_procedure_verified: bool | None = None


@dataclass(frozen=True)
class ExistingOrder:
    """One captured existing maintenance application or award."""

    issuing_statute: IssuingStatute = "unknown"
    issuing_forum: str | None = None
    order_date: date | None = None
    # Who the award is for ("wife" / "child" / "parent" / ...). Kept as a
    # typed value supplied by the extractor, never read from raw text here.
    claimant: str | None = None
    # Period the award covers, when known. Overlap with a new route's
    # period is what the double-recovery guard tests.
    period_start: date | None = None
    period_end: date | None = None
    # Whether the application is still pending (no award yet) as opposed
    # to an award already made.
    application_pending: bool = False
    # Whether arrears under this order are claimed.
    arrears_claimed: bool = False
    legacy_order_procedure_verified: bool | None = None


@dataclass
class DatesEvidence:
    """All typed evidence Lane 03 needs. No raw strings, IDs, or labels."""

    dates: DateFields = field(default_factory=DateFields)
    existing_orders: list[ExistingOrder] = field(default_factory=list)
    # The section id of the NEW route being considered, e.g. "bnss-144".
    new_route_section: str | None = None
    # Claimed period of the new route, when known (for overlap testing).
    new_route_period_start: date | None = None
    new_route_period_end: date | None = None
    # Whether the new route is for the same claimant as the existing order(s).
    new_route_same_claimant: bool | None = None


@dataclass
class DatesAssessment:
    """Dispositions for the date-sensitive sections, plus guard notes."""

    dispositions: list[RemedyDisposition] = field(default_factory=list)
    # Boundary classification of each supplied date, for the caller.
    boundaries: dict[str, DateBoundary] = field(default_factory=dict)
    # Which savings provision applies, as separate entries — never merged.
    savings_applied: list[str] = field(default_factory=list)

    def disposition_for(self, section_id: str) -> RemedyDisposition | None:
        for disp in self.dispositions:
            if disp.section_id == section_id:
                return disp
        return None

    def to_dict(self) -> dict:
        """JSON-able form for Stage 2 diagnostics (v72.dates)."""
        return {
            "dispositions": [d.to_dict() for d in self.dispositions],
            "boundaries": dict(self.boundaries),
            "savings_applied": list(self.savings_applied),
        }


def classify_date(d: date | None) -> DateBoundary:
    """Classify one date against the 1 July 2024 commencement boundary."""
    if d is None:
        return "unknown"
    if d < COMMENCEMENT_DATE:
        return "pre_boundary"
    if d == COMMENCEMENT_DATE:
        return "boundary_day"
    return "post_boundary"


def savings_route_for_proceeding(
    filing_date: date | None,
    pending_at_commencement: bool | None,
) -> dict[str, str | None]:
    """Route a PROCEEDING under BNSS s.531 (savings for pending cases).

    BNSS s.531 is the proceedings-side savings provision: a proceeding
    instituted under the CrPC, 1973 and pending at commencement continues
    under the old Code. It says nothing about offences — that is BNS s.358
    (:func:`savings_route_for_offence`). The two are modelled separately
    and must never be merged into one flag.

    Returns a dict with ``provision`` ("bnss-531" | None), ``route``
    ("saved_under_crpc" | "bnss_applies" | "needs_fact") and ``reason``.
    """
    if filing_date is None and pending_at_commencement is None:
        return {
            "provision": None,
            "route": "needs_fact",
            "reason": "filing_date_and_pendency_unknown",
        }
    if pending_at_commencement is True:
        # A proceeding pending at commencement is saved regardless of the
        # exact filing date: pendency is the operative fact.
        return {
            "provision": "bnss-531",
            "route": "saved_under_crpc",
            "reason": "proceeding_pending_at_commencement_bnss531",
        }
    if pending_at_commencement is False:
        if filing_date is not None and filing_date < COMMENCEMENT_DATE:
            # Filed pre-boundary and NOT pending at commencement: decided
            # before the new codes came in. No live s.531 pending-proceeding
            # route; enforcement of the resulting order is a legacy question.
            return {
                "provision": "bnss-531",
                "route": "needs_fact",
                "reason": "pre_boundary_filing_not_pending_legacy_order_review",
            }
        return {
            "provision": None,
            "route": "bnss_applies",
            "reason": "no_pre_boundary_proceeding",
        }
    # pending_at_commencement is None (unknown) but a filing date exists.
    if filing_date is not None and filing_date < COMMENCEMENT_DATE:
        return {
            "provision": "bnss-531",
            "route": "needs_fact",
            "reason": "pre_boundary_filing_pendency_unknown",
        }
    return {
        "provision": None,
        "route": "bnss_applies",
        "reason": "post_boundary_filing",
    }


def savings_route_for_offence(conduct_date: date | None) -> dict[str, str | None]:
    """Route an OFFENCE under BNS s.358 (savings for pre-commencement offences).

    BNS s.358 is the offence-side savings provision: an offence committed
    before 1 July 2024 continues to be dealt with under the IPC, 1860.
    It says nothing about pending proceedings — that is BNSS s.531.
    """
    if conduct_date is None:
        return {
            "provision": None,
            "route": "needs_fact",
            "reason": "alleged_conduct_date_unknown",
        }
    if conduct_date < COMMENCEMENT_DATE:
        return {
            "provision": "bns-358",
            "route": "saved_under_ipc",
            "reason": "offence_before_commencement_bns358",
        }
    return {
        "provision": None,
        "route": "bns_applies",
        "reason": "offence_on_or_after_commencement",
    }


def classify_existing_order(order: ExistingOrder) -> RemedyDisposition:
    """Classify one existing order into its post-order route.

    - BNSS s.144 order, procedure sound: the s.144(3) arrears-recovery /
      s.146 variation routes are reachable (conditional until the EN prose
      templates exist — see graph §1b; this module does not promote them).
    - CrPC s.125 order: BNSS s.531 savings; enforcement/variation of a
      legacy order is legal review, never a positive disposition here.
    - Any other statute's order (HMA/PWDVA/MWPSC): the order belongs to
      that regime's own enforcement path; BNSS post-order routes do not
      attach to it.
    - Unknown statute: clarification — the issuing statute is a missing fact.
    """
    if order.issuing_statute == "bnss-144":
        return RemedyDisposition(
            section_id="bnss-144",
            status="conditional",
            reason_codes=["existing_order_bnss144_post_order_routes_available"],
            missing_facts=["existing_order_statute_bnss144"],
            forum="Magistrate",
            forum_authority="BNSS s.144(3) / s.146 / JMFC",
        )
    if order.issuing_statute == "crpc-125":
        if order.legacy_order_procedure_verified is True:
            return RemedyDisposition(
                section_id="bnss-144",
                status="conditional",
                reason_codes=["legacy_crpc125_order_bnss531_savings"],
                missing_facts=[REVIEW_MISSING_FACT],
                forum="Magistrate",
                forum_authority="BNSS s.531 savings — legacy CrPC s.125 order",
            )
        return RemedyDisposition(
            section_id="bnss-144",
            status="needs_fact",
            reason_codes=["legacy_crpc125_order_procedure_unverified"],
            missing_facts=["legacy_order_procedure_verified", REVIEW_MISSING_FACT],
            forum="Magistrate",
            forum_authority="BNSS s.531 savings — legacy CrPC s.125 order",
        )
    if order.issuing_statute in ("hma-24", "hma-25", "pwdva-20", "mwpsc-2007"):
        return RemedyDisposition(
            section_id="bnss-144",
            status="inapplicable",
            reason_codes=["existing_order_other_statute_bnss_post_order_not_attached"],
            missing_facts=[],
            forum=None,
            forum_authority=None,
        )
    return RemedyDisposition(
        section_id="bnss-144",
        status="needs_fact",
        reason_codes=["existing_order_issuing_statute_unknown"],
        missing_facts=["existing_order_issuing_statute"],
        forum=None,
        forum_authority=None,
    )


def assess_double_recovery(
    existing_orders: list[ExistingOrder],
    *,
    new_route_section: str | None,
    new_route_same_claimant: bool | None,
    new_route_period_start: date | None = None,
    new_route_period_end: date | None = None,
) -> RemedyDisposition | None:
    """Double-recovery guard for a NEW route against captured orders.

    Returns None when there is nothing to guard (no existing orders, or
    no new route named). Otherwise returns a disposition for the new route:

    - Same claimant + overlapping period + same maintenance source
      (BNSS/CrPC maintenance, or the same HMA/PWDVA award): the new route
      is CONDITIONAL on disclosing the earlier proceedings/orders so the
      court can adjust (Rajnesh direction, maintenance only). It is never
      eligible as an additional award on these facts.
    - Same claimant, no period overlap (or period unknown): conditional on
      disclosure; the court decides adjustment — this module does not.
    - Different claimant: no overlap; no guard disposition.
    - MWPSC tribunal order + new BNSS s.144 route: MWPSC s.12 election —
      the claimant must elect one forum; needs_fact, never eligible.
    - Different source in parallel (e.g. HMA s.25 lump sum alongside a
      BNSS s.144 monthly claim): the sources are distinguished and both
      may apply in parallel, but disclosure is still required.
    """
    if not existing_orders or new_route_section is None:
        return None
    if new_route_same_claimant is False:
        return None

    for order in existing_orders:
        if order.issuing_statute == "mwpsc-2007" and new_route_section == "bnss-144":
            return RemedyDisposition(
                section_id=new_route_section,
                status="needs_fact",
                reason_codes=["senior_citizens_election_mwpsc12"],
                missing_facts=["senior_citizens_election"],
                forum=None,
                forum_authority="MWPSC Act, 2007 s.12 election",
            )

    same_source = any(
        o.issuing_statute in ("bnss-144", "crpc-125")
        for o in existing_orders
    ) and new_route_section in ("bnss-144", "bnss-144-3", "bnss-146")
    overlap_known = False
    for order in existing_orders:
        if (
            order.period_start is not None
            and order.period_end is not None
            and new_route_period_start is not None
            and new_route_period_end is not None
        ):
            if order.period_start <= new_route_period_end and new_route_period_start <= order.period_end:
                overlap_known = True

    if same_source and overlap_known:
        return RemedyDisposition(
            section_id=new_route_section,
            status="conditional",
            reason_codes=["overlapping_maintenance_period_disclose_for_adjustment"],
            missing_facts=["existing_order_disclosure_adjustment"],
            forum=None,
            forum_authority=None,
        )
    if new_route_same_claimant is True:
        # Same claimant, overlap not established (periods unknown or
        # non-overlapping): disclosure still required; adjustment is for
        # the court, not this module.
        return RemedyDisposition(
            section_id=new_route_section,
            status="conditional",
            reason_codes=["existing_order_disclosure_required"],
            missing_facts=["existing_order_disclosure_adjustment"],
            forum=None,
            forum_authority=None,
        )
    # Claimant relationship unknown: cannot clear the guard.
    return RemedyDisposition(
        section_id=new_route_section,
        status="needs_fact",
        reason_codes=["double_recovery_guard_claimant_unknown"],
        missing_facts=["existing_order_claimant_match"],
        forum=None,
        forum_authority=None,
    )


def route_date_gaps(dates: DateFields) -> list[RemedyDisposition]:
    """Route missing dates / contradictory paperwork to clarification/review.

    Never returns a positive disposition. A contradicted prerequisite
    cannot produce a positive legal disposition (roadmap §1 Acceptance).
    """
    out: list[RemedyDisposition] = []
    if dates.paperwork_contradictory:
        out.append(
            RemedyDisposition(
                section_id="bnss-144",
                status="needs_fact",
                reason_codes=["contradictory_paperwork_dates"],
                missing_facts=["reconciled_dates", REVIEW_MISSING_FACT],
                forum=None,
                forum_authority=None,
            )
        )
        return out
    missing: list[str] = []
    if dates.alleged_conduct_date is None:
        missing.append("alleged_conduct_date")
    if dates.filing_date is None:
        missing.append("filing_date")
    if dates.pending_at_commencement is None:
        missing.append("pendency_at_commencement")
    if dates.issuing_statute == "unknown":
        missing.append("issuing_statute")
    if missing:
        out.append(
            RemedyDisposition(
                section_id="bnss-144",
                status="needs_fact",
                reason_codes=["date_or_statute_fact_missing"],
                missing_facts=missing,
                forum=None,
                forum_authority=None,
            )
        )
    if (
        dates.issuing_statute == "crpc-125"
        and dates.legacy_order_procedure_verified is not True
    ):
        out.append(
            RemedyDisposition(
                section_id="bnss-144",
                status="needs_fact",
                reason_codes=["legacy_order_procedure_unverified"],
                missing_facts=["legacy_order_procedure_verified", REVIEW_MISSING_FACT],
                forum="Magistrate",
                forum_authority="BNSS s.531 savings — legacy CrPC s.125 order",
            )
        )
    return out


def assess_dates(evidence: DatesEvidence) -> DatesAssessment:
    """Full Lane 03 assessment: boundary, savings, existing orders, guard.

    Order of evaluation (roadmap §1 Acceptance):
    1. Contradictory paperwork or missing dates -> clarification/review
       only; no positive disposition is emitted on those facts.
    2. Savings routing, BNSS s.531 and BNS s.358 separately.
    3. Existing-order classification (supplies the graph §1b statute fact).
    4. Double-recovery guard on the new route.
    """
    dates = evidence.dates
    assessment = DatesAssessment(
        boundaries={
            "alleged_conduct_date": classify_date(dates.alleged_conduct_date),
            "filing_date": classify_date(dates.filing_date),
        }
    )

    # 1. Gaps first: nothing positive may follow from contradicted or
    # missing date evidence.
    gap_dispositions = route_date_gaps(dates)
    if dates.paperwork_contradictory:
        assessment.dispositions.extend(gap_dispositions)
        return assessment

    # 2. Savings provisions, separately.
    proceeding = savings_route_for_proceeding(
        dates.filing_date, dates.pending_at_commencement
    )
    offence = savings_route_for_offence(dates.alleged_conduct_date)
    if proceeding["provision"] == "bnss-531":
        assessment.savings_applied.append("bnss-531")
    if offence["provision"] == "bns-358":
        assessment.savings_applied.append("bns-358")

    if proceeding["route"] == "saved_under_crpc":
        assessment.dispositions.append(
            RemedyDisposition(
                section_id="bnss-144",
                status="conditional",
                reason_codes=["proceeding_saved_bnss531_crpc_continues"],
                missing_facts=[REVIEW_MISSING_FACT],
                forum="Magistrate",
                forum_authority="BNSS s.531 savings",
            )
        )
    if offence["route"] == "saved_under_ipc":
        assessment.dispositions.append(
            RemedyDisposition(
                section_id="bns-316",
                status="conditional",
                reason_codes=["offence_saved_bns358_ipc_continues"],
                missing_facts=[REVIEW_MISSING_FACT],
                forum="Magistrate",
                forum_authority="BNS s.358 savings",
            )
        )

    # 3. Existing orders: classify each; the BNSS s.144 one supplies the
    # graph §1b statute fact (existing_order_statute_bnss144).
    for order in evidence.existing_orders:
        assessment.dispositions.append(classify_existing_order(order))

    # 4. Double-recovery guard on the new route.
    guard = assess_double_recovery(
        evidence.existing_orders,
        new_route_section=evidence.new_route_section,
        new_route_same_claimant=evidence.new_route_same_claimant,
        new_route_period_start=evidence.new_route_period_start,
        new_route_period_end=evidence.new_route_period_end,
    )
    if guard is not None:
        assessment.dispositions.append(guard)

    # Missing-date dispositions (non-contradictory) are appended last so
    # they do not suppress the savings/existing-order classifications
    # above, which rest on the dates that ARE present.
    for disp in gap_dispositions:
        if disp not in assessment.dispositions:
            assessment.dispositions.append(disp)
    return assessment

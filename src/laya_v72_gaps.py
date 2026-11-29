"""LAYA v7.2 Lane 06 — regime gaps, adoption, succession, child marriage, RBD.

Pure typed-evidence routing for roadmap §2 "Marriage-regime gaps" and
"Adoption, succession and child marriage". Consumes strictly typed Stage 1
evidence (facts dict, as in Stage 2). Never reads raw question strings, item
IDs, dataset names, or ground-truth annotations.

CORE INVARIANT (roadmap §2): a Muslim / Christian (Divorce Act) / Parsi /
Foreign-marriage case is NEVER routed to an HMA disposition. The initial
release identifies the governing-law gap and offers a handoff WITHOUT
applying HMA by analogy. Every route in this module therefore returns a
gap handoff, a conditional path, needs_fact, or inapplicable — never an
"eligible" HMA section, and no function in this module emits any "hma-*"
section id at all.

Status honesty: no operative text in this module was verified against the
Gazette in this lane, so every route carries review status
"unreviewed — needs human legal review", except gap+handoff routes which
carry "gap-identified — handoff only, no disposition". Nothing here is
release-eligible until a human legal review verifies it.

Already-done at head 91769ce (NOT duplicated — extended here as typed
predicates; see docs/v72_swarm_state/lane-06-gaps.md):
- JJ Act s.61 adoption forum guard in src/laya_chat_api.py
  (adoption orders -> District Magistrate, needs_review).
- RBD s.13 delayed / s.15 correction text guards in src/laya_chat_api.py
  (_RBD_DELAYED_RE / _RBD_CORRECTION_RE -> subroutes).
- Personal-law regime detection in src/laya_chat_api.py
  (_PERSONAL_LAW_PATTERNS) and src/laya_v7_evidence.py
  (_OTHER_MATRIMONIAL_ACT_RE) — text-level only, no dispositions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .laya_v7_schema import (
    FactEvidence,
    fact_value,
    is_denied,
    proved_true,
)

# ---------------------------------------------------------------------------
# Review statuses (binding per shared state C5 / lane brief)
# ---------------------------------------------------------------------------

REVIEW_UNREVIEWED = "unreviewed — needs human legal review"
REVIEW_GAP_HANDOFF = "gap-identified — handoff only, no disposition"

# ---------------------------------------------------------------------------
# Governing-act vocabulary (typed evidence values, never inferred from
# identity, religion, ceremony, name, or state of residence — roadmap §2).
# ---------------------------------------------------------------------------

GOVERNING_ACTS = frozenset({
    "muslim",
    "christian",          # Divorce Act 1869
    "parsi",              # Parsi Marriage and Divorce Act 1936
    "foreign-marriage",   # Foreign Marriage Act 1969
    "hma",
    "sma",
    "unknown",
})

# Acts this lane owns. HMA/SMA are NOT owned here (Lanes 01/04); a case
# governed by them is out of lane, never a gap route.
LANE06_REGIMES = frozenset({"muslim", "christian", "parsi", "foreign-marriage"})

RELIEF_TYPES = frozenset({
    "dissolution",
    "post-divorce-rights",
    "nullity",
    "judicial-separation",
    "restitution",
    "cross-border-relief",
    "unknown",
})

SUCCESSION_LAWS = frozenset({
    "hindu",              # Hindu Succession Act 1956
    "muslim",             # Muslim personal law
    "indian-succession",  # Indian Succession Act 1925 (Christian / Parsi / others)
    "unknown",
})

RBD_DELAYS = frozenset({
    "within-21-days",
    "21-days-to-30-days",
    "30-days-to-1-year",
    "after-1-year",
    "unknown",
})

# ---------------------------------------------------------------------------
# Route ids (registry keys; coordinator merges into docs/v72_route_registry.json)
# ---------------------------------------------------------------------------

ROUTE_IDS = frozenset({
    "dmma-1939-s2",
    "mwprda-1986-s3",
    "mwprda-1986-s4",
    "mwpma-2019-s3",
    "divorce-act-1869-s10",
    "divorce-act-1869-s22",
    "pmda-1936-s32",
    "pmda-1936-s34",
    "fma-1969-s18",
    "state-law-input",
    "hama-adoption",
    "jj-adoption-s61",
    "hsa-intestate",
    "isa-testate",
    "muslim-succession",
    "pcma-2006-s3",
    "pcma-2006-s12",
    "rbd-1969-s13",
    "rbd-1969-s15",
})

# No HMA section id exists anywhere in this module by construction.
HMA_SECTION_IDS: frozenset[str] = frozenset()


@dataclass(frozen=True)
class GapDisposition:
    """One routing outcome. `hma_ids` is always empty — enforced by tests."""

    route_id: str
    status: str  # gap_handoff | conditional | needs_fact | inapplicable | safety
    forum: str | None = None
    forum_authority: str | None = None
    reason_codes: tuple[str, ...] = ()
    missing_facts: tuple[str, ...] = ()
    handoff: str = ""
    review_status: str = REVIEW_UNREVIEWED
    safety: bool = False
    related_routes: tuple[str, ...] = ()

    @property
    def hma_ids(self) -> tuple[str, ...]:
        """Invariant: a Lane 06 disposition never carries an HMA id."""
        return ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "route_id": self.route_id,
            "status": self.status,
            "forum": self.forum,
            "forum_authority": self.forum_authority,
            "reason_codes": list(self.reason_codes),
            "missing_facts": list(self.missing_facts),
            "handoff": self.handoff,
            "review_status": self.review_status,
            "safety": self.safety,
            "related_routes": list(self.related_routes),
            "hma_ids": list(self.hma_ids),
        }


def no_hma_ids(dispositions: Any) -> bool:
    """Guard helper for the coordinator: True iff no disposition carries HMA."""
    for disp in dispositions:
        hma = getattr(disp, "hma_ids", None)
        if hma:
            return False
        route = getattr(disp, "route_id", "") or ""
        if route.startswith("hma-"):
            return False
    return True


def _as_enum(facts: dict[str, Any], key: str, allowed: frozenset[str]) -> str:
    """Read a typed enum fact; anything unrecognised becomes 'unknown'."""
    val = fact_value(facts, key)
    if isinstance(val, FactEvidence):
        val = val.value
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in allowed:
            return norm
    return "unknown"


def _gap(route_id: str, forum: str | None, authority: str | None,
         reasons: list[str], handoff: str,
         missing: list[str] | None = None) -> GapDisposition:
    return GapDisposition(
        route_id=route_id,
        status="gap_handoff",
        forum=forum,
        forum_authority=authority,
        reason_codes=tuple(reasons),
        missing_facts=tuple(missing or []),
        handoff=handoff,
        review_status=REVIEW_GAP_HANDOFF,
    )


def _needs_fact(route_id: str, reasons: list[str], missing: list[str],
                review_status: str = REVIEW_UNREVIEWED) -> GapDisposition:
    return GapDisposition(
        route_id=route_id,
        status="needs_fact",
        reason_codes=tuple(reasons),
        missing_facts=tuple(missing),
        handoff="The governing law or a prerequisite fact is not established. "
                "Ask for the missing fact; do not assume a governing Act.",
        review_status=review_status,
    )


# ---------------------------------------------------------------------------
# 1. Regime identification + gap/handoff routing (never HMA by analogy)
# ---------------------------------------------------------------------------

def identify_regime(facts: dict[str, Any]) -> str:
    """Return the typed governing Act, or 'unknown'.

    Only the typed `governing_act` fact counts. Identity, ceremony, name,
    or residence never establish the regime (roadmap §2 acceptance).
    """
    return _as_enum(facts, "governing_act", GOVERNING_ACTS)


_MUSLIM_ROUTES = {
    "dissolution": (
        "dmma-1939-s2",
        "Family Court or District Court (confirm local jurisdiction)",
        "Dissolution of Muslim Marriages Act 1939 s.2 / FCA ss.7–8",
        "Dissolution under the Dissolution of Muslim Marriages Act 1939 "
        "(wife's grounds, s.2) is a separate path from HMA divorce. "
        "This system does not adjudicate DMMA grounds; seek a family lawyer.",
    ),
    "post-divorce-rights": (
        "mwprda-1986-s3",
        "Magistrate (confirm local jurisdiction)",
        "Muslim Women (Protection of Rights on Divorce) Act 1986 ss.3–4",
        "Post-divorce rights under the Muslim Women (Protection of Rights on "
        "Divorce) Act 1986 (reasonable and fair provision, mehr, s.3; "
        "Magistrate's order, s.4) are a separate path from HMA ss.24–25. "
        "Seek a family lawyer; do not apply HMA maintenance by analogy.",
    ),
    "unknown": (
        "mwprda-1986-s3",
        "Magistrate (confirm local jurisdiction)",
        "Muslim Women (Protection of Rights on Divorce) Act 1986 ss.3–4",
        "Muslim-statute matter with no specific relief identified. "
        "Identify whether dissolution (DMMA 1939), post-divorce rights "
        "(MWPRDA 1986), or triple-talaq protection (MWPMA 2019) is sought.",
    ),
}


def route_muslim_case(facts: dict[str, Any]) -> GapDisposition:
    """Route a Muslim-statute case to its own gap+handoff — never HMA."""
    relief = _as_enum(facts, "relief_sought", RELIEF_TYPES)
    if relief == "post-divorce-rights" and proved_true(facts, "triple_talaq_alleged"):
        return _gap(
            "mwpma-2019-s3",
            "Magistrate / District Court (confirm local jurisdiction; criminal aspect if any is separate)",
            "Muslim Women (Protection of Rights on Marriage) Act 2019 ss.3–4",
            ["governing_act_muslim", "triple_talaq_alleged"],
            "Talaq-e-biddat is declared void under the Muslim Women "
            "(Protection of Rights on Marriage) Act 2019 s.3. This system "
            "does not decide talaq validity or any offence under s.4; "
            "seek a family lawyer immediately.",
        )
    route_id, forum, authority, handoff = _MUSLIM_ROUTES.get(
        relief, _MUSLIM_ROUTES["unknown"])
    if relief not in ("dissolution", "post-divorce-rights", "unknown"):
        return _gap(
            route_id, forum, authority,
            ["governing_act_muslim", "relief_not_mapped_to_muslim_statute"],
            handoff + " The relief as stated does not map to a reviewed "
                      "Muslim-statute route; a lawyer must identify the route.",
        )
    return _gap(route_id, forum, authority,
                 ["governing_act_muslim", f"relief_{relief}"], handoff)


def route_divorce_act_case(facts: dict[str, Any]) -> GapDisposition:
    """Divorce Act 1869 (Christian matrimonial proceedings): gap+handoff."""
    relief = _as_enum(facts, "relief_sought", RELIEF_TYPES)
    if relief == "judicial-separation":
        route_id, provision = "divorce-act-1869-s22", "Divorce Act 1869 s.22"
    elif relief == "nullity":
        route_id, provision = "divorce-act-1869-s10", "Divorce Act 1869 ss.18–19"
    else:
        route_id, provision = "divorce-act-1869-s10", "Divorce Act 1869 s.10"
    return _gap(
        route_id,
        "Family Court or District Court (confirm local jurisdiction)",
        f"{provision} / FCA ss.7–8",
        ["governing_act_christian", f"relief_{relief}"],
        f"Matrimonial proceedings under the {provision} are a separate path "
        "from HMA. This system does not adjudicate Divorce Act grounds; "
        "seek a family lawyer.",
    )


def route_parsi_case(facts: dict[str, Any]) -> GapDisposition:
    """Parsi Marriage and Divorce Act 1936: gap+handoff."""
    relief = _as_enum(facts, "relief_sought", RELIEF_TYPES)
    if relief == "judicial-separation":
        route_id, provision = "pmda-1936-s34", "Parsi Marriage and Divorce Act 1936 s.34"
    elif relief == "nullity":
        route_id, provision = "pmda-1936-s32", "Parsi Marriage and Divorce Act 1936 s.30"
    else:
        route_id, provision = "pmda-1936-s32", "Parsi Marriage and Divorce Act 1936 s.32"
    return _gap(
        route_id,
        "Parsi District Matrimonial Court / District Court (confirm local jurisdiction)",
        f"{provision} / FCA ss.7–8",
        ["governing_act_parsi", f"relief_{relief}"],
        f"Matrimonial proceedings under the {provision} are a separate path "
        "from HMA. This system does not adjudicate Parsi Act grounds; "
        "seek a family lawyer.",
    )


def route_foreign_marriage_case(facts: dict[str, Any]) -> GapDisposition:
    """Foreign Marriage Act 1969 (cross-border): gap+handoff."""
    return _gap(
        "fma-1969-s18",
        "District Court (confirm local jurisdiction; marriage solemnised abroad)",
        "Foreign Marriage Act 1969 ss.17–18",
        ["governing_act_foreign_marriage", "cross_border_marriage"],
        "Cross-border matrimonial relief under the Foreign Marriage Act 1969 "
        "s.18 is a separate path from HMA. Jurisdiction and choice of law "
        "need a lawyer; do not apply HMA by analogy.",
    )


def route_state_law_input(facts: dict[str, Any]) -> GapDisposition:
    """State legislation / amendments are separate jurisdictional inputs.

    A state law (e.g. a state amendment, or a state code such as the
    Uttarakhand Uniform Civil Code) is recorded as its own input and never
    merged into a central-Act route. Always a handoff: state applicability
    is unreviewed and fact-specific.
    """
    return _gap(
        "state-law-input",
        "Forum under the state law concerned (confirm local jurisdiction)",
        "State legislation / amendment concerned (verify against the State Gazette)",
        ["state_law_input"],
        "A state legislation or amendment may govern this matter in addition "
        "to, or instead of, the central Act. State applicability is not "
        "decided here; a lawyer must confirm which state law applies.",
        missing=["state_name", "state_provision"] if not proved_true(facts, "state_law_identified") else [],
    )


def route_regime_case(facts: dict[str, Any]) -> GapDisposition:
    """Dispatcher: identify the regime, then route — never HMA by analogy.

    Outcomes:
    - Lane 06 regime (muslim / christian / parsi / foreign-marriage):
      gap+handoff to that regime's own statute.
    - HMA / SMA: inapplicable — out of this lane (Lanes 01/04 own them);
      this module never emits an HMA disposition for them either.
    - Unknown / conflicting regime: needs_fact, never a default Act.
    """
    regime = identify_regime(facts)
    if regime == "unknown":
        return _needs_fact(
            "state-law-input",
            ["governing_act_unknown"],
            ["governing_act"],
            review_status=REVIEW_GAP_HANDOFF,
        )
    if regime in ("hma", "sma"):
        return GapDisposition(
            route_id="state-law-input",
            status="inapplicable",
            reason_codes=("governing_act_not_lane06", f"governing_act_{regime}"),
            handoff="Governed by HMA/SMA; owned by Lanes 01/04, not Lane 06. "
                    "No Lane 06 route applies.",
            review_status=REVIEW_GAP_HANDOFF,
        )
    if proved_true(facts, "state_law_applies"):
        state_disp = route_state_law_input(facts)
        return GapDisposition(
            route_id=state_disp.route_id,
            status="gap_handoff",
            forum=state_disp.forum,
            forum_authority=state_disp.forum_authority,
            reason_codes=state_disp.reason_codes + (f"governing_act_{regime}",),
            missing_facts=state_disp.missing_facts,
            handoff=state_disp.handoff,
            review_status=REVIEW_GAP_HANDOFF,
            related_routes=(route_id_for_regime(regime),),
        )
    return _REGIME_ROUTERS[regime](facts)


def route_id_for_regime(regime: str) -> str:
    """Registry route id for a regime (handoff target, not a disposition)."""
    return {
        "muslim": "dmma-1939-s2",
        "christian": "divorce-act-1869-s10",
        "parsi": "pmda-1936-s32",
        "foreign-marriage": "fma-1969-s18",
    }.get(regime, "state-law-input")


_REGIME_ROUTERS = {
    "muslim": route_muslim_case,
    "christian": route_divorce_act_case,
    "parsi": route_parsi_case,
    "foreign-marriage": route_foreign_marriage_case,
}


# ---------------------------------------------------------------------------
# 2. Adoption — HAMA and JJ/CARA as SEPARATE paths
# ---------------------------------------------------------------------------

def route_hama_adoption(facts: dict[str, Any]) -> GapDisposition:
    """HAMA 1956 adoption path (ss.9–12). Hindu adopter + Hindu child only.

    Conditional path only (unreviewed): identifies the path, forum and
    prerequisites; never an eligible disposition. Inapplicable when the
    HAMA prerequisites fail — the case must then be assessed under JJ/CARA,
    never forced into HAMA.
    """
    if is_denied(facts, "adopter_hindu") or is_denied(facts, "child_hindu"):
        return GapDisposition(
            route_id="hama-adoption",
            status="inapplicable",
            reason_codes=("hama_requires_hindu_adopter_and_child",),
            missing_facts=("adopter_hindu", "child_hindu"),
            handoff="HAMA adoption requires a Hindu adopter and a Hindu "
                    "child (HAMA 1956 ss.9–11). Assess the JJ/CARA path "
                    "instead; never force a non-Hindu adoption into HAMA.",
        )
    missing = [k for k in ("adopter_hindu", "child_hindu", "adopter_eligible_hama")
               if not proved_true(facts, k)]
    if missing:
        return _needs_fact("hama-adoption",
                           ["hama_adoption_prerequisites_unconfirmed"], missing)
    return GapDisposition(
        route_id="hama-adoption",
        status="conditional",
        forum="District Court (confirm local jurisdiction)",
        forum_authority="HAMA 1956 ss.9–12",
        reason_codes=("hama_adoption_path",),
        handoff="HAMA adoption path identified (HAMA 1956 ss.9–12). "
                "Conditional only — a lawyer must confirm capacity, consent, "
                "and registration before any adoption is effected.",
    )


def route_jj_adoption(facts: dict[str, Any]) -> GapDisposition:
    """JJ Act 2015 adoption path (ss.56–61 as amended 2021) + CARA 2022.

    Extends the already-done 91769ce chat-API guard (JJ s.61: adoption
    orders lie before the District Magistrate, not Family/Civil Court) with
    a typed-evidence path: child legally free for adoption, CARA
    registration, home study, then DM order under s.61.
    """
    missing = [k for k in ("child_legally_free", "cara_registered", "home_study_done")
               if not proved_true(facts, k)]
    if missing:
        return _needs_fact("jj-adoption-s61",
                           ["jj_adoption_prerequisites_unconfirmed"], missing)
    return GapDisposition(
        route_id="jj-adoption-s61",
        status="conditional",
        forum="District Magistrate",
        forum_authority="JJ Act 2015 s.61 (as amended 2021); CARA Adoption Regulations 2022",
        reason_codes=("jj_adoption_path", "jj_s61_district_magistrate"),
        handoff="JJ/CARA adoption path identified. Under JJ Act 2015 s.61 "
                "(as amended 2021) the adoption order lies before the "
                "District Magistrate. Conditional only — CARA process and "
                "the child's legally-free status need verification.",
    )


def route_adoption(facts: dict[str, Any]) -> GapDisposition:
    """Adoption dispatcher: HAMA and JJ/CARA stay SEPARATE paths.

    The typed `adoption_path_hint` selects the path; without it, the facts
    decide (Hindu adopter+child with no JJ/CARA markers -> HAMA; CARA
    registration / legally-free child -> JJ/CARA). If neither path can be
    established, needs_fact — never a guessed path.
    """
    hint = _as_enum(facts, "adoption_path_hint", frozenset({"hama", "jj-cara", "unknown"}))
    if hint == "hama":
        return route_hama_adoption(facts)
    if hint == "jj-cara":
        return route_jj_adoption(facts)
    if proved_true(facts, "cara_registered") or proved_true(facts, "child_legally_free"):
        return route_jj_adoption(facts)
    if proved_true(facts, "adopter_hindu") and proved_true(facts, "child_hindu"):
        return route_hama_adoption(facts)
    return _needs_fact("jj-adoption-s61",
                       ["adoption_path_undetermined"],
                       ["adoption_path_hint", "adopter_hindu", "child_hindu",
                        "cara_registered", "child_legally_free"])


# ---------------------------------------------------------------------------
# 3. Succession — routed by governing law, never by default
# ---------------------------------------------------------------------------

def route_succession(facts: dict[str, Any]) -> GapDisposition:
    """Succession routing by governing law + facts (death date, will,
    relationship, property type). No default: unknown law -> needs_fact.

    No route computes shares or decides heirship — all are conditional
    paths / handoffs pending human legal review.
    """
    law = _as_enum(facts, "succession_governing_law", SUCCESSION_LAWS)
    if law == "unknown":
        return _needs_fact("hsa-intestate",
                           ["succession_governing_law_unknown"],
                           ["succession_governing_law", "date_of_death",
                            "will_exists", "relationship_to_deceased",
                            "property_type"])
    will = fact_value(facts, "will_exists")
    if law == "muslim":
        return _gap(
            "muslim-succession",
            "District Court / Family Court (confirm local jurisdiction)",
            "Muslim personal law of succession",
            ["succession_governing_law_muslim"],
            "Succession under Muslim personal law is a separate path from "
            "the Hindu Succession Act. Shares are not computed here; "
            "seek a lawyer.",
        )
    if will is True:
        return GapDisposition(
            route_id="isa-testate",
            status="conditional",
            forum="District Court (probate / letters of administration)",
            forum_authority="Indian Succession Act 1925, Part IX (probate)",
            reason_codes=(f"succession_governing_law_{law}", "testate_will_exists"),
            missing_facts=("date_of_death",) if not proved_true(facts, "date_of_death_known") else (),
            handoff="Testate succession: the will governs, with probate / "
                    "letters of administration under the Indian Succession "
                    "Act 1925. Conditional only — the will's validity and "
                    "the deceased's domicile need verification.",
        )
    if will is False and law == "hindu":
        missing = [k for k in ("date_of_death_known", "relationship_to_deceased", "property_type")
                   if not proved_true(facts, k)]
        if missing:
            return _needs_fact("hsa-intestate",
                               ["hsa_intestate_facts_unconfirmed"], missing)
        return GapDisposition(
            route_id="hsa-intestate",
            status="conditional",
            forum="District Court (confirm local jurisdiction)",
            forum_authority="Hindu Succession Act 1956 ss.8–15 (as amended 2005)",
            reason_codes=("succession_governing_law_hindu", "intestate"),
            handoff="Intestate Hindu succession path identified (HSA 1956 "
                    "ss.8–15). Conditional only — heirship, the date of "
                    "death (2005 amendment relevance), and property type "
                    "need verification; no shares are computed here.",
        )
    if will is False:
        # Intestate under the Indian Succession Act (Christian / Parsi / other).
        return GapDisposition(
            route_id="isa-testate",
            status="conditional",
            forum="District Court (confirm local jurisdiction)",
            forum_authority="Indian Succession Act 1925 ss.29–56 (intestate succession)",
            reason_codes=(f"succession_governing_law_{law}", "intestate"),
            handoff="Intestate succession under the Indian Succession Act "
                    "1925 identified. Conditional only — heirship and the "
                    "date of death need verification; no shares computed here.",
        )
    return _needs_fact("isa-testate",
                       ["succession_will_status_unknown"],
                       ["will_exists", "date_of_death"])


# ---------------------------------------------------------------------------
# 4. Child marriage — own safety, age, timing, voidability, forum checks
# ---------------------------------------------------------------------------

# PCMA 2006 s.2(a): "child" = female under 18, male under 21.
PCMA_AGE_FEMALE = 18
PCMA_AGE_MALE = 21
# PCMA 2006 s.3: voidable at the option of the contracting party who was a
# child; petition within 2 years of attaining majority.
PCMA_VOIDABLE_LIMIT_YEARS_AFTER_MAJORITY = 2


def check_child_marriage(facts: dict[str, Any]) -> GapDisposition:
    """Child-marriage checks. Safety FIRST, then age / timing / voidability.

    - Currently-at-risk minor or coercion/trafficking -> safety outcome
      (urgent help independent of any legal route) + PCMA s.12 void path.
    - Child at marriage, no coercion -> PCMA s.3 voidable path, with the
      2-years-after-majority limitation checked from typed facts.
    - Adult at marriage -> inapplicable.
    - Age unknown -> needs_fact.
    """
    if proved_true(facts, "minor_currently_at_risk"):
        return GapDisposition(
            route_id="pcma-2006-s12",
            status="safety",
            forum="District Court; Child Marriage Prohibition Officer; local emergency services",
            forum_authority="PCMA 2006 ss.12–13, 16",
            reason_codes=("child_marriage_safety_minor_at_risk",),
            handoff="A minor is currently at risk. Get urgent help now "
                    "(local emergency services / Child Marriage Prohibition "
                    "Officer) — safety help does not depend on any legal route.",
            safety=True,
        )
    if proved_true(facts, "coercion_or_trafficking"):
        return GapDisposition(
            route_id="pcma-2006-s12",
            status="safety",
            forum="District Court; Child Marriage Prohibition Officer",
            forum_authority="PCMA 2006 s.12 (void marriage)",
            reason_codes=("child_marriage_coercion_trafficking",),
            handoff="A marriage involving kidnapping, trafficking, or force "
                    "is void under PCMA 2006 s.12. Urgent help and a lawyer "
                    "are needed; this system does not decide voidness.",
            safety=True,
        )
    age = fact_value(facts, "party_age_at_marriage")
    sex = fact_value(facts, "party_sex")
    if not isinstance(age, (int, float)) or age is None:
        return _needs_fact("pcma-2006-s3",
                           ["child_marriage_age_unknown"],
                           ["party_age_at_marriage", "party_sex", "marriage_date"])
    threshold = PCMA_AGE_FEMALE if (isinstance(sex, str) and sex.strip().lower() == "female") else PCMA_AGE_MALE
    if age >= threshold:
        return GapDisposition(
            route_id="pcma-2006-s3",
            status="inapplicable",
            reason_codes=("party_adult_at_marriage",),
            handoff="The party was an adult at marriage under PCMA 2006 "
                    "s.2(a); the child-marriage path does not apply.",
        )
    if proved_true(facts, "voidability_limitation_expired"):
        return GapDisposition(
            route_id="pcma-2006-s3",
            status="conditional",
            forum="District Court",
            forum_authority="PCMA 2006 s.3 (voidable; petition within 2 years of attaining majority)",
            reason_codes=("child_marriage_voidable", "limitation_window_expired_needs_review"),
            handoff="The marriage was a child marriage and voidable at the "
                    "option of the party who was a child (PCMA 2006 s.3), "
                    "but the 2-years-after-majority window appears expired. "
                    "Only a lawyer / court can decide limitation; do not "
                    "treat the marriage as valid or void here.",
        )
    return GapDisposition(
        route_id="pcma-2006-s3",
        status="conditional",
        forum="District Court",
        forum_authority="PCMA 2006 s.3 (voidable at the option of the party who was a child)",
        reason_codes=("child_marriage_voidable",),
        missing_facts=("marriage_date",) if not proved_true(facts, "marriage_date_known") else (),
        handoff="Child marriage: voidable at the option of the contracting "
                "party who was a child (PCMA 2006 s.3), by petition to the "
                "District Court within 2 years of attaining majority. "
                "Conditional only — age, dates, and consent need verification.",
    )


# ---------------------------------------------------------------------------
# 5. RBD — DISTINCT delayed-registration (§13) and correction (§15) paths
# ---------------------------------------------------------------------------

def route_rbd(facts: dict[str, Any]) -> GapDisposition:
    """RBD Act 1969 routing: §13 delayed registration vs §15 correction.

    Extends the already-done 91769ce chat-API guards (text-level subroutes)
    with typed-evidence routing. The two paths are DISTINCT and never
    merged: if both apply, the disposition names §13 as primary and lists
    §15 in related_routes, with both forums stated in the handoff.
    """
    delay = _as_enum(facts, "registration_delay", RBD_DELAYS)
    correction = proved_true(facts, "correction_needed")
    if delay == "unknown" and not correction:
        return _needs_fact("rbd-1969-s13",
                           ["rbd_delay_or_correction_unknown"],
                           ["registration_delay", "correction_needed", "entry_exists"])
    if correction and delay in ("within-21-days", "21-days-to-30-days", "unknown"):
        # Correction only (entry exists and is wrong); no delayed registration.
        return GapDisposition(
            route_id="rbd-1969-s15",
            status="conditional",
            forum="Registrar (inquiry); District Magistrate on appeal where applicable",
            forum_authority="RBD Act 1969 s.15",
            reason_codes=("rbd_correction_s15",),
            handoff="Correction / cancellation of an entry by Registrar "
                    "inquiry under RBD Act 1969 s.15. Distinct from delayed "
                    "registration (s.13) — do not use the s.13 route for a "
                    "correction. State procedures must be verified.",
        )
    if delay == "after-1-year":
        disp = GapDisposition(
            route_id="rbd-1969-s13",
            status="conditional",
            forum="First-Class Magistrate (order); then Registrar",
            forum_authority="RBD Act 1969 s.13(3)",
            reason_codes=("rbd_delayed_registration_s13", "delay_over_one_year"),
            handoff="Delayed registration after one year requires an order "
                    "of a First-Class Magistrate under RBD Act 1969 s.13(3). "
                    "Conditional only — state procedures must be verified.",
        )
        if correction:
            return GapDisposition(
                route_id=disp.route_id,
                status=disp.status,
                forum=disp.forum,
                forum_authority=disp.forum_authority,
                reason_codes=disp.reason_codes + ("rbd_correction_s15_also_needed",),
                handoff=disp.handoff + " A correction is ALSO needed: pursue "
                        "the separate s.15 correction path with the Registrar "
                        "— do not merge the two paths.",
                related_routes=("rbd-1969-s15",),
            )
        return disp
    if delay in ("21-days-to-30-days", "30-days-to-1-year"):
        authority = ("RBD Act 1969 s.13(1) (late fee)" if delay == "21-days-to-30-days"
                     else "RBD Act 1969 s.13(2) (Registrar written permission)")
        disp = GapDisposition(
            route_id="rbd-1969-s13",
            status="conditional",
            forum="Registrar",
            forum_authority=authority,
            reason_codes=("rbd_delayed_registration_s13",),
            handoff=f"Delayed registration under {authority}. Conditional "
                    "only — state procedures and fees must be verified.",
        )
        if correction:
            return GapDisposition(
                route_id=disp.route_id,
                status=disp.status,
                forum=disp.forum,
                forum_authority=disp.forum_authority,
                reason_codes=disp.reason_codes + ("rbd_correction_s15_also_needed",),
                handoff=disp.handoff + " A correction is ALSO needed: pursue "
                        "the separate s.15 correction path — do not merge.",
                related_routes=("rbd-1969-s15",),
            )
        return disp
    # within-21-days with a correction flag handled above; plain in-time case.
    return GapDisposition(
        route_id="rbd-1969-s13",
        status="inapplicable",
        reason_codes=("rbd_registration_in_time",),
        handoff="Registration is within time; neither the s.13 delayed nor "
                "the s.15 correction path applies.",
    )


__all__ = [
    "REVIEW_UNREVIEWED",
    "REVIEW_GAP_HANDOFF",
    "GOVERNING_ACTS",
    "LANE06_REGIMES",
    "ROUTE_IDS",
    "GapDisposition",
    "no_hma_ids",
    "identify_regime",
    "route_regime_case",
    "route_muslim_case",
    "route_divorce_act_case",
    "route_parsi_case",
    "route_foreign_marriage_case",
    "route_state_law_input",
    "route_id_for_regime",
    "route_adoption",
    "route_hama_adoption",
    "route_jj_adoption",
    "route_succession",
    "check_child_marriage",
    "route_rbd",
]

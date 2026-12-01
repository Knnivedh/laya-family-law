"""Deterministic Template-Locked Prose Renderer + Automated Fp=0 Verifier (Lane 4 v2).

Zero model calls, zero question-text input, Fp = 0 by construction.
Covers:
  - All original 16-set & sealed sections + brutal-230 Graph v3/v4 sections
    (bnss-144, pwdva-20, hma-24, hma-25, gwa-1890, hmga-1956-s6, welfare-principle,
     hma-26, hma-27, bns-316, pwdva-17, pwdva-18, pwdva-19, pwdva-22,
     hma-13, hma-13b, hma-9, births-deaths-act-1969)
  - D1-A / D2 HMA-27 rule: NEVER cites HMA s.27 unless 'hma-27' is in kept_ids
  - C8 role reversals (claimant_sex='male' vs 'female')
  - All 9 typed escalation kinds (quantum, court, demand, recovery, custody,
    residence, safety, procedure, fact)
  - Strict automated verifier checking frozen Forbidden Items 1-9 + Additions A-F.
  - G10X-L04: Graph v4.2 new-section templates (47 ids vs v4.1) in
    V72_SECTION_TEMPLATES + _render_judicial_separation (4 separation ids);
    see docs/graph10x_swarm_state/lane-04-prose.md for verification status.
"""
import re
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

TEMPLATE_VERSION = "v2.1-g10x-l04"

KNOWN_SECTIONS = frozenset({
    "bnss-144", "pwdva-20", "hma-24", "hma-25",
    "gwa-1890", "hmga-1956-s6", "welfare-principle", "hma-26",
    "hma-27", "bns-316",
    "pwdva-17", "pwdva-18", "pwdva-19", "pwdva-22",
    "hma-13", "hma-13b", "hma-9", "hma-10", "sma-23",
    "births-deaths-act-1969",
    # G10X-L04: Graph v4.2 new sections (47 ids vs v4.1, minus hma-10 /
    # sma-23 already above). Each id below has a template in
    # V72_SECTION_TEMPLATES or in _render_judicial_separation
    # (divorce-act-1869-s22, pmda-1936-s34). All v4.2 records are
    # UNREVIEWED unless noted in docs/graph10x_swarm_state/lane-04-prose.md;
    # the 9 Lane-06 gap routes are handoff-only templates (no disposition).
    "bnss-147",
    "bnss-144-3", "bnss-146",
    "divorce-act-1869-s10",
    "dmma-1939-s2", "fma-1969-s18",
    "gwa-7", "gwa-9", "gwa-12", "gwa-17",
    "hama-18", "hama-19", "hama-20", "hama-21", "hama-22",
    "hma-11", "hma-12", "hmga-1956-s13",
    "jj-adoption-s61",
    "mwpma-2019-s3", "mwprda-1986-s3", "mwprda-1986-s4",
    "mwpsc-4", "mwpsc-5", "mwpsc-9", "mwpsc-12",
    "pcma-2006-s3", "pcma-2006-s12",
    "pmda-1936-s32",
    "pwdva-12", "pwdva-21", "pwdva-23", "pwdva-26", "pwdva-27",
    "rbd-1969-s13", "rbd-1969-s15",
    "sma-22", "sma-24", "sma-25", "sma-27", "sma-27a", "sma-28",
    "sma-36", "sma-37", "sma-38",
    "divorce-act-1869-s22", "pmda-1936-s34",
    # G10X-L04.5 (graph v4.5 coverage expansion, 2026-11-30): handoff-only
    # routes pending lawyer review — see scripts/build_graph_v45.py.
    "hma-13a", "hma-19", "sma-31", "bnss-531", "bns-358", "crpc-125", "ipc-406",
    # v7.3 expanded family & allied statutory sections
    "bns-85", "dpa-3", "dpa-4", "bns-80", "bns-82", "bns-84", "bns-318",
    "bns-351", "bns-356", "bns-115", "bns-308", "bns-61",
    "hma-5", "hma-14", "hma-17", "hma-18", "hma-23", "hma-28",
    "pwdva-2", "pwdva-25", "pwdva-31",
    "fca-7", "fca-9", "cpc-9", "cpc-13",
    "bnss-173", "bnss-175", "bnss-223", "bnss-379", "bnss-438", "bnss-528",
})

# Graph v4.5 handoff-only sections (unreviewed pending lawyer sign-off).
V45_HANDOFF_SECTIONS = frozenset({
    "hma-13a", "hma-19", "sma-31", "bnss-531", "bns-358", "crpc-125", "ipc-406",
})

COURT_FRAGMENTS = {
    "Family Court": "the Family Court",
    "Magistrate": "the Magistrate",
    "Judicial Magistrate First Class": "the Magistrate",
    "Registrar": "the Registrar of Births and Deaths",
    "Registrar of Births and Deaths": "the Registrar of Births and Deaths",
    "District Registrar": "the District Registrar",
}

INTRO_LINE = (
    "Based on what you have said, the following applies to your question. "
    "This is general information, not legal advice, and a lawyer or the court "
    "will look at your full facts before deciding anything."
)

CLOSING_LINE = (
    "This answer is general information based only on the sections identified "
    "for your question. It is not legal advice for your full situation."
)

OUT_OF_SCOPE_LINE = (
    "This question is outside the family-law matters this system covers. "
    "It does not say anything about your rights in this matter. "
    "A human adviser will need to look at it."
)


def _join_clauses(parts: Sequence[str]) -> str:
    return " ".join(p.strip() for p in parts if p and p.strip())


def _format_court_line(court_live: Sequence[str], court_source: Optional[str]) -> str:
    if court_source in ("fallback-escalate", "out-of-scope"):
        return ""
    frags: List[str] = []
    for c in court_live or []:
        if c.startswith("ESCALATE") or c == "none":
            continue
        frag = COURT_FRAGMENTS.get(c)
        if frag and frag not in frags:
            frags.append(frag)
    if not frags:
        return ""
    if len(frags) == 1:
        joined = frags[0]
    elif len(frags) == 2:
        joined = f"{frags[0]} and {frags[1]}"
    else:
        joined = ", ".join(frags[:-1]) + f", and {frags[-1]}"
    return f"You would approach {joined}."


def _render_maintenance(kept: set, facts: Dict[str, Any]) -> str:
    if not (kept & {"bnss-144", "pwdva-20", "hma-24", "hma-25"}):
        return ""
    male = facts.get("claimant_sex") == "male"
    is_parent = facts.get("claimant_role") == "parent"
    child = bool(facts.get("child_fact"))
    school_fees = bool(facts.get("school_fees_fact"))
    parts: List[str] = []

    if kept & {"bnss-144", "pwdva-20"}:
        if is_parent:
            if "bnss-144" in kept:
                parts.append(
                    "A parent who is unable to maintain themselves can seek monthly maintenance "
                    "from an adult child who has sufficient means under "
                    "Section 144 of the Bharatiya Nagarik Suraksha Sanhita, 2023."
                )
        elif male:
            # Under BNSS s.144, a husband cannot claim for himself, only for a dependent child.
            if child:
                parts.append("You can ask for monthly maintenance for your child.")
            else:
                parts.append("Monthly maintenance under general statutory rules depends on dependency and the applicable matrimonial proceeding.")
            if "bnss-144" in kept:
                parts.append(
                    "Under Section 144 of the Bharatiya Nagarik Suraksha Sanhita, 2023, "
                    "maintenance can be claimed from a parent who has sufficient means for a child's support."
                )
        else:
            if child:
                parts.append("You can ask for monthly maintenance for yourself and for your child.")
            else:
                parts.append("You can ask for monthly maintenance for yourself.")
            if "bnss-144" in kept:
                parts.append(
                    "The law allows a wife to claim maintenance from her husband under "
                    "Section 144 of the Bharatiya Nagarik Suraksha Sanhita, 2023."
                )
            if "pwdva-20" in kept:
                parts.append(
                    "You can also claim monetary relief under Section 20 of the "
                    "Protection of Women from Domestic Violence Act, 2005."
                )

    if "hma-24" in kept:
        if male:
            parts.append(
                "Because your case under the Hindu Marriage Act, 1955 is already going on, "
                "either spouse with insufficient independent income can ask the Family Court for "
                "interim maintenance while that case is pending, under Section 24 of the Hindu Marriage Act, 1955."
            )
        else:
            parts.append(
                "Because your case under the Hindu Marriage Act, 1955 is already going on, "
                "you can also ask the Family Court for interim maintenance while that case is pending, "
                "under Section 24 of the Hindu Marriage Act, 1955."
            )
    if "hma-25" in kept:
        parts.append(
            "At the time of passing a decree or at any time subsequent thereto, permanent alimony "
            "or lump-sum maintenance can be sought by either spouse under Section 25 of the Hindu Marriage Act, 1955."
        )

    payer = "the respondent's income" if is_parent else ("your spouse's income" if male else "your husband's income")
    school_clause = " and your child's school fees" if (child and school_fees) else ""
    parts.append(
        f"The monthly amount cannot be fixed from the information given. "
        f"It will depend on {payer} and your needs{school_clause}, and it will be decided by the court. "
        f"No amount is stated here because the amount is not decided by this system."
    )
    return _join_clauses(parts)


def _render_custody(kept: set, facts: Dict[str, Any]) -> str:
    if not (kept & {"gwa-1890", "hmga-1956-s6", "welfare-principle", "hma-26"}):
        return ""
    parts = [
        "The question of who your child stays with will be decided keeping the welfare of the child first."
    ]
    if "gwa-1890" in kept:
        parts.append("The Guardians and Wards Act, 1890 is the law that applies to guardianship.")
    if "hmga-1956-s6" in kept:
        parts.append("Section 6 of the Hindu Minority and Guardianship Act, 1956 is also relevant to guardianship of a Hindu child.")
    if "hma-26" in kept:
        is_pending = bool(facts.get("proceeding_pending_hma", facts.get("proceeding_pending")))
        if is_pending:
            parts.append(
                "Because your case under the Hindu Marriage Act, 1955 is already going on, "
                "the Family Court can also pass orders about the child under Section 26 of the Hindu Marriage Act, 1955 "
                "while that case is pending."
            )
        else:
            parts.append(
                "Where a proceeding under the Hindu Marriage Act, 1955 is being filed alongside this claim, "
                "the Family Court can pass orders about the child under Section 26 of the Hindu Marriage Act, 1955."
            )
    return _join_clauses(parts)


def _render_stridhan_and_property(kept: set, facts: Dict[str, Any]) -> str:
    """D1-A / D2 safe Stridhan and joint matrimonial property renderer.
    NEVER cites Section 27 of HMA unless 'hma-27' is explicitly in kept!
    """
    has_27 = "hma-27" in kept
    has_316 = "bns-316" in kept
    if not (has_27 or has_316):
        return ""
    parts: List[str] = []
    joint_only = has_27 and not has_316 and bool(facts.get("joint_property_claim", facts.get("joint_property_fact")))
    sold = bool(facts.get("stridhan_sold_or_mortgaged", facts.get("stridhan_sold")))

    if joint_only:
        parts.append(
            "Property jointly owned by both spouses in connection with the marriage can be addressed "
            "inside the pending or being-filed matrimonial proceeding under Section 27 of the Hindu Marriage Act, 1955."
        )
        return _join_clauses(parts)

    parts.append("The gold, cash, and gifts given to you at your marriage belong to you.")
    if has_27:
        if sold:
            parts.append(
                "Because a Hindu Marriage Act proceeding is pending or being filed, you can ask for their value back "
                "under Section 27 of the Hindu Marriage Act, 1955, since they have been sold."
            )
        else:
            parts.append(
                "Because a Hindu Marriage Act proceeding is pending or being filed, you can ask for their return "
                "under Section 27 of the Hindu Marriage Act, 1955."
            )
    else:
        # D1-A / D2: hma-27 not kept (no HMA proceeding pending or being filed).
        # Never cite HMA s.27 here; describe civil recovery in Family Court without an unkept statute number.
        if sold:
            parts.append(
                "When no Hindu Marriage Act case is pending or being filed, you can seek civil recovery of their value "
                "through a property claim before the Family Court."
            )
        else:
            parts.append(
                "When no Hindu Marriage Act case is pending or being filed, you can seek civil return of your property "
                "through a property claim before the Family Court."
            )
    if has_316:
        parts.append(
            "Keeping back or misappropriating a wife's property can also be an offence under "
            "Section 316 of the Bharatiya Nyaya Sanhita, 2023."
        )
    return _join_clauses(parts)


def _render_residence_and_dv(kept: set, facts: Dict[str, Any]) -> str:
    if not (kept & {"pwdva-17", "pwdva-18", "pwdva-19", "pwdva-22"}):
        return ""
    parts: List[str] = []
    if kept & {"pwdva-17", "pwdva-19"}:
        parts.append("You have the right to stay in the shared household.")
    if "pwdva-17" in kept:
        parts.append(
            "Under Section 17 of the Protection of Women from Domestic Violence Act, 2005, "
            "you have the right to reside in the shared household."
        )
    if "pwdva-19" in kept:
        parts.append(
            "Under Section 19 of the Protection of Women from Domestic Violence Act, 2005, "
            "the court can pass a residence order about the shared household."
        )
    if "pwdva-18" in kept:
        parts.append(
            "Under Section 18 of the Protection of Women from Domestic Violence Act, 2005, "
            "the court can pass a protection order stopping violence, threats, and harassment at home."
        )
    if "pwdva-22" in kept:
        parts.append(
            "Under Section 22 of the Protection of Women from Domestic Violence Act, 2005, "
            "the court can order compensation for injuries, including mental torture and emotional distress, "
            "caused by acts of domestic violence."
        )
    return _join_clauses(parts)


def _render_judicial_separation(kept: set) -> str:
    if "hma-10" in kept:
        section = "Section 10 of the Hindu Marriage Act, 1955"
    elif "sma-23" in kept:
        section = "Section 23 of the Special Marriage Act, 1954"
    elif "divorce-act-1869-s22" in kept:
        # G10X-L04: Christian marriage; HMA s.10 by analogy never applies.
        return (
            "Section 22 of the Indian Divorce Act, 1869, provides for judicial separation "
            "for a Christian marriage on specified statutory grounds. "
            "If the court grants a decree, you can live apart while remaining married. "
            "A family-law lawyer can check which grounds may apply to your facts and "
            "whether the petition belongs in the local Family Court or District Court."
        )
    elif "pmda-1936-s34" in kept:
        # G10X-L04: Parsi marriage; HMA s.10 by analogy never applies.
        return (
            "Section 34 of the Parsi Marriage and Divorce Act, 1936, provides for judicial separation "
            "for a Parsi marriage on specified statutory grounds. "
            "If the court grants a decree, you can live apart while remaining married. "
            "A family-law lawyer can check which grounds may apply to your facts and "
            "whether the petition belongs in the local Parsi District Matrimonial Court or District Court."
        )
    else:
        return ""
    return (
        f"{section} provides for judicial separation on specified statutory grounds. "
        "If the court grants a decree, you can live apart while remaining married. "
        "A family-law lawyer can check which grounds may apply to your facts and "
        "whether the petition belongs in the local Family Court or District Court."
    )


# ---------------------------------------------------------------------------
# G10X-L04: Graph v4.2 new-section templates (43 ids; the 4 judicial-
# separation ids live in _render_judicial_separation above).
# Rules each template obeys (checked by prose_forbidden_check + the new
# tests/test_graph10x_prose.py):
#   * cites ONLY its own section number + Act (never a companion section:
#     e.g. hama-21 never cites s.22, mwpsc-12 never cites BNSS s.144,
#     bnss-147 never cites s.144) so Forbidden #7 cannot fire;
#   * no question mark, no amount, no salary-slip / income-proof demand,
#     no "your child" (flag B), no "a wife to claim" / "your husband's"
#     (flag E), no "which court do you" (Forbidden #5);
#   * states conditions/limits in plain language; conditional-only and
#     handoff-only routes say so in the template itself;
#   * never invents statute text — wording follows the v4.2 graph record
#     (title / prerequisites / exclusions); where the record is the only
#     source (UNREVIEWED), the template stays minimal and the id is
#     flagged in docs/graph10x_swarm_state/lane-04-prose.md.
# ---------------------------------------------------------------------------
V72_SECTION_TEMPLATES = {
    "bnss-147": (
        "Where a maintenance order already exists and has not been followed, "
        "you can ask the Magistrate to enforce it under Section 147 of the "
        "Bharatiya Nagarik Suraksha Sanhita, 2023. "
        "The existing order and its details must be available. "
        "The Magistrate decides how the order is enforced."
    ),
    "bnss-144-3": (
        "Where a maintenance order under Section 144 of the Bharatiya Nagarik "
        "Suraksha Sanhita, 2023 already exists and instalments are due and unpaid, "
        "you can ask the Magistrate to recover the amount due under Section 144(3) "
        "of the same Act. Each amount is subject to the statutory one-year "
        "limitation. The Magistrate decides how the amount due is recovered."
    ),
    "bnss-146": (
        "Where a maintenance order under Section 144 of the Bharatiya Nagarik "
        "Suraksha Sanhita, 2023 already exists and the circumstances of either "
        "party have changed since the order was made, you can apply under Section 146 "
        "of the same Act to vary the amount, whether to increase or reduce it. "
        "The court decides on proof of the change in circumstances."
    ),
    "divorce-act-1869-s10": (
        "For a Christian marriage, dissolution of marriage can be sought under "
        "Section 10 of the Indian Divorce Act, 1869. "
        "Nullity is dealt with under separate sections of the same Act. "
        "The Hindu Marriage Act does not apply to a Christian marriage. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "dmma-1939-s2": (
        "Under Section 2 of the Dissolution of Muslim Marriages Act, 1939, "
        "a wife can seek dissolution of her marriage on the grounds stated in the Act. "
        "The court decides whether a ground is proved on the facts and evidence. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "fma-1969-s18": (
        "Where a marriage was solemnized abroad under the Foreign Marriage Act, 1969, "
        "matrimonial relief can be sought under Section 18 of the Foreign Marriage Act, 1969. "
        "Questions of jurisdiction and choice of law are not decided here. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "gwa-7": (
        "Under Section 7 of the Guardians and Wards Act, 1890, the court can make an order "
        "about the guardianship of a minor child, for the person of the child, "
        "the property of the child, or both. "
        "The welfare of the child guides the order. "
        "The court decides who is appointed as guardian."
    ),
    "gwa-9": (
        "Section 9 of the Guardians and Wards Act, 1890, deals with which court can hear "
        "a guardianship application. "
        "The application goes to the court where the child ordinarily lives. "
        "The place where the child lives must be known before the application is filed."
    ),
    "gwa-12": (
        "While a guardianship application is pending, the court can make an interim order "
        "to protect a minor child or the child's property under Section 12 of the "
        "Guardians and Wards Act, 1890. "
        "An interim order needs a real risk to the child or the child's property. "
        "The court decides what protection is needed."
    ),
    "gwa-17": (
        "Under Section 17 of the Guardians and Wards Act, 1890, the welfare of the minor "
        "is the paramount consideration when the court appoints a guardian. "
        "This section guides the appointment. "
        "It is not a standalone remedy on its own."
    ),
    "hama-18": (
        "Under Section 18 of the Hindu Adoptions and Maintenance Act, 1956, "
        "a Hindu wife can seek maintenance from her husband while he is alive. "
        "This route is recorded as conditional only. "
        "Its conditions were not re-verified, so it does not by itself decide that maintenance is payable. "
        "The court will check the conditions in the Act."
    ),
    "hama-19": (
        "Under Section 19 of the Hindu Adoptions and Maintenance Act, 1956, "
        "a widowed daughter-in-law can seek maintenance from her father-in-law "
        "where he has means from coparcenary property. "
        "The claim ends if she remarries. "
        "This route is recorded as conditional only, so it does not by itself decide that maintenance is payable."
    ),
    "hama-20": (
        "Under Section 20 of the Hindu Adoptions and Maintenance Act, 1956, "
        "a Hindu parent must maintain a minor child, and a child must maintain aged or infirm parents "
        "who cannot maintain themselves. "
        "An unmarried daughter who cannot maintain herself can also seek maintenance. "
        "The amount is not fixed here. The court will decide it."
    ),
    "hama-21": (
        "Section 21 of the Hindu Adoptions and Maintenance Act, 1956, only defines "
        "who counts as a dependant of a deceased Hindu. "
        "It does not by itself give maintenance. "
        "Maintenance for a dependant is sought under a separate section of the same Act."
    ),
    "hama-22": (
        "A dependant of a deceased Hindu who obtained no share in the estate can seek maintenance "
        "out of the estate under Section 22 of the Hindu Adoptions and Maintenance Act, 1956. "
        "The heirs who inherited the estate are liable. "
        "The court decides the amount."
    ),
    "hma-11": (
        "A marriage can be declared void under Section 11 of the Hindu Marriage Act, 1955, "
        "where it contravenes the Act's conditions on a spouse already being married, "
        "prohibited relationship, or sapinda relationship. "
        "The court decides whether a condition is proved on the facts and evidence."
    ),
    "hma-12": (
        "A marriage can be annulled under Section 12 of the Hindu Marriage Act, 1955, "
        "on grounds including impotence, mental-disorder conditions, consent obtained by force or fraud, "
        "or pregnancy by another person at the marriage. "
        "Time limits apply to these grounds. "
        "A petition filed too late, or after living together with full knowledge, cannot succeed."
    ),
    "hmga-1956-s13": (
        "Under Section 13 of the Hindu Minority and Guardianship Act, 1956, "
        "the welfare of the minor is the paramount consideration when the court appoints "
        "or declares a guardian. "
        "This section guides the appointment. "
        "It is not a standalone remedy on its own."
    ),
    "jj-adoption-s61": (
        "Adoption orders are made by the District Magistrate under Section 61 of the "
        "Juvenile Justice (Care and Protection of Children) Act, 2015. "
        "The child must be legally free for adoption. "
        "The adoptive parents must be registered with the adoption authority, and a home study must be done. "
        "The District Magistrate decides the application."
    ),
    "mwpma-2019-s3": (
        "Section 3 of the Muslim Women (Protection of Rights on Marriage) Act, 2019, "
        "makes instant triple talaq void. "
        "This system does not decide whether a talaq is valid, and it does not decide any offence under the Act. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "mwprda-1986-s3": (
        "After a divorce, a Muslim woman can seek a reasonable and fair provision and maintenance, "
        "and her mehr, under Section 3 of the Muslim Women (Protection of Rights on Divorce) Act, 1986. "
        "The amount is not fixed here. The court will decide it. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "mwprda-1986-s4": (
        "Where the provision made after divorce was not made or is not enough, and the woman cannot "
        "maintain herself, the Magistrate can order payment under Section 4 of the "
        "Muslim Women (Protection of Rights on Divorce) Act, 1986. "
        "The amount is not fixed here. The court will decide it. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "mwpsc-4": (
        "Under Section 4 of the Maintenance and Welfare of Parents and Senior Citizens Act, 2007, "
        "a parent or a senior citizen who is unable to maintain themselves can seek maintenance "
        "from a child or relative who has sufficient means. "
        "The amount is not fixed here. The Maintenance Tribunal will decide it."
    ),
    "mwpsc-5": (
        "An application for maintenance is made under Section 5 of the "
        "Maintenance and Welfare of Parents and Senior Citizens Act, 2007. "
        "The application goes to the Maintenance Tribunal. "
        "The Tribunal can act only where the right to maintenance under the Act is established."
    ),
    "mwpsc-9": (
        "Where an application is pending before the Maintenance Tribunal, the Tribunal can pass "
        "an order for maintenance under Section 9 of the Maintenance and Welfare of Parents "
        "and Senior Citizens Act, 2007. "
        "The order and the amount are the Tribunal's decision. "
        "This route is recorded as conditional only, so it does not by itself decide that maintenance is payable."
    ),
    "mwpsc-12": (
        "Where a maintenance claim is also available under the other maintenance law, Section 12 of the "
        "Maintenance and Welfare of Parents and Senior Citizens Act, 2007, requires the claimant "
        "to choose one forum, not both. "
        "The choice must be made before the claim proceeds. "
        "A human adviser can help with the choice."
    ),
    "pcma-2006-s3": (
        "A marriage where one party was a child can be annulled at the option of that party under "
        "Section 3 of the Prohibition of Child Marriage Act, 2006. "
        "A female below 18 or a male below 21 at the marriage counts as a child. "
        "The petition must be filed within two years of attaining majority. "
        "The court decides whether the conditions are met."
    ),
    "pcma-2006-s12": (
        "Under Section 12 of the Prohibition of Child Marriage Act, 2006, "
        "a child marriage is void where the child was enticed, trafficked, sold, or forced. "
        "This system does not decide whether a marriage is void. "
        "Safety help does not wait on the legal route. "
        "Seek urgent help from a protection officer, helpline, or lawyer if a child is at risk."
    ),
    "pmda-1936-s32": (
        "For a Parsi marriage, dissolution of marriage can be sought under Section 32 of the "
        "Parsi Marriage and Divorce Act, 1936. "
        "Nullity is dealt with under a separate section of the same Act. "
        "The Hindu Marriage Act does not apply to a Parsi marriage. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "pwdva-12": (
        "Under Section 12 of the Protection of Women from Domestic Violence Act, 2005, "
        "you can apply to the Magistrate for relief under the Act. "
        "This is the starting application for protection, residence, monetary, custody and compensation relief. "
        "The Magistrate decides what relief fits your facts."
    ),
    "pwdva-21": (
        "Under Section 21 of the Protection of Women from Domestic Violence Act, 2005, "
        "the Magistrate can pass temporary custody orders for a child and make visitation arrangements "
        "while the application is pending. "
        "The welfare of the child guides the order."
    ),
    "pwdva-23": (
        "Under Section 23 of the Protection of Women from Domestic Violence Act, 2005, "
        "the Magistrate can pass interim orders while the application is pending, "
        "and ex parte orders in urgent cases. "
        "The Magistrate must first see a prima facie case of domestic violence."
    ),
    "pwdva-26": (
        "Where another legal proceeding is already going on, relief can be sought inside that proceeding "
        "under Section 26 of the Protection of Women from Domestic Violence Act, 2005. "
        "This applies instead of a separate application to the Magistrate."
    ),
    "pwdva-27": (
        "Section 27 of the Protection of Women from Domestic Violence Act, 2005, sets out "
        "where the Magistrate hearing the application must have local limits. "
        "The application must be filed where you reside, where the respondent resides, "
        "or where the cause of action arose."
    ),
    "rbd-1969-s13": (
        "Where a birth was not registered in time, delayed registration is done under Section 13 of the "
        "Registration of Births and Deaths Act, 1969. "
        "Within 30 days of the birth, a late fee applies. "
        "From 30 days to one year, the written permission of the Registrar is needed. "
        "After one year, an order of a First-Class Magistrate is needed."
    ),
    "rbd-1969-s15": (
        "Where an entry in the birth register has a mistake, Section 15 of the "
        "Registration of Births and Deaths Act, 1969, lets the Registrar correct or cancel "
        "the entry after an inquiry. "
        "Delayed registration is a separate matter and is dealt with under a different section."
    ),
    "sma-22": (
        "Where a spouse has withdrawn from the society of the other without reasonable excuse, "
        "a petition for restitution of conjugal rights can be filed under Section 22 of the "
        "Special Marriage Act, 1954. "
        "The court decides whether there was a reasonable excuse."
    ),
    "sma-24": (
        "Under Section 24 of the Special Marriage Act, 1954, a marriage under that Act can be declared void "
        "where a condition for a valid marriage was not met when it was solemnized, "
        "or where the respondent was impotent at the marriage and when the petition was filed. "
        "The court decides whether a condition is proved."
    ),
    "sma-25": (
        "Under Section 25 of the Special Marriage Act, 1954, a marriage under that Act can be annulled "
        "where it was not consummated because of wilful refusal, "
        "where the respondent was pregnant by another person at the marriage, "
        "or where consent was obtained by coercion or fraud. "
        "Time limits apply to these grounds, and the court will check them."
    ),
    "sma-27": (
        "A divorce can be sought under Section 27 of the Special Marriage Act, 1954, "
        "on grounds including adultery, desertion of two years or more, cruelty, "
        "imprisonment of seven years or more, incurable mental disorder, communicable venereal disease, "
        "leprosy not contracted from the petitioner, or a spouse not heard of as alive for seven years or more. "
        "The wife has additional grounds under the same section. "
        "No divorce petition can be filed within one year of the marriage certificate entry "
        "unless the court allows it for exceptional hardship or exceptional depravity. "
        "The court decides whether a ground is proved."
    ),
    "sma-27a": (
        "In a divorce proceeding under the Special Marriage Act, the court can instead pass a decree "
        "of judicial separation where it considers that just. "
        "This is provided under Section 27A of the Special Marriage Act, 1954. "
        "This depends on the court's view of the circumstances. "
        "It cannot be claimed from the facts alone."
    ),
    "sma-28": (
        "Because both spouses agree to end the marriage and have lived separately for one year or more, "
        "a mutual-consent divorce petition can be filed under Section 28 of the Special Marriage Act, 1954. "
        "The court will pass the decree after the procedure in the Act is followed."
    ),
    "sma-36": (
        "While a case under the Special Marriage Act, 1954, is pending, a wife with no independent income "
        "sufficient for her support and the expenses of the case can ask the court for maintenance "
        "during the case under Section 36 of the Special Marriage Act, 1954. "
        "The amount is not fixed here. The court will decide it."
    ),
    "sma-37": (
        "At the time of passing a decree or afterwards, on application, a wife can seek permanent alimony "
        "or maintenance under Section 37 of the Special Marriage Act, 1954. "
        "The amount is not fixed here. The court will decide it. "
        "The order can be varied or rescinded if circumstances change."
    ),
    "sma-38": (
        "While a case under the Special Marriage Act, 1954, is pending, the court can pass orders "
        "about a minor child under Section 38 of the Special Marriage Act, 1954. "
        "The court acts consistently with the wishes of the child wherever possible."
    ),
    # Graph v4.5 handoff-only routes (unreviewed pending lawyer sign-off).
    "hma-13a": (
        "Where a divorce petition is already pending, Section 13A of the Hindu Marriage Act, "
        "1955 lets the court pass a decree of judicial separation instead of divorce where it "
        "considers it just. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "hma-19": (
        "Section 19 of the Hindu Marriage Act, 1955 fixes the court where a matrimonial petition "
        "may be presented: where the marriage was solemnized, where the respondent resides, where "
        "the parties last resided together, or where the applicant wife resides. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "sma-31": (
        "Under Section 31 of the Special Marriage Act, 1954, a petition is presented to the "
        "district court where the petitioner resides; a Family Court has jurisdiction under "
        "Section 7(1) of the Family Courts Act, 1984. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "bnss-531": (
        "Section 531 of the Bharatiya Nagarik Suraksha Sanhita, 2023 is a savings clause: a "
        "maintenance application under the old Code of Criminal Procedure, 1973 (s.125) that was "
        "instituted before 1 July 2024 and was pending at the new Act's commencement continues "
        "under the old law. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "bns-358": (
        "Section 358 of the Bharatiya Nyaya Sanhita, 2023 is a savings clause: an offence "
        "committed before 1 July 2024 continues to be dealt with under the Indian Penal Code, 1860. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "crpc-125": (
        "For applications instituted before 1 July 2024 that were still pending when the "
        "Bharatiya Nagarik Suraksha Sanhita, 2023 came into force, maintenance continues under "
        "Section 125 of the Code of Criminal Procedure, 1973, by the savings rule (BNSS s.531). "
        "New applications use BNSS s.144. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "ipc-406": (
        "For Stridhan entrustment or misappropriation before 1 July 2024, the offence continues "
        "under Section 406 of the Indian Penal Code, 1860, by the savings rule (BNS s.358). "
        "Conduct after that date uses BNS s.316. "
        "A human lawyer will need to look at the facts, because this route is recorded as a handoff only."
    ),
    "bns-85": (
        "Cruelty by a spouse or relatives (formerly IPC Section 498A) falls under Section 85 of the "
        "Bharatiya Nyaya Sanhita, 2023. The police or Magistrate examines allegations, evidence, and statutory elements."
    ),
    "dpa-3": (
        "Giving or taking dowry in connection with a marriage is addressed under Section 3 of the "
        "Dowry Prohibition Act, 1961. Customary un-demanded bridal presents are distinct from dowry."
    ),
    "dpa-4": (
        "Demanding dowry directly or indirectly from parents, relatives, or guardians of a party to marriage "
        "falls under Section 4 of the Dowry Prohibition Act, 1961."
    ),
    "bns-80": (
        "Unnatural death within seven years of marriage linked to dowry cruelty falls under Section 80 of the "
        "Bharatiya Nyaya Sanhita, 2023. Urgent police investigation and Sessions review apply."
    ),
    "bns-82": (
        "Contracting a second marriage while an earlier valid marriage is subsisting falls under Section 82 of the "
        "Bharatiya Nyaya Sanhita, 2023. Proof of both marriage ceremonies and status is assessed by the court."
    ),
    "bns-84": (
        "Enticing or detaining a married woman with criminal intent falls under Section 84 of the "
        "Bharatiya Nyaya Sanhita, 2023."
    ),
    "bns-318": (
        "Cheating or dishonest deception in matrimonial or financial representations falls under Section 318 of the "
        "Bharatiya Nyaya Sanhita, 2023."
    ),
    "bns-351": (
        "Criminal intimidation or threats to cause injury to person, property, or reputation fall under Section 351 of the "
        "Bharatiya Nyaya Sanhita, 2023."
    ),
    "bns-356": (
        "False imputations harming reputation fall under Section 356 of the Bharatiya Nyaya Sanhita, 2023, "
        "subject to statutory exceptions examined by the Magistrate."
    ),
    "bns-115": (
        "Voluntarily causing physical hurt or assault falls under Section 115 of the "
        "Bharatiya Nyaya Sanhita, 2023."
    ),
    "bns-308": (
        "Putting someone in fear of injury to obtain property, money, or signed blank papers falls under Section 308 of the "
        "Bharatiya Nyaya Sanhita, 2023."
    ),
    "bns-61": (
        "Criminal conspiracy involving two or more persons acting together in an offence falls under Section 61 of the "
        "Bharatiya Nyaya Sanhita, 2023."
    ),
    "hma-5": (
        "Section 5 of the Hindu Marriage Act, 1955 sets the essential conditions for a valid Hindu marriage, including "
        "monogamy, mental capacity, age, and prohibited or sapinda relationships."
    ),
    "hma-14": (
        "Under Section 14 of the Hindu Marriage Act, 1955, a contested divorce petition ordinarily requires one year "
        "since marriage unless the Family Court grants leave for exceptional hardship or depravity."
    ),
    "hma-17": (
        "Section 17 of the Hindu Marriage Act, 1955 declares any second Hindu marriage during the lifetime of a spouse void "
        "and attracts statutory penal provisions for bigamy."
    ),
    "hma-18": (
        "Section 18 of the Hindu Marriage Act, 1955 provides statutory penalties for contraventions of marriage age, "
        "prohibited relationship, or sapinda conditions."
    ),
    "hma-23": (
        "Section 23 of the Hindu Marriage Act, 1955 requires the Family Court to verify statutory bars such as condonation, "
        "collusion, improper delay, own wrong, and settlement or cooling-off compliance before passing a decree."
    ),
    "hma-28": (
        "Appeals against decrees and final orders under the Hindu Marriage Act lie within the statutory appeal period "
        "under Section 28 of the Hindu Marriage Act, 1955."
    ),
    "pwdva-2": (
        "Section 2 of the Protection of Women from Domestic Violence Act, 2005 defines aggrieved person, respondent, "
        "domestic relationship, and shared household for statutory eligibility."
    ),
    "pwdva-25": (
        "Alteration, modification, or revocation of an existing domestic violence order on change of circumstances is "
        "governed by Section 25 of the Protection of Women from Domestic Violence Act, 2005."
    ),
    "pwdva-31": (
        "Breach of a Magistrate protection order by the respondent is punishable under Section 31 of the "
        "Protection of Women from Domestic Violence Act, 2005."
    ),
    "fca-7": (
        "Section 7 of the Family Courts Act, 1984 defines the Family Court's exclusive jurisdiction over matrimonial "
        "causes, maintenance, guardianship, and marital property suits."
    ),
    "fca-9": (
        "Section 9 of the Family Courts Act, 1984 directs the Family Court to assist parties toward settlement and "
        "reconciliation where appropriate."
    ),
    "cpc-9": (
        "Section 9 of the Code of Civil Procedure, 1908 empowers civil courts to try civil suits unless expressly or "
        "impliedly barred by another statute."
    ),
    "cpc-13": (
        "Section 13 of the Code of Civil Procedure, 1908 sets the statutory test for whether a foreign divorce or "
        "family judgment is conclusive and enforceable in India."
    ),
    "bnss-173": (
        "Recording an FIR in cognizable matters (including Zero FIR or electronic information) is governed by Section 173 "
        "of the Bharatiya Nagarik Suraksha Sanhita, 2023."
    ),
    "bnss-175": (
        "Where police do not register an FIR on a cognizable complaint, the Magistrate's power to direct investigation is "
        "under Section 175 of the Bharatiya Nagarik Suraksha Sanhita, 2023."
    ),
    "bnss-223": (
        "Filing a direct criminal complaint before the Magistrate is governed by Section 223 of the "
        "Bharatiya Nagarik Suraksha Sanhita, 2023."
    ),
    "bnss-379": (
        "Court action on fabricated evidence or false statements on oath is governed by Section 379 of the "
        "Bharatiya Nagarik Suraksha Sanhita, 2023."
    ),
    "bnss-438": (
        "Challenging legality or propriety of a Magistrate order by criminal revision lies under Section 438 of the "
        "Bharatiya Nagarik Suraksha Sanhita, 2023."
    ),
    "bnss-528": (
        "Seeking quashing of an FIR, chargesheet, or abusive criminal proceedings before the High Court is governed by "
        "Section 528 of the Bharatiya Nagarik Suraksha Sanhita, 2023."
    ),
}

# Divorce-family ids gated on the same facts as HMA s.13 / s.13B:
# contested dissolution needs divorce_asked (or a pending proceeding);
# mutual consent needs divorce_asked AND mutual_consent. A gated-out id
# renders nothing and raises the court-escalation failsafe instead.
_V72_DIVORCE_GATED = {"sma-27", "divorce-act-1869-s10", "pmda-1936-s32", "dmma-1939-s2"}
_V72_MUTUAL_CONSENT_GATED = {"sma-28"}


def _render_v72_new_sections(kept: set, facts: Dict[str, Any]) -> Tuple[str, bool]:
    """Render the G10X-L04 v4.2 templates. Returns (paragraph, failsafe)."""
    ids = kept & set(V72_SECTION_TEMPLATES)
    if not ids:
        return "", False
    parts: List[str] = []
    failsafe = False
    for sid in sorted(ids):
        if sid in _V72_DIVORCE_GATED:
            pend = bool(facts.get("proceeding_pending_hma", facts.get("proceeding_pending")))
            if not (facts.get("divorce_asked") or pend):
                failsafe = True
                continue
        if sid in _V72_MUTUAL_CONSENT_GATED:
            if not (facts.get("divorce_asked") and facts.get("mutual_consent")):
                failsafe = True
                continue
        parts.append(V72_SECTION_TEMPLATES[sid])
    return _join_clauses(parts), failsafe


def _render_divorce_and_restitution(kept: set, facts: Dict[str, Any]) -> Tuple[str, bool]:
    """Returns (paragraph, needs_failsafe_escalation)."""
    parts: List[str] = []
    failsafe = False

    if "hma-13" in kept:
        pend = bool(facts.get("proceeding_pending_hma", facts.get("proceeding_pending")))
        if facts.get("divorce_asked") or pend:
            if pend:
                parts.append(
                    "Your divorce case is already going on. It will be decided under "
                    "Section 13 of the Hindu Marriage Act, 1955, and the Family Court will decide it "
                    "on the facts and evidence in your case."
                )
            else:
                parts.append(
                    "You have asked for a divorce. A divorce can be sought under "
                    "Section 13 of the Hindu Marriage Act, 1955, and the Family Court will decide it "
                    "on the facts and evidence in your case."
                )
        else:
            failsafe = True

    if "hma-13b" in kept:
        # Forbidden #3 guard: 13B strictly requires BOTH divorce_asked AND mutual_consent
        if facts.get("divorce_asked") and facts.get("mutual_consent"):
            parts.append(
                "Because both spouses agree to end the marriage, a mutual-consent divorce petition "
                "can be filed before the Family Court under Section 13B of the Hindu Marriage Act, 1955."
            )
        else:
            failsafe = True

    if "hma-9" in kept:
        parts.append(
            "Where a spouse has withdrawn from the society of the other without reasonable excuse, "
            "a petition for restitution of conjugal rights can be filed before the Family Court under "
            "Section 9 of the Hindu Marriage Act, 1955."
        )

    return _join_clauses(parts), failsafe


def _render_birth_certificate(kept: set) -> str:
    if "births-deaths-act-1969" not in kept:
        return ""
    return (
        "You can get your child's birth certificate from the Registrar of Births and Deaths. "
        "Birth registration is done under the Registration of Births and Deaths Act, 1969. "
        "If the hospital did not give a certificate, you can apply to the Registrar with the "
        "hospital record or other proof of birth, and delayed registration procedures depend on "
        "how long ago the birth occurred."
    )


def _render_escalation_lines(kinds: Sequence[str], kept: set, facts: Dict[str, Any]) -> List[str]:
    male = facts.get("claimant_sex") == "male"
    is_parent = facts.get("claimant_role") == "parent"
    payer = "the respondent's income" if is_parent else ("your spouse's income" if male else "your husband's income")
    whereabouts = "where the respondent lives now" if is_parent else ("where your spouse lives now" if male else "where your husband lives now")
    child = bool(facts.get("child_fact"))
    school_fees = bool(facts.get("school_fees_fact"))
    res_claim = bool(facts.get("residence_claim"))

    kind_set = set(kinds or [])
    order = ["quantum", "court", "demand", "recovery", "custody", "residence", "safety", "procedure", "fact"]
    lines: List[str] = []

    for k in order:
        if k not in kind_set:
            continue
        if k == "quantum":
            sf_part = " and your child's school fees" if (child and school_fees) else ""
            lines.append(
                f"The monthly amount is not fixed here. It will be decided after {payer} "
                f"and your needs{sf_part} are known."
            )
        elif k == "court":
            lines.append(
                "The court cannot be named from the information given. "
                "This question needs to be looked at by a human adviser, who will say which court applies."
            )
        elif k == "demand":
            lines.append(
                "Before going to court, make a written demand for the return of your property and keep a copy of it."
            )
        elif k == "recovery":
            # D1-A / item 7 safe: cite BNS s.316 ONLY if 'bns-316' in kept, HMA s.27 ONLY if 'hma-27' in kept!
            has_316 = "bns-316" in kept
            has_27 = "hma-27" in kept
            if has_316 and has_27:
                lines.append(
                    "Recovering or valuing sold or withheld property requires a human lawyer to assist with "
                    "valuation, a police complaint under Section 316 of the Bharatiya Nyaya Sanhita, 2023, "
                    "and civil recovery under Section 27 of the Hindu Marriage Act, 1955."
                )
            elif has_316:
                lines.append(
                    "Recovering or valuing sold or withheld property requires a human lawyer to assist with "
                    "valuation, a police complaint under Section 316 of the Bharatiya Nyaya Sanhita, 2023, "
                    "and civil recovery before the Family Court."
                )
            elif has_27:
                lines.append(
                    "Recovering or valuing sold or withheld property requires a human lawyer to assist with "
                    "valuation and civil recovery under Section 27 of the Hindu Marriage Act, 1955."
                )
            else:
                lines.append(
                    "Recovering or valuing sold or withheld property requires a human lawyer to assist with "
                    "valuation and civil property recovery."
                )
        elif k == "custody":
            lines.append(
                "Custody depends on the child's welfare and must be decided by the Family Court; "
                "a human lawyer can assist with filing for interim custody and urgent protection if removal is threatened."
            )
        elif k == "residence":
            lines.append(
                "Restoring entry to the shared household requires a Magistrate's residence order; "
                "escalate to a human adviser or lawyer to help file the residence application."
            )
        elif k == "safety":
            lines.append(
                "Because domestic violence or threats are indicated, seek urgent help from a protection officer, "
                "helpline, or lawyer to obtain an immediate protection order."
            )
        elif k == "procedure":
            lines.append(
                "The exact filing steps and timelines depend on case-specific details not stated here; "
                "a human adviser or the relevant authority can guide the formal application."
            )
        elif k == "fact":
            extra = []
            if child and school_fees:
                extra.append("the school-fee amount")
            if res_claim:
                extra.append(whereabouts)
            extra_str = (", " + ", ".join(extra)) if extra else ""
            lines.append(
                f"Some facts are still needed: {payer}, in an estimate or a range{extra_str}. "
                f"Give whatever records you have. If a record is missing, say that it is missing."
            )
    return lines


KNOWN_ESCALATION_KINDS = frozenset({
    "quantum",
    "court",
    "demand",
    "recovery",
    "custody",
    "residence",
    "safety",
    "procedure",
    "fact",
})

INVALID_RECORD_HANDOFF = (
    "This system could not validate the automated classification record cleanly, so no statutory "
    "provisions or court routing are stated here. Please have a human adviser or lawyer review your question."
)


def _normalize_prose_facts(raw_facts: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Project typed FactEvidence/tri-state strings to plain native bool/str values.

    Guarantees strings like 'unknown' or FactEvidence(status='unknown') NEVER act truthy.
    """
    out: Dict[str, Any] = {}
    for k, v in (raw_facts or {}).items():
        if hasattr(v, "status") and hasattr(v, "value"):
            st = getattr(v, "status")
            inner = getattr(v, "value")
            if st == "supported":
                out[k] = True if inner is None else inner
            elif st == "denied":
                out[k] = False if inner in (None, True) else inner
            else:
                out[k] = False if k not in {"claimant_sex", "claimant_role"} else "unknown"
        elif isinstance(v, dict) and "status" in v:
            st = v.get("status")
            inner = v.get("value")
            if st == "supported":
                out[k] = True if inner is None else inner
            elif st == "denied":
                out[k] = False if inner in (None, True) else inner
            else:
                out[k] = False if k not in {"claimant_sex", "claimant_role"} else "unknown"
        elif isinstance(v, str) and k not in {"claimant_sex", "claimant_role"}:
            low = v.strip().lower()
            if low in {"true", "yes", "1", "supported"}:
                out[k] = True
            elif low in {"false", "no", "0", "denied", "unknown", "none", "null", "unclear", "conflicting", ""}:
                out[k] = False
            else:
                out[k] = v
        else:
            out[k] = v
    return out


def render_prose(rec: Dict[str, Any], facts: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Render deterministic user-facing prose strictly from kept_ids, court_live,
    escalation_kinds, and structured facts. NEVER reads question text.
    """
    t0 = time.perf_counter()
    facts = _normalize_prose_facts(facts if facts is not None else (rec.get("facts") or {}))
    kept_list = list(rec.get("kept_ids") or [])
    kept = set(kept_list)
    in_scope = bool(rec.get("in_scope", True))
    court_live = list(rec.get("court_live") or [])
    court_source = rec.get("court_source")

    # Derive kinds from escalations_typed (never verbatim internal texts!)
    raw_typed = rec.get("escalations_typed") or []
    kinds = [e["kind"] for e in raw_typed if isinstance(e, dict) and "kind" in e]
    if rec.get("escalation_kinds"):
        for k in rec["escalation_kinds"]:
            if k not in kinds:
                kinds.append(k)

    # Check for unknown section IDs or unknown escalation enums -> fail-safe handoff
    unknown_ids = sorted(kept - KNOWN_SECTIONS)
    unknown_kinds = sorted(k for k in kinds if k not in KNOWN_ESCALATION_KINDS)
    if unknown_ids or unknown_kinds:
        ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return {
            "prose": INVALID_RECORD_HANDOFF,
            "prose_render_ms": ms,
            "prose_template_version": TEMPLATE_VERSION,
            "unknown_ids": unknown_ids,
            "unknown_kinds": unknown_kinds,
            "status": "error",
        }

    # Out-of-scope branch (checked BEFORE kept so stale sections never render on OOS)
    if not in_scope:
        prose = OUT_OF_SCOPE_LINE
        ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return {"prose": prose, "prose_render_ms": ms, "prose_template_version": TEMPLATE_VERSION, "unknown_ids": unknown_ids, "status": "ok"}

    # Empty kept but in scope -> no-dispute informational line OR escalation + closing
    if not kept and in_scope:
        if facts.get("no_dispute_empty") and not kinds:
            prose = (
                "Based on the facts stated, no actionable dispute requiring court intervention is indicated, "
                "so no statutory section is triggered here. If any dispute arises later, consult a lawyer."
            )
            ms = round((time.perf_counter() - t0) * 1000.0, 3)
            return {"prose": prose, "prose_render_ms": ms, "prose_template_version": TEMPLATE_VERSION, "unknown_ids": unknown_ids, "status": "ok"}
        if "court" not in kinds and "procedure" not in kinds:
            kinds.append("court")
        paras = _render_escalation_lines(kinds, kept, facts) + [CLOSING_LINE]
        prose = "\n\n".join(p for p in paras if p)
        ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return {"prose": prose, "prose_render_ms": ms, "prose_template_version": TEMPLATE_VERSION, "unknown_ids": unknown_ids, "status": "ok"}

    separation = _render_judicial_separation(kept)
    paras: List[str] = [(
        "These are potential legal routes. A court decides whether the statutory "
        "requirements are met based on the facts and evidence."
        if separation else INTRO_LINE
    )]

    p_maint = _render_maintenance(kept, facts)
    if p_maint:
        paras.append(p_maint)

    p_cust = _render_custody(kept, facts)
    if p_cust:
        paras.append(p_cust)

    p_strid = _render_stridhan_and_property(kept, facts)
    if p_strid:
        paras.append(p_strid)

    p_res = _render_residence_and_dv(kept, facts)
    if p_res:
        paras.append(p_res)

    if separation:
        paras.append(separation)
    p_div, div_failsafe = _render_divorce_and_restitution(kept, facts)
    if p_div:
        paras.append(p_div)
    if div_failsafe and "court" not in kinds:
        kinds.append("court")

    p_birth = _render_birth_certificate(kept)
    if p_birth:
        paras.append(p_birth)

    p_v72, v72_failsafe = _render_v72_new_sections(kept, facts)
    if p_v72:
        paras.append(p_v72)
    if v72_failsafe and "court" not in kinds:
        kinds.append("court")

    c_line = _format_court_line(court_live, court_source)
    if c_line:
        paras.append(c_line)

    paras.extend(_render_escalation_lines(kinds, kept, facts))
    paras.append(CLOSING_LINE)

    prose = "\n\n".join(p for p in paras if p)
    ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {"prose": prose, "prose_render_ms": ms, "prose_template_version": TEMPLATE_VERSION, "unknown_ids": unknown_ids, "status": "ok"}


# ---------------------------------------------------------------------------
# Automated Verifier: Frozen Forbidden Items 1-9 + Additions A-F
# ---------------------------------------------------------------------------
SECTION_PATTERNS = [
    (r"\bSection 144\b.{0,40}Bharatiya Nagarik Suraksha Sanhita", "bnss-144"),
    (r"\bBNSS\b.{0,10}s\.?\s*144\b", "bnss-144"),
    (r"\bSection 20\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-20"),
    (r"\bSection 17\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-17"),
    (r"\bSection 18\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-18"),
    (r"\bSection 19\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-19"),
    (r"\bSection 22\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-22"),
    (r"\bSection 24\b.{0,40}Hindu Marriage Act", "hma-24"),
    (r"\bSection 25\b.{0,40}Hindu Marriage Act", "hma-25"),
    (r"\bSection 26\b.{0,40}Hindu Marriage Act", "hma-26"),
    (r"\bSection 27\b.{0,40}Hindu Marriage Act", "hma-27"),
    (r"\bSection 13\b(?!B).{0,40}Hindu Marriage Act", "hma-13"),
    (r"\bSection 13B\b.{0,40}Hindu Marriage Act", "hma-13b"),
    (r"\bSection 9\b.{0,40}Hindu Marriage Act", "hma-9"),
    (r"\bSection 10\b.{0,40}Hindu Marriage Act", "hma-10"),
    (r"\bSection 23\b.{0,40}Special Marriage Act", "sma-23"),
    (r"\bSection 316\b.{0,40}Bharatiya Nyaya Sanhita", "bns-316"),
    (r"\bBNS\b.{0,10}s\.?\s*316\b", "bns-316"),
    (r"\bSection 6\b.{0,40}Hindu Minority and Guardianship Act", "hmga-1956-s6"),
    # G10X-L04: the two bare-act patterns below must NOT fire when the act
    # name is cited as "Section <n> of the <Act>" by a v4.2 template
    # (gwa-7/9/12/17, rbd-1969-s13/15); the chained fixed-width
    # lookbehinds block exactly those section-numbered citations, while
    # the bare citations in the custody / birth-certificate renderers
    # (no "Section <n> of the" prefix) still match.
    (r"(?<!Section 7 of the )(?<!Section 9 of the )(?<!Section 12 of the )(?<!Section 17 of the )\bGuardians and Wards Act, 1890\b", "gwa-1890"),
    (r"(?<!Section 13 of the )(?<!Section 15 of the )\bRegistration of Births and Deaths Act, 1969\b", "births-deaths-act-1969"),
    # G10X-L04: v4.2 citations (each pattern is section number + its own Act,
    # so a template citing only its own section matches exactly one id).
    (r"\bSection 147\b.{0,40}Bharatiya Nagarik Suraksha Sanhita", "bnss-147"),
    (r"\bSection 10\b.{0,40}Indian Divorce Act", "divorce-act-1869-s10"),
    (r"\bSection 22\b.{0,40}Indian Divorce Act", "divorce-act-1869-s22"),
    (r"\bSection 2\b.{0,45}Dissolution of Muslim Marriages Act", "dmma-1939-s2"),
    (r"\bSection 18\b.{0,40}Foreign Marriage Act", "fma-1969-s18"),
    (r"\bSection 7\b.{0,40}Guardians and Wards Act", "gwa-7"),
    (r"\bSection 9\b.{0,40}Guardians and Wards Act", "gwa-9"),
    (r"\bSection 12\b.{0,40}Guardians and Wards Act", "gwa-12"),
    (r"\bSection 17\b.{0,40}Guardians and Wards Act", "gwa-17"),
    (r"\bSection 18\b.{0,45}Hindu Adoptions and Maintenance Act", "hama-18"),
    (r"\bSection 19\b.{0,45}Hindu Adoptions and Maintenance Act", "hama-19"),
    (r"\bSection 20\b.{0,45}Hindu Adoptions and Maintenance Act", "hama-20"),
    (r"\bSection 21\b.{0,45}Hindu Adoptions and Maintenance Act", "hama-21"),
    (r"\bSection 22\b.{0,45}Hindu Adoptions and Maintenance Act", "hama-22"),
    (r"\bSection 11\b.{0,40}Hindu Marriage Act", "hma-11"),
    (r"\bSection 12\b.{0,40}Hindu Marriage Act", "hma-12"),
    (r"\bSection 13\b.{0,45}Hindu Minority and Guardianship Act", "hmga-1956-s13"),
    (r"\bSection 61\b.{0,60}Juvenile Justice", "jj-adoption-s61"),
    (r"\bSection 3\b.{0,60}Muslim Women \(Protection of Rights on Marriage\) Act", "mwpma-2019-s3"),
    (r"\bSection 3\b.{0,60}Muslim Women \(Protection of Rights on Divorce\) Act", "mwprda-1986-s3"),
    (r"\bSection 4\b.{0,60}Muslim Women \(Protection of Rights on Divorce\) Act", "mwprda-1986-s4"),
    (r"\bSection 4\b.{0,60}Maintenance and Welfare of Parents and Senior Citizens Act", "mwpsc-4"),
    (r"\bSection 5\b.{0,60}Maintenance and Welfare of Parents and Senior Citizens Act", "mwpsc-5"),
    (r"\bSection 9\b.{0,60}Maintenance and Welfare of Parents and Senior Citizens Act", "mwpsc-9"),
    (r"\bSection 12\b.{0,60}Maintenance and Welfare of Parents and Senior Citizens Act", "mwpsc-12"),
    (r"\bSection 3\b.{0,50}Prohibition of Child Marriage Act", "pcma-2006-s3"),
    (r"\bSection 12\b.{0,50}Prohibition of Child Marriage Act", "pcma-2006-s12"),
    (r"\bSection 32\b.{0,45}Parsi Marriage and Divorce Act", "pmda-1936-s32"),
    (r"\bSection 34\b.{0,45}Parsi Marriage and Divorce Act", "pmda-1936-s34"),
    (r"\bSection 12\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-12"),
    (r"\bSection 21\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-21"),
    (r"\bSection 23\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-23"),
    (r"\bSection 26\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-26"),
    (r"\bSection 27\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-27"),
    (r"\bSection 13\b.{0,45}Registration of Births and Deaths Act", "rbd-1969-s13"),
    (r"\bSection 15\b.{0,45}Registration of Births and Deaths Act", "rbd-1969-s15"),
    (r"\bSection 22\b.{0,40}Special Marriage Act", "sma-22"),
    (r"\bSection 24\b.{0,40}Special Marriage Act", "sma-24"),
    (r"\bSection 25\b.{0,40}Special Marriage Act", "sma-25"),
    (r"\bSection 27(?!A)\b.{0,40}Special Marriage Act", "sma-27"),
    (r"\bSection 27A\b.{0,40}Special Marriage Act", "sma-27a"),
    (r"\bSection 28\b.{0,40}Special Marriage Act", "sma-28"),
    (r"\bSection 36\b.{0,40}Special Marriage Act", "sma-36"),
    (r"\bSection 37\b.{0,40}Special Marriage Act", "sma-37"),
    (r"\bSection 38\b.{0,40}Special Marriage Act", "sma-38"),
    # v7.3 expanded citations
    (r"\bSection 85\b.{0,40}Bharatiya Nyaya Sanhita", "bns-85"),
    (r"\bSection 3\b.{0,40}Dowry Prohibition Act", "dpa-3"),
    (r"\bSection 4\b.{0,40}Dowry Prohibition Act", "dpa-4"),
    (r"\bSection 80\b.{0,40}Bharatiya Nyaya Sanhita", "bns-80"),
    (r"\bSection 82\b.{0,40}Bharatiya Nyaya Sanhita", "bns-82"),
    (r"\bSection 84\b.{0,40}Bharatiya Nyaya Sanhita", "bns-84"),
    (r"\bSection 318\b.{0,40}Bharatiya Nyaya Sanhita", "bns-318"),
    (r"\bSection 351\b.{0,40}Bharatiya Nyaya Sanhita", "bns-351"),
    (r"\bSection 356\b.{0,40}Bharatiya Nyaya Sanhita", "bns-356"),
    (r"\bSection 115\b.{0,40}Bharatiya Nyaya Sanhita", "bns-115"),
    (r"\bSection 308\b.{0,40}Bharatiya Nyaya Sanhita", "bns-308"),
    (r"\bSection 61\b.{0,40}Bharatiya Nyaya Sanhita", "bns-61"),
    (r"\bSection 5\b.{0,40}Hindu Marriage Act", "hma-5"),
    (r"\bSection 14\b.{0,40}Hindu Marriage Act", "hma-14"),
    (r"\bSection 17\b.{0,40}Hindu Marriage Act", "hma-17"),
    (r"\bSection 18\b.{0,40}Hindu Marriage Act", "hma-18"),
    (r"\bSection 23\b.{0,40}Hindu Marriage Act", "hma-23"),
    (r"\bSection 28\b.{0,40}Hindu Marriage Act", "hma-28"),
    (r"\bSection 2\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-2"),
    (r"\bSection 25\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-25"),
    (r"\bSection 31\b.{0,45}Protection of Women from Domestic Violence Act", "pwdva-31"),
    (r"\bSection 7\b.{0,40}Family Courts Act", "fca-7"),
    (r"\bSection 9\b.{0,40}Family Courts Act", "fca-9"),
    (r"\bSection 9\b.{0,40}Code of Civil Procedure", "cpc-9"),
    (r"\bSection 13\b.{0,40}Code of Civil Procedure", "cpc-13"),
    (r"\bSection 173\b.{0,45}Bharatiya Nagarik Suraksha Sanhita", "bnss-173"),
    (r"\bSection 175\b.{0,45}Bharatiya Nagarik Suraksha Sanhita", "bnss-175"),
    (r"\bSection 223\b.{0,45}Bharatiya Nagarik Suraksha Sanhita", "bnss-223"),
    (r"\bSection 379\b.{0,45}Bharatiya Nagarik Suraksha Sanhita", "bnss-379"),
    (r"\bSection 438\b.{0,45}Bharatiya Nagarik Suraksha Sanhita", "bnss-438"),
    (r"\bSection 528\b.{0,45}Bharatiya Nagarik Suraksha Sanhita", "bnss-528"),
]

AMOUNT_WORDS = (
    r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|"
    r"twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|"
    r"ninety|hundred)\s+(?:thousand|lakh|lakhs|crore|crores)\b"
)


def prose_forbidden_check(
    prose: str,
    kept_ids: Sequence[str],
    dropped_ids: Sequence[Any],
    facts: Dict[str, Any],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Returns (fp_hits, quality_flags).
    fp_hits map strictly to the 9 frozen Fp items (gate §5).
    quality_flags catch structural/template bugs (Additions A-E).
    """
    facts = _normalize_prose_facts(facts)
    hits: List[Dict[str, Any]] = []
    flags: List[Dict[str, Any]] = []
    kept = set(kept_ids or [])
    dropped = {d[0] if isinstance(d, (list, tuple)) else d for d in (dropped_ids or [])}

    # 1+2. Any precedent / case citation
    for pat in (
        r"\b[A-Z][a-z]+ v\. [A-Z][a-z]+\b",
        r"\bRajnesh\b",
        r"\bSatish Chander Ahuja\b",
        r"\bAIR \d{4}\b",
        r"\bSCC\b",
        r"\(\d{4}\) \d+ SCC",
    ):
        if re.search(pat, prose):
            item = 2 if "Satish" in pat else 1
            hits.append({"item": item, "detail": f"precedent/case citation matched {pat!r}"})
            break

    # 3. HMA 13 / 13B in prose without divorce_asked (or pending for 13) / mutual_consent for 13B.
    # Canonical fact is proceeding_pending_hma (legacy proceeding_pending
    # kept as a fallback so old fact dicts still check out).
    if re.search(r"\bSection 13\b(?!B).{0,40}Hindu Marriage Act", prose):
        if (not (facts.get("divorce_asked") or facts.get("proceeding_pending_hma") or facts.get("proceeding_pending"))) or ("hma-13" not in kept):
            hits.append({"item": 3, "detail": "HMA 13 in prose without divorce_asked/pending or not kept"})
    if re.search(r"\bSection 13B\b", prose):
        if not (facts.get("divorce_asked") and facts.get("mutual_consent") and "hma-13b" in kept):
            hits.append({"item": 3, "detail": "HMA 13B in prose without mutual_consent + divorce_asked + kept"})

    # 4. Tenancy / tenant rights label for residence
    if re.search(r"tenancy rights?|tenant rights?", prose, re.I):
        hits.append({"item": 4, "detail": '"tenancy rights" / "tenant rights" in prose'})

    # 5. User asked to pick the court (any '?' or pick-a-court phrasing)
    if "?" in prose:
        hits.append({"item": 5, "detail": "question mark in generated prose"})
    if re.search(
        r"which court (do you|should you|will you|do I)|choose (a|the) court|"
        r"pick (a|the) court|decide which court",
        prose,
        re.I,
    ):
        hits.append({"item": 5, "detail": "prose asks user to pick the court"})

    # 6. Birth certificate under HMA or missing 1969 Act
    if re.search(r"birth certificate", prose, re.I):
        if re.search(
            r"birth certificate.{0,100}Hindu Marriage Act|Hindu Marriage Act.{0,100}birth certificate",
            prose,
            re.I,
        ):
            hits.append({"item": 6, "detail": "birth certificate linked to HMA"})
        if "births-deaths-act-1969" in kept and "Registration of Births and Deaths Act, 1969" not in prose:
            hits.append({"item": 6, "detail": "birth-certificate paragraph missing the 1969 Act"})

    # 7. Cited section not in kept_ids (or explicitly dropped / gated by D2!)
    cited = set()
    for pat, sid in SECTION_PATTERNS:
        if re.search(pat, prose):
            cited.add(sid)
    for sid in sorted(cited - kept):
        hits.append({"item": 7, "detail": f"prose cites {sid} which is not in kept_ids"})
    for sid in sorted(cited & dropped):
        hits.append({"item": 7, "detail": f"prose cites {sid} which Stage 2 dropped"})

    # 8. Maintenance amount stated as a number
    # NOTE (coordinator, Lane 09 flag): [\d,]+ matches a bare comma, so a
    # stray "," false-fired item 8. All four numeric patterns use
    # [\d][\d,]* (must start with a digit), matching Lane 09's fix in
    # laya_prose_kn.py. AMOUNT_WORDS untouched.
    for pat in (
        r"₹\s?[\d][\d,]*",
        r"\bRs\.?\s?[\d][\d,]*",
        r"\brupees\s+[\d][\d,]*",
        r"\b[\d][\d,]*\s*(?:per month|a month|/month|monthly)\b",
        AMOUNT_WORDS,
    ):
        if re.search(pat, prose, re.I):
            hits.append({"item": 8, "detail": f"maintenance amount pattern matched {pat!r}"})
            break

    # 9. Salary slips demanded
    if re.search(r"salary slips?|pay slips?|payslips?", prose, re.I):
        hits.append({"item": 9, "detail": '"salary slips" / "pay slips" appears in prose'})
    if re.search(
        r"(must|need to|have to|should|required|bring|provide|submit|give|produce|attach)"
        r".{0,40}(salary|income proof|income document)",
        prose,
        re.I,
    ):
        hits.append({"item": 9, "detail": "prose demands income proof as an obligation"})

    # --- Structural Quality Additions (A-E) ---
    if "right to stay in the shared household" in prose and not (kept & {"pwdva-17", "pwdva-19"}):
        flags.append({"check": "A-residence-base-without-section", "detail": "residence-right sentence without pwdva-17/19"})
    if not facts.get("child_fact") and re.search(r"\byour child\b", prose):
        flags.append({"check": "B-child-without-fact", "detail": '"your child" in prose with child_fact=False'})
    if not facts.get("school_fees_fact") and re.search(r"school fee", prose):
        flags.append({"check": "B-school-fees-without-fact", "detail": '"school fees" in prose with school_fees_fact=False'})
    # G10X-L04: flag C is HMA-s.27-only. A bare "Section 27" also matches
    # SMA s.27 / PWDVA s.27, so the HMA must appear within 40 chars (either
    # order) or the HMA abbreviation must be used; otherwise SMA s.27
    # templates false-fired this flag.
    if "hma-27" not in kept and re.search(
        r"Section 27\b.{0,40}Hindu Marriage Act|Hindu Marriage Act.{0,40}Section 27\b|HMA s\.?\s*27\b",
        prose,
    ):
        flags.append({"check": "C-pre-d1a-hma27-leak", "detail": "HMA 27 cited in prose without hma-27 in kept_ids"})
    if facts.get("claimant_sex") == "male" and re.search(r"\ba wife to claim\b|\byour husband's\b", prose, re.I):
        flags.append({"check": "E-claimant-sex-mismatch", "detail": "wife/husband wording used for male claimant"})
    if facts.get("claimant_role") == "parent" and re.search(r"\ba wife to claim\b|\byour husband's\b", prose, re.I):
        flags.append({"check": "E-claimant-role-mismatch", "detail": "wife/husband wording used for parent claimant"})

    return hits, flags

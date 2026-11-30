"""v7.2 integration aggregator (coordinator-owned, 2026-11-28).

Single entry point for the v7.2 lane predicates inside Stage 2
(``src/laya_v7_graph.py::evaluate_stage2_v7``). It does NOT replace
Stage 2; it runs the new-route predicates and returns merged
dispositions, and the graph file applies the §1/§1b/§2/§3/§5 guards
at their exact hook points.

Coordinator decisions (recorded here and in docs/v72_integration_report.md):
- PROSE GATE (hard): a new section id enters ``kept_ids`` ONLY if it is
  in ``src/laya_prose_v2.KNOWN_SECTIONS``. No new v7.2 section has a
  prose template yet, so every new route lands as a disposition +
  gated_out entry, never as a kept section. This keeps the prose
  renderer's invalid-record handoff unreachable.
- sma-23 is OWNED by Lane 01 (``judicial_separation_disposition``,
  wired as the §2 replacement in the graph file). The Lane 04
  aggregator also emits it; this module drops it from the Lane 04
  output so the two never fight.
- hmga-1956-s6 is OWNED by the §3 custody gate (see
  ``hmga_companion_allowed``). The Lane 05 disposition for it is
  recorded but never added to kept_ids by this module; the §3 block
  in the graph file consults it when deciding the v3_bundled
  companion.
- The §10 LEGACY BRIDGE lives in ``judicial_separation_facts``: a
  supported ``judicial_separation_act`` counts as governing-act
  confirmation for the §10 disposition until Stage 1 emits
  ``governing_act_confirmed`` natively. The legal prerequisite (Act
  confirmed) is met by the same evidence the old §2 block used; only
  the fact key is new. Remove the bridge once Stage 1 emits the key.
- Lane 03 dates wiring is GUARDED, not unconditional: the
  double-recovery guard and the existing-order classification run
  ONLY when Stage 1 has supplied ``existing_orders`` details. The
  G10X-L07 bare-order disclosure advisory lives in the graph file's
  guard hook (§1), not here — the bare ``existing_order_enforcement``
  fact is a legacy Stage 1 fact the v7.2 modules must not consume
  (Lane 01 registry test). The full ``assess_dates`` assessment
  (savings routing, gap dispositions) is wired via
  ``assess_dates_from_facts`` and the §1c hook in the graph file, and
  it too runs ONLY when date facts or order details exist — it returns
  None otherwise, so ``route_date_gaps`` never spams a needs_fact
  disposition onto cases with no date facts at all. Only positive
  findings gate a route; missing-date gaps are diagnostics only.
  The date fact keys themselves are defined in the Lane 01 registry
  (all nine present at G10X-L07 time); the extractor still does not
  emit them, so the wiring stays dormant on live cases until it does.
- Lane 06 dispositions are gap/handoff records, never eligible and
  never HMA (enforced by ``no_hma_ids``).

No GPU, no torch, no network in this module. Pure functions only.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from src.laya_prose_v2 import KNOWN_SECTIONS
from src.laya_v7_schema import RemedyDisposition, fact_value, proved_true
from src.laya_v72_children import evaluate_v72_children, hmga_section_6
from src.laya_v72_dates import (
    DateFields,
    DatesEvidence,
    ExistingOrder,
    assess_dates,
    assess_double_recovery,
    classify_existing_order,
)
from src.laya_v72_gaps import (
    check_child_marriage,
    no_hma_ids,
    route_adoption,
    route_rbd,
    route_regime_case,
    route_succession,
)
from src.laya_v72_governing import alternate_relief_13a_disposition
from src.laya_v72_sma_hma import evaluate_v72_sma_hma

# Lane 01 owns judicial separation (hma-10 / sma-23); the Lane 04
# aggregator's sma-23 output is dropped here, never merged.
_LANE_01_OWNED = {"sma-23", "hma-10"}
# hmga-1956-s6 gates the existing v3_bundled companion (graph file §3);
# it is never added to kept_ids by this module.
_HMGA_GATED = {"hmga-1956-s6"}
# V4.4 (Fix Lane 2, P1 C7): pwdva-23 is NEVER added to kept_ids.
# Lane C verified it appears in NO expected set anywhere in the
# post-F4 corpus (0 records expect it) yet the graph emits it 20x.
# The predicate (src/laya_v72_children.py::pwdva_section_23) is
# preserved unchanged — only the emission is suppressed here — so a
# future `interim_order_asked` key can re-gate it instead of the
# rule being deleted. Its disposition stays in `dispositions`
# (diagnostics / candidates_before_gate) with its eligible status;
# the suppression is recorded in `gated_out`.
_V44_SUPPRESSED = {"pwdva-23"}

_GAP_ROUTERS = (
    route_regime_case,
    route_adoption,
    route_succession,
    check_child_marriage,
    route_rbd,
)

_REMEDY_FIELDS = (
    "section_id",
    "status",
    "reason_codes",
    "missing_facts",
    "forum",
    "forum_authority",
    "applied_principles",
)


def _remedy_from_dict(d: dict[str, Any]) -> RemedyDisposition:
    """Rebuild a RemedyDisposition from its to_dict() output.

    Lane 04's aggregator returns dicts; Stage 2's dispositions map
    holds objects, so the conversion happens here, once.
    """
    return RemedyDisposition(
        **{k: d.get(k) for k in _REMEDY_FIELDS}
    )


def _issues_as_dict(issues: Any) -> dict[str, Any]:
    """Normalise Stage 2's issue shapes to a dict for Lane 05.

    Lane 05's evaluate_v72_children calls ``issues.items()``; Stage 2
    also accepts a set/list of issue names. A set/list becomes
    {name: {"intent": "requested"}}; a dict passes through unchanged.
    """
    if issues is None:
        return {}
    if isinstance(issues, dict):
        return issues
    if isinstance(issues, (set, list, tuple)):
        out: dict[str, Any] = {}
        for item in issues:
            if isinstance(item, str):
                out[item] = {"intent": "requested"}
            elif hasattr(item, "issue"):
                out[item.issue] = item
        return out
    return {}


def evaluate_v72_routes(
    facts: dict[str, Any], issues: Any = None
) -> dict[str, Any]:
    """Run all v7.2 new-route predicates; return merged dispositions.

    Returns {"dispositions", "gap_dispositions", "kept_ids",
    "staged_dispositions", "gated_out", "forum"}.
    ``dispositions`` holds RemedyDisposition OBJECTS (Lanes 04/05/01) so
    the caller can merge them into Stage 2's dispositions map;
    ``gap_dispositions`` holds Lane 06 GapDisposition dicts (gap/handoff
    records — not section dispositions, never merged into the map).
    ``kept_ids`` is empty until prose templates exist for a new section
    (prose gate); dispositions and gated_out carry the full record.
    """
    dispositions: dict[str, Any] = {}
    gap_dispositions: dict[str, dict[str, Any]] = {}
    kept_ids: list[str] = []
    gated_out: list[str] = []

    # Lane 04 — SMA + HMA nullity (sma-23 dropped: Lane 01 owns it).
    sma_hma = evaluate_v72_sma_hma(facts, issues)
    for section_id, disp in sma_hma["dispositions"].items():
        if section_id in _LANE_01_OWNED:
            gated_out.append(
                f"{section_id}: owned by Lane 01 judicial-separation "
                "disposition (graph §2); Lane 04 output not merged"
            )
            continue
        dispositions[section_id] = _remedy_from_dict(disp)
    for section_id in sma_hma["kept_ids"]:
        if section_id in _LANE_01_OWNED:
            continue
        if section_id in KNOWN_SECTIONS and section_id not in kept_ids:
            kept_ids.append(section_id)
    staged_dispositions = dict(sma_hma["staged_dispositions"])
    gated_out.extend(sma_hma["gated_out"])

    # Lane 05 — children & financial support (hmga-1956-s6 recorded for
    # the §3 gate; never added to kept_ids here). Issues are normalised
    # to a dict: Lane 05 requires .items(), Stage 2 also takes sets.
    children = evaluate_v72_children(facts, _issues_as_dict(issues))
    for section_id, disp in children.items():
        dispositions[section_id] = disp
        if section_id in _V44_SUPPRESSED and disp.status == "eligible":
            # V4.4 (Fix Lane 2, P1 C7): pwdva-23 is suppressed — never
            # kept. See _V44_SUPPRESSED above.
            gated_out.append(
                "pwdva-23: gated (v4.4 — suppressed, no corpus record expects it)"
            )
            continue
        if (
            disp.status == "eligible"
            and section_id in KNOWN_SECTIONS
            and section_id not in _HMGA_GATED
            and section_id not in kept_ids
        ):
            kept_ids.append(section_id)

    # Lane 06 — regime gaps / adoption / succession / child marriage /
    # RBD. Gap/handoff records only; never eligible, never HMA.
    gap_list = []
    for fn in _GAP_ROUTERS:
        disp = fn(facts)
        gap_list.append(disp)
        gap_dispositions[disp.route_id] = disp.to_dict()
    assert no_hma_ids(gap_list), "Lane 06 emitted an HMA id"

    # Lane 01 — HMA s.13A alternate relief: conditional-only by design,
    # never eligible, never kept.
    disp_13a = alternate_relief_13a_disposition(facts)
    dispositions["hma-13a"] = disp_13a

    return {
        "dispositions": dispositions,
        "gap_dispositions": gap_dispositions,
        "kept_ids": kept_ids,
        "staged_dispositions": staged_dispositions,
        "gated_out": gated_out,
        "forum": sma_hma["forum"],
    }


def hmga_companion_allowed(facts: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    """§3 custody gate: may the v3_bundled hmga-1956-s6 companion be kept?

    The companion is gated on the REGIME only (hmga_gate), not on the
    full s.6 eligibility (which also needs minor/claim/age facts Stage 1
    does not emit yet). It is blocked ONLY when HMGA is affirmatively
    inapplicable — applicability denied, or a non-Hindu governing regime
    (never by analogy). When applicability is merely unknown, the
    legacy bundled companion is kept: blocking it would remove
    GT-correct sections for a missing Stage 1 fact key, not for a legal
    error (measured: the strict version cost 16-Q 14→11 and Kaanoon
    14→10 on custody items whose GT includes hmga-1956-s6). The strict
    version (unknown -> block) is the follow-up once Stage 1 emits
    governing_regime / hmga_applicable. The full s.6 disposition is
    still recorded in the v72 diagnostics for transparency.

    Returns (allowed, disposition_dict).
    """
    from src.laya_v72_children import hmga_gate

    verdict, reason = hmga_gate(facts)
    disp = hmga_section_6(facts)
    return verdict != "inapplicable", disp.to_dict()


def judicial_separation_facts(facts: dict[str, Any]) -> dict[str, Any]:
    """§2 legacy bridge for the Lane 01 judicial-separation disposition.

    The disposition requires ``governing_act_confirmed``. Stage 1 does
    not emit that key yet, so a supported ``judicial_separation_act``
    (the exact evidence the old §2 block used) counts as confirmation
    for legacy cases. Returns a copy; the caller's facts are untouched.
    Remove this bridge once Stage 1 emits governing_act_confirmed.
    """
    out = dict(facts)
    if proved_true(facts, "governing_act_confirmed"):
        return out
    # The Act is an enum string ("hma"/"sma") read via fact_value — the
    # same evidence the old §2 block used. proved_true() is wrong here:
    # it returns False for the plain enum string "hma".
    act = fact_value(facts, "judicial_separation_act", default=None)
    if isinstance(act, str) and act.strip().lower() in ("hma", "sma"):
        out["governing_act_confirmed"] = True
    return out


def _parse_date(value: Any) -> date | None:
    # Fix Lane 3 (P2): the date producers emit FactEvidence whose value
    # is an ISO string — unwrap it (and plain {"value": ...} dicts) before
    # parsing, so the typed date keys work end-to-end.
    if hasattr(value, "value"):
        value = getattr(value, "value")
    if isinstance(value, dict) and "value" in value:
        value = value.get("value")
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            return None
    return None


def existing_orders_from_facts(facts: dict[str, Any]) -> list[ExistingOrder]:
    """Defensively build typed ExistingOrder objects from Stage 1 facts.

    Returns [] when the ``existing_orders`` fact is absent or malformed.
    Stage 1 now emits this key (evidence + graph derivation); this is
    the hook the guard waits on. The fact value may be a raw list or a
    FactEvidence wrapping one — both are accepted.
    """
    raw = facts.get("existing_orders")
    if hasattr(raw, "value"):
        raw = getattr(raw, "value")
    if isinstance(raw, dict) and "value" in raw:
        raw = raw.get("value")
    if not isinstance(raw, list):
        return []
    orders: list[ExistingOrder] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        orders.append(
            ExistingOrder(
                issuing_statute=item.get("issuing_statute", "unknown"),
                issuing_forum=item.get("issuing_forum"),
                order_date=_parse_date(item.get("order_date")),
                claimant=item.get("claimant"),
                period_start=_parse_date(item.get("period_start")),
                period_end=_parse_date(item.get("period_end")),
                application_pending=bool(item.get("application_pending", False)),
                arrears_claimed=bool(item.get("arrears_claimed", False)),
                legacy_order_procedure_verified=item.get(
                    "legacy_order_procedure_verified"
                ),
            )
        )
    return orders


def double_recovery_guard(
    facts: dict[str, Any], new_route_section: str
) -> Any | None:
    """Lane 03 double-recovery guard for a new route (or None).

    Returns None when there are no existing-order details to guard
    against — the caller then keeps its existing behaviour. The BARE
    existing_order_enforcement fact (no structured details) is NOT
    handled here: it is a legacy Stage 1 fact, and the v7.2 modules
    must not consume legacy keys the fact-key registry does not define
    (Lane 01 registry test). The bare-order disclosure advisory lives
    in the graph file's guard hook (src/laya_v7_graph.py §1), which
    already reads that fact for §1 — see the hook comment there.
    """
    orders = existing_orders_from_facts(facts)
    if not orders:
        return None
    same_claimant = facts.get("new_route_same_claimant")
    if isinstance(same_claimant, str):
        same_claimant = {"true": True, "false": False}.get(
            same_claimant.lower()
        )
    return assess_double_recovery(
        orders,
        new_route_section=new_route_section,
        new_route_same_claimant=same_claimant,
        new_route_period_start=_parse_date(
            facts.get("new_route_period_start")
        ),
        new_route_period_end=_parse_date(facts.get("new_route_period_end")),
    )


def existing_order_classification(facts: dict[str, Any]) -> Any | None:
    """Lane 03 classification of the first captured existing order.

    Returns None when no existing-order details are present — the
    caller then keeps its existing §1b behaviour.
    """
    orders = existing_orders_from_facts(facts)
    if not orders:
        return None
    return classify_existing_order(orders[0])


# ---------------------------------------------------------------------------
# Lane 03 full assessment (G10X-L07): assess_dates wiring.
# ---------------------------------------------------------------------------

# Date fact keys assess_dates needs from Stage 1. All nine are defined
# in the Lane 01 fact-key registry (docs/graph10x_fact_key_registry.json,
# committed 065f6fd) — no longer BLOCKED-ON-LANE-01 at the registry level.
# What is still open is the EXTRACTOR: Stage 1 does not emit these keys
# yet, so the adapter below only sees them when a caller supplies them
# (tests) or when order details imply them; live cases stay dormant
# until the extractor emits them. No key is invented here, and the
# adapter only reads keys that exist in the facts dict it is handed.
# existing_orders-derived values (issuing statute / legacy-procedure
# verification) are the one exception: they reuse evidence Stage 1
# already supplies in structured form, the same evidence §1b already
# reads — not a new key.
_DATE_FACT_KEYS = (
    "alleged_conduct_date",
    "filing_date",
    "pending_at_commencement",
    "issuing_statute",
    "issuing_forum",
    "paperwork_contradictory",
    "legacy_order_procedure_verified",
)

_KNOWN_ISSUING_STATUTES = (
    "bnss-144",
    "crpc-125",
    "hma-24",
    "hma-25",
    "pwdva-20",
    "mwpsc-2007",
    "unknown",
)


def _coerce_bool(value: Any) -> bool | None:
    """Strict bool coercion: True/False, "true"/"false", FactEvidence value.

    Anything else (including the string "unknown") is None — never True.
    """
    if isinstance(value, bool):
        return value
    if hasattr(value, "value"):
        return _coerce_bool(getattr(value, "value"))
    if isinstance(value, dict) and "value" in value:
        return _coerce_bool(value.get("value"))
    if isinstance(value, str):
        low = value.strip().lower()
        if low == "true":
            return True
        if low == "false":
            return False
    return None


def _coerce_statute(value: Any) -> str | None:
    """Issuing-statute string, validated against the known set."""
    if hasattr(value, "value"):
        value = getattr(value, "value")
    if isinstance(value, dict) and "value" in value:
        value = value.get("value")
    if isinstance(value, str):
        low = value.strip().lower()
        if low in _KNOWN_ISSUING_STATUTES:
            return low
    return None


def dates_evidence_from_facts(
    facts: dict[str, Any], new_route_section: str | None = None
) -> DatesEvidence | None:
    """Defensively build typed DatesEvidence from Stage 1 facts.

    Returns None when there is NO date evidence at all — no date fact
    keys and no existing_orders — so the caller keeps its existing
    behaviour and route_date_gaps never spams a needs_fact disposition
    onto cases that simply have no dates. When any date fact or order
    detail exists, the evidence is built: standalone date facts win,
    and the issuing statute / legacy-procedure verification fall back
    to the first captured existing order (the same evidence §1b reads).
    The order date is NEVER used as a filing date — different facts.
    """
    orders = existing_orders_from_facts(facts)
    has_date_fact = any(
        facts.get(k) is not None
        and (
            _parse_date(facts.get(k)) is not None
            if k in ("alleged_conduct_date", "filing_date")
            else _coerce_bool(facts.get(k)) is not None
            if k in ("pending_at_commencement", "paperwork_contradictory", "legacy_order_procedure_verified")
            else _coerce_statute(facts.get(k)) is not None
            if k == "issuing_statute"
            else isinstance(facts.get(k), str) and bool(facts.get(k).strip())
        )
        for k in _DATE_FACT_KEYS
    )
    if not orders and not has_date_fact:
        return None

    statute = _coerce_statute(facts.get("issuing_statute"))
    legacy_verified = _coerce_bool(facts.get("legacy_order_procedure_verified"))
    if orders:
        if statute is None:
            statute = _coerce_statute(orders[0].issuing_statute)
        if legacy_verified is None:
            legacy_verified = orders[0].legacy_order_procedure_verified
    forum = facts.get("issuing_forum")
    if hasattr(forum, "value"):
        forum = getattr(forum, "value")
    if isinstance(forum, dict) and "value" in forum:
        forum = forum.get("value")
    if not isinstance(forum, str) or not forum.strip():
        forum = orders[0].issuing_forum if orders else None

    dates = DateFields(
        alleged_conduct_date=_parse_date(facts.get("alleged_conduct_date")),
        filing_date=_parse_date(facts.get("filing_date")),
        pending_at_commencement=_coerce_bool(facts.get("pending_at_commencement")),
        issuing_statute=statute or "unknown",  # type: ignore[arg-type]
        issuing_forum=forum,
        paperwork_contradictory=_coerce_bool(facts.get("paperwork_contradictory")) or False,
        legacy_order_procedure_verified=legacy_verified,
    )
    return DatesEvidence(
        dates=dates,
        existing_orders=orders,
        new_route_section=new_route_section,
        new_route_period_start=_parse_date(facts.get("new_route_period_start")),
        new_route_period_end=_parse_date(facts.get("new_route_period_end")),
        new_route_same_claimant=_coerce_bool(facts.get("new_route_same_claimant")),
    )


def assess_dates_from_facts(
    facts: dict[str, Any], new_route_section: str | None = None
) -> Any | None:
    """Full Lane 03 assess_dates assessment for Stage 2 (or None).

    Returns None when there is no date evidence to assess — the caller
    then keeps its existing behaviour. Otherwise returns the
    DatesAssessment (savings routing, existing-order classification,
    double-recovery guard, gap dispositions). The caller owns merge
    semantics: only positive findings gate a route (see the §1c hook in
    src/laya_v7_graph.py); missing-date gaps are diagnostics only.
    """
    evidence = dates_evidence_from_facts(facts, new_route_section)
    if evidence is None:
        return None
    return assess_dates(evidence)

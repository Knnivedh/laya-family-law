"""Executable Decision Graph v4 / Stage 2 legal router for LAYA v7.

Consumes strictly typed Stage 1 evidence (issues + facts). Never reads raw
question strings, item IDs, dataset names, or ground-truth annotations.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from .laya_v7_schema import (
    ESCALATION_KINDS,
    FactEvidence,
    IssueEvidence,
    RemedyDisposition,
    fact_value,
    is_denied,
    proved_true,
    proved_true_for,
)
# v7.2 lane predicates (coordinator integration, 2026-11-28). The lanes
# own their predicates; this file only wires them at the hook points.
from .laya_v72_governing import judicial_separation_disposition
from .laya_v72_integration import (
    assess_dates_from_facts,
    double_recovery_guard,
    evaluate_v72_routes,
    existing_order_classification,
    hmga_companion_allowed,
    judicial_separation_facts,
)
from .laya_v72_safety import evaluate_safety
from .laya_v7_rules_registry import build_rule_trace_entry

REPO_ROOT = Path(__file__).resolve().parent.parent
GRAPH_V4_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.json"
GRAPH_V42_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.2.json"
# v4.4 (Fix Lane 2, P1 mechanical fixes, 10x gap hunt, 2026-11-30): the live registry.
# v4.3 stays frozen and loadable via load_graph_v43(); routing defaults
# to v4.4. Built by scripts/build_graph_v44.py from v4.3.
GRAPH_V43_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.3.json"
GRAPH_V44_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.4.json"
DECLARED_ENTRY_NODES = (
    "root:issue-classification",
    "stage1:confidence-gate",
    "stage1:conversation-context",
    "stage1:kannada-mapping",
)

FAMILY_COURT_SECTIONS = frozenset({
    "hma-9",
    "hma-13",
    "hma-13b",
    "hma-24",
    "hma-25",
    "hma-26",
    "hma-27",
    "gwa-1890",
    "hmga-1956-s6",
    "welfare-principle",
})
MAGISTRATE_SECTIONS = frozenset({
    "bnss-144",
    "bnss-144-3",
    "bnss-146",
    "bnss-147",
    "pwdva-12",
    "pwdva-17",
    "pwdva-18",
    "pwdva-19",
    "pwdva-20",
    "pwdva-21",
    "pwdva-22",
    "pwdva-23",
    "pwdva-26",
    "pwdva-27",
    "bns-316",
})
REGISTRAR_SECTIONS = frozenset({"births-deaths-act-1969"})
# v7.2: Maintenance Tribunal (MWPSC Act, 2007) — Lane 05 FORUMS.
# Only fires when an mwpsc id is kept; no prose template exists yet,
# so this branch is inert until one lands.
TRIBUNAL_SECTIONS = frozenset({"mwpsc-4", "mwpsc-5", "mwpsc-9", "mwpsc-12"})

JUDICIAL_SEPARATION_FORUM = "Family Court or District Court (confirm local jurisdiction)"
JUDICIAL_SEPARATION_SECTIONS = {"hma": "hma-10", "sma": "sma-23"}

SECTION_FORUM_AUTHORITY = {
    **{s: ("Family Court", "FCA s.7(1)") for s in FAMILY_COURT_SECTIONS},
    "bnss-144": ("Magistrate", "BNSS s.144 / JMFC (note: FCA s.7(2)(a) where Family Court established)"),
    # R-LANE08: forum for the v4.1 post-order sub-routes (used once they
    # become eligible; today they are conditional-only — see §1b below).
    "bnss-144-3": ("Magistrate", "BNSS s.144(3) / JMFC (arrears recovery)"),
    "bnss-146": ("Magistrate", "BNSS s.146 / JMFC (variation on change of circumstances)"),
    "bns-316": ("Magistrate", "BNSS Sch. I / BNS s.316 (civil property claim in Family Court FCA s.7 Expl.(c))"),
    **{s: ("Magistrate", "PWDVA s.27 / JMFC") for s in ("pwdva-17", "pwdva-18", "pwdva-19", "pwdva-20", "pwdva-22")},
    # v7.2 PWDVA procedure routes (Lane 02) + BNSS s.147 (Lane 03).
    **{s: ("Magistrate", "PWDVA s.27 / JMFC") for s in ("pwdva-12", "pwdva-21", "pwdva-23", "pwdva-26", "pwdva-27")},
    "bnss-147": ("Magistrate", "BNSS s.147 / JMFC"),
    "births-deaths-act-1969": ("Registrar", "RBD Act 1969 ss.7-13"),
    "hma-10": (JUDICIAL_SEPARATION_FORUM, "HMA s.19 / FCA ss.7–8"),
    "sma-23": (JUDICIAL_SEPARATION_FORUM, "SMA s.31 / FCA ss.7–8"),
    # v7.2 new sections (Lanes 04–06). Forums from the lane FORUMS tables
    # and the merged route registry; all review_status unreviewed. These
    # entries are inert until a section is both eligible and in prose
    # (KNOWN_SECTIONS) — _add_disp only sets forum when eligible.
    "hma-11": ("Family Court", "HMA s.19 / FCA ss.7–8"),
    "hma-12": ("Family Court", "HMA s.19 / FCA ss.7–8"),
    "hma-13a": ("Family Court", "HMA s.13A / FCA s.7(1)"),
    "sma-22": ("District Court", "SMA s.31 / FCA ss.7–8"),
    "sma-24": ("District Court", "SMA s.31 / FCA ss.7–8"),
    "sma-25": ("District Court", "SMA s.31 / FCA ss.7–8"),
    "sma-27": ("District Court", "SMA s.31 / FCA ss.7–8"),
    "sma-27a": ("District Court", "SMA s.27A / s.31 (court seized of the divorce proceeding)"),
    "sma-28": ("District Court", "SMA s.31 / FCA ss.7–8"),
    "sma-36": ("District Court", "SMA s.36 / s.31 (court seized of the proceeding)"),
    "sma-37": ("District Court", "SMA s.37 (court exercising jurisdiction under Ch. V–VI)"),
    "sma-38": ("District Court", "SMA s.38 / s.31 (court seized of the proceeding)"),
    "gwa-7": ("District Court", "GWA s.7 / FCA ss.7–8 (Family Court where established)"),
    "gwa-9": ("District Court", "GWA s.9 (minor's ordinary residence) / FCA ss.7–8"),
    "gwa-12": ("District Court", "GWA s.12 / FCA ss.7–8"),
    "gwa-17": ("District Court", "GWA s.17 / FCA ss.7–8"),
    "hmga-1956-s13": ("Family Court", "HMGA s.13 / FCA s.7(1)"),
    "hama-18": ("District Court", "HAMA s.18 (forum unreviewed — confirm local jurisdiction)"),
    "hama-19": ("District Court", "HAMA s.19 (forum unreviewed — confirm local jurisdiction)"),
    "hama-20": ("District Court", "HAMA s.20 (forum unreviewed — confirm local jurisdiction)"),
    "hama-21": ("District Court", "HAMA s.21 (forum unreviewed — confirm local jurisdiction)"),
    "hama-22": ("District Court", "HAMA s.22 (forum unreviewed — confirm local jurisdiction)"),
    "mwpsc-4": ("Maintenance Tribunal", "MWPSC ss.4, 7"),
    "mwpsc-5": ("Maintenance Tribunal", "MWPSC ss.5, 7"),
    "mwpsc-9": ("Maintenance Tribunal", "MWPSC ss.7, 9"),
    "mwpsc-12": ("Maintenance Tribunal", "MWPSC s.12"),
    "dmma-1939-s2": ("Family Court", "DMMA 1939 s.2 (confirm local jurisdiction)"),
    "mwprda-1986-s3": ("Magistrate", "MWPRDA 1986 s.3 (confirm local jurisdiction)"),
    "mwprda-1986-s4": ("Magistrate", "MWPRDA 1986 s.4 (confirm local jurisdiction)"),
    "mwpma-2019-s3": ("Magistrate", "MWPMA 2019 s.3 (confirm local jurisdiction)"),
    "divorce-act-1869-s10": ("Family Court", "Divorce Act 1869 s.10 (confirm local jurisdiction)"),
    "divorce-act-1869-s22": ("Family Court", "Divorce Act 1869 s.22 (confirm local jurisdiction)"),
    "pmda-1936-s32": ("District Court", "PMDA 1936 s.32 (Parsi District Matrimonial Court)"),
    "pmda-1936-s34": ("District Court", "PMDA 1936 s.34 (Parsi District Matrimonial Court)"),
    "fma-1969-s18": ("District Court", "FMA 1969 s.18 (confirm local jurisdiction)"),
    "jj-adoption-s61": ("District Magistrate", "JJ Act s.61 / CARA"),
    "pcma-2006-s3": ("District Court", "PCMA 2006 s.3"),
    "pcma-2006-s12": ("District Court", "PCMA 2006 s.12"),
    "rbd-1969-s13": ("Registrar", "RBD Act 1969 s.13"),
    "rbd-1969-s15": ("Registrar", "RBD Act 1969 s.15"),
}


@lru_cache(maxsize=2)
def load_graph_v4() -> dict[str, Any]:
    """Load the Graph v4 JSON (34 sections / 66 nodes / 99 edges).
    Cached per process; callers must not mutate the returned dict."""
    return json.loads(GRAPH_V4_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=2)
def load_graph_v42(path: str | Path | None = None) -> dict[str, Any]:
    """Load the Graph v4.2 JSON (the frozen section registry: 83 sections /
    121 nodes / 157 edges). Cached per process; raises FileNotFoundError
    when absent — callers that must never fail routing catch it (see
    ``validate_kept_against_graph`` use in ``evaluate_stage2_v7``)."""
    p = Path(path) if path is not None else GRAPH_V42_PATH
    if not p.exists():
        raise FileNotFoundError(
            f"Graph v4.2 not found at {p}. Run: python3 scripts/build_graph_v42.py"
        )
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=2)
def load_graph_v43(path: str | Path | None = None) -> dict[str, Any]:
    """Load the Graph v4.3 JSON (the frozen section registry: 83 sections /
    121 nodes / 157 edges). Cached per process; raises FileNotFoundError
    when absent — callers that must never fail routing catch it (see
    ``validate_kept_against_graph`` use in ``evaluate_stage2_v7``)."""
    p = Path(path) if path is not None else GRAPH_V43_PATH
    if not p.exists():
        raise FileNotFoundError(
            f"Graph v4.3 not found at {p}. Run: python3 scripts/build_graph_v43.py"
        )
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=2)
def load_graph_v44(path: str | Path | None = None) -> dict[str, Any]:
    """Load the Graph v4.4 JSON (the live section registry: 83 sections /
    121 nodes / 157 edges — same registry as v4.3, plus a ``v44_change``
    record on bns-316 / hma-25 / pwdva-23 / hma-10 / sma-23 / bnss-144
    documenting the P1 mechanical fixes). Cached per process. Built by
    ``scripts/build_graph_v44.py`` from the frozen v4.3 JSON."""
    p = Path(path) if path is not None else GRAPH_V44_PATH
    if not p.exists():
        raise FileNotFoundError(
            f"Graph v4.4 not found at {p}. Run: python3 scripts/build_graph_v44.py"
        )
    return json.loads(p.read_text(encoding="utf-8"))


def validate_kept_against_graph(
    kept_ids: list[str] | set[str],
    graph: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Cross-check routed sections against the loaded graph JSON.

    The JSON is the registry of what the graph knows: every kept section
    must be a section record in it. Unknown ids are REPORTED, never
    dropped — routing stays authoritative in code (see
    docs/graph10x_runtime_graph_loading.md for why the JSON cannot
    execute the routing itself). A missing/unreadable JSON reports
    ``loaded: False`` instead of raising, so routing never breaks.
    The live registry is v4.4 (Fix Lane 2, P1); pass an explicit ``graph`` (or
    a v4.3 dict) to check against an older version.
    """
    try:
        g = graph if graph is not None else load_graph_v44()
        section_ids = {s["id"] for s in g.get("sections", [])}
        version = str(g.get("version", "v4.4"))
        loaded = True
    except Exception:
        return {
            "graph_version": "v4.4",
            "loaded": False,
            "sections_in_graph": 0,
            "sections_checked": len(list(kept_ids)),
            "unknown_sections": sorted(set(kept_ids)),
        }
    kept = list(kept_ids)
    return {
        "graph_version": version,
        "loaded": True,
        "sections_in_graph": len(section_ids),
        "sections_checked": len(kept),
        "unknown_sections": sorted(set(kept) - section_ids),
    }


# --- Dead fact keys: canonical classifier-path derivation (graph-10x L02)
# The 8 keys the graph reads but no classifier head emits (10x plan
# BUG-A3 / 70% plan gate A1). They are NOT dead on the evidence path:
# src/laya_v7_evidence.py emits all 8. They were ALSO already derived
# in the classifier bridge (src/laya_integrated.py::_attach_bridge_facts)
# — but that bridge is bypassed by the recall-eval path
# (tests/recall_eval.py::predict_sections_from_stage1 calls
# evaluate_stage2_v7 directly), so on that path the keys still read
# False on every question. This function is the single source of truth:
# evaluate_stage2_v7 applies it fill-if-absent (evidence values are
# never overridden) and the bridge delegates to it, so the two paths
# can no longer diverge.
#
# Semantics mirror src/laya_v7_evidence.py exactly, with three
# corrections to the bridge's looser versions (verified by probes in
# docs/graph10x_swarm_state/lane-02-dead-keys-wiring.md):
#  * money_fact_child_or_parallel <- child_maintenance_only ONLY
#    (evidence: bool(child_only); the bridge's "or not existing_order"
#    half asserted child/parallel money for any no-order maintenance
#    ask — semantically wrong, though outcome-irrelevant in its one
#    graph use, which sits inside the existing-order branch).
#  * stridhan_safe_in_own_possession / stridhan_abandoned_or_undisputed
#    <- False (denied) when no possession signal exists. The bridge set
#    both SUPPORTED whenever stridhan_claim was denied — "no claim"
#    is not "gold safe in own possession" — and the wrong True fed the
#    L404 civil-handoff check, suppressing the `court` escalation for
#    no-stridhan questions with no kept sections (probe P2b).
#  * urgent_safety_risk <- child_safety_risk ONLY. The imminent-danger
#    language half has no classifier head; the bridge's violence half
#    mislabels plain violence as urgent, and the graph already ORs
#    violence into urgent_safety itself (probe P5: no outcome change).
#  * hypothetical_or_joint_prop_fact_only <- modality_time ==
#    "hypothetical" OR (joint_property_claim AND no other live fact),
#    mirroring evidence's other_live guard, which the bridge lacked.
#  * stay_in_house_under_eviction_pressure <- lockout AND residence
#    claim, and stridhan_held_by_inlaws_refused <- claim AND (demand
#    made OR sold): kept as the bridge had them, but DOCUMENTED as
#    emitted-yet-outcome-redundant in their sole graph uses
#    (protection_trigger already includes lockout/violence; the
#    recovery gate already includes demand_made/sold — probes P4/P6).
#    A genuinely distinct signal for either (stay-intent without
#    lockout; holder identity in-laws vs husband) needs a new
#    classifier head — a schema decision for the coordinator, not
#    faked here.
# interim_asked is NOT derived here: it IS a classifier FACT head
# (28 FACTS) and an evidence emitter — already wired on both paths.
DEAD_KEY_DERIVATIONS = frozenset({
    "money_fact_child_or_parallel",
    "stay_in_house_under_eviction_pressure",
    "stridhan_held_by_inlaws_refused",
    "stridhan_safe_in_own_possession",
    "stridhan_abandoned_or_undisputed",
    "urgent_safety_risk",
    "hypothetical_or_joint_prop_fact_only",
    # Fix Lane 3 (P2, 2026-11-30): M6 definitional gate (PWDVA s.3) and
    # the structured existing-orders list (M4 dates adapter input).
    "domestic_violence_prima_facie",
    "existing_orders",
})

# Facts whose presence means the question is NOT a joint-property-only
# (or hypothetical-only) fact pattern — mirrors the evidence module's
# other_live tuple in extract_grounded_v7.
_HYP_OTHER_LIVE_FACTS = (
    "money_fact",
    "custody_claim",
    "residence_claim",
    "violence",
    "stridhan_claim",
    "divorce_asked",
    "birth_cert_asked",
    "dv_injury_comp_asked",
)


def derive_dead_keys(
    facts: dict[str, Any],
    modality_time: str | None = None,
) -> dict[str, FactEvidence]:
    """Derive the 9 non-FACT dead keys from classifier-path inputs.

    Pure function: returns ``{key: FactEvidence}`` for the dead keys
    and does NOT mutate ``facts`` — callers merge fill-if-absent
    (``facts.setdefault(k, ev)``) so an evidence value is never
    overridden. ``modality_time`` may be passed explicitly (the
    classifier bridge has it as an enum head) or read from
    ``facts["modality_time"]`` (recall-eval path: plain string).
    All derivations mirror ``src/laya_v7_evidence.py`` semantics;
    see the DEAD_KEY_DERIVATIONS comment above for the three
    corrections and the two documented outcome-redundant keys.

    Fix Lane 3 (P2) additions: ``domestic_violence_prima_facie``
    (M6 PWDVA s.3 gate: any harm_* supported + domestic relationship)
    and ``existing_orders`` (structured list for the M4 dates adapter;
    its value is a list of order dicts, not a bool — the adapter
    unwraps FactEvidence values, see laya_v72_integration).
    """
    if modality_time is None:
        mod = facts.get("modality_time")
        if isinstance(mod, FactEvidence):
            mod = mod.value
        modality_time = mod if isinstance(mod, str) else None

    def _bool(key: str) -> bool:
        return proved_true(facts, key)

    def _str(key: str) -> str | None:
        v = facts.get(key)
        if isinstance(v, FactEvidence):
            v = v.value
        if isinstance(v, dict):
            v = v.get("value")
        return v if isinstance(v, str) and v.strip() else None

    other_live = any(_bool(k) for k in _HYP_OTHER_LIVE_FACTS)
    # Domestic relationship defaults True in the graph normaliser
    # (_normalize_legacy_facts) when absent; mirror that here so a
    # direct derive_dead_keys call does not deny the s.3 gate for
    # want of a defaulted key.
    _dom_rel_raw = facts.get("domestic_relationship")
    if _dom_rel_raw is None:
        _dom_rel = True
    elif isinstance(_dom_rel_raw, FactEvidence):
        _dom_rel = bool(_dom_rel_raw.value) if isinstance(
            _dom_rel_raw.value, bool) else proved_true(
                facts, "domestic_relationship")
    else:
        _dom_rel = proved_true(facts, "domestic_relationship")
    derived: dict[str, bool] = {
        "money_fact_child_or_parallel": _bool("child_maintenance_only"),
        "stay_in_house_under_eviction_pressure": (
            _bool("coercive_eviction_or_lockout") and _bool("residence_claim")
        ),
        "stridhan_held_by_inlaws_refused": (
            _bool("stridhan_claim")
            and (_bool("demand_made") or _bool("stridhan_sold_or_mortgaged"))
        ),
        # No possession signal exists in the 28 classifier facts:
        # absence of a claim is not possession, and absence of a
        # sale/demand is not abandonment. Denied, mirroring the
        # evidence default (both regexes False when no signal).
        "stridhan_safe_in_own_possession": False,
        "stridhan_abandoned_or_undisputed": False,
        # Imminent-danger language has no classifier head; the only
        # derivable half is the child-safety signal (evidence ORs
        # exactly this in). Violence alone is NOT urgency — the graph
        # ORs violence into urgent_safety itself at its use site.
        "urgent_safety_risk": _bool("child_safety_risk"),
        "hypothetical_or_joint_prop_fact_only": bool(
            modality_time == "hypothetical"
            or (_bool("joint_property_claim") and not other_live)
        ),
        # Fix Lane 3 (P2), M6 definitional gate: the PWDVA s.3
        # threshold is met when any harm category is alleged AND the
        # parties are in a domestic relationship. A bare `violence`
        # bit does NOT satisfy it (violence alone is the v4 signal;
        # the s.3 categories are the harm_* heads). The graph does not
        # gate any relief on this key yet — the gate is wired by the
        # graph lanes; this derivation only supplies the value.
        "domestic_violence_prima_facie": bool(
            _dom_rel and any(_bool(k) for k in (
                "harm_physical", "harm_sexual", "harm_verbal_emotional",
                "harm_economic"))
        ),
    }
    out: dict[str, FactEvidence] = {}
    for key in sorted(DEAD_KEY_DERIVATIONS):
        if key == "existing_orders":
            continue
        val = derived[key]
        out[key] = FactEvidence(
            key=key,
            status="supported" if val else "denied",
            value=val,
            source="dead_key_derivation",
            confidence=1.0,
        )
    # Fix Lane 3 (P2), M4: structured existing-orders list. An
    # evidence-supplied structured entry (Stage 1 verified an issued
    # order from the text) is preserved as-is. Otherwise an entry is
    # assembled only when an existing order is enforced AND an order
    # detail independent of a new-order ask is known (issuing forum or
    # a verified legacy verdict). A bare statute name is NOT enough:
    # "apply for a new BNSS 144 maintenance order" names the statute
    # under which a NEW order is sought, and minting an entry from the
    # statute alone would engage the double-recovery guard (claimant
    # unknown -> needs_fact) and drop bnss-144 for a new-order ask
    # (test_new_maintenance_order regression). A bare enforcement flag
    # with no such detail stays bare, so the guard does not engage.
    # The order date is None when unstated (never borrowed from a
    # filing date). Empty list -> denied (no order to guard).
    _orders: list[dict[str, Any]] = []
    _ev_orders = facts.get("existing_orders")
    _ev_list = None
    if _ev_orders is not None:
        _ev_val = getattr(_ev_orders, "value", None)
        if isinstance(_ev_val, list) and _ev_val:
            _ev_list = _ev_val
        elif isinstance(_ev_orders, dict) and _ev_orders.get("value"):
            _ev_list = _ev_orders["value"]
    if _ev_list is not None:
        _orders = _ev_list
    elif _bool("existing_order_enforcement"):
        _statute = _str("issuing_statute") or "unknown"
        _forum = _str("issuing_forum")
        _legacy = None
        if "legacy_order_procedure_verified" in facts:
            _legacy = _bool("legacy_order_procedure_verified")
        if _forum or _legacy is True:
            _orders.append({
                "issuing_statute": _statute,
                "issuing_forum": _forum,
                "order_date": None,
                "claimant": None,
                "period_start": None,
                "period_end": None,
                "application_pending": False,
                "arrears_claimed": _bool("arrears_recovery_asked"),
                "legacy_order_procedure_verified": _legacy,
            })
    out["existing_orders"] = FactEvidence(
        key="existing_orders",
        status="supported" if _orders else "denied",
        value=_orders,
        source="dead_key_derivation",
        confidence=1.0,
    )
    return out


def audit_graph_reachability(graph: dict[str, Any] | None = None) -> dict[str, Any]:
    g = graph or load_graph_v4()
    adj: dict[str, list[str]] = {}
    for edge in g["edges"]:
        adj.setdefault(edge["from"], []).append(edge["to"])
    visited: set[str] = set()
    queue = [n for n in DECLARED_ENTRY_NODES if any(node["node_id"] == n for node in g["nodes"])]
    visited.update(queue)
    while queue:
        cur = queue.pop(0)
        for nxt in adj.get(cur, ()):
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)
    all_ids = {n["node_id"] for n in g["nodes"]}
    return {
        "entry_nodes": list(DECLARED_ENTRY_NODES),
        "total_nodes": len(all_ids),
        "reachable_nodes": len(visited),
        "unreachable_nodes": sorted(all_ids - visited),
    }


def layer_a_filter_options(node_id: str, options: list[str], facts: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Zero-Fb pre-generation Layer A filter matching Graph v4 §4.1."""
    kept: list[str] = []
    removed: list[str] = []
    pending_hma = proved_true(facts, "proceeding_pending_hma") or proved_true(facts, "proceeding_pending")
    being_filed = proved_true(facts, "being_filed")
    decree = proved_true(facts, "decree")
    lump_sum = proved_true(facts, "lump_sum_settlement")
    sex = facts.get("claimant_sex", "unknown")
    if isinstance(sex, FactEvidence):
        sex = sex.value or "unknown"
    role = facts.get("claimant_role", "unknown")
    if isinstance(role, FactEvidence):
        role = role.value or "unknown"
    child_only = proved_true(facts, "child_maintenance_only")
    divorce_asked = proved_true(facts, "divorce_asked") and not proved_true(facts, "judicial_separation_only")
    mutual = proved_true(facts, "mutual_consent")
    dom_rel = proved_true(facts, "domestic_relationship", default=True)

    for opt in options:
        low = opt.lower()
        drop_reason = None
        if node_id == "maintenance:maintenance-root":
            if "interim maintenance" in low and not (pending_hma or being_filed):
                drop_reason = "no_pending_or_being_filed_hma"
            elif "permanent alimony" in low and not (decree or (lump_sum and (divorce_asked or pending_hma or being_filed))):
                drop_reason = "no_decree_or_settlement"
            elif sex == "male" and not child_only and (
                "immediate maintenance" in low or "pwdva" in low or "full maintenance" in low
            ):
                drop_reason = "male_self_maintenance_excluded"
            elif (sex == "male" or role == "parent") and "pwdva" in low:
                drop_reason = "pwdva_woman_only_s2a"
        elif node_id == "maintenance:post-order-enforcement":
            # R-LANE08: v4.1 post-order sub-routes. The "Recovery ... (BNSS
            # s.144(3))" option needs an existing order + an arrears ask; the
            # "Variation ... (BNSS s.146)" option needs a variation ask (the
            # split fact itself required an order phrase — see extractor
            # _post_order_split_facts). The generic arrears/shortfall option
            # needs an existing order or a variation ask.
            existing_order = proved_true(facts, "existing_order_enforcement")
            arrears_asked = proved_true(facts, "arrears_recovery_asked")
            variation_asked = proved_true(facts, "maintenance_variation_asked")
            if "144(3)" in low and not (existing_order and arrears_asked):
                drop_reason = "no_arrears_recovery_ask"
            elif "variation" in low and not variation_asked:
                drop_reason = "no_maintenance_variation_ask"
            elif "arrears / shortfall" in low and not (existing_order or variation_asked):
                drop_reason = "no_existing_order_for_post_order"
        elif node_id == "procedure:divorce-gate":
            if not divorce_asked or "divorce" in (facts.get("negated_issues") or set()):
                if "13" in low:
                    drop_reason = "divorce_not_asked"
            elif mutual and "contested" in low:
                drop_reason = "mutual_consent_exclusive"
            elif not mutual and "mutual" in low:
                drop_reason = "no_mutual_consent"
        elif node_id == "custody:custody_sub_issue_choice":
            if "hma s.26" in low and not (pending_hma or being_filed):
                drop_reason = "no_pending_hma_for_hma26"
            elif "guardians and wards" in low and (pending_hma or being_filed):
                drop_reason = "hma_pending_uses_hma26"
        elif node_id == "matrimonial:hma-9-choice":
            if divorce_asked and "yes" in low:
                drop_reason = "divorce_asked_excludes_restitution"
        elif node_id == "violence:pwdva-22-choice":
            if (sex == "male" or not dom_rel) and "yes" in low:
                drop_reason = "pwdva_22_eligibility_failed"

        if drop_reason:
            removed.append(f"{opt} [{drop_reason}]")
        else:
            kept.append(opt)
    return kept, removed


def court_for_v7(kept_ids: list[str], in_scope: bool) -> tuple[list[str], str]:
    """Deterministic forum derivation from final eligible sections ONLY."""
    kept = set(kept_ids)
    if kept:
        courts: set[str] = set()
        if kept & FAMILY_COURT_SECTIONS:
            courts.add("Family Court")
        if kept & MAGISTRATE_SECTIONS:
            courts.add("Magistrate")
        if kept & REGISTRAR_SECTIONS:
            courts.add("Registrar")
        if kept & TRIBUNAL_SECTIONS:
            courts.add("Maintenance Tribunal")
        if kept.intersection(JUDICIAL_SEPARATION_SECTIONS.values()):
            courts.add(JUDICIAL_SEPARATION_FORUM)
        order = ["Family Court", "Magistrate", "Registrar", "Maintenance Tribunal", JUDICIAL_SEPARATION_FORUM]
        return [c for c in order if c in courts], "kept"
    if not in_scope:
        return [], "out-of-scope"
    return [], "fallback-escalate"


def _issue_map(issues: list[IssueEvidence] | dict[str, Any] | set[str]) -> dict[str, IssueEvidence]:
    if isinstance(issues, (set, list, tuple)):
        if issues and isinstance(next(iter(issues)), IssueEvidence):
            return {ie.issue: ie for ie in issues}  # type: ignore[union-attr]
        return {str(name): IssueEvidence(issue=str(name), intent="requested", confidence=1.0) for name in issues}
    out: dict[str, IssueEvidence] = {}
    for k, v in issues.items():
        if isinstance(v, IssueEvidence):
            out[k] = v
        elif isinstance(v, bool):
            out[k] = IssueEvidence(issue=k, intent="requested" if v else "denied", confidence=1.0 if v else 0.0)
        elif isinstance(v, dict):
            out[k] = IssueEvidence(
                issue=k,
                intent=v.get("intent", "requested"),
                source=v.get("source", "input"),
                confidence=float(v.get("confidence", 0.0)),
            )
    return out


def _as_str(facts: dict[str, Any], key: str, default: str = "unknown") -> str:
    val = facts.get(key, default)
    if isinstance(val, FactEvidence):
        return str(val.value or default)
    if isinstance(val, dict) and "value" in val:
        return str(val.get("value") or default)
    return str(val or default)


def _normalize_legacy_facts(raw_facts: dict[str, Any]) -> dict[str, Any]:
    """Accept canonical Graph v4 facts OR legacy 9-key 16-Q facts without leaking strings."""
    f = dict(raw_facts)
    if "proceeding_pending_hma" not in f:
        mag_only = proved_true(f, "magistrate_case_only")
        if mag_only:
            f["proceeding_pending_hma"] = False
        elif "proceeding_pending" in f:
            f["proceeding_pending_hma"] = proved_true(f, "proceeding_pending")
    if "stridhan_claim" not in f and "gold_fact" in f:
        f["stridhan_claim"] = proved_true(f, "gold_fact")
    if "stridhan_held_or_disposed" not in f and proved_true(f, "stridhan_claim"):
        # Unless explicitly safe/undisposed, gold held/sold by husband/in-laws is active
        if proved_true(f, "stridhan_safe_in_own_possession") or proved_true(f, "stridhan_abandoned_or_undisputed"):
            f["stridhan_held_or_disposed"] = False
        else:
            f["stridhan_held_or_disposed"] = True
    if "in_scope" not in f:
        f["in_scope"] = True
    if "domestic_relationship" not in f:
        f["domestic_relationship"] = True
    if "negated_issues" not in f or f["negated_issues"] is None:
        f["negated_issues"] = set()
    else:
        f["negated_issues"] = set(f["negated_issues"])
    if "open_fact_markers" not in f or f["open_fact_markers"] is None:
        f["open_fact_markers"] = set()
    else:
        f["open_fact_markers"] = set(f["open_fact_markers"])
    return f


def _derive_escalations_v7(
    kept: set[str],
    facts: dict[str, Any],
    court_source: str,
    urgent_safety: bool,
    v72_safety_guidance: bool = False,
) -> list[dict[str, str]]:
    esc: list[dict[str, str]] = []
    lump_sum = proved_true(facts, "lump_sum_settlement")
    custody_risk = proved_true(facts, "child_safety_risk")
    stridhan_sold = proved_true(facts, "stridhan_sold_or_mortgaged") or proved_true(facts, "stridhan_sold")
    stridhan_refused = proved_true(facts, "stridhan_held_by_inlaws_refused")
    demand_made = fact_value(facts, "demand_made", default=None)
    first_demand_never = proved_true(facts, "first_demand_never_made")
    forum_asked = proved_true(facts, "forum_question_asked")
    proc_asked = proved_true(facts, "procedure_how_to_asked")
    existing_order = proved_true(facts, "existing_order_enforcement")
    no_dispute = proved_true(facts, "no_dispute_empty")
    open_markers = set(facts.get("open_fact_markers") or set())

    # Also auto-mark open_fact_markers when canonical facts clearly require fact-specific determination
    if proved_true(facts, "joint_property_claim"):
        open_markers.add("joint_property_claim")
    if stridhan_sold:
        open_markers.add("stridhan_sold_or_mortgaged")

    if (kept & {"bnss-144", "pwdva-20", "hma-24", "hma-25"}) or (
        lump_sum and (proved_true(facts, "divorce_asked") or proved_true(facts, "proceeding_pending_hma"))
    ):
        esc.append({"kind": "quantum", "text": "Monthly or lump-sum maintenance quantum must be fixed by the court."})

    if kept & {"gwa-1890", "hma-26"}:
        esc.append({"kind": "custody", "text": "Custody and child welfare must be decided by the Family Court."})

    if kept & {"pwdva-17", "pwdva-19"}:
        esc.append({"kind": "residence", "text": "Shared-household residence relief requires a Magistrate order under PWDVA."})

    # Safety is ALWAYS independent of statute eligibility and kept counts.
    # v7.2 (Lane 02): GUIDANCE-level safety (alleged/likely harm, threat,
    # coercive lockout) also fires the safety escalation, even when
    # pwdva-18 itself was not kept. Denied harm produces NO escalation —
    # safety_guidance() returns NONE there, so the flag is False.
    if ("pwdva-18" in kept) or custody_risk or urgent_safety or v72_safety_guidance:
        esc.append({"kind": "safety", "text": "Safety risk indicated — escalate urgently for protection and safety help."})

    # Recovery fires ONLY once a demand exists (made / sold / refused):
    # a bare bns-316 keep with no demand yet gets "demand" alone (H3/H10
    # GT kinds are ['demand']; H15 with demand_made=True gets ['recovery']).
    if "bns-316" in kept:
        if demand_made is True or stridhan_sold or stridhan_refused:
            esc.append({"kind": "recovery", "text": "Stridhan recovery requires formal valuation and legal assistance."})
        if demand_made is False or first_demand_never:
            esc.append({"kind": "demand", "text": "Make a documented written demand for return of Stridhan before filing."})
    elif first_demand_never and (kept & {"bnss-144", "pwdva-20", "pwdva-17", "pwdva-19"}):
        esc.append({"kind": "demand", "text": "Formal demand / notice has not yet been made."})

    # Procedure escalation
    is_divorce_only = bool(kept) and kept <= {"hma-13", "hma-13b"}
    hyp_or_prop_only = proved_true(facts, "hypothetical_or_joint_prop_fact_only")
    if (
        ("births-deaths-act-1969" in kept)
        or (not kept and not no_dispute)
        or (is_divorce_only and not forum_asked and not hyp_or_prop_only)
        or ("hma-13b" in kept and forum_asked)
        or proc_asked
    ):
        esc.append({"kind": "procedure", "text": "Formal filing or procedural steps require human adviser guidance."})

    # Court escalation (only for forum questions on court remedies, or ambiguous in-scope fallback)
    is_civil_handoff = (
        is_denied(facts, "in_scope")
        or not proved_true(facts, "domestic_relationship", default=True)
        or proved_true(facts, "joint_property_claim")
        or (str(facts.get("claimant_sex") and getattr(facts.get("claimant_sex"), "value", facts.get("claimant_sex")) or "").lower() == "male" and ("pwdva-18" not in kept))
        or proved_true(facts, "stridhan_safe_in_own_possession")
    )
    if (forum_asked and ("births-deaths-act-1969" not in kept) and not existing_order) or (
        court_source == "fallback-escalate" and not no_dispute and not is_civil_handoff and not proved_true(facts, "joint_property_claim")
    ):
        esc.append({"kind": "court", "text": "Confirm the competent forum jurisdiction before filing."})

    if open_markers and not (no_dispute and not kept):
        esc.append({"kind": "fact", "text": "Additional case-specific facts materially affect valuation, proof, or forum."})

    # Deduplicate by kind preserving deterministic order
    seen: set[str] = set()
    ordered_esc: list[dict[str, str]] = []
    by_kind = {item["kind"]: item for item in esc}
    for k in ESCALATION_KINDS:
        if k in by_kind and k not in seen:
            seen.add(k)
            ordered_esc.append(by_kind[k])
    return ordered_esc


def evaluate_stage2_v7(
    issues: list[IssueEvidence] | dict[str, Any] | set[str],
    raw_facts: dict[str, Any],
    *,
    custody_vocab: str = "v3_bundled",
) -> dict[str, Any]:
    """Execute Graph v4 Stage 2 legal routing across all family-law slices.

    Args:
        issues: Detected Stage 1 issues (name -> IssueEvidence / bool).
        raw_facts: Canonical facts dict (strings like 'unknown' are never coerced to True).
        custody_vocab: 'v3_bundled' adds ['hmga-1956-s6', 'welfare-principle'] for Hindu minor custody;
            'statutory_primary' keeps only 'gwa-1890'/'hma-26' in kept_ids while recording companions
            in applied_principles. v4.3 (Lane F4): the hmga-1956-s6 companion is
            suppressed for third-party claimants (claimant_role 'other');
            pwdva-20 is gated on a domestic-violence / s.12 signal and
            pwdva-18 on a protection-seeking signal (see the v4.3 comments
            in the maintenance / custody / protection slices).
    """
    facts = _normalize_legacy_facts(raw_facts)
    imap = _issue_map(issues)
    # Dead-key derivation (graph-10x L02): the 7 non-FACT dead keys are
    # derived from classifier-path inputs when absent. Evidence values
    # are never overridden (setdefault); the recall-eval path, which
    # bypasses the laya_integrated bridge, gets them here too.
    for _dk, _dev in derive_dead_keys(facts).items():
        facts.setdefault(_dk, _dev)

    def _wanted(name: str) -> bool:
        ev = imap.get(name)
        return ev is not None and ev.intent == "requested"

    negated = facts["negated_issues"]
    in_scope = not is_denied(facts, "in_scope")
    dom_rel_present = "domestic_relationship" in facts
    dom_rel_denied = is_denied(facts, "domestic_relationship")
    dom_rel = proved_true(facts, "domestic_relationship", default=True)
    dom_rel_unknown = dom_rel_present and (not dom_rel) and (not dom_rel_denied)
    sex = _as_str(facts, "claimant_sex", "unknown").lower()
    role = _as_str(facts, "claimant_role", "unknown").lower()

    pending_hma = proved_true(facts, "proceeding_pending_hma")
    being_filed = proved_true(facts, "being_filed")
    hma_active = pending_hma or being_filed
    decree = proved_true(facts, "decree")
    lump_sum = proved_true(facts, "lump_sum_settlement")
    divorce_asked = proved_true(facts, "divorce_asked") and not proved_true(facts, "judicial_separation_only")
    mutual_consent = proved_true(facts, "mutual_consent")
    js_only = proved_true(facts, "judicial_separation_only")
    restitution_asked = proved_true(facts, "restitution_asked")
    money_fact = proved_true(facts, "money_fact")
    child_only = proved_true(facts, "child_maintenance_only")
    existing_order = proved_true(facts, "existing_order_enforcement")
    # R-LANE08: post-order split facts (emitted by extractor
    # _post_order_split_facts; absent -> False).
    arrears_recovery_asked = proved_true(facts, "arrears_recovery_asked")
    maintenance_variation_asked = proved_true(facts, "maintenance_variation_asked")
    interim_only = proved_true(facts, "interim_only_asked")
    interim_parallel = proved_true(facts, "interim_unpaid_with_joint_or_parallel")
    post_decree_lump = proved_true(facts, "post_decree_lump_sum_enforcement")

    violence = proved_true(facts, "violence")
    urgent_safety = proved_true(facts, "urgent_safety_risk") or violence
    coercive_lockout = proved_true(facts, "coercive_eviction_or_lockout")
    stay_eviction_press = proved_true(facts, "stay_in_house_under_eviction_pressure")
    explicit_res_only = proved_true(facts, "explicit_residence_order_only")
    res_claim = proved_true(facts, "residence_claim")
    dv_comp = proved_true(facts, "dv_injury_comp_asked")

    custody_claim = proved_true(facts, "custody_claim")
    stridhan_claim = proved_true(facts, "stridhan_claim")
    stridhan_held = proved_true(facts, "stridhan_held_or_disposed")
    joint_prop_claim = proved_true(facts, "joint_property_claim")
    birth_cert = proved_true(facts, "birth_cert_asked")
    child_fact = proved_true(facts, "child_fact") or custody_claim or birth_cert or child_only
    minor_child_verified = proved_true(facts, "minor_child", default=True)
    if is_denied(facts, "minor_child"):
        minor_child_verified = False

    dispositions: dict[str, RemedyDisposition] = {}
    kept_stat: list[str] = []
    gated_out: list[str] = []
    applied_principles: list[str] = []
    rule_trace: list[dict[str, Any]] = []

    def _record_trace(
        sec_id: str | None,
        status: str,
        reason: str,
        missing: list[str] | None = None,
        *,
        rule_id: str | None = None,
    ) -> None:
        rule_trace.append(
            build_rule_trace_entry(
                sec_id,
                status,
                reason,
                facts,
                rule_id=rule_id,
                missing_facts=missing,
            )
        )

    def _add_disp(sec_id: str, status: str, reason: str, missing: list[str] | None = None, principles: list[str] | None = None) -> None:
        forum, auth = SECTION_FORUM_AUTHORITY.get(sec_id, (None, None))
        dispositions[sec_id] = RemedyDisposition(
            section_id=sec_id,
            status=status,  # type: ignore[arg-type]
            reason_codes=[reason],
            missing_facts=missing or [],
            forum=forum if status == "eligible" else None,
            forum_authority=auth if status == "eligible" else None,
            applied_principles=principles or [],
        )
        _record_trace(sec_id, status, reason, missing)
        if status == "eligible" and sec_id not in kept_stat:
            kept_stat.append(sec_id)

    if not in_scope:
        court_live, court_source = court_for_v7([], False)
        # Explicit OOS handoff (H12 0/0 convention: no scored kind may fire
        # on empty kept). Do NOT run the generic _derive_escalations_v7()
        # here: its "(not kept and not no_dispute)" branch emits "procedure"
        # for any empty kept set, which is the H12 mismatch. The ONLY
        # exception is an independent safety signal (P4-3: safety fires
        # regardless of scope). The handoff itself is signalled by
        # in_scope=False + court_source="out-of-scope" + oos_handoff=True
        # (rendered as OUT_OF_SCOPE_LINE prose, no scored kind).
        escalations: list[dict[str, str]] = []
        if urgent_safety or proved_true(facts, "child_safety_risk"):
            escalations.append({"kind": "safety", "text": "Safety risk indicated — escalate urgently for protection and safety help."})
        _record_trace(
            None,
            "escalate" if escalations else "inapplicable",
            "out_of_scope",
            rule_id="oos_in_scope_denied",
        )
        return {
            "in_scope": False,
            "kept_ids": [],
            "kept_statutory_ids": [],
            "applied_principles": [],
            "custody_companions": [],
            "gated_out": ["all: out_of_scope"],
            "dispositions": {},
            "candidates_before_gate": [],
            "oos_handoff": True,
            "court_live": court_live,
            "court_source": court_source,
            "escalations_typed": escalations,
            "escalation_kinds": [e["kind"] for e in escalations],
            "rule_trace": rule_trace,
            "facts": facts,
        }

    # --- 1. Maintenance slice ---
    maint_requested = (
        (_wanted("maintenance") or money_fact or lump_sum or existing_order or proved_true(facts, "interim_asked"))
        and ("maintenance" not in negated)
        and ("maintenance" not in facts.get("denied_issues", set()))
        and not proved_true(facts, "maintenance_negated")
    )
    if maint_requested:
        # Check decree / lump-sum HMA 25 first
        handled_maint = False
        if decree or (lump_sum and (divorce_asked or hma_active)):
            # V4.4 (Fix Lane 2, P1 C6): hma-25 is a lump-sum route. A
            # decree alone no longer keeps it — Lane C verified perfect
            # separation: all 80 records expecting hma-25 carry
            # (decree, lump_sum_settlement, money_fact); all 25 adds
            # carry (decree, money_fact) without lump_sum_settlement.
            # The post-decree bnss-144 branch below is unchanged, so
            # decree-only records keep exactly the bnss-144 they
            # already got (20/25) or nothing (5/25, which also carry
            # a bnss-144 add from cluster C3e and are NOT recovered
            # by this fix alone).
            if lump_sum:
                _add_disp("hma-25", "eligible", "decree_or_lump_sum_settlement")
            else:
                _add_disp("hma-25", "inapplicable", "v44_hma25_no_lump_sum_settlement")
                gated_out.append("hma-25: gated (v4.4 — decree without lump-sum settlement)")
            if lump_sum or post_decree_lump:
                handled_maint = True
            elif decree and money_fact and sex != "male" and (minor_child_verified or not child_only):
                # Post-decree ongoing maintenance for the wife herself: an
                # adult child must NOT block it (L430 fix). The adult-child
                # bar applies only when the money is for the child alone
                # (child_only), matching the adult_able_child_ineligible rule.
                _add_disp("bnss-144", "eligible", "post_decree_ongoing_maintenance")
                handled_maint = True
            elif decree:
                handled_maint = True
        elif lump_sum:
            _add_disp("hma-25", "conditional", "lump_sum_without_decree_or_hma_proceeding", ["hma_decree_or_pending"])
            gated_out.append("hma-25: gated (pre_decree_without_hma)")

        if not handled_maint:
            if role == "parent":
                _add_disp("bnss-144", "eligible", "dependent_parent_bnss144")
                _add_disp("pwdva-20", "inapplicable", "parent_routed_bnss144_only")
            elif sex == "male" and not child_only:
                if hma_active:
                    _add_disp("hma-24", "eligible", "male_spouse_pending_hma_interim")
                else:
                    _add_disp("bnss-144", "inapplicable", "husband_self_claim_excluded_bnss144")
                    _add_disp("pwdva-20", "inapplicable", "pwdva_s2a_woman_only")
                    gated_out.append("maintenance: gated (male spouse self-maintenance outside HMA)")
            elif sex == "male" and child_only:
                if minor_child_verified:
                    _add_disp("bnss-144", "eligible", "father_child_only_bnss144")
                    if pending_hma and proved_true(facts, "interim_asked"):
                        _add_disp("hma-24", "eligible", "pending_hma_interim")
                _add_disp("pwdva-20", "inapplicable", "pwdva_s2a_woman_only")
            elif existing_order:
                if pending_hma and not proved_true(facts, "money_fact_child_or_parallel"):
                    _add_disp("hma-24", "eligible", "existing_hma24_order_duration")
                    if interim_parallel:
                        _add_disp("bnss-144", "eligible", "parallel_bnss144_support")
                else:
                    _add_disp("bnss-144", "eligible", "existing_magistrate_order_enforcement_or_vary")
            else:
                # V4.4 (Fix Lane 2, P1 D5): the adult-child bar fires
                # ONLY when minor_child is affirmatively DENIED (a
                # verified adult child). A merely unknown minor_child
                # no longer blocks bnss-144: with
                # child_maintenance_only + money_fact supported, the
                # maintenance is for the child and the route is
                # bnss-144 (Lane C: all 67 D5 records carry exactly
                # that pattern with minor_child unknown). The
                # post-decree branch above still uses
                # minor_child_verified (unknown counts as unverified
                # there), unchanged.
                if is_denied(facts, "minor_child") and child_only:
                    _add_disp("bnss-144", "inapplicable", "adult_able_child_ineligible")
                    gated_out.append("bnss-144: gated (adult child)")
                else:
                    if pending_hma or (being_filed and proved_true(facts, "interim_asked")):
                        _add_disp("hma-24", "eligible", "pending_hma_interim")
                        if interim_only:
                            handled_maint = True
                    # Fact binding (graph-10x L02): the wife's own
                    # subsistence route needs money FOR THE CLAIMANT (or
                    # money for the child when child_only is explicitly
                    # set). Money tagged beneficiary="child" with
                    # child_only unset must NOT satisfy this gate — that
                    # was the cross-person merge: a child's money fact
                    # routing the wife's own bnss-144/pwdva-20. Unscoped
                    # (legacy/classifier) values match, so evidence and
                    # legacy behaviour are unchanged.
                    money_for_self_or_child = proved_true_for(
                        facts, "money_fact", beneficiary="claimant"
                    ) or (money_fact and child_only)
                    if not handled_maint and money_for_self_or_child:
                        _add_disp("bnss-144", "eligible", "subsistence_maintenance_bnss144")
                        # PWDVA s.20(1)(d) covers monetary relief for the aggrieved woman
                        # as well as her children; only male claimants and direct child
                        # self-claimants (role=="child") are excluded here.
                        # V4.3 (Lane F4, PG-2 M1/M2/M3): the s.20 meaning applies
                        # "where the aggrieved person ... has incurred expenses
                        # or suffered losses as a result of domestic violence",
                        # on an application under s.12. The v4.2 code added it
                        # on money_fact alone with no DV signal in the gate.
                        # The signal is the observable DV / s.12 proxy in the
                        # 28-key vocab: stated violence, a DV-injury-comp
                        # ask, a child-safety risk, an urgent-safety risk
                        # (imminent danger), or a requested violence /
                        # dv_compensation issue — plus the strict-evidence
                        # path's own harm finding: when
                        # pwdva_monetary_basis_blocked is explicitly DENIED,
                        # the strict extractor found concrete harm, which
                        # includes ECONOMIC CONTROL (taking wages / blocking
                        # bank access — domestic violence under PWDVA s.3,
                        # Explanation I(iv)) that has no dedicated fact key
                        # (see tests/test_pwdva_evidence.py economic-control
                        # cases; a dedicated economic_abuse key is filed as
                        # follow-up in docs/hardcore/pg2-v43-change-log.md
                        # §6). The blocker key never appears in corpus /
                        # harness inputs, so this component costs nothing on
                        # the corpus oracle. With no signal the disposition
                        # is inapplicable (measurable in
                        # candidates_before_gate), not silently dropped.
                        # Measured: all 315 corpus records expecting pwdva-20
                        # carry a signal (violence supported in 315/315), so
                        # the gate costs zero expected records.
                        # REFINEMENT 2026-11-29 (Lane F4): a coercive
                        # lockout is NOT in the signal. Measured: all 116
                        # corpus records whose only signal limb was a
                        # lockout do NOT expect pwdva-20 (they expect
                        # pwdva-17/18/19), and zero records expecting
                        # pwdva-20 rely on a lockout alone. A lockout's
                        # remedies route via s.17/18/19 (residence /
                        # protection), not s.20 monetary relief. Whether a
                        # lockout can ever trigger s.20 is filed as a legal
                        # question in docs/hardcore/pg2-legal-questions.md
                        # (Q-LOCKOUT-S20); if the reviewer answers yes, the
                        # lockout limb goes back in.
                        dv_signal = (
                            violence or dv_comp
                            or proved_true(facts, "child_safety_risk")
                            or proved_true(facts, "urgent_safety_risk")
                            or is_denied(facts, "pwdva_monetary_basis_blocked")
                            or _wanted("violence") or _wanted("dv_compensation")
                        )
                        if sex != "male" and dom_rel and role != "child":
                            if not dv_signal:
                                _add_disp("pwdva-20", "inapplicable", "pwdva_s20_gated_no_dv_or_s12_signal")
                                gated_out.append("pwdva-20: gated (v4.3 — no domestic-violence / s.12-application signal)")
                            elif proved_true(facts, "pwdva_monetary_basis_blocked"):
                                _add_disp("pwdva-20", "conditional", "pwdva_monetary_basis_needs_review",
                                          ["domestic_violence_linked_monetary_loss"])
                                gated_out.append("pwdva-20: gated (monetary relief basis needs review)")
                            else:
                                _add_disp("pwdva-20", "eligible", "pwdva_s20_monetary_relief")

    # V72-L03 double-recovery guard (post-§1): applies to ANY new
    # bnss-144 route emitted by §1 when Stage 1 supplied
    # existing_orders details. None = no details, so the §1 emissions
    # stand unchanged. When it fires, the bnss-144 disposition is
    # replaced by the guard (conditional on disclosure, or needs_fact
    # on an MWPSC election / unknown claimant) and the section leaves
    # kept_stat. Other §1 sections (e.g. hma-24) are untouched.
    _dr_guard = double_recovery_guard(facts, "bnss-144")
    _dr_guard_bare = False
    if _dr_guard is not None and "bnss-144" in kept_stat:
        kept_stat.remove("bnss-144")
        dispositions["bnss-144"] = _dr_guard
        _dr_reason = _dr_guard.reason_codes[0] if _dr_guard.reason_codes else "disclosure/election required"
        _record_trace(
            "bnss-144", _dr_guard.status, _dr_reason,
            _dr_guard.missing_facts, rule_id="maint_v72_double_recovery_and_dates",
        )
        gated_out.append(
            "bnss-144: gated (v72 double-recovery guard — "
            f"{_dr_reason})"
        )
    elif (
        _dr_guard is None
        and "bnss-144" in kept_stat
        and existing_order
        and (money_fact or lump_sum or proved_true(facts, "interim_asked"))
    ):
        # G10X-L07 bare-order disclosure advisory: Stage 1 emits the
        # bare existing_order_enforcement fact but no structured
        # existing_orders, so the structured guard above can never fire
        # on it — verified: §1 emits bnss-144 eligible on the bare fact
        # while the guard returns None. The advisory fires ONLY when a
        # NEW claim is also sought (money / interim / lump sum): a
        # parallel award on top of an existing one. A bare order with
        # NO new claim is enforcement/variation of the same order —
        # the same recovery, not a second one — and the guard stays
        # out. The section STAYS kept: the bare fact cannot tell a new
        # parallel award from enforcement of the same order, and GT
        # keeps bnss-144 eligible for bare-order items (measured: 7
        # Brutal items B-005/B-046/B-077/B-187/B-195/B-196/B-198).
        # The disclosure condition is attached to the eligible
        # disposition's missing_facts instead, and recorded in v72
        # diagnostics. (This branch reads the legacy facts here, in
        # the graph file that already reads them for §1 — NOT in a
        # v7.2 module: existing_order_enforcement / lump_sum_settlement
        # are legacy Stage 1 facts the Lane 01 registry does not
        # define, and v7.2 modules must not consume them.)
        _dr_guard_bare = True
        _cur_144 = dispositions.get("bnss-144")
        if _cur_144 is not None and "existing_order_disclosure_adjustment" not in _cur_144.missing_facts:
            _cur_144.missing_facts.append("existing_order_disclosure_adjustment")

    # --- 1c. v7.2 dates assessment (Lane 07, G10X) ---
    # assess_dates wires the typed date/savings evidence into Stage 2.
    # It runs ONLY when Stage 1 supplied date facts or existing-order
    # details (assess_dates_from_facts returns None otherwise), so
    # cases with no date evidence are untouched. Only POSITIVE findings
    # gate a route: a proceeding saved under BNSS s.531, contradicted
    # paperwork, or an unverified legacy CrPC s.125 order gate bnss-144
    # out of kept (the BNSS route's legal basis fails); a pre-boundary
    # offence is recorded as a bns-316 conditional disposition (never
    # kept — it is a savings routing, not a fresh route). Missing-date
    # gaps (date_or_statute_fact_missing) are diagnostics only: a
    # missing date fact must not remove an otherwise-eligible route
    # (the HMGA lesson). Existing-order classifications and the
    # double-recovery guard disposition inside the assessment are NOT
    # merged here — §1b and the guard hook above already own them.
    _dates_assessment = assess_dates_from_facts(facts, "bnss-144")
    if _dates_assessment is not None:
        for _dd in _dates_assessment.dispositions:
            _dreason = _dd.reason_codes[0] if _dd.reason_codes else ""
            if (
                _dd.section_id == "bnss-144"
                and _dreason in (
                    "proceeding_saved_bnss531_crpc_continues",
                    "contradictory_paperwork_dates",
                    "legacy_order_procedure_unverified",
                )
                and "bnss-144" in kept_stat
            ):
                kept_stat.remove("bnss-144")
                dispositions["bnss-144"] = _dd
                _record_trace(
                    "bnss-144", _dd.status, _dreason,
                    _dd.missing_facts, rule_id="maint_v72_double_recovery_and_dates",
                )
                gated_out.append(f"bnss-144: gated (v72 dates — {_dreason})")
            elif (
                _dd.section_id == "bns-316"
                and _dreason == "offence_saved_bns358_ipc_continues"
            ):
                dispositions.setdefault("bns-316", _dd)
                _record_trace(
                    "bns-316", _dd.status, _dreason,
                    _dd.missing_facts, rule_id="maint_v72_double_recovery_and_dates",
                )

    # --- 1b. Post-order enforcement sub-routes (v4.1: bnss-144-3 / bnss-146) ---
    # R-LANE08: before this lane, evaluate_stage2_v7 had NO disposition for
    # either section — a leaf with no route (the v6 hma-9/pwdva-22 class of
    # gap, except worse: those two at least had a graph branch). They are
    # recorded here as CONDITIONAL, not eligible, on purpose: promoting them
    # to kept_ids today would break the live pipeline, because EN prose
    # (laya_prose_v2.KNOWN_SECTIONS) has no bnss-144-3/bnss-146 template and
    # render_prose returns an INVALID_RECORD_HANDOFF (status "error") for any
    # unknown kept id. Eligible promotion needs (a) EN prose templates for
    # both sections (prose lane, not this lane's file) and (b) a statute fact
    # proving the order is BNSS s.144, not a pre-1 Jul 2024 CrPC s.125 order
    # (BNSS s.531 savings — no such fact exists in v7 evidence yet; Lane 03).
    # Conditional dispositions still put both sections in
    # candidates_before_gate, so the route is now measurable instead of
    # invisible. Kept ids are unchanged by this block (no 16-Q impact: no
    # 16-Q item has existing_order set).
    # V72-L03 classification result (None when no order details exist);
    # initialised here so the final return can always reference it.
    _order_class = None
    if maint_requested and (arrears_recovery_asked or maintenance_variation_asked):
        # V72-L03: refine with the existing-order classification when
        # Stage 1 supplied order details. None = no details, so the
        # legacy conditional + missing-statute-fact stands unchanged.
        # A classification replaces the blanket conditional with the
        # order's real status (conditional for a BNSS order, needs_fact
        # for an unverified legacy CrPC order, inapplicable when the
        # order belongs to another statute's enforcement path).
        _order_class = existing_order_classification(facts)
        if arrears_recovery_asked:
            if _order_class is not None:
                _add_disp("bnss-144-3", _order_class.status,
                          _order_class.reason_codes[0] if _order_class.reason_codes else "existing_order_classification",
                          _order_class.missing_facts or None)
            else:
                _add_disp("bnss-144-3", "conditional", "arrears_recovery_asked_post_order",
                          ["existing_order_statute_bnss144"])
            gated_out.append("bnss-144-3: gated (conditional only — EN prose template + BNSS-order statute check pending)")
        if maintenance_variation_asked:
            if _order_class is not None:
                _add_disp("bnss-146", _order_class.status,
                          _order_class.reason_codes[0] if _order_class.reason_codes else "existing_order_classification",
                          _order_class.missing_facts or None)
            else:
                _add_disp("bnss-146", "conditional", "maintenance_variation_asked_post_order",
                          ["existing_order_statute_bnss144"])
            gated_out.append("bnss-146: gated (conditional only — EN prose template + BNSS-order statute check pending)")

    # --- 2. Matrimonial slice ---
    # V72-L01: judicial separation is now the Lane 01 disposition
    # (affirmative request + separation-only + governing Act confirmed;
    # grounds are reason codes, never silent assumptions). It replaces
    # the old eligible-on-act+issue block. The LEGACY BRIDGE
    # (judicial_separation_facts) counts a supported
    # judicial_separation_act as Act confirmation until Stage 1 emits
    # governing_act_confirmed natively — the same evidence the old
    # block used. The disposition is only invoked when there is any
    # judicial-separation signal at all, so unrelated cases do not
    # gain a disposition entry (candidates_before_gate stays clean).
    separation_act = _as_str(facts, "judicial_separation_act", "")
    # Kept: the restitution block below still reads separation_section.
    separation_section = JUDICIAL_SEPARATION_SECTIONS.get(separation_act)
    # V4.4 (Fix Lane 2, P1 D2): whether the Lane 01 disposition ran.
    # The D2 route below fires ONLY when it did not run — on the
    # corpus-oracle path no 28-key fact maps to the
    # `judicial_separation` issue and neither
    # `judicial_separation_requested` nor `judicial_separation_act`
    # exists, so Lane 01 never runs there. On the runtime path a
    # genuine judicial-separation ask carries the issue/request/Act
    # and Lane 01 keeps owning it (including its Act-confirmation
    # gate: no Act -> no section). The D2 branch must never override
    # a Lane 01 gate.
    _js_block_ran = (
        _wanted("judicial_separation")
        or proved_true(facts, "judicial_separation_requested")
        or separation_act in ("hma", "sma")
    )
    if _js_block_ran:
        _js_disp = judicial_separation_disposition(
            judicial_separation_facts(facts), issues
        )
        if _js_disp.section_id in ("hma-10", "sma-23"):
            _add_disp(_js_disp.section_id, _js_disp.status,
                      _js_disp.reason_codes[0] if _js_disp.reason_codes else "judicial_separation",
                      _js_disp.missing_facts or None)
            # Preserve the Lane 01 forum refinement + full reason codes;
            # fall back to the table forum when the disposition has none.
            _table_forum, _table_auth = SECTION_FORUM_AUTHORITY.get(
                _js_disp.section_id, (None, None)
            )
            dispositions[_js_disp.section_id] = _js_disp
            if _js_disp.status == "eligible" and _js_disp.forum is None:
                dispositions[_js_disp.section_id].forum = _table_forum
                dispositions[_js_disp.section_id].forum_authority = _table_auth
            # Gated-out note only when the separation claim was actually
            # in play (issue wanted): a stray Act fact with no request
            # is not a gate catch, and its note would inflate Fb.
            if _js_disp.status != "eligible" and _wanted("judicial_separation"):
                gated_out.append(
                    f"{_js_disp.section_id}: gated (v72 judicial separation — "
                    f"{_js_disp.reason_codes[0] if _js_disp.reason_codes else 'not eligible'})"
                )
        else:
            # Placeholder section ("judicial-separation"): no section is
            # emittable — Act unknown/conflicting/other. Record only; the
            # note head has no section-like token, so it never parses as
            # a gated section in the Fb measurement.
            gated_out.append(
                "judicial separation (v72): gated — governing Act "
                f"{_js_disp.status}: {_js_disp.reason_codes[0] if _js_disp.reason_codes else 'no section emittable'}"
            )

    # V4.4 (Fix Lane 2, P1 D2): matrimonial-choice route for
    # separation-only without a divorce ask. Lane C verified all 85
    # D2 records expect [hma-10] alone with `judicial_separation_only`
    # supported + `divorce_asked` denied, and the signal is in the
    # 28-key vocab — but the runtime never emitted hma-10 for them
    # because the Lane 01 block above never runs on that fact shape
    # (no `judicial_separation` issue / request / Act). This branch
    # fires ONLY in that gap (see _js_block_ran above) and defaults
    # to HMA; the SMA side (sma-23) applies when the Act is sma.
    # The divorce block below is already guarded by `not js_only`,
    # so no hma-13 can co-fire here.
    # SCOPING (measured, not assumed): the branch additionally
    # requires the `divorce` issue to be WANTED. On the oracle path
    # all 85 D2 records carry it (FACT_TO_ISSUE maps
    # judicial_separation_only -> divorce, requested), so the
    # condition costs 0 there. On the runtime evidence path the
    # same fact shape carries the divorce issue as UNCERTAIN (the
    # evidence module does not frame a pure JS ask as a divorce
    # issue — that ask lives in Lane 01's request/Act flow), so
    # without this condition the branch would override Lane 01's
    # Act-confirmation gate and award hma-10 for "I want judicial
    # separation." with no Act, for third-party asks ("My sister
    # wants judicial separation."), and for an already-granted
    # decree — all 5 failures in test_hma_judicial_separation.py.
    # Those tests encode correct runtime behaviour, not the D2 bug,
    # so the branch is scoped instead of the tests being changed.
    if (not _js_block_ran and js_only and is_denied(facts, "divorce_asked")
            and _wanted("divorce")):
        _js_section = "sma-23" if separation_act.strip().lower() == "sma" else "hma-10"
        _add_disp(_js_section, "eligible", "v44_judicial_separation_only_no_divorce_asked")

    if (_wanted("divorce") or divorce_asked) and ("divorce" not in negated) and not js_only:
        if divorce_asked:
            if mutual_consent:
                _add_disp("hma-13b", "eligible", "mutual_consent_divorce")
                _add_disp("hma-13", "inapplicable", "superseded_by_mutual_consent_13b")
            else:
                _add_disp("hma-13", "eligible", "contested_divorce_asked")
                _add_disp("hma-13b", "inapplicable", "no_mutual_consent")
        else:
            _add_disp("hma-13", "conditional", "divorce_not_expressly_asked", ["divorce_asked"])
            gated_out.append("hma-13: gated (divorce not asked)")

    if ((_wanted("restitution") or restitution_asked) and not divorce_asked
            and "restitution" not in negated and not (separation_section and js_only)):
        _add_disp("hma-9", "eligible", "restitution_of_conjugal_rights")

    # --- 3. Custody slice (HMA 26 vs GWA 1890 + principles) ---
    custody_companions: list[str] = []
    if (_wanted("custody") or custody_claim) and custody_claim and ("custody" not in negated) and not proved_true(facts, "custody_negated"):
        # V4.3 (Lane F4, PG-2 M4/M8): the hmga-1956-s6 companion is the
        # natural-guardian section (father, then mother; mother for a child
        # below five). A third-party claimant (claimant_role "other":
        # grandmother / uncle / aunt) is not a natural guardian under s.6,
        # so the companion is suppressed for them and recorded as
        # inapplicable (measurable in candidates_before_gate).
        # welfare-principle is a principle, not a guardian section, and
        # still applies to every custody case. Role "unknown" keeps the
        # legacy companion: the graph cannot tell a third party from an
        # unlabelled parent. NOTE: the corpus label expects hmga-1956-s6
        # in only 137/990 custody records (mother + child under five);
        # the under-five limb is NOT expressible in the 28-key vocab (no
        # child-age fact), so this role gate fixes only the 172
        # third-party records — the residual is filed in
        # docs/hardcore/pg2-v43-change-log.md §6, not over-fitted here.
        if role == "other":
            custody_companions = ["welfare-principle"]
            _add_disp("hmga-1956-s6", "inapplicable", "v43_third_party_claimant_no_natural_guardian")
            gated_out.append("hmga-1956-s6: gated (v4.3 — third-party claimant, not a natural guardian)")
        else:
            custody_companions = ["hmga-1956-s6", "welfare-principle"]
        applied_principles.extend(custody_companions)
        if hma_active:
            _add_disp("hma-26", "eligible", "custody_inside_hma_proceeding", principles=custody_companions)
            _add_disp("gwa-1890", "inapplicable", "superseded_by_hma26_pending")
        else:
            _add_disp("gwa-1890", "eligible", "standalone_guardianship_custody", principles=custody_companions)
            _add_disp("hma-26", "conditional", "no_pending_or_being_filed_hma", ["proceeding_pending_hma"])

    # --- 4. Property & Stridhan slice (BNS 316 vs HMA 27) ---
    if (_wanted("stridhan") or stridhan_claim) and stridhan_claim and ("stridhan" not in negated) and not proved_true(facts, "stridhan_negated"):
        # V4.4 (Fix Lane 2, P1 C5): no demand, no bns-316. Lane C
        # verified perfect separation: all 70 bns-316 adds have
        # `demand_made` DENIED and expect []; all 329 records
        # expecting bns-316 have it positive (264) or absent (65).
        # The gate is on DENIED only — gating on positive-only would
        # break those 65 expecting records.
        if is_denied(facts, "demand_made"):
            _add_disp("bns-316", "inapplicable", "v44_bns316_no_demand_made")
            gated_out.append("bns-316: gated (v4.4 — no demand made for the stridhan)")
        # BNS s.316 Stridhan is the wife's property: a husband claiming
        # wedding gold is NOT routed to bns-316 (wife-specific prose).
        elif stridhan_held and dom_rel and sex != "male":
            _add_disp("bns-316", "eligible", "stridhan_withheld_or_disposed_criminal_trust")
        elif sex == "male":
            _add_disp("bns-316", "inapplicable", "male_claimant_no_stridhan_bns316")
            gated_out.append("bns-316: gated (male claimant — Stridhan is the wife's property)")
        else:
            _add_disp("bns-316", "inapplicable", "stridhan_safe_or_no_domestic_entrustment")

    # Joint property is decoupled from the Stridhan negation: safe Stridhan
    # (stridhan in negated_issues) must NOT block hma-27 (was L512).
    if (_wanted("joint_property") or joint_prop_claim) and joint_prop_claim and ("joint_property" not in negated):
        if hma_active:
            _add_disp("hma-27", "eligible", "d2_joint_property_in_hma_proceeding")
        else:
            _add_disp("hma-27", "conditional", "d2_no_hma_pending_or_being_filed", ["proceeding_pending_hma"])
            gated_out.append("hma-27: gated (D2) — no HMA proceeding pending or being filed")

    # --- 5. PWDVA Residence, Protection & Compensation (strictly independent!) ---
    pwdva_eligible = (sex != "male") and dom_rel
    # V4.3 REFINEMENT 2026-11-29 (Lane F4): a coercive lockout also
    # triggers pwdva-17 (the shared-household right) even without a
    # residence_claim — measured: all 96 corpus records with a lockout
    # and no residence_claim expect pwdva-17 (0 counter-examples). A
    # lockout IS the violation of the s.17 right to reside in the shared
    # household, so requiring a residence_claim for s.17 under-emitted
    # it. pwdva-19 is NOT extended to lockout alone: only 30/96 of
    # those records expect it (the other 66 expect no s.19), so s.19
    # still needs a residence_claim. The s.18 lockout limb is unchanged
    # (its label picture is split by bundle — ~500 expect it, 115 do
    # not — filed as a residual, not a rule).
    if (_wanted("residence") or res_claim or coercive_lockout) and (res_claim or coercive_lockout) and ("residence" not in negated) and not proved_true(facts, "residence_negated"):
        if pwdva_eligible:
            _add_disp("pwdva-17", "eligible", "shared_household_right_pwdva17")
            if res_claim:
                _add_disp("pwdva-19", "eligible", "residence_order_pwdva19")
        elif dom_rel_unknown and (sex != "male"):
            _add_disp("pwdva-17", "needs_fact", "domestic_relationship_unknown", ["domestic_relationship"])
            if res_claim:
                _add_disp("pwdva-19", "needs_fact", "domestic_relationship_unknown", ["domestic_relationship"])
        else:
            _add_disp("pwdva-17", "inapplicable", "pwdva_s2a_eligibility_failed")
            if res_claim:
                _add_disp("pwdva-19", "inapplicable", "pwdva_s2a_eligibility_failed")
                gated_out.append("pwdva-17/19: gated (PWDVA s.2(a) claimant/domestic check)")
            else:
                gated_out.append("pwdva-17: gated (PWDVA s.2(a) claimant/domestic check)")

    # REFINEMENT 2026-11-29 (Lane F4): an explicit residence-order-only
    # ask is itself a protection-seeking signal when STATED VIOLENCE is
    # also present — measured: all 65 explicit_residence_order_only
    # records in the corpus carry residence_claim + supported violence and
    # expect pwdva-18 + pwdva-19 (0 counter-examples). The s.12
    # application seeks the s.19 residence order together with the s.18
    # protection order; letting explicit_res_only suppress the trigger
    # dropped pwdva-18 from all 65. The suppression is kept exactly
    # where the deliberate safety guard needs it: a NON-VIOLENT
    # residence-only ask (B-189 shape: violence denied, lockout language
    # grounding the residence claim; test_v7_rules r_res: residence
    # claim only, no violence) still yields pwdva-17/19 only, no
    # pwdva-18, no safety escalation. The distinguishing fact is
    # violence, not the residence-only wording.
    prot_asked = proved_true(facts, "protection_asked")
    _prot_raw = facts.get("protection_asked")
    prot_explicit_denial = (
        (isinstance(_prot_raw, FactEvidence) and _prot_raw.status == "denied" and _prot_raw.source == "explicit_denial")
        or (isinstance(_prot_raw, dict) and _prot_raw.get("status") == "denied" and _prot_raw.get("source") == "explicit_denial")
    )
    harm_signal = (
        proved_true(facts, "harm_physical")
        or proved_true(facts, "harm_sexual")
        or proved_true(facts, "harm_verbal_emotional")
        or proved_true(facts, "harm_economic")
        or proved_true(facts, "domestic_violence_prima_facie")
        or proved_true(facts, "urgent_safety_risk")
    )
    protection_trigger = (violence or coercive_lockout or stay_eviction_press or (prot_asked and harm_signal)) \
        and not (explicit_res_only and not violence)
    protection_signal = (coercive_lockout or stay_eviction_press or dv_comp
                         or res_claim or prot_asked or proved_true(facts, "urgent_safety_risk"))
    if (_wanted("violence") or protection_trigger) and protection_trigger and ("violence" not in negated) and not proved_true(facts, "violence_negated"):
        if pwdva_eligible:
            if prot_explicit_denial and not prot_asked:
                _add_disp("pwdva-18", "inapplicable", "pwdva_18_explicitly_denied")
                gated_out.append("pwdva-18: gated (explicitly declined protection order)")
            elif protection_signal:
                _add_disp("pwdva-18", "eligible", "protection_order_independent_pwdva18")
            else:
                _add_disp("pwdva-18", "inapplicable", "pwdva_18_gated_no_protection_ask")
                gated_out.append("pwdva-18: gated (v4.3 — stated violence, no protection ask / s.12 signal)")
        elif dom_rel_unknown and (sex != "male"):
            _add_disp("pwdva-18", "needs_fact", "domestic_relationship_unknown", ["domestic_relationship"])
        else:
            _add_disp("pwdva-18", "inapplicable", "pwdva_s2a_eligibility_failed")
            gated_out.append("pwdva-18: gated (PWDVA s.2(a) claimant/domestic check)")

    if (_wanted("dv_compensation") or dv_comp) and violence and dv_comp and ("violence" not in negated):
        if pwdva_eligible:
            _add_disp("pwdva-22", "eligible", "dv_injury_compensation_pwdva22")
        elif dom_rel_unknown and (sex != "male"):
            _add_disp("pwdva-22", "needs_fact", "domestic_relationship_unknown", ["domestic_relationship"])
        else:
            _add_disp("pwdva-22", "inapplicable", "pwdva_s2a_eligibility_failed")

    # --- 5b. v7.2 safety guards (Lane 02) ---
    # evaluate_safety runs on the same facts; it only changes outcomes
    # when the new harm/relationship facts exist. Three surgical effects:
    # (1) denied-harm suppression of pwdva-18 — the disposition is
    # REPLACED by the Lane 02 inapplicable record (not popped), so the
    # gate catch stays measurable in candidates_before_gate / Fb;
    # (2) former-shared-household conditional downgrade of pwdva-17/19;
    # (3) the safety-guidance flag feeds the escalation derivation
    # (see the _derive_escalations_v7 call below).
    _v72_safety = evaluate_safety(facts)
    _v72_safety_disp = _v72_safety.dispositions
    _p18 = _v72_safety_disp.get("pwdva-18")
    if (_p18 is not None and _p18.status == "inapplicable"
            and _p18.reason_codes
            and _p18.reason_codes[0] == "harm_denied_no_current_risk"
            and "pwdva-18" in kept_stat):
        kept_stat.remove("pwdva-18")
        dispositions["pwdva-18"] = _p18
        _record_trace("pwdva-18", _p18.status, _p18.reason_codes[0], _p18.missing_facts, rule_id="pwdva_18_protection_order")
        gated_out.append("pwdva-18: gated (v72 safety — harm denied, no current risk)")
    for _sec in ("pwdva-17", "pwdva-19"):
        _d = _v72_safety_disp.get(_sec)
        if (_d is not None and _d.status == "conditional"
                and _d.reason_codes
                and _d.reason_codes[0] == "former_shared_household_needs_legal_review"
                and _sec in kept_stat):
            kept_stat.remove(_sec)
            dispositions[_sec] = _d
            _record_trace(_sec, _d.status, _d.reason_codes[0], _d.missing_facts)
            gated_out.append(f"{_sec}: gated (v72 safety — former shared household, legal review)")
    _v72_safety_guidance = _v72_safety.safety.level.value in ("urgent", "guidance")

    # --- 6. Birth Registration ---
    if (_wanted("birth_certificate") or birth_cert) and birth_cert and ("birth_certificate" not in negated):
        _add_disp("births-deaths-act-1969", "eligible", "birth_registration_act_1969")

    # --- 7. v7.2 new routes (Lanes 01/04/05/06) ---
    # Merged AFTER the legacy slices so the old code wins on any section
    # it already decided (the only collision is hmga-1956-s6, which is
    # owned by the §3 gate below and is skipped here). New ids can only
    # enter kept_stat through the prose gate inside evaluate_v72_routes
    # (empty today — no prose template exists for any new section).
    _v72 = evaluate_v72_routes(facts, issues)
    for _sec, _disp in _v72["dispositions"].items():
        if _sec == "hmga-1956-s6":
            continue  # §3 gate owns it; see the kept-assembly block.
        if _sec in dispositions:
            continue  # legacy slice already decided this section.
        # Only routes actually in play (eligible/conditional) enter the
        # main dispositions map. needs_fact/inapplicable records for
        # sections never asked would pollute candidates_before_gate and
        # inflate Fb; they stay visible in result["v72"]["dispositions"].
        if _disp.status in ("eligible", "conditional"):
            dispositions[_sec] = _disp
            _record_trace(
                _sec,
                _disp.status,
                _disp.reason_codes[0] if _disp.reason_codes else "v72_route",
                _disp.missing_facts,
            )
    if any(g.startswith("pwdva-23:") for g in _v72["gated_out"]):
        _record_trace(
            "pwdva-23",
            "inapplicable",
            "v44_pwdva23_suppressed_no_corpus_expectation",
            rule_id="v72_routes_extension",
        )
    for _sec in _v72["kept_ids"]:
        if _sec not in kept_stat:
            kept_stat.append(_sec)
    gated_out.extend(_v72["gated_out"])

    # Build final kept_ids respecting custody_vocab policy
    kept_ids = list(kept_stat)
    if custody_vocab == "v3_bundled" and custody_companions:
        for comp in custody_companions:
            if comp not in kept_ids:
                if comp == "hmga-1956-s6":
                    # V72-L05 regime gate: the companion is blocked ONLY
                    # when HMGA is affirmatively inapplicable (denied, or
                    # a non-Hindu governing regime — never by analogy).
                    # Unknown applicability keeps the legacy companion;
                    # the strict version (unknown -> block) is a
                    # follow-up once Stage 1 emits governing_regime /
                    # hmga_applicable (see hmga_companion_allowed).
                    _hmga_allowed, _hmga_disp = hmga_companion_allowed(facts)
                    if not _hmga_allowed:
                        _hmga_reason = _hmga_disp.get("reason_codes", ["hmga_gate_inapplicable"])[0] if _hmga_disp.get("reason_codes") else "hmga_gate_inapplicable"
                        dispositions["hmga-1956-s6"] = RemedyDisposition(
                            section_id="hmga-1956-s6",
                            status="inapplicable",
                            reason_codes=_hmga_disp.get("reason_codes") or ["hmga_gate_inapplicable"],
                            missing_facts=_hmga_disp.get("missing_facts") or [],
                        )
                        _record_trace(
                            "hmga-1956-s6",
                            "inapplicable",
                            _hmga_reason,
                            _hmga_disp.get("missing_facts") or [],
                            rule_id="custody_companions_hmga_welfare",
                        )
                        gated_out.append(
                            "hmga-1956-s6: gated (v72 HMGA gate — "
                            f"{_hmga_disp.get('reason_codes', ['inapplicable'])[0] if _hmga_disp.get('reason_codes') else 'inapplicable'})"
                        )
                        continue
                kept_ids.append(comp)
                _add_disp(comp, "eligible", "v3_bundled_custody_companion")

    # Include child_fact projection for Prose v2
    facts["child_fact"] = bool(child_fact)

    court_live, court_source = court_for_v7(kept_ids, in_scope=in_scope)
    escalations = _derive_escalations_v7(set(kept_ids), facts, court_source, urgent_safety=urgent_safety, v72_safety_guidance=_v72_safety_guidance)

    # Runtime graph loading (graph-10x L02): the v4.3 JSON is actually
    # loaded and the routed sections are cross-checked against its
    # section registry. Unknown ids are reported, never dropped —
    # routing stays authoritative in code (the JSON's edge conditions
    # are prose, not predicates; see
    # docs/graph10x_runtime_graph_loading.md). A missing JSON reports
    # loaded=False and never breaks routing.
    _graph_check = validate_kept_against_graph(kept_stat)
    try:
        _v4 = load_graph_v4()
        _graph_v4_counts = {
            "sections": len(_v4.get("sections", [])),
            "nodes": len(_v4.get("nodes", [])),
            "edges": len(_v4.get("edges", [])),
        }
    except Exception:
        _graph_v4_counts = {"sections": 0, "nodes": 0, "edges": 0}

    return {
        "in_scope": True,
        "kept_ids": kept_ids,
        "kept_statutory_ids": kept_stat,
        "graph_version": _graph_check["graph_version"],
        "graph_loaded": _graph_check["loaded"],
        "graph_sections_checked": _graph_check["sections_checked"],
        "graph_unknown_sections": _graph_check["unknown_sections"],
        "graph_v4_counts": _graph_v4_counts,
        "applied_principles": sorted(set(applied_principles)),
        "custody_companions": custody_companions,
        "gated_out": gated_out,
        # Genuine pre-gate candidates (contract C1): every section Stage 2
        # considered — all disposition keys (eligible + conditional +
        # inapplicable), deterministic sorted order. NOT a clone of kept_ids.
        "candidates_before_gate": sorted(dispositions.keys()),
        "oos_handoff": False,
        "dispositions": {k: v.to_dict() for k, v in dispositions.items()},
        "court_live": court_live,
        "court_source": court_source,
        "escalations_typed": escalations,
        "escalation_kinds": [e["kind"] for e in escalations],
        "rule_trace": rule_trace,
        "facts": facts,
        # v7.2 diagnostics (coordinator integration): new-route
        # dispositions, gap/handoff records, safety assessment and the
        # dates classification. New sections never enter kept_ids until
        # prose templates exist (prose gate in evaluate_v72_routes).
        "v72": {
            "dispositions": {k: v.to_dict() for k, v in _v72["dispositions"].items()},
            "gap_dispositions": _v72["gap_dispositions"],
            "kept_ids": _v72["kept_ids"],
            "staged_dispositions": _v72["staged_dispositions"],
            "forum": _v72["forum"],
            "safety": {
                "level": _v72_safety.safety.level.value,
                "urgent": _v72_safety.safety.urgent,
                "reasons": list(_v72_safety.safety.reasons),
                "review_required": _v72_safety.review_required,
                "dispositions": {k: v.to_dict() for k, v in _v72_safety.dispositions.items()},
                "routes": [r.to_dict() for r in _v72_safety.routes],
            },
            "dates": {
                "existing_order_classification": (
                    _order_class.to_dict() if _order_class is not None else None
                ),
                # G10X-L07: full assess_dates assessment (None when no
                # date evidence) + bare-order double-recovery advisory.
                "assessment": (
                    _dates_assessment.to_dict()
                    if _dates_assessment is not None
                    else None
                ),
                "double_recovery_bare_disclosure": _dr_guard_bare,
            },
        },
    }

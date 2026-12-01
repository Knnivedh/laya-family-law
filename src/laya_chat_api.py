"""Local JSON interface for the evidence-only Indian family law intake."""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import re
from socket import timeout
from typing import Any

from .laya_family import assess as assess_maintenance
from .laya_family_evidence import OLD_ORDER, PRE_BNSS
from .laya_legal_authority import lookup_authority, route_authorities
from .laya_prose_v2 import prose_forbidden_check, render_prose
from .laya_legal_authority import lookup_authority
from .laya_prose_kn import prose_forbidden_check_kn, render_prose_kn
from .laya_prose_v2 import prose_forbidden_check, render_prose
from .laya_runtime import assess_turn, stage2_facts
from .laya_v73_statutes import EXPANDED_SECTION_METADATA, evaluate_v73_expanded, section_record_for_api
from .laya_schema_v71 import SessionState
from .laya_v7_graph import court_for_v7
from .laya_v7_schema import proved_true

MAX_BODY_BYTES = 64 * 1024
MAX_TURNS = 12
MAX_TEXT_LENGTH = 12000

ACT_SOURCES = {
    "hma": "https://www.indiacode.nic.in/bitstream/123456789/12232/1/the_hindu_marriage_act%2C_1955.pdf",
    "sma": "https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf",
    "pwdva": "https://www.indiacode.nic.in/bitstream/123456789/6845/1/domviolence.pdf",
    "bnss": "https://www.indiacode.nic.in/indiacode/handle/123456789/20099?view_type=browse",
    "bns": "https://www.indiacode.nic.in/bitstream/123456789/20062/1/a2023-45.pdf",
    "gwa": "https://www.indiacode.nic.in/bitstream/123456789/2318/1/189008.pdf",
    "births": "https://www.indiacode.nic.in/bitstream/123456789/1682/3/a1969-18.pdf",
    "muslim": "https://www.indiacode.nic.in/handle/123456789/2298",
    "christian": "https://www.indiacode.nic.in/handle/123456789/2280",
    "parsi": "https://www.indiacode.nic.in/handle/123456789/2476",
    "foreign": "https://www.indiacode.nic.in/handle/123456789/1520",
    "jj_act": "https://cara.wcd.gov.in/",
    "senior_citizens": "https://www.indiacode.nic.in/bitstream/123456789/6831/1/maintenance_and_welfare_of_parents_and_senior_citizens_act%2C_2007.pdf",
}

HMA_QUESTION = {
    "id": "hma_applicable",
    "text": "Is your marriage governed by the Hindu Marriage Act? If you are unsure, check your marriage certificate or ask a lawyer.",
}
SMA_REGISTERED_QUESTION = {
    "id": "sma_registered_governs",
    "text": "Both Hindu rituals and Special Marriage Act registration were mentioned. Was the marriage registered or solemnized under the Special Marriage Act?",
}
SENIOR_CITIZENS_QUESTION = {
    "id": "senior_citizens_election",
    "text": "Section 12 of the Maintenance and Welfare of Parents and Senior Citizens Act, 2007 bars parallel claims under both that Act and BNSS Section 144. Have you elected only one forum?",
}

_QUOTED = re.compile(r'"[^"]*"|“[^”]*”|‘[^’]*’')
_UNCERTAIN_ACT = re.compile(
    r"\b(?:if|suppose|maybe|might|probably|assuming|possibly|not sure|"
    r"whether|do not know|don['’]t know|not)\b", re.I,
)
_MARRIAGE_ACT = re.compile(
    r"\b(?:"
    r"we (?:got |were |are )?married under"
    r"|(?:we\s+|later\s+|also\s+)?registered (?:our|my|the) marriage under"
    r"|(?:our|my) marriage (?:was |is )?(?:solemni[sz]ed|registered|governed) under"
    r"|(?:our|my) marriage certificate (?:says|names|cites|states|lists)"
    r"|(?:mutual\s+divorce|divorce|registry\s+marriage|married|registered)\s+(?:under|via|follow(?:s|ing)?)"
    r")\s+(?:the\s+)?(Hindu|Special)\s+Marriage\s+Act\b",
    re.I,
)


_PERSONAL_LAW_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("muslim", re.compile(
        r"\b(?:muslim\s+(?:marriage|personal\s+law|divorce|women\s+act)|nikah|mehr|mahr|iddat|talaq(?:-e-\w+)?|khula|dissolution\s+of\s+muslim\s+marriages)\b",
        re.I,
    )),
    ("christian", re.compile(
        r"\b(?:christian\s+marriage|indian\s+divorce\s+act|divorce\s+act,?\s*1869|church\s+marriage)\b",
        re.I,
    )),
    ("parsi", re.compile(
        r"\b(?:parsi\s+(?:marriage|divorce|personal\s+law)|parsi\s+marriage\s+and\s+divorce\s+act)\b",
        re.I,
    )),
    ("foreign", re.compile(
        r"\b(?:foreign\s+marriage\s+act)\b",
        re.I,
    )),
)
_ADOPTION_RE = re.compile(
    r"\b(?:adopt(?:ion|ing)?\s+(?:order|a\s+child|the\s+child|under\s+jj)|cara\s+adoption|district\s+magistrate\s+adoption|step-?parent\s+adoption)\b",
    re.I,
)
_SENIOR_CITIZENS_RE = re.compile(
    r"\b(?:senior\s+citizens?\s+act|maintenance\s+and\s+welfare\s+of\s+parents|maintenance\s+tribunal)\b",
    re.I,
)
# G10X-L07: BNSS s.531 and BNS s.358 are SEPARATE savings provisions and
# must never be merged into one flag (the old single
# _PRE_JULY_2024_SAVINGS_RE did exactly that: a bare "before 1 July 2024"
# matched both a proceeding and an offence, and one combined note cited
# both sections for either). BNSS s.531 saves PENDING PROCEEDINGS
# instituted under the CrPC, 1973; BNS s.358 saves OFFENCES committed
# before commencement, dealt with under the IPC, 1860. A bare date with
# neither a proceeding nor an offence marker matches NEITHER — it is a
# clarification question, not a savings claim.
_PRE_JULY_2024_PROCEEDING_RE = re.compile(
    r"\b(?:pre-?bnss\s+(?:case|application|proceeding)|"
    r"(?:crpc|cr\.?\s*p\.?\s*c\.?)\s*(?:section|sec\.?|s\.?|§)?\s*125\b[^.!?;]{0,25}\b(?:pending|filed\s+(?:before|in\s+202[0-3]))|"
    r"(?:case|proceeding|application)\s+(?:filed|instituted|pending)\s+(?:before|prior\s+to)\s+(?:1\s+)?july\s+2024|"
    r"(?:filed|instituted)\s+(?:before|prior\s+to)\s+(?:1\s+)?july\s+2024)\b",
    re.I,
)
_PRE_JULY_2024_OFFENCE_RE = re.compile(
    r"\b(?:pre-?bns\s+offence|"
    r"ipc\s*(?:section|sec\.?|s\.?|§)?\s*406\b|"
    r"offence\s+committed\s+(?:before|prior\s+to)\s+(?:1\s+)?july\s+2024)\b",
    re.I,
)
_RBD_DELAYED_RE = re.compile(
    r"\b(?:delay(?:ed)?\s+registration|after\s+(?:one|1)\s+year|years?\s+late|late\s+birth\s+(?:entry|registration|certificate)|unregistered\s+birth)\b",
    re.I,
)
_RBD_CORRECTION_RE = re.compile(
    r"\b(?:correct(?:ion|ing)?\s+(?:the\s+)?(?:name|date\s+of\s+birth|spelling|entry|error)|wrong\s+(?:name|date\s+of\s+birth|spelling)|rectif(?:y|ication))\b",
    re.I,
)


def _declared_marriage_acts(text: str) -> set[str]:
    """Read explicit own-marriage statements without inferring a law from identity."""
    text = _QUOTED.sub(" ", text)
    acts = set()
    for clause in re.split(r"[,.;!?\n]+", text):
        if not _UNCERTAIN_ACT.search(clause):
            acts.update("hma" if match.lower() == "hindu" else "sma"
                        for match in _MARRIAGE_ACT.findall(clause))
    return acts


def _declared_other_personal_laws(text: str) -> set[str]:
    """Read explicit non-HMA/non-SMA marriage-regime statements."""
    cleaned = _QUOTED.sub(" ", text)
    laws: set[str] = set()
    for clause in re.split(r"[,.;!?\n]+", cleaned):
        if _UNCERTAIN_ACT.search(clause):
            continue
        for law_id, pattern in _PERSONAL_LAW_PATTERNS:
            if pattern.search(clause):
                laws.add(law_id)
    return laws


def _statutory_advisories(text: str) -> dict[str, Any]:
    """Check statutory jurisdiction, election, and temporal savings rules."""
    cleaned = _QUOTED.sub(" ", text)
    rbd_mode: str | None = None
    if _RBD_CORRECTION_RE.search(cleaned):
        rbd_mode = "section_15_correction"
    elif _RBD_DELAYED_RE.search(cleaned):
        rbd_mode = "section_13_delayed_registration"
    return {
        "adoption_order": bool(_ADOPTION_RE.search(cleaned)),
        "senior_citizens_act": bool(_SENIOR_CITIZENS_RE.search(cleaned)),
        # Split savings flags (G10X-L07): proceeding-side BNSS s.531 and
        # offence-side BNS s.358 are reported separately. The combined
        # "pre_july_2024_savings" key is kept as the OR of the two for
        # backward compatibility with existing consumers/tests.
        "pre_july_2024_proceeding_savings": bool(_PRE_JULY_2024_PROCEEDING_RE.search(cleaned)),
        "pre_july_2024_offence_savings": bool(_PRE_JULY_2024_OFFENCE_RE.search(cleaned)),
        "pre_july_2024_savings": bool(
            _PRE_JULY_2024_PROCEEDING_RE.search(cleaned)
            or _PRE_JULY_2024_OFFENCE_RE.search(cleaned)
        ),
        "rbd_subroute": rbd_mode,
    }


class InvalidRequest(ValueError):
    pass


def _messages(payload: Any) -> list[tuple[str, dict[str, bool]]]:
    if not isinstance(payload, dict) or set(payload) != {"messages"}:
        raise InvalidRequest("Send a JSON object with a messages array.")
    messages = payload["messages"]
    if not isinstance(messages, list) or not 1 <= len(messages) <= MAX_TURNS:
        raise InvalidRequest(f"Send between 1 and {MAX_TURNS} user messages.")
    validated = []
    for item in messages:
        if not isinstance(item, dict) or set(item) - {"text", "answers"}:
            raise InvalidRequest("Each message accepts text and optional answers.")
        text = item.get("text")
        if (not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT_LENGTH
                or any(0xD800 <= ord(char) <= 0xDFFF for char in text)):
            raise InvalidRequest(f"Send nonempty Unicode text up to {MAX_TEXT_LENGTH} characters.")
        answers = item.get("answers", {})
        if not isinstance(answers, dict) or any(type(value) is not bool for value in answers.values()):
            raise InvalidRequest("Use true or false for answers to LAYA questions.")
        validated.append((text.strip(), answers))
    return validated


def _chat_result(
    result: dict[str, Any],
    hma_applicable: bool | None,
    *,
    dual_act_question: dict[str, str] | None = None,
    pending_hma_sections: list[str] | None = None,
) -> dict[str, Any]:
    if result["error"] or result["extractor_mode"] not in ("evidence", "classifier", "llm_hybrid"):
        raise RuntimeError("Assessment extractor runtime failed.")

    sections = result["kept_statutory_ids"]
    hma_unconfirmed = hma_applicable is not True and (
        any(sec.startswith("hma-") for sec in sections) or bool(pending_hma_sections)
    )
    questions = [
        {"id": q["fact_key"], "text": q["question"]}
        for q in result["pending_clarifications"]
    ]
    if dual_act_question is not None and hma_applicable is None:
        questions.insert(0, dual_act_question)
    elif hma_unconfirmed and hma_applicable is None:
        questions.insert(0, HMA_QUESTION)
    questions = questions[:2]

    safety = "safety" in result["escalation_kinds"]
    checked_prose = isinstance(result.get("prose"), str) and result.get("prose_fp_hits") == []
    deliverable = checked_prose and not hma_unconfirmed and bool(sections)
    if safety:
        status = "urgent"
    elif not result["in_scope"]:
        status = "out_of_scope"
    elif questions:
        status = "needs_clarification"
    elif deliverable:
        status = "assessment"
    else:
        status = "needs_review"

    dispositions = result["dispositions"]
    def _prov_url(sec: str) -> str | None:
        direct = ACT_SOURCES.get(sec.partition("-")[0])
        if direct:
            return direct
        auth = lookup_authority(sec) or {}
        return auth.get("official_text_url") or auth.get("source_url")

    provisions = [
        {
            "id": sec,
            "source_url": _prov_url(sec),
            "reason_codes": (
                dispositions[sec]["reason_codes"]
                if sec in dispositions
                else ["v73_expanded_statutory_route"]
            ),
        }
        for sec in sections if checked_prose and (not hma_unconfirmed or not sec.startswith("hma-"))
    ]
    return {
        "status": status,
        "turn": result["turn_id"],
        "language": result["lang"],
        "extractor": result["extractor_mode"],
        "provisions": provisions,
        "forums": result["court_live"] if deliverable else [],
        "escalations": result["escalation_kinds"],
        "questions": questions,
        "answer": result["prose"] if deliverable else None,
        "safety_message": (
            "If you or a child are in immediate danger, contact local emergency services now."
            if safety else None
        ),
    }


def _without_hma_routes(result: dict[str, Any], state: SessionState) -> dict[str, Any]:
    """Re-render still-eligible routes after HMA applicability is ruled out."""
    original_sections = result["kept_statutory_ids"]
    sections = [section for section in original_sections if not section.startswith("hma-")]
    if not sections or sections == original_sections or result["error"] or not result["in_scope"]:
        return result

    kept_ids = [section for section in result["kept_ids"] if not section.startswith("hma-")]
    forums, court_source = court_for_v7(sections, in_scope=True)
    route_dependent = {
        "custody": {"gwa-1890"},
        "quantum": {"bnss-144", "pwdva-20"},
    }
    kinds = [
        kind for kind in result["escalation_kinds"]
        if kind not in route_dependent or route_dependent[kind].intersection(kept_ids)
    ]
    projected = {
        **result,
        "kept_ids": kept_ids,
        "kept_statutory_ids": sections,
        "court_live": forums,
        "court_source": court_source,
        "escalation_kinds": kinds,
        "escalations_typed": [
            item for item in result["escalations_typed"] if item["kind"] in kinds
        ],
        "pending_clarifications": [
            q for q in result["pending_clarifications"]
            if q["fact_key"] not in {"proceeding_pending_hma", "being_filed"}
        ],
    }
    facts = stage2_facts(state)
    facts["child_fact"] = any(proved_true(facts, key) for key in (
        "child_fact", "custody_claim", "birth_cert_asked", "child_maintenance_only",
    ))
    rendered = render_prose(projected, facts)
    prose = rendered["prose"]
    dropped = [sec for sec in original_sections if sec not in sections]
    hits, _ = prose_forbidden_check(prose, kept_ids, [*result["gated_out"], *dropped], facts)
    if rendered["status"] != "ok" or hits:
        return result
    projected.update(prose=prose, prose_fp_hits=hits)
    return projected


def _post_order_result(response: dict[str, Any], intake: dict[str, Any],
                       text: str, bnss_answer: bool | None, mixed: bool) -> None:
    """Replace general maintenance results with the narrower order assessment."""
    response.update(provisions=[], forums=[], questions=[], answer=None, escalations=[])
    if mixed:
        response.update(status="needs_review", review_reason="mixed_order_and_other_requests")
    elif bnss_answer is False or OLD_ORDER.search(text) or PRE_BNSS.search(text):
        response.update(status="needs_review", review_reason="issuing_statute_needs_review")
    elif intake["routes"]:
        routes = intake["routes"]
        response.update(
            status="assessment",
            provisions=[
                {"id": r["id"], "source_url": r["url"], "reason_codes": r["because"]}
                for r in routes
            ],
            forums=list(dict.fromkeys(r["forum"] for r in routes)),
            answer="\n\n".join(
                " ".join([r["provision"] + ".", *r["requirements"], r["forum"]])
                for r in routes
            ),
        )
    else:
        response.update(
            status="needs_clarification",
            questions=[{
                "id": "bnss_order",
                "text": "Does the existing order itself cite section 144 of the BNSS, 2023?",
            }],
        )


def assess_conversation(payload: Any, *, extractor_mode: str = "auto") -> dict[str, Any]:
    """Replay user turns from the same matter and return the last assessment."""
    if extractor_mode not in ("auto", "classifier", "evidence", "llm_hybrid"):
        raise InvalidRequest("Unsupported server extractor_mode.")
    state = None
    hma_confirmation = None
    sma_registered_governs = None
    sma_confirmation = None
    senior_election = None
    senior_citizens_seen = False
    pre_2024_proceeding_seen = False
    pre_2024_offence_seen = False
    declared_acts: set[str] = set()
    declared_other_laws: set[str] = set()
    order_text = None
    bnss_answer = None
    offered: set[str] = set()
    accumulated_llm_meta: dict[str, Any] = {
        "statutory_signals": {},
        "explicit_signals": {},
        "keywords": [],
        "party_posture": "petitioner_seeking",
    }
    for text, answers in _messages(payload):
        if answers.keys() - offered:
            raise InvalidRequest("Answers must match question IDs from the preceding assessment.")
        confirmations = dict(answers)
        hma_confirmation = confirmations.pop("hma_applicable", hma_confirmation)
        sma_registered_governs = confirmations.pop("sma_registered_governs", sma_registered_governs)
        sma_confirmation = confirmations.pop("sma_applicable", sma_confirmation)
        senior_election = confirmations.pop("senior_citizens_election", senior_election)
        declared_acts.update(_declared_marriage_acts(text))
        declared_other_laws.update(_declared_other_personal_laws(text))
        turn_adv = _statutory_advisories(text)
        senior_citizens_seen = senior_citizens_seen or turn_adv["senior_citizens_act"]
        pre_2024_proceeding_seen = pre_2024_proceeding_seen or turn_adv["pre_july_2024_proceeding_savings"]
        pre_2024_offence_seen = pre_2024_offence_seen or turn_adv["pre_july_2024_offence_savings"]
        explicit_conflict = (
            (bool(declared_other_laws) and ("hma" in declared_acts or hma_confirmation is True))
            or ("sma" in declared_acts and hma_confirmation is True)
            or ("hma" in declared_acts and hma_confirmation is False)
        )
        dual_hma_sma = "hma" in declared_acts and "sma" in declared_acts and not explicit_conflict
        dual_act_pending = False
        act_conflict = explicit_conflict
        if dual_hma_sma:
            if sma_registered_governs is True or sma_confirmation is True:
                sma_declared = True
                hma_applicable: bool | None = False
            elif sma_registered_governs is False:
                sma_declared = False
                hma_applicable = True
            else:
                sma_declared = False
                hma_applicable = None
                dual_act_pending = True
        else:
            sma_declared = ("sma" in declared_acts or sma_confirmation is True) and not act_conflict
            hma_applicable = hma_confirmation
            if act_conflict or sma_declared:
                hma_applicable = False
            elif "hma" in declared_acts:
                hma_applicable = True
        other_law_declared = bool(declared_other_laws) and not act_conflict
        if other_law_declared:
            hma_applicable = False

        effective_other_laws = set(declared_other_laws)
        result, state = assess_turn(
            state, text, confirmations=confirmations, mode=extractor_mode, device="auto",
            vocab_profile="brutal_primary",
            judicial_separation_act="sma" if sma_declared else "hma",
            strict_pwdva=True,
        )

        # Respect grounded Stage-1 governing_act when text regexes left Act open
        gov_ev = state.active_facts.get("governing_act")
        gov_conf_ev = state.active_facts.get("governing_act_confirmed")
        if (
            gov_ev is not None
            and gov_ev.status == "supported"
            and gov_ev.source not in ("default", "classifier_bridge_default")
            and not explicit_conflict
            and hma_confirmation is None
            and sma_registered_governs is None
            and sma_confirmation is None
        ):
            gov_val = str(gov_ev.value).strip().lower()
            gov_norm = "foreign" if gov_val == "foreign-marriage" else gov_val
            if gov_norm == "sma":
                sma_declared = True
                hma_applicable = False
                dual_act_pending = False
            elif gov_norm in ("muslim", "christian", "parsi", "foreign"):
                effective_other_laws.add(gov_norm)
                other_law_declared = True
                hma_applicable = False
                dual_act_pending = False
            elif gov_norm == "hma" and hma_applicable is None and gov_conf_ev is not None and gov_conf_ev.status == "supported":
                hma_applicable = True

        cur_meta = result.get("llm_metadata") or {}
        if cur_meta:
            accumulated_llm_meta["statutory_signals"].update(cur_meta.get("statutory_signals") or {})
            for ek, ev in (cur_meta.get("explicit_signals") or {}).items():
                if ev:
                    accumulated_llm_meta["explicit_signals"][ek] = ev
            if cur_meta.get("party_posture") and cur_meta.get("party_posture") != "petitioner_seeking":
                accumulated_llm_meta["party_posture"] = cur_meta["party_posture"]
            for kw in cur_meta.get("keywords") or []:
                if kw not in accumulated_llm_meta["keywords"]:
                    accumulated_llm_meta["keywords"].append(kw)

        pending_hma_v73: list[str] = []
        delivery_result = result
        if extractor_mode == "llm_hybrid" and result.get("in_scope") and not result.get("error"):
            v73 = evaluate_v73_expanded(
                issues=state.active_issues,
                facts=state.active_facts,
                stage2_out=result,
                llm_meta=accumulated_llm_meta,
                confirmed_hma=hma_applicable,
                confirmed_sma=sma_declared,
            )
            pending_hma_v73 = list(v73.get("pending_hma_sections") or [])
            prune = set(v73.get("prune_sections") or set())
            extras = [s for s in (v73.get("extra_sections") or []) if s not in result["kept_statutory_ids"]]
            if prune or extras:
                new_stat = [s for s in result["kept_statutory_ids"] if s not in prune] + extras
                new_kept = [s for s in result["kept_ids"] if s not in prune] + [s for s in extras if s not in result["kept_ids"]]
                new_disps = dict(result.get("dispositions") or {})
                for sid in extras:
                    if sid not in new_disps:
                        rec_meta = section_record_for_api(sid)
                        new_disps[sid] = {
                            "section_id": sid,
                            "status": "eligible",
                            "reason_codes": ["v73_expanded_statutory_route"],
                            "forum": rec_meta.get("court"),
                            "forum_authority": rec_meta.get("authority"),
                        }
                new_courts = list(result.get("court_live") or [])
                for sid in extras:
                    c_name = section_record_for_api(sid).get("court")
                    if c_name and c_name != "Competent Court" and c_name not in new_courts:
                        new_courts.append(c_name)
                if "ESCALATE" in " ".join(new_courts) and len(new_courts) > 1:
                    new_courts = [c for c in new_courts if not str(c).startswith("ESCALATE")]
                plain_facts = stage2_facts(state)
                prose_rec = {
                    **result,
                    "kept_ids": new_kept,
                    "kept_statutory_ids": new_stat,
                    "court_live": new_courts,
                    "court_source": "v73_expanded" if new_courts else result.get("court_source"),
                    "dispositions": new_disps,
                    "facts": plain_facts,
                }
                if result.get("lang") == "kn":
                    rendered = render_prose_kn(prose_rec, plain_facts)
                    fp_hits, _qflags = prose_forbidden_check_kn(rendered["prose"], new_kept, [], plain_facts)
                else:
                    rendered = render_prose(prose_rec, plain_facts)
                    fp_hits, _qflags = prose_forbidden_check(rendered["prose"], new_kept, [], plain_facts)
                if rendered.get("status") == "ok" and not fp_hits:
                    delivery_result = {
                        **prose_rec,
                        "prose": rendered["prose"],
                        "prose_fp_hits": fp_hits,
                    }

        hma_kept = any(sec.startswith("hma-") for sec in delivery_result["kept_statutory_ids"]) or bool(pending_hma_v73)
        stripped_hma = bool(hma_kept and hma_applicable is False and not act_conflict)
        if stripped_hma:
            delivery_result = _without_hma_routes(delivery_result, state)
        response = _chat_result(
            delivery_result,
            hma_applicable,
            dual_act_question=SMA_REGISTERED_QUESTION if (dual_act_pending and hma_kept) else None,
            pending_hma_sections=pending_hma_v73,
        )
        delivered_ids = {p["id"] for p in response["provisions"]}
        sma_delivered = any(pid.startswith("sma-") for pid in delivered_ids)
        if stripped_hma and not sma_delivered:
            response["review_reason"] = "remaining_marriage_relief_needs_review"
        if hma_kept or other_law_declared or sma_declared:
            if response["status"] == "needs_review" and act_conflict:
                response["review_reason"] = "conflicting_governing_marriage_law"
            elif response["status"] == "needs_review" and sma_declared and not sma_delivered:
                response["review_reason"] = "unsupported_sma_relief"
            elif other_law_declared:
                response["personal_law_regimes"] = sorted(effective_other_laws)
                response["statutory_sources"] = [ACT_SOURCES[k] for k in sorted(effective_other_laws) if k in ACT_SOURCES]
                if response["status"] == "needs_review":
                    response["review_reason"] = "unsupported_personal_marriage_law"

        # Surface active v7.2 gap handoffs and conditional routes cleanly (additive fields)
        gap_disps = (result.get("v72") or {}).get("gap_dispositions") or {}
        active_gaps = [
            {
                "id": gid,
                "forum": g.get("forum"),
                "authority": g.get("forum_authority"),
                "handoff": g.get("handoff"),
                "reason_codes": g.get("reason_codes", []),
            }
            for gid, g in gap_disps.items()
            if isinstance(g, dict) and g.get("status") == "gap_handoff"
        ]
        if active_gaps:
            response["gap_handoffs"] = active_gaps
        cond_routes = []
        seen_cond: set[str] = set()
        for source_map in (result.get("dispositions") or {}, (result.get("v72") or {}).get("dispositions") or {}):
            for sec, disp in source_map.items():
                if sec in delivered_ids or sec in seen_cond:
                    continue
                status_val = disp.get("status") if isinstance(disp, dict) else getattr(disp, "status", None)
                missing_val = list(
                    (disp.get("missing_facts") if isinstance(disp, dict) else getattr(disp, "missing_facts", ())) or ()
                )
                reason_vals = list(
                    (disp.get("reason_codes") if isinstance(disp, dict) else getattr(disp, "reason_codes", ())) or ()
                )
                if status_val == "conditional" and missing_val:
                    seen_cond.add(sec)
                    cond_routes.append({
                        "id": sec,
                        "status": status_val,
                        "missing_facts": missing_val,
                        "reason_codes": reason_vals,
                    })
        if cond_routes:
            response["conditional_routes"] = cond_routes

        # The maintenance intake verifies the issuing law from the user's text
        # and separates post-order actions from an initial support application.
        if response["status"] != "out_of_scope" and not turn_adv["adoption_order"]:
            intake = assess_maintenance(text, lambda _: {})
            facts = intake["facts"]
            if any(facts.get(key, {}).get("value") == "yes" for key in ("recover", "vary")):
                order_text = text
                bnss_answer = None
            bnss_answer = confirmations.get("bnss_order", bnss_answer)
            maintenance = state.active_issues.get("maintenance")
            if maintenance is not None and maintenance.intent == "denied":
                order_text = None
            if order_text is not None:
                if response["status"] == "urgent":
                    response.update(provisions=[], forums=[], questions=[], answer=None,
                                    review_reason="urgent_order_review")
                else:
                    confirmed = {} if bnss_answer is None else {"bnss_order": bnss_answer}
                    if order_text != text or confirmed:
                        intake = assess_maintenance(order_text, lambda _: {}, confirmed)
                    mixed = any(
                        key not in {"maintenance", "procedure"} and issue.intent == "requested"
                        for key, issue in state.active_issues.items()
                    ) or any(
                        intake["facts"].get(key, {}).get("value") == "yes"
                        for key in ("new_support", "interim", "permanent")
                    )
                    _post_order_result(response, intake, order_text, bnss_answer, mixed)

        if turn_adv["adoption_order"]:
            response.update(
                status="needs_review",
                provisions=[],
                forums=["District Magistrate"],
                questions=[],
                answer=None,
                review_reason="adoption_district_magistrate_jurisdiction",
                statutory_note="Under the Juvenile Justice (Care and Protection of Children) Act, 2015 s.61 (as amended 2021), adoption orders lie before the District Magistrate rather than the Family or Civil Court.",
                statutory_sources=[ACT_SOURCES["jj_act"]],
            )
        else:
            if senior_citizens_seen and any(p["id"] == "bnss-144" for p in response["provisions"]):
                if senior_election is not True:
                    questions = list(response["questions"])
                    if all(q["id"] != SENIOR_CITIZENS_QUESTION["id"] for q in questions):
                        questions.insert(0, SENIOR_CITIZENS_QUESTION)
                    response["questions"] = questions[:2]
                    if response["status"] == "assessment":
                        response["status"] = "needs_clarification"
                        response["answer"] = None
                        response["provisions"] = []
                        response["forums"] = []
                    response["review_reason"] = "senior_citizens_election_required"
                    response["statutory_sources"] = [ACT_SOURCES["senior_citizens"]]
            # G10X-L07: split savings notes — each provision is cited
            # ONLY for its own side. A proceeding gets BNSS s.531, an
            # offence gets BNS s.358; when both fire, both sentences
            # appear, never one merged sentence citing both sections
            # for both. The combined flag stays as the OR for compat.
            if pre_2024_proceeding_seen or pre_2024_offence_seen:
                response["pre_july_2024_savings"] = True
                notes: list[str] = []
                if pre_2024_proceeding_seen:
                    response["pre_july_2024_proceeding_savings"] = True
                    notes.append(
                        "A proceeding instituted before 1 July 2024 and pending at commencement continues under the CrPC, 1973 (BNSS s.531 savings)."
                    )
                if pre_2024_offence_seen:
                    response["pre_july_2024_offence_savings"] = True
                    notes.append(
                        "An offence committed before 1 July 2024 continues to be dealt with under the IPC, 1860 (BNS s.358 savings)."
                    )
                response["statutory_note"] = " ".join(notes)
            if turn_adv["rbd_subroute"]:
                for prov in response["provisions"]:
                    if prov["id"] == "births-deaths-act-1969":
                        prov["subroute"] = turn_adv["rbd_subroute"]
                        prov["statutory_note"] = (
                            "RBD Act 1969 s.15 covers correction/cancellation by Registrar inquiry."
                            if turn_adv["rbd_subroute"] == "section_15_correction"
                            else "RBD Act 1969 s.13(3) requires a First-Class Magistrate order for delayed registration after one year."
                        )
        offered = {q["id"] for q in response["questions"]}
    for provision in response["provisions"]:
        references = route_authorities(provision["id"])
        if references:
            provision["authority_refs"] = references
    return response


class _ChatHandler(BaseHTTPRequestHandler):
    timeout = 5
    extractor_mode = "auto"
    # Resolved once at startup by make_server(); None on a bare handler.
    resolved_extractor: str | None = None
    resolved_checkpoint: dict[str, Any] | None = None

    def log_message(self, format: str, *args: Any) -> None:
        # Request paths and bodies may contain private case details.
        pass

    def _active_extractor_name(self) -> str:
        if self.resolved_extractor is not None:
            return self.resolved_extractor
        if self.extractor_mode == "llm_hybrid":
            return "llm_hybrid"
        if self.extractor_mode == "auto":
            try:
                from .laya_integrated import checkpoint_exists
                if checkpoint_exists():
                    return "classifier"
            except Exception:
                pass
        return "evidence"

    def _request_extractor_mode(self) -> str:
        if self.extractor_mode == "llm_hybrid":
            return "llm_hybrid"
        active = self._active_extractor_name()
        if active == "evidence":
            return "evidence"
        if self.extractor_mode == "auto":
            return "auto"
        return active

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path == "/health":
            payload: dict[str, Any] = {
                "status": "ok",
                "extractor": self._active_extractor_name(),
                "api_version": "1",
            }
            if self.resolved_checkpoint:
                payload["checkpoint"] = self.resolved_checkpoint
            self._json(200, payload)
        elif self.path.startswith("/v1/authority/"):
            identifier = self.path.removeprefix("/v1/authority/")
            try:
                authority = lookup_authority(identifier)
            except (OSError, ValueError, KeyError):
                self._json(503, {"error": "authority_catalog_unavailable"})
                return
            if authority is None:
                self._json(404, {"error": "authority_not_found"})
            else:
                self._json(200, authority)
        else:
            self._json(404, {"error": "not_found"})

    def do_POST(self) -> None:
        if self.path != "/v1/assess":
            self._json(404, {"error": "not_found"})
            return
        if self.headers.get_content_type() != "application/json":
            self._json(415, {"error": "expected_application_json"})
            return
        lengths = self.headers.get_all("Content-Length", [])
        if (len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit()
                or len(lengths[0]) > 10 or "Transfer-Encoding" in self.headers):
            self._json(400, {"error": "invalid_content_length"})
            return
        size = int(lengths[0])
        if size > MAX_BODY_BYTES:
            # Drain buffered payload bytes up to a cap so Windows loopback sockets
            # do not reset (WinError 10053) before the client reads the 413 response.
            to_drain = min(size, MAX_BODY_BYTES + 16384)
            try:
                while to_drain > 0:
                    chunk = self.rfile.read(min(8192, to_drain))
                    if not chunk:
                        break
                    to_drain -= len(chunk)
            except Exception:
                pass
            self.close_connection = True
            self._json(413, {"error": "payload_too_large"})
            return
        try:
            body = self.rfile.read(size)
            if len(body) != size:
                raise InvalidRequest("Incomplete request body.")
            result = assess_conversation(
                json.loads(body.decode("utf-8")),
                # Serve the backend resolved ONCE at startup: if startup fell back
                # to "evidence", never retry broken checkpoints per request; if
                # "auto" resolved to a loaded classifier, keep "auto" hybrid mode.
                extractor_mode=self._request_extractor_mode(),
            )
        except (InvalidRequest, UnicodeError, json.JSONDecodeError, RecursionError, timeout):
            self._json(400, {"error": "invalid_request"})
        except Exception:
            self._json(503, {"error": "assessment_unavailable"})
        else:
            self._json(200, result)


def _checkpoint_info(checkpoint_path) -> dict[str, Any]:
    """Describe the resolved classifier checkpoint (hashed once, at startup)."""
    import hashlib
    from pathlib import Path
    p = Path(checkpoint_path)
    info: dict[str, Any] = {"path": str(p)}
    try:
        h = hashlib.sha256()
        with p.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 22), b""):
                h.update(chunk)
        info["sha256"] = h.hexdigest()
    except OSError:
        pass
    cfg = p.parent / "config.json"
    if cfg.is_file():
        try:
            cfg_data = json.loads(cfg.read_text(encoding="utf-8"))
            info["model_type"] = cfg_data.get("model_type")
            info["architectures"] = cfg_data.get("architectures")
        except (OSError, json.JSONDecodeError):
            pass
    thr = p.parent / "thresholds.json"
    if thr.is_file():
        info["thresholds"] = thr.name
    return info


def resolve_backend(extractor_mode: str) -> tuple[str, dict[str, Any] | None]:
    """Resolve the configured backend ONCE at startup.

    Returns ``(resolved_name, checkpoint_info)`` where resolved_name is
    ``"classifier"`` (trained v7.1 MuRIL hybrid, pre-warmed and validated) or
    ``"evidence"`` (zero-model CPU). ``auto`` means classifier-when-checkpoint-
    loads-else-evidence; explicit ``classifier`` without a working checkpoint
    raises SystemExit with an actionable message instead of silently degrading.
    """
    if extractor_mode == "evidence":
        return "evidence", None
    if extractor_mode not in ("auto", "classifier", "llm_hybrid"):
        raise ValueError(f"unknown extractor_mode {extractor_mode!r}; "
                         "expected 'auto', 'classifier', 'llm_hybrid' or 'evidence'")
    try:
        from .laya_integrated import checkpoint_exists, _load_classifier, resolve_checkpoint
    except Exception:
        # Broken optional dependency must never kill auto/evidence serving.
        if extractor_mode == "classifier":
            raise SystemExit("classifier mode requested but src.laya_integrated "
                             "could not be imported (torch/transformers missing?)")
        return ("llm_hybrid", None) if extractor_mode == "llm_hybrid" else ("evidence", None)
    if not checkpoint_exists():
        if extractor_mode == "classifier":
            raise SystemExit(
                "classifier mode requested but no trained checkpoint was found at "
                f"{resolve_checkpoint(None)}. Download the v7.1-classifier release "
                "assets (see docs/trained-checkpoints.md), reassemble model.pt, "
                "verify its sha256, and place it with config.json + thresholds.json; "
                "or start with --mode auto (falls back to CPU evidence) or "
                "--mode evidence."
            )
        return ("llm_hybrid", None) if extractor_mode == "llm_hybrid" else ("evidence", None)
    ckpt = resolve_checkpoint(None)
    try:
        _load_classifier(ckpt)  # pre-warm once; inference failures still 503 per-request
    except Exception as exc:
        if extractor_mode == "classifier":
            raise SystemExit(f"classifier checkpoint at {ckpt} failed to load: {exc}")
        return ("llm_hybrid", None) if extractor_mode == "llm_hybrid" else ("evidence", None)
    return ("llm_hybrid" if extractor_mode == "llm_hybrid" else "classifier"), _checkpoint_info(ckpt)


def make_server(port: int = 8765, *, extractor_mode: str = "auto",
                _resolved: tuple[str, dict[str, Any] | None] | None = None) -> HTTPServer:
    resolved, ckpt_info = _resolved if _resolved is not None else resolve_backend(extractor_mode)
    handler_cls = type(
        "_ConfiguredChatHandler",
        (_ChatHandler,),
        {
            "extractor_mode": extractor_mode,
            "resolved_extractor": resolved,
            "resolved_checkpoint": ckpt_info,
        },
    )
    return HTTPServer(("127.0.0.1", port), handler_cls)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--mode", choices=("auto", "classifier", "evidence", "llm_hybrid"), default="auto")
    args = parser.parse_args()
    resolved, ckpt_info = resolve_backend(args.mode)  # resolve once, at startup
    with make_server(args.port, extractor_mode=args.mode,
                     _resolved=(resolved, ckpt_info)) as server:
        print(f"LAYA listening on http://127.0.0.1:{server.server_port} "
              f"(mode={args.mode}, resolved={resolved})", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

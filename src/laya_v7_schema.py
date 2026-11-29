"""Typed Stage 0/1/2 schema and scorer-isolated contracts for LAYA v7."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

FactStatus = Literal["supported", "denied", "unknown", "conflicting"]
IssueIntent = Literal["requested", "incidental", "denied", "uncertain"]
DispositionStatus = Literal["eligible", "conditional", "needs_fact", "inapplicable"]
ModalityTime = Literal["present", "past", "future", "hypothetical", "quoted", "general"]

FACT_STATUSES = ("supported", "denied", "unknown", "conflicting")
ISSUE_INTENTS = ("requested", "incidental", "denied", "uncertain")
DISPOSITION_STATUSES = ("eligible", "conditional", "needs_fact", "inapplicable")
ESCALATION_KINDS = (
    "quantum",
    "custody",
    "residence",
    "safety",
    "recovery",
    "demand",
    "procedure",
    "court",
    "fact",
)


@dataclass
class TextSpan:
    start: int
    end: int
    text: str

    def to_dict(self) -> dict[str, Any]:
        return {"start": self.start, "end": self.end, "text": self.text}


@dataclass
class IssueEvidence:
    issue: str
    intent: IssueIntent = "uncertain"
    source: str = "model"
    confidence: float = 0.0
    span: TextSpan | None = None
    turn: int = 0

    def to_dict(self) -> dict[str, Any]:
        out = {
            "issue": self.issue,
            "intent": self.intent,
            "source": self.source,
            "confidence": round(float(self.confidence), 4),
            "turn": self.turn,
        }
        if self.span is not None:
            out["span"] = self.span.to_dict()
        return out


@dataclass
class FactEvidence:
    key: str
    status: FactStatus = "unknown"
    value: Any = None
    subject: str = "unknown"
    beneficiary: str = "unknown"
    modality_time: ModalityTime = "present"
    source: str = "default"
    confidence: float = 0.0
    span: TextSpan | None = None
    turn: int = 0

    @property
    def is_supported(self) -> bool:
        return self.status == "supported"

    @property
    def is_denied(self) -> bool:
        return self.status == "denied"

    def to_dict(self) -> dict[str, Any]:
        out = {
            "key": self.key,
            "status": self.status,
            "value": self.value,
            "subject": self.subject,
            "beneficiary": self.beneficiary,
            "modality_time": self.modality_time,
            "source": self.source,
            "confidence": round(float(self.confidence), 4),
            "turn": self.turn,
        }
        if self.span is not None:
            out["span"] = self.span.to_dict()
        return out


@dataclass
class RemedyDisposition:
    section_id: str
    status: DispositionStatus
    reason_codes: list[str] = field(default_factory=list)
    missing_facts: list[str] = field(default_factory=list)
    forum: str | None = None
    forum_authority: str | None = None
    applied_principles: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def proved_true(facts: dict[str, Any], key: str, default: bool = False) -> bool:
    """Strict three-valued -> bool projection: NEVER treats 'unknown'/'no' strings as True."""
    if key not in facts:
        return default
    val = facts[key]
    if isinstance(val, FactEvidence):
        return val.status == "supported" and (val.value is not False)
    if isinstance(val, dict) and "status" in val:
        return val.get("status") == "supported" and (val.get("value") is not False)
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    if isinstance(val, str):
        norm = val.strip().lower()
        return norm in {"true", "yes", "1", "supported"}
    return False


def fact_value(facts: dict[str, Any], key: str, default: Any = None) -> Any:
    """Extract canonical tri-state value (`True`, `False`, `None`) or enum string safely."""
    if key not in facts:
        return default
    val = facts[key]
    if isinstance(val, FactEvidence):
        if val.status == "supported":
            return True if val.value is None else val.value
        if val.status == "denied":
            return False if val.value in (None, True) else val.value
        return default
    if isinstance(val, dict) and "status" in val:
        st = val.get("status")
        inner = val.get("value")
        if st == "supported":
            return True if inner is None else inner
        if st == "denied":
            return False if inner in (None, True) else inner
        return default
    if isinstance(val, str):
        norm = val.strip().lower()
        if norm in {"true", "yes", "1", "supported"}:
            return True
        if norm in {"false", "no", "0", "denied"}:
            return False
        if norm in {"", "unknown", "none", "null", "unclear", "conflicting"}:
            return default
    return val


def is_denied(facts: dict[str, Any], key: str) -> bool:
    if key not in facts:
        return False
    val = facts[key]
    if isinstance(val, FactEvidence):
        return val.status == "denied"
    if isinstance(val, dict) and "status" in val:
        return val.get("status") == "denied"
    if isinstance(val, bool):
        return val is False
    if isinstance(val, str):
        return val.strip().lower() in {"false", "no", "0", "denied"}
    return False


# --- Fact binding (graph-10x Lane 02) -------------------------------------
# A fact key alone does not say WHOSE fact it is: ``money_fact`` for the
# claimant herself and ``money_fact`` for her child, or a ``child_fact``
# about the claimant's child vs another person's child, used to merge
# silently into the same flat key. ``FactEvidence`` already carried
# ``subject`` / ``beneficiary`` fields (default ``"unknown"``) but no
# producer ever set them and no reader ever checked them.
#
# Convention (populated by ``src/laya_v7_evidence.py``):
#   subject     — the person the fact is about / the actor
#                 ("claimant", "child", "spouse", "parent", "in_laws",
#                 "third_party"; "unknown" = unscoped / not determined).
#   beneficiary — who benefits from the relief the fact supports
#                 ("claimant", "child", "parent"; "unknown" = unscoped).
# A value whose subject/beneficiary is "unknown" — and any legacy plain
# bool/str/int value, which predates binding — is UNSCOPED and matches
# every scoped read, so old callers keep working. Only an explicitly
# tagged fact is restricted to its person. That is the whole no-merge
# rule: a tagged fact can never satisfy a read for a different person.

FACT_SUBJECTS = ("claimant", "child", "spouse", "parent", "in_laws", "third_party", "unknown")
FACT_BENEFICIARIES = ("claimant", "child", "parent", "unknown")


def _binding_matches(val: Any, *, subject: str | None, beneficiary: str | None) -> bool:
    """True when a fact value's binding matches the requested person.

    Unscoped values (plain bool/str/int, or a FactEvidence/dict whose
    field is "unknown"/missing) match any request — backward compatible
    with every legacy caller. A concretely tagged value matches only
    its own person.
    """
    if isinstance(val, FactEvidence):
        if subject is not None and val.subject not in ("unknown", None) and val.subject != subject:
            return False
        if beneficiary is not None and val.beneficiary not in ("unknown", None) and val.beneficiary != beneficiary:
            return False
        return True
    if isinstance(val, dict) and "status" in val:
        if subject is not None:
            sub = val.get("subject", "unknown")
            if sub not in ("unknown", None) and sub != subject:
                return False
        if beneficiary is not None:
            ben = val.get("beneficiary", "unknown")
            if ben not in ("unknown", None) and ben != beneficiary:
                return False
        return True
    # Legacy plain values carry no binding: unscoped, match anything.
    return True


def fact_subject(facts: dict[str, Any], key: str) -> str | None:
    """The tagged subject of a fact, or None when absent/unscoped."""
    if key not in facts:
        return None
    val = facts[key]
    if isinstance(val, FactEvidence):
        return None if val.subject in ("unknown", None) else val.subject
    if isinstance(val, dict) and "status" in val:
        sub = val.get("subject", "unknown")
        return None if sub in ("unknown", None) else sub
    return None


def fact_beneficiary(facts: dict[str, Any], key: str) -> str | None:
    """The tagged beneficiary of a fact, or None when absent/unscoped."""
    if key not in facts:
        return None
    val = facts[key]
    if isinstance(val, FactEvidence):
        return None if val.beneficiary in ("unknown", None) else val.beneficiary
    if isinstance(val, dict) and "status" in val:
        ben = val.get("beneficiary", "unknown")
        return None if ben in ("unknown", None) else ben
    return None


def proved_true_for(facts: dict[str, Any], key: str, *, subject: str | None = None, beneficiary: str | None = None) -> bool:
    """Scoped ``proved_true``: True only when the fact is supported AND
    its binding matches the requested person.

    With no ``subject``/``beneficiary`` given this is exactly
    ``proved_true``. Unscoped (legacy / "unknown") values match any
    person; a tagged value matches only its own person. Use it wherever
    a gate is about one person's relief (e.g. the wife's own
    maintenance must not be satisfied by money tagged for the child).
    """
    if not proved_true(facts, key):
        return False
    return _binding_matches(facts[key], subject=subject, beneficiary=beneficiary)

"""Export live Stage 1 spans and Stage 2 rule_trace snapshots for the graph visualizer."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.laya_chat_api import assess_conversation  # noqa: E402
from src.laya_runtime import assess_turn  # noqa: E402
from src.laya_v7_evidence import extract_grounded_v7  # noqa: E402
from src.laya_v7_rules_registry import resolve_fact_producer  # noqa: E402
from src.laya_v7_schema import FactEvidence  # noqa: E402

DEFAULT_OUT = REPO_ROOT / "results" / "v44_visual_live_traces.json"

VISUAL_WALKTHROUGH_CASES: tuple[dict[str, Any], ...] = (
    {
        "label": "Monthly maintenance",
        "source_kind": "live_runtime_trace",
        "lines": (
            "My husband moved out last year and stopped paying monthly support.",
            "We are still married, and my wages do not cover my basic expenses.",
            "There is no marriage case pending. How can I ask for regular support now?",
        ),
    },
    {
        "label": "Protection order",
        "source_kind": "live_runtime_trace",
        "lines": (
            "My spouse has been sending me threatening messages after arguments at home.",
            "I still live in the house, and I need an order to stop the threats.",
            "I want protection right now. I am not asking for rent or a different place to live.",
        ),
    },
    {
        "label": "Clarifying a custody question",
        "source_kind": "guided_demonstration_with_live_trace",
        "lines": (
            "My spouse and I have separated, and we disagree about custody of our child.",
            "I want to know what rules the court would look at when deciding custody.",
            "Our child’s current living arrangement is unclear, and I have not provided the school details.",
        ),
    },
    {
        "label": "Locked out of the shared home",
        "source_kind": "live_runtime_trace",
        "lines": (
            "I was living with my husband in our shared home when he changed the locks.",
            "I have been locked out since yesterday, and my belongings are still inside.",
            "I want access to the home and a residence order so I can stay there.",
        ),
    },
    {
        "label": "Wedding jewellery retained",
        "source_kind": "guided_demonstration_with_live_trace",
        "lines": (
            "My family gave me wedding jewellery in my name, and I have the invoices.",
            "I entrusted it to my husband’s family. I asked for it back and they refused.",
            "A marriage case is pending. I want to ask about getting the jewellery back and making a complaint.",
        ),
    },
    {
        "label": "Mutual-consent divorce under SMA",
        "source_kind": "guided_demonstration_with_live_trace",
        "lines": (
            "We married under the Special Marriage Act and have lived apart for over a year.",
            "We both agree to end the marriage and want to file together.",
            "We have discussed our arrangements and want to know which section the joint request goes under.",
        ),
    },
)


def build_visual_traces() -> dict[str, Any]:
    """Run live Stage 1 + Stage 2 on each visualizer scenario and collect verified spans."""
    routes: dict[str, Any] = {}
    for item in VISUAL_WALKTHROUGH_CASES:
        question = " ".join(item["lines"])
        ev = extract_grounded_v7(question, strict_pwdva=True)
        runtime, _ = assess_turn(
            None,
            question,
            mode="evidence",
            strict_pwdva=True,
            vocab_profile="brutal_primary",
        )
        chat = assess_conversation({"messages": [{"text": question}]}, extractor_mode="evidence")
        spans: list[dict[str, Any]] = []
        for fact_key, fact in sorted((ev.get("facts") or {}).items()):
            if isinstance(fact, FactEvidence) and fact.span is not None:
                s = fact.span
                if question[s.start:s.end] != s.text:
                    raise ValueError(
                        f"Offset mismatch for {item['label']} {fact_key}: "
                        f"{question[s.start:s.end]!r} != {s.text!r}"
                    )
                spans.append({
                    "fact_key": fact_key,
                    "status": fact.status,
                    "producer": resolve_fact_producer(fact_key),
                    "start": s.start,
                    "end": s.end,
                    "text": s.text,
                })
        routes[item["label"]] = {
            "label": item["label"],
            "source_kind": item["source_kind"],
            "lines": list(item["lines"]),
            "question": question,
            "extractor_mode": runtime.get("extractor_mode"),
            "kept_statutory_ids": list(runtime.get("kept_statutory_ids") or []),
            "escalation_kinds": list(runtime.get("escalation_kinds") or []),
            "gated_out": list(runtime.get("gated_out") or []),
            "evidence_spans": spans,
            "rule_trace": list(runtime.get("rule_trace") or []),
            "chat_delivery": {
                "status": chat["status"],
                "section_ids": [item["id"] for item in chat["provisions"]],
            },
        }
    return {"schema_version": "1", "routes": routes}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    payload = build_visual_traces()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes((json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"wrote {args.out} ({len(payload['routes'])} trace scenarios)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

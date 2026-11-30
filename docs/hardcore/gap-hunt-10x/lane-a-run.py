"""Lane A runner: run each authored question through the live system harness.

Method (filed): tests/integrated_backtest.py scores only its four fixed suites
(validation / kaanoon / 16q / brutal) and has no one-off-question mode, so it
cannot run these questions. The harness itself scores by importing the
integrated runtime in-process and calling run_question() (contract C1).
This script does exactly that: src.laya_integrated.run_question(text,
mode='rule-based') once per question, on graph v4.3 (the live registry).
Classifier mode is not runnable on this VM: no torch installed and no
checkpoint exists (models/ absent), so mode='classifier'/'auto' would fall
back to rule-based anyway; rule-based is used explicitly and filed as such.
No sealed/test-bank path is opened. Nothing is modified.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent  # docs/hardcore/gap-hunt-10x -> repo root
sys.path.insert(0, str(REPO))

from src.laya_integrated import run_question  # noqa: E402

QFILE = REPO / "docs" / "hardcore" / "gap-hunt-10x" / "lane-a-questions.json"
OUT = REPO / "docs" / "hardcore" / "gap-hunt-10x" / "lane-a-run.json"

data = json.loads(QFILE.read_text())
qs = data["questions"]
rows = []
for q in qs:
    gold = sorted(q["gold"].keys())
    try:
        r = run_question(q["text"], mode="rule-based")
        got = sorted(r.get("sections") or [])
        err = r.get("error")
        prose = r.get("prose")
        extractor = r.get("extractor")
        fallback = r.get("fallback_reason")
        issues = {k: v.get("intent") for k, v in (r.get("issues") or {}).items()}
        facts = {k: v.get("status") for k, v in (r.get("facts") or {}).items()
                 if v.get("status") in ("supported", "denied")}
        trace = r.get("route_trace") or {}
    except Exception as e:  # noqa: BLE001
        got, err, prose, extractor, fallback, issues, facts, trace = [], f"{type(e).__name__}: {e}", None, None, None, {}, {}, {}
    gset, gotset = set(gold), set(got)
    tp, fp, fn = len(gset & gotset), len(gotset - gset), len(gset - gotset)
    rows.append({
        "id": q["id"], "angles": q["angles"],
        "gold": gold, "gold_reasons": q["gold"],
        "gold_note": q.get("gold_note", ""),
        "got": got, "tp": tp, "fp": fp, "fn": fn,
        "exact": gotset == gset,
        "missed": sorted(gset - gotset), "extra": sorted(gotset - gset),
        "silent": (len(got) == 0 and len(gold) > 0),
        "prose_present": bool(prose), "error": err,
        "extractor": extractor, "fallback_reason": fallback,
        "issues_requested": sorted(k for k, v in issues.items() if v == "requested"),
        "facts_supported": sorted(k for k, v in facts.items() if v == "supported"),
        "facts_denied": sorted(k for k, v in facts.items() if v == "denied"),
    })
    print(f"{q['id']}: exact={rows[-1]['exact']} tp={tp} fp={fp} fn={fn} got={got}", flush=True)

n = len(rows)
exact = sum(r["exact"] for r in rows)
TP = sum(r["tp"] for r in rows); FP = sum(r["fp"] for r in rows); FN = sum(r["fn"] for r in rows)
micro_p = TP / (TP + FP) if TP + FP else 0.0
micro_r = TP / (TP + FN) if TP + FN else 0.0
micro_f1 = 2 * micro_p * micro_r / (micro_p + micro_r) if micro_p + micro_r else 0.0
summary = {
    "n": n, "exact": exact, "exact_rate": exact / n,
    "tp": TP, "fp": FP, "fn": FN,
    "micro_precision": micro_p, "micro_recall": micro_r, "micro_f1": micro_f1,
    "silent": sum(r["silent"] for r in rows),
    "gold_total": sum(len(r["gold"]) for r in rows),
    "errors": sum(1 for r in rows if r["error"]),
    "prose_missing": sum(1 for r in rows if not r["prose_present"]),
}
print(json.dumps(summary, indent=2))
OUT.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2))
print("wrote", OUT)

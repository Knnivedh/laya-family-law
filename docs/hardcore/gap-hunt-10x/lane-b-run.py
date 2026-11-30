"""Lane B runner: every authored question through contract C1 run_question (mode=rule-based).

The fixed-suite harness tests/integrated_backtest.py has no one-off mode (suites are
fixed: validation/kaanoon/16q/brutal), so one-off questions go through the exact
function that harness imports and calls once per question: src/laya_integrated.run_question.
Mode rule-based is the only runnable mode on this VM: no torch, no checkpoint at
models/v71-classifier/best/model.pt (verified absent), so classifier/auto-neural
cannot run here. --self-test of the harness was run separately and PASSED.
"""
import json, sys
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent.parent.parent.parent  # laya-v71-work
sys.path.insert(0, str(ROOT / "src"))
from laya_integrated import run_question  # noqa: E402

HERE = Path(__file__).resolve().parent
qs = []
dec = json.JSONDecoder()
for part in ("lane-b-questions-part1.json", "lane-b-questions-part2.json"):
    txt = (HERE / part).read_text(encoding="utf-8")
    idx = 0
    while idx < len(txt.strip()):
        d, end = dec.raw_decode(txt, idx)
        qs.extend(d["questions"])
        idx = end
assert len(qs) == 40, len(qs)

rows = []
for q in qs:
    r = run_question(q["text"], mode="rule-based")
    gold = sorted(q["gold"])
    got = sorted(r["sections"])
    gs, ts = set(gold), set(got)
    supported = sorted(k for k, v in r["facts"].items() if isinstance(v, dict) and v.get("status") == "supported")
    issues_on = sorted(k for k, v in r["issues"].items() if isinstance(v, dict) and v.get("intent") not in ("uncertain", None) and v.get("confidence", 0) > 0)
    rows.append({
        "id": q["id"], "language": q["language"], "parallel": q.get("parallel"),
        "text": q["text"], "gold": gold, "got": got,
        "tp": sorted(gs & ts), "fp": sorted(ts - gs), "fn": sorted(gs - ts),
        "exact": gs == ts, "silent": len(got) == 0,
        "welfare_principle_emitted": "welfare-principle" in ts,
        "supported_facts": supported, "issues_detected": issues_on,
        "detected_language": r["language"], "extractor": r["extractor"],
        "fallback_reason": r["fallback_reason"], "prose_present": r["prose"] is not None,
        "escalations": r["escalations"], "latency_ms": r["latency_ms"],
        "route_trace": r.get("route_trace", {}),
    })
    print(f"{q['id']} [{q['language']}] exact={gs==ts} silent={len(got)==0} got={got} fn={sorted(gs-ts)} fp={sorted(ts-gs)} facts={supported}")

out = HERE / "lane-b-results.json"
out.write_text(json.dumps({"mode": "rule-based", "entry": "src/laya_integrated.run_question",
    "n": len(rows), "rows": rows}, indent=1, ensure_ascii=False), encoding="utf-8")

def stats(sub, label):
    n = len(sub); ex = sum(r["exact"] for r in sub); sil = sum(r["silent"] for r in sub)
    tp = sum(len(r["tp"]) for r in sub); fp = sum(len(r["fp"]) for r in sub); fn = sum(len(r["fn"]) for r in sub)
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2*p*rc/(p+rc) if p+rc else 0.0
    print(f"{label}: n={n} exact={ex}/{n} ({ex/n:.1%}) silent={sil}/{n} micro-P={p:.3f} micro-R={rc:.3f} micro-F1={f1:.3f} TP={tp} FP={fp} FN={fn}")
    return {"n": n, "exact": ex, "silent": sil, "tp": tp, "fp": fp, "fn": fn, "P": round(p,4), "R": round(rc,4), "F1": round(f1,4)}

print("="*60)
all_stats = {"overall": stats(rows, "OVERALL")}
for lang in ("kn", "kn_roman", "en"):
    all_stats[lang] = stats([r for r in rows if r["language"] == lang], lang.upper())
# per-section recall on gold
print("--- per-section gold recall (overall) ---")
sec = defaultdict(lambda: [0, 0])
for r in rows:
    for s in r["gold"]:
        sec[s][1] += 1
        if s in r["tp"]:
            sec[s][0] += 1
for s in sorted(sec, key=lambda s: -sec[s][1]):
    print(f"{s}: {sec[s][0]}/{sec[s][1]}")
# FP frequency
print("--- FP frequency ---")
print(Counter(f for r in rows for f in r["fp"]))
print("--- supported-fact frequency (non-empty only) ---")
print(Counter(f for r in rows for f in r["supported_facts"]))
(HERE / "lane-b-stats.json").write_text(json.dumps(all_stats, indent=1), encoding="utf-8")

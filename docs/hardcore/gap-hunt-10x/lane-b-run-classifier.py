"""Lane B (40 questions) through the CLASSIFIER — GPU-only driver.

Same questions, same scoring as lane-b-run.py (rule-based), but through
contract C1 `src/laya_integrated.run_question` with mode="classifier"
(STRICT: a missing checkpoint raises FileNotFoundError; mode="auto" must
NOT be used here — it silently falls back to rule-based and would
re-measure rule-based numbers as "classifier" numbers).

BLOCKED on this VM (2026-11-30, Fix Lane 1): no torch
(`import torch` -> ModuleNotFoundError) and no checkpoint — `models/`
does not exist. Verified live: run_question(mode="classifier") raises
FileNotFoundError for models/v71-classifier/best/model.pt, and
mode="auto" falls back to rule-based with fallback_reason set.

Run on Kaggle/Colab AFTER a training run has produced a checkpoint:

    python3 docs/hardcore/gap-hunt-10x/lane-b-run-classifier.py \
        --checkpoint models/v71-classifier-hardcore-full/best/model.pt

To measure the Run #1 (mmBERT) checkpoint instead, pass
`--checkpoint models/v71-classifier/best/model.pt`.

Outputs (same directory):
  lane-b-results-classifier.json  — one row per question, mode="classifier"
  lane-b-stats-classifier.json    — overall + per-language exact/silent/P/R/F1

The driver asserts every row actually used the classifier
(extractor == "classifier", fallback_reason is None) and exits non-zero
otherwise, so a silent rule-based fallback can never be filed as a
classifier measurement.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent  # laya-v71-work
sys.path.insert(0, str(ROOT / "src"))
from laya_integrated import run_question  # noqa: E402

HERE = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", required=True,
                    help="path to a trained model.pt (e.g. "
                    "models/v71-classifier-hardcore-full/best/model.pt)")
    ap.add_argument("--out-prefix", default="lane-b-results-classifier",
                    help="output stem (default: lane-b-results-classifier)")
    args = ap.parse_args()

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
        # STRICT classifier mode: raises FileNotFoundError if the
        # checkpoint is missing, RuntimeError if it cannot load.
        r = run_question(q["text"], mode="classifier",
                         checkpoint=args.checkpoint)
        if r["extractor"] != "classifier" or r["fallback_reason"] is not None:
            print(f"FAIL: {q['id']} did not use the classifier "
                  f"(extractor={r['extractor']}, "
                  f"fallback_reason={r['fallback_reason']})",
                  file=sys.stderr)
            return 2
        gold = sorted(q["gold"])
        got = sorted(r["sections"])
        gs, ts = set(gold), set(got)
        supported = sorted(
            k for k, v in r["facts"].items()
            if isinstance(v, dict) and v.get("status") == "supported")
        issues_on = sorted(
            k for k, v in r["issues"].items()
            if isinstance(v, dict)
            and v.get("intent") not in ("uncertain", None)
            and v.get("confidence", 0) > 0)
        rows.append({
            "id": q["id"], "language": q["language"],
            "parallel": q.get("parallel"),
            "text": q["text"], "gold": gold, "got": got,
            "tp": sorted(gs & ts), "fp": sorted(ts - gs),
            "fn": sorted(gs - ts),
            "exact": gs == ts, "silent": len(got) == 0,
            "welfare_principle_emitted": "welfare-principle" in ts,
            "supported_facts": supported, "issues_detected": issues_on,
            "detected_language": r["language"], "extractor": r["extractor"],
            "checkpoint": str(r["checkpoint"]),
            "fallback_reason": r["fallback_reason"],
            "prose_present": r["prose"] is not None,
            "escalations": r["escalations"], "latency_ms": r["latency_ms"],
            "route_trace": r.get("route_trace", {}),
        })
        print(f"{q['id']} [{q['language']}] exact={gs == ts} "
              f"silent={len(got) == 0} got={got} "
              f"fn={sorted(gs - ts)} fp={sorted(ts - gs)} "
              f"facts={supported}")

    out = HERE / f"{args.out_prefix}.json"
    out.write_text(json.dumps(
        {"mode": "classifier", "checkpoint": args.checkpoint,
         "entry": "src/laya_integrated.run_question",
         "n": len(rows), "rows": rows},
        indent=1, ensure_ascii=False), encoding="utf-8")

    def stats(sub, label):
        n = len(sub)
        ex = sum(r["exact"] for r in sub)
        sil = sum(r["silent"] for r in sub)
        tp = sum(len(r["tp"]) for r in sub)
        fp = sum(len(r["fp"]) for r in sub)
        fn = sum(len(r["fn"]) for r in sub)
        p = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * p * rc / (p + rc) if p + rc else 0.0
        print(f"{label}: n={n} exact={ex}/{n} ({ex / n:.1%}) "
              f"silent={sil}/{n} micro-P={p:.3f} micro-R={rc:.3f} "
              f"micro-F1={f1:.3f} TP={tp} FP={fp} FN={fn}")
        return {"n": n, "exact": ex, "silent": sil, "tp": tp, "fp": fp,
                "fn": fn, "P": round(p, 4), "R": round(rc, 4),
                "F1": round(f1, 4)}

    print("=" * 60)
    all_stats = {"overall": stats(rows, "OVERALL")}
    for lang in ("kn", "kn_roman", "en"):
        all_stats[lang] = stats(
            [r for r in rows if r["language"] == lang], lang.upper())
    print("--- per-section gold recall (overall) ---")
    sec = defaultdict(lambda: [0, 0])
    for r in rows:
        for s in r["gold"]:
            sec[s][1] += 1
            if s in r["tp"]:
                sec[s][0] += 1
    for s in sorted(sec, key=lambda s: -sec[s][1]):
        print(f"{s}: {sec[s][0]}/{sec[s][1]}")
    print("--- FP frequency ---")
    print(Counter(f for r in rows for f in r["fp"]))
    (HERE / f"{args.out_prefix.replace('results', 'stats')}.json").write_text(
        json.dumps(all_stats, indent=1), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

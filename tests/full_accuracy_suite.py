#!/usr/bin/env python3
"""Full accuracy suite — every metric, end-to-end, one provenance-stamped report.

Runs on CPU evidence mode (zero-model) by default; pass --mode auto/classifier
with a checkpoint for the neural paths. Suites:
  16q (ground-truth-v2-hma27-A.json), brutal-230 (frozen bank),
  validation-500 (synthetic_v7_1/validation.jsonl),
  grouped_dev-498 (synthetic_v7_1_balanced/grouped_dev.jsonl),
  kaanoon-28 (real user text, heldout.jsonl),
  v8-dev-617 (synthetic_v8/dev.jsonl; oracle-on-gold AND end-to-end),
  chat-http smoke (live server, N requests, HTTP errors + p95 latency).

Per suite: n, exact, exact_rate, micro-P/R/F1 (tp/fp/fn), silent, court,
escalation bool/kinds, Fb (pre-gate candidates), Fp (prose forbidden hits),
latency mean/max. Writes results/full_accuracy_suite-<mode>.json with git
head/dirty, command, mode, device and sha256 of every frozen input.

Run from the repo root:
  python3 -X utf8 -m tests.full_accuracy_suite --mode evidence --device cpu
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_head() -> tuple[str, bool]:
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
                          capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain"], cwd=REPO_ROOT,
                                capture_output=True, text=True).stdout.strip())
    return head, dirty


def micro(pred_sets, gold_sets):
    tp = fp = fn = 0
    for p, g in zip(pred_sets, gold_sets):
        tp += len(p & g); fp += len(p - g); fn += len(g - p)
    p_ = tp / (tp + fp) if tp + fp else 1.0
    r_ = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * p_ * r_ / (p_ + r_) if p_ + r_ else 0.0
    return {"micro_p": round(p_, 4), "micro_r": round(r_, 4),
            "micro_f1": round(f1, 4), "tp": tp, "fp": fp, "fn": fn}


def score_bank(questions, mode, device, custody_vocab):
    """assess_v7 over a frozen bank; returns per-question records + metrics."""
    from src.laya_v7 import assess_v7
    rows = []
    for q in questions:
        t0 = time.perf_counter()
        r = assess_v7(q["question"], locale=q.get("language"), mode=mode,
                      device=device, custody_vocab=custody_vocab, with_prose=True)
        ms = (time.perf_counter() - t0) * 1000
        gold = set(q.get("gt_ids") or q.get("gt_sections") or [])
        pred = set(r["kept_ids"])
        rows.append({
            "id": q["id"], "gold": sorted(gold), "pred": sorted(pred),
            "exact": pred == gold, "silent": not pred and bool(gold),
            "court_ok": (q.get("gt_court") in (r.get("court_live") or []))
                        if q.get("gt_court") else None,
            "esc_bool_ok": (bool(q.get("gt_escalates")) == bool(r["escalation_kinds"]))
                           if q.get("gt_escalates") is not None else None,
            "fp": len(r.get("prose_fp_hits") or []),
            "fb": len([c for c in r.get("candidates_before_gate") or []
                       if c not in pred]),
            "ms": round(ms, 1),
        })
    return rows


def bank_metrics(rows):
    n = len(rows)
    exact = sum(r["exact"] for r in rows)
    m = micro([set(r["pred"]) for r in rows], [set(r["gold"]) for r in rows])
    lat = [r["ms"] for r in rows]
    return {
        "n": n, "exact": exact, "exact_rate": round(exact / n, 4) if n else 0,
        **m, "silent": sum(r["silent"] for r in rows),
        "court_correct": sum(1 for r in rows if r["court_ok"]) if any(
            r["court_ok"] is not None for r in rows) else None,
        "esc_bool_correct": sum(1 for r in rows if r["esc_bool_ok"]) if any(
            r["esc_bool_ok"] is not None for r in rows) else None,
        "fp_total": sum(r["fp"] for r in rows), "fb_total": sum(r["fb"] for r in rows),
        "latency_ms_mean": round(sum(lat) / len(lat), 1) if lat else 0,
        "latency_ms_max": max(lat) if lat else 0,
    }


def corpus_oracle(path: Path):
    """Graph Stage 2 on gold issues/facts of a v7.1/v8 corpus file."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import ingest_v8
    from src.laya_v7_graph import evaluate_stage2_v7
    from src.laya_v7_schema import IssueEvidence
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        if isinstance(raw.get("facts"), list):  # v8
            kept, _status = ingest_v8.run_oracle_on_target(raw)
            gold = sorted(set(raw.get("expected_sections") or []))
            text = raw.get("question_text", "")
            lang = raw.get("language", "en")
            rid = raw["id"]
        else:  # v7.1 flat
            issues = {k: IssueEvidence(issue=k, intent=v if v in
                       ("requested", "incidental", "denied", "uncertain") else "uncertain",
                       source="gold", confidence=1.0)
                      for k, v in (raw.get("issues") or {}).items()}
            facts = dict(raw.get("facts") or {})
            for h, v in (raw.get("enums") or {}).items():
                facts[h] = v
            denied = {k for k, ev in issues.items() if ev.intent == "denied"}
            facts["negated_issues"] = set(denied)
            facts["denied_issues"] = set(denied)
            dec = evaluate_stage2_v7(issues, facts, custody_vocab="v3_bundled")
            kept = sorted(dec["kept_ids"])
            # v7.1 rows carry no expected_sections; oracle-on-gold has nothing to
            # compare against, so mark gold empty and skip exact (reported separately).
            gold = []
            text = raw.get("text", "")
            lang = raw.get("lang", "en")
            rid = raw.get("id", "?")
        rows.append({"id": rid, "lang": lang, "gold": gold, "pred": kept,
                     "exact": sorted(kept) == gold if gold else None})
    return rows


def corpus_e2e(path: Path, mode, device):
    """Full pipeline (extraction + graph) on a corpus of raw texts."""
    from src.laya_v7 import assess_v7
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        text = raw.get("question_text") or raw.get("text") or ""
        lang = raw.get("language") or raw.get("lang")
        gold = sorted(set(raw.get("expected_sections") or []))
        r = assess_v7(text, locale=lang, mode=mode, device=device,
                      custody_vocab="v3_bundled", with_prose=True)
        rows.append({"id": raw.get("id", "?"), "lang": lang, "gold": gold,
                     "pred": sorted(r["kept_ids"]),
                     "exact": sorted(r["kept_ids"]) == gold,
                     "fp": len(r.get("prose_fp_hits") or [])})
    return rows


def chat_smoke(mode: str, n_per_suite: int = 10):
    import threading
    from http.client import HTTPConnection
    from src.laya_chat_api import make_server
    srv = make_server(port=0, extractor_mode=mode)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    samples = []
    for bank in ("test-bank/brutal-bank-v1-frozen.json",
                 "data/kaanoon_eval/heldout.jsonl"):
        p = REPO_ROOT / bank
        if p.suffix == ".json":
            qs = [q["question"] for q in json.loads(p.read_text(encoding="utf-8"))["questions"]]
        else:
            qs = [json.loads(l)["text"] for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        samples += qs[:n_per_suite]
    errs = 0
    lat = []
    statuses = {}
    for q in samples:
        t0 = time.perf_counter()
        c = HTTPConnection("127.0.0.1", srv.server_port, timeout=30)
        try:
            c.request("POST", "/v1/assess", json.dumps({"messages": [{"text": q}]}),
                      {"Content-Type": "application/json"})
            resp = c.getresponse()
            body = json.loads(resp.read())
            if resp.status != 200:
                errs += 1
            statuses[body.get("status", "?")] = statuses.get(body.get("status", "?"), 0) + 1
            lat.append((time.perf_counter() - t0) * 1000)
        except Exception:
            errs += 1
        finally:
            c.close()
    srv.shutdown(); srv.server_close()
    lat.sort()
    return {"requests": len(samples), "http_errors": errs,
            "p50_ms": round(lat[len(lat) // 2], 1) if lat else 0,
            "p95_ms": round(lat[int(len(lat) * 0.95) - 1], 1) if lat else 0,
            "status_counts": statuses}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="evidence", choices=["evidence", "auto", "classifier"])
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    head, dirty = git_head()
    report = {
        "suite": "full_accuracy_suite",
        "git_head": head, "git_dirty": dirty,
        "command": "python3 -m tests.full_accuracy_suite " +
                   f"--mode {args.mode} --device {args.device}",
        "mode": args.mode, "device": args.device,
        "frozen_sha256": {
            "gt16": sha256_of(REPO_ROOT / "ground-truth/ground-truth-v2-hma27-A.json"),
            "brutal": sha256_of(REPO_ROOT / "test-bank/brutal-bank-v1-frozen.json"),
            "kaanoon_heldout": sha256_of(REPO_ROOT / "data/kaanoon_eval/heldout.jsonl"),
        },
        "results": {},
    }

    gt16 = json.loads((REPO_ROOT / "ground-truth/ground-truth-v2-hma27-A.json")
                      .read_text(encoding="utf-8"))["questions"]
    bank = json.loads((REPO_ROOT / "test-bank/brutal-bank-v1-frozen.json")
                      .read_text(encoding="utf-8"))["questions"]
    heldout = [json.loads(l) for l in (REPO_ROOT / "data/kaanoon_eval/heldout.jsonl")
               .read_text(encoding="utf-8").splitlines() if l.strip()]

    print(f"mode={args.mode} device={args.device} git={head[:8]}{' dirty' if dirty else ''}")
    for name, qs, vocab in (("16q", gt16, "v3_bundled"), ("brutal-230", bank, "statutory_primary")):
        rows = score_bank(qs, args.mode, args.device, vocab)
        report["results"][name] = {"metrics": bank_metrics(rows), "rows": rows}
        m = report["results"][name]["metrics"]
        print(f"  {name:12s} exact {m['exact']}/{m['n']} ({m['exact_rate']:.1%}) "
              f"micro-F1 {m['micro_f1']} silent {m['silent']} Fp {m['fp_total']} "
              f"lat {m['latency_ms_mean']}ms")

    # Kaanoon: real labels stored in the file
    kn_rows = score_bank([{"id": r["id"], "question": r["text"], "language": r.get("lang"),
                           "gt_sections": r.get("expected_sections") or []} for r in heldout],
                         args.mode, args.device, "v3_bundled")
    report["results"]["kaanoon-28"] = {"metrics": bank_metrics(kn_rows), "rows": kn_rows}
    m = report["results"]["kaanoon-28"]["metrics"]
    print(f"  {'kaanoon-28':12s} exact {m['exact']}/{m['n']} ({m['exact_rate']:.1%}) "
          f"micro-F1 {m['micro_f1']} silent {m['silent']} Fp {m['fp_total']}")

    # Synthetic corpora: oracle-on-gold (ceiling) + end-to-end where labels exist
    for name, rel in (("validation-500", "data/synthetic_v7_1/validation.jsonl"),
                      ("grouped_dev-498", "data/synthetic_v7_1_balanced/grouped_dev.jsonl"),
                      ("v8-dev-617", "data/synthetic_v8/dev.jsonl")):
        p = REPO_ROOT / rel
        if name == "v8-dev-617":
            rows_o = corpus_oracle(p)
            n = len(rows_o)
            exact = sum(1 for r in rows_o if r["exact"])
            m = micro([set(r["pred"]) for r in rows_o], [set(r["gold"]) for r in rows_o])
            rows_e = corpus_e2e(p, args.mode, args.device)
            exact_e = sum(1 for r in rows_e if r["exact"])
            m_e = micro([set(r["pred"]) for r in rows_e], [set(r["gold"]) for r in rows_e])
            report["results"][name] = {
                "oracle_on_gold": {"n": n, "exact": exact,
                                   "exact_rate": round(exact / n, 4), **m},
                "end_to_end": {"n": n, "exact": exact_e,
                               "exact_rate": round(exact_e / n, 4), **m_e,
                               "fp_total": sum(r["fp"] for r in rows_e)},
            }
            print(f"  {name:16s} oracle-gold {exact}/{n} ({exact/n:.1%}) "
                  f"e2e {exact_e}/{n} ({exact_e/n:.1%}) micro-F1 gold {m['micro_f1']}/e2e {m_e['micro_f1']}")
        else:
            rows_o = corpus_oracle(p)
            report["results"][name] = {"oracle_on_gold_rows": len(rows_o),
                                       "note": "v7.1 rows carry no expected_sections; "
                                               "end-to-end exact measured vs graph-on-gold is "
                                               "tautological for these — see v8-dev/kaanoon for real labels"}
            print(f"  {name:16s} loaded {len(rows_o)} rows (no stored labels; see v8-dev/kaanoon)")

    smoke = chat_smoke(args.mode)
    report["results"]["chat-http"] = smoke
    print(f"  {'chat-http':12s} {smoke['requests']} requests, {smoke['http_errors']} HTTP errors, "
          f"p50 {smoke['p50_ms']}ms p95 {smoke['p95_ms']}ms statuses={smoke['status_counts']}")

    out = Path(args.out) if args.out else REPO_ROOT / "results" / f"full_accuracy_suite-{args.mode}.json"
    out.write_bytes((json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
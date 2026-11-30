"""Silence diagnostic for LAYA (Lane 3).

Question it answers: when the system returns no sections on a dev record
that should have some, was it the THRESHOLDS (right argmax, prob below tau)
or the HEADS (wrong argmax — the model does not know)? Only the first kind
is a calibration problem; the second is a data/knowledge problem, and more
threshold tuning will not fix it.

Inputs (all read-only; this script FITS nothing):
  --dump-predictions  per-head probs on DEV, produced AFTER thresholds exist:
      python3 scripts/train_v71_classifier.py --eval-checkpoint <ckpt> \\
          --val-file data/synthetic_v8/dev.jsonl --device cuda \\
          --dump-predictions /tmp/dev-preds.jsonl
  --gold-file         data/synthetic_v8/dev.jsonl (id-set cross-check; the
                      gold labels used here ride inside the dump itself,
                      written by the train script's --dump-predictions step)
  --thresholds        the OOF thresholds.json (applied here for diagnosis only)

Dev is the SELECTION set (PG-3): using its predictions to *diagnose* silence
is legitimate evaluation. Thresholds are NEVER re-fit here — a threshold
change suggested by this output must go back through the OOF procedure
(scripts/verify_oof.py + scripts/calibrate_thresholds.py on train OOF).

Outputs (JSON to stdout / --out):
  * overall: dev n, silent rows (decoded no active issue AND no active fact
    while gold has >=1 active), silent rate.
  * per silent row: cause — threshold_caused (>=1 gold-active head had the
    CORRECT argmax below its tau), knowledge_caused (every gold-active head
    had a WRONG argmax), mixed.
  * per head: gold-active n, argmax-active n, decoded-active n,
    threshold-caused misses (correct argmax, prob < tau), knowledge misses
    (wrong argmax), gray-band share (gold-active records with prob in
    [tau, tau+0.15)).
  * flag rule (a head is named as a threshold suspect iff BOTH hold):
    threshold-caused misses >= 5% of its gold-active dev records AND >= 5
    records. Below that, the head is noise, not a threshold problem.

Pure python, no torch. Refuses sealed / test-bank paths by name.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ISSUE_ACTIVE = "requested"
FACT_ACTIVE = "supported"


def temper(probs, temp):
    if temp == 1.0:
        return dict(probs)
    logits = {k: math.log(max(v, 1e-12)) / temp for k, v in probs.items()}
    m = max(logits.values())
    exps = {k: math.exp(v - m) for k, v in logits.items()}
    s = sum(exps.values())
    return {k: v / s for k, v in exps.items()}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Diagnose silence on dev.")
    p.add_argument("--dump-predictions", required=True)
    p.add_argument("--gold-file", required=True)
    p.add_argument("--thresholds", required=True)
    p.add_argument("--out", default=None)
    args = p.parse_args(argv)
    for label, path in (("dump", args.dump_predictions), ("gold", args.gold_file)):
        if "sealed" in str(path).lower() or "test-bank" in str(path).lower():
            print(f"ERROR: refusing {label} path {path} (sealed/test-bank).",
                  file=sys.stderr)
            return 2
    rows = [json.loads(l) for l in Path(args.dump_predictions).read_text(
        encoding="utf-8").splitlines() if l.strip()]
    th = json.loads(Path(args.thresholds).read_text(encoding="utf-8"))
    gold = [json.loads(l) for l in Path(args.gold_file).read_text(
        encoding="utf-8").splitlines() if l.strip()]
    gold_by_id = {r["id"]: r for r in gold}
    if {r["id"] for r in rows} != set(gold_by_id):
        print("ERROR: dump ids != gold-file ids.", file=sys.stderr)
        return 2
    ti, tf = th["temperature_issue"], th["temperature_fact"]
    t0i, t0f = th["tau_0_issue"], th["tau_0_fact"]
    tau_i, tau_f = th.get("tau_issue", {}), th.get("tau_fact", {})

    stats: dict = defaultdict(lambda: {"gold_active_n": 0, "argmax_active_n": 0,
                                       "decoded_active_n": 0,
                                       "threshold_miss_n": 0,
                                       "knowledge_miss_n": 0,
                                       "gray_band_n": 0})
    silent_rows = []
    for r in rows:
        g = gold_by_id[r["id"]]
        # Gold-active heads come from the dump's embedded gold (same loader).
        decoded_any, gold_any = False, False
        thr_caused, know_caused = False, False
        for fam, key, gkey, active, temp, tau_d, tau0 in (
                ("issue", "pred_issues", "gold_issues", ISSUE_ACTIVE, ti, tau_i, t0i),
                ("fact", "pred_facts", "gold_facts", FACT_ACTIVE, tf, tau_f, t0f)):
            for name, probs in r[key].items():
                s = temper(probs, temp)
                best = max(s, key=lambda k: s[k])
                tau = tau_d.get(name, tau0)
                gold_active = r[gkey][name] == active
                st = stats[f"{fam}:{name}"]
                if gold_active:
                    gold_any = True
                    st["gold_active_n"] += 1
                    if s[active] >= tau:
                        st["gray_band_n"] += 1 if s[active] < tau + 0.15 else 0
                    if best == active:
                        st["argmax_active_n"] += 1
                        if s[best] >= tau:
                            st["decoded_active_n"] += 1
                            decoded_any = True
                        else:
                            st["threshold_miss_n"] += 1
                            thr_caused = True
                    else:
                        st["knowledge_miss_n"] += 1
                        know_caused = True
                elif best == active and s[best] >= tau:
                    st["decoded_active_n"] += 1
                    decoded_any = True
        if gold_any and not decoded_any:
            cause = ("threshold_caused" if thr_caused and not know_caused
                     else "knowledge_caused" if know_caused and not thr_caused
                     else "mixed")
            silent_rows.append({"id": r["id"], "cause": cause,
                                "lang": r.get("lang")})
    per_head = {}
    for name, st in sorted(stats.items()):
        n = st["gold_active_n"]
        per_head[name] = dict(st)
        per_head[name]["threshold_miss_rate"] = round(
            st["threshold_miss_n"] / n, 4) if n else 0.0
        per_head[name]["knowledge_miss_rate"] = round(
            st["knowledge_miss_n"] / n, 4) if n else 0.0
        per_head[name]["flagged_threshold_suspect"] = bool(
            n and st["threshold_miss_n"] >= 5
            and st["threshold_miss_n"] / n >= 0.05)
    causes = defaultdict(int)
    for s in silent_rows:
        causes[s["cause"]] += 1
    report = {
        "n_dev": len(rows),
        "silent_rows": len(silent_rows),
        "silent_rate": round(len(silent_rows) / len(rows), 4) if rows else 0.0,
        "silent_by_cause": dict(causes),
        "silent_row_ids": [s["id"] for s in silent_rows],
        "flagged_threshold_suspects": [k for k, v in per_head.items()
                                       if v["flagged_threshold_suspect"]],
        "per_head": per_head,
        "reading": ("If threshold_caused dominates, the OOF thresholds are "
                    "too high for real phrasing — re-check OOF tau per "
                    "flagged head (do NOT lower taus on dev). If "
                    "knowledge_caused dominates, thresholds are not the "
                    "problem — the heads need data, not tuning."),
    }
    print(json.dumps(report, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

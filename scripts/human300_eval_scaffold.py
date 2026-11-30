#!/usr/bin/env python3
"""Human-300 eval scaffold (Lane 6, 10x gap hunt) — DESIGN-TIME ONLY.

Minimal, stdlib-only validator + scorer for the Human-300 holdout.
It does NOT run any model, does NOT load any eval bank, and references
no test-bank path. Two modes:

  --validate <human300.jsonl>
      Check record schema (Appendix A of human-300-design.md) and report
      counts by language / stratum / issue / shape against the §2 quotas.
      Exit 0 = schema OK (quota shortfalls are reported, not fatal here —
      the lock audit in the design doc decides); 1 = schema errors;
      2 = file missing / not yet delivered.

  --score <human300.jsonl> <predictions.jsonl>
      Score a predictions file (one row per item: {"id": ..., "predicted_sections": [...]})
      into the §6.3 metrics and the §6.4 G5 gates. Exit 0 = all gates pass;
      1 = at least one gate fails; 2 = input problem (missing file, id mismatch).

The holdout does not exist yet: both modes exit 2 with a clear message
until data/human300/human300.jsonl is delivered. Nothing here invents
questions, gold labels, or scores.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

LANGS = ("en", "kn", "kn_roman")
STRATA = ("S1", "S2", "S3", "S4", "S5")
# §2.1 primary strata per language (n=100).
STRATUM_QUOTA = {"S1": 25, "S2": 35, "S3": 15, "S4": 15, "S5": 10}
GATE_EXACT_PER_LANG = 80          # G5-1: >=80/100 each language
GATE_MICRO_R = 0.90               # G5-3
GATE_MICRO_P = 0.92               # G5-3
GATE_SILENCE_MAX = 0.01           # G5-4: <=1.0% overall
GATE_EMPTY_FP_MAX = 0.05          # G5-5: <=5.0% on empty-gold items


def wilson_lower(k: int, n: int, z: float = 1.96) -> float:
    """Two-sided 95% Wilson score lower bound (design §1.1)."""
    if n == 0:
        return 0.0
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - margin) / denom


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"{path}:{i}: invalid JSON: {e}") from e
    return rows


def validate_records(rows: list[dict]) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_briefs: set[str] = set()
    for i, r in enumerate(rows):
        where = f"row {i} (id={r.get('id')!r})"
        for field in ("id", "lang", "text", "scenario_brief_id", "stratum",
                      "gold", "gold_status", "provenance"):
            if field not in r:
                errors.append(f"{where}: missing field {field!r}")
        if r.get("lang") not in LANGS:
            errors.append(f"{where}: bad lang {r.get('lang')!r}")
        if r.get("stratum") not in STRATA:
            errors.append(f"{where}: bad stratum {r.get('stratum')!r}")
        if not isinstance(r.get("text"), str) or not r["text"].strip():
            errors.append(f"{where}: empty text")
        if r.get("id") in seen_ids:
            errors.append(f"{where}: duplicate id")
        seen_ids.add(r.get("id"))
        if r.get("scenario_brief_id") in seen_briefs:
            errors.append(f"{where}: duplicate scenario_brief_id")
        seen_briefs.add(r.get("scenario_brief_id"))
        gold = r.get("gold") or {}
        if not isinstance(gold.get("expected_sections"), list):
            errors.append(f"{where}: gold.expected_sections must be a list")
        if gold.get("no_relief_sought") and gold.get("expected_sections"):
            errors.append(f"{where}: no_relief_sought with non-empty gold")
        if (gold.get("provenance") or {}).get("source") not in (None, "human_written"):
            # provenance lives at top level; gold must not carry a generator source
            errors.append(f"{where}: unexpected gold provenance")
        prov = r.get("provenance") or {}
        if prov.get("source") != "human_written":
            errors.append(f"{where}: provenance.source must be 'human_written'")
    return errors


def quota_report(rows: list[dict]) -> dict:
    by_lang: dict[str, Counter] = {lang: Counter() for lang in LANGS}
    by_lang_stratum: dict[str, Counter] = {lang: Counter() for lang in LANGS}
    issue_appearances: dict[str, Counter] = {lang: Counter() for lang in LANGS}
    shapes: dict[str, Counter] = {lang: Counter() for lang in LANGS}
    for r in rows:
        lang = r.get("lang")
        if lang not in LANGS:
            continue
        by_lang[lang]["n"] += 1
        by_lang_stratum[lang][r.get("stratum")] += 1
        for issue, val in ((r.get("gold") or {}).get("issues") or {}).items():
            if val == "requested":
                issue_appearances[lang][issue] += 1
        for s in r.get("shapes") or []:
            shapes[lang][s] += 1
    out: dict = {"n_total": len(rows), "per_language": {}}
    for lang in LANGS:
        shortfalls = {
            st: (by_lang_stratum[lang][st], q)
            for st, q in STRATUM_QUOTA.items()
            if by_lang_stratum[lang][st] < q
        }
        out["per_language"][lang] = {
            "n": by_lang[lang]["n"],
            "strata": dict(by_lang_stratum[lang]),
            "stratum_shortfalls_vs_quota": shortfalls,
            "issue_appearances": dict(issue_appearances[lang]),
            "shapes": dict(shapes[lang]),
        }
    return out


def score(rows: list[dict], preds: list[dict]) -> dict:
    by_id = {r["id"]: r for r in rows}
    pred_by_id: dict[str, set[str]] = {}
    for p in preds:
        pred_by_id[p["id"]] = set(p.get("predicted_sections") or [])
    missing = [r["id"] for r in rows if r["id"] not in pred_by_id]
    extra = [pid for pid in pred_by_id if pid not in by_id]
    if missing or extra:
        raise ValueError(
            f"prediction id mismatch: {len(missing)} holdout ids unscored, "
            f"{len(extra)} prediction ids not in holdout"
        )
    per_lang: dict[str, dict] = {}
    total = {"n": 0, "exact": 0, "tp": 0, "fp": 0, "fn": 0, "silent": 0}
    empty_n = empty_fp = 0
    sec_fn: Counter = Counter()
    sec_fp: Counter = Counter()
    for lang in LANGS:
        sub = [r for r in rows if r["lang"] == lang]
        st = {"n": len(sub), "exact": 0, "tp": 0, "fp": 0, "fn": 0, "silent": 0}
        for r in sub:
            exp = set((r.get("gold") or {}).get("expected_sections") or [])
            got = pred_by_id[r["id"]]
            st["tp"] += len(exp & got)
            st["fp"] += len(got - exp)
            st["fn"] += len(exp - got)
            if exp == got:
                st["exact"] += 1
            if exp and not got:
                st["silent"] += 1
            if not exp:
                empty_n += 1
                if got:
                    empty_fp += 1
            sec_fn.update(exp - got)
            sec_fp.update(got - exp)
        st["micro_p"] = st["tp"] / (st["tp"] + st["fp"]) if st["tp"] + st["fp"] else 0.0
        st["micro_r"] = st["tp"] / (st["tp"] + st["fn"]) if st["tp"] + st["fn"] else 0.0
        st["micro_f1"] = (
            2 * st["micro_p"] * st["micro_r"] / (st["micro_p"] + st["micro_r"])
            if st["micro_p"] + st["micro_r"] else 0.0
        )
        st["wilson_lower_95"] = wilson_lower(st["exact"], st["n"])
        per_lang[lang] = st
        for k in ("n", "exact", "tp", "fp", "fn", "silent"):
            total[k] += st[k]
    total["micro_p"] = total["tp"] / (total["tp"] + total["fp"]) if total["tp"] + total["fp"] else 0.0
    total["micro_r"] = total["tp"] / (total["tp"] + total["fn"]) if total["tp"] + total["fn"] else 0.0
    total["silence_rate"] = total["silent"] / total["n"] if total["n"] else 0.0
    total["empty_fp_rate"] = empty_fp / empty_n if empty_n else 0.0
    gates = {
        "G5-1_exact_per_language_ge_80": all(
            per_lang[lang]["exact"] >= GATE_EXACT_PER_LANG for lang in LANGS
        ),
        "G5-3_micro_r_ge_0.90_and_micro_p_ge_0.92": all(
            per_lang[lang]["micro_r"] >= GATE_MICRO_R
            and per_lang[lang]["micro_p"] >= GATE_MICRO_P
            for lang in LANGS
        ),
        "G5-4_silence_le_1pct": total["silence_rate"] <= GATE_SILENCE_MAX,
        "G5-5_empty_fp_le_5pct": total["empty_fp_rate"] <= GATE_EMPTY_FP_MAX,
    }
    gates["ALL"] = all(gates.values())
    return {
        "n": total["n"],
        "exact_overall": f"{total['exact']}/{total['n']}",
        "per_language": per_lang,
        "micro_p_overall": round(total["micro_p"], 4),
        "micro_r_overall": round(total["micro_r"], 4),
        "silence_rate": round(total["silence_rate"], 4),
        "empty_fp_rate": round(total["empty_fp_rate"], 4),
        "top_missed_sections": sec_fn.most_common(10),
        "top_extra_sections": sec_fp.most_common(10),
        "gates": gates,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--validate", metavar="HOLDOUT_JSONL")
    ap.add_argument("--score", nargs=2, metavar=("HOLDOUT_JSONL", "PREDICTIONS_JSONL"))
    args = ap.parse_args(argv)
    if not args.validate and not args.score:
        ap.error("specify --validate or --score")
    holdout = Path(args.validate or args.score[0])
    if not holdout.exists():
        print(f"Human-300 not yet delivered: {holdout} does not exist "
              f"(see docs/hardcore/gap-hunt-10x/human-300-design.md).", file=sys.stderr)
        return 2
    try:
        rows = load_jsonl(holdout)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    if args.validate:
        errors = validate_records(rows)
        report = quota_report(rows)
        print(json.dumps({"errors": errors, "quotas": report}, indent=1, ensure_ascii=False))
        return 1 if errors else 0
    pred_path = Path(args.score[1])
    if not pred_path.exists():
        print(f"predictions file not found: {pred_path}", file=sys.stderr)
        return 2
    try:
        preds = load_jsonl(pred_path)
        result = score(rows, preds)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1, ensure_ascii=False))
    return 0 if result["gates"]["ALL"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

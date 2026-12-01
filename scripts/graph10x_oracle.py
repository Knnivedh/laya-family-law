"""Graph-10x Lane 06 — graph-oracle gate (A2), graph-10x edition.

Measures GRAPH correctness independently of the classifier: Stage 2 alone
(``src/laya_v7_graph.evaluate_stage2_v7``) is run on GOLD Stage-1 inputs
and scored on exact section-set match. This is the companion to the
existing ``scripts/run_graph_oracle.py`` (Phase A gate A2), which this file
does NOT modify: the GG/GP/PG/PP configurations, the legacy-16Q degraded
mapping and the tautology rules are the same. What this script adds:

* ``--brutal`` — the Brutal-230 oracle status. The bank carries question
  text + independently adjudicated ``gt_sections`` but NO gold issues /
  facts / enums, so a GG oracle on Brutal-230 is BLOCKED (no gold Stage-1
  inputs exist). The script says so loudly and instead runs the PP
  configuration (evidence-mode extraction + Stage 2 vs ``gt_sections``),
  labelled PP — a graph+extraction number, never a graph-alone number.
* ``--legacy-16q`` — degraded GG on the 16-Q ground truth (legacy 8-key
  facts, no issues), recomputed against the CURRENT graph (v4.2), plus the
  PP evidence-mode number on the same 16 for the GG-vs-PP contrast.
* ``--kaanoon-gg-check`` — runs GG on the Kaanoon heldout's hand-annotated
  issues/facts against its ``expected_sections``. The expected result is
  28/28 BY CONSTRUCTION (``data/kaanoon_eval/build_heldout.py`` validates
  that expected_sections equal Stage-2 output on those labels). A 28/28
  here proves the harness wiring and proves the Kaanoon labels are
  graph-derived — it is NOT a graph-correctness result and must never be
  quoted as one. This is the measurement behind the Kaanoon
  correctness-vs-agreement separation (docs/graph10x_measurement.md).
* ``--gold`` — generic four-config oracle on an independently annotated
  gold file (records with issues/facts/enums/expected_sections). Refuses
  files without ``expected_sections`` (the synthetic corpus, including
  the new grouped v2 split, can never be gold: its expected sections
  would have to be derived by running the graph) and refuses to claim a
  pass on graph-derived provenance.

Exit codes: 0 = ran, findings printed (a GG 100% is a pass ONLY on
independent full gold); 1 = oracle ran and GG < 100% on independent gold
(a measured ceiling, or missing-input artefacts in degraded mode);
2 = usage error / no usable gold (incl. Brutal GG blocked — the PP number
is still printed before exiting 2); 3 = tautology / unverified provenance
— no pass may be claimed.

Pure python — no torch, no GPU. Stage-2 adapter mirrors
``tests/recall_eval.py::predict_sections_from_stage1`` exactly (including
the M/F/U -> male/female/unknown sex mapping and the negated_issues
derivation), so oracle GG and harness expected-sections agree by
construction on the same labels.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.laya_v7_graph import evaluate_stage2_v7  # noqa: E402
from src.laya_v7_schema import IssueEvidence  # noqa: E402

GT_16_PATH = REPO_ROOT / "ground-truth" / "ground-truth-v2-hma27-A.json"
BRUTAL_PATH = REPO_ROOT / "test-bank" / "brutal-bank-v1-frozen.json"
KAANOON_PATH = REPO_ROOT / "data" / "kaanoon_eval" / "heldout.jsonl"

# Legacy 16-Q fact keys -> classifier-schema fact keys (degraded mode only).
LEGACY_FACT_MAP = {
    "divorce_asked": "divorce_asked",
    "proceeding_pending": "proceeding_pending_hma",
    "decree": "decree",
    "demand_made": "demand_made",
    "violence": "violence",
    "residence_claim": "residence_claim",
    "money_fact": "money_fact",
    "gold_fact": "stridhan_claim",
}

GRAPH_GENERATION_MARKERS = ("graph v4", "graph_v4", "evaluate_stage2",
                            "laya_v7_graph", "stage 2", "stage2")
CUSTODY_COMPANIONS = {"hmga-1956-s6", "welfare-principle"}

# Gold files that are NOT independent labels, however they are labelled.
REFUSED_GOLD_PATHS = (
    "data/kaanoon_eval/heldout.jsonl",
    "data/synthetic_v7_1/validation.jsonl",
    "data/synthetic_v7_1/train.jsonl",
    "data/synthetic_v7_1_grouped_v2/grouped_dev.jsonl",
    "data/synthetic_v7_1_grouped_v2/grouped_train.jsonl",
    "data/synthetic_v7_1_balanced/grouped_dev.jsonl",
)


def _normalise(value: Any) -> str:
    if isinstance(value, dict):
        for key in ("intent", "state", "value"):
            if key in value:
                return str(value[key])
        return "uncertain"
    if isinstance(value, bool):
        return "supported" if value else "denied"
    return str(value)


def stage2_sections(
    issues: dict[str, Any],
    facts: dict[str, Any],
    enums: dict[str, Any] | None = None,
    *,
    custody_vocab: str = "v3_bundled",
) -> set[str]:
    """Run Stage 2 on Stage-1 labels; return the kept section set."""
    issue_evs: dict[str, IssueEvidence] = {}
    for name, val in (issues or {}).items():
        intent = _normalise(val)
        if intent not in ("requested", "incidental", "denied", "uncertain"):
            intent = "uncertain"
        issue_evs[name] = IssueEvidence(issue=name, intent=intent,
                                        source="graph10x_oracle", confidence=1.0)
    stage2_facts: dict[str, Any] = {}
    for name, val in (facts or {}).items():
        stage2_facts[name] = _normalise(val)
    for head, val in (enums or {}).items():
        norm = _normalise(val)
        if head == "claimant_sex":
            norm = {"M": "male", "F": "female", "U": "unknown"}.get(norm, norm)
        stage2_facts[head] = norm
    denied = {n for n, ev in issue_evs.items() if ev.intent == "denied"}
    stage2_facts["negated_issues"] = set(denied)
    stage2_facts["denied_issues"] = set(denied)
    decision = evaluate_stage2_v7(issue_evs, stage2_facts,
                                  custody_vocab=custody_vocab)
    return set(decision["kept_ids"])


def score_config(name: str, gold: list[dict], predicted: list[set[str]]) -> dict:
    exact = sum(1 for g, p in zip(gold, predicted) if p == g["expected"])
    tp = sum(len(p & g["expected"]) for g, p in zip(gold, predicted))
    fp = sum(len(p - g["expected"]) for g, p in zip(gold, predicted))
    fn = sum(len(g["expected"] - p) for g, p in zip(gold, predicted))
    micro_p = tp / (tp + fp) if tp + fp else 0.0
    micro_r = tp / (tp + fn) if tp + fn else 0.0
    micro_f1 = (2 * micro_p * micro_r / (micro_p + micro_r)
                if micro_p + micro_r else 0.0)
    misses = [(g["id"], sorted(g["expected"] - p), sorted(p - g["expected"]))
              for g, p in zip(gold, predicted) if p != g["expected"]]
    return {"config": name, "exact": exact, "n": len(gold),
            "exact_rate": round(exact / len(gold), 4) if gold else 0.0,
            "micro_p": round(micro_p, 4), "micro_r": round(micro_r, 4),
            "micro_f1": round(micro_f1, 4),
            "tp_fp_fn": [tp, fp, fn], "misses": misses}


def _bool_to_state(value: Any) -> str:
    if value is True:
        return "supported"
    if value is False:
        return "denied"
    return str(value)


def load_legacy_16q(path: Path = GT_16_PATH) -> list[dict]:
    """Degraded gold: legacy 8-key facts + independent gt_ids, NO issues."""
    data = json.loads(path.read_text(encoding="utf-8"))
    gold = []
    for rec in data["questions"]:
        facts: dict[str, str] = {}
        for legacy_key, canon in LEGACY_FACT_MAP.items():
            if legacy_key in rec.get("facts", {}):
                facts[canon] = _bool_to_state(rec["facts"][legacy_key])
        facts["in_scope"] = "supported"
        facts["claimant_sex"] = "unknown"
        facts["claimant_role"] = "unknown"
        gold.append({"id": str(rec.get("id")), "issues": {}, "facts": facts,
                     "enums": {}, "expected": set(rec["gt_ids"])})
    return gold


def load_brutal(path: Path = BRUTAL_PATH) -> list[dict]:
    """Brutal bank items: question + gt_sections only. NO Stage-1 labels."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return [{"id": q["id"], "category": q["category"], "question": q["question"],
             "expected": set(q["gt_sections"])} for q in data["questions"]]


def load_kaanoon(path: Path = KAANOON_PATH) -> list[dict]:
    """Kaanoon heldout: hand-annotated issues/facts/enums + expected_sections.

    NOTE: issues/facts/enums are stored as stringified dicts in the file.
    expected_sections here are graph-derived (see module docstring)."""
    gold = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        gold.append({
            "id": str(rec["id"]),
            "category": rec.get("category", "?"),
            "issues": ast.literal_eval(rec["issues"]) if isinstance(rec.get("issues"), str) else (rec.get("issues") or {}),
            "facts": ast.literal_eval(rec["facts"]) if isinstance(rec.get("facts"), str) else (rec.get("facts") or {}),
            "enums": ast.literal_eval(rec["enums"]) if isinstance(rec.get("enums"), str) else (rec.get("enums") or {}),
            "expected": set(ast.literal_eval(rec["expected_sections"]) if isinstance(rec.get("expected_sections"), str) else (rec.get("expected_sections") or [])),
            "notes": rec.get("annotation_notes", ""),
        })
    return gold


def load_independent_gold(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    records = data["questions"] if isinstance(data, dict) else data
    gold = []
    for rec in records:
        if "expected_sections" not in rec:
            raise SystemExit(
                f"ERROR: record {rec.get('id')} has no 'expected_sections'. "
                "This oracle only accepts independently annotated gold with "
                "explicit expected sections (the synthetic corpus has none — "
                "its expected sections are graph-derived by construction).")
        gold.append({"id": str(rec.get("id")),
                     "issues": rec.get("issues") or {},
                     "facts": rec.get("facts") or {},
                     "enums": rec.get("enums") or {},
                     "expected": set(rec["expected_sections"])})
    return gold


def detect_graph_generation_marker(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8").lower()
    blob = json.loads(path.read_text(encoding="utf-8"))
    fields: list[str] = []
    if isinstance(blob, dict):
        for key in ("generated_by", "source", "generator", "provenance"):
            if key in blob and isinstance(blob[key], str):
                fields.append(blob[key].lower())
    for marker in GRAPH_GENERATION_MARKERS:
        if marker in text and any(marker in f for f in fields):
            return marker
    return None


def evidence_pp(items: list[dict], *, custody_vocab: str = "v3_bundled",
                project_custody: bool = False) -> list[set[str]]:
    """PP configuration: evidence-mode extraction from question text + Stage 2."""
    from src.laya_v7 import assess_v7_batch  # noqa: E402  (CPU evidence path)
    recs, _wall = assess_v7_batch(
        [it["question"] for it in items], mode="evidence", device="cpu",
        custody_vocab=custody_vocab, with_prose=False, batch_size=16)
    out = []
    for rec in recs:
        pred = set(rec["kept_ids"])
        if project_custody:
            pred -= CUSTODY_COMPANIONS
        out.append(pred)
    return out


def _print_score(result: dict, *, label: str) -> None:
    print(f"{label}: {result['exact']}/{result['n']} exact "
          f"({result['exact_rate']:.1%})  micro-P/R/F1 "
          f"{result['micro_p']}/{result['micro_r']}/{result['micro_f1']}")
    for miss_id, missing, extra in result["misses"]:
        print(f"  MISS {miss_id}: missing={missing} extra={extra}")


def run_legacy_16q() -> int:
    gold = load_legacy_16q()
    print("== 16-Q oracle (degraded GG: legacy 8-key facts, issues={}) ==")
    print("   Gold sections are independently annotated (rater GT); gold "
          "Stage-1 inputs are NOT — every miss below is a missing-input "
          "artefact until gold issues exist. This is a LOWER BOUND, not the "
          "oracle ceiling.")
    gg = score_config("GG-degraded", gold,
                      [stage2_sections(g["issues"], g["facts"], g["enums"])
                       for g in gold])
    _print_score(gg, label="GG-degraded")
    items = [{"id": g["id"], "question": q["question"]}
             for g, q in zip(gold, json.loads(
                 GT_16_PATH.read_text(encoding="utf-8"))["questions"])]
    pp = score_config("PP-evidence", gold,
                      evidence_pp(items, custody_vocab="v3_bundled"))
    _print_score(pp, label="PP-evidence (same 16, extraction+graph)")
    print(f"   GG-degraded {gg['exact']}/16 vs PP-evidence {pp['exact']}/16: "
          "the gap is Stage-1 extraction on real phrasing plus the degraded "
          "GG's missing inputs — the two numbers measure different things.")
    return 0 if gg["exact"] == len(gold) else 1


def run_brutal() -> int:
    items = load_brutal()
    print("== Brutal-230 oracle ==")
    print("   GG BLOCKED: the bank carries question text + adjudicated "
          "gt_sections but NO gold issues/facts/enums, so Stage 2 alone "
          "cannot be scored. A GG number here would require inventing "
          "labels (tautology) or hand-annotating 230 items (human work, "
          "not done). The PP number below is the closest measurable "
          "quantity: evidence extraction + graph vs independent GT.")
    pp_items = [{"id": it["id"], "question": it["question"]} for it in items]
    gold = [{"id": it["id"], "expected": it["expected"]} for it in items]
    pp_preds = evidence_pp(
        pp_items, custody_vocab="statutory_primary", project_custody=True)
    pp = score_config("PP-evidence", gold, pp_preds)
    per_cat: dict[str, list[bool]] = defaultdict(list)
    for it, pred in zip(items, pp_preds):
        per_cat[it["category"]].append(pred == it["expected"])
    _print_score(pp, label="PP-evidence (statutory_primary, vs gt_sections)")
    print("   per-category PP exact: " + ", ".join(
        f"{c} {sum(v)}/{len(v)}" for c, v in sorted(per_cat.items())))
    print("   GG: NOT MEASURED (blocked on human gold Stage-1 annotation).")
    return 2


def run_kaanoon_gg_check() -> int:
    gold = load_kaanoon()
    print("== Kaanoon GG check (TAUTOLOGY-CHECK, not a pass) ==")
    print("   Kaanoon expected_sections were derived by running Stage 2 on "
          "the annotated labels (build_heldout.py validates exact equality), "
          "so GG MUST come out 28/28 if the harness is wired correctly. "
          "28/28 proves the wiring — and proves the labels are "
          "graph-derived. It says NOTHING about graph correctness.")
    gg = score_config("GG-kaanoon", gold,
                      [stage2_sections(g["issues"], g["facts"], g["enums"])
                       for g in gold])
    _print_score(gg, label="GG (graph-derived gold)")
    if gg["exact"] == len(gold):
        print("   RESULT: 28/28 as predicted — harness wiring confirmed; "
              "Kaanoon expected_sections confirmed graph-derived. "
              "Do NOT quote this as an oracle score.")
        return 0
    print("   UNEXPECTED: GG != 28/28 on graph-derived labels — the Stage-2 "
          "code or the loader drifted from build_heldout.py. Investigate "
          "before trusting any Kaanoon number.")
    return 1


def run_generic_gold(gold_path: Path, provenance: str,
                     pred_file: Path | None) -> int:
    if provenance == "graph-derived":
        print("TAUTOLOGY: gold provenance is graph-derived — refusing to "
              "score a pass (exit 3).")
        return 3
    marker = detect_graph_generation_marker(gold_path)
    if marker:
        print(f"TAUTOLOGY: gold file carries a graph-generation marker "
              f"({marker}) — refusing to score a pass (exit 3).")
        return 3
    gold = load_independent_gold(gold_path)
    gg = score_config("GG", gold,
                      [stage2_sections(g["issues"], g["facts"], g["enums"])
                       for g in gold])
    _print_score(gg, label="GG (gold/gold)")
    results = {"GG": gg}
    if pred_file is not None:
        preds = {str(r["id"]): r for r in
                 json.loads(pred_file.read_text(encoding="utf-8"))}
        gp = score_config("GP", gold, [stage2_sections(
            g["issues"], preds[g["id"]].get("facts") or {},
            preds[g["id"]].get("enums") or {}) for g in gold])
        pg = score_config("PG", gold, [stage2_sections(
            preds[g["id"]].get("issues") or {}, g["facts"], g["enums"])
            for g in gold])
        pp = score_config("PP", gold, [stage2_sections(
            preds[g["id"]].get("issues") or {},
            preds[g["id"]].get("facts") or {},
            preds[g["id"]].get("enums") or {}) for g in gold])
        for res in (gp, pg, pp):
            _print_score(res, label=res["config"])
        results.update({"GP": gp, "PG": pg, "PP": pp})
    if provenance == "unknown" and gg["exact"] == len(gold):
        print("UNVERIFIED-PROVENANCE: GG 100% on unverified labels proves "
              "nothing (exit 3).")
        return 3
    print(json.dumps({k: {kk: v[kk] for kk in ("exact", "n", "exact_rate")}
                      for k, v in results.items()}, indent=2))
    return 0 if gg["exact"] == len(gold) else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Graph-10x oracle gate (Lane 06).")
    ap.add_argument("--gold", default=None,
                    help="Independently annotated gold JSON.")
    ap.add_argument("--gold-provenance",
                    choices=("independent", "graph-derived", "unknown"),
                    default=None, help="Required with --gold.")
    ap.add_argument("--pred-file", default=None,
                    help="Predictions JSON for GP/PG/PP (list of "
                         "{id, issues, facts, enums}).")
    ap.add_argument("--legacy-16q", action="store_true",
                    help="Degraded GG + PP on the 16-Q ground truth.")
    ap.add_argument("--brutal", action="store_true",
                    help="Brutal-230 oracle status (GG blocked) + PP number.")
    ap.add_argument("--kaanoon-gg-check", action="store_true",
                    help="GG wiring/tautology check on the Kaanoon heldout.")
    args = ap.parse_args(argv)
    modes = sum([bool(args.legacy_16q), bool(args.brutal),
                 bool(args.kaanoon_gg_check), args.gold is not None])
    if modes != 1:
        ap.error("choose exactly one of --legacy-16q, --brutal, "
                 "--kaanoon-gg-check, --gold")
    if args.legacy_16q:
        return run_legacy_16q()
    if args.brutal:
        return run_brutal()
    if args.kaanoon_gg_check:
        return run_kaanoon_gg_check()
    if args.gold_provenance is None:
        ap.error("--gold-provenance is required with --gold")
    gold_path = Path(args.gold)
    # as_posix(): on Windows str(Path) uses backslashes, which silently broke
    # the endswith refusal and let graph-derived gold fall through to scoring.
    if any(gold_path.as_posix().endswith(suffix) for suffix in REFUSED_GOLD_PATHS):
        print(f"REFUSED: {gold_path} is not independent gold "
              "(synthetic corpus / Kaanoon heldout). Use --kaanoon-gg-check "
              "for Kaanoon; the synthetic corpus can never be oracle gold.")
        return 2
    return run_generic_gold(gold_path, args.gold_provenance,
                            Path(args.pred_file) if args.pred_file else None)


if __name__ == "__main__":
    raise SystemExit(main())

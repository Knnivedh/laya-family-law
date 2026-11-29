"""v7.2 Lane 07 — four-way graph oracle on INDEPENDENT labels (roadmap §3).

Scores the gold-fact graph and the classifier separately, on labels that
were annotated by humans from written statutes + synthetic facts WITHOUT
running the graph. This is the companion to the existing
``scripts/run_graph_oracle.py`` (Phase A gate A2), which this file does
NOT modify: the four configurations, the GG/GP/PG/PP split and the
tautology rules are the same, and this runner reuses that harness's
contract — it adds the v7.2 guardrails:

* **No independent labels -> loud failure, never a score.** If no gold
  file exists (none does today — see below), the runner exits 2
  printing ``NO INDEPENDENT LABELS`` and refuses to score anything.
  Run with ``--write-template`` to emit the annotation template, or
  ``--print-spec`` for the annotation spec.
* **Kaanoon and the synthetic corpus are refused as gold.** Kaanoon
  ``expected_sections`` were derived from Stage 2 (router agreement,
  not legal correctness) and the synthetic corpus carries no
  ``expected_sections`` at all (its harness derives them by running
  the graph). Either file as ``--gold`` exits 2.
* **Per-slice breakdown.** Records may carry a ``slice`` dict
  (statute, remedy, claimant, procedural posture, date boundary,
  jurisdiction, language, negation/uncertainty); exact rate is
  reported per slice value.
* **Thresholds fit on the development partition only.**
  ``--fit-thresholds-out`` writes a thresholds skeleton ONLY when
  the gold file's metadata says ``"partition": "development"``; a
  test/sealed partition is refused. The skeleton is marked UNFILLED:
  values come from grouped OOF folds (classifier lane), never from
  this runner and never from the test partition.

Current state (2026-11-28, verified on this VM): NO independent label
set exists. ``find`` over the repo for ``*dev-gold*`` /
``*independent*gold*`` returns nothing; the only gold with
``expected_sections`` is ``data/kaanoon_eval/heldout.jsonl`` (refused
above) and the legacy 16-Q ground truth (8 legacy fact keys, no issues
— degraded mode only, in the existing harness). The oracle run is
therefore **blocked-on-human**: it needs human annotators working to
the spec in :data:`ANNOTATION_SPEC`.

Pure python — no torch, no GPU. Exit codes (same convention as the
existing harness): 0 oracle pass on independent gold (GG 100%); 1
oracle ran, GG < 100% (system ceiling measured); 2 usage / no labels /
wrong gold; 3 tautology / unverified provenance.

Usage (from the repo root)::

    # What exists today:
    python3 scripts/v72_oracle_independent.py --gold dev-gold.json \\
        --gold-provenance independent
    # -> NO INDEPENDENT LABELS (exit 2) until a human-annotated file exists.
    python3 scripts/v72_oracle_independent.py --write-template /tmp/v72_gold_template.json
    python3 scripts/v72_oracle_independent.py --print-spec
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from src.laya_v7_graph import evaluate_stage2_v7  # noqa: E402
from src.laya_v7_schema import IssueEvidence  # noqa: E402

GRAPH_GENERATION_MARKERS = ("graph v4", "graph_v4", "evaluate_stage2",
                            "laya_v7_graph", "stage 2", "stage2")

# Gold files that are NOT independent labels, however they are labelled.
REFUSED_GOLD_PATHS = (
    "data/kaanoon_eval/heldout.jsonl",
    "data/synthetic_v7_1/validation.jsonl",
    "data/synthetic_v7_1/train.jsonl",
)

NO_LABELS_MESSAGE = """NO INDEPENDENT LABELS: no independently annotated gold file exists.
The four-way graph oracle cannot run — there is nothing independent to
score the graph against, and inventing labels would make the oracle
tautological. What is needed: human annotators working to the annotation
spec (see --print-spec) to produce a development gold file with
per-record expected_sections annotated from written statutes + synthetic
facts, never from graph output. Emit the template with --write-template.
Status: blocked-on-human-legal-review."""

ANNOTATION_SPEC = """\
V7.2 INDEPENDENT GOLD — ANNOTATION SPEC (Lane 07, roadmap §3)
==============================================================

Purpose: a development gold set that scores the gold-fact graph and the
classifier SEPARATELY, on labels independent of the system under test.

1. Source of labels (binding)
   - Annotate from the WRITTEN STATUTE text (India Code / Gazette) plus
     the synthetic facts stated in the item. Never run the graph, the
     router, the extractor, or any system output to produce a label.
   - ``expected_sections`` is the annotator's own answer to "which
     statutory sections govern this claimant's relief on these facts?",
     with a one-line statutory reason per section.
   - Two annotators per item minimum; disagreements go to a third
     (legally qualified) adjudicator and the disagreement is recorded,
     not silently resolved.

2. Organisation axes (every item carries a ``slice`` dict with all eight)
   - statute: HMA / SMA / BNSS / PWDVA / BNS / GWA / HMGA / HAMA /
     JJ Act / MWPSC / Divorce Act / Parsi Act / Foreign Marriage Act /
     RBD Act / state law (name it) / multiple / none (out of scope).
   - remedy: maintenance / divorce / judicial separation / restitution /
     nullity / custody / residence / protection order / compensation /
     stridhan / joint property / birth registration / adoption /
     succession / none.
   - claimant: wife / husband / mother / father / minor child (via
     guardian) / parent (senior citizen) / third party (state who).
   - procedural posture: fresh application / pending proceeding /
     existing order (enforcement / variation) / appeal / no proceeding.
   - date boundary: before 2024-07-01 / on-or-after 2024-07-01 /
     transition-straddling / undated (record which dates are alleged
     vs filed vs order dates — keep them as separate fields).
   - jurisdiction: state + forum as alleged (Family Court / Magistrate /
     District Court / High Court / unknown — never infer from residence
     alone).
   - language: en / kn / kn_roman (Kanglish) / hi_roman.
   - negation/uncertainty: affirmative / denied / historical / alleged /
     likely / uncertain / contradicted (per prerequisite, not per item).

3. Grouping (binding — same rule as the grouped split)
   - All translations, paraphrases, source-case variants and multi-turn
     continuations of one scenario stay in the SAME group
     (``sibling_group``) and therefore the SAME partition. A group never
     straddles dev/test.
   - Thresholds are fit on the DEVELOPMENT partition only. The test
     partition is never used for tuning, prompt work, or threshold
     fitting. Blind cases stay blind.

4. Record shape (see --write-template for the JSON template)
   - id, text (the question as the user would write it), lang, slice
     (the eight axes above), sibling_group, issues (11, intent),
     facts (28, state), enums (claimant_sex/role, modality_time),
     expected_sections (annotator's own), annotator, annotated_on,
     statute_sources (act + section cited for each expected section).
   - No field may be filled from graph/router/extractor output. A
     record whose expected_sections match graph output exactly on an
     item where annotators are known to disagree is flagged for review.

5. Size guidance (coordinator decision, not a Lane 07 claim)
   - Development partition: enough per slice to fit thresholds (aim for
     >= 20 items per reported slice value; do not publish a per-slice
     rate on n < 10 — report the n and mark it "too small to claim").
   - Test partition: independent blind cases, authored separately from
     dev, never used in tuning.
"""

TEMPLATE_RECORDS: list[dict[str, Any]] = [
    {
        "id": "V72-GOLD-EXAMPLE-001",
        "text": "TO BE WRITTEN BY HUMAN ANNOTATOR — a fresh maintenance "
                "question in the annotator's own words, from the statute, "
                "not copied from system output.",
        "lang": "en",
        "slice": {"statute": "BNSS", "remedy": "maintenance",
                  "claimant": "wife", "procedural_posture": "fresh application",
                  "date_boundary": "on-or-after 2024-07-01",
                  "jurisdiction": "unknown — to be stated by annotator",
                  "language": "en", "negation_uncertainty": "affirmative"},
        "sibling_group": "V72-GROUP-001",
        "issues": {"maintenance": "requested"},
        "facts": {"money_fact": "supported", "in_scope": "supported"},
        "enums": {"claimant_sex": "F", "claimant_role": "spouse",
                  "modality_time": "present"},
        "expected_sections": [],
        "annotator": "",
        "annotated_on": "TO BE FILLED — YYYY-MM-DD",
        "statute_sources": [],
    },
    {
        "id": "V72-GOLD-EXAMPLE-002",
        "text": "TO BE WRITTEN BY HUMAN ANNOTATOR — the same scenario as "
                "001 in Kannada (translation sibling: same sibling_group, "
                "same partition as 001).",
        "lang": "kn",
        "slice": {"statute": "BNSS", "remedy": "maintenance",
                  "claimant": "wife", "procedural_posture": "fresh application",
                  "date_boundary": "on-or-after 2024-07-01",
                  "jurisdiction": "unknown — to be stated by annotator",
                  "language": "kn", "negation_uncertainty": "affirmative"},
        "sibling_group": "V72-GROUP-001",
        "issues": {"maintenance": "requested"},
        "facts": {"money_fact": "supported", "in_scope": "supported"},
        "enums": {"claimant_sex": "F", "claimant_role": "spouse",
                  "modality_time": "present"},
        "expected_sections": [],
        "annotator": "",
        "annotated_on": "TO BE FILLED — YYYY-MM-DD",
        "statute_sources": [],
    },
    {
        "id": "V72-GOLD-EXAMPLE-003",
        "text": "TO BE WRITTEN BY HUMAN ANNOTATOR — a denied-prerequisite "
                "case (e.g. maintenance expressly denied, or violence "
                "expressly denied): a negative prerequisite must NOT "
                "produce a positive disposition.",
        "lang": "en",
        "slice": {"statute": "PWDVA", "remedy": "protection order",
                  "claimant": "wife", "procedural_posture": "fresh application",
                  "date_boundary": "undated",
                  "jurisdiction": "unknown — to be stated by annotator",
                  "language": "en", "negation_uncertainty": "denied"},
        "sibling_group": "V72-GROUP-002",
        "issues": {"violence": "denied"},
        "facts": {"violence": "denied", "in_scope": "supported"},
        "enums": {"claimant_sex": "F", "claimant_role": "spouse",
                  "modality_time": "present"},
        "expected_sections": [],
        "annotator": "",
        "annotated_on": "TO BE FILLED — YYYY-MM-DD",
        "statute_sources": [],
    },
]


def _stage1_to_graph(issues: dict[str, Any], facts: dict[str, Any],
                     enums: dict[str, Any] | None) -> tuple[dict, dict]:
    issue_evs: dict[str, IssueEvidence] = {}
    for name, val in (issues or {}).items():
        intent = val["intent"] if isinstance(val, dict) else str(val)
        if intent not in ("requested", "incidental", "denied", "uncertain"):
            intent = "uncertain"
        issue_evs[name] = IssueEvidence(issue=name, intent=intent,
                                        source="v72-oracle", confidence=1.0)
    stage2_facts: dict[str, Any] = {}
    for name, val in (facts or {}).items():
        stage2_facts[name] = val["state"] if isinstance(val, dict) else str(val)
    for head, val in (enums or {}).items():
        norm = val["value"] if isinstance(val, dict) else str(val)
        if head == "claimant_sex":
            norm = {"M": "male", "F": "female", "U": "unknown"}.get(norm, norm)
        stage2_facts[head] = norm
    denied = {n for n, ev in issue_evs.items() if ev.intent == "denied"}
    stage2_facts["negated_issues"] = set(denied)
    stage2_facts["denied_issues"] = set(denied)
    return issue_evs, stage2_facts


def run_config(issues: dict, facts: dict, enums: dict | None) -> set[str]:
    issue_evs, stage2_facts = _stage1_to_graph(issues, facts, enums)
    decision = evaluate_stage2_v7(issue_evs, stage2_facts,
                                  custody_vocab="v3_bundled")
    return set(decision["kept_ids"])


def _refused_gold_reason(gold_path: Path) -> str | None:
    """Why this path can never be independent gold (Kaanoon / synthetic)."""
    try:
        rel = gold_path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError:
        rel = None
    if rel in REFUSED_GOLD_PATHS:
        if "kaanoon" in rel:
            return ("Kaanoon expected_sections were derived from Stage 2 "
                    "(data/kaanoon_eval/README.md: machine-validated against "
                    "evaluate_stage2_v7). They measure agreement with the "
                    "current router, not legal correctness, and cannot score "
                    "the graph — the oracle would be tautological.")
        return ("The synthetic corpus carries no expected_sections; the only "
                "way to score it is to derive them by running the graph, "
                "which is tautological by construction.")
    return None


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


def load_independent_gold(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load + validate an independent gold file. Raises ValueError on bad shape."""
    blob = json.loads(path.read_text(encoding="utf-8"))
    metadata = blob.get("metadata", {}) if isinstance(blob, dict) else {}
    records = blob["questions"] if isinstance(blob, dict) else blob
    gold: list[dict[str, Any]] = []
    problems: list[str] = []
    for rec in records:
        rec_id = str(rec.get("id"))
        if "expected_sections" not in rec:
            problems.append(f"{rec_id}: no 'expected_sections'")
            continue
        if not rec.get("annotator"):
            problems.append(f"{rec_id}: no 'annotator' (independent "
                            "provenance needs a named human annotator)")
        if not rec.get("statute_sources"):
            problems.append(f"{rec_id}: no 'statute_sources'")
        gold.append({
            "id": rec_id,
            "issues": rec.get("issues") or {},
            "facts": rec.get("facts") or {},
            "enums": rec.get("enums") or {},
            "expected": set(rec["expected_sections"]),
            "slice": rec.get("slice") or {},
            "sibling_group": rec.get("sibling_group"),
        })
    if problems:
        raise ValueError("Gold file fails independent-label validation:\n"
                         + "\n".join(problems))
    if not gold:
        raise ValueError("Gold file contains no records.")
    return gold, metadata


def score(name: str, gold: list[dict], predicted: list[set[str]]) -> dict:
    exact = sum(1 for g, p in zip(gold, predicted) if p == g["expected"])
    misses = [(g["id"], sorted(g["expected"] - p), sorted(p - g["expected"]))
              for g, p in zip(gold, predicted) if p != g["expected"]]
    return {"config": name, "exact": exact, "n": len(gold),
            "exact_rate": round(exact / len(gold), 4) if gold else 0.0,
            "misses": misses}


def per_slice_scores(gold: list[dict], predicted: list[set[str]]) -> dict[str, dict[str, str]]:
    """Exact rate per slice-axis value (reported, never used for tuning)."""
    buckets: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    for g, p in zip(gold, predicted):
        for axis, value in (g.get("slice") or {}).items():
            buckets[axis][str(value)].append(p == g["expected"])
    out: dict[str, dict[str, str]] = {}
    for axis, values in sorted(buckets.items()):
        out[axis] = {}
        for value, hits in sorted(values.items()):
            n = len(hits)
            rate = sum(hits) / n if n else 0.0
            flag = " — too small to claim (n < 10)" if n < 10 else ""
            out[axis][value] = f"{sum(hits)}/{n} ({rate:.1%}){flag}"
    return out


def run_oracle(gold: list[dict], preds: dict[str, dict] | None) -> dict[str, dict]:
    """Run GG/GP/PG/PP. GG always runs; GP/PG/PP need a predictions file."""
    results: dict[str, dict] = {}
    gg = [run_config(g["issues"], g["facts"], g["enums"]) for g in gold]
    results["GG"] = score("GG gold/gold", gold, gg)
    results["GG"]["per_slice"] = per_slice_scores(gold, gg)
    if not preds:
        return results
    missing = [g["id"] for g in gold if g["id"] not in preds]
    if missing:
        raise ValueError(f"Predictions missing for ids: {missing}")
    gp = [run_config(g["issues"], preds[g["id"]].get("facts") or {},
                     preds[g["id"]].get("enums")) for g in gold]
    pg = [run_config(preds[g["id"]].get("issues") or {},
                     g["facts"], g["enums"]) for g in gold]
    pp = [run_config(preds[g["id"]].get("issues") or {},
                     preds[g["id"]].get("facts") or {},
                     preds[g["id"]].get("enums")) for g in gold]
    results["GP"] = score("GP gold-issues/pred-facts", gold, gp)
    results["PG"] = score("PG pred-issues/gold-facts", gold, pg)
    results["PP"] = score("PP pred/pred", gold, pp)
    return results


def write_template(path: Path) -> dict[str, Any]:
    """Write the annotation template. Labels are EMPTY by design."""
    payload = {
        "metadata": {
            "name": "v7.2 independent gold — TEMPLATE (not a gold file)",
            "partition": "development",
            "provenance": "independent — human annotation from written "
                          "statutes + synthetic facts, never from graph output",
            "instructions": "Copy this template, replace the TO BE WRITTEN / "
                            "TO BE FILLED fields with real annotator-written "
                            "items, and delete the EXAMPLE records. Do not "
                            "fill expected_sections from any system output.",
            "spec": "scripts/v72_oracle_independent.py --print-spec",
        },
        "questions": TEMPLATE_RECORDS,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return payload


def fit_thresholds_skeleton(gold_path: Path, metadata: dict[str, Any],
                            out_path: Path) -> int:
    """Thresholds may be fit on the DEVELOPMENT partition only.

    Writes a skeleton marked UNFILLED — values come from grouped OOF
    folds run by the classifier lane, never from this runner and never
    from a test partition. Returns 0 on write, 2 on refusal.
    """
    partition = str(metadata.get("partition", "")).lower()
    if partition != "development":
        print(f"REFUSED: thresholds fit on the development partition only. "
              f"This gold file declares partition={partition!r} "
              f"({gold_path}). Fit thresholds on dev; keep the test "
              f"partition blind.", file=sys.stderr)
        return 2
    skeleton = {
        "status": "UNFILLED — threshold values not yet computed",
        "method": "Fit on the development partition ONLY, from grouped OOF "
                  "folds (Train-7500 only, never Val-500, never the test "
                  "partition). One threshold per issue/fact head, "
                  "calibrated against Stage 2 exact match.",
        "source_gold": str(gold_path),
        "partition": "development",
        "thresholds": {},
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(skeleton, indent=2) + "\n", encoding="utf-8")
    print(f"Threshold skeleton written (UNFILLED): {out_path}. Values must "
          "come from grouped OOF folds on the development partition.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="v7.2 four-way oracle (A2, "
                                            "independent labels only).")
    ap.add_argument("--gold", default=None,
                    help="Independently annotated gold JSON.")
    ap.add_argument("--pred-file", default=None,
                    help="JSON {id: {issues, facts, enums}} predictions "
                         "for the GP/PG/PP configs.")
    ap.add_argument("--gold-provenance", default=None,
                    choices=["independent", "graph-derived", "unknown"],
                    help="How the gold section labels were produced.")
    ap.add_argument("--write-template", type=Path, default=None,
                    help="Write the annotation template JSON and exit 0.")
    ap.add_argument("--print-spec", action="store_true",
                    help="Print the annotation spec and exit 0.")
    ap.add_argument("--fit-thresholds-out", type=Path, default=None,
                    help="Write a (UNFILLED) thresholds skeleton; only "
                         "allowed for a development-partition gold file.")
    ap.add_argument("--json-out", type=Path, default=None,
                    help="Write the oracle results JSON.")
    args = ap.parse_args(argv)

    if args.print_spec:
        print(ANNOTATION_SPEC)
        return 0
    if args.write_template is not None:
        write_template(args.write_template)
        print(f"Annotation template written: {args.write_template}\n"
              "Labels are EMPTY by design — a human annotator fills them "
              "from written statutes + synthetic facts, never from graph "
              "output. Status remains blocked-on-human until a real gold "
              "file exists.")
        return 0

    if not args.gold:
        print(NO_LABELS_MESSAGE, file=sys.stderr)
        return 2
    gold_path = Path(args.gold)
    if not gold_path.exists():
        print(f"NO INDEPENDENT LABELS: gold file not found: {gold_path}\n"
              "No such file exists on this VM — the oracle is "
              "blocked-on-human-legal-review until annotators produce one "
              "(see --print-spec / --write-template).", file=sys.stderr)
        return 2
    refused = _refused_gold_reason(gold_path)
    if refused:
        print(f"REFUSED AS GOLD: {gold_path}\n{refused}", file=sys.stderr)
        return 2
    if not args.gold_provenance:
        print("ERROR: --gold-provenance is required (independent / "
              "graph-derived / unknown).", file=sys.stderr)
        return 2

    marker = detect_graph_generation_marker(gold_path)
    if args.gold_provenance == "graph-derived" or marker:
        print("TAUTOLOGY: gold section labels were derived from Graph v4 "
              f"(declared provenance={args.gold_provenance!r}"
              + (f", marker={marker!r}" if marker else "")
              + "). No pass may be claimed. Refusing to score a pass "
                "(exit 3).")
        return 3

    try:
        gold, metadata = load_independent_gold(gold_path)
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ERROR: gold file failed validation: {exc}", file=sys.stderr)
        return 2

    if args.fit_thresholds_out is not None:
        return fit_thresholds_skeleton(gold_path, metadata,
                                       args.fit_thresholds_out)

    preds: dict[str, dict] = {}
    if args.pred_file:
        preds = json.loads(Path(args.pred_file).read_text(encoding="utf-8"))
    try:
        results = run_oracle(gold, preds or None)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(results, indent=2) + "\n",
                                 encoding="utf-8")
    print()
    for key in ("GG", "GP", "PG", "PP"):
        if key not in results:
            continue
        r = results[key]
        print(f"{r['config']}: {r['exact']}/{r['n']} exact "
              f"({r['exact_rate']:.1%})")
        for qid, missing, extra in r["misses"]:
            print(f"  miss {qid}: missing={missing} extra={extra}")
    if "per_slice" in results.get("GG", {}):
        print("\nGG per-slice exact (reported only — never used for tuning):")
        for axis, values in results["GG"]["per_slice"].items():
            for value, text in values.items():
                print(f"  {axis}={value}: {text}")
    print()
    if "GP" not in results:
        print("Configs GP/PG/PP NOT RUN: no --pred-file given. GG alone "
              "scores the graph; the classifier needs predictions to be "
              "scored separately.")
    gg = results["GG"]
    if args.gold_provenance == "unknown":
        print("UNVERIFIED-PROVENANCE: gold provenance is 'unknown'. No pass "
              "may be claimed from this run.")
        return 3 if gg["exact"] == gg["n"] else 1
    if gg["exact"] == gg["n"]:
        print("ORACLE PASS: 100% section exact on independent gold with "
              "gold inputs. The recall problem lives in Stage 0/1, not in "
              "the frozen graph (for this dev set).")
        return 0
    print("ORACLE CEILING MEASURED: gold-input exact is "
          f"{gg['exact']}/{gg['n']}, not 100%. The recall problem is NOT "
          "entirely in Stage 0/1 — the frozen graph (or the annotation) "
          "caps exact below 100% on this set. Record this as a system "
          "ceiling; do not hide it with incorrect fact predictions.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

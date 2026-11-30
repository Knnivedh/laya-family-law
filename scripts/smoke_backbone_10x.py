"""Backbone smoke-test runner — Laya 10x push, Lane 4 (backbone smoke prep).

Runs the plan §3.2 backbone smoke (mmBERT vs MuRIL vs XLM-R) with NO
predetermined winner, on the SAME fixed data with IDENTICAL
hyperparameters, and applies the plan's binding decision criteria.

Two modes:
  --dry-run-cpu   Everything that CAN run without a GPU: config validation,
                  grouped-split computation, data loading, label encoding
                  for the current head sizes, Kaanoon-file load check,
                  metric computation on dummy (perfect / null) outputs,
                  and fail-loud probes (missing file / checkpoint /
                  tokenizer). Exits 0 with a JSON report. NEVER touches
                  torch/transformers. Safe on this VM.
  (default)       Full Kaggle/Colab run: VRAM smoke per backbone, part (a)
                  tokenizer audit, part (b) 1-epoch smoke-F1, post-smoke
                  evals (fixed dev 617, Kaanoon-28, Brutal-230, 16-Q),
                  decision application. Requires torch + GPU + internet
                  (backbones download from HF at run time). Fails loudly
                  (non-zero exit, exact error) on any missing
                  checkpoint/tokenizer/config instead of scoring with a
                  substitute.

Decision criteria (binding, plan §3.2; also in the config file):
  primary = highest WORST-LANGUAGE section-exact on the grouped smoke dev.
  margin  < 3pp between the top two -> INCONCLUSIVE, repeat with more
            seeds/data; do NOT declare a winner.
  licence UNVERIFIED in the run log -> that backbone cannot be selected.
  NOT-RUN (load/train failure) -> no number faked; full run waits for a
            re-run of that backbone on the identical split.

Known discrepancy (plan §3.2): part (b) trains with --fp16 while the full
run uses --bf16. The winner MUST be re-confirmed under --bf16 at the 2k
full-run step (plan §3.5). This script logs the discrepancy; it does not
silently switch precision.

Sealed sets: this script never touches test-bank/sealed/ (the integrated
backtest refuses sealed suites outright). Nothing here opens sealed text.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

CONFIG_DEFAULT = REPO_ROOT / "scripts" / "smoke_backbone_10x_config.json"
MARGIN_PP = 0.03  # 3pp, plan §3.2 (overridden by config when present)


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

def load_config(path: Path) -> dict:
    """Load + validate the smoke config. Fails LOUDLY on anything missing.

    Raises FileNotFoundError (config / train / val / kaanoon file absent)
    or ValueError (bad backbone list, bad hyperparameters, bad margin).
    Never substitutes a default corpus or backbone.
    """
    if not path.is_file():
        raise FileNotFoundError(f"smoke config not found: {path}")
    cfg = json.loads(path.read_text(encoding="utf-8"))

    allowed = {"jhu-clsp/mmBERT-base", "google/muril-base-cased",
               "FacebookAI/xlm-roberta-base"}
    backbones = cfg.get("backbones") or []
    if not backbones:
        raise ValueError("config 'backbones' is empty — at least one of "
                         f"{sorted(allowed)} is required; refusing to run "
                         "with an implicit backbone.")
    unknown = [b for b in backbones if b not in allowed]
    if unknown:
        raise ValueError(f"config lists unknown backbone(s): {unknown}. "
                         f"Allowed: {sorted(allowed)}.")
    if len(set(backbones)) != len(backbones):
        raise ValueError("config 'backbones' contains duplicates.")

    corpus = cfg.get("corpus") or {}
    for key in ("train_file_dry_run", "val_file", "kaanoon_file"):
        rel = corpus.get(key)
        if not rel:
            raise ValueError(f"config corpus.{key} is missing.")
        if not (REPO_ROOT / rel).is_file():
            raise FileNotFoundError(
                f"config corpus.{key} not found on disk: {REPO_ROOT / rel} "
                "(no substitute file will be used).")
    hp = cfg.get("smoke_hyperparameters_identical_for_all_backbones") or {}
    for key in ("n_train", "epochs", "lr", "batch_size", "grad_accum",
                "max_seq_len", "max_clauses", "seed"):
        if key not in hp:
            raise ValueError(f"config smoke hyperparameters missing '{key}' "
                             "— identical hyperparameters for all backbones "
                             "are required; refusing to guess.")
    if hp["epochs"] > 4:
        raise ValueError(f"epochs={hp['epochs']} exceeds the script cap of 4.")
    margin = (cfg.get("decision_criteria_binding_from_plan_s3_2") or {}
              ).get("margin_pp", MARGIN_PP * 100)
    # Config states the margin in percentage POINTS (3.0 = 3pp); decide()
    # compares rates on a 0-1 scale, so convert. A value already <= 1 is
    # taken as a rate (defensive; the config uses 3.0).
    margin = float(margin)
    cfg["_margin"] = margin / 100.0 if margin > 1 else margin
    cfg["_train_file"] = corpus["train_file_dry_run"]
    cfg["_val_file"] = corpus["val_file"]
    cfg["_kaanoon_file"] = corpus["kaanoon_file"]
    return cfg


# ---------------------------------------------------------------------------
# Decision (pure python — unit-testable without torch)
# ---------------------------------------------------------------------------

def decide(per_backbone: dict, margin: float = MARGIN_PP) -> dict:
    """Apply the plan §3.2 decision rule to per-backbone smoke results.

    Input: {backbone: {"status": "RUN"|"NOT-RUN", "worst_language_exact_rate":
    float|None, "licence": "MATCH"|"UNVERIFIED"|..., ...}, ...}
    Returns {"decision": "WINNER"|"INCONCLUSIVE"|"NO-DECISION",
             "winner": str|None, "reason": str, "ranked": [...]}.
    A NOT-RUN backbone is never ranked and never declared a loser by number.
    """
    runners = {b: r for b, r in per_backbone.items()
               if r.get("status") == "RUN"
               and r.get("worst_language_exact_rate") is not None}
    not_run = [b for b, r in per_backbone.items()
               if r.get("status") != "RUN"]
    if not runners:
        return {"decision": "NO-DECISION", "winner": None,
                "reason": "No backbone completed the smoke (all NOT-RUN). "
                          "Fix the failures and re-run; the full run waits.",
                "ranked": [], "not_run": not_run}
    ranked = sorted(runners.items(),
                    key=lambda kv: kv[1]["worst_language_exact_rate"],
                    reverse=True)
    ranked_out = [{"backbone": b,
                   "worst_language_exact_rate": r["worst_language_exact_rate"],
                   "licence": r.get("licence", "UNVERIFIED")}
                  for b, r in ranked]
    top_bb, top_r = ranked[0]
    if (top_r.get("licence") or "").upper().startswith("UNVERIFIED"):
        return {"decision": "NO-DECISION", "winner": None,
                "reason": f"Top backbone {top_bb} has an UNVERIFIED licence "
                          "in the run log — it cannot be selected (plan §3.2). "
                          "Resolve the licence check and re-run.",
                "ranked": ranked_out, "not_run": not_run}
    if len(ranked) >= 2:
        gap = (ranked[0][1]["worst_language_exact_rate"]
               - ranked[1][1]["worst_language_exact_rate"])
        if gap < margin:
            return {"decision": "INCONCLUSIVE", "winner": None,
                    "reason": f"Top two worst-language rates differ by "
                              f"{gap:.4f} (< {margin:.2f} margin). Per plan "
                              "§3.2 the smoke is inconclusive — repeat with "
                              "more seeds (43, 44) and/or larger n_train "
                              "(4000); do NOT declare a winner.",
                    "ranked": ranked_out, "not_run": not_run,
                    "gap_top_two": round(gap, 4)}
    reason = (f"{top_bb} has the highest worst-language section-exact rate "
              f"({top_r['worst_language_exact_rate']:.4f})"
              + (f", {ranked[0][1]['worst_language_exact_rate'] - ranked[1][1]['worst_language_exact_rate']:.4f} "
                 "above the runner-up." if len(ranked) >= 2 else "."))
    if not_run:
        reason += (f" NOTE: {not_run} did NOT run — this winner is "
                   "PROVISIONAL until the NOT-RUN backbone is re-run on the "
                   "identical split; the full run must not start on a "
                   "provisional winner without coordinator sign-off.")
        return {"decision": "PROVISIONAL-WINNER", "winner": top_bb,
                "reason": reason, "ranked": ranked_out, "not_run": not_run}
    return {"decision": "WINNER", "winner": top_bb, "reason": reason,
            "ranked": ranked_out, "not_run": not_run}


# ---------------------------------------------------------------------------
# CPU dry-run
# ---------------------------------------------------------------------------

def dry_run_cpu(cfg: dict, out_path: Path | None) -> dict:
    """Everything verifiable without torch/GPU. No model is trained, no
    smoke score is produced (there is no score to produce without a GPU).
    """
    import smoke_backbones as sb
    from laya_v7_classifier import (ISSUES, FACTS, ENUMS,
                                    load_corpus_jsonl, encode_labels,
                                    score_label_predictions)
    import recall_eval as hre

    report: dict = {"mode": "dry-run-cpu", "gpu": False,
                    "config": str(CONFIG_DEFAULT), "checks": {}}
    hp = cfg["smoke_hyperparameters_identical_for_all_backbones"]
    train_file = REPO_ROOT / cfg["_train_file"]
    val_file = REPO_ROOT / cfg["_val_file"]
    kaanoon_file = REPO_ROOT / cfg["_kaanoon_file"]

    # 1. Grouped split (pure python; this is the plan §3.2 BLOCKER check —
    #    v8 records must group by scenario_family_id, never collapse to
    #    a single empty signature).
    raw = sb.load_raw_jsonl(train_file)  # FileNotFoundError if absent
    split = sb.split_grouped_holdout(raw, n_train=hp["n_train"])
    if split["grouping"] != "scenario_family_id":
        raise ValueError(
            f"grouping is '{split['grouping']}', not 'scenario_family_id' — "
            "the plan §3.2 / Lane-4 L3-2 blocker is back. STOP.")
    report["checks"]["grouped_split"] = {
        "grouping": split["grouping"], "n_records": split["n_records"],
        "n_groups": split["n_groups"],
        "n_dev_groups_held_out": split["n_dev_groups"],
        "n_train_capped": split["n_train"], "n_dev": split["n_dev"],
        "per_language_train": split["per_language_train"],
        "per_language_dev": split["per_language_dev"]}

    # 2. Data loading + label encoding for the CURRENT head sizes.
    train_recs, _ = load_corpus_jsonl(str(train_file))
    val_recs, _ = load_corpus_jsonl(str(val_file))
    bad = 0
    for r in train_recs + val_recs:
        try:
            enc = encode_labels(r)
            assert len(enc["issue"]) == len(ISSUES)
            assert len(enc["fact"]) == len(FACTS)
        except Exception:  # noqa: BLE001 - counted, reported, fail below
            bad += 1
    if bad:
        raise ValueError(f"label encoding failed on {bad} records — STOP.")
    report["checks"]["loader_and_encoding"] = {
        "train_records": len(train_recs), "val_records": len(val_recs),
        "issues": len(ISSUES), "facts": len(FACTS),
        "enums": list(ENUMS.keys()), "encode_failures": 0,
        "note": "Run #1 label space was 11 issues / 28 facts / 3 enums; "
                "the current loader is 12 / 64 / 7. Smoke trains the "
                "current head sizes."}

    # 3. Kaanoon file loads through the same loader (scoring needs GPU).
    kaanoon_recs, _ = load_corpus_jsonl(str(kaanoon_file))
    report["checks"]["kaanoon_loads"] = {
        "n": len(kaanoon_recs),
        "langs": {l: sum(1 for r in kaanoon_recs if r["lang"] == l)
                  for l in ("en", "kn", "kn_roman")},
        "note": "Load check only — no Kaanoon score exists without a GPU."}

    # 4. Metric computation on dummy outputs (fixed slice, first 200 val).
    gold = val_recs[:200]

    def to_pred(r):
        return {"issues": {k: {"intent": v} for k, v in r["issues"].items()},
                "facts": {k: {"state": v} for k, v in r["facts"].items()},
                "enums": {k: {"value": v} for k, v in r["enums"].items()}}

    perfect = [to_pred(r) for r in gold]
    null = [{"issues": {k: {"intent": "uncertain"} for k in r["issues"]},
             "facts": {k: {"state": "unknown"} for k in r["facts"]},
             "enums": {k: {"value": v} for k, v in r["enums"].items()}}
            for r in gold]
    m_perfect = score_label_predictions(gold, perfect)
    m_null = score_label_predictions(gold, null)
    secs = [hre.predict_sections_from_stage1(p["issues"], p["facts"],
                                             p["enums"]) for p in perfect]
    sc = hre.score_predictions(gold, secs)
    report["checks"]["dummy_metrics_first_200_val"] = {
        "perfect_mean_macro_f1_issue_fact":
            m_perfect["mean_macro_f1_issue_fact"],
        "null_mean_macro_f1_issue_fact": m_null["mean_macro_f1_issue_fact"],
        "perfect_section_exact": f"{sc['exact_count']}/{sc['n']}",
        "quirk": "Macro-F1 counts classes absent from the slice as F1 0, "
                 "so perfect predictions score < 1.0 on a small slice "
                 "(0.875 here). Compare macro-F1 ONLY across backbones on "
                 "the SAME dev set."}

    # 5. Fail-loud probes (must raise, never silently pass).
    probes: dict = {}
    try:
        sb.load_raw_jsonl(REPO_ROOT / "data/synthetic_v8/does_not_exist.jsonl")
        probes["missing_train_file"] = "NO ERROR (BAD)"
    except FileNotFoundError:
        probes["missing_train_file"] = "FileNotFoundError raised OK"
    try:
        from laya_v7_classifier import evaluate_checkpoint
        evaluate_checkpoint(REPO_ROOT / "models/does-not-exist/best/model.pt",
                            str(val_file))
        probes["missing_checkpoint"] = "NO ERROR (BAD)"
    except Exception as exc:  # noqa: BLE001 - the loud error IS the check
        probes["missing_checkpoint"] = (f"{type(exc).__name__} raised OK: "
                                        f"{str(exc)[:120]}")
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "smoke_backbones.py"),
         "--part", "b", "--n-train", str(hp["n_train"]),
         "--train-file", str(train_file), "--val-file", str(val_file)],
        capture_output=True, text=True)
    probes["smoke_cli_on_cpu"] = {
        "exit_code": proc.returncode,
        "expected": "2 (no transformers/torch on this VM); no scores "
                    "reported from this VM."}
    report["checks"]["fail_loud_probes"] = probes
    report["checks"]["decision_function_self_test"] = {
        "winner_case": decide(
            {"a": {"status": "RUN", "worst_language_exact_rate": 0.60,
                   "licence": "MATCH"},
             "b": {"status": "RUN", "worst_language_exact_rate": 0.50,
                   "licence": "MATCH"}}, cfg["_margin"]),
        "tie_case": decide(
            {"a": {"status": "RUN", "worst_language_exact_rate": 0.60,
                   "licence": "MATCH"},
             "b": {"status": "RUN", "worst_language_exact_rate": 0.59,
                   "licence": "MATCH"}}, cfg["_margin"]),
        "not_run_case": decide(
            {"a": {"status": "RUN", "worst_language_exact_rate": 0.60,
                   "licence": "MATCH"},
             "b": {"status": "NOT-RUN",
                   "worst_language_exact_rate": None}}, cfg["_margin"])}
    report["gpu_only_remaining"] = [
        "VRAM smoke per backbone (scripts/vram_smoke_v8.py)",
        "Part (a) tokenizer audit (needs transformers)",
        "Part (b) 1-epoch smoke-F1 for all three backbones (needs torch+GPU)",
        "Post-smoke evals: fixed dev 617, Kaanoon-28, Brutal-230, 16-Q",
        "Decision application on measured (not dummy) numbers"]
    if out_path:
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False),
                            encoding="utf-8")
        print(f"Wrote dry-run report: {out_path}")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return report


# ---------------------------------------------------------------------------
# Full GPU run
# ---------------------------------------------------------------------------

def _run(cmd: list[str], what: str) -> subprocess.CompletedProcess:
    print(f"$ {' '.join(cmd)}")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    print(proc.stdout[-3000:])
    if proc.stderr:
        print(proc.stderr[-2000:], file=sys.stderr)
    if proc.returncode != 0:
        raise RuntimeError(f"{what} failed (exit {proc.returncode}). "
                           "No substitute result will be used — see output "
                           "above for the exact error.")
    return proc


def run_full(cfg: dict, out_path: Path, work_dir: Path) -> dict:
    """GPU run. Every step fails loudly; a failed backbone is NOT-RUN."""
    import smoke_backbones as sb

    hp = cfg["smoke_hyperparameters_identical_for_all_backbones"]
    train_file = str(REPO_ROOT / cfg["_train_file"])
    val_file = str(REPO_ROOT / cfg["_val_file"])
    kaanoon_file = str(REPO_ROOT / cfg["_kaanoon_file"])
    work_dir.mkdir(parents=True, exist_ok=True)
    report: dict = {"mode": "full-gpu", "config": str(CONFIG_DEFAULT),
                    "precision_discrepancy": "part (b) trains --fp16; the "
                    "full run uses --bf16. Winner must be re-confirmed "
                    "under --bf16 at the 2k full-run step (plan §3.5).",
                    "backbones": {}}

    # Preflight: torch + CUDA + licences. Any failure here stops everything.
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError(f"torch is not installed ({exc}) — cannot run "
                           "the smoke on this machine. No scores computed.")
    if not torch.cuda.is_available():
        raise RuntimeError("torch is installed but no CUDA GPU is visible — "
                           "the smoke needs a GPU. No scores computed.")
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    licences = sb.verify_licences()
    for name, status in licences.items():
        print(f"licence {name}: {status}")
    report["licences"] = licences

    # VRAM smoke per backbone (plan §3.4.1 gate, v8-aware script).
    for bb in cfg["backbones"]:
        vram_out = work_dir / f"vram_{bb.replace('/', '_')}.json"
        proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "vram_smoke_v8.py"),
             "--backbone", bb, "--train-file", train_file,
             "--max-seq-len", str(hp["max_seq_len"]),
             "--json-out", str(vram_out)], capture_output=True, text=True)
        print(proc.stdout[-2000:])
        if proc.returncode != 0:
            report["backbones"].setdefault(bb, {})["vram_smoke"] = {
                "status": "NOT-RUN", "error": proc.stderr[-800:]}
            print(f"VRAM smoke FAILED for {bb} — backbone NOT-RUN for "
                  "part (b) as well (a backbone that cannot pass the VRAM "
                  "gate cannot train).", file=sys.stderr)
            report["backbones"][bb]["status"] = "NOT-RUN"
            report["backbones"][bb]["reason"] = "VRAM smoke failed"
            continue
        report["backbones"].setdefault(bb, {})["vram_smoke"] = (
            json.loads(vram_out.read_text(encoding="utf-8")))

    # Part (a) tokenizer audit (all backbones at once).
    report["part_a_tokenizer_audit"] = sb.part_a_tokenizer_audit(
        train_file, val_file)
    # Part (b) 1-epoch smoke-F1 (identical exposure for all backbones).
    # A backbone that part (b) marks NOT-RUN keeps that status; the
    # decision step below handles it — no number is invented for it.
    part_b = sb.part_b_smoke_f1(train_file, val_file,
                                n_train=hp["n_train"],
                                epochs=hp["epochs"],
                                work_dir=str(work_dir / "part_b"))
    report["part_b_smoke_f1"] = part_b

    # Post-smoke evals per RUN backbone: fixed dev 617, Kaanoon-28,
    # Brutal-230 + 16-Q through the integrated backtest.
    from laya_v7_classifier import evaluate_checkpoint
    import recall_eval as hre
    per_bb: dict = {}
    for bb in cfg["backbones"]:
        entry = part_b.get("backbones", {}).get(bb, {})
        if entry.get("status") != "RUN":
            per_bb[bb] = {"status": "NOT-RUN",
                          "reason": entry.get("status", "not run")}
            continue
        ckpt = (work_dir / "part_b" /
                ("model_" + bb.replace("/", "_")) / "best" / "model.pt")
        if not ckpt.is_file():
            per_bb[bb] = {"status": "NOT-RUN",
                          "reason": f"checkpoint missing after RUN: {ckpt}"}
            continue
        worst = entry.get("worst_language_exact_rate")
        per_bb[bb] = {"status": "RUN", "worst_language_exact_rate": worst,
                      "section_exact_overall": entry.get("section_exact_overall"),
                      "per_language": entry.get("per_language"),
                      "licence": ("MATCH" if "MATCH" in licences.get(bb, "")
                                  else "UNVERIFIED")}
        # Fixed dev 617 (label metrics + section-exact).
        metrics, gold, preds = evaluate_checkpoint(
            str(ckpt), val_file, device="cuda", return_predictions=True)
        secs = [hre.predict_sections_from_stage1(p["issues"], p["facts"],
                                                 p["enums"]) for p in preds]
        dev_sc = hre.score_predictions(gold, secs)
        dev_sc.pop("rows", None)
        per_bb[bb]["fixed_dev_617"] = {
            "mean_macro_f1_issue_fact": metrics["mean_macro_f1_issue_fact"],
            "section_exact": f"{dev_sc['exact_count']}/{dev_sc['n']}",
            "section_exact_rate": dev_sc["exact_rate"]}
        # Kaanoon-28 (same path; labels are graph-derived, not a gate).
        k_metrics, k_gold, k_preds = evaluate_checkpoint(
            str(ckpt), kaanoon_file, device="cuda", return_predictions=True)
        k_secs = [hre.predict_sections_from_stage1(p["issues"], p["facts"],
                                                   p["enums"]) for p in k_preds]
        k_sc = hre.score_predictions(k_gold, k_secs)
        k_sc.pop("rows", None)
        per_bb[bb]["kaanoon_28"] = {
            "mean_macro_f1_issue_fact":
                k_metrics["mean_macro_f1_issue_fact"],
            "section_exact": f"{k_sc['exact_count']}/{k_sc['n']}",
            "section_exact_rate": k_sc["exact_rate"]}
        # Brutal-230 + 16-Q via the integrated backtest (classifier mode).
        for suite in ("brutal", "16q"):
            out_json = work_dir / f"backtest_{suite}_{bb.replace('/', '_')}.json"
            _run([sys.executable,
                  str(REPO_ROOT / "tests" / "integrated_backtest.py"),
                  "--mode", "classifier", "--checkpoint", str(ckpt),
                  "--suite", suite, "--json-out", str(out_json)],
                 f"integrated backtest {suite} for {bb}")
            per_bb[bb][f"backtest_{suite}"] = json.loads(
                out_json.read_text(encoding="utf-8"))
    report["per_backbone"] = per_bb
    report["decision"] = decide(per_bb, cfg["_margin"])
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False),
                        encoding="utf-8")
    print(json.dumps(report["decision"], indent=2))
    print(f"Wrote full smoke report: {out_path}")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(CONFIG_DEFAULT))
    ap.add_argument("--out", default=None,
                    help="JSON report path (dry-run default: "
                         "docs/hardcore/gap-hunt-10x/smoke_dry_run_cpu.json)")
    ap.add_argument("--work-dir", default="/tmp/smoke_backbone_10x",
                    help="GPU-run working dir (subset files, checkpoints).")
    ap.add_argument("--dry-run-cpu", action="store_true",
                    help="CPU-only verification; never touches torch/GPU.")
    args = ap.parse_args(argv)
    cfg = load_config(Path(args.config))  # fails loudly on bad config
    if args.dry_run_cpu:
        out = Path(args.out) if args.out else (
            REPO_ROOT / "docs" / "hardcore" / "gap-hunt-10x" /
            "smoke_dry_run_cpu.json")
        dry_run_cpu(cfg, out)
        return 0
    out = Path(args.out) if args.out else Path(args.work_dir) / "report.json"
    run_full(cfg, out, Path(args.work_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

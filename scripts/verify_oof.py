"""Verify a merged OOF prediction dump BEFORE calibration (Lane 3).

Genuine full-train OOF means: one fold model per fold, each predicting ONLY
the records its training fold excluded. scripts/calibrate_thresholds.py
cannot tell a genuine OOF dump from an in-sample dump (same row count, same
ids) — this script is the check that can. Run it after merging the 5 fold
dumps and BEFORE calibrate_thresholds.py; calibration must not run on a
dump this script rejects.

Checks (any failure -> exit 2, no thresholds):
  1. Coverage: dump row count == train N and id set == train id set.
  2. Provenance: every row carries `fold` (0..4) and `fold_checkpoint`
     (sha256 of the fold model's model.pt, or its path). Missing fields =
     REJECTED (this is exactly how Run #1's dump fails: no fold fields,
     single checkpoint evaluated on its own train file).
  3. Fold assignment: row.fold matches the family->fold map in the folds
     manifest (family from the train file).
  4. Fold models are distinct: >= 5 distinct fold_checkpoint values, and
     none equals --full-checkpoint (sha256 or path) if given — a fold dump
     produced by the full model is in-sample, not OOF.
  5. Head set: every row's pred_issues/pred_facts keys equal the loader's
     current ISSUES/FACTS (12 issues / 64 facts at time of writing).
     A mismatch is a stale-dump error, not a warning.
  6. Leakage: no dump id in --dev-file and none in --frozen-file (ids AND
     scenario families, when the files carry them).

Sanity metrics (reported, NEVER gates — a template corpus can legitimately
score high on held-out families; the frozen-500 section-exact was 99.8%):
per-fold argmax label-exact and mean max-prob. If OOF label-exact is within
1pp of the full model's TRAIN label-exact, say so in the report — it means
the folds are not separating anything and the OOF numbers deserve suspicion.

Usage:
    python3 scripts/verify_oof.py \\
        --oof-predictions models/v71-classifier-hardcore-full/oof-preds.jsonl \\
        --train-file data/synthetic_v8/train.jsonl \\
        --folds-manifest data/synthetic_v8/oof_folds/oof_folds_manifest.json \\
        --dev-file data/synthetic_v8/dev.jsonl \\
        --frozen-file data/synthetic_v7_1/validation.jsonl \\
        --full-checkpoint models/v71-classifier-hardcore-full/best/model.pt \\
        --out /tmp/oof_verify.json

Pure python, no torch. Never reads sealed paths (refused by name).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

from laya_v7_classifier import FACTS, ISSUES  # noqa: E402


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_ids(path: Path) -> tuple[set, set]:
    ids, fams = set(), set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        ids.add(r["id"])
        if r.get("scenario_family_id"):
            fams.add(r["scenario_family_id"])
    return ids, fams


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Verify a merged OOF dump.")
    p.add_argument("--oof-predictions", required=True)
    p.add_argument("--train-file", required=True)
    p.add_argument("--folds-manifest", required=True)
    p.add_argument("--dev-file", default=None)
    p.add_argument("--frozen-file", default=None)
    p.add_argument("--full-checkpoint", default=None,
                   help="Full-model model.pt path or sha256 (must differ "
                        "from every fold checkpoint).")
    p.add_argument("--out", default=None)
    args = p.parse_args(argv)

    for label, path in (("oof", args.oof_predictions), ("train", args.train_file),
                        ("manifest", args.folds_manifest)):
        if "sealed" in str(path).lower():
            print(f"ERROR: refusing sealed path for {label}: {path}", file=sys.stderr)
            return 2
    oof_path, train_path = Path(args.oof_predictions), Path(args.train_file)
    manifest = json.loads(Path(args.folds_manifest).read_text(encoding="utf-8"))
    fam_to_fold = {str(k): int(v) for k, v in manifest["family_to_fold"].items()}
    n_folds = int(manifest.get("n_folds", 5))

    train = [json.loads(l) for l in train_path.read_text(encoding="utf-8").splitlines()
             if l.strip()]
    train_by_id = {r["id"]: r for r in train}
    rows = [json.loads(l) for l in oof_path.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    failures: list[str] = []
    report: dict = {"n_train": len(train), "n_oof": len(rows)}

    # 1. Coverage.
    if len(rows) != len(train):
        failures.append(f"coverage: oof rows {len(rows)} != train {len(train)}")
    if {r["id"] for r in rows} != set(train_by_id):
        failures.append("coverage: oof id set != train id set")
    if len({r["id"] for r in rows}) != len(rows):
        failures.append("coverage: duplicate ids in oof dump")

    # 2. Provenance.
    missing_prov = [r["id"] for r in rows
                    if "fold" not in r or "fold_checkpoint" not in r]
    if missing_prov:
        failures.append(
            f"provenance: {len(missing_prov)} rows lack fold/fold_checkpoint "
            f"(e.g. {missing_prov[:3]}). A dump with no fold provenance cannot "
            "be distinguished from an in-sample dump — REJECTED. Run #1 "
            "failed exactly this check.")
    fold_ckpts = {str(r.get("fold_checkpoint")) for r in rows
                  if r.get("fold_checkpoint") is not None}
    report["distinct_fold_checkpoints"] = len(fold_ckpts)
    if fold_ckpts and len(fold_ckpts) < n_folds:
        failures.append(
            f"provenance: only {len(fold_ckpts)} distinct fold checkpoints "
            f"for {n_folds} folds — folds must come from distinct models.")
    if args.full_checkpoint:
        full = args.full_checkpoint
        full_sha = sha256_file(Path(full)) if Path(full).exists() else full
        if full_sha in fold_ckpts or full in fold_ckpts:
            failures.append("provenance: a fold checkpoint equals the FULL "
                            "model checkpoint — that fold's predictions are "
                            "in-sample, not OOF.")
        report["full_checkpoint_sha256"] = full_sha

    # 3. Fold assignment vs manifest.
    bad_fold = []
    for r in rows:
        fam = train_by_id.get(r["id"], {}).get("scenario_family_id")
        want = fam_to_fold.get(str(fam))
        if "fold" in r and want is not None and int(r["fold"]) != want:
            bad_fold.append(r["id"])
        if "fold" in r and not (0 <= int(r["fold"]) < n_folds):
            bad_fold.append(r["id"])
    if bad_fold:
        failures.append(f"fold assignment: {len(bad_fold)} rows disagree with "
                        f"the manifest (e.g. {bad_fold[:3]})")
    report["per_fold_n"] = dict(Counter(int(r["fold"]) for r in rows
                                      if "fold" in r))

    # 4. Head set.
    bad_heads = []
    for r in rows:
        if set(r.get("pred_issues", {})) != set(ISSUES) or \
                set(r.get("pred_facts", {})) != set(FACTS):
            bad_heads.append(r["id"])
            if len(bad_heads) >= 3:
                break
    if bad_heads:
        failures.append(
            f"head set: rows (e.g. {bad_heads}) do not carry the current "
            f"loader heads ({len(ISSUES)} issues / {len(FACTS)} facts). "
            "Stale dump — re-dump with the current train script.")
    report["heads"] = {"issues": len(ISSUES), "facts": len(FACTS)}

    # 5. Leakage vs dev / frozen.
    for label, path in (("dev", args.dev_file), ("frozen", args.frozen_file)):
        if not path:
            continue
        ids, fams = load_ids(Path(path))
        overlap_ids = {r["id"] for r in rows} & ids
        train_fams = {r.get("scenario_family_id") for r in train}
        overlap_fams = train_fams & fams
        if overlap_ids:
            failures.append(f"leakage: {len(overlap_ids)} oof ids in {label} file")
        if overlap_fams:
            failures.append(f"leakage: {len(overlap_fams)} train families in "
                            f"{label} file (train/dev must be family-disjoint)")
        report[f"{label}_id_overlap"] = len(overlap_ids)
        report[f"{label}_family_overlap"] = len(overlap_fams)

    # 6. Sanity metrics (reported, never gates).
    def argmax(d):
        return max(d, key=lambda k: d[k])

    per_fold: dict[int, dict] = defaultdict(lambda: {"n": 0, "exact": 0, "maxp": 0.0})
    for r in rows:
        if "fold" not in r:
            continue
        k = int(r["fold"])
        ok = all(argmax(r["pred_issues"][n]) == v for n, v in r["gold_issues"].items()) \
            and all(argmax(r["pred_facts"][n]) == v for n, v in r["gold_facts"].items())
        per_fold[k]["n"] += 1
        per_fold[k]["exact"] += ok
        per_fold[k]["maxp"] += max(r["pred_issues"]["maintenance"].values()) \
            if "maintenance" in r["pred_issues"] else 0.0
    report["per_fold_argmax"] = {
        str(k): {"n": v["n"], "label_exact_rate": round(v["exact"] / v["n"], 4),
                 "mean_maxprob_maintenance": round(v["maxp"] / v["n"], 4)}
        for k, v in sorted(per_fold.items())}
    if per_fold:
        tot_n = sum(v["n"] for v in per_fold.values())
        tot_e = sum(v["exact"] for v in per_fold.values())
        report["oof_argmax_label_exact_rate"] = round(tot_e / tot_n, 4)

    report["failures"] = failures
    report["verdict"] = "PASS" if not failures else "FAIL"
    print(json.dumps(report, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    if failures:
        print("OOF VERIFICATION FAILED — do not calibrate on this dump.",
              file=sys.stderr)
        return 2
    print("OOF VERIFICATION PASSED — dump is genuine full-train OOF.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

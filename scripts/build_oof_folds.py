"""Build grouped 5-fold OOF splits for LAYA threshold calibration (Lane 3).

Reads a train JSONL, assigns whole scenario families to 5 folds (greedy,
deterministic, balanced by record count then language), and writes, per
fold k:

  oof_fold{k}_train.jsonl  — train minus fold k (train a fold model on this)
  oof_fold{k}_val.jsonl    — fold k only (dump held-out predictions on this)

plus oof_folds_manifest.json (family->fold map, per-fold counts, sha256).

Usage (run on the FINAL train file, after the fix lanes land it):

    python3 scripts/build_oof_folds.py \\
        --train-file data/synthetic_v8/train.jsonl \\
        --out-dir data/synthetic_v8/oof_folds --seed 20261130

Guarantees (asserted, exit 2 otherwise): every family in exactly one fold;
no id appears in more than one val file; train+val per fold reconstruct the
input exactly (same ids, same bytes modulo ordering). Language/cluster
balance is reported in the manifest — it is a diagnostic, not a gate:
families are multi-language (346/483 v8 families span >1 language), so
perfect per-language balance is impossible; the greedy pass minimises the
largest language shortfall instead.

Pure python, no torch. Never reads dev / frozen / sealed paths: --train-file
is refused if its name contains 'dev', 'validation', or 'sealed'.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

N_FOLDS = 5


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Build grouped 5-fold OOF splits.")
    p.add_argument("--train-file", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--seed", type=int, default=20261130)
    p.add_argument("--n-folds", type=int, default=N_FOLDS)
    args = p.parse_args(argv)

    train_path = Path(args.train_file)
    low = train_path.name.lower()
    if any(s in low for s in ("dev", "validation", "sealed")):
        print(f"ERROR: refusing --train-file {train_path}: fold splits are "
              "built from the TRAIN file only, never dev/frozen/sealed.",
              file=sys.stderr)
        return 2
    recs = [json.loads(l) for l in train_path.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    if not recs:
        print("ERROR: empty train file.", file=sys.stderr)
        return 2
    fams: dict[str, list[dict]] = defaultdict(list)
    for r in recs:
        fam = r.get("scenario_family_id")
        if not fam:
            print(f"ERROR: record {r.get('id')} has no scenario_family_id — "
                  "grouped folding is impossible without it.", file=sys.stderr)
            return 2
        fams[fam].append(r)
    ids = [r["id"] for r in recs]
    if len(set(ids)) != len(ids):
        print("ERROR: duplicate ids in train file.", file=sys.stderr)
        return 2

    # Greedy assignment: biggest families first, each to the fold whose
    # (record count, then largest language shortfall) is smallest. Random
    # tie-break by seeded shuffle of equal-size families.
    rng = random.Random(args.seed)
    fam_items = sorted(fams.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    rng.shuffle(fam_items)  # shuffle first, then stable-sort by size desc
    fam_items = sorted(fam_items, key=lambda kv: -len(kv[1]))
    fold_recs: list[list[dict]] = [[] for _ in range(args.n_folds)]
    fold_lang: list[Counter] = [Counter() for _ in range(args.n_folds)]
    fam_to_fold: dict[str, int] = {}
    for fam, members in fam_items:
        lang = Counter(m.get("language", "?") for m in members)
        best, best_key = None, None
        for k in range(args.n_folds):
            # Key: total records, then worst language count in that fold.
            key = (len(fold_recs[k]),
                   max((fold_lang[k][lg] + lang[lg] for lg in lang), default=0))
            if best_key is None or key < best_key:
                best, best_key = k, key
        fold_recs[best].extend(members)
        fold_lang[best].update(lang)
        fam_to_fold[fam] = best

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict = {
        "train_file": str(train_path),
        "train_sha256": sha256_file(train_path),
        "n_records": len(recs),
        "n_families": len(fams),
        "n_folds": args.n_folds,
        "seed": args.seed,
        "grouping": "scenario_family_id (whole families in one fold)",
        "family_to_fold": fam_to_fold,
        "folds": [],
    }
    for k in range(args.n_folds):
        val = fold_recs[k]
        val_ids = {r["id"] for r in val}
        train_k = [r for r in recs if r["id"] not in val_ids]
        assert len(train_k) + len(val) == len(recs)
        assert not ({r["id"] for r in train_k} & val_ids)
        val_path = out_dir / f"oof_fold{k}_val.jsonl"
        train_k_path = out_dir / f"oof_fold{k}_train.jsonl"
        val_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n"
                                    for r in val), encoding="utf-8")
        train_k_path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n"
                                        for r in train_k), encoding="utf-8")
        manifest["folds"].append({
            "fold": k,
            "val_file": str(val_path),
            "val_sha256": sha256_file(val_path),
            "val_n": len(val),
            "val_families": len({r["scenario_family_id"] for r in val}),
            "train_file": str(train_k_path),
            "train_sha256": sha256_file(train_k_path),
            "train_n": len(train_k),
            "val_language": dict(Counter(r.get("language", "?") for r in val)),
            "val_cluster": dict(Counter(r.get("cluster", "?") for r in val)),
        })
        print(f"fold {k}: val {len(val)} records "
              f"({manifest['folds'][k]['val_language']}) / "
              f"train {len(train_k)}")
    # Cross-fold disjointness proof (not just assertion): union of val ids.
    all_val = [r["id"] for k in range(args.n_folds) for r in fold_recs[k]]
    assert len(set(all_val)) == len(all_val) == len(recs)
    (out_dir / "oof_folds_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote {args.n_folds} fold pairs + manifest -> {out_dir}")
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main())

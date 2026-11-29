"""Graph-10x Lane 06 — truly grouped train/dev split (v2).

Builds a NEW grouped split from the frozen 8,000-record synthetic corpus
(``data/synthetic_v7_1/train.jsonl`` + ``validation.jsonl``) WITHOUT touching
either file or the frozen-split manifest. Output goes to a NEW directory
(``data/synthetic_v7_1_grouped_v2/`` by default) with its own manifest.

Grouping rule (the "family")
---------------------------
A row's family is its canonical scenario signature::

    (sorted canonical block names, full label tuple)

where the label tuple is (issues, facts, enums) with every value as a
string, and a canonical block name strips a leading ``kn_`` language
prefix and a trailing ``_colloq`` suffix (``kn_custody_colloq`` ->
``custody``). Rows sharing an exact normalised text are unioned into the
same family as well (exact-duplicate / reworded-duplicate guard). Whole
families — never individual rows — are assigned to train or dev, so no
family appears on both sides. Measured on the 8,000-row pool this yields
359 families (largest 91 rows, median 22); 358/359 span more than one
language, i.e. translation siblings stay together by construction.

Why NOT individual-block linking
--------------------------------
Linking rows that share ANY single block (the rule behind the earlier
``data/synthetic_v7_1_balanced/grouped_dev.jsonl``) collapses the pool
into 93 components, the largest holding 3,514 of 8,000 rows: a dev set
drawn from the remaining components systematically excludes the most
common scenarios. The family-signature rule keeps the dev representative
while still guaranteeing zero shared families. The residual risk is
disclosed, not hidden: individual blocks DO recur across the split
(template phrasing is shared), so the manifest reports the shared-block
count and the max train/dev TF-cosine alongside the zero family overlap.
This split measures generalisation to unseen scenario families, not to
unseen template wording.

What this split is NOT
----------------------
* It does NOT replace the frozen 500 split (``validation.jsonl`` stays
  byte-identical; its SHA is recorded in the manifest for proof).
* Its evidence-mode number is NOT comparable to the frozen-split 258/500:
  different items, different (harder) grouping. Report both, labelled.
* Expected sections are still graph-derived (``tests/recall_eval.py`` runs
  Stage 2 on each record's gold labels), so the number measures Stage-1
  extraction under grouped conditions — never graph correctness. The
  graph-oracle gate (``scripts/graph10x_oracle.py``) is the separate
  instrument for graph correctness.

Pure python — no torch, no GPU, no training. Deterministic given --seed.

Usage (from the repo root)::

    python3 scripts/graph10x_grouped_split.py
    python3 scripts/graph10x_grouped_split.py --dev-size 500 --seed 7102
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
FROZEN_DIR = REPO_ROOT / "data" / "synthetic_v7_1"
DEFAULT_INPUTS = (FROZEN_DIR / "train.jsonl", FROZEN_DIR / "validation.jsonl")
DEFAULT_OUTPUT_DIR = REPO_ROOT / "data" / "synthetic_v7_1_grouped_v2"
DEFAULT_SEED = 7102
DEFAULT_DEV_SIZE = 500
DEFAULT_TOLERANCE = 30
SEARCH_ATTEMPTS = 4096

TOKEN_RE = re.compile(r"[^\s.,;:!?\"'“”‘’()\[\]{}]+", re.UNICODE)

Row = dict[str, Any]
FamilyKey = tuple[tuple[str, ...], tuple[tuple[str, str], ...], tuple[tuple[str, str], ...], tuple[tuple[str, str], ...]]


def normalize_text(text: str) -> str:
    """Unicode NFKC / casefold / whitespace normalisation (as the A5 audit)."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def canonical_block(block: str) -> str:
    """Strip the language prefix / colloquial suffix from a block name."""
    if block.startswith("kn_"):
        block = block[3:]
    if block.endswith("_colloq"):
        block = block[:-7]
    return block


def family_key(row: Row) -> FamilyKey:
    """Canonical scenario signature: (sorted canonical blocks, full labels)."""
    blocks = tuple(sorted(canonical_block(b) for b in row["meta"]["blocks"]))
    labels = (
        tuple(sorted((k, str(v)) for k, v in (row.get("issues") or {}).items())),
        tuple(sorted((k, str(v)) for k, v in (row.get("facts") or {}).items())),
        tuple(sorted((k, str(v)) for k, v in (row.get("enums") or {}).items())),
    )
    return (blocks,) + labels  # type: ignore[return-value]


def family_id(row: Row) -> str:
    """Stable 16-hex id for a row's family (recorded on emitted rows)."""
    return hashlib.sha256(repr(family_key(row)).encode("utf-8")).hexdigest()[:16]


def families(rows: list[Row]) -> list[list[int]]:
    """Partition row indices into families (family key + exact text union)."""
    by_key: dict[FamilyKey, list[int]] = defaultdict(list)
    for i, row in enumerate(rows):
        by_key[family_key(row)].append(i)
    keys = list(by_key)
    parent = list(range(len(keys)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    text_owner: dict[str, int] = {}
    for ki, key in enumerate(keys):
        for i in by_key[key]:
            t = normalize_text(rows[i]["text"])
            owner = text_owner.setdefault(t, ki)
            ra, rb = root(ki), root(owner)
            if ra != rb:
                parent[ra] = rb
    merged: dict[int, list[int]] = defaultdict(list)
    for ki, key in enumerate(keys):
        merged[root(ki)].extend(by_key[key])
    return list(merged.values())


def _profile(idxs: list[int], rows: list[Row]) -> Counter:
    counts: Counter = Counter()
    for i in idxs:
        row = rows[i]
        counts["language", row["lang"]] += 1
        counts["cluster", row["meta"].get("cluster", "?")] += 1
        for issue, state in (row.get("issues") or {}).items():
            if state == "requested":
                counts["issue", issue] += 1
    return counts


def select_dev(
    groups: list[list[int]],
    rows: list[Row],
    *,
    dev_size: int = DEFAULT_DEV_SIZE,
    tolerance: int = DEFAULT_TOLERANCE,
    seed: int = DEFAULT_SEED,
) -> tuple[list[int], list[int]]:
    """Choose whole families for dev (~dev_size rows), stratified by
    language / requested-issue / cluster coverage. Deterministic.

    A candidate dev is valid only if every requested issue, every language
    and every cluster present in the pool is present in BOTH dev and train.
    Among valid candidates the one whose language + issue proportions are
    closest to the pool proportions wins.
    """
    sizes = [len(g) for g in groups]
    profiles = [_profile(g, rows) for g in groups]
    totals = Counter()
    for p in profiles:
        totals.update(p)
    required = {k for k in totals if k[0] in ("language", "issue", "cluster")}
    lower, upper = dev_size - tolerance, dev_size + tolerance
    eligible = [i for i, s in enumerate(sizes) if s <= upper]
    if not eligible:
        raise ValueError("grouped split infeasible: no family fits the dev window")
    rng = random.Random(seed)
    # Rare labels first: reserve a family carrying each rare key before fill.
    groups_by_label = {
        key: tuple(i for i in eligible if 0 < profiles[i][key] < totals[key])
        for key in required
    }
    for key, holders in groups_by_label.items():
        if not holders:
            raise ValueError(f"grouped split infeasible: label {key} cannot be split")
    rare_first = sorted(required, key=lambda k: (len(groups_by_label[k]), k))
    best: tuple[int, ...] = ()
    best_score = float("inf")
    for _ in range(SEARCH_ATTEMPTS):
        selected: list[int] = []
        counts: Counter = Counter()
        n_rows = 0
        ok = True
        for key in rare_first:
            if counts[key]:
                continue
            choices = [i for i in groups_by_label[key]
                       if i not in selected and n_rows + sizes[i] <= upper]
            if not choices:
                ok = False
                break
            weights = [1 / sizes[i] for i in choices]
            i = rng.choices(choices, weights=weights)[0]
            selected.append(i)
            counts.update(profiles[i])
            n_rows += sizes[i]
        if not ok:
            continue
        filler = [i for i in eligible if i not in selected]
        rng.shuffle(filler)
        candidates = [tuple(selected)] if n_rows >= lower else []
        for i in filler:
            if n_rows + sizes[i] > upper:
                continue
            selected.append(i)
            n_rows += sizes[i]
            if n_rows >= lower:
                candidates.append(tuple(selected))
        for cand in candidates:
            cand_rows = sum(sizes[i] for i in cand)
            cand_counts: Counter = Counter()
            for i in cand:
                cand_counts.update(profiles[i])
            if not all(0 < cand_counts[k] < totals[k] for k in required):
                continue
            err = 0.0
            for k in required:
                pool_p = totals[k] / sum(sizes)
                dev_p = cand_counts[k] / cand_rows
                err += (dev_p - pool_p) ** 2
            if err < best_score:
                best_score = err
                best = cand
    if not best:
        raise ValueError("grouped split infeasible: no valid dev selection found")
    dev_idx = {i for g in best for i in groups[g]}
    train_idx = [i for i in range(len(rows)) if i not in dev_idx]
    dev_rows = sorted(dev_idx)
    return train_idx, dev_rows


def _tf(text: str) -> Counter:
    return Counter(TOKEN_RE.findall(normalize_text(text)))


def _cosine(c1: Counter, n1: float, c2: Counter, n2: float) -> float:
    if n1 == 0.0 or n2 == 0.0:
        return 0.0
    return sum(c * c2.get(w, 0) for w, c in c1.items()) / (n1 * n2)


def verify_split(train: list[Row], dev: list[Row]) -> dict[str, Any]:
    """Leakage check. Hard guarantees: 0 shared families / texts / ids.
    Diagnostics: shared individual blocks, shared 8-grams, max TF cosine
    (same tokenisation as scripts/check_ngram_leakage.py)."""
    train_fams = {family_id(r) for r in train}
    dev_fams = {family_id(r) for r in dev}
    train_texts = {normalize_text(r["text"]) for r in train}
    dev_texts = {normalize_text(r["text"]) for r in dev}
    train_ids = {r["id"] for r in train}
    dev_ids = {r["id"] for r in dev}
    train_blocks = {canonical_block(b) for r in train for b in r["meta"]["blocks"]}
    dev_blocks = {canonical_block(b) for r in dev for b in r["meta"]["blocks"]}

    def grams(text: str) -> set[str]:
        toks = normalize_text(text).split()
        return {" ".join(toks[i:i + 8]) for i in range(len(toks) - 7)}

    train_grams: set[str] = set()
    for r in train:
        train_grams |= grams(r["text"])
    shared_grams = sum(1 for r in dev if grams(r["text"]) & train_grams)
    dev_gram_total = sum(len(grams(r["text"])) for r in dev)

    # Max TF cosine dev-vs-train via an inverted index (exact, no sampling).
    train_tf = [_tf(r["text"]) for r in train]
    train_norm = [math.sqrt(sum(c * c for c in tf.values())) for tf in train_tf]
    postings: dict[str, list[int]] = defaultdict(list)
    for j, tf in enumerate(train_tf):
        for w in tf:
            postings[w].append(j)
    max_cos = 0.0
    max_pair: tuple[str, str] = ("", "")
    per_dev_max: list[float] = []
    for r in dev:
        tf = _tf(r["text"])
        n = math.sqrt(sum(c * c for c in tf.values()))
        dots: dict[int, float] = defaultdict(float)
        for w, c in tf.items():
            for j in postings.get(w, ()):  # shared-token candidates only
                dots[j] += c * train_tf[j][w]
        best = 0.0
        best_j = -1
        for j, dot in dots.items():
            cos = dot / (n * train_norm[j]) if n and train_norm[j] else 0.0
            if cos > best:
                best, best_j = cos, j
        per_dev_max.append(best)
        if best > max_cos:
            max_cos = best
            max_pair = (r["id"], train[best_j]["id"] if best_j >= 0 else "")
    per_dev_max.sort()
    result = {
        "shared_family_keys": len(train_fams & dev_fams),
        "shared_normalized_texts": len(train_texts & dev_texts),
        "shared_ids": len(train_ids & dev_ids),
        "shared_canonical_blocks": len(train_blocks & dev_blocks),
        "train_canonical_blocks": len(train_blocks),
        "dev_canonical_blocks": len(dev_blocks),
        "dev_rows_sharing_an_8gram_with_train": shared_grams,
        "dev_8grams_total": dev_gram_total,
        "max_tf_cosine_dev_vs_train": round(max_cos, 4),
        "max_cosine_pair_dev_train": list(max_pair),
        "median_of_per_dev_max_cosine": round(
            per_dev_max[len(per_dev_max) // 2], 4) if per_dev_max else 0.0,
        "mean_of_per_dev_max_cosine": round(
            sum(per_dev_max) / len(per_dev_max), 4) if per_dev_max else 0.0,
    }
    if result["shared_family_keys"] or result["shared_normalized_texts"] or result["shared_ids"]:
        raise ValueError(f"grouped split LEAKED: {result}")
    return result


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(
    inputs: tuple[Path, ...] = DEFAULT_INPUTS,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    *,
    dev_size: int = DEFAULT_DEV_SIZE,
    tolerance: int = DEFAULT_TOLERANCE,
    seed: int = DEFAULT_SEED,
) -> dict[str, Any]:
    resolved = output_dir.resolve()
    if resolved == FROZEN_DIR.resolve() or FROZEN_DIR.resolve() in resolved.parents:
        raise ValueError("refusing to write into/under the frozen corpus directory")
    rows: list[Row] = []
    frozen_shas: dict[str, str] = {}
    for path in inputs:
        frozen_shas[path.name] = _sha256(path)
        for line in path.open(encoding="utf-8"):
            if line.strip():
                rows.append(json.loads(line))
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("duplicate ids in input pool")
    groups = families(rows)
    train_idx, dev_idx = select_dev(groups, rows, dev_size=dev_size,
                                    tolerance=tolerance, seed=seed)
    train_rows = [rows[i] for i in train_idx]
    dev_rows = [rows[i] for i in dev_idx]
    leakage = verify_split(train_rows, dev_rows)
    output_dir.mkdir(parents=True, exist_ok=True)
    for part_rows, name in ((train_rows, "grouped_train.jsonl"),
                            (dev_rows, "grouped_dev.jsonl")):
        out: list[dict[str, Any]] = []
        for r in part_rows:
            row = json.loads(json.dumps(r))  # deep copy
            row.setdefault("meta", {})["grouped_v2_family"] = family_id(r)
            row["meta"]["grouped_v2_partition"] = (
                "train" if name.startswith("grouped_train") else "dev")
            out.append(row)
        with (output_dir / name).open("w", encoding="utf-8") as fh:
            for row in out:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def breakdown(part: list[Row]) -> dict[str, Any]:
        return {
            "by_language": dict(Counter(r["lang"] for r in part)),
            "by_cluster": dict(Counter(r["meta"].get("cluster", "?") for r in part)),
            "requested_issues": {k: sum(1 for r in part
                                        if (r.get("issues") or {}).get(k) == "requested")
                                 for k in sorted({i for r in part for i in (r.get("issues") or {})})},
            "n_families": len({family_id(r) for r in part}),
        }

    manifest = {
        "name": "synthetic_v7_1_grouped_v2",
        "seed": seed,
        "dev_target": dev_size,
        "dev_tolerance": tolerance,
        "n_total_pool": len(rows),
        "n_train": len(train_rows),
        "n_validation": len(dev_rows),
        "n_families_total": len(groups),
        "family_size_largest": max(len(g) for g in groups),
        "family_size_median": sorted(len(g) for g in groups)[len(groups) // 2],
        "grouping_rule": (
            "family = (sorted canonical block names, full label tuple "
            "(issues, facts, enums)); canonical block strips leading 'kn_' "
            "and trailing '_colloq'; rows sharing an exact normalised text "
            "are unioned into the same family. Whole families assigned to "
            "train or dev; no family appears on both sides."),
        "grouping_rule_not_used": (
            "Individual-block linking was measured and REJECTED for this "
            "split: it collapses the 8,000-row pool into 93 components with "
            "a 3,514-row giant, whose exclusion would make dev systematically "
            "exclude the most common scenarios. See scripts/graph10x_grouped_split.py."),
        "frozen_inputs_untouched": {
            "train.jsonl_sha256": frozen_shas.get("train.jsonl"),
            "validation.jsonl_sha256": frozen_shas.get("validation.jsonl"),
            "note": ("Frozen split files were read only; their SHAs above "
                     "must still match data/synthetic_v7_1/manifest.json "
                     "(validation 7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e)."),
        },
        "leakage_check": leakage,
        "leakage_check_interpretation": (
            "shared_family_keys / shared_normalized_texts / shared_ids are 0 "
            "by construction. shared_canonical_blocks and 8-gram overlap are "
            "DIAGNOSTICS, not leakage: template wording recurs across "
            "families by design. The max TF cosine is reported so the "
            "coordinator can see the closest train/dev wording pair."),
        "train_breakdown": breakdown(train_rows),
        "dev_breakdown": breakdown(dev_rows),
        "comparability_warning": (
            "Numbers on this split are NOT comparable to the frozen-split "
            "numbers (different items, harder grouping) or to the earlier "
            "grouped_dev (498, block-linked, train-7500 pool only). Report "
            "all three separately, labelled."),
        "expected_sections_note": (
            "Rows carry no expected_sections; expected sections are derived "
            "by running Stage 2 on gold labels (tests/recall_eval.py), so "
            "evidence-mode scores on this split measure Stage-1 extraction "
            "under grouped conditions, never graph correctness."),
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build the grouped v2 split (Lane 06).")
    ap.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR))
    ap.add_argument("--dev-size", type=int, default=DEFAULT_DEV_SIZE)
    ap.add_argument("--tolerance", type=int, default=DEFAULT_TOLERANCE)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = ap.parse_args(argv)
    manifest = build(DEFAULT_INPUTS, Path(args.output_dir),
                     dev_size=args.dev_size, tolerance=args.tolerance, seed=args.seed)
    print(json.dumps({k: manifest[k] for k in (
        "n_total_pool", "n_train", "n_validation", "n_families_total")}, indent=2))
    print(json.dumps(manifest["leakage_check"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

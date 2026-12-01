"""Build the leak-free v8 train/dev split (LAYA v8, leakfree variant).

Input:  data/synthetic_v8/merged_post_f4.jsonl (3,857 records, post-F4 corpus)
Output: data/synthetic_v8/train_leakfree.jsonl
        data/synthetic_v8/dev_leakfree.jsonl
        data/synthetic_v8/train_dev_split_leakfree_manifest.json

Problem being fixed: the published v8 split (train.jsonl 3,240 / dev.jsonl
617) is scenario-bundle-disjoint but NOT n-gram disjoint — 616/617 dev rows
share >= 1 word 8-gram of question_text with train, so dev is not a valid
held-out gate. This script rebuilds the split so that the train/dev pair has
ZERO shared 8-grams, on top of zero shared families / pair_groups and zero
exact-text overlap.

Rules:
- Grouping: by pair_group first, then scenario_family_id. Families and
  pair_groups that share records are fused into one atomic super-group, so
  neither a pair_group nor a scenario_family_id ever straddles the split.
- A split with 0 shared 8-grams must move whole 8-gram-connected components
  of the super-group graph (any group sharing an 8-gram with a group on the
  other side leaks). The script computes those components, then picks the
  union of components whose record count is the largest achievable dev size
  <= DEV_TARGET ("shrink dev to the largest size that achieves 0" when the
  ~617 target itself is unachievable), targeting ~3,240 train / ~617 dev.
- 8-gram logic is reused verbatim from scripts/check_ngram_leakage.py
  (same TOKEN_RE tokenizer, same n-gram set function, n=8) so the manifest
  numbers are directly comparable with the published leakage measurement.

Deterministic: fixed seed 20261130 (same seed style as
train_dev_split_manifest.json). Re-running reproduces the same files.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ngram_leakage import DEFAULT_N, ngrams, tokenize  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "data" / "synthetic_v8" / "merged_post_f4.jsonl"
TRAIN_OUT = ROOT / "data" / "synthetic_v8" / "train_leakfree.jsonl"
DEV_OUT = ROOT / "data" / "synthetic_v8" / "dev_leakfree.jsonl"
MANIFEST_OUT = ROOT / "data" / "synthetic_v8" / "train_dev_split_leakfree_manifest.json"

SEED = 20261130
TRAIN_TARGET = 3240
DEV_TARGET = 617
N = DEFAULT_N  # 8


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record_grams(text: str) -> set[tuple[str, ...]]:
    """Word 8-grams of question_text, exactly as check_ngram_leakage computes them."""
    return ngrams(tokenize(text), N)


class DSU:
    def __init__(self):
        self.parent: dict = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def main() -> None:
    recs = [json.loads(line) for line in INPUT.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(recs) == 3857, f"expected 3857 post-F4 records, got {len(recs)}"

    # --- atomic super-groups: pair_group first, then scenario_family_id.
    # A pair_group and every family inside it are fused (and vice versa), so
    # whole groups never straddle the split on either key.
    dsu = DSU()
    for r in recs:
        dsu.find(("fam", r["scenario_family_id"]))
        pg = r.get("pair_group")
        if pg is not None:
            dsu.union(("pg", pg), ("fam", r["scenario_family_id"]))
    group_of = {}  # record id -> super-group root
    groups: dict = defaultdict(list)
    for r in recs:
        g = dsu.find(("fam", r["scenario_family_id"]))
        group_of[r["id"]] = g
        groups[g].append(r)
    gids = list(groups)

    # --- 8-grams per super-group (question_text only).
    group_grams: dict = {}
    for g, rs in groups.items():
        grams: set[tuple[str, ...]] = set()
        for r in rs:
            grams |= record_grams(r["question_text"])
        group_grams[g] = grams

    # --- 8-gram-connected components over super-groups: any two groups that
    # share >= 1 8-gram must land on the same side of the split.
    gram2groups: dict[tuple[str, ...], list] = defaultdict(list)
    for g in gids:
        for gr in group_grams[g]:
            gram2groups[gr].append(g)
    cdsu = DSU()
    for g in gids:
        cdsu.find(g)
    for gr, gs in gram2groups.items():
        for i in range(1, len(gs)):
            cdsu.union(gs[0], gs[i])
    comp_members: dict = defaultdict(list)
    for g in gids:
        comp_members[cdsu.find(g)].append(g)
    components = list(comp_members.values())  # each: list of super-group roots
    comp_size = [sum(len(groups[g]) for g in comp) for comp in components]

    # --- choose dev = union of whole components. Prefer the largest dev size
    # <= DEV_TARGET (shrink semantics); seed decides tie-breaks so the run is
    # reproducible in the same style as the published manifest.
    rng = random.Random(SEED)
    order = list(range(len(components)))
    rng.shuffle(order)
    k = len(components)
    assert k <= 20, f"too many 8-gram components ({k}) to enumerate"
    best_mask = None
    best_size = -1
    for mask in range(1, 1 << k):
        size = sum(comp_size[i] for i in range(k) if mask & (1 << i))
        if size <= DEV_TARGET and size > best_size:
            best_mask, best_size = mask, size
    dev_target_achieved = best_size == DEV_TARGET
    if best_mask is None:
        # No non-empty union fits under the target: take the smallest component
        # (largest achievable shrink that still yields a non-empty dev is the
        # closest size to the target overall).
        best_mask = min(range(k), key=lambda i: abs(comp_size[i] - DEV_TARGET))
        best_size = comp_size[best_mask]
    dev_groups = {g for i in range(k) if best_mask & (1 << i) for g in components[i]}

    dev = [r for r in recs if group_of[r["id"]] in dev_groups]
    train = [r for r in recs if group_of[r["id"]] not in dev_groups]

    # --- verification ---
    train_fams = {r["scenario_family_id"] for r in train}
    dev_fams = {r["scenario_family_id"] for r in dev}
    family_cross = sorted(train_fams & dev_fams)

    def pgs(rs):
        return {r["pair_group"] for r in rs if r.get("pair_group") is not None}

    pg_cross = sorted(pgs(train) & pgs(dev))

    norm = lambda t: " ".join(t.split()).lower()
    train_texts = {norm(r["question_text"]) for r in train}
    exact_overlap = sum(1 for r in dev if norm(r["question_text"]) in train_texts)

    train_grams: set[tuple[str, ...]] = set()
    for r in train:
        train_grams |= record_grams(r["question_text"])
    dev_grams: set[tuple[str, ...]] = set()
    for r in dev:
        dev_grams |= record_grams(r["question_text"])
    eight_gram_overlap = len(train_grams & dev_grams)

    train_lang = Counter(r["language"] for r in train)
    dev_lang = Counter(r["language"] for r in dev)
    train_cluster = Counter(r["cluster"] for r in train)
    dev_cluster = Counter(r["cluster"] for r in dev)

    checks = {
        "no_family_crosses": not family_cross,
        "no_pair_group_crosses": not pg_cross,
        "zero_exact_text_overlap": exact_overlap == 0,
        "eight_gram_overlap_zero": eight_gram_overlap == 0,
        "counts_sum_to_input": len(train) + len(dev) == len(recs),
        "dev_nonempty": len(dev) > 0,
        "train_nonempty": len(train) > 0,
    }

    TRAIN_OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in train), encoding="utf-8")
    DEV_OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in dev), encoding="utf-8")

    manifest = {
        "seed": SEED,
        "input": str(INPUT.relative_to(ROOT)),
        "input_sha256": sha256(INPUT),
        "input_records": len(recs),
        "n": N,
        "tokenizer": "scripts/check_ngram_leakage.py TOKEN_RE (reused verbatim)",
        "grouping": ("pair_group first, then scenario_family_id; families and "
                     "pair_groups sharing records are fused into atomic "
                     "super-groups so neither straddles the split"),
        "train_target": TRAIN_TARGET,
        "dev_target": DEV_TARGET,
        "train_records": len(train),
        "dev_records": len(dev),
        "train_per_language": dict(train_lang),
        "dev_per_language": dict(dev_lang),
        "train_per_cluster": dict(train_cluster),
        "dev_per_cluster": dict(dev_cluster),
        "n_super_groups": len(gids),
        "eight_gram_components": [
            {"records": comp_size[i], "super_groups": len(components[i]),
             "in_dev": bool(best_mask & (1 << i))}
            for i in sorted(range(k), key=lambda i: -comp_size[i])
        ],
        "dev_target_achieved": dev_target_achieved,
        "dev_size_note": (
            "0 shared 8-grams is only achievable by moving whole 8-gram "
            "components; the largest dev <= dev_target achieving 0 is "
            f"{len(dev)} records (train={len(train)})."
            if not dev_target_achieved else
            f"dev target {DEV_TARGET} achieved with 0 shared 8-grams."
        ),
        "family_cross_split": family_cross,
        "pair_group_cross_split": pg_cross,
        "exact_text_overlap": exact_overlap,
        "eight_gram_overlap": eight_gram_overlap,
        "train_sha256": sha256(TRAIN_OUT),
        "dev_sha256": sha256(DEV_OUT),
        "checks": checks,
    }
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"train={len(train)} dev={len(dev)} super_groups={len(gids)} "
          f"eight_gram_components={k} sizes={sorted(comp_size, reverse=True)}")
    print("dev_per_language:", dict(dev_lang))
    print("train_per_language:", dict(train_lang))
    print("family_cross_split:", family_cross, "| pair_group_cross_split:", pg_cross)
    print("exact_text_overlap:", exact_overlap, "| eight_gram_overlap:", eight_gram_overlap)
    print("dev_target_achieved:", dev_target_achieved, "| checks:", json.dumps(checks))
    failed = [k2 for k2, v in checks.items() if not v]
    if failed:
        print("LEAKFREE SPLIT CHECKS FAILED:", failed)
        raise SystemExit(1)
    print("LEAKFREE SPLIT OK — manifest:", MANIFEST_OUT)


if __name__ == "__main__":
    main()

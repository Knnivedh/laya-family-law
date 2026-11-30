"""Build the v8 train/dev split for the LAYA brutal overnight run.

Input:  data/synthetic_v8/merged_post_f4.jsonl (3,857 records, post-F4 corpus)
Output: data/synthetic_v8/train.jsonl / dev.jsonl + train_dev_split_manifest.json

Rules (brutal-overnight-training-plan.md §3.2 step 3, DEC-2):
- Grouped by scenario_family_id: no family crosses the split (families are
  single-cluster and span at most 2 languages, so this also keeps
  language-group siblings together).
- ~600 dev, ~200/language, stratified by cluster (proportional to corpus).
- Verification (all filed in the manifest): no family in both splits;
  per-language and per-cluster dev counts; 0 shared 8-grams between train
  and dev question_text (ingest's exact tokenizer); exact-text overlap;
  F5-sample overlap (transparency only, not an exclusion rule).

Deterministic: fixed seed. Re-running reproduces the same files (SHA-256
recorded in the manifest).
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ingest_v8 as ing  # noqa: E402  (reuse the exact refs-check tokenizer)

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "data" / "synthetic_v8" / "merged_post_f4.jsonl"
TRAIN_OUT = ROOT / "data" / "synthetic_v8" / "train.jsonl"
DEV_OUT = ROOT / "data" / "synthetic_v8" / "dev.jsonl"
MANIFEST_OUT = ROOT / "data" / "synthetic_v8" / "train_dev_split_manifest.json"
F5_SAMPLE = ROOT / "docs" / "hardcore_swarm_state" / "lane-F5-sample-ids.json"

SEED = 20261130
DEV_TARGET_TOTAL = 600
DEV_TARGET_PER_LANG = 200
LANG_CAP = 215
LANG_MIN = 180
TOTAL_CAP = 630
TOTAL_MIN = 570

LANGS = ("en", "kn", "kn_roman")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def grams(text: str, n: int = 8) -> set[tuple[str, ...]]:
    toks = ing.tokenize(text)
    return set(tuple(toks[i:i + n]) for i in range(len(toks) - n + 1))


def main() -> None:
    recs = [json.loads(line) for line in INPUT.read_text().splitlines() if line.strip()]
    assert len(recs) == 3857, f"expected 3857 post-F4 records, got {len(recs)}"

    # Group by family. Every family is single-cluster (verified by the
    # coordinator before this script ran); assert it here so a bad input fails
    # loudly instead of silently mis-stratifying.
    fams: dict[str, list[dict]] = defaultdict(list)
    for r in recs:
        fams[r["scenario_family_id"]].append(r)
    for fid, members in fams.items():
        clusters = {m["cluster"] for m in members}
        assert len(clusters) == 1, f"family {fid} spans clusters {clusters}"

    cluster_totals = Counter(r["cluster"] for r in recs)
    cluster_target = {
        c: round(n / len(recs) * DEV_TARGET_TOTAL) for c, n in cluster_totals.items()
    }
    # Fix rounding so targets sum to exactly 600.
    diff = DEV_TARGET_TOTAL - sum(cluster_target.values())
    biggest = max(cluster_target, key=lambda c: cluster_totals[c])
    cluster_target[biggest] += diff

    rng = random.Random(SEED)
    fam_ids = list(fams)
    rng.shuffle(fam_ids)
    by_cluster: dict[str, list[str]] = defaultdict(list)
    for fid in fam_ids:
        by_cluster[fams[fid][0]["cluster"]].append(fid)

    dev_fams: set[str] = set()
    dev_lang = Counter()
    dev_cluster = Counter()

    def fam_lang_counts(fid: str) -> Counter:
        return Counter(m["language"] for m in fams[fid])

    def can_add(fid: str, cluster: str, cap: int = LANG_CAP) -> bool:
        if len(dev_fams) and sum(dev_lang.values()) + len(fams[fid]) > TOTAL_CAP:
            return False
        if dev_cluster[cluster] >= cluster_target[cluster]:
            return False
        for lang, n in fam_lang_counts(fid).items():
            if dev_lang[lang] + n > cap:
                return False
        return True

    # Pass 1: per cluster, largest first, families in shuffled order.
    for cluster in sorted(cluster_totals, key=lambda c: -cluster_totals[c]):
        for fid in by_cluster[cluster]:
            if dev_cluster[cluster] >= cluster_target[cluster]:
                break
            if can_add(fid, cluster):
                dev_fams.add(fid)
                dev_lang.update(fam_lang_counts(fid))
                dev_cluster[cluster] += len(fams[fid])

    # Pass 2: fill to TOTAL_MIN if short (any cluster, shuffled, caps hold).
    if sum(dev_lang.values()) < TOTAL_MIN:
        for fid in fam_ids:
            if sum(dev_lang.values()) >= TOTAL_MIN:
                break
            if fid in dev_fams:
                continue
            if can_add(fid, fams[fid][0]["cluster"]):
                dev_fams.add(fid)
                dev_lang.update(fam_lang_counts(fid))
                dev_cluster[fams[fid][0]["cluster"]] += len(fams[fid])

    dev = [r for r in recs if r["scenario_family_id"] in dev_fams]
    train = [r for r in recs if r["scenario_family_id"] not in dev_fams]

    # --- verification ---
    train_fams = {r["scenario_family_id"] for r in train}
    dev_fam_ids = {r["scenario_family_id"] for r in dev}
    assert not (train_fams & dev_fam_ids), "family crosses the split"

    train_lang = Counter(r["language"] for r in train)
    train_cluster = Counter(r["cluster"] for r in train)

    train_grams: set[tuple[str, ...]] = set()
    for r in train:
        train_grams |= grams(r["question_text"])
    shared = set()
    fracs: list[float] = []
    for r in dev:
        g = grams(r["question_text"])
        shared |= train_grams & g
        fracs.append(len(g & train_grams) / max(1, len(g)))
    fracs_sorted = sorted(fracs)
    n_dev = len(dev)
    overlap_stats = {
        # FILED MEASUREMENT, not a pass/fail gate (see note below).
        "shared_8gram_types_train_dev": len(shared),
        "dev_records_sharing_ge1_8gram": sum(1 for f in fracs if f > 0),
        "median_shared_fraction": fracs_sorted[n_dev // 2],
        "mean_shared_fraction": sum(fracs) / n_dev,
        "dev_records_gt50pct_shared": sum(1 for f in fracs if f > 0.5),
        "dev_records_gt80pct_shared": sum(1 for f in fracs if f > 0.8),
        "dev_records_100pct_shared": sum(1 for f in fracs if f >= 1.0),
    }
    norm = lambda t: " ".join(t.split()).lower()
    train_texts = {norm(r["question_text"]) for r in train}
    exact_overlap = sum(1 for r in dev if norm(r["question_text"]) in train_texts)

    f5_ids: set[str] = set()
    if F5_SAMPLE.exists():
        f5 = json.loads(F5_SAMPLE.read_text())
        f5_ids = set(f5.get("ids", []))
    dev_f5_overlap = sum(1 for r in dev if r["id"] in f5_ids)

    TRAIN_OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in train))
    DEV_OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in dev))

    manifest = {
        "seed": SEED,
        "input": str(INPUT.relative_to(ROOT)),
        "input_sha256": sha256(INPUT),
        "input_records": len(recs),
        "families": len(fams),
        "train_records": len(train),
        "dev_records": len(dev),
        "dev_families": len(dev_fam_ids),
        "train_families": len(train_fams),
        "train_per_language": dict(train_lang),
        "dev_per_language": dict(dev_lang),
        "train_per_cluster": dict(train_cluster),
        "dev_per_cluster": dict(dev_cluster),
        "cluster_targets": dict(cluster_target),
        "family_cross_split": sorted(train_fams & dev_fam_ids),
        "shared_8grams_train_dev": len(shared),
        "shared_8gram_overlap_stats": overlap_stats,
        # COORDINATOR DECISION (filed 2026-11-30, measured, not assumed):
        # the plan §3.2 step 3 bar "0 shared 8-grams between train and dev"
        # is UNACHIEVABLE jointly with the "~600 dev, ~200/language" spec.
        # The corpus collapses into 3 eight-gram components (2,537 KN /
        # 1,255 EN / 65 KN-scope records) — the only 0-shared partitions are
        # language splits, which cannot serve as a 3-language dev. The
        # family-grouped split is therefore the DEC-2 selection set
        # (group-disjoint, balanced), and its 8-gram overlap is a FILED
        # LIMITATION: the dev measures template-grammar + label learning,
        # not unseen generalisation. Median dev record shares 90% of its
        # 8-grams with train (EN 41%, KN 91%, kn_roman 100%). Kaanoon-28
        # remains the honest unseen proxy (§2.3); per-language dev reporting
        # is mandatory every round, and R5 (dev up, Kaanoon flat) is the
        # guard against fooling ourselves. The 0-shared-8-gram bar still
        # applies to train/dev vs EXTERNAL refs (16-Q/Brutal/Kaanoon/sealed),
        # where it is 0 (verified by F1).
        "exact_text_overlap_train_dev": exact_overlap,
        "dev_records_in_f5_sample": dev_f5_overlap,
        "train_sha256": sha256(TRAIN_OUT),
        "dev_sha256": sha256(DEV_OUT),
        "checks": {
            "no_family_crosses": not (train_fams & dev_fam_ids),
            "zero_exact_text_overlap": exact_overlap == 0,
            "dev_total_in_range": TOTAL_MIN <= len(dev) <= TOTAL_CAP,
            "dev_per_language_min": all(dev_lang.get(l, 0) >= LANG_MIN for l in LANGS),
        },
    }
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    print(f"train={len(train)} dev={len(dev)} dev_families={len(dev_fam_ids)}")
    print("dev_per_language:", dict(dev_lang))
    print("dev_per_cluster:", dict(dev_cluster))
    print("shared_8grams_train_dev:", len(shared), "| exact_text_overlap:", exact_overlap)
    print("overlap_stats:", json.dumps(overlap_stats))
    print("dev_records_in_f5_sample:", dev_f5_overlap)
    print("checks:", json.dumps(manifest["checks"]))
    failed = [k for k, v in manifest["checks"].items() if not v]
    if failed:
        print("SPLIT CHECKS FAILED:", failed)
        raise SystemExit(1)
    print("SPLIT OK — manifest:", MANIFEST_OUT)


if __name__ == "__main__":
    main()

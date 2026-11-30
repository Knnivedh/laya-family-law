"""Build the v8 10x train/dev split for the Laya 10x accuracy push.

Lane 1 (rebuild + verify), 2026-11-30.
Input:  data/synthetic_v8/merged_post_10x.jsonl (built by scripts/merge_post_10x.py)
Output: data/synthetic_v8/train_10x.jsonl / dev_10x.jsonl
        + data/synthetic_v8/train_dev_split_10x_manifest.json

Adapted from scripts/build_v8_train_dev_split.py with the SAME rules:
- Grouped by scenario_family_id: no family crosses the split.
- ~600 dev, ~200/language, stratified by cluster (proportional to corpus).
- Seed 20261130, deterministic.

Three adaptations, forced by the merged corpus (all filed in the manifest):
1. Tier2 adversarial families (30 x SF-T2-ADV-A2-*, 5 records each) span 4-5
   clusters by design, so the old script's "family is single-cluster"
   assertion cannot hold. A multi-cluster family is assigned its majority
   cluster for stratification (ties: first record in file order); the
   family itself is never split. All 30 are listed in the manifest.
2. Tier1 families are huge (25-252 records; the 3 largest are 240-252).
   Under the family-disjoint rule + per-cluster dev targets, a family larger
   than its cluster's dev target can never enter dev. The old pass-1/pass-2
   logic is kept unchanged, so large tier1 families are naturally skipped
   and small ones (25/50 records) can enter; the manifest files exactly
   which tier1 families landed in dev (expect few). This is a structural
   consequence of the family rule, not a choice to exclude tier1 from dev.
3. Split units are union-find components of families linked by identical
   normalised question_text. Tier1 reuses template texts across families
   (89 texts span >1 family; 1,393/4,200 tier1 records share a text), so
   family-grouping alone leaves 73 exact-text dev/train overlaps (measured
   on the first run of this script). Units are supersets of families: no
   family is ever split, and identical texts cannot straddle the split —
   the zero-exact-overlap check is kept as a hard check. Measured:
   1,097 families -> 1,089 units; the two largest units (751 and 680
   records) are train-only.

P5 dev-coverage enforcement (fix-p4 §3.4 floors, Pass 0, whole families,
seed 20261130): dev MUST hold ≥10 records carrying a bound
``birth_cert_asked`` fact (all 15 existing records are in 2 families),
≥25 records carrying a bound ``in_scope`` fact, and ≥25 records carrying
a POSITIVE ``joint_property_claim`` binding. Floors count RECORDS (not
bound facts) and are minimums. Candidate units are chosen by most
key-records (tie: smallest unit). A4D guard: units carrying a
``family_court_established`` DENIED bound fact NEVER enter dev — the 60
A4D records stay in train (fix-p4 §3.4) — enforced in the base passes
and in the P5 moves alike, and asserted as a hard check (0 in dev).
All P5 moves/swaps are filed in the manifest. The check
``p5_floors_met_in_dev`` fails the run if any floor is unmet.

8-gram train/dev overlap is a FILED MEASUREMENT, not a gate — same
limitation as the original split (see its manifest): template reuse means
the dev measures template-grammar + label learning, not unseen
generalisation. The 0-shared-8-gram bar still applies to train/dev vs
EXTERNAL refs (16-Q/Brutal/Kaanoon), verified separately by the rebuild
lane with ingest's refs check on the merged corpus.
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
INPUT = ROOT / "data" / "synthetic_v8" / "merged_post_10x.jsonl"
TRAIN_OUT = ROOT / "data" / "synthetic_v8" / "train_10x.jsonl"
DEV_OUT = ROOT / "data" / "synthetic_v8" / "dev_10x.jsonl"
MANIFEST_OUT = ROOT / "data" / "synthetic_v8" / "train_dev_split_10x_manifest.json"
F5_SAMPLE = ROOT / "docs" / "hardcore_swarm_state" / "lane-F5-sample-ids.json"

SEED = 20261130
DEV_TARGET_TOTAL = 600
DEV_TARGET_PER_LANG = 200
LANG_CAP = 215
LANG_MIN = 180
TOTAL_CAP = 630
TOTAL_MIN = 570

LANGS = ("en", "kn", "kn_roman")
P5_KEYS = ("birth_cert_asked", "in_scope", "joint_property_claim")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def grams(text: str, n: int = 8) -> set[tuple[str, ...]]:
    toks = ing.tokenize(text)
    return set(tuple(toks[i:i + n]) for i in range(len(toks) - n + 1))


def cluster_label(c) -> str:
    # Tier1 silence records carry cluster=None; label them for the manifest.
    return c if isinstance(c, str) else "silence_no_cluster"


def main() -> None:
    recs = [json.loads(line) for line in INPUT.read_text().splitlines() if line.strip()]
    print(f"input records: {len(recs)}")

    fams: dict[str, list[dict]] = defaultdict(list)
    for r in recs:
        fams[r["scenario_family_id"]].append(r)

    # Split units = union-find components of families linked by identical
    # normalised question_text. Tier1 reuses template texts across families
    # (89 texts span >1 family; 1,393/4,200 tier1 records share a text), so
    # family-grouping alone leaves 73 exact-text dev/train overlaps. Units
    # are supersets of families: no family is ever split, and identical
    # texts can no longer straddle the split. Measured on this corpus:
    # 1,097 families -> 1,089 units; only 8 multi-family merges, but two
    # are large (751 and 680 records) and therefore train-only.
    _norm = lambda t: " ".join(t.split()).lower()
    _parent: dict[str, str] = {}

    def _find(x: str) -> str:
        _parent.setdefault(x, x)
        while _parent[x] != x:
            _parent[x] = _parent[_parent[x]]
            x = _parent[x]
        return x

    _text2fams: dict[str, set[str]] = defaultdict(set)
    for r in recs:
        _text2fams[_norm(r["question_text"])].add(r["scenario_family_id"])
    for _fs in _text2fams.values():
        _fs = list(_fs)
        for _f in _fs[1:]:
            _ra, _rb = _find(_fs[0]), _find(_f)
            if _ra != _rb:
                _parent[_ra] = _rb
    units: dict[str, list[dict]] = defaultdict(list)
    unit_families: dict[str, list[str]] = defaultdict(list)
    for fid, members in fams.items():
        root = _find(fid)
        units[root].extend(members)
        unit_families[root].append(fid)
    multi_family_units = [
        {"unit": root, "families": sorted(fs),
         "size": len(units[root])}
        for root, fs in unit_families.items() if len(fs) > 1
    ]
    print(f"families: {len(fams)}; split units: {len(units)}; "
          f"multi-family units: {len(multi_family_units)}")

    # Unit cluster = majority cluster (ties: first record in file order).
    # Multi-cluster families are filed, never split.
    fam_cluster: dict[str, str] = {}
    multi_cluster_fams: list[dict] = []
    for fid, members in fams.items():
        counts = Counter(cluster_label(m.get("cluster")) for m in members)
        top = counts.most_common()
        fam_cluster[fid] = top[0][0]
        if len(counts) > 1:
            multi_cluster_fams.append(
                {"family": fid, "size": len(members),
                 "clusters": dict(counts), "assigned": top[0][0]}
            )
    print(f"multi-cluster families: {len(multi_cluster_fams)}")
    unit_cluster: dict[str, str] = {}
    for root, members in units.items():
        counts = Counter(cluster_label(m.get("cluster")) for m in members)
        unit_cluster[root] = counts.most_common()[0][0]

    cluster_totals = Counter()
    for root, members in units.items():
        cluster_totals[unit_cluster[root]] += len(members)
    cluster_target = {
        c: round(n / len(recs) * DEV_TARGET_TOTAL) for c, n in cluster_totals.items()
    }
    diff = DEV_TARGET_TOTAL - sum(cluster_target.values())
    biggest = max(cluster_target, key=lambda c: cluster_totals[c])
    cluster_target[biggest] += diff

    rng = random.Random(SEED)
    fam_ids = list(units)
    rng.shuffle(fam_ids)
    by_cluster: dict[str, list[str]] = defaultdict(list)
    for fid in fam_ids:
        by_cluster[unit_cluster[fid]].append(fid)

    # --- fix-p4 §3.4 helpers (defined before the base passes so the A4D
    # guard applies there too) ---
    P5_FLOORS = {"birth_cert_asked": 10, "in_scope": 25,
                 "joint_property_claim": 25}

    def unit_p5_record_counts(fid: str) -> Counter:
        # Records in the unit carrying >=1 QUALIFYING bound fact per key.
        # joint_property_claim counts POSITIVE bindings only (§3.4);
        # birth_cert_asked / in_scope count any bound fact.
        c = Counter()
        for r in units[fid]:
            keys = set()
            for f in r.get("facts", []):
                k = f.get("fact_key")
                if k in ("birth_cert_asked", "in_scope"):
                    keys.add(k)
                elif k == "joint_property_claim" and f.get("polarity") == "positive":
                    keys.add(k)
            for k in keys:
                c[k] += 1
        return c

    def unit_has_a4d_denied(fid: str) -> bool:
        # A4D guard (§3.4): the 60 family_court_established-denied
        # records stay in train — a unit carrying one never enters dev.
        return any(
            f.get("fact_key") == "family_court_established"
            and f.get("polarity") == "negative"
            for r in units[fid] for f in r.get("facts", []))

    a4d_units = [fid for fid in fam_ids if unit_has_a4d_denied(fid)]
    a4d_records = sum(len(units[fid]) for fid in a4d_units)
    print(f"A4D units (family_court_established denied, train-only): "
          f"{len(a4d_units)} units / {a4d_records} records")

    dev_fams: set[str] = set()
    dev_lang = Counter()
    dev_cluster = Counter()

    def fam_lang_counts(fid: str) -> Counter:
        return Counter(m["language"] for m in units[fid])

    def can_add(fid: str, cluster: str, cap: int = LANG_CAP) -> bool:
        if unit_has_a4d_denied(fid):
            return False
        if sum(dev_lang.values()) + len(units[fid]) > TOTAL_CAP:
            return False
        if dev_cluster[cluster] >= cluster_target[cluster]:
            return False
        for lang, n in fam_lang_counts(fid).items():
            if dev_lang[lang] + n > cap:
                return False
        return True

    def add_fam(fid: str) -> None:
        dev_fams.add(fid)
        dev_lang.update(fam_lang_counts(fid))
        dev_cluster[unit_cluster[fid]] += len(units[fid])

    # Pass 1: per cluster, largest first, units in shuffled order.
    for cluster in sorted(cluster_totals, key=lambda c: -cluster_totals[c]):
        for fid in by_cluster[cluster]:
            if dev_cluster[cluster] >= cluster_target[cluster]:
                break
            if can_add(fid, cluster):
                add_fam(fid)

    # Pass 2: fill to TOTAL_MIN if short (any cluster, shuffled, caps hold).
    if sum(dev_lang.values()) < TOTAL_MIN:
        for fid in fam_ids:
            if sum(dev_lang.values()) >= TOTAL_MIN:
                break
            if fid in dev_fams:
                continue
            if can_add(fid, unit_cluster[fid]):
                add_fam(fid)

    # --- P5 dev-coverage enforcement, fix-p4 §3.4 floors (whole units) ---
    p5_swaps: list[dict] = []

    def dev_p5_record_counts() -> Counter:
        c = Counter()
        for fid in dev_fams:
            c.update(unit_p5_record_counts(fid))
        return c

    def dev_has_no_p5_key(fid: str) -> bool:
        return not unit_p5_record_counts(fid)

    for key, floor in P5_FLOORS.items():
        while dev_p5_record_counts().get(key, 0) < floor:
            # Train unit carrying the most key-records (tie: smallest).
            # A4D units are never candidates (guard above).
            cands = [
                fid for fid in fam_ids
                if fid not in dev_fams
                and unit_p5_record_counts(fid).get(key, 0) > 0
                and not unit_has_a4d_denied(fid)
            ]
            if not cands:
                print(f"P5 WARNING: no train unit carries {key}; cannot enforce")
                break
            cands.sort(key=lambda fid: (-unit_p5_record_counts(fid)[key],
                                        len(units[fid]), fid))
            fid = cands[0]
            # Make room if caps would breach: swap out a dev unit carrying
            # none of the P5 keys. Order is TARGETED + minimal: units
            # containing the breaching language(s) first, smallest first
            # within that group — each removal must free headroom the
            # incoming unit actually needs. (History: largest-first
            # removed the only tier1 dev family (T1-SF-custody_triple-
            # pending-hma, 150 records) and dropped dev below the
            # minimums; plain smallest-first kept it but evicted 34
            # units on a later run because it removed units that did
            # not contain the breaching language at all.) If no
            # no-P5-key unit exists, swap out a dev unit whose removal
            # keeps every floor met.
            while (
                sum(dev_lang.values()) + len(units[fid]) > TOTAL_CAP
                or any(dev_lang[l] + n > LANG_CAP for l, n in fam_lang_counts(fid).items())
            ):
                out_cands = [d for d in dev_fams if dev_has_no_p5_key(d)]
                if not out_cands:
                    floors_now = dev_p5_record_counts()
                    out_cands = [
                        d for d in dev_fams
                        if all(floors_now[k] - unit_p5_record_counts(d).get(k, 0)
                               >= P5_FLOORS[k] for k in P5_FLOORS)
                    ]
                if not out_cands:
                    break
                # Languages the incoming unit would breach; a swap-out
                # only helps if it frees one of them (or the total cap).
                _in_lang = fam_lang_counts(fid)
                _breach = {l for l, n in _in_lang.items()
                           if dev_lang[l] + n > LANG_CAP}
                _total_breach = (sum(dev_lang.values())
                                 + len(units[fid]) > TOTAL_CAP)
                def _swap_key(d: str):
                    _d_lang = fam_lang_counts(d)
                    _helps = (_total_breach or
                              any(l in _d_lang for l in _breach))
                    return (0 if _helps else 1, len(units[d]), d)
                out_cands.sort(key=_swap_key)
                out = out_cands[0]
                dev_fams.discard(out)
                dev_lang.subtract(fam_lang_counts(out))
                dev_cluster[unit_cluster[out]] -= len(units[out])
                p5_swaps.append({"out": out, "reason": f"room for P5 floor {key}"})
            add_fam(fid)
            p5_swaps.append(
                {"in": fid, "reason": f"P5 floor for {key} (floor {floor})",
                 "unit_size": len(units[fid]),
                 "unit_families": sorted(unit_families[fid]),
                 "unit_p5_record_counts": dict(unit_p5_record_counts(fid))}
            )
            print(f"P5: moved unit {fid} into dev for {key} "
                  f"(dev {key} records now {dev_p5_record_counts().get(key, 0)})")

            # --- Pass 3: refill after P5 enforcement ---
    # P5 swap-outs can drop dev below TOTAL_MIN / the per-language
    # minimums (measured on the first corrected run: the largest-first
    # swap-out removed the 150-record tier1 custody family
    # T1-SF-custody_triple-pending-hma to make room for a 10-record
    # birth_cert unit, leaving dev=525, kn=170, kn_roman=156). Top dev
    # back up with the smallest fitting train units, preferring
    # under-target clusters and units that add a short language. A4D
    # guard still applies. Silence units (60/80/120 records) cannot fit
    # the language caps and stay train-only — a structural limitation,
    # filed in the manifest (same as the stale split).
    refill_moves: list[dict] = []
    while sum(dev_lang.values()) < TOTAL_MIN:
        def _fits(fid: str) -> bool:
            if sum(dev_lang.values()) + len(units[fid]) > TOTAL_CAP:
                return False
            return all(dev_lang[l] + n <= LANG_CAP
                       for l, n in fam_lang_counts(fid).items())

        cands = [fid for fid in fam_ids
                 if fid not in dev_fams and not unit_has_a4d_denied(fid)
                 and _fits(fid)]
        if not cands:
            print("REFILL WARNING: no train unit fits the caps; dev stays short")
            break

        def _short_lang_gain(fid: str) -> int:
            return sum(max(0, LANG_MIN - dev_lang[l])
                       for l in fam_lang_counts(fid))

        cands.sort(key=lambda fid: (
            0 if dev_cluster[unit_cluster[fid]]
            < cluster_target[unit_cluster[fid]] else 1,
            -_short_lang_gain(fid),
            len(units[fid]), fid))
        fid = cands[0]
        add_fam(fid)
        refill_moves.append(
            {"in": fid, "reason": "refill after P5 swap-outs",
             "unit_size": len(units[fid]),
             "unit_families": sorted(unit_families[fid]),
             "unit_cluster": unit_cluster[fid],
             "unit_languages": dict(fam_lang_counts(fid))}
        )
        print(f"REFILL: added unit {fid} ({len(units[fid])} recs, "
              f"{unit_cluster[fid]}); dev total now {sum(dev_lang.values())}")

    _dev_roots = dev_fams
    dev = [r for r in recs if _find(r["scenario_family_id"]) in _dev_roots]
    train = [r for r in recs if _find(r["scenario_family_id"]) not in _dev_roots]

    # --- verification ---
    train_fams = {r["scenario_family_id"] for r in train}
    dev_fam_ids = {r["scenario_family_id"] for r in dev}
    assert not (train_fams & dev_fam_ids), "family crosses the split"

    train_lang = Counter(r["language"] for r in train)
    train_cluster = Counter(cluster_label(r.get("cluster")) for r in train)
    dev_cluster_final = Counter(cluster_label(r.get("cluster")) for r in dev)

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

    dev_p5_counts = {
        k: sum(
            1 for r in dev
            for f in r.get("facts", []) if f.get("fact_key") == k
        )
        for k in P5_KEYS
    }
    dev_p5_polarity = {
        k: dict(Counter(
            f.get("polarity") for r in dev for f in r.get("facts", [])
            if f.get("fact_key") == k
        ))
        for k in P5_KEYS
    }
    # §3.4 floors are RECORD counts; recompute them on the final dev set
    # (a record counts once per key even if it binds the key twice).
    dev_p5_record_counts = {
        k: sum(
            1 for r in dev
            if any(f.get("fact_key") == k
                   and (k != "joint_property_claim"
                        or f.get("polarity") == "positive")
                   for f in r.get("facts", []))
        )
        for k in P5_KEYS
    }
    a4d_denied_in_dev = sum(
        1 for r in dev
        for f in r.get("facts", [])
        if f.get("fact_key") == "family_court_established"
        and f.get("polarity") == "negative"
    )
    tier1_dev_fams = sorted(
        fid for fid in dev_fam_ids if fid.startswith("T1-SF-")
    )
    tier1_dev_records = sum(1 for r in dev if r["scenario_family_id"].startswith("T1-SF-"))
    tier2_dev_records = sum(1 for r in dev if r["scenario_family_id"].startswith("SF-T2-"))

    TRAIN_OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in train))
    DEV_OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in dev))

    manifest = {
        "seed": SEED,
        "input": str(INPUT.relative_to(ROOT)),
        "input_sha256": sha256(INPUT),
        "input_records": len(recs),
        "families": len(fams),
        "split_units": len(units),
        "multi_family_units": multi_family_units,
        "multi_cluster_families": multi_cluster_fams,
        "multi_cluster_family_count": len(multi_cluster_fams),
        "train_records": len(train),
        "dev_records": len(dev),
        "dev_units": len(_dev_roots),
        "dev_families": len(dev_fam_ids),
        "train_families": len(train_fams),
        "train_per_language": dict(train_lang),
        "dev_per_language": dict(dev_lang),
        "train_per_cluster": dict(train_cluster),
        "dev_per_cluster": dict(dev_cluster_final),
        "cluster_targets": dict(cluster_target),
        "family_cross_split": sorted(train_fams & dev_fam_ids),
        "shared_8grams_train_dev": len(shared),
        "shared_8gram_overlap_stats": overlap_stats,
        "exact_text_overlap_train_dev": exact_overlap,
        "dev_records_in_f5_sample": dev_f5_overlap,
        "p5_dev_key_counts": dev_p5_counts,
        "p5_dev_key_polarity": dev_p5_polarity,
        "p5_dev_record_counts": dev_p5_record_counts,
        "p5_floors": dict(P5_FLOORS),
        "p5_swaps": p5_swaps,
        "refill_moves": refill_moves,
        "a4d_denied_records_in_dev": a4d_denied_in_dev,
        "a4d_units_train_only": len(a4d_units),
        "a4d_records_train_only": a4d_records,
        "tier1_dev_families": tier1_dev_fams,
        "tier1_dev_records": tier1_dev_records,
        "tier2_dev_records": tier2_dev_records,
        "train_sha256": sha256(TRAIN_OUT),
        "dev_sha256": sha256(DEV_OUT),
        "checks": {
            "no_family_crosses": not (train_fams & dev_fam_ids),
            "zero_exact_text_overlap": exact_overlap == 0,
            "dev_total_in_range": TOTAL_MIN <= len(dev) <= TOTAL_CAP,
            "dev_per_language_min": all(dev_lang.get(l, 0) >= LANG_MIN for l in LANGS),
            "p5_floors_met_in_dev": all(
                dev_p5_record_counts[k] >= floor
                for k, floor in P5_FLOORS.items()
            ),
            "a4d_denied_absent_from_dev": a4d_denied_in_dev == 0,
        },
    }
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    print(f"train={len(train)} dev={len(dev)} dev_families={len(dev_fam_ids)}")
    print("dev_per_language:", dict(dev_lang))
    print("dev_per_cluster:", dict(dev_cluster_final))
    print("shared_8grams_train_dev:", len(shared), "| exact_text_overlap:", exact_overlap)
    print("overlap_stats:", json.dumps(overlap_stats))
    print("p5_dev_key_counts:", dev_p5_counts, dev_p5_polarity)
    print("p5_dev_record_counts:", dev_p5_record_counts, "floors:", dict(P5_FLOORS))
    print("a4d_denied_records_in_dev:", a4d_denied_in_dev)
    print("tier1 dev families:", tier1_dev_fams, "records:", tier1_dev_records)
    print("checks:", json.dumps(manifest["checks"]))
    failed = [k for k, v in manifest["checks"].items() if not v]
    if failed:
        print("SPLIT CHECKS FAILED:", failed)
        raise SystemExit(1)
    print("SPLIT OK — manifest:", MANIFEST_OUT)


if __name__ == "__main__":
    main()

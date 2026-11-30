"""Merge the Laya 10x corpora into data/synthetic_v8/merged_post_10x.jsonl.

Lane 1 (rebuild + verify), 10x accuracy push, 2026-11-30.
Inputs (read-only, never modified):
  - data/synthetic_v8/merged_post_f4.jsonl (3,857)
  - data/synthetic_v8/tier1_10x.jsonl (4,200)
  - data/synthetic_v8/tier2_10x.jsonl (2,230 as built by Fix Lane 5)
Outputs (new files only):
  - data/synthetic_v8/merged_post_10x.jsonl
  - data/synthetic_v8/tier2_hma27_held.jsonl  (held-out tier2 records, see below)
  - data/synthetic_v8/tier3_kn_10x_quarantined.jsonl (verbatim copy of tier3)
  - docs/hardcore/gap-hunt-10x/merge_10x_manifest.json
  - docs/hardcore/gap-hunt-10x/merge_10x_reid_map.json

HELD, not merged — hma-27 (200 tier2 records, families SF-T2-HMA-H1/H3/KN/RM,
all expected == ['hma-27'] alone): SHARPENED CHECK 1 (coordinator,
2026-11-30 08:01:49 IST, Lane 7). D1-A (decided, verified from FAO (FC)
29/2022, HP HC, 31 Dec 2025) settles only WHEN s.27 can be applied
(application during pendency of an HMA proceeding), not WHAT property
it covers. Q-F5E2 (undecided) is "property acquired after marriage ->
hma-27?" — s.27 on its text covers property "presented at or about the
time of marriage". ALL 200 tier2 hma-27 records have the Q-F5E2 fact
pattern verbatim ("We bought a flat together during our marriage" /
KN "ಮದುವೆಯ ಸಮಯದಲ್ಲಿ ನಾವು ಜಂಟಿಯಾಗಿ ಒಂದು ಫ್ಲಾಟ್ ಕೊಂಡೆವು") — a flat bought
jointly DURING the marriage, divorce pending, share to be divided; 0
mention presented/gifted/wedding property. Their own section_context
conditions assert "property was presented at or about the time of the
marriage", which the question text does NOT support — a Fix Lane 5
labelling inconsistency, filed in fix-rebuild-10x.md. Conclusion: all
200 depend on undecided Q-F5E2, not only on decided D1-A; NONE trains
as-is. Preserved verbatim in tier2_hma27_held.jsonl with record ids
filed in the report, for the coordinator/legal reviewer to decide on.
Nothing is deleted and no label is changed. H2 records (100,
joint_property_claim positive, expected [], contemplated-only) carry no
hma-27 label and are unaffected. Zero-stridhan check VERIFIED: all 669
tier2 stridhan records carry the +Q-STR-Q-F5E2-pending flag and 0 expect
hma-27; the 200 hma-27 records bind stridhan_claim 0 times.

QUARANTINED, not merged — tier3_kn_10x.jsonl (150 Kannada multi-issue
records): marked pending native-speaker check (Lane F P4 / section 5 rule 9).
Copied verbatim to tier3_kn_10x_quarantined.jsonl; sha256 verified equal.

TRAIN AS-IS — succession records (155 tier2 records binding
`succession_share` [59 records / 59 facts] or `succession_will_validity`
[96 records / 151 facts]; union 155, 0 overlap): coordinator CHECK 2
(2026-11-30 08:01 IST), superseding the earlier follow-up that ordered
quarantining them. VERIFIED on the tier2 file: every one of the 155 has
top-level `in_scope: true` with a bound `in_scope` fact NEGATIVE,
expected_sections `[]`, cluster `scope_negation_role`, and
section_context `section_id: null` — EGT-E3 / P5-WILL out-of-scope
shapes (M1 HSA has no graph route). They train as-is: facts bound, no
section — a legitimate empty-GT encoding under the ratified §1.2
convention. (Count correction: the "210 records" in the follow-up is
59 + 151 bound FACTS, not records; the record union is 155.) The
earlier run's tier2_succession_held.jsonl is superseded and removed by
this script. A `succession_verified_train_as_is` section in the
manifest re-verifies the counts on the MERGED corpus.

Dedup: ids are deduplicated across inputs (re-id on collision, map filed);
scenario_family_ids are namespaced ONLY on cross-file collision (family
sets are compared per source file first — a family id recurring within
one file is normal, not a collision). Both maps were empty on the
2026-11-30 run (0 collisions of either kind).

P5 repair items carried in via the tier files (measured, not assumed):
  - in_scope negatives: tier2 contributes 255 bound negative in_scope facts
    (200 SF-T2-EGT + 55 SF-T2-P5-DEM/WILL); base had 0 denied. All 255
    now merge (the 155 succession records train as-is, CHECK 2).
  - joint_property_claim positive: tier2 contributes 326 bound positives;
    base had 5, all negative.
  - conflicting polarity: 0 in every input file — NOT delivered; filed pending.
  - birth_cert_asked: 15 positive in base only, 0 in any tier file — no new
    records; dev coverage is enforced by the split script instead.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "data" / "synthetic_v8" / "merged_post_f4.jsonl"
TIER1 = ROOT / "data" / "synthetic_v8" / "tier1_10x.jsonl"
TIER2 = ROOT / "data" / "synthetic_v8" / "tier2_10x.jsonl"
TIER3 = ROOT / "data" / "synthetic_v8" / "tier3_kn_10x.jsonl"
MERGED_OUT = ROOT / "data" / "synthetic_v8" / "merged_post_10x.jsonl"
HELD_OUT = ROOT / "data" / "synthetic_v8" / "tier2_hma27_held.jsonl"
SUCC_HELD_OUT = ROOT / "data" / "synthetic_v8" / "tier2_succession_held.jsonl"
QUAR_OUT = ROOT / "data" / "synthetic_v8" / "tier3_kn_10x_quarantined.jsonl"
MANIFEST_OUT = ROOT / "docs" / "hardcore" / "gap-hunt-10x" / "merge_10x_manifest.json"
REID_OUT = ROOT / "docs" / "hardcore" / "gap-hunt-10x" / "merge_10x_reid_map.json"

P5_KEYS = ("birth_cert_asked", "in_scope", "joint_property_claim")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def fact_polarity_counts(recs: list[dict]) -> dict[str, dict[str, int]]:
    out: dict[str, Counter] = {k: Counter() for k in P5_KEYS}
    for r in recs:
        for f in r.get("facts", []):
            k = f.get("fact_key")
            if k in out:
                out[k][f.get("polarity")] += 1
    return {k: dict(v) for k, v in out.items()}


SUCC_KEYS = ("succession_share", "succession_will_validity")


def binds_succession(r: dict) -> bool:
    return any(f.get("fact_key") in SUCC_KEYS for f in r.get("facts", []))


def _section_context_id_is_null(r: dict) -> bool:
    # section_context is a LIST of dicts on the tier2 records (each with
    # section_id null on the succession shapes), a dict on some base
    # records, or absent. Null-section means every entry has
    # section_id null (or the field is absent).
    sc = r.get("section_context")
    if sc is None:
        return True
    if isinstance(sc, dict):
        return sc.get("section_id") is None
    if isinstance(sc, list):
        return all(isinstance(e, dict) and e.get("section_id") is None
                   for e in sc)
    return False


def main() -> None:
    inputs = {"merged_post_f4": BASE, "tier1_10x": TIER1, "tier2_10x": TIER2}
    input_sha = {name: sha256(p) for name, p in inputs.items()}
    input_sha["tier3_kn_10x"] = sha256(TIER3)

    # Load all inputs first so family collisions are judged ACROSS files:
    # a family id recurring within one file is normal, not a collision.
    loaded = {name: load(p) for name, p in inputs.items()}
    fam_owner: dict[str, str] = {}
    for name, recs in loaded.items():
        for r in recs:
            fid = r["scenario_family_id"]
            fam_owner.setdefault(fid, name)

    merged: list[dict] = []
    held_hma27: list[dict] = []
    reid_map: dict[str, str] = {}
    refam_map: dict[str, str] = {}
    seen_ids: set[str] = set()
    seen_fams: set[str] = set()
    per_source: dict[str, int] = {}

    for name, path in inputs.items():
        recs = loaded[name]
        kept = 0
        for r in recs:
            # Guardrail: no hma-27 labels in the merged corpus (all 200
            # depend on undecided Q-F5E2 — see module docstring).
            if "hma-27" in r.get("expected_sections", []):
                assert name == "tier2_10x", f"hma-27 record outside tier2: {r['id']}"
                held_hma27.append(r)
                continue
            # Succession records TRAIN AS-IS (coordinator CHECK 2):
            # facts bound, no section — no hold.
            rid = r["id"]
            if rid in seen_ids:
                n = 1
                while f"{rid}-M10X{n}" in seen_ids:
                    n += 1
                new_id = f"{rid}-M10X{n}"
                reid_map[rid] = new_id
                r = dict(r, id=new_id)
                rid = new_id
            seen_ids.add(rid)
            fid = r["scenario_family_id"]
            if fid in seen_fams and fam_owner[fid] != name:
                # Genuine cross-file family collision: namespace it.
                new_fid = f"{fid}-M10X"
                assert new_fid not in seen_fams, f"renamed family still collides: {new_fid}"
                refam_map[fid] = new_fid
                r = dict(r, scenario_family_id=new_fid)
                fid = new_fid
            seen_fams.add(fid)
            merged.append(r)
            kept += 1
        per_source[name] = kept
        print(f"{name}: {len(recs)} read, {kept} merged")

    print(f"held hma-27 tier2 records: {len(held_hma27)}")
    print(f"id collisions re-id'd: {len(reid_map)}; family collisions renamed: {len(refam_map)}")

    MERGED_OUT.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in merged)
    )
    HELD_OUT.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in held_hma27)
    )
    # The earlier (superseded) run wrote a succession held file; remove
    # it so no stale held file is left unexplained.
    if SUCC_HELD_OUT.exists():
        SUCC_HELD_OUT.unlink()
        print(f"removed superseded stale file: {SUCC_HELD_OUT}")
    # Tier 3 quarantine: verbatim copy, hash-verified below.
    QUAR_OUT.write_bytes(TIER3.read_bytes())
    assert sha256(QUAR_OUT) == sha256(TIER3), "quarantine copy hash mismatch"
    tier3 = load(TIER3)
    assert len(tier3) == 150, f"tier3 changed underfoot: {len(tier3)}"

    manifest = {
        "inputs": {name: str(p.relative_to(ROOT)) for name, p in inputs.items()},
        "inputs_sha256": input_sha,
        "tier3_source": str(TIER3.relative_to(ROOT)),
        "merged_records": len(merged),
        "per_source_merged": per_source,
        "held_hma27_records": len(held_hma27),
        "held_hma27_file": str(HELD_OUT.relative_to(ROOT)),
        "held_hma27_families": sorted({r["scenario_family_id"] for r in held_hma27}),
        # Succession trains as-is (coordinator CHECK 2, 2026-11-30):
        # re-verified here on the MERGED corpus, not the tier2 file.
        "succession_verified_train_as_is": {
            "succession_share_records": sum(
                1 for r in merged
                if any(f.get("fact_key") == "succession_share" for f in r.get("facts", []))
            ),
            "succession_will_validity_records": sum(
                1 for r in merged
                if any(f.get("fact_key") == "succession_will_validity" for f in r.get("facts", []))
            ),
            "succession_union_records": sum(
                1 for r in merged if binds_succession(r)
            ),
            "succession_union_expected_empty": sum(
                1 for r in merged
                if binds_succession(r) and not r.get("expected_sections")
            ),
            "succession_union_top_level_in_scope_true": sum(
                1 for r in merged
                if binds_succession(r) and r.get("in_scope") is True
            ),
            "succession_union_bound_in_scope_negative": sum(
                1 for r in merged
                if binds_succession(r)
                and any(f.get("fact_key") == "in_scope" and f.get("polarity") == "negative"
                        for f in r.get("facts", []))
            ),
            "succession_union_section_context_null": sum(
                1 for r in merged
                if binds_succession(r)
                and _section_context_id_is_null(r)
            ),
        },
        "quarantined_tier3_records": len(tier3),
        "quarantined_tier3_file": str(QUAR_OUT.relative_to(ROOT)),
        "quarantined_tier3_sha256_matches_source": sha256(QUAR_OUT) == sha256(TIER3),
        "merged_per_language": dict(Counter(r["language"] for r in merged)),
        "merged_per_cluster": dict(Counter(str(r.get("cluster")) for r in merged)),
        "merged_in_scope_top_level": dict(Counter(r.get("in_scope") for r in merged)),
        "merged_empty_expected": sum(1 for r in merged if not r.get("expected_sections")),
        "merged_hma27_expected": sum(
            1 for r in merged if "hma-27" in r.get("expected_sections", [])
        ),
        "p5_fact_polarity_merged": fact_polarity_counts(merged),
        "reid_map_file": str(REID_OUT.relative_to(ROOT)),
        "reid_count": len(reid_map),
        "refamily_count": len(refam_map),
        "merged_sha256": sha256(MERGED_OUT),
        "held_sha256": sha256(HELD_OUT),
    }
    # Per-source P5 counts, computed directly from the source files.
    manifest["p5_fact_polarity_by_source"] = {
        name: fact_polarity_counts(load(p)) for name, p in inputs.items()
    }
    manifest["p5_fact_polarity_by_source"]["tier2_held_hma27"] = fact_polarity_counts(
        held_hma27
    )
    manifest["p5_fact_polarity_by_source"]["merged_succession_records"] = (
        fact_polarity_counts([r for r in merged if binds_succession(r)])
    )
    manifest["p5_fact_polarity_by_source"]["tier3_quarantined"] = fact_polarity_counts(
        tier3
    )

    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    REID_OUT.write_text(
        json.dumps(
            {"reid": reid_map, "refamily": refam_map}, indent=2, ensure_ascii=False
        )
        + "\n"
    )
    print(f"merged={len(merged)} held_hma27={len(held_hma27)} quarantined_tier3={len(tier3)}")
    print("merged_per_language:", manifest["merged_per_language"])
    print("p5 merged:", manifest["p5_fact_polarity_merged"])
    print("manifest:", MANIFEST_OUT)


if __name__ == "__main__":
    main()

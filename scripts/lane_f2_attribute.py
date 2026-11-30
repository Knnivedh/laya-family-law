"""Lane F2 — cluster attribution + minimal-pair marking for the v8 corpus.

Derives, from the corpus files + manifests (+ the KN generator's pair-group
-> archetype mapping, which is the lane's CLAIM source):

1. `cluster` for every record (family code in the record id /
   scenario_family_id; EN minimal-pair records via the EN manifest pair
   links). Verified: per-language totals must equal the manifests'
   `counts_per_cluster` exactly, else the script aborts.
2. `pair_group` for verified minimal pairs only, under the V1 rule:
   the two records' bound-fact maps `(fact_key, person_id) -> polarity`
   differ in exactly one key (EN: that key must be the claimed flipped
   fact). Anything else is withdrawn (listed with reasons) and NOT marked.
   Whether `expected_sections` also differ is RECORDED per pair but is NOT
   a verification condition: KN/Kanglish verified pairs are fact-level
   contrasts whose section label is identical (see lane-F2.md §3).

Usage:
    python3 scripts/lane_f2_attribute.py            # dry run: verify + report
    python3 scripts/lane_f2_attribute.py --apply    # also rewrite the 4 corpus
                                                    # files + write the
                                                    # attribution JSON
    python3 scripts/lane_f2_attribute.py --apply --out data/synthetic_v8/cluster_pair_attribution.json

Schema note: `cluster` / `pair_group` are optional properties added to
`data/synthetic_v8/schema_v8.json` (additionalProperties stays false).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data" / "synthetic_v8"

# Canonical cluster names = ingest CLUSTER_TARGETS keys (Lane 2 §5.1).
CLUSTERS = [
    "residence_lockout", "joint_property_stridhan", "custody_welfare",
    "divorce_stage", "multi_issue", "scope_negation_role",
    "maintenance_enforcement",
]

# EN record-id family code -> cluster (scripts/gen_v8_en.py CLUSTER_FAMILY).
EN_FAM2CLUSTER = {
    "RES": "residence_lockout", "JNT": "joint_property_stridhan",
    "CUS": "custody_welfare", "DIV": "divorce_stage",
    "MNT": "maintenance_enforcement", "MUL": "multi_issue",
    "SCP": "scope_negation_role",
}
# KN/Kanglish scenario_family_id code -> cluster (family ids use STR/SCO
# where EN uses JNT/SCP; both normalise to the same canonical names).
KN_FAM2CLUSTER = {
    "RES": "residence_lockout", "STR": "joint_property_stridhan",
    "CUS": "custody_welfare", "DIV": "divorce_stage",
    "MNT": "maintenance_enforcement", "MUL": "multi_issue",
    "SCO": "scope_negation_role",
}

LANG_FILES = {
    "en": "corpus_en.jsonl",
    "kn": "corpus_kn.jsonl",
    "kn_roman": "corpus_kn_roman.jsonl",
}
LANG_MANIFESTS = {
    "en": "corpus_en_manifest.json",
    "kn": "corpus_kn_manifest.json",
    "kn_roman": "corpus_kn_roman_manifest.json",
}


def load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def bound_fact_map(rec):
    """(fact_key, person_id) -> polarity. Duplicate keys bound to different
    people stay distinct; same (key, person) twice with different polarity
    is flagged as a CONFLICT tuple (a corpus defect, not a pair diff)."""
    out = {}
    for f in rec.get("facts") or []:
        k = (f.get("fact_key"), f.get("person_id"))
        pol = f.get("polarity")
        if k in out and out[k] != pol:
            out[k] = ("CONFLICT", out[k], pol)
        else:
            out[k] = pol
    return out


def pair_diff(a, b):
    """Keys of the bound-fact maps where the two records differ."""
    return [k for k in set(a) | set(b) if a.get(k) != b.get(k)]


def parse_kn_pair_groups():
    """group -> [archetype aid, archetype aid], parsed from the KN
    generator's A(...) calls (the lane's claim source: `pair=` on exactly
    two archetypes per group; DIV-03 carries two groups)."""
    src = (REPO / "scripts" / "gen_v8_kn.py").read_text(encoding="utf-8")
    starts = [(m.start(), m.group(1))
              for m in re.finditer(r'^A\("([A-Z]+-\d+)",', src, re.M)]
    grp_aids = defaultdict(list)
    for i, (pos, aid) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(src)
        m = re.search(r'pair=(\[[^\]]*\]|"[^"]*")', src[pos:end])
        if not m:
            continue
        groups = eval(m.group(1))
        if isinstance(groups, str):
            groups = [groups]
        for g in groups:
            grp_aids[g].append(aid)
    return {g: sorted(a) for g, a in grp_aids.items()}


def archetype_slices(recs, manifest):
    """Slice a KN/Kanglish file into archetype record lists, in generation
    order: manifest counts_per_archetype key order IS first-seen (generation)
    order. Returns {aid: [records in file order]}. Callers must check the
    slice's scenario_family_id values all belong to that aid."""
    by_aid = {}
    idx = 0
    for aid, cnt in manifest["counts_per_archetype"].items():
        sl = recs[idx:idx + cnt]
        fams = set()
        for r in sl:
            m = re.match(r"SF-([A-Z]+)-(\d+)-", r["scenario_family_id"])
            assert m, "bad family id %s" % r["scenario_family_id"]
            fams.add("%s-%s" % (m.group(1), m.group(2)))
        assert fams == {aid}, \
            "slice for %s spans families %s" % (aid, sorted(fams))
        by_aid[aid] = sl
        idx += cnt
    assert idx == len(recs), "slices cover %d of %d records" % (idx, len(recs))
    return by_aid


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true",
                    help="rewrite the corpus files and write the attribution JSON")
    ap.add_argument("--out", default=str(DATA / "cluster_pair_attribution.json"))
    args = ap.parse_args(argv)

    errors = []
    cluster_of = {}          # (lang, id) -> cluster
    pair_group_of = {}       # (lang, id) -> pair_group id
    verified_pairs = []      # dicts
    withdrawn_pairs = []     # dicts with reasons
    cluster_totals = Counter()
    per_lang_cluster = {}

    for lang, fname in LANG_FILES.items():
        recs = load_jsonl(DATA / fname)
        manifest = json.loads((DATA / LANG_MANIFESTS[lang]).read_text())
        by_id = {r["id"]: r for r in recs}
        assert len(by_id) == len(recs), "%s: duplicate ids in file" % lang

        # ---- clusters -------------------------------------------------
        lang_cluster = Counter()
        if lang == "en":
            # EN minimal-pair records (id code PR) get their cluster from
            # the manifest pair links; every other record from its id code.
            pr_cluster = {}
            for p in manifest["minimal_pairs"]["pairs"]:
                for side in ("record_a", "record_b"):
                    rid = p[side]
                    if rid in pr_cluster and pr_cluster[rid] != p["cluster"]:
                        errors.append("EN %s in two pairs with different "
                                      "clusters" % rid)
                    pr_cluster[rid] = p["cluster"]
            for r in recs:
                code = r["id"].split("-")[1]
                if code == "PR":
                    cl = pr_cluster.get(r["id"])
                    if cl is None:
                        errors.append("EN PR record %s in no pair link"
                                      % r["id"])
                else:
                    cl = EN_FAM2CLUSTER.get(code)
                if cl is None:
                    errors.append("EN %s: unknown family code %s"
                                  % (r["id"], code))
                    continue
                cluster_of[(lang, r["id"])] = cl
                lang_cluster[cl] += 1
        else:
            for r in recs:
                code = r["scenario_family_id"].split("-")[1]
                cl = KN_FAM2CLUSTER.get(code)
                if cl is None:
                    errors.append("%s %s: unknown family code %s"
                                  % (lang, r["id"], code))
                    continue
                cluster_of[(lang, r["id"])] = cl
                lang_cluster[cl] += 1
        # Independent check: totals must equal the manifest's lane-reported
        # counts (normalising EN 'scope_negation' to 'scope_negation_role').
        want = {}
        for k, v in manifest["counts_per_cluster"].items():
            want["scope_negation_role" if k == "scope_negation" else k] = v
        if dict(lang_cluster) != want:
            errors.append("%s cluster totals %s != manifest %s"
                          % (lang, dict(lang_cluster), want))
        per_lang_cluster[lang] = dict(lang_cluster)
        cluster_totals.update(lang_cluster)

        # ---- minimal pairs (V1 rule) ----------------------------------
        claimed = 0
        if lang == "en":
            for p in manifest["minimal_pairs"]["pairs"]:
                claimed += 1
                ra, rb = by_id[p["record_a"]], by_id[p["record_b"]]
                d = pair_diff(bound_fact_map(ra), bound_fact_map(rb))
                gid = "%s:%s" % (lang, p["pair_id"])
                exp_diff = (ra["expected_sections"]
                            != rb["expected_sections"])
                if (len(d) == 1 and d[0][0] == p["flipped_fact"]):
                    verified_pairs.append({
                        "pair_group": gid, "language": lang,
                        "pair_id": p["pair_id"], "cluster": p["cluster"],
                        "record_a": p["record_a"], "record_b": p["record_b"],
                        "flipped_fact": p["flipped_fact"],
                        "expected_sections_differ": exp_diff})
                    for rid in (p["record_a"], p["record_b"]):
                        if (lang, rid) in pair_group_of:
                            errors.append("EN %s in two verified pairs" % rid)
                        pair_group_of[(lang, rid)] = gid
                else:
                    if not d:
                        reason = ("0 bound-fact diffs (flip lives outside "
                                  "bound facts: %s)" % p["flipped_fact"])
                    elif len(d) == 1:
                        reason = ("1 bound-fact diff but flipped_fact "
                                  "mismatch")
                    else:
                        reason = ("%d bound-fact diffs: %s"
                                  % (len(d), sorted("%s/%s" % k for k in d)))
                    withdrawn_pairs.append({
                        "pair_group_claimed": gid, "language": lang,
                        "pair_id": p["pair_id"], "cluster": p["cluster"],
                        "record_a": p["record_a"], "record_b": p["record_b"],
                        "flipped_fact": p["flipped_fact"], "reason": reason,
                        "expected_sections_differ": exp_diff})
        else:
            grp_aids = parse_kn_pair_groups()
            by_aid = archetype_slices(recs, manifest)
            for grp, aids in sorted(grp_aids.items()):
                assert len(aids) == 2, "%s: %s" % (grp, aids)
                a_list, b_list = by_aid[aids[0]], by_aid[aids[1]]
                n = min(len(a_list), len(b_list))
                mclaimed = manifest["minimal_pairs_per_group"][grp]
                if n != mclaimed:
                    errors.append("%s %s: ordinal pairs %d != manifest "
                                  "claimed %d" % (lang, grp, n, mclaimed))
                claimed += n
                for i in range(n):
                    ra, rb = a_list[i], b_list[i]
                    d = pair_diff(bound_fact_map(ra), bound_fact_map(rb))
                    gid = "%s:%s-%02d" % (lang, grp, i)
                    exp_diff = (ra["expected_sections"]
                                != rb["expected_sections"])
                    if len(d) == 1:
                        verified_pairs.append({
                            "pair_group": gid, "language": lang,
                            "pair_id": "%s-%02d" % (grp, i),
                            "cluster": cluster_of[(lang, ra["id"])],
                            "record_a": ra["id"], "record_b": rb["id"],
                            "flipped_fact": d[0][0],
                            "expected_sections_differ": exp_diff})
                        for r in (ra, rb):
                            key = (lang, r["id"])
                            if key in pair_group_of:
                                errors.append("%s %s in two verified pairs"
                                              % (lang, r["id"]))
                            pair_group_of[key] = gid
                    else:
                        if not d:
                            reason = "0 bound-fact diffs"
                        else:
                            reason = ("%d bound-fact diffs: %s"
                                      % (len(d),
                                         sorted("%s/%s" % k for k in d)))
                        withdrawn_pairs.append({
                            "pair_group_claimed": gid, "language": lang,
                            "pair_id": "%s-%02d" % (grp, i),
                            "cluster": cluster_of[(lang, ra["id"])],
                            "record_a": ra["id"], "record_b": rb["id"],
                            "flipped_fact": None, "reason": reason,
                            "expected_sections_differ": exp_diff})
        print("%s: claimed pairs %d, verified %d, withdrawn %d" %
              (lang, claimed,
               sum(1 for p in verified_pairs if p["language"] == lang),
               sum(1 for p in withdrawn_pairs if p["language"] == lang)))

    print("cluster totals: %s (sum %d)"
          % (dict(cluster_totals), sum(cluster_totals.values())))
    print("verified pairs total: %d (%d records marked)"
          % (len(verified_pairs), len(pair_group_of)))
    print("withdrawn pairs total: %d" % len(withdrawn_pairs))
    if errors:
        print("ERRORS:")
        for e in errors:
            print("  -", e)
        return 1

    attribution = {
        "generated_by": "scripts/lane_f2_attribute.py (Lane F2)",
        "rule_cluster": ("family code in record id (EN) / scenario_family_id "
                         "(KN/Kanglish); EN PR records via EN manifest pair "
                         "links; totals verified against manifests"),
        "rule_pair_v1": ("bound-fact maps (fact_key, person_id) -> polarity "
                         "differ in exactly one key (EN: that key must be "
                         "the claimed flipped_fact); whether "
                         "expected_sections also differ is recorded per pair "
                         "but is not a verification condition"),
        "verified_pairs_expected_sections_differ": sum(
            1 for p in verified_pairs if p["expected_sections_differ"]),
        "cluster_totals": dict(cluster_totals),
        "per_language_cluster": per_lang_cluster,
        "verified_pairs": verified_pairs,
        "withdrawn_pairs": withdrawn_pairs,
        "records": [{"language": lang, "id": rid, "cluster": cl,
                     "pair_group": pair_group_of.get((lang, rid))}
                    for (lang, rid), cl in sorted(cluster_of.items())],
    }

    if not args.apply:
        print("DRY RUN — no files written. Re-run with --apply to write.")
        return 0

    # ---- apply: rewrite the 4 corpus files, nothing else changes -------
    for fname in list(LANG_FILES.values()) + ["merged.jsonl"]:
        path = DATA / fname
        lines = path.read_text(encoding="utf-8").splitlines()
        out_lines = []
        for line in lines:
            if not line.strip():
                out_lines.append(line)
                continue
            rec = json.loads(line)
            key = (rec["language"], rec["id"])
            rec["cluster"] = cluster_of[key]
            pg = pair_group_of.get(key)
            if pg is not None:
                rec["pair_group"] = pg
            elif "pair_group" in rec:
                del rec["pair_group"]
            out_lines.append(json.dumps(rec, ensure_ascii=False))
        path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
        print("rewrote %s (%d records)" % (fname, len(out_lines)))
    Path(args.out).write_text(json.dumps(attribution, ensure_ascii=False,
                                         indent=1), encoding="utf-8")
    print("wrote %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

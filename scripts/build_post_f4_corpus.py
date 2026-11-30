#!/usr/bin/env python3
"""Lane F4: build the post-F4 corpus.

Reads data/synthetic_v8/merged.jsonl (Phase-1 corpus, NEVER modified) and
writes two NEW files:
  - data/synthetic_v8/merged_post_f4.jsonl : 4,805 minus the 948 quarantined
    records, with the M7 relabel (110 records) and the D1-2 meaning
    correction (329 hma-27 section_context entries) applied.
  - data/synthetic_v8/quarantine_probe.jsonl : the 948 removed records,
    each annotated with "quarantine_questions" (question id(s)) and
    "quarantine_reason". NOT deleted, NOT relabelled.
  - docs/hardcore/post_f4_manifest.json : counts, per-question lists,
    M7 matched strings, D1-2 counts, source SHA, post-quarantine totals.

Quarantine shapes (PG-2 / brutal-overnight-training-plan.md SS4.4; all
predicates use ingest normalize + flatten, the same derivation as the
corpus oracle):
  Q-STR   : 'hma-27' in expected AND stridhan_claim supported (355)
  Q-F5E2  : 'hma-27' in expected AND joint_property_claim supported AND
            proceeding_pending_hma supported (262)
  Q-M2    : expected == ['hma-24'] AND proceeding_pending_hma AND
            interim_asked AND money_fact supported (81)
  Q-M6ii  : dv_injury_comp_asked supported AND 'pwdva-20' in expected
            AND 'pwdva-22' NOT in expected (250)
  Overlaps between the four shapes must be 0 (asserted).
  SMA: 0 records expect sma-36/37/38 (asserted) -- known gap, filed.

M7 relabel (the ONE label change, pg2-m7-relabel.md): records with
lockout + residence_claim, expected == ['pwdva-17', 'pwdva-18'], whose
question text names the mother-in-law as the lockout actor (Kannada
atte / roman atte / mother-in-law). Add 'pwdva-19' to expected_sections.
Asserted: exactly 110 records; disjoint from the quarantine sets.

D1-2 text correction: in section_context entries with section_id
'hma-27', replace the drift meaning (key "meaning" in the v8 corpus)
  "In a divorce or related case under the Act, the court can order how
   property owned jointly or by one spouse should be divided or returned."
with the joint-only wording
  "In a divorce or related case under the Act, the court can order how
   property owned jointly by both spouses should be divided or returned."
and the drift conditions
  ['a proceeding under the Act is pending',
   'the property is jointly owned or belongs to one spouse']
with
  ['a proceeding under the Act is pending',
   'the property is jointly owned by both spouses'].
The full corpus carries 329 drift entries; 262 of them sit inside
quarantined records (probe set preserved byte-identical for review),
so 67 are corrected in the post-F4 corpus. Asserted: full-corpus
drift == 329; post-F4 meaning replacements == post-F4 conditions
replacements (both 67).

Run: python3 scripts/build_post_f4_corpus.py
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import ingest_v8 as ing  # noqa: E402

SRC = ROOT / "data/synthetic_v8/merged.jsonl"
OUT_POST = ROOT / "data/synthetic_v8/merged_post_f4.jsonl"
OUT_PROBE = ROOT / "data/synthetic_v8/quarantine_probe.jsonl"
OUT_MANIFEST = ROOT / "docs/hardcore/post_f4_manifest.json"

DRIFT_MEANING = (
    "In a divorce or related case under the Act, the court can order how "
    "property owned jointly or by one spouse should be divided or returned."
)
FIXED_MEANING = (
    "In a divorce or related case under the Act, the court can order how "
    "property owned jointly by both spouses should be divided or returned."
)
DRIFT_CONDITIONS = [
    "a proceeding under the Act is pending",
    "the property is jointly owned or belongs to one spouse",
]
FIXED_CONDITIONS = [
    "a proceeding under the Act is pending",
    "the property is jointly owned by both spouses",
]

# Mother-in-law actor patterns for the M7 relabel (record the exact
# matched string per record in the manifest).
M7_PATTERNS = [
    ("kn_atte", re.compile("ಅತ್ತೆ")),
    ("kn_taayi", re.compile("ತಾಯಿ")),
    # Roman "atte" is a STEM match (\batte\w*), not a whole-word match:
    # inflected "atteyu" (atte + nominative -yu, "the mother-in-law")
    # is the actor in 10 records a \batte\b match misses. Verified
    # 2026-11-29: stem match gives 51 KN-roman (41 bare atte + 10
    # atteyu), and every stem-matched record has a mother-in-law person
    # in its people list. A bare substring would overcount via "matte".
    ("roman_atte", re.compile(r"\batte\w*", re.IGNORECASE)),
    ("roman_mother_in_law", re.compile(r"mother-in-law", re.IGNORECASE)),
]

Q_STR = "Q-STR"
Q_F5E2 = "Q-F5E2"
Q_M2 = "Q-M2"
Q_M6II = "Q-M6ii"


def sup(flat, key):
    return flat.get(key) == "supported"


def main():
    src_bytes = SRC.read_bytes()
    src_sha = hashlib.sha256(src_bytes).hexdigest()
    records = [json.loads(line) for line in src_bytes.decode("utf-8").splitlines() if line.strip()]
    print(f"source: {SRC} sha256={src_sha} n={len(records)}")
    assert len(records) == 4805, f"expected 4805 records, got {len(records)}"

    # SMA check: no training record may expect sma-36/37/38.
    sma = [r for r in records if set(r["expected_sections"]) & {"sma-36", "sma-37", "sma-38"}]
    assert not sma, f"{len(sma)} records expect sma-36/37/38"
    print("SMA: 0 records expect sma-36/37/38 (known gap, filed)")

    quarantine = {}  # (id, language) -> [question ids]
    m7 = {}  # (id, language) -> matched pattern name + string
    n_meaning_fixed = 0
    n_conditions_fixed = 0
    n_drift_full_corpus = 0

    for raw in records:
        key = (raw["id"], raw.get("language"))
        nr = ing.normalize_record(raw, "canonical")
        flat = ing.flatten_facts(nr)
        exp = raw["expected_sections"]

        qs = []
        if "hma-27" in exp and sup(flat, "stridhan_claim"):
            qs.append(Q_STR)
        if "hma-27" in exp and sup(flat, "joint_property_claim") and sup(flat, "proceeding_pending_hma"):
            qs.append(Q_F5E2)
        if (
            exp == ["hma-24"]
            and sup(flat, "proceeding_pending_hma")
            and sup(flat, "interim_asked")
            and sup(flat, "money_fact")
        ):
            qs.append(Q_M2)
        if sup(flat, "dv_injury_comp_asked") and "pwdva-20" in exp and "pwdva-22" not in exp:
            qs.append(Q_M6II)
        if qs:
            assert len(qs) == 1, f"{key}: record matches multiple quarantine shapes {qs}"
            quarantine[key] = qs

        # M7 shape: lockout + residence_claim, expected [17, 18] only,
        # text names the mother-in-law as the lockout actor.
        if (
            sup(flat, "coercive_eviction_or_lockout")
            and sup(flat, "residence_claim")
            and exp == ["pwdva-17", "pwdva-18"]
        ):
            text = raw.get("question_text", "")
            for name, pat in M7_PATTERNS:
                hit = pat.search(text)
                if hit:
                    m7[key] = {"pattern": name, "matched": hit.group(0)}
                    break

    counts = Counter(q for qs in quarantine.values() for q in qs)
    print("quarantine counts:", dict(counts), "total:", len(quarantine))
    assert counts[Q_STR] == 355, counts
    assert counts[Q_F5E2] == 262, counts
    assert counts[Q_M2] == 81, counts
    assert counts[Q_M6II] == 250, counts
    assert len(quarantine) == 948, len(quarantine)

    print("M7 candidates:", len(m7), Counter(v["pattern"] for v in m7.values()))
    assert len(m7) == 110, f"M7 expected 110, got {len(m7)}"
    assert not (set(m7) & set(quarantine)), "M7 set overlaps quarantine set"

    # Full-corpus drift count (before any quarantine split), for the manifest.
    for raw in records:
        for sc in raw.get("section_context") or []:
            if sc.get("section_id") == "hma-27" and sc.get("meaning") == DRIFT_MEANING:
                n_drift_full_corpus += 1
    assert n_drift_full_corpus == 329, n_drift_full_corpus

    post, probe = [], []
    for raw in records:
        key = (raw["id"], raw.get("language"))
        if key in quarantine:
            rec = dict(raw)
            rec["quarantine_questions"] = quarantine[key]
            rec["quarantine_reason"] = (
                "PG-2 undecided cluster (see docs/hardcore/pg2-legal-questions.md): "
                + "; ".join(quarantine[key])
                + ". Removed from train AND dev into this probe set; "
                "NOT deleted, NOT relabelled."
            )
            probe.append(rec)
            continue
        rec = dict(raw)
        if key in m7:
            exp = sorted(set(rec["expected_sections"]) | {"pwdva-19"})
            assert exp == ["pwdva-17", "pwdva-18", "pwdva-19"], exp
            rec["expected_sections"] = exp
        for sc in rec.get("section_context") or []:
            if sc.get("section_id") == "hma-27":
                # NOTE: the v8 corpus key is "meaning", not
                # "section_meaning_plain" (that is the Lane 2 template key).
                if sc.get("meaning") == DRIFT_MEANING:
                    sc["meaning"] = FIXED_MEANING
                    n_meaning_fixed += 1
                if list(sc.get("conditions") or []) == DRIFT_CONDITIONS:
                    sc["conditions"] = list(FIXED_CONDITIONS)
                    n_conditions_fixed += 1
        post.append(rec)

    print(f"D1-2: drift in full corpus={n_drift_full_corpus} "
          f"meaning replacements={n_meaning_fixed} conditions replacements={n_conditions_fixed}")
    assert n_meaning_fixed == n_conditions_fixed, (n_meaning_fixed, n_conditions_fixed)
    assert n_meaning_fixed == 67, n_meaning_fixed
    assert len(post) == 3857, len(post)
    assert len(probe) == 948, len(probe)

    with OUT_POST.open("w", encoding="utf-8") as fh:
        for rec in post:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with OUT_PROBE.open("w", encoding="utf-8") as fh:
        for rec in probe:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def lang_counts(rs):
        return dict(Counter(r.get("language") for r in rs))

    def cluster_counts(rs):
        return dict(Counter(r.get("cluster") for r in rs))

    manifest = {
        "source": "data/synthetic_v8/merged.jsonl",
        "source_sha256": src_sha,
        "source_n": len(records),
        "built_by": "scripts/build_post_f4_corpus.py (Lane F4, 2026-11-29)",
        "quarantine": {
            "total": len(probe),
            "per_question": {q: counts[q] for q in (Q_STR, Q_F5E2, Q_M2, Q_M6II)},
            "per_language": lang_counts(probe),
            "per_cluster": cluster_counts(probe),
            "overlaps_between_shapes": 0,
            "ids": {q: sorted(i for (i, _l), qs in quarantine.items() if q in qs)
                    for q in (Q_STR, Q_F5E2, Q_M2, Q_M6II)},
        },
        "sma_excluded": 0,
        "m7_relabel": {
            "total": len(m7),
            "by_pattern": dict(Counter(v["pattern"] for v in m7.values())),
            "records": [
                {"id": i, "language": lang, "pattern": v["pattern"], "matched": v["matched"]}
                for (i, lang), v in sorted(m7.items())
            ],
        },
        "d1_2_correction": {
            "drift_entries_full_corpus": n_drift_full_corpus,
            "meaning_replacements_post_f4": n_meaning_fixed,
            "conditions_replacements_post_f4": n_conditions_fixed,
            "drift_entries_preserved_uncorrected_in_probe": n_drift_full_corpus - n_meaning_fixed,
            "drift_meaning": DRIFT_MEANING,
            "fixed_meaning": FIXED_MEANING,
        },
        "post_f4": {
            "total": len(post),
            "per_language": lang_counts(post),
            "per_cluster": cluster_counts(post),
            "per_question_m7_applied": len(m7),
        },
        "train_dev_note": (
            "Post-quarantine total 3,857. With a ~600-record dev split, "
            "train N is ~3,257, BELOW the 3,500 threshold in the brutal "
            "overnight plan: the learning curve RE-STEPS to 2k/full "
            "(plan section 2.2). No train/dev split is made here; the "
            "coordinator splits merged_post_f4.jsonl."
        ),
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT_POST} ({len(post)} records)")
    print(f"wrote {OUT_PROBE} ({len(probe)} records)")
    print(f"wrote {OUT_MANIFEST}")
    print("post-F4 per-language:", lang_counts(post))
    print("post-F4 per-cluster:", cluster_counts(post))


if __name__ == "__main__":
    main()

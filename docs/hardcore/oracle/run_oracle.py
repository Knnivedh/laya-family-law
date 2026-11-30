"""Lane H (graph oracle) — reproduction runner. Read-only on graph code.

Method (mirrors Lane 4 §2.2 and the scoring harness):
- Gold issues + flat facts from docs/hardcore/oracle/oracle_fixture_19.jsonl
  (reconstructed from lane-02-template.md worked examples F1-F6 + F7-E3;
  no test-bank/sealed material).
- Routing via tests/recall_eval.py::predict_sections_from_stage1, which is
  the harness's own conversion (enum M/F/U -> male/female/unknown,
  negated_issues derived from denied issues) into
  src/laya_v7_graph.py::evaluate_stage2_v7.
- Both custody vocabs: v3_bundled (harness default) and statutory_primary.
- Sensitivity check: flat facts restricted to the keys the example lists
  vs the full 28-key dict with absent keys = "unknown" (harness shape).
- SMA ss.36-38 probe + F8-E1 supplementary probe call evaluate_stage2_v7
  directly to read kept_ids AND v72.staged_dispositions.
- Corpus oracle: globs data/synthetic_v8/corpus_*.jsonl; NOT RUN if absent.
"""
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from src.laya_v7_graph import evaluate_stage2_v7  # noqa: E402
from src.laya_v7_schema import IssueEvidence  # noqa: E402
from recall_eval import FACTS as SCHEMA_FACTS  # noqa: E402
from recall_eval import predict_sections_from_stage1  # noqa: E402

ORACLE_DIR = ROOT / "docs" / "hardcore" / "oracle"


def load_fixture():
    recs = []
    with open(ORACLE_DIR / "oracle_fixture_19.jsonl", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs


def full_facts(rec):
    """Full 28-key flat dict, absent keys = 'unknown' (harness shape)."""
    out = {k: "unknown" for k in SCHEMA_FACTS}
    out.update(rec["facts"])
    return out


def direct_decision(issues, facts, enums, custody_vocab="v3_bundled"):
    """Same conversion as predict_sections_from_stage1, but returns the
    full evaluate_stage2_v7 decision dict (kept_ids + dispositions +
    v72.staged_dispositions)."""
    issue_evs = {}
    for name, val in (issues or {}).items():
        intent = str(val) if isinstance(val, str) else "uncertain"
        if intent not in ("requested", "incidental", "denied", "uncertain"):
            intent = "uncertain"
        issue_evs[name] = IssueEvidence(
            issue=name, intent=intent, source="lane-H-oracle", confidence=1.0
        )
    stage2 = {}
    for name, val in (facts or {}).items():
        stage2[name] = str(val)
    for head, val in (enums or {}).items():
        norm = str(val)
        if head == "claimant_sex":
            norm = {"M": "male", "F": "female", "U": "unknown"}.get(norm, norm)
        stage2[head] = norm
    denied = {n for n, ev in issue_evs.items() if ev.intent == "denied"}
    stage2["negated_issues"] = set(denied)
    stage2["denied_issues"] = set(denied)
    return evaluate_stage2_v7(issue_evs, stage2, custody_vocab=custody_vocab)


def run_19():
    recs = load_fixture()
    assert len(recs) == 19, f"fixture has {len(recs)} records, expected 19"
    rows = []
    for rec in recs:
        expected = sorted(rec["expected_sections"])
        got_bundled = sorted(
            predict_sections_from_stage1(
                rec["issues"], rec["facts"], rec["enums"],
                custody_vocab="v3_bundled",
            )
        )
        got_stat = sorted(
            predict_sections_from_stage1(
                rec["issues"], rec["facts"], rec["enums"],
                custody_vocab="statutory_primary",
            )
        )
        # Sensitivity: full 28-key facts must not change the outcome.
        got_full = sorted(
            predict_sections_from_stage1(
                rec["issues"], full_facts(rec), rec["enums"],
                custody_vocab="v3_bundled",
            )
        )
        sens_same = got_full == got_bundled
        # Disposition reason codes for the v3_bundled run (evidence).
        dec = direct_decision(rec["issues"], rec["facts"], rec["enums"])
        reasons = {
            sid: (d.get("reason_codes") or [])
            for sid, d in dec["dispositions"].items()
            if sid in set(got_bundled)
        }
        rows.append({
            "example": rec["example"],
            "id": rec["id"],
            "expected": expected,
            "got_v3_bundled": got_bundled,
            "got_statutory_primary": got_stat,
            "extra_v3_bundled": sorted(set(got_bundled) - set(expected)),
            "missing_v3_bundled": sorted(set(expected) - set(got_bundled)),
            "extra_statutory_primary": sorted(set(got_stat) - set(expected)),
            "missing_statutory_primary": sorted(set(expected) - set(got_stat)),
            "exact_v3_bundled": got_bundled == expected,
            "exact_statutory_primary": got_stat == expected,
            "got_v3_bundled_full28_unknown": got_full,
            "exact_v3_bundled_full28_unknown": got_full == expected,
            "sensitivity_full28_same_as_listed": sens_same,
            "kept_reason_codes_v3_bundled": reasons,
            "gated_out_v3_bundled": dec.get("gated_out", []),
        })
    return rows


# --- SMA ss.36-38 probe -------------------------------------------------
# Lane 1 keyword 19 / Lane 4 D1-5: SMA wife, registered marriage, SMA
# Chapter V/VI proceeding pending, no independent income -> s.36;
# decree passed -> s.37; minor child in SMA proceeding -> s.38.
SMA_BASE_ENUMS = {"claimant_sex": "F", "claimant_role": "spouse",
                  "modality_time": "present"}


def sma_probe(name, issues, facts):
    dec = direct_decision(issues, facts, SMA_BASE_ENUMS)
    staged = dec.get("v72", {}).get("staged_dispositions", {})
    return {
        "probe": name,
        "issues": issues,
        "facts": facts,
        "kept_ids": sorted(dec["kept_ids"]),
        "sma_in_kept_ids": sorted(
            s for s in dec["kept_ids"] if s.startswith("sma-3")),
        "staged_dispositions": {
            sid: {"status": d.get("status"),
                  "reason_codes": d.get("reason_codes"),
                  "missing_facts": d.get("missing_facts")}
            for sid, d in staged.items()
            if sid in ("sma-36", "sma-37", "sma-38")
        },
        "all_staged_keys": sorted(staged.keys()),
    }


def run_sma():
    out = []
    out.append(sma_probe(
        "P-SMA-36 (wife, SMA registered marriage, SMA Ch V/VI proceeding "
        "pending, no independent income, interim maintenance asked)",
        {"maintenance": "requested", "custody": "uncertain",
         "residence": "uncertain", "divorce": "incidental",
         "stridhan": "uncertain", "joint_property": "uncertain",
         "violence": "uncertain", "dv_compensation": "uncertain",
         "restitution": "uncertain", "birth_certificate": "uncertain",
         "procedure": "uncertain"},
        {"governing_act": "sma",
         "marriage_registered_under_sma": "supported",
         "sma_proceeding_pending": "supported",
         "wife_no_independent_income": "supported",
         "money_fact": "supported",
         "interim_asked": "supported"},
    ))
    out.append(sma_probe(
        "P-SMA-37 (wife, SMA marriage, SMA decree passed, permanent "
        "alimony asked)",
        {"maintenance": "requested", "custody": "uncertain",
         "residence": "uncertain", "divorce": "incidental",
         "stridhan": "uncertain", "joint_property": "uncertain",
         "violence": "uncertain", "dv_compensation": "uncertain",
         "restitution": "uncertain", "birth_certificate": "uncertain",
         "procedure": "uncertain"},
        {"governing_act": "sma",
         "marriage_registered_under_sma": "supported",
         "sma_decree_passed": "supported",
         "money_fact": "supported",
         "lump_sum_settlement": "supported"},
    ))
    out.append(sma_probe(
        "P-SMA-38 (SMA marriage, SMA proceeding pending, custody of "
        "minor child asked)",
        {"maintenance": "uncertain", "custody": "requested",
         "residence": "uncertain", "divorce": "uncertain",
         "stridhan": "uncertain", "joint_property": "uncertain",
         "violence": "uncertain", "dv_compensation": "uncertain",
         "restitution": "uncertain", "birth_certificate": "uncertain",
         "procedure": "uncertain"},
        {"governing_act": "sma",
         "marriage_registered_under_sma": "supported",
         "sma_proceeding_pending": "supported",
         "custody_claim": "supported",
         "minor_child": "supported"},
    ))
    out.append(sma_probe(
        "P-SMA-36-NOREGIME (control: same maintenance facts as P-SMA-36 "
        "but NO governing_act / SMA facts at all)",
        {"maintenance": "requested", "custody": "uncertain",
         "residence": "uncertain", "divorce": "uncertain",
         "stridhan": "uncertain", "joint_property": "uncertain",
         "violence": "uncertain", "dv_compensation": "uncertain",
         "restitution": "uncertain", "birth_certificate": "uncertain",
         "procedure": "uncertain"},
        {"money_fact": "supported",
         "wife_no_independent_income": "supported",
         "interim_asked": "supported"},
    ))
    return out


def run_f8e1():
    """Supplementary probe (Lane 4 §2.2, provisional — NOT in the 19):
    F8-E1 succession question reuses money_fact for estate money."""
    issues = {"maintenance": "uncertain", "custody": "uncertain",
              "residence": "uncertain", "divorce": "uncertain",
              "stridhan": "uncertain", "joint_property": "uncertain",
              "violence": "uncertain", "dv_compensation": "uncertain",
              "restitution": "uncertain", "birth_certificate": "uncertain",
              "procedure": "requested"}
    dec = direct_decision(issues, {"money_fact": "supported"},
                          {"claimant_sex": "F", "claimant_role": "other",
                           "modality_time": "present"})
    return {"probe": "F8-E1 (supplementary, provisional)",
            "id": "LAYA8-SUC-0001",
            "expected_sections": ["PROVISIONAL - pending Lane 1"],
            "got_v3_bundled": sorted(dec["kept_ids"]),
            "kept_reason_codes": {
                sid: (d.get("reason_codes") or [])
                for sid, d in dec["dispositions"].items()
                if sid in set(dec["kept_ids"])
            }}


def run_corpus():
    files = sorted(glob.glob(str(ROOT / "data" / "synthetic_v8" / "corpus_*.jsonl")))
    if not files:
        return {"status": "NOT RUN",
                "reason": "no data/synthetic_v8/corpus_*.jsonl files exist yet",
                "files": []}
    return {"status": "RAN", "files": files}  # filled by caller if present


def main():
    rows = run_19()
    exact_b = sum(r["exact_v3_bundled"] for r in rows)
    exact_s = sum(r["exact_statutory_primary"] for r in rows)
    sens_ok = all(r["sensitivity_full28_same_as_listed"] for r in rows)
    sma = run_sma()
    f8e1 = run_f8e1()
    corpus = run_corpus()
    result = {
        "fixture": "docs/hardcore/oracle/oracle_fixture_19.jsonl (19 records)",
        "method": "tests/recall_eval.py::predict_sections_from_stage1 -> "
                  "src/laya_v7_graph.py::evaluate_stage2_v7; "
                  "gold issues + flat facts; enum M/F/U mapped; "
                  "negated_issues from denied issues",
        "n": len(rows),
        "exact_v3_bundled": f"{exact_b}/{len(rows)}",
        "exact_statutory_primary": f"{exact_s}/{len(rows)}",
        "sensitivity_full28_same_as_listed_facts": sens_ok,
        "rows": rows,
        "sma_probes": sma,
        "f8e1_supplementary_probe": f8e1,
        "corpus_oracle": corpus,
    }
    with open(ORACLE_DIR / "oracle_results.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"v3_bundled exact: {exact_b}/{len(rows)}")
    print(f"statutory_primary exact: {exact_s}/{len(rows)}")
    print(f"sensitivity full-28 == listed-only: {sens_ok}")
    for r in rows:
        if not r["exact_v3_bundled"]:
            print(f"  MISMATCH {r['example']}: expected {r['expected']} "
                  f"got {r['got_v3_bundled']} (stat_primary: "
                  f"{r['got_statutory_primary']})")
    for p in sma:
        print(f"  SMA {p['probe'][:60]}... kept={p['kept_ids']} "
              f"staged={p['staged_dispositions']}")
    print(f"  F8-E1 probe: got {f8e1['got_v3_bundled']}")
    print(f"  corpus oracle: {corpus['status']}")


if __name__ == "__main__":
    main()

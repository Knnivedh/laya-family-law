"""Lane B unit tests: v8 loader + bound-fact -> flat-fact derivation.

Run from the repo root:
    python3 -m unittest discover -s tests -p "test_v8_loader.py" -v
(or: python3 tests/test_v8_loader.py)

Covers PG-1 items 1-2 (hardcore-finetune-plan.md §4.2):
  (a) loader accepts a v8 fixture (3 records, one per language);
  (b) loader still accepts a v7.1-shaped fixture, unchanged;
  (c) derivation on the F3-E2 case (divorce_asked P1 denied vs being_filed
      P2 supported in PR1 must NOT collapse) + the genuine same-key /
      two-proceeding case (named-proceeding and most-recent branches);
  (d) --check-data-only exits 0 on the v8 fixture with counts matching
      tests/fixtures_v8/MANIFEST.json.
No accuracy number is claimed anywhere here.
"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
if str(REPO_ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tests"))

import ingest_v8 as ingest_mod  # noqa: E402 - single source of truth (Lane F6)

from src.laya_v7_classifier import (  # noqa: E402
    FACTS,
    ISSUES,
    _canonical_polarity_map,
    _derive_issues_from_facts_fallback,
    _FACT_INCIDENTAL_FALLBACK,
    _FACT_TO_ISSUE_FALLBACK,
    _POLARITY_TO_STATE_FALLBACK,
    _ingest_v8,
    _normalise_bound_fact,
    derive_enums_from_people,
    derive_flat_facts,
    derive_flat_facts_with_provenance,
    load_corpus_jsonl,
)

# Lane F4 oracle runner (enums reference). Imported, not copied: its
# enums_from_people is the OD-2 rule the loader must match.
_RUNNER_SPEC = importlib.util.spec_from_file_location(
    "run_corpus_oracle_v43",
    REPO_ROOT / "docs" / "hardcore" / "oracle" / "run_corpus_oracle_v43.py")
_RUNNER = importlib.util.module_from_spec(_RUNNER_SPEC)
_RUNNER_SPEC.loader.exec_module(_RUNNER)

POST_F4 = REPO_ROOT / "data" / "synthetic_v8" / "merged_post_f4.jsonl"

FIXTURES = REPO_ROOT / "tests" / "fixtures_v8"
V8_FIXTURE = FIXTURES / "v8_fixture.jsonl"
V71_FIXTURE = FIXTURES / "v71_fixture.jsonl"
MANIFEST = json.loads((FIXTURES / "MANIFEST.json").read_text(encoding="utf-8"))


def _raw_records(path):
    return [json.loads(line) for line in
            Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


class TestV8Loader(unittest.TestCase):
    def test_a_loader_accepts_v8_fixture(self):
        records, report = load_corpus_jsonl(V8_FIXTURE)
        self.assertEqual(len(records), 3)
        self.assertEqual(report["n_ok"], 3)
        self.assertEqual(report["n_v8_records"], 3)
        self.assertEqual(report["n_v71_records"], 0)
        self.assertEqual(report["langs"], {"en": 1, "kn": 1, "kn_roman": 1})
        self.assertEqual(report["n_facts_total"], 8)
        self.assertEqual(report["n_bound_facts"], 8)
        self.assertEqual(report["n_bound_facts_with_proceeding"], 6)
        self.assertEqual(report["n_expected_sections"], 4)
        self.assertEqual(report["n_section_context"], 4)
        by_id = {r["id"]: r for r in records}

        # Every record: bound facts retained with binding ids, section
        # context + expected sections READ (not ignored), spans keep
        # person/proceeding binding, fixture offsets are exact substrings.
        for raw, rec in zip(_raw_records(V8_FIXTURE), records):
            self.assertEqual(len(rec["facts_bound"]), len(raw["facts"]))
            for bf in rec["facts_bound"]:
                self.assertIn("subject_id", bf)
                self.assertIn("proceeding_id", bf)
            self.assertEqual(rec["expected_sections"], sorted(raw["expected_sections"]))
            self.assertEqual(len(rec["section_context"]), len(raw["section_context"]))
            self.assertEqual(len(rec["people"]), len(raw["people"]))
            self.assertEqual(len(rec["proceedings"]), len(raw["proceedings"]))
            self.assertEqual(rec["scenario"]["what_they_want"],
                             raw["scenario"]["what_they_want"])
            for sp in rec["spans"]:
                self.assertEqual(rec["text"][sp["start"]:sp["end"]], sp["text"])
            for bf in rec["facts_bound"]:
                es = bf["evidence_span"]
                self.assertEqual(rec["text"][es["start"]:es["end"]], es["text"])

        # Spot values: EN record keeps its proceeding binding on the span.
        div = by_id["LAYA8-DIV-0002"]
        self.assertEqual(div["spans"][0]["person_id"], "P1")
        self.assertEqual(div["spans"][0]["proceeding_id"], "PR1")
        self.assertEqual(div["claimant_person_id"], "P1")
        self.assertEqual(div["expected_sections"], ["hma-24"])
        # KN record: third-party claimant, no proceedings, 2 sections.
        cust = by_id["LAYA8-CUST-0003"]
        self.assertEqual(cust["expected_sections"],
                         ["gwa-1890", "welfare-principle"])
        self.assertEqual(cust["enums"]["claimant_role"], "other")
        self.assertEqual(cust["proceedings"], [])

    def test_b_loader_still_accepts_v71_fixture(self):
        raw = _raw_records(V71_FIXTURE)
        records, report = load_corpus_jsonl(V71_FIXTURE)
        self.assertEqual(len(records), 2)
        self.assertEqual(report["n_v71_records"], 2)
        self.assertEqual(report["n_v8_records"], 0)
        self.assertEqual(report["n_bound_facts"], 0)
        self.assertEqual(report["n_expected_sections"], 0)
        for raw_rec, rec in zip(raw, records):
            # Flat facts load EXACTLY as before: every key the record
            # carried keeps its state; missing keys default to unknown.
            for key, state in raw_rec["facts"].items():
                self.assertEqual(rec["facts"][key], state)
            self.assertEqual(rec["facts"]["money_fact"],
                             raw_rec["facts"].get("money_fact", "unknown"))
            self.assertEqual(rec["facts_bound"], [])
            self.assertEqual(rec["expected_sections"], [])
            self.assertEqual(rec["section_context"], [])
            self.assertIsNone(rec["claimant_person_id"])
            # v7.1 spans carry no binding; they stay None, not invented.
            for sp in rec["spans"]:
                self.assertIsNone(sp["person_id"])
                self.assertIsNone(sp["proceeding_id"])
            # meta.blocks preserved (smoke grouping still sees it).
            self.assertEqual(rec["meta"]["blocks"], raw_rec["meta"]["blocks"])

    def test_c_derivation_f3e2_no_collapse(self):
        raw = {r["id"]: r for r in _raw_records(V8_FIXTURE)}
        f3e2 = raw["LAYA8-DIV-0002"]
        flat, prov = derive_flat_facts_with_provenance(f3e2)
        # divorce_asked (P1, denied) and being_filed (P2, supported) are
        # different keys AND different subjects in the same proceeding PR1:
        # the flat dict must hold both states, not merge them.
        self.assertEqual(flat["divorce_asked"], "denied")
        self.assertEqual(flat["being_filed"], "supported")
        self.assertEqual(flat["interim_asked"], "supported")
        # Provenance names the rule that picked each value.
        self.assertEqual(prov["divorce_asked"]["rule"], "named_proceeding")
        self.assertEqual(prov["divorce_asked"]["fact"]["subject_id"], "P1")
        self.assertEqual(prov["being_filed"]["fact"]["subject_id"], "P2")
        # And the loader keeps BOTH bound facts distinct by proceeding.
        records, _ = load_corpus_jsonl(V8_FIXTURE)
        div = next(r for r in records if r["id"] == "LAYA8-DIV-0002")
        bound = {(b["fact_key"], b["subject_id"]): b for b in div["facts_bound"]}
        self.assertIn(("divorce_asked", "P1"), bound)
        self.assertIn(("being_filed", "P2"), bound)
        self.assertEqual(bound[("divorce_asked", "P1")]["state"], "denied")
        self.assertEqual(bound[("being_filed", "P2")]["state"], "supported")
        self.assertEqual(bound[("divorce_asked", "P1")]["proceeding_id"], "PR1")

    def test_c_derivation_two_proceedings_same_key(self):
        # The genuine collapse case: the SAME fact key in TWO proceedings.
        # PR1 divorce: divorce_asked denied. PR2 divorce: divorce_asked
        # supported. The flat dict can hold one value; the rule picks it
        # and facts_bound keeps both.
        def make_record(want):
            return {
                "scenario": {"what_they_want": want},
                "proceedings": [
                    {"proceeding_id": "PR1", "kind": "divorce", "status": "pending"},
                    {"proceeding_id": "PR2", "kind": "divorce", "status": "being_filed"},
                ],
                "facts": [
                    {"fact_key": "divorce_asked", "subject_id": "P1",
                     "proceeding_id": "PR1", "state": "denied"},
                    {"fact_key": "divorce_asked", "subject_id": "P1",
                     "proceeding_id": "PR2", "state": "supported"},
                ],
            }
        # Named proceeding wins: what_they_want names PR2 explicitly.
        flat, prov = derive_flat_facts_with_provenance(
            make_record("Monthly money while my PR2 divorce case is pending."))
        self.assertEqual(flat["divorce_asked"], "supported")
        self.assertEqual(prov["divorce_asked"]["rule"], "named_proceeding")
        # No proceeding named: most recent (PR2, last in the list) wins.
        flat, prov = derive_flat_facts_with_provenance(
            make_record("I want to stay married and need money."))
        self.assertEqual(flat["divorce_asked"], "supported")
        self.assertEqual(prov["divorce_asked"]["rule"], "most_recent_proceeding")
        # Most recent is list order: swap the proceedings, PR1 is now last.
        rec = make_record("I want to stay married and need money.")
        rec["proceedings"] = list(reversed(rec["proceedings"]))
        flat, prov = derive_flat_facts_with_provenance(rec)
        self.assertEqual(flat["divorce_asked"], "denied")
        self.assertEqual(prov["divorce_asked"]["rule"], "most_recent_proceeding")
        # Kind-word naming: PR2 is the divorce proceeding, PR1 maintenance.
        rec2 = {
            "scenario": {"what_they_want": "Monthly money while his divorce case is pending."},
            "proceedings": [
                {"proceeding_id": "PR1", "kind": "maintenance", "status": "pending"},
                {"proceeding_id": "PR2", "kind": "divorce", "status": "pending"},
            ],
            "facts": [
                {"fact_key": "money_fact", "subject_id": "P2",
                 "proceeding_id": "PR1", "state": "supported"},
                {"fact_key": "money_fact", "subject_id": "P2",
                 "proceeding_id": "PR2", "state": "denied"},
            ],
        }
        flat, prov = derive_flat_facts_with_provenance(rec2)
        self.assertEqual(flat["money_fact"], "denied")
        self.assertEqual(prov["money_fact"]["rule"], "named_proceeding")
        # derive_flat_facts (plain wrapper) agrees with the detailed call.
        self.assertEqual(derive_flat_facts(rec2), flat)

    def test_d_check_data_only_exits_0_with_manifest_counts(self):
        cmd = [sys.executable, str(REPO_ROOT / "scripts" / "train_v71_classifier.py"),
               "--train-file", str(V8_FIXTURE),
               "--val-file", str(V8_FIXTURE),
               "--check-data-only"]
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              cwd=str(REPO_ROOT), timeout=120)
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        m = MANIFEST["v8_fixture.jsonl"]
        expect = (f"records={m['records']} facts={m['facts']} "
                  f"bound_facts={m['bound_facts']}")
        self.assertIn(f"train: {expect}", proc.stdout)
        self.assertIn(f"val: {expect}", proc.stdout)
        self.assertIn(f"sections={m['sections']}", proc.stdout)
        self.assertIn("OK: train=3 val=3", proc.stdout)

if __name__ == "__main__":
    unittest.main(verbosity=2)


def _raw_post_f4(n=200):
    with POST_F4.open(encoding="utf-8") as fh:
        return [json.loads(next(fh)) for _ in range(n)]


class TestF6LoaderPolarityFix(unittest.TestCase):
    """Lane F6 (2026-11-29): canonical v8 records carry `polarity` only
    (no `state`), no `issues`, no `enums`. Before the fix the loader
    returned every fact "unknown" (14,000/14,000 flat values in the
    first 500 post-F4 records), every issue "uncertain" and every enum
    defaulted. These tests lock the fix to ingest's own derivation
    (scripts/ingest_v8.py) and Lane F4's OD-2 enum rule, measured on
    the post-F4 corpus — never on predicted numbers."""

    def test_f6_polarity_map_is_ingests_map(self):
        # The live loader path IS ingest's CANONICAL_POLARITY, not a
        # second copy: the runtime import must resolve in repo layout.
        self.assertIsNotNone(_ingest_v8())
        live = _canonical_polarity_map()
        expect = {pol: pair[0]
                  for pol, pair in ingest_mod.CANONICAL_POLARITY.items()}
        self.assertEqual(live, expect)
        self.assertEqual(live, {"positive": "supported",
                                "negative": "denied",
                                "uncertain": "unknown"})
        # And the fallback literal must equal it too, so the fallback
        # path can never silently diverge.
        self.assertEqual(_POLARITY_TO_STATE_FALLBACK, expect)

    def test_f6_issue_tables_match_ingest(self):
        self.assertEqual(_FACT_TO_ISSUE_FALLBACK, ingest_mod.FACT_TO_ISSUE)
        self.assertEqual(_FACT_INCIDENTAL_FALLBACK,
                         ingest_mod.FACT_INCIDENTAL)

    def test_f6_normalise_bound_fact_polarity_only(self):
        cases = [
            ({"fact_key": "violence", "polarity": "positive"},
             "supported"),
            ({"fact_key": "violence", "polarity": "negative"}, "denied"),
            ({"fact_key": "violence", "polarity": "uncertain"}, "unknown"),
            ({"fact_key": "violence", "polarity": "bogus"}, "unknown"),
            ({"fact_key": "violence"}, "unknown"),
        ]
        for raw, want in cases:
            bf = _normalise_bound_fact(raw)
            self.assertIsNotNone(bf)
            self.assertEqual(bf["state"], want, msg=str(raw))
            # The raw polarity is retained verbatim on the bound fact.
            self.assertEqual(bf["polarity"], raw.get("polarity"))

    def test_f6_explicit_state_still_wins_over_polarity(self):
        # Lane-2 / v7.1 records carry both: the explicit state is the
        # native field and must keep winning (pre-fix behaviour).
        bf = _normalise_bound_fact(
            {"fact_key": "violence", "state": "denied",
             "polarity": "positive"})
        self.assertEqual(bf["state"], "denied")
        bf = _normalise_bound_fact(
            {"fact_key": "violence", "state": "Supported",
             "polarity": "negative"})
        self.assertEqual(bf["state"], "supported")

    def test_f6_derive_flat_facts_raw_canonical_record(self):
        # derive_flat_facts called DIRECTLY on a raw canonical record
        # (polarity only) must also yield real states, not "unknown".
        raw = {
            "facts": [
                {"fact_key": "money_fact", "person_id": "P2",
                 "polarity": "positive"},
                {"fact_key": "violence", "person_id": "P2",
                 "polarity": "negative"},
                {"fact_key": "custody_claim", "person_id": "P1",
                 "polarity": "uncertain"},
            ],
            "proceedings": [],
        }
        flat = derive_flat_facts(raw)
        self.assertEqual(flat["money_fact"], "supported")
        self.assertEqual(flat["violence"], "denied")
        self.assertEqual(flat["custody_claim"], "unknown")
        flat2, prov = derive_flat_facts_with_provenance(raw)
        self.assertEqual(flat2, flat)
        self.assertEqual(prov["money_fact"]["fact"]["state"], "supported")

    def test_f6_bound_states_match_ingest_200(self):
        raw = _raw_post_f4(200)
        recs, _ = load_corpus_jsonl(POST_F4)
        recs = recs[:200]
        total = agree = 0
        for r_raw, r_load in zip(raw, recs):
            nrec = ingest_mod.normalize_record(r_raw, "canonical")
            self.assertIsNotNone(nrec)
            self.assertEqual(len(nrec["facts"]),
                             len(r_load["facts_bound"]))
            for f_ing, f_load in zip(nrec["facts"], r_load["facts_bound"]):
                total += 1
                self.assertEqual(f_ing["fact_key"], f_load["fact_key"])
                if f_ing["state"] == f_load["state"]:
                    agree += 1
        self.assertGreater(total, 0)
        self.assertEqual(agree, total,
                         f"bound-fact states must match ingest exactly, "
                         f"got {agree}/{total}")

    def test_f6_issues_match_ingest_derived_200(self):
        raw = _raw_post_f4(200)
        recs, _ = load_corpus_jsonl(POST_F4)
        recs = recs[:200]
        total = agree = 0
        for r_raw, r_load in zip(raw, recs):
            nrec = ingest_mod.normalize_record(r_raw, "canonical")
            derived = nrec["derived_issues"] or {}
            for iss in ISSUES:
                total += 1
                if r_load["issues"][iss] == derived.get(iss, "uncertain"):
                    agree += 1
        self.assertEqual(agree, total,
                         f"derived issues must match ingest exactly, "
                         f"got {agree}/{total}")

    def test_f6_issue_fallback_matches_ingest_function(self):
        # The fallback derivation (used only if ingest cannot be loaded)
        # must agree with ingest's own function on real bound facts.
        raw = _raw_post_f4(200)
        recs, _ = load_corpus_jsonl(POST_F4)
        for r_load in recs[:200]:
            self.assertEqual(
                _derive_issues_from_facts_fallback(r_load["facts_bound"]),
                ingest_mod.derive_issues_from_facts(r_load["facts_bound"]))

    def test_f6_enums_match_oracle_runner_200(self):
        raw = _raw_post_f4(200)
        recs, _ = load_corpus_jsonl(POST_F4)
        recs = recs[:200]
        total = agree = 0
        for r_raw, r_load in zip(raw, recs):
            want = _RUNNER.enums_from_people(r_raw)
            # The loader's own derivation function agrees with the
            # runner directly, not only through the loaded record.
            self.assertEqual(derive_enums_from_people(r_raw["people"]),
                             want)
            for head in ("claimant_sex", "claimant_role", "modality_time",
                         # Fix Lane 3 (P2): child_age_band is derived by
                         # both the loader and the F4 runner (lockstep).
                         "child_age_band"):
                total += 1
                if r_load["enums"][head] == want[head]:
                    agree += 1
            claimant = next(
                (p["person_id"] for p in r_raw["people"]
                 if p["role"] == "speaker_claimant"), None)
            self.assertEqual(r_load["claimant_person_id"], claimant)
        self.assertEqual(agree, total,
                         f"derived enums must match the F4 runner exactly, "
                         f"got {agree}/{total}")

    def test_f6_flat_facts_match_ingest_flatten_200(self):
        # 99%+ agreement; every mismatch must be a DEC-6 structural
        # conflict (same key, >=2 bound facts, differing polarity),
        # where the two documented tie-breaks legitimately differ:
        # ingest flatten = last-per-key-wins, loader = Lane 2 §1.3
        # (named -> most-recent -> no-proceeding -> first). Measured
        # 2026-11-29: 5,595/5,600 (99.91%), all 5 on money_fact.
        raw = _raw_post_f4(200)
        recs, _ = load_corpus_jsonl(POST_F4)
        recs = recs[:200]
        total = agree = 0
        mismatches = []
        for r_raw, r_load in zip(raw, recs):
            nrec = ingest_mod.normalize_record(r_raw, "canonical")
            flat = ingest_mod.flatten_facts(nrec)
            want = {k: "unknown" for k in FACTS}
            for k, v in flat.items():
                if k in want:
                    want[k] = v
            for k in FACTS:
                total += 1
                if r_load["facts"][k] == want[k]:
                    agree += 1
                else:
                    mismatches.append((r_raw, k))
        self.assertGreaterEqual(agree / total, 0.99,
                                f"flat facts must match ingest >=99%, "
                                f"got {agree}/{total}")
        for r_raw, k in mismatches:
            pols = {f.get("polarity") for f in r_raw["facts"]
                    if f.get("fact_key") == k}
            self.assertGreaterEqual(
                len(pols), 2,
                msg=f"{r_raw['id']}/{k}: flat mismatch without a "
                    f"same-key polarity conflict: {pols}")

    def test_f6_no_key_all_unknown_after_fix(self):
        # Before the fix all 28 keys were 100% "unknown" (full file).
        # After: no key may be 100% unknown, and the only all-unknown
        # records are exactly the ones with zero bound facts (75).
        # Fix Lane 3 (P2): the per-key check covers the ORIGINAL 28
        # heads only. The 36 P2 heads have no bound facts in the current
        # corpus yet (they are new — see docs/hardcore/gap-hunt-10x/
        # fix-p2.md corpus minimums, all 0 bound / NEEDS-DATA until the
        # data lanes generate them), so they are legitimately all-unknown
        # here; asserting otherwise would demand training data that does
        # not exist. The all-unknown-records check below still covers
        # every head (old + new).
        # Lane 1 (rebuild, 2026-11-30, §1.2 ratified): the top-level
        # False fallback now maps the zero-facts out-of-scope records
        # to flat in_scope "denied", so they are NO LONGER all-unknown.
        # All-unknown records are now exactly the zero-facts records
        # whose top-level in_scope is NOT False (in the current corpus
        # that set is empty — all 75 zero-facts records are top-level
        # False — but the assertion is written generally, not as a
        # hardcoded 0).
        recs, rep = load_corpus_jsonl(POST_F4)
        self.assertEqual(len(recs), 3857)
        self.assertEqual(rep["n_records_derived_issues"], 3772)
        self.assertEqual(rep["n_records_derived_enums"], 3857)
        for k in FACTS[:28]:
            states = {r["facts"][k] for r in recs}
            self.assertNotEqual(states, {"unknown"}, msg=k)
        raw = [json.loads(line) for line in
               POST_F4.read_text(encoding="utf-8").splitlines() if line]
        all_unk = [r for r in recs
                   if all(v == "unknown" for v in r["facts"].values())]
        no_facts = [r for r in raw if not r["facts"]]
        self.assertEqual(len(no_facts), 75)
        # Every zero-facts record is top-level False, hence denied.
        self.assertTrue(all(r.get("in_scope") is False for r in no_facts))
        zero_facts_denied = [r for r in recs
                             if r["id"] in {x["id"] for x in no_facts}]
        self.assertEqual(len(zero_facts_denied), 75)
        self.assertTrue(all(r["facts"]["in_scope"] == "denied"
                            for r in zero_facts_denied))
        all_unk_expected = [r for r in no_facts
                            if r.get("in_scope") is not False]
        self.assertEqual(len(all_unk), len(all_unk_expected))
        self.assertEqual({r["id"] for r in all_unk},
                         {r["id"] for r in all_unk_expected})

    def test_f6_raw_issues_and_enums_still_win(self):
        # Records that DO carry issues/enums (v8 fixture, Lane-2 shape)
        # keep them exactly as read — derivation must not overwrite.
        raw = _raw_records(V8_FIXTURE)
        recs, _ = load_corpus_jsonl(V8_FIXTURE)
        for raw_rec, rec in zip(raw, recs):
            for k, v in raw_rec["issues"].items():
                self.assertEqual(rec["issues"][k], v)
            for head in ("claimant_sex", "claimant_role", "modality_time"):
                self.assertEqual(rec["enums"][head],
                                 raw_rec["enums"][head])
            self.assertEqual(rec["claimant_person_id"],
                             raw_rec["enums"]["claimant_person_id"])

    def test_f6_check_data_only_post_f4(self):
        cmd = [sys.executable,
               str(REPO_ROOT / "scripts" / "train_v71_classifier.py"),
               "--data", str(POST_F4), "--check-data-only"]
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              cwd=str(REPO_ROOT), timeout=120)
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        self.assertIn("OK: train=3471 val=386", proc.stdout)


class TestFixLane1OracleRawRecord(unittest.TestCase):
    """Fix Lane 1 (P0, 2026-11-30, 10x gap hunt): `run_oracle_on_target`
    in scripts/ingest_v8.py used to call `flatten_facts` on the RAW
    record, whose canonical v8 facts carry only `polarity` — so every
    fact flattened to None and the oracle returned [] (the F2 30%
    measurement). These tests lock the fix: raw records must now score
    identically to their normalised form."""

    def test_flatten_facts_maps_polarity_on_raw_record(self):
        raw = _raw_post_f4(1)[0]  # LAYA8-MNT-0001
        self.assertEqual(raw["id"], "LAYA8-MNT-0001")
        flat = ingest_mod.flatten_facts(raw)
        self.assertEqual(flat.get("money_fact"), "supported")
        self.assertEqual(flat.get("violence"), "denied")
        self.assertNotIn(None, flat.values())

    def test_run_oracle_on_target_raw_equals_normalised(self):
        raw = _raw_post_f4(1)[0]
        kept_raw, status_raw = ingest_mod.run_oracle_on_target(raw)
        self.assertEqual(status_raw, "ok")
        self.assertEqual(kept_raw, ["bnss-144"])
        nrec = ingest_mod.normalize_record(raw, "canonical")
        kept_n, status_n = ingest_mod.run_oracle_on_target(nrec)
        self.assertEqual((kept_n, status_n), (kept_raw, status_raw))

    def test_run_oracle_on_target_raw_matches_normalised_first_50(self):
        for raw in _raw_post_f4(50):
            nrec = ingest_mod.normalize_record(raw, "canonical")
            self.assertEqual(
                ingest_mod.run_oracle_on_target(raw),
                ingest_mod.run_oracle_on_target(nrec),
                msg=raw["id"])


class TestLane1InScopeTopLevelFallback(unittest.TestCase):
    """Lane 1 (rebuild, 2026-11-30, 10x gap hunt): the §1.2 ratified
    empty-GT convention — top-level ``in_scope: true`` + a BOUND
    ``in_scope`` negative fact is the canonical v8 encoding of a denied
    in-scope decision — and the loader's top-level-False fallback.

    The loader never read the top-level field at all (flat came from
    bound facts only); the actual gap was records with NO bound
    ``in_scope`` fact and top-level ``in_scope: false`` (the 75 v8
    out-of-scope records with empty facts) falling through to
    ``"unknown"``. The fix: when no bound ``in_scope`` fact exists and
    top-level ``in_scope`` is False, flat ``in_scope`` is ``"denied"``
    (provenance rule ``top_level_in_scope_false``). Bound facts still
    win; top-level True deliberately does NOT map to ``"supported"``
    (that would flip ~9k unknown labels and is not ordered).
    """

    @staticmethod
    def _flat(facts, in_scope):
        raw = {"facts": facts, "proceedings": [], "in_scope": in_scope}
        return derive_flat_facts_with_provenance(raw)

    def test_bound_negative_wins_over_top_level_true(self):
        flat, prov = self._flat(
            [{"fact_key": "in_scope", "person_id": "P1",
              "polarity": "negative"}], True)
        self.assertEqual(flat["in_scope"], "denied")
        self.assertNotEqual(prov["in_scope"]["rule"],
                            "top_level_in_scope_false")

    def test_no_bound_top_level_false_is_denied(self):
        flat, prov = self._flat([], False)
        self.assertEqual(flat["in_scope"], "denied")
        self.assertEqual(prov["in_scope"]["rule"],
                         "top_level_in_scope_false")
        self.assertIsNone(prov["in_scope"]["fact"])

    def test_no_bound_top_level_true_stays_unknown(self):
        flat, prov = self._flat([], True)
        self.assertEqual(flat["in_scope"], "unknown")
        self.assertNotIn("in_scope", prov)

    def test_bound_positive_wins_over_top_level_true(self):
        flat, _prov = self._flat(
            [{"fact_key": "in_scope", "person_id": "P1",
              "polarity": "positive"}], True)
        self.assertEqual(flat["in_scope"], "supported")


if __name__ == "__main__":
    unittest.main(verbosity=2)

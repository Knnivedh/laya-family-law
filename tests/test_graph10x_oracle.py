"""Graph-10x Lane 06 — unit + integration tests for the grouped v2 split
and the graph-oracle gate.

Pure python — no torch, no GPU, no network. Live-pipeline assertions are
structural (exit codes, labels, ranges), never exact counts against the
shared graph: other lanes may change routing, and this lane's tests must
not freeze their numbers. Exact-count assertions apply only to synthetic
fixtures constructed in this file. Run from the repo root::

    python3 -m unittest tests.test_graph10x_oracle -v
"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from scripts.graph10x_grouped_split import (  # noqa: E402
    canonical_block,
    families,
    family_id,
    family_key,
    normalize_text,
    select_dev,
    verify_split,
)
from scripts.graph10x_oracle import (  # noqa: E402
    load_kaanoon,
    load_legacy_16q,
    main as oracle_main,
    run_generic_gold,
    score_config,
    stage2_sections,
)


def sample(case_id, lang, blocks, text, issues=None, facts=None, cluster="core"):
    return {
        "id": case_id,
        "lang": lang,
        "text": text,
        "issues": issues or {"maintenance": "requested"},
        "facts": facts or {"money_fact": "supported", "in_scope": "supported"},
        "enums": {"claimant_sex": "F", "claimant_role": "spouse"},
        "meta": {"blocks": blocks, "cluster": cluster, "split": "train"},
    }


def run_oracle(argv):
    """Run the oracle CLI capturing stdout/stderr; return (exit, out, err)."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = oracle_main(argv)
    return code, out.getvalue(), err.getvalue()


class TestFamilyGrouping(unittest.TestCase):
    def test_canonical_block_strips_kn_prefix_and_colloq(self):
        self.assertEqual(canonical_block("kn_custody_colloq"), "custody")
        self.assertEqual(canonical_block("kn_maint_basic"), "maint_basic")
        self.assertEqual(canonical_block("custody_mother"), "custody_mother")

    def test_family_key_links_translation_siblings(self):
        a = sample("1", "en", ["maint_basic"], "I need monthly maintenance.")
        b = sample("2", "kn", ["kn_maint_basic"], "Nanage maintenance beku.")
        # Same canonical blocks + same labels -> same family key.
        self.assertEqual(family_key(a), family_key(b))
        self.assertEqual(family_id(a), family_id(b))

    def test_family_key_separates_different_labels(self):
        a = sample("1", "en", ["maint_basic"], "I need monthly maintenance.")
        b = sample("2", "en", ["maint_basic"], "I need monthly maintenance.",
                   facts={"money_fact": "denied", "in_scope": "supported"})
        self.assertNotEqual(family_key(a), family_key(b))

    def test_exact_duplicate_text_unions_families(self):
        a = sample("1", "en", ["block_a"], "Same wording here.")
        b = sample("2", "en", ["block_b"], "Same wording here.",
                   facts={"money_fact": "denied", "in_scope": "supported"})
        groups = families([a, b])
        self.assertEqual(len(groups), 1)

    def test_select_dev_keeps_whole_families(self):
        rows = []
        for fam in range(6):
            for lang, text in (("en", f"Family {fam} English wording."),
                               ("kn", f"Family {fam} Kannada wording.")):
                rows.append(sample(f"{fam}-{lang}", lang, [f"block_{fam}"],
                                   text, cluster="core" if fam % 2 else "combo"))
        groups = families(rows)
        self.assertEqual(len(groups), 6)
        train_idx, dev_idx = select_dev(groups, rows, dev_size=4, tolerance=2,
                                        seed=7102)
        dev_ids = {rows[i]["id"] for i in dev_idx}
        for fam in range(6):
            pair = {f"{fam}-en", f"{fam}-kn"}
            self.assertTrue(pair <= dev_ids or pair.isdisjoint(dev_ids),
                            f"family {fam} split across partitions")
        self.assertTrue(2 <= len(dev_idx) <= 6)

    def test_verify_split_detects_shared_family(self):
        a = sample("1", "en", ["maint_basic"], "I need monthly maintenance.")
        b = sample("2", "kn", ["kn_maint_basic"], "Nanage maintenance beku.")
        with self.assertRaisesRegex(ValueError, "LEAKED"):
            verify_split([a], [b])

    def test_verify_split_detects_shared_text(self):
        a = sample("1", "en", ["block_a"], "Identical wording here.")
        b = sample("2", "en", ["block_b"], "Identical wording here.",
                   facts={"money_fact": "denied", "in_scope": "supported"})
        with self.assertRaisesRegex(ValueError, "LEAKED"):
            verify_split([a], [b])

    def test_verify_split_passes_clean_split_and_reports_cosine(self):
        a = sample("1", "en", ["maint_basic"], "I need monthly maintenance.")
        b = sample("2", "en", ["divorce_want"], "I want a divorce now.",
                   issues={"divorce": "requested"})
        report = verify_split([a], [b])
        self.assertEqual(report["shared_family_keys"], 0)
        self.assertEqual(report["shared_normalized_texts"], 0)
        self.assertEqual(report["shared_ids"], 0)
        self.assertIn("max_tf_cosine_dev_vs_train", report)
        self.assertGreaterEqual(report["max_tf_cosine_dev_vs_train"], 0.0)
        self.assertLessEqual(report["max_tf_cosine_dev_vs_train"], 1.0)


class TestOracleScoring(unittest.TestCase):
    def test_stage2_runs_on_gold_labels(self):
        # Runner-mechanics fixture only: expected sections are the graph's
        # documented behaviour for these inputs (bnss-144 only since v4.3:
        # money_fact alone, no DV / s.12 signal, so pwdva-20 is gated out
        # per PG-2 M1). This is NOT an independent legal annotation; no
        # claim rests on it.
        got = stage2_sections({"maintenance": "requested"},
                              {"money_fact": "supported",
                               "in_scope": "supported"},
                              {"claimant_sex": "F", "claimant_role": "spouse"})
        self.assertEqual(got, {"bnss-144"})

    def test_stage2_out_of_scope_is_empty(self):
        got = stage2_sections({}, {"in_scope": "denied"},
                              {"claimant_sex": "U", "claimant_role": "other"})
        self.assertEqual(got, set())

    def test_score_config_math(self):
        gold = [{"id": "G1", "expected": {"a", "b"}},
                {"id": "G2", "expected": set()}]
        res = score_config("GG", gold, [{"a", "b"}, set()])
        self.assertEqual((res["exact"], res["n"]), (2, 2))
        self.assertEqual(res["tp_fp_fn"], [2, 0, 0])
        res = score_config("GG", gold, [{"a"}, {"c"}])
        self.assertEqual((res["exact"], res["n"]), (0, 2))
        self.assertEqual(res["tp_fp_fn"], [1, 1, 1])
        self.assertEqual(len(res["misses"]), 2)

    def test_legacy_16q_loader_maps_gold_fact(self):
        gold = load_legacy_16q()
        self.assertEqual(len(gold), 16)
        self.assertEqual(gold[0]["issues"], {})
        # K0's legacy gold_fact (True) must map to stridhan_claim supported.
        self.assertEqual(gold[0]["facts"].get("stridhan_claim"), "supported")
        self.assertEqual(gold[0]["facts"].get("in_scope"), "supported")

    def test_kaanoon_loader_parses_stringified_dicts(self):
        gold = load_kaanoon()
        self.assertEqual(len(gold), 28)
        self.assertIsInstance(gold[0]["issues"], dict)
        self.assertIsInstance(gold[0]["facts"], dict)
        self.assertIsInstance(gold[0]["expected"], set)
        self.assertTrue(all(g["expected"] or g["notes"] for g in gold))

    def test_generic_gold_refuses_missing_expected_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gold.json"
            path.write_text(json.dumps([{"id": "X", "issues": {},
                                         "facts": {}}]), encoding="utf-8")
            with self.assertRaises(SystemExit):
                run_generic_gold(path, "independent", None)

    def test_generic_gold_refuses_graph_derived_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gold.json"
            path.write_text(json.dumps([{
                "id": "X", "issues": {"maintenance": "requested"},
                "facts": {"money_fact": "supported"},
                "enums": {}, "expected_sections": ["bnss-144"]}]),
                encoding="utf-8")
            self.assertEqual(run_generic_gold(path, "graph-derived", None), 3)

    def test_generic_gold_scores_independent_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gold.json"
            path.write_text(json.dumps([
                {"id": "G1", "issues": {"maintenance": "requested"},
                 "facts": {"money_fact": "supported", "in_scope": "supported"},
                 "enums": {"claimant_sex": "F", "claimant_role": "spouse"},
                 # v4.3 (Lane F4, PG-2 M1): money_fact alone, no DV / s.12
                 # signal, so the graph keeps bnss-144 only.
                 "expected_sections": ["bnss-144"]},
                {"id": "G2", "issues": {},
                 "facts": {"in_scope": "denied"},
                 "enums": {"claimant_sex": "U", "claimant_role": "other"},
                 "expected_sections": []}]), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = run_generic_gold(path, "independent", None)
            self.assertEqual(code, 0)
            self.assertIn("GG (gold/gold)", out.getvalue())


class TestOracleCLI(unittest.TestCase):
    def test_kaanoon_gg_check_is_tautology_check_not_pass(self):
        # Kaanoon expected_sections were graph-derived at build time
        # (2026-11-27); the current v4.4 router legitimately disagrees on
        # exactly these 5 items (pwdva-18 x3, hmga-1956-s6, pwdva-20), so the
        # wiring check exits 1 with UNEXPECTED. Assert that EXACT drift set so
        # any NEW disagreement fails loudly; flip to code == 0 once legal
        # review reconciles rules vs labels (85% plan section 3) — do NOT
        # use expectedFailure: on Python 3.14 a fixed test would flip the
        # suite red as an unexpected success.
        code, out, _ = run_oracle(["--kaanoon-gg-check"])
        self.assertEqual(code, 1)
        self.assertIn("TAUTOLOGY-CHECK", out)
        self.assertIn("NOTHING about graph correctness", out)
        self.assertIn("UNEXPECTED", out)
        for miss in ("KAN-E02", "KAN-E03", "KAN-E05", "KAN-E08", "KAN-E28"):
            self.assertIn(miss, out)

    def test_legacy_16q_reports_degraded_gg_and_pp(self):
        code, out, _ = run_oracle(["--legacy-16q"])
        self.assertEqual(code, 1)  # GG-degraded < 100% by design
        self.assertIn("GG-degraded", out)
        self.assertIn("PP-evidence", out)
        self.assertIn("LOWER BOUND", out)

    def test_brutal_gg_blocked_and_pp_reported(self):
        code, out, _ = run_oracle(["--brutal"])
        self.assertEqual(code, 2)  # GG blocked by design; PP still printed
        self.assertIn("GG BLOCKED", out)
        self.assertIn("PP-evidence", out)
        self.assertIn("NOT MEASURED", out)

    def test_refused_gold_paths(self):
        code, out, _ = run_oracle([
            "--gold", "data/kaanoon_eval/heldout.jsonl",
            "--gold-provenance", "independent"])
        self.assertEqual(code, 2)
        self.assertIn("REFUSED", out)
        code, out, _ = run_oracle([
            "--gold", "data/synthetic_v7_1_grouped_v2/grouped_dev.jsonl",
            "--gold-provenance", "independent"])
        self.assertEqual(code, 2)
        self.assertIn("REFUSED", out)


if __name__ == "__main__":
    unittest.main()

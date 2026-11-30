"""v7.2 Lane 07 — unit tests for the grouped-split builder and the
independent-labels oracle runner (roadmap §3).

Pure python — no torch, no GPU, no network. Run from the repo root::

    python3 -m unittest tests.test_v72_measurement -v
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

from scripts.v72_grouped_split import (  # noqa: E402
    block_stem,
    canonical_block,
    components,
    family_keys,
    grouped_split,
    tag_siblings,
    verify_split,
)
from scripts.v72_oracle_independent import (  # noqa: E402
    main as oracle_main,
    write_template,
)


def sample(case_id, lang, blocks, text, issues=None, facts=None):
    return {
        "id": case_id,
        "lang": lang,
        "text": text,
        "issues": issues or {"maintenance": "requested"},
        "facts": facts or {"money_fact": "supported"},
        "enums": {"claimant_sex": "F", "claimant_role": "spouse"},
        "meta": {"blocks": blocks, "split": "train"},
    }


def run_oracle(argv):
    """Run the oracle CLI capturing stdout/stderr; return (exit, out, err)."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = oracle_main(argv)
    return code, out.getvalue(), err.getvalue()


class TestGroupedSplit(unittest.TestCase):
    def test_translation_siblings_stay_together(self):
        # Same blocks + same labels in en and kn: one family, one side.
        rows = [
            sample("1", "en", ["maint_basic"], "I need monthly maintenance."),
            sample("2", "kn", ["maint_basic"], "Nanage monthly maintenance beku."),
            sample("3", "en", ["divorce_want"], "I want a divorce.",
                   issues={"maintenance": "requested",
                           "divorce": "incidental"}),
            sample("4", "kn", ["divorce_want"], "Nanage divorce beku.",
                   issues={"maintenance": "requested",
                           "divorce": "incidental"}),
            sample("5", "en", ["custody_mother"], "I want custody of my child.",
                   issues={"maintenance": "requested",
                           "custody": "incidental"}),
            sample("6", "kn", ["custody_mother"], "Maguvina custody nange beku.",
                   issues={"maintenance": "requested",
                           "custody": "incidental"}),
        ]
        train, dev = grouped_split(
            rows, ["maintenance"],
            dev_size=2, tolerance=0)
        dev_ids = {r["id"] for r in dev}
        # Each sibling pair must be wholly in one partition.
        for pair in ({"1", "2"}, {"3", "4"}, {"5", "6"}):
            self.assertTrue(pair <= dev_ids or pair.isdisjoint(dev_ids),
                            f"sibling pair {pair} split across partitions")
        self.assertEqual(len(dev), 2)
        self.assertEqual(verify_split(train, dev)["shared_family_keys"], 0)

    def test_paraphrase_siblings_share_family_key(self):
        # Different wording, same blocks + same labels -> same family key.
        a = sample("1", "en", ["maint_basic"], "I need monthly maintenance.")
        b = sample("2", "en", ["maint_basic"], "Please give me maintenance money each month.")
        self.assertTrue(set(family_keys(a)) & set(family_keys(b)))
        comps = components([a, b, sample("3", "en", ["divorce_want"], "Divorce please.")])
        sizes = sorted(len(c) for c in comps)
        self.assertEqual(sizes, [1, 2])

    def test_explicit_scenario_family_is_a_hard_key(self):
        rows = [
            sample("1", "en", ["block_x"], "First wording."),
            sample("2", "en", ["block_y"], "Second wording."),
            sample("3", "en", ["block_z"], "Third wording."),
            sample("4", "en", ["block_w"], "Fourth wording."),
        ]
        rows[0]["meta"]["scenario_family"] = "fam-1"
        rows[1]["meta"]["scenario_family"] = "fam-1"
        train, dev = grouped_split(rows, ["maintenance"], dev_size=1, tolerance=0)
        dev_ids = {r["id"] for r in dev}
        self.assertTrue({"1", "2"} <= dev_ids or {"1", "2"}.isdisjoint(dev_ids))

    def test_kn_prefix_canonicalises_to_the_same_stem(self):
        self.assertEqual(canonical_block("kn_custody_colloq"), "custody")
        self.assertEqual(canonical_block("custody_mother"), "custody_mother")
        self.assertEqual(block_stem("custody_mother"), "custody")
        a = sample("1", "kn", ["kn_custody_colloq"], "Custody beku.")
        b = sample("2", "kn", ["kn_custody_colloq"], "Custody kodi.")
        self.assertTrue(set(family_keys(a)) & set(family_keys(b)))

    def test_first_token_stem_is_not_a_grouping_key(self):
        # custody_mother and custody_father share the stem "custody" but
        # must NOT be linked by it (measured: stem grouping collapses the
        # corpus). Different blocks + different labels -> separate groups.
        rows = [
            sample("1", "en", ["custody_mother"], "Mother wants custody.",
                   facts={"custody_claim": "supported"}),
            sample("2", "en", ["custody_father"], "Father wants custody.",
                   facts={"custody_claim": "supported",
                          "minor_child": "supported"}),
        ]
        comps = components(rows)
        self.assertEqual(len(comps), 2)

    def test_sibling_tags_mark_translation_groups(self):
        rows = [
            sample("1", "en", ["maint_basic"], "I need monthly maintenance."),
            sample("2", "kn", ["maint_basic"], "Nanage maintenance beku."),
            sample("3", "en", ["divorce_want"], "I want a divorce."),
        ]
        tags = tag_siblings(rows)
        self.assertEqual(tags["1"]["v72_sibling_group"],
                         tags["2"]["v72_sibling_group"])
        self.assertNotEqual(tags["1"]["v72_sibling_group"],
                            tags["3"]["v72_sibling_group"])
        self.assertIn("translation", tags["1"]["v72_sibling_kinds"])
        self.assertEqual(tags["1"]["v72_sibling_langs"], ["en", "kn"])
        self.assertEqual(tags["3"]["v72_sibling_kinds"], ["single"])

    def test_verification_detects_leaks(self):
        train = [sample("1", "en", ["a"], "Equivalent input")]
        dev = [sample("2", "kn", ["b"], "equivalent input ")]
        with self.assertRaisesRegex(ValueError, "overlap"):
            verify_split(train, dev)
        dev_block = [sample("2", "kn", ["a"], "Something else entirely.")]
        with self.assertRaisesRegex(ValueError, "overlap"):
            verify_split(train, dev_block)

    def test_infeasible_layout_fails_instead_of_leaking(self):
        rows = [
            sample("1", "en", ["a"], "Example one"),
            sample("2", "kn", ["a"], "Example two"),
        ]
        with self.assertRaisesRegex(ValueError, "grouped split"):
            grouped_split(rows, ["maintenance"], dev_size=1, tolerance=0)


class TestOracleRunner(unittest.TestCase):
    def _gold_file(self, tmp, partition="development", provenance="independent",
                   records=None):
        if records is None:
            records = [
                {
                    "id": "G1",
                    "issues": {"maintenance": "requested"},
                    "facts": {"money_fact": "supported", "in_scope": "supported"},
                    "enums": {"claimant_sex": "F", "claimant_role": "spouse"},
                    # Runner-mechanics fixture only: expected sections are
                    # the graph's documented behaviour for these inputs
                    # (bnss-144 only since v4.3: money_fact alone, no DV /
                    # s.12 signal, so pwdva-20 is gated out per PG-2 M1),
                    # probed 2026-11-28, re-probed 2026-11-29. This is NOT
                    # an independent legal annotation and no claim rests on it.
                    "expected_sections": ["bnss-144"],
                    "slice": {"statute": "BNSS", "remedy": "maintenance",
                              "claimant": "wife",
                              "procedural_posture": "fresh application",
                              "date_boundary": "on-or-after 2024-07-01",
                              "jurisdiction": "unknown", "language": "en",
                              "negation_uncertainty": "affirmative"},
                    "sibling_group": "G-GROUP-1",
                    "annotator": "test-fixture",
                    "annotated_on": "2026-11-28",
                    "statute_sources": ["BNSS s.144", "PWDVA s.20"],
                },
                {
                    "id": "G2",
                    "issues": {},
                    "facts": {"in_scope": "denied"},
                    "enums": {"claimant_sex": "U", "claimant_role": "other"},
                    "expected_sections": [],
                    "slice": {"statute": "none", "remedy": "none",
                              "claimant": "other",
                              "procedural_posture": "no proceeding",
                              "date_boundary": "undated",
                              "jurisdiction": "unknown", "language": "en",
                              "negation_uncertainty": "affirmative"},
                    "sibling_group": "G-GROUP-2",
                    "annotator": "test-fixture",
                    "annotated_on": "2026-11-28",
                    "statute_sources": ["out of scope — no governing section"],
                },
            ]
        path = Path(tmp) / "gold.json"
        path.write_text(json.dumps({
            "metadata": {"partition": partition, "provenance": provenance},
            "questions": records,
        }), encoding="utf-8")
        return path

    def test_no_gold_file_fails_loudly(self):
        code, out, err = run_oracle(["--gold", "/tmp/does-not-exist-v72.json",
                                     "--gold-provenance", "independent"])
        self.assertEqual(code, 2)
        self.assertIn("NO INDEPENDENT LABELS", err)

    def test_no_gold_argument_fails_loudly(self):
        code, out, err = run_oracle(["--gold-provenance", "independent"])
        self.assertEqual(code, 2)
        self.assertIn("NO INDEPENDENT LABELS", err)

    def test_write_template_produces_empty_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "template.json"
            code, out, err = run_oracle(["--write-template", str(path)])
            self.assertEqual(code, 0)
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["metadata"]["partition"], "development")
            self.assertTrue(payload["questions"])
            for rec in payload["questions"]:
                self.assertEqual(rec["expected_sections"], [])
                self.assertIn("TO BE", rec["text"])
            # The template is not itself a gold file: its records lack a
            # real annotator, so loading it as gold must fail validation.
            code2, _, err2 = run_oracle(
                ["--gold", str(path), "--gold-provenance", "independent"])
            self.assertEqual(code2, 2)

    def test_graph_derived_provenance_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._gold_file(tmp)
            code, out, err = run_oracle(
                ["--gold", str(path), "--gold-provenance", "graph-derived"])
            self.assertEqual(code, 3)
            self.assertIn("TAUTOLOGY", out)

    def test_kaanoon_is_refused_as_gold(self):
        kaanoon = REPO_ROOT / "data" / "kaanoon_eval" / "heldout.jsonl"
        code, out, err = run_oracle(
            ["--gold", str(kaanoon), "--gold-provenance", "independent"])
        self.assertEqual(code, 2)
        self.assertIn("REFUSED AS GOLD", err)
        self.assertIn("Kaanoon", err)

    def test_four_config_run_on_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._gold_file(tmp)
            preds = {
                "G1": {"issues": {"maintenance": "requested"},
                       "facts": {"money_fact": "supported",
                                 "in_scope": "supported"},
                       "enums": {"claimant_sex": "F",
                                 "claimant_role": "spouse"}},
                "G2": {"issues": {},
                       "facts": {"in_scope": "denied"},
                       "enums": {"claimant_sex": "U", "claimant_role": "other"}},
            }
            pred_path = Path(tmp) / "preds.json"
            pred_path.write_text(json.dumps(preds), encoding="utf-8")
            json_out = Path(tmp) / "out.json"
            code, out, err = run_oracle(
                ["--gold", str(path), "--gold-provenance", "independent",
                 "--pred-file", str(pred_path), "--json-out", str(json_out)])
            self.assertEqual(code, 0)
            results = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(set(results), {"GG", "GP", "PG", "PP"})
            self.assertEqual(results["GG"]["exact"], 2)
            self.assertEqual(results["GG"]["n"], 2)
            self.assertIn("per_slice", results["GG"])
            self.assertIn("BNSS", results["GG"]["per_slice"]["statute"])

    def test_oracle_reports_a_ceiling_when_gold_disagrees(self):
        with tempfile.TemporaryDirectory() as tmp:
            records = [{
                "id": "G9",
                "issues": {"divorce": "requested"},
                "facts": {"divorce_asked": "supported",
                          "in_scope": "supported"},
                "enums": {"claimant_sex": "F", "claimant_role": "spouse"},
                # Deliberately wrong vs the graph (graph emits hma-13):
                # the runner must report the ceiling, not hide it.
                "expected_sections": ["hma-99-nonexistent"],
                "slice": {"statute": "HMA", "remedy": "divorce",
                          "claimant": "wife",
                          "procedural_posture": "fresh application",
                          "date_boundary": "undated",
                          "jurisdiction": "unknown", "language": "en",
                          "negation_uncertainty": "affirmative"},
                "sibling_group": "G-GROUP-9",
                "annotator": "test-fixture",
                "annotated_on": "2026-11-28",
                "statute_sources": ["HMA s.13 (test fixture)"],
            }]
            path = self._gold_file(tmp, records=records)
            code, out, err = run_oracle(
                ["--gold", str(path), "--gold-provenance", "independent"])
            self.assertEqual(code, 1)
            self.assertIn("ORACLE CEILING MEASURED", out)

    def test_threshold_fit_refused_on_test_partition(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._gold_file(tmp, partition="test")
            out_path = Path(tmp) / "thresholds.json"
            code, out, err = run_oracle(
                ["--gold", str(path), "--gold-provenance", "independent",
                 "--fit-thresholds-out", str(out_path)])
            self.assertEqual(code, 2)
            self.assertFalse(out_path.exists())
            self.assertIn("development partition only", err)

    def test_threshold_skeleton_on_dev_partition_is_marked_unfilled(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._gold_file(tmp, partition="development")
            out_path = Path(tmp) / "thresholds.json"
            code, out, err = run_oracle(
                ["--gold", str(path), "--gold-provenance", "independent",
                 "--fit-thresholds-out", str(out_path)])
            self.assertEqual(code, 0)
            skeleton = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertIn("UNFILLED", skeleton["status"])
            self.assertEqual(skeleton["thresholds"], {})


if __name__ == "__main__":
    unittest.main()

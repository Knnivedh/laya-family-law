from __future__ import annotations

import json
import subprocess
import sys
import unittest

from scripts.build_graph_v46 import ROOT, V45_PATH, V46_PATH, validate_graph
from src.laya_legal_authority import lookup_authority
from src.laya_prose_kn import KNOWN_SECTIONS_KN
from src.laya_prose_v2 import KNOWN_SECTIONS
from src.laya_statute_rag import CARD_BY_ID
from src.laya_v7_graph import GRAPH_V44_PATH
from src.laya_v73_statutes import EXPANDED_SECTION_METADATA, evaluate_v73_expanded


class TestGraphV46(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = json.loads(V45_PATH.read_bytes())
        cls.graph = json.loads(V46_PATH.read_bytes())
        cls.sections = {section["id"]: section for section in cls.graph["sections"]}

    def test_builder_matches_committed_lf_bytes(self):
        raw = V46_PATH.read_bytes()
        checked = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_graph_v46.py"), "--check-only"],
            cwd=V46_PATH.parent, capture_output=True, text=True,
        )
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertNotIn(b"\r\n", raw)
        self.assertEqual(V46_PATH.read_bytes(), raw)

    def test_additive_structure_and_reference_edges(self):
        self.assertEqual(self.graph["version"], "v4.6")
        self.assertEqual(validate_graph(self.graph), [])
        base_ids = {section["id"] for section in self.base["sections"]}
        self.assertEqual(self.sections.keys(), base_ids | EXPANDED_SECTION_METADATA.keys())
        self.assertEqual(self.graph["stage2_rule_registry"], self.base["stage2_rule_registry"])
        for field in ("nodes", "edges"):
            inherited = self.base[field]
            self.assertEqual(self.graph[field][:len(inherited)], inherited)
        added_edges = self.graph["edges"][len(self.base["edges"]):]
        self.assertTrue(added_edges)
        self.assertTrue(all(edge.get("kind") == "reference" for edge in added_edges))
        for inherited in self.base["sections"]:
            section = self.sections[inherited["id"]]
            if "authority_refs" not in inherited:
                section = {key: value for key, value in section.items() if key != "authority_refs"}
            self.assertEqual(section, inherited)
        reference_nodes = [
            node for node in self.graph["nodes"] if node.get("v46_status") is not None
        ]
        self.assertEqual(
            {sid for node in reference_nodes for sid in node["section_ids"]},
            set(EXPANDED_SECTION_METADATA),
        )

    def test_source_bindings_preserve_legacy_handoff_and_resolve_official_acts(self):
        local_records = self.graph["authority_catalog"]["family_authorities"]
        for sid, act, number in (
            ("dpa-3", "dpa", "3"), ("dpa-4", "dpa", "4"),
            ("cpc-9", "cpc", "9"), ("cpc-13", "cpc", "13"),
            ("crpc-125", "crpc", "125"), ("ipc-406", "ipc", "406"),
        ):
            with self.subTest(sid=sid):
                record = local_records[sid]
                self.assertEqual((record["act"], record["number"]), (act, number))
                self.assertTrue(record["source_url"].startswith("https://www.indiacode.nic.in/"))
                self.assertNotEqual(record["source_url"], "https://www.indiacode.nic.in/")
                self.assertIn({"id": sid, "relation": "primary"}, self.sections[sid]["authority_refs"])
                if act in {"dpa", "cpc"}:
                    self.assertEqual(record["source_url"], lookup_authority(sid)["source_url"])
        self.assertIn("v45_change", self.sections["ipc-406"])

    def test_retrieval_and_prose_inventories_cover_the_expansion(self):
        self.assertLessEqual(CARD_BY_ID.keys(), self.sections.keys())
        expanded = set(EXPANDED_SECTION_METADATA)
        self.assertLessEqual(expanded, KNOWN_SECTIONS)
        self.assertLessEqual(expanded, KNOWN_SECTIONS_KN)

    def test_builder_rejects_dangling_references(self):
        graph = json.loads(V46_PATH.read_bytes())
        graph["edges"].append({"from": "root:issue-classification", "to": "bad:node"})
        graph["nodes"][-1]["section_ids"] = ["bad-section"]
        graph["sections"][-1]["authority_refs"] = [{"id": "bad-authority", "relation": "primary"}]
        errors = "\n".join(validate_graph(graph))
        for missing in ("bad:node", "bad-section", "bad-authority"):
            with self.subTest(missing=missing):
                self.assertIn(missing, errors)

    def test_builder_rejects_misbinding_to_a_different_real_section(self):
        graph = json.loads(V46_PATH.read_bytes())
        dpa3 = next(section for section in graph["sections"] if section["id"] == "dpa-3")
        dpa3["authority_refs"] = [{"id": "dpa-4", "relation": "primary"}]
        self.assertIn("Section dpa-3 primary authority dpa-4 has locator 4.", validate_graph(graph))

    def test_catalogue_and_v73_runtime_have_separate_meanings(self):
        by_section = {
            node["section_ids"][0]: node["v46_status"]
            for node in self.graph["nodes"] if "v46_status" in node
        }
        self.assertEqual(by_section["hma-5"], "v73_candidate")
        self.assertEqual(by_section["hma-18"], "catalogue_only")
        self.assertEqual(by_section["pwdva-2"], "catalogue_only")
        runtime = self.graph["v46_runtime"]
        self.assertEqual(runtime["expanded_mode"], "llm_hybrid")
        self.assertEqual(ROOT / runtime["base_registry"], GRAPH_V44_PATH)
        self.assertEqual(
            {sid for sid, status in by_section.items() if status == "v73_candidate"},
            runtime["explicit_candidates"].keys() & EXPANDED_SECTION_METADATA.keys(),
        )

        inputs = {"issues": {}, "facts": {}, "stage2_out": {"kept_statutory_ids": []}}
        blank = evaluate_v73_expanded(**inputs, confirmed_hma=True)
        self.assertNotIn("hma-5", blank["extra_sections"])
        inputs["llm_meta"] = {"statutory_signals": {"marriage_validity_or_s5_conditions": True}}
        held = evaluate_v73_expanded(**inputs)
        self.assertIn("hma-5", held["pending_hma_sections"])
        self.assertNotIn("hma-5", held["extra_sections"])
        confirmed = evaluate_v73_expanded(**inputs, confirmed_hma=True)
        self.assertIn("hma-5", confirmed["extra_sections"])

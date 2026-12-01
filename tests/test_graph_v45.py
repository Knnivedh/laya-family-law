"""Graph v4.5 system test: Stage-2 coverage expansion (all key legal sets).

Proves, from the built file + builder:
  1. v4.5 exists, loads, and the builder reproduces it byte-for-byte.
  2. Counts grew exactly by the 7 new sections/nodes/edges; 0 dangling edges.
  3. Every new section is present, complete (template fields), and flagged
     verification_status="unreviewed_pending_lawyer_review" + handoff-only.
  4. Coverage: all 10+ key legal sets are represented in the section list.
  5. Prose: every statutory v4.5 section has a template; the 7 new ids are
     handoff-only templates (never a disposition).
  6. The live runtime registry is STILL v4.4 (wiring v4.5 is post-review).

Run from the repo root:  python3 -m unittest tests.test_graph_v45 -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

V45_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.5.json"
V44_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.4.json"

V45_NEW = ["hma-13a", "hma-19", "sma-31", "bnss-531", "bns-358", "crpc-125", "ipc-406"]

# The 10+ key legal sets (act) that must all be represented in the graph,
# as (act name, section-id prefix).
KEY_ACTS = [
    ("Hindu Marriage Act 1955", "hma"),
    ("Special Marriage Act 1954", "sma"),
    ("PWDVA 2005", "pwdva"),
    ("BNSS 2023", "bnss"),
    ("BNS 2023", "bns"),
    ("Guardians and Wards Act 1890", "gwa"),
    ("Hindu Minority and Guardianship Act 1956", "hmga"),
    ("Hindu Adoptions and Maintenance Act 1956", "hama"),
    ("Maintenance & Welfare of Parents and Senior Citizens Act 2007", "mwpsc"),
    ("Muslim Women (Protection of Rights on Divorce) Act 1986", "mwprda-1986"),
    ("Muslim Women (Protection of Rights on Marriage) Act 2019", "mwpma-2019"),
    ("Indian Divorce Act 1869", "divorce-act-1869"),
    ("Parsi Marriage and Divorce Act 1936", "pmda-1936"),
    ("Foreign Marriage Act 1969", "fma-1969"),
    ("Prohibition of Child Marriage Act 2006", "pcma-2006"),
    ("Juvenile Justice Act 2015", "jj-adoption"),
    ("Registration of Births and Deaths Act 1969 (s.13/s.15)", "rbd-1969"),
    ("Registration of Births and Deaths Act 1969 (bank id)", "births-deaths-act"),
]

SECTION_TEMPLATE_FIELDS = [
    "id", "act", "section", "title", "lane", "when_used", "triggers",
    "keywords", "prerequisites", "exclusions", "court", "escalate_rule",
    "relief", "laya_question", "related_sections", "meaning",
    "verification_status",
]


class TestGraphV45(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g45 = json.loads(V45_PATH.read_text(encoding="utf-8"))
        cls.g44 = json.loads(V44_PATH.read_text(encoding="utf-8"))

    def test_builder_reproduces_on_disk_json_byte_for_byte(self):
        before = V45_PATH.read_bytes()
        res = subprocess.run(
            [sys.executable, "scripts/build_graph_v45.py"],
            cwd=str(REPO_ROOT), capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(before, V45_PATH.read_bytes(),
                         "v4.5 builder must reproduce the on-disk JSON byte-for-byte")

    def test_counts_grew_exactly_by_the_7_new_items(self):
        c44, c45 = self.g44["counts"], self.g45["counts"]
        self.assertEqual(c45["sections"], c44["sections"] + 7)
        self.assertEqual(c45["nodes"], c44["nodes"] + 7)
        self.assertEqual(c45["edges"], c44["edges"] + 7)
        self.assertEqual(self.g45["version"], "v4.5")

    def test_zero_dangling_edges(self):
        node_ids = {n["node_id"] for n in self.g45["nodes"]}
        dangling = [e for e in self.g45["edges"]
                    if e["from"] not in node_ids or e["to"] not in node_ids]
        self.assertEqual(dangling, [])

    def test_all_new_sections_present_complete_and_flagged_unreviewed(self):
        by_id = {s["id"]: s for s in self.g45["sections"]}
        for sid in V45_NEW:
            with self.subTest(section=sid):
                self.assertIn(sid, by_id)
                s = by_id[sid]
                for f in SECTION_TEMPLATE_FIELDS:
                    self.assertIn(f, s, f"{sid} missing field {f}")
                self.assertEqual(s["verification_status"],
                                 "unreviewed_pending_lawyer_review")
                self.assertIn("handoff", s["precedent"])
                self.assertTrue(s["laya_question"]["options"])
        # and the new nodes/edges exist and are handoff-only
        node_ids = {n["node_id"] for n in self.g45["nodes"]}
        for sid in V45_NEW:
            self.assertTrue(any(n.get("section_ids") == [sid] for n in self.g45["nodes"]),
                            f"no leaf node for {sid}")
        handoff_edges = [e for e in self.g45["edges"] if e.get("handoff_only")]
        self.assertEqual(len(handoff_edges), 7)
        for e in handoff_edges:
            self.assertIn(e["from"], node_ids)
            self.assertIn(e["to"], node_ids)

    def test_all_key_legal_sets_represented(self):
        ids = [s["id"] for s in self.g45["sections"]]
        missing = [act for act, prefix in KEY_ACTS
                   if not any(i == prefix or i.startswith(prefix + "-") for i in ids)]
        self.assertEqual(missing, [], f"legal sets missing from graph: {missing}")

    def test_prose_covers_every_statutory_v45_section_and_new_ids_are_handoff(self):
        from laya_prose_v2 import KNOWN_SECTIONS, V72_SECTION_TEMPLATES, V45_HANDOFF_SECTIONS
        statutory = {s["id"] for s in self.g45["sections"]
                     if not s["id"].startswith(("proc-", "doc-"))}
        self.assertEqual(statutory - KNOWN_SECTIONS, set(),
                         f"v4.5 statutory sections without a prose template: "
                         f"{sorted(statutory - KNOWN_SECTIONS)}")
        self.assertEqual(set(V45_HANDOFF_SECTIONS), set(V45_NEW))
        for sid in V45_NEW:
            self.assertIn(sid, V72_SECTION_TEMPLATES)
            self.assertIn("handoff only", V72_SECTION_TEMPLATES[sid])

    def test_runtime_registry_still_v44(self):
        from src.laya_v7_graph import GRAPH_V44_PATH, GRAPH_V43_PATH
        import src.laya_v7_graph as G
        self.assertTrue(str(G.GRAPH_V44_PATH).endswith("v4.4.json"))
        # v4.5 is loadable but NOT wired as the default registry
        self.assertFalse(hasattr(G, "GRAPH_V45_PATH") and
                         str(getattr(G, "GRAPH_V45_PATH")) == str(V45_PATH))


if __name__ == "__main__":
    unittest.main(verbosity=2)
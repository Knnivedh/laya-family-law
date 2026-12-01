"""Parity tests between live Stage 2 rules/traces, v4.4 graph edges, and the visual explainer."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from scripts.export_visual_traces import build_visual_traces
from src.laya_legal_authority import LIVE_GRAPH_PATH, lookup_authority
from src.laya_v7_rules_registry import RULES_BY_ID, STAGE2_RULES, validate_registry_metadata

REPO_ROOT = Path(__file__).resolve().parents[1]
VISUAL_BUILDER = os.environ.get("LAYA_VISUAL_BUILDER")


class GraphVisualParityTests(unittest.TestCase):
    def test_v44_edges_and_authorities_match_live_rule_registry(self):
        self.assertEqual(validate_registry_metadata(), [])
        graph = json.loads(LIVE_GRAPH_PATH.read_bytes())
        edge_rule_ids = [e["rule_id"] for e in graph["edges"] if "rule_id" in e]
        self.assertTrue(edge_rule_ids)
        for rid in edge_rule_ids:
            self.assertIn(rid, RULES_BY_ID)
        for rule in STAGE2_RULES:
            for ref in rule.source_refs:
                self.assertIsNotNone(lookup_authority(ref), f"Missing authority {ref} for {rule.rule_id}")
        published_ids = [r["rule_id"] for r in graph.get("stage2_rule_registry", [])]
        self.assertEqual(published_ids, [r.rule_id for r in STAGE2_RULES])

    def test_live_visual_trace_offsets_and_delivery(self):
        traces = build_visual_traces()
        routes = traces["routes"]
        self.assertIn("Protection order", routes)
        prot = routes["Protection order"]
        self.assertEqual(prot["source_kind"], "live_runtime_trace")
        self.assertEqual(prot["kept_statutory_ids"], ["pwdva-18"])
        self.assertEqual([r["rule_id"] for r in prot["rule_trace"]], ["pwdva_18_protection_order"])
        for route in routes.values():
            q = route["question"]
            self.assertEqual(q, " ".join(route["lines"]))
            for span in route["evidence_spans"]:
                self.assertEqual(q[span["start"]:span["end"]], span["text"])
            for entry in route["rule_trace"]:
                self.assertIn(entry["rule_id"], RULES_BY_ID)

        sma = routes["Mutual-consent divorce under SMA"]
        sma_rule = next(r for r in sma["rule_trace"] if r["section_id"] == "sma-28")
        self.assertEqual(sma_rule["status"], "conditional")
        self.assertTrue(sma_rule["missing_facts"])
        self.assertEqual(sma["chat_delivery"], {"status": "needs_review", "section_ids": []})

    def test_builder_uses_offsets_from_default_trace_snapshot(self):
        if VISUAL_BUILDER is None or shutil.which("node") is None:
            self.skipTest("Set LAYA_VISUAL_BUILDER to the Node visualizer builder to check HTML parity")
        builder = Path(VISUAL_BUILDER).resolve(strict=True)
        traces = build_visual_traces()

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            graph_path = tmp_dir / "graph" / LIVE_GRAPH_PATH.name
            graph_path.parent.mkdir()
            for name in (LIVE_GRAPH_PATH.name, "legal-authority-catalog-v1.json"):
                shutil.copyfile(LIVE_GRAPH_PATH.parent / name, graph_path.parent / name)
            trace_file = tmp_dir / "results" / "v44_visual_live_traces.json"
            trace_file.parent.mkdir()
            html_file = tmp_dir / "explainer.html"
            trace_file.write_text(json.dumps(traces, ensure_ascii=False, indent=2), encoding="utf-8")
            proc = subprocess.run(
                ["node", str(builder), str(graph_path), str(html_file)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            html = html_file.read_text(encoding="utf-8")
            self.assertLess(len(html.encode("utf-8")), 1_000_000)
            match = re.search(r'\{"version".+?\}(?=</script>)', html)
            self.assertIsNotNone(match, "Embedded graph data is missing")
            data = json.loads(match.group())
            for sample in data["routes"]:
                snapshot = traces["routes"][sample["label"]]
                self.assertEqual(sample["lines"], snapshot["lines"])
                self.assertEqual(sample["liveTrace"]["chat_delivery"], snapshot["chat_delivery"])
                for fact in sample["facts"]:
                    self.assertIn({k: v for k, v in fact.items() if k not in {"node", "label"}},
                                  snapshot["evidence_spans"])
            protection = next(r for r in data["routes"] if r["label"] == "Protection order")
            self.assertEqual([f["text"] for f in protection["facts"]],
                             ["sending me threatening messages", "need an order to stop"])


if __name__ == "__main__":
    unittest.main()

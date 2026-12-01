"""Verification for the source index and its live graph and HTTP links."""

from __future__ import annotations

from hashlib import sha256
import json
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from src.laya_chat_api import make_server
from src.laya_legal_authority import CATALOG_PATH, LIVE_GRAPH_PATH, lookup_authority, route_authorities
from src.laya_v7_graph import evaluate_stage2_v7


class AuthorityCatalogTests(unittest.TestCase):
    def test_v44_map_marks_maintenance_references_and_custody_candidates(self):
        graph = json.loads(LIVE_GRAPH_PATH.read_bytes())
        ancestor = LIVE_GRAPH_PATH.with_name(LIVE_GRAPH_PATH.name.replace('v4.4', 'v4.3'))
        v43 = json.loads(ancestor.read_bytes())
        topology = lambda document: [(edge['from'], edge['to'], edge['lane']) for edge in document['edges']]
        self.assertEqual(topology(graph), topology(v43))
        nodes = {node['node_id']: node for node in graph['nodes']}
        bundle = 'maintenance:maintenance-section-set'
        reference_edges = [edge for edge in graph['edges'] if bundle in (edge['from'], edge['to'])]
        self.assertEqual(len(reference_edges), 7)
        self.assertTrue(all(edge['kind'] == 'reference' for edge in reference_edges))
        self.assertEqual(nodes[bundle]['section_selection'], 'reference_only')
        for node in ('custody:custody_section_set', 'custody:custody_leaf',
                     'stage2:custody-no-proceeding-subset'):
            self.assertEqual(nodes[node]['section_selection'], 'case_specific')
        protection = next(edge for edge in graph['edges']
                          if (edge['from'], edge['to']) ==
                          ('residence:protection_vs_residence', 'residence:leaf_PWDVA_18'))
        self.assertEqual(protection['reason_codes'], ['protection_order_independent_pwdva18'])

    def test_v44_custody_map_reasons_match_runtime(self):
        graph = json.loads(LIVE_GRAPH_PATH.read_bytes())
        edges = {(edge['from'], edge['to']): edge for edge in graph['edges']}
        for pending, section, target in (
            (True, 'hma-26', 'custody:custody_leaf'),
            (False, 'gwa-1890', 'stage2:custody-no-proceeding-subset'),
        ):
            with self.subTest(pending=pending):
                decision = evaluate_stage2_v7(
                    {'custody'}, {'custody_claim': True, 'proceeding_pending_hma': pending},
                    custody_vocab='statutory_primary',
                )
                self.assertIn(section, decision['kept_ids'])
                origin = 'custody:custody_section_set' if pending else 'custody:custody_sub_issue_choice'
                published = edges[origin, target]['reason_codes']
                self.assertTrue(set(published).intersection(decision['dispositions'][section]['reason_codes']))

    def test_numbered_entries_and_snapshot_binding(self):
        graph = json.loads(LIVE_GRAPH_PATH.read_bytes())
        raw = CATALOG_PATH.read_bytes()
        catalog = json.loads(raw)
        self.assertEqual(graph["authority_catalog"]["sha256"], sha256(raw).hexdigest())
        self.assertEqual(graph["authority_catalog"]["counts"],
                         {"bns": 358, "bnss": 531, "constitution": 506})
        for code, count in (("bns", 358), ("bnss", 531)):
            self.assertEqual({entry["number"] for entry in catalog["records"].values()
                              if entry["act"] == code}, {str(i) for i in range(1, count + 1)})
        for article in ("14", "21", "243o", "243zo", "371b", "371i", "395"):
            self.assertRegex(lookup_authority(f"constitution-{article}")["source_url"], r"#page=\d+$")

    def test_section_labels_and_cross_references_resolve(self):
        graph = json.loads(LIVE_GRAPH_PATH.read_bytes())
        indexed = {row["id"]: row for row in graph["sections"]}
        for section, expected in (("sma-28", "28"), ("bnss-147", "147"),
                                  ("hmga-1956-s13", "13"), ("bnss-144-3", "144(3)"),
                                  ("rbd-1969-s15", "15")):
            self.assertEqual(indexed[section]["section"], expected)
        self.assertEqual(graph["counts"], {"sections": 83, "nodes": 121, "edges": 157})
        for section in indexed.values():
            self.assertEqual(len(route_authorities(section["id"])), len(section.get("authority_refs", [])))
        self.assertEqual(lookup_authority("bnss-144-3")["pinpoint"], "144(3)")
        self.assertIn("106(2)", lookup_authority("bns-106")["status_note"])

    def test_http_lookup_and_routed_citations(self):
        with make_server(0, extractor_mode="evidence") as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                with urlopen(base + "/v1/authority/bns-85", timeout=5) as response:
                    record = json.load(response)
                self.assertEqual((record["id"], record["kind"]), ("bns-85", "section"))
                self.assertTrue(record["source_url"].endswith("#85"))
                with self.assertRaises(HTTPError) as error:
                    urlopen(base + "/v1/authority/bns-999", timeout=5)
                with error.exception as response:
                    self.assertEqual(response.code, 404)
                query = {"messages": [{"text": "My husband stopped paying and I need monthly maintenance."}]}
                request = Request(base + "/v1/assess", json.dumps(query).encode("utf-8"),
                                  {"Content-Type": "application/json"})
                with urlopen(request, timeout=5) as response:
                    decision = json.load(response)
                self.assertEqual([p["id"] for p in decision["provisions"]], ["bnss-144"])
                authorities = {a["id"]: a["relation"] for a in decision["provisions"][0]["authority_refs"]}
                self.assertEqual(authorities, {"bnss-144": "primary", "bnss-145": "procedure",
                                               "bnss-531": "transitional_savings"})
            finally:
                server.shutdown()
                thread.join()

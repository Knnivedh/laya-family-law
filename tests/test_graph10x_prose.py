"""Graph-10x Lane 04 (PROSE) tests: v4.2 new-section templates.

Proves, for each of the 47 section ids that are new in Graph v4.2
(vs v4.1):
  1. the id is enumerated exactly by the v4.2-minus-v4.1 JSON diff;
  2. it is in EN KNOWN_SECTIONS and in KN KNOWN_SECTIONS_KN;
  3. it renders (EN + KN) with status ok, no question mark, no Fp hits
     and no quality flags under the frozen Forbidden Items 1-9 checkers;
  4. the Kannada render is a non-empty Kannada string;
  5. the rendered prose cites its own section (EN "Section N" / KN
     "ಸೆಕ್ಷನ್ N") and, for the fact-gated divorce ids, stays silent when
     the gate facts are absent (failsafe path, never a false claim).

Pure Python, CPU-only, no test-bank / sealed access of any kind.
Run:  python -m unittest tests.test_graph10x_prose -v
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from laya_prose_kn import (  # noqa: E402
    KNOWN_SECTIONS_KN,
    SECTION_RENDERERS_KN,
    prose_forbidden_check_kn,
    readability_check_kn,
    render_prose_kn,
)
from laya_prose_v2 import (  # noqa: E402
    KNOWN_SECTIONS,
    V72_SECTION_TEMPLATES,
    prose_forbidden_check,
    render_prose,
)

# The 47 ids new in Graph v4.2 vs v4.1, enumerated from the JSON diff
# (see test_diff_enumerates_exactly_47). Sorted for stable output.
NEW_47 = sorted([
    "bnss-147",
    "divorce-act-1869-s10", "divorce-act-1869-s22",
    "dmma-1939-s2", "fma-1969-s18",
    "gwa-7", "gwa-9", "gwa-12", "gwa-17",
    "hama-18", "hama-19", "hama-20", "hama-21", "hama-22",
    "hma-10", "hma-11", "hma-12", "hmga-1956-s13",
    "jj-adoption-s61",
    "mwpma-2019-s3", "mwprda-1986-s3", "mwprda-1986-s4",
    "mwpsc-4", "mwpsc-5", "mwpsc-9", "mwpsc-12",
    "pcma-2006-s3", "pcma-2006-s12",
    "pmda-1936-s32", "pmda-1936-s34",
    "pwdva-12", "pwdva-21", "pwdva-23", "pwdva-26", "pwdva-27",
    "rbd-1969-s13", "rbd-1969-s15",
    "sma-22", "sma-23", "sma-24", "sma-25", "sma-27", "sma-27a", "sma-28",
    "sma-36", "sma-37", "sma-38",
])

# Section number each template must cite (EN "Section N" / KN "ಸೆಕ್ಷನ್ N").
SECTION_NUMBER = {
    "bnss-147": "147",
    "divorce-act-1869-s10": "10",
    "divorce-act-1869-s22": "22",
    "dmma-1939-s2": "2",
    "fma-1969-s18": "18",
    "gwa-7": "7", "gwa-9": "9", "gwa-12": "12", "gwa-17": "17",
    "hama-18": "18", "hama-19": "19", "hama-20": "20", "hama-21": "21",
    "hama-22": "22",
    "hma-10": "10", "hma-11": "11", "hma-12": "12",
    "hmga-1956-s13": "13",
    "jj-adoption-s61": "61",
    "mwpma-2019-s3": "3",
    "mwprda-1986-s3": "3", "mwprda-1986-s4": "4",
    "mwpsc-4": "4", "mwpsc-5": "5", "mwpsc-9": "9", "mwpsc-12": "12",
    "pcma-2006-s3": "3", "pcma-2006-s12": "12",
    "pmda-1936-s32": "32", "pmda-1936-s34": "34",
    "pwdva-12": "12", "pwdva-21": "21", "pwdva-23": "23",
    "pwdva-26": "26", "pwdva-27": "27",
    "rbd-1969-s13": "13", "rbd-1969-s15": "15",
    "sma-22": "22", "sma-23": "23", "sma-24": "24", "sma-25": "25",
    "sma-27": "27", "sma-27a": "27A", "sma-28": "28",
    "sma-36": "36", "sma-37": "37", "sma-38": "38",
}

# KN uses the Kannada letter for the 27A suffixed section ("ಸೆಕ್ಷನ್ 27ಎ"),
# matching the existing "ಸೆಕ್ಷನ್ 13ಬಿ" convention; EN uses "Section 27A".
SECTION_NUMBER_KN = dict(SECTION_NUMBER, **{"sma-27a": "27ಎ"})

# The 4 separation ids are rendered by the judicial-separation renderer,
# not by V72_SECTION_TEMPLATES.
SEPARATION_IDS = {"hma-10", "sma-23", "divorce-act-1869-s22", "pmda-1936-s34"}

# Facts that open every template gate (divorce asked, mutual consent,
# proceeding pending, female spouse claimant, minor child).
OPEN_FACTS = {
    "divorce_asked": True,
    "mutual_consent": True,
    "proceeding_pending_hma": True,
    "proceeding_pending": True,
    "child_fact": True,
    "school_fees_fact": False,
    "claimant_sex": "female",
    "claimant_role": "spouse",
    "demand_made": True,
    "violence": True,
    "residence_claim": True,
    "no_dispute_empty": False,
}

ALL_KINDS = ["quantum", "court", "demand", "recovery", "custody",
             "residence", "safety", "procedure", "fact"]

KN_CHAR = re.compile(r"[\u0c80-\u0cff]")


def _graph_ids(path: str) -> set:
    data = json.loads((REPO_ROOT / path).read_text(encoding="utf-8"))
    ids: set = set()

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("id"), str):
                ids.add(x["id"])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(data)
    return ids


class TestGraph10xProseDiff(unittest.TestCase):
    def test_diff_enumerates_exactly_47(self):
        v41 = _graph_ids("graph/laya-crpc-bns-section-decision-tree-v4.1.json")
        v42 = _graph_ids("graph/laya-crpc-bns-section-decision-tree-v4.2.json")
        self.assertEqual(sorted(v42 - v41), NEW_47)
        self.assertEqual(len(NEW_47), 47)
        self.assertEqual(v41 - v42, set())

    def test_all_47_in_known_sections(self):
        # Coverage is inventory-driven, not a hardcoded count: all 47 v4.2
        # additions plus the v4.4 post-order routes bnss-144-3 / bnss-146.
        self.assertTrue(set(NEW_47).issubset(KNOWN_SECTIONS))
        self.assertTrue({"bnss-144-3", "bnss-146"}.issubset(KNOWN_SECTIONS))
        self.assertEqual(len(KNOWN_SECTIONS), len(KNOWN_SECTIONS_KN))
        for sid in NEW_47:
            with self.subTest(section=sid):
                self.assertIn(sid, KNOWN_SECTIONS)
                self.assertIn(sid, KNOWN_SECTIONS_KN)
                self.assertIn(sid, SECTION_RENDERERS_KN)

    def test_v72_template_dict_covers_non_separation_ids(self):
        from laya_prose_v2 import V45_HANDOFF_SECTIONS
        from src.laya_v73_statutes import EXPANDED_SECTION_METADATA

        self.assertEqual(
            set(V72_SECTION_TEMPLATES),
            (set(NEW_47) - SEPARATION_IDS)
            | {"bnss-144-3", "bnss-146"}
            | V45_HANDOFF_SECTIONS
            | set(EXPANDED_SECTION_METADATA),
        )


class TestGraph10xProseEnglish(unittest.TestCase):
    def test_each_section_renders_clean(self):
        for sid in NEW_47:
            with self.subTest(section=sid):
                rec = {
                    "kept_ids": [sid],
                    "court_live": ["Family Court"],
                    "court_source": "kept",
                    "escalation_kinds": [],
                    "in_scope": True,
                    "facts": dict(OPEN_FACTS),
                }
                res = render_prose(rec, dict(OPEN_FACTS))
                self.assertEqual(res["status"], "ok", res)
                self.assertNotIn("?", res["prose"])
                self.assertIn(
                    f"Section {SECTION_NUMBER[sid]}", res["prose"],
                    f"{sid}: own section number not cited",
                )
                hits, flags = prose_forbidden_check(
                    res["prose"], [sid], [], OPEN_FACTS
                )
                self.assertEqual(hits, [], f"{sid}: {hits}")
                self.assertEqual(flags, [], f"{sid}: {flags}")

    def test_gated_divorce_ids_stay_silent_without_facts(self):
        # sma-27 / sma-28 / divorce-act-1869-s10 / pmda-1936-s32 /
        # dmma-1939-s2 must not claim divorce without the gate facts.
        closed = dict(OPEN_FACTS, divorce_asked=False,
                      mutual_consent=False, proceeding_pending_hma=False,
                      proceeding_pending=False)
        for sid in ("sma-27", "sma-28", "divorce-act-1869-s10",
                    "pmda-1936-s32", "dmma-1939-s2"):
            with self.subTest(section=sid):
                rec = {
                    "kept_ids": [sid],
                    "court_live": [], "court_source": "kept",
                    "escalation_kinds": [], "in_scope": True,
                    "facts": dict(closed),
                }
                res = render_prose(rec, dict(closed))
                self.assertEqual(res["status"], "ok", res)
                self.assertNotIn(
                    f"Section {SECTION_NUMBER[sid]}", res["prose"],
                    f"{sid}: gated template rendered without gate facts",
                )
                hits, flags = prose_forbidden_check(
                    res["prose"], [sid], [], closed
                )
                self.assertEqual(hits, [], f"{sid}: {hits}")
                self.assertEqual(flags, [], f"{sid}: {flags}")


class TestGraph10xProseKannada(unittest.TestCase):
    def test_each_section_renders_clean_kannada(self):
        for sid in NEW_47:
            with self.subTest(section=sid):
                rec = {
                    "kept_ids": [sid],
                    "court_live": ["Family Court"],
                    "court_source": "kept",
                    "escalation_kinds": list(ALL_KINDS),
                    "in_scope": True,
                    "facts": dict(OPEN_FACTS),
                    "lang": "kn",
                }
                res = render_prose_kn(
                    rec, dict(OPEN_FACTS),
                    include_forum_note=True, include_checklist=True,
                )
                self.assertEqual(res["status"], "ok", res)
                self.assertTrue(res["draft"])
                self.assertFalse(res["p2_1_verified"])
                self.assertNotIn("?", res["prose"])
                kn_chars = len(KN_CHAR.findall(res["prose"]))
                self.assertGreater(
                    kn_chars, 50,
                    f"{sid}: only {kn_chars} Kannada chars rendered",
                )
                self.assertIn(
                    f"ಸೆಕ್ಷನ್ {SECTION_NUMBER_KN[sid]}", res["prose"],
                    f"{sid}: own section number not cited in Kannada",
                )
                hits, flags = prose_forbidden_check_kn(
                    res["prose"], [sid], [], OPEN_FACTS
                )
                self.assertEqual(hits, [], f"{sid}: {hits}")
                self.assertEqual(flags, [], f"{sid}: {flags}")
                read = readability_check_kn(res["prose"])
                self.assertTrue(read["passes"], f"{sid}: {read}")

    def test_gated_divorce_ids_stay_silent_without_facts_kn(self):
        closed = dict(OPEN_FACTS, divorce_asked=False,
                      mutual_consent=False, proceeding_pending_hma=False,
                      proceeding_pending=False)
        for sid in ("sma-27", "sma-28", "divorce-act-1869-s10",
                    "pmda-1936-s32", "dmma-1939-s2"):
            with self.subTest(section=sid):
                rec = {
                    "kept_ids": [sid],
                    "court_live": [], "court_source": "kept",
                    "escalation_kinds": [], "in_scope": True,
                    "facts": dict(closed),
                    "lang": "kn",
                }
                res = render_prose_kn(rec, dict(closed))
                self.assertEqual(res["status"], "ok", res)
                self.assertNotIn(
                    f"ಸೆಕ್ಷನ್ {SECTION_NUMBER_KN[sid]}", res["prose"],
                    f"{sid}: gated Kannada template rendered without facts",
                )
                hits, flags = prose_forbidden_check_kn(
                    res["prose"], [sid], [], closed
                )
                self.assertEqual(hits, [], f"{sid}: {hits}")
                self.assertEqual(flags, [], f"{sid}: {flags}")


if __name__ == "__main__":
    unittest.main()

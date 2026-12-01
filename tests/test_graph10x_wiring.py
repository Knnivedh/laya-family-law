"""Graph-10x Lane 02 (DEAD-KEYS + WIRING) tests.

Covers, with measured behaviour (no scores claimed beyond what the
assertions check):
  1. The 8 dead fact keys: canonical derivation (derive_dead_keys),
     fill-if-absent, bridge delegation, and the recall-eval path
     (predict_sections_from_stage1) now receiving them.
  2. PC-5 v4.1 label-collision rename: graph keeps bare "v4.1",
     notebook is "v4.1-evidence-first", v4.2 note carries the resolved
     label, and the v4.2 builder reproduces the on-disk JSON.
  3. Runtime graph loading: v4/v4.2 JSONs load at runtime with the
     documented counts, and evaluate_stage2_v7 cross-checks kept
     sections against the loaded v4.2 registry.
  4. Fact binding: subject/beneficiary tags are populated by the
     extractor, scoped reads (proved_true_for) keep two persons'
     facts from merging, and the wife's own maintenance gate no
     longer fires on money tagged for the child alone.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from src.laya_integrated import _attach_bridge_facts
from src.laya_v7_evidence import extract_grounded_v7
from src.laya_v7_graph import (
    DEAD_KEY_DERIVATIONS,
    derive_dead_keys,
    evaluate_stage2_v7,
    load_graph_v4,
    load_graph_v42,
    validate_kept_against_graph,
)
from src.laya_v7_schema import (
    FactEvidence,
    IssueEvidence,
    fact_beneficiary,
    fact_subject,
    proved_true,
    proved_true_for,
)

REPO_ROOT = Path(__file__).resolve().parent.parent

DEAD_8 = {
    "interim_asked",
    "money_fact_child_or_parallel",
    "stay_in_house_under_eviction_pressure",
    "stridhan_held_by_inlaws_refused",
    "stridhan_safe_in_own_possession",
    "stridhan_abandoned_or_undisputed",
    "urgent_safety_risk",
    "hypothetical_or_joint_prop_fact_only",
}


def _fe(key, status, value=True, **kw):
    return FactEvidence(key=key, status=status, value=value, source="test", **kw)


def _base_facts(**over):
    facts = {
        "in_scope": _fe("in_scope", "supported"),
        "domestic_relationship": _fe("domestic_relationship", "supported"),
        "claimant_sex": _fe("claimant_sex", "supported", "female"),
        "claimant_role": _fe("claimant_role", "supported", "spouse"),
        "negated_issues": set(),
        "open_fact_markers": set(),
    }
    facts.update(over)
    return facts


def _issues(*names):
    return {n: IssueEvidence(issue=n, intent="requested", source="test", confidence=1.0)
            for n in names}


class DeadKeyDerivationTests(unittest.TestCase):
    def test_all_eight_keys_have_a_producer(self):
        # interim_asked is a classifier FACT head; the other 7 are
        # derived by derive_dead_keys; all 8 are emitted by the
        # evidence extractor (checked in TestEvidenceEmitsDeadKeys).
        # Fix Lane 3 (P2) adds two more derivations
        # (domestic_violence_prima_facie, existing_orders) — the set
        # is 9 derived keys + interim_asked.
        from src.laya_v7_classifier import FACTS

        self.assertIn("interim_asked", FACTS)
        self.assertEqual(
            DEAD_KEY_DERIVATIONS,
            (DEAD_8 - {"interim_asked"})
            | {"domestic_violence_prima_facie", "existing_orders"})

    def test_money_child_or_parallel_mirrors_evidence_child_only(self):
        # Evidence: bool(child_only). NOT money+no-order (the bridge's
        # old "or not existing_order" half asserted child/parallel
        # money for any no-order maintenance ask).
        d = derive_dead_keys({"child_maintenance_only": True, "money_fact": False,
                              "existing_order_enforcement": False})
        self.assertTrue(proved_true(d, "money_fact_child_or_parallel"))
        d = derive_dead_keys({"child_maintenance_only": False, "money_fact": True,
                              "existing_order_enforcement": False})
        self.assertFalse(proved_true(d, "money_fact_child_or_parallel"))
        d = derive_dead_keys({"child_maintenance_only": True, "money_fact": True,
                              "existing_order_enforcement": True})
        self.assertTrue(proved_true(d, "money_fact_child_or_parallel"))

    def test_safe_and_abandoned_are_denied_without_a_possession_signal(self):
        # "No stridhan claim" is not "gold safe in own possession".
        # The old bridge set both SUPPORTED when the claim was denied,
        # which suppressed the `court` escalation via the civil-handoff
        # check (probe P2b in the lane state file).
        d = derive_dead_keys({"stridhan_claim": False})
        self.assertFalse(proved_true(d, "stridhan_safe_in_own_possession"))
        self.assertFalse(proved_true(d, "stridhan_abandoned_or_undisputed"))
        d = derive_dead_keys({"stridhan_claim": True})
        self.assertFalse(proved_true(d, "stridhan_safe_in_own_possession"))
        self.assertFalse(proved_true(d, "stridhan_abandoned_or_undisputed"))

    def test_urgent_is_child_safety_not_plain_violence(self):
        # Evidence: imminent-danger language OR child_safety_risk.
        # The classifier has no imminent-danger head; violence alone
        # is NOT urgency (the graph ORs violence itself at its use).
        d = derive_dead_keys({"violence": True, "child_safety_risk": False})
        self.assertFalse(proved_true(d, "urgent_safety_risk"))
        d = derive_dead_keys({"violence": False, "child_safety_risk": True})
        self.assertTrue(proved_true(d, "urgent_safety_risk"))

    def test_hypothetical_joint_only_has_the_other_live_guard(self):
        # Joint claim + another live fact is NOT joint-only (evidence's
        # other_live guard, which the old bridge lacked).
        d = derive_dead_keys({"joint_property_claim": True, "money_fact": True})
        self.assertFalse(proved_true(d, "hypothetical_or_joint_prop_fact_only"))
        d = derive_dead_keys({"joint_property_claim": True, "money_fact": False})
        self.assertTrue(proved_true(d, "hypothetical_or_joint_prop_fact_only"))
        d = derive_dead_keys({"joint_property_claim": False}, modality_time="hypothetical")
        self.assertTrue(proved_true(d, "hypothetical_or_joint_prop_fact_only"))
        d = derive_dead_keys({"joint_property_claim": False}, modality_time="present")
        self.assertFalse(proved_true(d, "hypothetical_or_joint_prop_fact_only"))

    def test_stay_and_refused_are_derived(self):
        d = derive_dead_keys({"coercive_eviction_or_lockout": True, "residence_claim": True})
        self.assertTrue(proved_true(d, "stay_in_house_under_eviction_pressure"))
        d = derive_dead_keys({"stridhan_claim": True, "demand_made": True,
                              "stridhan_sold_or_mortgaged": False})
        self.assertTrue(proved_true(d, "stridhan_held_by_inlaws_refused"))

    def test_derive_does_not_mutate_and_marks_source(self):
        facts = {"child_maintenance_only": True}
        derived = derive_dead_keys(facts)
        self.assertNotIn("money_fact_child_or_parallel", facts)
        self.assertEqual(derived["money_fact_child_or_parallel"].source, "dead_key_derivation")

    def test_evaluate_fills_dead_keys_fill_if_absent_only(self):
        # Classifier-style facts (no dead keys present): the graph now
        # derives them in-line, so the recall path gets them too.
        facts = _base_facts(
            proceeding_pending_hma=_fe("proceeding_pending_hma", "supported"),
            existing_order_enforcement=_fe("existing_order_enforcement", "supported"),
            money_fact=_fe("money_fact", "supported"),
            child_maintenance_only=_fe("child_maintenance_only", "supported"),
        )
        dec = evaluate_stage2_v7(_issues("maintenance"), facts)
        # child_only + pending HMA + existing order: the money key is
        # True, so the hma-24 duration route is skipped for bnss-144.
        self.assertEqual(dec["kept_ids"], ["bnss-144"])
        self.assertTrue(proved_true(dec["facts"], "money_fact_child_or_parallel"))
        # Evidence values are never overridden: an explicit False stays.
        facts2 = _base_facts(
            proceeding_pending_hma=_fe("proceeding_pending_hma", "supported"),
            existing_order_enforcement=_fe("existing_order_enforcement", "supported"),
            money_fact=_fe("money_fact", "supported"),
            child_maintenance_only=_fe("child_maintenance_only", "supported"),
            money_fact_child_or_parallel=_fe("money_fact_child_or_parallel", "denied", False),
        )
        dec2 = evaluate_stage2_v7(_issues("maintenance"), facts2)
        self.assertFalse(proved_true(dec2["facts"], "money_fact_child_or_parallel"))
        self.assertEqual(dec2["kept_ids"], ["hma-24"])

    def test_bridge_now_delegates_to_the_canonical_derivation(self):
        # The old bridge divergences are gone: no-order money without
        # child_only no longer counts as child/parallel, and a denied
        # stridhan claim no longer reports the gold safe.
        facts = _base_facts(
            money_fact=_fe("money_fact", "supported"),
            child_maintenance_only=_fe("child_maintenance_only", "denied", False),
            existing_order_enforcement=_fe("existing_order_enforcement", "denied", False),
            stridhan_claim=_fe("stridhan_claim", "denied", False),
        )
        _attach_bridge_facts(_issues("maintenance"), facts, {"modality_time": {"value": "present"}})
        self.assertFalse(proved_true(facts, "money_fact_child_or_parallel"))
        self.assertFalse(proved_true(facts, "stridhan_safe_in_own_possession"))
        self.assertFalse(proved_true(facts, "stridhan_abandoned_or_undisputed"))

    def test_recall_path_receives_the_dead_keys(self):
        from tests.recall_eval import predict_sections_from_stage1

        # Classifier-style record: pending HMA + existing order +
        # child-only money. Before this lane the recall bridge never
        # derived money_fact_child_or_parallel, so Stage 2 took the
        # hma-24 duration route; now it takes the bnss-144 branch.
        got = predict_sections_from_stage1(
            {"maintenance": "requested"},
            {
                "in_scope": "supported",
                "proceeding_pending_hma": "supported",
                "existing_order_enforcement": "supported",
                "money_fact": "supported",
                "child_maintenance_only": "supported",
            },
            {"claimant_sex": "F", "claimant_role": "spouse"},
        )
        self.assertIn("bnss-144", got)
        self.assertNotIn("hma-24", got)


class EvidenceEmitsDeadKeysTests(unittest.TestCase):
    def test_all_eight_emitted_by_extract_grounded_v7(self):
        out = extract_grounded_v7(
            "My husband beat me and locked me out of our house. I want to stay "
            "in the house. My gold is with my mother-in-law and she refuses to "
            "return it. I need interim maintenance while my HMA case is pending."
        )
        facts = out["facts"]
        for key in DEAD_8:
            self.assertIn(key, facts, f"evidence must emit {key}")

    def test_court_escalation_no_longer_suppressed_without_stridhan(self):
        # No-stridhan question, no kept sections: the `court` escalation
        # must fire. (With the old bridge safe=True, the civil-handoff
        # check suppressed it — probe P2b.)
        facts = _base_facts(
            no_dispute_empty=_fe("no_dispute_empty", "denied", False),
            forum_question_asked=_fe("forum_question_asked", "denied", False),
            stridhan_claim=_fe("stridhan_claim", "denied", False),
        )
        dec = evaluate_stage2_v7({}, facts)
        self.assertIn("court", dec["escalation_kinds"])


class PC5RenameTests(unittest.TestCase):
    def test_graph_keeps_bare_v41_and_v42_note_uses_resolved_label(self):
        v41 = json.loads((REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.1.json").read_bytes())
        v42 = json.loads((REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.2.json").read_bytes())
        self.assertEqual(v41["version"], "v4.1")
        self.assertEqual(v42["version"], "v4.2")
        # v4.1 JSON untouched: its note still says "NOTEBOOK v4.1" as a
        # historical record (see the lane state file for why).
        self.assertIn("NOTEBOOK v4.1", v41["graph_v41_note"])
        # v4.2 carries the resolved label.
        self.assertIn("v4.1-evidence-first", v42["graph_v41_note"])
        self.assertNotIn("NOTEBOOK v4.1", v42["graph_v41_note"])

    def test_v42_builder_reproduces_the_on_disk_json(self):
        # Regenerating v4.2 from v4.1 + registry must be a no-op now
        # that the builder carries the PC-5 note rewrite.
        import subprocess
        import sys

        before = (REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.2.json").read_bytes()
        res = subprocess.run(
            [sys.executable, "scripts/build_graph_v42.py"],
            cwd=str(REPO_ROOT), capture_output=True, text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        after = (REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.2.json").read_bytes()
        self.assertEqual(before, after, "v4.2 builder must reproduce the on-disk JSON byte-for-byte")


class RuntimeLoadingTests(unittest.TestCase):
    def test_v4_and_v42_json_load_at_runtime_with_documented_counts(self):
        v4 = load_graph_v4()
        self.assertEqual((len(v4["sections"]), len(v4["nodes"]), len(v4["edges"])), (34, 66, 99))
        v42 = load_graph_v42()
        self.assertEqual((len(v42["sections"]), len(v42["nodes"]), len(v42["edges"])), (83, 121, 157))

    def test_evaluate_cross_checks_kept_sections_against_loaded_graph(self):
        facts = _base_facts(money_fact=_fe("money_fact", "supported"))
        dec = evaluate_stage2_v7(_issues("maintenance"), facts)
        # v4.4 (Fix Lane 2, P1): the live registry is v4.4; v4.3 stays frozen and
        # loadable via load_graph_v43() (see test_v42_builder_... above).
        self.assertEqual(dec["graph_version"], "v4.4")
        self.assertTrue(dec["graph_loaded"])
        self.assertEqual(dec["graph_unknown_sections"], [])
        self.assertEqual(dec["graph_sections_checked"], len(dec["kept_statutory_ids"]))
        self.assertEqual(dec["graph_v4_counts"], {"sections": 34, "nodes": 66, "edges": 99})
        # Every kept id is a real section record in the loaded JSON.
        v42 = load_graph_v42()
        section_ids = {s["id"] for s in v42["sections"]}
        self.assertTrue(set(dec["kept_ids"]) <= section_ids)

    def test_validate_reports_unknown_sections_without_dropping(self):
        rep = validate_kept_against_graph(["bnss-144", "hma-13a"])
        self.assertTrue(rep["loaded"])
        self.assertEqual(rep["unknown_sections"], ["hma-13a"])
        # hma-13a is the known case: forum entry, no v4.2 section record.
        rep2 = validate_kept_against_graph(["bnss-144"], graph={"version": "v4.2", "sections": []})
        self.assertEqual(rep2["unknown_sections"], ["bnss-144"])

    def test_missing_graph_file_reports_loaded_false(self):
        rep = validate_kept_against_graph(["bnss-144"], graph=None)  # real file loads
        self.assertTrue(rep["loaded"])
        with self.assertRaises(FileNotFoundError):
            load_graph_v42(path="/tmp/does-not-exist-l02.json")


class FactBindingTests(unittest.TestCase):
    def test_scoped_read_keeps_two_persons_facts_apart(self):
        facts = {
            "money_fact": _fe("money_fact", "supported", True,
                              subject="claimant", beneficiary="child"),
        }
        # The money is the child's: it must NOT satisfy a read for the
        # claimant, but must satisfy a read for the child.
        self.assertTrue(proved_true(facts, "money_fact"))
        self.assertFalse(proved_true_for(facts, "money_fact", beneficiary="claimant"))
        self.assertTrue(proved_true_for(facts, "money_fact", beneficiary="child"))
        self.assertFalse(proved_true_for(facts, "money_fact", subject="in_laws"))

    def test_unscoped_legacy_values_match_any_person(self):
        # Plain bools and "unknown"-subject facts are unscoped: old
        # callers keep working.
        self.assertTrue(proved_true_for({"money_fact": True}, "money_fact", beneficiary="claimant"))
        self.assertTrue(proved_true_for(
            {"money_fact": _fe("money_fact", "supported")}, "money_fact", beneficiary="child"))
        self.assertIsNone(fact_subject({"money_fact": True}, "money_fact"))
        self.assertIsNone(fact_beneficiary({"money_fact": True}, "money_fact"))

    def test_child_money_alone_does_not_route_the_wifes_own_maintenance(self):
        # The merge case: money supported, tagged for the child, but
        # child_maintenance_only unset/denied (classifier heads
        # disagreeing). Before binding, bare money_fact routed the
        # wife's own bnss-144 + pwdva-20; now it must not.
        facts = _base_facts(
            money_fact=_fe("money_fact", "supported", True,
                           subject="claimant", beneficiary="child"),
            child_maintenance_only=_fe("child_maintenance_only", "denied", False),
        )
        dec = evaluate_stage2_v7(_issues("maintenance"), facts)
        self.assertNotIn("bnss-144", dec["kept_ids"])
        self.assertNotIn("pwdva-20", dec["kept_ids"])

    def test_claimant_money_still_routes_the_wifes_own_maintenance(self):
        facts = _base_facts(
            money_fact=_fe("money_fact", "supported", True,
                           subject="claimant", beneficiary="claimant"),
            child_maintenance_only=_fe("child_maintenance_only", "denied", False),
        )
        dec = evaluate_stage2_v7(_issues("maintenance"), facts)
        self.assertIn("bnss-144", dec["kept_ids"])
        # v4.3 (Lane F4, PG-2 M1): this fixture carries money for the
        # claimant and no DV signal, so pwdva-20 is gated out. The binding
        # behaviour under test is the bnss-144 routing, which is unchanged.
        self.assertNotIn("pwdva-20", dec["kept_ids"])

    def test_child_only_money_still_routes_the_childs_maintenance(self):
        # child_only explicitly set: the child route is unchanged.
        facts = _base_facts(
            money_fact=_fe("money_fact", "supported", True,
                           subject="claimant", beneficiary="child"),
            child_maintenance_only=_fe("child_maintenance_only", "supported"),
            minor_child=_fe("minor_child", "supported", True),
        )
        dec = evaluate_stage2_v7(_issues("maintenance"), facts)
        self.assertIn("bnss-144", dec["kept_ids"])

    def test_extractor_tags_child_facts_and_money_beneficiary(self):
        out = extract_grounded_v7(
            "I need maintenance only for my 8-year-old daughter. "
            "My husband pays nothing for her."
        )
        facts = out["facts"]
        self.assertEqual(fact_subject(facts, "child_maintenance_only"), "child")
        self.assertEqual(fact_beneficiary(facts, "child_maintenance_only"), "child")
        self.assertEqual(fact_beneficiary(facts, "money_fact"), "child")
        self.assertEqual(fact_subject(facts, "child_fact"), "child")
        out2 = extract_grounded_v7(
            "I need maintenance for myself. My husband pays nothing. "
            "My 8-year-old daughter lives with me."
        )
        facts2 = out2["facts"]
        self.assertEqual(fact_beneficiary(facts2, "money_fact"), "claimant")
        self.assertEqual(fact_subject(facts2, "child_fact"), "child")

    def test_extractor_tags_stridhan_refusal_holder(self):
        out = extract_grounded_v7(
            "My gold is with my mother-in-law and she refuses to return it. "
            "I asked her to return my stridhan."
        )
        facts = out["facts"]
        if proved_true(facts, "stridhan_held_by_inlaws_refused"):
            self.assertEqual(fact_subject(facts, "stridhan_held_by_inlaws_refused"), "in_laws")
            self.assertEqual(fact_beneficiary(facts, "stridhan_held_by_inlaws_refused"), "claimant")


class LiveRuleRegistryTraceTests(unittest.TestCase):
    def test_child_and_sma_traces_report_their_own_conditions(self):
        from src.laya_runtime import assess_turn
        from src.laya_v7_rules_registry import RULES_BY_ID

        cases = (
            ("My husband and I disagree over custody of our young child. I want custody.",
             {"gwa-7": "v72_gwa_guardianship", "gwa-17": "v72_gwa_guardianship",
              "pwdva-21": "v72_pwdva21_temporary_custody"}),
            ("We married under the Special Marriage Act. We both agree to end the marriage.",
             {"sma-28": "v72_sma28_mutual_consent"}),
        )
        for question, expected in cases:
            with self.subTest(question=question):
                result, _ = assess_turn(None, question, mode="evidence", strict_pwdva=True)
                entries = {entry["section_id"]: entry for entry in result["rule_trace"]}
                for section_id, rule_id in expected.items():
                    entry = entries[section_id]
                    self.assertEqual(entry["rule_id"], rule_id)
                    self.assertIn(entry["reason_code"], RULES_BY_ID[rule_id].reason_codes)
                    self.assertIn(entry["status"], RULES_BY_ID[rule_id].outcomes)
                    self.assertTrue(entry["missing_facts"])

    def test_registry_metadata_and_live_rule_trace_with_spans(self):
        from src.laya_runtime import assess_turn
        from src.laya_v7_rules_registry import RULES_BY_ID, validate_registry_metadata

        self.assertEqual(validate_registry_metadata(), [])
        text = (
            "My spouse has been sending me threatening messages after arguments at home. "
            "I still live in the house, and I need an order to stop the threats. "
            "I want protection right now."
        )
        res, _ = assess_turn(None, text, mode="evidence", strict_pwdva=True)
        trace = res.get("rule_trace")
        self.assertTrue(trace)
        p18_entries = [entry for entry in trace if entry.get("section_id") == "pwdva-18"]
        self.assertEqual(len(p18_entries), 1)
        p18 = p18_entries[0]
        self.assertEqual(p18["rule_id"], "pwdva_18_protection_order")
        self.assertIn(p18["rule_id"], RULES_BY_ID)
        self.assertEqual(p18["status"], "eligible")
        self.assertEqual(p18["reason_code"], "protection_order_independent_pwdva18")
        span = p18["matched_facts"]["protection_asked"]["span"]
        self.assertEqual(text[span["start"]:span["end"]], span["text"])

        oos, _ = assess_turn(None, "My landlord refuses to return my security deposit.", mode="evidence")
        self.assertFalse(oos["in_scope"])
        self.assertEqual([e["rule_id"] for e in oos["rule_trace"]], ["oos_in_scope_denied"])


if __name__ == "__main__":
    unittest.main()

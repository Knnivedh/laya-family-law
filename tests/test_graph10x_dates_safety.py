"""Graph-10x Lane 07 (dates + safety) tests.

Covers the four Lane 07 items against synthetic facts only (no bank /
ground-truth text is read here):

1. BNSS s.531 vs BNS s.358 split in the chat API (the 91769ce conflation).
2. assess_dates wired into Stage 2 (§1c hook) — positive findings gate,
   missing-date gaps are diagnostics only.
3. Double-recovery guard on the bare existing_order fact.
4. Safety over-fire guard (B-189 shape) and the male-DV-victim behaviour
   (B-148 shape — guidance fires; GT erratum candidate, see the lane
   state file, NOT asserted against GT here).
"""

import unittest

from src.laya_v72_dates import assess_dates
from src.laya_v72_integration import (
    assess_dates_from_facts,
    dates_evidence_from_facts,
    double_recovery_guard,
)
from src.laya_v72_safety import safety_guidance
from src.laya_v7_graph import evaluate_stage2_v7


def _b189_facts(**overrides):
    """Fact shape the extractor produces for a non-violent residence-only
    ask (B-189 shape): explicit residence-only, violence denied, lockout
    language present (it grounds the residence claim)."""
    facts = {
        "claimant_sex": "female",
        "domestic_relationship": True,
        "residence_claim": True,
        "violence": "denied",
        "coercive_eviction_or_lockout": True,
        "explicit_residence_order_only": True,
        "forum_question_asked": True,
    }
    facts.update(overrides)
    return facts


class SavingsSplitChatApiTests(unittest.TestCase):
    def test_offence_case_cites_bns358_only(self):
        from src.laya_chat_api import assess_conversation

        out = assess_conversation(
            {"messages": [{"text": "My husband took my gold stridhan in an IPC 406 offence committed before 1 July 2024."}]},
            extractor_mode="evidence",
        )
        self.assertTrue(out.get("pre_july_2024_offence_savings"))
        self.assertFalse(out.get("pre_july_2024_proceeding_savings", False))
        self.assertTrue(out.get("pre_july_2024_savings"))
        self.assertIn("BNS s.358", out.get("statutory_note", ""))
        self.assertNotIn("BNSS s.531", out.get("statutory_note", ""))

    def test_proceeding_case_cites_bnss531_only(self):
        from src.laya_chat_api import assess_conversation

        out = assess_conversation(
            {"messages": [{"text": "My CrPC 125 case was filed before 1 July 2024 and is still pending."}]},
            extractor_mode="evidence",
        )
        self.assertTrue(out.get("pre_july_2024_proceeding_savings"))
        self.assertFalse(out.get("pre_july_2024_offence_savings", False))
        self.assertTrue(out.get("pre_july_2024_savings"))
        self.assertIn("BNSS s.531", out.get("statutory_note", ""))
        self.assertNotIn("BNS s.358", out.get("statutory_note", ""))

    def test_both_sides_fire_both_notes(self):
        from src.laya_chat_api import assess_conversation

        out = assess_conversation(
            {"messages": [{"text": "My pre-BNSS case is still pending, and there was also an IPC 406 offence committed before 1 July 2024."}]},
            extractor_mode="evidence",
        )
        self.assertTrue(out.get("pre_july_2024_proceeding_savings"))
        self.assertTrue(out.get("pre_july_2024_offence_savings"))
        note = out.get("statutory_note", "")
        self.assertIn("BNSS s.531", note)
        self.assertIn("BNS s.358", note)

    def test_bare_date_with_no_marker_matches_neither(self):
        from src.laya_chat_api import _statutory_advisories

        adv = _statutory_advisories("Something happened before 1 July 2024.")
        self.assertFalse(adv["pre_july_2024_proceeding_savings"])
        self.assertFalse(adv["pre_july_2024_offence_savings"])
        self.assertFalse(adv["pre_july_2024_savings"])


class AssessDatesWiringTests(unittest.TestCase):
    def test_no_date_evidence_assessment_is_none_and_kept_untouched(self):
        facts = {"claimant_sex": "female", "money_fact": True}
        self.assertIsNone(assess_dates_from_facts(facts, "bnss-144"))
        self.assertIsNone(dates_evidence_from_facts(facts, "bnss-144"))
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertIn("bnss-144", r["kept_ids"])
        self.assertIsNone(r["v72"]["dates"]["assessment"])

    def test_pending_proceeding_gates_bnss144_under_bnss531(self):
        facts = {
            "claimant_sex": "female",
            "money_fact": True,
            "filing_date": "2024-06-15",
            "pending_at_commencement": True,
        }
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertNotIn("bnss-144", r["kept_ids"])
        self.assertEqual(r["dispositions"]["bnss-144"]["status"], "conditional")
        self.assertIn(
            "proceeding_saved_bnss531_crpc_continues",
            r["dispositions"]["bnss-144"]["reason_codes"],
        )
        self.assertIn("bnss-531", r["v72"]["dates"]["assessment"]["savings_applied"])
        self.assertNotIn("bns-358", r["v72"]["dates"]["assessment"]["savings_applied"])
        self.assertTrue(any("bnss-144: gated (v72 dates" in g for g in r["gated_out"]))

    def test_pre_boundary_offence_routes_bns316_without_gating_maintenance(self):
        facts = {
            "claimant_sex": "female",
            "money_fact": True,
            "alleged_conduct_date": "2024-03-01",
        }
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        # Offence savings never gates the maintenance route.
        self.assertIn("bnss-144", r["kept_ids"])
        assessment = r["v72"]["dates"]["assessment"]
        self.assertIn("bns-358", assessment["savings_applied"])
        self.assertNotIn("bnss-531", assessment["savings_applied"])
        disp = r["dispositions"]["bns-316"]
        self.assertEqual(disp["status"], "conditional")
        self.assertIn("offence_saved_bns358_ipc_continues", disp["reason_codes"])
        # bns-316 savings disposition is diagnostics, never kept.
        self.assertNotIn("bns-316", r["kept_ids"])

    def test_contradictory_paperwork_gates_bnss144(self):
        facts = {
            "claimant_sex": "female",
            "money_fact": True,
            "filing_date": "2024-06-15",
            "paperwork_contradictory": True,
        }
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertNotIn("bnss-144", r["kept_ids"])
        self.assertEqual(r["dispositions"]["bnss-144"]["status"], "needs_fact")
        self.assertIn(
            "contradictory_paperwork_dates",
            r["dispositions"]["bnss-144"]["reason_codes"],
        )

    def test_missing_dates_only_are_diagnostics_never_a_gate(self):
        # One date fact present, the rest missing: the assessment exists
        # and records the gap, but bnss-144 stays eligible (HMGA lesson:
        # do not gate on missing Stage 1 facts).
        facts = {
            "claimant_sex": "female",
            "money_fact": True,
            "filing_date": "2024-08-01",
        }
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertIn("bnss-144", r["kept_ids"])
        reasons = [
            code
            for d in r["v72"]["dates"]["assessment"]["dispositions"]
            for code in d["reason_codes"]
        ]
        self.assertIn("date_or_statute_fact_missing", reasons)

    def test_legacy_crpc125_order_unverified_gates_bnss144(self):
        # Different claimant on the new route, so the double-recovery
        # guard stays out and the dates hook is observed in isolation.
        facts = {
            "claimant_sex": "female",
            "money_fact": True,
            "existing_orders": [
                {
                    "issuing_statute": "crpc-125",
                    "legacy_order_procedure_verified": False,
                }
            ],
            "new_route_same_claimant": False,
        }
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertNotIn("bnss-144", r["kept_ids"])
        self.assertEqual(r["dispositions"]["bnss-144"]["status"], "needs_fact")
        self.assertIn(
            "legacy_order_procedure_unverified",
            r["dispositions"]["bnss-144"]["reason_codes"],
        )

    def test_assessment_records_legacy_gate_in_diagnostics_when_dr_guard_wins_map(self):
        # Same claimant: the DR guard replaces bnss-144 first, so the
        # dates disposition does not take the map slot — but it must
        # still be visible in the assessment diagnostics.
        facts = {
            "claimant_sex": "female",
            "money_fact": True,
            "existing_orders": [
                {
                    "issuing_statute": "crpc-125",
                    "legacy_order_procedure_verified": False,
                }
            ],
            "new_route_same_claimant": True,
        }
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertNotIn("bnss-144", r["kept_ids"])
        reasons = [
            code
            for d in r["v72"]["dates"]["assessment"]["dispositions"]
            for code in d["reason_codes"]
        ]
        self.assertIn("legacy_order_procedure_unverified", reasons)


class DoubleRecoveryBareOrderTests(unittest.TestCase):
    def test_bare_existing_order_alone_keeps_bnss144_eligible(self):
        # Enforcement/variation of the same order is the same recovery,
        # not a second one: no new claim, no guard, eligible stands.
        facts = {"claimant_sex": "female", "existing_order_enforcement": True}
        self.assertIsNone(double_recovery_guard(facts, "bnss-144"))
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertIn("bnss-144", r["kept_ids"])
        self.assertEqual(
            r["dispositions"]["bnss-144"]["reason_codes"],
            ["existing_magistrate_order_enforcement_or_vary"],
        )
        self.assertFalse(r["v72"]["dates"]["double_recovery_bare_disclosure"])

    def test_existing_order_plus_new_claim_attaches_disclosure_without_gating(self):
        # New parallel claim + existing order: the structured guard
        # cannot fire (no order details — it returns None by contract),
        # but the Stage 2 bare-order advisory attaches the disclosure
        # condition to the eligible disposition; bnss-144 stays kept
        # (GT keeps it eligible for bare-order items).
        facts = {
            "claimant_sex": "female",
            "existing_order_enforcement": True,
            "money_fact": True,
        }
        self.assertIsNone(double_recovery_guard(facts, "bnss-144"))
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertIn("bnss-144", r["kept_ids"])
        self.assertEqual(r["dispositions"]["bnss-144"]["status"], "eligible")
        self.assertIn(
            "existing_order_disclosure_adjustment",
            r["dispositions"]["bnss-144"]["missing_facts"],
        )
        self.assertTrue(r["v72"]["dates"]["double_recovery_bare_disclosure"])

    def test_no_order_no_guard(self):
        facts = {"claimant_sex": "female", "money_fact": True}
        self.assertIsNone(double_recovery_guard(facts, "bnss-144"))
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertIn("bnss-144", r["kept_ids"])
        self.assertNotIn(
            "existing_order_disclosure_adjustment",
            r["dispositions"]["bnss-144"]["missing_facts"],
        )
        self.assertFalse(r["v72"]["dates"]["double_recovery_bare_disclosure"])

    def test_structured_guard_still_gates_same_claimant_overlap(self):
        # Unchanged Lane 03 behaviour: structured details + same
        # claimant + overlapping period -> conditional, out of kept.
        facts = {
            "claimant_sex": "female",
            "money_fact": True,
            "existing_orders": [
                {
                    "issuing_statute": "bnss-144",
                    "claimant": "wife",
                    "period_start": "2024-01-01",
                    "period_end": "2024-12-31",
                }
            ],
            "new_route_same_claimant": True,
            "new_route_period_start": "2024-06-01",
            "new_route_period_end": "2024-06-30",
        }
        r = evaluate_stage2_v7({"maintenance"}, dict(facts))
        self.assertNotIn("bnss-144", r["kept_ids"])
        self.assertEqual(r["dispositions"]["bnss-144"]["status"], "conditional")
        self.assertIn(
            "overlapping_maintenance_period_disclose_for_adjustment",
            r["dispositions"]["bnss-144"]["reason_codes"],
        )


class SafetyOverfireTests(unittest.TestCase):
    def test_b189_shape_no_safety_escalation(self):
        # Non-violent residence-only ask with lockout language: the
        # guidance must be NONE, not GUIDANCE.
        self.assertEqual(safety_guidance(_b189_facts()).level.value, "none")
        r = evaluate_stage2_v7({"residence"}, _b189_facts())
        self.assertIn("pwdva-17", r["kept_ids"])
        self.assertIn("pwdva-19", r["kept_ids"])
        self.assertNotIn("pwdva-18", r["kept_ids"])
        self.assertNotIn("safety", r["escalation_kinds"])
        self.assertEqual(
            sorted(set(r["escalation_kinds"]) & {"court", "residence"}),
            ["court", "residence"],
        )
        self.assertEqual(r["v72"]["safety"]["level"], "none")

    def test_b189_shape_urgent_fact_still_fires(self):
        # Immediate danger wins over the residence-only guard.
        facts = _b189_facts(urgent_safety_risk=True)
        self.assertEqual(safety_guidance(facts).level.value, "urgent")
        r = evaluate_stage2_v7({"residence"}, dict(facts))
        self.assertIn("safety", r["escalation_kinds"])

    def test_b189_shape_child_risk_still_fires(self):
        facts = _b189_facts(child_safety_risk=True)
        self.assertEqual(safety_guidance(facts).level.value, "urgent")

    def test_b189_shape_alleged_harm_still_fires(self):
        # A specific affirmed harm is a real danger, not lockout
        # language: the guard must not suppress it.
        facts = _b189_facts(harm_economic=True)
        self.assertEqual(safety_guidance(facts).level.value, "guidance")

    def test_lockout_without_residence_only_still_fires(self):
        # The guard keys on explicit_residence_order_only; a lockout
        # case without it keeps the existing guidance behaviour.
        facts = {
            "claimant_sex": "male",
            "coercive_eviction_or_lockout": True,
        }
        self.assertEqual(safety_guidance(facts).level.value, "guidance")

    def test_b148_shape_male_dv_victim_safety_fires(self):
        # Male DV victim, violence affirmed: safety guidance fires
        # independently of PWDVA s.2(a) (10x plan §4.3). The GT carries
        # no safety kind for B-148 — recorded as a GT-ERRATUM-CANDIDATE
        # in the lane state file; this test pins the guidance side.
        facts = {
            "claimant_sex": "male",
            "domestic_relationship": True,
            "violence": True,
        }
        self.assertEqual(safety_guidance(facts).level.value, "guidance")
        r = evaluate_stage2_v7({"violence"}, dict(facts))
        self.assertNotIn("pwdva-18", r["kept_ids"])
        self.assertIn("safety", r["escalation_kinds"])
        self.assertIn("procedure", r["escalation_kinds"])


if __name__ == "__main__":
    unittest.main()

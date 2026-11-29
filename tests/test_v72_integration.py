"""Integration tests for the v7.2 coordinator wiring (2026-11-28).

Covers the Stage 2 hooks in src/laya_v7_graph.py and the aggregator in
src/laya_v72_integration.py. These are coordinator-owned tests for the
MERGE behaviour — the lanes' own modules are covered by their own
test files (test_v72_*.py).

Rules pinned here:
- PROSE GATE (opened by G10X-L04): a new v7.2 section enters kept_ids
  when eligible AND a prose template exists for it; it is recorded as
  a disposition either way. Conditional-only, staged, gap/handoff, and
  template-less sections never enter kept_ids.
- §10 LEGACY BRIDGE: a supported judicial_separation_act counts as
  governing-act confirmation until Stage 1 emits the key.
- Lane 03 guards fire ONLY when existing_orders details exist.
- Lane 02 denied-harm suppression removes pwdva-18 from kept_ids and
  the safety guidance fires the safety escalation independently.
- Lane 06 dispositions never carry HMA ids.
"""

import unittest

from src.laya_v7_graph import evaluate_stage2_v7
from src.laya_v72_integration import evaluate_v72_routes


class V72IntegrationTests(unittest.TestCase):
    def test_prose_gate_open_sma_divorce_kept_with_template(self):
        # G10X-L04: the prose gate is OPEN for sma-27 (template exists in
        # laya_prose_v2.V72_SECTION_TEMPLATES), so an eligible sma-27
        # disposition now enters kept_ids instead of being recorded only.
        facts = {
            "marriage_solemnized_under_sma": True,
            "divorce_asked": True,
            "ground_cruelty": True,
            "claimant_sex": "female",
        }
        r = evaluate_stage2_v7({"divorce"}, facts)
        v72 = r["v72"]
        self.assertEqual(v72["dispositions"]["sma-27"]["status"], "eligible")
        self.assertIn("sma-27", r["kept_ids"])
        self.assertIn("sma-27", r["kept_statutory_ids"])
        # The SMA forum result is recorded for the coordinator.
        self.assertIn("sma-31", str(v72["forum"]))

    def test_sma_27a_conditional_only_and_ss36_38_staged(self):
        facts = {
            "marriage_solemnized_under_sma": True,
            "divorce_asked": True,
            "ground_cruelty": True,
            "alternate_relief_requested": True,
        }
        r = evaluate_stage2_v7({"divorce"}, facts)
        self.assertEqual(
            r["v72"]["dispositions"]["sma-27a"]["status"], "conditional"
        )
        self.assertNotIn("sma-27a", r["kept_ids"])
        staged = r["v72"]["staged_dispositions"]
        self.assertEqual(
            set(staged.keys()), {"sma-36", "sma-37", "sma-38"}
        )
        self.assertNotIn("sma-36", r["kept_ids"])
        self.assertNotIn("sma-37", r["kept_ids"])
        self.assertNotIn("sma-38", r["kept_ids"])

    def test_hma_13a_conditional_only_never_kept(self):
        facts = {
            "governing_act": "hma",
            "governing_act_confirmed": True,
            "divorce_asked": True,
            "alternate_relief_requested": True,
            "proceeding_pending_hma": True,
        }
        r = evaluate_stage2_v7({"divorce"}, facts)
        self.assertEqual(
            r["v72"]["dispositions"]["hma-13a"]["status"], "conditional"
        )
        self.assertNotIn("hma-13a", r["kept_ids"])

    def test_section_10_legacy_bridge_keeps_eligible(self):
        # Old facts: act + issue + separation-only, no
        # governing_act_confirmed key. The bridge counts the supported
        # act as confirmation, so hma-10 stays eligible.
        r = evaluate_stage2_v7(
            {"judicial_separation"},
            {
                "judicial_separation_act": "hma",
                "judicial_separation_only": True,
            },
        )
        self.assertIn("hma-10", r["kept_ids"])
        self.assertEqual(
            r["dispositions"]["hma-10"]["status"], "eligible"
        )

    def test_section_10_without_act_is_needs_fact_not_kept(self):
        r = evaluate_stage2_v7(
            {"judicial_separation"},
            {"judicial_separation_only": True},
        )
        self.assertNotIn("hma-10", r["kept_ids"])
        self.assertNotIn("sma-23", r["kept_ids"])
        self.assertTrue(
            any("judicial separation (v72)" in g for g in r["gated_out"])
        )

    def test_section_10_conflicting_intents_needs_fact(self):
        r = evaluate_stage2_v7(
            {"judicial_separation", "divorce"},
            {
                "judicial_separation_act": "hma",
                "divorce_asked": True,
                "judicial_separation_only": False,
            },
        )
        self.assertNotIn("hma-10", r["kept_ids"])
        self.assertEqual(
            r["dispositions"]["hma-10"]["status"], "needs_fact"
        )

    def test_double_recovery_guard_only_with_order_details(self):
        base = {
            "claimant_sex": "female",
            "money_fact": True,
            "existing_order": True,
        }
        # No order details: legacy eligible emission stands.
        r0 = evaluate_stage2_v7({"maintenance"}, dict(base))
        self.assertIn("bnss-144", r0["kept_ids"])
        # With order details, same claimant: conditional on disclosure.
        facts = dict(base)
        facts["existing_orders"] = [
            {
                "issuing_statute": "bnss-144",
                "claimant": "wife",
                "period_start": "2024-01-01",
                "period_end": "2024-12-31",
            }
        ]
        facts["new_route_same_claimant"] = True
        facts["new_route_period_start"] = "2024-06-01"
        facts["new_route_period_end"] = "2024-06-30"
        r1 = evaluate_stage2_v7({"maintenance"}, facts)
        self.assertNotIn("bnss-144", r1["kept_ids"])
        self.assertEqual(
            r1["dispositions"]["bnss-144"]["status"], "conditional"
        )
        self.assertIn(
            "overlapping_maintenance_period_disclose_for_adjustment",
            r1["dispositions"]["bnss-144"]["reason_codes"],
        )

    def test_section_1b_classification_refines_sub_routes(self):
        facts = {
            "claimant_sex": "female",
            "money_fact": True,
            "arrears_recovery_asked": True,
            "maintenance_variation_asked": True,
            "existing_orders": [
                {
                    "issuing_statute": "crpc-125",
                    "legacy_order_procedure_verified": False,
                }
            ],
        }
        r = evaluate_stage2_v7({"maintenance"}, facts)
        # Unverified legacy CrPC order: sub-routes need facts, not the
        # blanket conditional.
        self.assertEqual(
            r["dispositions"]["bnss-144-3"]["status"], "needs_fact"
        )
        self.assertEqual(
            r["dispositions"]["bnss-146"]["status"], "needs_fact"
        )
        self.assertIn(
            "legacy_crpc125_order_procedure_unverified",
            r["dispositions"]["bnss-144-3"]["reason_codes"],
        )
        self.assertIsNotNone(
            r["v72"]["dates"]["existing_order_classification"]
        )

    def test_section_1b_without_order_details_keeps_legacy_conditional(self):
        facts = {
            "claimant_sex": "female",
            "money_fact": True,
            "arrears_recovery_asked": True,
        }
        r = evaluate_stage2_v7({"maintenance"}, facts)
        self.assertEqual(
            r["dispositions"]["bnss-144-3"]["status"], "conditional"
        )
        self.assertIsNone(
            r["v72"]["dates"]["existing_order_classification"]
        )

    def test_denied_harm_suppresses_pwdva_18_and_no_safety_escalation(self):
        facts = {
            "claimant_sex": "female",
            "violence": "denied",
            "harm_physical": "denied",
            "harm_sexual": "denied",
            "harm_verbal_emotional": "denied",
            "harm_economic": "denied",
        }
        r = evaluate_stage2_v7({"violence", "residence"}, facts)
        self.assertNotIn("pwdva-18", r["kept_ids"])
        self.assertNotIn("safety", r["escalation_kinds"])
        self.assertEqual(r["v72"]["safety"]["level"], "none")

    def test_safety_guidance_fires_escalation_without_pwdva_18(self):
        # Male claimant + coercive lockout: pwdva-18 is inapplicable
        # (s.2(a)), but the lockout is a current risk, so the safety
        # escalation fires independently of the pwdva-18 disposition.
        # (Stage 1 fact key is coercive_eviction_or_lockout.)
        facts = {
            "claimant_sex": "male",
            "coercive_eviction_or_lockout": True,
        }
        r = evaluate_stage2_v7({"violence"}, facts)
        self.assertNotIn("pwdva-18", r["kept_ids"])
        self.assertIn("safety", r["escalation_kinds"])
        self.assertEqual(r["v72"]["safety"]["level"], "guidance")

    def test_pwdva_routes_recorded_in_result(self):
        facts = {"claimant_sex": "female", "violence": True}
        r = evaluate_stage2_v7({"violence"}, facts)
        routes = r["v72"]["safety"]["routes"]
        self.assertTrue(any(
            route["route"] == "section_12_original" for route in routes
        ))

    def test_gap_dispositions_never_carry_hma(self):
        facts = {
            "governing_regime": "muslim",
            "relief_sought": "divorce",
        }
        r = evaluate_stage2_v7({"divorce"}, facts)
        gap = r["v72"]["gap_dispositions"]
        self.assertTrue(gap)  # at least one gap route fired
        for route_id, disp in gap.items():
            self.assertEqual(disp["hma_ids"], [])
            self.assertFalse(route_id.startswith("hma-"))

    def test_children_routes_recorded_never_kept_without_prose(self):
        # G10X-L04 note: the prose gate is open now (templates exist), so
        # these sections stay out of kept_ids here because none is eligible
        # with these facts (conditional / needs_fact / inapplicable — see
        # lane-04-prose.md), not because of a missing template.
        facts = {
            "custody_claim": True,
            "claimant_sex": "female",
            "child_age_band": "five_or_over",
            "minor_child": True,
            "guardianship_subject": "minor",
        }
        r = evaluate_stage2_v7({"custody"}, facts)
        disp = r["v72"]["dispositions"]
        # GWA s.7 is recorded as a disposition; no new section is kept.
        self.assertIn("gwa-7", disp)
        for sec in (
            "gwa-7", "gwa-9", "gwa-12", "gwa-17", "hmga-1956-s13",
            "pwdva-21", "pwdva-23", "hama-18", "hama-19", "hama-20",
            "hama-21", "hama-22", "mwpsc-4", "mwpsc-5", "mwpsc-9",
            "mwpsc-12",
        ):
            self.assertNotIn(sec, r["kept_ids"])

    def test_evaluate_v72_routes_accepts_issue_sets(self):
        # Stage 2 accepts a set of issue names; the aggregator must too
        # (Lane 05 needs a dict — the module normalises).
        out = evaluate_v72_routes({"custody_claim": True}, {"custody"})
        self.assertIn("gwa-7", out["dispositions"])
        self.assertEqual(out["kept_ids"], [])


if __name__ == "__main__":
    unittest.main()

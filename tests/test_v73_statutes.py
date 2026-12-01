"""Regression tests for scoped v7.3 routes and statutory prerequisites."""

import unittest

from src.laya_v73_statutes import evaluate_v73_expanded
from src.laya_v7_schema import IssueEvidence


class ExpandedRouteTests(unittest.TestCase):
    def assess(self, *, facts=None, signals=None, explicit=None, issues=None, kept=(), v72=None,
               confirmed_hma=None):
        return evaluate_v73_expanded(
            facts=facts or {},
            issues=issues or {},
            stage2_out={"kept_statutory_ids": list(kept), "v72": {"dispositions": v72 or {}}},
            llm_meta={"statutory_signals": signals or {}, "explicit_signals": explicit or {}},
            confirmed_hma=confirmed_hma,
        )

    def test_separate_hma_interim_support_does_not_trigger_pwdva_interim(self):
        facts = {"claimant_sex": "female", "interim_asked": True}
        got = self.assess(facts=facts, kept=("pwdva-18",))
        self.assertNotIn("pwdva-23", got["extra_sections"])
        got = self.assess(facts=facts, kept=("pwdva-18",), signals={"interim_or_ex_parte_dv_asked": True})
        self.assertIn("pwdva-23", got["extra_sections"])

    def test_reported_harm_does_not_create_a_compensation_request(self):
        facts = {"claimant_sex": "female", "harm_physical": True, "harm_verbal_emotional": True}
        got = self.assess(facts=facts, kept=("pwdva-18",))
        self.assertNotIn("pwdva-22", got["extra_sections"])
        got = self.assess(facts={**facts, "dv_injury_comp_asked": True}, kept=("pwdva-18",))
        self.assertIn("pwdva-22", got["extra_sections"])

    def test_temporary_dv_custody_requires_both_the_proceeding_and_a_request(self):
        facts = {"claimant_sex": "female", "custody_claim": True, "minor_child": True}
        signals = {"custody_disputed_or_asked": True}
        got = self.assess(facts=facts, signals=signals, kept=("pwdva-18",),
                          v72={"pwdva-21": {"status": "eligible"}})
        self.assertNotIn("pwdva-21", got["extra_sections"])
        got = self.assess(facts={**facts, "temporary_custody_asked": True,
                                 "pwdva_application_pending": True}, signals=signals, kept=("pwdva-18",))
        self.assertIn("pwdva-21", got["extra_sections"])
        got = self.assess(facts={**facts, "temporary_custody_asked": True},
                          signals={**signals, "pwdva_case_asked_or_pending": True})
        self.assertIn("pwdva-21", got["extra_sections"])
        got = self.assess(facts={**facts, "temporary_custody_asked": True},
                          signals=signals, explicit={"explicit_pwdva12_mention": True})
        self.assertNotIn("pwdva-21", got["extra_sections"])

    def test_divorce_intent_and_regular_support_do_not_establish_interim_case_relief(self):
        facts = {"claimant_sex": "female", "divorce_asked": True}
        signals = {"maintenance_or_financial_support_asked": True}
        got = self.assess(facts=facts, signals=signals, kept=("hma-13",), confirmed_hma=True)
        self.assertNotIn("hma-24", got["extra_sections"])
        got = self.assess(facts={**facts, "proceeding_pending_hma": True, "interim_asked": True},
                          signals=signals, confirmed_hma=True)
        self.assertIn("hma-24", got["extra_sections"])

    def test_hma_custody_uses_the_active_matrimonial_route(self):
        facts = {"custody_claim": True, "minor_child": True, "proceeding_pending_hma": True}
        got = self.assess(facts=facts, kept=("hma-26",), confirmed_hma=True)
        self.assertNotIn("gwa-1890", got["extra_sections"])
        got = self.assess(facts={"minor_child": True},
                          explicit={"explicit_hma26_mention": True}, confirmed_hma=True)
        self.assertNotIn("hma-26", got["extra_sections"])
        self.assertNotIn("gwa-1890", got["extra_sections"])

    def test_denied_maintenance_stays_denied_with_a_stale_support_signal(self):
        got = self.assess(
            facts={"claimant_sex": "female"},
            issues={"maintenance": IssueEvidence(issue="maintenance", intent="denied")},
            signals={"maintenance_or_financial_support_asked": True},
        )
        self.assertNotIn("bnss-144", got["extra_sections"])


if __name__ == "__main__":
    unittest.main()

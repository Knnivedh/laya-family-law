"""Unit tests for LAYA v7.2 Lane 02 — safety / DV / ordinary-maintenance separation.

Pure predicate tests: typed ``FactEvidence`` in, disposition out. CPU only,
no torch, no training, no sealed data. Every paired case (denied /
historical / alleged / likely x physical / sexual / verbal-emotional /
economic) is covered, plus the s.12 / s.26 / s.27 distinction and the
safety-guidance-independent-of-route cases.
"""

from __future__ import annotations

import json
import unittest

from src.laya_v7_schema import FactEvidence
from src.laya_v72_safety import (
    HARM_TYPES,
    HarmState,
    SafetyLevel,
    evaluate_safety,
    pwdva_17_19_dispositions,
    pwdva_18_disposition,
    pwdva_20_disposition,
    pwdva_22_disposition,
    resolve_all_harms,
    resolve_harm,
    resolve_pwdva_route,
    safety_guidance,
)

HARM_KEY = {
    "physical": "harm_physical",
    "sexual": "harm_sexual",
    "verbal_emotional": "harm_verbal_emotional",
    "economic": "harm_economic",
}


def fe(key, status="supported", value=True, modality="present"):
    return FactEvidence(key=key, status=status, value=value, modality_time=modality)


def denied(key):
    return FactEvidence(key=key, status="denied", value=False)


def base_facts(**overrides):
    """Female claimant, current domestic relationship, current shared
    household, monetary loss linked, residence claimed, compensation
    asked — with every harm type DENIED unless overridden."""
    facts: dict = {
        "claimant_sex": fe("claimant_sex", value="female"),
        "claimant_role": fe("claimant_role", value="wife"),
        "domestic_relationship": fe("domestic_relationship", value=True),
        "money_fact": True,
        "monetary_loss_linked": True,
        "residence_claim": True,
        "shared_household_current": True,
        "dv_injury_comp_asked": True,
        "dv_injury": True,
    }
    for harm_type in HARM_TYPES:
        facts[HARM_KEY[harm_type]] = denied(HARM_KEY[harm_type])
    facts.update(overrides)
    return facts


def with_harm(harm_type, state, **overrides):
    """Base facts with one harm type in the given state, others denied."""
    if state == "denied":
        harm_ev = denied(HARM_KEY[harm_type])
    elif state == "historical":
        harm_ev = fe(HARM_KEY[harm_type], modality="past")
    elif state == "alleged":
        harm_ev = fe(HARM_KEY[harm_type], modality="present")
    elif state == "likely":
        # Unknown harm + a risk signal (threat) => LIKELY, never from silence.
        harm_ev = FactEvidence(key=HARM_KEY[harm_type], status="unknown", value=None)
        overrides.setdefault("threat_of_harm", True)
    elif state == "unknown":
        harm_ev = FactEvidence(key=HARM_KEY[harm_type], status="unknown", value=None)
    else:  # pragma: no cover
        raise ValueError(state)
    return base_facts(**{HARM_KEY[harm_type]: harm_ev, **overrides})


class PairedHarmTests(unittest.TestCase):
    def test_denied_harm_per_type_is_not_a_positive_disposition(self):
        for harm_type in HARM_TYPES:
            with self.subTest(harm_type=harm_type):
                facts = with_harm(harm_type, "denied")
                self.assertEqual(resolve_harm(facts, harm_type).state, HarmState.DENIED)
                self.assertEqual(pwdva_18_disposition(facts).status, "inapplicable")
                self.assertEqual(pwdva_20_disposition(facts).status, "inapplicable")
                self.assertEqual(pwdva_22_disposition(facts).status, "inapplicable")

    def test_historical_harm_per_type_is_conditional_for_protection(self):
        for harm_type in HARM_TYPES:
            with self.subTest(harm_type=harm_type):
                facts = with_harm(harm_type, "historical")
                self.assertEqual(resolve_harm(facts, harm_type).state, HarmState.HISTORICAL)
                disp18 = pwdva_18_disposition(facts)
                self.assertEqual(disp18.status, "conditional")
                self.assertIn("current_safety_risk", disp18.missing_facts)
                # Past harm with a linked monetary loss still supports s.20.
                self.assertEqual(pwdva_20_disposition(facts).status, "eligible")
                # ... and s.22 compensation for the past injury.
                self.assertEqual(pwdva_22_disposition(facts).status, "eligible")

    def test_alleged_harm_per_type_supports_protection_and_monetary_relief(self):
        for harm_type in HARM_TYPES:
            with self.subTest(harm_type=harm_type):
                facts = with_harm(harm_type, "alleged")
                self.assertEqual(resolve_harm(facts, harm_type).state, HarmState.ALLEGED)
                self.assertEqual(pwdva_18_disposition(facts).status, "eligible")
                self.assertEqual(pwdva_20_disposition(facts).status, "eligible")
                self.assertEqual(pwdva_22_disposition(facts).status, "eligible")

    def test_likely_harm_per_type_supports_protection_but_not_compensation(self):
        for harm_type in HARM_TYPES:
            with self.subTest(harm_type=harm_type):
                facts = with_harm(harm_type, "likely")
                self.assertEqual(resolve_harm(facts, harm_type).state, HarmState.LIKELY)
                # Likely (current risk, no completed act) supports a
                # protection order but not compensation: no injury is
                # established yet.
                self.assertEqual(pwdva_18_disposition(facts).status, "eligible")
                self.assertEqual(pwdva_22_disposition(facts).status, "needs_fact")

    def test_unknown_harm_with_no_risk_signal_is_needs_fact_not_likely(self):
        for harm_type in HARM_TYPES:
            with self.subTest(harm_type=harm_type):
                facts = with_harm(harm_type, "unknown")
                self.assertEqual(resolve_harm(facts, harm_type).state, HarmState.UNKNOWN)
                self.assertEqual(pwdva_18_disposition(facts).status, "needs_fact")

    def test_conflicting_harm_never_produces_a_positive_disposition(self):
        facts = base_facts(**{
            HARM_KEY["physical"]: FactEvidence(
                key=HARM_KEY["physical"], status="conflicting", value=True),
        })
        self.assertEqual(resolve_harm(facts, "physical").state, HarmState.UNKNOWN)
        self.assertNotEqual(pwdva_18_disposition(facts).status, "eligible")


class DeniedHarmNegativeTests(unittest.TestCase):
    def test_denied_harm_produces_no_urgent_or_dv_disposition(self):
        """Required negative: an express denial of all harm yields no
        urgent status, no PWDVA s.18, and no safety escalation."""
        facts = base_facts()
        assessment = evaluate_safety(facts)
        self.assertEqual(assessment.safety.level, SafetyLevel.NONE)
        self.assertFalse(assessment.safety.urgent)
        self.assertEqual(assessment.safety.message, "")
        for section in ("pwdva-18", "pwdva-20", "pwdva-22"):
            self.assertEqual(assessment.dispositions[section].status, "inapplicable")
        # Residence is a separate question: current shared household +
        # residence claim still supports ss.17/19 without any harm.
        self.assertEqual(assessment.dispositions["pwdva-17"].status, "eligible")
        self.assertEqual(assessment.dispositions["pwdva-19"].status, "eligible")

    def test_denied_harm_with_monetary_blocker_stays_inapplicable_for_s20(self):
        facts = base_facts(pwdva_monetary_basis_blocked=True)
        self.assertEqual(pwdva_20_disposition(facts).status, "inapplicable")
        self.assertIn("pwdva_monetary_basis_blocked_no_qualifying_harm",
                      pwdva_20_disposition(facts).reason_codes)

    def test_specific_danger_survives_a_broad_denial(self):
        """A threat affirmed alongside a broad denial is a current risk:
        safety guidance fires even though the harm facts are denied."""
        facts = base_facts(threat_of_harm=True, urgent_safety_risk=True)
        guidance = safety_guidance(facts)
        self.assertEqual(guidance.level, SafetyLevel.URGENT)
        self.assertTrue(guidance.urgent)
        self.assertIn("emergency", guidance.message)


class UrgentSafetyTests(unittest.TestCase):
    def test_genuine_urgent_scenario_still_gets_safety_guidance(self):
        """Required positive: a genuine urgent scenario receives safety
        guidance even when no legal route is established."""
        facts = with_harm("physical", "alleged", urgent_safety_risk=True)
        guidance = safety_guidance(facts)
        self.assertEqual(guidance.level, SafetyLevel.URGENT)
        self.assertTrue(guidance.urgent)
        self.assertTrue(guidance.message)
        self.assertEqual(pwdva_18_disposition(facts).status, "eligible")

    def test_urgent_guidance_is_independent_of_pwdva_eligibility(self):
        # Male claimant: every PWDVA disposition inapplicable, but an
        # urgent threat still gets URGENT safety guidance.
        facts = with_harm("physical", "alleged", urgent_safety_risk=True)
        facts["claimant_sex"] = fe("claimant_sex", value="male")
        assessment = evaluate_safety(facts)
        for disp in assessment.dispositions.values():
            self.assertEqual(disp.status, "inapplicable")
        self.assertEqual(assessment.safety.level, SafetyLevel.URGENT)
        self.assertTrue(assessment.safety.urgent)

    def test_child_safety_risk_is_urgent_without_any_harm_fact(self):
        facts = base_facts(child_safety_risk=True)
        self.assertEqual(safety_guidance(facts).level, SafetyLevel.URGENT)

    def test_alleged_harm_without_immediate_danger_is_guidance_not_urgent(self):
        facts = with_harm("physical", "alleged")
        guidance = safety_guidance(facts)
        self.assertEqual(guidance.level, SafetyLevel.GUIDANCE)
        self.assertFalse(guidance.urgent)


class EconomicAbuseTests(unittest.TestCase):
    def test_economic_abuse_alone_supports_s20_and_s18(self):
        facts = with_harm("economic", "alleged")
        self.assertEqual(pwdva_20_disposition(facts).status, "eligible")
        self.assertEqual(pwdva_18_disposition(facts).status, "eligible")

    def test_denial_of_physical_harm_does_not_block_economic_abuse_s20(self):
        facts = with_harm("economic", "alleged",
                          pwdva_monetary_basis_blocked=True)
        # The blocker is lifted: a qualifying harm (economic abuse)
        # survives the broad denial.
        self.assertEqual(pwdva_20_disposition(facts).status, "eligible")

    def test_economic_abuse_without_monetary_loss_is_needs_fact_for_s20(self):
        facts = with_harm("economic", "alleged",
                          monetary_loss_linked=False, money_fact=False)
        disp = pwdva_20_disposition(facts)
        self.assertEqual(disp.status, "needs_fact")
        self.assertIn("monetary_loss_linked", disp.missing_facts)

    def test_economic_abuse_alone_is_not_urgent_without_a_threat(self):
        facts = with_harm("economic", "alleged")
        self.assertEqual(safety_guidance(facts).level, SafetyLevel.GUIDANCE)


class FormerRelationshipTests(unittest.TestCase):
    def test_former_relationship_supports_s18_s20_s22(self):
        facts = with_harm("physical", "alleged")
        facts["domestic_relationship"] = denied("domestic_relationship")
        facts["domestic_relationship_former"] = True
        facts["shared_household_current"] = False
        facts["shared_household_former"] = True
        assessment = evaluate_safety(facts)
        self.assertEqual(assessment.relationship.state, "former")
        self.assertEqual(assessment.dispositions["pwdva-18"].status, "eligible")
        self.assertEqual(assessment.dispositions["pwdva-20"].status, "eligible")
        self.assertEqual(assessment.dispositions["pwdva-22"].status, "eligible")

    def test_former_shared_household_residence_needs_human_legal_review(self):
        facts = with_harm("physical", "alleged")
        facts["domestic_relationship"] = denied("domestic_relationship")
        facts["domestic_relationship_former"] = True
        facts["shared_household_current"] = False
        facts["shared_household_former"] = True
        assessment = evaluate_safety(facts)
        for section in ("pwdva-17", "pwdva-19"):
            disp = assessment.dispositions[section]
            self.assertEqual(disp.status, "conditional")
            self.assertIn("former_shared_household_needs_legal_review",
                          disp.reason_codes)
            self.assertIsNone(disp.forum)  # never presented as eligible
        self.assertTrue(assessment.review_required)

    def test_never_shared_household_makes_residence_inapplicable(self):
        facts = with_harm("physical", "alleged")
        facts["shared_household_current"] = False
        facts["shared_household_former"] = False
        disps = pwdva_17_19_dispositions(facts)
        self.assertEqual(disps["pwdva-17"].status, "inapplicable")
        self.assertEqual(disps["pwdva-19"].status, "inapplicable")

    def test_no_domestic_relationship_at_all_blocks_pwdva(self):
        facts = with_harm("physical", "alleged")
        facts["domestic_relationship"] = denied("domestic_relationship")
        assessment = evaluate_safety(facts)
        self.assertEqual(assessment.relationship.state, "none")
        for disp in assessment.dispositions.values():
            self.assertEqual(disp.status, "inapplicable")
        # ... but safety guidance is independent of the relationship.
        self.assertEqual(assessment.safety.level, SafetyLevel.GUIDANCE)

    def test_unknown_relationship_is_needs_fact_never_eligible(self):
        facts = with_harm("physical", "alleged")
        del facts["domestic_relationship"]
        assessment = evaluate_safety(facts)
        self.assertEqual(assessment.relationship.state, "unknown")
        for disp in assessment.dispositions.values():
            self.assertEqual(disp.status, "needs_fact")


class ThirdPartyReportingTests(unittest.TestCase):
    def test_third_party_reporter_gets_no_pwdva_route_but_keeps_safety_guidance(self):
        facts = with_harm("physical", "alleged",
                          third_party_report=True,
                          aggrieved_person_identified=True,
                          threat_of_harm=True)
        assessment = evaluate_safety(facts)
        self.assertTrue(assessment.actor.third_party_report)
        for disp in assessment.dispositions.values():
            self.assertEqual(disp.status, "inapplicable")
        self.assertEqual(assessment.safety.level, SafetyLevel.GUIDANCE)

    def test_third_party_urgent_threat_is_still_urgent(self):
        facts = with_harm("physical", "alleged",
                          third_party_report=True,
                          aggrieved_person_identified=True,
                          urgent_safety_risk=True)
        self.assertEqual(safety_guidance(facts).level, SafetyLevel.URGENT)


class RouteDistinctionTests(unittest.TestCase):
    def _route_by_name(self, facts, name):
        return next(r for r in resolve_pwdva_route(facts) if r.route == name)

    def test_no_pending_proceeding_is_a_section_12_original_application(self):
        facts = with_harm("physical", "alleged",
                          forum_aggrieved_resides=True)
        s12 = self._route_by_name(facts, "section_12_original")
        s26 = self._route_by_name(facts, "section_26_in_other_proceedings")
        s27 = self._route_by_name(facts, "section_27_jurisdiction")
        self.assertEqual(s12.status, "eligible")
        self.assertEqual(s12.forum_authority, "PWDVA ss.12, 27 / JMFC")
        self.assertEqual(s26.status, "inapplicable")
        self.assertEqual(s27.status, "eligible")

    def test_pending_hma_proceeding_routes_via_section_26_not_section_12(self):
        facts = with_harm("physical", "alleged",
                          proceeding_pending_hma=True,
                          forum_respondent_resides=True)
        s12 = self._route_by_name(facts, "section_12_original")
        s26 = self._route_by_name(facts, "section_26_in_other_proceedings")
        self.assertEqual(s26.status, "eligible")
        self.assertEqual(s26.forum_authority, "PWDVA s.26")
        self.assertEqual(s12.status, "conditional")
        self.assertIn("other_proceeding_pending_use_section_26", s12.reasons)

    def test_pending_other_proceeding_also_routes_via_section_26(self):
        facts = with_harm("economic", "alleged",
                          proceeding_pending_other=True)
        s26 = self._route_by_name(facts, "section_26_in_other_proceedings")
        self.assertEqual(s26.status, "eligible")

    def test_unknown_forum_is_needs_fact_for_section_27(self):
        facts = with_harm("physical", "alleged")
        s27 = self._route_by_name(facts, "section_27_jurisdiction")
        self.assertEqual(s27.status, "needs_fact")
        self.assertIn("forum_aggrieved_resides", s27.missing_facts)
        self.assertIn("forum_respondent_resides", s27.missing_facts)
        self.assertIn("forum_cause_arose", s27.missing_facts)

    def test_cause_arose_alone_establishes_section_27_jurisdiction(self):
        facts = with_harm("physical", "alleged", forum_cause_arose=True)
        s27 = self._route_by_name(facts, "section_27_jurisdiction")
        self.assertEqual(s27.status, "eligible")

    def test_male_claimant_has_no_pwdva_route(self):
        facts = with_harm("physical", "alleged")
        facts["claimant_sex"] = fe("claimant_sex", value="male")
        routes = resolve_pwdva_route(facts)
        self.assertEqual(routes[0].status, "inapplicable")
        self.assertEqual(routes[1].status, "inapplicable")


class ContractTests(unittest.TestCase):
    def test_predicates_ignore_raw_text_item_ids_and_dataset_names(self):
        """Stage 2 contract C4: raw strings / IDs in the facts dict must
        not change any disposition."""
        clean = with_harm("physical", "alleged")
        dirty = dict(clean)
        dirty.update({
            "question": "My husband beats me every day, please help urgently",
            "item_id": "brutal-123",
            "dataset": "sealed-bank",
            "ground_truth": ["pwdva-18"],
        })
        self.assertEqual(
            evaluate_safety(clean).to_dict(), evaluate_safety(dirty).to_dict())

    def test_assessment_is_json_serialisable(self):
        assessment = evaluate_safety(with_harm("physical", "alleged"))
        json.dumps(assessment.to_dict())

    def test_resolve_harm_rejects_unknown_harm_type(self):
        with self.assertRaises(ValueError):
            resolve_harm(base_facts(), "financial")

    def test_generic_violence_fact_falls_back_to_physical_harm_only(self):
        facts = base_facts(violence=True)
        for key in HARM_KEY.values():
            del facts[key]
        harms = resolve_all_harms(facts)
        self.assertEqual(harms["physical"].state, HarmState.ALLEGED)
        self.assertEqual(harms["sexual"].state, HarmState.UNKNOWN)
        self.assertEqual(harms["economic"].state, HarmState.UNKNOWN)

    def test_generic_violence_denial_denies_physical_harm(self):
        facts = base_facts(violence=denied("violence"))
        for key in HARM_KEY.values():
            del facts[key]
        self.assertEqual(resolve_harm(facts, "physical").state, HarmState.DENIED)


if __name__ == "__main__":
    unittest.main()

"""Unit tests for Lane 04 (v7.2): SMA matrimonial relief + HMA nullity.

Pure-predicate tests only: typed evidence in, disposition out. No torch,
no GPU, no raw question strings, no sealed data. Run:
    python3 -m unittest tests.test_v72_sma_hma -v
"""

from __future__ import annotations

import unittest

from src.laya_v72_sma_hma import (
    evaluate_v72_sma_hma,
    hma_11_void,
    hma_12_voidable,
    resolve_regime,
    sma_22_restitution,
    sma_23_judicial_separation,
    sma_24_void,
    sma_25_voidable,
    sma_27_divorce,
    sma_27a_alternate_relief,
    sma_28_mutual_consent,
    sma_31_forum,
    sma_36_alimony_pendente_lite,
    sma_37_permanent_alimony,
    sma_38_custody,
)


def sma_facts(**extra):
    facts = {"governing_act": "sma"}
    facts.update(extra)
    return facts


def hma_facts(**extra):
    facts = {"governing_act": "hma"}
    facts.update(extra)
    return facts


class RegimeTests(unittest.TestCase):
    def test_explicit_sma_declaration_resolves(self):
        self.assertEqual(resolve_regime({"governing_act": "sma"}), "sma")
        self.assertEqual(resolve_regime({"marriage_solemnized_under_sma": True}), "sma")
        self.assertEqual(resolve_regime({"marriage_registered_under_sma": True}), "sma")

    def test_explicit_hma_declaration_resolves(self):
        self.assertEqual(resolve_regime({"governing_act": "hma"}), "hma")
        self.assertEqual(resolve_regime({"marriage_solemnized_under_hma": True}), "hma")

    def test_conflicting_regime_evidence_is_conflict(self):
        self.assertEqual(
            resolve_regime({"governing_act": "sma", "marriage_solemnized_under_hma": True}),
            "conflict",
        )
        self.assertEqual(
            resolve_regime({"marriage_solemnized_under_sma": True,
                            "marriage_solemnized_under_hma": True}),
            "conflict",
        )

    def test_ceremony_name_or_residence_never_establish_regime(self):
        # The regime rule: one ceremony, a name, or a state of residence
        # must NEVER establish the marriage regime by itself.
        only_signals = {
            "ceremony_type": "hindu ceremony",
            "ceremony_name": "vivaha",
            "spouse_name": "Anita Sharma",
            "state_of_residence": "Karnataka",
            "place_of_residence": "Bengaluru",
        }
        self.assertEqual(resolve_regime(only_signals), "unknown")
        for name in ("hindu ceremony", "nikah", "church wedding", "sikh ceremony"):
            with self.subTest(ceremony=name):
                self.assertEqual(resolve_regime({"ceremony_type": name}), "unknown")

    def test_regime_signals_alone_yield_no_eligible_disposition(self):
        facts = {
            "ceremony_type": "hindu ceremony",
            "spouse_name": "Anita Sharma",
            "state_of_residence": "Karnataka",
            "divorce_asked": True,
            "ground_cruelty": True,
            "restitution_asked": True,
            "withdrawn_without_reasonable_excuse": True,
            "nullity_asked": True,
            "spouse_living_at_marriage": True,
        }
        result = evaluate_v72_sma_hma(facts, {"divorce", "restitution", "nullity"})
        self.assertEqual(result["regime"], "unknown")
        self.assertEqual(result["kept_ids"], [])
        for disp in result["dispositions"].values():
            self.assertNotEqual(disp["status"], "eligible")
        for disp in result["staged_dispositions"].values():
            self.assertNotEqual(disp["status"], "eligible")


class SmaRestitutionAndSeparationTests(unittest.TestCase):
    def test_sma22_eligible_on_withdrawal_without_reasonable_excuse(self):
        d = sma_22_restitution(
            sma_facts(restitution_asked=True, withdrawn_without_reasonable_excuse=True),
            {"restitution"})
        self.assertEqual(d.status, "eligible")
        self.assertEqual(d.section_id, "sma-22")
        self.assertIn("District Court", d.forum)

    def test_sma22_barred_by_reasonable_excuse(self):
        d = sma_22_restitution(
            sma_facts(restitution_asked=True, withdrawn_without_reasonable_excuse=True,
                      reasonable_excuse_for_withdrawal=True),
            {"restitution"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma22_conditional_when_withdrawal_facts_unknown(self):
        d = sma_22_restitution(sma_facts(restitution_asked=True), {"restitution"})
        self.assertEqual(d.status, "conditional")
        self.assertIn("withdrawn_without_reasonable_excuse", d.missing_facts)

    def test_sma22_inapplicable_under_hma(self):
        d = sma_22_restitution(
            hma_facts(restitution_asked=True, withdrawn_without_reasonable_excuse=True),
            {"restitution"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma23_eligible_on_s27_ground(self):
        d = sma_23_judicial_separation(
            sma_facts(judicial_separation_asked=True, ground_adultery=True),
            {"judicial_separation"})
        self.assertEqual(d.status, "eligible")

    def test_sma23_eligible_on_rcr_non_compliance(self):
        d = sma_23_judicial_separation(
            sma_facts(judicial_separation_asked=True, rcr_decree_non_compliance=True),
            {"judicial_separation"})
        self.assertEqual(d.status, "eligible")

    def test_sma23_conditional_with_no_ground(self):
        d = sma_23_judicial_separation(
            sma_facts(judicial_separation_asked=True), {"judicial_separation"})
        self.assertEqual(d.status, "conditional")

    def test_sma23_inapplicable_under_hma(self):
        d = sma_23_judicial_separation(
            hma_facts(judicial_separation_asked=True, ground_cruelty=True),
            {"judicial_separation"})
        self.assertEqual(d.status, "inapplicable")


class SmaNullityTests(unittest.TestCase):
    def test_sma24_eligible_spouse_living(self):
        d = sma_24_void(sma_facts(nullity_asked=True, spouse_living_at_marriage=True),
                         {"nullity"})
        self.assertEqual(d.status, "eligible")

    def test_sma24_eligible_impotence_both_times(self):
        d = sma_24_void(sma_facts(nullity_asked=True, impotence_at_marriage=True,
                                  impotence_at_institution=True), {"nullity"})
        self.assertEqual(d.status, "eligible")

    def test_sma24_conditional_impotence_at_institution_unproved(self):
        d = sma_24_void(sma_facts(nullity_asked=True, impotence_at_marriage=True),
                         {"nullity"})
        self.assertEqual(d.status, "conditional")

    def test_sma24_custom_permits_prohibited_relationship(self):
        d = sma_24_void(sma_facts(nullity_asked=True, prohibited_relationship=True,
                                  custom_permits_prohibited_relationship=True),
                         {"nullity"})
        self.assertEqual(d.status, "conditional")

    def test_sma24_excluded_for_chapter_iii_registered_marriage(self):
        d = sma_24_void(sma_facts(nullity_asked=True, spouse_living_at_marriage=True,
                                  marriage_registered_chapter_iii=True), {"nullity"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma24_conditional_no_void_condition(self):
        d = sma_24_void(sma_facts(nullity_asked=True), {"nullity"})
        self.assertEqual(d.status, "conditional")

    def test_sma25_eligible_wilful_refusal(self):
        d = sma_25_voidable(sma_facts(nullity_asked=True,
                                      non_consummation_wilful_refusal=True), {"nullity"})
        self.assertEqual(d.status, "eligible")

    def test_sma25_pregnancy_conditional_until_provisos_proved(self):
        d = sma_25_voidable(sma_facts(nullity_asked=True, pregnant_by_other_at_marriage=True),
                            {"nullity"})
        self.assertEqual(d.status, "conditional")
        d2 = sma_25_voidable(sma_facts(
            nullity_asked=True, pregnant_by_other_at_marriage=True,
            petitioner_ignorant_of_pregnancy_at_marriage=True,
            proceedings_within_one_year_of_marriage=True), {"nullity"})
        self.assertEqual(d2.status, "eligible")

    def test_sma25_pregnancy_barred_when_petitioner_knew(self):
        d = sma_25_voidable(sma_facts(nullity_asked=True, pregnant_by_other_at_marriage=True,
                                      petitioner_knew_pregnancy_at_marriage=True),
                            {"nullity"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma25_coercion_time_barred(self):
        d = sma_25_voidable(sma_facts(nullity_asked=True, consent_by_coercion_or_fraud=True,
                                      voidable_time_limit_expired=True), {"nullity"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma25_lived_together_after_knowledge_bars(self):
        d = sma_25_voidable(sma_facts(nullity_asked=True, consent_by_coercion_or_fraud=True,
                                      lived_together_after_knowledge_free_consent=True),
                            {"nullity"})
        self.assertEqual(d.status, "inapplicable")


class SmaDivorceTests(unittest.TestCase):
    def test_sma27_eligible_cruelty(self):
        d = sma_27_divorce(sma_facts(divorce_asked=True, ground_cruelty=True), {"divorce"})
        self.assertEqual(d.status, "eligible")

    def test_sma27_eligible_desertion_two_years(self):
        d = sma_27_divorce(sma_facts(divorce_asked=True, ground_desertion_two_years=True),
                           {"divorce"})
        self.assertEqual(d.status, "eligible")

    def test_sma27_eligible_breakdown_after_separation_decree(self):
        d = sma_27_divorce(sma_facts(
            divorce_asked=True,
            ground_no_cohabitation_after_separation_decree_one_year=True), {"divorce"})
        self.assertEqual(d.status, "eligible")

    def test_sma27_eligible_wife_only_ground(self):
        d = sma_27_divorce(sma_facts(divorce_asked=True, claimant_sex="female",
                                     ground_wife_husband_sexual_offence=True), {"divorce"})
        self.assertEqual(d.status, "eligible")

    def test_sma27_conditional_no_ground(self):
        d = sma_27_divorce(sma_facts(divorce_asked=True), {"divorce"})
        self.assertEqual(d.status, "conditional")

    def test_sma27_s29_bar_within_one_year_without_leave(self):
        d = sma_27_divorce(sma_facts(divorce_asked=True, ground_cruelty=True,
                                     marriage_less_than_one_year=True), {"divorce"})
        self.assertEqual(d.status, "conditional")
        self.assertIn("court_leave_exceptional_hardship", d.missing_facts)
        d2 = sma_27_divorce(sma_facts(divorce_asked=True, ground_cruelty=True,
                                      marriage_less_than_one_year=True,
                                      court_leave_exceptional_hardship=False), {"divorce"})
        self.assertEqual(d2.status, "inapplicable")

    def test_sma27_s29_leave_allows_early_petition(self):
        d = sma_27_divorce(sma_facts(divorce_asked=True, ground_cruelty=True,
                                     marriage_less_than_one_year=True,
                                     court_leave_exceptional_hardship=True), {"divorce"})
        self.assertEqual(d.status, "eligible")

    def test_sma27_mutual_consent_belongs_to_s28(self):
        d = sma_27_divorce(sma_facts(divorce_asked=True, mutual_consent=True,
                                     ground_cruelty=True), {"divorce"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma27_inapplicable_under_hma(self):
        d = sma_27_divorce(hma_facts(divorce_asked=True, ground_cruelty=True), {"divorce"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma27a_is_conditional_only_never_eligible(self):
        d = sma_27a_alternate_relief(
            sma_facts(divorce_asked=True, ground_cruelty=True), {"divorce"})
        self.assertEqual(d.status, "conditional")
        self.assertIn("court_considers_alternate_relief_just", d.missing_facts)

    def test_sma27a_excluded_for_not_heard_alive_ground_only(self):
        d = sma_27a_alternate_relief(
            sma_facts(divorce_asked=True, ground_not_heard_alive_seven_years=True),
            {"divorce"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma27a_inapplicable_under_hma(self):
        d = sma_27a_alternate_relief(
            hma_facts(divorce_asked=True, ground_cruelty=True), {"divorce"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma28_eligible_mutual_consent(self):
        d = sma_28_mutual_consent(sma_facts(
            divorce_asked=True, mutual_consent=True,
            living_separately_one_year_or_more=True,
            unable_to_live_together=True,
            mutual_agreement_to_dissolve=True), {"divorce"})
        self.assertEqual(d.status, "eligible")

    def test_sma28_conditional_without_separation_year(self):
        d = sma_28_mutual_consent(sma_facts(
            divorce_asked=True, mutual_consent=True,
            unable_to_live_together=True,
            mutual_agreement_to_dissolve=True), {"divorce"})
        self.assertEqual(d.status, "conditional")
        self.assertIn("living_separately_one_year_or_more", d.missing_facts)

    def test_sma28_inapplicable_without_mutual_consent(self):
        d = sma_28_mutual_consent(sma_facts(divorce_asked=True, ground_cruelty=True),
                                  {"divorce"})
        self.assertEqual(d.status, "inapplicable")


class SmaForumTests(unittest.TestCase):
    def test_sma31_eligible_on_solemnization_limb(self):
        r = sma_31_forum(sma_facts(marriage_solemnized_in_district=True))
        self.assertEqual(r["status"], "eligible")
        self.assertIn("s31_1_i_marriage_solemnized", r["basis"])

    def test_sma31_eligible_on_wife_petitioner_limb(self):
        r = sma_31_forum(sma_facts(wife_petitioner_resides_in_district=True))
        self.assertEqual(r["status"], "eligible")
        self.assertIn("s31_1_iiia_wife_petitioner_resides", r["basis"])

    def test_sma31_needs_fact_with_no_limb(self):
        r = sma_31_forum(sma_facts())
        self.assertEqual(r["status"], "needs_fact")
        self.assertIn("s31_forum_limb", r["missing_facts"])

    def test_sma31_inapplicable_under_hma(self):
        r = sma_31_forum(hma_facts(marriage_solemnized_in_district=True))
        self.assertEqual(r["status"], "inapplicable")


class SmaStagedTests(unittest.TestCase):
    def test_sma36_eligible_wife_no_income_in_proceeding(self):
        d = sma_36_alimony_pendente_lite(sma_facts(
            maintenance_asked=True, claimant_sex="female",
            sma_proceeding_pending=True, wife_no_independent_income=True),
            {"maintenance"})
        self.assertEqual(d.status, "eligible")

    def test_sma36_male_claimant_inapplicable_wife_only(self):
        d = sma_36_alimony_pendente_lite(sma_facts(
            maintenance_asked=True, claimant_sex="male",
            sma_proceeding_pending=True, wife_no_independent_income=True),
            {"maintenance"})
        self.assertEqual(d.status, "inapplicable")

    def test_sma36_conditional_without_pending_proceeding(self):
        d = sma_36_alimony_pendente_lite(sma_facts(
            maintenance_asked=True, claimant_sex="female",
            wife_no_independent_income=True), {"maintenance"})
        self.assertEqual(d.status, "conditional")

    def test_sma37_eligible_on_decree(self):
        d = sma_37_permanent_alimony(sma_facts(
            maintenance_asked=True, claimant_sex="female", sma_decree_passed=True),
            {"maintenance"})
        self.assertEqual(d.status, "eligible")

    def test_sma37_conditional_without_decree(self):
        d = sma_37_permanent_alimony(sma_facts(
            maintenance_asked=True, claimant_sex="female"), {"maintenance"})
        self.assertEqual(d.status, "conditional")

    def test_sma38_eligible_minor_child_in_proceeding(self):
        d = sma_38_custody(sma_facts(
            custody_asked=True, sma_proceeding_pending=True, minor_child=True),
            {"custody"})
        self.assertEqual(d.status, "eligible")

    def test_sma38_conditional_minor_unknown(self):
        d = sma_38_custody(sma_facts(
            custody_asked=True, sma_proceeding_pending=True), {"custody"})
        self.assertEqual(d.status, "conditional")


class HmaNullityTests(unittest.TestCase):
    def test_hma11_eligible_bigamy(self):
        d = hma_11_void(hma_facts(nullity_asked=True, spouse_living_at_marriage=True),
                        {"nullity"})
        self.assertEqual(d.status, "eligible")

    def test_hma11_eligible_sapinda(self):
        d = hma_11_void(hma_facts(nullity_asked=True, sapinda_relationship=True),
                        {"nullity"})
        self.assertEqual(d.status, "eligible")

    def test_hma11_conditional_no_void_condition(self):
        d = hma_11_void(hma_facts(nullity_asked=True), {"nullity"})
        self.assertEqual(d.status, "conditional")

    def test_hma11_inapplicable_under_sma(self):
        d = hma_11_void(sma_facts(nullity_asked=True, spouse_living_at_marriage=True),
                        {"nullity"})
        self.assertEqual(d.status, "inapplicable")

    def test_hma12_eligible_impotence(self):
        d = hma_12_voidable(hma_facts(nullity_asked=True, impotence_at_marriage=True,
                                      impotence_at_institution=True), {"nullity"})
        self.assertEqual(d.status, "eligible")

    def test_hma12_eligible_mental_disorder(self):
        d = hma_12_voidable(hma_facts(nullity_asked=True, mental_disorder_at_marriage=True),
                            {"nullity"})
        self.assertEqual(d.status, "eligible")

    def test_hma12_force_fraud_eligible_with_provisos(self):
        d = hma_12_voidable(hma_facts(
            nullity_asked=True, consent_by_coercion_or_fraud=True,
            proceedings_within_one_year_after_coercion_or_discovery=True), {"nullity"})
        self.assertEqual(d.status, "eligible")

    def test_hma12_force_fraud_time_barred(self):
        d = hma_12_voidable(hma_facts(
            nullity_asked=True, consent_by_coercion_or_fraud=True,
            voidable_time_limit_expired=True), {"nullity"})
        self.assertEqual(d.status, "inapplicable")

    def test_hma12_pregnancy_eligible_with_provisos(self):
        d = hma_12_voidable(hma_facts(
            nullity_asked=True, pregnant_by_other_at_marriage=True,
            petitioner_ignorant_of_pregnancy_at_marriage=True,
            proceedings_within_one_year_of_marriage=True), {"nullity"})
        self.assertEqual(d.status, "eligible")

    def test_hma12_inapplicable_under_sma(self):
        d = hma_12_voidable(sma_facts(nullity_asked=True, impotence_at_marriage=True,
                                      impotence_at_institution=True), {"nullity"})
        self.assertEqual(d.status, "inapplicable")


class AggregatorTests(unittest.TestCase):
    def test_sma_case_never_routes_to_hma_disposition(self):
        result = evaluate_v72_sma_hma(
            sma_facts(divorce_asked=True, ground_cruelty=True,
                      nullity_asked=True, spouse_living_at_marriage=True,
                      marriage_solemnized_in_district=True),
            {"divorce", "nullity"})
        self.assertEqual(result["regime"], "sma")
        self.assertIn("sma-27", result["kept_ids"])
        self.assertIn("sma-24", result["kept_ids"])
        # No HMA disposition is eligible, and no HMA id is kept: the
        # dispositions dict lists every predicate (other-regime ones as
        # inapplicable), so the routing check is on status, not presence.
        for sec_id, disp in result["dispositions"].items():
            if sec_id.startswith("hma-"):
                self.assertNotEqual(disp["status"], "eligible", sec_id)
        for sec_id in result["kept_ids"]:
            self.assertTrue(sec_id.startswith("sma-"), sec_id)
        self.assertEqual(result["forum"]["status"], "eligible")

    def test_hma_case_never_routes_to_sma_disposition(self):
        result = evaluate_v72_sma_hma(
            hma_facts(nullity_asked=True, spouse_living_at_marriage=True), {"nullity"})
        self.assertEqual(result["regime"], "hma")
        self.assertEqual(result["kept_ids"], ["hma-11"])
        for sec_id, disp in result["dispositions"].items():
            if sec_id.startswith("sma-"):
                self.assertNotEqual(disp["status"], "eligible", sec_id)

    def test_unknown_regime_keeps_nothing(self):
        result = evaluate_v72_sma_hma(
            {"divorce_asked": True, "ground_cruelty": True}, {"divorce"})
        self.assertEqual(result["regime"], "unknown")
        self.assertEqual(result["kept_ids"], [])
        self.assertEqual(result["dispositions"]["sma-27"]["status"], "needs_fact")

    def test_other_regime_keeps_nothing(self):
        result = evaluate_v72_sma_hma(
            {"governing_act": "other", "divorce_asked": True, "ground_cruelty": True},
            {"divorce"})
        self.assertEqual(result["regime"], "other")
        self.assertEqual(result["kept_ids"], [])

    def test_staged_36_38_never_in_kept_ids(self):
        result = evaluate_v72_sma_hma(sma_facts(
            maintenance_asked=True, claimant_sex="female",
            sma_proceeding_pending=True, wife_no_independent_income=True,
            sma_decree_passed=True, custody_asked=True, minor_child=True),
            {"maintenance", "custody"})
        self.assertEqual(result["staged_dispositions"]["sma-36"]["status"], "eligible")
        self.assertEqual(result["staged_dispositions"]["sma-37"]["status"], "eligible")
        self.assertEqual(result["staged_dispositions"]["sma-38"]["status"], "eligible")
        self.assertEqual(result["kept_ids"], [])

    def test_conflicting_divorce_and_separation_downgrade(self):
        result = evaluate_v72_sma_hma(sma_facts(
            divorce_asked=True, judicial_separation_asked=True, ground_cruelty=True),
            {"divorce", "judicial_separation"})
        self.assertEqual(result["kept_ids"], [])
        self.assertEqual(result["dispositions"]["sma-27"]["status"], "conditional")
        self.assertEqual(result["dispositions"]["sma-23"]["status"], "conditional")
        self.assertTrue(result["gated_out"])

    def test_no_relief_asked_keeps_nothing(self):
        result = evaluate_v72_sma_hma(sma_facts(), set())
        self.assertEqual(result["kept_ids"], [])


if __name__ == "__main__":
    unittest.main()

"""Unit tests for LAYA v7.2 Lane 05 — children & financial support.

Pure predicate tests: typed evidence in, disposition out. No torch,
no GPU, no network, no test banks, no sealed data.

Run from the repo root:  python3 -m pytest tests/test_v72_children.py -q
(or: python3 -m unittest tests.test_v72_children -v)
"""

import unittest

from src.laya_v72_children import (
    SECTION_IDS,
    evaluate_v72_children,
    gwa_section_7,
    gwa_section_9,
    gwa_section_12,
    gwa_section_17,
    hama_section_18,
    hama_section_19,
    hama_section_20,
    hama_section_21,
    hama_section_22,
    hmga_gate,
    hmga_section_6,
    hmga_section_13,
    mwpsc_section_4,
    mwpsc_section_5,
    mwpsc_section_9,
    mwpsc_section_12,
    pwdva_section_21,
    pwdva_section_23,
)
from src.laya_v7_schema import FactEvidence, IssueEvidence


def F(key, status="supported", value=True):
    return FactEvidence(key=key, status=status, value=value)


def facts(*pairs):
    """Build a facts dict from (key, value) pairs; plain bools/strings pass through."""
    out = {}
    for key, value in pairs:
        out[key] = value
    return out


def denied_issue(name):
    return {name: IssueEvidence(issue=name, intent="denied")}


MINOR = ("minor_child", True)
CUSTODY_ASK = ("custody_claim", True)
GWA_ASK = ("guardianship_asked", True)
WELFARE = ("welfare_assessment", True)
HMGA_OK = ("hmga_applicable", True)
HINDU_REGIME = ("governing_regime", "hindu")
HAMA_OK = (("hama_applicable", True), ("claimant_hindu", True))


class GwaTests(unittest.TestCase):
    def test_s7_person_vs_property_distinguished(self):
        base = facts(MINOR, GWA_ASK, WELFARE)
        person = gwa_section_7({**base, "guardianship_subject": "person"})
        prop = gwa_section_7({**base, "guardianship_subject": "property"})
        both = gwa_section_7({**base, "guardianship_subject": "both"})
        self.assertEqual(person.status, "eligible")
        self.assertEqual(person.reason_codes, ["gwa_s7_guardian_of_person"])
        self.assertEqual(prop.status, "eligible")
        self.assertEqual(prop.reason_codes, ["gwa_s7_guardian_of_property"])
        self.assertEqual(both.reason_codes, ["gwa_s7_guardian_of_person_and_property"])

    def test_s7_unknown_subject_is_conditional_not_eligible(self):
        d = gwa_section_7(facts(MINOR, GWA_ASK, WELFARE))
        self.assertEqual(d.status, "conditional")
        self.assertIn("guardianship_subject", d.missing_facts)

    def test_s7_missing_welfare_is_conditional(self):
        d = gwa_section_7(facts(MINOR, GWA_ASK, ("guardianship_subject", "person")))
        self.assertEqual(d.status, "conditional")
        self.assertIn("welfare_assessment", d.missing_facts)

    def test_s7_no_minor_inapplicable(self):
        d = gwa_section_7(facts(GWA_ASK, WELFARE, ("guardianship_subject", "person")))
        self.assertEqual(d.status, "inapplicable")

    def test_s7_custody_claim_alone_can_trigger(self):
        d = gwa_section_7(facts(MINOR, CUSTODY_ASK, WELFARE,
                                ("guardianship_subject", "person")))
        self.assertEqual(d.status, "eligible")

    def test_s9_known_residence_eligible_unknown_needs_fact(self):
        ok = gwa_section_9(facts(MINOR, GWA_ASK, ("minor_ordinary_residence_known", True)))
        self.assertEqual(ok.status, "eligible")
        self.assertEqual(ok.forum, "District Court")
        unknown = gwa_section_9(facts(MINOR, GWA_ASK))
        self.assertEqual(unknown.status, "needs_fact")
        self.assertIn("minor_ordinary_residence_known", unknown.missing_facts)

    def test_s12_pending_application_and_risk_eligible(self):
        d = gwa_section_12(facts(MINOR, ("interim_protection_needed", True),
                                 ("gwa_application_pending", True)))
        self.assertEqual(d.status, "eligible")

    def test_s12_no_pending_application_conditional(self):
        d = gwa_section_12(facts(MINOR, ("interim_protection_needed", True)))
        self.assertEqual(d.status, "conditional")
        self.assertIn("gwa_application_pending", d.missing_facts)

    def test_s12_no_risk_inapplicable(self):
        d = gwa_section_12(facts(MINOR, ("gwa_application_pending", True)))
        self.assertEqual(d.status, "inapplicable")

    def test_s17_welfare_present_eligible_absent_conditional(self):
        ok = gwa_section_17(facts(MINOR, GWA_ASK, WELFARE))
        self.assertEqual(ok.status, "eligible")
        self.assertIn("welfare-principle", ok.applied_principles)
        missing = gwa_section_17(facts(MINOR, GWA_ASK))
        self.assertEqual(missing.status, "conditional")
        self.assertIn("welfare_assessment", missing.missing_facts)


class HmgaGateTests(unittest.TestCase):
    def test_gate_applicable_hindu(self):
        self.assertEqual(hmga_gate(facts(HMGA_OK, HINDU_REGIME))[0], "applicable")

    def test_gate_denied_applicability(self):
        verdict, reason = hmga_gate(facts(("hmga_applicable", F("hmga_applicable", "denied", False))))
        self.assertEqual(verdict, "inapplicable")
        self.assertEqual(reason, "hmga_gate_applicability_denied")

    def test_gate_never_by_analogy_muslim_regime(self):
        # Even with hmga_applicable supported, a Muslim regime gates out.
        for regime in ("muslim", "christian", "parsi", "sma"):
            with self.subTest(regime=regime):
                verdict, reason = hmga_gate(
                    facts(HMGA_OK, ("governing_regime", regime)))
                self.assertEqual(verdict, "inapplicable")
                self.assertEqual(reason, "hmga_gate_other_regime_never_by_analogy")

    def test_gate_unknown_needs_fact(self):
        self.assertEqual(hmga_gate(facts())[0], "needs_fact")

    def test_s6_under_five_mother_custody(self):
        d = hmga_section_6(facts(MINOR, HMGA_OK, HINDU_REGIME,
                                 ("natural_guardian_claim", True),
                                 ("child_age_band", "under_five")))
        self.assertEqual(d.status, "eligible")
        self.assertEqual(d.reason_codes, ["hmga_s6_mother_custody_under_five"])

    def test_s6_five_or_over_natural_guardian(self):
        d = hmga_section_6(facts(MINOR, HMGA_OK, HINDU_REGIME,
                                 ("natural_guardian_claim", True),
                                 ("child_age_band", "five_or_over")))
        self.assertEqual(d.status, "eligible")
        self.assertEqual(d.reason_codes, ["hmga_s6_natural_guardian_father_then_mother"])

    def test_s6_unknown_age_conditional(self):
        d = hmga_section_6(facts(MINOR, HMGA_OK, HINDU_REGIME,
                                 ("natural_guardian_claim", True)))
        self.assertEqual(d.status, "conditional")
        self.assertIn("child_age_band", d.missing_facts)

    def test_s6_gated_out_by_regime(self):
        d = hmga_section_6(facts(MINOR, HMGA_OK, ("governing_regime", "muslim"),
                                 ("natural_guardian_claim", True),
                                 ("child_age_band", "under_five")))
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("hmga_gate_other_regime_never_by_analogy", d.reason_codes)

    def test_s6_gate_unknown_needs_fact(self):
        d = hmga_section_6(facts(MINOR, ("natural_guardian_claim", True)))
        self.assertEqual(d.status, "needs_fact")

    def test_s13_welfare_companion_gated(self):
        ok = hmga_section_13(facts(MINOR, HMGA_OK, HINDU_REGIME, WELFARE))
        self.assertEqual(ok.status, "eligible")
        gated = hmga_section_13(facts(MINOR, HMGA_OK, ("governing_regime", "sma"), WELFARE))
        self.assertEqual(gated.status, "inapplicable")
        no_welfare = hmga_section_13(facts(MINOR, HMGA_OK, HINDU_REGIME))
        self.assertEqual(no_welfare.status, "conditional")


class PwdvaTests(unittest.TestCase):
    def base(self, *pairs):
        f = facts(("claimant_sex", "female"), ("domestic_relationship", True),
                  MINOR, ("pwdva_application_pending", True))
        f.update(dict(pairs))
        return f

    def test_s21_temporary_custody_eligible_when_pending(self):
        d = pwdva_section_21(self.base(("temporary_custody_asked", True)))
        self.assertEqual(d.status, "eligible")
        self.assertEqual(d.forum, "Magistrate")

    def test_s21_custody_claim_alone_suffices_as_ask(self):
        d = pwdva_section_21(self.base(CUSTODY_ASK))
        self.assertEqual(d.status, "eligible")

    def test_s21_male_claimant_inapplicable(self):
        d = pwdva_section_21(self.base(("claimant_sex", "male"),
                                       ("temporary_custody_asked", True)))
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("pwdva_s2a_eligibility_failed", d.reason_codes)

    def test_s21_no_pending_application_conditional(self):
        f = self.base(("temporary_custody_asked", True))
        del f["pwdva_application_pending"]
        d = pwdva_section_21(f)
        self.assertEqual(d.status, "conditional")
        self.assertIn("pwdva_application_pending", d.missing_facts)

    def test_s21_no_custody_ask_inapplicable(self):
        d = pwdva_section_21(self.base())
        self.assertEqual(d.status, "inapplicable")

    def test_s21_no_domestic_relationship_inapplicable(self):
        d = pwdva_section_21(self.base(("domestic_relationship",
                                        F("domestic_relationship", "denied", False)),
                                       ("temporary_custody_asked", True)))
        self.assertEqual(d.status, "inapplicable")

    def test_s23_interim_eligible_on_prima_facie_dv(self):
        d = pwdva_section_23(facts(("claimant_sex", "female"),
                                   ("domestic_relationship", True),
                                   ("domestic_violence_prima_facie", True),
                                   ("interim_asked", True)))
        self.assertEqual(d.status, "eligible")
        self.assertEqual(d.reason_codes, ["pwdva_s23_interim_order_prima_facie_dv"])

    def test_s23_ex_parte_posture_distinguished(self):
        d = pwdva_section_23(facts(("claimant_sex", "female"),
                                   ("domestic_relationship", True),
                                   ("violence", True),
                                   ("interim_asked", True),
                                   ("ex_parte_posture", True)))
        self.assertEqual(d.status, "eligible")
        self.assertEqual(d.reason_codes, ["pwdva_s23_ex_parte_order_prima_facie_dv"])

    def test_s23_no_prima_facie_dv_inapplicable(self):
        d = pwdva_section_23(facts(("claimant_sex", "female"),
                                   ("domestic_relationship", True),
                                   ("interim_asked", True)))
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("pwdva_s23_no_prima_facie_dv", d.reason_codes)

    def test_s23_male_claimant_inapplicable(self):
        d = pwdva_section_23(facts(("claimant_sex", "male"),
                                   ("domestic_relationship", True),
                                   ("violence", True),
                                   ("interim_asked", True)))
        self.assertEqual(d.status, "inapplicable")


class HamaTests(unittest.TestCase):
    def test_s20_minor_child_eligible(self):
        d = hama_section_20(facts(*HAMA_OK, MINOR,
                                  ("child_maintenance_asked", True),
                                  ("respondent_is_parent", True)))
        self.assertEqual(d.status, "eligible")
        self.assertEqual(d.reason_codes, ["hama_s20_minor_child_from_parent"])

    def test_s20_adult_child_inapplicable(self):
        d = hama_section_20(facts(*HAMA_OK,
                                  ("child_maintenance_asked", True),
                                  ("minor_child", F("minor_child", "denied", False)),
                                  ("respondent_is_parent", True)))
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("hama_s20_child_not_minor", d.reason_codes)

    def test_s20_aged_parent_unable_eligible(self):
        d = hama_section_20(facts(*HAMA_OK,
                                  ("aged_parent_maintenance_asked", True),
                                  ("claimant_unable_to_maintain_self", True)))
        self.assertEqual(d.status, "eligible")

    def test_s20_aged_parent_means_unknown_conditional(self):
        d = hama_section_20(facts(*HAMA_OK, ("aged_parent_maintenance_asked", True)))
        self.assertEqual(d.status, "conditional")
        self.assertIn("claimant_unable_to_maintain_self", d.missing_facts)

    def test_s20_unmarried_daughter_unable_eligible(self):
        d = hama_section_20(facts(*HAMA_OK,
                                  ("unmarried_daughter_maintenance_asked", True),
                                  ("claimant_unable_to_maintain_self", True)))
        self.assertEqual(d.status, "eligible")

    def test_s20_non_hindu_claimant_inapplicable(self):
        d = hama_section_20(facts(("hama_applicable", True),
                                  ("claimant_hindu", F("claimant_hindu", "denied", False)),
                                  MINOR, ("child_maintenance_asked", True),
                                  ("respondent_is_parent", True)))
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("hama_gate_claimant_not_hindu", d.reason_codes)

    def test_s20_gate_unknown_needs_fact(self):
        d = hama_section_20(facts(MINOR, ("child_maintenance_asked", True)))
        self.assertEqual(d.status, "needs_fact")

    def test_s21_dependant_category_eligible(self):
        for category in ("father", "mother", "widow", "minor_son",
                         "unmarried_daughter", "widowed_daughter", "sons_widow",
                         "minor_illegitimate_son", "illegitimate_daughter"):
            with self.subTest(category=category):
                d = hama_section_21(facts(("deceased_hindu", True),
                                          ("hama_dependant_category", category)))
                self.assertEqual(d.status, "eligible")

    def test_s21_unknown_category_needs_fact(self):
        d = hama_section_21(facts(("deceased_hindu", True)))
        self.assertEqual(d.status, "needs_fact")

    def test_s21_deceased_not_hindu_inapplicable(self):
        d = hama_section_21(facts(("deceased_hindu", F("deceased_hindu", "denied", False)),
                                  ("hama_dependant_category", "mother")))
        self.assertEqual(d.status, "inapplicable")

    def test_s22_eligible_no_share_in_estate(self):
        d = hama_section_22(facts(("deceased_hindu", True),
                                  ("hama_dependant_category", "widow"),
                                  ("estate_inherited_by_heirs", True),
                                  ("dependant_no_share_in_estate", True)))
        self.assertEqual(d.status, "eligible")

    def test_s22_share_obtained_inapplicable(self):
        d = hama_section_22(facts(("deceased_hindu", True),
                                  ("hama_dependant_category", "widow"),
                                  ("estate_inherited_by_heirs", True),
                                  ("dependant_no_share_in_estate",
                                   F("dependant_no_share_in_estate", "denied", False))))
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("hama_s22_dependant_obtained_share", d.reason_codes)

    def test_s22_not_a_dependant_inapplicable(self):
        d = hama_section_22(facts(("deceased_hindu", True),
                                  ("hama_dependant_category", "nephew"),
                                  ("estate_inherited_by_heirs", True)))
        self.assertEqual(d.status, "inapplicable")

    def test_s18_conditional_only_never_eligible(self):
        d = hama_section_18(facts(*HAMA_OK,
                                  ("wife_maintenance_asked", True),
                                  ("husband_alive", True)))
        self.assertEqual(d.status, "conditional")
        self.assertIn("hama_s18_disqualifiers_checked", d.missing_facts)

    def test_s18_husband_not_alive_inapplicable(self):
        d = hama_section_18(facts(*HAMA_OK,
                                  ("wife_maintenance_asked", True),
                                  ("husband_alive", F("husband_alive", "denied", False))))
        self.assertEqual(d.status, "inapplicable")

    def test_s19_remarriage_inapplicable(self):
        d = hama_section_19(facts(*HAMA_OK,
                                  ("widowed_daughter_in_law_claim", True),
                                  ("remarried", True)))
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("hama_s19_ceased_on_remarriage", d.reason_codes)

    def test_s19_no_coparcenary_means_inapplicable(self):
        d = hama_section_19(facts(*HAMA_OK,
                                  ("widowed_daughter_in_law_claim", True),
                                  ("father_in_law_coparcenary_means",
                                   F("father_in_law_coparcenary_means", "denied", False))))
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("hama_s19_no_coparcenary_means", d.reason_codes)

    def test_s19_otherwise_conditional_only(self):
        d = hama_section_19(facts(*HAMA_OK,
                                  ("widowed_daughter_in_law_claim", True),
                                  ("father_in_law_coparcenary_means", True)))
        self.assertEqual(d.status, "conditional")


class MwpscTests(unittest.TestCase):
    def test_s4_senior_citizen_eligible(self):
        d = mwpsc_section_4(facts(("mwpsc_claimant_category", "senior_citizen"),
                                  ("claimant_unable_to_maintain_self", True),
                                  ("respondent_has_sufficient_means", True)))
        self.assertEqual(d.status, "eligible")
        self.assertEqual(d.forum, "Maintenance Tribunal")

    def test_s4_parent_eligible(self):
        d = mwpsc_section_4(facts(("mwpsc_claimant_category", "parent"),
                                  ("claimant_unable_to_maintain_self", True),
                                  ("respondent_has_sufficient_means", True)))
        self.assertEqual(d.status, "eligible")

    def test_s4_unknown_category_needs_fact(self):
        d = mwpsc_section_4(facts(("claimant_unable_to_maintain_self", True)))
        self.assertEqual(d.status, "needs_fact")

    def test_s4_respondent_means_unknown_conditional(self):
        d = mwpsc_section_4(facts(("mwpsc_claimant_category", "parent"),
                                  ("claimant_unable_to_maintain_self", True)))
        self.assertEqual(d.status, "conditional")
        self.assertIn("respondent_has_sufficient_means", d.missing_facts)

    def test_s5_application_eligible(self):
        d = mwpsc_section_5(facts(("mwpsc_claimant_category", "parent"),
                                  ("claimant_unable_to_maintain_self", True),
                                  ("respondent_has_sufficient_means", True),
                                  ("mwpsc_application_asked", True)))
        self.assertEqual(d.status, "eligible")

    def test_s9_conditional_only_never_eligible(self):
        d = mwpsc_section_9(facts(("mwpsc_claimant_category", "parent"),
                                  ("claimant_unable_to_maintain_self", True),
                                  ("respondent_has_sufficient_means", True),
                                  ("mwpsc_application_asked", True),
                                  ("mwpsc_application_pending", True)))
        self.assertEqual(d.status, "conditional")
        self.assertIn("tribunal_order_facts", d.missing_facts)

    def test_s12_election_for_mwpsc_eligible(self):
        d = mwpsc_section_12(facts(("bnss_144_claim_parallel", True),
                                   ("mwpsc_election", "mwpsc")))
        self.assertEqual(d.status, "eligible")

    def test_s12_election_for_bnss_inapplicable(self):
        d = mwpsc_section_12(facts(("bnss_144_claim_parallel", True),
                                   ("mwpsc_election", "bnss_144")))
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("mwpsc_s12_elected_bnss_forum", d.reason_codes)

    def test_s12_parallel_claim_no_election_needs_fact(self):
        d = mwpsc_section_12(facts(("bnss_144_claim_parallel", True)))
        self.assertEqual(d.status, "needs_fact")
        self.assertIn("mwpsc_election", d.missing_facts)

    def test_s12_no_parallel_claim_inapplicable(self):
        d = mwpsc_section_12(facts())
        self.assertEqual(d.status, "inapplicable")
        self.assertIn("mwpsc_s12_no_parallel_claim", d.reason_codes)


class EvaluatorTests(unittest.TestCase):
    def test_evaluator_covers_all_section_ids(self):
        out = evaluate_v72_children(facts())
        self.assertEqual(set(out), set(SECTION_IDS))
        self.assertEqual(len(out), 17)

    def test_evaluator_denied_custody_issue_gates_custody_sections(self):
        f = facts(MINOR, GWA_ASK, WELFARE, ("guardianship_subject", "person"),
                  ("minor_ordinary_residence_known", True),
                  ("interim_protection_needed", True),
                  ("gwa_application_pending", True),
                  HMGA_OK, HINDU_REGIME, ("natural_guardian_claim", True),
                  ("child_age_band", "under_five"))
        out = evaluate_v72_children(f, issues=denied_issue("custody"))
        for sec in ("gwa-7", "gwa-9", "gwa-12", "gwa-17",
                    "hmga-1956-s6", "hmga-1956-s13"):
            self.assertEqual(out[sec].status, "inapplicable", sec)

    def test_evaluator_denied_maintenance_issue_gates_maintenance_sections(self):
        f = facts(*HAMA_OK, MINOR, ("child_maintenance_asked", True),
                  ("respondent_is_parent", True),
                  ("mwpsc_claimant_category", "parent"),
                  ("claimant_unable_to_maintain_self", True),
                  ("respondent_has_sufficient_means", True))
        out = evaluate_v72_children(f, issues=denied_issue("maintenance"))
        for sec in ("hama-20", "mwpsc-4"):
            self.assertEqual(out[sec].status, "inapplicable", sec)

    def test_evaluator_denied_violence_issue_gates_pwdva_23(self):
        f = facts(("claimant_sex", "female"), ("domestic_relationship", True),
                  ("violence", True), ("interim_asked", True))
        out = evaluate_v72_children(f, issues=denied_issue("violence"))
        self.assertEqual(out["pwdva-23"].status, "inapplicable")

    def test_evaluator_never_reads_raw_text_or_ids(self):
        # A facts dict carrying junk keys must not change any disposition.
        base = evaluate_v72_children(facts(MINOR, GWA_ASK, WELFARE,
                                           ("guardianship_subject", "person")))
        junk = evaluate_v72_children(facts(MINOR, GWA_ASK, WELFARE,
                                           ("guardianship_subject", "person"),
                                           ("question_text", "custody of my child?"),
                                           ("item_id", "BRUTAL-999"),
                                           ("dataset", "brutal-bank-v1")))
        for sec in SECTION_IDS:
            self.assertEqual(base[sec].status, junk[sec].status, sec)
            self.assertEqual(base[sec].reason_codes, junk[sec].reason_codes, sec)


if __name__ == "__main__":
    unittest.main()

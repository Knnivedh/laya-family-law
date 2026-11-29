"""Unit tests for LAYA v7.2 Lane 06 (regime gaps, adoption, succession,
child marriage, RBD). CPU only, no torch. Run from the repo root:
python -m unittest tests.test_v72_gaps -v
"""

from __future__ import annotations

import unittest

from src.laya_v72_gaps import (
    ROUTE_IDS,
    GapDisposition,
    check_child_marriage,
    identify_regime,
    no_hma_ids,
    route_adoption,
    route_divorce_act_case,
    route_foreign_marriage_case,
    route_hama_adoption,
    route_jj_adoption,
    route_muslim_case,
    route_parsi_case,
    route_rbd,
    route_regime_case,
    route_state_law_input,
    route_succession,
)
from src.laya_v7_schema import FactEvidence


def ev(**kwargs):
    """Build a typed facts dict from plain values (bool/str/int)."""
    facts = {}
    for key, val in kwargs.items():
        if isinstance(val, FactEvidence):
            facts[key] = val
        elif isinstance(val, bool):
            facts[key] = FactEvidence(key=key, status="supported" if val else "denied",
                                      value=val)
        elif isinstance(val, (int, float, str)):
            facts[key] = FactEvidence(key=key, status="supported", value=val)
        elif val is None:
            facts[key] = FactEvidence(key=key, status="unknown", value=None)
    return facts


class NoHmaRoutingTests(unittest.TestCase):
    """The core invariant: no Lane 06 case ever routes to HMA."""

    def test_muslim_dissolution_never_routes_to_hma(self):
        disp = route_muslim_case(ev(governing_act="muslim", relief_sought="dissolution"))
        self.assertEqual(disp.route_id, "dmma-1939-s2")
        self.assertEqual(disp.status, "gap_handoff")
        self.assertEqual(disp.hma_ids, ())
        self.assertNotIn("hma", disp.route_id)

    def test_muslim_post_divorce_never_routes_to_hma(self):
        disp = route_muslim_case(ev(governing_act="muslim", relief_sought="post-divorce-rights"))
        self.assertEqual(disp.route_id, "mwprda-1986-s3")
        self.assertEqual(disp.status, "gap_handoff")
        self.assertEqual(disp.hma_ids, ())

    def test_muslim_triple_talaq_never_routes_to_hma(self):
        disp = route_muslim_case(ev(
            governing_act="muslim", relief_sought="post-divorce-rights",
            triple_talaq_alleged=True))
        self.assertEqual(disp.route_id, "mwpma-2019-s3")
        self.assertEqual(disp.hma_ids, ())

    def test_christian_parsi_foreign_never_route_to_hma(self):
        for fn, gov in ((route_divorce_act_case, "christian"),
                        (route_parsi_case, "parsi"),
                        (route_foreign_marriage_case, "foreign-marriage")):
            disp = fn(ev(governing_act=gov, relief_sought="dissolution"))
            self.assertEqual(disp.status, "gap_handoff")
            self.assertEqual(disp.hma_ids, ())
            self.assertFalse(disp.route_id.startswith("hma-"))

    def test_regime_dispatcher_never_routes_any_regime_to_hma(self):
        for gov in ("muslim", "christian", "parsi", "foreign-marriage"):
            for relief in ("dissolution", "post-divorce-rights", "nullity",
                           "judicial-separation", "unknown"):
                disp = route_regime_case(ev(governing_act=gov, relief_sought=relief))
                self.assertEqual(disp.hma_ids, (), (gov, relief))
                self.assertFalse(disp.route_id.startswith("hma-"))
                self.assertTrue(no_hma_ids([disp]), (gov, relief))

    def test_unknown_regime_never_defaults_to_hma(self):
        disp = route_regime_case(ev(relief_sought="dissolution"))
        self.assertEqual(disp.status, "needs_fact")
        self.assertIn("governing_act", disp.missing_facts)
        self.assertEqual(disp.hma_ids, ())

    def test_hma_sma_cases_are_out_of_lane_not_gap_routes(self):
        for gov in ("hma", "sma"):
            disp = route_regime_case(ev(governing_act=gov, relief_sought="dissolution"))
            self.assertEqual(disp.status, "inapplicable")
            self.assertEqual(disp.hma_ids, ())

    def test_no_hma_route_id_exists_in_registry(self):
        self.assertTrue(all(not r.startswith("hma-") for r in ROUTE_IDS))
        self.assertTrue(no_hma_ids([
            GapDisposition(route_id=r, status="gap_handoff") for r in ROUTE_IDS
        ]))

    def test_identify_regime_never_infers_from_identity(self):
        # No governing_act fact at all -> unknown, even with other facts set.
        self.assertEqual(identify_regime(ev(relief_sought="dissolution")), "unknown")
        self.assertEqual(identify_regime(ev(governing_act="muslim")), "muslim")
        self.assertEqual(identify_regime(ev(governing_act="nonsense")), "unknown")

    def test_state_law_input_is_separate_handoff(self):
        disp = route_state_law_input(ev(state_law_applies=True))
        self.assertEqual(disp.route_id, "state-law-input")
        self.assertEqual(disp.status, "gap_handoff")
        self.assertEqual(disp.hma_ids, ())
        # State flag on a Muslim case keeps the Muslim route as related, not merged.
        disp2 = route_regime_case(ev(governing_act="muslim", relief_sought="dissolution",
                                     state_law_applies=True))
        self.assertEqual(disp2.status, "gap_handoff")
        self.assertIn("dmma-1939-s2", disp2.related_routes)


class AdoptionSeparationTests(unittest.TestCase):
    def test_hama_path_for_hindu_adopter_and_child(self):
        disp = route_adoption(ev(adoption_path_hint="hama", adopter_hindu=True,
                                 child_hindu=True, adopter_eligible_hama=True))
        self.assertEqual(disp.route_id, "hama-adoption")
        self.assertEqual(disp.status, "conditional")
        self.assertNotEqual(disp.route_id, "jj-adoption-s61")

    def test_jj_cara_path_for_cara_case(self):
        disp = route_adoption(ev(adoption_path_hint="jj-cara", child_legally_free=True,
                                 cara_registered=True, home_study_done=True))
        self.assertEqual(disp.route_id, "jj-adoption-s61")
        self.assertEqual(disp.forum, "District Magistrate")
        self.assertEqual(disp.status, "conditional")

    def test_paths_inferred_from_facts_without_hint(self):
        self.assertEqual(
            route_adoption(ev(cara_registered=True)).route_id, "jj-adoption-s61")
        self.assertEqual(
            route_adoption(ev(adopter_hindu=True, child_hindu=True,
                              adopter_eligible_hama=True)).route_id, "hama-adoption")

    def test_hama_inapplicable_when_not_hindu(self):
        disp = route_hama_adoption(ev(adopter_hindu=False, child_hindu=True))
        self.assertEqual(disp.status, "inapplicable")
        self.assertIn("jj", disp.handoff.lower())

    def test_jj_needs_fact_when_prerequisites_unconfirmed(self):
        disp = route_jj_adoption(ev(child_legally_free=True))
        self.assertEqual(disp.status, "needs_fact")
        self.assertIn("cara_registered", disp.missing_facts)

    def test_adoption_path_undetermined_without_facts(self):
        disp = route_adoption(ev())
        self.assertEqual(disp.status, "needs_fact")

    def test_adoption_never_eligible_without_review(self):
        for disp in (
            route_hama_adoption(ev(adopter_hindu=True, child_hindu=True,
                                   adopter_eligible_hama=True)),
            route_jj_adoption(ev(child_legally_free=True, cara_registered=True,
                                 home_study_done=True)),
        ):
            self.assertNotEqual(disp.status, "eligible")


class SuccessionTests(unittest.TestCase):
    def test_hindu_intestate_routes_to_hsa(self):
        disp = route_succession(ev(
            succession_governing_law="hindu", will_exists=False,
            date_of_death_known=True, relationship_to_deceased=True,
            property_type=True))
        self.assertEqual(disp.route_id, "hsa-intestate")
        self.assertEqual(disp.status, "conditional")

    def test_testate_routes_to_probate_regardless_of_law(self):
        for law in ("hindu", "indian-succession"):
            disp = route_succession(ev(succession_governing_law=law,
                                       will_exists=True, date_of_death_known=True))
            self.assertEqual(disp.route_id, "isa-testate")

    def test_muslim_succession_is_handoff_not_hsa(self):
        disp = route_succession(ev(succession_governing_law="muslim",
                                   will_exists=False))
        self.assertEqual(disp.route_id, "muslim-succession")
        self.assertEqual(disp.status, "gap_handoff")
        self.assertNotEqual(disp.route_id, "hsa-intestate")

    def test_unknown_governing_law_never_defaults(self):
        disp = route_succession(ev(will_exists=False))
        self.assertEqual(disp.status, "needs_fact")
        self.assertIn("succession_governing_law", disp.missing_facts)

    def test_succession_never_computes_shares_or_eligible(self):
        disp = route_succession(ev(
            succession_governing_law="hindu", will_exists=False,
            date_of_death_known=True, relationship_to_deceased=True,
            property_type=True))
        self.assertNotEqual(disp.status, "eligible")
        self.assertIn("no shares are computed here", disp.handoff.lower())


class ChildMarriageTests(unittest.TestCase):
    def test_minor_at_risk_is_safety_first(self):
        disp = check_child_marriage(ev(party_age_at_marriage=16, party_sex="female",
                                       minor_currently_at_risk=True))
        self.assertTrue(disp.safety)
        self.assertEqual(disp.status, "safety")
        self.assertEqual(disp.route_id, "pcma-2006-s12")

    def test_coercion_is_void_plus_safety(self):
        disp = check_child_marriage(ev(party_age_at_marriage=17, party_sex="female",
                                       coercion_or_trafficking=True))
        self.assertTrue(disp.safety)
        self.assertEqual(disp.route_id, "pcma-2006-s12")

    def test_child_at_marriage_is_voidable_conditional(self):
        disp = check_child_marriage(ev(party_age_at_marriage=16, party_sex="female",
                                       marriage_date_known=True))
        self.assertEqual(disp.route_id, "pcma-2006-s3")
        self.assertEqual(disp.status, "conditional")
        self.assertEqual(disp.forum, "District Court")

    def test_male_threshold_is_21(self):
        disp = check_child_marriage(ev(party_age_at_marriage=20, party_sex="male"))
        self.assertEqual(disp.route_id, "pcma-2006-s3")
        self.assertEqual(disp.status, "conditional")

    def test_adult_at_marriage_inapplicable(self):
        disp = check_child_marriage(ev(party_age_at_marriage=25, party_sex="female"))
        self.assertEqual(disp.status, "inapplicable")

    def test_unknown_age_needs_fact(self):
        disp = check_child_marriage(ev())
        self.assertEqual(disp.status, "needs_fact")
        self.assertIn("party_age_at_marriage", disp.missing_facts)

    def test_expired_limitation_is_not_a_clean_disposition(self):
        disp = check_child_marriage(ev(
            party_age_at_marriage=16, party_sex="female",
            voidability_limitation_expired=True))
        self.assertNotEqual(disp.status, "eligible")
        self.assertIn("limitation_window_expired_needs_review", disp.reason_codes)


class RbdTests(unittest.TestCase):
    def test_delayed_after_one_year_is_s13_magistrate(self):
        disp = route_rbd(ev(registration_delay="after-1-year"))
        self.assertEqual(disp.route_id, "rbd-1969-s13")
        self.assertIn("Magistrate", disp.forum)
        self.assertNotEqual(disp.route_id, "rbd-1969-s15")

    def test_correction_only_is_s15_registrar(self):
        disp = route_rbd(ev(registration_delay="within-21-days", correction_needed=True))
        self.assertEqual(disp.route_id, "rbd-1969-s15")
        self.assertIn("Registrar", disp.forum)

    def test_both_paths_stay_distinct(self):
        disp = route_rbd(ev(registration_delay="after-1-year", correction_needed=True))
        self.assertEqual(disp.route_id, "rbd-1969-s13")
        self.assertIn("rbd-1969-s15", disp.related_routes)
        self.assertIn("separate", disp.handoff.lower())

    def test_in_time_registration_is_inapplicable(self):
        disp = route_rbd(ev(registration_delay="within-21-days"))
        self.assertEqual(disp.status, "inapplicable")

    def test_unknown_delay_and_no_correction_needs_fact(self):
        disp = route_rbd(ev())
        self.assertEqual(disp.status, "needs_fact")


class PureFunctionTests(unittest.TestCase):
    def test_typed_factevidence_inputs_work(self):
        facts = {
            "governing_act": FactEvidence(key="governing_act", status="supported",
                                          value="parsi"),
            "relief_sought": FactEvidence(key="relief_sought", status="supported",
                                          value="judicial-separation"),
        }
        disp = route_regime_case(facts)
        self.assertEqual(disp.route_id, "pmda-1936-s34")
        self.assertEqual(disp.status, "gap_handoff")

    def test_to_dict_carries_no_hma(self):
        disp = route_regime_case(ev(governing_act="muslim", relief_sought="dissolution"))
        self.assertEqual(disp.to_dict()["hma_ids"], [])


if __name__ == "__main__":
    unittest.main()

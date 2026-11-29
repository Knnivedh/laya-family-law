"""Unit tests for LAYA v7.2 Lane 01 governing predicates.

CPU only, no torch, no network, no sealed data. Run from the repo root:
``python3 -m unittest tests.test_v72_governing -v``.
"""

from __future__ import annotations

import unittest

from src.laya_v72_governing import (
    ALTERNATE_RELIEF_SECTION,
    alternate_relief_13a_disposition,
    confirmation_prompt_for,
    family_court_applies,
    governing_act_confirmed,
    governing_act_state,
    governing_gate,
    hma_confirmation_prompt_needed,
    hma_forum,
    judicial_separation_disposition,
    resolve_forum,
    sma_forum,
    sma_statement_blocks_hma_prompt,
    unknown_prerequisites,
)
from src.laya_v7_schema import FactEvidence, IssueEvidence


def ev(key, status="supported", value=None):
    return FactEvidence(key=key, status=status, value=value, source="test")


def facts(**kwargs):
    """Build a facts dict; plain values pass through (bool/str/FactEvidence)."""
    return dict(kwargs)


# Factories for common evidence states -------------------------------------

def hma_confirmed(**extra):
    base = {
        "governing_act": ev("governing_act", "supported", "hma"),
        "governing_act_confirmed": True,
        "marriage_record_present": True,
        "marriage_record_act": ev("marriage_record_act", "supported", "hma"),
        "location_checked": True,
        "location_sufficient": True,
        "forum_place_residence": True,
        "family_court_established": True,
    }
    base.update(extra)
    return base


def sma_confirmed(**extra):
    base = hma_confirmed(**extra)
    base["governing_act"] = ev("governing_act", "supported", "sma")
    base["marriage_record_act"] = ev("marriage_record_act", "supported", "sma")
    return base


def separation_request(**extra):
    base = {
        "judicial_separation_requested": True,
        "judicial_separation_only": True,
    }
    base.update(extra)
    return base


class GoverningActTests(unittest.TestCase):
    def test_hma_from_governing_act_value(self):
        self.assertEqual(governing_act_state(hma_confirmed()), "hma")

    def test_sma_from_governing_act_value(self):
        self.assertEqual(governing_act_state(sma_confirmed()), "sma")

    def test_other_personal_law_collapses_to_other(self):
        f = facts(governing_act=ev("governing_act", "supported", "muslim"))
        self.assertEqual(governing_act_state(f), "other")

    def test_unknown_when_nothing_on_record(self):
        self.assertEqual(governing_act_state(facts()), "unknown")

    def test_unknown_string_never_coerced_to_act(self):
        f = facts(governing_act="unknown", marriage_record_present="unknown")
        self.assertEqual(governing_act_state(f), "unknown")

    def test_conflict_flag_beats_a_value(self):
        f = hma_confirmed(governing_act_conflict=True)
        self.assertEqual(governing_act_state(f), "conflicting")

    def test_falls_back_to_judicial_separation_act_key(self):
        f = facts(judicial_separation_act=ev("judicial_separation_act", "supported", "sma"))
        self.assertEqual(governing_act_state(f), "sma")

    def test_falls_back_to_marriage_record_act(self):
        f = facts(marriage_record_present=True,
                  marriage_record_act=ev("marriage_record_act", "supported", "hma"))
        self.assertEqual(governing_act_state(f), "hma")

    def test_record_act_ignored_when_record_absent(self):
        f = facts(marriage_record_present=False,
                  marriage_record_act=ev("marriage_record_act", "supported", "hma"))
        self.assertEqual(governing_act_state(f), "unknown")

    def test_confirmed_by_flag(self):
        self.assertTrue(governing_act_confirmed(hma_confirmed()))

    def test_confirmed_by_record_naming_the_act(self):
        f = facts(governing_act=ev("governing_act", "supported", "hma"),
                  marriage_record_present=True,
                  marriage_record_act=ev("marriage_record_act", "supported", "hma"))
        self.assertTrue(governing_act_confirmed(f))

    def test_not_confirmed_when_act_value_only(self):
        f = facts(governing_act=ev("governing_act", "supported", "hma"))
        self.assertFalse(governing_act_confirmed(f))

    def test_not_confirmed_when_record_names_another_act(self):
        f = facts(governing_act=ev("governing_act", "supported", "hma"),
                  marriage_record_present=True,
                  marriage_record_act=ev("marriage_record_act", "supported", "sma"))
        self.assertFalse(governing_act_confirmed(f))

    def test_not_confirmed_when_unknown_or_conflicting_or_other(self):
        self.assertFalse(governing_act_confirmed(facts()))
        self.assertFalse(governing_act_confirmed(
            facts(governing_act=ev("governing_act", "supported", "muslim"))))
        self.assertFalse(governing_act_confirmed(hma_confirmed(governing_act_conflict=True)))


class UnknownStateTests(unittest.TestCase):
    def test_all_missing_when_nothing_known(self):
        missing = unknown_prerequisites(facts())
        self.assertIn("marriage_record", missing)
        self.assertIn("governing_act", missing)
        self.assertIn("location", missing)
        self.assertNotIn("dates_conflicting", missing)

    def test_conflicting_dates_listed(self):
        f = hma_confirmed(dates_conflicting=True)
        self.assertIn("dates_conflicting", unknown_prerequisites(f))

    def test_unconfirmed_act_listed_but_record_not_double_blocked(self):
        # Act known via value but unconfirmed, record present naming it:
        # record confirmation applies, so no unconfirmed entry.
        f = facts(governing_act=ev("governing_act", "supported", "hma"),
                  marriage_record_present=True,
                  marriage_record_act=ev("marriage_record_act", "supported", "hma"),
                  location_checked=True, location_sufficient=True)
        self.assertNotIn("governing_act_unconfirmed", unknown_prerequisites(f))
        # Same but record names another Act: unconfirmed is listed.
        f["marriage_record_act"] = ev("marriage_record_act", "supported", "sma")
        self.assertIn("governing_act_unconfirmed", unknown_prerequisites(f))

    def test_other_regime_listed_as_not_hma_or_sma(self):
        f = facts(governing_act=ev("governing_act", "supported", "parsi"))
        self.assertIn("governing_act_not_hma_or_sma", unknown_prerequisites(f))

    def test_unchecked_location_listed(self):
        f = hma_confirmed(location_checked=False, location_sufficient=False)
        self.assertIn("location", unknown_prerequisites(f))

    def test_clean_when_everything_settled(self):
        self.assertEqual(unknown_prerequisites(hma_confirmed()), [])

    def test_gate_blocks_positive_disposition_on_unknown(self):
        allowed, missing = governing_gate(facts())
        self.assertFalse(allowed)
        self.assertTrue(missing)

    def test_gate_passes_when_settled(self):
        allowed, missing = governing_gate(hma_confirmed())
        self.assertTrue(allowed)
        self.assertEqual(missing, [])

    def test_gate_location_only_required_when_asked(self):
        # Location unknown does not block a non-forum gate...
        f = hma_confirmed(location_checked=False, location_sufficient=False)
        allowed, _ = governing_gate(f)
        self.assertTrue(allowed)
        # ...but blocks a forum gate.
        allowed, missing = governing_gate(f, requires=("location",))
        self.assertFalse(allowed)
        self.assertIn("location", missing)

    def test_gate_blocks_on_conflicting_dates(self):
        f = hma_confirmed(dates_conflicting=True)
        allowed, missing = governing_gate(f)
        self.assertFalse(allowed)
        self.assertIn("dates_conflicting", missing)


class SmaNeverHmaTests(unittest.TestCase):
    def test_explicit_sma_blocks_hma_prompt(self):
        self.assertTrue(sma_statement_blocks_hma_prompt(sma_confirmed()))

    def test_hma_does_not_block_hma_prompt(self):
        self.assertFalse(sma_statement_blocks_hma_prompt(hma_confirmed()))

    def test_unknown_does_not_block(self):
        self.assertFalse(sma_statement_blocks_hma_prompt(facts()))

    def test_hma_prompt_needed_only_when_act_unknown(self):
        self.assertTrue(hma_confirmation_prompt_needed(facts()))
        self.assertFalse(hma_confirmation_prompt_needed(sma_confirmed()))
        self.assertFalse(hma_confirmation_prompt_needed(hma_confirmed()))
        self.assertFalse(hma_confirmation_prompt_needed(
            facts(governing_act=ev("governing_act", "supported", "muslim"))))
        self.assertFalse(hma_confirmation_prompt_needed(
            hma_confirmed(governing_act_conflict=True)))

    def test_hma_prompt_needed_when_hma_known_but_unconfirmed(self):
        f = facts(governing_act=ev("governing_act", "supported", "hma"))
        self.assertTrue(hma_confirmation_prompt_needed(f))

    def test_confirmation_prompt_for_sma(self):
        self.assertTrue(confirmation_prompt_for(facts(), "sma"))
        self.assertFalse(confirmation_prompt_for(hma_confirmed(), "sma"))
        self.assertFalse(confirmation_prompt_for(sma_confirmed(), "sma"))

    def test_confirmation_prompt_for_unknown_act(self):
        self.assertFalse(confirmation_prompt_for(facts(), "christian"))


class ForumTests(unittest.TestCase):
    def test_hma_forum_family_court_when_established(self):
        det = hma_forum(hma_confirmed())
        self.assertEqual(det.status, "eligible")
        self.assertEqual(det.forum, "Family Court")
        self.assertIn("HMA s.19", det.forum_authority)
        self.assertIn("FCA", det.forum_authority)

    def test_hma_forum_district_court_when_no_family_court(self):
        f = hma_confirmed(family_court_established=ev(
            "family_court_established", "denied", False))
        det = hma_forum(f)
        self.assertEqual(det.status, "eligible")
        self.assertEqual(det.forum, "District Court")

    def test_hma_forum_conditional_when_establishment_unknown(self):
        f = hma_confirmed(family_court_established=ev(
            "family_court_established", "unknown", None))
        det = hma_forum(f)
        self.assertEqual(det.status, "conditional")
        self.assertIn("confirm local jurisdiction", det.forum)
        self.assertIn("family_court_established", det.missing_facts)

    def test_hma_forum_needs_fact_without_location(self):
        f = hma_confirmed(location_checked=False, location_sufficient=False)
        det = hma_forum(f)
        self.assertEqual(det.status, "needs_fact")
        self.assertIsNone(det.forum)

    def test_hma_forum_needs_fact_without_territorial_link(self):
        f = hma_confirmed(forum_place_residence=False)
        det = hma_forum(f)
        self.assertEqual(det.status, "needs_fact")
        self.assertIn("forum_place_marriage", det.missing_facts)

    def test_each_territorial_link_suffices(self):
        for key in ("forum_place_marriage", "forum_place_residence",
                    "forum_place_last_resided"):
            with self.subTest(link=key):
                f = hma_confirmed(forum_place_residence=False)
                f[key] = True
                self.assertEqual(hma_forum(f).status, "eligible")

    def test_sma_forum_uses_sma_31_not_hma_19(self):
        det = sma_forum(sma_confirmed())
        self.assertEqual(det.status, "eligible")
        self.assertEqual(det.section_id, "sma-31")
        self.assertIn("SMA s.31", det.forum_authority)
        self.assertNotIn("HMA s.19", det.forum_authority)

    def test_sma_forum_district_court_when_no_family_court(self):
        f = sma_confirmed(family_court_established=ev(
            "family_court_established", "denied", False))
        self.assertEqual(sma_forum(f).forum, "District Court")

    def test_family_court_applies_to_hma_sections(self):
        det = family_court_applies(hma_confirmed(), "hma-13")
        self.assertEqual((det.status, det.forum), ("eligible", "Family Court"))

    def test_family_court_inapplicable_outside_coverage(self):
        det = family_court_applies(hma_confirmed(), "bnss-144")
        self.assertEqual(det.status, "inapplicable")

    def test_family_court_needs_fact_when_location_unchecked(self):
        f = hma_confirmed(location_checked=False)
        det = family_court_applies(f, "hma-10")
        self.assertEqual(det.status, "needs_fact")
        self.assertIsNone(det.forum)

    def test_resolve_forum_dispatches_by_act(self):
        self.assertEqual(resolve_forum("hma-10", hma_confirmed()).section_id, "hma-19")
        self.assertEqual(resolve_forum("sma-23", sma_confirmed()).section_id, "sma-31")
        self.assertEqual(resolve_forum("bnss-144", hma_confirmed()).status, "inapplicable")


class JudicialSeparationTests(unittest.TestCase):
    def test_hma_eligible_when_requested_and_act_confirmed(self):
        d = judicial_separation_disposition(
            hma_confirmed(**separation_request()))
        self.assertEqual((d.section_id, d.status), ("hma-10", "eligible"))
        self.assertEqual(d.forum, "Family Court")
        self.assertIn("grounds_conditional", d.reason_codes)

    def test_grounds_stated_recorded_not_blocking(self):
        d = judicial_separation_disposition(
            hma_confirmed(**separation_request(separation_grounds_stated=True)))
        self.assertEqual(d.status, "eligible")
        self.assertIn("grounds_stated", d.reason_codes)
        self.assertNotIn("grounds_conditional", d.reason_codes)

    def test_sma_never_produces_hma_10(self):
        d = judicial_separation_disposition(
            sma_confirmed(**separation_request()))
        self.assertEqual((d.section_id, d.status), ("sma-23", "eligible"))
        self.assertNotEqual(d.section_id, "hma-10")

    def test_sma_via_issue_intent(self):
        issues = {"judicial_separation": IssueEvidence(
            issue="judicial_separation", intent="requested", confidence=1.0)}
        d = judicial_separation_disposition(
            sma_confirmed(judicial_separation_only=True), issues)
        self.assertEqual(d.section_id, "sma-23")

    def test_unknown_act_is_needs_fact_never_eligible(self):
        d = judicial_separation_disposition(facts(**separation_request()))
        self.assertEqual(d.status, "needs_fact")
        self.assertIn("governing_act", d.missing_facts)

    def test_conflicting_act_is_needs_fact(self):
        f = hma_confirmed(**separation_request(governing_act_conflict=True))
        d = judicial_separation_disposition(f)
        self.assertEqual(d.status, "needs_fact")
        self.assertIn("governing_act", d.missing_facts)

    def test_unconfirmed_act_is_conditional_not_eligible(self):
        f = facts(governing_act=ev("governing_act", "supported", "hma"),
                  **separation_request())
        d = judicial_separation_disposition(f)
        self.assertEqual((d.section_id, d.status), ("hma-10", "conditional"))
        self.assertIn("governing_act_confirmed", d.missing_facts)

    def test_no_affirmative_request_is_needs_fact(self):
        d = judicial_separation_disposition(hma_confirmed(
            judicial_separation_only=True))
        self.assertEqual(d.status, "needs_fact")
        self.assertIn("judicial_separation_requested", d.missing_facts)

    def test_denied_request_is_inapplicable(self):
        f = hma_confirmed(**separation_request(
            judicial_separation_requested=ev(
                "judicial_separation_requested", "denied", False)))
        d = judicial_separation_disposition(f)
        self.assertEqual(d.status, "inapplicable")

    def test_denied_issue_intent_is_inapplicable(self):
        issues = {"judicial_separation": IssueEvidence(
            issue="judicial_separation", intent="denied", confidence=1.0)}
        d = judicial_separation_disposition(hma_confirmed(), issues)
        self.assertEqual(d.status, "inapplicable")

    def test_other_personal_law_is_inapplicable(self):
        f = facts(governing_act=ev("governing_act", "supported", "muslim"),
                  governing_act_confirmed=True, **separation_request())
        d = judicial_separation_disposition(f)
        self.assertEqual(d.status, "inapplicable")

    def test_divorce_also_asked_without_separation_only_needs_fact(self):
        f = hma_confirmed(**separation_request(
            divorce_asked=True, judicial_separation_only=False))
        d = judicial_separation_disposition(f)
        self.assertEqual(d.status, "needs_fact")
        self.assertIn("judicial_separation_only", d.missing_facts)

    def test_divorce_only_without_separation_request_is_inapplicable(self):
        f = hma_confirmed(divorce_asked=True, judicial_separation_only=False)
        d = judicial_separation_disposition(f)
        self.assertEqual(d.status, "inapplicable")

    def test_forum_conditional_noted_when_establishment_unknown(self):
        f = hma_confirmed(**separation_request(
            family_court_established=ev(
                "family_court_established", "unknown", None)))
        d = judicial_separation_disposition(f)
        self.assertEqual(d.status, "eligible")
        self.assertIn("forum_conditional_confirm_local_jurisdiction",
                      d.reason_codes)

    def test_uncertain_request_never_eligible(self):
        f = hma_confirmed(judicial_separation_requested=ev(
            "judicial_separation_requested", "unknown", None),
            judicial_separation_only=True)
        d = judicial_separation_disposition(f)
        self.assertNotEqual(d.status, "eligible")


class AlternateRelief13ATests(unittest.TestCase):
    def test_conditional_inside_pending_hma_divorce(self):
        f = hma_confirmed(divorce_asked=True, proceeding_pending_hma=True,
                          alternate_relief_requested=True)
        d = alternate_relief_13a_disposition(f)
        self.assertEqual((d.section_id, d.status),
                         (ALTERNATE_RELIEF_SECTION, "conditional"))

    def test_never_eligible_even_when_everything_settled(self):
        f = hma_confirmed(divorce_asked=True, proceeding_pending_hma=True,
                          alternate_relief_requested=True,
                          separation_grounds_stated=True)
        self.assertNotEqual(alternate_relief_13a_disposition(f).status, "eligible")

    def test_separation_only_is_inapplicable_not_13a(self):
        f = hma_confirmed(**separation_request(alternate_relief_requested=True))
        d = alternate_relief_13a_disposition(f)
        self.assertEqual(d.status, "inapplicable")

    def test_sma_is_inapplicable(self):
        f = sma_confirmed(divorce_asked=True, proceeding_pending_hma=True,
                          alternate_relief_requested=True)
        self.assertEqual(alternate_relief_13a_disposition(f).status, "inapplicable")

    def test_no_divorce_proceeding_is_needs_fact(self):
        f = hma_confirmed(alternate_relief_requested=True)
        d = alternate_relief_13a_disposition(f)
        self.assertEqual(d.status, "needs_fact")
        self.assertIn("proceeding_pending_hma", d.missing_facts)

    def test_not_requested_is_inapplicable(self):
        f = hma_confirmed(divorce_asked=True, proceeding_pending_hma=True)
        self.assertEqual(alternate_relief_13a_disposition(f).status, "inapplicable")

    def test_unknown_act_is_needs_fact(self):
        f = facts(alternate_relief_requested=True, divorce_asked=True,
                  proceeding_pending_hma=True)
        self.assertEqual(alternate_relief_13a_disposition(f).status, "needs_fact")

    def test_conflicting_act_is_needs_fact(self):
        f = hma_confirmed(divorce_asked=True, proceeding_pending_hma=True,
                          alternate_relief_requested=True,
                          governing_act_conflict=True)
        self.assertEqual(alternate_relief_13a_disposition(f).status, "needs_fact")

    def test_13a_and_10_are_separate_routes(self):
        # Same settled HMA facts: s.10 eligible on a separation request,
        # s.13A inapplicable on that same separation-only case.
        f = hma_confirmed(**separation_request())
        self.assertEqual(judicial_separation_disposition(f).status, "eligible")
        self.assertEqual(alternate_relief_13a_disposition(f).status, "inapplicable")
        # And a divorce-proceeding case: s.13A conditional, s.10 inapplicable
        # (no separation request on record).
        g = hma_confirmed(divorce_asked=True, proceeding_pending_hma=True,
                          alternate_relief_requested=True)
        self.assertEqual(alternate_relief_13a_disposition(g).status, "conditional")
        self.assertNotEqual(judicial_separation_disposition(g).status, "eligible")


if __name__ == "__main__":
    unittest.main()

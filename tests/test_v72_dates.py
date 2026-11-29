"""Unit tests for LAYA v7.2 Lane 03 — effective dates / overlapping orders.

Pure stdlib (unittest); no torch, no GPU, no network. Covers both sides of
the 1 July 2024 boundary, transition cases, BNSS s.531 vs BNS s.358
separately, existing-order cases, and missing/contradictory dates.
"""

from __future__ import annotations

from datetime import date
import unittest

from src.laya_v72_dates import (
    COMMENCEMENT_DATE,
    DateFields,
    DatesAssessment,
    DatesEvidence,
    ExistingOrder,
    assess_dates,
    assess_double_recovery,
    classify_date,
    classify_existing_order,
    route_date_gaps,
    savings_route_for_offence,
    savings_route_for_proceeding,
)


def _full_dates(**overrides) -> DateFields:
    base = {
        "alleged_conduct_date": date(2024, 8, 1),
        "filing_date": date(2024, 8, 5),
        "pending_at_commencement": False,
        "issuing_statute": "bnss-144",
        "issuing_forum": "JMFC, Bengaluru",
    }
    base.update(overrides)
    return DateFields(**base)


class BoundaryTests(unittest.TestCase):
    def test_commencement_date_constant(self):
        self.assertEqual(COMMENCEMENT_DATE, date(2024, 7, 1))

    def test_day_before_boundary_is_pre(self):
        self.assertEqual(classify_date(date(2024, 6, 30)), "pre_boundary")

    def test_boundary_day_itself_is_post(self):
        self.assertEqual(classify_date(date(2024, 7, 1)), "boundary_day")

    def test_day_after_boundary_is_post(self):
        self.assertEqual(classify_date(date(2024, 7, 2)), "post_boundary")

    def test_missing_date_is_unknown_never_pre_or_post(self):
        self.assertEqual(classify_date(None), "unknown")

    def test_old_and_new_dates_both_sides(self):
        self.assertEqual(classify_date(date(2020, 1, 15)), "pre_boundary")
        self.assertEqual(classify_date(date(2026, 11, 28)), "post_boundary")


class SavingsProvisionTests(unittest.TestCase):
    # BNSS s.531 (proceedings) and BNS s.358 (offences) are separate.
    def test_pending_proceeding_saved_under_bnss531(self):
        r = savings_route_for_proceeding(date(2023, 5, 10), True)
        self.assertEqual(r["provision"], "bnss-531")
        self.assertEqual(r["route"], "saved_under_crpc")

    def test_pending_at_commencement_controls_over_filing_date(self):
        # Even with a post-boundary filing date recorded, pendency at
        # commencement is the operative fact for s.531.
        r = savings_route_for_proceeding(date(2024, 8, 1), True)
        self.assertEqual(r["provision"], "bnss-531")
        self.assertEqual(r["route"], "saved_under_crpc")

    def test_post_boundary_filing_no_savings(self):
        r = savings_route_for_proceeding(date(2024, 7, 15), False)
        self.assertIsNone(r["provision"])
        self.assertEqual(r["route"], "bnss_applies")

    def test_pre_boundary_filing_pendency_unknown_needs_fact(self):
        r = savings_route_for_proceeding(date(2024, 6, 15), None)
        self.assertEqual(r["provision"], "bnss-531")
        self.assertEqual(r["route"], "needs_fact")
        self.assertEqual(r["reason"], "pre_boundary_filing_pendency_unknown")

    def test_no_dates_at_all_needs_fact_not_saved(self):
        r = savings_route_for_proceeding(None, None)
        self.assertIsNone(r["provision"])
        self.assertEqual(r["route"], "needs_fact")

    def test_pre_boundary_offence_saved_under_bns358(self):
        r = savings_route_for_offence(date(2024, 3, 1))
        self.assertEqual(r["provision"], "bns-358")
        self.assertEqual(r["route"], "saved_under_ipc")

    def test_post_boundary_offence_bns_applies(self):
        r = savings_route_for_offence(date(2024, 7, 1))
        self.assertIsNone(r["provision"])
        self.assertEqual(r["route"], "bns_applies")

    def test_offence_date_unknown_needs_fact(self):
        r = savings_route_for_offence(None)
        self.assertIsNone(r["provision"])
        self.assertEqual(r["route"], "needs_fact")

    def test_provisions_never_conflated(self):
        # A pre-boundary offence with a post-boundary filing: BNS s.358
        # applies to the offence, BNSS s.531 does NOT apply to the filing.
        # Neither function may return the other's provision.
        proc = savings_route_for_proceeding(date(2024, 9, 1), False)
        off = savings_route_for_offence(date(2024, 1, 10))
        self.assertNotEqual(proc["provision"], "bns-358")
        self.assertNotEqual(off["provision"], "bnss-531")
        self.assertEqual(off["provision"], "bns-358")


class TransitionTests(unittest.TestCase):
    def test_filed_30_june_pending_at_commencement_saved(self):
        ev = DatesEvidence(dates=_full_dates(
            filing_date=date(2024, 6, 30), pending_at_commencement=True,
            alleged_conduct_date=date(2024, 6, 1), issuing_statute="crpc-125",
        ))
        out = assess_dates(ev)
        self.assertIn("bnss-531", out.savings_applied)
        self.assertIn("bns-358", out.savings_applied)
        self.assertEqual(out.boundaries["filing_date"], "pre_boundary")

    def test_filed_1_july_not_saved(self):
        ev = DatesEvidence(dates=_full_dates(
            filing_date=date(2024, 7, 1), pending_at_commencement=False,
        ))
        out = assess_dates(ev)
        self.assertNotIn("bnss-531", out.savings_applied)
        self.assertEqual(out.boundaries["filing_date"], "boundary_day")

    def test_transition_across_boundary_conduct_pre_filing_post(self):
        # Conduct in June, filed in August: offence-side savings (BNS s.358)
        # applies; proceeding-side savings (BNSS s.531) does not.
        ev = DatesEvidence(dates=_full_dates(
            alleged_conduct_date=date(2024, 6, 20),
            filing_date=date(2024, 8, 10),
            pending_at_commencement=False,
        ))
        out = assess_dates(ev)
        self.assertIn("bns-358", out.savings_applied)
        self.assertNotIn("bnss-531", out.savings_applied)


class ExistingOrderTests(unittest.TestCase):
    def test_bnss144_order_post_order_routes_conditional(self):
        disp = classify_existing_order(ExistingOrder(issuing_statute="bnss-144"))
        self.assertEqual(disp.status, "conditional")
        self.assertIn("existing_order_statute_bnss144", disp.missing_facts)

    def test_crpc125_order_unverified_procedure_needs_fact(self):
        disp = classify_existing_order(ExistingOrder(
            issuing_statute="crpc-125", legacy_order_procedure_verified=None))
        self.assertEqual(disp.status, "needs_fact")
        self.assertIn("legacy_order_procedure_verified", disp.missing_facts)
        self.assertIn("human_legal_review", disp.missing_facts)
        self.assertNotEqual(disp.status, "eligible")

    def test_crpc125_order_verified_procedure_still_conditional_not_eligible(self):
        disp = classify_existing_order(ExistingOrder(
            issuing_statute="crpc-125", legacy_order_procedure_verified=True))
        self.assertEqual(disp.status, "conditional")
        self.assertIn("human_legal_review", disp.missing_facts)

    def test_hma_order_does_not_attach_bnss_post_order_routes(self):
        disp = classify_existing_order(ExistingOrder(issuing_statute="hma-25"))
        self.assertEqual(disp.status, "inapplicable")

    def test_unknown_statute_needs_clarification(self):
        disp = classify_existing_order(ExistingOrder(issuing_statute="unknown"))
        self.assertEqual(disp.status, "needs_fact")
        self.assertIn("existing_order_issuing_statute", disp.missing_facts)


class DoubleRecoveryTests(unittest.TestCase):
    def _order(self, **kw):
        base = {
            "issuing_statute": "bnss-144",
            "claimant": "wife",
            "period_start": date(2024, 8, 1),
            "period_end": date(2025, 7, 31),
        }
        base.update(kw)
        return ExistingOrder(**base)

    def test_same_claimant_overlapping_period_never_eligible(self):
        disp = assess_double_recovery(
            [self._order()], new_route_section="bnss-144",
            new_route_same_claimant=True,
            new_route_period_start=date(2025, 1, 1),
            new_route_period_end=date(2025, 12, 31),
        )
        self.assertIsNotNone(disp)
        self.assertEqual(disp.status, "conditional")
        self.assertIn("existing_order_disclosure_adjustment", disp.missing_facts)
        self.assertIn("overlapping_maintenance_period_disclose_for_adjustment",
                      disp.reason_codes)

    def test_no_existing_orders_no_guard(self):
        self.assertIsNone(assess_double_recovery(
            [], new_route_section="bnss-144", new_route_same_claimant=True))

    def test_different_claimant_no_guard(self):
        self.assertIsNone(assess_double_recovery(
            [self._order()], new_route_section="bnss-144",
            new_route_same_claimant=False))

    def test_same_claimant_period_unknown_still_requires_disclosure(self):
        disp = assess_double_recovery(
            [self._order(period_start=None, period_end=None)],
            new_route_section="bnss-144", new_route_same_claimant=True)
        self.assertIsNotNone(disp)
        self.assertEqual(disp.status, "conditional")
        self.assertIn("existing_order_disclosure_required", disp.reason_codes)

    def test_mwpsc_order_triggers_section_12_election(self):
        disp = assess_double_recovery(
            [self._order(issuing_statute="mwpsc-2007")],
            new_route_section="bnss-144", new_route_same_claimant=True)
        self.assertIsNotNone(disp)
        self.assertEqual(disp.status, "needs_fact")
        self.assertIn("senior_citizens_election", disp.missing_facts)

    def test_claimant_unknown_cannot_clear_guard(self):
        disp = assess_double_recovery(
            [self._order()], new_route_section="bnss-144",
            new_route_same_claimant=None)
        self.assertIsNotNone(disp)
        self.assertEqual(disp.status, "needs_fact")


class MissingContradictoryTests(unittest.TestCase):
    def test_all_dates_missing_needs_fact(self):
        disps = route_date_gaps(DateFields())
        self.assertTrue(disps)
        self.assertTrue(all(d.status == "needs_fact" for d in disps))
        missing = disps[0].missing_facts
        for key in ("alleged_conduct_date", "filing_date",
                    "pendency_at_commencement", "issuing_statute"):
            self.assertIn(key, missing)

    def test_contradictory_paperwork_never_positive(self):
        disps = route_date_gaps(_full_dates(paperwork_contradictory=True))
        self.assertEqual(len(disps), 1)
        self.assertEqual(disps[0].status, "needs_fact")
        self.assertIn("contradictory_paperwork_dates", disps[0].reason_codes)
        self.assertIn("human_legal_review", disps[0].missing_facts)

    def test_full_assessment_contradictory_emits_nothing_positive(self):
        ev = DatesEvidence(
            dates=_full_dates(paperwork_contradictory=True),
            existing_orders=[ExistingOrder(issuing_statute="bnss-144")],
            new_route_section="bnss-144", new_route_same_claimant=True,
        )
        out = assess_dates(ev)
        self.assertTrue(all(d.status != "eligible" for d in out.dispositions))
        self.assertEqual(out.savings_applied, [])

    def test_complete_dates_no_gap_disposition(self):
        out = assess_dates(DatesEvidence(dates=_full_dates()))
        self.assertFalse(any(
            d.status == "needs_fact" and "date_or_statute_fact_missing" in d.reason_codes
            for d in out.dispositions
        ))

    def test_assessment_type(self):
        out = assess_dates(DatesEvidence(dates=_full_dates()))
        self.assertIsInstance(out, DatesAssessment)
        self.assertEqual(out.boundaries["alleged_conduct_date"], "post_boundary")


if __name__ == "__main__":
    unittest.main()

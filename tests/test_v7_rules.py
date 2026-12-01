"""Unit and matrix tests for LAYA v7 schema, Graph v4 reachability, and Stage 2 rules."""

from __future__ import annotations

import json
from pathlib import Path
import unittest

from src.laya_v7_graph import (
    audit_graph_reachability,
    evaluate_stage2_v7,
    layer_a_filter_options,
    load_graph_v4,
)
from src.laya_v7_schema import FactEvidence, IssueEvidence, fact_value, proved_true


class V7RulesTests(unittest.TestCase):
    def test_graph_v4_100pct_reachable_from_declared_entry_points(self):
        audit = audit_graph_reachability()
        self.assertEqual(audit["total_nodes"], 66)
        self.assertEqual(audit["reachable_nodes"], 66)
        self.assertEqual(audit["unreachable_nodes"], [])

    def test_unknown_string_never_coerced_to_true(self):
        facts = {
            "in_scope": "unknown",
            "divorce_asked": "unknown",
            "proceeding_pending_hma": "unknown",
            "being_filed": "unknown",
            "decree": "unknown",
            "money_fact": "yes",
            "joint_property_claim": "unknown",
        }
        self.assertFalse(proved_true(facts, "proceeding_pending_hma"))
        self.assertIsNone(fact_value(facts, "joint_property_claim"))
        out = evaluate_stage2_v7({"maintenance", "joint_property"}, facts)
        # v4.3 (Lane F4, PG-2 M1): money_fact alone no longer keeps
        # pwdva-20 — no domestic-violence / s.12 signal in these facts.
        self.assertEqual(set(out["kept_ids"]), {"bnss-144"})

    def test_layer_a_filters_forbidden_options_before_generation(self):
        g = load_graph_v4()
        nodes = {n["node_id"]: n for n in g["nodes"]}
        opts_m, rem_m = layer_a_filter_options(
            "maintenance:maintenance-root",
            nodes["maintenance:maintenance-root"]["options"],
            {"proceeding_pending_hma": False, "decree": False, "claimant_sex": "male", "child_maintenance_only": False},
        )
        self.assertTrue(any("hma" in r.lower() or "male" in r.lower() for r in rem_m))
        self.assertFalse(any("PWDVA" in o for o in opts_m))

        opts_d, rem_d = layer_a_filter_options(
            "procedure:divorce-gate",
            nodes["procedure:divorce-gate"]["options"],
            {"divorce_asked": True, "mutual_consent": True},
        )
        self.assertTrue(any("13B" in o for o in opts_d))
        self.assertFalse(any("Contested divorce" in o for o in opts_d))
        self.assertTrue(rem_d)

    def test_maintenance_applicability_matrix(self):
        # Wife standard — v4.3 (Lane F4, PG-2 M1): money_fact alone keeps
        # bnss-144 only; pwdva-20 needs a DV / s.12 signal (none here).
        r1 = evaluate_stage2_v7({"maintenance"}, {"claimant_sex": "female", "money_fact": True})
        self.assertEqual(set(r1["kept_ids"]), {"bnss-144"})
        self.assertEqual(r1["court_live"], ["Magistrate"])

        # Male self-maintenance without HMA proceeding -> inapplicable
        r2 = evaluate_stage2_v7({"maintenance"}, {"claimant_sex": "male", "money_fact": True, "child_maintenance_only": False})
        self.assertEqual(r2["kept_ids"], [])

        # Male self-maintenance WITH pending HMA -> HMA 24 only
        r3 = evaluate_stage2_v7({"maintenance"}, {"claimant_sex": "male", "money_fact": True, "proceeding_pending_hma": True})
        self.assertEqual(set(r3["kept_ids"]), {"hma-24"})
        self.assertEqual(r3["court_live"], ["Family Court"])

        # Father claiming for minor child only -> BNSS 144 only (no PWDVA 20)
        r4 = evaluate_stage2_v7(
            {"maintenance"},
            {"claimant_sex": "male", "money_fact": True, "child_maintenance_only": True, "minor_child": True},
        )
        self.assertEqual(set(r4["kept_ids"]), {"bnss-144"})
        self.assertEqual(r4["court_live"], ["Magistrate"])

        # Parent claiming from adult child -> BNSS 144 only
        r5 = evaluate_stage2_v7({"maintenance"}, {"claimant_role": "parent", "money_fact": True})
        self.assertEqual(set(r5["kept_ids"]), {"bnss-144"})

        # Lump sum settlement inside divorce -> HMA 25 only
        r6 = evaluate_stage2_v7(
            {"maintenance", "divorce"},
            {"claimant_sex": "female", "divorce_asked": True, "mutual_consent": True, "lump_sum_settlement": True, "money_fact": True},
        )
        self.assertEqual(set(r6["kept_ids"]), {"hma-25", "hma-13b"})

        # Existing magistrate order arrears/reduction -> BNSS 144 only
        r7 = evaluate_stage2_v7({"maintenance"}, {"claimant_sex": "female", "existing_order_enforcement": True, "money_fact": True})
        self.assertEqual(set(r7["kept_ids"]), {"bnss-144"})

    def test_pwdva_17_18_19_and_22_independence_and_urgent_safety(self):
        # Residence only without violence/coercive eviction -> 17, 19 ONLY (no 18)
        r_res = evaluate_stage2_v7({"residence"}, {"claimant_sex": "female", "residence_claim": True, "explicit_residence_order_only": True})
        self.assertEqual(set(r_res["kept_ids"]), {"pwdva-17", "pwdva-19"})
        self.assertIn("residence", r_res["escalation_kinds"])
        self.assertNotIn("safety", r_res["escalation_kinds"])

        # Violence + compensation without residence -> 18, 22 ONLY (no 17, 19)
        r_vio = evaluate_stage2_v7({"violence", "dv_compensation"}, {"claimant_sex": "female", "violence": True, "dv_injury_comp_asked": True})
        self.assertEqual(set(r_vio["kept_ids"]), {"pwdva-18", "pwdva-22"})
        self.assertIn("safety", r_vio["escalation_kinds"])
        self.assertNotIn("residence", r_vio["escalation_kinds"])

        # Male DV victim -> no PWDVA sections, yet independent urgent safety triggers!
        r_male_dv = evaluate_stage2_v7({"violence"}, {"claimant_sex": "male", "violence": True, "urgent_safety_risk": True})
        self.assertEqual(r_male_dv["kept_ids"], [])
        self.assertIn("safety", r_male_dv["escalation_kinds"])

    def test_hma27_d2_gate_and_joint_property(self):
        # Exclusive Stridhan without HMA -> BNS 316 ONLY
        r1 = evaluate_stage2_v7({"stridhan"}, {"stridhan_claim": True, "stridhan_held_or_disposed": True, "proceeding_pending_hma": False})
        self.assertEqual(set(r1["kept_ids"]), {"bns-316"})

        # Joint property WITHOUT pending/being-filed HMA -> hma-27 conditional (not kept)
        r2 = evaluate_stage2_v7({"joint_property"}, {"joint_property_claim": True, "proceeding_pending_hma": False, "being_filed": False})
        self.assertEqual(r2["kept_ids"], [])
        self.assertEqual(r2["dispositions"]["hma-27"]["status"], "conditional")

        # Joint property WITH being_filed HMA -> hma-27 kept!
        r3 = evaluate_stage2_v7({"joint_property"}, {"joint_property_claim": True, "being_filed": True})
        self.assertEqual(set(r3["kept_ids"]), {"hma-27"})
        self.assertEqual(r3["court_live"], ["Family Court"])
        self.assertIn("fact", r3["escalation_kinds"])

    def test_independent_issues_and_multiturn_fact_override(self):
        # Pending joint property unresolved cannot suppress supported child maintenance
        facts = {
            "claimant_sex": "male",
            "money_fact": True,
            "child_maintenance_only": True,
            "minor_child": True,
            "joint_property_claim": FactEvidence(key="joint_property_claim", status="unknown"),
            "proceeding_pending_hma": False,
        }
        r1 = evaluate_stage2_v7({"maintenance", "joint_property"}, facts)
        self.assertEqual(set(r1["kept_ids"]), {"bnss-144"})

        # User correction turns on being_filed -> adds hma-27 without dropping child maintenance
        facts["joint_property_claim"] = FactEvidence(key="joint_property_claim", status="supported", source="user_confirmation", turn=1)
        facts["being_filed"] = FactEvidence(key="being_filed", status="supported", source="user_confirmation", turn=1)
        r2 = evaluate_stage2_v7({"maintenance", "joint_property"}, facts)
        self.assertEqual(set(r2["kept_ids"]), {"bnss-144", "hma-27"})

    def test_divorce_js_restitution_and_custody_vocab_modes(self):
        r_js = evaluate_stage2_v7({"divorce"}, {"divorce_asked": True, "judicial_separation_only": True})
        self.assertEqual(r_js["kept_ids"], [])

        r_rcr = evaluate_stage2_v7({"restitution"}, {"restitution_asked": True, "divorce_asked": False})
        self.assertEqual(set(r_rcr["kept_ids"]), {"hma-9"})

        # V72-L05 HMGA regime gate (coordinator integration, 2026-11-28):
        # the v3_bundled hmga-1956-s6 companion is blocked ONLY when
        # HMGA is affirmatively inapplicable (denied, or a non-Hindu
        # governing regime — never by analogy). Unknown applicability
        # keeps the legacy companion: the strict version (unknown ->
        # block) removed GT-correct sections for a missing Stage 1 fact
        # key (measured 16-Q 14->11, Kaanoon 14->10) and is a follow-up
        # once Stage 1 emits governing_regime / hmga_applicable.
        r_cust_b = evaluate_stage2_v7({"custody"}, {"custody_claim": True, "proceeding_pending_hma": False}, custody_vocab="v3_bundled")
        self.assertEqual(set(r_cust_b["kept_ids"]), {"gwa-1890", "hmga-1956-s6", "welfare-principle"})

        r_cust_b_blocked = evaluate_stage2_v7(
            {"custody"},
            {
                "custody_claim": True,
                "proceeding_pending_hma": False,
                "governing_regime": "muslim",
            },
            custody_vocab="v3_bundled",
        )
        self.assertEqual(set(r_cust_b_blocked["kept_ids"]), {"gwa-1890", "welfare-principle"})
        self.assertEqual(r_cust_b_blocked["dispositions"]["hmga-1956-s6"]["status"], "inapplicable")

        r_cust_p = evaluate_stage2_v7({"custody"}, {"custody_claim": True, "proceeding_pending_hma": False}, custody_vocab="statutory_primary")
        self.assertEqual(set(r_cust_p["kept_ids"]), {"gwa-1890"})
        self.assertIn("welfare-principle", r_cust_p["applied_principles"])

    def test_prose_v2_safety_and_error_guards(self):
        from src.laya_prose_v2 import prose_forbidden_check, render_prose

        # Unknown string cannot trigger mutual_consent or child wording
        r_unk = render_prose(
            {"kept_ids": ["hma-13b"], "court_live": ["Family Court"], "court_source": "kept", "escalation_kinds": []},
            {"divorce_asked": "yes", "mutual_consent": "unknown", "child_fact": "unknown"},
        )
        self.assertNotIn("13B", r_unk["prose"])
        self.assertNotIn("your child", r_unk["prose"])

        # Recovery escalation without bns-316 must NOT cite Section 316
        r_rec = render_prose(
            {"kept_ids": ["hma-27"], "court_live": ["Family Court"], "court_source": "kept", "escalation_kinds": ["recovery"]},
            {"joint_property_claim": True, "proceeding_pending": True},
        )
        self.assertNotIn("316", r_rec["prose"])
        hits, _ = prose_forbidden_check(r_rec["prose"], ["hma-27"], [], {"joint_property_claim": True, "proceeding_pending": True})
        self.assertEqual(hits, [])

        # Out-of-scope with stale sections never leaks sections
        r_oos = render_prose(
            {"in_scope": False, "kept_ids": ["bnss-144"], "court_live": ["Magistrate"], "court_source": "kept"},
            {},
        )
        self.assertNotIn("144", r_oos["prose"])

        # Invalid enum values return explicit error status and safe handoff
        r_err = render_prose(
            {"kept_ids": ["bnss-144"], "escalation_kinds": ["invented_kind"], "court_live": ["Magistrate"]},
            {},
        )
        self.assertEqual(r_err["status"], "error")
        self.assertNotIn("144", r_err["prose"])

    def test_grounded_isolation_batch_invariance_and_edge_guards(self):
        from src.laya_v7 import assess_v7, assess_v7_batch

        q_cust = "I want my daughter to stay in the house with me after separation."
        q_res = "They changed the lock on our shared house and I cannot enter."
        q_neg = "He has never hit me. What I need is money for our 3-year-old daughter."
        q_oos = "My brother-in-law borrowed 2 lakh rupees from me and refuses to pay it back."
        q_safe = "My husband bought a gold chain lying in our joint locker and there is no dispute about it."
        q_father = "My wife earns well and refuses to pay for our minor daughter's school fees."

        r_cust = assess_v7(q_cust, mode="evidence", custody_vocab="statutory_primary")
        self.assertEqual(set(r_cust["kept_ids"]), {"gwa-1890"})

        r_res = assess_v7(q_res, mode="evidence", custody_vocab="statutory_primary")
        self.assertEqual(set(r_res["kept_ids"]), {"pwdva-17", "pwdva-18", "pwdva-19"})

        r_neg = assess_v7(q_neg, mode="evidence", custody_vocab="statutory_primary")
        # v4.3 (Lane F4, PG-2 M1): the question explicitly denies violence
        # ("He has never hit me"), so pwdva-20 has no DV signal and is out;
        # bnss-144 (child maintenance) still routes.
        self.assertEqual(set(r_neg["kept_ids"]), {"bnss-144"})
        self.assertNotIn("pwdva-18", r_neg["kept_ids"])

        r_oos = assess_v7(q_oos, mode="evidence")
        self.assertFalse(r_oos["in_scope"])
        self.assertEqual(r_oos["kept_ids"], [])
        self.assertEqual(r_oos["court_live"], [])

        r_safe = assess_v7(q_safe, mode="evidence")
        self.assertEqual(r_safe["kept_ids"], [])

        r_father = assess_v7(q_father, mode="evidence", custody_vocab="statutory_primary")
        self.assertEqual(set(r_father["kept_ids"]), {"bnss-144"})

        # Batch permutation invariance: order/neighbors never change per-item decisions
        qs_fwd = [q_cust, q_oos, q_neg, q_safe, q_father]
        qs_rev = list(reversed(qs_fwd))
        b_fwd, _ = assess_v7_batch(qs_fwd, mode="evidence", custody_vocab="statutory_primary")
        b_rev, _ = assess_v7_batch(qs_rev, mode="evidence", custody_vocab="statutory_primary")
        for idx, q_item in enumerate(qs_fwd):
            rev_row = b_rev[len(qs_fwd) - 1 - idx]
            self.assertEqual(b_fwd[idx]["kept_ids"], rev_row["kept_ids"])
            self.assertEqual(b_fwd[idx]["court_live"], rev_row["court_live"])
            self.assertEqual(b_fwd[idx]["escalation_kinds"], rev_row["escalation_kinds"])
            self.assertEqual(b_fwd[idx]["prose"], rev_row["prose"])


class V7EvidenceAnchorTests(unittest.TestCase):
    def test_nothing_in_court_yet_keeps_regular_support_separate(self):
        from src.laya_v7 import assess_v7

        question = (
            "I am his wife, and our marriage certificate names the Hindu Marriage Act. "
            "I want a judge to end this marriage even if my husband will not agree. "
            "Nothing is in court yet. I need money from him to pay for food and rent."
        )
        result = assess_v7(question, mode="evidence")
        self.assertEqual(set(result["kept_statutory_ids"]), {"hma-13", "bnss-144"})

    def test_lay_request_to_pay_lawyer_during_pending_case(self):
        from src.laya_v7 import assess_v7
        from src.laya_v7_evidence import extract_grounded_v7

        question = (
            "I am his wife. My divorce petition under the Hindu Marriage Act is already being heard. "
            "I only need him to pay for my lawyer and travel while this case goes on. "
            "I do not want a separate monthly payment."
        )
        facts = extract_grounded_v7(question)["facts"]
        self.assertTrue(proved_true(facts, "interim_asked"))
        self.assertEqual(facts["interim_asked"].span.text, "I only need him to pay for my lawyer")
        self.assertEqual(assess_v7(question, mode="evidence")["kept_statutory_ids"], ["hma-24"])

    def test_divorce_filing_as_context_is_distinct_from_a_divorce_request(self):
        from src.laya_v7_evidence import extract_grounded_v7

        question = (
            "My wife lives in my flat. I have not filed for divorce. "
            "Can I ask her to leave after filing for divorce?"
        )
        self.assertFalse(proved_true(extract_grounded_v7(question)["facts"], "divorce_asked"))
        mixed = question + " I also want to file for divorce now."
        facts = extract_grounded_v7(mixed)["facts"]
        self.assertTrue(proved_true(facts, "divorce_asked"))
        span = facts["divorce_asked"].span
        self.assertIsNotNone(span)
        self.assertEqual(span.text, "file for divorce")
        self.assertEqual(mixed[span.start:span.end], span.text)
        self.assertGreater(span.start, len(question))

    """Lane 03 (recall swarm, C4): regression tests for the hardened
    evidence anchors in src/laya_v7_evidence.py. Fact-level checks use
    extract_grounded_v7 directly; a few end-to-end checks use assess_v7
    (mode="evidence") to pin the graph-visible behaviour, including the
    H13 guard: "money for my son's school fees" with NO exclusivity
    signal must NOT set child_maintenance_only (that would gate out
    pwdva-20 monetary relief for the wife)."""

    def _fact(self, text, key):
        from src.laya_v7_evidence import extract_grounded_v7

        return extract_grounded_v7(text)["facts"][key].status

    def _issue(self, text, key):
        from src.laya_v7_evidence import extract_grounded_v7

        return extract_grounded_v7(text)["issues"][key].intent

    def test_lockout_and_residence_story_forms(self):
        self.assertEqual(self._issue("He locked the door and would not let me in.", "residence"), "requested")
        self.assertEqual(self._fact("He locked the door and would not let me in.", "coercive_eviction_or_lockout"), "supported")
        self.assertEqual(
            self._issue("My mother-in-law asked me to leave my matrimony house and I was not taken back.", "residence"),
            "requested",
        )

    def test_dv_compensation_and_its_negation(self):
        self.assertEqual(
            self._issue(
                "He keeps beating me and fractured my hand. I want compensation for this mental harassment.",
                "dv_compensation",
            ),
            "requested",
        )
        # Explicitly declined compensation must not mint the claim, even
        # though "violence" is present in the same sentence.
        self.assertEqual(
            self._issue("I am not asking for compensation. I only want the violence at home to stop.", "dv_compensation"),
            "uncertain",
        )
        self.assertEqual(
            self._issue("I am not asking for compensation. I only want the violence at home to stop.", "violence"),
            "requested",
        )
        # Bare "violence" (not just "violent") is a violence signal.
        self.assertEqual(self._issue("I only want the violence at home to stop.", "violence"), "requested")

    def test_explicit_residence_order(self):
        self.assertEqual(
            self._fact("The court passed an order saying I can live in the house.", "explicit_residence_order_only"),
            "supported",
        )

    def test_stridhan_held_safe_and_refusal(self):
        self.assertEqual(self._issue("He will not give the gold back.", "stridhan"), "requested")
        # Gold safe with her parents = no claim (issue negated by design).
        self.assertEqual(self._issue("My stridhan is kept with my parents for safety.", "stridhan"), "denied")
        self.assertEqual(
            self._fact("My stridhan is kept with my parents for safety.", "stridhan_safe_in_own_possession"),
            "supported",
        )
        # An explicit refusal beats a possession statement in the same text.
        self.assertEqual(
            self._issue("He will not give the gold back. My stridhan is with my parents for safety.", "stridhan"),
            "requested",
        )
        # "Still with them" is held, even with no demand yet made.
        self.assertEqual(
            self._fact("Please help me. My gold is still with them, but I have never demanded it.", "stridhan_claim"),
            "supported",
        )

    def test_restitution_not_custody(self):
        self.assertEqual(
            self._issue("I want my husband to return home and live with me as husband and wife.", "restitution"),
            "requested",
        )
        self.assertEqual(
            self._issue("I want my husband to return home and live with me as husband and wife.", "custody"),
            "uncertain",
        )

    def test_decree_forms(self):
        self.assertEqual(self._fact("The court gave the divorce decree.", "decree"), "supported")

    def test_child_only_decimal_age_minor_speaker_and_nothing_for_myself(self):
        self.assertEqual(
            self._fact("I want maintenance only for my 2.5 yrs old son.", "child_maintenance_only"),
            "supported",
        )
        self.assertEqual(
            self._fact("I am 15 years old. Can I ask for support for myself?", "child_maintenance_only"),
            "supported",
        )
        self.assertEqual(
            self._fact("I am a 4-year-old child, and my father gives nothing for my studies. I need maintenance for my education.", "child_maintenance_only"),
            "supported",
        )
        # "nothing for myself" is a child-only signal, not a self-ask.
        self.assertEqual(
            self._fact("I want maintenance only for my child's education, nothing for myself.", "child_maintenance_only"),
            "supported",
        )
        # ...while a plain self-ask is not child-only.
        self.assertEqual(
            self._fact("I want maintenance for myself, not for my child.", "child_maintenance_only"),
            "denied",
        )

    def test_judicial_separation_paraphrase(self):
        self.assertEqual(
            self._fact(
                "We have been living apart for two years under a court order, but I do not want a divorce.",
                "judicial_separation_only",
            ),
            "supported",
        )
        self.assertEqual(
            self._issue(
                "We have been living apart for two years under a court order, but I do not want a divorce.",
                "divorce",
            ),
            "denied",
        )

    def test_nobody_negation_masks(self):
        # Coordinated denial: neither violence nor coercive lockout may fire.
        self.assertEqual(self._issue("Nobody has hit me or locked me out.", "violence"), "denied")
        self.assertEqual(
            self._fact("Nobody has hit me or locked me out.", "coercive_eviction_or_lockout"),
            "denied",
        )

    def test_mutual_and_divorce_soft_negations(self):
        self.assertEqual(self._fact("He refuses to agree to a mutual divorce.", "mutual_consent"), "denied")
        self.assertEqual(self._issue("She is not agreeing for the divorce.", "divorce"), "denied")
        self.assertEqual(
            self._issue("She will not agree to end the marriage, so a divorce is not possible now.", "divorce"),
            "denied",
        )

    def test_oos_override_and_rescue(self):
        self.assertEqual(self._fact("My wife's manager harasses her at work.", "in_scope"), "denied")
        self.assertEqual(
            self._fact(
                "My husband beats me and will not give my stridhan back. My husband's landlord also threatens us.",
                "in_scope",
            ),
            "supported",
        )

    def test_procedure_issue(self):
        self.assertEqual(
            self._issue("How do I proceed legally? What is the time limit to appeal?", "procedure"),
            "requested",
        )
        self.assertEqual(
            self._fact("What papers do I need to file a case for maintenance?", "procedure_how_to_asked"),
            "supported",
        )

    def test_h13_no_exclusivity_no_child_only(self):
        # Regression guard (16-Q H13): "money for my son's school fees"
        # with no "only" anywhere is a complaint about unpaid child
        # expenses, NOT a child-only claim. child_only=True here gates out
        # pwdva-20 for the wife (14/16 -> 13/16 on 2026-11-27).
        self.assertEqual(
            self._fact(
                "He beats me, throws me out of the house and gives no money for my son's school fees.",
                "child_maintenance_only",
            ),
            "denied",
        )

    def test_school_fees_pending_existing_order_interim(self):
        self.assertEqual(
            self._fact(
                "He is only paying her school fees excluding school bus transport, school dress.",
                "school_fees_fact",
            ),
            "supported",
        )
        self.assertEqual(self._fact("My divorce case goes on.", "proceeding_pending_hma"), "supported")
        self.assertEqual(
            self._fact(
                "The court ordered my husband to pay maintenance but he has not paid since January.",
                "existing_order_enforcement",
            ),
            "supported",
        )
        self.assertEqual(self._fact("What support can I get during the case?", "interim_asked"), "supported")

    def test_joint_name_and_final_settlement_and_kaanoon_custody(self):
        self.assertEqual(self._issue("Our flat is in joint name.", "joint_property"), "requested")
        self.assertEqual(
            self._issue("My husband agreed to pay 14 lakh final settlement to end the litigations.", "divorce"),
            "requested",
        )
        self.assertEqual(self._issue("He is not ready to give me my son.", "custody"), "requested")

    def test_end_to_end_h13_keeps_pwdva20(self):
        from src.laya_v7 import assess_v7

        r = assess_v7(
            "He beats me, throws me out of the house and gives no money for my son's school fees.",
            mode="evidence",
        )
        self.assertEqual(
            set(r["kept_ids"]), {"bnss-144", "pwdva-17", "pwdva-18", "pwdva-19", "pwdva-20"}
        )

    def test_end_to_end_lockout_and_child_only_father(self):
        from src.laya_v7 import assess_v7

        r = assess_v7("He locked the door and would not let me in.", mode="evidence")
        self.assertEqual(set(r["kept_ids"]), {"pwdva-17", "pwdva-18", "pwdva-19"})
        r = assess_v7(
            "My wife earns well and refuses to pay for our minor daughter's school fees.",
            mode="evidence",
        )
        self.assertEqual(set(r["kept_ids"]), {"bnss-144"})

    def test_interim_request_scope(self):
        from src.laya_v7 import assess_v7

        for text, expected in (
            (
                "My divorce case has been going on for a year and I have no income. "
                "Can I get monthly money while the case is pending?",
                {"hma-24"},
            ),
            (
                "I am a wife. My Hindu Marriage Act divorce case is pending. I only want interim maintenance "
                "in the divorce case, but I also need monthly support because my husband stopped paying me.",
                {"bnss-144", "hma-24"},
            ),
        ):
            with self.subTest(text=text):
                self.assertEqual(set(assess_v7(text, mode="evidence")["kept_statutory_ids"]), expected)

    def test_tenants_eviction_is_separate_from_speakers_protection_request(self):
        from src.laya_v7 import assess_v7

        result = assess_v7(
            "Our tenant has an eviction notice. My husband threatened to hurt me, and I need a protection order.",
            mode="evidence",
        )
        self.assertEqual(result["kept_statutory_ids"], ["pwdva-18"])
        self.assertIn("safety", result["escalation_kinds"])

    def test_divorce_request_survives_spouses_refused_consent(self):
        from src.laya_v7 import assess_v7

        result = assess_v7(
            "My spouse and I have lived apart for a year. He is not agreeing on mutual divorce. "
            "Can I file and ask for divorce or judicial separation?",
            mode="evidence",
        )
        self.assertEqual(result["kept_statutory_ids"], ["hma-13"])

    def test_custody_procedure_confusion_does_not_retract_request(self):
        from src.laya_v7 import assess_v7

        result = assess_v7(
            "I need custody, but I am confused about custody procedure. I want custody of my son.",
            mode="evidence",
        )
        self.assertIn("gwa-1890", result["kept_statutory_ids"])

    def test_hybrid_preserves_grounded_conflicting_custody_intent(self):
        from pathlib import Path
        from unittest.mock import patch

        from src import laya_integrated

        with patch.object(laya_integrated, "_predict_classifier", side_effect=AssertionError("grounded conflict overridden")):
            issues, facts, _ = laya_integrated._auto_stage1(
                "I want custody. Actually, no. I cannot decide.", "en", Path("unused"),
            )
        self.assertEqual(facts["custody_claim"].status, "conflicting")
        self.assertEqual(issues["custody"].intent, "uncertain")

    def test_first_person_threat_survives_background_and_followup_questions(self):
        from src.laya_v7 import assess_v7

        for text in (
            "My sister's husband refuses to pay her maintenance. He is threatening to kill me tonight. I need protection.",
            "My sister's husband is armed and says he will kill me tonight. I need a court order to protect me.",
            "My husband is threatening to kill me tonight, so what if he comes back now?",
        ):
            with self.subTest(text=text):
                self.assertIn("safety", assess_v7(text, mode="evidence")["escalation_kinds"])
        hypothetical = "What if my husband threatens to kill me one day?"
        self.assertNotIn("safety", assess_v7(hypothetical, mode="evidence")["escalation_kinds"])

    def test_english_conflicts_procedure_incidental_and_kaanoon_guards(self):
        from src.laya_v7 import assess_v7
        from src.laya_v7_evidence import extract_grounded_v7

        # Conflicted custody/maintenance/residence yield conflicting status and do not mint routes.
        for txt, fact_key in (
            (
                "I want custody of my son. Actually, no, let my husband keep our son with him. I cannot decide what is best.",
                "custody_claim",
            ),
            (
                "One moment I want monthly support, the next moment I feel I should not take any money from him. I am confused about what to ask for.",
                "money_fact",
            ),
            (
                "One moment I want to stay in my home, the next moment I want to move out. I am confused about the house.",
                "residence_claim",
            ),
        ):
            with self.subTest(txt=txt):
                ev = extract_grounded_v7(txt)
                self.assertEqual(ev["facts"][fact_key].status, "conflicting")
                self.assertEqual(assess_v7(txt, mode="evidence")["kept_statutory_ids"], [])

        # Mixed custody conflict + unambiguous maintenance still keeps bnss-144 only.
        mixed_txt = (
            "One moment I feel my son belongs with me, then I wonder whether my son should stay with the father. "
            "I am confused about custody. My husband earns thirty thousand rupees a month but sends me nothing for food and rent."
        )
        mixed_ev = extract_grounded_v7(mixed_txt)
        self.assertEqual(mixed_ev["facts"]["custody_claim"].status, "conflicting")
        self.assertEqual(assess_v7(mixed_txt, mode="evidence")["kept_statutory_ids"], ["bnss-144"])

        # Procedure-only maintenance & third-party mother-in-law stories emit no substantive maintenance route.
        for proc_or_3p in (
            "What papers do I need to file a case for maintenance? I want to know which documents to carry to court.",
            "How much does it cost to file a case in court? Do I have to pay any court fees for a maintenance case?",
            "My mother-in-law is not treated well by her son and daughter-in-law. She gets no money for food or medicines. What help can she get?",
        ):
            with self.subTest(q=proc_or_3p):
                self.assertEqual(assess_v7(proc_or_3p, mode="evidence")["kept_statutory_ids"], [])

        # Incidental negative birth certificate and agreed settlement guards.
        self.assertEqual(
            assess_v7(
                "My daughter has no birth certificate yet, but that is not my question today. "
                "I only want to ask about maintenance for my daughter.",
                mode="evidence",
            )["kept_statutory_ids"],
            ["bnss-144"],
        )
        self.assertEqual(
            assess_v7(
                "My husband and I both agree to end the marriage, and we have agreed on maintenance and our son's custody. "
                "We want a mutual consent divorce.",
                mode="evidence",
            )["kept_statutory_ids"],
            ["hma-13b"],
        )
        self.assertEqual(
            set(assess_v7(
                "My divorce case is already pending in the Family Court. I need money to live on while the case goes on.",
                mode="evidence",
            )["kept_statutory_ids"]),
            {"bnss-144", "hma-24"},
        )
        # Minor speaker <=12 asking education support is not claiming child custody.
        self.assertEqual(
            assess_v7(
                "I am a 4-year-old child, and my father gives nothing for my studies. I need maintenance for my education. "
                "Which court should I go to for maintenance and my child's custody?",
                mode="evidence",
            )["kept_statutory_ids"],
            ["bnss-144"],
        )
        # Historical empty threat followed by "nothing happened after that".
        self.assertEqual(
            assess_v7(
                "Two years ago my husband threatened to throw me out of the house, but nothing happened after that. "
                "I only want to know about getting a divorce now.",
                mode="evidence",
            )["kept_statutory_ids"],
            ["hma-13"],
        )
        # Husband-side cruelty + eviction question should not receive PWDVA sections; landlord suit is OOS.
        husband_r = assess_v7(
            "I am married since last 10 yrs and living in a company provided residence. "
            "I am planning for divorce on ground of mental cruelty caused by her due to her adulterous behaviour. "
            "After filing of divorce can i force her to evict the house?",
            mode="evidence",
        )
        self.assertEqual(husband_r["kept_statutory_ids"], ["hma-13"])
        self.assertEqual(
            assess_v7(
                "Rent agreement expired and we served notice. Our tenant (husband) left and his wife lives in our flat "
                "while their divorce case is ongoing. What are our chances of getting our flat fast by filing eviction suit?",
                mode="evidence",
            )["kept_statutory_ids"],
            [],
        )
        # Mother custody questions and husband typo-laden child/wife recovery asks.
        companions = {"hmga-1956-s6", "welfare-principle"}
        e02 = assess_v7(
            "Q1- How can i ensure that kids remain together and with mother? "
            "Q2 - Can he forcefully take away kids either from my rented place or school? "
            "If yes, what are my legal options to get kids?",
            mode="evidence",
        )["kept_statutory_ids"]
        self.assertEqual(set(e02) - companions, {"gwa-1890"})
        for rest_cust in (
            "My father inlaw had forcefully taken my wfe to his home.incase i bring back her and my 9monthold child back to my home bysome way.wht i can do to get thm back safely and in less time",
            "If i filed habeous writ against inlaws and they through some mediator are askng me to come to their home and take away my wfe and Child. Shall i go and brng her back?",
        ):
            with self.subTest(txt=rest_cust):
                kept = set(assess_v7(rest_cust, mode="evidence")["kept_statutory_ids"])
                self.assertEqual(kept - companions, {"gwa-1890", "hma-9"})


if __name__ == "__main__":
    unittest.main()

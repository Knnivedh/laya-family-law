"""Unit and integration tests for Phase 1 Groq hybrid Stage 1 & Phase 2 v7.2 routing."""

from __future__ import annotations

import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src import laya_llm_stage1 as llm_s1
from src.laya_chat_api import MAX_TEXT_LENGTH, assess_conversation, resolve_backend
from src.laya_runtime import assess_turn


def _fake_stream_chunk(content: str = "", finish_reason: str | None = None, usage: dict | None = None):
    delta = SimpleNamespace(content=content, reasoning=None)
    choice = SimpleNamespace(delta=delta, finish_reason=finish_reason)
    return SimpleNamespace(choices=[choice], usage=usage)


class RoundRobinPoolTests(unittest.TestCase):
    def test_long_rate_limit_falls_back_without_waiting_out_the_http_request(self):
        class RateLimited(Exception):
            status_code = 429
            response = SimpleNamespace(headers={"retry-after": "90"})

        create = unittest.mock.Mock(side_effect=RateLimited())
        pool = llm_s1.RoundRobinGroqPool(
            ["test-key"],
            client_factory=lambda _: SimpleNamespace(
                chat=SimpleNamespace(completions=SimpleNamespace(create=create)),
            ),
        )
        with patch.object(llm_s1, "sleep") as sleep:
            with self.assertRaises(RateLimited):
                llm_s1.call_groq_stage1_raw(pool, "I want a divorce.")
            with self.assertRaisesRegex(RuntimeError, "cooling down"):
                llm_s1.call_groq_stage1_raw(pool, "I also want maintenance.")
        sleep.assert_not_called()
        create.assert_called_once()

    def test_conflicting_duplicate_output_fields_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate LLM Stage-1 JSON key"):
            llm_s1._strip_reasoning_and_parse_json(
                '{"facts":{"violence":{"status":"supported","status":"denied"}}}'
            )

    def test_truncated_stream_is_rejected_even_with_parseable_json(self):
        pool = llm_s1.RoundRobinGroqPool(
            ["test-key"],
            client_factory=lambda _: SimpleNamespace(
                chat=SimpleNamespace(completions=SimpleNamespace(
                    create=lambda **kwargs: [_fake_stream_chunk('{"facts": {}}', finish_reason="length")],
                )),
            ),
        )
        with self.assertRaisesRegex(ValueError, "ended on the token limit"):
            llm_s1.call_groq_stage1_raw(pool, "I want maintenance.")

    def test_sequential_rotation_and_429_failover(self):
        called_keys: list[str] = []

        class _Err429(Exception):
            status_code = 429
            response = SimpleNamespace(headers={"retry-after": "30"})

        class _Client:
            def __init__(self, key: str):
                self.key = key
                self.chat = SimpleNamespace(completions=self)

            def create(self, **kwargs):
                called_keys.append(self.key)
                if self.key == "k1":
                    raise _Err429("rate limited")
                payload = json.dumps({
                    "laya_keywords": ["divorce"],
                    "normalized_laya_query": "Wife wants divorce.",
                    "claimant": {"sex": "F", "role": "spouse", "in_scope": "supported", "domestic_relationship": "supported"},
                    "enums": {"governing_act": "unknown"},
                    "issues": {"divorce": {"intent": "requested", "quote": "I want divorce."}},
                    "facts": {"divorce_asked": {"status": "supported", "subject": "claimant", "beneficiary": "claimant", "modality_time": "present", "quote": "I want divorce."}},
                })
                return [_fake_stream_chunk(payload, finish_reason="stop", usage={"total_tokens": 100})]

        pool = llm_s1.RoundRobinGroqPool(["k1", "k2", "k3"], client_factory=_Client)
        parsed, meta = llm_s1.call_groq_stage1_raw(pool, "I want divorce.")
        self.assertEqual(called_keys, ["k1", "k2"])
        self.assertEqual(meta["api_key_slot"], "2/3")
        self.assertIn("divorce", parsed["issues"])

        # Next call rotates to k3, then k2 (since k1 is cooling down)
        _, meta2 = llm_s1.call_groq_stage1_raw(pool, "I want divorce.")
        _, meta3 = llm_s1.call_groq_stage1_raw(pool, "I want divorce.")
        self.assertEqual((meta2["api_key_slot"], meta3["api_key_slot"]), ("3/3", "2/3"))


class VerbatimGroundingAndV72Tests(unittest.TestCase):
    def test_background_child_cannot_self_authorize_custody_in_statutory_signals(self):
        quote = "our daughter was six when we separated"
        payload, audit = llm_s1.project_groq_stage1(
            f"I want to end my marriage. {quote.capitalize()}.",
            {
                "claimant": {"role": "spouse"},
                "enums": {"governing_act": "hma"},
                "issues": {"custody": {"intent": "requested", "quote": quote}},
                "facts": {"custody_claim": {"status": "supported", "quote": quote}},
                "statutory_signals": {
                    "custody_disputed_or_asked": {"status": "supported", "quote": quote},
                    "visitation_asked": {"status": "supported", "quote": quote},
                },
            },
        )
        self.assertNotIn("custody", payload["issues"])
        for key in ("custody_claim", "child_fact", "minor_child", "guardianship_subject", "hmga_applicable"):
            self.assertNotIn(key, payload["facts"])
        self.assertEqual(payload["llm_metadata"]["statutory_signals"], {})
        self.assertTrue(audit["custody_background_fp_pruned"])

    def test_custody_quote_in_denial_hypothetical_and_report_cannot_route(self):
        for question in (
            "I am not asking for custody. I only want my wedding gifts back.",
            "I am not asking for custody or visitation. I only want my wedding gifts back.",
            "If she takes him away, I would ask for custody. For now I only want a divorce.",
            'My uncle said "ask for custody". I want a divorce.',
        ):
            with self.subTest(question=question):
                payload, _ = llm_s1.project_groq_stage1(question, {
                    "issues": {"custody": {"intent": "requested", "quote": "custody"}},
                    "facts": {"custody_claim": {"status": "supported", "quote": "custody"}},
                    "statutory_signals": {"custody_disputed_or_asked": {"quote": "custody"}},
                })
                self.assertNotIn("custody", payload["issues"])
                self.assertNotIn("custody_claim", payload["facts"])
                self.assertFalse(payload["llm_metadata"]["explicit_signals"]["has_explicit_custody_words"])
                self.assertEqual(payload["llm_metadata"]["statutory_signals"], {})

    def test_grounded_implicit_custody_survives_in_english_and_hinglish(self):
        for question, quote in (
            ("Can I get my daughter back?", "get my daughter back"),
            ("Kya meri beti mujhe mil sakti hai?", "meri beti mujhe mil sakti hai"),
        ):
            with self.subTest(quote=quote):
                payload, _ = llm_s1.project_groq_stage1(question, {
                    "issues": {"custody": {"intent": "requested", "quote": quote}},
                    "facts": {"custody_claim": {"status": "supported", "quote": quote}},
                    "statutory_signals": {"custody_disputed_or_asked": {"quote": quote}},
                })
                self.assertIn("custody", payload["issues"])
                self.assertIn("custody_claim", payload["facts"])
                self.assertTrue(payload["llm_metadata"]["explicit_signals"]["has_explicit_custody_words"])
                self.assertIn("custody_disputed_or_asked", payload["llm_metadata"]["statutory_signals"])

    def test_critic_respects_grounded_custody_and_keeps_additions_to_empty_issues(self):
        question = "I want custody of our eight-year-old son. I also want a divorce."
        payload, _ = llm_s1.project_groq_stage1(question, {
            "facts": {"custody_claim": {"status": "supported", "quote": "I want custody"}},
        })
        with patch.object(llm_s1, "call_groq_stage1_raw", return_value=({
            "custody_is_background_only": True,
            "add_issues": {"divorce": {"intent": "requested", "quote": "want a divorce"}},
        }, {})):
            llm_s1._run_contrastive_critic(None, question, payload, [], "test")
        self.assertIn("custody_claim", payload["facts"])
        self.assertIn("divorce", payload["issues"])
        self.assertIn("divorce_asked", payload["facts"])

    def test_critic_cannot_add_denied_or_hypothetical_evidence(self):
        question = "I do not want custody. Someone told me to ask for a protection order."
        payload, _ = llm_s1.project_groq_stage1(question, {})
        with patch.object(llm_s1, "call_groq_stage1_raw", return_value=({
            "add_issues": {"custody": {"quote": "custody"}},
            "add_facts": {
                "custody_claim": {"status": "denied", "quote": "custody"},
                "protection_asked": {"modality_time": "hypothetical", "quote": "ask for a protection order"},
            },
            "add_signals": {"visitation_asked": {"quote": "custody"}},
        }, {})):
            llm_s1._run_contrastive_critic(None, question, payload, [], "test")
        self.assertNotIn("custody", payload["issues"])
        self.assertNotIn("custody_claim", payload["facts"])
        self.assertNotIn("protection_asked", payload["facts"])
        self.assertEqual(payload["llm_metadata"]["statutory_signals"], {})

    def test_separate_money_and_abuse_facts_do_not_infer_linked_monetary_loss(self):
        question = "My husband insulted me years ago. I need monthly support for our daughter."
        payload, _ = llm_s1.project_groq_stage1(question, {
            "facts": {
                "harm_verbal_emotional": {"status": "supported", "quote": "insulted me years ago"},
                "money_fact": {"status": "supported", "quote": "monthly support for our daughter"},
            },
        })
        self.assertIn("money_fact", payload["facts"])
        self.assertIn("harm_verbal_emotional", payload["facts"])
        self.assertNotIn("monetary_loss_linked", payload["facts"])

    def test_rejects_ungrounded_quotes_unknown_keys_and_hypotheticals(self):
        question = "My sister suffers daily threats and her husband threatens to sell the house."
        parsed = {
            "laya_keywords": ["domestic violence", "eviction threat"],
            "normalized_laya_query": "Aggrieved sister seeks protection and residence order.",
            "claimant": {"sex": "F", "role": "spouse", "narrator_is_third_party": True, "in_scope": "supported", "domestic_relationship": "supported"},
            "enums": {"governing_act": "unknown"},
            "issues": {
                "violence": {"intent": "requested", "quote": "daily threats"},
                "residence": {"intent": "requested", "quote": "nonexistent fabricated phrase"},
            },
            "facts": {
                "violence": {"status": "supported", "modality_time": "present", "quote": "daily threats"},
                "coercive_eviction_or_lockout": {"status": "supported", "modality_time": "hypothetical", "quote": "sell the house"},
                "invented_bad_key": {"status": "supported", "modality_time": "present", "quote": "daily threats"},
            },
        }
        payload, audit = llm_s1.project_groq_stage1(question, parsed)
        self.assertIn("violence", payload["issues"])
        self.assertNotIn("residence", payload["issues"])
        self.assertEqual(audit["dropped_non_verbatim_issues"], ["residence"])
        self.assertEqual(audit["unknown_fact_keys_ignored"], ["invented_bad_key"])
        self.assertEqual(audit["hypothetical_or_quoted_filtered"], ["coercive_eviction_or_lockout"])

    def test_phase2_sma28_delivers_and_dual_act_clarifies_cleanly(self):
        # 1. Grounded SMA mutual consent unlocks sma-28 cleanly in chat API
        sma_q = (
            "Our marriage was registered under the Special Marriage Act two years ago. "
            "We have lived apart for over one year and mutually agree to dissolve our marriage."
        )
        fake_sma = {
            "laya_keywords": ["mutual consent divorce", "special marriage act"],
            "normalized_laya_query": sma_q,
            "claimant": {"sex": "M", "role": "spouse", "in_scope": "supported", "domestic_relationship": "supported"},
            "enums": {
                "governing_act": "sma",
                "lived_apart_duration": "ge_1_year",
                "relief_sought": "dissolution",
            },
            "issues": {"divorce": {"intent": "requested", "quote": "mutually agree to dissolve our marriage"}},
            "facts": {
                "divorce_asked": {"status": "supported", "modality_time": "present", "quote": "mutually agree to dissolve our marriage"},
                "mutual_consent": {"status": "supported", "modality_time": "present", "quote": "mutually agree to dissolve our marriage"},
                "marriage_registered_under_sma": {"status": "supported", "modality_time": "present", "quote": "registered under the Special Marriage Act"},
                "governing_act_confirmed": {"status": "supported", "modality_time": "present", "quote": "registered under the Special Marriage Act"},
                "unable_to_live_together": {"status": "supported", "modality_time": "present", "quote": "lived apart for over one year"},
            },
        }
        proj, _ = llm_s1.project_groq_stage1(sma_q, fake_sma)
        with patch.object(llm_s1, "extract_groq_stage1", return_value=proj), patch.dict(os.environ, {"GROQ_API_KEYS": "dummy", "LAYA_LLM_ALWAYS": "1"}):
            res = assess_conversation({"messages": [{"text": sma_q}]}, extractor_mode="llm_hybrid")
        self.assertEqual(res["status"], "assessment")
        self.assertEqual([p["id"] for p in res["provisions"]], ["sma-28"])
        self.assertNotIn("review_reason", res)

        # 2. Dual Hindu + SMA text prompts sma_registered_governs boolean clarification cleanly
        dual_q = (
            "We got married under the Hindu Marriage Act and later registered our marriage under the Special Marriage Act. "
            "I want a judicial separation from my husband."
        )
        t1 = assess_conversation({"messages": [{"text": dual_q}]}, extractor_mode="evidence")
        self.assertEqual(t1["status"], "needs_clarification")
        self.assertEqual(t1["questions"][0]["id"], "sma_registered_governs")
        t2 = assess_conversation(
            {"messages": [{"text": dual_q}, {"text": "Yes.", "answers": {"sma_registered_governs": True}}]},
            extractor_mode="evidence",
        )
        self.assertEqual(t2["status"], "assessment")
        self.assertEqual([p["id"] for p in t2["provisions"]], ["sma-23"])

    def test_phase2_muslim_gap_handoff_and_pwdva21_and_long_chunking(self):
        # Muslim divorce surfaces gap_handoffs while keeping unsupported_personal_marriage_law contract
        muslim_q = "We married by nikah under Muslim personal law and I want dissolution of marriage."
        fake_muslim = {
            "laya_keywords": ["muslim divorce", "nikah"],
            "normalized_laya_query": muslim_q,
            "claimant": {"sex": "F", "role": "spouse", "in_scope": "supported", "domestic_relationship": "supported"},
            "enums": {"governing_act": "muslim", "relief_sought": "dissolution"},
            "issues": {"divorce": {"intent": "requested", "quote": "I want dissolution of marriage"}},
            "facts": {
                "divorce_asked": {"status": "supported", "modality_time": "present", "quote": "I want dissolution of marriage"},
                "governing_act_confirmed": {"status": "supported", "modality_time": "present", "quote": "Muslim personal law"},
            },
        }
        proj, _ = llm_s1.project_groq_stage1(muslim_q, fake_muslim)
        with patch.object(llm_s1, "extract_groq_stage1", return_value=proj), patch.dict(os.environ, {"GROQ_API_KEYS": "dummy", "LAYA_LLM_ALWAYS": "1"}):
            res = assess_conversation({"messages": [{"text": muslim_q}]}, extractor_mode="llm_hybrid")
        self.assertEqual(res["status"], "needs_review")
        self.assertEqual(res.get("review_reason"), "unsupported_personal_marriage_law")
        self.assertTrue(any(g["id"] == "dmma-1939-s2" for g in res.get("gap_handoffs", [])))

        # >4000 char input no longer fails HTTP 400 / InvalidRequest
        long_q = ("My husband beat me and threw me out of our home. " * 110) + "I want a protection order now."
        self.assertGreater(len(long_q), 4500)
        self.assertLessEqual(len(long_q), MAX_TEXT_LENGTH)
        chunks = llm_s1.segment_question_chunks(long_q, max_chars=3400)
        self.assertGreaterEqual(len(chunks), 2)
        res_long = assess_conversation({"messages": [{"text": long_q}]}, extractor_mode="evidence")
        self.assertIn("pwdva-18", [p["id"] for p in res_long["provisions"]])

    def test_offline_llm_hybrid_degrades_gracefully_and_skips_bare_ack(self):
        backend, _ = resolve_backend("llm_hybrid")
        self.assertIn(backend, ("llm_hybrid", "classifier", "evidence"))
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GROQ_API_KEYS", None)
            os.environ.pop("GROQ_API_KEY", None)
            r, _ = assess_turn(None, "My husband stopped paying maintenance.", mode="llm_hybrid", device="cpu")
            self.assertIsNone(r["error"])
            self.assertIn("bnss-144", r["kept_statutory_ids"])
            self.assertIsNone(llm_s1.should_escalate_to_llm("Yes.", {}))

    def test_multiturn_replay_uses_stage1_cache_without_duplicate_api_calls(self):
        q = "I want to divorce my wife after two years separation and keep our 6 year old child."
        calls = {"count": 0}
        llm_s1._STAGE1_CACHE.clear()

        def _fake_raw(pool, chunk_text, **kwargs):
            calls["count"] += 1
            return {
                "laya_keywords": ["divorce", "custody"],
                "normalized_laya_query": q,
                "claimant": {"sex": "M", "role": "spouse", "in_scope": "supported", "domestic_relationship": "supported"},
                "enums": {"governing_act": "unknown", "child_age_band": "five_or_over"},
                "issues": {"divorce": {"intent": "requested", "quote": "divorce my wife"},
                           "custody": {"intent": "requested", "quote": "keep our 6 year old child"}},
                "facts": {"divorce_asked": {"status": "supported", "quote": "divorce my wife"},
                          "custody_claim": {"status": "supported", "quote": "keep our 6 year old child"},
                          "minor_child": {"status": "supported", "quote": "6 year old child"}},
            }, {"api_key_slot": "1/1", "finish_reason": "stop", "latency_ms": 10.0, "reasoning_chars": 0, "usage": None}

        dummy_pool = llm_s1.RoundRobinGroqPool(["k1"], client_factory=lambda k: object())
        with (
            patch.object(llm_s1, "get_cached_pool", return_value=dummy_pool),
            patch.object(llm_s1, "call_groq_stage1_raw", side_effect=_fake_raw),
            patch.dict(os.environ, {"GROQ_API_KEYS": "k1", "LAYA_LLM_ALWAYS": "1"}),
        ):
            r1 = assess_conversation({"messages": [{"text": q}]}, extractor_mode="llm_hybrid")
            self.assertEqual([x["id"] for x in r1["questions"]], ["hma_applicable"])
            r2 = assess_conversation(
                {"messages": [{"text": q}, {"text": "Yes.", "answers": {"hma_applicable": True}}]},
                extractor_mode="llm_hybrid",
            )
            self.assertEqual(calls["count"], 1)
            self.assertEqual(r2["status"], "assessment")
            self.assertEqual({p["id"] for p in r2["provisions"]}, {"gwa-1890", "hma-13"})


if __name__ == "__main__":
    unittest.main()

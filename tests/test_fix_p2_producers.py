"""Fix Lane 3 (P2) tests: producers for the P2 fact keys.

Run from the repo root:
    python3 -m unittest discover -s tests -p "test_fix_p2_producers.py" -v

Covers:
  (a) scripts/check_graph_contract.py exits 0 (A1 gate: no UNCOVERED
      graph-consumed key — judicial_separation_requested included);
  (b) evidence probes for each new key on Lane E phrasings, including
      the negative controls (70-year-old mother is not a child age;
      threat-only vs completed lockout; maintenance no-ask vs ask);
  (c) loader derivations (minor_child_under_five from people age_band;
      child_age_band enum; governing_act from the solemnized heads);
  (d) generator auto-bind (EN build_record on a P2K kernel binds
      minor_child_under_five and emits record enums) — no full
      generation run here; the scratch-build counts live in
      docs/hardcore/gap-hunt-10x/fix-p2.md.
CPU-only. No accuracy number is claimed anywhere here.
"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.laya_v7_classifier import FACTS, ENUMS  # noqa: E402
from src.laya_v7_evidence import extract_grounded_v7  # noqa: E402
from src.laya_v7_graph import derive_dead_keys  # noqa: E402


def _status(text, key):
    ev = extract_grounded_v7(text)
    f = ev["facts"].get(key)
    assert f is not None, f"evidence has no fact {key}"
    return f.status, f.value


class ContractCheckTests(unittest.TestCase):
    def test_graph_contract_exits_zero(self):
        proc = subprocess.run(
            [sys.executable, "scripts/check_graph_contract.py"],
            cwd=REPO_ROOT, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("UNCOVERED keys: 0", proc.stdout)


class EvidenceProbeTests(unittest.TestCase):
    def test_minor_child_under_five_from_stated_age(self):
        st, val = _status(
            "My daughter is 4 years old and lives with me. "
            "My husband wants to take her away. I want her custody.",
            "minor_child_under_five")
        self.assertEqual((st, val), ("supported", True))
        st, val = _status(
            "My daughter is 4 years old and lives with me. "
            "My husband wants to take her away. I want her custody.",
            "child_age_band")
        self.assertEqual((st, val), ("supported", "under_five"))

    def test_older_child_denies_under_five(self):
        st, val = _status(
            "My son is 8 years old and lives with me. I want his custody.",
            "minor_child_under_five")
        self.assertEqual((st, val), ("denied", False))
        st, val = _status(
            "My son is 8 years old and lives with me. I want his custody.",
            "child_age_band")
        self.assertEqual((st, val), ("supported", "five_or_over"))

    def test_adult_age_never_mints_child_age(self):
        # "70-year-old mother": no child age is stated at all.
        st, _ = _status(
            "My 70-year-old mother lives with me and my son will not "
            "look after her.",
            "minor_child_under_five")
        self.assertEqual(st, "unknown")
        st, _ = _status(
            "My 70-year-old mother lives with me and my son will not "
            "look after her.",
            "child_age_band")
        self.assertEqual(st, "unknown")

    def test_governing_act_from_registered_marriage(self):
        st, val = _status(
            "We had a registered marriage. We both agree the marriage is "
            "over and we have lived apart for over a year. We want a "
            "divorce by mutual consent.",
            "governing_act")
        self.assertEqual((st, val), ("supported", "sma"))
        st, val = _status(
            "We had a registered marriage. We both agree the marriage is "
            "over and we have lived apart for over a year. We want a "
            "divorce by mutual consent.",
            "marriage_solemnized_under_sma")
        self.assertEqual(st, "supported")
        st, val = _status(
            "We had a registered marriage. We both agree the marriage is "
            "over and we have lived apart for over a year. We want a "
            "divorce by mutual consent.",
            "lived_apart_duration")
        self.assertEqual((st, val), ("supported", "ge_1_year"))

    def test_lived_apart_two_months_is_lt_1_year(self):
        st, val = _status(
            "We have lived apart for only two months. Can I get a divorce?",
            "lived_apart_duration")
        self.assertEqual((st, val), ("supported", "lt_1_year"))

    def test_threat_only_vs_completed_lockout(self):
        st, val = _status(
            "My husband keeps threatening to throw me out of the house, "
            "but he has not locked me out yet.",
            "lockout_is_threat_only")
        self.assertEqual((st, val), ("supported", True))
        st, val = _status(
            "My husband changed the locks while I was away and now I "
            "cannot get into my own house.",
            "lockout_is_threat_only")
        self.assertEqual((st, val), ("denied", False))
        st, val = _status(
            "He keeps threatening to throw me out, and last week he "
            "changed the locks while I was away.",
            "lockout_is_threat_only")
        self.assertEqual((st, val), ("denied", False))

    def test_protection_asked_and_pending_dv(self):
        st, _ = _status(
            "My husband beats me. I want a protection order against him.",
            "protection_asked")
        self.assertEqual(st, "supported")
        st, _ = _status(
            "My domestic violence case is already pending before the "
            "court. Can I ask for maintenance in it?",
            "pending_dv_proceeding")
        self.assertEqual(st, "supported")

    def test_maintenance_ask_vs_no_ask(self):
        st, _ = _status(
            "My husband gives me no money for food and rent. I want "
            "maintenance every month.",
            "maintenance_asked")
        self.assertEqual(st, "supported")
        for text in (
            "I do not need any money during the case. I only want custody "
            "of my daughter.",
            "My son gives me money every month, I manage well.",
        ):
            with self.subTest(text=text):
                st, _ = _status(text, "maintenance_asked")
                self.assertEqual(st, "denied")

    def test_injury_cost_is_not_a_maintenance_ask(self):
        st, _ = _status(
            "He beat me badly and I had to go to hospital. I need money "
            "for my hospital bills.",
            "injury_medical_cost")
        self.assertEqual(st, "supported")
        st, _ = _status(
            "He beat me badly and I had to go to hospital. I need money "
            "for my hospital bills.",
            "maintenance_asked")
        self.assertEqual(st, "unknown")

    def test_void_and_annulment(self):
        st, val = _status(
            "He was already married when he married me. I want the court "
            "to declare my marriage void.",
            "marriage_void_asked")
        self.assertEqual(st, "supported")
        st, val = _status(
            "He was already married when he married me. I want the court "
            "to declare my marriage void.",
            "void_voidable_ground")
        self.assertEqual((st, val), ("supported", "void"))
        st, val = _status(
            "He lied about everything and my consent was got by fraud. "
            "I want my marriage annulled.",
            "annulment_fraud_asked")
        self.assertEqual(st, "supported")
        st, val = _status(
            "He lied about everything and my consent was got by fraud. "
            "I want my marriage annulled.",
            "void_voidable_ground")
        self.assertEqual((st, val), ("supported", "voidable"))

    def test_temporary_custody(self):
        st, _ = _status(
            "I want temporary custody of my daughter until the case ends.",
            "temporary_custody_asked")
        self.assertEqual(st, "supported")

    def test_judicial_separation_lay_paraphrase(self):
        # The lay form needs the court-order phrase: that is what the
        # runtime's judicial_separation_intent() requires, and the
        # evidence follows the helper (see fix-p2.md).
        ev = extract_grounded_v7(
            "I want to live apart under a court order without ending my "
            "marriage.")
        self.assertEqual(
            ev["facts"]["judicial_separation_requested"].status, "supported")
        self.assertEqual(
            ev["issues"]["judicial_separation"].intent, "requested")

    def test_judicial_separation_third_party_mints_nothing(self):
        ev = extract_grounded_v7("My sister wants judicial separation.")
        self.assertEqual(
            ev["facts"]["judicial_separation_requested"].status, "unknown")
        self.assertNotIn("judicial_separation", ev["issues"])

    def test_live_apart_without_court_order_mints_nothing(self):
        ev = extract_grounded_v7(
            "I want to live separately from my husband but I do not want "
            "a divorce.")
        self.assertEqual(
            ev["facts"]["judicial_separation_requested"].status, "unknown")
        self.assertNotIn("judicial_separation", ev["issues"])

    def test_harm_categories_and_prima_facie(self):
        text = ("He beats me, insults me every day, controls all the "
                "money and will not let me work, and forces me to have "
                "sex with him.")
        for key in ("harm_physical", "harm_verbal_emotional",
                    "harm_economic", "harm_sexual",
                    "domestic_violence_prima_facie"):
            with self.subTest(key=key):
                st, _ = _status(text, key)
                self.assertEqual(st, "supported")

    def test_d1_keys(self):
        st, _ = _status(
            "My husband and I want to adopt an orphan child through the "
            "official process.",
            "adoption_asked")
        self.assertEqual(st, "supported")
        st, _ = _status(
            "My daughter is 16 and her marriage is being fixed, can I "
            "stop it?",
            "child_marriage_relief_asked")
        self.assertEqual(st, "supported")
        st, _ = _status(
            "My daughter was born at home and her birth was never "
            "registered. How do I register it?",
            "birth_registration_asked")
        self.assertEqual(st, "supported")
        st, _ = _status(
            "My father died last month without leaving a will. As his "
            "daughter, do I get an equal share of his house?",
            "succession_share")
        self.assertEqual(st, "supported")
        st, _ = _status(
            "My father left a will leaving everything to my brother. Is "
            "the will valid?",
            "succession_will_validity")
        self.assertEqual(st, "supported")

    def test_forum_and_dates(self):
        st, _ = _status(
            "There is a Family Court in Mysuru. I live in Mysuru now. I "
            "want a divorce.",
            "family_court_established")
        self.assertEqual(st, "supported")
        st, _ = _status(
            "There is a Family Court in Mysuru. I live in Mysuru now. I "
            "want a divorce.",
            "forum_aggrieved_resides")
        self.assertEqual(st, "supported")
        st, val = _status(
            "I filed the case on 12 March 2024 and it is still pending. "
            "My husband gives me no money.",
            "filing_date")
        self.assertEqual((st, val), ("supported", "2024-03-12"))
        st, val = _status(
            "On 5 January 2024 he beat me and threw me out of the house.",
            "alleged_conduct_date")
        self.assertEqual((st, val), ("supported", "2024-01-05"))
        st, val = _status(
            "The maintenance order was passed under BNSS 144 by the "
            "Family Court. He has not paid for six months.",
            "issuing_statute")
        self.assertEqual((st, val), ("supported", "bnss-144"))
        st, val = _status(
            "The maintenance order was passed under BNSS 144 by the "
            "Family Court. He has not paid for six months.",
            "issuing_forum")
        self.assertEqual((st, val), ("supported", "family court"))

    def test_existing_orders_structured_list(self):
        ev = extract_grounded_v7(
            "The maintenance order was passed under BNSS 144 by the "
            "Family Court. He has not paid for six months. I want the "
            "unpaid amount recovered.")
        f = ev["facts"]["existing_orders"]
        self.assertEqual(f.status, "supported")
        self.assertEqual(len(f.value), 1)
        self.assertEqual(f.value[0]["issuing_statute"], "bnss-144")
        self.assertEqual(f.value[0]["issuing_forum"], "family court")
        self.assertIsNone(f.value[0]["order_date"])

    def test_bare_existing_order_stays_bare(self):
        # No statute/forum/legacy detail: no structured entry, so the
        # double-recovery guard cannot engage on an all-unknown order
        # (bare-order contract: bnss-144 stays eligible).
        ev = extract_grounded_v7(
            "There is already a maintenance order and he has not paid "
            "for six months. I want the unpaid amount recovered.")
        f = ev["facts"]["existing_orders"]
        self.assertEqual(f.status, "denied")
        self.assertEqual(f.value, [])

    def test_harm_categories_unknown_by_default(self):
        # Unstated harm categories are "unknown", never "denied": the
        # v7.2 safety module treats a denied harm_* as a positive
        # "harm denied" finding, which would suppress pwdva-18 and the
        # safety escalation on texts that merely omit the category.
        ev = extract_grounded_v7(
            "My husband has stopped paying and I need maintenance.")
        f = ev["facts"]
        for key in ("harm_physical", "harm_sexual",
                    "harm_verbal_emotional", "harm_economic"):
            self.assertEqual(f[key].status, "unknown", key)
        # A death threat mints verbal harm; the other categories stay
        # unknown (not denied) — pwdva-18 and safety survive via the
        # threat / urgent-risk signals.
        ev = extract_grounded_v7(
            "There has been no domestic violence. "
            "My husband threatened to kill me today.")
        f = ev["facts"]
        self.assertEqual(f["harm_verbal_emotional"].status, "supported")
        self.assertEqual(f["harm_physical"].status, "unknown")
        self.assertEqual(f["harm_economic"].status, "unknown")
        # An explicit denial of a threat does not mint a harm either.
        ev = extract_grounded_v7(
            "My husband has never threatened to kill me.")
        self.assertEqual(
            ev["facts"]["harm_verbal_emotional"].status, "unknown")

    def test_new_order_ask_does_not_mint_existing_order(self):
        # Regression (test_new_maintenance_order): "apply for a new
        # BNSS 144 maintenance order" names the statute for a NEW order;
        # the pre-existing prospective regex misses the statute-interleaved
        # form, so existing_order is already True — but no structured
        # entry may be assembled from the statute name alone, or the
        # double-recovery guard drops bnss-144 for a new-order ask.
        ev = extract_grounded_v7(
            "My husband has not paid monthly support for six months. "
            "I want to apply for a new BNSS 144 maintenance order "
            "for myself.")
        f = ev["facts"]["existing_orders"]
        self.assertEqual(f.status, "denied")
        self.assertEqual(f.value, [])
        # A genuine issued order DOES mint the entry (issued-order
        # anchor + forum + statute + arrears).
        ev = extract_grounded_v7(
            "The Family Court passed a maintenance order under BNSS 144 "
            "in 2022. He has not paid for six months.")
        f = ev["facts"]["existing_orders"]
        self.assertEqual(f.status, "supported")
        self.assertEqual(len(f.value), 1)
        self.assertEqual(f.value[0]["issuing_statute"], "bnss-144")
        self.assertEqual(f.value[0]["issuing_forum"], "family court")
        self.assertTrue(f.value[0]["arrears_claimed"])


class LoaderDerivationTests(unittest.TestCase):
    def test_minor_child_under_five_from_people(self):
        from src.laya_v7_classifier import derive_flat_facts_with_provenance
        flat, _prov = derive_flat_facts_with_provenance(
            {"facts": [],
             "people": [{"person_id": "P3", "age_band": "minor_0_5"}]},
        )
        self.assertEqual(flat.get("minor_child_under_five"), "supported")
        flat, _prov = derive_flat_facts_with_provenance(
            {"facts": [],
             "people": [{"person_id": "P3", "age_band": "minor_6_12"}]},
        )
        self.assertEqual(flat.get("minor_child_under_five"), "denied")

    def test_child_age_band_enum_from_people(self):
        from src.laya_v7_classifier import derive_enums_from_people
        enums = derive_enums_from_people(
            [{"person_id": "P3", "age_band": "minor_0_5"}])
        self.assertEqual(enums.get("child_age_band"), "under_five")
        enums = derive_enums_from_people(
            [{"person_id": "P3", "age_band": "minor_6_12"}])
        self.assertEqual(enums.get("child_age_band"), "five_or_over")

    def test_prima_facie_derivation_needs_harm_not_bare_violence(self):
        from src.laya_v7_evidence import FactEvidence
        base = {
            "domestic_relationship": FactEvidence(
                key="domestic_relationship", status="supported", value=True,
                source="t", confidence=1.0),
            "violence": FactEvidence(
                key="violence", status="supported", value=True,
                source="t", confidence=1.0),
        }
        self.assertEqual(
            derive_dead_keys(base)["domestic_violence_prima_facie"].status,
            "denied")
        with_harm = dict(base)
        with_harm["harm_physical"] = FactEvidence(
            key="harm_physical", status="supported", value=True,
            source="t", confidence=1.0)
        self.assertEqual(
            derive_dead_keys(with_harm)["domestic_violence_prima_facie"].status,
            "supported")


class GeneratorAutoBindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            "gen_v8_en", REPO_ROOT / "scripts" / "gen_v8_en.py")
        cls.gen = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.gen)

    def test_p2k14_binds_under_five_and_enums(self):
        k = next(k for k in self.gen.KERNELS if k["code"] == "P2K-14")
        rec, _mod, _men = self.gen.build_record(k, 0, 1, 1, 0)
        keys = {f["fact_key"]: f for f in rec["facts"]}
        self.assertIn("minor_child_under_five", keys)
        self.assertEqual(keys["minor_child_under_five"]["polarity"], "positive")
        self.assertEqual(rec["enums"]["child_age_band"], "under_five")

    def test_p2k15_binds_under_five_negative(self):
        k = next(k for k in self.gen.KERNELS if k["code"] == "P2K-15")
        rec, _mod, _men = self.gen.build_record(k, 0, 1, 1, 0)
        keys = {f["fact_key"]: f for f in rec["facts"]}
        self.assertIn("minor_child_under_five", keys)
        self.assertEqual(keys["minor_child_under_five"]["polarity"], "negative")
        self.assertEqual(rec["enums"]["child_age_band"], "five_or_over")

    def test_p2k03_governing_act_sma(self):
        k = next(k for k in self.gen.KERNELS if k["code"] == "P2K-03")
        rec, _mod, _men = self.gen.build_record(k, 0, 1, 1, 0)
        self.assertEqual(rec["enums"]["governing_act"], "sma")
        self.assertEqual(rec["enums"]["lived_apart_duration"], "ge_1_year")

    def test_all_p2_heads_and_date_keys_in_schema_enum(self):
        schema = json.loads(
            (REPO_ROOT / "data" / "synthetic_v8" / "schema_v8.json")
            .read_text(encoding="utf-8"))
        enum = schema["properties"]["facts"]["items"]["properties"]["fact_key"]["enum"]
        for key in FACTS[28:]:
            self.assertIn(key, enum, key)
        for key in ("filing_date", "alleged_conduct_date",
                    "new_route_period_start", "new_route_period_end"):
            self.assertIn(key, enum, key)
        for head in ENUMS:
            self.assertIn(head, schema["properties"]["enums"]["properties"], head)


if __name__ == "__main__":
    unittest.main()

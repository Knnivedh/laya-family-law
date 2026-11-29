"""Graph 10x Lane 01 — fact-key registry completeness / consistency tests.

The registry (docs/graph10x_fact_key_registry.json) is the shared contract
Lanes 04 and 07 read. These tests pin it down:

* no duplicate keys;
* every key has a non-empty meaning, fires_when, statutory_basis and source;
* verification is exactly "verified" or "unverified", and every unverified
  entry carries a verification_note explaining why;
* every registry key is present in the extractor's known-keys set
  (src/laya_schema_v71.py KNOWN_FACT_KEYS) so it is recognised, not
  silently dropped;
* every key the v7.2 Stage 2 modules actually consume is in the registry
  (no consumer reads a key the contract does not define);
* enum-valued keys only declare values the consuming code accepts.

CPU only, no torch, no network. Run: python3 -m unittest tests.test_graph10x_fact_keys
"""

import json
import pathlib
import re
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
REGISTRY_PATH = REPO / "docs" / "graph10x_fact_key_registry.json"

REQUIRED_FIELDS = ("key", "meaning", "fires_when", "statutory_basis",
                   "verification", "source")

# Fact-accessor call sites in the v7.2 Stage 2 modules. Keys read any other
# way are listed in EXTRA_CONSUMED below (harm map, facts.get, typed dates
# evidence, missing-facts names the extractor must be able to supply).
_ACCESSOR_RE = re.compile(
    r'(?:proved_true|is_denied|fact_value|_subject|_as_enum|_act_value|_bool)'
    r'\s*\(\s*facts\s*,\s*"([a-z][a-z0-9_]*)"'
)
EXTRA_CONSUMED = {
    # laya_v72_safety.py _HARM_FACT_KEY map
    "harm_physical", "harm_sexual", "harm_verbal_emotional", "harm_economic",
    # laya_v72_integration.py facts.get("existing_orders") + date-guard facts
    "existing_orders",
    "new_route_same_claimant", "new_route_period_start", "new_route_period_end",
    # laya_v72_dates.py DatesEvidence fields / guard missing-fact names
    "alleged_conduct_date", "filing_date", "pending_at_commencement",
    "issuing_statute", "issuing_forum", "paperwork_contradictory",
    "legacy_order_procedure_verified",
    "existing_order_statute_bnss144", "existing_order_issuing_statute",
    "existing_order_claimant_match", "existing_order_disclosure_adjustment",
    "senior_citizens_election", "reconciled_dates", "new_route_section",
    # missing-facts names in laya_v72_gaps.py the extractor must supply
    "marriage_date", "date_of_death", "state_name", "state_provision",
    "entry_exists", "relationship_to_deceased", "property_type",
}

# Enum domains as declared by the consuming modules (checked against the
# registry's "values" field where present).
CODE_ENUMS = {
    "governing_act": {"muslim", "christian", "parsi", "foreign-marriage",
                      "hma", "sma", "unknown"},
    "governing_regime": {"hindu", "muslim", "christian", "parsi", "sma",
                         "foreign"},
    "child_age_band": {"under_five", "five_or_over"},
    "guardianship_subject": {"person", "property", "both"},
    "mwpsc_claimant_category": {"parent", "senior_citizen"},
    "mwpsc_election": {"mwpsc", "bnss_144"},
    "relief_sought": {"dissolution", "post-divorce-rights", "nullity",
                      "judicial-separation", "restitution",
                      "cross-border-relief", "unknown"},
    "succession_governing_law": {"hindu", "muslim", "indian-succession",
                                 "unknown"},
    "registration_delay": {"within-21-days", "21-days-to-30-days",
                           "30-days-to-1-year", "after-1-year", "unknown"},
    "hama_dependant_category": {"father", "mother", "widow", "minor_son",
                                "unmarried_daughter", "widowed_daughter",
                                "sons_widow", "minor_illegitimate_son",
                                "illegitimate_daughter"},
    "issuing_statute": {"bnss-144", "crpc-125", "hma-24", "hma-25",
                        "pwdva-20", "mwpsc-2007", "unknown"},
    "claimant_sex": {"female", "male", "unknown"},
    "party_sex": {"female", "male", "unknown"},
    "adoption_path_hint": {"hama", "jj-cara", "unknown"},
}


def load_registry():
    with REGISTRY_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def code_consumed_keys():
    keys = set(EXTRA_CONSUMED)
    for path in sorted((REPO / "src").glob("laya_v72_*.py")):
        keys |= set(_ACCESSOR_RE.findall(path.read_text(encoding="utf-8")))
    return keys


class RegistryShapeTests(unittest.TestCase):
    def setUp(self):
        self.doc = load_registry()
        self.entries = self.doc["keys"]
        self.by_key = {e["key"]: e for e in self.entries}

    def test_registry_file_loads_and_has_keys(self):
        self.assertIsInstance(self.entries, list)
        self.assertGreaterEqual(len(self.entries), 100,
                               "registry must define ~100+ keys")

    def test_no_duplicate_keys(self):
        keys = [e["key"] for e in self.entries]
        self.assertEqual(len(keys), len(set(keys)),
                         f"duplicate keys: {[k for k in keys if keys.count(k) > 1]}")

    def test_every_key_has_required_fields(self):
        for entry in self.entries:
            for field in REQUIRED_FIELDS:
                self.assertIn(field, entry, f"{entry.get('key')}: missing {field}")
                self.assertTrue(str(entry[field]).strip(),
                                f"{entry['key']}: empty {field}")

    def test_verification_is_binary_and_unverified_has_reason(self):
        for entry in self.entries:
            self.assertIn(entry["verification"], ("verified", "unverified"),
                          f"{entry['key']}: bad verification value")
            if entry["verification"] == "unverified":
                self.assertTrue(str(entry.get("verification_note", "")).strip(),
                                f"{entry['key']}: unverified without a reason")

    def test_keys_are_wellformed_identifiers(self):
        for entry in self.entries:
            self.assertRegex(entry["key"], r"^[a-z][a-z0-9_]*$",
                             f"bad key name: {entry['key']}")

    def test_enum_values_match_consuming_code(self):
        for key, domain in CODE_ENUMS.items():
            entry = self.by_key.get(key)
            self.assertIsNotNone(entry, f"enum key missing from registry: {key}")
            declared = set(entry.get("values", []))
            self.assertEqual(declared, domain,
                             f"{key}: registry values {sorted(declared)} != "
                             f"code domain {sorted(domain)}")

    def test_task_named_keys_present(self):
        # Keys the Lane 01 brief names explicitly.
        for key in ("governing_act_confirmed", "governing_regime",
                    "hmga_applicable", "existing_orders",
                    "shared_household_former", "pwdva_application_pending",
                    "harm_physical", "harm_sexual", "harm_verbal_emotional",
                    "harm_economic", "minor_child", "child_age_band"):
            self.assertIn(key, self.by_key, f"task-named key missing: {key}")


class KnownKeysTests(unittest.TestCase):
    def test_every_registry_key_in_known_fact_keys(self):
        from src.laya_schema_v71 import KNOWN_FACT_KEYS
        known = set(KNOWN_FACT_KEYS)
        self.assertEqual(len(KNOWN_FACT_KEYS), len(known),
                         "KNOWN_FACT_KEYS itself has duplicates")
        missing = [k for k in load_registry()["keys"] if k["key"] not in known]
        self.assertEqual(missing, [],
                         f"registry keys missing from KNOWN_FACT_KEYS: {missing}")

    def test_known_keys_cover_code_consumed_keys(self):
        from src.laya_schema_v71 import KNOWN_FACT_KEYS
        known = set(KNOWN_FACT_KEYS)
        missing = sorted(code_consumed_keys() - known)
        self.assertEqual(missing, [],
                         f"code-consumed keys missing from KNOWN_FACT_KEYS: {missing}")


class ConsumerCoverageTests(unittest.TestCase):
    def test_every_code_consumed_key_is_in_registry(self):
        by_key = {e["key"] for e in load_registry()["keys"]}
        missing = sorted(code_consumed_keys() - by_key)
        self.assertEqual(missing, [],
                         f"keys consumed by v7.2 modules but undefined in registry: {missing}")


if __name__ == "__main__":
    unittest.main()

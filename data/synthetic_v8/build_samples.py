"""Build Lane A sample v8 records with MECHANICALLY computed span offsets.

Offsets are found with str.find() on question_text, never hand-written
(plan §2.2.3: Lane 2 worked-example offsets were 0/79 exact).
Writes data/synthetic_v8/samples/sample_{en,kn,kn_roman,oos_en}.json.
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent / "samples"
OUT.mkdir(parents=True, exist_ok=True)


def span(text, sub):
    """Return (start, end) for sub in text; raise if not found exactly once."""
    start = text.find(sub)
    if start < 0:
        raise ValueError(f"span text not found: {sub!r}")
    if text.find(sub, start + 1) >= 0:
        raise ValueError(f"span text occurs more than once: {sub!r}")
    return start, start + len(sub)


def fact(text, fact_key, person_id, proceeding_id, polarity, span_sub=None, note=""):
    f = {"fact_key": fact_key, "person_id": person_id,
         "proceeding_id": proceeding_id, "polarity": polarity, "note": note}
    if span_sub is None:
        f["span_start"] = None
        f["span_end"] = None
    else:
        s, e = span(text, span_sub)
        f["span_start"] = s
        f["span_end"] = e
        f["span_text"] = span_sub
    return f


# --- Sample 1: EN, monthly maintenance, nothing filed (cf. Lane 2 F1-E1) ---
t1 = ("My husband stopped giving me money four months ago after a big fight. "
      "I do not work, and I moved to my mother's house with my five-year-old daughter. "
      "I just need monthly money to live on. "
      "We have not gone to any court yet. What can I do?")
s1 = {
    "schema_version": "8.0", "id": "LAYA8-MAINT-9001",
    "scenario_bundle_id": "SC-SAMPLE-EN-0001",
    "scenario_family_id": "SF-SAMPLE-EN-0001",
    "language": "en", "question_text": t1, "in_scope": True,
    "people": [
        {"person_id": "P1", "role": "speaker_claimant", "relation": "wife",
         "sex": "female", "age_band": "adult", "notes": "does not earn"},
        {"person_id": "P2", "role": "spouse", "relation": "husband",
         "sex": "male", "age_band": "adult", "notes": "employed, earns salary"},
        {"person_id": "P3", "role": "child", "relation": "daughter",
         "sex": "female", "age_band": "minor_0_5",
         "notes": "5 years old, lives with mother"},
    ],
    "proceedings": [],
    "section_context": [
        {"keyword_id": "maintenance_monthly", "act": "Bharatiya Nagarik Suraksha Sanhita, 2023",
         "act_short": "BNSS", "section": "144", "section_id": "bnss-144",
         "meaning": "A wife, child or parent who cannot support themselves can ask a Magistrate to order monthly maintenance from the person legally bound to maintain them.",
         "conditions": ["claimant cannot maintain themselves", "respondent has sufficient means",
                        "respondent neglected or refused to maintain"],
         "why_applies_here": "P1 does not earn; P2 earns and stopped giving money 4 months ago; no order exists yet.",
         "applies": True, "graph_status": "verified"},
        {"keyword_id": "dv_compensation", "act": "Protection of Women from Domestic Violence Act, 2005",
         "act_short": "PWDVA", "section": "20", "section_id": "pwdva-20",
         "meaning": "A woman facing domestic violence can ask the court for money to cover her living expenses and losses caused by the violence.",
         "conditions": ["applicant is an aggrieved woman under the Act",
                        "monetary relief is needed for maintenance/losses"],
         "why_applies_here": "No violence is stated in this scenario, so pwdva-20 is listed as considered-and-rejected, not as applying.",
         "applies": False, "graph_status": "verified"},
    ],
    "facts": [
        fact(t1, "money_fact", "P2", None, "positive",
             "stopped giving me money four months ago", "P2 stopped money to P1."),
        fact(t1, "minor_child", "P3", None, "positive",
             "five-year-old daughter", "Child is a minor."),
    ],
    "expected_sections": ["bnss-144"],
    "what_they_want": {"proceeding_id": None,
                       "summary": "Monthly money to live on.",
                       "relief": "monthly maintenance"},
    "provenance": {"source": "fact_bundle", "generator_version": "manual-sample-v1",
                   "seed_scenario_id": "SC-SAMPLE-EN-0001",
                   "text_mentions_act": False, "created": "2026-11-29"},
}

# --- Sample 2: KN script, grandmother custody (cf. Lane 2 F2-E3) ---
t2 = ("ನನ್ನ ಮಗಳು ತೀರಿಕೊಂಡಳು. ಅವಳ ಏಳು ವರ್ಷದ ಮಗ ನನ್ನ ಜೊತೆ ಇದ್ದಾನೆ. "
      "ಅವನ ತಂದೆ ಮಗುವನ್ನು ತೆಗೆದುಕೊಂಡು ಹೋಗುತ್ತೇನೆ ಎಂದು ಹೇಳುತ್ತಿದ್ದಾನೆ. "
      "ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ. ನನಗೆ ಏನು ಮಾಡಬಹುದು?")
s2 = {
    "schema_version": "8.0", "id": "LAYA8-CUST-9001",
    "scenario_bundle_id": "SC-SAMPLE-KN-0001",
    "scenario_family_id": "SF-SAMPLE-KN-0001",
    "language": "kn", "question_text": t2, "in_scope": True,
    "people": [
        {"person_id": "P1", "role": "speaker_claimant", "relation": "maternal grandmother",
         "sex": "female", "age_band": "senior",
         "notes": "child lives with her after daughter's death"},
        {"person_id": "P2", "role": "parent", "relation": "father",
         "sex": "male", "age_band": "adult",
         "notes": "says he will take the child"},
        {"person_id": "P3", "role": "child", "relation": "grandson",
         "sex": "male", "age_band": "minor_6_12",
         "notes": "7 years old, lives with grandmother"},
    ],
    "proceedings": [],
    "section_context": [
        {"keyword_id": "custody_welfare", "act": "Guardians and Wards Act, 1890",
         "act_short": "GWA", "section": "1890", "section_id": "gwa-1890",
         "meaning": "The court can decide who should be the guardian of a minor child, and it decides based on what is best for the child's welfare.",
         "conditions": ["child is a minor", "guardianship/custody is in dispute"],
         "why_applies_here": "P3 is 7 years old; P1 and P2 dispute where P3 should live.",
         "applies": True, "graph_status": "verified"},
        {"keyword_id": "custody_welfare", "act": "—", "act_short": "—",
         "section": "welfare principle", "section_id": "welfare-principle",
         "meaning": "In any decision about a child, the child's welfare — safety, stability, schooling and emotional wellbeing — comes first, above either parent's claim.",
         "conditions": ["a decision affecting a minor child is being made"],
         "why_applies_here": "P3 is settled with P1 after his mother's death; welfare is the deciding question.",
         "applies": True, "graph_status": "verified"},
    ],
    "facts": [
        fact(t2, "custody_claim", "P1", None, "positive",
             "ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ",
             "Custody claimed by P1 for P3."),
        fact(t2, "minor_child", "P3", None, "positive",
             "ಏಳು ವರ್ಷದ ಮಗ", "Child is a minor."),
    ],
    "expected_sections": ["gwa-1890", "welfare-principle"],
    "what_they_want": {"proceeding_id": None,
                       "summary": "Grandson to stay with the grandmother.",
                       "relief": "custody of grandson"},
    "provenance": {"source": "fact_bundle", "generator_version": "manual-sample-v1",
                   "seed_scenario_id": "SC-SAMPLE-KN-0001",
                   "text_mentions_act": False, "created": "2026-11-29"},
}

# --- Sample 3: KN_ROMAN, interim maintenance, divorce case pending (cf. Lane 2 F1-E3) ---
t3 = ("Nanna divorce case court nalli nadeyuttide, adu mugiyuvavarege nanage kharchige duddu beku. "
      "Nanna ganda tingalu duddu koduttilla, nanu kelasa maduttilla. "
      "Court inda interim duddu kelabahuda?")
s3 = {
    "schema_version": "8.0", "id": "LAYA8-MAINT-9002",
    "scenario_bundle_id": "SC-SAMPLE-KNR-0001",
    "scenario_family_id": "SF-SAMPLE-KNR-0001",
    "language": "kn_roman", "question_text": t3, "in_scope": True,
    "people": [
        {"person_id": "P1", "role": "speaker_claimant", "relation": "wife",
         "sex": "female", "age_band": "adult", "notes": "does not work"},
        {"person_id": "P2", "role": "spouse", "relation": "husband",
         "sex": "male", "age_band": "adult",
         "notes": "respondent in pending divorce case"},
    ],
    "proceedings": [
        {"proceeding_id": "PR1", "type": "divorce", "status": "pending",
         "forum": "family_court", "parties": ["P1", "P2"],
         "notes": "Divorce case pending; maintenance is asked inside this proceeding."},
    ],
    "section_context": [
        {"keyword_id": "maintenance_interim", "act": "Hindu Marriage Act, 1955",
         "act_short": "HMA", "section": "24", "section_id": "hma-24",
         "meaning": "While a case under the Hindu Marriage Act is going on, a spouse who cannot support themselves can ask the court for monthly money and case expenses until the case ends.",
         "conditions": ["a proceeding under the Act is pending",
                        "claimant cannot support themselves during the case"],
         "why_applies_here": "PR1 (divorce case) is pending; P1 does not work and P2 gives no money.",
         "applies": True, "graph_status": "verified"},
    ],
    "facts": [
        fact(t3, "proceeding_pending_hma", "P1", "PR1", "positive",
             "divorce case court nalli nadeyuttide",
             "Bound to PR1, the divorce proceeding."),
        fact(t3, "interim_asked", "P1", "PR1", "positive",
             "adu mugiyuvavarege nanage kharchige duddu beku",
             "Interim money asked, bound to PR1."),
        fact(t3, "money_fact", "P2", "PR1", "positive",
             "tingalu duddu koduttilla", "P2 gives no monthly money."),
    ],
    "expected_sections": ["hma-24"],
    "what_they_want": {"proceeding_id": "PR1",
                       "summary": "Monthly money from the court until the divorce case finishes.",
                       "relief": "interim maintenance"},
    "provenance": {"source": "fact_bundle", "generator_version": "manual-sample-v1",
                   "seed_scenario_id": "SC-SAMPLE-KNR-0001",
                   "text_mentions_act": False, "created": "2026-11-29"},
}

# --- Sample 4: EN, OUT-OF-SCOPE + missing keyword (succession, Lane 1 M1) ---
# Exercises the missing_from_graph representation and the empty-facts rule:
# in_scope false, facts [], expected_sections [], section_context applies:false,
# section_id null, note containing the literal string 'missing_from_graph'.
t4 = ("My father died last month without leaving a will. "
      "My brother says the whole house is his because he is the son. "
      "As his daughter, do I get an equal share of my father's house?")
s4 = {
    "schema_version": "8.0", "id": "LAYA8-SUC-9001",
    "scenario_bundle_id": "SC-SAMPLE-OOS-0001",
    "scenario_family_id": "SF-SAMPLE-OOS-0001",
    "language": "en", "question_text": t4, "in_scope": False,
    "people": [
        {"person_id": "P1", "role": "speaker_claimant", "relation": "daughter",
         "sex": "female", "age_band": "adult", "notes": "claims equal share"},
        {"person_id": "P2", "role": "other", "relation": "brother",
         "sex": "male", "age_band": "adult", "notes": "claims the whole house"},
    ],
    "proceedings": [],
    "section_context": [
        {"keyword_id": "succession_daughter_share", "act": "Hindu Succession Act, 1956",
         "act_short": "HSA", "section": "6",
         "section_id": None,
         "meaning": "A daughter has the same share as a son in her father's property. Exact section and share rules to be verified against the statute before any training use.",
         "conditions": "To be supplied from verified statute text; no conditions are asserted here.",
         "why_applies_here": "P1 is the daughter of the deceased; P2 (brother) claims everything. The section would apply, but the graph has no record for it, so this record is out-of-scope for the v8 classifier.",
         "applies": False, "graph_status": "missing_from_graph",
         "note": "missing_from_graph — no section record exists for this keyword in graph v4.2 (Lane 1 M1); no section id is fabricated; record is out-of-scope for training until a verified record exists."},
    ],
    "facts": [],
    "expected_sections": [],
    "what_they_want": {"proceeding_id": None,
                       "summary": "Equal share of father's house after his death without a will.",
                       "relief": "succession share (out of scope for v8)"},
    "provenance": {"source": "fact_bundle", "generator_version": "manual-sample-v1",
                   "seed_scenario_id": "SC-SAMPLE-OOS-0001",
                   "text_mentions_act": False, "created": "2026-11-29"},
}

for name, rec in [("sample_en", s1), ("sample_kn", s2),
                  ("sample_kn_roman", s3), ("sample_oos_en", s4)]:
    p = OUT / f"{name}.json"
    p.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")
    print(f"wrote {p}")
print("done — all span offsets computed with str.find(), none hand-written")

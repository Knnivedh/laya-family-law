#!/usr/bin/env python3
"""Build Data Tier 1 (Lane D §6 clusters 1-6, ~4,200 records) for the Laya 10x push.

Fix Lane 4 (P3). Output: data/synthetic_v8/tier1_10x.jsonl (schema v8).
Nothing here edits the graph, loader, generators or existing corpus files.
Section meanings/conditions are read from the existing post-F4 corpus
(canonical table), never hand-copied. Spans are computed mechanically from
the assembled text. All narratives are freshly generated from fragment
banks + slots; Lane A/B questions are seed material only and are never
copied (an 8-gram check vs 16-Q / Brutal / Kaanoon / Lane A/B runs after).

Label conventions followed (all flagged in fix-p3.md where undecided):
  * v4.4 routing: bns-316 suppressed when demand_made denied; hma-25 gated
    on lump_sum_settlement; hma-10 via judicial_separation_only +
    divorce_asked denied; child_maintenance_only + money_fact -> bnss-144.
  * Custody: pending-HMA -> [gwa-1890, hma-26, welfare-principle] (corpus
    convention, Q-GWA-HMA26 undecided); under-5 -> + hmga-1956-s6;
    third-party claimant -> [gwa-1890, welfare-principle] only.
  * Stridhan: D1-A convention + bns-316 demand gate; NO hma-27 anywhere
    (Q-STR / Q-F5E2 undecided).
  * Divorce: mutual consent -> hma-13b distinct (existing corpus
    convention; PC-5 undecided, every hma-13b record flagged).
  * Lockout alone (no violence / no protection ask) -> [pwdva-17, pwdva-19]
    (Q-LOCKOUT-18 undecided); threat-only binds lockout_is_threat_only.
  * Pending-HMA divorce records never list bnss-144 alongside hma-13
    (Q-PENDING-HMA-13 undecided).
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "data" / "synthetic_v8" / "tier1_10x.jsonl"
CORPUS = REPO / "data" / "synthetic_v8" / "merged_post_f4.jsonl"
RNG = random.Random(20261130)

# ---------------------------------------------------------------- section table
def load_section_table():
    """section_id -> canonical section_context entry (applies:true form),
    plus one applies:false template per section where the corpus has one."""
    table, rejected = {}, {}
    for line in CORPUS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        for e in rec.get("section_context") or []:
            sid = e.get("section_id")
            if not sid:
                continue
            if e.get("applies") is True and sid not in table:
                table[sid] = {k: e.get(k) for k in (
                    "keyword_id", "section_id", "act", "act_short", "section",
                    "meaning", "conditions", "graph_status")}
            if e.get("applies") is False and sid not in rejected:
                rejected[sid] = {k: e.get(k) for k in (
                    "keyword_id", "section_id", "act", "act_short", "section",
                    "meaning", "conditions", "graph_status")}
    return table, rejected

SECTION_TABLE, REJECTED_TABLE = load_section_table()
NEEDED = ["bnss-144", "pwdva-17", "pwdva-18", "pwdva-19", "pwdva-20",
          "gwa-1890", "hmga-1956-s6", "welfare-principle", "hma-26",
          "hma-13", "hma-13b", "hma-24", "hma-25", "hma-10", "bns-316"]
for s in NEEDED:
    assert s in SECTION_TABLE, f"section {s} missing from corpus table"

WHY = {
    "bnss-144": "P1 cannot maintain herself; P2 has means and has stopped paying.",
    "pwdva-17": "P1 is a woman in a domestic relationship asking to live in the shared household.",
    "pwdva-18": "P1 asks the court to stop the violence and protect her in the house.",
    "pwdva-19": "P1 asks for residence in the shared household.",
    "pwdva-20": "P1 asks for money for losses caused by the violence.",
    "gwa-1890": "Custody of a minor child is in dispute; the court decides on welfare.",
    "hmga-1956-s6": "The child is a Hindu minor below five years; the mother is the guardian.",
    "welfare-principle": "A decision affecting a minor child is being made; welfare comes first.",
    "hma-26": "An HMA proceeding is pending; custody inside it is asked for.",
    "hma-13": "P1 asks for divorce on a ground under the HMA.",
    "hma-13b": "Both spouses agree the marriage should end and have lived apart over a year.",
    "hma-24": "An HMA proceeding is pending; P1 asks for interim maintenance inside it.",
    "hma-25": "A decree is passed and a lump-sum settlement is agreed.",
    "hma-10": "P1 asks to live apart under a court order without ending the marriage.",
    "bns-316": "P1's property was entrusted to others who refuse to return it after being asked.",
}
WHY_NO = {
    "pwdva-20": "Considered and rejected: no violence is stated, so monetary relief for losses caused by violence does not apply.",
    "hma-13": "Considered and rejected: P1 does not ask for a divorce.",
    "gwa-1890": "Considered and rejected: P1 does not ask for custody.",
    "pwdva-18": "Considered and rejected: no violence or protection ask is stated.",
    "pwdva-19": "Considered and rejected: P1 does not ask for a residence order for the shared household.",
    "hma-24": "Considered and rejected: no HMA proceeding is pending, so interim maintenance inside one does not apply.",
    "hma-25": "Considered and rejected: no decree has been passed and no lump-sum settlement is agreed.",
    "hmga-1956-s6": "Considered and rejected: the claimant is not the parent of a child below five years.",
    "bnss-144": "Considered and rejected: P1 does not ask for monthly maintenance.",
    "bns-316": "Considered and rejected: no demand for return has been made yet.",
}

def section_context(expected, rejected_sid=None):
    out = []
    for sid in expected:
        e = dict(SECTION_TABLE[sid])
        e["why_applies_here"] = WHY[sid]
        e["applies"] = True
        out.append(e)
    if rejected_sid:
        src = REJECTED_TABLE.get(rejected_sid) or SECTION_TABLE[rejected_sid]
        e = dict(src)
        e["why_applies_here"] = WHY_NO[rejected_sid]
        e["applies"] = False
        out.append(e)
    return out

# ---------------------------------------------------------------- slot pools
EN_WIFE = ["Anita", "Lakshmi", "Priya", "Divya", "Kavya", "Meena", "Suma",
           "Rekha", "Geeta", "Ashwini", "Nandini", "Shilpa", "Pooja",
           "Manjula", "Deepa", "Ranjitha", "Sowmya", "Harini"]
EN_HUSB = ["Ravi", "Kiran", "Manjunath", "Suresh", "Arun", "Vijay", "Nagaraj",
           "Prakash", "Ramesh", "Satish", "Girish", "Mahesh", "Anil", "Harish"]
EN_SISTER = ["Anu", "Smitha", "Latha", "Radha", "Usha", "Vani", "Shreya"]
EN_PLACES = ["Bengaluru", "Mysuru", "Hubballi", "Mangaluru", "Belagavi",
             "Davangere", "Shivamogga", "Tumakuru"]
EN_AMOUNTS = ["Rs 8,000", "Rs 10,000", "Rs 12,000", "Rs 15,000", "Rs 18,000",
              "Rs 20,000", "Rs 25,000", "Rs 30,000", "Rs 35,000", "Rs 40,000"]
EN_LUMP = ["Rs 3 lakh", "Rs 5 lakh", "Rs 8 lakh", "Rs 10 lakh", "Rs 12 lakh",
           "Rs 15 lakh"]
EN_MED = ["Rs 15,000", "Rs 25,000", "Rs 40,000", "Rs 60,000", "Rs 85,000",
          "Rs 1,20,000", "Rs 2,00,000"]
EN_DUR_M = ["two months", "three months", "four months", "five months",
            "six months", "eight months"]
EN_DUR_Y = ["one year", "two years", "three years", "four years", "five years"]
# child age slots: (years, en word, kn word, knr word, age_band, under5)
AGES = [(2, "two", "ಎರಡು", "eradu", "minor_0_5", True),
        (3, "three", "ಮೂರು", "mooru", "minor_0_5", True),
        (4, "four", "ನಾಲ್ಕು", "nalku", "minor_0_5", True),
        (6, "six", "ಆರು", "aaru", "minor_6_12", False),
        (8, "eight", "ಎಂಟು", "entu", "minor_6_12", False),
        (10, "ten", "ಹತ್ತು", "hattu", "minor_6_12", False),
        (12, "twelve", "ಹನ್ನೆರಡು", "hanneradu", "minor_6_12", False)]
KN_WIFE = ["ಅನಿತಾ", "ಲಕ್ಷ್ಮಿ", "ಪ್ರಿಯಾ", "ದಿವ್ಯಾ", "ಕಾವ್ಯಾ", "ಮೀನಾ", "ಸುಮಾ",
           "ರೇಖಾ", "ಗೀತಾ", "ಅಶ್ವಿನಿ", "ನಂದಿನಿ", "ಶಿಲ್ಪಾ"]
KN_HUSB = ["ರವಿ", "ಕಿರಣ್", "ಮಂಜುನಾಥ್", "ಸುರೇಶ್", "ಅರುಣ್", "ವಿಜಯ್",
           "ನಾಗರಾಜ್", "ಪ್ರಕಾಶ್", "ರಮೇಶ್", "ಸತೀಶ್"]
KN_SISTER = ["ಅನು", "ಸ್ಮಿತಾ", "ಲತಾ", "ರಾಧಾ", "ಉಷಾ"]
KNR_WIFE = ["Anita", "Lakshmi", "Priya", "Divya", "Kavya", "Meena", "Suma",
            "Rekha", "Geeta", "Ashwini", "Nandini", "Shilpa"]
KNR_HUSB = ["Ravi", "Kiran", "Manjunath", "Suresh", "Arun", "Vijay",
            "Nagaraj", "Prakash", "Ramesh", "Satish"]
KNR_SISTER = ["Anu", "Smitha", "Latha", "Radha", "Usha"]
KN_PLACES = ["ಬೆಂಗಳೂರು", "ಮೈಸೂರು", "ಹುಬ್ಬಳ್ಳಿ", "ಮಂಗಳೂರು", "ಬೆಳಗಾವಿ",
             "ದಾವಣಗೆರೆ", "ಶಿವಮೊಗ್ಗ", "ತುಮಕೂರು"]
KNR_PLACES = ["Bengaluru", "Mysuru", "Hubballi", "Mangaluru", "Belagavi",
              "Davangere", "Shivamogga", "Tumakuru"]
KN_DUR_M = ["ಎರಡು ತಿಂಗಳು", "ಮೂರು ತಿಂಗಳು", "ನಾಲ್ಕು ತಿಂಗಳು", "ಐದು ತಿಂಗಳು",
            "ಆರು ತಿಂಗಳು", "ಎಂಟು ತಿಂಗಳು"]
KN_DUR_Y = ["ಒಂದು ವರ್ಷ", "ಎರಡು ವರ್ಷ", "ಮೂರು ವರ್ಷ", "ನಾಲ್ಕು ವರ್ಷ", "ಐದು ವರ್ಷ"]
KNR_DUR_M = ["eradu tingalu", "mooru tingalu", "nalku tingalu",
             "aidu tingalu", "aaru tingalu", "entu tingalu"]
KNR_DUR_Y = ["ondu varsha", "eradu varsha", "mooru varsha", "nalku varsha",
             "aidu varsha"]


def pick(pool):
    return RNG.choice(pool)


def child_words(lang, age, sex):
    """(age phrase, child noun, pronoun-ish verb) per language."""
    yrs, enw, knw, knrw, band, u5 = age
    if lang == "en":
        noun = "daughter" if sex == "female" else "son"
        return f"{enw}-year-old {noun}", noun, band, u5
    if lang == "kn":
        noun = "ಮಗಳು" if sex == "female" else "ಮಗ"
        return f"{knw} ವರ್ಷದ {noun}", noun, band, u5
    noun = "magalu" if sex == "female" else "maga"
    return f"{knrw} varshada {noun}", noun, band, u5

# ---------------------------------------------------------------- record builder
class Rec:
    """Assemble one record. Segments carry facts as
    (key, polarity, person_id, proceeding_id, anchor-substring). Spans are
    computed mechanically by locating the anchor inside its own segment."""

    def __init__(self, rid, cluster, shape, lang, expected, wtw_summary,
                 wtw_relief, rejected=None):
        self.rid = rid
        self.cluster = cluster
        self.shape = shape
        self.lang = lang
        self.expected = sorted(expected)
        self.wtw_summary = wtw_summary
        self.wtw_relief = wtw_relief
        self.rejected_sid = rejected
        self.segs = []          # (text, [fact tuples])
        self.people = [
            {"person_id": "P1", "role": "speaker_claimant", "relation": "wife",
             "sex": "female", "age_band": "adult", "notes": "does not earn"},
            {"person_id": "P2", "role": "spouse", "relation": "husband",
             "sex": "male", "age_band": "adult",
             "notes": "employed, earns salary"},
        ]
        self.proceedings = []
        self.enums = {}
        self.pair_group = None
        self.flags = []

    def seg(self, text, facts=()):
        assert text and text.strip()
        self.segs.append((text, list(facts)))

    def add_person(self, pid, role, relation, sex, age_band, notes=""):
        self.people.append({"person_id": pid, "role": role,
                            "relation": relation, "sex": sex,
                            "age_band": age_band, "notes": notes})

    def add_child(self, age, sex):
        _, _, band, u5 = child_words(self.lang, age, sex)
        noun = "daughter" if sex == "female" else "son"
        self.add_person("P3", "child", noun, sex, band,
                        "minor child, lives with mother" if sex == "female"
                        else "minor child, lives with mother")
        return band, u5

    def add_proceeding(self, pid, ptype, status, forum="family_court",
                       parties=("P1", "P2"), notes=""):
        self.proceedings.append({"proceeding_id": pid, "type": ptype,
                                 "status": status, "forum": forum,
                                 "parties": list(parties), "notes": notes})

    def word_count(self):
        return len(" ".join(t for t, _ in self.segs).split())

    def build(self, idx):
        text = " ".join(t for t, _ in self.segs)
        facts = []
        offset = 0
        for seg_text, seg_facts in self.segs:
            for (key, pol, person, proc, anchor) in seg_facts:
                assert anchor in seg_text, (self.rid, key, anchor, seg_text)
                start = offset + seg_text.index(anchor)
                end = start + len(anchor)
                fact = {"fact_key": key, "person_id": person,
                        "proceeding_id": proc, "polarity": pol,
                        "span_start": start, "span_end": end,
                        "span_text": text[start:end],
                        "note": f"{person} / {key} / {pol}."}
                if pol == "uncertain":
                    fact["span_start"] = None
                    fact["span_end"] = None
                    fact.pop("span_text", None)
                facts.append(fact)
            offset += len(seg_text) + 1
        assert text == " ".join(t for t, _ in self.segs)
        CLUSTER_MAP = {"multi_issue": "multi_issue",
                     "residence_triple": "residence_lockout",
                     "maintenance_pair": "maintenance_enforcement",
                     "custody_triple": "custody_welfare",
                     "divorce": "divorce_stage",
                     "silence": None}
        rec = {
            "id": self.rid,
            "schema_version": "8.0",
            "scenario_bundle_id": f"T1-SC-{self.cluster}-{self.shape}-{idx:04d}",
            "scenario_family_id": f"T1-SF-{self.cluster}-{self.shape}",
            "language": self.lang,
            "question_text": text,
            "in_scope": True,
            "people": self.people,
            "proceedings": self.proceedings,
            "section_context": section_context(self.expected, self.rejected_sid),
            "facts": facts,
            "expected_sections": self.expected,
            "what_they_want": {"proceeding_id": None,
                               "summary": self.wtw_summary,
                               "relief": self.wtw_relief},
            "provenance": {"source": "fact_bundle",
                           "generator_version": "tier1-10x-v1",
                           "seed_scenario_id":
                               f"T1-SC-{self.cluster}-{self.shape}-{idx:04d}",
                           "text_mentions_act": False,
                           "created": "2026-11-30"},
            "pair_group": self.pair_group or f"t1:{self.cluster}:{self.shape}-{idx:04d}",
        }
        _mapped = CLUSTER_MAP[self.cluster]
        if _mapped is not None:
            rec["cluster"] = _mapped
        if self.enums:
            rec["enums"] = self.enums
        return rec


# ---------------------------------------------------------------- EN fragments
EN_OPEN = [
    "I need help with a problem at home.",
    "I am in a difficult situation and I do not know what to do.",
    "Something has gone wrong in my marriage and I need guidance.",
    "I have a family problem and I want to know my options.",
    "Please help me understand what I can do in my situation.",
    "My married life has become very hard and I need advice.",
]
EN_CLOSE = [
    "What can I do now?",
    "Please tell me what steps I can take.",
    "What remedy do I have?",
    "I want to know what the law allows me to do.",
    "Please guide me on what to ask for.",
    "What should I do next?",
]
EN_NOVIOL = [
    "He has never hit me.",
    "He has never raised a hand on me.",
    "There has been no beating or hitting.",
]
EN_NODIVORCE = [
    "I do not want a divorce.",
    "I am not asking for a divorce.",
    "Divorce is not what I want.",
]
EN_NOMAINT = [
    "I am not asking for monthly money right now.",
    "I do not need maintenance money at this stage.",
]
EN_NOCUSTODY = [
    "I am not asking for custody of the children.",
    "Custody is not something I am asking for.",
]

# Paired (sentence, anchor) for denial fragments — the anchor must occur
# in its own sentence, so they are stored together, never picked apart.
EN_NOVIOL_P = [("He has never hit me.", "never hit"),
               ("He has never raised a hand on me.", "never raised"),
               ("There has been no beating or hitting.", "no beating")]
KN_NOVIOL_P = [("ನನ್ನ ಗಂಡ ನನ್ನನ್ನು ಎಂದಿಗೂ ಹೊಡೆದಿಲ್ಲ.", "ಎಂದಿಗೂ ಹೊಡೆದಿಲ್ಲ"),
               ("ನನ್ನ ಗಂಡ ನನ್ನ ಮೇಲೆ ಎಂದಿಗೂ ಕೈ ಎತ್ತಿಲ್ಲ.", "ಎಂದಿಗೂ ಕೈ ಎತ್ತಿಲ್ಲ"),
               ("ಹೊಡೆಯುವುದು ಅಥವಾ ಬಡಿಯುವುದು ನಡೆದಿಲ್ಲ.", "ನಡೆದಿಲ್ಲ")]
KNR_NOVIOL_P = [("Nanna ganda nannannu endigu hodedilla.", "endigu hodedilla"),
                ("Nanna ganda nanna mele endigu kai ettililla.", "endigu kai ettililla"),
                ("Hodeyuvudu athava badiyuvudu nadedilla.", "nadedilla")]
EN_NODIV_P = [("I do not want a divorce.", "do not want a divorce"),
              ("I am not asking for a divorce.", "not asking for a divorce"),
              ("Divorce is not what I want.", "Divorce is not what I want")]
KN_NODIV_P = [("ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ.", "ವಿಚ್ಛೇದನ ಬೇಡ"),
              ("ನಾನು ವಿಚ್ಛೇದನ ಕೇಳುತ್ತಿಲ್ಲ.", "ವಿಚ್ಛೇದನ ಕೇಳುತ್ತಿಲ್ಲ"),
              ("ವಿಚ್ಛೇದನ ನನಗೆ ಬೇಕಾಗಿಲ್ಲ.", "ವಿಚ್ಛೇದನ ನನಗೆ ಬೇಕಾಗಿಲ್ಲ")]
KNR_NODIV_P = [("Nanage divorce beda.", "divorce beda"),
               ("Nanu divorce keluttilla.", "divorce keluttilla"),
               ("Divorce nanage bekagilla.", "Divorce nanage bekagilla")]
NOVIOL_P = {"en": EN_NOVIOL_P, "kn": KN_NOVIOL_P, "kn_roman": KNR_NOVIOL_P}
NODIV_P = {"en": EN_NODIV_P, "kn": KN_NODIV_P, "kn_roman": KNR_NODIV_P}

def en_lockout(dur, house_owner):
    v = [
        (f"My husband changed the lock of our house {dur} ago and I cannot get in.",
         "changed the lock"),
        (f"My husband put a new lock on the house door {dur} ago and stopped me from entering.",
         "put a new lock"),
        (f"I came back home {dur} ago to find the lock changed and the door bolted from inside.",
         "lock changed"),
        (f"My husband bolted the house door {dur} ago and told me not to come back.",
         "bolted the house door"),
        (f"The lock on our house was changed by my husband {dur} ago while I was away.",
         "lock on our house was changed"),
    ]
    text, anchor = pick(v)
    own = {"husband": "The house stands in my husband's name.",
           "joint": "The house is in both our names.",
           "wife": "The house is in my name."}[house_owner]
    return text, anchor, own

def en_thrown(dur):
    v = [
        (f"My husband threw me out of the house {dur} ago.",
         "threw me out of the house"),
        (f"My husband and his mother asked me to leave the house {dur} ago and I have been staying with my sister since then.",
         "asked me to leave the house"),
        (f"I was sent out of my own house {dur} ago and my clothes are still inside.",
         "sent out of my own house"),
        (f"My husband told me to get out of the house {dur} ago and I have not been allowed back.",
         "told me to get out of the house"),
        (f"My in-laws pushed me out of the house {dur} ago and kept my belongings inside.",
         "pushed me out of the house"),
    ]
    return pick(v)

def en_lockout_compact():
    """Short lockout/thrown-out one-liners for <=25-word records."""
    v = [("My husband changed the lock and shut me out.", "changed the lock"),
         ("My husband put a new lock and kept me out.", "put a new lock"),
         ("My husband threw me out of the house.", "threw me out of the house")]
    return pick(v)

def en_stridhan_demand_compact():
    v = [("I asked for my gold back, but they refuse.", "asked for my gold back"),
         ("I asked for my jewellery back, but they said no.", "asked for my jewellery back")]
    return pick(v)

def en_threat(dur=None):
    v = [
        (f"My husband keeps saying he will throw me out of the house and change the locks.",
         "will throw me out of the house"),
        (f"My husband threatens to lock me out of the house if I argue with him.",
         "threatens to lock me out"),
        (f"My husband warns me every week that he will change the lock and keep me outside.",
         "will change the lock"),
        (f"My husband says he will send me out of the house and not let me back in.",
         "will send me out of the house"),
    ]
    return pick(v)

def en_violence():
    v = [
        ("He hit me last week and I had to go to a doctor.", "hit me last week"),
        ("He beats me whenever we quarrel.", "beats me"),
        ("He slapped me in front of the children yesterday.", "slapped me"),
        ("He pushed me down and hurt my arm last month.", "pushed me down"),
        ("He twisted my wrist and threatened to hit me again.", "twisted my wrist"),
    ]
    return pick(v)

def en_protection():
    v = [
        ("I want the court to order him to stay away from me and stop hurting me.",
         "order him to stay away from me"),
        ("I want protection from the court so he cannot come near me or the house.",
         "want protection from the court"),
        ("I need a court order that stops him from hitting me and threatening me.",
         "court order that stops him"),
        ("I want the court to stop him from coming to the house and harassing me.",
         "stop him from coming to the house"),
    ]
    return pick(v)

def en_money_stop(amt, dur):
    v = [
        (f"My husband stopped giving me money {dur} ago.", "stopped giving me money"),
        (f"My husband has sent me no money at all for {dur}.", "sent me no money"),
        (f"I have received no money from my husband for {dur}.", "received no money"),
        (f"My husband cut off all money {dur} ago.",
         "cut off all money"),
    ]
    return pick(v)

def en_maint_ask(amt):
    v = [
        (f"I need {amt} every month to run the house and feed the children.",
         f"need {amt} every month"),
        (f"I want monthly maintenance of {amt} from my husband.",
         f"monthly maintenance of {amt}"),
        (f"Please help me get {amt} a month for our living expenses.",
         f"{amt} a month"),
        (f"I cannot manage without {amt} every month from him.",
         f"without {amt} every month"),
    ]
    return pick(v)

def en_divorce_ask():
    v = [
        ("I want to divorce my husband.", "divorce my husband"),
        ("I have decided to ask for a divorce.", "ask for a divorce"),
        ("I want to end this marriage through divorce.", "end this marriage through divorce"),
        ("I want the court to grant me a divorce.", "grant me a divorce"),
    ]
    return pick(v)

def en_divorce_no():
    v = [
        ("I have been thinking about divorce but I have not asked for it yet.",
         "have not asked for it yet"),
        ("Divorce is on my mind, but I have not filed anything.",
         "have not filed anything"),
        ("I keep wondering whether to ask for a divorce, but I have not decided.",
         "have not decided"),
        ("People tell me to file for divorce, but I am only thinking about it.",
         "only thinking about it"),
    ]
    return pick(v)

def en_custody_ask(age_phrase):
    v = [
        (f"I want custody of my {age_phrase}.", f"custody of my {age_phrase}"),
        (f"My {age_phrase} should stay with me.",
         "should stay with me"),
        (f"I want my {age_phrase} to live with me.", f"my {age_phrase} to live with me"),
        (f"I am asking for custody of my {age_phrase}.", f"custody of my {age_phrase}"),
    ]
    return pick(v)

def en_child_stay(age_phrase, sex=None):
    v = [
        (f"My {age_phrase} lives with me.", f"My {age_phrase} lives with me"),
        (f"My {age_phrase} is with me now.", f"My {age_phrase} is with me"),
        (f"I look after my {age_phrase} every day.", f"look after my {age_phrase}"),
    ]
    return pick(v)

def en_school_fees():
    v = [
        ("I also have to pay my child's school fees every term.",
         "pay my child's school fees"),
        ("The school fees of my child are pending and I cannot pay them.",
         "school fees of my child are pending"),
        ("My child's school keeps asking for fees I cannot afford.",
         "school keeps asking for fees"),
    ]
    return pick(v)

def en_stridhan():
    v = [
        ("My gold jewellery is kept by my mother-in-law and she will not return it.",
         "gold jewellery is kept by my mother-in-law"),
        ("My husband took my gold bangles at the wedding and never gave them back.",
         "took my gold bangles"),
        ("My stridhan gold is with my in-laws and they refuse to return it.",
         "stridhan gold is with my in-laws"),
        ("All my wedding gold is locked in my mother-in-law's cupboard.",
         "wedding gold is locked"),
    ]
    return pick(v)

def en_stridhan_demand():
    v = [
        ("I asked them many times to return my gold, but they refuse.",
         "asked them many times to return my gold"),
        ("I went and asked for my gold back last month and they said no.",
         "asked for my gold back"),
        ("I have asked for my jewellery back again and again, but they keep saying no.",
         "asked for my jewellery back"),
    ]
    return pick(v)

def en_stridhan_nodemand():
    v = [
        ("I have not asked them for my gold back yet.",
         "have not asked them for my gold back yet"),
        ("I have not yet asked for my jewellery to be returned.",
         "have not yet asked for my jewellery"),
    ]
    return pick(v)

def en_injury(med):
    v = [
        (f"The beating left me with injuries and hospital bills of {med}.",
         f"hospital bills of {med}"),
        (f"I spent {med} on treatment after he hurt me.",
         f"spent {med} on treatment"),
        (f"My medical bills after the attack came to {med}.",
         f"medical bills after the attack came to {med}"),
    ]
    return pick(v)

def en_contrast_sister(key, sister_pol):
    """Opposite-polarity fact about the sister (P5) on the same key.
    sister_pol is the SISTER's polarity; the caller passes the opposite of
    the claimant's bound state so the record is structurally conflicting."""
    name = pick(EN_SISTER)
    pos = {
        "divorce_asked": (f"My sister {name} wants a divorce from her husband.",
                          "wants a divorce"),
        "money_fact": (f"My sister {name} also gets no money from her husband.",
                       "gets no money"),
        "custody_claim": (f"My sister {name} is asking for custody of her son.",
                          "is asking for custody"),
        "violence": (f"My sister {name} says her husband hit her last week.",
                     "hit her last week"),
        "maintenance_asked": (f"My sister {name} asks her husband for monthly money.",
                              "asks her husband for monthly money"),
        "residence_claim": (f"My sister {name} is asking to return to her husband's house.",
                            "is asking to return"),
    }
    neg = {
        "divorce_asked": (f"My sister {name} does not want a divorce from her husband.",
                          "does not want a divorce"),
        "money_fact": (f"My sister {name} has no money trouble with her husband.",
                       "has no money trouble"),
        "custody_claim": (f"My sister {name} is not asking for custody of her son.",
                          "is not asking for custody"),
        "violence": (f"My sister {name} says her husband has never hit her.",
                     "has never hit her"),
        "maintenance_asked": (f"My sister {name} does not ask her husband for monthly money.",
                              "does not ask her husband for monthly money"),
        "residence_claim": (f"My sister {name} is not asking to return to her husband's house.",
                            "is not asking to return"),
    }
    text, anchor = (pos if sister_pol == "positive" else neg)[key]
    return text, anchor, sister_pol


# ---------------------------------------------------------------- KN fragments
KN_OPEN = [
    "ನನಗೆ ಮನೆಯಲ್ಲಿ ಒಂದು ಸಮಸ್ಯೆ ಆಗಿದೆ, ಸಹಾಯ ಬೇಕು.",
    "ನಾನು ತುಂಬಾ ಕಷ್ಟದಲ್ಲಿದ್ದೇನೆ, ಏನು ಮಾಡಬೇಕೆಂದು ತಿಳಿಯುತ್ತಿಲ್ಲ.",
    "ನನ್ನ ವೈವಾಹಿಕ ಜೀವನ ತುಂಬಾ ಕಷ್ಟವಾಗಿದೆ, ನನಗೆ ದಾರಿ ತೋರಿಸಿ.",
    "ನನಗೆ ಒಂದು ಕೌಟುಂಬಿಕ ಸಮಸ್ಯೆ ಇದೆ, ನನ್ನ ಆಯ್ಕೆಗಳು ಏನೆಂದು ತಿಳಿಯಬೇಕು.",
    "ದಯವಿಟ್ಟು ನನ್ನ ಪರಿಸ್ಥಿತಿಯಲ್ಲಿ ನಾನು ಏನು ಮಾಡಬಹುದೆಂದು ಹೇಳಿ.",
]
KN_CLOSE = [
    "ನಾನು ಈಗ ಏನು ಮಾಡಬೇಕು?",
    "ದಯವಿಟ್ಟು ನಾನು ತೆಗೆದುಕೊಳ್ಳಬಹುದಾದ ಹೆಜ್ಜೆಗಳನ್ನು ಹೇಳಿ.",
    "ಇದಕ್ಕೆ ಏನು ಪರಿಹಾರ ಇದೆ?",
    "ಕಾನೂನಿನಲ್ಲಿ ನನಗೆ ಏನು ಅವಕಾಶ ಇದೆ ಎಂದು ತಿಳಿಸಿ.",
    "ನಾನು ಮುಂದೆ ಏನು ಮಾಡಬೇಕು?",
]
KN_NOVIOL = [
    "ನನ್ನ ಗಂಡ ನನ್ನನ್ನು ಎಂದಿಗೂ ಹೊಡೆದಿಲ್ಲ.",
    "ನನ್ನ ಗಂಡ ನನ್ನ ಮೇಲೆ ಎಂದಿಗೂ ಕೈ ಎತ್ತಿಲ್ಲ.",
    "ಹೊಡೆಯುವುದು ಅಥವಾ ಬಡಿಯುವುದು ನಡೆದಿಲ್ಲ.",
]
KN_NODIVORCE = [
    "ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ.",
    "ನಾನು ವಿಚ್ಛೇದನ ಕೇಳುತ್ತಿಲ್ಲ.",
    "ವಿಚ್ಛೇದನ ನನಗೆ ಬೇಕಾಗಿಲ್ಲ.",
]

def kn_lockout(dur, house_owner):
    v = [
        (f"ನನ್ನ ಗಂಡ ಮನೆಯ ಬಾಗಿಲಿಗೆ ಹೊಸ ಬೀಗ ಹಾಕಿ, {dur}ದಿಂದ ನನ್ನನ್ನು ಒಳಗೆ ಬಿಡುತ್ತಿಲ್ಲ.",
         "ಹೊಸ ಬೀಗ ಹಾಕಿ"),
        (f"ನನ್ನ ಗಂಡ {dur} ಹಿಂದೆ ಮನೆಯ ಬೀಗ ಬದಲಾಯಿಸಿ, ನನ್ನನ್ನು ಒಳಗೆ ಬಿಡುತ್ತಿಲ್ಲ.",
         "ಬೀಗ ಬದಲಾಯಿಸಿ"),
        (f"ನಾನು ಕೆಲಸಕ್ಕೆ ಹೋದಾಗ ನನ್ನ ಗಂಡ ಮನೆಯ ಬೀಗ ಬದಲಾಯಿಸಿಬಿಟ್ಟನು.",
         "ಬೀಗ ಬದಲಾಯಿಸಿಬಿಟ್ಟನು"),
        (f"ನನ್ನ ಗಂಡ ಮನೆಯ ಬಾಗಿಲಿಗೆ ಬೀಗ ಹಾಕಿ, {dur}ದಿಂದ ನನ್ನನ್ನು ಹೊರಗೆ ಇಟ್ಟಿದ್ದಾನೆ.",
         "ಬೀಗ ಹಾಕಿ"),
    ]
    text, anchor = pick(v)
    own = {"husband": "ಮನೆ ನನ್ನ ಗಂಡನ ಹೆಸರಿನಲ್ಲಿದೆ.",
           "joint": "ಮನೆ ನಮ್ಮಿಬ್ಬರ ಹೆಸರಿನಲ್ಲಿದೆ.",
           "wife": "ಮನೆ ನನ್ನ ಹೆಸರಿನಲ್ಲಿದೆ."}[house_owner]
    return text, anchor, own

def kn_thrown(dur):
    v = [
        (f"ನನ್ನ ಗಂಡ {dur} ಹಿಂದೆ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿದನು.",
         "ಮನೆಯಿಂದ ಆಚೆ ಹಾಕಿದನು"),
        (f"ನನ್ನ ಗಂಡ ಮತ್ತು ಅತ್ತೆ {dur} ಹಿಂದೆ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಹೋಗುವಂತೆ ಹೇಳಿದರು, ನಾನು ಅಂದಿನಿಂದ ನನ್ನ ತಂಗಿಯ ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ.",
         "ಮನೆಯಿಂದ ಹೋಗುವಂತೆ ಹೇಳಿದರು"),
        (f"ನನ್ನನ್ನು ನನ್ನ ಸ್ವಂತ ಮನೆಯಿಂದ {dur} ಹಿಂದೆ ಹೊರಗೆ ಕಳುಹಿಸಿದರು, ನನ್ನ ಬಟ್ಟೆಗಳು ಇನ್ನೂ ಒಳಗೇ ಇವೆ.",
         "ಹೊರಗೆ ಕಳುಹಿಸಿದರು"),
        (f"ನನ್ನ ಗಂಡ {dur} ಹಿಂದೆ ಮನೆಯಿಂದ ಹೊರಗೆ ಹೋಗುವಂತೆ ಹೇಳಿದನು, ಅಂದಿನಿಂದ ನಾನು ಹಿಂದಿರುಗಿಲ್ಲ.",
         "ಮನೆಯಿಂದ ಹೊರಗೆ ಹೋಗುವಂತೆ ಹೇಳಿದನು"),
    ]
    return pick(v)

def kn_threat():
    v = [
        ("ನನ್ನ ಗಂಡ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಆಚೆ ಹಾಕುವುದಾಗಿ ಮತ್ತು ಬೀಗ ಬದಲಾಯಿಸುವುದಾಗಿ ಹೇಳುತ್ತಲೇ ಇರುತ್ತಾನೆ.",
         "ಆಚೆ ಹಾಕುವುದಾಗಿ"),
        ("ನನ್ನ ಗಂಡ ನಾನು ಜಗಳವಾಡಿದರೆ ಮನೆಯಿಂದ ಹೊರಗೆ ಹಾಕುವುದಾಗಿ ಬೆದರಿಸುತ್ತಾನೆ.",
         "ಹೊರಗೆ ಹಾಕುವುದಾಗಿ ಬೆದರಿಸುತ್ತಾನೆ"),
        ("ನನ್ನ ಗಂಡ ಪ್ರತಿ ವಾರ ಬೀಗ ಬದಲಾಯಿಸಿ ನನ್ನನ್ನು ಹೊರಗೆ ಇಡುವುದಾಗಿ ಎಚ್ಚರಿಸುತ್ತಾನೆ.",
         "ಬೀಗ ಬದಲಾಯಿಸಿ ನನ್ನನ್ನು ಹೊರಗೆ ಇಡುವುದಾಗಿ"),
    ]
    return pick(v)

def kn_violence():
    v = [
        ("ಅವನು ಕಳೆದ ವಾರ ನನ್ನನ್ನು ಹೊಡೆದನು, ನಾನು ವೈದ್ಯರ ಬಳಿ ಹೋಗಬೇಕಾಯಿತು.", "ಹೊಡೆದನು"),
        ("ನಾವು ಜಗಳವಾಡಿದಾಗಲೆಲ್ಲ ಅವನು ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಾನೆ.", "ಹೊಡೆಯುತ್ತಾನೆ"),
        ("ಅವನು ನಿನ್ನೆ ಮಕ್ಕಳ ಮುಂದೆ ನನಗೆ ಕಪಾಳಮೋಕ್ಷ ಮಾಡಿದನು.", "ಕಪಾಳಮೋಕ್ಷ ಮಾಡಿದನು"),
        ("ಅವನು ನನ್ನನ್ನು ತಳ್ಳಿ ನನ್ನ ಕೈಗೆ ಗಾಯ ಮಾಡಿದನು.", "ತಳ್ಳಿ ನನ್ನ ಕೈಗೆ ಗಾಯ ಮಾಡಿದನು"),
    ]
    return pick(v)

def kn_protection():
    v = [
        ("ನನ್ನನ್ನು ಹೊಡೆಯುವುದನ್ನು ನಿಲ್ಲಿಸಿ, ನನ್ನಿಂದ ದೂರವಿರಲು ಕೋರ್ಟ್ ಅವನಿಗೆ ಆದೇಶಿಸಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ.",
         "ದೂರವಿರಲು ಕೋರ್ಟ್ ಅವನಿಗೆ ಆದೇಶಿಸಬೇಕೆಂದು"),
        ("ಅವನು ನನ್ನ ಬಳಿ ಅಥವಾ ಮನೆಯ ಬಳಿ ಬರದಂತೆ ಕೋರ್ಟ್ ರಕ್ಷಣೆ ಬೇಕು.",
         "ಕೋರ್ಟ್ ರಕ್ಷಣೆ ಬೇಕು"),
        ("ನನ್ನನ್ನು ಹೊಡೆಯುವುದನ್ನು ಮತ್ತು ಬೆದರಿಸುವುದನ್ನು ನಿಲ್ಲಿಸಲು ಕೋರ್ಟ್ ಆದೇಶ ಬೇಕು.",
         "ನಿಲ್ಲಿಸಲು ಕೋರ್ಟ್ ಆದೇಶ ಬೇಕು"),
    ]
    return pick(v)

def kn_money_stop(amt, dur):
    v = [
        (f"ನನ್ನ ಗಂಡ {dur}ದಿಂದ ನನಗೆ ಹಣ ಕೊಡುತ್ತಿಲ್ಲ.", "ಹಣ ಕೊಡುತ್ತಿಲ್ಲ"),
        (f"ನನ್ನ ಗಂಡ {dur}ದಿಂದ ನನಗೆ ಯಾವುದೇ ಹಣ ಕೊಟ್ಟಿಲ್ಲ.", "ಯಾವುದೇ ಹಣ ಕೊಟ್ಟಿಲ್ಲ"),
        (f"ನನಗೆ {dur}ದಿಂದ ಗಂಡನಿಂದ ಯಾವುದೇ ಹಣ ಬಂದಿಲ್ಲ.", "ಯಾವುದೇ ಹಣ ಬಂದಿಲ್ಲ"),
        (f"ನನ್ನ ಗಂಡ {dur} ಹಿಂದೆ ಹಣ ಕೊಡುವುದನ್ನು ನಿಲ್ಲಿಸಿದನು, ಮನೆ ನಡೆಸಲು ನನಗೆ ಕಷ್ಟವಾಗುತ್ತಿದೆ.",
         "ಹಣ ಕೊಡುವುದನ್ನು ನಿಲ್ಲಿಸಿದನು"),
    ]
    return pick(v)

def kn_maint_ask(amt):
    v = [
        (f"ಮನೆ ನಡೆಸಲು ಮತ್ತು ಮಕ್ಕಳಿಗೆ ಊಟಕ್ಕೆ ಪ್ರತಿ ತಿಂಗಳು ನನಗೆ {amt} ಬೇಕು.",
         f"ಪ್ರತಿ ತಿಂಗಳು ನನಗೆ {amt} ಬೇಕು"),
        (f"ನನ್ನ ಗಂಡನಿಂದ ತಿಂಗಳಿಗೆ {amt} ಜೀವನಾಂಶ ಬೇಕು.", f"ತಿಂಗಳಿಗೆ {amt} ಜೀವನಾಂಶ ಬೇಕು"),
        (f"ನಮ್ಮ ಜೀವನ ಖರ್ಚಿಗೆ ತಿಂಗಳಿಗೆ {amt} ಕೊಡಲು ಸಹಾಯ ಮಾಡಿ.",
         f"ತಿಂಗಳಿಗೆ {amt} ಕೊಡಲು"),
        (f"ಅವನಿಂದ ಪ್ರತಿ ತಿಂಗಳು {amt} ಇಲ್ಲದೆ ನಾನು ನಿಭಾಯಿಸಲು ಆಗುವುದಿಲ್ಲ.",
         f"ಪ್ರತಿ ತಿಂಗಳು {amt} ಇಲ್ಲದೆ"),
    ]
    return pick(v)

def kn_divorce_ask():
    v = [
        ("ನನಗೆ ನನ್ನ ಗಂಡನಿಂದ ವಿಚ್ಛೇದನ ಬೇಕು.", "ವಿಚ್ಛೇದನ ಬೇಕು"),
        ("ನಾನು ವಿಚ್ಛೇದನ ಕೇಳಲು ನಿರ್ಧರಿಸಿದ್ದೇನೆ.", "ವಿಚ್ಛೇದನ ಕೇಳಲು ನಿರ್ಧರಿಸಿದ್ದೇನೆ"),
        ("ನಾನು ಈ ಮದುವೆಯನ್ನು ವಿಚ್ಛೇದನದ ಮೂಲಕ ಕೊನೆಗೊಳಿಸಲು ಬಯಸುತ್ತೇನೆ.",
         "ವಿಚ್ಛೇದನದ ಮೂಲಕ ಕೊನೆಗೊಳಿಸಲು"),
        ("ನನಗೆ ವಿಚ್ಛೇದನ ನೀಡಬೇಕೆಂದು ಕೋರ್ಟ್‌ಗೆ ಕೇಳಲು ಬಯಸುತ್ತೇನೆ.",
         "ವಿಚ್ಛೇದನ ನೀಡಬೇಕೆಂದು"),
    ]
    return pick(v)

def kn_divorce_no():
    v = [
        ("ವಿಚ್ಛೇದನದ ಬಗ್ಗೆ ನಾನು ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ, ಆದರೆ ಇನ್ನೂ ಕೇಳಿಲ್ಲ.",
         "ಇನ್ನೂ ಕೇಳಿಲ್ಲ"),
        ("ವಿಚ್ಛೇದನ ನನ್ನ ಮನಸ್ಸಿನಲ್ಲಿದೆ, ಆದರೆ ನಾನು ಏನನ್ನೂ ಸಲ್ಲಿಸಿಲ್ಲ.",
         "ಏನನ್ನೂ ಸಲ್ಲಿಸಿಲ್ಲ"),
        ("ವಿಚ್ಛೇದನ ಕೇಳಬೇಕೇ ಎಂದು ನಾನು ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ, ಆದರೆ ನಿರ್ಧರಿಸಿಲ್ಲ.",
         "ನಿರ್ಧರಿಸಿಲ್ಲ"),
    ]
    return pick(v)

def kn_custody_ask(age_phrase):
    v = [
        (f"ನನ್ನ {age_phrase} ಪಾಲನೆ ನನಗೆ ಬೇಕು.", f"{age_phrase} ಪಾಲನೆ ನನಗೆ ಬೇಕು"),
        (f"ನನ್ನ {age_phrase} ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು, ಅದನ್ನು ಕೋರ್ಟ್ ಹೇಳಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ.",
         "ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು"),
        (f"ನನ್ನ {age_phrase} ನನ್ನ ಜೊತೆ ವಾಸವಾಗಿರಬೇಕೆಂದು ನಾನು ಬಯಸುತ್ತೇನೆ.",
         "ನನ್ನ ಜೊತೆ ವಾಸವಾಗಿರಬೇಕೆಂದು"),
        (f"ನಾನು ನನ್ನ {age_phrase} ಪಾಲನೆಯನ್ನು ಕೇಳುತ್ತಿದ್ದೇನೆ.",
         f"{age_phrase} ಪಾಲನೆಯನ್ನು ಕೇಳುತ್ತಿದ್ದೇನೆ"),
    ]
    return pick(v)

def kn_child_stay(age_phrase, sex):
    verb = "ಇದ್ದಾಳೆ" if sex == "female" else "ಇದ್ದಾನೆ"
    v = [
        (f"ನನ್ನ {age_phrase} ನನ್ನ ಜೊತೆಯಲ್ಲೇ {verb}.", f"ನನ್ನ ಜೊತೆಯಲ್ಲೇ {verb}"),
        (f"ನಾನು ಪ್ರತಿದಿನ ನನ್ನ {age_phrase} ನೋಡಿಕೊಳ್ಳುತ್ತೇನೆ.",
         f"ನನ್ನ {age_phrase} ನೋಡಿಕೊಳ್ಳುತ್ತೇನೆ"),
    ]
    return pick(v)

def kn_school_fees():
    v = [
        ("ನನ್ನ ಮಗುವಿನ ಶಾಲಾ ಶುಲ್ಕವನ್ನು ಪ್ರತಿ ಅವಧಿಯಲ್ಲಿ ನಾನು ಕಟ್ಟಬೇಕು.",
         "ಶಾಲಾ ಶುಲ್ಕವನ್ನು ಪ್ರತಿ ಅವಧಿಯಲ್ಲಿ"),
        ("ನನ್ನ ಮಗುವಿನ ಶಾಲಾ ಶುಲ್ಕ ಬಾಕಿ ಇದೆ, ನನಗೆ ಕಟ್ಟಲು ಆಗುತ್ತಿಲ್ಲ.",
         "ಶಾಲಾ ಶುಲ್ಕ ಬಾಕಿ ಇದೆ"),
    ]
    return pick(v)

def kn_stridhan():
    v = [
        ("ನನ್ನ ಚಿನ್ನಾಭರಣ ನನ್ನ ಅತ್ತೆಯ ಬಳಿ ಇದೆ, ಅವಳು ಹಿಂದಿರುಗಿಸುತ್ತಿಲ್ಲ.",
         "ಚಿನ್ನಾಭರಣ ನನ್ನ ಅತ್ತೆಯ ಬಳಿ ಇದೆ"),
        ("ಮದುವೆಯಲ್ಲಿ ನನ್ನ ಗಂಡ ನನ್ನ ಚಿನ್ನದ ಬಳೆ ಮತ್ತು ಸರ ತೆಗೆದುಕೊಂಡನು, ಇನ್ನೂ ಹಿಂದಿರುಗಿಸಿಲ್ಲ.",
         "ಚಿನ್ನದ ಬಳೆ ಮತ್ತು ಸರ ತೆಗೆದುಕೊಂಡನು"),
        ("ನನ್ನ ಸ್ತ್ರೀಧನ ಚಿನ್ನ ನನ್ನ ಅತ್ತೆಯ ಮನೆಯಲ್ಲಿದೆ, ಅವರು ಹಿಂದಿರುಗಿಸಲು ನಿರಾಕರಿಸುತ್ತಿದ್ದಾರೆ.",
         "ಸ್ತ್ರೀಧನ ಚಿನ್ನ ನನ್ನ ಅತ್ತೆಯ ಮನೆಯಲ್ಲಿದೆ"),
        ("ನನ್ನ ಮದುವೆಯ ಚಿನ್ನವೆಲ್ಲ ನನ್ನ ಅತ್ತೆಯ ಬೀರುವಿನಲ್ಲಿ ಬೀಗ ಹಾಕಿದೆ.",
         "ಮದುವೆಯ ಚಿನ್ನವೆಲ್ಲ ನನ್ನ ಅತ್ತೆಯ ಬೀರುವಿನಲ್ಲಿ"),
    ]
    return pick(v)

def kn_stridhan_demand():
    v = [
        ("ನನ್ನ ಚಿನ್ನವನ್ನು ಹಿಂದಿರುಗಿಸಲು ನಾನು ಹಲವು ಬಾರಿ ಕೇಳಿದೆ, ಆದರೆ ಅವರು ನಿರಾಕರಿಸುತ್ತಾರೆ.",
         "ಹಿಂದಿರುಗಿಸಲು ನಾನು ಹಲವು ಬಾರಿ ಕೇಳಿದೆ"),
        ("ಕಳೆದ ತಿಂಗಳು ನಾನು ಹೋಗಿ ನನ್ನ ಚಿನ್ನವನ್ನು ಹಿಂದಿರುಗಿಸಲು ಕೇಳಿದೆ, ಅವರು ಇಲ್ಲ ಎಂದರು.",
         "ಹಿಂದಿರುಗಿಸಲು ಕೇಳಿದೆ"),
    ]
    return pick(v)

def kn_stridhan_nodemand():
    return ("ನನ್ನ ಚಿನ್ನವನ್ನು ಹಿಂದಿರುಗಿಸಲು ನಾನು ಇನ್ನೂ ಕೇಳಿಲ್ಲ.",
            "ಹಿಂದಿರುಗಿಸಲು ನಾನು ಇನ್ನೂ ಕೇಳಿಲ್ಲ")

def kn_injury(med):
    v = [
        (f"ಹೊಡೆತದಿಂದ ನನಗೆ ಗಾಯಗಳಾಗಿ, ಆಸ್ಪತ್ರೆ ಖರ್ಚು {med} ಆಯಿತು.",
         f"ಆಸ್ಪತ್ರೆ ಖರ್ಚು {med} ಆಯಿತು"),
        (f"ಅವನು ನನಗೆ ಗಾಯ ಮಾಡಿದ ನಂತರ ಚಿಕಿತ್ಸೆಗೆ ನಾನು {med} ಖರ್ಚು ಮಾಡಿದೆ.",
         f"ಚಿಕಿತ್ಸೆಗೆ ನಾನು {med} ಖರ್ಚು ಮಾಡಿದೆ"),
    ]
    return pick(v)

def kn_contrast_sister(key, sister_pol):
    name = pick(KN_SISTER)
    pos = {
        "divorce_asked": (f"ನನ್ನ ತಂಗಿ {name} ಗೆ ತನ್ನ ಗಂಡನಿಂದ ವಿಚ್ಛೇದನ ಬೇಕು.", "ವಿಚ್ಛೇದನ ಬೇಕು"),
        "money_fact": (f"ನನ್ನ ತಂಗಿ {name} ಗೂ ತನ್ನ ಗಂಡನಿಂದ ಹಣ ಬರುತ್ತಿಲ್ಲ.", "ಹಣ ಬರುತ್ತಿಲ್ಲ"),
        "custody_claim": (f"ನನ್ನ ತಂಗಿ {name} ತನ್ನ ಮಗನ ಪಾಲನೆಯನ್ನು ಕೇಳುತ್ತಿದ್ದಾಳೆ.", "ಪಾಲನೆಯನ್ನು ಕೇಳುತ್ತಿದ್ದಾಳೆ"),
        "violence": (f"ನನ್ನ ತಂಗಿ {name} ತನ್ನ ಗಂಡ ತನ್ನನ್ನು ಕಳೆದ ವಾರ ಹೊಡೆದನು ಎನ್ನುತ್ತಾಳೆ.", "ಕಳೆದ ವಾರ ಹೊಡೆದನು"),
        "maintenance_asked": (f"ನನ್ನ ತಂಗಿ {name} ತನ್ನ ಗಂಡನಿಂದ ತಿಂಗಳ ಹಣ ಕೇಳುತ್ತಾಳೆ.", "ತಿಂಗಳ ಹಣ ಕೇಳುತ್ತಾಳೆ"),
        "residence_claim": (f"ನನ್ನ ತಂಗಿ {name} ತನ್ನ ಗಂಡನ ಮನೆಗೆ ಹಿಂದಿರುಗಲು ಕೇಳುತ್ತಿದ್ದಾಳೆ.", "ಹಿಂದಿರುಗಲು ಕೇಳುತ್ತಿದ್ದಾಳೆ"),
    }
    neg = {
        "divorce_asked": (f"ನನ್ನ ತಂಗಿ {name} ಗೆ ತನ್ನ ಗಂಡನಿಂದ ವಿಚ್ಛೇದನ ಬೇಡ.", "ವಿಚ್ಛೇದನ ಬೇಡ"),
        "money_fact": (f"ನನ್ನ ತಂಗಿ {name} ಗೆ ತನ್ನ ಗಂಡನೊಂದಿಗೆ ಹಣದ ತೊಂದರೆ ಇಲ್ಲ.", "ಹಣದ ತೊಂದರೆ ಇಲ್ಲ"),
        "custody_claim": (f"ನನ್ನ ತಂಗಿ {name} ತನ್ನ ಮಗನ ಪಾಲನೆಯನ್ನು ಕೇಳುತ್ತಿಲ್ಲ.", "ಪಾಲನೆಯನ್ನು ಕೇಳುತ್ತಿಲ್ಲ"),
        "violence": (f"ನನ್ನ ತಂಗಿ {name} ತನ್ನ ಗಂಡ ತನ್ನನ್ನು ಎಂದಿಗೂ ಹೊಡೆದಿಲ್ಲ ಎನ್ನುತ್ತಾಳೆ.", "ಎಂದಿಗೂ ಹೊಡೆದಿಲ್ಲ"),
        "maintenance_asked": (f"ನನ್ನ ತಂಗಿ {name} ತನ್ನ ಗಂಡನಿಂದ ತಿಂಗಳ ಹಣ ಕೇಳುತ್ತಿಲ್ಲ.", "ತಿಂಗಳ ಹಣ ಕೇಳುತ್ತಿಲ್ಲ"),
        "residence_claim": (f"ನನ್ನ ತಂಗಿ {name} ತನ್ನ ಗಂಡನ ಮನೆಗೆ ಹಿಂದಿರುಗಲು ಕೇಳುತ್ತಿಲ್ಲ.", "ಹಿಂದಿರುಗಲು ಕೇಳುತ್ತಿಲ್ಲ"),
    }
    text, anchor = (pos if sister_pol == "positive" else neg)[key]
    return text, anchor, sister_pol


# ---------------------------------------------------------------- KNR fragments
KNR_OPEN = [
    "Nanage maneyalli ondu samasye agide, sahaya beku.",
    "Nanu tumba kashtadalliddene, enu madabeku anta tiliyuttilla.",
    "Nanna vaivahika jeevana tumba kashtavagide, nanage dari torisi.",
    "Nanage ondu koutumbika samasye ide, nanna aykegalu enu anta tiliyabeku.",
    "Dayavittu nanna paristhitiyalli nanu enu madabahudu anta heli.",
]
KNR_CLOSE = [
    "Nanu eega enu madabeku?",
    "Dayavittu nanu tegedukollabahudada hejjegalannu heli.",
    "Idakke enu parihara ide?",
    "Kanooninalli nanage enu avakasha ide anta tilisi.",
    "Nanu munde enu madabeku?",
]
KNR_NOVIOL = [
    "Nanna ganda nannannu endigu hodedilla.",
    "Nanna ganda nanna mele endigu kai ettililla.",
    "Hodeyuvudu athava badiyuvudu nadedilla.",
]
KNR_NODIVORCE = [
    "Nanage divorce beda.",
    "Nanu divorce keluttilla.",
    "Divorce nanage bekagilla.",
]

def knr_lockout(dur, house_owner):
    v = [
        (f"Nanna ganda maneya bagilige hosa beega haki, {dur}inda nannannu olage biduttilla.",
         "hosa beega haki"),
        (f"Nanna ganda {dur} hinde maneya beega badalayisi, nannannu olage biduttilla.",
         "beega badalayisi"),
        (f"Nanu kelasakke hodaga nanna ganda maneya beega badalayisibittanu.",
         "beega badalayisibittanu"),
        (f"Nanna ganda maneya bagilige beega haki, {dur}inda nannannu horage ittiddaane.",
         "beega haki"),
    ]
    text, anchor = pick(v)
    own = {"husband": "Mane nanna gandana hesarinallide.",
           "joint": "Mane nammibbara hesarinallide.",
           "wife": "Mane nanna hesarinallide."}[house_owner]
    return text, anchor, own

def knr_thrown(dur):
    v = [
        (f"Nanna ganda {dur} hinde nannannu maneyinda horahakidanu.",
         "maneyinda horahakidanu"),
        (f"Nanna ganda mattu atte {dur} hinde nannannu maneyinda hoguvante helidaru, nanu andininda nanna tangiya maneyalli iddene.",
         "maneyinda hoguvante helidaru"),
        (f"Nannannu nanna svanta maneyinda {dur} hinde horage kaluhisidaru, nanna battegalu innu olage ive.",
         "horage kaluhisidaru"),
        (f"Nanna ganda {dur} hinde maneyinda horage hoguvante helidanu, andininda nanu hindirugilla.",
         "maneyinda horage hoguvante helidanu"),
    ]
    return pick(v)

def knr_threat():
    v = [
        ("Nanna ganda nannannu maneyinda horahakuvudagi mattu beega badalayisuvudagi heluttalle iruttane.",
         "horahakuvudagi"),
        ("Nanna ganda nanu jagalavadidare maneyinda horage hakuvudagi bedarisuttane.",
         "horage hakuvudagi bedarisuttane"),
        ("Nanna ganda prati vara beega badalayisi nannannu horage iduvudagi eccharisuttane.",
         "beega badalayisi nannannu horage iduvudagi"),
    ]
    return pick(v)

def knr_violence():
    v = [
        ("Avanu kaleda vara nannannu hodedanu, nanu vaidhyara bali hogabekayitu.", "hodedanu"),
        ("Navu jagalavadidagella avanu nannannu hodeyuttane.", "hodeyuttane"),
        ("Avanu ninne makkala munde nanage kapalamoskha madidanu.", "kapalamoskha madidanu"),
        ("Avanu nannannu talli nanna kaige gaya madidanu.", "talli nanna kaige gaya madidanu"),
    ]
    return pick(v)

def knr_protection():
    v = [
        ("Nannannu hodeyuvudannu nilisi, nanninda dooraviralu court avanige adeshisabeku anta nanu bayasuttene.",
         "dooraviralu court avanige adeshisabeku"),
        ("Avanu nanna bali athava mane bali baradante court rakshane beku.",
         "court rakshane beku"),
        ("Nannannu hodeyuvudannu mattu bedarisuvudannu nilisalu court adesha beku.",
         "nilisalu court adesha beku"),
    ]
    return pick(v)

def knr_money_stop(amt, dur):
    v = [
        (f"Nanna ganda {dur}inda nanage hana koduttilla.", "hana koduttilla"),
        (f"Nanna ganda {dur}inda nanage yavude hana kottilla.", "yavude hana kottilla"),
        (f"Nanage {dur}inda gandaninda yavude hana bandilla.", "yavude hana bandilla"),
        (f"Nanna ganda {dur} hinde hana koduvudannu nilisidanu, mane nadesalu nanage kashtavaguttide.",
         "hana koduvudannu nilisidanu"),
    ]
    return pick(v)

def knr_maint_ask(amt):
    v = [
        (f"Mane nadesalu mattu makkalige ootakke prati tingalu nanage {amt} beku.",
         f"prati tingalu nanage {amt} beku"),
        (f"Nanna gandaninda tingalige {amt} jeevanamsha beku.", f"tingalige {amt} jeevanamsha beku"),
        (f"Namma jeevana kharchige tingalige {amt} kodalu sahaya madi.",
         f"tingalige {amt} kodalu"),
        (f"Avaninda prati tingalu {amt} illade nanu nibhayisalu aguvudilla.",
         f"prati tingalu {amt} illade"),
    ]
    return pick(v)

def knr_divorce_ask():
    v = [
        ("Nanage nanna gandaninda divorce beku.", "divorce beku"),
        ("Nanu divorce kelalu nirdharisiddene.", "divorce kelalu nirdharisiddene"),
        ("Nanu ee maduveyannu divorce moolaka konegolisalu bayasuttene.",
         "divorce moolaka konegolisalu"),
        ("Nanage divorce needabeku anta courtge kelalu bayasuttene.",
         "divorce needabeku"),
    ]
    return pick(v)

def knr_divorce_no():
    v = [
        ("Divorce bagge nanu yochisuttiddene, adare innu kelilla.",
         "innu kelilla"),
        ("Divorce nanna manassinallide, adare nanu enannu sallisilla.",
         "enannu sallisilla"),
        ("Divorce kelabeka anta nanu yochisuttiddene, adare nirdharisilla.",
         "nirdharisilla"),
    ]
    return pick(v)

def knr_custody_ask(age_phrase):
    v = [
        (f"Nanna {age_phrase} palane nanage beku.", f"{age_phrase} palane nanage beku"),
        (f"Nanna {age_phrase} nanna joteyalle irabeku, adannu court helabeku anta nanu bayasuttene.",
         "nanna joteyalle irabeku"),
        (f"Nanna {age_phrase} nanna jote vasavagirabeku anta nanu bayasuttene.",
         "nanna jote vasavagirabeku"),
        (f"Nanu nanna {age_phrase} palaneyannu keluttiddene.",
         f"{age_phrase} palaneyannu keluttiddene"),
    ]
    return pick(v)

def knr_child_stay(age_phrase, sex):
    verb = "iddale" if sex == "female" else "iddane"
    v = [
        (f"Nanna {age_phrase} nanna joteyalle {verb}.", f"nanna joteyalle {verb}"),
        (f"Nanu pratidina nanna {age_phrase} nodikolluttene.",
         f"nanna {age_phrase} nodikolluttene"),
    ]
    return pick(v)

def knr_school_fees():
    v = [
        ("Nanna maguvina shala shulkavannu prati avadhiyalli nanu kattabeku.",
         "shala shulkavannu prati avadhiyalli"),
        ("Nanna maguvina shala shulka baki ide, nanage kattalu aguttilla.",
         "shala shulka baki ide"),
    ]
    return pick(v)

def knr_stridhan():
    v = [
        ("Nanna chinnabharana nanna atteya bali ide, avalu hindirugisuttilla.",
         "chinnabharana nanna atteya bali ide"),
        ("Maduveyalli nanna ganda nanna chinnada bale mattu sara tegedukondanu, innu hindirugisilla.",
         "chinnada bale mattu sara tegedukondanu"),
        ("Nanna stridhana chinna nanna atteya maneyallide, avaru hindirugisalu nirakarisuttiddare.",
         "stridhana chinna nanna atteya maneyallide"),
        ("Nanna maduveya chinnavella nanna atteya beeruvinalli beega hakide.",
         "maduveya chinnavella nanna atteya beeruvinalli"),
    ]
    return pick(v)

def knr_stridhan_demand():
    v = [
        ("Nanna chinnavannu hindirugisalu nanu halavu bari kelide, adare avaru nirakarisuttare.",
         "hindirugisalu nanu halavu bari kelide"),
        ("Kaleda tingalu nanu hogi nanna chinnavannu hindirugisalu kelide, avaru illa endaru.",
         "hindirugisalu kelide"),
    ]
    return pick(v)

def knr_stridhan_nodemand():
    return ("Nanna chinnavannu hindirugisalu nanu innu kelilla.",
            "hindirugisalu nanu innu kelilla")

def knr_injury(med):
    v = [
        (f"Hodetadinda nanage gayagalagi, aspatre kharchu {med} ayitu.",
         f"aspatre kharchu {med} ayitu"),
        (f"Avanu nanage gaya madida nantara chikitsege nanu {med} kharchu madide.",
         f"chikitsege nanu {med} kharchu madide"),
    ]
    return pick(v)

def knr_contrast_sister(key, sister_pol):
    name = pick(KNR_SISTER)
    pos = {
        "divorce_asked": (f"Nanna tangi {name} ge tanna gandaninda divorce beku.", "divorce beku"),
        "money_fact": (f"Nanna tangi {name} gu tanna gandaninda hana baruttilla.", "hana baruttilla"),
        "custody_claim": (f"Nanna tangi {name} tanna magana palaneyannu keluttiddale.", "palaneyannu keluttiddale"),
        "violence": (f"Nanna tangi {name} tanna ganda tannannu kaleda vara hodedanu ennuttale.", "kaleda vara hodedanu"),
        "maintenance_asked": (f"Nanna tangi {name} tanna gandaninda tingala hana keluttale.", "tingala hana keluttale"),
        "residence_claim": (f"Nanna tangi {name} tanna gandana manege hindirugalu keluttiddale.", "hindirugalu keluttiddale"),
    }
    neg = {
        "divorce_asked": (f"Nanna tangi {name} ge tanna gandaninda divorce beda.", "divorce beda"),
        "money_fact": (f"Nanna tangi {name} ge tanna gandanondige hana tondare illa.", "hana tondare illa"),
        "custody_claim": (f"Nanna tangi {name} tanna magana palaneyannu keluttilla.", "palaneyannu keluttilla"),
        "violence": (f"Nanna tangi {name} tanna ganda tannannu endigu hodedilla ennuttale.", "endigu hodedilla"),
        "maintenance_asked": (f"Nanna tangi {name} tanna gandaninda tingala hana keluttilla.", "tingala hana keluttilla"),
        "residence_claim": (f"Nanna tangi {name} tanna gandana manege hindirugalu keluttilla.", "hindirugalu keluttilla"),
    }
    text, anchor = (pos if sister_pol == "positive" else neg)[key]
    return text, anchor, sister_pol


# Language dispatch table: lang -> fragment functions
LANG = {
    "en": {"open": EN_OPEN, "close": EN_CLOSE, "noviol": EN_NOVIOL,
           "nodivorce": EN_NODIVORCE, "nomaint": EN_NOMAINT,
           "nocustody": EN_NOCUSTODY, "lockout": en_lockout,
           "thrown": en_thrown, "threat": en_threat, "violence": en_violence,
           "protection": en_protection, "money_stop": en_money_stop,
           "maint_ask": en_maint_ask, "divorce_ask": en_divorce_ask,
           "divorce_no": en_divorce_no, "custody_ask": en_custody_ask,
           "child_stay": en_child_stay, "school_fees": en_school_fees,
           "stridhan": en_stridhan, "stridhan_demand": en_stridhan_demand,
           "stridhan_nodemand": en_stridhan_nodemand, "injury": en_injury,
           "contrast": en_contrast_sister,
           "dur_m": EN_DUR_M, "dur_y": EN_DUR_Y},
    "kn": {"open": KN_OPEN, "close": KN_CLOSE, "noviol": KN_NOVIOL,
           "nodivorce": KN_NODIVORCE, "nomaint": None, "nocustody": None,
           "lockout": kn_lockout, "thrown": kn_thrown, "threat": kn_threat,
           "violence": kn_violence, "protection": kn_protection,
           "money_stop": kn_money_stop, "maint_ask": kn_maint_ask,
           "divorce_ask": kn_divorce_ask, "divorce_no": kn_divorce_no,
           "custody_ask": kn_custody_ask, "child_stay": kn_child_stay,
           "school_fees": kn_school_fees, "stridhan": kn_stridhan,
           "stridhan_demand": kn_stridhan_demand,
           "stridhan_nodemand": kn_stridhan_nodemand, "injury": kn_injury,
           "contrast": kn_contrast_sister,
           "dur_m": KN_DUR_M, "dur_y": KN_DUR_Y},
    "kn_roman": {"open": KNR_OPEN, "close": KNR_CLOSE, "noviol": KNR_NOVIOL,
                 "nodivorce": KNR_NODIVORCE, "nomaint": None,
                 "nocustody": None, "lockout": knr_lockout,
                 "thrown": knr_thrown, "threat": knr_threat,
                 "violence": knr_violence, "protection": knr_protection,
                 "money_stop": knr_money_stop, "maint_ask": knr_maint_ask,
                 "divorce_ask": knr_divorce_ask, "divorce_no": knr_divorce_no,
                 "custody_ask": knr_custody_ask, "child_stay": knr_child_stay,
                 "school_fees": knr_school_fees, "stridhan": knr_stridhan,
                 "stridhan_demand": knr_stridhan_demand,
                 "stridhan_nodemand": knr_stridhan_nodemand,
                 "injury": knr_injury, "contrast": knr_contrast_sister,
                 "dur_m": KNR_DUR_M, "dur_y": KNR_DUR_Y},
}

# ---------------------------------------------------------------- helpers
def new_rec(rid, cluster, shape, lang, expected, summary, relief, rejected=None):
    return Rec(rid, cluster, shape, lang, expected, summary, relief, rejected)

def add_sister(rec, lang):
    if lang == "en":
        rec.add_person("P5", "other", "sister of claimant", "female", "adult",
                       "claimant's sister")
    elif lang == "kn":
        rec.add_person("P5", "other", "sister of claimant", "female", "adult",
                       "claimant's sister")
    else:
        rec.add_person("P5", "other", "sister of claimant", "female", "adult",
                       "claimant's sister")

def maybe_contrast(rec, lang, key, claimant_pol, prob=0.25):
    """Add an opposite-polarity fact about the sister (P5) on the same key
    (structural conflicting record: same key, 2 persons, supported+denied).
    claimant_pol is the claimant's bound polarity for that key; the sister
    gets the opposite."""
    if RNG.random() >= prob:
        return
    add_sister(rec, lang)
    sister_pol = "negative" if claimant_pol == "positive" else "positive"
    text, anchor, pol = LANG[lang]["contrast"](key, sister_pol)
    rec.seg(text, [(key, pol, "P5", None, anchor)])

def pick_age(under5):
    pool = [a for a in AGES if a[5] == under5]
    return pick(pool)

def child_setup(rec, lang, age, sex):
    age_phrase, noun, band, u5 = child_words(lang, age, sex)
    rec.add_child(age, sex)
    if u5:
        rec.enums["child_age_band"] = "under_five"
    else:
        rec.enums["child_age_band"] = "five_or_over"
    return age_phrase, band, u5

def bind_child_facts(rec, lang, age_phrase, band, u5, stay_anchor_text,
                     stay_anchor, sex):
    """Bind child_fact / minor_child / minor_child_under_five on one stay segment."""
    facts = [("child_fact", "positive", "P3", None, stay_anchor),
             ("minor_child", "positive", "P3", None, stay_anchor),
             ("minor_child_under_five",
              "positive" if u5 else "negative", "P3", None, stay_anchor)]
    rec.seg(stay_anchor_text, facts)

def open_close(rec, lang):
    rec.seg(pick(LANG[lang]["open"]))
    return rec

def close(rec, lang):
    rec.seg(pick(LANG[lang]["close"]))

def split_counts(total, parts):
    """Split total across parts (list of weights) with exact sum."""
    raw = [total * w / sum(parts) for w in parts]
    out = [int(x) for x in raw]
    rem = total - sum(out)
    i = 0
    while rem > 0:
        out[i % len(out)] += 1
        rem -= 1
        i += 1
    return out

def lang_split(total, en, kn, knr):
    return {"en": en, "kn": kn, "kn_roman": knr}

# ================================================================ C1 multi-issue
def build_c1(rid, lang, combo, short, idx, incidental_kind):
    L = LANG[lang]
    amt = pick(EN_AMOUNTS)
    dur_m, dur_y = pick(L["dur_m"]), pick(L["dur_y"])
    age = pick_age(RNG.random() < 0.5)
    sex = pick(["female", "male"])
    age_phrase, noun, band, u5 = child_words(lang, age, sex)
    viol = RNG.random() < 0.4
    issues = list(combo)  # e.g. "DMC" -> ["D", "M", "C"]
    if short:
        # Brutal-shaped short record: exactly 2 issues, compact segments only,
        # no opener/closer, no incidental handling (word budget).
        issues = RNG.sample(issues, 2)
        incidental_kind = None
        viol = False
    expected = set()
    if "D" in issues:
        expected.add("hma-13")
    if "M" in issues:
        expected.add("bnss-144")
    if "C" in issues:
        expected.add("gwa-1890")
        expected.add("welfare-principle")
        if u5:
            expected.add("hmga-1956-s6")
    if "R" in issues:
        expected.update(["pwdva-17", "pwdva-19"])
        if viol:
            expected.add("pwdva-18")
    if "S" in issues:
        expected.add("bns-316")
    summary = {"DMC": "Divorce, monthly maintenance and custody of the child.",
               "RMC": "Return to the house, monthly maintenance and custody.",
               "SMD": "Return of stridhan gold, maintenance and divorce.",
               "MRD": "Maintenance, return to the house and divorce.",
               "CRS": "Custody, return to the house and stridhan gold."}[combo]
    relief = {"DMC": "divorce, maintenance and custody",
              "RMC": "residence, maintenance and custody",
              "SMD": "stridhan return, maintenance and divorce",
              "MRD": "maintenance, residence and divorce",
              "CRS": "custody, residence and stridhan return"}[combo]
    rec = new_rec(rid, "multi_issue", combo.lower(), lang, expected, summary,
                  relief, rejected=None if viol else "pwdva-20")
    if not short:
        open_close(rec, lang)
        # extra detail sentence so long narratives reach the 40-word floor
        if lang == "en":
            t = f"We have been married for {dur_y} and live in {pick(EN_PLACES)}."
            a = f"married for {dur_y}"
        elif lang == "kn":
            t = f"ನಮಗೆ ಮದುವೆಯಾಗಿ {dur_y} ಆಯಿತು, ನಾವು {pick(KN_PLACES)}ನಲ್ಲಿ ವಾಸವಾಗಿದ್ದೇವೆ."
            a = f"ಮದುವೆಯಾಗಿ {dur_y}"
        else:
            t = f"Namuge maduveyagi {dur_y} ayitu, navu {pick(KNR_PLACES)}nalli vasavagiddeve."
            a = f"maduveyagi {dur_y}"
        rec.seg(t, [])
    # --- divorce segment
    if "D" in issues:
        t, a = L["divorce_ask"]()
        rec.seg(t, [("divorce_asked", "positive", "P1", None, a),
                    ("mutual_consent", "negative", "P1", None, a)])
    # --- money / maintenance segment
    if "M" in issues:
        t, a = L["money_stop"](amt, dur_m)
        rec.seg(t, [("money_fact", "positive", "P2", None, a),
                    ("maintenance_asked", "positive", "P1", None, a)])
        t, a = L["maint_ask"](amt)
        if not short:
            rec.seg(t, [("maintenance_asked", "positive", "P1", None, a)])
        if "C" in issues and RNG.random() < 0.5 and not short:
            t, a = L["school_fees"]()
            rec.seg(t, [("school_fees_fact", "positive", "P3", None, a),
                        ("child_maintenance_only", "positive", "P3", None, a)])
    # --- residence segment
    if "R" in issues:
        if short and lang == "en":
            t, a = en_lockout_compact()
            rec.seg(t, [("coercive_eviction_or_lockout", "positive", "P2", None, a),
                        ("residence_claim", "positive", "P1", None, a),
                        ("lockout_is_threat_only", "negative", "P2", None, a)])
        elif short or RNG.random() < 0.5:
            t, a, own = L["lockout"](dur_m, pick(["husband", "joint", "wife"]))
            rec.seg(t, [("coercive_eviction_or_lockout", "positive", "P2", None, a),
                        ("residence_claim", "positive", "P1", None, a),
                        ("lockout_is_threat_only", "negative", "P2", None, a)])
            if not short:
                rec.seg(own, [])
        else:
            t, a = L["thrown"](dur_m)
            rec.seg(t, [("coercive_eviction_or_lockout", "positive", "P2", None, a),
                        ("residence_claim", "positive", "P1", None, a)])
        if viol:
            t, a = L["violence"]()
            rec.seg(t, [("violence", "positive", "P2", None, a),
                        ("harm_physical", "positive", "P2", None, a)])
        elif not short:
            t, a = pick(NOVIOL_P[lang])
            rec.seg(t, [("violence", "negative", "P2", None, a)])
    # --- custody segment
    if "C" in issues:
        child_setup(rec, lang, age, sex)
        if short:
            t, a = L["custody_ask"](age_phrase)
            rec.seg(t, [("custody_claim", "positive", "P1", None, a),
                        ("child_fact", "positive", "P3", None, a),
                        ("minor_child", "positive", "P3", None, a),
                        ("minor_child_under_five",
                         "positive" if u5 else "negative", "P3", None, a)])
        else:
            t, a = L["child_stay"](age_phrase, sex)
            bind_child_facts(rec, lang, age_phrase, band, u5, t, a, sex)
            t, a = L["custody_ask"](age_phrase)
            rec.seg(t, [("custody_claim", "positive", "P1", None, a)])
    # --- stridhan segment
    if "S" in issues:
        if short:
            if lang == "en":
                t = "My mother-in-law keeps my gold though I asked many times."
                rec.seg(t, [("stridhan_claim", "positive", "P2", None, "keeps my gold"),
                            ("demand_made", "positive", "P1", None, "I asked many times")])
            elif lang == "kn":
                t = "ನನ್ನ ಅತ್ತೆ ನನ್ನ ಚಿನ್ನವನ್ನು ಇಟ್ಟುಕೊಂಡು, ನಾನು ಹಲವು ಬಾರಿ ಕೇಳಿದರೂ ಹಿಂದಿರುಗಿಸುತ್ತಿಲ್ಲ."
                rec.seg(t, [("stridhan_claim", "positive", "P2", None, "ಚಿನ್ನವನ್ನು ಇಟ್ಟುಕೊಂಡು"),
                            ("demand_made", "positive", "P1", None, "ಹಲವು ಬಾರಿ ಕೇಳಿದರೂ")])
            else:
                t = "Nanna atte nanna chinnavannu ittukondu, nanu halavu bari kelidaru hindirugisuttilla."
                rec.seg(t, [("stridhan_claim", "positive", "P2", None, "chinnavannu ittukondu"),
                            ("demand_made", "positive", "P1", None, "halavu bari kelidaru")])
            rec.flags.append("Q-STR")
        else:
            t, a = L["stridhan"]()
            rec.seg(t, [("stridhan_claim", "positive", "P2", None, a)])
            t, a = L["stridhan_demand"]()
            rec.seg(t, [("demand_made", "positive", "P1", None, a)])
            rec.flags.append("Q-STR")
    # --- incidental / denied handling
    if incidental_kind == "proceeding":
        rec.add_proceeding("PR1", "divorce", "pending", "family_court",
                           ("P1", "P2"),
                           "Divorce case pending; other relief is asked inside it.")
        if lang == "en":
            t = "My divorce case is already pending in the Family Court."
            a = "divorce case is already pending"
        elif lang == "kn":
            t = "ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ ಫ್ಯಾಮಿಲಿ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ."
            a = "ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ"
        else:
            t = "Nanna divorce case egagale Family Court nalli nadeyuttide."
            a = "divorce case egagale"
        rec.seg(t, [("proceeding_pending_hma", "positive", "P1", "PR1", a)])
    elif incidental_kind == "thirdparty":
        add_sister(rec, lang)
        if lang == "en":
            t = "My sister also wants custody of her son, but I am not asking for custody."
            a = "not asking for custody"
        elif lang == "kn":
            t = "ನನ್ನ ತಂಗಿಗೂ ತನ್ನ ಮಗನ ಪಾಲನೆ ಬೇಕು, ಆದರೆ ನಾನು ಪಾಲನೆ ಕೇಳುತ್ತಿಲ್ಲ."
            a = "ಪಾಲನೆ ಕೇಳುತ್ತಿಲ್ಲ"
        else:
            t = "Nanna tangigu tanna magana palane beku, adare nanu palane keluttilla."
            a = "palane keluttilla"
        # claimant denies custody; the sister's wish stays prose-only
        rec.seg(t, [("custody_claim", "negative", "P1", None, a)])
        # custody was in the combo: remove it from expected (not requested)
        if "gwa-1890" in rec.expected:
            rec.expected = sorted(set(rec.expected) -
                                  {"gwa-1890", "welfare-principle", "hmga-1956-s6"})
            rec.flags.append("incidental-custody-denied")
    # --- natural denied facts for the issues NOT in the combo
    if "D" not in issues and incidental_kind != "proceeding" and not short:
        t, a = pick(NODIV_P[lang])
        rec.seg(t, [("divorce_asked", "negative", "P1", None, a)])
    if not short and RNG.random() < 0.35:
        cands = []
        if "D" in issues:
            cands.append("divorce_asked")
        if "M" in issues:
            cands.append("money_fact")
        if "C" in issues:
            cands.append("custody_claim")
        if viol:
            cands.append("violence")
        if cands:
            maybe_contrast(rec, lang, pick(cands), "positive", prob=1.0)
    if not short:
        close(rec, lang)
    if not short:
        # Kaanoon-shaped narratives must stay within 40-120 words.
        def _removable(seg_text):
            if lang == "en":
                keys = ["My sister ", "school fees", "married for"]
            elif lang == "kn":
                keys = ["ನನ್ನ ತಂಗಿ", "ಶಾಲಾ ಶುಲ್ಕ", "ಮದುವೆಯಾಗಿ"]
            else:
                keys = ["Nanna tangi", "shala shulka", "maduveyagi"]
            return any(k in seg_text for k in keys)
        while rec.word_count() > 120:
            idxs = [i for i, (t, _) in enumerate(rec.segs) if _removable(t)]
            if not idxs:
                break
            rec.segs.pop(idxs[0])
    return rec
def build_c2(rid, lang, relief, idx):
    L = LANG[lang]
    amt = pick(EN_AMOUNTS)
    dur_m = pick(L["dur_m"])
    age = pick_age(RNG.random() < 0.5)
    sex = pick(["female", "male"])
    age_phrase, noun, band, u5 = child_words(lang, age, sex)
    if relief == "residence":
        viol = RNG.random() < 0.25
        expected = ["pwdva-17", "pwdva-18", "pwdva-19"] if viol else ["pwdva-17", "pwdva-19"]
        rec = new_rec(rid, "silence", "residence", lang, expected,
                      "Return to the shared house.", "return to shared house",
                      rejected=None if viol else "pwdva-18")
        if lang == "en" and viol:
            t, a = en_lockout_compact()
            rec.seg(t, [("coercive_eviction_or_lockout", "positive", "P2", None, a),
                        ("residence_claim", "positive", "P1", None, a),
                        ("lockout_is_threat_only", "negative", "P2", None, a)])
        else:
            t, a, own = L["lockout"](dur_m, pick(["husband", "joint"]))
            rec.seg(t, [("coercive_eviction_or_lockout", "positive", "P2", None, a),
                        ("residence_claim", "positive", "P1", None, a),
                        ("lockout_is_threat_only", "negative", "P2", None, a)])
        if viol:
            t, a = L["violence"]()
            rec.seg(t, [("violence", "positive", "P2", None, a)])
        rec.flags.append("Q-LOCKOUT-18")
        return rec
    if relief == "maintenance":
        expected = ["bnss-144", "pwdva-20"] if RNG.random() < 0.3 else ["bnss-144"]
        rec = new_rec(rid, "silence", "maintenance", lang, expected,
                      "Monthly money to live on.", "monthly maintenance",
                      rejected="pwdva-20" if expected == ["bnss-144"] else None)
        t, a = L["money_stop"](amt, dur_m)
        rec.seg(t, [("money_fact", "positive", "P2", None, a),
                    ("maintenance_asked", "positive", "P1", None, a)])
        if expected == ["bnss-144", "pwdva-20"]:
            t, a = L["violence"]()
            rec.seg(t, [("violence", "positive", "P2", None, a),
                        ("dv_injury_comp_asked", "positive", "P1", None, a)])
        else:
            t, a = pick(NOVIOL_P[lang])
            rec.seg(t, [("violence", "negative", "P2", None, a)])
        return rec
    if relief == "custody":
        expected = ["gwa-1890", "welfare-principle"]
        if u5:
            expected.append("hmga-1956-s6")
        rec = new_rec(rid, "silence", "custody", lang, expected,
                      f"Custody of the {noun}.", f"custody of the {noun}",
                      rejected="bnss-144")
        child_setup(rec, lang, age, sex)
        t, a = L["custody_ask"](age_phrase)
        rec.seg(t, [("custody_claim", "positive", "P1", None, a),
                    ("child_fact", "positive", "P3", None, a),
                    ("minor_child", "positive", "P3", None, a),
                    ("minor_child_under_five",
                     "positive" if u5 else "negative", "P3", None, a)])
        return rec
    if relief == "divorce":
        rec = new_rec(rid, "silence", "divorce", lang, ["hma-13"],
                      "Divorce from the husband.", "divorce",
                      rejected="bnss-144")
        t, a = L["divorce_ask"]()
        rec.seg(t, [("divorce_asked", "positive", "P1", None, a),
                    ("mutual_consent", "negative", "P1", None, a)])
        rec.flags.append("PC-5-divorce-only")
        return rec
    # stridhan
    rec = new_rec(rid, "silence", "stridhan", lang, ["bns-316"],
                  "Return of gold jewellery.", "return of stridhan gold",
                  rejected="bnss-144")
    t, a = L["stridhan"]()
    rec.seg(t, [("stridhan_claim", "positive", "P2", None, a)])
    if lang == "en":
        t, a = en_stridhan_demand_compact()
    else:
        t, a = L["stridhan_demand"]()
    rec.seg(t, [("demand_made", "positive", "P1", None, a)])
    rec.flags.append("Q-STR")
    return rec

# ================================================================ C3 residence
def build_c3(rid, lang, shape, idx, pair_role=None, pair_id=None, viol=None):
    """shape: lockout | thrown | protection | stay.
    pair_role: None | 'viol' (violence present) | 'novio' (violence absent)."""
    L = LANG[lang]
    amt = pick(EN_AMOUNTS)
    dur_m = pick(L["dur_m"])
    if viol is None:
        viol = RNG.random() < 0.5
    rec = None
    if shape == "lockout":
        # 30% of lockout records are threat-only: no completed lockout at all.
        threat_only = RNG.random() < 0.3
        expected = ["pwdva-17", "pwdva-18", "pwdva-19"] if viol else ["pwdva-17", "pwdva-19"]
        rec = new_rec(rid, "residence_triple", "lockout", lang, expected,
                      "Return to the shared house.", "return to shared house",
                      rejected=None if viol else "pwdva-18")
        if threat_only:
            t, a = L["threat"]()
            rec.seg(t, [("lockout_is_threat_only", "positive", "P2", None, a),
                        ("residence_claim", "positive", "P1", None, a)])
            rec.flags.append("Q-THREAT-LOCKOUT")
        else:
            t, a, own = L["lockout"](dur_m, pick(["husband", "joint", "wife"]))
            rec.seg(t, [("coercive_eviction_or_lockout", "positive", "P2", None, a),
                        ("residence_claim", "positive", "P1", None, a),
                        ("lockout_is_threat_only", "negative", "P2", None, a)])
            rec.seg(own, [])
    elif shape == "thrown":
        expected = ["pwdva-17", "pwdva-18", "pwdva-19"] if viol else ["pwdva-17", "pwdva-19"]
        rec = new_rec(rid, "residence_triple", "thrown", lang, expected,
                      "Return to the shared house.", "return to shared house",
                      rejected=None if viol else "pwdva-18")
        t, a = L["thrown"](dur_m)
        rec.seg(t, [("coercive_eviction_or_lockout", "positive", "P2", None, a),
                    ("residence_claim", "positive", "P1", None, a)])
    elif shape == "protection":
        expected = ["pwdva-17", "pwdva-18", "pwdva-19"] if viol else ["pwdva-18"]
        rec = new_rec(rid, "residence_triple", "protection", lang, expected,
                      "Protection order and residence.", "protection order",
                      rejected=None if viol else "pwdva-19")
        t, a = L["protection"]()
        rec.seg(t, [("protection_asked", "positive", "P1", None, a),
                    ("residence_claim", "positive", "P1", None, a)])
        if not viol:
            rec.flags.append("Q-PROTECTION-ASK-KEY")
    elif shape == "stay":
        want_maint = RNG.random() < 0.5
        expected = ["pwdva-17", "pwdva-19"]
        if viol:
            expected = ["pwdva-17", "pwdva-18", "pwdva-19"]
        if want_maint:
            expected = ["bnss-144"] + expected
        rec = new_rec(rid, "residence_triple", "stay", lang, expected,
                      "Stay in the house without divorce" +
                      (" and monthly maintenance." if want_maint else "."),
                      "stay in the house" +
                      (" and monthly maintenance" if want_maint else ""),
                      rejected="hma-13")
        t, a = pick(NODIV_P[lang])
        rec.seg(t, [("divorce_asked", "negative", "P1", None, a)])
        if lang == "en":
            t = "I want to stay in my house and live there peacefully."
            a = "stay in my house"
        elif lang == "kn":
            t = "ನಾನು ನನ್ನ ಮನೆಯಲ್ಲಿ ವಾಸವಾಗಿದ್ದು, ಅಲ್ಲೇ ಶಾಂತಿಯಿಂದ ಇರಲು ಬಯಸುತ್ತೇನೆ."
            a = "ನನ್ನ ಮನೆಯಲ್ಲಿ ವಾಸವಾಗಿದ್ದು"
        else:
            t = "Nanu nanna maneyalli vasavagiddu, alle shantiyinda iralu bayasuttene."
            a = "nanna maneyalli vasavagiddu"
        rec.seg(t, [("residence_claim", "positive", "P1", None, a)])
        if want_maint:
            t, a = L["money_stop"](amt, dur_m)
            rec.seg(t, [("money_fact", "positive", "P2", None, a),
                        ("maintenance_asked", "positive", "P1", None, a)])
            t, a = L["maint_ask"](amt)
            rec.seg(t, [("maintenance_asked", "positive", "P1", None, a)])
    if shape != "stay":
        if viol:
            t, a = L["violence"]()
            rec.seg(t, [("violence", "positive", "P2", None, a),
                        ("harm_physical", "positive", "P2", None, a)])
            if shape == "protection":
                t, a = L["protection"]()
                rec.seg(t, [("protection_asked", "positive", "P1", None, a)])
        else:
            t, a = pick(NOVIOL_P[lang])
            rec.seg(t, [("violence", "negative", "P2", None, a)])
            if shape == "protection":
                t, a = L["protection"]()
                rec.seg(t, [("protection_asked", "positive", "P1", None, a)])
        if shape in ("lockout", "thrown"):
            t, a = pick(NODIV_P[lang])
            rec.seg(t, [("divorce_asked", "negative", "P1", None, a)])
    if shape == "stay":
        if viol:
            t, a = L["violence"]()
            rec.seg(t, [("violence", "positive", "P2", None, a)])
        else:
            t, a = pick(NOVIOL_P[lang])
            rec.seg(t, [("violence", "negative", "P2", None, a)])
    if shape in ("lockout", "thrown"):
        rec.flags.append("Q-LOCKOUT-18")
    if pair_id:
        rec.pair_group = pair_id
        rec.flags.append("minimal-pair-violence")
    if RNG.random() < 0.3:
        if shape == "stay" and "bnss-144" in rec.expected:
            maybe_contrast(rec, lang, "money_fact", "positive", prob=1.0)
        elif viol:
            maybe_contrast(rec, lang, "violence", "positive", prob=1.0)
        else:
            maybe_contrast(rec, lang, "divorce_asked", "negative", prob=1.0)
    return rec

# ================================================================ C4 maintenance pairs
def build_c4_pair(rid_a, rid_b, lang, kind, idx):
    """Return (recA, recB). kind: a (asked vs mentioned) | b (DV vs no DV)
    | c-hma (interim in pending HMA vs fresh) | c-dv (interim in pending DV
    vs fresh)."""
    L = LANG[lang]
    amt = pick(EN_AMOUNTS)
    dur_m = pick(L["dur_m"])
    med = pick(EN_MED)
    pair_id = f"t1:maintenance_pair:{kind}-{idx:04d}"
    if kind == "a":
        rec_a = new_rec(rid_a, "maintenance_pair", "asked-vs-mentioned", lang,
                        ["bnss-144"], "Monthly money to live on.",
                        "monthly maintenance", rejected="pwdva-20")
        t, a = L["money_stop"](amt, dur_m)
        rec_a.seg(t, [("money_fact", "positive", "P2", None, a),
                      ("maintenance_asked", "positive", "P1", None, a)])
        t, a = L["maint_ask"](amt)
        rec_a.seg(t, [("maintenance_asked", "positive", "P1", None, a)])
        t, a = pick(NOVIOL_P[lang])
        rec_a.seg(t, [("violence", "negative", "P2", None, a),
                      ("dv_injury_comp_asked", "negative", "P1", None, a)])
        rec_b = new_rec(rid_b, "maintenance_pair", "asked-vs-mentioned", lang,
                        [], "How maintenance works, in general.",
                        "information about maintenance", rejected="bnss-144")
        if lang == "en":
            t = (f"My husband earns well and gives me {amt} every month. "
                 "I was wondering how monthly maintenance works in general.")
            a = "how monthly maintenance works"
        elif lang == "kn":
            t = (f"ನನ್ನ ಗಂಡ ಚೆನ್ನಾಗಿ ಸಂಪಾದಿಸುತ್ತಾನೆ, ಪ್ರತಿ ತಿಂಗಳು ನನಗೆ {amt} ಕೊಡುತ್ತಾನೆ. "
                 "ತಿಂಗಳ ಜೀವನಾಂಶ ಸಾಮಾನ್ಯವಾಗಿ ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ ಎಂದು ನಾನು ತಿಳಿಯಲು ಬಯಸುತ್ತೇನೆ.")
            a = "ತಿಂಗಳ ಜೀವನಾಂಶ ಸಾಮಾನ್ಯವಾಗಿ ಹೇಗೆ"
        else:
            t = (f"Nanna ganda chennagi sampadisuttane, prati tingalu nanage {amt} koduttane. "
                 "Tingala jeevanamsha samanyavagi hege kelasa maduttade anta nanu tiliyalu bayasuttene.")
            a = "jeevanamsha samanyavagi hege"
        rec_b.seg(t, [("money_fact", "positive", "P2", None, a),
                      ("maintenance_asked", "negative", "P1", None, a)])
        t, a = pick(NOVIOL_P[lang])
        rec_b.seg(t, [("violence", "negative", "P2", None, a)])
        rec_a.pair_group = pair_id
        rec_b.pair_group = pair_id
        return rec_a, rec_b
    if kind == "b":
        rec_a = new_rec(rid_a, "maintenance_pair", "dv-vs-no-dv", lang,
                        ["bnss-144", "pwdva-20"],
                        "Monthly money and compensation for injuries.",
                        "monthly maintenance and injury compensation",
                        rejected=None)
        t, a = L["money_stop"](amt, dur_m)
        rec_a.seg(t, [("money_fact", "positive", "P2", None, a),
                      ("maintenance_asked", "positive", "P1", None, a)])
        t, a = L["violence"]()
        rec_a.seg(t, [("violence", "positive", "P2", None, a),
                      ("harm_physical", "positive", "P2", None, a)])
        t, a = L["injury"](med)
        rec_a.seg(t, [("injury_medical_cost", "positive", "P1", None, a),
                      ("dv_injury_comp_asked", "positive", "P1", None, a)])
        rec_b = new_rec(rid_b, "maintenance_pair", "dv-vs-no-dv", lang,
                        ["bnss-144"], "Monthly money to live on.",
                        "monthly maintenance", rejected="pwdva-20")
        t, a = L["money_stop"](amt, dur_m)
        rec_b.seg(t, [("money_fact", "positive", "P2", None, a),
                      ("maintenance_asked", "positive", "P1", None, a)])
        t, a = pick(NOVIOL_P[lang])
        rec_b.seg(t, [("violence", "negative", "P2", None, a),
                      ("injury_medical_cost", "negative", "P1", None, a),
                      ("dv_injury_comp_asked", "negative", "P1", None, a)])
        rec_a.pair_group = pair_id
        rec_b.pair_group = pair_id
        return rec_a, rec_b
    if kind == "c-hma":
        rec_a = new_rec(rid_a, "maintenance_pair", "interim-hma-vs-fresh", lang,
                        ["hma-24"], "Interim money while the divorce case goes on.",
                        "interim maintenance in pending HMA case",
                        rejected="bnss-144")
        rec_a.add_proceeding("PR1", "divorce", "pending", "family_court",
                             ("P1", "P2"), "Divorce case pending.")
        if lang == "en":
            t = "My divorce case is already pending in the Family Court."
            a = "divorce case is already pending"
        elif lang == "kn":
            t = "ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ ಫ್ಯಾಮಿಲಿ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ."
            a = "ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ"
        else:
            t = "Nanna divorce case egagale Family Court nalli nadeyuttide."
            a = "divorce case egagale"
        rec_a.seg(t, [("proceeding_pending_hma", "positive", "P1", "PR1", a)])
        t, a = L["money_stop"](amt, dur_m)
        rec_a.seg(t, [("money_fact", "positive", "P2", None, a),
                      ("interim_asked", "positive", "P1", None, a),
                      ("maintenance_asked", "positive", "P1", None, a)])
        rec_b = new_rec(rid_b, "maintenance_pair", "interim-hma-vs-fresh", lang,
                        ["bnss-144"], "Monthly money to live on.",
                        "monthly maintenance", rejected="hma-24")
        t, a = L["money_stop"](amt, dur_m)
        rec_b.seg(t, [("money_fact", "positive", "P2", None, a),
                      ("maintenance_asked", "positive", "P1", None, a),
                      ("interim_asked", "negative", "P1", None, a),
                      ("proceeding_pending_hma", "negative", "P1", None, a)])
        t, a = pick(NOVIOL_P[lang])
        rec_b.seg(t, [("violence", "negative", "P2", None, a)])
        rec_a.pair_group = pair_id
        rec_b.pair_group = pair_id
        rec_a.flags.append("Q-PENDING-HMA-13")
        return rec_a, rec_b
    # kind == "c-dv"
    rec_a = new_rec(rid_a, "maintenance_pair", "interim-dv-vs-fresh", lang,
                    ["bnss-144", "pwdva-20"],
                    "Interim money and compensation while the DV case goes on.",
                    "interim maintenance and compensation in pending DV case",
                    rejected=None)
    rec_a.add_proceeding("PR1", "domestic_violence", "pending", "magistrate_court",
                         ("P1", "P2"), "DV case pending.")
    if lang == "en":
        t = "My domestic violence case is already going on before the Magistrate."
        a = "domestic violence case is already going on"
    elif lang == "kn":
        t = "ನನ್ನ ಕೌಟುಂಬಿಕ ಹಿಂಸೆ ಕೇಸು ಈಗಾಗಲೇ ಮ್ಯಾಜಿಸ್ಟ್ರೇಟ್ ಮುಂದೆ ನಡೆಯುತ್ತಿದೆ."
        a = "ಕೌಟುಂಬಿಕ ಹಿಂಸೆ ಕೇಸು ಈಗಾಗಲೇ"
    else:
        t = "Nanna koutumbika himse case egagale Magistrate munde nadeyuttide."
        a = "koutumbika himse case egagale"
    rec_a.seg(t, [("pending_dv_proceeding", "positive", "P1", "PR1", a),
                  ("interim_asked", "positive", "P1", None, a)])
    t, a = L["money_stop"](amt, dur_m)
    rec_a.seg(t, [("money_fact", "positive", "P2", None, a),
                  ("maintenance_asked", "positive", "P1", None, a)])
    t, a = L["violence"]()
    rec_a.seg(t, [("violence", "positive", "P2", None, a)])
    t, a = L["injury"](med)
    rec_a.seg(t, [("injury_medical_cost", "positive", "P1", None, a),
                  ("dv_injury_comp_asked", "positive", "P1", None, a)])
    rec_b = new_rec(rid_b, "maintenance_pair", "interim-dv-vs-fresh", lang,
                    ["bnss-144"], "Monthly money to live on.",
                    "monthly maintenance", rejected="pwdva-20")
    t, a = L["money_stop"](amt, dur_m)
    rec_b.seg(t, [("money_fact", "positive", "P2", None, a),
                  ("maintenance_asked", "positive", "P1", None, a),
                  ("pending_dv_proceeding", "negative", "P1", None, a),
                  ("interim_asked", "negative", "P1", None, a)])
    t, a = L["violence"]()
    rec_b.seg(t, [("violence", "positive", "P2", None, a),
                  ("dv_injury_comp_asked", "negative", "P1", None, a),
                  ("injury_medical_cost", "negative", "P1", None, a)])
    rec_a.pair_group = pair_id
    rec_b.pair_group = pair_id
    return rec_a, rec_b

# ================================================================ C5 custody
def build_c5(rid, lang, shape, idx):
    L = LANG[lang]
    amt = pick(EN_AMOUNTS)
    dur_m = pick(L["dur_m"])
    if shape == "age":
        under5 = RNG.random() < 0.5
        age = pick_age(under5)
        sex = pick(["female", "male"])
        age_phrase, noun, band, u5 = child_words(lang, age, sex)
        expected = ["gwa-1890", "welfare-principle"]
        if u5:
            expected.append("hmga-1956-s6")
        rec = new_rec(rid, "custody_triple", "age-stated", lang, expected,
                      f"Custody of the {noun}.", f"custody of the {noun}",
                      rejected="bnss-144")
        child_setup(rec, lang, age, sex)
        t, a = L["child_stay"](age_phrase, sex)
        bind_child_facts(rec, lang, age_phrase, band, u5, t, a, sex)
        t, a = L["custody_ask"](age_phrase)
        rec.seg(t, [("custody_claim", "positive", "P1", None, a)])
        if RNG.random() < 0.4:
            t, a = L["school_fees"]()
            rec.seg(t, [("school_fees_fact", "positive", "P3", None, a),
                        ("child_maintenance_only", "positive", "P3", None, a)])
            rec.expected = sorted(set(rec.expected) | {"bnss-144"})
        if RNG.random() < 0.3:
            maybe_contrast(rec, lang, "custody_claim", "positive", prob=1.0)
        return rec
    if shape == "anti":
        age = pick_age(RNG.random() < 0.5)
        sex = pick(["female", "male"])
        age_phrase, noun, band, u5 = child_words(lang, age, sex)
        want_dv = RNG.random() < 0.3
        expected = ["bnss-144", "pwdva-20"] if want_dv else ["bnss-144"]
        rec = new_rec(rid, "custody_triple", "mentioned-not-requested", lang,
                      expected, "Monthly money for the child.",
                      "monthly maintenance for the child",
                      rejected="gwa-1890")
        child_setup(rec, lang, age, sex)
        t, a = L["child_stay"](age_phrase, sex)
        bind_child_facts(rec, lang, age_phrase, band, u5, t, a, sex)
        t, a = L["money_stop"](amt, dur_m)
        rec.seg(t, [("money_fact", "positive", "P2", None, a),
                    ("maintenance_asked", "positive", "P1", None, a),
                    ("child_maintenance_only", "positive", "P3", None, a)])
        t, a = L["school_fees"]()
        rec.seg(t, [("school_fees_fact", "positive", "P3", None, a)])
        if lang == "en":
            t = "I am asking only for money for my child, not for custody."
            a = "not for custody"
        elif lang == "kn":
            t = "ನಾನು ನನ್ನ ಮಗುವಿಗೆ ಹಣ ಮಾತ್ರ ಕೇಳುತ್ತಿದ್ದೇನೆ, ಪಾಲನೆ ಅಲ್ಲ."
            a = "ಪಾಲನೆ ಅಲ್ಲ"
        else:
            t = "Nanu nanna maguvige hana matra keluttiddene, palane alla."
            a = "palane alla"
        rec.seg(t, [("custody_claim", "negative", "P1", None, a)])
        if want_dv:
            t, a = L["violence"]()
            rec.seg(t, [("violence", "positive", "P2", None, a),
                        ("dv_injury_comp_asked", "positive", "P1", None, a)])
        return rec
    if shape == "pending":
        age = pick_age(RNG.random() < 0.5)
        sex = pick(["female", "male"])
        age_phrase, noun, band, u5 = child_words(lang, age, sex)
        rec = new_rec(rid, "custody_triple", "pending-hma", lang,
                      ["gwa-1890", "hma-26", "welfare-principle"],
                      f"Custody of the {noun} inside the pending divorce case.",
                      "custody inside pending HMA proceeding",
                      rejected="hma-13")
        rec.add_proceeding("PR1", "divorce", "pending", "family_court",
                           ("P1", "P2"), "Divorce case pending.")
        child_setup(rec, lang, age, sex)
        if lang == "en":
            t = "My divorce case is already pending in the Family Court."
            a = "divorce case is already pending"
        elif lang == "kn":
            t = "ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ ಫ್ಯಾಮಿಲಿ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ."
            a = "ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ"
        else:
            t = "Nanna divorce case egagale Family Court nalli nadeyuttide."
            a = "divorce case egagale"
        rec.seg(t, [("proceeding_pending_hma", "positive", "P1", "PR1", a)])
        t, a = L["child_stay"](age_phrase, sex)
        bind_child_facts(rec, lang, age_phrase, band, u5, t, a, sex)
        t, a = L["custody_ask"](age_phrase)
        rec.seg(t, [("custody_claim", "positive", "P1", None, a)])
        rec.flags.append("Q-GWA-HMA26")
        if u5:
            rec.flags.append("Q-CHILD-AGE-KEY")
        return rec
    if shape == "thirdparty":
        age = pick_age(False)
        sex = pick(["female", "male"])
        age_phrase, noun, band, u5 = child_words(lang, age, sex)
        claimant = pick(["maternal grandmother", "aunt", "paternal uncle"])
        rec = new_rec(rid, "custody_triple", "third-party", lang,
                      ["gwa-1890", "welfare-principle"],
                      f"Custody of the {noun} with the {claimant}.",
                      f"custody of the {noun}",
                      rejected="hmga-1956-s6")
        # claimant is the third party, not the wife
        rec.people = [
            {"person_id": "P1", "role": "speaker_claimant",
             "relation": claimant, "sex": "female" if claimant != "paternal uncle" else "male",
             "age_band": "senior" if claimant == "maternal grandmother" else "adult",
             "notes": "third-party claimant"},
            {"person_id": "P2", "role": "parent", "relation": "father",
             "sex": "male", "age_band": "adult", "notes": "child's father"},
        ]
        rec.add_child(age, sex)
        if claimant == "maternal grandmother":
            who = {"en": "I am the child's maternal grandmother.",
                   "kn": "ನಾನು ಮಗುವಿನ ಅಜ್ಜಿ.",
                   "kn_roman": "Nanu maguvina ajji."}[lang]
            who_a = {"en": "maternal grandmother",
                     "kn": "ಅಜ್ಜಿ", "kn_roman": "ajji"}[lang]
        elif claimant == "aunt":
            who = {"en": "I am the child's aunt.",
                   "kn": "ನಾನು ಮಗುವಿನ ಚಿಕ್ಕಮ್ಮ.",
                   "kn_roman": "Nanu maguvina chikkamma."}[lang]
            who_a = {"en": "child's aunt",
                     "kn": "ಚಿಕ್ಕಮ್ಮ", "kn_roman": "chikkamma"}[lang]
        else:
            who = {"en": "I am the child's paternal uncle.",
                   "kn": "ನಾನು ಮಗುವಿನ ಚಿಕ್ಕಪ್ಪ.",
                   "kn_roman": "Nanu maguvina chikkappa."}[lang]
            who_a = {"en": "paternal uncle",
                     "kn": "ಚಿಕ್ಕಪ್ಪ", "kn_roman": "chikkappa"}[lang]
        rec.seg(who, [])
        t, a = L["custody_ask"](age_phrase)
        rec.seg(t, [("custody_claim", "positive", "P1", None, a),
                    ("child_fact", "positive", "P3", None, a),
                    ("minor_child", "positive", "P3", None, a),
                    ("minor_child_under_five", "negative", "P3", None, a)])
        return rec
    # in-law interference
    age = pick_age(RNG.random() < 0.5)
    sex = pick(["female", "male"])
    age_phrase, noun, band, u5 = child_words(lang, age, sex)
    expected = ["gwa-1890", "welfare-principle"]
    if u5:
        expected.append("hmga-1956-s6")
    rec = new_rec(rid, "custody_triple", "inlaw-interference", lang, expected,
                  f"Custody of the {noun}; in-laws interfere.",
                  f"custody of the {noun}", rejected="bnss-144")
    rec.add_person("P4", "in_law", "father-in-law", "male", "adult",
                   "interferes with custody")
    child_setup(rec, lang, age, sex)
    if lang == "en":
        t = "My father-in-law takes my child away for days without asking me."
        a = "takes my child away"
    elif lang == "kn":
        t = "ನನ್ನ ಮಾವ ನನ್ನ ಮಗುವನ್ನು ಕೇಳದೆ ದಿನಗಳ ಕಾಲ ಕರೆದುಕೊಂಡು ಹೋಗುತ್ತಾನೆ."
        a = "ಕರೆದುಕೊಂಡು ಹೋಗುತ್ತಾನೆ"
    else:
        t = "Nanna mava nanna maguvannu kelede dinagala kala karedukodu hoguttane."
        a = "karedukodu hoguttane"
    rec.seg(t, [("child_fact", "positive", "P3", None, a),
                ("minor_child", "positive", "P3", None, a),
                ("minor_child_under_five",
                 "positive" if u5 else "negative", "P3", None, a)])
    t, a = L["custody_ask"](age_phrase)
    rec.seg(t, [("custody_claim", "positive", "P1", None, a)])
    return rec

# ================================================================ C6 divorce
def build_c6(rid, lang, shape, idx):
    L = LANG[lang]
    amt = pick(EN_AMOUNTS)
    lump = pick(EN_LUMP)
    dur_m = pick(L["dur_m"])
    if shape == "contested":
        rec = new_rec(rid, "divorce", "contested", lang, ["hma-13"],
                      "Divorce from the husband.", "divorce",
                      rejected="bnss-144")
        rec.enums["governing_act"] = "hma"
        t, a = L["divorce_ask"]()
        rec.seg(t, [("divorce_asked", "positive", "P1", None, a),
                    ("mutual_consent", "negative", "P1", None, a),
                    ("marriage_solemnized_under_hma", "positive", "P1", None, a),
                    ("marriage_solemnized_under_sma", "negative", "P1", None, a)])
        if lang == "en":
            t = "For years he has been cruel to me and I cannot live with him any more."
            a = "cruel to me"
        elif lang == "kn":
            t = "ಅವನು ವರ್ಷಗಳಿಂದ ನನ್ನ ಮೇಲೆ ಕ್ರೂರವಾಗಿದ್ದಾನೆ, ನಾನು ಅವನೊಂದಿಗೆ ಇನ್ನು ವಾಸವಾಗಿರಲು ಆಗುವುದಿಲ್ಲ."
            a = "ವರ್ಷಗಳಿಂದ ನನ್ನ ಮೇಲೆ ಕ್ರೂರವಾಗಿದ್ದಾನೆ"
        else:
            t = "Avanu varshagalinda nanna mele krooravagiddane, nanu avanondige innu vasavagiralu aguvudilla."
            a = "varshagalinda nanna mele krooravagiddane"
        rec.seg(t, [("violence", "positive", "P2", None, a),
                    ("harm_verbal_emotional", "positive", "P2", None, a)])
        rec.flags.append("PC-5-divorce-only")
        return rec
    if shape == "mutual":
        rec = new_rec(rid, "divorce", "mutual-consent", lang,
                      ["hma-13b", "hma-25"],
                      "Divorce by mutual consent with lump-sum settlement.",
                      "divorce by mutual consent and lump-sum alimony",
                      rejected="bnss-144")
        rec.enums["governing_act"] = "hma"
        rec.enums["lived_apart_duration"] = "ge_1_year"
        if lang == "en":
            t = "My husband and I both agree that our marriage should end."
            a = "both agree"
        elif lang == "kn":
            t = "ನನ್ನ ಗಂಡ ಮತ್ತು ನಾನು ಇಬ್ಬರೂ ನಮ್ಮ ಮದುವೆ ಕೊನೆಗೊಳ್ಳಬೇಕೆಂದು ಒಪ್ಪುತ್ತೇವೆ."
            a = "ಇಬ್ಬರೂ"
        else:
            t = "Nanna ganda mattu nanu ibbaru namma maduve konegollabeku anta opputteve."
            a = "ibbaru"
        rec.seg(t, [("mutual_consent", "positive", "P1", None, a),
                    ("divorce_asked", "positive", "P1", None, a)])
        if lang == "en":
            t = "We have lived apart for over a year now."
            a = "lived apart for over a year"
        elif lang == "kn":
            t = "ನಾವು ಈಗ ಒಂದು ವರ್ಷಕ್ಕಿಂತ ಹೆಚ್ಚು ಕಾಲ ಬೇರೆಯಾಗಿ ವಾಸವಾಗಿದ್ದೇವೆ."
            a = "ಒಂದು ವರ್ಷಕ್ಕಿಂತ ಹೆಚ್ಚು ಕಾಲ ಬೇರೆಯಾಗಿ"
        else:
            t = "Navu eega ondu varshakkinta hecchu kala bereyagi vasavagiddeve."
            a = "ondu varshakkinta hecchu kala bereyagi"
        rec.seg(t, [("mutual_consent", "positive", "P1", None, a)])
        if lang == "en":
            t = f"We have agreed on a lump sum of {lump} as full settlement."
            a = f"lump sum of {lump}"
        elif lang == "kn":
            t = f"ಪೂರ್ಣ ಪರಿಹಾರವಾಗಿ {lump} ಮೊತ್ತದ ಏಕಗಂಟಿನ ಹಣಕ್ಕೆ ನಾವು ಒಪ್ಪಿದ್ದೇವೆ."
            a = f"{lump} ಮೊತ್ತದ"
        else:
            t = f"Poorna pariharavagi {lump} mottada ekagantina hanakke navu oppideve."
            a = f"{lump} mottada"
        rec.seg(t, [("lump_sum_settlement", "positive", "P1", None, a)])
        rec.flags.append("PC-5-hma-13b")
        return rec
    if shape == "contemplated":
        want_maint = RNG.random() < 0.5
        expected = ["bnss-144"] if want_maint else ["pwdva-17", "pwdva-19"]
        rec = new_rec(rid, "divorce", "contemplated", lang, expected,
                      "Divorce only thought about, not asked; " +
                      ("maintenance asked." if want_maint else "return to the house asked."),
                      "monthly maintenance" if want_maint else "return to shared house",
                      rejected="hma-13")
        t, a = L["divorce_no"]()
        rec.seg(t, [("divorce_asked", "negative", "P1", None, a)])
        if want_maint:
            t, a = L["money_stop"](amt, dur_m)
            rec.seg(t, [("money_fact", "positive", "P2", None, a),
                        ("maintenance_asked", "positive", "P1", None, a)])
        else:
            t, a, own = L["lockout"](dur_m, "husband")
            rec.seg(t, [("coercive_eviction_or_lockout", "positive", "P2", None, a),
                        ("residence_claim", "positive", "P1", None, a)])
        return rec
    if shape == "js":
        rec = new_rec(rid, "divorce", "judicial-separation", lang, ["hma-10"],
                      "Live apart under a court order, without divorce.",
                      "judicial separation", rejected="hma-13")
        rec.enums["governing_act"] = "hma"
        rec.enums["lived_apart_duration"] = "ge_1_year"
        if lang == "en":
            t = "I want to live apart from my husband under a court order, but I do not want a divorce."
            a = "live apart from my husband under a court order"
        elif lang == "kn":
            t = "ನಾನು ನನ್ನ ಗಂಡನಿಂದ ಕೋರ್ಟ್ ಆದೇಶದ ಮೇರೆಗೆ ಬೇರೆಯಾಗಿ ವಾಸವಾಗಿರಲು ಬಯಸುತ್ತೇನೆ, ಆದರೆ ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಡ."
            a = "ಕೋರ್ಟ್ ಆದೇಶದ ಮೇರೆಗೆ ಬೇರೆಯಾಗಿ"
        else:
            t = "Nanu nanna gandaninda court adeshada merege bereyagi vasavagiralu bayasuttene, adare nanage divorce beda."
            a = "court adeshada merege bereyagi"
        rec.seg(t, [("judicial_separation_only", "positive", "P1", None, a),
                    ("judicial_separation_requested", "positive", "P1", None, a),
                    ("divorce_asked", "negative", "P1", None, a),
                    ("marriage_solemnized_under_hma", "positive", "P1", None, a)])
        return rec
    if shape == "pending":
        with_custody = RNG.random() < 0.5
        if with_custody:
            age = pick_age(RNG.random() < 0.5)
            sex = pick(["female", "male"])
            age_phrase, noun, band, u5 = child_words(lang, age, sex)
            expected = ["hma-13", "hma-24", "hma-26"]
            summary = f"Divorce case pending; interim money and custody of the {noun}."
            relief = "divorce, interim maintenance and custody"
        else:
            expected = ["hma-13"]
            summary = "Divorce case already pending in the Family Court."
            relief = "divorce"
        rec = new_rec(rid, "divorce", "pending-h14", lang, expected, summary,
                      relief, rejected="bnss-144")
        rec.add_proceeding("PR1", "divorce", "pending", "family_court",
                           ("P1", "P2"), "Divorce case pending.")
        if lang == "en":
            t = "My divorce case is already pending in the Family Court."
            a = "divorce case is already pending"
        elif lang == "kn":
            t = "ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ ಫ್ಯಾಮಿಲಿ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ."
            a = "ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ"
        else:
            t = "Nanna divorce case egagale Family Court nalli nadeyuttide."
            a = "divorce case egagale"
        rec.seg(t, [("proceeding_pending_hma", "positive", "P1", "PR1", a)])
        if with_custody:
            child_setup(rec, lang, age, sex)
            t, a = L["child_stay"](age_phrase, sex)
            bind_child_facts(rec, lang, age_phrase, band, u5, t, a, sex)
            t, a = L["custody_ask"](age_phrase)
            rec.seg(t, [("custody_claim", "positive", "P1", None, a)])
            t, a = L["money_stop"](amt, dur_m)
            rec.seg(t, [("money_fact", "positive", "P2", None, a),
                        ("interim_asked", "positive", "P1", None, a)])
        rec.flags.append("Q-PENDING-HMA-13")
        return rec
    raise ValueError(shape)

def build_c6_alimony_pair(rid_a, rid_b, lang, kind, idx):
    L = LANG[lang]
    amt = pick(EN_AMOUNTS)
    lump = pick(EN_LUMP)
    dur_m = pick(L["dur_m"])
    pair_id = f"t1:divorce:alimony-{kind}-{idx:04d}"
    if kind == "25-vs-24":
        rec_a = new_rec(rid_a, "divorce", "alimony-25-vs-24", lang, ["hma-25"],
                        "Lump-sum settlement after the divorce decree.",
                        "lump-sum alimony after decree", rejected="hma-24")
        rec_a.add_proceeding("PR1", "divorce", "decree_passed", "family_court",
                             ("P1", "P2"), "Divorce decree passed.")
        if lang == "en":
            t = "The court has already passed the divorce decree in my case."
            a = "passed the divorce decree"
        elif lang == "kn":
            t = "ನನ್ನ ಕೇಸಿನಲ್ಲಿ ಕೋರ್ಟ್ ಈಗಾಗಲೇ ವಿಚ್ಛೇದನ ಡಿಕ್ರಿ ನೀಡಿದೆ."
            a = "ವಿಚ್ಛೇದನ ಡಿಕ್ರಿ ನೀಡಿದೆ"
        else:
            t = "Nanna case nalli court egagale divorce decree needide."
            a = "divorce decree needide"
        rec_a.seg(t, [("decree", "positive", "P1", "PR1", a)])
        if lang == "en":
            t = f"We have agreed on a lump sum of {lump} as full settlement."
            a = f"lump sum of {lump}"
        elif lang == "kn":
            t = f"ಪೂರ್ಣ ಪರಿಹಾರವಾಗಿ {lump} ಮೊತ್ತದ ಏಕಗಂಟಿನ ಹಣಕ್ಕೆ ನಾವು ಒಪ್ಪಿದ್ದೇವೆ."
            a = f"{lump} ಮೊತ್ತದ"
        else:
            t = f"Poorna pariharavagi {lump} mottada ekagantina hanakke navu oppideve."
            a = f"{lump} mottada"
        rec_a.seg(t, [("lump_sum_settlement", "positive", "P1", None, a)])
        rec_b = new_rec(rid_b, "divorce", "alimony-25-vs-24", lang, ["hma-24"],
                        "Interim money while the divorce case goes on.",
                        "interim maintenance in pending HMA case",
                        rejected="hma-25")
        rec_b.add_proceeding("PR1", "divorce", "pending", "family_court",
                             ("P1", "P2"), "Divorce case pending.")
        if lang == "en":
            t = "My divorce case is already pending in the Family Court."
            a = "divorce case is already pending"
        elif lang == "kn":
            t = "ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ ಫ್ಯಾಮಿಲಿ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ."
            a = "ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ"
        else:
            t = "Nanna divorce case egagale Family Court nalli nadeyuttide."
            a = "divorce case egagale"
        rec_b.seg(t, [("proceeding_pending_hma", "positive", "P1", "PR1", a)])
        t, a = L["money_stop"](amt, dur_m)
        rec_b.seg(t, [("money_fact", "positive", "P2", None, a),
                      ("interim_asked", "positive", "P1", None, a)])
        rec_a.pair_group = pair_id
        rec_b.pair_group = pair_id
        rec_a.flags.append("PC-5-hma-25")
        return rec_a, rec_b
    # kind == "24-vs-144"
    rec_a = new_rec(rid_a, "divorce", "alimony-24-vs-144", lang, ["hma-24"],
                    "Interim money while the divorce case goes on.",
                    "interim maintenance in pending HMA case",
                    rejected="bnss-144")
    rec_a.add_proceeding("PR1", "divorce", "pending", "family_court",
                         ("P1", "P2"), "Divorce case pending.")
    if lang == "en":
        t = "My divorce case is already pending in the Family Court."
        a = "divorce case is already pending"
    elif lang == "kn":
        t = "ನನ್ನ ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ ಫ್ಯಾಮಿಲಿ ಕೋರ್ಟ್‌ನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ."
        a = "ವಿಚ್ಛೇದನ ಕೇಸು ಈಗಾಗಲೇ"
    else:
        t = "Nanna divorce case egagale Family Court nalli nadeyuttide."
        a = "divorce case egagale"
    rec_a.seg(t, [("proceeding_pending_hma", "positive", "P1", "PR1", a)])
    t, a = L["money_stop"](amt, dur_m)
    rec_a.seg(t, [("money_fact", "positive", "P2", None, a),
                  ("interim_asked", "positive", "P1", None, a)])
    rec_b = new_rec(rid_b, "divorce", "alimony-24-vs-144", lang, ["bnss-144"],
                    "Monthly money to live on.", "monthly maintenance",
                    rejected="hma-24")
    t, a = L["money_stop"](amt, dur_m)
    rec_b.seg(t, [("money_fact", "positive", "P2", None, a),
                  ("maintenance_asked", "positive", "P1", None, a),
                  ("interim_asked", "negative", "P1", None, a),
                  ("proceeding_pending_hma", "negative", "P1", None, a)])
    rec_a.pair_group = pair_id
    rec_b.pair_group = pair_id
    return rec_a, rec_b

# ================================================================ main driver
FLAGS = {}   # rid -> [flags] (sidecar, NOT in the training records: schema forbids extra fields)
COUNTERS = Counter()

def emit(recs, rec, idx):
    built = rec.build(idx)
    recs.append(built)
    COUNTERS[(built["scenario_family_id"].split("-")[2],
              built["language"])] += 1
    if rec.flags:
        FLAGS[built["id"]] = sorted(set(rec.flags))
    return built

def main():
    recs = []
    n = {"MUL": 0, "SIL": 0, "RES": 0, "MNT": 0, "CUS": 0, "DIV": 0}
    idpfx = {"MUL": "TIM", "SIL": "TIS", "RES": "TIR", "MNT": "TMP", "CUS": "TIC", "DIV": "TID"}

    def rid(prefix):
        n[prefix] += 1
        return f"LAYA8-{idpfx[prefix]}-{n[prefix]:04d}"

    # ---- C1 multi-issue 900: EN 350 / KN 300 / KNR 250
    combos = [("DMC", 250), ("RMC", 200), ("SMD", 150), ("MRD", 150), ("CRS", 150)]
    inc_left = {"proceeding": 75, "thirdparty": 75}
    for lang, ltotal in (("en", 350), ("kn", 300), ("kn_roman", 250)):
        combo_ns = split_counts(ltotal, [c for _, c in combos])
        for (combo, ctotal), c_n in zip(combos, combo_ns):
            for i in range(c_n):
                short = (i % 2 == 0)  # half short, half long
                inc = None
                if not short:
                    for k in ("proceeding", "thirdparty"):
                        if inc_left[k] > 0:
                            inc = k
                            inc_left[k] -= 1
                            break
                rec = build_c1(rid("MUL"), lang, combo, short, n["MUL"], inc)
                rec.flags.append("c1-short" if short else "c1-long")
                emit(recs, rec, n["MUL"])
    print("C1 built:", sum(v for (c, _), v in COUNTERS.items() if c == "multi_issue"),
          "incidental left:", inc_left)

    # ---- C2 silence 500: EN 200 / KN 150 / KNR 150
    for relief, total, (e, k, r) in (
            ("residence", 120, (48, 36, 36)),
            ("maintenance", 120, (48, 36, 36)),
            ("custody", 120, (48, 36, 36)),
            ("divorce", 80, (32, 24, 24)),
            ("stridhan", 60, (24, 18, 18))):
        for lang, ln in (("en", e), ("kn", k), ("kn_roman", r)):
            for _ in range(ln):
                emit(recs, build_c2(rid("SIL"), lang, relief, n["SIL"]), n["SIL"])
    print("C2 built:", sum(v for (c, _), v in COUNTERS.items() if c == "silence"))

    # ---- C3 residence 800: EN 300 / KN 250 / KNR 250
    # 100 minimal pairs (50 lockout + 50 protection), violence present/absent.
    shapes = ("lockout", "thrown", "protection", "stay")
    per_lang_shape = {}
    for lang, ltotal in (("en", 300), ("kn", 250), ("kn_roman", 250)):
        per_lang_shape[lang] = split_counts(ltotal, [1, 1, 1, 1])
    for si, shape in enumerate(shapes):
        total = 200
        per_lang = {lang: per_lang_shape[lang][si]
                    for lang in ("en", "kn", "kn_roman")}
        for lang, ln in per_lang.items():
            if shape in ("lockout", "thrown"):
                n_pairs = {"en": 19, "kn": 15, "kn_roman": 16}[lang]
                for pi in range(n_pairs):
                    pair_id = f"t1:residence_triple:{shape}-pair-{lang}-{pi:03d}"
                    emit(recs, build_c3(rid("RES"), lang, shape, n["RES"],
                                        pair_id=pair_id, viol=True), n["RES"])
                    emit(recs, build_c3(rid("RES"), lang, shape, n["RES"],
                                        pair_id=pair_id, viol=False), n["RES"])
                singles = ln - 2 * n_pairs
            else:
                singles = ln
            for _ in range(singles):
                emit(recs, build_c3(rid("RES"), lang, shape, n["RES"]), n["RES"])
    print("C3 built:", sum(v for (c, _), v in COUNTERS.items() if c == "residence_triple"))

    # ---- C4 maintenance pairs 700 = 350 pairs
    for kind, total_pairs, (e, k, r) in (
            ("a", 120, (48, 36, 36)),
            ("b", 120, (48, 36, 36)),
            ("c-hma", 55, (22, 16, 17)),
            ("c-dv", 55, (22, 17, 16))):
        for lang, ln in (("en", e), ("kn", k), ("kn_roman", r)):
            for _ in range(ln):
                a, b = build_c4_pair(rid("MNT"), rid("MNT"), lang, kind, n["MNT"])
                emit(recs, a, n["MNT"])
                emit(recs, b, n["MNT"])
    print("C4 built:", sum(v for (c, _), v in COUNTERS.items() if c == "maintenance_pair"))

    # ---- C5 custody 700: EN 280 / KN 210 / KNR 210
    for shape, total, (e, k, r) in (
            ("age", 250, (100, 75, 75)),
            ("anti", 150, (60, 45, 45)),
            ("pending", 150, (60, 45, 45)),
            ("thirdparty", 100, (40, 30, 30)),
            ("inlaw", 50, (20, 15, 15))):
        for lang, ln in (("en", e), ("kn", k), ("kn_roman", r)):
            for _ in range(ln):
                emit(recs, build_c5(rid("CUS"), lang, shape, n["CUS"]), n["CUS"])
    print("C5 built:", sum(v for (c, _), v in COUNTERS.items() if c == "custody_triple"))

    # ---- C6 divorce 600: EN 240 / KN 180 / KNR 180
    for shape, total, (e, k, r) in (
            ("contested", 150, (60, 45, 45)),
            ("mutual", 150, (60, 45, 45)),
            ("contemplated", 75, (30, 23, 22)),
            ("js", 25, (10, 7, 8)),
            ("pending", 100, (40, 30, 30))):
        for lang, ln in (("en", e), ("kn", k), ("kn_roman", r)):
            for _ in range(ln):
                emit(recs, build_c6(rid("DIV"), lang, shape, n["DIV"]), n["DIV"])
    for kind, (e, k, r) in (("25-vs-24", (10, 7, 8)), ("24-vs-144", (10, 8, 7))):
        for lang, ln in (("en", e), ("kn", k), ("kn_roman", r)):
            for _ in range(ln):
                a, b = build_c6_alimony_pair(rid("DIV"), rid("DIV"), lang, kind, n["DIV"])
                emit(recs, a, n["DIV"])
                emit(recs, b, n["DIV"])
    print("C6 built:", sum(v for (c, _), v in COUNTERS.items() if c == "divorce"))

    print("TOTAL:", len(recs))
    print("by cluster/lang:", dict(sorted(COUNTERS.items())))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for rec in recs:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    flags_path = REPO / "docs" / "hardcore" / "gap-hunt-10x" / "fix-p3-flags.json"
    flags_path.parent.mkdir(parents=True, exist_ok=True)
    flags_path.write_text(json.dumps(FLAGS, indent=1, sort_keys=True,
                                     ensure_ascii=False), encoding="utf-8")
    print("wrote", OUT, "flags:", len(FLAGS), "->", flags_path)
    return 0

if __name__ == "__main__":
    sys.exit(main())

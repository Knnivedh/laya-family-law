#!/usr/bin/env python3
"""Build data/synthetic_v8/kn_expansion_10x.jsonl — Lane 5 (Kannada + Kanglish
expansion) of the Laya 10x accuracy push (ordered 2026-11-30 ~06:23 IST,
escalated ~07:49 IST).

750 records, all native-authored Kannada narratives (KN script first, Roman
Kanglish as transliteration of the SAME Kannada — Kanglish is Roman-script
Kannada, not an English translation). Nothing here is translated from an EN
template: every sentence was authored directly in Kannada for this lane.

Shapes (Fix Lane 5 / P4 owns Tier 3 multi-issue KN — NOT touched here):
  S1  short (<=25-word) single-relief asks, silence clusters ..... 300 (150 kn / 150 kn_roman)
      residence 60 / maintenance 60 / custody 60 / divorce 60 / stridhan 60
  S2  paraphrase WITHOUT legal keywords ........................... 150 (75 / 75)
      custody-without-'custody' 50 / money-without-'maintenance' 50 /
      lockout-without-'residence' 50 (incl. threat-only lockout)
  S3  minimal pairs (negation flips exactly ONE bound fact) ...... 100 (50 pairs, 25 kn / 25 kn_roman)
      violence affirmed/denied 20 pairs / maintenance asked/not 15 /
      demand made/not-made 15
  S4  role reversal: male / father / in-law claimant ............ 100 (50 / 50)
      husband restitution 20 / husband maintenance 10 / father custody 20 /
      father divorce 10 / parent maintenance 20 / grandfather guardian 20
  S5  proceeding-mention shapes (Lane D: predicts failure) ...... 100 (50 / 50)
      pending-HMA interim maintenance 25 / pending-HMA custody 25 /
      filed/pending DV protection 25 / maintenance-order arrears 25

Gold routing follows graph v4.4 + the decided conventions (D1-A stridhan rule,
Q-LOCKOUT-18 lockout-alone -> [pwdva-17, pwdva-19] no pwdva-18,
Q-GWA-HMA26 pending-HMA custody -> [gwa-1890, hma-26], C5 demand gate for
bns-316). NO hma-27 labels anywhere (Q-STR/Q-F5E2 undecided). No records
translated from EN templates; no test-bank/sealed text opened.

Uniqueness is deterministic, not luck: inside one language, record j carries
a city sentence indexed by j%8 and a closer (or duration) indexed by
(j//8)%4 — the pair (j%8, j//8) determines j, so no two records in one
language can share a question_text. The builder asserts it.

Provenance: generator_version carries '+kannada_check_needed' (tier3
precedent) because schema_v8.json provenance has additionalProperties:false —
no extra key can be added there. These records ship PENDING-VERIFICATION:
the native-speaker check is still open.

Span offsets are computed mechanically (case-insensitive find + uniqueness
assertion; the stored span is the exact text substring), never hand-written.
Run: python3 docs/hardcore/gap-hunt-10x/build-kn-expansion.py
Writes: data/synthetic_v8/kn_expansion_10x.jsonl (750 records).
"""
import copy
import json
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
OUT = REPO / "data" / "synthetic_v8" / "kn_expansion_10x.jsonl"

# ---------------------------------------------------------------- section table
# Reuse canonical section_context entries from the existing corpus (first
# applies:true occurrence); sma-27 and hama-20 have NO corpus precedent, so
# their entries are authored here from graph v4.4 (both ids exist in the
# v4.4 registry; meaning/conditions follow the graph's own prerequisites).
NEED = ["pwdva-17", "pwdva-18", "pwdva-19", "bnss-144", "bnss-146",
        "hma-13", "hma-13b", "hma-24", "hma-26", "hma-9",
        "hmga-1956-s6", "gwa-1890", "welfare-principle", "bns-316",
        "sma-27", "hama-20", "mwpsc-4"]

AUTHORED = {
    "sma-27": {
        "keyword_id": "sma_matrimonial",
        "act": "Special Marriage Act, 1954", "act_short": "SMA",
        "section": "27", "section_id": "sma-27",
        "meaning": "Either party to a Special Marriage Act marriage can ask "
                   "the court to end the marriage by divorce on a proved "
                   "ground such as adultery, desertion for two years or cruelty.",
        "conditions": ["A marriage solemnised/registered under the SMA, 1954.",
                       "Divorce actually asked for (contested - mutual consent "
                       "belongs to s.28).",
                       "At least one ground under s.27(1) proved."],
        "why_applies_here": "P1 asks for divorce from an SMA marriage on a "
                            "proved ground.",
        "applies": True, "graph_status": "present_unreviewed",
    },
    "hama-20": {
        "keyword_id": "hama_maintenance",
        "act": "Hindu Adoptions and Maintenance Act, 1956",
        "act_short": "HAMA",
        "section": "20", "section_id": "hama-20",
        "meaning": "A Hindu who cannot maintain himself or herself may claim "
                   "maintenance - an aged or infirm parent may claim it from "
                   "a child who has the means.",
        "conditions": ["Claimant is Hindu.",
                       "Claimant is an aged or infirm parent unable to "
                       "maintain himself or herself.",
                       "Respondent is the claimant's child with means."],
        "why_applies_here": "P1 is an aged parent with no income and asks "
                            "P2, his/her son, for maintenance.",
        "applies": True, "graph_status": "present_unreviewed",
    },
}


def load_section_table():
    table = {}
    for fn in ("data/synthetic_v8/merged.jsonl",
               "data/synthetic_v8/tier1_10x.jsonl",
               "data/synthetic_v8/tier2_10x.jsonl"):
        for line in (REPO / fn).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            for s in r.get("section_context", []):
                sid = s.get("section_id")
                if sid in NEED and sid not in table and s.get("applies") is True:
                    table[sid] = copy.deepcopy(s)
            if all(k in table for k in NEED if k not in AUTHORED):
                break
    table.update(copy.deepcopy(AUTHORED))
    missing = [k for k in NEED if k not in table]
    assert not missing, f"section table missing: {missing}"
    return table


SECTIONS = load_section_table()

# ---------------------------------------------------------------- helpers
def bind(text, phrase, key, person, polarity="positive", proc=None):
    # Case-insensitive find (Roman sentence-initial capitals differ from the
    # lower-case span phrase); the stored span is the EXACT text substring.
    low = text.lower()
    idx = low.find(phrase.lower())
    assert idx >= 0, f"phrase not found: {phrase!r} in text {text!r}"
    assert low.find(phrase.lower(), idx + 1) == -1, \
        f"phrase not unique: {phrase!r} in text {text!r}"
    return {"fact_key": key, "person_id": person, "proceeding_id": proc,
            "polarity": polarity, "span_start": idx,
            "span_end": idx + len(phrase),
            "span_text": text[idx:idx + len(phrase)],
            "note": f"{person} / {key} / {polarity}."}


def person(pid, role, relation, sex, age_band, notes=""):
    return {"person_id": pid, "role": role, "relation": relation,
            "sex": sex, "age_band": age_band, "notes": notes}


def wife(notes="does not earn"):
    return person("P1", "speaker_claimant", "wife", "female", "adult", notes)


def husband(notes="employed, earns salary"):
    return person("P2", "spouse", "husband", "male", "adult", notes)


def make_child(sex, age_band, age_words, lives="lives with P1"):
    rel = "daughter" if sex == "female" else "son"
    return person("P3", "child", rel, sex, age_band,
                  f"{age_words}, {lives}")


def section_entry(sid):
    return copy.deepcopy(SECTIONS[sid])


_counter = Counter()


def make_rec(lang, cluster, fam, text, people, procs, sections, facts,
             relief, summary, enums=None, pair_group=None, proc_id=None,
             mentions_act=False, rejected=None):
    _counter["n"] += 1
    n = _counter["n"]
    secs = sorted(sections)
    sc = [section_entry(s) for s in secs]
    for sid, reason in (rejected or []):
        e = section_entry(sid)
        e["applies"] = False
        e["why_applies_here"] = reason
        sc.append(e)
    rec = {
        "id": f"LAYA8-KNX-{n:04d}",
        "schema_version": "8.0",
        "scenario_bundle_id": f"SC-KNX-{fam}-{n:04d}",
        "scenario_family_id": f"SF-KNX-{fam}",
        "language": lang,
        "question_text": text,
        "in_scope": True,
        "people": people,
        "proceedings": procs,
        "section_context": sc,
        "facts": facts,
        "expected_sections": secs,
        "what_they_want": {"proceeding_id": proc_id, "summary": summary,
                           "relief": relief},
        "provenance": {
            "source": "fact_bundle",
            "generator_version": "fix-kn-expansion-10x-1.0+kannada_check_needed",
            "seed_scenario_id": f"SC-KNX-{fam}",
            "text_mentions_act": mentions_act,
            "created": "2026-11-30",
        },
        "cluster": cluster,
    }
    if enums:
        rec["enums"] = enums
    if pair_group:
        rec["pair_group"] = pair_group
    return rec


# ---------------------------------------------------------------- phrase banks
# Every entry is a (Kannada-script, Roman-Kanglish) pair, authored directly
# in Kannada. Roman is transliteration of the same Kannada, NOT translation
# from English.
def _f(s_kn, s_rm, span_kn=None, span_rm=None):
    return {"s": (s_kn, s_rm),
            "span": (span_kn if span_kn is not None else s_kn.rstrip("."),
                     span_rm if span_rm is not None else s_rm.rstrip("."))}


def pick(frag, li, **kw):
    return frag["s"][li].format(**kw)


def spanpick(frag, li, **kw):
    return frag["span"][li].format(**kw)


# Per-language index j: a = j%6, c8 = j%8, q = (j//8)%4. (c8, q) determines j
# for j < 32, so a record carrying a city (c8) and a closer (q) is unique.
CITIES = [("ಬೆಂಗಳೂರಿನಲ್ಲಿ", "Bengalurinali"),
          ("ಮೈಸೂರಿನಲ್ಲಿ", "Mysurinali"),
          ("ಹುಬ್ಬಳ್ಳಿಯಲ್ಲಿ", "Hubballiyalli"),
          ("ಮಂಗಳೂರಿನಲ್ಲಿ", "Mangalurinalli"),
          ("ಬೆಳಗಾವಿಯಲ್ಲಿ", "Belagaviyalli"),
          ("ತುಮಕೂರಿನಲ್ಲಿ", "Tumakurinali"),
          ("ದಾವಣಗೆರೆಯಲ್ಲಿ", "Davanagerayalli"),
          ("ಉಡುಪಿಯಲ್ಲಿ", "Udupiyalli")]
DURS = [("ಎರಡು ತಿಂಗಳಿನಿಂದ", "eradu tingalinda"),
        ("ಆರು ತಿಂಗಳಿನಿಂದ", "aaru tingalinda"),
        ("ಒಂದು ವರ್ಷದಿಂದ", "ondu varshadinda"),
        ("ಎರಡು ವರ್ಷದಿಂದ", "eradu varshadinda"),
        ("ಮೂರು ವರ್ಷದಿಂದ", "mooru varshadinda"),
        ("ಎಂಟು ತಿಂಗಳಿನಿಂದ", "entu tingalinda")]
UDURS = [("ಆರು ತಿಂಗಳಿನಿಂದ", "aaru tingalinda"),
         ("ಮೂರು ತಿಂಗಳಿನಿಂದ", "mooru tingalinda"),
         ("ಎಂಟು ತಿಂಗಳಿನಿಂದ", "entu tingalinda"),
         ("ಒಂದು ವರ್ಷದಿಂದ", "ondu varshadinda")]
AGES = [("minor_0_5", "ಮೂರು ವರ್ಷದ", "mooru varshada"),
        ("minor_0_5", "ನಾಲ್ಕು ವರ್ಷದ", "nalku varshada"),
        ("minor_0_5", "ಐದು ವರ್ಷದ", "aidu varshada"),
        ("minor_6_12", "ಏಳು ವರ್ಷದ", "eelu varshada"),
        ("minor_6_12", "ಒಂಬತ್ತು ವರ್ಷದ", "ombattu varshada"),
        ("minor_6_12", "ಹನ್ನೊಂದು ವರ್ಷದ", "hannondu varshada")]
AMTS = [("ಐದು ಸಾವಿರ", "aidu savira"), ("ಎಂಟು ಸಾವಿರ", "entu savira"),
        ("ಹತ್ತು ಸಾವಿರ", "hattu savira"),
        ("ಹನ್ನೆರಡು ಸಾವಿರ", "hanneradu savira"),
        ("ಹದಿನೈದು ಸಾವಿರ", "hadinaidu savira"),
        ("ಇಪ್ಪತ್ತು ಸಾವಿರ", "ippatthu savira")]
GOLDS = [("ಹತ್ತು ಪವನ್", "hattu pavan"), ("ಇಪ್ಪತ್ತು ಪವನ್", "ippatthu pavan"),
         ("ಮೂವತ್ತು ಪವನ್", "moovatthu pavan"),
         ("ಹದಿನೈದು ಪವನ್", "hadinaidu pavan")]
PARENT_AGES = [("ಎಪ್ಪತ್ತು", "eppatthu"), ("ಎಪ್ಪತ್ತೆರಡು", "eppatteradu"),
               ("ಎಪ್ಪತ್ತೈದು", "eppattaidu")]

CITY_SENT = ("ನಾವು {city} ವಾಸಿಸುತ್ತಿದ್ದೇವೆ.",
             "Navu {city} vasavuttiddeve.")
DUR_HOME = ("{dur} ನಾನು ಅಮ್ಮನ ಮನೆಯಲ್ಲಿ ಇದ್ದೇನೆ.",
            "{dur} nanu ammana maneyalli iddene.")
CLOSERS = [_f("ನಾನು ಏನು ಮಾಡಬೇಕು?", "Nanu enu madabeku?"),
           _f("ದಯವಿಟ್ಟು ದಾರಿ ತೋರಿಸಿ.", "Dayavittu daari torisi."),
           _f("ನನಗೆ ಸಹಾಯ ಮಾಡಿ.", "Nanage sahaya madi."),
           _f("ನನಗೆ ಏನು ಮಾಡಬಹುದು ಎಂದು ಹೇಳಿ.",
              "Nanage enu madabahudu anta heli.")]

LOCKOUTS = [
    _f("ನನ್ನ ಗಂಡ ಮನೆಯ ಬೀಗ ಬದಲಾಯಿಸಿದನು.",
       "Nanna ganda maneya beega badalayisidanu.",
       "ಮನೆಯ ಬೀಗ ಬದಲಾಯಿಸಿದನು", "maneya beega badalayisidanu"),
    _f("ನನ್ನ ಗಂಡ ನನ್ನನ್ನು ಮನೆಯಿಂದ ಹೊರಗೆ ಹಾಕಿದನು.",
       "Nanna ganda nannannu maneyinda horage hakidanu.",
       "ಮನೆಯಿಂದ ಹೊರಗೆ ಹಾಕಿದನು", "maneyinda horage hakidanu"),
    _f("ನನ್ನ ಗಂಡ ಮನೆಯ ಬಾಗಿಲಿಗೆ ದೊಡ್ಡ ಬೀಗ ಹಾಕಿದನು.",
       "Nanna ganda maneya bagilige dodda beega hakidanu.",
       "ದೊಡ್ಡ ಬೀಗ ಹಾಕಿದನು", "dodda beega hakidanu"),
    _f("ನನ್ನ ಅತ್ತೆ ಮನೆಯ ಬೀಗ ಬದಲಾಯಿಸಿ ನನ್ನನ್ನು ಒಳಗೆ ಬಿಡುತ್ತಿಲ್ಲ.",
       "Nanna atte maneya beega badalayisi nannannu olage biduttilla.",
       "ಮನೆಯ ಬೀಗ ಬದಲಾಯಿಸಿ", "maneya beega badalayisi"),
    _f("ನನ್ನ ಗಂಡ ನಾನು ಕೆಲಸಕ್ಕೆ ಹೋದಾಗ ಮನೆಯ ಬೀಗ ಬದಲಾಯಿಸಿದನು.",
       "Nanna ganda nanu kelasakke hodaga maneya beega badalayisidanu.",
       "ಮನೆಯ ಬೀಗ ಬದಲಾಯಿಸಿದನು", "maneya beega badalayisidanu"),
    _f("ನನ್ನ ಗಂಡ ಮನೆಯ ಕೀಲಿ ತೆಗೆದುಕೊಂಡು ನನ್ನನ್ನು ಒಳಗೆ ಬಿಡುತ್ತಿಲ್ಲ.",
       "Nanna ganda maneya keeli tegedukondu nannannu olage biduttilla.",
       "ಮನೆಯ ಕೀಲಿ ತೆಗೆದುಕೊಂಡು", "maneya keeli tegedukondu"),
]
RES_CLAIM = [
    _f("ನಾನು ಮನೆಗೆ ಹಿಂದಿರುಗಿ ಅಲ್ಲೇ ಇರಬೇಕು.",
       "Nanu manege hindirugi alle irbeku.",
       "ಮನೆಗೆ ಹಿಂದಿರುಗಿ ಅಲ್ಲೇ ಇರಬೇಕು", "manege hindirugi alle irbeku"),
    _f("ನಾನು ನನ್ನ ಮನೆಯಲ್ಲಿ ಇರಬೇಕು.",
       "Nanu nanna maneyalli irbeku.",
       "ನನ್ನ ಮನೆಯಲ್ಲಿ ಇರಬೇಕು", "nanna maneyalli irbeku"),
    _f("ನಾನು ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಿ ಅಲ್ಲೇ ಇರಬೇಕು.",
       "Nanu manege vapas hogi alle irbeku.",
       "ಮನೆಗೆ ವಾಪಸ್ ಹೋಗಿ ಅಲ್ಲೇ ಇರಬೇಕು", "manege vapas hogi alle irbeku"),
    _f("ನನ್ನ ಮಕ್ಕಳು ಮನೆಯಲ್ಲೇ ಇರಬೇಕು, ನಾನೂ ಅಲ್ಲೇ ಇರಬೇಕು.",
       "Nanna makkalu maneyalle irbeku, nanu alle irbeku.",
       "ಮನೆಯಲ್ಲೇ ಇರಬೇಕು", "maneyalle irbeku"),
]
MONEY_NO = _f("ನನ್ನ ಗಂಡ {dur} ಮನೆ ಖರ್ಚಿಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ.",
              "Nanna ganda {dur} mane kharchige duddu koduttilla.",
              "ಮನೆ ಖರ್ಚಿಗೆ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ",
              "mane kharchige duddu koduttilla")
MONEY_WANT = _f("ನನಗೆ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು.",
                "Nanage tingalige duddu beku.",
                "ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು", "tingalige duddu beku")
MONEY_WANT_AMT = _f("ತಿಂಗಳಿಗೆ {amt} ರೂಪಾಯಿ ಬೇಕು.",
                    "Tingalige {amt} rupayi beku.",
                    "ತಿಂಗಳಿಗೆ {amt} ರೂಪಾಯಿ ಬೇಕು",
                    "tingalige {amt} rupayi beku")
MONEY_NONE = _f("ನನ್ನ ಗಂಡ {dur} ನನಗೆ ದುಡ್ಡು ಕೊಟ್ಟಿಲ್ಲ.",
                "Nanna ganda {dur} nanage duddu kottilla.",
                "ನನಗೆ ದುಡ್ಡು ಕೊಟ್ಟಿಲ್ಲ", "nanage duddu kottilla")
SCHOOL_FEES = _f("ನನ್ನ {age} ಮಗನ ಶಾಲಾ ಫೀಸು ಕಟ್ಟಲು ದುಡ್ಡು ಇಲ್ಲ.",
                 "Nanna {age} magana shala feesu kattalu duddu illa.",
                 "ಶಾಲಾ ಫೀಸು ಕಟ್ಟಲು ದುಡ್ಡು ಇಲ್ಲ",
                 "shala feesu kattalu duddu illa")
CHILD_MONEY = _f("ನನ್ನ ಮಗನಿಗಾಗಿ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು.",
                 "Nanna maganigagi tingalige duddu beku.",
                 "ಮಗನಿಗಾಗಿ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು",
                 "maganigagi tingalige duddu beku")
DIV_WANT = _f("ನನಗೆ ವಿಚ್ಛೇದನ ಬೇಕು.", "Nanage vichhedana beku.",
              "ವಿಚ್ಛೇದನ ಬೇಕು", "vichhedana beku")
DESERT = _f("ನನ್ನ ಗಂಡ {dur} ನನ್ನನ್ನು ಬಿಟ್ಟು ಹೋಗಿದ್ದಾನೆ.",
            "Nanna ganda {dur} nannannu bittu hogiddane.",
            "ನನ್ನನ್ನು ಬಿಟ್ಟು ಹೋಗಿದ್ದಾನೆ", "nannannu bittu hogiddane")
DESERT_WIFE = _f("ನನ್ನ ಹೆಂಡತಿ {dur} ನನ್ನನ್ನು ಬಿಟ್ಟು ಹೋಗಿದ್ದಾಳೆ.",
                 "Nanna hendati {dur} nannannu bittu hogiddale.",
                 "ನನ್ನನ್ನು ಬಿಟ್ಟು ಹೋಗಿದ್ದಾಳೆ", "nannannu bittu hogiddale")
CRUEL = _f("ನನ್ನ ಗಂಡ ಪ್ರತಿದಿನ ಕುಡಿದು ಬಂದು ಜಗಳ ಮಾಡುತ್ತಾನೆ.",
           "Nanna ganda pratidina kudidu bandu jagala maduttane.",
           "ಕುಡಿದು ಬಂದು ಜಗಳ ಮಾಡುತ್ತಾನೆ", "kudidu bandu jagala maduttane")
MUTUAL = _f("ನಾವಿಬ್ಬರಿಗೂ ಒಪ್ಪಿಗೆ ಇದೆ, ವಿಚ್ಛೇದನ ಬೇಕು.",
            "Navibbarigu oppige ide, vichhedana beku.",
            "ಒಪ್ಪಿಗೆ ಇದೆ", "oppige ide")
SMA_MARR = _f("ನಮ್ಮ ಮದುವೆ Special Marriage Act ಅಡಿಯಲ್ಲಿ ಆಗಿದೆ.",
              "Namma maduve Special Marriage Act adiyalli agide.",
              "Special Marriage Act ಅಡಿಯಲ್ಲಿ", "Special Marriage Act adiyalli")
HMA_MARR = _f("ನಮ್ಮ ಮದುವೆ Hindu Marriage Act ಅಡಿಯಲ್ಲಿ ಆಗಿದೆ.",
              "Namma maduve Hindu Marriage Act adiyalli agide.",
              "Hindu Marriage Act ಅಡಿಯಲ್ಲಿ", "Hindu Marriage Act adiyalli")
GOLD_WITH_MIL = _f("ನನ್ನ {gold} ಚಿನ್ನ ಅತ್ತೆಯ ಬಳಿ ಇದೆ.",
                   "Nanna {gold} chinna atteya bali ide.",
                   "ನನ್ನ {gold} ಚಿನ್ನ", "nanna {gold} chinna")
DEMAND_REFUSED = _f("ನಾನು ಚಿನ್ನ ವಾಪಸ್ ಕೇಳಿದೆ, ಅತ್ತೆ ಕೊಡಲಿಲ್ಲ.",
                    "Nanu chinna vapas kelide, atte kodalla.",
                    "ಚಿನ್ನ ವಾಪಸ್ ಕೇಳಿದೆ", "chinna vapas kelide")
GOLD_BACK = _f("ನನ್ನ ಚಿನ್ನ ವಾಪಸ್ ಬೇಕು.", "Nanna chinna vapas beku.",
               "ಚಿನ್ನ ವಾಪಸ್ ಬೇಕು", "chinna vapas beku")
GOLD_SOLD = _f("ನನ್ನ ಗಂಡ ನನ್ನ ಮದುವೆಯ ಚಿನ್ನವನ್ನು ಮಾರಿಬಿಟ್ಟನು.",
               "Nanna ganda nanna maduveya chinnavannu maribittanu.",
               "ಮದುವೆಯ ಚಿನ್ನವನ್ನು ಮಾರಿಬಿಟ್ಟನು",
               "maduveya chinnavannu maribittanu")
GOLD_MORT = _f("ನನ್ನ ಗಂಡ ನನ್ನ ಚಿನ್ನವನ್ನು ಅಡವಿಟ್ಟನು.",
               "Nanna ganda nanna chinnavannu adavittanu.",
               "ಚಿನ್ನವನ್ನು ಅಡವಿಟ್ಟನು", "chinnavannu adavittanu")
DEMAND_MADE = _f("ಚಿನ್ನ ಕೇಳಿದೆ, ಅವನು ಕೊಡಲಿಲ್ಲ.",
                 "Chinna kelide, avanu kodalla.",
                 "ಚಿನ್ನ ಕೇಳಿದೆ", "chinna kelide")
DEMAND_NOT = _f("ನಾನು ಅದನ್ನು ಇನ್ನೂ ಕೇಳಿಲ್ಲ.",
                "Nanu adannu innu kelilla.",
                "ಇನ್ನೂ ಕೇಳಿಲ್ಲ", "innu kelilla")
BEATS = _f("ಅವನು ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಾನೆ.",
           "Avanu nannannu hodeyuttane.",
           "ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತಾನೆ", "nannannu hodeyuttane")
NEVER_BEATS = _f("ಅವನು ನನ್ನನ್ನು ಎಂದೂ ಹೊಡೆದಿಲ್ಲ.",
                 "Avanu nannannu endu hodedilla.",
                 "ಎಂದೂ ಹೊಡೆದಿಲ್ಲ", "endu hodedilla")
THREAT_BEAT = _f("ಅವನು ನನ್ನನ್ನು ಹೊಡೆಯುತ್ತೇನೆ ಎಂದು ಬೆದರಿಸುತ್ತಾನೆ.",
                 "Avanu nannannu hodeyuttene anta bedarisuttane.",
                 "ಹೊಡೆಯುತ್ತೇನೆ ಎಂದು ಬೆದರಿಸುತ್ತಾನೆ",
                 "hodeyuttene anta bedarisuttane")
THREAT_KILL = _f("ಅವನು ನನ್ನನ್ನು ಕೊಲ್ಲುತ್ತೇನೆ ಎಂದು ಬೆದರಿಸುತ್ತಾನೆ.",
                 "Avanu nannannu kolluttene anta bedarisuttane.",
                 "ಕೊಲ್ಲುತ್ತೇನೆ ಎಂದು ಬೆದರಿಸುತ್ತಾನೆ",
                 "kolluttene anta bedarisuttane")
PROT_WANT = _f("ನನಗೆ ರಕ್ಷಣೆ ಬೇಕು.", "Nanage rakshane beku.",
               "ರಕ್ಷಣೆ ಬೇಕು", "rakshane beku")
THREAT_LOCK = _f("ನನ್ನ ಗಂಡ ಮನೆಯಿಂದ ಹೊರಗೆ ಹಾಕುತ್ತೇನೆ ಎಂದು ಬೆದರಿಸುತ್ತಾನೆ.",
                 "Nanna ganda maneyinda horage hakuttene anta bedarisuttane.",
                 "ಹೊರಗೆ ಹಾಕುತ್ತೇನೆ ಎಂದು ಬೆದರಿಸುತ್ತಾನೆ",
                 "horage hakuttene anta bedarisuttane")
THREAT_LOCK2 = _f("ನನ್ನ ಗಂಡ ಮನೆಯಿಂದ ಹೊರಗೆ ಹಾಕುತ್ತೇನೆ ಎನ್ನುತ್ತಾನೆ.",
                  "Nanna ganda maneyinda horage hakuttene annuttane.",
                  "ಹೊರಗೆ ಹಾಕುತ್ತೇನೆ ಎನ್ನುತ್ತಾನೆ",
                  "horage hakuttene annuttane")
LOCK_PARA = _f("ಗಂಡ ಬಾಗಿಲು ಮುಚ್ಚಿ ಒಳಗೆ ಬಿಡುತ್ತಿಲ್ಲ.",
               "Ganda bagilu muchhi olage biduttilla.",
               "ಬಾಗಿಲು ಮುಚ್ಚಿ ಒಳಗೆ ಬಿಡುತ್ತಿಲ್ಲ",
               "bagilu muchhi olage biduttilla")
GO_HOME_PARA = _f("ನಾನು ಮನೆಗೆ ಹೋಗಿ ಅಲ್ಲೇ ಇರಬೇಕು.",
                  "Nanu manege hogi alle irbeku.",
                  "ಮನೆಗೆ ಹೋಗಿ ಅಲ್ಲೇ ಇರಬೇಕು", "manege hogi alle irbeku")
MONEY_PARA1 = _f("ಮನೆ ನಡೆಸಲು ದುಡ್ಡು ಇಲ್ಲ.",
                 "Mane nadesalu duddu illa.",
                 "ಮನೆ ನಡೆಸಲು ದುಡ್ಡು ಇಲ್ಲ", "mane nadesalu duddu illa")
MONEY_PARA2 = _f("ಖರ್ಚಿಗೆ ದುಡ್ಡು ಬೇಕು.", "Kharchige duddu beku.",
                 "ಖರ್ಚಿಗೆ ದುಡ್ಡು ಬೇಕು", "kharchige duddu beku")
MONEY_PARA3 = _f("ಮಕ್ಕಳ ಊಟಕ್ಕೂ ದುಡ್ಡು ಇಲ್ಲ.",
                 "Makkala utakku duddu illa.",
                 "ಮಕ್ಕಳ ಊಟಕ್ಕೂ ದುಡ್ಡು ಇಲ್ಲ", "makkala utakku duddu illa")
PEND_HMA = _f("ನಮ್ಮ ವಿಚ್ಛೇದನ ಕೇಸು ಫ್ಯಾಮಿಲಿ ಕೋರ್ಟಿನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ.",
              "Namma vichhedana case Family Court nalli nadeyuttide.",
              "ವಿಚ್ಛೇದನ ಕೇಸು ಫ್ಯಾಮಿಲಿ ಕೋರ್ಟಿನಲ್ಲಿ ನಡೆಯುತ್ತಿದೆ",
              "vichhedana case Family Court nalli nadeyuttide")
INTERIM = _f("ಕೇಸು ಮುಗಿಯುವವರೆಗೆ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು.",
             "Case mugiyuvavarege tingalige duddu beku.",
             "ಕೇಸು ಮುಗಿಯುವವರೆಗೆ ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಕು",
             "case mugiyuvavarege tingalige duddu beku")
FILED_WHEN = _f("ನಾನು {dur} ಹಿಂದೆ ಕೇಸು ಹಾಕಿದ್ದೇನೆ.",
                "Nanu {dur} hinde case hakiddene.")
FILED_DV = _f("ನಾನು ಕಳೆದ ತಿಂಗಳು ಕೋರ್ಟಿನಲ್ಲಿ ಕೇಸು ಹಾಕಿದ್ದೇನೆ.",
              "Nanu kaleda tingalu court nalli case hakiddene.",
              "ಕೋರ್ಟಿನಲ್ಲಿ ಕೇಸು ಹಾಕಿದ್ದೇನೆ", "court nalli case hakiddene")
ORDER_MADE = _f("ಕೋರ್ಟು ತಿಂಗಳಿಗೆ {amt} ರೂಪಾಯಿ ಕೊಡಲು ಆದೇಶ ಮಾಡಿದೆ.",
                "Court tingalige {amt} rupayi kodalu adesha madide.",
                "ತಿಂಗಳಿಗೆ {amt} ರೂಪಾಯಿ ಕೊಡಲು ಆದೇಶ ಮಾಡಿದೆ",
                "tingalige {amt} rupayi kodalu adesha madide")
ORDER_UNPAID = _f("{udur} ಗಂಡ ದುಡ್ಡು ಕೊಟ್ಟಿಲ್ಲ.",
                  "{udur} ganda duddu kottilla.",
                  "ದುಡ್ಡು ಕೊಟ್ಟಿಲ್ಲ", "duddu kottilla")
WIFE_LEFT = _f("ನನ್ನ ಹೆಂಡತಿ {dur} ಮನೆ ಬಿಟ್ಟು ಹೋಗಿದ್ದಾಳೆ.",
               "Nanna hendati {dur} mane bittu hogiddale.")
WIFE_BACK = _f("ಅವಳು ವಾಪಸ್ ಬರಬೇಕು.", "Avalu vapas barbeku.",
               "ಅವಳು ವಾಪಸ್ ಬರಬೇಕು", "avalu vapas barbeku")
HUSB_NO_JOB = _f("ನನ್ನ ಹೆಂಡತಿ ಕೆಲಸ ಮಾಡುತ್ತಾಳೆ, ನನಗೆ ಕೆಲಸ ಇಲ್ಲ.",
                 "Nanna hendati kelasa maduttale, nanage kelasa illa.")
WIFE_TOOK_SON = _f("ನನ್ನ ಹೆಂಡತಿ ನನ್ನ {age} ಮಗನನ್ನು ಕರೆದುಕೊಂಡು ಹೋಗಿದ್ದಾಳೆ.",
                   "Nanna hendati nanna {age} maganannu karedukondu hogiddale.",
                   "ನನ್ನ {age} ಮಗನನ್ನು", "nanna {age} maganannu")
PARENT_OLD = _f("ನನಗೆ {page} ವರ್ಷ.", "Nanage {page} varsha.")
SON_NO_MONEY = _f("ನನ್ನ ಮಗ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ.",
                  "Nanna maga duddu koduttilla.",
                  "ಮಗ ದುಡ್ಡು ಕೊಡುತ್ತಿಲ್ಲ", "maga duddu koduttilla")
MEDICINE = _f("ಔಷಧಿಗೆ ದುಡ್ಡು ಬೇಕು.", "Aushadhige duddu beku.",
              "ಔಷಧಿಗೆ ದುಡ್ಡು ಬೇಕು", "aushadhige duddu beku")
SON_DEAD = _f("ನನ್ನ ಮಗ ತೀರಿಹೋದನು.", "Nanna maga teerihodanu.")
GRAND_WITH = _f("ನನ್ನ {age} ಮೊಮ್ಮಗ ನನ್ನ ಜೊತೆ ಇದ್ದಾನೆ.",
                "Nanna {age} mommaga nanna jothe iddane.",
                "ನನ್ನ {age} ಮೊಮ್ಮಗ", "nanna {age} mommaga")
GRAND_STAY = _f("ಮೊಮ್ಮಗ ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು.",
                "Mommaga nanna joteyalle irbeku.",
                "ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು", "nanna joteyalle irbeku")
GRAND_FEES = _f("ಅವನ ಶಾಲಾ ಫೀಸಿಗೆ ದುಡ್ಡು ಬೇಕು.",
                "Avana shala feesige duddu beku.",
                "ಶಾಲಾ ಫೀಸಿಗೆ ದುಡ್ಡು ಬೇಕು", "shala feesige duddu beku")
MONEY_NOT_WANT = _f("ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಡ.", "Tingalige duddu beda.",
                    "ತಿಂಗಳಿಗೆ ದುಡ್ಡು ಬೇಡ", "tingalige duddu beda")


# ---------------------------------------------------------------- custody helpers
def custody_sentences(kind, li, age):
    """Return (sentences, custody_span, child_span, age_span) for a custody ask.
    kind: dau | son | magu | plural | para1 | para2 | para3 (paraphrase)."""
    band, age_kn, age_rm = age
    a = age_kn if li == 0 else age_rm
    K = lambda kn, rm: (kn, rm)[li]
    if kind == "dau":
        return ([K("ನನ್ನ {a} ಮಗಳು ನನ್ನ ಜೊತೆ ಇರಬೇಕು.".format(a=a),
                  "Nanna {a} magalu nanna jothe irbeku.".format(a=a))],
                K("ನನ್ನ ಜೊತೆ ಇರಬೇಕು", "nanna jothe irbeku"),
                K("ನನ್ನ {a} ಮಗಳು".format(a=a), "nanna {a} magalu".format(a=a)),
                K("ನನ್ನ {a} ಮಗಳು".format(a=a), "nanna {a} magalu".format(a=a)))
    if kind == "son":
        return ([K("ನನ್ನ {a} ಮಗ ನನ್ನ ಬಳಿಯೇ ಇರಬೇಕು.".format(a=a),
                  "Nanna {a} maga nanna baliye irbeku.".format(a=a))],
                K("ನನ್ನ ಬಳಿಯೇ ಇರಬೇಕು", "nanna baliye irbeku"),
                K("ನನ್ನ {a} ಮಗ".format(a=a), "nanna {a} maga".format(a=a)),
                K("ನನ್ನ {a} ಮಗ".format(a=a), "nanna {a} maga".format(a=a)))
    if kind == "magu":
        s1 = K("ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು.", "Magu nanna joteyalle irbeku.")
        s2 = K("ಮಗುವಿಗೆ {a} ವರ್ಷ.".format(a=a), "Maguvige {a} varsha.".format(a=a))
        # child span is the whole first sentence (bare "ಮಗು" also prefixes
        # "ಮಗುವಿಗೆ", so it cannot be the span).
        return ([s1, s2], K("ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು", "nanna joteyalle irbeku"),
                K("ಮಗು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು", "Magu nanna joteyalle irbeku"),
                K("ಮಗುವಿಗೆ {a} ವರ್ಷ".format(a=a), "Maguvige {a} varsha".format(a=a)))
    if kind == "plural":
        s1 = K("ನನ್ನ ಮಕ್ಕಳು ನನ್ನ ಜೊತೆ ಇರಬೇಕು.",
               "Nanna makkalu nanna jothe irbeku.")
        s2 = K("ನನ್ನ ಮಕ್ಕಳಿಗೆ ಎಂಟು ಮತ್ತು ಹನ್ನೊಂದು ವರ್ಷ.",
               "Nanna makkalige entu mattu hannondu varsha.")
        return ([s1, s2], K("ನನ್ನ ಜೊತೆ ಇರಬೇಕು", "nanna jothe irbeku"),
                K("ನನ್ನ ಮಕ್ಕಳಿಗೆ ಎಂಟು ಮತ್ತು ಹನ್ನೊಂದು ವರ್ಷ",
                  "Nanna makkalige entu mattu hannondu varsha"),
                K("ನನ್ನ ಮಕ್ಕಳಿಗೆ ಎಂಟು ಮತ್ತು ಹನ್ನೊಂದು ವರ್ಷ",
                  "Nanna makkalige entu mattu hannondu varsha"))
    if kind == "para1":
        return ([K("ನನ್ನ {a} ಮಗಳು ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು.".format(a=a),
                  "Nanna {a} magalu nanna joteyalle irbeku.".format(a=a))],
                K("ನನ್ನ ಜೊತೆಯಲ್ಲೇ ಇರಬೇಕು", "nanna joteyalle irbeku"),
                K("ನನ್ನ {a} ಮಗಳು".format(a=a), "nanna {a} magalu".format(a=a)),
                K("ನನ್ನ {a} ಮಗಳು".format(a=a), "nanna {a} magalu".format(a=a)))
    if kind == "para2":
        s1 = K("ಮಗು ನನ್ನ ಬಳಿಯೇ ಬೆಳೆಯಬೇಕು.", "Magu nanna baliye beleyabeku.")
        s2 = K("ಮಗುವಿಗೆ {a} ವರ್ಷ.".format(a=a), "Maguvige {a} varsha.".format(a=a))
        return ([s1, s2], K("ನನ್ನ ಬಳಿಯೇ ಬೆಳೆಯಬೇಕು", "nanna baliye beleyabeku"),
                K("ಮಗು ನನ್ನ ಬಳಿಯೇ ಬೆಳೆಯಬೇಕು", "Magu nanna baliye beleyabeku"),
                K("ಮಗುವಿಗೆ {a} ವರ್ಷ".format(a=a), "Maguvige {a} varsha".format(a=a)))
    if kind == "para3":
        return ([K("ನನ್ನ {a} ಮಗಳು ಶಾಲೆಗೆ ನನ್ನ ಮನೆಯಿಂದಲೇ ಹೋಗಬೇಕು.".format(a=a),
                  "Nanna {a} magalu shalege nanna maneyindale hogabeku.".format(a=a))],
                K("ನನ್ನ ಮನೆಯಿಂದಲೇ ಹೋಗಬೇಕು", "nanna maneyindale hogabeku"),
                K("ನನ್ನ {a} ಮಗಳು".format(a=a), "nanna {a} magalu".format(a=a)),
                K("ನನ್ನ {a} ಮಗಳು".format(a=a), "nanna {a} magalu".format(a=a)))
    raise ValueError(kind)


def under_five_facts(text, span, person, band):
    """minor_child_under_five auto-bind semantics (P2): positive iff a
    minor_0_5 child exists, negative iff a minor child exists but none
    under five."""
    pol = "positive" if band == "minor_0_5" else "negative"
    return [bind(text, span, "minor_child_under_five", person, pol)]


CUSTODY_TRIPLE = ["gwa-1890", "hmga-1956-s6", "welfare-principle"]


def child_person(sex, age):
    band, _, _ = age
    return make_child(sex, band, f"{age[1]} old")


def lang_of(li):
    return "kn" if li == 0 else "kn_roman"


def city_sent(li, j):
    return CITY_SENT[li].format(city=CITIES[j % 8][li])


def closer(li, j):
    return pick(CLOSERS[(j // 8) % 4], li)


# ---------------------------------------------------------------- S1 (short, <=25 words)
def s1_residence(j, li):
    lang = lang_of(li)
    frag = LOCKOUTS[j % len(LOCKOUTS)]
    claim = RES_CLAIM[(j // 6) % len(RES_CLAIM)]
    dur = DURS[(j // 8) % len(DURS)][li]
    # (city j%8, dur (j//8)%6) jointly determine j -> unique text.
    text = " ".join([pick(frag, li), city_sent(li, j),
                     DUR_HOME[li].format(dur=dur), pick(claim, li)])
    actor = "P4" if frag is LOCKOUTS[3] else "P2"
    people = [wife(), husband()]
    if actor == "P4":
        people.append(person("P4", "mother_in_law", "mother_in_law",
                             "female", "adult", "lives in the shared household"))
    fspan = spanpick(frag, li)
    facts = [bind(text, fspan, "coercive_eviction_or_lockout", actor),
             bind(text, spanpick(claim, li), "residence_claim", "P1"),
             bind(text, fspan, "lockout_is_threat_only", actor, "negative")]
    return make_rec(lang, "residence_lockout", "s1-residence", text, people,
                    [], ["pwdva-17", "pwdva-19"], facts,
                    "residence after lockout",
                    "Return to the shared household after lockout.")


def s1_maintenance(j, li):
    lang = lang_of(li)
    dur = DURS[(j // 8) % len(DURS)][li]
    amt = AMTS[j % len(AMTS)][li]
    age = AGES[j % len(AGES)]
    v = j % 4
    cl = closer(li, j)
    if v == 0:
        text = " ".join([pick(MONEY_NO, li, dur=dur), city_sent(li, j),
                         pick(MONEY_WANT, li), cl])
        facts = [bind(text, spanpick(MONEY_NO, li, dur=dur), "money_fact", "P1"),
                 bind(text, spanpick(MONEY_WANT, li), "maintenance_asked", "P1")]
        people = [wife(), husband()]
    elif v == 1:
        text = " ".join([pick(MONEY_NONE, li, dur=dur),
                         pick(MONEY_WANT_AMT, li, amt=amt), city_sent(li, j), cl])
        facts = [bind(text, spanpick(MONEY_NONE, li, dur=dur), "money_fact", "P1"),
                 bind(text, spanpick(MONEY_WANT_AMT, li, amt=amt),
                      "maintenance_asked", "P1")]
        people = [wife(), husband()]
    elif v == 2:
        text = " ".join([pick(SCHOOL_FEES, li, age=age[li + 1]),
                         pick(CHILD_MONEY, li), city_sent(li, j), cl])
        cspan = ("ನನ್ನ {a} ಮಗನ".format(a=age[li + 1]),
                 "nanna {a} magana".format(a=age[li + 1]))[li]
        facts = [bind(text, spanpick(SCHOOL_FEES, li, age=age[li + 1]),
                      "school_fees_fact", "P3"),
                 bind(text, spanpick(CHILD_MONEY, li), "money_fact", "P1"),
                 bind(text, spanpick(CHILD_MONEY, li), "maintenance_asked", "P1"),
                 bind(text, spanpick(CHILD_MONEY, li),
                      "child_maintenance_only", "P1"),
                 bind(text, cspan, "child_fact", "P3"),
                 bind(text, cspan, "minor_child", "P3")]
        facts += under_five_facts(text, cspan, "P3", age[0])
        people = [wife(), husband(), child_person("male", age)]
    else:
        text = " ".join([pick(MONEY_NO, li, dur=dur),
                         pick(MONEY_WANT_AMT, li, amt=amt), city_sent(li, j), cl])
        facts = [bind(text, spanpick(MONEY_NO, li, dur=dur), "money_fact", "P1"),
                 bind(text, spanpick(MONEY_WANT_AMT, li, amt=amt),
                      "maintenance_asked", "P1")]
        people = [wife(), husband()]
    return make_rec(lang, "maintenance_enforcement", "s1-maintenance", text,
                    people, [], ["bnss-144"], facts,
                    "monthly maintenance",
                    "Monthly maintenance from the husband.")


def s1_custody(j, li):
    lang = lang_of(li)
    age = AGES[j % len(AGES)]
    kind = ["dau", "son", "magu", "plural"][j % 4]
    sents, cspan, chspan, aspan = custody_sentences(kind, li, age)
    text = " ".join(sents + [city_sent(li, j), closer(li, j)])
    if kind == "plural":
        people = [wife(), husband(),
                  person("P3", "child", "daughter", "female", "minor_6_12",
                         "8 years old, lives with P1"),
                  person("P4", "child", "son", "male", "minor_6_12",
                         "11 years old, lives with P1")]
        cperson, band = "P3", "minor_6_12"
    else:
        sex = "female" if kind in ("dau", "magu") else "male"
        people = [wife(), husband(), child_person(sex, age)]
        cperson, band = "P3", age[0]
    facts = [bind(text, cspan, "custody_claim", "P1"),
             bind(text, chspan, "child_fact", cperson),
             bind(text, chspan, "minor_child", cperson)]
    facts += under_five_facts(text, aspan, cperson, band)
    return make_rec(lang, "custody_welfare", "s1-custody", text, people, [],
                    CUSTODY_TRIPLE, facts, "custody of the child",
                    "Custody of the minor child.")


def s1_divorce(j, li):
    lang = lang_of(li)
    dur = DURS[j % len(DURS)][li]
    v = j % 5
    cl = closer(li, j)
    city = city_sent(li, j)
    enums = None
    act_flag = False
    if v == 0:
        text = " ".join([pick(DESERT, li, dur=dur), pick(DIV_WANT, li), city, cl])
        facts = [bind(text, spanpick(DIV_WANT, li), "divorce_asked", "P1")]
        sections = ["hma-13"]
    elif v == 1:
        text = " ".join([pick(CRUEL, li), pick(DIV_WANT, li), city, cl])
        facts = [bind(text, spanpick(DIV_WANT, li), "divorce_asked", "P1")]
        sections = ["hma-13"]
    elif v == 2:
        text = " ".join([pick(MUTUAL, li), city, cl])
        facts = [bind(text, spanpick(MUTUAL, li), "mutual_consent", "P1"),
                 bind(text, spanpick(DIV_WANT, li), "divorce_asked", "P1")]
        sections = ["hma-13b"]
    elif v == 3:
        text = " ".join([pick(SMA_MARR, li), pick(DESERT, li, dur=dur),
                         pick(DIV_WANT, li), city, cl])
        facts = [bind(text, spanpick(SMA_MARR, li),
                      "marriage_solemnized_under_sma", "P1"),
                 bind(text, spanpick(DIV_WANT, li), "divorce_asked", "P1")]
        sections = ["sma-27"]
        enums = {"governing_act": "sma"}
        act_flag = True
    else:
        text = " ".join([pick(HMA_MARR, li), pick(DESERT, li, dur=dur),
                         pick(DIV_WANT, li), city, cl])
        facts = [bind(text, spanpick(HMA_MARR, li),
                      "marriage_solemnized_under_hma", "P1"),
                 bind(text, spanpick(DIV_WANT, li), "divorce_asked", "P1")]
        sections = ["hma-13"]
        enums = {"governing_act": "hma"}
        act_flag = True
    return make_rec(lang, "divorce_stage", "s1-divorce", text,
                    [wife(), husband()], [], sections, facts,
                    "divorce", "Divorce from the husband.", enums=enums,
                    mentions_act=act_flag)


def s1_stridhan(j, li):
    lang = lang_of(li)
    gold = GOLDS[j % len(GOLDS)][li]
    v = j % 4
    cl = closer(li, j)
    city = city_sent(li, j)
    mil = person("P4", "mother_in_law", "mother_in_law", "female", "adult",
                 "holds P1's wedding gold")
    if v == 0:
        text = " ".join([pick(GOLD_WITH_MIL, li, gold=gold),
                         pick(DEMAND_REFUSED, li), city, cl])
        facts = [bind(text, spanpick(GOLD_WITH_MIL, li, gold=gold),
                      "stridhan_claim", "P1"),
                 bind(text, spanpick(DEMAND_REFUSED, li), "demand_made", "P1")]
        people = [wife(), husband(), mil]
    elif v == 1:
        text = " ".join([pick(GOLD_SOLD, li), pick(DEMAND_MADE, li), city, cl])
        facts = [bind(text, "ನನ್ನ ಮದುವೆಯ ಚಿನ್ನವನ್ನು" if li == 0
                      else "nanna maduveya chinnavannu",
                      "stridhan_claim", "P1"),
                 bind(text, spanpick(GOLD_SOLD, li),
                      "stridhan_sold_or_mortgaged", "P2"),
                 bind(text, spanpick(DEMAND_MADE, li), "demand_made", "P1")]
        people = [wife(), husband()]
    elif v == 2:
        text = " ".join([pick(GOLD_MORT, li), pick(DEMAND_MADE, li), city, cl])
        facts = [bind(text, "ನನ್ನ ಚಿನ್ನವನ್ನು" if li == 0 else "nanna chinnavannu",
                      "stridhan_claim", "P1"),
                 bind(text, spanpick(GOLD_MORT, li),
                      "stridhan_sold_or_mortgaged", "P2"),
                 bind(text, spanpick(DEMAND_MADE, li), "demand_made", "P1")]
        people = [wife(), husband()]
    else:
        text = " ".join([pick(GOLD_WITH_MIL, li, gold=gold),
                         pick(GOLD_BACK, li), city, cl])
        facts = [bind(text, spanpick(GOLD_WITH_MIL, li, gold=gold),
                      "stridhan_claim", "P1"),
                 bind(text, spanpick(GOLD_BACK, li), "demand_made", "P1")]
        people = [wife(), husband(), mil]
    return make_rec(lang, "joint_property_stridhan", "s1-stridhan", text,
                    people, [], ["bns-316"], facts,
                    "return of wedding gold",
                    "Return of the wedding gold held by the family.")


# ---------------------------------------------------------------- S2 (paraphrase, no legal keywords)
# Forbidden-word guard (checked again in the verifier): custody records must
# not contain ಕಸ್ಟಡಿ/custody/ಪಾಲನೆ; money records must not contain
# ಜೀವನಾಂಶ/maintenance; lockout records must not contain ನಿವಾಸ/residence.
def s2_custody(j, li):
    lang = lang_of(li)
    age = AGES[j % len(AGES)]
    kind = ["para1", "para2", "para3"][j % 3]
    sents, cspan, chspan, aspan = custody_sentences(kind, li, age)
    text = " ".join(sents + [city_sent(li, j), closer(li, j)])
    sex = "female" if kind in ("para1", "para3") else \
        ("female" if j % 2 == 0 else "male")
    people = [wife(), husband(), child_person(sex, age)]
    facts = [bind(text, cspan, "custody_claim", "P1"),
             bind(text, chspan, "child_fact", "P3"),
             bind(text, chspan, "minor_child", "P3")]
    facts += under_five_facts(text, aspan, "P3", age[0])
    return make_rec(lang, "custody_welfare", "s2-custody-para", text, people,
                    [], CUSTODY_TRIPLE, facts,
                    "child stays with the mother",
                    "The child should stay with the mother.")


def s2_money(j, li):
    lang = lang_of(li)
    amt = AMTS[j % len(AMTS)][li]
    v = j % 3
    cl = closer(li, j)
    city = city_sent(li, j)
    if v == 0:
        text = " ".join([pick(MONEY_PARA1, li), pick(MONEY_PARA2, li), city, cl])
        facts = [bind(text, spanpick(MONEY_PARA1, li), "money_fact", "P1"),
                 bind(text, spanpick(MONEY_PARA2, li), "maintenance_asked", "P1")]
    elif v == 1:
        text = " ".join([pick(MONEY_PARA3, li), pick(MONEY_PARA2, li), city, cl])
        facts = [bind(text, spanpick(MONEY_PARA3, li), "money_fact", "P1"),
                 bind(text, spanpick(MONEY_PARA2, li), "maintenance_asked", "P1")]
    else:
        text = " ".join([pick(MONEY_PARA3, li),
                         pick(MONEY_WANT_AMT, li, amt=amt), city, cl])
        facts = [bind(text, spanpick(MONEY_PARA3, li), "money_fact", "P1"),
                 bind(text, spanpick(MONEY_WANT_AMT, li, amt=amt),
                      "maintenance_asked", "P1")]
    return make_rec(lang, "maintenance_enforcement", "s2-money-para", text,
                    [wife(), husband()], [], ["bnss-144"], facts,
                    "money for household expenses",
                    "Money for household expenses every month.")


def s2_lockout(j, li):
    lang = lang_of(li)
    v = j % 3
    cl = closer(li, j)
    city = city_sent(li, j)
    if v == 0:
        text = " ".join([pick(LOCK_PARA, li), pick(GO_HOME_PARA, li), city, cl])
        fspan = spanpick(LOCK_PARA, li)
        threat = "negative"
    elif v == 1:
        text = " ".join([pick(THREAT_LOCK, li), pick(GO_HOME_PARA, li), city, cl])
        fspan = spanpick(THREAT_LOCK, li)
        threat = "positive"
    else:
        text = " ".join([pick(THREAT_LOCK2, li), pick(GO_HOME_PARA, li), city, cl])
        fspan = spanpick(THREAT_LOCK2, li)
        threat = "positive"
    facts = [bind(text, fspan, "coercive_eviction_or_lockout", "P2"),
             bind(text, spanpick(GO_HOME_PARA, li), "residence_claim", "P1"),
             bind(text, fspan, "lockout_is_threat_only", "P2", threat)]
    return make_rec(lang, "residence_lockout", "s2-lockout-para", text,
                    [wife(), husband()], [], ["pwdva-17", "pwdva-19"], facts,
                    "return to the house",
                    "Return to the house and live there.")


# ---------------------------------------------------------------- S3 (minimal pairs)
# V1 rule (schema pair_group): the two bound-fact maps differ in exactly ONE
# (fact_key, person_id) entry. Each pair below flips exactly one key.
def s3_pair(kind, j, li):
    lang = lang_of(li)
    pg = f"{lang}:knx-{kind}-{j:03d}"
    cl = closer(li, j)
    city = city_sent(li, j)
    if kind == "v":
        frag = LOCKOUTS[j % len(LOCKOUTS)]
        claim = RES_CLAIM[(j // 6) % len(RES_CLAIM)]
        actor = "P4" if frag is LOCKOUTS[3] else "P2"
        people = [wife(), husband()]
        if actor == "P4":
            people.append(person("P4", "mother_in_law", "mother_in_law",
                                 "female", "adult",
                                 "lives in the shared household"))
        fspan = spanpick(frag, li)
        base = [pick(frag, li), pick(PROT_WANT, li), pick(claim, li), city]
        out = []
        for member, (sent, pol, secs) in enumerate([
                (pick(BEATS, li), "positive",
                 ["pwdva-17", "pwdva-18", "pwdva-19"]),
                (pick(NEVER_BEATS, li), "negative", ["pwdva-17", "pwdva-19"])]):
            text = " ".join(base + [sent, cl])
            facts = [bind(text, fspan, "coercive_eviction_or_lockout", actor),
                     bind(text, spanpick(PROT_WANT, li), "protection_asked", "P1"),
                     bind(text, spanpick(claim, li), "residence_claim", "P1"),
                     bind(text, fspan, "lockout_is_threat_only", actor, "negative"),
                     bind(text, spanpick(BEATS if member == 0 else NEVER_BEATS, li),
                          "violence", "P2", pol)]
            out.append(make_rec(lang, "scope_negation_role", "s3-violence-pair",
                                text, people, [], secs, facts,
                                "protection after lockout",
                                "Protection and residence after lockout.",
                                pair_group=pg))
        return out
    if kind == "m":
        dur = DURS[j % len(DURS)][li]
        base = [pick(DESERT, li, dur=dur), pick(DIV_WANT, li), city]
        out = []
        for member, (frag, pol, secs) in enumerate([
                (MONEY_WANT, "positive", ["hma-13", "bnss-144"]),
                (MONEY_NOT_WANT, "negative", ["hma-13"])]):
            text = " ".join(base + [pick(frag, li), cl])
            facts = [bind(text, spanpick(DIV_WANT, li), "divorce_asked", "P1"),
                     bind(text, spanpick(frag, li), "maintenance_asked", "P1", pol)]
            out.append(make_rec(lang, "scope_negation_role", "s3-maint-pair",
                                text, [wife(), husband()], [], secs, facts,
                                "divorce and monthly money",
                                "Divorce, with or without monthly money.",
                                pair_group=pg))
        return out
    if kind == "d":
        gold = GOLDS[j % len(GOLDS)][li]
        mil = person("P4", "mother_in_law", "mother_in_law", "female", "adult",
                     "holds P1's wedding gold")
        people = [wife(), husband(), mil]
        base = [pick(GOLD_WITH_MIL, li, gold=gold), city]
        out = []
        for member, (frag, pol, secs) in enumerate([
                (DEMAND_REFUSED if j % 2 == 0 else DEMAND_MADE,
                 "positive", ["bns-316"]),
                (DEMAND_NOT, "negative", [])]):
            text = " ".join(base + [pick(frag, li), cl])
            facts = [bind(text, spanpick(GOLD_WITH_MIL, li, gold=gold),
                          "stridhan_claim", "P1"),
                     bind(text, spanpick(frag, li), "demand_made", "P1", pol)]
            out.append(make_rec(lang, "scope_negation_role", "s3-demand-pair",
                                text, people, [], secs, facts,
                                "return of wedding gold",
                                "Return of the wedding gold held by the family.",
                                pair_group=pg,
                                rejected=[] if secs else [
                                    ("bns-316",
                                     "Considered and rejected: no demand for "
                                     "the gold was made yet, so the criminal "
                                     "stridhan route does not apply.")]))
        return out
    raise ValueError(kind)


# ---------------------------------------------------------------- S4 (role reversal)
def s4_husband_restitution(j, li):
    lang = lang_of(li)
    dur = DURS[j % len(DURS)][li]
    text = " ".join([pick(WIFE_LEFT, li, dur=dur), pick(WIFE_BACK, li),
                     city_sent(li, j), closer(li, j)])
    facts = [bind(text, spanpick(WIFE_BACK, li), "restitution_asked", "P1")]
    people = [person("P1", "speaker_claimant", "husband", "male", "adult",
                     "does not earn" if j % 2 == 0 else "employed"),
              person("P2", "spouse", "wife", "female", "adult",
                     "left the shared household")]
    return make_rec(lang, "scope_negation_role", "s4-husband-restitution",
                    text, people, [], ["hma-9"], facts,
                    "wife should return home",
                    "The wife should return to the shared household.",
                    enums={"claimant_role": "spouse", "claimant_sex": "M"})


def s4_husband_maintenance(j, li):
    lang = lang_of(li)
    amt = AMTS[j % len(AMTS)][li]
    cl = closer(li, j)
    city = city_sent(li, j)
    if j % 2 == 0:
        text = " ".join([pick(HUSB_NO_JOB, li), pick(MONEY_WANT, li), city, cl])
        wspan = spanpick(MONEY_WANT, li)
    else:
        text = " ".join([pick(HUSB_NO_JOB, li),
                         pick(MONEY_WANT_AMT, li, amt=amt), city, cl])
        wspan = spanpick(MONEY_WANT_AMT, li, amt=amt)
    facts = [bind(text, wspan, "money_fact", "P1"),
             bind(text, wspan, "maintenance_asked", "P1")]
    people = [person("P1", "speaker_claimant", "husband", "male", "adult",
                     "does not earn"),
              person("P2", "spouse", "wife", "female", "adult",
                     "employed, earns salary")]
    return make_rec(lang, "scope_negation_role", "s4-husband-maintenance",
                    text, people, [], ["bnss-144"], facts,
                    "monthly maintenance from the wife",
                    "Monthly maintenance from the earning wife.",
                    enums={"claimant_role": "spouse", "claimant_sex": "M"})


def s4_father_custody(j, li):
    lang = lang_of(li)
    age = AGES[j % len(AGES)]
    a = age[li + 1]
    son_sent = ("ನನ್ನ {a} ಮಗ ನನ್ನ ಜೊತೆ ಇರಬೇಕು.".format(a=a),
                "Nanna {a} maga nanna jothe irbeku.".format(a=a))[li]
    text = " ".join([pick(WIFE_TOOK_SON, li, age=a), son_sent,
                     city_sent(li, j), closer(li, j)])
    cspan = ("ನನ್ನ {a} ಮಗನನ್ನು".format(a=a),
             "nanna {a} maganannu".format(a=a))[li]
    facts = [bind(text, cspan, "child_fact", "P3"),
             bind(text, cspan, "minor_child", "P3"),
             bind(text, ("ನನ್ನ ಜೊತೆ ಇರಬೇಕು", "nanna jothe irbeku")[li],
                  "custody_claim", "P1")]
    facts += under_five_facts(text, cspan, "P3", age[0])
    people = [person("P1", "speaker_claimant", "husband", "male", "adult",
                     "employed, earns salary"),
              person("P2", "spouse", "wife", "female", "adult",
                     "took the child to her parents' home"),
              child_person("male", age)]
    # NOTE (open convention): hmga-1956-s6 here follows the graph v4.4 custody
    # companion, which emits regardless of claimant role. Lane B RM-13 gold
    # differed — but that case was restitution + custody-inside-proceeding,
    # not a standalone custody ask.
    return make_rec(lang, "scope_negation_role", "s4-father-custody",
                    text, people, [], CUSTODY_TRIPLE, facts,
                    "custody of the son",
                    "Custody of the minor son.",
                    enums={"claimant_role": "spouse", "claimant_sex": "M"})


def s4_father_divorce(j, li):
    lang = lang_of(li)
    dur = DURS[j % len(DURS)][li]
    text = " ".join([pick(DESERT_WIFE, li, dur=dur), pick(DIV_WANT, li),
                     city_sent(li, j), closer(li, j)])
    facts = [bind(text, spanpick(DIV_WANT, li), "divorce_asked", "P1")]
    people = [person("P1", "speaker_claimant", "husband", "male", "adult",
                     "employed, earns salary"),
              person("P2", "spouse", "wife", "female", "adult",
                     "left the shared household")]
    return make_rec(lang, "scope_negation_role", "s4-father-divorce",
                    text, people, [], ["hma-13"], facts,
                    "divorce from the wife", "Divorce from the wife.",
                    enums={"claimant_role": "spouse", "claimant_sex": "M"})


def s4_parent_maintenance(j, li):
    lang = lang_of(li)
    page = PARENT_AGES[j % len(PARENT_AGES)][li]
    sex = "female" if j % 2 == 0 else "male"
    rel = "mother" if sex == "female" else "father"
    text = " ".join([pick(PARENT_OLD, li, page=page),
                     pick(SON_NO_MONEY, li), pick(MEDICINE, li),
                     city_sent(li, j), closer(li, j)])
    mspan = spanpick(MEDICINE, li)
    facts = [bind(text, mspan, "money_fact", "P1"),
             bind(text, mspan, "maintenance_asked", "P1")]
    people = [person("P1", "speaker_claimant", rel, sex, "senior",
                     f"aged {page}, infirm, no income"),
              person("P2", "son", "son", "male", "adult",
                     "employed, earns well")]
    return make_rec(lang, "scope_negation_role", "s4-parent-maintenance",
                    text, people, [], ["hama-20", "mwpsc-4"], facts,
                    "maintenance from the son",
                    "Maintenance from the earning son.",
                    enums={"claimant_role": "parent",
                           "claimant_sex": "F" if sex == "female" else "M"})


def s4_grandfather(j, li):
    lang = lang_of(li)
    age = AGES[j % len(AGES)]
    a = age[li + 1]
    text = " ".join([pick(SON_DEAD, li),
                     pick(GRAND_WITH, li, age=a),
                     pick(GRAND_STAY, li), pick(GRAND_FEES, li),
                     city_sent(li, j), closer(li, j)])
    gspan = ("ನನ್ನ {a} ಮೊಮ್ಮಗ".format(a=a),
             "nanna {a} mommaga".format(a=a))[li]
    facts = [bind(text, gspan, "child_fact", "P3"),
             bind(text, gspan, "minor_child", "P3"),
             bind(text, spanpick(GRAND_STAY, li), "custody_claim", "P1"),
             bind(text, spanpick(GRAND_FEES, li), "school_fees_fact", "P3"),
             bind(text, spanpick(GRAND_FEES, li), "money_fact", "P1")]
    facts += under_five_facts(text, gspan, "P3", age[0])
    people = [person("P1", "speaker_claimant", "grandfather", "male", "senior",
                     "aged, looks after the grandson"),
              person("P2", "son", "son", "male", "adult", "deceased"),
              person("P3", "grandchild", "grandson", "male", age[0],
                     f"{a} old, lives with P1")]
    # Lane B KN-04 convention: grandparent guardian + grandchild maintenance
    # -> [gwa-1890, bnss-144] (no hmga-1956-s6, no welfare-principle).
    return make_rec(lang, "scope_negation_role", "s4-grandfather-guardian",
                    text, people, [], ["gwa-1890", "bnss-144"], facts,
                    "grandson stays with the grandfather",
                    "The grandson stays with the grandfather.",
                    enums={"claimant_role": "other", "claimant_sex": "M"})


# ---------------------------------------------------------------- S5 (proceeding-mention)
def _proc(prid, ptype, status, forum, parties, notes):
    return {"proceeding_id": prid, "type": ptype, "status": status,
            "forum": forum, "parties": parties, "notes": notes}


def s5_pending_interim(j, li):
    lang = lang_of(li)
    dur = DURS[j % len(DURS)][li]
    text = " ".join([pick(PEND_HMA, li), pick(FILED_WHEN, li, dur=dur),
                     city_sent(li, j), pick(INTERIM, li), closer(li, j)])
    facts = [bind(text, spanpick(PEND_HMA, li), "proceeding_pending_hma",
                  "P1", "positive", "PR1"),
             bind(text, spanpick(INTERIM, li), "interim_asked",
                  "P1", "positive", "PR1"),
             bind(text, spanpick(INTERIM, li), "money_fact", "P1")]
    procs = [_proc("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
                   "Divorce case pending; interim maintenance asked inside it.")]
    # NOTE (open convention): interim ask inside a pending HMA proceeding ->
    # [hma-24] alone; no standalone bnss-144 ask is made in these texts.
    return make_rec(lang, "maintenance_enforcement", "s5-pending-interim",
                    text, [wife(), husband()], procs, ["hma-24"], facts,
                    "interim maintenance in the pending divorce",
                    "Interim maintenance while the divorce case is pending.",
                    proc_id="PR1")


def s5_pending_custody(j, li):
    lang = lang_of(li)
    age = AGES[j % len(AGES)]
    kind = "dau" if j % 2 == 0 else "son"
    sents, cspan, chspan, aspan = custody_sentences(kind, li, age)
    text = " ".join([pick(PEND_HMA, li)] + sents +
                    [city_sent(li, j), closer(li, j)])
    sex = "female" if kind == "dau" else "male"
    facts = [bind(text, spanpick(PEND_HMA, li), "proceeding_pending_hma",
                  "P1", "positive", "PR1"),
             bind(text, cspan, "custody_claim", "P1"),
             bind(text, chspan, "child_fact", "P3"),
             bind(text, chspan, "minor_child", "P3")]
    facts += under_five_facts(text, aspan, "P3", age[0])
    procs = [_proc("PR1", "divorce", "pending", "family_court", ["P1", "P2"],
                   "Divorce case pending; custody asked inside it.")]
    # Q-GWA-HMA26 convention (fix-p3): pending-HMA custody ->
    # [gwa-1890, hma-26].
    return make_rec(lang, "custody_welfare", "s5-pending-custody",
                    text, [wife(), husband(), child_person(sex, age)],
                    procs, ["gwa-1890", "hma-26"], facts,
                    "custody inside the pending divorce",
                    "Custody of the child inside the pending divorce case.",
                    proc_id="PR1")


def s5_filed_dv(j, li):
    lang = lang_of(li)
    threat = THREAT_BEAT if j % 2 == 0 else THREAT_KILL
    text = " ".join([pick(FILED_DV, li), pick(threat, li),
                     pick(PROT_WANT, li), city_sent(li, j), closer(li, j)])
    tspan = spanpick(threat, li)
    facts = [bind(text, spanpick(FILED_DV, li), "pending_dv_proceeding",
                  "P1", "positive", "PR1"),
             bind(text, tspan, "harm_verbal_emotional", "P2"),
             bind(text, tspan, "violence", "P2"),
             bind(text, spanpick(PROT_WANT, li), "protection_asked", "P1")]
    procs = [_proc("PR1", "domestic_violence", "pending", "magistrate_court",
                   ["P1", "P2"],
                   "Domestic violence case filed last month; threats continue.")]
    return make_rec(lang, "residence_lockout", "s5-filed-dv",
                    text, [wife(), husband()], procs, ["pwdva-18"], facts,
                    "protection while the DV case is pending",
                    "Protection while the domestic violence case is pending.",
                    proc_id="PR1")


def s5_order_arrears(j, li):
    lang = lang_of(li)
    amt = AMTS[j % len(AMTS)][li]
    udur = UDURS[j % len(UDURS)][li]
    text = " ".join([pick(ORDER_MADE, li, amt=amt),
                     pick(ORDER_UNPAID, li, udur=udur),
                     city_sent(li, j), closer(li, j)])
    facts = [bind(text, spanpick(ORDER_MADE, li, amt=amt),
                  "existing_order_enforcement", "P1", "positive", "PR1"),
             bind(text, spanpick(ORDER_UNPAID, li, udur=udur),
                  "money_fact", "P1")]
    procs = [_proc("PR1", "maintenance", "order_exists", "magistrate_court",
                   ["P1", "P2"],
                   "Maintenance order exists; nothing paid for months.")]
    return make_rec(lang, "maintenance_enforcement", "s5-order-arrears",
                    text, [wife(), husband()], procs, ["bnss-146"], facts,
                    "unpaid maintenance under an existing order",
                    "Arrears under the existing maintenance order.",
                    proc_id="PR1")


# ---------------------------------------------------------------- main
def main():
    recs = []
    # S1: 5 subclusters x 60 (30 kn / 30 kn_roman); j = per-language index
    for fn in (s1_residence, s1_maintenance, s1_custody, s1_divorce,
               s1_stridhan):
        for k in range(60):
            recs.append(fn(k // 2, k % 2))
    # S2: 3 subclusters x 50 (25 / 25)
    for fn in (s2_custody, s2_money, s2_lockout):
        for k in range(50):
            recs.append(fn(k // 2, k % 2))
    # S3: 50 pairs (V 20 / M 15 / D 15); kn/rm split alternates per kind
    for kind, n, start in (("v", 20, 0), ("m", 15, 0), ("d", 15, 1)):
        for j in range(n):
            li = (start + j) % 2
            recs.extend(s3_pair(kind, j, li))
    # S4: husband-rest 20 / husband-maint 10 / father-cust 20 /
    #     father-div 10 / parent-maint 20 / grandfather 20
    for fn, n in ((s4_husband_restitution, 20), (s4_husband_maintenance, 10),
                  (s4_father_custody, 20), (s4_father_divorce, 10),
                  (s4_parent_maintenance, 20), (s4_grandfather, 20)):
        for k in range(n):
            recs.append(fn(k // 2, k % 2))
    # S5: 4 subclusters x 25; alternate the starting language per subcluster
    # so the 13/12 split balances to 50/50 overall.
    for s, fn in enumerate((s5_pending_interim, s5_pending_custody,
                            s5_filed_dv, s5_order_arrears)):
        for k in range(25):
            recs.append(fn(k // 2, (k + s) % 2))

    assert len(recs) == 750, f"built {len(recs)}, expected 750"
    texts = [r["question_text"] for r in recs]
    assert len(set(texts)) == len(texts), "duplicate question_text found"
    # S1 word cap (<=25 words, whitespace split)
    s1 = [r for r in recs if r["scenario_family_id"].startswith("SF-KNX-s1-")]
    assert len(s1) == 300, len(s1)
    bad = [(r["id"], len(r["question_text"].split()))
           for r in s1 if len(r["question_text"].split()) > 25]
    assert not bad, f"S1 over 25 words: {bad[:5]}"
    # language balance
    by_lang = Counter(r["language"] for r in recs)
    assert by_lang == {"kn": 375, "kn_roman": 375}, by_lang
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(recs)} records to {OUT}")
    print("by language:", dict(by_lang))
    print("by family:", dict(Counter(r["scenario_family_id"] for r in recs)))
    print("S1 words: max", max(len(r["question_text"].split()) for r in s1),
          "min", min(len(r["question_text"].split()) for r in s1))


if __name__ == "__main__":
    main()

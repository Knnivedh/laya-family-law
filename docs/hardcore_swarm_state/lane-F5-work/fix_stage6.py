"""Lane F5 Stage 6 fixes (all measured on dev):
1. B "income of"/"given" flip bug (MNT-0041: B emitted money (speaker,
   denied) instead of supported): the mined short anchors are substrings
   of negated longer phrases ("have no income of my own", "has not
   given me any money") that live in B's MONEY RULE, not in its fact
   paraphrases, so the embedding map did not cover them. Fix: extend
   B_FACT_EMBEDDED with the money-rule longer phrases, AND drop the two
   redundant short anchors from B (the money rule covers those clauses
   precisely; A keeps them — A's embedding guard works there).
2. Custody exempt from B's specific-vs-default dedup: gold can hold TWO
   custody facts with different subjects (speaker's claim + spouse's
   counter-claim, CUS-0151); the rule dropped the speaker default.
"""
import re

P = "/home/hatch/workspace/laya-v71-work/scripts/ingest_v8.py"
s = open(P, encoding="utf-8").read()
orig = s

def rep(old, new, n=1):
    global s
    assert old in s, "NOT FOUND: %r" % old[:90]
    s = s.replace(old, new, n)

# --- 1a. extend B_FACT_EMBEDDED with money-rule longer phrases ---
rep('''B_FACT_EMBEDDED = _embedding_map(
    [(_norm_sentence(p).strip(), fk)
     for (p, fk, *_r) in B_FACT_PARAPHRASES])''',
    '''# Lane F5: also cover the money rule's longer phrases — mined short
# anchors ("income of", "given") sit inside them ("have no income of
# my own", "has not given me any money") and must not be flipped by
# the "no"/"not" inside the longer phrase.
B_FACT_EMBEDDED = _embedding_map(
    [(_norm_sentence(p).strip(), fk)
     for (p, fk, *_r) in B_FACT_PARAPHRASES]
    + [(_norm_sentence(p).strip(), "money_fact")
       for p in B_MONEY_HAVE_NONE]
    + [(_norm_sentence(p).strip(), "money_fact") for p in (
        "gives me no money", "gives me nothing",
        "has not given me any money", "gives no money")])''', 1)

# --- 1b. drop the two redundant short anchors from B ---
for pat in [r'    \("income of", "money_fact", "speaker", "speaker"\),\n',
            r'    \("given", "money_fact", "spouse", "speaker"\),\n']:
    m = re.search(pat, s)
    assert m, "not found: %s" % pat
    s = s.replace(m.group(0), "", 1)

# --- 2. custody exemption from spec-vs-default dedup ---
rep('''    facts = {f for f in facts
             if f not in default_facts
             or f[0] not in spec_by_key
             or (f[1], f[2]) in spec_by_key[f[0]]}''',
    '''    # Lane F5: custody_claim is exempt — gold can hold TWO custody
    # facts with different subjects (speaker's claim + spouse's
    # counter-claim, CUS-0151: "he says our daughter wants to live
    # with him"); the rule would drop the speaker's default.
    facts = {f for f in facts
             if f not in default_facts
             or f[0] not in spec_by_key
             or f[0] == "custody_claim"
             or (f[1], f[2]) in spec_by_key[f[0]]}''', 1)

open(P, "w", encoding="utf-8").write(s)
print("stage6 applied; changed:", s != orig)

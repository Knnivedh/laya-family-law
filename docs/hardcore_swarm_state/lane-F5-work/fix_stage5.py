"""Lane F5 Stage 5 fixes (all measured on dev):
1. B clause segmentation: same _segments() scoping as verifier A.
   "I do not want a divorce; I only want my daughter to remain with
   me" (CUS-0001) must not let the divorce negation deny the custody
   phrase — B emitted custody denied in 53 records.
2. Interim pk divorce -> None (A anchors, B fact paraphrases,
   B_SECTION_FACTS hma-24): the case in "money until the case ends" can
   be a restitution case (MNT-0022: gold money/interim pk=restitution,
   but the hardcoded divorce pk attested a second kind and broke the
   single-kind binding for money). The binding heuristic binds the
   interim to the single attested kind.
"""
import re, sys

sys.path.insert(0, "/home/hatch/workspace/laya-v71-work/scripts")
import ingest_v8 as ing

P = "/home/hatch/workspace/laya-v71-work/scripts/ingest_v8.py"
s = open(P, encoding="utf-8").read()
orig = s

def rep(old, new, n=1):
    global s
    assert old in s, "NOT FOUND: %r" % old[:90]
    s = s.replace(old, new, n)

# --- 1. B segmentation ---
rep('''    clauses = sentences(text)
    qflags, tp_cue = _sentence_quote_flags(text)
    default_facts = set()
    specific_facts = set()
    for ci, clause in enumerate(clauses):''',
    '''    # Lane F5: same segment scoping as verifier A — split each
    # sentence on em-dash/semicolon/"but" (_segments), so a negation in
    # one half cannot deny a phrase in the other half.
    sents = sentences(text)
    qflags, tp_cue = _sentence_quote_flags(text)
    clauses = [(seg, si) for si, sent in enumerate(sents)
               for seg in _segments(sent)]
    default_facts = set()
    specific_facts = set()
    for ci, (clause, si) in enumerate(clauses):''', 1)

# qflags[ci] -> qflags[si] inside verifier_b_extract only
start = s.index("def verifier_b_extract")
end = s.index("\ndef ", start + 10)
body = s[start:end]
assert "qflags[ci]" in body
body = body.replace("qflags[ci]", "qflags[si]")
s = s[:start] + body + s[end:]

# --- 2. interim pk divorce -> None ---
# Tuples may wrap across lines: regex over the table sections, key-aware.
def _clear_interim_pk(section_re, key_of):
    global s
    m = section_re.search(s)
    assert m, "section not found"
    seg = m.group(0)
    n = [0]
    # tuple pattern: ("phrase", "state", "subj", "about",\n? "divorce")
    pat = re.compile(r'\("([^"]+)",\s*"[^"]+",\s*"[^"]+",\s*"[^"]+",\s*"divorce"\)', re.S)
    def sub2(mt):
        ph = mt.group(1)
        # unescape \uXXXX for the key lookup
        ph_u = ph.encode("utf-8").decode("unicode_escape") if "\\u" in ph else ph
        if key_of(ph_u) == "interim_asked" or key_of(ph) == "interim_asked":
            n[0] += 1
            txt = mt.group(0)
            return txt[:txt.rfind('"divorce"')] + "None)"
        return mt.group(0)
    new_seg = pat.sub(sub2, seg)
    s = s[:m.start()] + new_seg + s[m.end():]
    return n[0]

n_a = _clear_interim_pk(
    re.compile(r"A_FACT_ANCHORS = \[.*?\n\]\n# Anchor -> fact_key\.", re.S),
    lambda ph: ing.A_ANCHOR_FACT.get(ph))
n_b = _clear_interim_pk(
    re.compile(r"B_FACT_PARAPHRASES = \[.*?\n\]\n", re.S),
    lambda ph: dict((ing._norm_sentence(p).strip(), fk)
                    for (p, fk, *_r) in ing.B_FACT_PARAPHRASES).get(
                        ing._norm_sentence(ph).strip()))
rep('''    "hma-24": [("interim_asked", "supported", "speaker", "spouse",
                "divorce")],''',
    '''    "hma-24": [("interim_asked", "supported", "speaker", "spouse",
                None)],
    # Lane F5: pk None (was "divorce") — the case in an interim ask can
    # be a restitution case; the binding heuristic binds it to the
    # single attested kind.''', 1)

open(P, "w", encoding="utf-8").write(s)
print("stage5 applied; A interim pk cleared:", n_a, " B interim pk cleared:", n_b,
      "changed:", s != orig)

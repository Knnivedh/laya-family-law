"""Lane F5 Stage 10: B money-rule fixes (measured).

1. In-law payer detection missed father-in-law: B's money rule fires
   (spouse) on 'My father-in-law gives me nothing' (MNT-0121 family,
   10 records) because its in-law markers only cover mother-in-law.
   The fact paraphrase fires (in_law) correctly, so B emits both.
   Add father-in-law (EN + KN 'mava'/'maava' script+roman) and the
   Kannada-script mother-in-law 'atte'.
2. KN interim skip: B's money rule fired a money_fact on interim-ask
   clauses ('case nadeyuvaga nanage duddu beku' / 'ಕೇಸ್ ನಡೆಯುವಾಗ ನನಗೆ ದುಡ್ಡು ಬೇಕು', DIV-1205 family, 58 records) where
   gold has ONLY interim_asked (no money_fact). The EN case-scoped
   skip ('during the case'/'until the case ends') does not match KN.
   Add 'ಕೇಸ್ ನಡೆಯುವಾಗ' / 'case nadeyuvaga' to the skip.
"""
P = "/home/hatch/workspace/laya-v71-work/scripts/ingest_v8.py"
s = open(P, encoding="utf-8").read()
orig = s

def rep(old, new, n=1):
    global s
    assert old in s, "NOT FOUND: %r" % old[:90]
    s = s.replace(old, new, n)

rep('''        if " during the case " in nc or " until the case ends " in nc:
            pass  # case-scoped money talk: interim, not money_fact''',
    '''        if " during the case " in nc or " until the case ends " in nc \\
                or " ಕೇಸ್ ನಡೆಯುವಾಗ " in nc or " case nadeyuvaga " in nc:
            pass  # case-scoped money talk: interim, not money_fact''', 1)

rep('''            elif any(m in nc for m in ("mother-in-law", "mother in law",
                                       "atte")):
                subj = "in_law"''',
    '''            elif any(m in nc for m in ("mother-in-law", "mother in law",
                                       "father-in-law", "father in law",
                                       "atte", " mava ", " ಮಾವ ",
                                       " ಅತ್ತೆ ")):
                subj = "in_law"''', 1)

open(P, "w", encoding="utf-8").write(s)
print("stage10 applied; changed:", s != orig)

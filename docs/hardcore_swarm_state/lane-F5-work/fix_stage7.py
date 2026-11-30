"""Lane F5 Stage 7: money binding convention + proceeding pk fixes.

Measured money convention (dev, 1,020 supported money facts):
- kinds={maintenance} -> ALL supported money binds maintenance (81/81).
- interim fact present -> money binds the single attested kind
  (divorce 18, restitution 5).
- arrears phrasing -> money binds maintenance (18/18).
- being_filed divorce (supported) with NO proceeding_pending divorce
  -> money binds maintenance (29/29, RES-0142 family: a divorce case
  was STARTED but the money ask is standalone maintenance).
- otherwise unbound (808 correct; 61 KN no-signal divorce + 63
  speaker-maintenance-in-none-mode are textually unfixable residuals).
- denied money is ALWAYS unbound in gold (221/221).

Also:
- "still pending in the family court" (no kind named) pk divorce -> None
  in A anchors and B proceeding paraphrases: it fired in restitution
  cases (MNT-0022/24/26) and attested a phantom divorce kind.
- "there is no court order yet" pk -> maintenance (A anchor + B denied
  phrase, new optional 6th element): gold existing_order and money in
  those 5 records bind maintenance.
"""
import re

P = "/home/hatch/workspace/laya-v71-work/scripts/ingest_v8.py"
s = open(P, encoding="utf-8").read()
orig = s

def rep(old, new, n=1):
    global s
    assert old in s, "NOT FOUND: %r" % old[:90]
    s = s.replace(old, new, n)

# --- 1. _money_mode helper + _bind_proceeding_kind money branch ---
rep('''def _bind_proceeding_kind(facts, proceeding_child_ref, lang=None):''',
    '''_MONEY_ARREARS = ("paid nothing", "has not paid", "arrears",
                  "not paid for")


def _money_mode(text_norm, facts):
    """Money-binding mode (Lane F5, measured convention): 'interim'
    when an interim_asked fact is present; 'maintenance' when arrears
    are mentioned or a divorce case was STARTED (being_filed) with no
    pending divorce case; else None (money stays unbound)."""
    if any(f[0] == "interim_asked" for f in facts):
        return "interim"
    if any(m in text_norm for m in _MONEY_ARREARS):
        return "maintenance"
    if any(f[0] == "being_filed" and f[3] == "divorce"
           and f[4] == "supported" for f in facts) \\
            and not any(f[0] == "proceeding_pending_hma"
                        and f[3] == "divorce" for f in facts):
        return "maintenance"
    return None


def _bind_proceeding_kind(facts, proceeding_child_ref, lang=None,
                          money_mode=None):''', 1)

rep('''    kinds = {pk for (_k, _s, _a, pk, _st, _pol) in facts if pk is not None}
    if len(kinds) != 1:
        return facts
    pk = next(iter(kinds))''',
    '''    kinds = {pk for (_k, _s, _a, pk, _st, _pol) in facts if pk is not None}
    # Lane F5: money_fact has its own binding convention (see _money_mode).
    # kinds={maintenance} binds all supported money to maintenance;
    # interim binds money to the single attested kind; the maintenance
    # mode binds money to maintenance even with no/other kind attested.
    # Denied money is always unbound in gold.
    money_pk = None
    if len(kinds) == 1 and next(iter(kinds)) == "maintenance":
        money_pk = "maintenance"
    elif money_mode == "interim" and len(kinds) == 1:
        money_pk = next(iter(kinds))
    elif money_mode == "maintenance":
        money_pk = "maintenance"
    if len(kinds) != 1:
        if money_pk is None:
            return facts
        pk = None
    else:
        pk = next(iter(kinds))''', 1)

rep('''    bound = set()
    for (k, su, ab, p, st, pol) in facts:
        if p is not None:
            bound.add((k, su, ab, p, st, pol))
        elif k == "child_fact":''',
    '''    bound = set()
    for (k, su, ab, p, st, pol) in facts:
        if p is not None:
            bound.add((k, su, ab, p, st, pol))
        elif k == "money_fact" and st == "supported":
            bound.add((k, su, ab, money_pk, st, pol))
        elif k == "child_fact":''', 1)

# --- 2. call sites: compute money_mode from text + facts ---
rep('''    # Single-proceeding binding (Lane F5): only (fact_key, kind) pairs
    # gold binds; child_fact never binds; minor_child binds only when
    # the proceeding-mention sentence also names the child.
    facts = _bind_proceeding_kind(facts, proceeding_child_ref, lang)''',
    '''    # Single-proceeding binding (Lane F5): only (fact_key, kind) pairs
    # gold binds; child_fact never binds; minor_child binds only when
    # the proceeding-mention sentence also names the child.
    facts = _bind_proceeding_kind(
        facts, proceeding_child_ref, lang,
        _money_mode(_norm_sentence(text), facts))''', 1)

rep('''    # Single-proceeding binding (Lane F5, same rule as verifier A).
    facts = _bind_proceeding_kind(facts, proceeding_child_ref, lang)''',
    '''    # Single-proceeding binding (Lane F5, same rule as verifier A).
    facts = _bind_proceeding_kind(
        facts, proceeding_child_ref, lang,
        _money_mode(text_norm, facts))''', 1)

# --- 3. "still pending in the family court" pk divorce -> None (A) ---
rep('''    ("still pending in the family court", "supported", "speaker", "spouse", "divorce"),''',
    '''    ("still pending in the family court", "supported", "speaker", "spouse", None),''', 1)

# --- 4. "there is no court order yet" pk -> maintenance (A) ---
rep('''    ("there is no court order yet", "denied", "spouse", "speaker", None),''',
    '''    ("there is no court order yet", "denied", "spouse", "speaker", "maintenance"),''', 1)

# --- 5. "still pending in the family court" pk divorce -> None (B) ---
rep('''    ("still pending in the family court", "proceeding_pending_hma",
     "supported", "speaker", "spouse", "divorce"),''',
    '''    ("still pending in the family court", "proceeding_pending_hma",
     "supported", "speaker", "spouse", None),''', 1)

# --- 6. B denied phrases: optional 6th element (pk); set it for the order phrase ---
rep('''    ("there is no court order yet", "existing_order_enforcement", "denied",
     "spouse", "speaker"),''',
    '''    ("there is no court order yet", "existing_order_enforcement", "denied",
     "spouse", "speaker", "maintenance"),''', 1)

rep('''        for phrase, fk, st, subj, about in B_DENIED_PHRASES:
            if (" " + _norm_sentence(phrase).strip() + " ") in nc:
                if qflags[si] and tp_cue:
                    subj = "third_party"
                dpol = pol if pol != "asserted" else "denied"
                t = (fk, subj, about, None, st, dpol)''',
    '''        for phrase, fk, st, subj, about, *rest in B_DENIED_PHRASES:
            if (" " + _norm_sentence(phrase).strip() + " ") in nc:
                if qflags[si] and tp_cue:
                    subj = "third_party"
                dpol = pol if pol != "asserted" else "denied"
                t = (fk, subj, about,
                     rest[0] if rest else None, st, dpol)''', 1)

open(P, "w", encoding="utf-8").write(s)
print("stage7 applied; changed:", s != orig)

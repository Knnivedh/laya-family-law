"""Lane F5 Stage 9: simplify the money rule (Stage 7/8 over-restricted).

Stage 8 diagnosis: the 61 'pp-divorce' records are actually KN
DIV-1135-family records where the divorce is COMPLETED (decree:
'vIchchedana mugidide') — no pending fact exists, and the decree
anchor attests divorce. Pre-Stage-7 the generic heuristic bound their
money to divorce correctly; Stage 7's mode-gating unbound them.

Correct rule (measured): money binds to the single attested kind,
EXCEPT being_filed-only divorce -> maintenance (29/29) and arrears
-> maintenance (18/18). kinds={maintenance} -> maintenance (81/81).
So _money_mode only detects the maintenance override; the binding
defaults to the single kind.
"""
P = "/home/hatch/workspace/laya-v71-work/scripts/ingest_v8.py"
s = open(P, encoding="utf-8").read()
orig = s

def rep(old, new, n=1):
    global s
    assert old in s, "NOT FOUND: %r" % old[:90]
    s = s.replace(old, new, n)

rep('''def _money_mode(text_norm, facts):
    """Money-binding mode (Lane F5, measured convention): 'pending'
    when a proceeding_pending fact with a kind exists (an ONGOING case
    owns the money ask: divorce 79/79, restitution 5/5); 'interim'
    when an interim_asked fact is present; 'maintenance' when arrears
    are mentioned or a divorce case was only STARTED (being_filed)
    with no pending divorce case; else None (money stays unbound)."""
    if any(f[0] == "proceeding_pending_hma" and f[3] is not None
           for f in facts):
        return "pending"
    if any(f[0] == "interim_asked" for f in facts):
        return "interim"
    if any(m in text_norm for m in _MONEY_ARREARS):
        return "maintenance"
    if any(f[0] == "being_filed" and f[3] == "divorce"
           and f[4] == "supported" for f in facts) \\
            and not any(f[0] == "proceeding_pending_hma"
                        and f[3] == "divorce" for f in facts):
        return "maintenance"
    return None''',
    '''def _money_mode(text_norm, facts):
    """Money-binding override (Lane F5, measured convention): returns
    'maintenance' when arrears are mentioned, or when a divorce case
    was only STARTED (being_filed, supported) with no pending divorce
    case — the money ask is standalone maintenance then (29/29).
    Otherwise None: money binds to the single attested kind (the
    generic rule), which covers ongoing-pending divorce (79/79),
    completed-decree divorce (61 KN), and restitution (5/5)."""
    if any(m in text_norm for m in _MONEY_ARREARS):
        return "maintenance"
    if any(f[0] == "being_filed" and f[3] == "divorce"
           and f[4] == "supported" for f in facts) \\
            and not any(f[0] == "proceeding_pending_hma"
                        and f[3] == "divorce" for f in facts):
        return "maintenance"
    return None''', 1)

rep('''    money_pk = None
    pp_kinds = {f[3] for f in facts
                if f[0] == "proceeding_pending_hma" and f[3] is not None}
    if len(kinds) == 1 and next(iter(kinds)) == "maintenance":
        money_pk = "maintenance"
    elif money_mode == "pending" and len(pp_kinds) == 1:
        money_pk = next(iter(pp_kinds))
    elif money_mode == "interim" and len(kinds) == 1:
        money_pk = next(iter(kinds))
    elif money_mode == "maintenance":
        money_pk = "maintenance"''',
    '''    money_pk = None
    if len(kinds) == 1:
        k1 = next(iter(kinds))
        money_pk = "maintenance" if (
            k1 == "maintenance" or money_mode == "maintenance") else k1
    elif money_mode == "maintenance":
        money_pk = "maintenance"''', 1)

open(P, "w", encoding="utf-8").write(s)
print("stage9 applied; changed:", s != orig)

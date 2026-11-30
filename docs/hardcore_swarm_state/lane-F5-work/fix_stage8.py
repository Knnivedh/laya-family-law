"""Lane F5 Stage 8: fix the Stage 7 money regression.

Diagnosis: Stage 7's money rule bound money only in interim/arrears/
bf-div modes, but the real discriminator is PENDING vs FILED:
- proceeding_pending divorce (ongoing) + money -> divorce (79/79:
  18 interim + 61 no-interim). Stage 7 unbound the 61.
- being_filed divorce only (just started) + money -> maintenance (29).
So money_mode gains 'pending': bind money to the pending
proceeding's kind. Interim mode stays as a fallback.

Also: the mined single-word 'restitution' proceeding anchor was
dropped by the cov>=8 filter (cov 5), so MNT-0022-family records had
NO restitution attestation at all (all three facts unbound). Add the
specific multi-word restitution-pending anchors (A + B).
"""
import re

P = "/home/hatch/workspace/laya-v71-work/scripts/ingest_v8.py"
s = open(P, encoding="utf-8").read()
orig = s

def rep(old, new, n=1):
    global s
    assert old in s, "NOT FOUND: %r" % old[:90]
    s = s.replace(old, new, n)

# --- 1. _money_mode: add 'pending' (highest priority) ---
rep('''def _money_mode(text_norm, facts):
    """Money-binding mode (Lane F5, measured convention): 'interim'
    when an interim_asked fact is present; 'maintenance' when arrears
    are mentioned or a divorce case was STARTED (being_filed) with no
    pending divorce case; else None (money stays unbound)."""
    if any(f[0] == "interim_asked" for f in facts):
        return "interim"''',
    '''def _money_mode(text_norm, facts):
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
        return "interim"''', 1)

# --- 2. _bind_proceeding_kind: pending branch ---
rep('''    money_pk = None
    if len(kinds) == 1 and next(iter(kinds)) == "maintenance":
        money_pk = "maintenance"
    elif money_mode == "interim" and len(kinds) == 1:
        money_pk = next(iter(kinds))
    elif money_mode == "maintenance":
        money_pk = "maintenance"''',
    '''    money_pk = None
    pp_kinds = {f[3] for f in facts
                if f[0] == "proceeding_pending_hma" and f[3] is not None}
    if len(kinds) == 1 and next(iter(kinds)) == "maintenance":
        money_pk = "maintenance"
    elif money_mode == "pending" and len(pp_kinds) == 1:
        money_pk = next(iter(pp_kinds))
    elif money_mode == "interim" and len(kinds) == 1:
        money_pk = next(iter(kinds))
    elif money_mode == "maintenance":
        money_pk = "maintenance"''', 1)

# --- 3. restitution-pending anchors (A) ---
rep('''    ("still pending in the family court", "supported", "speaker", "spouse", None),''',
    '''    ("still pending in the family court", "supported", "speaker", "spouse", None),
    ("restitution case is still pending", "supported", "speaker", "spouse",
     "restitution"),
    ("my restitution case is still pending", "supported", "speaker",
     "spouse", "restitution"),
    ("restitution case is still pending in the family court", "supported",
     "speaker", "spouse", "restitution"),''', 1)

rep('''    "still pending in the family court": "proceeding_pending_hma",''',
    '''    "still pending in the family court": "proceeding_pending_hma",
    "restitution case is still pending": "proceeding_pending_hma",
    "my restitution case is still pending": "proceeding_pending_hma",
    "restitution case is still pending in the family court":
        "proceeding_pending_hma",''', 1)

# --- 4. restitution-pending paraphrases (B) ---
rep('''    ("still pending in the family court", "proceeding_pending_hma",
     "supported", "speaker", "spouse", None),''',
    '''    ("still pending in the family court", "proceeding_pending_hma",
     "supported", "speaker", "spouse", None),
    ("restitution case is still pending", "proceeding_pending_hma",
     "supported", "speaker", "spouse", "restitution"),
    ("my restitution case is still pending", "proceeding_pending_hma",
     "supported", "speaker", "spouse", "restitution"),
    ("restitution case is still pending in the family court",
     "proceeding_pending_hma", "supported", "speaker", "spouse",
     "restitution"),''', 1)

open(P, "w", encoding="utf-8").write(s)
print("stage8 applied; changed:", s != orig)

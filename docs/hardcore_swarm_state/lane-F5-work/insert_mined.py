"""Insert mined n-gram anchors (A + B). Usage:
  python3 insert_mined.py mined_anchors.json "Stage 3"
  python3 insert_mined.py mined_anchors_r2.json "Stage 5 round 2"
"""
import json, sys
from collections import defaultdict

sys.path.insert(0, "/home/hatch/workspace/laya-v71-work/scripts")
import ingest_v8 as ing

INFILE = sys.argv[1] if len(sys.argv) > 1 else "mined_anchors.json"
TAG = sys.argv[2] if len(sys.argv) > 2 else "Stage 3"
P = "/home/hatch/workspace/laya-v71-work/scripts/ingest_v8.py"
s = open(P, encoding="utf-8").read()
kept = json.load(open("/home/hatch/workspace/laya-v71-work/docs/hardcore_swarm_state/lane-F5-work/" + INFILE))

ABOUT = {"custody_claim": "child", "divorce_asked": "spouse",
         "mutual_consent": "spouse", "restitution_asked": "spouse",
         "judicial_separation_only": "spouse"}
PROCEEDING_KEYS = {"being_filed", "proceeding_pending_hma", "decree"}

kept = [a for a in kept if not (len(a["ngram"].split()) == 1 and a["cov"] < 8)]
print("after cov filter:", len(kept))

by_ng = defaultdict(list)
for a in kept:
    by_ng[a["ngram"]].append(a)
cov_by_kt = defaultdict(set)
for a in kept:
    cov_by_kt[(a["key"], a["subj"], a["state"], a["pol"])] |= set(a["good"])
resolved = []
n_collision = 0
for ng, lst in by_ng.items():
    if len(lst) == 1:
        resolved.append(lst[0])
        continue
    n_collision += 1
    best, best_loss = None, -1
    for a in lst:
        kt = (a["key"], a["subj"], a["state"], a["pol"])
        others = set()
        for b in kept:
            if b is a or b["ngram"] == ng:
                continue
            if (b["key"], b["subj"], b["state"], b["pol"]) == kt:
                others |= set(b["good"])
        loss = len(set(a["good"]) - others)
        if loss > best_loss:
            best, best_loss = a, loss
    resolved.append(best)
print("collisions resolved:", n_collision, "-> kept:", len(resolved))

existing_a = set(ing.A_ANCHOR_FACT)
existing_b = {ing._norm_sentence(p).strip()
              for (p, fk, *_r) in ing.B_FACT_PARAPHRASES}
existing_b_den = {ing._norm_sentence(p).strip()
                  for (p, *_r) in ing.B_DENIED_PHRASES}
existing_b_proc = {ing._norm_sentence(p).strip()
                   for (p, *_r) in ing.B_PROCEEDING_PARAPHRASES}
final = []
for a in resolved:
    ng = ing._norm_sentence(a["ngram"]).strip()
    if ng in existing_a:
        continue
    final.append(a)
print("new anchors to insert:", len(final))

a_lines, a_map, b_fact, b_den, b_proc = [], [], [], [], []
for a in final:
    ng = ing._norm_sentence(a["ngram"]).strip()
    key, st, subj, pk = a["key"], a["state"], a["subj"], a["pk"]
    about = ABOUT.get(key, "speaker")
    pk_s = '"%s"' % pk if pk else "None"
    a_lines.append('    ("%s", "%s", "%s", "%s", %s),' % (ng, st, subj, about, pk_s))
    a_map.append('    "%s": "%s",' % (ng, key))
    if key in PROCEEDING_KEYS:
        if ng not in existing_b_proc:
            b_proc.append('    ("%s", "%s", "%s", "%s", "%s", %s),' % (
                ng, key, st, subj, about, pk_s))
    elif st == "denied":
        if ng not in existing_b_den:
            b_den.append('    ("%s", "%s", "denied", "%s", "%s"),' % (
                ng, key, subj, about))
    else:
        if ng not in existing_b:
            if pk:
                b_fact.append('    ("%s", "%s", "%s", "%s", "%s"),' % (
                    ng, key, subj, about, pk))
            else:
                b_fact.append('    ("%s", "%s", "%s", "%s"),' % (
                    ng, key, subj, about))

marker = "]\n# Anchor -> fact_key."
assert marker in s
block = "    # ---- Lane F5 %s (mined n-grams, precision >= 0.95 on dev) ----\n" % TAG + "\n".join(a_lines) + "\n"
s = s.replace(marker, block + marker, 1)
marker2 = '    "hits": "violence",\n}'
assert marker2 in s
s = s.replace(marker2, "\n".join(a_map) + "\n" + marker2, 1)

anchor_b = '''    ("separation without divorce", "judicial_separation_only", "speaker", "spouse"),
'''
assert anchor_b in s
s = s.replace(anchor_b, anchor_b + "    # ---- Lane F5 %s (mined n-grams) ----\n" % TAG + "\n".join(b_fact) + "\n", 1)

anchor_d = '''    ("there is no court order yet", "existing_order_enforcement", "denied",
     "spouse", "speaker", "maintenance"),
'''
assert anchor_d in s
s = s.replace(anchor_d, anchor_d + "    # ---- Lane F5 %s (mined denied n-grams) ----\n" % TAG + "\n".join(b_den) + "\n", 1)

anchor_p = '''    ("divorce decree was passed", "decree", "supported", "speaker",
     "spouse", None),
'''
assert anchor_p in s
s = s.replace(anchor_p, anchor_p + "    # ---- Lane F5 %s (mined proceeding n-grams) ----\n" % TAG + "\n".join(b_proc) + "\n", 1)

open(P, "w", encoding="utf-8").write(s)
print("inserted: A=%d B_fact=%d B_denied=%d B_proc=%d"
      % (len(a_lines), len(b_fact), len(b_den), len(b_proc)))

"""Lane F5 Stage 3/5: mine word n-gram anchors from missed gold spans (dev only).

For each gold fact missed by verifier A, take its span text (matched by
subject role, not just key), generate word n-grams (n=1..4), and keep
n-grams whose occurrences in dev text predict the exact gold tuple
(key, subject, pk, state, polarity) with precision >= 0.95 and coverage
>= 5 (>= 3 for rare keys). Greedy minimal covering per (key, tuple).
Emits A anchors + B fact paraphrases (same precision gate).
"""
import json, sys
from collections import Counter, defaultdict

sys.path.insert(0, "/home/hatch/workspace/laya-v71-work/scripts")
import ingest_v8 as ing
GD = ing.load_graph_json(ing.DEFAULT_GRAPH)

ROOT = "/home/hatch/workspace/laya-v71-work"
WORK = ROOT + "/docs/hardcore_swarm_state/lane-F5-work"
recs = [json.loads(l) for l in open(ROOT + "/data/synthetic_v8/merged_post_f4.jsonl", encoding="utf-8")]
sample_ids = set(json.load(open(ROOT + "/docs/hardcore_swarm_state/lane-F5-sample-ids.json"))["ids"])
dev = [r for r in recs if r["id"] not in sample_ids]

norm_texts = []
gold_by_key = []
missed = []
ngram_index = defaultdict(set)

for ri, r in enumerate(dev):
    n = ing.normalize_record(r, "canonical")
    nt = " " + ing._norm_sentence(n["text"]) + " "
    norm_texts.append(nt)
    g = defaultdict(set)
    for t in ing._project_facts(ing.active_facts(n), False):
        g[t[0]].add(t[1:])
    gold_by_key.append(dict(g))
    tgt = ing._project_facts(ing.active_facts(n), False)
    ext = ing._project_facts(ing.verifier_b_extract(n["text"], GD, n.get("lang"))["facts"], False)
    toks = nt.split()
    for nn in (1, 2, 3, 4):
        for i in range(len(toks) - nn + 1):
            ngram_index[" ".join(toks[i:i + nn])].add(ri)
    role_of = {p["person_id"]: p["role"] for p in r["people"]}
    for t in tgt - ext:
        key, subj, pk, state, pol = t
        gold_pol = {"asserted": "positive", "denied": "negative"}.get(pol)
        if gold_pol is None:
            continue
        span = None
        for f in r["facts"]:
            if f["fact_key"] == key and f["polarity"] == gold_pol \
                    and role_of.get(f.get("person_id")) == subj \
                    and f.get("span_text"):
                span = f["span_text"]
                break
        if span is None:
            for f in r["facts"]:
                if f["fact_key"] == key and f["polarity"] == gold_pol \
                        and f.get("span_text"):
                    span = f["span_text"]
                    break
        if not span:
            continue
        missed.append((ri, key, t, ing._norm_sentence(span)))

print("missed gold facts with spans:", len(missed))

NEG_WORDS = {"ಇಲ್ಲ", "ಬೇಡ", "not", "never", "don't", "does", "do", "cannot",
             "no", "neither", "will", "would"}
PROCEEDING_KEYS = {"being_filed", "proceeding_pending_hma", "decree",
                   "interim_asked", "existing_order_enforcement"}

cand = defaultdict(set)
for ri, key, t, span_norm in missed:
    toks = span_norm.split()
    for nn in (1, 2, 3, 4):
        for i in range(len(toks) - nn + 1):
            cand[(key, t)].add(" ".join(toks[i:i + nn]))

existing_a = dict(ing.A_ANCHOR_FACT)
existing_b = {ing._norm_sentence(p).strip(): fk for (p, fk, *_r) in ing.B_FACT_PARAPHRASES}

total_missed_by_key = Counter(k for (_ri, k, _t, _s) in missed)

accepted = []
for (key, t), ngrams in cand.items():
    subj, pk, state, pol = t[1], t[2], t[3], t[4]
    min_cov = 3 if total_missed_by_key[key] < 20 else 5
    for ng in ngrams:
        words = ng.split()
        if state == "supported" and any(w in NEG_WORDS for w in words):
            continue
        if len(ng) < 3:
            continue
        occ = ngram_index.get(ng, set())
        if len(occ) < min_cov:
            continue
        good = {ri for ri in occ if t[1:] in gold_by_key[ri].get(key, set())}
        if len(good) < min_cov:
            continue
        prec = len(good) / len(occ)
        if prec < 0.95:
            continue
        if ng in existing_a and existing_a[ng] != key:
            continue
        if ng in existing_b and existing_b[ng] != key:
            continue
        pk_suggest = None
        if key in PROCEEDING_KEYS and pk is not None:
            pk_suggest = pk
        accepted.append({"key": key, "ngram": ng, "subj": subj,
                         "state": state, "pol": pol, "pk": pk_suggest,
                         "cov": len(good), "occ": len(occ),
                         "prec": round(prec, 3), "good": sorted(good)})

print("accepted candidates:", len(accepted))

kept = []
by_kt = defaultdict(list)
for a in accepted:
    by_kt[(a["key"], a["subj"], a["state"], a["pol"])].append(a)
for kt, lst in by_kt.items():
    lst.sort(key=lambda a: (-a["cov"], len(a["ngram"])))
    covered = set()
    for a in lst:
        new = set(a["good"]) - covered
        if len(new) >= 3 or (not covered and len(new) >= 1):
            kept.append(a)
            covered |= set(a["good"])
    if not covered and lst:
        kept.append(lst[0])

seen = {}
for a in kept:
    k = (a["ngram"], a["key"])
    if k not in seen or a["cov"] > seen[k]["cov"]:
        seen[k] = a
kept = sorted(seen.values(), key=lambda a: (a["key"], -a["cov"]))
print("kept anchors:", len(kept))
by_key = Counter(a["key"] for a in kept)
print("by key:", dict(by_key))

json.dump(kept, open(WORK + "/mined_anchors_b_r1.json", "w"), ensure_ascii=False, indent=1)
for a in kept:
    print(f"{a['cov']:4d} {a['prec']:.2f} {a['key']:32s} {a['state']:9s} {a['subj']:8s} pk={a['pk']} | {a['ngram']}")

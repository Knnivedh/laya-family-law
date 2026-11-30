"""Lane F5 dev-set mining: for each gold active fact missed by A/B, file the
gold span text (the phrasing the verifier missed). Dev set only."""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "/home/hatch/workspace/laya-v71-work/scripts")
import ingest_v8 as ing

ROOT = Path("/home/hatch/workspace/laya-v71-work")
WORK = ROOT / "docs/hardcore_swarm_state/lane-F5-work"
recs = [json.loads(l) for l in open(ROOT / "data/synthetic_v8/merged_post_f4.jsonl", encoding="utf-8")]
sample_ids = set(json.loads(open(ROOT / "docs/hardcore_swarm_state/lane-F5-sample-ids.json").read())["ids"])
dev = [r for r in recs if r["id"] not in sample_ids]
gd = ing.load_graph_json(ing.DEFAULT_GRAPH)

miss_span = {"a": Counter(), "b": Counter()}   # (key, lang, pol, span_norm) -> n
miss_nospan = {"a": Counter(), "b": Counter()} # (key, lang, pol) -> n (uncertain/no span)
role_only = {"a": Counter(), "b": Counter()}   # (key, gold_subj, ext_subj) -> n
pk_only = {"a": Counter(), "b": Counter()}     # (key, gold_pk, ext_pk) -> n
state_only = {"a": Counter(), "b": Counter()}  # (key, gold_state, ext_state, gold_pol, ext_pol) -> n
extra = {"a": Counter(), "b": Counter()}       # (key, subj, pk, state, pol) -> n
extra_ex = {"a": defaultdict(list), "b": defaultdict(list)}

for r in dev:
    n = ing.normalize_record(r, "canonical")
    tgt = ing._project_facts(ing.active_facts(n), False)
    ea = ing.verifier_a_extract(n["text"], n.get("lang"))["facts"]
    eb = ing.verifier_b_extract(n["text"], gd, n.get("lang"))["facts"]
    pa = ing._project_facts(ea, False)
    pb = ing._project_facts(eb, False)
    role_of = {p["person_id"]: p["role"] for p in r["people"]}
    for v, ext in (("a", pa), ("b", pb)):
        for t in tgt - ext:
            key, subj, pk, state, pol = t
            same = [e for e in ext if e[0] == key]
            if not same:
                gf = [f for f in r["facts"] if f["fact_key"] == key and f["polarity"] in ("positive", "negative")]
                span = None
                # prefer the span whose person matches this tuple's subject
                for f in gf:
                    if role_of.get(f.get("person_id")) == subj and f.get("span_text"):
                        span = f["span_text"]
                        break
                if span is None:
                    for f in gf:
                        if f.get("span_text"):
                            span = f["span_text"]
                            break
                if span:
                    miss_span[v][(key, r["language"], pol, " ".join(span.lower().split()))] += 1
                else:
                    miss_nospan[v][(key, r["language"], pol)] += 1
            else:
                e = same[0]
                if e[1] != subj and e[2] == pk and e[3] == state and e[4] == pol:
                    role_only[v][(key, subj, e[1])] += 1
                elif e[2] != pk and e[1] == subj and e[3] == state and e[4] == pol:
                    pk_only[v][(key, pk, e[2])] += 1
                elif (e[3], e[4]) != (state, pol) and e[1] == subj and e[2] == pk:
                    state_only[v][(key, state, e[3], pol, e[4])] += 1
                else:
                    miss_span[v][(key, r["language"], pol, "<MULTI-DIFF>")] += 1
        for e in ext - tgt:
            extra[v][e] += 1
            if len(extra_ex[v][e]) < 2:
                extra_ex[v][e].append((r["id"], r["question_text"][:200]))

out = WORK / "mining"
out.mkdir(exist_ok=True)
for v in ("a", "b"):
    with open(out / f"miss_span_{v}.txt", "w") as f:
        for (key, lang, pol, span), c in miss_span[v].most_common():
            f.write(f"{c:5d}  {key} | {lang} | {pol} | {span}\n")
    with open(out / f"role_only_{v}.txt", "w") as f:
        for (key, gs, es), c in role_only[v].most_common():
            f.write(f"{c:5d}  {key} gold_subj={gs} ext_subj={es}\n")
    with open(out / f"pk_only_{v}.txt", "w") as f:
        for (key, gpk, epk), c in pk_only[v].most_common():
            f.write(f"{c:5d}  {key} gold_pk={gpk} ext_pk={epk}\n")
    with open(out / f"state_only_{v}.txt", "w") as f:
        for (key, gs, es, gp, ep), c in state_only[v].most_common():
            f.write(f"{c:5d}  {key} gold=({gs},{gp}) ext=({es},{ep})\n")
    with open(out / f"extra_{v}.txt", "w") as f:
        for e, c in extra[v].most_common():
            f.write(f"{c:5d}  {e}  e.g. {extra_ex[v][e][:1]}\n")
    print(f"== {v.upper()} miss-span distinct: {len(miss_span[v])} total miss-span records: {sum(miss_span[v].values())}")
    print(f"== {v.upper()} role-only: {dict(role_only[v].most_common(12))}")
    print(f"== {v.upper()} pk-only: {dict(pk_only[v].most_common(12))}")
    print(f"== {v.upper()} state-only: {dict(state_only[v].most_common(12))}")
    print(f"== {v.upper()} extra top: {extra[v].most_common(12)}")

"""Adjudication dump for the final sample residuals: for each sample
record where A-facts or B-facts fail, print gold vs A vs B projected
facts + text, so each residual can be adjudicated (verifier error vs
label error vs genuine ambiguity). Reads sample_final_detail.json
(booleans) to find failures; recomputes facts live.
"""
import json, sys
sys.path.insert(0, "/home/hatch/workspace/laya-v71-work/scripts")
import ingest_v8 as ing

ROOT = "/home/hatch/workspace/laya-v71-work/"
recs = {json.loads(l)["id"]: json.loads(l)
        for l in open(ROOT + "data/synthetic_v8/merged_post_f4.jsonl")}
det = json.load(open(ROOT + "docs/hardcore_swarm_state/lane-F5-work/sample_final_detail.json"))
gd = ing.load_graph_json(ing.DEFAULT_GRAPH)
fails = [d for d in det if not (d["a_facts"] and d["b_facts"])]
print("sample failures (A-facts or B-facts false):", len(fails))
print("A-facts fail:", sum(1 for d in fails if not d["a_facts"]),
      " B-facts fail:", sum(1 for d in fails if not d["b_facts"]))
for d in fails:
    r = recs[d["id"]]
    n = ing.normalize_record(r, "canonical")
    gold = sorted(ing._project_facts(ing.active_facts(n), False))
    pa = sorted(ing._project_facts(
        ing.verifier_a_extract(n["text"], n.get("lang"))["facts"], False))
    pb = sorted(ing._project_facts(
        ing.verifier_b_extract(n["text"], gd, n.get("lang"))["facts"], False))
    print("=" * 100)
    print(d["id"], r["language"], "| A_facts:", d["a_facts"],
          "B_facts:", d["b_facts"], "A_issues:", d["a_issues"],
          "B_issues:", d["b_issues"])
    print("TEXT:", r["question_text"][:600].replace("\n", " | "))
    print("GOLD:", gold)
    if not d["a_facts"]:
        print("A   :", pa)
        print("A miss:", sorted(set(gold) - set(pa)))
        print("A extr:", sorted(set(pa) - set(gold)))
    if not d["b_facts"]:
        print("B   :", pb)
        print("B miss:", sorted(set(gold) - set(pb)))
        print("B extr:", sorted(set(pb) - set(gold)))

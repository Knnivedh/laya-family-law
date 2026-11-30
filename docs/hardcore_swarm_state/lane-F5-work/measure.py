"""Lane F5 measurement harness: sample draw + verifier agreement measurement.

Usage:
  python3 measure.py draw-sample      # draw + file the 300-record sample
  python3 measure.py baseline         # rates on dev + sample (sample: use sparingly)
  python3 measure.py dev-only         # rates on dev only (iteration use)
  python3 measure.py dev-failures     # dev-set failure mining (no sample use)
  python3 measure.py final            # final rates on sample + full detail files
"""
import json, random, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "/home/hatch/workspace/laya-v71-work")
sys.path.insert(0, "/home/hatch/workspace/laya-v71-work/scripts")
import ingest_v8 as ing

ROOT = Path("/home/hatch/workspace/laya-v71-work")
WORK = ROOT / "docs/hardcore_swarm_state/lane-F5-work"
CORPUS = ROOT / "data/synthetic_v8/merged_post_f4.jsonl"
SAMPLE_FILE = ROOT / "docs/hardcore_swarm_state/lane-F5-sample-ids.json"
SEED = 20261129
N_SAMPLE = 300

def load():
    return [json.loads(l) for l in open(CORPUS, encoding="utf-8")]

def stratum(r):
    return (r.get("language"), r["id"].split("-")[1])

def draw_sample(recs):
    rng = random.Random(SEED)
    groups = defaultdict(list)
    for r in recs:
        groups[stratum(r)].append(r)
    total = len(recs)
    raw = {k: N_SAMPLE * len(v) / total for k, v in groups.items()}
    alloc = {k: int(v) for k, v in raw.items()}
    rem = N_SAMPLE - sum(alloc.values())
    for k in sorted(raw, key=lambda k: -(raw[k] - alloc[k]))[:rem]:
        alloc[k] += 1
    sample = []
    for k, n in sorted(alloc.items()):
        pool = sorted(groups[k], key=lambda r: r["id"])
        rng.shuffle(pool)
        sample.extend(pool[:n])
    assert len(sample) == N_SAMPLE, len(sample)
    assert len({r["id"] for r in sample}) == N_SAMPLE
    return sorted(sample, key=lambda r: r["id"]), alloc

def norm(recs):
    out = []
    for r in recs:
        n = ing.normalize_record(r, "canonical")
        assert n is not None
        out.append(n)
    return out

def measure(nrecs, graph_data):
    """Return per-record results: A/B full pass, fact-only, issue-only, section (A)."""
    res = []
    for n in nrecs:
        va_ok, va = ing.verify_a(n, compare_about=False)
        vb_ok, vb = ing.verify_b(n, graph_data, compare_about=False)
        res.append({
            "id": n["id"],
            "a_full": va_ok, "b_full": vb_ok,
            "a_facts": not (va["missing_facts"] or va["extra_facts"]),
            "a_issues": not (va["missing_issues"] or va["extra_issues"]),
            "a_sections": not (va["missing_sections"] or va["extra_sections"]),
            "b_facts": not (vb["missing_facts"] or vb["extra_facts"]),
            "b_issues": not (vb["missing_issues"] or vb["extra_issues"]),
            "va": va, "vb": vb,
        })
    return res

def summarise(res, label):
    n = len(res)
    def rate(k):
        return sum(1 for r in res if r[k])
    both_labels = sum(1 for r in res if r["a_facts"] and r["a_issues"] and r["b_facts"] and r["b_issues"])
    print(f"--- {label} (n={n}) ---")
    print(f"A full pass (facts+issues+sections): {rate('a_full')}/{n} = {100*rate('a_full')/n:.1f}%")
    print(f"B full pass (facts+issues):          {rate('b_full')}/{n} = {100*rate('b_full')/n:.1f}%")
    print(f"both full pass:                       {sum(1 for r in res if r['a_full'] and r['b_full'])}/{n} = {100*sum(1 for r in res if r['a_full'] and r['b_full'])/n:.1f}%")
    print(f"A facts-only: {rate('a_facts')}/{n} = {100*rate('a_facts')/n:.1f}%  A issues-only: {rate('a_issues')}/{n} = {100*rate('a_issues')/n:.1f}%  A sections-only: {rate('a_sections')}/{n} = {100*rate('a_sections')/n:.1f}%")
    print(f"B facts-only: {rate('b_facts')}/{n} = {100*rate('b_facts')/n:.1f}%  B issues-only: {rate('b_issues')}/{n} = {100*rate('b_issues')/n:.1f}%")
    print(f"BOTH verifiers agree on facts+issues (S3.1 metric): {both_labels}/{n} = {100*both_labels/n:.1f}%")
    print(f"A facts+issues: {sum(1 for r in res if r['a_facts'] and r['a_issues'])}/{n}  B facts+issues: {sum(1 for r in res if r['b_facts'] and r['b_issues'])}/{n}")
    return both_labels

if __name__ == "__main__":
    cmd = sys.argv[1]
    recs = load()
    graph_data = ing.load_graph_json(ing.DEFAULT_GRAPH)
    if cmd == "draw-sample":
        sample, alloc = draw_sample(recs)
        ids = [r["id"] for r in sample]
        SAMPLE_FILE.write_text(json.dumps({
            "seed": SEED, "n": N_SAMPLE,
            "corpus": "data/synthetic_v8/merged_post_f4.jsonl",
            "corpus_records": len(recs),
            "stratification": "language x id family code, proportional, largest-remainder",
            "allocation": {f"{k[0]}|{k[1]}": v for k, v in sorted(alloc.items())},
            "ids": ids,
        }, indent=1), encoding="utf-8")
        print("sample filed:", SAMPLE_FILE)
        print("allocation:", {f"{k[0]}|{k[1]}": v for k, v in sorted(alloc.items())})
        print("n ids:", len(ids))
        dev = [r for r in recs if r["id"] not in set(ids)]
        print("dev n:", len(dev))
    elif cmd == "dev-only":
        sample_ids = set(json.loads(SAMPLE_FILE.read_text())["ids"])
        dev = [r for r in recs if r["id"] not in sample_ids]
        print("dev n:", len(dev))
        summarise(measure(norm(dev), graph_data), "DEV")
    elif cmd == "baseline":
        sample_ids = set(json.loads(SAMPLE_FILE.read_text())["ids"])
        sample = [r for r in recs if r["id"] in sample_ids]
        dev = [r for r in recs if r["id"] not in sample_ids]
        print("sample n:", len(sample), "dev n:", len(dev))
        summarise(measure(norm(dev), graph_data), "DEV baseline")
        summarise(measure(norm(sample), graph_data), "SAMPLE baseline (pre-fix, single read)")
    elif cmd == "final":
        sample_ids = set(json.loads(SAMPLE_FILE.read_text())["ids"])
        sample = [r for r in recs if r["id"] in sample_ids]
        dev = [r for r in recs if r["id"] not in sample_ids]
        print("sample n:", len(sample), "dev n:", len(dev))
        sd = measure(norm(dev), graph_data)
        ss = measure(norm(sample), graph_data)
        summarise(sd, "DEV final")
        summarise(ss, "SAMPLE final")
        json.dump({"dev": [{k: r[k] for k in ("id","a_full","b_full","a_facts","a_issues","a_sections","b_facts","b_issues")} for r in sd],
                   "sample": [{k: r[k] for k in ("id","a_full","b_full","a_facts","a_issues","a_sections","b_facts","b_issues")} for r in ss]},
                  open(WORK / "final_rates.json","w"), indent=1)
        json.dump(ss, open(WORK / "sample_final_detail.json","w"), default=str, indent=1)
        json.dump(sd, open(WORK / "dev_final_detail.json","w"), default=str, indent=1)
    elif cmd == "dev-failures":
        sample_ids = set(json.loads(SAMPLE_FILE.read_text())["ids"])
        dev = [r for r in recs if r["id"] not in sample_ids]
        res = measure(norm(dev), graph_data)
        for v in ("a", "b"):
            miss = Counter(); extra = Counter()
            miss_iss = Counter(); extra_iss = Counter()
            for r in res:
                d = r["va" if v=="a" else "vb"]
                for t in d["missing_facts"]: miss[t[0]] += 1
                for t in d["extra_facts"]: extra[t[0]] += 1
                for t in d["missing_issues"]: miss_iss[t[0]] += 1
                for t in d["extra_issues"]: extra_iss[t[0]] += 1
            print(f"== verifier {v.upper()} dev missing facts by key: {dict(miss)}")
            print(f"== verifier {v.upper()} dev extra facts by key: {dict(extra)}")
            print(f"== verifier {v.upper()} dev missing issues: {dict(miss_iss)}")
            print(f"== verifier {v.upper()} dev extra issues: {dict(extra_iss)}")
        msec = Counter(); esec = Counter()
        for r in res:
            for t in r["va"]["missing_sections"]: msec[t] += 1
            for t in r["va"]["extra_sections"]: esec[t] += 1
        print("== A dev missing sections:", dict(msec))
        print("== A dev extra sections:", dict(esec))
        json.dump(res, open(WORK / "dev_baseline_detail.json","w"), default=str, indent=1)
        print("detail filed", WORK / "dev_baseline_detail.json")

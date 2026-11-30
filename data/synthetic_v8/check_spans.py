#!/usr/bin/env python3
"""Lane D — mechanical span + structure checker for Lane D deliverables.

Usage:
  python3 check_spans.py                          # worked_examples.jsonl (spans)
  python3 check_spans.py --bundles               # scenario_bundles/*.jsonl (structure)
  python3 check_spans.py --bundles --worked      # both

Span rule (Lane 2 s1.6 / s5.3): every span is verified mechanically with
text.find() - a span is EXACT only if text[start:end] == span text AND
text.find(span text) == start. A mismatch is a FAILURE. The generator must
NEVER emit offsets; they are computed mechanically (this script is the proof
that the worked examples' offsets were).
Structure rules enforced here: expected_sections sorted/deduped and exactly
equal to the applies:true section_context ids; every person/proceeding id
referenced by a fact or span resolves; every supported/denied fact has a
non-null evidence span; every unknown fact has a null span; a null section_id
appears only with missing_from_graph:true and applies:false.
Exit code: 0 iff 0 failures, else 1.
"""
import json, os, sys, glob
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
WORKED = os.path.join(BASE, 'worked_examples.jsonl')
BUNDLES_DIR = os.path.join(BASE, 'scenario_bundles')


def check_record_spans(rec):
    """Return (n_exact, failures list) for one worked-example record."""
    text = rec['text']
    exact = 0
    failures = []
    for s in rec.get('spans', []):
        ok = (text[s['start']:s['end']] == s['text']
              and text.find(s['text']) == s['start'])
        if ok:
            exact += 1
        else:
            failures.append(f"{rec['id']} spans[{s['key']}]: text[{s['start']}:{s['end']}]="
                            f"{text[s['start']:s['end']]!r} != {s['text']!r} "
                            f"(find={text.find(s['text'])})")
    for f in rec.get('facts', []):
        es = f.get('evidence_span')
        if es is None:
            continue
        ok = (text[es['start']:es['end']] == es['text']
              and text.find(es['text']) == es['start'])
        if ok:
            exact += 1
        else:
            failures.append(f"{rec['id']} fact[{f['fact_key']}]: text[{es['start']}:{es['end']}]="
                            f"{text[es['start']:es['end']]!r} != {es['text']!r} "
                            f"(find={text.find(es['text'])})")
    return exact, failures


def check_record_structure(rec, is_bundle=False):
    """Return list of structural failures (shared by worked examples + bundles)."""
    failures = []
    rid = rec.get('id') or rec.get('seed_scenario_id', '?')
    people = {p['person_id'] for p in rec.get('people', [])}
    procs = {p['proceeding_id'] for p in rec.get('proceedings', [])}
    if is_bundle:
        facts = rec.get('active_facts', []) + [rec['distractor_fact']] if rec.get('distractor_fact') else rec.get('active_facts', [])
        if not (3 <= len(rec.get('active_facts', [])) <= 5):
            failures.append(f"{rid}: active_facts={len(rec.get('active_facts', []))} (need 3-5)")
        if not rec.get('distractor_fact'):
            failures.append(f"{rid}: missing distractor_fact")
        for f in facts:
            if f['person_id'] not in people:
                failures.append(f"{rid}: fact {f['fact_key']} person {f['person_id']} not in people")
            if f.get('about_id') and f['about_id'] not in people:
                failures.append(f"{rid}: fact {f['fact_key']} about {f['about_id']} not in people")
            if f.get('proceeding_id') is not None and f['proceeding_id'] not in procs:
                failures.append(f"{rid}: fact {f['fact_key']} proceeding {f['proceeding_id']} not in proceedings")
            if f.get('polarity') == 'hypothetical' and f.get('state') == 'supported':
                failures.append(f"{rid}: hypothetical fact {f['fact_key']} marked supported")
    else:
        for f in rec.get('facts', []):
            for key in ('subject_id', 'about_id'):
                if f.get(key) and f[key] not in people:
                    failures.append(f"{rid}: fact {f['fact_key']} {key} {f[key]} not in people")
            if f.get('proceeding_id') is not None and f['proceeding_id'] not in procs:
                failures.append(f"{rid}: fact {f['fact_key']} proceeding {f['proceeding_id']} not in proceedings")
            es = f.get('evidence_span')
            if f['state'] in ('supported', 'denied') and es is None:
                failures.append(f"{rid}: {f['state']} fact {f['fact_key']} has NULL evidence span")
            if f['state'] == 'unknown' and es is not None:
                failures.append(f"{rid}: unknown fact {f['fact_key']} has a non-null span")
            if f.get('polarity') == 'hypothetical' and f['state'] == 'supported':
                failures.append(f"{rid}: hypothetical fact {f['fact_key']} marked supported")
        for s in rec.get('spans', []):
            if s.get('person_id') and s['person_id'] not in people:
                failures.append(f"{rid}: span {s['key']} person {s['person_id']} not in people")
            if s.get('proceeding_id') is not None and s['proceeding_id'] not in procs:
                failures.append(f"{rid}: span {s['key']} proceeding {s['proceeding_id']} not in proceedings")
    exp = rec.get('expected_sections', [])
    if exp != sorted(set(exp)):
        failures.append(f"{rid}: expected_sections not sorted/deduped: {exp}")
    ctx = rec.get('section_context', [])
    if not ctx:
        failures.append(f"{rid}: empty section_context")
    for e in ctx:
        if e.get('applies') and e.get('section_id') is None:
            failures.append(f"{rid}: applies:true with null section_id ({e['keyword_id']})")
        if e.get('section_id') is None and not e.get('missing_from_graph'):
            failures.append(f"{rid}: null section_id without missing_from_graph ({e['keyword_id']})")
        if e.get('missing_from_graph') and e.get('applies'):
            failures.append(f"{rid}: missing entry applies:true ({e['keyword_id']})")
    ctx_true = sorted({e['section_id'] for e in ctx if e.get('applies') and e.get('section_id')})
    if exp != ctx_true:
        failures.append(f"{rid}: expected_sections {exp} != applies:true context {ctx_true}")
    return failures


def check_worked():
    recs = [json.loads(l) for l in open(WORKED)]
    total_exact = 0
    failures = []
    for rec in recs:
        n, f = check_record_spans(rec)
        total_exact += n
        failures += f
        failures += check_record_structure(rec)
    print(f"worked_examples.jsonl: {len(recs)} records, {total_exact} spans exact, "
          f"{len(failures)} failures")
    for f in failures:
        print("  FAIL:", f)
    return len(failures)


def check_bundles():
    files = sorted(glob.glob(os.path.join(BUNDLES_DIR, '*.jsonl')))
    total = 0
    failures = []
    per_cluster = Counter()
    per_lang = Counter()
    for path in files:
        for line in open(path):
            b = json.loads(line)
            total += 1
            per_cluster[b['cluster']] += 1
            per_lang[(b['cluster'], b['language'])] += 1
            failures += check_record_structure(b, is_bundle=True)
    print(f"scenario_bundles/: {total} bundles in {len(files)} files, {len(failures)} failures")
    for cluster in sorted(per_cluster):
        langs = {lang: per_lang[(cluster, lang)] for lang in ('en', 'kn', 'kn_roman')}
        print(f"  {cluster}: {per_cluster[cluster]} bundles lang={langs}")
    for f in failures[:50]:
        print("  FAIL:", f)
    if len(failures) > 50:
        print(f"  ... and {len(failures) - 50} more")
    return len(failures)


if __name__ == '__main__':
    do_bundles = '--bundles' in sys.argv
    do_worked = '--worked' in sys.argv or not do_bundles
    fails = 0
    if do_worked:
        fails += check_worked()
    if do_bundles:
        fails += check_bundles()
    print(f"TOTAL FAILURES: {fails} (0 required)")
    sys.exit(1 if fails else 0)

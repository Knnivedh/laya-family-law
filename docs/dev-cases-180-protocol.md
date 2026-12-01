# Development-180 protocol (85% plan, section 3)

Independent **development** set for fixing legal routing *before* any GPU
training. Distinct from training data and from the blind release set
(Human-300, see `docs/hardcore/gap-hunt-10x/human-300-design.md`).

## Quotas

- 180 cases total: **60 per language** (`en`, `kn`, `kn_roman`).
- Per language: **12 per route family** across `maintenance`, `matrimonial`
  (HMA/SMA), `custody`, `dv_residence`, `stridhan`; the remaining 10 per
  language are `handoff`/out-of-scope cases (adoption, succession, other
  personal laws, non-family disputes) that must route to a clear handoff.
- First release scope: the five families above. Everything else goes to handoff.

## Sourcing rules

Real lay phrasing (kaanoon-style), plus targeted novel paraphrases, explicit
denials ("I do not want a divorce"), claimant-role swaps (husband/father/
parent), Kannada script **and** Romanized Kannada, separate proceedings,
existing vs new orders, and date-sensitive facts. Keep each case's full
conversation in one record. Never copy sealed test-bank text; never train on
this file.

## Record schema

One JSONL record per case — see `python3 scripts/dev_cases_scaffold.py
--schema-example`. Each case carries two independent annotations (`a1`, `a2`)
and a reviewer-`resolved` annotation. Fields per annotation: requested issues,
claimant sex/role, applicable law, material facts **and denials**, dates and
orders, exact provision ids (`expected_sections`), and permissible forum.

## Workflow

1. Two annotators label each case independently (blind to each other).
2. A qualified family-law reviewer resolves disagreements, checking official
   sources on India Code (`indiacode.nic.in`) and current amendments; disputed
   legal points follow the process in `docs/statutory-gaps-government-sources.md`.
3. Store as `data/dev180/dev180.jsonl`. Validate with
   `python3 scripts/dev_cases_scaffold.py --validate data/dev180/dev180.jsonl`
   (reports quota fill and annotator agreement).

## Graph-oracle comparison (the point of the dev set)

`python3 scripts/dev_cases_scaffold.py --compare-graph data/dev180/dev180.jsonl`
runs the current Stage-2 graph on the reviewer-resolved annotations and
compares to resolved `expected_sections`. On the same cases, compare four
input modes and classify each miss as **label / routing / extraction /
rendering**:

1. reviewed issues + reviewed facts,
2. reviewed issues + extracted facts,
3. extracted issues + reviewed facts,
4. fully extracted.

Start with PWDVA §§17–20 (the largest source of lost Brutal matches), then
governing-law and existing-order ambiguities.

## Exit check (before spending GPU time)

With reviewed issues and facts supplied, the graph returns the exact provision
set on **>= 57/60 development cases per language**, with zero materially
unsupported provisions and zero missed urgent-safety cases in the reviewed
checks. Resolve failures here first.

# Runtime Graph Loading — verdict (graph-10x Lane 02, 2026-11-28)

## Verdict

**Full declarative execution of Graph v4/v4.1/v4.2 JSON at runtime by
`src/laya_v7_graph.py` is NOT feasible from the JSON as it stands.**
What IS feasible — and is now implemented — is runtime loading with
validation: `evaluate_stage2_v7` loads the v4.2 JSON (cached) and
cross-checks every routed section against its section registry, and
records the check in the result. The legal routing itself stays
hard-coded Python. This is not a dodge: the reasons below are
structural properties of the JSON files, each verified, not assumed.

## What was implemented

- `src/laya_v7_graph.py::load_graph_v42()` — cached loader for
  `graph/laya-crpc-bns-section-decision-tree-v4.2.json` (83 sections /
  121 nodes / 157 edges). `load_graph_v4()` (34 / 66 / 99) is now
  cached too.
- `src/laya_v7_graph.py::validate_kept_against_graph()` — every kept
  statutory id must be a section record in the loaded JSON. Unknown
  ids are REPORTED in the result, never dropped.
- `evaluate_stage2_v7` result now carries `graph_version`,
  `graph_loaded`, `graph_sections_checked`, `graph_unknown_sections`
  and `graph_v4_counts`. A missing/unreadable JSON reports
  `loaded: False` and never breaks routing.
- `src/laya_graph_engine.py` (Lane 05, 10x swarm) already loads the
  v4.1 JSON at runtime, traverses it from the single root and runs
  Layer A (`layer_a_filter_options`) on every visited choice node —
  but its legal disposition still comes from `evaluate_stage2_v7`.
  That module is unchanged by this lane.

## Why full declarative execution is not possible from this JSON

1. **Edge conditions are English prose, not predicates.** Every edge
   has a `condition` string such as "user asks for interim maintenance
   during a pending HMA proceeding OR permanent alimony at/after a
   decree" or "HMA proceeding is pending — interim stage". There is
   no predicate language, no fact-key references, and no evaluator.
   Executing them would mean parsing English — i.e. re-inventing the
   router, not loading the graph.
2. **Section records carry prose, not machine rules.** A section
   record has `exclusions` (free text), `escalate_rule` (free text
   with `missing_facts_to_ask` as prose), `court` (prose). None of it
   is a disposition predicate over the Stage 1 fact dictionary. The
   Stage 2 code's conditions (sex/role gating, decree/lump-sum
   order, D2, safety carve-outs) have no JSON counterpart.
3. **Node questions embed one specific test case.** E.g. the
   maintenance-root node asks "Which maintenance sub-issue does the
   user need? (Woman, 35, Hindu marriage 2012, separated 2 years,
   husband paying NO maintenance, 8yo daughter, wife earns Rs
   40,000/month.)" — the JSON is a decision tree built around the
   v2/v3 test facts, not a general router over arbitrary questions.
4. **The v4 JSON does not cover the live vocabulary.** v4 has 34
   sections; the live router emits the v4.2 vocabulary (83 sections:
   hma-10/11/12, sma-*, gwa-*, hama-*, mwpsc-*, bnss-147, …) plus
   custody companions. A v4-JSON-driven router could not emit — or
   even name — most of what Stage 2 routes today. v4.2 (83) is the
   only JSON that covers the live vocabulary, and it inherits all of
   problems 1–3 from v4.1/v4.
5. **Layer A is the only executable part, and it already runs.**
   `layer_a_filter_options` is real code operating on choice-node
   option strings, and `laya_graph_engine.traverse_with_layer_a`
   already applies it at runtime. Nothing else in the JSON is
   executable without a redesign.

## The alternative design (not built here — needs a design decision)

If declarative execution is ever wanted, the JSON needs a new
machine-readable layer, built alongside — never by editing the
frozen v4 JSON:

1. A predicate mini-language over the Stage 1 fact dictionary
   (e.g. `{"and": [{"fact": "proceeding_pending_hma"}, {"not":
   {"fact": "money_fact_child_or_parallel"}}]}`), with one predicate
   per section disposition (eligible / conditional / inapplicable)
   and per edge condition.
2. A compiler/test that proves the predicate graph and the Python
   router agree on the frozen-500, Kaanoon-28, 16-Q and Brutal-230
   inputs (kept_ids identical) before the Python router is retired.
3. Until that proof exists, the JSON stays a registry + traversal
   structure (what is implemented now) and Python stays the router.

No such predicate layer was built in this lane: inventing a new
routing semantics under the 10x swarm, without a human/legal review
of the predicates, would be a behaviour change disguised as a
refactor. The implemented load + cross-check is the honest
increment: the JSON is now actually read at runtime, and any future
drift between code and JSON (a kept id the graph does not know, e.g.
`hma-13a`, which has a forum entry but no v4.2 section record)
surfaces in `graph_unknown_sections` instead of silently passing.

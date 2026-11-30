# Lane A finding A7 (HIGH) — F5's post-F4 ingest audit fails schema + semantics on 110 records (exactly the M7 set); lane-F5.md §4 never mentions it; those records are in train/dev

- **Date/time:** 2026-11-30 ~01:21 IST (Sweep 5).
- **Monitor:** Lane A (corpus + gates), read-only verification. No training file edited.
- **Severity:** HIGH — a new failure class in the training data, unreported in the filed F5 report, and the affected records are already split into train/dev.

## Claim (where it was made)

`docs/hardcore_swarm_state/lane-F5.md` §4 (full ingest on the post-F4 corpus):
- "Accepted 137/3,857; rejected 3,720; verdict FAIL. Verifier A full pass 488/3,857 (12.6%); verifier B full pass 3,488/3,857 (90.4%; oracle agrees 1,930, disagrees 1,927). Role-swap: 3,702 pass / 40 fail / 115 na. Minimums: FAIL (12/24 pass…). Disjointness refs 8-gram/cosine pass."
- No mention anywhere in the report of schema or semantics failures.

## Evidence (commands run + outputs)

Filed audit `docs/hardcore_swarm_state/lane-F5-work/ingest_post_f4/split_audit.json` (ingest `lane-F5-v1.0`, input_sha256 `b4e76d8d…` = current `merged_post_f4.jsonl`):
- **schema: pass 3,747 / fail 110. semantics: pass 3,747 / fail 110.** All other counts match the report exactly (accepted 137, A 488, B 3,488, oracle 1,930/1,927, role-swap 3,702/40/115, minimums 12 pass / 12 fail / 1 NOT RUN, refs 0 shared, cosine 0.7565).
- The 110 schema-failing record ids are **exactly the M7-relabeled set** (verified: schema-fail ids == M7 ids, overlap 110, zero in either direction). M7 set = post-F4 records whose `expected_sections` differ from `merged.jsonl` (the 110 records where F4 added `pwdva-19`), confirmed in Lane A sweep 1.
- Failure reason (verbatim, e.g. `LAYA8-RES-4073`):
  - `schema(canonical): expected_sections ['pwdva-17', 'pwdva-18', 'pwdva-19'] != applies:true section_ids ['pwdva-17', 'pwdva-18']`
  - `semantics: expected_sections pwdva-19 has no matching applies:true section_context entry`
  - (67 of the 110 additionally) `semantics: expected_sections pwdva-19 is also an applies:false (considered-and-rejected) entry`
- Root cause in the data (verified on `LAYA8-RES-4073`): `expected_sections` = `['pwdva-17', 'pwdva-18', 'pwdva-19']` but `section_context` = `[('pwdva-17', True), ('pwdva-18', True), ('pwdva-19', False)]`. The M7 relabel changed the label without updating the `section_context` entry, so the record now contradicts itself under the ingest check (`expected_sections == applies:true section_ids`). All 110 M7 records are rejected (0 accepted).
- Distribution into the training files (verified from `train.jsonl` / `dev.jsonl`): **86 of the 110 are in train, 24 in dev.**

## Correct value

- The post-F4 corpus carries **110 records that fail ingest's schema AND semantics checks** (3,747/3,857 pass). This is a real, filed-audit fact that lane-F5.md §4 omits.
- Whether the fix is (a) flipping the 110 `section_context` pwdva-19 entries to `applies:true` with a corrected `why_applies_here`, or (b) relaxing the ingest check for filed relabels, is a coordinator decision — but as the files stand, 110 training records (86 train / 24 dev) carry contradictory supervision: `expected_sections` says pwdva-19 applies, `section_context` says it was considered and rejected.
- Note for the record: Lane A's sweep-1 jsonschema run on `merged_post_f4.jsonl` gave 0 errors — JSON Schema alone does not enforce this cross-field rule (the schema docstring says so); the failure comes from ingest's `validate_canonical`/semantics checks, not from `schema_v8.json`. The two "schema 0 errors" and "schema fail 110" statements measure different checks and are not contradictory.

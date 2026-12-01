# Label-vs-graph drift root cause (Kaanoon 23/28, v8 dev 343/617)

Date: 2026-11-30. Measured live on current HEAD with annotated inputs
(`evaluate_stage2_v7`, custody_vocab `v3_bundled`).

## Root cause (single)

Kaanoon `heldout.jsonl` labels were **derived by running Stage 2 itself** on
2026-11-27 (`data/kaanoon_eval/build_heldout.py`), i.e. under the graph rules of
that date (v4.1/v4.2 era). On **2026-11-29, graph v4.3 (Lane F4, "PG-2 mechanical
fixes")** added three deliberate runtime gates in `src/laya_v7_graph.py`, with
no JSON change (counts stayed 83/121/157):

| Gate | Code location | Rule |
|---|---|---|
| `pwdva-20` DV/s.12 signal gate | `src/laya_v7_graph.py:1024` | PWDVA s.20 monetary relief requires a domestic-violence / s.12-application signal |
| `hmga-1956-s6` third-party suppression | `src/laya_v7_graph.py:1295` | HMGA s.6 companion suppressed when claimant_role = other (not a natural guardian) |
| `pwdva-18` protection-seeking gate | `src/laya_v7_graph.py:1401` | PWDVA s.18 protection order requires an explicit protection ask / s.12 signal, not merely stated violence |

(Source: `graph_v43_note` / `graph_v43_changes` in
`graph/laya-crpc-bns-section-decision-tree-v4.4.json`; see also
`docs/hardcore/pg2-v43-change-log.md`.)

So the 5 Kaanoon "misses" are **the current graph applying v4.3 rules to labels
baked under pre-v4.3 rules** — the GG wiring check is fine (it detects exactly
this drift, exit 1, which the test now pins).

## Per-item table (Kaanoon)

| Item | Expected (pre-v4.3 label) | Current (v4.3+) | Firing rule | Classification | Recommendation |
|---|---|---|---|---|---|
| KAN-E02 | +pwdva-18 | pwdva-18 gated | `:1401` protection-seeking gate | label stale vs deliberate v4.3 tightening | lawyer adjudication: does s.18 need an explicit ask? then re-derive label or revert gate |
| KAN-E03 | +pwdva-18 | pwdva-18 gated | `:1401` | same | same |
| KAN-E28 | [pwdva-18] | [] | `:1401` | same | same |
| KAN-E05 | +hmga-1956-s6 | hmga-1956-s6 gated | `:1295` third-party suppression | label stale vs v4.3 | lawyer check on HMGA s.6 proviso for grandparents |
| KAN-E08 | +pwdva-20 | pwdva-20 gated | `:1024` DV/s.12 signal gate | label stale vs v4.3 | lawyer check: interim maintenance inside a DV case — is s.20 available without fresh DV facts? |

## v8 dev pattern (343/617) — same family, opposite direction

Sample misses `LAYA8-RES-*`: labels `[pwdva-17, pwdva-19]`, current graph
`[pwdva-17, pwdva-18, pwdva-19]`. The v4.3/v4.4 PWDVA 17/18/19 decoupling now
co-fires s.18 on residence claims where the older bundled rule did not. These
v8 labels were generated from an even older rule set. Classification:
**label stale**, but note the v8 corpus `expected_sections` are generator
outputs, not human gold — re-deriving them from the current graph is
mechanical and safe (unlike Kaanoon, which is external real-user text and
needs human/legal review before re-labeling).

## Brutal-230 evidence-mode FN concentration (128/230)

Top FN: pwdva-20 (75), pwdva-18 (13), bnss-144 (11), bns-316 (7). The pwdva-20/18
FN share is the same v4.3 gates above applied to the frozen Brutal bank, whose
GT was adjudicated under pre-v4.3 rules. The frozen bank is never edited; the
question is whether v4.3 gates are legally right (they were added deliberately,
backed by oracle probes M1–M8) — that is a **legal review** item (G12/P2.x), not
a code revert. Extraction-side FN (bnss-144/bns-316) are separate and are being
worked in the evidence extractor.

## Action

1. Do NOT edit frozen labels (heldout.jsonl, brutal bank, sealed sets).
2. Commission the dev-180 set (`docs/dev-cases-180-protocol.md`) with
   lawyer-resolved gold; use it to adjudicate each v4.3 gate.
3. Re-derive v8 corpus `expected_sections` from the ratified graph after (2).
4. The `--kaanoon-gg-check` test pins the current 5-item drift set; update it
   only when legal review lands.

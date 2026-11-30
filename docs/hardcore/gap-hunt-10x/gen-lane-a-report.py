"""Generate docs/hardcore/gap-hunt-10x/lane-a.md from the authored questions,
the measured run, and the hand-written per-question cause hypotheses.
Re-running this file reproduces the report from the primary artifacts.
"""
import json
from pathlib import Path

D = Path(__file__).resolve().parent
qs = {q["id"]: q for q in json.loads((D / "lane-a-questions.json").read_text())["questions"]}
run = json.loads((D / "lane-a-run.json").read_text())
rows = {r["id"]: r for r in run["rows"]}
S = run["summary"]

HYP = {
"A01": ("wrong-section", "v3_bundled custody companion emits gwa-1890 for ANY custody_claim; gold treats GWA as the guardianship-appointment route only."),
"A02": ("missed-section + wrong-section", "hma-27 has NO Stage-2 disposition in the trace despite proceeding_pending_hma + stridhan_claim both supported (verified) - stridhan routes only to bns-316. bnss-144 emitted despite a pending HMA proceeding, against the graph's own bnss-144 exclusion ('NOT for interim support inside a pending HMA proceeding - that is HMA s.24'). pwdva-20 is a borderline FP: violence present but no distinct monetary-relief ask in gold."),
"A03": ("missed-section + wrong-section", "residence_claim and coercive_eviction_or_lockout both denied despite 'scared to go back home but I have nowhere else to go' - residence extraction needs explicit eviction wording. pwdva-21 has no Stage-2 disposition (forum-map refs only in laya_v7_graph.py). gwa-1890 as in A01."),
"A04": ("wrong-section", "v3_bundled custody companion adds hmga-1956-s6 for ANY custody claimant, including a grandmother - directly contradicts the v4.3 M4/M8 meaning (natural guardian = father, then mother). The v4.3 gate's full effect needs claimant_role 'other', which the extractor never emits (filed plan §3.0 F4 flag (i))."),
"A05": ("missed-section + wrong-section", "No void/nullity fact key exists in the 28-key vocab; 'his second marriage is not valid' detects no issue at all. gwa-1890 as in A01."),
"A06": ("missed-section + wrong-section", "mutual_consent, divorce_asked and being_filed ALL denied despite 'we both agree our marriage is over' and 'finish everything together in one case' - no mutual-consent/divorce trigger fired, so hma-13b, hma-25 and hma-27 all collapse (lump_sum_settlement WAS supported, but hma-25 needs the divorce route). Negation blindness: child_fact / minor_child / school_fees_fact all 'supported' although the text says 'we have no children'."),
"A07": ("pass", "Exact match. Maintenance jurisdiction + NRI custody + removal restraint all routed correctly."),
"A08": ("missed-section + wrong-section", "GRAPH-SIDE HARD GATE: bnss-144-3 and bnss-146 are CONDITIONAL by design and gated out of kept_ids ('EN prose template + BNSS-order statute check pending', laya_v7_graph.py:981-1030). The facts WERE extracted (existing_order_enforcement, maintenance_variation_asked supported) - the sections are un-emittable by construction, not by extraction failure."),
"A09": ("wrong-section", "gwa-1890 as in A01 - the only error."),
"A10": ("missed-section", "restitution_asked and proceeding_pending_hma both denied despite 'I have filed a case asking the court to bring her back' - no restitution trigger exists in the extractor, so hma-9, hma-24 and hma-26 all collapse with it."),
"A11": ("missed-section + wrong-section", "judicial_separation_only denied; 'live separately legally / without divorcing' is not detected. gwa-1890 as in A01."),
"A12": ("missed-section + wrong-section", "NO GOVERNING-LAW SIGNAL: the 28-key vocab has no personal-law / religion / governing-Act key, so the extractor cannot tell a Muslim marriage from a Hindu one; divorce_asked fires and the system defaults to hma-13 + hmga-1956-s6. Same systematic failure in A13, A14, A15, A29."),
"A13": ("missed-section + wrong-section", "As A12, for a Christian marriage: divorce-act-1869-s10 never fires; hma-13 + hmga-1956-s6 emitted instead (HMGA does not apply to a Christian child)."),
"A14": ("missed-section + wrong-section", "As A12, for a Parsi marriage (pmda-1936-s34 never fires); plus judicial separation not detected, as in A11."),
"A15": ("missed-section + wrong-section", "'Special Marriage Act' is named explicitly in the text, yet no SMA route fires and the system defaults to hma-13 + bnss-144. sma-36/37/38 are STAGED in v4.3 (not wired to kept_ids) so un-emittable even if detected; sma-27 has no Stage-2 disposition (registry-only reference)."),
"A16": ("missed-section + wrong-section", "No widowed-daughter-in-law / claimant-relationship signal (claimant_role defaults to spouse); residence_claim and coercive_eviction_or_lockout denied despite 'threw me and my child out of the house', so pwdva-17/19 miss. bnss-144 is wrongly emitted for a claim against a father-in-law (s.144 lies against husband/father/child, not a father-in-law)."),
"A17": ("missed-section", "No senior-citizen / parent-age signal; the maintenance issue fires bnss-144 only. mwpsc-4 has no Stage-2 disposition (forum-map reference only in laya_v7_graph.py)."),
"A18": ("missed-section", "No interim-guardianship signal; 'urgently pass an order that the children stay with me' is not mapped to gwa-12 (registry-only reference)."),
"A19": ("missed-section + wrong-section", "pwdva-21 has no Stage-2 route. bnss-144 emitted alongside hma-24 despite the pending proceeding (graph's own exclusion, as in A02). pwdva-20 is a borderline FP: no distinct monetary ask in gold."),
"A20": ("missed-section + wrong-section", "No nullity trigger: 'I want this marriage to be cancelled' detects no issue at all (issues = maintenance + stridhan only). proceeding/being-filed not detected, so hma-24/hma-27 miss; stridhan defaults to bns-316."),
"A21": ("wrong-section", "No adoption fact/issue exists in the vocab (adoption under HAMA is a filed missing keyword; jj-adoption-s61 is registry-only). The birth_certificate issue misroutes to the whole-Act id births-deaths-act-1969, which no gold uses."),
"A22": ("silent no-answer", "SILENT - the only one in the set (1/32). issues = {} and sections = [] despite 'cancel a marriage that happened when I was a child' + coercion: no child-marriage, nullity or protection trigger exists. Prose was still produced, so the user gets words but no sections."),
"A23": ("pass", "Exact match on an empty gold: succession has no graph route (succession_share PRODUCER_MISSING) and the system correctly returned no sections. Note the joint_property issue fired but leaked no sections - correct behaviour here."),
"A24": ("pass", "Exact match on an empty gold: out-of-scope name-change procedure correctly returned no sections. BUT child_fact / minor_child were spuriously 'supported' (negation blindness, as in A06) - it did not leak into sections this time."),
"A25": ("missed-section + wrong-section", "residence_claim denied ('stay in the flat' / 'threatening to sell it' not recognised as residence), so pwdva-17/19 miss. pwdva-20 NOT emitted despite violence + a Rs 40,000 hospital bill (v4.3 DV gate apparently needs a PWDVA-application signal - unexplained from the saved trace; needs a Stage-2 read). hma-27 DID fire here - the only hma-27 hit in the set - via joint_property_claim (the flat), supporting hypothesis H-STRIDHAN below. Stridhan still also emitted as bns-316."),
"A26": ("missed-section + wrong-section", "Custody issue NOT detected ('my son staying with me' inside a mutual settlement fires no custody trigger), so hmga-1956-s6 + welfare-principle are absent although child_fact/minor_child are supported. hma-27 gated (D2): being-filed not detected from 'Can all of this be done in one case in India?'."),
"A27": ("pass", "Exact match - including the negative test: no bnss-144 for the wife who earns Rs 80,000 (she can maintain herself, so the s.144 condition fails). The system got this right."),
"A28": ("wrong-section", "gwa-1890 as in A01 - the only error."),
"A29": ("missed-section + wrong-section", "No Foreign-Marriage-Act signal: 'married under the Foreign Marriage Act' is ignored and the system defaults to hma-13. fma-1969-s18 is registry-only."),
"A30": ("missed-section + wrong-section", "restitution_asked, judicial_separation_only, proceeding_pending_hma AND residence_claim ALL denied, although the pending restitution case, 'live separately legally' and dowry threats are stated in plain words. violence is supported but pwdva-18 is still not emitted - its gate apparently needs a residence / DV-proceeding signal as well."),
"A31": ("missed-section + wrong-section", "pwdva-21 and pwdva-23 have no Stage-2 route. money_fact NOT detected ('he has stopped all support'), so pwdva-20 misses. custody_claim supported, so the v3_bundled companion fires gwa-1890 / hmga-1956-s6 / welfare-principle although the ask is temporary custody inside a DV case, not guardianship. EXTRA GRAPH GAP: no PWDVA s.31 (breach of a protection order) id exists in the 83-section registry at all."),
"A32": ("missed-section + wrong-section", "proceeding_pending_hma denied despite 'we are in a divorce case', so hma-26 misses. The birth-certificate ask routes to the whole-Act id births-deaths-act-1969 instead of rbd-1969-s13 (the registry holds both ids; the extractor picks the wrong one)."),
}

L = []
L.append("# Lane A — Complex layman EN gap hunt (10x accuracy push)\n")
L.append("**Lane:** A (complex layman English). **Date:** 2026-11-30. **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only). **Graph:** v4.3 (live registry, 83 sections). **Schema:** v8 (28 fact keys).")
L.append("**System under test:** the live integrated runtime, `src/laya_integrated.py::run_question(text, mode='rule-based')` — the same C1 entry point `tests/integrated_backtest.py` calls in-process. Classifier mode was NOT testable on this VM: no torch installed and no checkpoint exists (`models/` absent), so `mode='classifier'`/`'auto'` would fall back to rule-based anyway; rule-based is used explicitly and filed as such. No sealed / test-bank path was opened at any point. Nothing was modified except this report directory.")
L.append("**Why not `integrated_backtest.py`:** it scores only its four fixed suites (validation / kaanoon / 16q / brutal) and has no one-off-question mode, so it cannot run authored questions. This lane ran the harness's own entry point directly instead; the runner is `lane-a-run.py` and the raw output is `lane-a-run.json` (recompute, don't trust this file's numbers).")
L.append("## Headline (recomputed from `lane-a-run.json`, never estimated)\n")
L.append(f"- **Questions:** {S['n']} authored, all original (not copied from any test set).")
L.append(f"- **Exact-match pass rate: {S['exact']}/{S['n']} = {S['exact_rate']:.1%}** (4 exact: A07, A23, A24, A27 — two of them are empty-gold no-answer cases).")
L.append(f"- **Gold sections total:** {S['gold_total']} (avg {S['gold_total']/S['n']:.1f}/question). **System emitted:** {S['tp']+S['fp']} sections. **TP {S['tp']} / FP {S['fp']} / FN {S['fn']}**.")
L.append(f"- **Micro-precision {S['micro_precision']:.3f} / micro-recall {S['micro_recall']:.3f} / micro-F1 {S['micro_f1']:.3f}** (section-set scoring, same convention as the harness).")
L.append(f"- **Silent no-answer: {S['silent']}/{S['n']}** (A22 — gold 2 sections, system returned none). **Runtime errors: {S['errors']}. Prose missing: {S['prose_missing']}/32** (prose was produced for every question, including the silent one).")
L.append(f"- **Questions with ≥1 miss: {sum(1 for r in rows.values() if r['fn']>0)}/32. With ≥1 extra: {sum(1 for r in rows.values() if r['fp']>0)}/32.** Only 4/32 questions are clean on both sides.")
L.append("\n### Honesty note (two accuracies, per the brutal plan §0)")
L.append("This 12.5% is **end-to-end section-exact on my own authored gold** against the **rule-based extractor + frozen v4.3 graph**. It is NOT a classifier label accuracy and NOT a sealed number. It is consistent with the filed end-to-end ceiling: the post-fix oracle ceiling is 52.76% (2,035/3,857), so even a perfect classifier could not score above ~53% section-exact on corpus-style gold — and my layman gold is harder than corpus gold (multi-issue, non-HMA personal law, empty-gold cases). The 12.5% measures the *live rule-based pipeline*, whose extractor misses most of what the graph could in principle emit.")
L.append("\n### Sensitivity: the gwa-1890 convention question")
L.append("My gold treats `gwa-1890` as the guardianship-appointment route (third-party / non-HMA / removal-abroad / interim), following Kaanoon E01 (plain parent custody in an HMA proceeding → no gwa-1890) and the v4.3 role-distinguishing philosophy. The live graph instead emits it as a universal custody companion (v3_bundled). If that companion convention were adopted instead — i.e. an extra `gwa-1890` is forgiven wherever custody is asked — the exact rate would be **7/32 (21.9%)**, not 4/32. That is a convention decision for the coordinator / legal reviewer (PG-2 class), not a proven error; the 12.5% above is the number under my filed gold convention. The `hmga-1956-s6` extra on A04 (grandmother) is NOT convention-dependent: the v4.3 meaning text itself excludes non-parent natural guardianship.")
L.append("\n## Gold conventions (filed before scoring, so the misses are auditable)")
L.append("- Gold = substantive section ids only (no `proc-*` / `doc-*` ids, no `pwdva-12` application section), in Kaanoon-28 gold style.")
L.append("- `hma-27` only when an HMA proceeding (ss.9–13/13B) is pending or being filed together with the claim (D1 Option A, user decision 2026-11-27). Where a proceeding exists, stridhan is golded via `hma-27` only; where no proceeding exists, via `bns-316` only. This is the convention the corpus itself violates (OD-3: EN routes stridhan→hma-27, KN/Kanglish→bns-316) — my gold applies the D1 rule uniformly.")
L.append("- Parent custody: `hmga-1956-s6` + `welfare-principle` (+ `hma-26` if an HMA proceeding is pending; + `gwa-1890` if a guardianship route is in play). Third-party (non-parent) custody: `gwa-1890` + `welfare-principle`, never `hmga-1956-s6` (M4/M8 meaning).")
L.append("- Wife maintenance: `bnss-144`. `mwpsc-5/9` (application/order) excluded; `mwpsc-4` only. `sma-36/37/38` are STAGED in v4.3 (not wired to `kept_ids`) and are golded where they apply, to expose the un-emittable gap.")
L.append("- Two empty-gold questions (A23 succession, A24 name-change procedure) test correct no-answer behaviour; `pwdva-23` (A31) and `pwdva-20` in A02/A19 are filed gold-judgment calls (see the per-question notes).")
L.append("\n## Failure table (all 52 missed + 43 extra, by section)\n")
L.append("### Missed sections (FN = 52)")
L.append("| Section | Missed × | Questions |")
L.append("|---|---|---|")
from collections import Counter
fn = Counter(); fp = Counter()
for r in rows.values():
    fn.update(r["missed"]); fp.update(r["extra"])
for k, v in fn.most_common():
    qs_ = ", ".join(rid for rid, r in rows.items() if k in r["missed"])
    L.append(f"| `{k}` | {v} | {qs_} |")
L.append("\n### Extra / wrong sections (FP = 43)")
L.append("| Section | Extra × | Questions |")
L.append("|---|---|---|")
for k, v in fp.most_common():
    qs_ = ", ".join(rid for rid, r in rows.items() if k in r["extra"])
    L.append(f"| `{k}` | {v} | {qs_} |")
L.append("\n### Failure categories (missed-section instances only; each of the 52 FNs assigned once)")
L.append("| Category | Count | What it means |")
L.append("|---|---|---|")
L.append("| **C1 — Extractor misses the ask in plain words** | 24 | The issue/fact trigger never fires although the fact is stated plainly: mutual consent (A06), restitution (A10, A30), judicial separation (A11, A30), pending/being-filed proceeding (A06, A10, A20, A26, A30, A32), residence/lockout (A03, A16, A25), custody inside a settlement (A26), money fact (A31). One missed trigger collapses a whole branch (e.g. a missed proceeding fact kills hma-24 + hma-26 + hma-27 together). |")
L.append("| **C2 — No vocabulary for the concept** | 17 | No fact key / governing-law signal exists in the 28-key vocab, so the concept is unreachable from layman text: personal law (Muslim A12 ×4, Christian A13, Parsi A14, SMA A15, Foreign Marriage A29), void/nullity (A05, A20), widowed daughter-in-law (A16), senior-citizen maintenance (A17), interim guardianship (A18), adoption (A21), delayed birth registration (A32), child marriage (A22). |")
L.append("| **C3 — Graph gate / no Stage-2 route (facts present, section never emitted)** | 11 | `hma-27` A02 (no disposition at all in the trace although proceeding + stridhan were both supported); `bnss-144-3` + `bnss-146` A08 (CONDITIONAL by design, gated out); `pwdva-21` ×3 + `pwdva-23` (no Stage-2 disposition — forum-map refs only); `sma-36/37/38` (STAGED, not wired); `pwdva-20` A25 (gate unexplained from the saved trace). |")
L.append("| **Silent no-answer** | 1 question (A22) | Got `[]` with gold 2 sections; `issues = {}`. Counted inside C2 above (its 2 FNs) and listed separately here. |")
L.append("| **Wrong-section FPs** | 43 | `gwa-1890` ×12 (universal custody companion), `bnss-144` ×9 (fires on any money fact — incl. lump-sum-only A06, father-in-law claim A16, and alongside hma-24 despite the graph's own bnss-144 exclusion), `bns-316` ×6 (the mirror of the hma-27 miss: stridhan always routes criminal), `hmga-1956-s6` ×6 (incl. grandmother A04 and non-Hindu A12/A13/A15), `hma-13` ×4 (HMA default for non-Hindu marriages), `pwdva-20` ×2 (borderline, gold-convention), `births-deaths-act-1969` ×2 (wrong id — whole-Act id chosen over `rbd-1969-s13`), `pwdva-17` ×1, `welfare-principle` ×1. |")
L.append("\n## Top findings (ranked by fix leverage)")
L.append("1. **The extractor, not the graph, is the binding bottleneck on layman text (24/52 misses).** The 28-key rule-based extractor has no trigger for mutual consent, restitution, judicial separation, being-filed proceedings, residence/lockout phrasing ('threw me out' works in A02 but not A16; 'nowhere else to go' never works), or custody phrased as 'my son staying with me'. Every missed proceeding fact kills 3 sections at once. This is the same negation/anchor weakness the F1 verifier diagnosis found — now confirmed in the *live extractor*: 'we have no children' (A06) and 'no children' (A24) both yield `child_fact`/`minor_child` = **supported**, and `school_fees_fact` = supported with no school mentioned (A06).")
L.append("2. **Non-HMA personal law is a dead zone (5/5 questions fail, 0/15 personal-law sections emitted).** Muslim (A12), Christian (A13), Parsi (A14), SMA (A15) and Foreign Marriage (A29) questions all default to HMA sections (`hma-13`, `hmga-1956-s6`) because the vocab has no governing-law signal. The graph *has* the sections (`dmma-1939-s2`, `mwprda-1986-s3/s4`, `mwpma-2019-s3`, `divorce-act-1869-s10`, `pmda-1936-s34`, `sma-27`, `fma-1969-s18`) but they are registry-only references with no Stage-2 disposition and no extractor route. A classifier trained on the current 28-key vocab cannot fix this either — the keys do not exist.")
L.append("3. **Stridhan → `hma-27` is effectively unreachable in the live pipeline (1/6 gold cases).** `hma-27` fired only in A25, where `joint_property_claim` was also supported. In A02 the trace shows **no `hma-27` disposition at all** although `proceeding_pending_hma` and `stridhan_claim` were both supported. Hypothesis H-STRIDHAN: the Stage-2 `hma-27` route fires on `joint_property_claim`, not on `stridhan_claim`; stridhan alone always routes to `bns-316`. This matches the merge-report finding (graph emits `hma-27` in ZERO of the 355 stridhan records expecting it) and needs a Stage-2 code read by the fix lane to confirm.")
L.append("4. **Whole sections are un-emittable by construction.** `bnss-144-3` / `bnss-146` (gated: prose template + BNSS-order statute check pending), `pwdva-21` / `pwdva-23` (no Stage-2 disposition), `sma-36/37/38` (STAGED, not wired), `mwpsc-4` / `hama-19` / `gwa-12` / `jj-adoption-s61` / `pcma-2006-s3` / `rbd-1969-s13` / `fma-1969-s18` / `divorce-act-1869-s10` / `pmda-1936-s34` / `dmma-1939-s2` / `mwprda-1986-s3/s4` / `mwpma-2019-s3` / `sma-27` / `hma-11` (registry/forum-map references only). Any gold containing them is an automatic miss for the rule-based pipeline, whatever the extractor does. Separately, **PWDVA s.31 (breach of a protection order) has no id in the 83-section registry at all** (A31) — a coverage gap, not just a routing gap.")
L.append("5. **Systematic over-emission in the other direction.** `gwa-1890` fires on 12/32 questions where gold does not have it; `bnss-144` on 9; `bns-316` on 6; `hmga-1956-s6` on 6. The custody companion (`gwa-1890` + `hmga-1956-s6` + `welfare-principle` for any `custody_claim`) is the single largest FP source and directly produces the A04 grandmother error the v4.3 custody gate was built to prevent.")
L.append("6. **Correct no-answer behaviour works — twice.** A23 (succession, no graph route) and A24 (out-of-scope procedure) both correctly returned `[]`. The system does not invent sections for empty golds; its failures are wrong/missing sections on real questions, not hallucinated sections on empty ones. The one silent failure (A22, child marriage) is a vocab hole, not an over-cautious gate.")
L.append("\n## Per-question results\n")
L.append("| ID | Gold (n) | Got (n) | TP | FP | FN | Exact | Missed | Extra |")
L.append("|---|---|---|---|---|---|---|---|---|")
for rid in sorted(rows):
    r = rows[rid]
    L.append(f"| {rid} | {len(r['gold'])} | {len(r['got'])} | {r['tp']} | {r['fp']} | {r['fn']} | {'YES' if r['exact'] else 'no'} | {', '.join('`'+m+'`' for m in r['missed']) or '—'} | {', '.join('`'+e+'`' for e in r['extra']) or '—'} |")
L.append("\n## Questions, gold sections and cause hypotheses\n")
L.append("Full question text as run (verbatim from `lane-a-questions.json`). Gold reasons are one line per section. Category: the failure class from the table above.")
for rid in sorted(qs):
    q = qs[rid]; r = rows[rid]; cat, hyp = HYP[rid]
    L.append(f"\n### {rid} — {', '.join(q['angles'])} — {'EXACT' if r['exact'] else 'FAIL'} (TP {r['tp']} / FP {r['fp']} / FN {r['fn']})")
    L.append(f"> {q['text']}")
    L.append("**Gold:**")
    if q["gold"]:
        for sid, why in q["gold"].items():
            L.append(f"- `{sid}` — {why}")
    else:
        L.append("- *(empty — no section applies)*")
    if q.get("gold_note"):
        L.append(f"Gold note: {q['gold_note']}")
    L.append(f"**Got:** {', '.join('`'+s+'`' for s in r['got']) or '*(none)*'}")
    L.append(f"**Missed:** {', '.join('`'+s+'`' for s in r['missed']) or '—'} — **Extra:** {', '.join('`'+s+'`' for s in r['extra']) or '—'}")
    L.append(f"**Category:** {cat}. **Cause hypothesis:** {hyp}")
    L.append(f"Issues detected as requested: {', '.join(r['issues_requested']) or '*(none)*'}.")
L.append("\n## Method appendix (so the numbers can be re-derived)")
L.append("- Runner: `lane-a-run.py` (in this directory). For each question it calls `src.laya_integrated.run_question(text, mode='rule-based')` once, takes `sections` as the predicted set, and scores exact set match + TP/FP/FN against the gold in `lane-a-questions.json`. Raw output: `lane-a-run.json` (per-question gold/got/missed/extra/issues/facts/prose/error).")
L.append("- Scoring: exact = predicted set == gold set. Micro-P = TP/(TP+FP), micro-R = TP/(TP+FN), micro-F1 = harmonic mean. Silent = predicted set empty while gold non-empty. No sealed or test-bank file was read; the only external gold consulted for *convention calibration* (not copied) was `data/kaanoon_eval/heldout.jsonl` (Kaanoon-28, the honest proxy) and the D1 rule in `ground-truth/ground-truth-v2-hma27-A.json` (HMA s.27 fires only with a pending/being-filed HMA proceeding).")
L.append("- Verifications done beyond the run: (i) A02 `route_trace` re-read — `hma-27` has no disposition although `proceeding_pending_hma` + `stridhan_claim` are supported; (ii) A26 `route_trace` — `hma-27` gated (D2), custody issue not detected; (iii) `laya_v7_graph.py` greps — `bnss-144-3`/`bnss-146` CONDITIONAL+gated (lines 981–1030), `pwdva-21`/`pwdva-23`/`mwpsc-4`/`hama-19` forum-map/registry refs only, `sma-36/37/38` STAGED; (iv) negation probes on the exact A06/A24 texts — `child_fact`/`minor_child`/`school_fees_fact` = supported despite 'no children'.")
L.append("- Limits: rule-based extractor only (no torch, no checkpoint on this VM — classifier behaviour on these questions is untested and could differ in either direction). Gold is my own legal judgment on v4.3 meanings + the D1 rule; the `gwa-1890` companion convention and the `pwdva-20` borderline calls are flagged as judgment calls, with the sensitivity (7/32 if the companion convention is adopted) computed and stated above. `pwdva-20` in A25 (missed despite violence + hospital bill) is unexplained from the saved trace and is filed as needing a Stage-2 read, not as a settled cause.")
L.append("\n## Files")
L.append("- This report: `docs/hardcore/gap-hunt-10x/lane-a.md`")
L.append("- Questions + gold: `docs/hardcore/gap-hunt-10x/lane-a-questions.json` (32 questions, gold conventions header included)")
L.append("- Runner: `docs/hardcore/gap-hunt-10x/lane-a-run.py`")
L.append("- Raw run output: `docs/hardcore/gap-hunt-10x/lane-a-run.json`")
(D / "lane-a.md").write_text("\n".join(L) + "\n")
print("wrote", D / "lane-a.md", "lines:", len(L))

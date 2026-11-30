# Fix Lane 2 (P1) — Mechanical graph fixes, graph v4.4

- **Lane:** Fix Lane 2 (P1 — mechanical graph fixes), 10x accuracy push ordered 2026-11-30 ~06:23 IST
- **Date:** 2026-11-30
- **Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb` (local only — no GitHub push possible)
- **Plan source:** `docs/hardcore/gap-hunt-10x/lane-f.md` §4 P1 + §1.3; per-cluster evidence `lane-c.md`
- **Guardrails kept:** no file under `test-bank/sealed/` opened. No (b)-class cluster touched: the v4.3 pwdva-18 lockout limb is untouched, no bnss-144-3/146 or pwdva-12 emitted as a guess, no hma-13 + bnss-144 listed together in pending-HMA cases, hma-27 and the quarantined records untouched. No corpus, loader-derivation, or generator file modified. No silent label changes. Nothing committed (`git commit` not run).

## §0 — Result

**Graph v4.4, oracle ceiling 2,277 / 3,857 = 59.04%** (was 2,035 / 3,857 = 52.76%), exactly the expected +242. Zero newly mismatching records.

| | v4.3 (Lane C re-run) | v4.4 (this lane) | Δ |
|---|---|---|---|
| Exact | 2,035 / 3,857 = 52.76% | **2,277 / 3,857 = 59.04%** | **+242** |
| Mismatches | 1,822 | 1,580 | −242 |
| EN | 490 / 1,255 | 535 / 1,255 | +45 |
| KN | 831 / 1,401 | 937 / 1,401 | +106 |
| Kanglish | 714 / 1,201 | 805 / 1,201 | +91 |
| Add events | 1,700 | 1,585 | −115 |
| Drop events | 745 | 593 | −152 |

**Command used** (the filed F4 runner, unmodified — it measures whatever graph version is installed and records it in the output):

```
python3 docs/hardcore/oracle/run_corpus_oracle_v43.py \
    --input data/synthetic_v8/merged_post_f4.jsonl \
    --out docs/hardcore/oracle/corpus_oracle_v44_post_p1.json
```

Output:

```
n=3857 exact=2277 agreement=0.5904
per-language: {'en': {'n': 1255, 'exact': 535}, 'kn': {'n': 1401, 'exact': 937}, 'kn_roman': {'n': 1201, 'exact': 805}}
adds (top 8): {'hmga-1956-s6': 616, 'pwdva-18': 342, 'bnss-144': 298, 'pwdva-19': 159, 'pwdva-17': 95, 'hma-13b': 30, 'welfare-principle': 20, 'births-deaths-act-1969': 15}
drops (top 8): {'gwa-1890': 110, 'bnss-144-3': 74, 'pwdva-18': 70, 'bnss-146': 69, 'hma-13': 60, 'pwdva-12': 30, 'sma-28': 25, 'pwdva-21': 20}
```

## §1 — What was built

Versioning follows the v4.3 convention exactly: the JSON is the versioned record, the routing lives in code.

- **New file:** `graph/laya-crpc-bns-section-decision-tree-v4.4.json` (83 sections / 121 nodes / 157 edges, `version: v4.4`, `date: 2026-11-30`, `derived_from: v4.3`), built by the new `scripts/build_graph_v44.py` from the frozen v4.3. Verified: byte-identical to v4.3 except the six added `v44_change` fields (on `bns-316`, `hma-25`, `pwdva-23`, `hma-10`, `sma-23`, `bnss-144`) and the top-level version/note fields; the three `v43_change` fields are carried over untouched. `python3 scripts/build_graph_v44.py --check-only` reproduces the on-disk JSON byte-for-byte.
- **Routing:** `src/laya_v7_graph.py::evaluate_stage2_v7` (C5, C6, D2, D5) and the v7.2 merge in `src/laya_v72_integration.py::evaluate_v72_routes` (C7).
- **Version pins updated:** `GRAPH_V44_PATH` + `load_graph_v44()` added in `src/laya_v7_graph.py`; `load_graph_v43()` kept as the frozen-v4.3 loader (mirroring how v4.3 kept `load_graph_v42()`); `validate_kept_against_graph` now defaults to v4.4 (fallback `"v4.4"`). `tests/test_graph10x_wiring.py:279` updated `graph_version "v4.3"` → `"v4.4"` (a version pin, not behaviour — the only test edited).
- **No other files changed** by this lane (corpus, loader, generators untouched; v4.3 JSON untouched).

## §2 — Change log per fix

### C5 — suppress `bns-316` when `demand_made == denied` (70 adds → 0; 70 recovered)

- **Code:** `src/laya_v7_graph.py` §4 (Property & Stridhan slice). When `demand_made` is denied, bns-316 is now `inapplicable` with reason `v44_bns316_no_demand_made` (recorded in `gated_out`), checked before the `stridhan_held` / male-claimant branches.
- **Gate is on denied only, as specified — NOT positive-only.** Pre-change blast-radius check on the post-F4 corpus: 90 records have `demand_made` denied and **none** of them expects bns-316; all 329 records expecting bns-316 have it positive (264) or absent (65). A positive-only gate would have broken those 65.
- **Verification:** oracle adds `bns-316: 70 → 0`. Recovered records: 65 × `STR` + 5 × `JNT` families (e.g. LAYA8-JNT-0002, now kept `[]`).

### C6 — gate `hma-25` on `lump_sum_settlement` (25 adds → 0; 20 recovered)

- **Code:** `src/laya_v7_graph.py` §1 (Maintenance slice, decree branch). hma-25 is now `eligible` only when `lump_sum_settlement` is supported; a decree without it yields `inapplicable` with reason `v44_hma25_no_lump_sum_settlement` (recorded in `gated_out`). The post-decree bnss-144 branch in the same `if/elif` chain is **unchanged**, so decree-only records keep exactly the bnss-144 they already got. The `elif lump_sum:` conditional branch (lump sum without decree/HMA proceeding) is unchanged.
- **The other 5 C6 records are NOT recovered by this fix alone, as specified.** LAYA8-DIV-0022/0024/0026/0028/0030 (family SF-PR-15B) still mismatch after the fix, now with only the bnss-144 extra (`expected: []`, `got: ['bnss-144']`) — that extra is cluster C3e (money mentioned, no maintenance asked), a (c)-class key gap, not a C6 residue.
- **Pre-change blast-radius check:** 0 records in the post-F4 corpus expect hma-25 with decree supported and `lump_sum_settlement` not supported.
- **Verification:** oracle adds `hma-25: 25 → 0`. Recovered: 20 × `MNT` records (e.g. LAYA8-MNT-0071, now kept `['bnss-144']`).

### C7 — suppress the `pwdva-23` emission (20 adds → 0; 0 recovered, as predicted)

- **Code:** `src/laya_v72_integration.py::evaluate_v72_routes` (Lane 05 merge). `pwdva-23` is excluded from `kept_ids` via a new `_V44_SUPPRESSED = {"pwdva-23"}` set, with a `gated_out` note (`v44_pwdva23_suppressed_no_corpus_expectation`). The predicate `src/laya_v72_children.py::pwdva_section_23` is **preserved unchanged** — only the emission is suppressed — so a future `interim_order_asked` key can re-gate it instead of the rule being deleted (per Lane C). Its disposition stays in the v72 diagnostics / `candidates_before_gate` with its eligible status.
- **Why the merge layer, not the predicate:** `tests/test_v72_children.py` directly tests `pwdva_section_23` returning `eligible` on interim + prima-facie DV. That tests the predicate's own (legally sound) semantics, not the emission; suppressing at the merge keeps those tests green and the suppression reversible.
- **Verification:** oracle adds `pwdva-23: 20 → 0`. All 20 records (e.g. LAYA8-MUL-0041) still mismatch on their (b)-class residue (`expected: [hma-13, hma-24, pwdva-18, pwdva-19]`, `got: [hma-24, pwdva-17, pwdva-18, pwdva-19]` — hma-13 missing = C3c, pwdva-17 extra = C4b). Sole-cause 0, exactly as Lane C/F filed.

### D2 — route `judicial_separation_only` + `divorce_asked` denied → `hma-10` / `sma-23` (85 drops → 0; 85 recovered)

- **Code:** `src/laya_v7_graph.py` §2 (Matrimonial slice), new branch after the Lane 01 judicial-separation block. Fires only when (a) the Lane 01 block did **not** run (`_js_block_ran` — no `judicial_separation` issue wanted, no `judicial_separation_requested`, no `judicial_separation_act` in hma/sma), (b) `judicial_separation_only` is supported, (c) `divorce_asked` is denied, and (d) the `divorce` issue is **wanted** (see scoping note below). Routes to `hma-10` by default, `sma-23` when the Act is sma (case-insensitive). Reason code `v44_judicial_separation_only_no_divorce_asked`. The divorce block below is already guarded by `not js_only`, so no hma-13 can co-fire.
- **Scoping note — the `_wanted("divorce")` condition (measured, not assumed).** The task's literal condition (js_only + divorce_asked denied) cannot be applied bare at Stage 2: the runtime evidence path produces the *identical* Stage 2 fact shape for a pure judicial-separation ask, where Lane 01's Act-confirmation gate deliberately withholds hma-10 (no Act → no section; the ask is held for clarification). Applying the literal condition broke 5 tests in `tests/test_hma_judicial_separation.py` — `test_default_runtime_keeps_legacy_coverage` ("I want judicial separation." with no Act) and 4 subtests of `test_adjacent_context_does_not_award_new_route` ("My sister wants judicial separation.", "My spouse thinks I want judicial separation.", "Suppose I ask for judicial separation someday.", "I already have a decree for judicial separation."). Those tests encode correct runtime behaviour (a third-party ask and an already-granted decree must not award hma-10), not the D2 bug, so the tests were **not** changed — the branch was scoped instead. The discriminator is the `divorce` issue intent: on the oracle path all 85 D2 records carry the divorce issue as `requested` (FACT_TO_ISSUE maps `judicial_separation_only` → divorce), while on the runtime evidence path the same fact shape carries it as `uncertain` (the evidence module does not frame a pure JS ask as a divorce issue — that ask lives in Lane 01's request/Act flow). Verified: oracle D2 records with divorce issue wanted = 85/85, so the condition costs 0 on the oracle; all 5 failing runtime tests pass with it. The `_js_block_ran` guard additionally guarantees the branch never overrides a Lane 01 gate where Lane 01 is in play (e.g. "I want a judicial separation from my spouse…" with act=hma still routes via Lane 01).
- **Verification:** oracle drops `hma-10: 85 → 0`. Recovered: 85 × `DIV` records (e.g. LAYA8-DIV-0091, now kept `['hma-10']` via the oracle path). The SMA side has no corpus record behind it (all 85 expect hma-10); it is the symmetric route the graph's own hma-10 exclusions already name.

### D5 — add `child_maintenance_only` to the `bnss-144` maintenance trigger (67 drops → 0; 67 recovered)

- **Code:** `src/laya_v7_graph.py` §1 (Maintenance slice, `else` branch). The adult-child bar now fires **only** when `minor_child` is affirmatively **denied** (a verified adult child): `if is_denied(facts, "minor_child") and child_only:`. Previously it fired on `not minor_child_verified`, and `proved_true(minor_child, default=True)` returns False for the harness value `"unknown"` — so a merely unknown `minor_child` was treated as an adult child and blocked bnss-144. With `child_maintenance_only` + `money_fact` supported, the maintenance is for the child and the route is bnss-144. The reason code is unchanged (`adult_able_child_ineligible`). The post-decree branch above still uses `minor_child_verified` (unknown counts as unverified there), unchanged.
- **Pre-change blast-radius check:** all 107 post-F4 records with (`child_maintenance_only`, `money_fact`) supported expect bnss-144 (87 with `minor_child` absent → `[bnss-144]` alone; 20 with it supported → `[bnss-144, gwa-1890, welfare-principle]`); 0 expect anything without it. The hma-24 side-effect was also checked: 0 records have `child_maintenance_only` supported + `minor_child` not denied + a pending-HMA / being-filed+interim shape, so entering the `else` block can add no hma-24 anywhere it is not expected.
- **Verification:** oracle drops `bnss-144: 67 → 0`. Recovered: 67 × `CUST` records (e.g. LAYA8-CUST-0745, now kept `['bnss-144']`).

## §3 — Fold-in (NOT done): `births-deaths-act-1969` known over-emission

- **Not suppressed.** The parent-Act emission `births-deaths-act-1969` still adds ×15 (unchanged from v4.3) and is still expected by 0 records. Per the task and Lane F §4 P1.6, it is filed here as **known over-emission**, not silently fixed: the correct fix is to emit the specific `rbd-1969-s13/s15` sections once the D12 keys exist (`birth_registration_asked`, G10). Suppressing the parent Act now, with no specific section to replace it, would leave those 15 birth-registration records with no route at all.
- Oracle adds still show `'births-deaths-act-1969': 15`.

## §4 — Test results

**Full suite: 566 tests OK** (baseline before this lane, in this working copy, was also 566 OK — no test count changed).

```
python3 -m unittest discover -s tests -p "test_*.py"
Ran 566 tests in 11.372s
OK
```

**Harness self-test: PASS (0 failures).**

```
python3 tests/integrated_backtest.py --self-test
SELF-TEST: PASS (0 failures)
```

**Tests edited:** exactly one — `tests/test_graph10x_wiring.py:279`, the `graph_version` pin `"v4.3"` → `"v4.4"`. No test was edited for behaviour: the 5 judicial-separation failures produced by the first (literal) D2 formulation were resolved by scoping the D2 branch (see §2 D2 scoping note), not by changing the tests.

**Graph contract check:** `python3 scripts/check_graph_contract.py` still reports the same single UNCOVERED key as before this lane (`judicial_separation_requested`, A1 gate FAIL, exit 1). This lane adds no new fact keys and changes nothing there.

**Builder check:** `python3 scripts/build_graph_v44.py --check-only` reproduces the on-disk v4.4 JSON byte-for-byte.

**Probe records (all five, through the oracle path where applicable):**

| Record | Cluster | Before (v4.3) | After (v4.4) | Expected |
|---|---|---|---|---|
| LAYA8-JNT-0002 | C5 | `['bns-316']` | `[]` | `[]` |
| LAYA8-DIV-0091 | D2 | `[]` | `['hma-10']` | `['hma-10']` |
| LAYA8-MNT-0071 | C6 | `['hma-25', 'bnss-144']` | `['bnss-144']` | `['bnss-144']` |
| LAYA8-MUL-0041 | C7 | `[hma-24, pwdva-17, pwdva-19, pwdva-18, pwdva-23]` | `[hma-24, pwdva-17, pwdva-19, pwdva-18]` (pwdva-23 gone; hma-13 still missing + pwdva-17 extra = C3c/C4b residue) | `[hma-13, hma-24, pwdva-18, pwdva-19]` |
| LAYA8-CUST-0745 | D5 | `[]` | `['bnss-144']` | `['bnss-144']` |

## §5 — Oracle diff (v4.3 re-run → v4.4), full

Only the five P1 clusters moved; nothing else changed; **0 newly mismatching records**.

| Section | Adds v4.3 → v4.4 | Drops v4.3 → v4.4 |
|---|---|---|
| `bns-316` | 70 → **0** | — |
| `hma-25` | 25 → **0** | — |
| `pwdva-23` | 20 → **0** | — |
| `bnss-144` | 298 → 298 (unchanged — the 5 C6 non-sole-cause records keep their C3e extra) | 67 → **0** |
| `hma-10` | — | 85 → **0** |
| all others | unchanged | unchanged |

Recovered 242 records, by family: DIV 85 (D2), CUST 67 (D5), STR 65 + JNT 5 (C5), MNT 20 (C6 sole-cause). Newly mismatching: 0.

## §6 — Files changed by this lane (all uncommitted, as instructed)

- `graph/laya-crpc-bns-section-decision-tree-v4.4.json` (new)
- `scripts/build_graph_v44.py` (new)
- `src/laya_v7_graph.py` (C5, C6, D2, D5 routing + v4.4 version pins; `load_graph_v43()` kept)
- `src/laya_v72_integration.py` (C7 suppression in the v7.2 merge)
- `tests/test_graph10x_wiring.py` (version pin only)
- `docs/hardcore/oracle/corpus_oracle_v44_post_p1.json` (new oracle output)
- `docs/hardcore/gap-hunt-10x/fix-p1.md` (this report)

Untouched as required: v4.3 JSON, corpus (`data/synthetic_v8/*`), loader derivation, generators, hma-27, quarantined records, all (b)-class clusters (pwdva-18 lockout limb, bnss-144-3/146, pwdva-12, pending-HMA hma-13+bnss-144, `births-deaths-act-1969`).

## §7 — Notes for the parent / next lanes

1. The 59.04% figure is an **oracle ceiling** (graph vs corpus labels, OD-2 harness encoding), not model accuracy — same caveat as the 52.76% figure. The (b) decisions and the (c) keys still move it in either direction.
2. The D2 `_wanted("divorce")` scoping condition is the one deliberate deviation from the task's literal wording; it is measured (85/85 on the oracle, 5/5 runtime tests protected) and documented in §2. If a later lane wires a real `judicial_separation` issue into Stage 1, the condition should be re-checked, not assumed.
3. The 5 C6 non-sole-cause records (LAYA8-DIV-0022/0024/0026/0028/0030, SF-PR-15B) now mismatch only on the bnss-144 extra — they belong to the P2 `maintenance_asked` key work (C3e), not to this lane.
4. `run_corpus_oracle_v43.py` was reused unmodified per the task; its output file for this run is `corpus_oracle_v44_post_p1.json`. Note (runner gap, pre-existing): the runner initialises a `graph_version` variable but never writes it into the output JSON, so the output itself carries no version field — the installed version was confirmed separately via the decision dicts, which now report `graph_version: v4.4` with `graph_loaded: True`.

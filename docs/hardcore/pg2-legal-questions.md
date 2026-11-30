# PG-2 legal questions — Lane F4 (2026-11-29)

Questions for Nivedh / a legal reviewer, with the evidence from the
§4 oracle table (`docs/hardcore/oracle/oracle_table.md`, Lane H)
attached. The four quarantined clusters (Q-STR, Q-F5E2, Q-M2, Q-M6ii)
are UNDECIDED — the records are in `data/synthetic_v8/
quarantine_probe.jsonl` (948 records, question id per record) and are
NOT relabelled. The residual questions (Q-*) are graph/label
convention questions surfaced by the v4.3 re-runs; they do not block
training on the post-F4 corpus, but their answers would move the
52.76% ceiling.

## Quarantined clusters (undecided — records in the probe set)

### Q-STR — Stridhan / HMA s.27 cluster (355 records)

**Question:** when a wife's Stridhan (gold/cash/gifts given at
marriage, held by the husband's family) is sold or withheld AND an
HMA proceeding is pending, does HMA s.27 apply alongside BNS s.316,
or is s.316 alone the remedy? The corpus expects hma-27 in 617
records; 355 are stridhan-linked (including 85 expecting BOTH
bns-316 and hma-27 — sold + pending divorce, all EN). The graph's
own meaning for hma-27 is joint-only (see D1-2 correction), and its
`meaning.exceptions` warns that the record treats s.27 as the
Stridhan-return remedy while the section text covers only property
belonging JOINTLY to both spouses. Lane 1 keyword 8 over-read the
same way (now corrected). **Evidence:** oracle_table.md §5 and M8;
decisions.md OD-3 (stridhan cluster); HMA s.27 settled under D1-A
(application during pendency, verified from FAO (FC) 29/2022, HP HC,
31 Dec 2025) — D1-A settles *when* s.27 can be applied, not *what
property* it covers. **What decides it:** a legal call on whether
solely-owned Stridhan is within s.27's text at all. If no, the 355
records' hma-27 expectations are wrong and the cluster re-enters
training as bns-316-only; if yes (on some reading), the cluster
re-enters as labelled.

### Q-F5E2 — "Property acquired after marriage" (262 records)

**Question:** F5-E2: a flat bought jointly during the marriage, both
names on the papers, both paid; divorce pending; wife wants her share
decided with the divorce. The label expects hma-27. The graph's
hma-27 meaning (joint-only, corrected D1-2) fits the *joint*
ownership, but the oracle-table §5 tension is about *acquisition
time*: s.27 on its text covers property "presented at or about the
time of marriage" — does property acquired DURING the marriage (not
at/about the time of marriage) fall within it? **Evidence:**
oracle_table.md §5 (F5-E2/hma-27 tension); the F5-E2 worked example
in `docs/hardcore-plan-lanes/lane-02-template.md`. **What decides
it:** a legal call on the acquisition-time limb of s.27. Note the
text correction (D1-2) is independent of this call: the meaning now
says joint-only either way.

### Q-M2 — bnss-144 exclusivity for a pending-HMA interim ask (81 records)

**Question:** expected == [hma-24] only, with a pending HMA
proceeding + interim maintenance asked + money_fact. The runtime
additionally emits bnss-144 (subsistence maintenance) — oracle-19
F1-E3 shows the same shape (+bnss-144). Is bnss-144 (BNSS s.144,
the subsistence-maintenance route) available in parallel with an
interim-maintenance ask inside a pending HMA proceeding, or is
hma-24 exclusive there? **Evidence:** oracle_table.md M2;
oracle-19 F1-E3 (still mismatched under v4.3, quarantined shape).
**What decides it:** a legal call on parallel interim maintenance
routes (BNSS s.144 vs HMA s.24) inside a pending HMA proceeding.

### Q-M6ii — pwdva-22 vs pwdva-20 (250 records)

**Question:** `dv_injury_comp_asked` supported; label expects
pwdva-20 (monetary relief) WITHOUT pwdva-22 (compensation for
injuries from DV). The runtime emits both (pwdva-22 fires on
violence + dv_comp ask). Is pwdva-22 the correct companion whenever
DV-injury compensation is asked, or is there a shape where s.20
monetary relief is the remedy and s.22 compensation is not?
**Evidence:** oracle_table.md M6 (M6(ii) limb); oracle-19 F4-E2
(+bnss-144, +pwdva-22; still mismatched under v4.3, quarantined
shape). Note M6(i) (the 70 threat cases / protection_asked gap) is a
different, fact-key question — see Q-PROTECTION-ASK-KEY below.
**What decides it:** a legal call on the s.20/s.22 boundary for
injury-compensation asks.

## Residual questions (from the v4.3 re-runs — not quarantined)

### Q-LOCKOUT-S20 — Can a lockout ever trigger PWDVA s.20? (116 records)

The v4.3 pwdva-20 gate originally included a coercive lockout as a
DV signal; refinement 1 removed it. Measured: all 116 corpus records
whose only signal limb was a lockout do NOT expect pwdva-20, and zero
records expecting pwdva-20 rely on a lockout alone. The working
assumption is that a lockout's remedies route via s.17/18/19, not
s.20 monetary relief. If the reviewer answers yes (a lockout causes
compensable loss, e.g. rent elsewhere), the lockout limb goes back
into the pwdva-20 signal.

### Q-LOCKOUT-18 — Lockout without violence: pwdva-18 or not? (bundle split)

Same fact shape (lockout + residence_claim, no violence) expects
pwdva-18 in ~500 records and does NOT expect it in ~115 (SC-RES-01 /
05 / 09 / 10 / 12, SF-PR-06A, SF-MUL-01 on the no-18 side). No
fact-level rule distinguishes them — it is a bundle-level label
convention difference. The v4.3 gate keeps the lockout limb in the
pwdva-18 signal (removing it would break ~500 to fix ~115).
**What decides it:** a label-convention call — is a lockout alone
(without violence) a protection-order trigger, or only a
residence-order trigger?

### Q-CHILD-S18 — Violence against the child: the claimant's s.18? (65 records)

SC-CUS-08 records: the husband beats the 3-year-old daughter; the
graph routes pwdva-18 (via the dead-key derivation
`child_safety_risk` → `urgent_safety_risk`, which fires the pwdva-18
signal), while the labels expect custody-only [gwa-1890,
welfare-principle]. **Question:** does violence against the child
(not the claimant) trigger the *claimant's* s.18 protection order, or
is the child-endangerment routed only through custody/welfare?
Related: the dead-key derivation itself (Lane 02 design, probe-backed)
treats child danger as urgent safety for the claimant — is that the
intended reading?

### Q-RES17 — pwdva-17 in the residence-only bundle (65 records)

65 explicit-residence-order-only records expect [pwdva-18, pwdva-19]
WITHOUT pwdva-17, while the graph emits 17 on every residence claim
(and B-189 expects 17 present in a residence-only ask). Is s.17 (the
shared-household right) listed only when the right itself is at
issue, or is its omission in this bundle a label-side omission?
**What decides it:** a label-convention call. (Not fixed by gating
17 on explicit_res_only — that would break B-189.)

### Q-GWA-HMA26 — Both gwa-1890 and hma-26 in HMA-pending custody? (110 records)

All 110 records expect [gwa-1890, hma-26, welfare-principle] and get
[hma-26, hmga-1956-s6, welfare-principle]: the graph supersedes
gwa-1890 with hma-26 (`superseded_by_hma26_pending`) when an HMA
proceeding is pending. **Question:** does the label convention really
list both sections for HMA-pending custody, or is the graph's
supersession right and the labels over-list?

### Q-BNSS-SUBSECTION — bnss-144 vs bnss-144-3 / bnss-146 granularity (143 records)

74 records expect bnss-144-3 only and 69 expect bnss-146 only; the
graph emits the parent bnss-144. Is the parent section an acceptable
answer, or must the graph emit the sub-section (144(3) / 146)? A
granularity question for the classifier's label set, not a routing
error.

### Q-THREAT-LOCKOUT — Threat annotated as lockout (154 + 70 + 30 records)

Three shapes share one annotation question: the 154 husband-threat
M7-shape records ("he threatens to throw me out", no actual lockout),
the 70 threat-only pwdva-18 records ("stop him threatening me"), and
the 30 utility-cutoff records (RES-0071..: violence+lockout, expect
pwdva-17+19 WITHOUT pwdva-18). The corpus annotates threats as
`coercive_eviction_or_lockout`, and no fact distinguishes a threat
from an actual lockout. **What decides it:** either a new fact key /
annotation rule separating threat from lockout, or a convention call
that threats count as lockout (in which case the 30 utility-cutoff
records' missing pwdva-18 still needs explaining).

### Q-PROTECTION-ASK-KEY — Dedicated protection_asked / s.12-application key

The pwdva-18 gate's signal is a proxy (lockout / stay / dv_comp /
residence claim / urgent safety) because no dedicated
`protection_asked` or s.12-application fact key exists. The 70
threat cases and the Kaanoon E28 empty-expected-set are the direct
cost. **Question for the schema owner (coordinator):** add a
`protection_asked` (or pending-DV-proceeding) fact key? The same gap
affects KAN-E08 (Q-DV-PROCEEDING-FACT): the text says the DV case is
already ongoing, but no fact key records a pending DV proceeding, so
pwdva-20 was gated out there.

### Q-CHILD-AGE-KEY — Child-age fact key (616 records)

The custody under-five limb (HMGA s.6: mother for a child below
five) is not expressible in the 28-key vocab — no child-age fact.
The v4.3 role gate fixes only the 172 third-party records; 616
hmga-1956-s6 over-emissions remain (mother 465, father 85, wife 66),
and 75 mother+0-5 records do NOT expect it in the same bundles, so
even a child-age key would not close all of it without a convention
call. **Question for the schema owner:** add a child-age fact key,
and decide the label convention for mother+0-5 in the SC-CUS-
bundles that do not expect hmga-1956-s6?

### Q-ECONOMIC-ABUSE-KEY — Dedicated economic_abuse fact key

Economic control (taking wages / blocking bank access) is DV under
PWDVA s.3 Expl. I(iv) but has no dedicated fact key; the graph sees
it only via the strict-evidence blocker being explicitly denied
(`pwdva_monetary_basis_blocked`). Two `test_pwdva_evidence.py` cases
depend on that path. A dedicated key would make the pwdva-20 signal
observable in corpus/harness inputs (today the blocker key never
appears there).

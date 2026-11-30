# Fix Lane 5 — Kannada + Kanglish expansion (kn_expansion_10x) — report

**Lane:** Lane 5 (Kannada + Kanglish expansion) of the Laya 10x accuracy push
(ordered 2026-11-30 ~06:23 IST, escalated ~07:49 IST to 10+ lanes).
**Working copy:** `~/workspace/laya-v71-work`, branch `graph-10x`, HEAD `a0a1ecb`,
local only.
**Inputs read first:** `lane-b.md` (KN 0/16, Roman 0/16 — Stage-1 zero extraction;
Roman works only via English loanwords), `lane-f.md` (§3 G1 — the Kannada gap;
§4 P4 Tier 3), `fix-p2.md` (KN got vocab + auto-bind + enums but NO new KN
archetypes — needs Kannada authorship). No `fix-p4.md` exists yet in this copy
(checked 2026-11-30) — Tier 3 shapes were taken from `tier3_kn_10x.jsonl`
itself (150 multi-issue KN records: residence+custody, divorce+stridhan+
maintenance, residence+proceeding) and NOT duplicated here.
**Status:** BUILT + VERIFIED. 750 records, all bars pass (see §3).
**No commit made** (per guardrails). No sealed text opened. No graph, loader,
generator, or existing corpus file modified — the only files this lane created
are the three listed in §6.

## 0. What was built

`data/synthetic_v8/kn_expansion_10x.jsonl` — **750 records** (IDs
`LAYA8-KNX-0001`…`0750`), **375 Kannada script / 375 Roman Kanglish**,
2,266 bound facts. Every narrative was authored directly in Kannada for this
lane (KN script first; Roman is transliteration of the same Kannada — Kanglish
is Roman-script Kannada, not an English translation). Nothing is translated
from an EN template. Span offsets are computed mechanically (case-insensitive
find + uniqueness assertion; the stored span is the exact text substring),
never hand-written. Uniqueness is deterministic, not luck: inside one
language, record `j` carries a city sentence indexed by `j%8` and a closer
(or duration) indexed by `(j//8)%4` — the pair `(j%8, j//8)` determines `j`,
so no two records in one language can share a `question_text` (asserted in
the builder).

### ⚠️ PENDING-VERIFICATION — native-speaker check still open
Every record's provenance carries `generator_version:
"fix-kn-expansion-10x-1.0+kannada_check_needed"` (the tier3 precedent — the
`kannada_check_needed` marker lives in `generator_version` because
`schema_v8.json` provenance has `additionalProperties: false`, so no extra key
can be added there). The Kannada was authored by the agent from attested
corpus/Lane-B vocabulary, **not reviewed by a native speaker**. These records
ship as PENDING-VERIFICATION: do not treat their wording as native-verified
until the open native-speaker check lands.

## 1. Built counts per shape (counted from the built file)

| Shape | Total | kn | kn_roman | Notes |
|---|---|---|---|---|
| **S1 short (≤25-word) single-relief** | **300** | 150 | 150 | all ≤25 words (min 11, max 25) |
| S1 residence | 60 | 30 | 30 | lockout, no violence/protection ask → [pwdva-17, pwdva-19] |
| S1 maintenance | 60 | 30 | 30 | wife / child-only / wife+child → [bnss-144] |
| S1 custody | 60 | 30 | 30 | daughter / son / infant / two children → custody triple |
| S1 divorce | 60 | 30 | 30 | contested 24, mutual-consent 12 → [hma-13b], SMA 12 → [sma-27], HMA-named 12 → [hma-13] |
| S1 stridhan | 60 | 30 | 30 | MIL holds + demand refused / sold / mortgaged → [bns-316] |
| **S2 paraphrase, no legal keywords** | **150** | 75 | 75 | forbidden-word check: 0 hits (§3) |
| S2 custody-without-'custody' | 50 | 25 | 25 | "ನನ್ನ ಜೊತೆ ಇರಬೇಕು", never ಕಸ್ಟಡಿ/custody/ಪಾಲನೆ |
| S2 money-without-'maintenance' | 50 | 25 | 25 | "ಖರ್ಚಿಗೆ ದುಡ್ಡು ಬೇಕು", never ಜೀವನಾಂಶ/maintenance |
| S2 lockout-without-'residence' | 50 | 25 | 25 | "ಬಾಗಿಲು ಮುಚ್ಚಿ ಒಳಗೆ ಬಿಡುತ್ತಿಲ್ಲ", never ನಿವಾಸ/residence; incl. 32 threat-only (`lockout_is_threat_only` +) |
| **S3 minimal pairs** | **100** (50 pairs) | 50 | 50 | all 50 pairs V1-clean (§3) |
| S3 violence affirmed/denied | 40 (20 pairs) | 20 | 20 | flips only `violence`: [17,18,19] vs [17,19] |
| S3 maintenance asked/not-asked | 30 (15 pairs) | 16 | 14 | flips only `maintenance_asked`: [hma-13, bnss-144] vs [hma-13] |
| S3 demand made/not-made | 30 (15 pairs) | 14 | 16 | flips only `demand_made`: [bns-316] vs [] (empty-expected, C5 gate) |
| **S4 role reversal** | **100** | 50 | 50 | |
| S4 husband restitution | 20 | 10 | 10 | [hma-9] |
| S4 husband maintenance | 10 | 5 | 5 | [bnss-144] |
| S4 father custody | 20 | 10 | 10 | custody triple (see open convention §4) |
| S4 father divorce | 10 | 5 | 5 | [hma-13] |
| S4 parent maintenance | 20 | 10 | 10 | [hama-20, mwpsc-4] |
| S4 grandfather guardian | 20 | 10 | 10 | [gwa-1890, bnss-144] (Lane B KN-04 convention) |
| **S5 proceeding-mention** | **100** | 50 | 50 | all 100 carry a `proceedings[]` entry |
| S5 pending-HMA interim maintenance | 25 | 13 | 12 | [hma-24] |
| S5 pending-HMA custody | 25 | 12 | 13 | [gwa-1890, hma-26] (Q-GWA-HMA26) |
| S5 filed/pending DV protection | 25 | 13 | 12 | [pwdva-18] |
| S5 maintenance-order arrears | 25 | 12 | 13 | [bnss-146] |
| **TOTAL** | **750** | **375** | **375** | |

Per-cluster (v8 `cluster` field): `scope_negation_role` 200, `maintenance_enforcement`
160, `residence_lockout` 135, `custody_welfare` 135, `divorce_stage` 60,
`joint_property_stridhan` 60.

Expected-section totals: pwdva-17 150, pwdva-19 150, bnss-144 155, gwa-1890 175,
hmga-1956-s6 130, welfare-principle 130, bns-316 75, hma-13 76, pwdva-18 45,
hma-13b 12, sma-27 12, hma-24 25, hma-26 25, bnss-146 25, hma-9 20, hama-20 20,
mwpsc-4 20. **hma-27 in 0 records** (Q-STR/Q-F5E2 undecided — no hma-27 labels).

P2 key bindings (positive / negative): `minor_child_under_five` 99 / 90,
`maintenance_asked` 155 / 15, `demand_made` 75 / 15, `lockout_is_threat_only`
32 / 118, `protection_asked` 65 / 0, `proceeding_pending_hma` 50 / 0,
`pending_dv_proceeding` 25 / 0, `interim_asked` 25 / 0,
`existing_order_enforcement` 25 / 0, `harm_verbal_emotional` 25 / 0,
`mutual_consent` 12 / 0, `marriage_solemnized_under_hma` 12 / 0,
`marriage_solemnized_under_sma` 12 / 0, `restitution_asked` 20 / 0.
Enums: `governing_act` sma 12 / hma 12, `claimant_role` spouse 60 / parent 20 /
other 20, `claimant_sex` M 90 / F 10. Fact polarity overall: 2,008 positive /
258 negative. Empty-`expected_sections` (in-scope): 15 — all S3 demand-pair
B members, each carrying an `applies:false` bns-316 entry ("Considered and
rejected: no demand for the gold was made yet…", the corpus `applies:false`
pattern from LAYA8-MNT-0001).

## 2. Gold-routing conventions followed (graph v4.4 + decided rules)

- **Residence lockout alone → [pwdva-17, pwdva-19], no pwdva-18** (Q-LOCKOUT-18
  convention, fix-p3). pwdva-18 only where violence is present (S3 V-A) or a
  protection ask + filed/pending DV case exists (S5c).
- **Stridhan → bns-316 only with `demand_made` positive** (D1-A + C5 demand
  gate); demand-not-made → no bns-316, even with `stridhan_claim` positive
  (S3 D-B). No proceeding in any stridhan record, so the hma-27 branch never
  arises; hma-27 labelled nowhere.
- **Custody → [gwa-1890, hmga-1956-s6, welfare-principle]** (graph v4.4
  bundled companion, tier3 convention) for standalone custody asks, including
  children aged 6–12. `minor_child_under_five` is bound on every custody
  record (99 + / 90 −) so the age gate can be learned.
- **Pending-HMA custody → [gwa-1890, hma-26]** (Q-GWA-HMA26, fix-p3); pending-HMA
  interim maintenance → [hma-24] alone (no standalone bnss-144 ask is made in
  those texts — see §4).
- **SMA divorce → [sma-27]** only where the text names the Special Marriage
  Act (graph v4.4 requires explicit governing-act evidence); `governing_act`
  enum + `marriage_solemnized_under_sma` bound on those 12 records.
- **Grandparent guardian → [gwa-1890, bnss-144]** (Lane B KN-04 gold: no
  hmga-1956-s6, no welfare-principle for a non-parent claimant).
- **sma-27 and hama-20 section_context entries have no corpus precedent** —
  both ids exist in the graph v4.4 registry; their meaning/conditions were
  authored in the builder from the graph's own prerequisites
  (`graph_status: present_unreviewed`).

## 3. Verification (all counted from the built file)

| Check | Bar | Result |
|---|---|---|
| JSON Schema + cross-field (spans exact, expected == applies:true, ≤1 applies:false, refs resolve, keys in 68-key enum) | 0 errors | **0 errors** (750/750 normalised) |
| Loader validation (`train_v71_classifier.py --train-file kn_expansion_10x.jsonl --val-file dev.jsonl --check-data-only`) | OK, 0 malformed | **OK: train=750 val=617, 0 malformed facts** (2,266 bound facts, 125 with proceeding) |
| Shared 8-grams vs 16-Q / Brutal / Kaanoon (+ fixtures) | 0 | **0** (436 ref questions; per-file overlap 0 for all 7 files) |
| Max TF cosine vs any ref question | < 0.80 | **0.603** (LAYA8-KNX-0015 vs Brutal B-213) |
| Shared 8-grams vs Lane A/B seed questions (extra guard) | 0 | **0** |
| S1 word cap | all ≤25 | **300/300 ≤25** (min 11, max 25) |
| S2 forbidden words | 0 | **0** (custody: no ಕಸ್ಟಡಿ/custody/ಪಾಲನೆ; money: no ಜೀವನಾಂಶ/maintenance; lockout: no ನಿವಾಸ/residence) |
| S3 V1 minimal pairs | 50/50 clean | **50/50 clean** — every pair's bound-fact maps differ in exactly one (fact_key, person_id); all 50 pairs have different expected sections (V 20, M 15, D 15) |
| Duplicate question_text | 0 | **0** (750 unique) |
| Provenance pending-verification mark | 750/750 | **750/750** carry `+kannada_check_needed` |

Full numbers: `docs/hardcore/gap-hunt-10x/fix-kn-expansion-verify.json`
(produced by `scripts/verify_kn_expansion_10x.py`, modelled on
`verify_tier1_10x.py`). Sealed check not run — no sealed hash index exists in
this copy; the ingest refs check reports it as not run, never claimed as passed.

Two build-time defects found and fixed before delivery: (1) the 15 S3 D-B
records first shipped with empty `section_context`, which the schema rejects
(`minItems 1`) — fixed with the `applies:false` bns-316 entry above; (2) S3
pair texts first placed the closer before the flipped sentence — fixed so the
flipped sentence precedes the closer.

## 4. Open conventions / questions (filed, not decided here)

- **Q-HMGA-FATHER:** S4 father-custody records label the full custody triple
  including hmga-1956-s6, following the graph v4.4 companion (role-unchecked).
  Lane B RM-13 gold for a father claimant was [hma-9, hma-26] — but that case
  was restitution + custody-inside-proceeding, not a standalone custody ask.
  If the companion is later gated by claimant role, these 20 records flip.
- **Q-PENDING-HMA-24:** S5a interim-maintenance records label [hma-24] alone.
  Lane B KN-01 gold paired bnss-144 with hma-24 for a pending-HMA no-money
  story; these texts make no standalone maintenance ask, so bnss-144 is not
  labelled. If the convention goes the other way, these 25 records gain bnss-144.
- **Q-GWA-HMA26** (fix-p3, adopted): pending-HMA custody → [gwa-1890, hma-26].
- **Q-LOCKOUT-18 / Q-THREAT-LOCKOUT / Q-STR / Q-F5E2:** adopted as in fix-p3 /
  D1-A; still undecided at the legal level. Threat-only lockout records (32)
  label [pwdva-17, pwdva-19] with `lockout_is_threat_only` positive, per
  P2K-05 (which deliberately asserts no pwdva-18 position).
- **Kannada authorship caveat:** see §0. The city/duration/closer scaffolding
  ("ನಾವು ಬೆಂಗಳೂರಿನಲ್ಲಿ ವಾಸಿಸುತ್ತಿದ್ದೇವೆ", "ನಾನು ಏನು ಮಾಡಬೇಕು?") is deliberately
  repetitive by construction (it is what guarantees text uniqueness); the
  relief-bearing sentences vary. A native speaker should confirm the
  scaffolding reads naturally and that the Roman transliteration matches
  spoken Kanglish.

## 5. Guardrails kept

- No file under `test-bank/sealed/` opened; no training on test material
  (Kaanoon-28, Brutal-230, 16-Q, Lane A/B questions used only as refs; 0 shared
  8-grams verified, no A/B question text appears in any record).
- No hma-27 training or relabelling; no silent label changes; no new keys by
  registration alone (every bound key is a P2-produced head/enum in the schema
  enum; `being_filed` not needed here and left unbound).
- `data/synthetic_v8/tier3_kn_10x.jsonl` untouched (verified: no write to it);
  no modification to the graph, loader, generators, or any existing corpus file.
- No `git commit`.

## 6. Files created (this lane; all new, uncommitted)

- `data/synthetic_v8/kn_expansion_10x.jsonl` — the 750 records.
- `docs/hardcore/gap-hunt-10x/build-kn-expansion.py` — the builder (re-runnable;
  reproduces the file byte-for-byte: `python3
  docs/hardcore/gap-hunt-10x/build-kn-expansion.py`).
- `docs/hardcore/gap-hunt-10x/fix-kn-expansion-verify.json` — verification numbers.
- `scripts/verify_kn_expansion_10x.py` — the verifier.
- `docs/hardcore/gap-hunt-10x/fix-kn-expansion.md` — this report.

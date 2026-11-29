# Lane 03 — Statutory Meaning (graph-10x swarm)

Status: DONE 2026-11-28 ~20:40 IST. Branch `graph-10x`, working copy `~/workspace/laya-v71-work`.
Commit: see `git log` for `G10X-L03:` (SHA recorded in the coordinator's merge log; this file was
written before the commit — the commit SHA is in the lane's final report).

## Deliverables

1. `docs/graph10x_statutory_meaning.md` (1,370 lines) — one entry per section id:
   applies-when, conditions, exceptions, forum, limitation, statutory source
   (Act + section + India Code link where the record had one), verification status.
2. `graph/laya-crpc-bns-section-decision-tree-v4.2.json` — every one of the 83 section records
   gained a `meaning` object (applies_when / conditions / exceptions / forum / limitation /
   statutory_source / verification_status / verification_note) and a `conditions` list.
   Content is identical to the MD doc (both generated from one data file in this lane).
   Counts unchanged: 83 sections / 121 nodes / 157 edges. No original field was altered —
   verified by a scripted check (all pre-existing fields byte-identical after the patch, apart
   from Lane 02's one-line `graph_v41_note` PC-5 edit, which was already in the working copy
   and is preserved — see note below).
3. This state file.

## Coverage (measured, this lane)

- Sections covered: **83 / 83**
- text-verified (mirror): **50**
- partial: **13**
- unverified: **4**
- n/a — non-statutory record (procedure / document / court / timeline): **16**

## Method — READ THIS BEFORE TRUSTING ANY "VERIFIED" LABEL

- **India Code direct fetch FAILED in this lane.** The India Code bitstream endpoint returns an
  Akamai error page from this VM (curl: `<HTML><HEAD><TITLE>Error</TITLE></HEAD>`, errors.edgesuite.net)
  and `browser.open` on the HMA PDF timed out. **Nothing in this lane claims direct India Code
  verification.** "Text-verified (mirror)" means the operative text was seen in public bare-act
  reproductions returned by `browser.search` (indiankanoon.org, legalauthority.in, lawgratis.com,
  casemine.com, the Kerala Registration Department SMA mirror, the UN SMA mirror, samvidhan.co.in /
  edurev BNSS text) on 2026-11-28 and cross-checked against the existing graph record. A direct
  India Code re-check (from a network where indiacode.nic.in is reachable) is still owed for all
  50 mirror-verified entries.
- No statute text was invented. Where text was not retrieved, the entry says so and the meaning
  restates the existing (unreviewed) graph record only.
- No GPU/torch, no neural runs, no scores claimed. No 10/10 or 70% claim anywhere in this lane.

## HMA s.10 completeness (task item 3a)

- Old record was a title repeated four times (`when_used` / `relief` / `triggers` /
  `laya_question` all = "Hindu Marriage Act, 1955, s.10 (judicial separation)"): no grounds,
  no effect, no rescission, no conversion route, forum field only "HMA s.19 filing criteria".
- Now added, text-verified via mirrors: grounds = s.13(1) (+ s.13(2) for a wife) per s.10(1)
  as substituted by Act 68 of 1976; effect s.10(2) (no obligation to cohabit, marriage continues);
  rescission on either party's petition if just and reasonable; conversion to divorce under
  s.13(1A)(i) after one year of non-resumption; leprosy ground omitted by the 2019 amendment.
- Still missing: HMA s.19 territorial limbs (not text-verified this lane); human legal review.
- Stale-text hazard: the PRE-1976 s.10 text (own grounds list) still circulates on mirror sites
  (legalauthority.in reproduces it) — it is outdated and must not be cited.

## SMA ss.36–38 / HMA ss.36–38 staging (task item 3b)

- **The HMA has no ss.36–38** (the Act ends at s.29). The HMA equivalents are ss.24/25/26 —
  all LIVE, not staged. Any "HMA s.36/37/38" reference is an error; correct to HMA ss.24/25/26.
- SMA ss.36–38: text re-verified this lane via three independent mirrors each. "Staged" =
  predicates built and tested but NOT wired to `kept_ids`, no prose template, human legal review
  still required. To un-stage each: (1) wiring into `kept_ids` (Lane 02 / coordinator; Lane 05
  owns the children slice for s.38); (2) a prose template (Lane 04); (3) human legal review.
- Meaning gaps closed this lane: s.36 wife-only scope + 60-day disposal proviso; s.37(1) full text;
  s.38 interim/decree/post-decree powers. STILL OPEN: SMA s.37(2)–(3) (variation/rescission on
  change of circumstances; rescission on remarriage / unchaste life) is secondary-summary only and
  explicitly NOT modelled in the graph predicate — a human must confirm it against India Code and
  decide whether to model it before un-staging s.37.

## Biggest meaning gaps found

1. **HMA s.27 vs Stridhan (top gap).** The record treats s.27 as the Stridhan-return remedy, but
   the text covers only property "presented at or about the time of marriage" which "belongs
   jointly to both husband and wife". Solely-owned Stridhan sits outside s.27 on the text. The
   D1-A position (s.27 during pendency, not freestanding) is a frozen ground-truth finding, not a
   reading of the bare text. Needs human legal review before any prose claims Stridhan is
   recoverable "under s.27". Affects hma-27 and doc-stridhan-list-proof.
2. **India Code unfetchable** (see Method) — all 50 "verified" entries rest on mirrors.
3. **Four sections with no text at all:** BNS s.316 (punishment + limitation unknown), MWPSC s.12
   (option provision — content unknown), PMDA s.34 (judicial separation — grounds/effect unknown),
   FMA s.18 (foreign-marriage matrimonial relief — content unknown). Must not appear in any
   user-facing answer as if verified.
4. **BNSS s.147 title overstates the section.** s.147 is the free-copy + portability provision;
   coercive recovery (warrant/imprisonment) and the one-year arrears limit are s.144(3). Corrected
   in the bnss-147 and bnss-144-3 entries.
5. **Forum limbs not text-verified:** HMA s.19 and SMA s.31 territorial jurisdiction were not
   retrieved verbatim; every HMA/SMA forum field now says so. PWDVA s.27 and BNSS s.145 ARE verified.
6. **Summary-level sub-parts (flagged in their entries):** HMA s.25(3), s.12(2), s.13(2)
   sub-clauses; SMA s.37(2)–(3); BNSS s.146(3)(b)–(c); RBD s.13(3A) >2-year JMFC tier (rests on a
   search result citing a 2026 amendment, Act 12 of 2026 w.e.f. 1 Oct 2026 — not India-Code-checked).
7. Title-repetition pattern: several v4.2 records' `relief` fields still just repeat the title
   (sma-27a/28/36/37/38); their `prerequisites`/`exclusions` carry the real content. hma-10 was
   the worst case and is fixed.

## Tests (run after the JSON patch)

- `python3 -m tests.test_graph_v4`: **PASS — 34 sections / 66 nodes / 99 edges, 0 dangling, 7/7 frozen SHAs intact.**
- `python3 -m unittest discover -s tests -p "test_*.py"`: **545 tests OK** (baseline at swarm start
  was 462; other lanes have added tests since — all pass, 0 failures). One stdout line observed
  during the run — "TAUTOLOGY: gold provenance is graph-derived — refusing to score a pass (exit 3)"
  — is printed by a test itself, not a failure; the suite result is OK.
- Remote head checked before finishing: `git ls-remote https://github.com/Knnivedh/laya-family-law HEAD`
  = **91769ce** (unchanged). Nothing pushed (never push from this lane).

## Working-copy incident (for the coordinator)

- The first JSON patch (ensure_ascii=True) rewrote the whole file with `\uXXXX` escapes; it was
  redone with ensure_ascii=False (roundtrip-verified byte-identical against HEAD).
- Between the first patch and the re-patch, the working-tree JSON reverted to HEAD + Lane 02's
  one-line `graph_v41_note` edit (my patch was gone; the MD doc survived). Cause unknown — possibly
  another lane regenerated the file via `scripts/build_graph_v42.py`. The patch was re-applied and
  committed promptly after. If the JSON is regenerated again, this lane's `meaning`/`conditions`
  fields will be lost unless the builder is taught to preserve them (or the lane re-runs its
  generator from the data in the commit — the MD doc is the durable record).
- **Commit-scope note:** the committed JSON also contains Lane 02's uncommitted one-line
  `graph_v41_note` edit (PC-5 resolution note), because it was already in the working copy when
  this lane patched the file. That line is preserved verbatim and is Lane 02's content, not Lane 03's.
  Lane 02's own commit of that line will be a no-op. No other lane's files were staged or touched:
  `git add` used exact paths only (this lane's MD doc, state file, and the v4.2 JSON).

## Still missing / blocked

- Direct India Code verification for all 50 mirror-verified entries + the 13 partial + 4 unverified
  (needs a network where indiacode.nic.in bitstream is reachable, or the live browser).
- BNS s.316, MWPSC s.12, PMDA s.34, FMA s.18 section texts (unfetched).
- HMA s.19 / SMA s.31 territorial-jurisdiction text.
- Human legal review sign-off for every section (this lane does not remove that gate).
- SMA ss.36–38 un-staging (wiring + prose templates + human review) — owned by Lanes 02/04/05
  and the coordinator, not this lane.

## Addendum — Lane 02 regeneration wiped the JSON patch (fixed)

- Commit `ccf5648` (first G10X-L03 commit) did NOT contain the `meaning`/`conditions` fields in
  the JSON: Lane 02 committed `66a308b` at ~14:42 IST, regenerating the v4.2 JSON via
  `scripts/build_graph_v42.py` (2,014 lines changed), which wiped this lane's patch from the
  working copy between the patch and the commit. The pre-commit check caught it ("records with
  meaning: 0") but the commit went ahead anyway — that was this lane's error; the check should
  have stopped the commit.
- Fix: the patch was re-applied on top of the Lane 02 base (same 83 section ids, same counts,
  same formatting — verified by scripted check: only `meaning` + `conditions` added, no original
  field altered) and committed as the follow-up G10X-L03 commit. The MD doc was unaffected
  throughout (committed intact in `ccf5648`).
- Lesson for the coordinator: any lane that regenerates `graph/laya-crpc-bns-section-decision-tree-v4.2.json`
  from `scripts/build_graph_v42.py` silently drops other lanes' record-field edits. The builder
  should be taught to preserve unknown record fields, or lanes must re-apply after a regeneration.
  This lane's generator (`/tmp/l03_generate.py` + data in `/tmp/l03_meanings.py`) re-applies the
  patch in seconds, but those scratch files live in /tmp and will not survive a VM restart —
  the MD doc is the durable record of the content.

## Addendum 2 — builder fix: the suite itself was wiping the JSON (fixed)

- The follow-up commit `093d35b` contains ONLY the state file: the full unit suite run between
  the re-patch and `git add` wiped the JSON again, so there was nothing to stage — and the
  suite itself FAILED with 1 failure that run. Root cause, found by this lane:
  `tests/test_graph10x_wiring.py::test_v42_builder_reproduces_the_on_disk_json` (Lane 02) runs
  `scripts/build_graph_v42.py`, which rebuilds every section record from v4.1 + the route
  registry and rewrites the JSON. The builder knew nothing about Lane 03's `meaning` /
  `conditions` fields, so every suite run dropped them — and the test then failed its own
  byte-identical assertion (before != after) precisely because the fields existed.
- Fix (this lane, minimal, flagged to the coordinator): `scripts/build_graph_v42.py` now
  carries over exactly `meaning` and `conditions` per section id from the on-disk v4.2 JSON
  before writing, in the same key order Lane 03 writes them. A rebuild of a patched file is
  now byte-identical. Verified: full suite **545 tests OK** (including the previously failing
  builder test), and the JSON still has **83/83 `meaning` and 83/83 `conditions` AFTER the
  suite run**; frozen check 7/7 intact.
- The commit message on `093d35b` says "unit suite OK" — that was true of the earlier 545-OK
  run but NOT of the run immediately before that commit (1 failure, caused as above). The
  failure is now fixed at its root, not re-run away. The coordinator should note the corrected
  test record: 545 OK after the builder fix.
- Cross-lane note: the builder edit touches Lane 02's area (they own the PC-5 builder change).
  It is a 21-line additive carry-over that changes no builder behaviour when no Lane 03 fields
  exist. Flagged here for Lane 02 / coordinator review at merge.

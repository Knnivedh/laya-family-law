# Lane 05 — REVIEW PACK (Graph-10x swarm)

- Lane: 05 REVIEW PACK. Working copy `~/workspace/laya-v71-work`, branch `graph-10x`. No push to GitHub, ever (coordinator/main agent owns pushing). Main untouched.
- Date: 2026-11-28.

## Deliverables (this lane only)

- `docs/graph10x_review_pack.md` — human-readable review pack, 71 entries (§1–§71).
- `docs/graph10x_review_pack.json` — machine-readable twin, same 71 entries, same content (generated from the same data; verified: every pack route id appears in the MD, all 71 entries UNREVIEWED with blank sign-off blocks).
- This state file: `docs/graph10x_swarm_state/lane-05-review-pack.md`.

## Routes covered

- **71 / 71** routes from `docs/v72_route_registry.json` (all of them).
- By lane: lane-01: 7, lane-02: 8, lane-03: 8, lane-04: 12, lane-05: 17, lane-06: 19.
- By type: section 61, forum-rule 3, gate 2, gap-handoff 5.
- Registry route ids were missing for 37 routes (lane-03/04/05 entries); the pack assigns stable derived ids of the form `v72-<lane>-<section_id>[-aspect<N>]` and records the registry id where one exists. The derived ids are pack-only identifiers, not registry ids — the coordinator should not treat them as canonical route ids.

## Verification counts (this lane, 2026-11-28)

- **verified-heading: 37** — section number + heading confirmed in the India Code arrangement of sections of a fetched PDF. Operative conditions still need reading by the reviewer.
- **verified-operative: 4** — operative text read verbatim in this lane: FCA ss.3/7/8 (1 route), MWPRDA ss.3–4 (2 routes), MWPMA ss.3–4 (1 route).
- **verified-operative-partial: 2** — BNS s.316 and s.358 (operative openings read verbatim; remainder not re-read).
- **Total verified at heading level or better: 43.**
- **Unverified: 28** (see list below). Every entry stays **UNREVIEWED** — 71/71 unreviewed, all sign-off blocks blank. No route is claimed reviewed, approved or signed off anywhere in the pack.

### Sources fetched successfully from India Code (this lane)

SMA 1954 (crawl 2025-07-29); PWDVA 2005 via fetchable bitstream copy (fresh crawl 2026-11-28 — the registry's upload.indiacode.nic.in link returned Page not found); BNSS 2023 (crawl 2026-01-06); BNS 2023 (crawl 2025-11-25); Family Courts Act 1984 (crawl 2024-06-17); HAMA 1956 (crawl 2026-08-18); MWPRDA 1986 (crawl 2025-01-31); MWPMA 2019 (crawl 2026-06-18); Foreign Marriage Act 1969 (crawl 2025-05-27); RBD Act 1969 (crawl 2024-11-27). Rajnesh v. Neha judgment fetched from api.sci.gov.in (crawl 2024-12-20); overlapping-jurisdiction guidelines and the mandatory Affidavit of Disclosure confirmed in the text.

### Unverified routes (28) — reviewer priority

- HMA (6): `v72-l01-hma-10`, `v72-l01-hma-13a`, `v72-l01-hma-19-forum`, `v72-lane-04-hma-11`, `v72-lane-04-hma-12`, `v72-l01-governing-act-gate` — India Code HMA PDF fetch timed out; lane-01 also states operative text was not re-read.
- GWA (4): `v72-lane-05-gwa-7`, `gwa-9`, `gwa-12`, `gwa-17` — fetch timed out; lane-05 states operative text not re-read.
- HMGA (2): `v72-lane-05-hmga-1956-s6`, `hmga-1956-s13` — fetch timed out; lane-05 states operative text not re-read.
- MWPSC (4): `v72-lane-05-mwpsc-4`, `mwpsc-5`, `mwpsc-9`, `mwpsc-12` — fetch timed out (same timeout lane-05 recorded, not retried).
- Divorce Act 1869 (2): `divorce-act-1869-s10`, `divorce-act-1869-s22` — fetch timed out.
- PMDA 1936 (2): `pmda-1936-s32`, `pmda-1936-s34` — fetch timed out.
- DMMA 1939 (1): `dmma-1939-s2` — source is an India Code browse/handle page, not fetched; no operative text read.
- JJ Act (1): `jj-adoption-s61` — registry upload link returned Page not found; secondary sources corroborate s.61 text but India Code copy not fetched.
- PCMA (2): `pcma-2006-s3`, `pcma-2006-s12` — registry upload link returned Page not found; secondary sources corroborate ss.3/12 text but India Code copy not fetched.
- Succession / state law (4): `hsa-intestate`, `isa-testate` (CITATION DEFECT — both cite the same India Code handle URL 123456789/1713), `muslim-succession` (no single statute — personal law), `state-law-input` (source is a Uttarakhand government-orders index page, not a statute).

## What a human reviewer still needs

1. Verify all 28 unverified routes from the official India Code copies (or the correct official source), starting with HMA — the largest unverified block (6 entries) and the governing-act gate.
2. Read operative text verbatim for the 37 heading-verified routes; confirm conditions, provisos, time bars (notably SMA s.29 one-year bar, s.25 provisos, PCMA s.3 two-year window) and forum rules.
3. Resolve the HSA/ISA shared-citation defect with correct separate India Code citations.
4. Verify Prabha Tyagi v Kamlesh Devi paras 58–62 from the judgment text before approving any former-shared-household residence claim (PWDVA ss.17/19).
5. Confirm the Rajnesh disclosure direction stays a maintenance-only guard (never cited for stridhan/custody/residence/divorce).
6. Decide the 3 staged SMA routes (ss.36, 37, 38 — predicates built, NOT wired to kept_ids) and the 5 gap handoffs (whether each belongs in the graph at all).
7. Confirm commencement/amendment dates the registry states but this lane did not fetch (BNSS/BNS 1 July 2024 notifications; HMA s.13A 1976 insertion; SMA amendments).
8. Note: fetched India Code copies carry crawl dates from 2024-06-17 to 2026-08-18 (PWDVA fresh 2026-11-28); amendments after a copy's crawl date would not be visible — reviewer should check the current India Code text.

## Guardrails observed

- No frozen files touched (no graph v2/v3 JSONs, ground-truth, brutal bank, sealed sets, `tests/test_graph_v4.py`, `tests/test_prose_renderer_v2.py`); no sealed-set text opened.
- No statute text invented; prior-lane "operative verified" claims are recorded as prior-lane claims where this lane did not re-read the text (SMA ss.22–38; HAMA ss.20–22).
- No scores claimed; no 10/10 or 70% claim anywhere (the pack states this explicitly).
- No GPU/torch work.
- Committed only my own 3 files with `git add <exact paths>`; commit prefix `G10X-L05:`.

## Test / remote-head results

- Full unit suite 2026-11-28: `python3 -m unittest discover -s tests -p "test_*.py"` — **462 tests, OK** (matches the 32f4ffa baseline; no regressions from this lane, which adds docs only).
- Remote head check 2026-11-28: `git ls-remote https://github.com/Knnivedh/laya-family-law HEAD` — **91769ced290e53a2829b2e0fcab34a841d69b7e9**, i.e. still 91769ce. No rebase/merge needed.
- Commit: only `docs/graph10x_review_pack.md`, `docs/graph10x_review_pack.json`, `docs/graph10x_swarm_state/lane-05-review-pack.md`, prefix `G10X-L05:`. Other lanes' untracked files in the working copy were not added.

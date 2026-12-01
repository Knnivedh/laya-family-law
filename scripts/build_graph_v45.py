#!/usr/bin/env python3
"""Build graph v4.5 from frozen v4.4 — Stage-2 coverage expansion to the key
legal sets flagged missing by docs/statutory-gaps-government-sources.md.

New sections (7), every one sourced from the repo's own verified gap registry
and marked verification_status = "unreviewed_pending_lawyer_review":
  hma-13a   HMA 1955 s.13A  alternate relief (judicial separation instead of divorce)
  hma-19    HMA 1955 s.19    forum / venue of the matrimonial petition
  sma-31    SMA 1954 s.31    forum of the SMA petition (District/Family Court)
  bnss-531  BNSS 2023 s.531  savings: pre-1-Jul-2024 pending CrPC s.125 proceedings
  bns-358   BNS  2023 s.358  savings: pre-1-Jul-2024 IPC offences
  crpc-125  CrPC 1973 s.125  legacy maintenance (replaced by BNSS s.144)
  ipc-406   IPC  1860 s.406  legacy criminal breach of trust (replaced by BNS s.316)

RUNTIME NOTE: v4.4 stays the live registry (src/laya_v7_graph.py). Until the
family-law reviewer signs these routes off, each new section is a HANDOFF-ONLY
route: the router must never disposition it on its own; the prose renderer
emits the handoff template. Wiring v4.5 into the runtime is a separate,
post-review step.

Run from the repo root:  python3 scripts/build_graph_v45.py [--check-only]
Writes graph/laya-crpc-bns-section-decision-tree-v4.5.json (bytes, LF).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
V44_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.4.json"
V45_PATH = REPO_ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.5.json"

UNREVIEWED = "unreviewed_pending_lawyer_review"
HANDOFF_NOTE = ("handoff-only route (no router disposition) until the family-law "
                "reviewer signs off; see docs/dev-cases-180-protocol.md")

AC_HMA = "Hindu Marriage Act, 1955"
AC_SMA = "Special Marriage Act, 1954"
AC_BNSS = "Bharatiya Nagarik Suraksha Sanhita, 2023"
AC_BNS = "Bharatiya Nyaya Sanhita, 2023"
AC_CRPC = "Code of Criminal Procedure, 1973 (repealed 1 July 2024)"
AC_IPC = "Indian Penal Code, 1860 (repealed 1 July 2024)"


def sec(sid, act, section, title, lane, when_used, triggers, keywords,
        prerequisites, exclusions, court, escalate, relief, laya_q,
        related, statutory_source, v45_note):
    return {
        "id": sid, "act": act, "section": section, "title": title, "lane": lane,
        "verification_status": UNREVIEWED,
        "when_used": when_used,
        "triggers": triggers, "keywords": keywords,
        "prerequisites": prerequisites, "exclusions": exclusions,
        "court": court, "escalate_rule": escalate, "relief": relief,
        "laya_question": {
            "type": "choice",
            "question": laya_q["question"],
            "options": laya_q["options"],
            "scoring_note": laya_q["scoring_note"],
        },
        "precedent": HANDOFF_NOTE,
        "related_sections": [{"section_id": r, "relationship": rel} for r, rel in related],
        "meaning": {
            "applies_when": when_used,
            "conditions": prerequisites,
            "exceptions": exclusions,
            "forum": court,
            "statutory_source": statutory_source,
            "verification_status": UNREVIEWED,
            "verification_note": v45_note,
        },
        "conditions": prerequisites,
        "v45_change": {"reason_code": sid + "_handoff_unreviewed", "gate": v45_note},
    }


def build() -> dict:
    g = json.loads(V44_PATH.read_text(encoding="utf-8"))
    existing = {s["id"] for s in g["sections"]}
    new_nodes, new_edges = [], []

    def add_section(record, node_lane, node_id, question, parent, condition):
        assert record["id"] not in existing, record["id"]
        g["sections"].append(record)
        existing.add(record["id"])
        new_nodes.append({
            "node_id": node_id, "lane": node_lane, "type": "leaf",
            "section_ids": [record["id"]],
            "question": question,
            "handoff_only": UNREVIEWED,
            "v45_note": HANDOFF_NOTE,
        })
        new_edges.append({"from": parent, "to": node_id,
                          "lane": node_lane, "condition": condition,
                          "handoff_only": UNREVIEWED})

    # 1. HMA 13A — alternate relief in a divorce proceeding.
    add_section(
        sec(
            "hma-13a", AC_HMA, "13A", "Alternate relief in divorce proceedings", "matrimonial",
            "In any divorce proceeding pending before it, the court may pass a decree of judicial "
            "separation instead of a decree of divorce where it considers it just to do so.",
            ["divorce but keep marriage", "judicial separation instead of divorce",
             "one more chance before divorce"],
            ["alternate relief", "judicial separation", "divorce withdrawn"],
            ["A divorce petition under HMA s.13 or s.13B is pending",
             "The court considers it just to pass a judicial-separation decree instead of divorce"],
            "Does NOT dissolve the marriage — it is a decree of judicial separation with the "
            "possibility of later rescission under s.10 of the HMA; not a standalone route.",
            "Family Court", "A human lawyer must review; the route is handoff-only.",
            "Decree of judicial separation in lieu of divorce.", 
            {"question": "Is a divorce petition already pending, and is the petitioner open to a "
                        "judicial-separation decree instead of divorce?",
             "options": ["Yes", "No", "Unclear"],
             "scoring_note": "Handoff-only until lawyer review."},
            [("hma-13", "divorce petition the alternate relief can replace"),
             ("hma-13b", "mutual-consent divorce alternate"),
             ("hma-10", "judicial separation as a standalone route")],
            "https://www.indiacode.nic.in/bitstream/123456789/12232/1/the_hindu_marriage_act%2C_1955.pdf",
            "HMA s.13A verified in docs/statutory-gaps-government-sources.md §1; text unreviewed by a lawyer.",
        ),
        "matrimonial", "matrimonial:hma-13a-leaf",
        "Alternate relief: judicial separation instead of divorce?",
        "matrimonial:v72-matrimonial-choice",
        "divorce petition pending and the applicant may accept a judicial-separation decree instead",
    )

    # 2. HMA 19 — forum / venue.
    add_section(
        sec(
            "hma-19", AC_HMA, "19", "Determine of court where petition to be presented", "procedure",
            "A matrimonial petition under the HMA is presented to the district court within whose "
            "jurisdiction the marriage was solemnized, or where the respondent resides, or where "
            "the parties last resided together, or (where the respondent is the husband) where "
            "the applicant wife resides.",
            ["which court should I file in", "jurisdiction for divorce petition"],
            ["venue", "jurisdiction", "where to file"],
            ["The petitioner is filing an HMA matrimonial petition",
             "One venue ground from s.19 applies (solemnization / respondent / last residence / "
             "wife's residence for a husband-respondent petition)"],
            "Does NOT choose the court by the applicant's preference alone; does not apply to "
            "Special Marriage Act petitions (see SMA s.31).",
            "District Court / Family Court (s.19 of the HMA and s.7 of the Family Courts Act, 1984)",
            "Where the husband's current residence is unknown, ask it — do not assume jurisdiction.",
            "Confirmation of the proper court for the petition.",
            {"question": "Where was the marriage solemnized, and where do the spouses / the "
                        "respondent now reside?",
             "options": ["Bengaluru / known venue", "Unknown", "Outside India"],
             "scoring_note": "Handoff-only until lawyer review."},
            [("proc-court-family-court", "the forum the graph picks for HMA matters"),
             ("sma-31", "the equivalent venue rule for SMA petitions")],
            "https://www.indiacode.nic.in/bitstream/123456789/12232/1/the_hindu_marriage_act%2C_1955.pdf",
            "HMA s.19 verified in docs/statutory-gaps-government-sources.md §1; text unreviewed by a lawyer.",
        ),
        "procedure", "procedure:hma-19-forum-leaf",
        "HMA s.19 venue for the matrimonial petition?",
        "procedure:court-selection",
        "user asks which court to file an HMA matrimonial petition in",
    )

    # 3. SMA 31 — forum.
    add_section(
        sec(
            "sma-31", AC_SMA, "31", "Court to which application to be made", "matrimonial",
            "A petition under the Special Marriage Act is presented to the district court within "
            "the local limits of whose ordinary jurisdiction the petitioner resides; where a "
            "Family Court has been established it has jurisdiction under s.7(1) of the Family "
            "Courts Act, 1984.",
            ["which court for SMA petition", "jurisdiction for civil marriage divorce"],
            ["venue", "jurisdiction", "Special Marriage Act court"],
            ["A petition under the Special Marriage Act, 1954 is being filed",
             "The petitioner's residence fixes the district court"],
            "Does NOT apply to HMA petitions (see HMA s.19); does not by itself decide the merits.",
            "District Court / Family Court (SMA s.31 with FCA 1984 s.7(1))",
            "A human lawyer must review; the route is handoff-only.",
            "Confirmation of the proper court for the SMA petition.",
            {"question": "Where does the SMA petitioner reside?",
             "options": ["Bengaluru / known venue", "Unknown", "Outside India"],
             "scoring_note": "Handoff-only until lawyer review."},
            [("proc-court-family-court", "the forum the graph picks for SMA matters"),
             ("hma-19", "the HMA venue rule")],
            "https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf",
            "SMA s.31 verified in docs/statutory-gaps-government-sources.md §1; text unreviewed by a lawyer.",
        ),
        "matrimonial", "matrimonial:sma-31-forum-leaf",
        "SMA s.31 venue for the petition?",
        "matrimonial:v72-sma-hma-choice",
        "user asks which court for a Special Marriage Act petition",
    )

    # 4. BNSS 531 — savings (pending CrPC 125 proceedings).
    add_section(
        sec(
            "bnss-531", AC_BNSS, "531", "Savings — applications pending before 1 July 2024",
            "procedure",
            "An application under section 125 of the Code of Criminal Procedure, 1973 that was "
            "instituted before 01.07.2024 and was pending at the commencement of the BNSS "
            "(S.O. 848(E), 23.02.2024) continues under the old law.",
            ["my CrPC 125 case is still pending", "case filed before July 2024"],
            ["savings", "pending CrPC 125 application", "commencement"],
            ["A CrPC s.125 application was instituted before 01.07.2024",
             "It was still pending at BNSS commencement"],
            "Does NOT keep new post-commencement applications under the CrPC — those go under "
            "BNSS s.144; does not decide maintenance merits.",
            "Magistrate (same court where the CrPC s.125 application is pending)",
            "A human lawyer must review; the route is handoff-only.",
            "Confirmation that the pre-2024 application continues under the old law.",
            {"question": "Was the maintenance application instituted before 1 July 2024 and is "
                        "it still pending?",
             "options": ["Yes", "No", "Unclear"],
             "scoring_note": "Handoff-only until lawyer review."},
            [("crpc-125", "the legacy provision the application was filed under"),
             ("bnss-144", "the current provision for new applications")],
            "https://www.indiacode.nic.in/indiacode/handle/123456789/20099?view_type=browse",
            "BNSS s.531 verified in docs/statutory-gaps-government-sources.md §1; text unreviewed by a lawyer.",
        ),
        "maintenance", "maintenance:bnss-531-savings-leaf",
        "Pre-1-Jul-2024 pending CrPC s.125 application (savings)?",
        "maintenance:maintenance-root",
        "maintenance case filed before 1 July 2024 under the old CrPC and still pending",
    )

    # 5. BNS 358 — savings (pre-commencement IPC offences).
    add_section(
        sec(
            "bns-358", AC_BNS, "358", "Savings — offences committed before 1 July 2024",
            "stridhan",
            "An offence committed before 01.07.2024 continues to be dealt with under the Indian "
            "Penal Code, 1860, as if the BNS had not come into force.",
            ["stridhan taken before July 2024", "complaint filed under old IPC 406"],
            ["savings", "pre-commencement offence", "IPC 406"],
            ["The entrustment/misappropriation occurred before 01.07.2024",
             "The predecessor IPC offence is the operative charge"],
            "Does NOT authorize silent retroactive substitution of BNS s.316 for pre-commencement "
            "conduct — the pre-2024 route must be named and decided; not a Stridhan merits ruling.",
            "Criminal court that had jurisdiction under the IPC",
            "A human lawyer must review; the route is handoff-only.",
            "Confirmation of the pre-2024 offence-side route.",
            {"question": "Did the Stridhan entrustment/misappropriation happen before 1 July 2024?",
             "options": ["Yes", "No", "Unclear"],
             "scoring_note": "Handoff-only until lawyer review."},
            [("ipc-406", "the legacy offence provision"),
             ("bns-316", "the current offence provision")],
            "https://www.indiacode.nic.in/bitstream/123456789/20062/1/a2023-45.pdf",
            "BNS s.358 verified in docs/statutory-gaps-government-sources.md §1; text unreviewed by a lawyer.",
        ),
        "stridhan", "stridhan:bns-358-savings-leaf",
        "Pre-1-Jul-2024 Stridhan offence incurred (savings)?",
        "stridhan:stridhan-subissue",
        "Stridhan entrustment/misappropriation before 1 July 2024",
    )

    # 6. CrPC 125 — legacy maintenance.
    add_section(
        sec(
            "crpc-125", AC_CRPC, "125", "Maintenance of wives, children and parents (legacy)",
            "maintenance",
            "Legacy maintenance provision in force for applications instituted before 01.07.2024; "
            "new applications go under BNSS s.144. Same substantive test: claimant unable to "
            "maintain themselves, respondent has sufficient means, and neglect or refusal to "
            "maintain.",
            ["CrPC 125 case", "case filed before July 2024", "fresh case under old law"],
            ["legacy maintenance", "CrPC s.125", "old pending case"],
            ["A CrPC s.125 application was instituted before 01.07.2024",
             "It was still pending at BNSS commencement (BNSS s.531 savings)"],
            "Does NOT bar BNSS s.144 for new applications; not the route for post-2024 filings.",
            "Judicial Magistrate First Class (Magistrate's Court)",
            "A human lawyer must review; the route is handoff-only.",
            "Monthly maintenance under the legacy provision.",
            {"question": "Is this a CrPC s.125 application filed before 1 July 2024 and still "
                        "pending?",
             "options": ["Yes", "No", "Unclear"],
             "scoring_note": "Handoff-only until lawyer review."},
            [("bnss-144", "the current equivalent"), ("bnss-531", "the savings rule that keeps "
             "the application alive")],
            "https://www.indiacode.nic.in/indiacode/handle/123456789/20099?view_type=browse",
            "CrPC s.125 legacy mapping verified in docs/statutory-gaps-government-sources.md §1 "
            "(BNSS s.531 savings); text unreviewed by a lawyer.",
        ),
        "maintenance", "maintenance:crpc-125-legacy-leaf",
        "Legacy CrPC s.125 maintenance route (pre-2024, savings)?",
        "maintenance:post-order-enforcement",
        "maintenance application instituted before 1 July 2024 under the CrPC s.125",
    )

    # 7. IPC 406 — legacy criminal breach of trust.
    add_section(
        sec(
            "ipc-406", AC_IPC, "406", "Criminal breach of trust (legacy)", "stridhan",
            "Legacy offence provision in force for conduct before 01.07.2024: entrustment of "
            "Stridhan followed by dishonest misappropriation or conversion. Replaced by BNS "
            "s.316 for post-commencement conduct.",
            ["stridhan taken before July 2024", "old IPC complaint"],
            ["legacy breach of trust", "IPC s.406", "old pending case"],
            ["Stridhan was entrusted and misappropriated before 01.07.2024",
             "The offence proceeded under the IPC (BNS s.358 savings)"],
            "Does NOT apply to post-1-Jul-2024 conduct (that is BNS s.316); no Stridhan merits "
            "ruling here.",
            "Criminal court of competent jurisdiction",
            "A human lawyer must review; the route is handoff-only.",
            "Criminal remedy for legacy Stridhan breach of trust.",
            {"question": "Did the Stridhan offence occur before 1 July 2024?",
             "options": ["Yes", "No", "Unclear"],
             "scoring_note": "Handoff-only until lawyer review."},
            [("bns-316", "the current equivalent"), ("bns-358", "the savings rule that keeps "
             "the IPC provision applicable")],
            "https://www.indiacode.nic.in/indiacode/handle/123456789/20099?view_type=browse",
            "IPC s.406 legacy mapping verified in docs/statutory-gaps-government-sources.md §1 "
            "(BNS s.358 savings); text unreviewed by a lawyer.",
        ),
        "stridhan", "stridhan:ipc-406-legacy-leaf",
        "Legacy IPC s.406 Stridhan offence route (pre-2024)?",
        "stridhan:civil-vs-criminal",
        "Stridhan criminal entrustment/misappropriation before 1 July 2024",
    )

    g["nodes"].extend(new_nodes)
    g["edges"].extend(new_edges)
    g["version"] = "v4.5"
    g["date"] = "2026-11-30"
    g["counts"] = {
        "sections": len(g["sections"]),
        "nodes": len(g["nodes"]),
        "edges": len(g["edges"]),
    }
    g["graph_v45_note"] = (
        "v4.5 = frozen v4.4 + 7 Stage-2-coverage sections flagged missing by "
        "docs/statutory-gaps-government-sources.md (hma-13a, hma-19, sma-31, bnss-531, "
        "bns-358, crpc-125, ipc-406), every record verification_status=" + UNREVIEWED +
        ". All are handoff-only routes: the runtime registry stays v4.4 "
        "(src/laya_v7_graph.py) until the family-law reviewer signs them off "
        "(docs/dev-cases-180-protocol.md)."
    )
    g["graph_v45_changes"] = {
        "new_sections": [n["section_ids"][0] for n in new_nodes],
        "new_nodes": [n["node_id"] for n in new_nodes],
        "new_edges": [f'{e["from"]} -> {e["to"]}' for e in new_edges],
        "runtime_wiring": "PENDING lawyer review — v4.4 remains the live registry",
    }
    return g


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()
    g = build()
    text = json.dumps(g, indent=2, ensure_ascii=False) + "\n"
    if args.check_only:
        if not V45_PATH.exists():
            print("v4.5 file does not exist yet", file=sys.stderr)
            return 1
        if V45_PATH.read_bytes() != text.encode("utf-8"):
            print("v4.5 builder does NOT reproduce the on-disk JSON byte-for-byte",
                  file=sys.stderr)
            return 1
        print("v4.5 builder reproduces the on-disk JSON byte-for-byte")
        return 0
    V45_PATH.write_bytes(text.encode("utf-8"))
    print(f"wrote {V45_PATH} ({g['counts']['sections']} sections / "
          f"{g['counts']['nodes']} nodes / {g['counts']['edges']} edges, version v4.5)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
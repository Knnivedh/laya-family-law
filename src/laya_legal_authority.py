"""Resolve statutory references attached to the live v4.4 decision graph."""

from __future__ import annotations

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "graph" / "legal-authority-catalog-v1.json"
LIVE_GRAPH_PATH = ROOT / "graph" / "laya-crpc-bns-section-decision-tree-v4.4.json"
FAMILY_SOURCES = {
    "hma": "https://www.indiacode.nic.in/bitstream/123456789/5399/1/a1955-25.pdf",
    "sma": "https://www.indiacode.nic.in/bitstream/123456789/20574/1/special_marriage_act.pdf",
    "pwdva": ("https://upload.indiacode.nic.in/showfile?"
              "actid=AC_CEN_13_14_00008_200543_1517807325788&filename=a2005-43.pdf&type=actfile"),
    "gwa": "https://www.indiacode.nic.in/bitstream/123456789/2318/1/189008.pdf",
    "hmga": "https://www.indiacode.nic.in/bitstream/123456789/1649/1/195632.pdf",
    "hama": "https://www.indiacode.nic.in/bitstream/123456789/1638/1/AA1956____78.pdf",
    "fca": "https://www.indiacode.nic.in/bitstream/123456789/19489/1/the_family_court_act%2C1984.pdf",
    "mwpsc": "https://www.indiacode.nic.in/bitstream/123456789/2033/1/200756.pdf",
    "dmma": "https://www.indiacode.nic.in/handle/123456789/2404",
    "mwprda": "https://www.indiacode.nic.in/bitstream/123456789/1873/1/198625.pdf",
    "mwpma": "https://www.indiacode.nic.in/bitstream/123456789/11564/1/a2019-20.pdf",
    "divorce-act": "https://www.indiacode.nic.in/handle/123456789/2280",
    "pmda": "https://www.indiacode.nic.in/handle/123456789/2476",
    "fma": "https://www.indiacode.nic.in/bitstream/123456789/1720/5/A1969-33.pdf",
    "jj-adoption": ("https://upload.indiacode.nic.in/showfile?"
                    "actid=AC_CEN_13_14_000010_201602_1517807328168&filename=a2016-2.pdf&type=actfile"),
    "pcma": ("https://upload.indiacode.nic.in/showfile?"
             "actid=AC_JH_70_814_00001_00001_1547115629125&filename=a2007-06.pdf&type=actfile"),
    "rbd": "https://www.indiacode.nic.in/bitstream/123456789/1682/3/a1969-18.pdf",
    "dpa": "https://www.indiacode.nic.in/bitstream/123456789/1679/4/a1961-28.pdf",
    "cpc": "https://www.indiacode.nic.in/bitstream/123456789/11087/1/the_code_of_civil_procedure%2C_1908.pdf",
}

EXPANDED_SECTION_TITLES = {
    "hma-5": ("Hindu Marriage Act, 1955 (HMA)", "Conditions for a Hindu marriage"),
    "hma-13a": ("Hindu Marriage Act, 1955 (HMA)", "Alternate relief in divorce proceedings"),
    "hma-14": ("Hindu Marriage Act, 1955 (HMA)", "No petition for divorce within one year of marriage"),
    "hma-17": ("Hindu Marriage Act, 1955 (HMA)", "Punishment of bigamy"),
    "hma-18": ("Hindu Marriage Act, 1955 (HMA)", "Punishment for contravention of certain other conditions"),
    "hma-19": ("Hindu Marriage Act, 1955 (HMA)", "Court to which petition shall be presented"),
    "hma-23": ("Hindu Marriage Act, 1955 (HMA)", "Decree in proceedings and reconciliation bars"),
    "hma-28": ("Hindu Marriage Act, 1955 (HMA)", "Appeals from decrees and orders"),
    "fca-7": ("Family Courts Act, 1984 (FCA)", "Jurisdiction of Family Courts"),
    "fca-9": ("Family Courts Act, 1984 (FCA)", "Duty of Family Court to make efforts for settlement"),
    "pwdva-2": ("Protection of Women from Domestic Violence Act, 2005 (PWDVA)", "Definitions"),
    "pwdva-3": ("Protection of Women from Domestic Violence Act, 2005 (PWDVA)", "Definition of domestic violence"),
    "pwdva-25": ("Protection of Women from Domestic Violence Act, 2005 (PWDVA)", "Duration and alteration of orders"),
    "pwdva-31": ("Protection of Women from Domestic Violence Act, 2005 (PWDVA)", "Penalty for breach of protection order"),
    "dpa-3": ("Dowry Prohibition Act, 1961", "Penalty for giving or taking dowry"),
    "dpa-4": ("Dowry Prohibition Act, 1961", "Penalty for demanding dowry"),
    "cpc-9": ("Code of Civil Procedure, 1908 (CPC)", "Courts to try all civil suits unless barred"),
    "cpc-13": ("Code of Civil Procedure, 1908 (CPC)", "When foreign judgment not conclusive"),
}

AUTHORITY_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
STATUTE_ID = re.compile(
    r"(?P<act>" + "|".join(FAMILY_SOURCES) + r"|bns|bnss)(?:-\d{4})?-s?(?P<number>\d+[a-z]?)"
)
ACT_LEVEL = {"gwa-1890": "gwa", "births-deaths-act-1969": "rbd"}
SUPPORTING = {
    "fca-7": "Family Courts Act, 1984", "fca-8": "Family Courts Act, 1984",
    "hma-19": "Hindu Marriage Act, 1955", "sma-31": "Special Marriage Act, 1954",
    "pwdva-2": "Protection of Women from Domestic Violence Act, 2005",
    "pwdva-3": "Protection of Women from Domestic Violence Act, 2005",
}

# Supporting references preserve the distinction between remedy, forum,
# procedural steps, background principles and transitional provisions.
LINKS = {
    "bnss-144": (("bnss-145", "procedure"), ("bnss-531", "transitional_savings")),
    "bnss-144-3": (("bnss-147", "enforcement_context"), ("bnss-531", "transitional_savings")),
    "bnss-146": (("bnss-144", "underlying_order"), ("bnss-531", "transitional_savings")),
    "bnss-147": (("bnss-144", "underlying_order"),),
    "bns-316": (("bns-358", "transitional_savings"), ("bnss-173", "procedure_context")),
    "pwdva-18": (("bns-85", "distinct_criminal_context"), ("bns-86", "distinct_criminal_definition")),
    "gwa-1890": (("gwa-7", "guardianship_order"), ("gwa-9", "jurisdiction"),
                 ("gwa-12", "interim_context"), ("gwa-17", "welfare_principle")),
    "welfare-principle": (("gwa-17", "statutory_context"), ("hmga-1956-s13", "statutory_context")),
    "births-deaths-act-1969": (("rbd-1969-s13", "delayed_registration"),
                             ("rbd-1969-s15", "correction")),
    "proc-court-family-court": (("fca-7", "jurisdiction"), ("fca-8", "jurisdiction")),
    "proc-filing-hma": (("hma-19", "jurisdiction"),),
    "proc-filing-magistrate": (("pwdva-12", "application_context"), ("pwdva-27", "jurisdiction"),
                              ("bnss-145", "maintenance_procedure"), ("constitution-39a", "legal_aid_context")),
    "proc-final-order-enforcement": (("bnss-147", "maintenance_enforcement"),),
}


def _catalog_bytes() -> bytes:
    return CATALOG_PATH.read_bytes()


def _family_record(section_id: str, act_title: str | None) -> dict | None:
    if section_id in ACT_LEVEL:
        code = ACT_LEVEL[section_id]
        return {"act": code, "act_title": act_title, "kind": "act", "source_url": FAMILY_SOURCES[code]}
    match = STATUTE_ID.fullmatch(section_id)
    if match is None or match["act"] not in FAMILY_SOURCES:
        return None
    code = match["act"]
    return {
        "act": code, "act_title": act_title, "kind": "section",
        "number": match["number"].upper(), "source_url": FAMILY_SOURCES[code],
    }


def attach_authorities(graph: dict) -> None:
    """Normalise section labels and link the v4.4 records without changing route IDs."""
    raw = _catalog_bytes()
    catalog = json.loads(raw)
    records = catalog["records"]
    family = {}
    for section in graph["sections"]:
        section_id = section["id"]
        record = _family_record(section_id, section.get("act"))
        if record is not None:
            family[section_id] = record
    family.update({section_id: _family_record(section_id, title)
                   for section_id, title in SUPPORTING.items()})
    known = records.keys() | family.keys()
    for section in graph["sections"]:
        section_id = section["id"]
        match = STATUTE_ID.fullmatch(section_id)
        own = "bnss-144" if section_id == "bnss-144-3" else section_id
        links = []
        if section_id == "bnss-144-3":
            section["section"] = "144(3)"
            links.append({"id": own, "relation": "primary", "pinpoint": "144(3)"})
        elif own in known:
            if match:
                section["section"] = match["number"].upper()
            links.append({"id": own, "relation": "primary"})
        elif section.get("act") and section_id != "welfare-principle":
            raise ValueError(f"Statutory route {section_id} needs an authority mapping.")
        related = list(LINKS.get(section_id, ()))
        if match and match["act"] == "hma":
            related.append(("hma-19", "jurisdiction"))
        elif match and match["act"] == "sma":
            related.append(("sma-31", "jurisdiction"))
        elif section_id in {"pwdva-17", "pwdva-18", "pwdva-19", "pwdva-20", "pwdva-22"}:
            related.extend((("pwdva-2", "definitions"), ("pwdva-3", "domestic_violence_definition"),
                            ("pwdva-12", "application"), ("pwdva-27", "jurisdiction")))
        for target, relation in related:
            if target not in known:
                raise ValueError(f"Authority {target} linked from {section_id} is missing.")
            links.append({"id": target, "relation": relation})
        if links:
            section["authority_refs"] = links
    graph["authority_catalog"] = {
        "schema_version": catalog["schema_version"],
        "path": CATALOG_PATH.relative_to(ROOT).as_posix(),
        "sha256": sha256(raw).hexdigest(),
        "counts": {key: doc["numbered_entries"] for key, doc in catalog["documents"].items()},
        "family_authorities": family,
    }


@lru_cache(maxsize=1)
def _live_authorities() -> tuple[dict, dict, dict]:
    graph = json.loads(LIVE_GRAPH_PATH.read_bytes())
    binding = graph["authority_catalog"]
    raw = _catalog_bytes()
    if (binding["path"] != CATALOG_PATH.relative_to(ROOT).as_posix()
            or sha256(raw).hexdigest() != binding["sha256"]):
        raise ValueError("Authority catalog differs from the graph binding.")
    catalog = json.loads(raw)
    records = {**catalog["records"], **binding["family_authorities"]}
    links = {section["id"]: section.get("authority_refs", []) for section in graph["sections"]}
    return records, catalog["documents"], links


def lookup_authority(identifier: str) -> dict | None:
    """Resolve a canonical identifier to its official source and locator."""
    key = identifier.casefold()
    if not AUTHORITY_ID.fullmatch(key):
        return None
    records, documents, _ = _live_authorities()
    locator = "144(3)" if key == "bnss-144-3" else None
    value = records.get("bnss-144" if locator else key)
    if value is None and key in EXPANDED_SECTION_TITLES:
        act_title, sec_title = EXPANDED_SECTION_TITLES[key]
        rec = _family_record(key, act_title)
        if rec is not None:
            value = {**rec, "title": sec_title}
    if value is None:
        return None
    entry = {"id": key, **value}
    if locator:
        entry["pinpoint"] = locator
    if value["act"] in documents:
        document = documents[value["act"]]
        entry.update(act_title=document["title"], edition=document["edition"],
                     official_text_url=document["official_text_url"])
        if "original_commencement" in document:
            entry["original_commencement"] = dict(document["original_commencement"])
    return entry


def route_authorities(section_id: str) -> list[dict]:
    """Follow a routed graph record's citations without creating legal routes."""
    _, _, links = _live_authorities()
    result = []
    for link in links.get(section_id, []):
        authority = lookup_authority(link["id"])
        if authority is None:
            raise ValueError(f"Broken authority link in graph route {section_id}.")
        result.append({**authority, **link})
    return result

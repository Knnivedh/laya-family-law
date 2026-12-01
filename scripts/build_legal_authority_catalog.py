"""Build LAYA's reference index from official extracts stored in a source directory."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "graph" / "legal-authority-catalog-v1.json"
NCRB = "https://www.ncrb.mha.gov.in/uploads/SankalanPortal/"
CONSTITUTION_PDF = "https://www.legislative.gov.in/static/uploads/2025/08/b9a933fb88c0a5afba254256bc55a3f0.pdf"
CRIMINAL_ACTS = {
    "bns": ("Bharatiya Nyaya Sanhita, 2023", 358, "BNS",
            "https://www.mha.gov.in/files/documents/250883_english_01042024.pdf"),
    "bnss": ("Bharatiya Nagarik Suraksha Sanhita, 2023", 531, "BNSS",
             "https://www.indiacode.nic.in/indiacode/handle/123456789/20099?view_type=browse"),
}
ARTICLE = re.compile(
    r"^[ \t]*\[?[ \t]*(\d{1,3})((?:[ \t]*[-–—]?[ \t]*[A-Z]){0,3})[ \t]*\.(?=\s|$)", re.M,
)
BNS_GAZETTE_SUPPLEMENT = {
    155: "Receiving property taken in war or depredation",
    156: "Public servant voluntarily letting a State prisoner or prisoner of war escape",
    157: "Public servant negligently letting a State prisoner or prisoner of war escape",
    158: "Assisting the escape, rescue or harbouring of a State prisoner or prisoner of war",
}


class SectionRows(HTMLParser):
    """Read the numbered NCRB index rows, including rows with an omitted closing tag."""

    def __init__(self):
        super().__init__()
        self.rows: list[tuple[str, list[str]]] = []
        self.in_row = False
        self.cells: list[str] = []
        self.cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.handle_endtag("tr")
            self.in_row = True
            self.cells = []
        elif tag == "td" and self.in_row:
            self.cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "tr") and self.cell is not None:
            self.cells.append(" ".join("".join(self.cell).split()))
            self.cell = None
        if tag == "tr" and self.in_row:
            if self.cells and (number := re.fullmatch(r"(\d+)\s*\.", self.cells[0])):
                self.rows.append((number[1], self.cells))
            self.in_row = False

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


class SectionAnchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids: set[str] = set()

    def handle_starttag(self, tag, attrs):
        self.ids.update(value for name, value in attrs if name in ("id", "name") and value)


def criminal_sections(code: str, raw: bytes, expected: int, stem: str, sources: Path) -> dict:
    parser = SectionRows()
    parser.feed(raw.decode("utf-8-sig"))
    parser.close()
    actual = [int(number) for number, _ in parser.rows]
    supplement = BNS_GAZETTE_SUPPLEMENT if code == "bns" else {}
    if actual != [number for number in range(1, expected + 1) if number not in supplement]:
        raise ValueError(f"{code.upper()} source did not contain exactly sections 1 to {expected} in order.")
    records = {}
    for number, cells in parser.rows:
        if len(cells) != 2 or cells[0].rstrip(". ") != number or not cells[1]:
            raise ValueError(f"Invalid primary index row for {code}-{number}.")
        title = re.sub(r"\s*\((?:Change|New|New Addition|Deleted)\)\s*$", "", cells[1], flags=re.I)
        records[f"{code}-{number}"] = {
            "act": code, "kind": "section", "number": number,
            "title": title, "source_url": f"{NCRB}Chapters{stem}.html#{number}",
        }
    if supplement:
        gazette = sources / "bns.pdf"
        page = subprocess.check_output(
            ["pdftotext", "-f", "49", "-l", "49", "-layout", "-enc", "UTF-8", str(gazette), "-"]
        ).decode("utf-8")
        for number, title in supplement.items():
            if not re.search(rf"^[ \t]*{number}\.\s+Whoever\b", page, re.M):
                raise ValueError(f"BNS Gazette supplement lacks section {number}.")
            records[f"bns-{number}"] = {
                "act": "bns", "kind": "section", "number": str(number), "title": title,
                "source_url": CRIMINAL_ACTS["bns"][3] + "#page=49",
            }
    return {key: records[key] for key in (f"{code}-{n}" for n in range(1, expected + 1))}


def constitution_articles(pdf: Path) -> tuple[str, dict]:
    # Read the official contents. On some pages the PDF places the numeric
    # labels in a separate column, so headings cannot be paired by line.
    text = subprocess.check_output(
        ["pdftotext", "-f", "1", "-l", "45", "-raw", "-enc", "UTF-8", str(pdf), "-"]
    ).decode("utf-8").replace("\r\n", "\n")
    edition = re.search(r"\[As on (.*?)\]", text)
    if edition is None:
        raise ValueError("The Constitutional edition date was missing.")
    contents = re.split(r"^[ \t]*CONTENTS[ \t]*$", text, maxsplit=1, flags=re.M)
    if len(contents) != 2:
        raise ValueError("The official Constitution contents were missing.")
    articles = re.split(r"^[ \t]*SCHEDULES[ \t]*$", contents[1], maxsplit=1, flags=re.M)
    if len(articles) != 2:
        raise ValueError("The end of the article index was missing.")
    matches = list(ARTICLE.finditer(articles[0]))
    numbers = [match[1] + re.sub(r"[^A-Z]", "", match[2]) for match in matches]
    duplicates = [number for number, count in Counter(numbers).items() if count > 1]
    missing = {str(number) for number in range(1, 396)} - set(numbers)
    if duplicates or missing:
        raise ValueError(f"Constitution numbering mismatch. Duplicates {duplicates}, missing {sorted(missing)}.")
    return edition[1], {
        f"constitution-{number.lower()}": {
            "act": "constitution", "kind": "article", "number": number,
            "source_url": CONSTITUTION_PDF + f"#page={contents[0].count(chr(12)) + articles[0].count(chr(12), 0, match.start()) + 1}",
        } for number, match in zip(numbers, matches)
    }


def build(sources: Path) -> dict:
    documents, records = {}, {}
    for code, (name, count, stem, full_text) in CRIMINAL_ACTS.items():
        raw = (sources / f"{code}-index.html").read_bytes()
        body = (sources / f"{code}-body.html").read_bytes()
        anchors = SectionAnchors()
        anchors.feed(body.decode("utf-8-sig"))
        anchors.close()
        missing = {str(number) for number in range(1, count + 1)} - anchors.ids
        if missing:
            raise ValueError(f"{code.upper()} official text is missing section anchors {sorted(missing)}.")
        records.update(criminal_sections(code, raw, count, stem, sources))
        documents[code] = {
            "title": name, "edition": "2023 enactment indexed by NCRB",
            "index_url": f"{NCRB}Index{stem}.html", "index_sha256": sha256(raw).hexdigest(),
            "numbered_text_url": f"{NCRB}Chapters{stem}.html", "numbered_text_sha256": sha256(body).hexdigest(),
            "official_text_url": full_text, "numbered_entries": count,
        }
    documents["bns"]["gazette_sha256"] = sha256((sources / "bns.pdf").read_bytes()).hexdigest()
    documents["bns"]["original_commencement"] = {
        "date": "2024-07-01",
        "notification": "https://www.mha.gov.in/sites/default/files/BhartiyaNyayaSanhita_24022024.pdf",
        "excluded_pinpoint": "106(2)",
    }
    documents["bnss"]["original_commencement"] = {
        "date": "2024-07-01",
        "notification": "https://egazette.gov.in/WriteReadData/2024/252354.pdf",
        "excluded_pinpoint": "First Schedule entry for BNS 106(2)",
    }
    records["bns-106"]["status_note"] = (
        "The original commencement notification excluded subsection 106(2). "
        "Verify commencement for that subsection on the relevant date."
    )
    pdf = sources / "constitution.pdf"
    edition, articles = constitution_articles(pdf)
    records.update(articles)
    documents["constitution"] = {
        "title": "The Constitution of India", "edition": edition,
        "index_url": CONSTITUTION_PDF, "index_sha256": sha256(pdf.read_bytes()).hexdigest(),
        "official_text_url": CONSTITUTION_PDF, "numbered_entries": len(articles),
        "notes": "Includes article locators listed as omitted or repealed in the edition.",
    }
    return {"schema_version": 1, "documents": documents, "records": records}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    try:
        catalog = build(args.source_dir)
        rendered = (json.dumps(catalog, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        if args.check_only:
            if CATALOG.read_bytes() != rendered:
                parser.error("Catalog differs from the supplied official snapshots.")
        else:
            CATALOG.write_bytes(rendered)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    print(", ".join(f"{key}={value['numbered_entries']}" for key, value in catalog["documents"].items()))


if __name__ == "__main__":
    main()

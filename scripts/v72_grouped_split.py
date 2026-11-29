"""v7.2 Lane 07 — grouped-split builder (roadmap section 3).

Builds a scenario-family-grouped train/dev split from a synthetic corpus.

What this adds over the existing builders
(``scripts/build_grouped_family_split.py`` and
``scripts/build_balanced_grouped_corpus.py``, which this file does NOT
modify):

* **Explicit scenario-family grouping.** If a record carries
  ``scenario_family`` / ``template_family_id`` / ``family_id`` /
  ``scenario_id`` (in ``meta`` or top level — the field the Phase A A5
  audit asked future corpus builds to emit), that id is a hard grouping
  key. The current corpus carries no such field (verified: 0/7,500
  train rows), so the builder falls back to the signals below.
* **Translation + paraphrase sibling tagging.** Rows are linked when
  they share a canonical (block signature, full label tuple) key:
  the same scenario rendered in another language (translation
  sibling) or reworded (paraphrase sibling) lands in the same
  partition. Canonicalisation strips a leading ``kn_`` language
  prefix and a trailing ``_colloq`` suffix from block names, so
  Kannada colloquial variants canonicalise to the same stem.
* **Block-stem audit, not a split key (measured).** Grouping by
  first-token block stem (``custody_mother`` -> ``custody``)
  collapses the 7,500-row train corpus to 8 components, the largest
  6,580 rows — no 500-row dev split is possible under it. Stems are
  therefore recorded in the manifest as audit tags, never used as
  hard grouping keys. See the lane doc for the numbers.
* **Sibling tags on output rows.** Every emitted row carries
  ``meta.v72_sibling_group`` (component id), ``v72_sibling_langs``
  and ``v72_sibling_kinds`` (``translation`` / ``paraphrase`` /
  ``exact-duplicate`` / ``single``).

Hard rules (same as the existing builders):

* The frozen files are NEVER read as split input and NEVER written:
  ``data/synthetic_v7_1/validation.jsonl`` and
  ``data/synthetic_v7_1/train.jsonl`` are read-only sources only for
  building a NEW grouped split; nothing under ``test-bank/`` or
  ``ground-truth/`` is touched. The frozen split stays the versioned
  regression fixture; this builder's output is a separate
  development proxy and its numbers are NOT comparable to the
  frozen-split numbers.
* Pure python — no torch, no GPU, no training. Deterministic given
  ``--seed``.

Usage (from the repo root)::

    python3 scripts/v72_grouped_split.py \\
        --input data/synthetic_v7_1/train.jsonl \\
        --output-dir /tmp/v72_grouped_split
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import tempfile
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = REPO_ROOT / "data" / "synthetic_v7_1" / "train.jsonl"
DEFAULT_SCHEMA = REPO_ROOT / "data" / "synthetic_v7_1" / "schema.json"

# Explicit family-id field names, in priority order (meta first, then top).
FAMILY_ID_KEYS = ("scenario_family", "template_family_id",
                  "family_id", "scenario_id")

# Paths this builder refuses to read as input or write as output.
FORBIDDEN_INPUT_SUFFIXES = (
    "validation.jsonl",
)
FORBIDDEN_DIRS = ("test-bank", "ground-truth", "synthetic_v7_1")

Row = dict[str, Any]
Label = tuple[str, ...]


def normalize_text(text: str) -> str:
    """Unicode NFKC / casefold / whitespace normalisation (as the A5 audit)."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def canonical_block(block: str) -> str:
    """Strip the language prefix and colloquial suffix from a block name.

    ``kn_custody_colloq`` -> ``custody``; ``custody_mother`` is unchanged.
    The stripped stem has no English counterpart block in the current
    corpus, so this canonicalisation links Kannada variants to each
    other, not to English rows — cross-language linking is done by the
    (block signature, label signature) family key instead.
    """
    if block.startswith("kn_"):
        block = block[3:]
    if block.endswith("_colloq"):
        block = block[:-7]
    return block


def block_stem(block: str) -> str:
    """First-token audit stem (``custody_mother`` -> ``custody``).

    Audit tag ONLY. Measured on train-7,500: using stems as grouping
    keys collapses the corpus to 8 components (largest 6,580 rows), so
    no 500-row dev split is possible under them.
    """
    return canonical_block(block).split("_")[0]


def label_signature(row: Row) -> Label:
    """Full (issues, facts, enums) label tuple — the translation-sibling signal."""
    return (
        tuple(sorted((k, str(v)) for k, v in (row.get("issues") or {}).items())),
        tuple(sorted((k, str(v)) for k, v in (row.get("facts") or {}).items())),
        tuple(sorted((k, str(v)) for k, v in (row.get("enums") or {}).items())),
    )


def explicit_family_id(row: Row) -> str | None:
    """Return the record's explicit scenario-family id, if it carries one."""
    for container in (row.get("meta") or {}, row):
        if not isinstance(container, dict):
            continue
        for key in FAMILY_ID_KEYS:
            value = container.get(key)
            if isinstance(value, str) and value:
                return value
    return None


def family_keys(row: Row) -> list[tuple]:
    """All hard grouping keys for one row (union-find link keys)."""
    keys: list[tuple] = []
    family = explicit_family_id(row)
    if family is not None:
        keys.append(("family", family))
    blocks = (row.get("meta") or {}).get("blocks") or []
    for block in blocks:
        keys.append(("block", block))
    keys.append(("text", normalize_text(row.get("text") or "")))
    # Translation / paraphrase sibling key: same canonical scenario
    # (block signature) with the same full label tuple, whatever the
    # language or surface wording.
    canon_sig = tuple(sorted(canonical_block(b) for b in blocks))
    keys.append(("family-sig", canon_sig, label_signature(row)))
    return keys


def components(rows: list[Row]) -> list[list[int]]:
    """Transitive connected components over the family keys above."""
    parents = list(range(len(rows)))
    first_seen: dict[tuple, int] = {}

    def root(index: int) -> int:
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    for index, row in enumerate(rows):
        for key in family_keys(row):
            neighbour = first_seen.setdefault(key, index)
            parents[root(index)] = root(neighbour)

    grouped: dict[int, list[int]] = defaultdict(list)
    for index in range(len(rows)):
        grouped[root(index)].append(index)
    return list(grouped.values())


def sibling_kinds(rows: list[Row], component: list[int]) -> list[str]:
    """Kind tags for one component: translation / paraphrase / exact-duplicate."""
    kinds: set[str] = set()
    langs = {rows[i].get("lang") for i in component}
    texts = [normalize_text(rows[i].get("text") or "") for i in component]
    if len(component) == 1:
        return ["single"]
    if len(langs) > 1:
        kinds.add("translation")
    if len(set(texts)) > 1:
        kinds.add("paraphrase")
    if len(set(texts)) < len(texts):
        kinds.add("exact-duplicate")
    return sorted(kinds) or ["single"]


def tag_siblings(rows: list[Row]) -> dict[str, dict[str, Any]]:
    """Map row id -> sibling tags (group id, languages, kinds, size)."""
    tags: dict[str, dict[str, Any]] = {}
    for group_no, component in enumerate(components(rows)):
        kinds = sibling_kinds(rows, component)
        langs = sorted({str(rows[i].get("lang")) for i in component})
        for index in component:
            tags[str(rows[index]["id"])] = {
                "v72_sibling_group": group_no,
                "v72_sibling_langs": langs,
                "v72_sibling_kinds": kinds,
                "v72_sibling_size": len(component),
            }
    return tags


def _profile(rows: Iterable[Row]) -> Counter[Label]:
    counts: Counter[Label] = Counter()
    for row in rows:
        language = row["lang"]
        counts["language", language] += 1
        for issue, state in row["issues"].items():
            if state == "requested":
                counts["issue", issue] += 1
                counts["language_issue", language, issue] += 1
    return counts


def _check_rows(rows: list[Row]) -> None:
    ids: set[str] = set()
    for row in rows:
        row_id = row.get("id")
        meta = row.get("meta") or {}
        blocks = meta.get("blocks")
        if (
            not isinstance(row_id, str) or not row_id or row_id in ids
            or not isinstance(blocks, list) or not blocks
            or not all(isinstance(block, str) and block for block in blocks)
            or not isinstance(row.get("text"), str) or not normalize_text(row["text"])
            or not isinstance(row.get("lang"), str) or not row["lang"]
            or not isinstance(row.get("issues"), dict)
        ):
            raise ValueError(
                "Expected rows with unique IDs, text, language, issues and "
                "recorded blocks.")
        ids.add(row_id)


def _select_dev(
    profiles: list[Counter[Label]], sizes: list[int], totals: Counter[Label],
    required: set[Label], target: int, tolerance: int, seed: int,
    attempts: int = 512,
) -> tuple[int, ...]:
    lower, upper = target - tolerance, target + tolerance
    total_rows = sum(sizes)
    rng = random.Random(seed)
    best: tuple[int, ...] = ()
    best_score = float("inf")
    eligible = [i for i, size in enumerate(sizes) if size <= upper]
    carriers = {
        key: tuple(i for i in eligible if 0 < profiles[i][key] < totals[key])
        for key in required
    }
    # Rarest labels first: reserve a whole component carrying each scarce
    # language/issue before filling, or the size window closes without it.
    rare_first = sorted(required, key=lambda key: (len(carriers[key]), key))
    for _ in range(attempts):
        selected: list[int] = []
        counts: Counter[Label] = Counter()
        rows = 0
        feasible = True
        for key in rare_first:
            if counts[key]:
                continue
            choices = [i for i in carriers[key]
                       if i not in selected and rows + sizes[i] <= upper]
            if not choices:
                feasible = False
                break
            weights = [1 / sizes[i] for i in choices]
            index = rng.choices(choices, weights=weights)[0]
            selected.append(index)
            counts.update(profiles[index])
            rows += sizes[index]
        if not feasible or rows > upper:
            continue
        filler = [i for i in eligible if i not in selected]
        rng.shuffle(filler)
        candidates = [tuple(selected)] if rows >= lower else []
        for index in filler:
            if rows + sizes[index] > upper:
                continue
            selected.append(index)
            rows += sizes[index]
            if rows >= lower:
                candidates.append(tuple(selected))
        for candidate in candidates:
            candidate_rows = sum(sizes[i] for i in candidate)
            candidate_counts: Counter[Label] = Counter()
            for index in candidate:
                candidate_counts.update(profiles[index])
            if not all(0 < candidate_counts[key] < totals[key]
                       for key in required):
                continue
            distribution_error = sum(
                abs((candidate_counts[key] * total_rows)
                    / (candidate_rows * count) - 1)
                for key, count in totals.items()
            ) / max(len(totals), 1)
            score = abs(candidate_rows - target) / target + distribution_error
            if score < best_score:
                best_score = score
                best = candidate
    if not best:
        raise ValueError(
            "No grouped split was found within the target size window with "
            "all required language and issue labels represented in both "
            "partitions. Try a wider size window, a different seed, or a "
            "smaller dev size.")
    return best


def grouped_split(
    rows: list[Row], issues: list[str], *,
    dev_size: int = 500, tolerance: int = 25, seed: int = 7102,
    attempts: int = 512,
) -> tuple[list[Row], list[Row]]:
    """Split whole sibling components into train/dev; never split a family."""
    _check_rows(rows)
    if tolerance < 0 or dev_size - tolerance < 1 or dev_size + tolerance >= len(rows):
        raise ValueError(
            "The grouped split size window must fit entirely within the "
            "source corpus.")
    comps = components(rows)
    totals = _profile(rows)
    required = {("language", row["lang"]) for row in rows}
    required.update(("issue", issue) for issue in issues)
    if any(totals[key] < 2 for key in required):
        raise ValueError(
            "No grouped split can put a language or topic with fewer than "
            "two rows on both sides.")
    selected = _select_dev(
        [_profile(rows[i] for i in comp) for comp in comps],
        [len(comp) for comp in comps],
        totals, required, dev_size, tolerance, seed, attempts,
    )
    dev_indices = {i for comp in selected for i in comps[comp]}
    train, dev = [], []
    for index, row in enumerate(rows):
        (dev if index in dev_indices else train).append(row)
    verify_split(train, dev)
    return train, dev


def verify_split(train: list[Row], dev: list[Row]) -> dict[str, int]:
    """Fail loudly on ANY cross-partition sibling/block/text/id leak.

    Also reports shared canonical blocks (post ``kn_``/``_colloq`` strip)
    as a metric; it is not a failure because two distinct scenarios can
    legitimately share a canonical stem.
    """
    train_groups = {str((r.get("meta") or {}).get("v72_sibling_group"))
                    for r in train if (r.get("meta") or {}).get("v72_sibling_group") is not None}
    dev_groups = {str((r.get("meta") or {}).get("v72_sibling_group"))
                  for r in dev if (r.get("meta") or {}).get("v72_sibling_group") is not None}
    train_fam = {k for r in train for k in family_keys(r)}
    dev_fam = {k for r in dev for k in family_keys(r)}
    metrics = {
        "shared_sibling_groups": len(train_groups & dev_groups),
        "shared_family_keys": len(train_fam & dev_fam),
        "shared_recorded_blocks": len(
            {b for r in train for b in r["meta"]["blocks"]}
            & {b for r in dev for b in r["meta"]["blocks"]}),
        "shared_canonical_blocks": len(
            {canonical_block(b) for r in train for b in r["meta"]["blocks"]}
            & {canonical_block(b) for r in dev for b in r["meta"]["blocks"]}),
        "shared_normalized_texts": len(
            {normalize_text(r["text"]) for r in train}
            & {normalize_text(r["text"]) for r in dev}),
        "shared_ids": len({r["id"] for r in train} & {r["id"] for r in dev}),
    }
    fatal = {k: v for k, v in metrics.items()
             if k != "shared_canonical_blocks" and v}
    if fatal:
        raise ValueError(f"Grouped train/development overlap detected: {fatal}")
    return metrics


def _forbidden_input(path: Path) -> str | None:
    """Refuse frozen validation files and anything under test-bank/ground-truth.

    The training corpus (``data/synthetic_v7_1/train.jsonl``) is a
    legitimate READ-ONLY source for building a new grouped split; only
    the frozen validation file and the sealed/ground-truth trees are off
    limits as input.
    """
    if path.name in FORBIDDEN_INPUT_SUFFIXES:
        return f"refusing frozen input file: {path}"
    for part in path.resolve().parts:
        if part in ("test-bank", "ground-truth"):
            return f"refusing input under frozen directory {part!r}: {path}"
    return None


def _forbidden_output(path: Path) -> str | None:
    """Refuse writing into any frozen tree (incl. the frozen corpus dir)."""
    for part in path.resolve().parts:
        if part in FORBIDDEN_DIRS:
            return f"refusing output under frozen directory {part!r}: {path}"
    return None


def _write_partition(path: Path, rows: list[Row], split: str,
                     tags: dict[str, dict[str, Any]]) -> dict[str, Any]:
    digest = hashlib.sha256()
    with path.open("wb") as output:
        for row in rows:
            annotated = dict(row, meta=dict(
                row.get("meta") or {}, split=split,
                source_split="train", **tags[str(row["id"])]))
            encoded = (json.dumps(annotated, ensure_ascii=False, sort_keys=True)
                       + "\n").encode("utf-8")
            output.write(encoded)
            digest.update(encoded)
    profile = _profile(rows)
    return {
        "rows": len(rows),
        "sha256": digest.hexdigest(),
        "languages": {label[1]: count for label, count in profile.items()
                      if label[0] == "language"},
        "issues_requested": {label[1]: count for label, count in profile.items()
                             if label[0] == "issue"},
    }


def build_grouped_split(
    source_path: Path, output_dir: Path, issues: list[str], *,
    dev_size: int = 500, tolerance: int = 25, seed: int = 7102,
) -> dict[str, Any]:
    """Build the split; returns the manifest dict (also written to disk)."""
    problem = _forbidden_input(source_path)
    if problem:
        raise ValueError(problem)
    if output_dir.exists():
        raise ValueError(
            f"The output directory already exists: {output_dir}. "
            "Choose a new directory.")
    problem = _forbidden_output(output_dir)
    if problem:
        raise ValueError(problem)
    source_bytes = source_path.read_bytes()
    rows = [json.loads(line) for line in source_bytes.splitlines() if line.strip()]
    train, dev = grouped_split(rows, issues, dev_size=dev_size,
                               tolerance=tolerance, seed=seed)
    tags = tag_siblings(rows)
    comps = components(rows)
    sizes = sorted((len(c) for c in comps), reverse=True)
    kind_counts = Counter(
        kind for comp in comps for kind in sibling_kinds(rows, comp))
    stem_note = (
        "First-token block stems are audit tags only: on train-7,500 they "
        "collapse the corpus to 8 components (largest 6,580 rows), so no "
        "500-row dev split is possible under stem grouping.")
    manifest: dict[str, Any] = {
        "builder": "scripts/v72_grouped_split.py (Lane 07)",
        "seed": seed,
        "n_train": len(train),
        "n_validation": len(dev),
        "purpose": "Scenario-family-grouped development proxy derived only "
                   "from the existing training corpus. NOT comparable to "
                   "the frozen-split numbers; the frozen split stays the "
                   "versioned regression fixture.",
        "limitation": "The source carries recorded block names but no "
                      "explicit scenario-family ids, so grouping rests on "
                      "recorded blocks + canonical (block signature, full "
                      "label tuple) sibling keys + exact normalized text. "
                      "Zero overlap on those signals does not establish "
                      "independent authorship or disjoint latent scenario "
                      "families.",
        "grouping": "Transitive connected components of explicit family "
                    "ids, recorded block ids, exact normalized text, and "
                    "canonical (block signature, full label tuple) sibling "
                    "keys. " + stem_note,
        "method": {
            "target_dev_rows": dev_size,
            "tolerance_rows": tolerance,
            "components": len(sizes),
            "largest_component_rows": sizes[0] if sizes else 0,
            "largest_component_note": "Components larger than the dev "
                "window stay in train whole; the largest component is "
                "therefore absent from dev by construction.",
            "sibling_kind_components": dict(kind_counts),
            "explicit_family_ids_present": any(
                explicit_family_id(r) is not None for r in rows),
        },
        "source": {"path": str(source_path), "rows": len(rows),
                   "sha256": hashlib.sha256(source_bytes).hexdigest()},
        "overlap_checks": verify_split(train, dev),
        "partitions": {},
    }
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".laya-v72-grouped-",
                                     dir=output_dir.parent) as staging:
        staged = Path(staging)
        manifest["partitions"] = {
            "grouped_train.jsonl": _write_partition(
                staged / "grouped_train.jsonl", train, "grouped_train", tags),
            "grouped_dev.jsonl": _write_partition(
                staged / "grouped_dev.jsonl", dev, "grouped_dev", tags),
        }
        payload = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
        (staged / "manifest.json").write_bytes(payload.encode("utf-8"))
        if output_dir.exists():
            raise ValueError(
                "The output directory was created during generation. "
                "Choose a new directory.")
        staged.rename(output_dir)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT,
                        help="Source training JSONL (never a frozen "
                             "validation file, never test-bank/ground-truth).")
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="New directory for the grouped split.")
    parser.add_argument("--issues", default=None,
                        help="Comma-separated issue names; defaults to the "
                             "corpus schema issues.")
    parser.add_argument("--dev-size", type=int, default=500)
    parser.add_argument("--tolerance", type=int, default=25)
    parser.add_argument("--seed", type=int, default=7102)
    args = parser.parse_args(argv)
    if args.issues:
        issues = [i.strip() for i in args.issues.split(",") if i.strip()]
    else:
        schema = json.loads(DEFAULT_SCHEMA.read_text(encoding="utf-8"))
        issues = list(schema["issues"])
    try:
        manifest = build_grouped_split(
            args.input, args.output_dir.resolve(), issues,
            dev_size=args.dev_size, tolerance=args.tolerance, seed=args.seed)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

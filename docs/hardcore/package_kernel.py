#!/usr/bin/env python3
"""PATH C packager: copy the needed working-copy tree into
notebooks/hardcore-kernel/ (notebook push dir) and sync it into
notebooks/hardcore-data/ (Kaggle dataset dir), and edit the notebook to
resolve the tree from the attached dataset mount (no git clone).
Idempotent: re-running re-copies and re-verifies.

Provenance: packaged_sha_manifest.json (sha256 of every packaged file)
plus the local HEAD. The notebook's cell 2 verifies the manifest at
runtime; it replaces the EXPECTED_HEAD git assert.
"""
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/hatch/workspace/laya-v71-work")
KERNEL_DIR = ROOT / "notebooks" / "hardcore-kernel"
NB_MASTER = ROOT / "notebooks" / "laya_v71_hardcore_train.ipynb"
NB_KERNEL = KERNEL_DIR / "laya_v71_hardcore_train.ipynb"
MANIFEST_NAME = "packaged_sha_manifest.json"

# (source in working copy, dest inside kernel dir). Never include
# test-bank/sealed/ or any sealed path.
FILES = [
    # whole dirs
    ("scripts", "scripts"),
    ("src", "src"),
    ("tests", "tests"),
    # graph (live + frozen)
    ("graph/laya-crpc-bns-section-decision-tree-v4.2.json", "graph/laya-crpc-bns-section-decision-tree-v4.2.json"),
    ("graph/laya-crpc-bns-section-decision-tree-v4.3.json", "graph/laya-crpc-bns-section-decision-tree-v4.3.json"),
    # v4.4 (Fix Lane 2, P1, 10x gap hunt, 2026-11-30): the LIVE registry —
    # src/laya_v7_graph.py defaults to v4.4 (GRAPH_V44_PATH). Added by Lane 8
    # prep 2026-11-30 ~07:55 IST: without this file in the dataset,
    # load_graph_v44() fails at runtime ("Graph v4.4 not found").
    ("graph/laya-crpc-bns-section-decision-tree-v4.4.json", "graph/laya-crpc-bns-section-decision-tree-v4.4.json"),
    # frozen validation split + its manifest (integrated_backtest needs both)
    ("data/synthetic_v7_1/validation.jsonl", "data/synthetic_v7_1/validation.jsonl"),
    ("data/synthetic_v7_1/manifest.json", "data/synthetic_v7_1/manifest.json"),
    # v8 corpus — 10x rebuild (Lane 1, 2026-11-30): merged 10,087 records,
    # train_10x 9,466 / dev_10x 621, seed 20261130, family-disjoint.
    # The OLD post-F4 split (train.jsonl/dev.jsonl, 3,240/617) is NOT
    # packaged any more — the notebook's TRAIN_FILE/VAL_FILE point at
    # train_10x/dev_10x and nothing may train on the stale split.
    ("data/synthetic_v8/merged_post_10x.jsonl", "data/synthetic_v8/merged_post_10x.jsonl"),
    ("data/synthetic_v8/train_10x.jsonl", "data/synthetic_v8/train_10x.jsonl"),
    ("data/synthetic_v8/dev_10x.jsonl", "data/synthetic_v8/dev_10x.jsonl"),
    ("data/synthetic_v8/schema_v8.json", "data/synthetic_v8/schema_v8.json"),
    ("data/synthetic_v8/train_dev_split_10x_manifest.json", "data/synthetic_v8/train_dev_split_10x_manifest.json"),
    # tier files (Lane 2 §4 fix): tier1 + tier2 train; tier3 ONLY as the
    # quarantined copy (never trains — native-speaker check pending);
    # the 200 held hma-27 records likewise never train (Q-F5E2 undecided).
    ("data/synthetic_v8/tier1_10x.jsonl", "data/synthetic_v8/tier1_10x.jsonl"),
    ("data/synthetic_v8/tier2_10x.jsonl", "data/synthetic_v8/tier2_10x.jsonl"),
    ("data/synthetic_v8/tier3_kn_10x_quarantined.jsonl", "data/synthetic_v8/tier3_kn_10x_quarantined.jsonl"),
    ("data/synthetic_v8/tier2_hma27_held.jsonl", "data/synthetic_v8/tier2_hma27_held.jsonl"),
    # split audit: F5 final ingest on the post-F4 corpus (verdict FAIL on the
    # verifier/minimums gates, filed under GO WITH FALLBACK; cell 6 only
    # raises on a non-empty violations/dispositions list, which it has none of)
    ("docs/hardcore_swarm_state/lane-F5-work/ingest_post_f4/split_audit.json",
     "data/synthetic_v8/split_audit.json"),
    # eval refs
    ("data/kaanoon_eval/heldout.jsonl", "data/kaanoon_eval/heldout.jsonl"),
    ("ground-truth/ground-truth-v2-hma27-A.json", "ground-truth/ground-truth-v2-hma27-A.json"),
    ("test-bank/brutal-bank-v1-frozen.json", "test-bank/brutal-bank-v1-frozen.json"),
]

EXCLUDE_DIRS = {"__pycache__"}


def sha256_of(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def copy_tree(src: Path, dst: Path) -> list[str]:
    out = []
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        if any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        rel = p.relative_to(src)
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
        out.append(str(rel))
    return out


def main() -> None:
    local_head = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True).stdout.strip()
    manifest_files: dict[str, str] = {}

    for src_rel, dst_rel in FILES:
        src = ROOT / src_rel
        dst = KERNEL_DIR / dst_rel
        assert src.exists(), f"MISSING source: {src}"
        if src.is_dir():
            copied = copy_tree(src, dst)
            for rel in copied:
                manifest_files[f"{dst_rel}/{rel}"] = sha256_of(dst / rel)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            manifest_files[dst_rel] = sha256_of(dst)

    # Safety: no sealed path may ever be packaged.
    assert not any("sealed" in k.lower() for k in manifest_files), "SEALED FILE IN PACKAGE"

    manifest = {
        "generated": datetime.now(timezone.utc).isoformat(),
        "local_head": local_head,
        "note": ("PATH C packaged tree (parent decision 2026-11-30 ~01:30 IST, "
                 "PATH A superseded 2026-11-30 ~02:05 IST after v1 ERROR proved the "
                 "CLI push transmits only the notebook text). Data arrives as an "
                 "attached Kaggle dataset; provenance is these SHAs, verified by "
                 "the notebook at runtime (cell 2) in place of the EXPECTED_HEAD "
                 "git assert. Branch graph-10x is local-only; origin/main has no "
                 "v8 files. Working copy has uncommitted fix-lane changes F1-F6 "
                 "on top of a0a1ecb."),
        "files": dict(sorted(manifest_files.items())),
    }
    (KERNEL_DIR / MANIFEST_NAME).write_text(
        json.dumps(manifest, indent=1), encoding="utf-8")

    # ---- Edit the master notebook (cells 1, 2, 3) — PATH A ----
    nb = json.loads(NB_MASTER.read_text(encoding="utf-8"))
    c1 = nb["cells"][1]["source"]
    c1_text = "".join(c1)
    if "PATH C" not in c1_text:
        new_c1 = []
        for line in c1:
            if line.startswith('REPO_URL = '):
                new_c1.append('REPO_URL = ""  # PATH C: data arrives as an attached Kaggle dataset — no git clone (see cell 2)\n')
            elif line.startswith('REPO_BRANCH = '):
                new_c1.append('REPO_BRANCH = "graph-10x (packaged tree)"  # PATH C: no git; provenance = packaged_sha_manifest.json\n')
            elif line.startswith('EXPECTED_HEAD = '):
                new_c1.append('EXPECTED_HEAD = ""  # PATH C: unused — the SHA manifest check in cell 2 replaces the HEAD assert\n')
            elif line.startswith('VRAM_PROBE_BACKBONE = '):
                new_c1.append(line)
                new_c1.append('SHA_MANIFEST = "packaged_sha_manifest.json"  # PATH C: sha256 of every packaged file; cell 2 verifies it\n')
            else:
                new_c1.append(line)
        nb["cells"][1]["source"] = new_c1
    else:
        print("cell 1 already PATH C — leaving as is")

    c2_text = "".join(nb["cells"][2]["source"])
    if "PATH C" not in c2_text:
        nb["cells"][2]["source"] = [
            "# PATH C — data arrives as an attached Kaggle dataset (v1 ERROR proved\n",
            "# the CLI push transmits ONLY the notebook text; extra files in the\n",
            "# push dir never leave the VM). The dataset mounts at\n",
            "# /kaggle/input/<dataset-slug>/. Provenance is the SHA manifest,\n",
            "# verified here — it replaces the EXPECTED_HEAD git assert (branch\n",
            "# graph-10x is local-only on the VM; origin/main has no v8 files).\n",
            "import os\n",
            "\n",
            "def _find_packaged_root():\n",
            "    cands = [Path(\"/kaggle/input/laya-v71-hardcore-data\"), Path.cwd(),\n",
            "             Path(\"/kaggle/working\")]\n",
            "    input_root = Path(\"/kaggle/input\")\n",
            "    if input_root.is_dir():\n",
            "        cands += sorted(p for p in input_root.iterdir() if p.is_dir())\n",
            "    for p in cands:\n",
            "        if (p / \"src\" / \"laya_integrated.py\").exists():\n",
            "            return p\n",
            "    return Path.cwd()\n",
            "\n",
            "REPO_ROOT = _find_packaged_root()\n",
            "if str(REPO_ROOT / \"src\") not in sys.path:\n",
            "    sys.path.insert(0, str(REPO_ROOT / \"src\"))\n",
            "print(\"REPO_ROOT:\", REPO_ROOT)\n",
            "\n",
            "manifest_path = REPO_ROOT / SHA_MANIFEST\n",
            "assert manifest_path.exists(), f\"STOP — SHA manifest missing: {manifest_path}\"\n",
            "manifest = json.loads(manifest_path.read_text(encoding=\"utf-8\"))\n",
            "print(\"SHA manifest:\", manifest.get(\"generated\"), \"| local HEAD:\",\n",
            "      manifest.get(\"local_head\"))\n",
            "bad = []\n",
            "for rel, want in manifest[\"files\"].items():\n",
            "    p = REPO_ROOT / rel\n",
            "    if not p.exists():\n",
            "        bad.append(f\"MISSING {rel}\")\n",
            "    elif hashlib.sha256(p.read_bytes()).hexdigest() != want:\n",
            "        bad.append(f\"SHA MISMATCH {rel}\")\n",
            "if bad:\n",
            "    raise RuntimeError(\"STOP — packaged tree failed SHA verification:\\n\" + \"\\n\".join(bad))\n",
            "print(f\"OK: SHA manifest verified ({len(manifest['files'])} files).\")\n",
            "HEAD = manifest.get(\"local_head\", \"a0a1ecb\") + \" (packaged tree, PATH C)\"\n",
            "print(\"HEAD:\", HEAD)\n",
        ]
    else:
        print("cell 2 already PATH C — leaving as is")

    c3_src = nb["cells"][3]["source"]
    c3_text = "".join(c3_src)
    if "PATH C" not in c3_text:
        new_c3 = []
        for line in c3_src:
            if line.startswith("The files this notebook calls are packaged in the kernel push directory (PATH A"):
                new_c3.append("The files this notebook calls arrive as an attached Kaggle dataset (PATH C — the CLI push transmits only the notebook text) **before** the push. ")
            elif line.startswith("The files this notebook calls must have landed in the checkout"):
                new_c3.append("The files this notebook calls arrive as an attached Kaggle dataset (PATH C — the CLI push transmits only the notebook text) **before** the push. ")
            elif line.startswith("(branch `graph-10x`, or `main` if the coordinator merged there first)"):
                continue
            else:
                new_c3.append(line)
        nb["cells"][3]["source"] = new_c3

    NB_MASTER.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    json.loads(NB_MASTER.read_text(encoding="utf-8"))  # validate

    # Fresh copy to the kernel dir + cmp (runbook §2 steps 1-2, adapted:
    # EXPECTED_HEAD step is replaced by the manifest check).
    shutil.copy2(NB_MASTER, NB_KERNEL)
    assert NB_MASTER.read_bytes() == NB_KERNEL.read_bytes(), "kernel copy differs from master"
    json.loads(NB_KERNEL.read_text(encoding="utf-8"))
    print("notebook JSON OK; kernel copy identical to master")

    # ---- Sync the dataset dir (PATH C): everything in the kernel dir except
    # the notebook + kernel metadata. dataset-metadata.json is preserved. ----
    data_dir = ROOT / "notebooks" / "hardcore-data"
    if data_dir.exists():
        shutil.rmtree(data_dir)
    data_dir.mkdir(parents=True)
    for p in sorted(KERNEL_DIR.rglob("*")):
        if not p.is_file():
            continue
        if p.name in ("laya_v71_hardcore_train.ipynb", "kernel-metadata.json"):
            continue
        rel = p.relative_to(KERNEL_DIR)
        target = data_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
    (data_dir / "dataset-metadata.json").write_text(json.dumps({
        "title": "laya-v71-hardcore-data",
        "id": "knnivedhbhat/laya-v71-hardcore-data",
        "licenses": [{"name": "CC0-1.0"}],
    }, indent=2), encoding="utf-8")
    print("dataset dir synced:", data_dir)

    total = sum((KERNEL_DIR / rel).stat().st_size for rel in manifest_files)
    print(f"packaged {len(manifest_files)} files, {total/1e6:.1f} MB")
    print("manifest:", KERNEL_DIR / MANIFEST_NAME)
    # Cross-check the run-log SHAs — 10x rebuild (Lane 1, 2026-11-30).
    for rel, want in {
        "data/synthetic_v8/train_10x.jsonl": "ab653a8f4a7c4e6838c4b33418cd121ba4b468726ff146cd15fa0d7b14e01287",
        "data/synthetic_v8/dev_10x.jsonl": "7dbe185de767aa8e3e115147c9ca819d4727264fb907da144243e6964d96a5d4",
        "data/synthetic_v7_1/validation.jsonl": "7640d067c28abf539131dbcc891e4bdffedf62bbef4a7d66c1659bb96d07e58e",
    }.items():
        got = manifest_files[rel]
        assert got == want, f"SHA MISMATCH {rel}: {got} != {want}"
        print(f"SHA OK {rel} {got[:16]}…")


if __name__ == "__main__":
    main()

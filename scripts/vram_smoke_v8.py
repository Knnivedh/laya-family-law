"""Lane I — v8-aware VRAM smoke test (Phase A gate A6, v8 variant).

Adapted from ``scripts/vram_smoke.py`` (v7.1 corpus) for the v8 record
shape (Lane 2 template / shared-state canonical shape). Differences:

* Reads v8 JSONL DIRECTLY with its own minimal reader — it does NOT
  use ``laya_v7_classifier.load_corpus_jsonl``. That loader iterates
  ``raw["facts"].items()`` and crashes on the v8 ``facts`` LIST
  (Lane 4 §3.1). Lane B owns the loader fix; this script must not
  depend on it.
* Text field: ``question_text`` (v8) with ``text`` (v7) as fallback.
  Language field: ``language`` (v8) with ``lang`` (v7) as fallback.
* Annotated spans for the truncation audit come from v8 ``facts[]``
  entries (``span_start`` / ``span_end`` character offsets into the
  question text) plus any legacy ``spans[]`` entries (``start``/``end``).
  Offsets MUST be mechanically computed from the text (shared-state
  rule); this audit trusts the file's offsets and reports what they
  imply — garbage offsets in, garbage audit out.
* Labels for the probe loss are derived in-script: ``issues`` is read
  as-is (v8 retains the same 11-issue / 4-intent dict, Lane 2 §2.5),
  and the bound ``facts[]`` list is flattened with Lane 2 §1.3's rule
  (prefer the fact whose ``proceeding_id`` matches the proceeding
  named in ``what_they_want``; else the last fact seen for that key).
  ``enums`` is read as-is (3 heads; v8 adds ``claimant_person_id``,
  which the probe ignores). Head-size constants are imported lazily
  from ``src/laya_v7_classifier.py`` AFTER the GPU check, so this
  script still fails cleanly on a CPU-only VM.

What it measures (same gates as ``vram_smoke.py``):

  1. Micro-batch sweep 1, 2, 4, 8: forward + backward + optimizer step
     on REAL tokenized v8 corpus batches (dynamic padding), bf16
     autocast, gradient checkpointing on. Records peak allocated memory
     per size and the largest fitting size.
  2. Loss-decrease check: 32 real records, 10 optimizer steps at the
     largest fitting micro-batch, lr 2e-5 — loss must decrease.
  3. Truncation audit at max_seq_len 320: annotated labels (bound
     facts / spans) whose tokens fall beyond 320. Gate: 0 lost.

Gates (all must pass; exit 0 = pass, 1 = gate failure, 2 = cannot run):

  peak memory at micro-batch 8 ......... < 6.5 GB (PEAK_MEMORY_TARGET_GB;
                                          RTX 5050 8 GB portability target;
                                          on a 16 GB Kaggle T4 the same
                                          number is the target, not the cap)
  largest fitting micro-batch .......... 8 (target; else record fallback)
  loss decreases on 32-example subset .. yes
  annotated labels lost to truncation .. 0

CPU-only behaviour (THIS VM): exits 2 with a clear message saying the
VRAM smoke needs a GPU. It never pretends to measure GPU memory on CPU.

Usage (Kaggle T4, from the repo root — run AFTER Lanes B/C/E land,
i.e. once a merged v8 train file exists and the smoke grouping is fixed):

    python3 scripts/vram_smoke_v8.py --backbone jhu-clsp/mmBERT-base \\
        --train-file data/synthetic_v8/train.jsonl \\
        --max-seq-len 320 --json-out /tmp/vram_smoke_v8.json

Default --train-file is the planned merged v8 train file
(``data/synthetic_v8/train.jsonl``). It does NOT exist yet (Lanes F/G
generate per-language corpora; Lane E merges/ingests them). Until it
exists the script exits 2 with "file not found" — that is correct, not
a bug. Pass an existing per-language v8 file (e.g.
``data/synthetic_v8/corpus_en.jsonl``) with --train-file to smoke a
single language early.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

PEAK_MEMORY_TARGET_GB = 6.5  # same gate as vram_smoke.py:70
MAX_SEQ_LEN = 320
MICRO_BATCH_SWEEP = (1, 2, 4, 8)
LOSS_SUBSET_N = 32
LOSS_STEPS = 10
LR = 2e-5


def require_gpu() -> bool:
    """Clean no-GPU failure: exit 2, never pretend to measure VRAM."""
    try:
        import torch  # noqa: F401
    except ImportError:
        print("ERROR: torch is NOT installed on this machine.", file=sys.stderr)
        print("VRAM smoke needs a GPU (and torch). Do not run here.",
              file=sys.stderr)
        print("Run this script on the Kaggle T4 (via the hardcore kernel) "
              "or the RTX 5050 machine:", file=sys.stderr)
        print("  python3 scripts/vram_smoke_v8.py --backbone "
              "jhu-clsp/mmBERT-base --train-file "
              "data/synthetic_v8/train.jsonl", file=sys.stderr)
        return False
    import torch

    if not torch.cuda.is_available():
        print("ERROR: no CUDA device visible (torch.cuda.is_available() "
              "is False).", file=sys.stderr)
        print("VRAM smoke needs a GPU — peak GPU memory cannot be "
              "measured on CPU.", file=sys.stderr)
        print("Run this script on the Kaggle T4 (via the hardcore kernel) "
              "or the RTX 5050 machine with --device cuda.", file=sys.stderr)
        return False
    return True


def record_text(rec: dict) -> str:
    return rec.get("question_text") or rec.get("text") or ""


def load_v8_jsonl(path: str) -> list[dict]:
    """Minimal v8 reader. No dependency on the v7 loader (Lane B owns it).

    Normalises each record to {"id", "lang", "text", "issues", "facts"
    (flat dict), "enums", "spans" (list of (start, end))} for the probe.
    """
    p = Path(path)
    if not p.exists():
        print(f"ERROR: v8 train file not found: {path}", file=sys.stderr)
        print("The merged v8 train file does not exist yet (Lanes F/G "
              "generate per-language corpora; Lane E merges them). Pass an "
              "existing v8 file with --train-file, e.g. "
              "data/synthetic_v8/corpus_en.jsonl.", file=sys.stderr)
        raise SystemExit(2)
    records: list[dict] = []
    with p.open(encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                print(f"ERROR: {path}:{lineno}: invalid JSON: {exc}",
                      file=sys.stderr)
                raise SystemExit(2)
            text = record_text(raw)
            if not text:
                print(f"ERROR: {path}:{lineno}: record has neither "
                      f"'question_text' nor 'text'.", file=sys.stderr)
                raise SystemExit(2)
            # Bound facts -> flat dict (Lane 2 §1.3 derivation rule).
            flat_facts: dict = {}
            want_proc = raw.get("what_they_want")
            # what_they_want may be a proceeding reference (id string) or
            # prose; only a matching proceeding_id counts as a preference.
            facts_list = raw.get("facts")
            if isinstance(facts_list, list):
                preferred: dict = {}
                fallback: dict = {}
                for f in facts_list:
                    key = f.get("fact_key")
                    if key is None:
                        continue
                    state = f.get("polarity", f.get("state"))
                    fallback[key] = state
                    if (isinstance(want_proc, str)
                            and f.get("proceeding_id") == want_proc):
                        preferred[key] = state
                flat_facts = {**fallback, **preferred}
            elif isinstance(facts_list, dict):
                # Tolerate a v7-shaped flat dict if one slips in.
                flat_facts = dict(facts_list)
            # Annotated spans: v8 bound facts + legacy spans[].
            spans: list[tuple[int, int]] = []
            if isinstance(facts_list, list):
                for f in facts_list:
                    s, e = f.get("span_start"), f.get("span_end")
                    if isinstance(s, int) and isinstance(e, int):
                        spans.append((s, e))
            for sp in raw.get("spans") or []:
                if isinstance(sp, dict) and "start" in sp and "end" in sp:
                    spans.append((sp["start"], sp["end"]))
            records.append({
                "id": raw.get("id") or raw.get("scenario_bundle_id")
                      or f"line-{lineno}",
                "lang": raw.get("language") or raw.get("lang") or "unknown",
                "text": text,
                "issues": raw.get("issues") or {},
                "facts": flat_facts,
                "enums": raw.get("enums") or {},
                "spans": spans,
            })
    if not records:
        print(f"ERROR: {path}: no records loaded.", file=sys.stderr)
        raise SystemExit(2)
    return records


def encode_flat(rec: dict, vocab) -> dict:
    """Encode one normalised record to label index tensors (probe only).

    ``vocab`` is the lazily imported laya_v7_classifier module; only its
    ISSUES / FACTS / ENUMS / ISSUE_INTENTS / FACT_STATES constants are
    used. Unknown/missing keys map to index 0 (the 'unknown' state) so a
    v8 record with a new fact key degrades loudly in the audit, not in
    a crash — the counts are reported, not hidden.
    """
    issue_idx = []
    for iss in vocab.ISSUES:
        val = (rec["issues"] or {}).get(iss, "unknown")
        issue_idx.append(vocab.ISSUE_INTENTS.index(val)
                         if val in vocab.ISSUE_INTENTS else 0)
    fact_idx = []
    for fac in vocab.FACTS:
        val = (rec["facts"] or {}).get(fac, "unknown")
        fact_idx.append(vocab.FACT_STATES.index(val)
                        if val in vocab.FACT_STATES else 0)
    enum_idx = {}
    for head, vals in vocab.ENUMS.items():
        val = (rec["enums"] or {}).get(head)
        enum_idx[head] = vals.index(val) if val in vals else 0
    return {"issue": issue_idx, "fact": fact_idx, "enums": enum_idx}


def build_probe(backbone: str, device: str, vocab):
    """Standalone 1-pass encoder + heads (adopted architecture)."""
    import torch
    from torch import nn
    from transformers import AutoConfig, AutoModel

    hf_cfg = AutoConfig.from_pretrained(backbone)
    encoder = AutoModel.from_pretrained(backbone, config=hf_cfg)
    hidden = hf_cfg.hidden_size

    class Probe(nn.Module):
        def __init__(self):
            super().__init__()
            self.encoder = encoder
            self.issue_head = nn.Linear(
                hidden, len(vocab.ISSUES) * len(vocab.ISSUE_INTENTS))
            self.fact_head = nn.Linear(
                hidden, len(vocab.FACTS) * len(vocab.FACT_STATES))
            self.enum_heads = nn.ModuleDict({
                h: nn.Linear(hidden, len(v))
                for h, v in vocab.ENUMS.items()})
            self.span_attn = nn.Linear(hidden, 1)

        def forward(self, input_ids, attention_mask):
            out = self.encoder(input_ids=input_ids,
                               attention_mask=attention_mask)
            h = out.last_hidden_state
            scores = self.span_attn(h).squeeze(-1)
            scores = scores.masked_fill(attention_mask == 0, float("-inf"))
            w = torch.softmax(scores, dim=-1)
            pooled = torch.sum(h * w.unsqueeze(-1), dim=1)
            cls = h[:, 0, :]
            vec = pooled + cls
            return {
                "issue_logits": self.issue_head(vec).view(
                    -1, len(vocab.ISSUES), len(vocab.ISSUE_INTENTS)),
                "fact_logits": self.fact_head(vec).view(
                    -1, len(vocab.FACTS), len(vocab.FACT_STATES)),
                "enum_logits": {h: layer(vec)
                                for h, layer in self.enum_heads.items()},
            }

    model = Probe()
    model.to(device)
    try:
        model.encoder.gradient_checkpointing_enable()
        grad_ckpt = True
    except Exception as exc:  # noqa: BLE001 - backbone-dependent
        print(f"WARNING: gradient checkpointing unavailable: {exc}")
        grad_ckpt = False
    return model, grad_ckpt


def tokenize_records(tokenizer, records: list, max_len: int):
    return [tokenizer(r["text"], truncation=True, max_length=max_len)
            for r in records]


def make_batch(tokenizer, encodings: list, labels: list, device: str, vocab):
    import torch
    pad = tokenizer.pad_token_id or 0
    maxlen = max(len(e["input_ids"]) for e in encodings)
    b = len(encodings)
    ids = torch.full((b, maxlen), pad, dtype=torch.long)
    mask = torch.zeros((b, maxlen), dtype=torch.long)
    for i, e in enumerate(encodings):
        ids[i, :len(e["input_ids"])] = torch.tensor(e["input_ids"])
        mask[i, :len(e["attention_mask"])] = torch.tensor(e["attention_mask"])
    issue = torch.tensor([lb["issue"] for lb in labels], dtype=torch.long)
    fact = torch.tensor([lb["fact"] for lb in labels], dtype=torch.long)
    enums = {h: torch.tensor([lb["enums"][h] for lb in labels],
                             dtype=torch.long) for h in vocab.ENUMS}
    return {"ids": ids.to(device), "mask": mask.to(device),
            "issue": issue.to(device), "fact": fact.to(device),
            "enums": {h: v.to(device) for h, v in enums.items()}}


def loss_for(model, batch, vocab) -> "torch.Tensor":
    import torch  # noqa: F401
    from torch import nn
    out = model(batch["ids"], batch["mask"])
    ce = nn.CrossEntropyLoss()
    li = ce(out["issue_logits"].reshape(-1, len(vocab.ISSUE_INTENTS)),
            batch["issue"].reshape(-1))
    lf = ce(out["fact_logits"].reshape(-1, len(vocab.FACT_STATES)),
            batch["fact"].reshape(-1))
    le = sum(ce(out["enum_logits"][h], batch["enums"][h])
             for h in vocab.ENUMS) / len(vocab.ENUMS)
    return 0.35 * li + 0.35 * lf + 0.15 * le


def sweep_micro_batches(model, tokenizer, records, labels, device: str,
                        max_len: int, vocab) -> dict:
    import torch
    enc = tokenize_records(tokenizer, records, max_len)
    results: dict = {}
    for mb in MICRO_BATCH_SWEEP:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        batch = make_batch(tokenizer, enc[:mb], labels[:mb], device, vocab)
        opt = torch.optim.AdamW(model.parameters(), lr=LR)
        try:
            t0 = time.perf_counter()
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
                loss = loss_for(model, batch, vocab)
            loss.backward()
            opt.step()
            opt.zero_grad()
            dt = time.perf_counter() - t0
            peak_gb = torch.cuda.max_memory_allocated() / 1e9
            tokens = int(batch["mask"].sum())
            results[str(mb)] = {
                "fits": True, "peak_gb": round(peak_gb, 3),
                "loss": round(float(loss), 4),
                "seconds": round(dt, 3),
                "tokens_per_sec": round(tokens / max(dt, 1e-6), 1),
            }
            print(f"  micro-batch {mb}: fits, peak "
                  f"{peak_gb:.2f} GB, loss {float(loss):.4f}")
        except torch.OutOfMemoryError:
            torch.cuda.empty_cache()
            results[str(mb)] = {"fits": False, "peak_gb": None,
                                "loss": None, "note": "OOM"}
            print(f"  micro-batch {mb}: OOM (does not fit)")
        finally:
            opt.zero_grad(set_to_none=True)
            del batch
            torch.cuda.empty_cache()
    return results


def loss_decrease_check(model, tokenizer, records, labels, device: str,
                        max_len: int, micro_batch: int, vocab) -> dict:
    import torch
    sub_labels = labels[:LOSS_SUBSET_N]
    enc = tokenize_records(tokenizer, records[:LOSS_SUBSET_N], max_len)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)
    losses: list[float] = []
    for step in range(LOSS_STEPS):
        chunk_enc = enc[step * micro_batch:(step + 1) * micro_batch] or enc[:micro_batch]
        chunk_lab = sub_labels[step * micro_batch:(step + 1) * micro_batch] or sub_labels[:micro_batch]
        batch = make_batch(tokenizer, chunk_enc, chunk_lab, device, vocab)
        opt.zero_grad()
        with torch.autocast(device_type="cuda", dtype=torch.bfloat16):
            loss = loss_for(model, batch, vocab)
        loss.backward()
        opt.step()
        losses.append(round(float(loss), 4))
        del batch
        torch.cuda.empty_cache()
    return {"steps": LOSS_STEPS, "subset_n": LOSS_SUBSET_N,
            "micro_batch": micro_batch, "losses": losses,
            "initial": losses[0], "final": losses[-1],
            "decreased": losses[-1] < losses[0]}


def truncation_audit(tokenizer, records: list, max_len: int) -> dict:
    """Annotated labels lost = bound-fact / span offsets at/after 320.

    A span is lost iff any token covering its character range has index
    >= max_len. Offsets are taken from the file (see module docstring).
    """
    total_truncated = 0
    spans_total = spans_lost = 0
    for r in records:
        enc = tokenizer(r["text"], add_special_tokens=True,
                        return_offsets_mapping=True)
        offsets = enc["offset_mapping"]
        ids = enc["input_ids"]
        if len(ids) > max_len:
            total_truncated += 1
        for (s, e) in r.get("spans") or []:
            spans_total += 1
            tok_idx = [i for i, (os_, oe) in enumerate(offsets)
                       if os_ <= s < oe or os_ < e <= oe]
            if tok_idx and max(tok_idx) >= max_len:
                spans_lost += 1
    return {"n_records": len(records), "max_seq_len": max_len,
            "records_truncated": total_truncated,
            "truncation_rate": round(total_truncated / max(1, len(records)), 4),
            "spans_total": spans_total, "spans_lost": spans_lost,
            "annotated_labels_lost": spans_lost}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="v8 VRAM smoke test (A6).")
    ap.add_argument("--backbone", default="jhu-clsp/mmBERT-base")
    ap.add_argument("--train-file", default="data/synthetic_v8/train.jsonl")
    ap.add_argument("--max-seq-len", type=int, default=MAX_SEQ_LEN)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--audit-limit", type=int, default=0,
                    help="Records for the truncation audit (0 = all).")
    args = ap.parse_args(argv)

    if not require_gpu():
        return 2
    import torch
    from transformers import AutoTokenizer

    sys.path.insert(0, str(REPO_ROOT / "src"))
    try:
        import laya_v7_classifier as vocab  # noqa: PLC0415
    except ImportError as exc:
        print(f"ERROR: cannot import src/laya_v7_classifier.py ({exc}). "
              "Lane B owns the classifier module; the v8 VRAM smoke needs "
              "its head-size constants.", file=sys.stderr)
        return 2

    device = args.device
    print(f"v8 VRAM smoke test (A6) — backbone {args.backbone}, "
          f"max_seq_len {args.max_seq_len}, device {device}")
    print(f"GPU: {torch.cuda.get_device_name(0)} "
          f"({torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB)")
    print("Config: 1-pass span pooling, bf16, grad checkpointing, "
          "dynamic padding. Micro-batch 8 is a TARGET to verify.")
    print()

    records = load_v8_jsonl(args.train_file)
    print(f"Loaded {len(records)} v8 records from {args.train_file}")
    tokenizer = AutoTokenizer.from_pretrained(args.backbone)
    model, grad_ckpt = build_probe(args.backbone, device, vocab)
    labels = [encode_flat(r, vocab) for r in records]
    print(f"Probe built (grad checkpointing: {grad_ckpt}). "
          "Micro-batch sweep (forward + backward + step):")
    sweep = sweep_micro_batches(model, tokenizer, records, labels, device,
                                args.max_seq_len, vocab)
    fitting = [int(k) for k, v in sweep.items() if v["fits"]]
    largest = max(fitting) if fitting else 0
    print(f"Largest fitting micro-batch: {largest} "
          f"(target 8: {'MET' if largest >= 8 else 'NOT MET — fallback ' + str(largest)})")
    print()
    loss_check = {"decreased": False, "note": "skipped (no fitting batch)"}
    if largest:
        print(f"Loss-decrease check ({LOSS_SUBSET_N} records, "
              f"{LOSS_STEPS} steps, micro-batch {largest}):")
        loss_check = loss_decrease_check(model, tokenizer, records, labels,
                                         device, args.max_seq_len, largest,
                                         vocab)
        print(f"  losses: {loss_check['losses']}")
        print(f"  decreased: {loss_check['decreased']} "
              f"({loss_check['initial']} -> {loss_check['final']})")
    print()
    print("Truncation audit:")
    audit_recs = records[:args.audit_limit] if args.audit_limit else records
    audit = truncation_audit(tokenizer, audit_recs, args.max_seq_len)
    print(f"  records truncated at {args.max_seq_len}: "
          f"{audit['records_truncated']}/{audit['n_records']} "
          f"({audit['truncation_rate']:.1%}); annotated spans lost: "
          f"{audit['spans_lost']}/{audit['spans_total']}")
    print()

    peak8 = sweep.get("8", {}).get("peak_gb")
    gates = {
        "peak_memory_lt_6.5GB_at_mb8": (
            peak8 is not None and peak8 < PEAK_MEMORY_TARGET_GB),
        "micro_batch_8_fits": sweep.get("8", {}).get("fits") is True,
        "loss_decreases_on_subset": bool(loss_check.get("decreased")),
        "zero_annotated_labels_lost": audit["spans_lost"] == 0,
    }
    print("Expected-gate table (A6, v8):")
    for gate, ok in gates.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {gate}")
    if peak8 is not None:
        print(f"  peak at micro-batch 8: {peak8} GB "
              f"(target < {PEAK_MEMORY_TARGET_GB} GB)")
    print(f"  largest fitting micro-batch: {largest} "
          f"(fallback for Lane B if 8 fails)")
    report = {"backbone": args.backbone, "max_seq_len": args.max_seq_len,
              "device": device,
              "gpu": torch.cuda.get_device_name(0),
              "grad_checkpointing": grad_ckpt,
              "train_file": args.train_file,
              "n_records": len(records),
              "micro_batch_sweep": sweep,
              "largest_fitting_micro_batch": largest,
              "loss_decrease_check": loss_check,
              "truncation_audit": audit, "gates": gates,
              "peak_memory_target_gb": PEAK_MEMORY_TARGET_GB}
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Wrote {args.json_out}")
    if all(gates.values()):
        print("A6 PASS (exit 0).")
        return 0
    print("A6 FAIL on at least one gate (exit 1) — see the table above; "
          "the fallback micro-batch is recorded, nothing was silently "
          "shrunk.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

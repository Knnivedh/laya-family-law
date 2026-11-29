# Kaggle training via CLI / API

Run and monitor the LAYA classifier training on Kaggle GPUs end to end
through the Kaggle API — no browser, no repeated sign-ins. Set up
2026-11-28, verified working 2026-11-29.

## Setup

- **CLI:** official Kaggle CLI (2.2.5), `pip install --user kaggle`.
- **Auth:** API token from kaggle.com/settings/api → Create New API Token.
  Save it as `~/.kaggle/kaggle.json` (mode 600) or `~/.kaggle/access_token`.
  The token value is never printed, committed, or pasted anywhere else.
  If it expires or is revoked, generate a new one the same way.
- **Account:** knnivedhbhat. GPU quota: 30 GPU hours/week (2x Tesla T4
  available); a running session counts against it.

## Kernel

- Slug: `knnivedhbhat/notebookc0ca5cf1b2` — "LAYA v7.1 — Train Run #1 +
  Backtest" (nested 2k/4k/7.5k learning curve, mmBERT-base, then eval,
  OOF calibration, backtest, summary).
- Working copy: a directory holding the notebook `.ipynb` plus
  `kernel-metadata.json` (private, GPU on, internet on). Push from that
  directory. Push with a GPU:
  `kaggle kernels push -p <kernel-dir> --accelerator NvidiaTeslaT4`

## End-to-end operations (all through the API)

```bash
kaggle kernels list --mine --page-size 5        # kernels on the account
kaggle kernels status knnivedhbhat/notebookc0ca5cf1b2   # RUNNING / COMPLETE / FAILED
kaggle kernels logs knnivedhbhat/notebookc0ca5cf1b2     # full run logs (text)
kaggle kernels output -k knnivedhbhat/notebookc0ca5cf1b2 -p <output-dir>
kaggle kernels push -p <kernel-dir>              # new version
```

## Submitted run vs draft session

- A **pushed kernel version** is a submitted run: progress only via
  `status` / `logs` / `output`. There is no live cell view.
- A **draft session** (the browser editor) is separate: its cells, output
  and checkpoints do NOT transfer to the submitted run. The 2026-11-28
  draft sessions and the submitted v1 run showed different 7.5k progress —
  trust the submitted run's logs.

## Gotchas

- **Download outputs to a directory with plenty of free space, never to
  a small tmpfs.** Kernel outputs include full model checkpoints and can
  exceed 1 GB. A download to a 512M tmpfs failed with "No space left on
  device", and a second attempt failed partway (exit 2, ~45M partial).
- `kernels status` / `logs` 404 before any version is pushed — that means
  no submitted run exists yet, not that the token is broken. `kernels list`
  is the token check.
- Web sign-in lives in the browser window's session: closing the window
  loses the Kaggle web sign-in. The API token is unaffected by that.

## Current state (2026-11-29)

- Kernel version 1, pushed 2026-11-28 22:52 IST with T4:
  **KernelWorkerStatus.COMPLETE** (finished overnight; Kaggle email
  2026-11-29 00:10 IST).
- Results (log-derived, checkpoints not yet downloaded):
  7.5k best mean val macro-F1 0.9888; frozen-500 499/500; Kaanoon 6/28;
  16-Q 8/16; Brutal 114/230. Full training history:
  `docs/training-process-log.md`.

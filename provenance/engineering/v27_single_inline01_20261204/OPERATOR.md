# One-shot handoff

Single role only: original inline; no switch for body, memory, prompt, seed,
output directory or retry. Do not use the historical calibration dispatcher.
The local input-only preparation command is
`python scripts/v27_single_inline_panel.py verify --tokenizer PATH` (use the
original tokenizer blob, SHA-256 recorded in INPUT_SEAL.json).

Before acquisition, commit inputs, decision, scorer, tests and runtime.
Create an external seal for that Git commit with
`python provenance/engineering/v27_single_inline01_20261204/source_seal.py --commit SHA --write EXTERNAL_JSON`.
Transfer a Git bundle and this JSON with independent transport hashes; set
up a new detached worktree at that commit. The seal uses only the listed
source/config directories, this new input bundle, and two old **V23 checkpoint
metadata** files for inherited unit tests. Neither the old A/B cells nor the
C/D data directory is required in the remote checkout.

Run the dedicated tests and inherited greedy/cache/safety checks with the GPU
hidden. Then use the checked launcher from that checkout:

```text
CUDA_VISIBLE_DEVICES='' python -I -B scripts/run_source_sealed.py --seal EXTERNAL_JSON --entry scripts/run_v27_single_inline.py -- --source-commit SHA tokenizer-only
```

After another physical check for an empty GPU, >=31 GiB free VRAM, >=100 GiB
available host memory, and >=50 GiB available disk, the only science command is
the same checked launcher with normal device visibility and `acquire-once`
in place of `tokenizer-only`. A newly existing result directory bars another
launch. Runtime floors and per-token allocator checks remain active. On a
failure recover existing receipts and missingness; do not dispatch again.

After the terminal closes, obtain its SHA-256 separately on Furnace, transfer
only the closed results, and replay on the Mac:

```text
python scripts/read_v27_single_inline.py --folder RECOVERED --source SHA --terminal-sha256 REMOTE_DIGEST --tokenizer PATH --write NEW_REPORT_JSON
```

This re-derives the input bytes and golds, verifies the original before/after
tensor digest and file manifest, re-decodes every output ID, checks every
resource/allocator step, and reads out the frozen endpoints. No model call,
measurement from an unavailable role, or score from a held-out panel is part
of replay. A closed terminal and its independent replay, not this protocol,
are the evidence that the run actually happened.

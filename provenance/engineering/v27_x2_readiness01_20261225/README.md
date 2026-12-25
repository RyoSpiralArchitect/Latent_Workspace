# X2 readiness 01 · verified inputs, no admission

[Decision and review map](../../../docs/v27/FT_READINESS_01.md) ·
[Fixed contract](../../../configs/v27/FT_READINESS_01.json) ·
[Current assignment lock on Linux](ASSIGNMENT_LOCK.json)

The two readouts below have different strength. Both must return
`HOLD_NO_DISPATCH`. This is deliberately not a training entry point.

```sh
CUDA_VISIBLE_DEVICES="" python -I -B scripts/v27_ft_readiness.py --tokenizer "$V27_TOKENIZER"
# Only on the operator with both prepared V22 and V26 bundles:
CUDA_VISIBLE_DEVICES="" python -I -B scripts/v27_ft_readiness.py --tokenizer "$V27_TOKENIZER" --verify-prepared
```

The first rebuilds the paired Booth keys, answer sidecar, comparison
graph, both literal training banks and the archived schedule checks.
The second also reconstructs all 32 paired windows from the actual data,
including the old row order, C/P/D denominators, X tails and both views.
Neither loads pretrained weights. Tokenizer bytes are pinned; no fetch.
To run the synthetic regressions with the operator's Python environment:

```sh
CUDA_VISIBLE_DEVICES="" PYTHONPATH=src python -B -m pytest -p no:cacheprovider -q tests/test_v27_ft_readiness.py
```

The [first source subset](PREPARED_ROWS.json) omitted a historical MMLU
source file and stopped before verification. The complete subset at
`27d6d0e4` matched. Adding two comparisons during review invalidated the
old input lock as intended. [The second record](CONTROL_LOCK.json)
at `473afb23` preserves both task and label digests on both routes;
only the analysis graph and generator changed. The records give
`git archive --format=tar.gz` path lists, commits and transported SHA-256.
The current checkout and receipts are checks of input identity, **not**
7B compatibility or authorization.

After independent review the [assignment check](ASSIGNMENT_LOCK.json)
at `942350d9` added paired-assignment accounting, strict invalidity
markers, reverse losses and a same-row counterexample. The teaching
schedule, prompts, answers and comparison edges are unchanged from
`473afb23`. Both the operator replay and all 14 new tests passed on CPU.
Earlier lock digests are historical, not accepted as the current contract.

## Read the seals

- [Booth-01](../../../scripts/v27_booth_panel.py) regenerates 512 logs.
  Every record has two links and two ordered word pairs. Both native
  inputs are token-checked against the original instruction template
  and context limits. Per route the 5,120 unique tasks, 5,120 labels
  and 27,648 comparison edges are hashed separately as canonical JSONL.
  An edge is a regrouping, **not** another answer.
- Each of ten fixed-question contrasts pairs 2,560 cases per route:
  link only, labels only, whole visitor rows, whole fact rows, edited
  pair order, other pair order, one-word edit, case, just names, just
  contents. The 2,048 ordinal-only pairs change one question ID. There
  is no model readout, hidden-label validation or calibration pass.
- [Endpoint fixtures](../../../tests/test_v27_ft_readiness.py) cover
  positional shortcuts, missing cells, invalid flags, mixed repairs, caps, ties,
  punctuation and a favorable word contrast that loses to EOS.
  The grader does not attest how a caller obtained a suffix. Compare the
  256 joint edit transitions and the 128 double-assignment transitions.
  A same-row lookup gets 128/256 but 0/128; the old primary read alone
  cannot identify address improvements.
- [Existing tiny replay](../v27_ft_bridge01_20261218/README.md) covers
  neither independent 7B starts nor a v4 file restore. The Mac artificial
  teacher check remains a recorded failure. No protected panel, judge,
  update, network fetch or checkpoint is part of this verification.

The old calibration screen stays blocked. **FAIL · winner: none ·
non_regression: NOT_ESTABLISHED.**

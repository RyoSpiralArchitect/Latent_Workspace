# Booth-01 and X2: evidence map

**28 December 2026.** Read training and inference as separate comparisons.
O is the original Mistral, I and W the two independent fits, not switches
on one checkpoint. The teaching contrast was fixed in [X2-FT01](X2_FT_01.md).
A later experiment does not overwrite an earlier stop.

## Where to verify

The pins are **report** commits, not executable source seals. Use the
source and tokenizer hashes in each bundle for provenance. Reproduce a
historical verifier in a separate checkout of its pin, from the repository
root, with the local dependencies and no model service. Commands below
name the script **inside its linked bundle** unless prefixed by `scripts/`.
Use Python without `-O`. Set `CUDA_VISIBLE_DEVICES=""` explicitly on
the offline commands (leaving it unset is not equivalent). For example,
at the corresponding report pin:

```sh
CUDA_VISIBLE_DEVICES="" python -I -B provenance/engineering/v27_x2_ft03_20261227/verify_local.py training
```

The [pair replay](../../provenance/engineering/v27_booth01_pair01_20261228/REPLAY.md)
recorded Python 3.13.13, NumPy 2.5.4 and tokenizers 0.22.2 locally.
This differs from the NumPy 2.5.2 pin in [pyproject.toml](../../pyproject.toml);
do not assume these environments or the accelerator runtime are identical.
Do not invoke a launcher or use write modes.

| Evidence | Report pin | Offline check or scope |
|---|---|---|
| [Original O](../../provenance/engineering/v27_booth01_original_20261226/REPLAY.md) | `dd6588014b8d` | `scripts/verify_v27_booth_original.py --tokenizer TOKENIZER`; 10,240 replies |
| [Earlier files](../../provenance/inventory/v27_x2_prior_weights_20261226/README.md) | `cef0bec5d046` | Before and after receipts, not restorable model bodies |
| [FT01](../../provenance/engineering/v27_x2_ft01_20261226/README.md) | `743224776181` | `verify_local.py qualify`, `stopped.py`, `host_budget.py`; one check update, no training |
| [Bounds on O](../../provenance/engineering/v28_booth_route_bounds01_20261226/README.md) | `743224776181` | `route_bounds.py` and `full_vectors.py` with `--tokenizer TOKENIZER`; no rollout of a mean |
| [FT02](../../provenance/engineering/v27_x2_ft02_20261226/README.md) | `4c971f33cdfe` | `verify_local.py qualify`, `stopped.py`; teacher completed, stopped before the learner loaded; no observed learner updates, terminal count null |
| [Waiting parent](../../provenance/engineering/v27_x2_host_imports_20261226/README.md) | `d3fe0506d0ee` | `verify_wait.py` pins the then-current controller, **not** the FT03 revision |
| [Small CUDA fixture](../../provenance/engineering/v27_x2_efficiency01_20261227/README.md) | `e25cc98a7c89` | `verify.py`; timing on random weights only |
| [FT03](../../provenance/engineering/v27_x2_ft03_20261227/README.md) | `e635102c8215` | `verify_local.py training`, `elapsed.py training`, `describe.py`, `paired_readout.py`; six engineering updates, 32 + 32 scientific |
| [Paired generations](../../provenance/engineering/v27_booth01_pair01_20261228/REPLAY.md) | `666f62725316` | 20,480 new replies plus O; public projections vs separate private raw replay |
| [Stability](../../provenance/engineering/v27_booth01_stability01_20261228/README.md) | This report | `stability.py`; same exposed Workspace subset, no acquisition |

FT01 and the O bounds interleaved. The review separates their paths;
the original history including both is retained. FT03 did not resume
either failed attempt. Its execution source is `f6e0b5a44167`; the
paired generation source is `cad2fc7bee3f`. Portable verification cannot
re-hash absent checkpoints or replace an on-host physical audit.

## What the comparisons support

- [Eight and sixteen answers](../../provenance/engineering/v27_booth01_pair01_20261228/README.md)
  measure different requirements: preserve all other answers around an
  edit, then require it again with assignments reversed. Check gains
  **and** losses on each read separately.
- [Same failure across reads](../../provenance/engineering/v27_booth01_pair01_20261228/ORDER.md)
  is a selected diagnostic, not a new evaluation set. The order examples
  motivate a question about when the query meets the record. No hidden
  state was transplanted in these measurements.
- [Protected answers](../../provenance/engineering/v27_booth01_stability01_20261228/SUMMARY.json)
  can improve through choice or stopping. Neither establishes isolation
  of an internal edit, broad capability gains or retention of base skills.

One fit per teaching path. **Old gate FAIL / winner: none /
non_regression: NOT_ESTABLISHED.** No release decision.

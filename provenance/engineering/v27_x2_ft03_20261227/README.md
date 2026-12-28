# V27 X2-FT03 · two verified full-parameter fits

**27 December 2026 UTC.** I and W each finished 32/32 updates. Both final
files matched their save receipts on Furnace. The [training observations](READOUT.md)
show sensitivity to the edit on both paths, but less consistent first-word
selection on W when line order changed. Those are observations during training,
not a comparison of the two final models on the same inference path.

Old expression gate **FAIL** · winner: **none** · non_regression:
**NOT_ESTABLISHED**. No free generation or judge calls. FT01 and FT02
remain incomplete; neither was resumed.

## What was compared

[Scientific plan](../../../docs/v27/X2_FT_01.md) ·
[FT03 execution contract](../../../docs/v27/X2_FT_03.md) ·
[Preflight and source seal](PREPARATION.md)

Both fits started independently from the pinned Mistral-7B-Instruct-v0.3:
7,248,023,552 parameters, cut 4, seed 47, BF16 eager, FP32 CPU Adafactor
masters, learning rate 2e-7, no weight decay. One global clip at 1 was
active in 32/32 windows on each side. Only the eight X2 teaching inputs
at the end of each window changed path: inline (I) versus Workspace (W).
Each arm saw 2,259 legacy + 256 X2 rows = 2,515. C contained 20,860
positions including 16,763 P; D had 5,755. X added 256 words and 256
EOS positions without changing the C denominator.

1. [Qualification](QUALIFICATION.md): after verified archival of five
   inactive trees, free SSD space rose from 82.50 to 124.52 GiB. CPU and
   CUDA each passed the same 1,466 tests without skips.
2. [7B checks](CHECKS.md): 1,885/1,885 same-weight teacher checks,
   matching FT01 inline step one and the shared 61-row prefix in W.
   Each separate-process restore matched its own uninterrupted step two
   (74/74 rows, numerical state and payload). Six engineering updates.
3. [Before retirement](CANARY_BEFORE.json) and [after](CANARY_DELETED.json):
   the two verified step-one files alone were retired without backup;
   the records were pinned on both machines. Neither supplied training
   weights. These were operator actions outside the training process.
4. The training operator ran 08:02:18–13:00:20 UTC (4 h 58 min 02 s),
   I then W. All seven roles closed. **64 scientific, 70 total** updates.
   The [physical audit](TRAINING_VERIFICATION.json) bound 1,065 source files
   at `f6e0b5a44167326ba56ab2e1bdad7c8953c5b5b4` and 12,230 raw entries.
   The [portable replay](TRAINING_REPLAY.json) checked the role manifests,
   source, qualifications, checks, retirement, both fits and terminal record.

## Time and memory

[Phase timers](TRAINING_TIMES.json) · [Host observations](TRAINING_HOST.json)

| Measurement | I | W |
| --- | ---: | ---: |
| Forecast / measured role time (s) | 9,436.7 / 8,901.1 | 9,397.5 / 8,923.0 |
| Rows + updates, excluding checkpoint I/O (s) | 8,680.15 | 8,679.33 |
| Host available at entry / sampled minimum (GiB) | 118.66 / 58.11 | 118.67 / 58.80 |
| Host journal immediately before final write (GiB) | 88.80 | 89.38 |
| GPU free at entry / sampled minimum (GiB) | 31.36 / 16.45 | 31.36 / 16.45 |
| Peak CUDA reserved (GiB) | 28.97 | 28.97 |
| Minimum projected disk remaining (GiB) | 52.38 | 53.33 |

The registered forecast limit was 11,520 s and the hard role limit
14,400 s. Each arm logged 5,723 paired host/GPU readings. The pre-write
journal is separate from the successful 56 GiB save check. Each update
released unused pinned blocks after staging and across 14 conversion
groups: 480 returns per arm. Group boundaries are not tensor size caps.
The [matched first-step comparison](CHECKS.md) does not isolate a speedup
from host load, allocator state or available RAM.

At 960 return-boundary samples per arm, minimum free swap was 2.77 / 2.61
GiB. These are not measurements during the final writes. The separate
two-second training observer lost its raw stream on disconnect. I has
only a live summary (23 samples in the approximate save window); W's
external save observation is **unknown**. This does not erase the nine
zero-free-swap samples during the earlier I canary save. None of the
sampled checks guarantees continuous headroom.

## Custody and reproduction

Both bodies remain in `latent-v27-x2-ft03-20261227/checkpoints/` on the
Furnace SSD, not in Git. Each is 29,004,701,708 bytes. No off-host
checkpoint backup is claimed. The audit observed 67.28 GiB free.

| File | Rehashed SHA-256 |
| --- | --- |
| `arm_I_step32.pt` | `cd5e161049110c359a9a85e6afd037da896cdbb49b7b8c3f05cba6e84b92d3b7` |
| `arm_W_step32.pt` | `257ccc6115aa14e7893e7d457d03714df88498743c6c9e039c5b707d4ac3a50c` |

The [training archive](TRAINING_RECEIPTS.json.gz) has 11,190 entries;
SHA-256 `bc7e6a56c2b11848623b5132773f7e0347ec9c104ac874b2cf63e5fd9bd131f1`.
The private training metadata copy includes three additional logs.
Across phases the offline replay excludes seven logs, two private
teacher tensors and the distillation registry from the raw comparison.
It checks the physical audit receipts, not the weight bytes themselves.

Run from this directory with the matching repository and dependencies.
These commands use no checkpoint, model inference, or write option.

```sh
CUDA_VISIBLE_DEVICES="" python -I -B verify_local.py training
CUDA_VISIBLE_DEVICES="" python -I -B elapsed.py training
CUDA_VISIBLE_DEVICES="" python -I -B describe.py
CUDA_VISIBLE_DEVICES="" python -I -B paired_readout.py
```

The first analysis readback rejected 512 Python tuples serialized as
JSON arrays. [Original failure and hashes](ANALYSIS_READBACK.json).
The offline reader now constructs lists at the source. Comparisons were
not weakened; both original analysis artifacts replay unchanged. This
was not a new execution source, training attempt or measurement.

# V27 X2-FT03 · prequalification evidence

**27 December 2026 JST · preflight only.** Neither a successful 7B
restore nor a scientific result. Old expression gate **FAIL** · winner
**none** · non_regression **NOT_ESTABLISHED**.

[Trial contract](../../../docs/v27/X2_FT_03.md) ·
[Frozen settings](../../../configs/v27/X2_FT_03.json) ·
[Preflight record](PREFLIGHT.json) · [Storage identity](ORIGINAL_STORAGE.json)

**First prelaunch sample:** [Disk hold](PRELAUNCH.json), not a failed
training attempt. After relocating one verified inactive tmpfs tree, the
operator reported 116.52 GiB of available host RAM and 32,110 MiB free
GPU memory with no compute clients. The persistent disk had **82.50 GiB**
available against 123.75 GiB required (41.25 GiB short). No phase was
claimed at this observation. Do not use a compression estimate as a lease.
All thresholds remain in force. Restore guidance and the storage ledger
remain private on the operator and the Mac.

Both machines independently selected 1,065 source files at
`f6e0b5a44167326ba56ab2e1bdad7c8953c5b5b4`. The identical seal has SHA-256
`9477f3c19143377c7b780c43e4c13b3bb7584dc5d42fc77fc68fbd712ae0d69f`.
The Mac-only CPU suite passed all 1,466 selected cases in 169.83 s.
This does not replace the required isolated Furnace CPU and CUDA
qualification. The existing [FT01](../v27_x2_ft01_20261226/README.md)
and [FT02](../v27_x2_ft02_20261226/README.md) receipts are historical;
neither is a partial success of FT03.

On Furnace a CPU-masked preparation validated 32 ordered windows /
2,259 legacy + 256 X rows per arm (2,515 total; C 20,860, P 16,763,
D 5,755 and X 512 positions). No pretrained model was started. The
P/D row counts in this preparation report are input counts, not
new same-weight sentinel results.

[check_storage.py](check_storage.py) checked the three original BF16
shards in the pinned model cache against the content-addressed store,
index coverage, sizes, and dtype. It streamed 291 tensors / 7,248,023,552
elements in module registration order and sorted key order. Both
predicted state hashes match the frozen reference. These storage checks
are separate from the two required runtime hashes on the loaded model.

[sample.py](sample.py) reads current resources without claiming any
stage. It is not a reservation. The operator must use the sealed source
above, not a later evidence commit. No phase may be reissued based on
a new sample. The external launcher rechecks memory and disk and
claims each stage exactly once. No lease, torch import, or model
launch belongs to the standalone sampling tool.

## Evidence chain after a successful phase

1. [Physical audit](audit_furnace.py) on the operator: verify the source,
   closure, roles, numerical state and both checkpoint file digests.
2. [Recover](recover.py) closed metadata only. Exclude both teacher
   tensors and all checkpoints; retain logs and the distillation
   registry privately, not in the portable archive.
3. [Offline replay](verify_local.py) on the Mac: check the full
   qualification manifest, ordered cases, CPU audit and live leases,
   then every available phase in order. Include all intermediate pinned
   returns through the final group, earlier exact inline bytes, both
   same-route restores, the two timing gates and any retirement ledger.
4. Only following full training, [describe](describe.py) the training
   streams. These are pre-update observations and forced positions.
   They are not a free-generation evaluation or evidence of improved
   general capability.

## Conversion envelope, not machine memory

[Header sizes](HEADER_SIZES.json) match the three FT01 header hashes.
The [calculation](projection.py) uses the 291-parameter order from the
original inline update, also checked against the legacy state hash. A
counter-only simulation of the actual FT03 hook places **13 intermediate
drains** and one final drain after the staging release; [all group
boundaries](PROJECTION.json) agree. One group's final tensor can carry
its size over the 1 GiB target.

Assuming power-of-two pinned blocks and immediate unused-block return,
the BF16-to-FP32 conversion band peaks at **27.9072 GiB** versus **42.0015
GiB** with the last drain only. Including both rounded banks before
conversion gives **30.0010 GiB**. These figures exclude existing masters,
other state, optimizer work, snapshots and allocator/system overhead.
They are not sampled RAM, GPU memory, or evidence that admission will pass.

## Fixture checks

The separate offline evidence suite passed **39/39** on the Mac.
It covers the exact source inventory and two digest conventions,
single-unit resource shortfalls, release-group corruption, the historical
step boundary, and the passive training analysis. The initial toy
group fixture used its own 400-byte floor; the replay correctly rejected
it. The fixture now records the unchanged 24 GiB plan floor using
simulated counters. No live limit or execution source changed.

Run the evidence fixtures without any pretrained model or CUDA access:

```sh
CUDA_VISIBLE_DEVICES="" python -B -m pytest -q -p no:cacheprovider provenance/engineering/v27_x2_ft03_20261227
```

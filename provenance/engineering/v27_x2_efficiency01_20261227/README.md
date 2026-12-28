# V27 X2 · bounded full-update memory and throughput

27 December 2026 JST · **Synthetic engineering comparison only**.
No original learner, teacher, generation, judge, checkpoint retirement or FT03
launch. Old expression gate **FAIL** · winner **none** · non_regression
**NOT_ESTABLISHED**. [Offline replay](verify.py) · [computed summary](SUMMARY.json).

## What changed for an iteration

On the Furnace RTX 5090 a three-row update without per-row debug digests fell
from **368.33 to 291.47 ms** (20.87% less wall time in this fixture). With
debug digests it fell from **402.80 to 324.65 ms** (19.40% less). These
are per-step time reductions, not a 7B throughput prediction.

| CUDA median, ms | Frozen owner | Integrated | Interpretation |
| --- | ---: | ---: | --- |
| Step 1, with spill SHA after each row | 402.80 | 324.65 | Includes optimizer initialization |
| Step 2, without debug SHA | 368.33 | 291.47 | Same row sequence; optimizer already initialized |
| ↳ rows | 128.40 | 125.88 | Includes forward, backward and spill |
| ↳ update | 200.29 | 141.06 | Includes checking, conversion, clipping and Adafactor |
| ↳ fingerprint | 40.06 | 24.23 | Independent native and CPU master digests |
| CUDA reservation peak per trial | 148 MiB | 148 MiB | No overall VRAM reduction demonstrated on this model |

[Raw final CUDA trials](OWNER_FINAL_CUDA.json) · [benchmark](measure_owner.py) ·
[CPU sanity pair](OWNER_FINAL_CPU.json) · [prior CPU-only changes on CUDA](OWNER_CUDA.json).

The random, local Mistral has 19,143,168 parameters (6 layers, cut 3,
512 hidden, 256 vocabulary). Each window contains one direct CE row and
two with memory. The benchmark loads the pre-change owner and pool by
pinned file hashes from `d3fe0506` and verifies shared engine dependencies.
Both receive the same synthetic contract, seed, three 10-target rows, BF16
native parameters, global clipping and CPU Adafactor. The synthetic
contract's source field is held fixed; actual revisions are recorded
separately. No pretrained model is involved.

One warm-up per implementation, then six paired trials in alternating order.
All 14 CUDA samples agree exactly on initial state, both row-receipt trees
(including step-one spill hashes), update receipts, fingerprints including
RNG, and both checkpoint payload digests. The payload digest itself, setup,
file I/O and 7B role guards are outside the timers. Columns are independent
medians; the two steps also differ in optimizer state, so subtracting them
does not isolate debug cost. CPU owner runs have only one measured pair
and are correctness checks. No cross-device bitwise identity is claimed.

## Separating the levers

- **Read the same bytes.** [Native audit](../../../src/latent_workspace/native_audit.py)
  feeds a contiguous byte view to the original SHA-256 framing. A single
  digest is never split. Independent per-master streams and the independent
  model/master fingerprints can use one helper and the caller. The helper only
  sees contiguous CPU tensors, joins before mutation, and cannot touch CUDA.
  The original [state primitives](../../../src/latent_workspace/optimizer_state.py)
  and [transport](../../../src/latent_workspace/offload.py) remain intact.
- **Check every element.** For large contiguous CPU/CUDA FP32 and BF16 tensors
  only, mask out sign and mantissa and reject any block containing the maximal
  exponent. All other cases keep the ordinary finite predicate. No rescaling,
  reduction of the gradients themselves, or NaN replacement. The CPU masks
  operate on at most 1,048,576 values at a time. CUDA reduces status flags to
  one verdict with at most 32 MiB per raw mask. [Tests](../../../tests/test_native_audit.py)
  include all 65,536 BF16 patterns; CPU FP32 tests cover all 65,536 upper
  halves with three low halves, not all 32-bit patterns.
- **Return only idle pinned blocks.** The [owner](../../../src/latent_workspace/native_owner.py)
  consumes validated gradients in the original order. The
  [host callback](../../../scripts/v27_x2_host.py) retains the full reservation
  before FP32 expansion, synchronizes CUDA and drains after each group and
  once at the end. The next group cannot borrow release credit from a
  previous group. Both [live training](../../../scripts/v27_x2_training.py)
  and [offline replay](../../../scripts/v27_x2_gate.py) check the planned
  budget, the remaining live bank, the host floor and coverage. A failed
  release blocks clipping and the update. No CPU cache flush and no release
  of another process's memory.

### Controlled costs on Furnace

[Transport experiment](TRANSFER.json) · [script](measure_cuda.py).
Three BF16 spills into a 168 MiB bank. One warm-up per mode, then all six
mode permutations; every gradient digest and transfer receipt agrees.
A sentinel pinned allocation remained live. A 16 MiB target deliberately
exercises several drains on this small input. The sampled band is the peak,
at release boundaries, of pinned allocator bytes **plus logical FP32
gradients**, excluding the sentinel. It is not RSS, free RAM or a peak for
the whole training process.

| Median | Two releases | Grouped alone | Grouped + bounded finite |
| --- | ---: | ---: | ---: |
| Pinned + FP32 band | 516 MiB | 368 MiB | 368 MiB |
| Check and consume | 97.10 ms | 97.24 ms | 7.38 ms |
| Convert and return | 75.94 ms | 77.85 ms | 78.29 ms |
| Total including spills | 311.57 ms | 299.42 ms | 216.28 ms |

Grouping is a memory trade, not a demonstrated speedup by itself. In the
[earlier pair](CUDA_FURNACE.json) it took **311.00 vs 291.42 ms** total
with variation already evident before release. The combined path saves
time principally at the finite check. Concurrent CPU services were not
stopped or controlled.

[Gradient probe](GRADIENTS.json) · [script](measure_gradients.py).
291 synthetic BF16 tensors (680.51 MiB total), including **one** actual
maximum size of 256 MiB. Six post-warm observations per mode, all orders,
nine adverse controls. Extra peak GPU **allocated** over the live slabs:
640 MiB / 7.87 ms for the historical predicate; 640 MiB / 4.92 ms when
batching verdicts alone; 32.01 MiB / 4.91 ms with bounded masks. This is
not total reserved VRAM or evidence of a 608 MiB whole-model saving.

[CPU reads](CPU_FURNACE_BOUNDED.json) · [Mac control](CPU_MAC_BOUNDED.json) ·
[script](measure_cpu.py). Synthetic 168 MiB BF16 + 336 MiB FP32, two CPU
threads, six alternating matched observations after warm-up. Furnace median
reference → bounded: spill digest 72.82 → 40.81 ms, master digests
204.63 → 44.47 ms, state fingerprint 254.81 → 86.04 ms and FP32 finite
145.09 → 14.27 ms. Python allocation tracing is separate from timing and
excludes native storage. For the spill hash the traced peak drops from
about 32 MiB to under 2 KiB. On Mac the same spill speedup was only 1.06×.
Do not add independently measured savings or multiply them into a 7B ETA.

## Where 7B remains untested

[FT01](../v27_x2_ft01_20261226/README.md) recorded 69 rows: 188.64 s
of row work, 506.96 s of **checks-only** spill hashes and 104.90 s for
update plus fingerprint. The new byte views would avoid 931.53 GiB of
cumulative Python payload copies for those hashes, not that much live
RAM. No digest was dropped. At those same row means, the unchanged
11,520 s time limit, 600 s overhead and 32 updates would allow 126.19 s
per update. This is a sensitivity calculation only: actual admission
uses the second warm window's two row strata and the slower of both
update times. That second window is absent.

[Original 291-tensor header accounting](../v27_x2_ft01_20261226/HOST_BUDGET.json):
one logical bank B = 13.5005 GiB, rounded R = 15.0005 GiB assuming
power-of-two blocks. With the old two-release policy the conversion band
is R + 2B = **42.0015 GiB**. With a 1 GiB target, the last tensor can
overshoot by at most 0.25 GiB. For y bytes unconverted after a group g,
the band before draining is at most
`2(B − y) + (8/7)(y + g) ≤ 2B + (8/7)(1.25 GiB)` = **28.4296 GiB**:
8/7 is the worst rounded/logical ratio in these headers. Including the
two pre-consumption banks gives **30.0010 GiB**. This models only this
band under immediate idle return. It excludes parameters, optimizer
scratch, checkpoint snapshots, other allocations, fragmentation and
unrelated processes. It is **not measured 7B memory**.

[FT02](../v27_x2_ft02_20261226/README.md) stopped at entry, a different
problem addressed separately by the [short-lived validator](../v27_x2_host_imports_20261226/README.md).
These changes operate **after** entry. The role still needs 100 GiB free
host RAM, a 24 GiB running floor plus remaining expansion, 56 GiB at
snapshot admission, 31 GiB GPU entry and 50 GiB disk residual after the
forecast. The [post-test sample](CHECKS.json) is not a lease.

## Verification and next decision

[Final checks](CHECKS.json) · [focused fixture](smoke.py) ·
[return and replay tests](../../../tests/test_v27_x2_efficiency.py).
The 32k-tokenizer random X2 tests force an intermediate return on CUDA
(256 KiB test budget), both inline and workspace: check steps 1/2, save
and restore across the boundary, exact replay of 2, then fresh starts
without debug hashes. They are small in-process file replays, not two
fresh 7B processes. The separate 19M owner benchmark uses a 4 MiB target.
The [initial fixture stop](SMOKE_01_STOP.json) occurred before CUDA tests:
the added fixture checked the idle-device limit after initializing CUDA.
[Its regression tests](test_fixture.py) enforce the pre-context check and
4 GiB fixture cap. No production limit changed.

The closed FT02 plan remains on two releases. A **new**, separately
authorized and sealed trial must pin
`recovery.conversion_group_bytes = 1073741824`, include the new tests,
use distinct paths and fresh admission, qualify CPU then CUDA, match
the complete original inline step (including all 69 debug hashes), check
the shared prefix and both independent file restores, and satisfy the
unchanged timing/resource gates. Keep failure receipts and canaries
until the existing retention conditions are met. Do not reissue FT02.

Offline only, with the recorded Git history present, from repository root:

```sh
python -I -B provenance/engineering/v27_x2_efficiency01_20261227/verify.py
```

This reads local receipts and Git blobs; it never dispatches a job.

# FT01 recovery decision · account for the host pool, not just live tensors

**Proposal following a stop, not a second dispatch.** Keep the original
[negative receipt](README.md), source and directory immutable. No change
to the numerical experiment, replay equality, elapsed-time cap, CPU/GPU
and SSD floors or old claim limits. Do not transfer other projects' files
or count their disappearance toward feasibility.

## Reconstruction

Read only the three original safetensors **headers**, compare their keys
with the model index, verify the byte lengths of all 291 BF16 tensors
and match one bank to the recorded transfer statistics.
[Inputs and arithmetic](HOST_BUDGET.json) · [replay](host_budget.py).
The model and raw teacher bodies stay on Furnace.

| Quantity | GiB | Meaning |
|---|---:|---|
| One logical bank | 13.5005 | First spill (accumulator), or one later staging set |
| Two logical banks | 27.0010 | Observed before consumption, not bytes known free afterward |
| Two banks if rounded per tensor to powers of two | 30.0010 | 96 × 112 MiB rounded to 128 MiB per bank adds 3 GiB across both |
| FP32 master gradients | 27.0010 | Logical live gradient sizes during the update; separate from FP32 master parameters |
| Last completed boundary | 40.7193 | Recorded MemAvailable, 15.2807 GiB below the save requirement |
| With one rounded bank returned | 55.7198 | **Still short** by 0.2802 GiB |
| With both rounded banks returned | 70.7202 | Hypothetical headroom 14.7202 GiB |

The last two scenarios assume every byte is idle and returned one for
one with no other memory change. They are **not** admission estimates.
Host and swap state, pending events, fragmentation and active allocations
can invalidate them. During update one independent sample of the
process's `Pss_Shmem` was 31,477,736 KiB (30.0195 GiB), close to this
rounded total. This includes other shared memory, does not measure
pinned allocator ownership, and was not taken after the save gate.
The retained-pool explanation needs a controlled test. We did not
observe a second warm window or pass the time projection.

```sh
python -I -B provenance/engineering/v27_x2_ft01_20261226/host_budget.py
```

On the machine with the pinned model, add `--original /absolute/model/directory`
to re-read the index and headers. The code performs no weight loads,
imports no framework and does not give launch permission.

## Minimal change to investigate

[CompleteCPUWindow.take](../../../src/latent_workspace/offload.py) validates
the completed window and transfers the accumulated tensor references.
[NativeFullUpdateOwner.step](../../../src/latent_workspace/native_owner.py)
then pops each one into a float32 master gradient, clips the global norm
and applies the optimizer. Releasing a Python reference and returning a
pinned allocation to the OS are different events.

1. Use an opt-in resource observer for the new attempt only. In the
   installed Furnace torch build, `torch.cuda.memory.host_memory_stats()`
   exposes `allocated_bytes.current` (active + cached rounded bytes),
   `active_bytes.current` and `num_host_free`. Log those, MemAvailable,
   free swap and wall time at fixed stages. Measure the original GPU
   counters separately. No GPU contact during CPU-only checks.
2. At the completed, synchronized handoff **after take**, return only
   idle pinned blocks via `torch.accelerator.memory.empty_host_cache()`
   while the BF16 accumulator is still referenced. Do not use
   `torch.cuda.empty_cache()` for this host-memory job. Before FP32
   expansion, ensure the observed availability can carry the temporary
   gradients with the host floor intact. Do not defer the first release
   until the snapshot: it would miss the observed intra-step trough.
3. After consuming the last accumulator, return idle pinned blocks
   again before clipping and updating. No arithmetic or optimizer reorder,
   no altered spill dtype, no live-buffer invalidation. Check allocator
   and host snapshots at each boundary. Preserve guard records outside
   the equality fingerprints, and include both releases and subsequent
   reallocation in measured timings. Abort if the required API is absent
   or a floor is not met. Do not infer global free memory from allocator
   counters, or claim continuous telemetry from boundary samples.
4. Check a bounded CUDA fixture with genuine D2H transfers, outstanding
   references and the same sync discipline. Compare passive vs unmodified
   step, native weights, masters, optimizer, RNG and gradients exactly.
   Include non-CUDA bypass, empty/incomplete windows, failed callbacks
   and resource guards. Re-qualify the sealed new source on CPU then CUDA.
5. From the same base and the exact frozen rows, require new inline
   step one to match FT01's common state, all 69 row receipts with
   accumulated gradients and all numerical outputs. Preserve any
   intentionally changed source identifiers separately, never relax
   numerical comparisons. Check the 61-row shared prefix with W and
   both same-route file restores through step two. Do not interpret
   FT01's in-memory result as an available resume checkpoint.
6. No canary retirement before **both** independent replays and the
   verified two-host ledger. Require physical body hashes and a clean
   fresh admission before training. Check the time budget using actual
   warm windows; no extrapolation from window one approves the run.

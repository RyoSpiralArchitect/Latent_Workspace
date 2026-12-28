# Booth-01 · FT03 final pair, development readout 01

28 December 2026 JST. One new readout, not another fit. The frozen
[FT comparison](../../../docs/v27/X2_FT_01.md) governs interpretation;
[original acquisition](../v27_booth01_original_20261226/PLAN.md) governs
inputs and decoding; [FT03](../v27_x2_ft03_20261227/README.md) governs
the final bodies. Keep C/D closed. No other generation, judge, updates,
new checkpoints, deletion, threshold change, model selection or release.
Old expression FAIL · winner: none · non_regression: NOT_ESTABLISHED.

- Reuse original O only: 10,240 archived responses. Before launch, raw
  replay at the original commit reconstructed all suffixes and scores,
  and the current compact replay and input seals matched. No resampling.
- Use step 32 from I then W in separate processes. Require the exact
  FT03 terminal, per-role save, payload, execution, optimizer, RNG,
  buffers, master and history fingerprints. Recast the saved CPU FP32
  masters to native BF16 for inference only. Require the native state
  hash before and after generation and the original graph contract.
- Same 5,120 native prompts per route per body, inline then Workspace,
  20,480 new replies. Cut 4, no cache, eager BF16, seed 47, greedy full
  vocabulary, EOS 2, cap 24 including EOS. No forced IDs, batched
  prefixes or labels. Use the original capture and endpoint code.
  Every step keeps its prefix, argmax, ties, peak, EOS and logit digest;
  the entire first vector is preserved privately.
- New immutable source, CPU checks on both machines and a GPU-masked
  tokenizer and checkpoint preflight. Use the same physical window,
  runtime, per-token allocator and resource guards as O, plus the 56 GiB
  restore check. No reissue on a stop. Preserve missingness. Require
  both terminal manifests and closed receipt verification before scoring.
- At each fixed read path compare W−I, W−O and I−O. Primary: both edited
  targets and all six stable answers bare-correct on each of 256 units.
  Show losses, gains and W−I interaction, both assignments on the same
  128 pairs, and the original 34/256 and 9/128 controls without changing
  eligibility. Coverage after training is descriptive only.
- Follow the same paired ordinal, layout, first-ID, spelling, lookup,
  direct-control, termination and fixed-question contrasts as planned.
  Do not treat repeated presentations as independent. Do not equate
  teacher-forced EOS with stopping, a relative advantage with improvement
  over O, or an exposed development panel with independent validation.

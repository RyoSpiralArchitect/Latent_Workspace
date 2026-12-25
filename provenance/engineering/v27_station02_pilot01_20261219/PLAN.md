# Station-02 / pilot 01 · frozen original only

Parent design: [Station-02](../v27_x2_design01_20261219/STATION.md) at
`8d458e95d34c72ebbff614d1b37c6c64d19f6169`. This execution does not revise that design,
the earlier [bridge hold](../../../docs/v27/FT_BRIDGE_01.md), or an acceptance test.
No order expansion, fine-tuning, judges or checkpoint writes.

- One independent reply per frozen key, in file order. 32 logs × 10 questions
  × 2 views. No deduplication across routes. No filtering, retries or resumption.
  Only the prompt export (SHA-256
  `c74e2936580de001177da48d879c921f612084a3d2272e467c09322b04f2b2a6`)
  goes to the caller; the solution export stays on the analysis machine.
- Original Mistral-7B-Instruct-v0.3, native cut 4, eager BF16, no KV. Greedy
  over the full vocabulary, first maximal index, EOS 2 or 24 generated
  tokens. Each prefix and mask is witnessed on the actual forward.
  Preserve every literal and the entire unmasked first score vector;
  no scoring intervention. `PULSES.jsonl` is the shared receipt filename,
  **not** a pulse experiment. Verify source, graph, body before/after,
  prompt identities, raw argmax, guard order, stop, literals and manifest.
- Existing 60 s physical screen (≥52 GiB disk, ≥100 GiB host, ≥31 GiB
  GPU, idle, stable disk) and per-token guards unchanged; no other jobs
  displaced. Any failure is terminal; preserve missing data.

## Readability, not a new gate

Keep the committed Station scorer unchanged. Show all, both-controls-correct
in **both** views, and its complement. Retain ID set, target slot, edit
and stable addresses, alias classes (including double inversion), caps,
first/case/bare responses, repairs and damage. Describe first-token
preferences using max across the **two** valid spellings, keeping ties,
off-list replies and raw case distinct. Aggregate margins cannot stand in
for generated answers. ID sets are bundled frames, not estimates of a
single factor. Repeated endpoints and edits are not independent samples.

If component lookup fails, localize that failure before interpreting an
apparent composition gap. If component responses are readable but composition
fails, ask whether an edit changes only the intended destination. A ceiling
also limits the use of this panel for measuring improvement. Do not select
a learner from this run or silently extend it.

Old gate: FAIL · winner: none · non_regression: NOT_ESTABLISHED.

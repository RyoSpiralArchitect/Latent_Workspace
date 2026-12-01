# V24 FT04 final bodies — 2026-12-01 (V26 lifecycle L1)

Ryō chose lifecycle **L1** for V26 Phase B on 2026-12-01: free disk for its two
native full-FT arms by retiring V24 FT04's two final bodies
([design](../../../docs/v26/PHASE_B.md), Resources). Training both arms needs
about 120.1 GiB free; Furnace had 75.51 GiB.

The exact allowlist is [INVENTORY.json](INVENTORY.json): **2 files /
58,008,827,800 bytes (54.0249 GiB)** in
`latent-v24-recruitment-ft04-20261023/checkpoints/`:
`inline_step32.pt` and `workspace_step32.pt`.

- **Why they can go:** both FT04 arms finished 32 updates
  (`V24_ROUTE_FT_32_EACH_COMPLETE_NOT_QUALITY`), and their only planned
  consumer, the V24 recruitment readout, finished
  (`V24_RECRUITMENT_READOUT_COMPLETE_NOT_QUALITY`, 2026-10-27). No pending plan
  on `main`, the V24/V25 branches or V26 loads them. Both arms started from
  original Mistral, so neither is a starting point for later work. The
  2026-11-14 capacity note protected them for that day's decision; this is
  Ryō's new decision.
- **What is lost:** their only tensor bytes. Unlike the V22 duplicate, no
  other file holds an equal state. Any future FT04 replay, readout or
  continuation would need retraining from original Mistral at source
  `4b69c6b0`. Sealed results, receipts and state fingerprints are unchanged.
- **Retained:** original Mistral, V23 `off_step32.pt` and `on_step32.pt`
  (their identities are checked before and after), every other body, data and
  other projects.

The inventory rehashed both full bodies against their checkpoint receipts (both
matched) and recorded their static identities (inode, device, size, mtime,
ctime, one link), the four completion statuses and the hashes of eight
evidence files (both source seals, both state receipts, four FINISHED files).
Execution refuses a different ledger or a repeat, rechecks the statuses,
evidence hashes and retained identities, rehashes both bodies before deleting
either, compares identities again immediately before each unlink, and unlinks
only those two regular files: no directory operation and no retry.

**No weight backup exists here.** Git records hashes and metadata, not
reconstructable tensor bytes. Deleted bodies cannot be recovered from Git.

Evidence on Furnace:
`/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-v24-ft04-retirement01-20261201/`
(`retire.py`, sha256 `e6d8e597…`, and `evidence/INVENTORY.json`, sha256
`97f1239c…`).

**Executed 2026-12-01 14:46 UTC by Ryō.** The [terminal receipt](DELETE_FINISHED.json)
confirms both exact files were deleted after ledger commit
`6e3a7b216d5428398b193d6d6d79d4b4fc3b27f0` was pushed; the
[start receipt](DELETE_STARTED.json) pins the ledger digest and a script hash
(`e6d8e597…`) equal to the published [retire.py](retire.py), and
[DELETED_0](DELETED_0.json) / [DELETED_1](DELETED_1.json) name each file.
Both bodies were rehashed again before either was deleted. Free disk rose
from 75.48 to 129.51 GiB (filesystem snapshots, not a quota).


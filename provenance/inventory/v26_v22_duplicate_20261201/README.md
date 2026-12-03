# V22 step-32 duplicate of V23 P-off — 2026-12-01

Ryō's standing rule (2026-10-16): when disk is tight, record intermediate
weights no longer used in a ledger, then delete them. On 2026-12-01 Ryō approved
this one retirement so the V26 depth sweep ([design](../../../docs/v26/DEPTH_BRANCHES.md))
can be admitted. Furnace had **48.53 GiB** free against the 50-GiB floor that
every guard call checks.

The exact allowlist is [INVENTORY.json](INVENTORY.json): **1 file /
29,004,418,636 bytes (27.0125 GiB)**:
`latent-v22-full-ft-recovery01-20261021/checkpoints/training_step32.pt`.

- **Why it is a duplicate:** V23 P-off (`off_step32.pt`, retained) reproduced
  V22's complete final owner state. Native weights, CPU masters, optimizer,
  buffers, RNG, execution, completed steps, tokens seen and all 32 history
  entries have equal fingerprints in the two runs' `STATE_*.json` receipts. The
  files' bytes differ only because each payload binds its own run contract.
- **What is lost:** byte-for-byte replay of scripts that restore this exact
  file under V22's run contract (the V22 comparison, causality and diagnostics,
  and V23's state factorial). Their sealed results are unchanged. No V24, V25
  or V26 plan loads it.
- **Retained:** original Mistral, V23 `off_step32.pt` and `on_step32.pt`, all
  V24 bodies, every activation bank and dataset, other projects.

The inventory rehashed both full bodies against their original checkpoint
receipts (both matched), rechecked that the nine state fields are equal and that
V23 P-off finished `V23_PRESERVATION_OFF_COMPLETE`, and recorded each file's
static identity (inode, device, size, mtime, ctime, one link). Publish this
ledger before executing [retire.py](retire.py). Execution refuses a different
ledger or a repeat attempt, rehashes the retained twin and the target again,
compares identities before unlinking, and unlinks only that one regular file:
no directory operation and no retry.

**No weight backup exists here.** Git records hashes and metadata, not
reconstructable tensor bytes. The retained twin holds the equal state under
V23's run contract; nothing else does.

Evidence on Furnace:
`/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-v22-duplicate-retirement01-20261201/`
(`retire.py`, sha256 `d3a2bea1…`, and `evidence/INVENTORY.json`, sha256
`da6991ec…`).

**Executed 2026-12-01 11:14 UTC by Ryō.** The [terminal receipt](DELETE_FINISHED.json)
confirms the one exact file was deleted after ledger commit
`987e0e7948e3db006c66896b98ab5813b0d2c6a1` was pushed; the
[start receipt](DELETE_STARTED.json) pins the ledger digest and a script hash
(`d3a2bea1…`) equal to the published [retire.py](retire.py). Both bodies were
rehashed again before the unlink. Free disk rose from 48.53 to 75.54 GiB
(filesystem snapshots, not a quota).

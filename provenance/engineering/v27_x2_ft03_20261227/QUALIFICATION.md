# V27 X2-FT03 · device qualification

[Original preflight](PREPARATION.md) · [new admission sample](ADMISSION.json) ·
[Furnace audit](QUALIFY_VERIFICATION.json) · [portable receipts](QUALIFY_RECEIPTS.json.gz) ·
[offline replay](QUALIFY_REPLAY.json)

The initial disk hold remains in the history. Five authorized inactive trees were
archived on the same persistent SSD. Full extraction matched each tree before
retiring its expanded copy; all five archive hashes were checked again. The
private ledger and recovery tools are present on both machines. No off-host
archive body is claimed. Free disk: 82.501 GiB before,
124.524 GiB on the final pre-qualification sample, against
123.75 GiB required. No training checkpoint was used for this cleanup.

CPU **1466/1466** and CUDA **1466/1466**:
zero skipped, failed or errored. The two ordered case lists agree across
46 test files. The CPU isolation audit had 310
external samples (a sampled check, not continuous isolation). CUDA peak
allocation was 139254272 bytes, below the 4 GiB cap.

These were tiny checks, not 7B training. No claim about 7B headroom, model
quality or free generation follows. The [trial contract](../../../docs/v27/X2_FT_03.md)
still requires both same-route restores, their independent replay, the
two-body audit and separate retirement records before scientific updates.

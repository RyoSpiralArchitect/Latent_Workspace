# V27 storage · three prior final checkpoints retired

After the explicit choice to retain records without a byte backup, only
[these three checkpoints](BEFORE.json) were removed. Both machines had
the identical ledger at `0e022a91a2a6f777436f95bcbe52be84dbdd057a` before deletion. The
operator streamed the three file digests, checked the three save receipts
against the historical Git records and matched the full file hashes again
after the ledger was pinned. Files were regular, single-link, resolved to
the exact paths, with unchanged device/inode/size/timestamps, no detected
open users and no compute clients. No broad path or wildcard retirement.

| Single file | Bytes | Retained record |
|---|---:|---|
| V23 preservation off, step 32 | 29,004,418,636 | [Save receipt](../../engineering/v23_preservation_ft01_20261022/furnace/raw/off/CHECKPOINT_off_step32.pt.json) |
| V26 A, step 32 | 29,004,689,612 | [Terminal, arm A](../../engineering/v26_phase_b_training_terminal_20261203/TERMINAL_BINDING.json) |
| V26 B, step 32 | 29,004,689,612 | [Terminal, arm B](../../engineering/v26_phase_b_training_terminal_20261203/TERMINAL_BINDING.json) |

The [closed removal receipt](DELETED.json) records free space before
and after. The hashes do **not** restore the bodies. Preserve prior
results as historical observations; do not plan new inference on these
files. Original Mistral, both teacher banks, other projects, datasets,
source trees and prior execution receipts were not deletion targets.
The prospective X2 canaries require their own successful exact replays
and separate retirement evidence; neither X2 final is disposable.

# Recoverable GlyphProbe transfer retirement (one file)

Ryō authorized only the old `t10-llama32-3b-60a99aaf.tar` transfer after proof of
non-use and byte-exact recoverability on both machines. The smaller SmolLM tar, expanded
files, model snapshots, installed environments and other jobs were left untouched.

The recovered space was **6,434,734,080 bytes (5.99 GiB)**; available space at the
operation changed from **51,851,694,080 to 58,286,428,160 bytes**. This is a snapshot,
not a promise of future headroom. [Removal receipt](FINISHED.json) ·
[pre-unlink identity and process check](UNLINK_STARTED.json).

The independent whole-file SHA-256 was
`e0d41393d821dcdf96d9eac8d38dbdd45c94cc57bf120c6eba34e64e502051fc`.
All headers, extended metadata, padding and small members are preserved verbatim in
`TAR_GAPS.bin` (9,205,109 bytes). Two shard ranges, copied verbatim in archive order from
the fixed Llama snapshot instead of duplicating them, fill the rest. [Layout and
individual hashes](FILE_LAYOUT.json) · [Mac whole-stream receipt](MAC_VERIFIED.json).
The Mac pins are hard links to its original cached blobs: deleting a cache path alone
will not delete the independent directory entries. They are not two copies on that disk.
On Furnace the snapshot and expanded-file inode relationship is recorded per shard.

Private recovery directories (raw gaps and weights are **not in Git**):

- Mac: `/Users/ryohiga/SpiralReality/backups/ltws-v27-glyphprobe-transfer-20261204`
- Furnace: `/home/ryospiralarchitect/rw_artifact_backup/ltws-v27-glyphprobe-transfer-20261204`

For intentional recovery, run the escrowed [operator](custody.py) with
`python3 -I -B custody.py restore --new-file /absolute/new/destination.tar` on one of
those hosts. The destination must not exist and must have enough free space.
The operator verifies all segment hashes and the final SHA while writing.
On Furnace the restore reads both shard ranges only from the expanded-file paths
(`EXPANDED` in custody.py), not from the Hugging Face blobs that share their inodes.
If either expanded file has been removed, the Furnace restore fails even though the
same-inode blob is still present, and it can leave a partial destination file of up
to 6,434,734,080 bytes, which must then be deleted by hand. The Mac restore uses its
own hard-linked pins. This operation
verified reconstruction as a byte stream independently on each machine; it did not
write an extra 6 GiB tar to either disk. The non-root process survey and cooperative
lock do not purport to attest hidden privileged daemons.

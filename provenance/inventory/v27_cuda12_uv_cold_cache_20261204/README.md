# Two cold OCR package-cache entries, recovered to the Mac

Only the unpacked uv caches for `nvidia-cudnn-cu12==9.9.0.52` and
`nvidia-cublas-cu12==12.9.0.13`, and their corresponding three version-index
entries each, were retired from the August OCR project's private uv cache.
No installed library, scientific weight, dataset or other cache was removed.

With the uv lock held, the [custody tool](custody.py) verified ordinary-file
single-link ownership, exact package versions, mounts, aliases and lack of
observable consumers. It compared the tar members and contents against the
source. [STARTED.json](STARTED.json) bound the archive and private verification
inventory digests before unlinking. [MAC_ESCROW.json](MAC_ESCROW.json) is an
operator summary, not tool output: no committed code writes it, it records no time
or host, and the Mac decompression and member check (which compared member names)
appear in it only as a prose field. The [65-member journal](UNLINKED.jsonl) and
[terminal](FINISHED.json) are committed here; that they match the copies on the
Furnace and Mac is an operator statement with no receipt.
Actual disk space gained during unlinking: **2,010,570,752 bytes (1.87 GiB)**.
The temporary tmpfs copy was removed after verifying the permanent Mac copy.

Private backup: `/Users/ryohiga/SpiralReality/backups/ltws-v27-cuda12-uv-20261204/cuda12-uv-pair.tar.zst`
(1,186,096,889 bytes; SHA-256 `f31e901e8c22c8c9dca326833d19458e09afd968c0fcf71206417533e61fa207`).
The archive, package-manager metadata and full private file inventory are not in Git.
To restore if requested: verify its SHA and the private inventory, stop package
consumers, check for conflicting paths, transfer privately to Furnace, and
extract with GNU tar `--keep-old-files --zstd` from the original uv root
`/home/ryospiralarchitect/scratch/local-doc-triage-20260825/.cache/uv`.
Then compare the restored contents with the archive. No restoration was performed.

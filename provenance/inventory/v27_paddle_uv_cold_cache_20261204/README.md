# Cold package cache custody (Furnace; V27)

**Scope:** one August PaddlePaddle-GPU 3.3.1 cp311 uv installation-cache
payload and its three exact version-index entries under
`/home/ryospiralarchitect/scratch/local-doc-triage-20260825/.cache/uv`.
The installed environment, OCR data, project source, trained weights and
every other package/version are out of scope. This is not a model cache.
The [retirement tool](retire.py) checks the exact distribution, single-link
payload, working processes, mounts, uv lock, inventory and archive against
Mac's digest before unlinking only verified members. Its first read-only
process survey refused inaccessible user-session infrastructure; OS service
identity was subsequently verified via systemd/loginctl. All ordinary
workloads must still be observable and outside the old project.

## Verified before retirement

- Backup: `paddle-3.3.1.tar.zst`, **2,153,534,227 bytes**. SHA-256
  `d8eba4f3e1a691f802d5b5fdc8205fe84abd9104df27432211eef825a425dcc9`
  on Furnace and independently after transport to the Mac. Archive contents
  compared against the unpacked source; no network download required to restore.
- Private Mac copy: `/Users/ryohiga/SpiralReality/backups/ltws-v27-paddle-uv-20261204/`.
  The archive (including private package-manager metadata) is **not** in Git.
  A temporary matching archive was kept on Furnace through retirement under
  `/home/ryospiralarchitect/rw_artifact_backup/ltws-v27-paddle-uv-20261204/`.
- Full pre-removal receipt `PADDLE_VERIFIED.json` retained in both locations;
  receipt SHA-256 `d045a94662b31abaf984b0a0abd29535366e6f6ce49bcb4428447f91616de474`.
  Neither that receipt nor the `PADDLE_RETIRE_STARTED.json` that would bind it is
  committed, and the Mac-side digest check has no committed output, so this digest
  and the Mac recheck are operator statements.
  Inventory SHA-256 `f530f8e2af5552c67c5ba7d75159bcb6b633717930c2b6debe52215e8f6053cf`;
  expected recoverable allocated bytes: **4,728,532,992**.
- Restore only if needed: stop consumers; recheck the archive digest and
  inventory; examine exact target paths for collisions. Extract the archive
  under the original uv root without overwriting anything
  (`tar --keep-old-files --zstd -xf /path/to/paddle-3.3.1.tar.zst` from that
  root), then compare with `tar --compare --zstd`. No restoration or
  reinstallation was part of this operation.

## Closed outcome

The [retirement terminal](PADDLE_RETIRE_FINISHED.json) records **4,733**
verified file/directory/index entries removed and a +4,727,967,744-byte
filesystem change during unlinking (other activity is possible). The
temporary Furnace copy of the compressed archive was [removed separately](ARCHIVE_RELOCATED.json)
after verifying the permanent Mac copy (that receipt was not written by a committed
script); that same-Furnace duplicate did
not provide a second usable disk for training. Keep the private Mac archive
and its ledger. No model file, installed environment or project data was
removed. Timestamped [post-cleanup resource check](../../engineering/v27_binding_calibration01_20261204/POST_CLEANUP_RESOURCES.json):
55,709,827,072 available bytes, above the 50 GiB floor.

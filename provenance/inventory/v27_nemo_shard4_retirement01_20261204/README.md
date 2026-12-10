# Retirement of the last cached Nemo shard (Furnace, 2026-12-04 JST)

Only the separately approved `model-00004-of-00005.safetensors` alias and its sole
4,907,529,456-byte blob were removed. Neither the original 7B Mistral nor either
V26 checkpoint was a removal target. The V26 A/B checkpoint metadata matched
before and after; this was not a fresh tensor rehash of A and B.

[Preparation](PREPARED.json) records the full local SHA-256, public pinned LFS
object identity and byte-range response, inode/link and process-use checks.
The same prepared bytes (`ef5f48d0a39485b75720f3b175cc92d76c74063fcc8e22392803ff1ef766b4a2`)
were in Mac Git commit `63cfe63b` and the dedicated Furnace ledger commit
`207c77e7b1a0d7451cc88e9e832974dcfe820c10` before deletion.
[Start](STARTED.json) and [finish](FINISHED.json) were copied back with matching
digests; the terminal Furnace ledger commit is `236cd7452d2206ac60bcc2a1caf1b99ec10c4b2f`.
Free space increased by 4,907,536,384 bytes at the instant of removal.

No local tensor backup was made. At the time of retirement the [pinned upstream
shard](https://huggingface.co/mistralai/Mistral-Nemo-Instruct-2407/resolve/04d8a90549d23fc6bd7f642064003592df51e9b3/model-00004-of-00005.safetensors)
was reachable: the local bytes hashed to SHA-256
`02a05716064ca298c767b7accf9aed9153f9e090eff4605b871de005ce7ce3a9`, the LFS object ID
that the Hugging Face API declared for this pinned file, and an anonymous 1-byte range
request returned the expected total size. The upstream bytes themselves were not
hashed, and the API's declared fields are not stored in the receipt. With no local
backup, this check carries the whole restore path.
Future upstream availability is not guaranteed. No Nemo tensor shard remains
in this snapshot; restoring this one file alone would not restore the full model.

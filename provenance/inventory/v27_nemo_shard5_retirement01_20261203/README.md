# Nemo cache: shard 5 retired, shard 4 retained

The [completion receipt](FINISHED.json) records one 4,907,496,272-byte tensor
blob and its one snapshot link removed from the Furnace cache. Available space
went from **50.63 to 55.20 GiB** (+4.57 GiB). The other surviving Nemo shard
(4), the original Mistral-7B model and both V26 trained bodies were outside the
removal set. Shard 4 and both V26 step-32 checkpoint file identities were
checked unchanged after removal. Cut 8 was still running at the post-check;
no scientific process was restarted.

The [pre-removal ledger](PREPARED.json) binds the exact paths, byte count,
inode and link identities, upstream content address and full local digest.
It was recorded in both Mac and Furnace Git before unlink. Local and remote
copies of [STARTED](STARTED.json) and [FINISHED](FINISHED.json) matched by SHA-256.

There is no new tensor backup. To restore **this shard**, download
`model-00005-of-00005.safetensors` from
`mistralai/Mistral-Nemo-Instruct-2407` at revision
`04d8a90549d23fc6bd7f642064003592df51e9b3` using the original HF cache dir,
then check SHA-256 `f41f0dd6989345ad1f29d6ab341cbf965bec0954bd90884913ff4cb1b8cc8402`
and the snapshot alias. The pinned public file was accessible immediately
before removal. To load the entire model offline again, also restore
[shards 1–3](../v26_nemo_partial_retirement_20261203/README.md).

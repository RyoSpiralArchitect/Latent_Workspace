# Optional remaining Nemo shard: inspection only

**No deletion, cache mutation or GPU work.** The [prior retirement](../v26_nemo_partial_retirement_20261203/README.md)
removed shards 1–3. This inspection compared the two surviving aliases of
`mistralai/Mistral-Nemo-Instruct-2407` revision
`04d8a90549d23fc6bd7f642064003592df51e9b3`. Shard 5 was smaller:
4,907,503,616 allocated bytes vs 4,907,536,384 for shard 4. At observation,
50.65 GiB was free. Reclaiming shard 5 alone **would** bring that to about
55.22 GiB if other filesystem activity did not intervene.

The [read-only receipt](OBSERVED.json) records exact paths, object identities,
full local SHA-256 and anonymous pinned LFS byte-range evidence for shard 5,
all observed aliases and consumer checks. It is not deletion approval or a
durable tensor backup. If later approved, recheck source and path identities,
live users and links before any change; remove only the named blob and alias.
The pinned upstream restore recipe for this exact shard is to obtain
`model-00005-of-00005.safetensors` at that revision using cache directory
`/home/ryospiralarchitect/.cache/huggingface/hub`, check the complete
SHA-256 `f41f0dd6989345ad1f29d6ab341cbf965bec0954bd90884913ff4cb1b8cc8402`,
and verify the snapshot alias resolves to the content-addressed blob. Restore
of this shard alone would not restore offline model availability (1–3 absent).

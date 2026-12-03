# Minimum partial eviction of the pinned Nemo cache

The 50 GiB readout floor could not be reached with even the two largest
shards at 40.69 GiB free. The authorized scope was the minimum number, three:
shards 1–3 of five from `mistralai/Mistral-Nemo-Instruct-2407`, revision
`04d8a90549d23fc6bd7f642064003592df51e9b3`. This is not V26's base model.
The [pre-removal Git ledger](PREPARED.json) was hashed on the Mac and Furnace;
all three full local SHA-256 digests and sizes matched upstream LFS. The operator
checked unauthenticated byte-range reads, single links, snapshot aliases,
process use and non-target metadata. Only three blobs and their three symlinks
were unlinked; shards 4–5 and the other metadata remain.

[Observed](FINISHED.json): 43,690,414,080 → 58,371,022,848 available bytes
(+13.67 GiB; 54.36 GiB free). No tensor backups were created. This cache cannot
load Nemo offline until restored. To restore, use Hugging Face's downloader
with `cache_dir=/home/ryospiralarchitect/.cache/huggingface/hub`, the exact
revision above, and each filename in the ledger's `rows`. Check the recovered
blob SHA-256 and alias target against the same ledger. Availability was
verified at eviction; it is not a promise about future distribution.

# X2-FT01 · engine admission, not a model result

- [Predictions and limits](../../../docs/v27/X2_FT_01.md), frozen in
  8d222fd66b0c8cf763fbd0ea2276c64680494ef0. The older hold remains on its original scope.
- Execution d097fdbb2c50f273e7af6078f3fb6d899b86937f, 1,056 entries; independent Mac / Furnace
  seals matched before launch. Mac inputs replayed on the CPU with the
  pinned tokenizer; real rows and teacher manifests checked on the operator.
- [Selection](../../../configs/v27/X2_FT_01.json): Mac CPU 1,392 passed.
  Earlier local development checks exposed omitted historical sparse
  paths and a near-uniform tiny random CPU head exceeding the existing FP32
  normalization tolerance. Restored the files on both systems; used the
  repository's existing peaked synthetic head **only** in the new scratch
  test. No tolerance change or scaling of real weights.
- [Furnace audit](QUALIFY_VERIFICATION.json), [exact receipts](QUALIFY_RECEIPTS.json.gz).
  CPU and CUDA each passed 1,392/1,392 on 42 files, no errors, failures
  or skips. The ordered (path, class, test) triples match. CPU observer:
  287 external samples, no owned GPU client detected. Peak CUDA allocation
  reported by the tiny test parent: 139,254,272 bytes. This is not a
  7B estimate. This stage performed zero pretrained updates.

Replay from the matching repository tree (Python with PyTorch installed):

```sh
CUDA_VISIBLE_DEVICES="" python -I -B provenance/engineering/v27_x2_ft01_20261226/verify_local.py qualify
```

The command validates the committed source selection, test XML, observer
journal, results and receipt hashes without launching a learner or contacting
Furnace. Compressed archives are gzip JSON maps of relative filenames to
their exact UTF-8 contents. Private logs and tensors are not included.

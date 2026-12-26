# X2-FT02 · engine qualification only

Local matched run on 26 December 2026 JST. [FT01 stopped before save](../v27_x2_ft01_20261226/README.md); it is not resumed.
See the [memory protocol](../../../docs/v27/X2_FT_02.md), [frozen scientific plan](../../../docs/v27/X2_FT_01.md) and [attempt config](../../../configs/v27/X2_FT_02.json).

- Execution commit: `7eabef7d43fee4967ab8d226fcdfac0a42ca24f5`. Mac and Furnace independently selected the same 1,059 files; byte-identical seal SHA-256 `a0f41cfbb059b0a989e1e313e1ba11f3256f313e5c7615172e7f36caf1d22e84`.
- Mac CPU: 1,411 passed in 154.49 s. The prior 1,392 remain; 19 new ownership and pressure checks were appended. Preflight validated the 32 windows and 256 X inputs on the operator.
- Furnace: CPU **1,411/1,411** and CUDA **1,411/1,411** in the same test order across 43 files. No failures, errors or skips. Ordered case digest `65e129f29042d58986d8ff594b8b6671d120a271478a2208e7c4561b3b743466`.
- CPU visibility was masked. A separate process sampled GPU ownership 288 times without detecting an owned GPU client. This is not continuous OS isolation.
- The tiny CUDA test parent reported 139,254,272 bytes peak allocated, below the 4 GiB cap. This does not estimate 7B peak usage.
- [The live fixture](../../../tests/test_v27_x2_host.py) checks D2H accumulation, both pinned returns, an unrelated live pinned tensor and equality with the original update including the state payload. No pretrained update or claim of model utility at this stage.

[Furnace audit](QUALIFY_VERIFICATION.json) · [portable receipts](QUALIFY_RECEIPTS.json.gz) · [offline replay](verify_local.py)

```sh
CUDA_VISIBLE_DEVICES="" python -I -B provenance/engineering/v27_x2_ft02_20261226/verify_local.py qualify
```

Use the matching source tree with PyTorch installed. The gzip archive is a JSON mapping of relative filenames to exact UTF-8 text. The separate log archive stays private. The offline command never loads a model, contacts the GPU host or launches any test or training role.

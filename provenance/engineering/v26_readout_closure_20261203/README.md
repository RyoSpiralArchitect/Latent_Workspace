# Offline inputs for the eventual V26 readout

This directory prepares the Mac to replay a closed result. It is not a
terminal, a verdict, or a reason to repeat a cell on Furnace.

- Main questions: the Phase A prepared inputs in the
  [generation replay](../v26_generation_delta_20261203/README.md).
- Development replication: the original Phase B `INPUTS.json.gz`
  ([manifest](../../../configs/v26/phase_b_rows_20261202/MANIFEST.json),
  2,598,022 bytes, SHA-256
  `1994a4dacad6b22cc702c6be87f02a279b2dd4bedff6f2d0a98947af2a1cdbbe`).
  The compressed local copy stays out of Git. The
  [assembler](../../../scripts/assemble_v26_readout.py) reads its `panel`
  key for development replication. No release-reserve examples are
  requested, used, or scored.
- Primary and preservation are **two separate successful terminals**. Obtain
  each terminal digest independently from Furnace before combining the sealed
  evidence. An open or failed stage is not a zero; a closed main task is not
  the registered joint decision.

## Reconstruct the original primary raw directory after completion

The existing [per-stage collector](../v26_passage_eval01_20261203/recover_stage.py)
recovers the scored files and principal receipts. Its scope intentionally
omits **14** dispatcher logs, resource traces and identity records. List
them with `python3 -B primary_view.py list-supplement`. After confirming
the successful original primary terminal on Furnace, retrieve precisely
those 14 closed files into a separate local `supplement-raw/`, preserving
their relative paths. Keep the transfer receipt outside that directory.
Do not change the previous four recovery directories.

Then run from this folder:

```text
python3 -B primary_view.py build --supplement-raw supplement-raw --terminal-sha256 <independent-Furnace-SHA256> --out primary-raw
```

The [offline verifier](primary_view.py) requires exactly **44** files in
the combined view, the original source seal and plan, the successful sentinel,
both completed roles, and all outer and nested digests. A test fixture
passing these checks is not a real primary terminal. Even the **real**
primary terminal does not supply the six separate preservation roles.

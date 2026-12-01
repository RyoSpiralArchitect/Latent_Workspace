# V26 depth sweep 01 — natural passages as native latent memory (frozen host)

2026-12-01. **FROZEN, NOT DISPATCHED.** Design:
[DEPTH_BRANCHES.md](../../../docs/v26/DEPTH_BRANCHES.md); plan:
[DEPTH_SWEEP_01.json](../../../configs/v26/DEPTH_SWEEP_01.json).

- **What it will record:** every cell of 3,270 BoolQ questions and 1,000 SQuAD
  questions. Each is asked closed book, with its passage inline, with the
  latent prompt but no memory, and at cuts 0, 2, 4, 6, 8, 12 and 16 with its
  own and a partner's passage as latent memory. That makes 55,590 BoolQ cells
  and 17,000 SQuAD generations.
- **What it decides:** branch B for native full FT, or that there is none, by
  the frozen rule, which the sealed summary applies itself. Branch A is
  cut 4.
- **What it does not do:** no weight update, checkpoint, judge call or weight
  deletion. It is not a training result or a release.
- **Blocked:**
  - Furnace's free disk equals the 50-GiB guard floor, so dispatch waits for
    a retirement Ryō approves and runs.
  - The tokenized input bundle must be prepared on Furnace and its manifest
    committed before sealing.

# V26 Phase B training terminal: both scientific arms completed

**V26_PHASE_B_ARMS_32_EACH_COMPLETE_NOT_QUALITY.** Both arms started from
the original host, at cuts 4 and 8. Each completed 32 updates on the exact
same ordered 2,259 rows: 20,860 CE targets (including 16,763 preservation
targets) and 5,755 distillation targets. The dispatcher recorded 64
scientific updates, or 69 including the two canaries and the replay.
Elapsed training-dispatch time was 19,105 seconds (5 h 18 min).

On 2026-12-03, [read-only verification on Furnace](FURNACE_VERIFICATION.json)
streamed **both entire 29,004,689,612-byte checkpoint files**, checked their
SHA-256 against the save receipts, verified all 845 sealed source files at
`c433f287ce56dc54243acf484ecb4788d26a5da0` and rehashed every file in
the 9,266-entry raw terminal manifest. Both training/checks phase and
per-role manifests cross-checked against the originals. No model was loaded
or executed by this recovery. No checkpoint or private bank moved to Git.

The [machine-readable binding](TERMINAL_BINDING.json) records exact hashes,
cursors, panel scores and gradient shares. The [compressed evidence](TERMINAL_RECEIPTS.json.gz)
contains 99 closed JSON records as a map of relative paths to original UTF-8
text. [Local replay](verify_local.py) verifies those selected bytes, the
unchanged source files and the sealed training summary, and recomputes every
step's exposure and development means from rows. Run
`python3 -B provenance/engineering/v26_phase_b_training_terminal_20261203/verify_local.py`
from this worktree. The retained historical gate is **FAIL**, winner **none**,
non-regression **NOT_ESTABLISHED**.

| Paired development measurement (lower is better) | Cut 4, base → step 32 | Cut 8, base → step 32 |
| --- | ---: | ---: |
| BoolQ verdict KL, 128 positions | 0.8512 → 0.1283 | 1.6877 → 0.3496 |
| SQuAD span KL, 606 positions | 0.2394 → 0.0763 | 0.4666 → 0.1119 |
| Code NLL, 2,088 targets | 0.6983 → 0.6280 | 0.6983 → 0.6226 |
| Instruction NLL, 1,957 targets | 1.2733 → 1.1604 | 1.2733 → 1.1521 |
| Prose NLL, 508 targets | 3.0314 → 3.0143 | 3.0314 → 3.0174 |

There were 256 paired distillation development rows and 40 development NLL
rows per snapshot. Both cuts closed part of their prompt-to-latent KL gap;
cut 8 started farther away and ended farther away. These changes are **not**
evidence by themselves that correct passages improve answers, that the deeper
cut wins, or that broad capabilities were preserved.

The world examples accounted for 1.35% (cut 4) vs 9.20% (cut 8) of the
sum of squared **individual** row-gradient norms, a 6.84× ratio. This
meets the registered WORLD_DOMINANCE flag's numerical condition; it does
not select a winner. The statistic ignores vector cancellation and cannot
identify how much of the actual optimizer step caused any gain. Use matched
right/wrong/empty and inline readouts, with preservation and replication,
before motivating a V27 learning change.

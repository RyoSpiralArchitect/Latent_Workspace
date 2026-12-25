# Whole state or just the block's writes?

[Prospective plan](PLAN.md) · [Terminal](public/FINISHED.json) · [Focal decisions](public/FOCAL.jsonl) · [Previous swap](../v27_matched_swap01_20261217/README.md)

Holding the original model fixed, exchange either the whole state
after block 22 (R22) or its attention and MLP outputs (AM22), only at
the final prompt position. The denominator is the subset of eight
layouts per cell whose bare correct response becomes incorrect when the
unqueried card repeats the target. It excludes pre-existing errors.

| Route and first-line name | Layouts | New losses / 8 | R22 repairs | AM22 repairs | Reverse R22 losses |
|---|---|---:|---:|---:|---:|
| Workspace current pass | return | 6 | 6 | 0 | 5 |
| Workspace current pass | other | 3 | 3 | 0 | 3 |
| Inline permit | return | 6 | 6 | 0 | 6 |
| Inline permit | other | 5 | 5 | 2 | 3 |

The other panel changes owner **and** bystander slot. It is not independent
replication. The contrasts do not select a layer to train. At R22 the
directed correct/correct content controls have 0 breaks out of 4, 6, 4,
4 respectively; that does not generalize to replacing layout. In the
full audit the Workspace layout control broke 3/4 and 3/6 respectively.

The full historical audit at `d0f95f10cd6018829e42240f5c599f73e5cdccf1`
reproduced its report exactly: 60,928/60,928 decisions, 62,123 forwards.
The public 2,816-line projection keeps both directions and all sites for
both first-line A/B focal cells (all clean none/gold and matching gold
exchanges), before filtering on outcome. It omits layout and other
intervention controls, operator telemetry and weights. For the table,
run `python -I -B scripts/recount_v27_transfers.py writes`. With the original
bundle, add `--raw /path/to/PULSES.jsonl` to check the complete source digest
and exact projection. Isolated CLI bootstrap tested separately on this
review branch. No updates. Historical FAIL · winner: none · non_regression: NOT_ESTABLISHED.

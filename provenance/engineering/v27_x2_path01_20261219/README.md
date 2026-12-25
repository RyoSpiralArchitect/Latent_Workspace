# Can an earlier state change which word wins?

[Plan](PLAN.md) · [Focal interventions](public/FOCAL.jsonl) · [Terminal](public/FINISHED.json) · [Previous write contrast](../v27_writes01_20261218/README.md)

Eight layouts crossed with owner and bystander-order changes give 32
first-line pairs per focal condition. A has no repetition and B repeats
the requested word. Of those pairs, 17 and 21 respectively lose the bare
answer on B. Ask which of those losses an A → B last-position transfer
repairs. R is the whole post-block state; A20 is the attention output
only. These are separate single-position interventions.

| Condition | R16 | R17 | R19 | A20 | Reverse R17 losses |
|---|---:|---:|---:|---:|---:|
| Workspace current pass | 0/17 | 7/17 | 11/17 | 9/17 | 4/17 |
| Inline permit | 1/21 | 15/21 | 16/21 | 10/21 | 16/21 |

A transfer can carry a useful change without establishing where the
answer was computed. The final position already depends on context;
changing its input also changes its key and value. These are two exposed
name × route cells, not a route-controlled estimate. Do not add a layer
penalty or count these as learned repairs.

The full offline audit reproduced all 72,448 decisions (74,068 forwards)
and the report at `fa9a4cf1ccc472846cbe010be765603cefe6d5dc` byte for byte.
The [recount](../../../scripts/recount_v27_transfers.py) uses 2,688 unchanged
lines: all clean A/B endpoints plus both directions at all 20 sites
for these two conditions, before selecting losses. Other edges, self
checks, operator telemetry and weights are not in this projection.
Run `python -I -B scripts/recount_v27_transfers.py path`, optionally
`--raw /path/to/PULSES.jsonl` for the complete archive hash and exact
subset check. The remaining path analyses belong to the next diff.
No updates. Historical FAIL · winner: none · non_regression: NOT_ESTABLISHED.

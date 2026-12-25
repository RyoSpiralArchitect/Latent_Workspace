# Can the last prompt position carry the competing answer?

[Plan](PLAN.md) · [4,800 raw decisions](public/PULSES.jsonl) · [Terminal](public/FINISHED.json) · [Parent](../v27_card_overlap01_20261217/README.md)

On eight preselected first-line layouts per focal condition, A has
no overlap and B repeats the target on the other card. Six pairs in
each condition go from a correct bare color on A to a wrong answer on
B. On those **same six**, replace just the last prompt position, once,
with the donor's whole post-block residual. Remove the hooks after
the first vocabulary choice. Reuse a tail only for the same route,
recipient and first token on the deterministic, uncached route.

| Focal cell | Repairs at 18 / 20 / 22 | Reverse losses at 22 | Of which neighbor | Breaks on correct/correct controls at 22 |
|---|---:|---:|---:|---:|
| Workspace, current pass | 4 / 5 / 6 of 6 | 5/6 | 5 | 0/4 directions |
| Inline, permit | 4 / 5 / 6 of 6 | 6/6 | 5 | 0/4 directions |

The focal cells change name **and** route. Neither is a learned repair:
the easier donor already had the answer. Transport of an entire state
does not identify the computation of that block. The [recount](../../../scripts/recount_v27_transfers.py)
runs with `python -I -B scripts/recount_v27_transfers.py` from the root,
checks the terminal and raw records and reports both directions.
A loss need not be a neighbor substitution.

The full offline audit at `7c54d5d9c72e6f66029d699f4d65f90f1dc3f661`
reproduced the saved report byte for byte (4,800/4,800 decisions, 5,178
forwards). An earlier physical hold produced no data. Machine telemetry,
private window and tokenizer are omitted. The review branch also fixes
isolated sibling imports and tests `-I -B --help`. This does not replace
the historical execution revision or turn the public subset into full
runtime evidence. No updates. Historical FAIL · winner: none · non_regression: NOT_ESTABLISHED.

# Station-02 · fact-only follow-up

**Prepared, no new model replies in this snapshot.** The original pilot
is complete. The second session has not been dispatched. Neither a
position effect nor a winner can be inferred from the paired design yet.

- [What the existing vectors show](BEFORE.md) · [all 22 losses](prior/PILOT_LOSSES.md)
- [Original pilot](../v27_station02_pilot01_20261219/README.md) ·
  [question and contrast definition](../v27_station02_pilot01_20261219/NEXT.md)
- [Execution contract](PLAN.md) · [input-only delta](FACT_DELTA.json)
- [X2](../../../docs/v27/X2_ADDRESS_01.md) is a different, teacher-forced
  design. No other order, training, release or threshold change.

### Evidence and replay

Execution source `469820c4d73416127d32f4b0ea63f824a5159495`,
tree `dbf8b1b3049fab65f97789921f5e8cbd04e392df`.
The five-file delta from the pilot execution leaves model loading, native
graph, guard checks and greedy generation untouched. The exact 640 new
prompts hash to `fba5532f48c0d99e850554c214768e953de6672cbbee7c6ed0623293cd412d09`.
Only opaque inputs go to the execution host. Do not transport the joined
labels, past responses, or analysis. Use a fresh stable resource window;
the 52 GiB starting and 50 GiB live disk floors are unchanged.

With the private, previously verified original pilot receipts under
`PILOT`, run its [native replay](../v27_station02_pilot01_20261219/REPLAY.md)
at its original source commit first. At the report commit, reproduce the
printed input delta, pilot-only probability tables and literal comparisons
without a model. `FRESH` is a private run directory; `proposal/` must not
exist yet for the exporter. Use absolute paths.

```sh
python -I -B scripts/v27_station_fact_flip.py --tokenizer "$V27_TOKENIZER" --replies "$PILOT/replay/REPLIES.jsonl" --out "$FRESH/proposal"
python -I -B scripts/analyze_v27_station_fact.py --baseline-only --pilot "$PILOT" --tokenizer "$V27_TOKENIZER" --out "provenance/engineering/v27_station02_fact01_20261220/prior" --verify-only
```

After a successful new session only, verify its closed receipts with
[the native reader](../../../scripts/read_v27_station_fact.py) in a clean
checkout of the execution source above. The caller pins the original
snapshot, not a learned checkpoint. Save the independently verified SHA-256
of the new terminal file as `TERMINAL`. Then, back at the report commit,
with the private run at `FRESH` and its native readback under `replay`:

```sh
python -I -B scripts/analyze_v27_station_fact.py --pilot "$PILOT" --tokenizer "$V27_TOKENIZER" --run "$FRESH" --terminal "$TERMINAL" --out "$FRESH/analysis"
```

Repeat with `--verify-only` for exact replay. A complete join needs
both terminals, vectors, answer hashes, body and runtime parity, and the
same pilot scores. A stopped or incomplete run must remain incomplete;
synthetic answers in tests are not evidence. First/bare/canonical scores,
control intersections and complements, both direction strata, edits, ties
and case diagnostics accompany the primary direct contrast. Keep old
**FAIL** · winner **none** · non_regression **NOT_ESTABLISHED**.

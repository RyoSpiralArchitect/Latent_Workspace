# Replaying Station-02 BOUNDARY01 without inference

[Inputs fixed previously](../v27_station02_prefix01_20261221/BOUNDARY_SPLIT.json) ·
[Plan](PLAN.md) · [Terminal](FINISHED.json) · [Readback](READBACK.json) ·
[Checksums and ancestry](EVIDENCE.json) · [Results](README.md)

## Lineage

All 4,096 answers in this comparison are new. The [copy of the
proposal](BOUNDARY_SPLIT.json) has the same bytes as the original at
`4f0bc90044f4a7cdff2c4c4e5ac92e6760a5a6b4`. Its status describes the historical
**zero-observation** state. Its parent hash is the PREFIX01 input
design, not a set of responses. Only the original input IDs and task
definitions were used to create the new panel. No older answer informs
the A vs B scores.

- Execution source `4c7d586bce38c46893772360e490dbd35c529c2a`, tree
  `1ae5e7b3faf1f09aa04383beb6bb3190ff9013f8`. An isolated sparse checkout,
  950 materialized files verified at both ends. The source branch descends
  from the earlier execution, not from the corresponding report.
- Analysis and comparisons committed before collection at
  `b35243a21dbfb20e10770aaab42fbad023cb0f12`. Recreating the variants by token
  insertion and separately by editing decoded lines recovered the design
  hashes. Only opaque prompt IDs, execution source and operator files
  were transferred to Furnace. Answer and pairing keys stayed local.
- 97 CPU tests on each host, 4,096 HF template checks, 173 regression tests
  locally before dispatch. Five successful admission samples over 60 s.
  Same original Mistral-7B-Instruct-v0.3, revision
  `c170c708c41dac9275d15a8fff4eca08d52bab71`, native cut 4, BF16,
  eager, no cache, greedy seed 47, cap 24, EOS 2. The first-step head
  was not restricted to candidate words.

## Checks after dispatch

One launch, successful exit. The 11 closed files matched on Furnace,
on receipt and again at the source. Both checks of the original model
body returned `9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189`.
No parameter updates, parameter saves, continuations or retries.
[Readback](READBACK.json) verifies 8,251 forward passes and 4,096 initial
BF16 outputs. The last guard was at 463.34 s. Recorded minima in GiB:
71.62 disk free, 107.79 host available, 17.04 GPU free.

The native reader replayed the terminal and all first-token vectors.
A separate offline audit checked all 4,096 literal inputs, replies,
32,768 entries per vector and 588 paired means. The rendered inputs also
gave all eight expected row × D × gap distance cells (512 each).
Full and compact replays agree. [Record controls](RECORDS.json) and
[other decompositions](CONTROLS.json) are descriptive additions after
the plan. They change neither the [decision table](SCORES.json) nor
the calibration status. Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.

## Compact offline replay

From the report checkout set `V27_TOKENIZER` to the original tokenizer.json;
its SHA-256 is checked. The [report reader](../../../scripts/report_v27_station_boundary.py)
requires no model or network:

```sh
python -I -B scripts/v27_station_boundary_split.py --tokenizer "$V27_TOKENIZER" --verify-only
python -I -B scripts/report_v27_station_boundary.py --tokenizer "$V27_TOKENIZER" --verify-only
python -I -B scripts/v27_station_boundary_motion.py --tokenizer "$V27_TOKENIZER" --verify-only
```

The first command rebuilds the **proposal**, not the answer count. The
second reconstructs [scores](SCORES.json), [controls](CONTROLS.json),
[record counts](RECORDS.json), [paired changes](PAIRS.tsv) and [readable answers](READING.md) from
[the native token IDs](REPLIES.jsonl) and [compact first-step data](FIRST_METRICS.jsonl).
It cannot revalidate the rest of the vocabulary or hardware by itself.
In the TSV keep leading zeros. AB bits are ordered between trains,
then before facts. Change columns are B minus A. ND is the physical
number and destination position, not acquisition order. Site digits
identify fact row and slot separately. In source-string tags only,
T/N/O/D mean target / neighboring word / opposite row same ordinal /
opposite row other ordinal. Joint tags leave the source ambiguous.

In RECORDS, site bits are upper first/second then lower first/second
before and after the move. First/bare pairs give two correctness bits
per layout. The third command rebuilds [motion](MOTION.json). Its sign
pairs are upper/lower signs of B minus A, except relative_by_absolute
(ΔG, ΔP(target)); "=" means zero. Replaying [named token masses](OUTSIDE.json)
requires the original full vectors, as shown below.

## Full replay with closed private receipts

Use absolute paths `BOUNDARY` to the private evidence folder and `PILOT`
and `FACT` to the older input bundles (used only for identity checks in
the independent parser). At the clean execution commit above:

```sh
python -I -B scripts/read_v27_station_boundary.py --receipts "$BOUNDARY/furnace" --prompts "$BOUNDARY/proposal/prompts" --admit "$BOUNDARY/admit.json" --source 4c7d586bce38c46893772360e490dbd35c529c2a --terminal 4b1f9f3c06ceb080442090483a7c3a40c2ebbdda7e965197731248d16a634c1e --tokenizer "$V27_TOKENIZER" --out "$BOUNDARY/replay" --verify-only
```

Then, at the report checkout:

```sh
python -I -B scripts/v27_station_boundary_inputs.py --tokenizer "$V27_TOKENIZER" --out "$BOUNDARY/proposal" --verify-only
python -I -B scripts/analyze_v27_station_boundary.py --run "$BOUNDARY" --tokenizer "$V27_TOKENIZER" --terminal 4b1f9f3c06ceb080442090483a7c3a40c2ebbdda7e965197731248d16a634c1e --out "$BOUNDARY/analysis" --verify-only
python -I -B scripts/report_v27_station_boundary.py --tokenizer "$V27_TOKENIZER" --analysis "$BOUNDARY/analysis" --verify-only
python -I -B scripts/v27_station_boundary_motion.py --tokenizer "$V27_TOKENIZER" --pulses "$BOUNDARY/furnace/PULSES.jsonl" --verify-only
python -I -B "$BOUNDARY/audit_boundary.py" --pilot "$PILOT" --fact "$FACT" --study "$BOUNDARY" --tokenizer "$V27_TOKENIZER"
```

Full vocabulary arrays, machine identifiers and operator receipts remain
outside Git. No launch command or weight operation is part of this guide.

## Regression scope

The BOUNDARY01-related selection passed 178 tests (including the two
post-plan motion checks); Ruff lint and format passed on the ten files.
The wider local V27 sweep is **not green**: 409 passed; 25 setup errors
occurred in two older card suites. In the current report tree, 11 slot
continuation checks reject the altered native-owner source, and 14
Workspace checks reject the updated historical report tree (README only).
Both differences predate this comparison. After materializing the older
fixtures, the two modules passed 26/26 together in a separate checkout
of `541302fe96e3682376c4cb6cc5314b2dcd1463be`. Historical success is not
a pass on the current tree. No old receipt or check was relaxed.

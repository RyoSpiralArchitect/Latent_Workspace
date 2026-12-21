# Reproducing Station-02 PREFIX01 without another model call

[Plan](PLAN.md) · [New terminal](FINISHED.json) · [Readback](READBACK.json) ·
[File hashes and audit](EVIDENCE.json) · [Results](README.md)

## What was actually run

| Session | Direct observations used | Source |
|---|---:|---|
| [Pilot](../v27_station02_pilot01_20261219/README.md) | 256 / 640 | `5f44569b6e871fb0705eff7715c9ada280502898` |
| [FACT01](../v27_station02_fact01_20261220/REPLAY.md) | 256 / 640 | `469820c4d73416127d32f4b0ea63f824a5159495` |
| [TRAIN01](../v27_station02_train01_20261221/REPLAY.md) | 512 / 1,280 | `549880e15321a2c016e1eac5eab5b4fc40a6ec1a` |
| [PREFIX01](REPLIES.jsonl) | 1,024 / 1,024 | `d62c72f7ab1751e207962416f83710a3a19eb618` |

The [input fingerprint](PREFIX_SPLIT.json) is an unchanged copy of the
[historical proposal](../v27_station02_train01_20261221/PREFIX_SPLIT.json).
Its “not acquired” and zero counts describe the **pre-run** state. The
new session closes exactly that gap. The independent **next** proposal
[BOUNDARY_SPLIT](BOUNDARY_SPLIT.json) remains entirely unobserved.

The sealed PREFIX01 execution tree `972d50978df8b7dabd52c109f21ce38bd6257a26`
(945 materialized files) descends from the TRAIN01 execution source,
not its results. The analysis, input match and orientation checks were
recorded before dispatch at `dd62564c32b728c81f9bb58571663d7830f9e2f2`.
Only opaque inputs, sealed execution code and operator files were sent.
Private matches and labels were not model inputs. All prior native
readbacks and the eight previous joint analysis files replayed exactly.

One dispatch, exit 0, no retry, no learner, no checkpoint. Same original
Mistral-7B-Instruct-v0.3 revision `c170c708c41dac9275d15a8fff4eca08d52bab71`,
graph, runtime, GPU, resource limits, policy and cut as the three earlier
sessions. Body digest before and after:
`9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189`.
BF16, native cut 4, greedy seed 47, EOS 2, cap 24. Five admission samples
over 60 s. 2,048 forward steps, 135.31 s through the last guard. Minimum
free disk, available host memory and free GPU memory were respectively
71.96, 108.62 and 17.05 GiB. 1,006 unique and 18 two-way first maxima.
All 11 recovered files matched both remote hash passes.

The execution tests passed on Mac and Furnace CPU (95 each); 1,024
template comparisons passed on the operator. The Mac suite passed 165
checks before dispatch, 169 including the post-run reporting and design
checks. A second parser decoded literal train lines, facts, question,
answer and full first vector independently of the square builder:
2,048 × 32,768 values, 24 pattern tables and 280 paired means checked.
The two-axis sign summaries and platform intersections in
[COUPLED.json](COUPLED.json) are follow-up descriptions.

## Compact replay in the report checkout

Set `V27_TOKENIZER` to the original tokenizer.json (hash checked).
The following use existing files only, without model access:

```sh
python -I -B scripts/report_v27_station_prefix.py --tokenizer "$V27_TOKENIZER" --verify-only
python -I -B scripts/v27_station_prefix_pairs.py --tokenizer "$V27_TOKENIZER" --verify-only
python -I -B scripts/v27_station_boundary_split.py --tokenizer "$V27_TOKENIZER" --verify-only
```

The first command joins [new raw token IDs](REPLIES.jsonl) and
[first-step projections](FIRST_METRICS.jsonl) with their prior counterparts,
checks the old diagonal and replays [counts](SCORES.json),
[aliases](SURFACE.json), [answers](READING.md) and [paired effects](PAIRS.tsv).
Read site and four-bit columns as strings, **including leading zeros**.
`alias` uses T/N/O/D as spelling roles, while `_D` in an effect column
means destination. The last command checks unrun input hashes only.
Compact metrics cannot replace a native head replay or hardware receipts.

## Full offline replay with private operator data

First follow [the previous native checks](../v27_station02_train01_20261221/REPLAY.md).
Use absolute paths `PILOT`, `FACT`, `TRAIN` (previous RUN) and `PREFIX`
for the four local evidence directories. At the clean PREFIX01 execution
commit above:

```sh
python -I -B scripts/read_v27_station_prefix.py --receipts "$PREFIX/furnace" --prompts "$PREFIX/proposal/prompts" --admit "$PREFIX/admit.json" --tokenizer "$V27_TOKENIZER" --source d62c72f7ab1751e207962416f83710a3a19eb618 --terminal f38003e43a8e2065355d110025c7b14732c4d77f7affd89d2d6a754f00b2c318 --out "$PREFIX/replay" --verify-only
```

Then in the report checkout:

```sh
python -I -B scripts/v27_station_prefix_inputs.py --tokenizer "$V27_TOKENIZER" --out "$PREFIX/proposal" --verify-only
python -I -B scripts/analyze_v27_station_prefix.py --pilot "$PILOT" --fact "$FACT" --train "$TRAIN" --run "$PREFIX" --tokenizer "$V27_TOKENIZER" --terminal f38003e43a8e2065355d110025c7b14732c4d77f7affd89d2d6a754f00b2c318 --out "$PREFIX/analysis" --verify-only
python -I -B scripts/report_v27_station_prefix.py --tokenizer "$V27_TOKENIZER" --analysis "$PREFIX/analysis" --verify-only
python -I -B "$PREFIX/audit_prefix.py" --old "$PILOT" --fact "$FACT" --train "$TRAIN" --study "$PREFIX" --tokenizer "$V27_TOKENIZER"
```

Full vectors, hardware identifiers and private operator files stay off Git.
No dispatch command, training, judge request or checkpoint operation is
part of this replay.

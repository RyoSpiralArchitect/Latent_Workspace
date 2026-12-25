# Replay · Station-02 train-order complement

[Decision before collection](PLAN.md) · [input fingerprint](TRAIN_DELTA.json) ·
[terminal](FINISHED.json) · [native readback](READBACK.json) · [checksums](EVIDENCE.json)

Three sessions, not three models. The pilot and fact-only results are
retained at their original paths; no old prompt was resubmitted.

| Relative cells | Previously observed? | Replies | Execution |
|---|---|---:|---|
| A | [pilot](../v27_station02_pilot01_20261219/README.md) | 640 | `5f44569b6e871fb0705eff7715c9ada280502898` |
| B | [fact-only](../v27_station02_fact01_20261220/REPLAY.md) | 640 | `469820c4d73416127d32f4b0ea63f824a5159495` |
| C and D | [new raw IDs](REPLIES.jsonl) | 1,280 | `549880e15321a2c016e1eac5eab5b4fc40a6ec1a` |

The new clean execution tree was `2503e1106120742685e29ff36a70b7822bd620e7` (940
files materialized). The prior reporting branch was not its parent. The
offline reader, matching keys and analysis tests were recorded before
collection at `110de8166fa227463cccdbe68eebcdbd081695ba`. Only opaque prompts,
the sealed execution source and operator files were sent. No joined key,
answer bank or score file was passed to the model.

One dispatch, exit 0, no retry. Mistral-7B-Instruct-v0.3 revision
`c170c708c41dac9275d15a8fff4eca08d52bab71`. Same graph, cut 4, eager
BF16, no cache, greedy seed 47, cap 24, EOS 2; no learner or checkpoint.
Across the three sessions the operator checked identical revision,
runtime, graph, body, GPU, limits, policy and cut. The body SHA-256
before and after is
`9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189`.

The new run had 640 decisions per route; 2,708 forward steps in
168.91 seconds through the last guard. Five preflight samples over
60 s passed. Minimum disk, available host and free GPU memory during
the guards: 72.06, 108.53 and 17.05 GiB respectively. Each step had an
allocator and resource check. 16 tied first maxima (each two-way) in
the new data. The 11 recovered files matched both remote hashes. A
second literal parser independently decoded the prompt, memory, output
and 32,768 logits for each of 2,560 observations, checking the totals,
135 paired binary tables and 90 paired continuous means. The 93 local
and 93 remote CPU checks covered the same execution source. The local
report suite passed 152 checks before dispatch and 160 including the
post-run tests. Counts overlap; they are not additional observations.

## Reproduce from the repository

Use a full reporting checkout or include the earlier pilot/fact evidence,
X2 inputs, scripts and source in the sparse set. Set `V27_TOKENIZER` to
the pinned tokenizer JSON. No command below performs inference.

```sh
python -I -B scripts/report_v27_station_train.py --tokenizer "$V27_TOKENIZER" --verify-only
python -I -B scripts/v27_station_corners.py --tokenizer "$V27_TOKENIZER" --verify-only
python -I -B scripts/v27_station_prefix_split.py --tokenizer "$V27_TOKENIZER" --verify-only
```

The first command verifies the three raw answer sets, re-scores exact
tokens independently of logits, and checks [the ledger](QUESTIONS.tsv),
[readable answers](READING.md), [counters](LITERALS.json) and
[surface controls](SURFACE.json). The second checks [the corner
tables](CORNERS.json) from [compact first metrics](FIRST_METRICS.jsonl).
This subset permits score and pooled log-odds checks, not a replay of
the full head or of hardware guards. The last command regenerates only
the [unobserved prefix comparison plan](PREFIX_SPLIT.json).

In the TSV, the four bits always refer to A/B/C/D, not execution order
or the generator's absolute nominal-ID labels. Train order 1 = serving
train first and 2 = second. Site digits are printed row then slot,
zero based. Controls are joint across both routes and all four orders.
The older `pilot` and `reversed` keys *inside* a fact slice indicate
original and flipped **facts** within that slice (C and D for CD).

## Full provenance replay (private receipts required)

Set absolute paths `PILOT`, `FACT`, `RUN` to the three private evidence
directories. First repeat the two earlier native checks per the
[fact reproduction guide](../v27_station02_fact01_20261220/REPLAY.md).
At the **clean C+D execution commit** shown above:

```sh
python -I -B scripts/read_v27_station_train.py --receipts "$RUN/furnace" --prompts "$RUN/proposal/prompts" --admit "$RUN/admit.json" --tokenizer "$V27_TOKENIZER" --source 549880e15321a2c016e1eac5eab5b4fc40a6ec1a --terminal 47763320112d0b2dfda863fe6414d5187bbc67bbd9cb12e30a4e9269a4cfdc34 --out "$RUN/replay" --verify-only
```

At the **report** checkout:

```sh
python -I -B scripts/v27_station_train_flip.py --tokenizer "$V27_TOKENIZER" --out "$RUN/proposal" --verify-only
python -I -B scripts/analyze_v27_station_train.py --pilot "$PILOT" --fact "$FACT" --run "$RUN" --terminal 47763320112d0b2dfda863fe6414d5187bbc67bbd9cb12e30a4e9269a4cfdc34 --tokenizer "$V27_TOKENIZER" --out "$RUN/analysis" --verify-only
python -I -B scripts/report_v27_station_train.py --tokenizer "$V27_TOKENIZER" --analysis "$RUN/analysis" --verify-only
python -I -B scripts/v27_station_corners.py --tokenizer "$V27_TOKENIZER" --analysis "$RUN/analysis" --verify-only
```

The literal-only report does not require private probabilities. Separating
its grouping step after collection did not change any of the eight
predeclared private analysis files. The full vectors and operator files
stay off Git. There is no dispatch command in this handoff.

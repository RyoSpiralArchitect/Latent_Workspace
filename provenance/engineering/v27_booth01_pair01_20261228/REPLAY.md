# Booth-01 · replay without a learner

Use the report checkout and pinned Mistral tokenizer. Do not invoke the
execution entry point. None of the following commands generates a token,
loads a checkpoint, edits a result or contacts a model service. Do **not**
use `--write`. The private checks need access to the recovered raw files;
the compact checks do not.

## What was held fixed

- [Training audit](../v27_x2_ft03_20261227/TRAINING_VERIFICATION.json):
  FT03 `f6e0b5a44167326ba56ab2e1bdad7c8953c5b5b4`. The two independent
  32-update fits differ in how X2 examples are presented. I and W here
  always refer to these **teaching** paths. The original model is O.
- [Original](../v27_booth01_original_20261226/REPLAY.md):
  `cb8d515a97f2e45987534dd887539341caf4209b`.
  The original raw trace and projections were checked before reuse.
  Same native prompt file bytes for both reads as O. No offline labels,
  answers or forced prefixes in the two opaque prompt files.
- [Execution](../../../scripts/run_v27_booth_pair.py):
  `cad2fc7bee3fd043c3d6f0eeaad5caa9bbebe0a9`;
  tree `395eba4f19dae04214c8b888a1f4e71f14aa2904`.
  The same 5,022-file pre-import seal was checked on both machines
  (`d2f1ba1312b24fd3def93b9b034bf4bf8e6ed11a146db7f60d076321e8a1a816`).
  The pinned prompt hashes, reference, tokenizer and template are in
  [I](compact/I_FINISHED.json) and [W](compact/W_FINISHED.json).
- Before acquisition, 143 tests ran on each machine with GPU hidden.
  The masked preflight checked both saved payloads, training cursors,
  role identities and 10,240 prompt round trips with zero forwards.
  No optimizer step followed loading. Independently of the operator,
  [readback](../../../scripts/read_v27_booth_pair.py) rechecks the
  archived training receipts, native graph, state identities, preflight,
  admission and each resource and allocation guard. Checkpoint binary
  hashes are separate from native state hashes.
- [Paired replay, table code and independent audit](../../../scripts/analyze_v27_booth_pair.py)
  at `e85c09be0afe5e94010bd18e5d089bd46de1abcc` and
  [supplement](SECONDARY.md) with [arithmetic](step0.py) and
  [case reader](examples.py) at `4c04c4b46cc797e84fa44cde97d152bf63ed0429`
  were fixed locally before the trained outcomes were scored.
  [First-token costs](PREFERENCE.md), table rendering and additional
  controls followed at `b268d0d083ae2b73352ffff578adbda13336a1f5` before scoring.
  Local checks used Python 3.13.13, NumPy 2.5.4 and tokenizers 0.22.2.
  These are not the accelerator runtime (recorded separately).

## Compact replay

From the repository root with `V27_TOKENIZER` an absolute path, set the
readback hash from the checked custody receipt. Commands assume Python
3.13 with the project dependencies and offline environment. The two
[decision tables](compact/READBACK.json) and the [pinned O projection](../v27_booth01_original_20261226/EVIDENCE.json)
carry the labels and suffix IDs; the tokenizer rebuilds each prompt.

```sh
d="$PWD/provenance/engineering/v27_booth01_pair01_20261228"
pin="5a7a69498235ab03497d8992e573366db3771518403cc0b1c45ea4170c6ab3f9"
export CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python -I -B scripts/analyze_v27_booth_pair.py --tokenizer "$V27_TOKENIZER" --compact "$d/compact" --readback-sha256 "$pin" --out "$d/analysis"
python -I -B "$d/step0.py" --tokenizer "$V27_TOKENIZER" --readback-sha256 "$pin"
python -I -B "$d/examples.py" --tokenizer "$V27_TOKENIZER" --readback-sha256 "$pin"
python -I -B "$d/tables.py"
python -I -B "$d/preference.py"
python -I -B "$d/residual.py"
```

To inspect another matched **composed** prompt, including the opposite
assignment, add `--case 011011100 David 1` to the `examples.py` command, replacing
its three arguments with a nine-bit display, a visitor present there
and a one-based ordinal. The [examples](examples/EXAMPLES.md) use the
same function. No new query is sent to any model.

The compact replay verifies suffix spelling, first-token candidates and
ties, labels, endpoint definitions, all table bytes and example text. It
can constrain the outside logit mean with the component maxima and use a
witness; it cannot derive hidden vocabulary scores, the normalizer, or
later logits without the original receipts. [Route limits](bounds/ROUTE_LIMITS.json)
and the two witness files are **offline arithmetic**, not additional replies.

## Private replay

Set `PAIR_RAW` and `ORIGINAL_RAW` to the absolute local operator bundle
roots (each parent of `furnace/`). Use a checkout containing all sealed
paths for the first command. Read-only; no remote connection or weights
needed. The readback requires both terminal records, the original training
archive, preflight, admission windows, dispatcher receipts and pre-import
hashes, even if only one contrast is wanted.

```sh
terminal="5407db051bef08ff8a4fdc2de94108c14869bc8d85116d099dfc68b5700356a0"
python -I -B scripts/read_v27_booth_pair.py --tokenizer "$V27_TOKENIZER" --bundle "$PAIR_RAW" --out "$d/compact" --terminal "$terminal"
python -I -B "$d/audit.py" --original "$ORIGINAL_RAW" --pair "$PAIR_RAW" --tokenizer "$V27_TOKENIZER" --terminal "$terminal"
python -I -B "$d/step0.py" --tokenizer "$V27_TOKENIZER" --readback-sha256 "$pin" --raw "$PAIR_RAW/furnace"
python -I -B "$PWD/provenance/engineering/v28_booth_route_bounds01_20261226/full_vectors.py" --tokenizer "$V27_TOKENIZER" --pulses "$ORIGINAL_RAW/furnace/PULSES.jsonl"
```

[Independent check](audit.py): no project imports. Decode the actual tokens
of each input, parse the literal register, solve the two assignments and
ordinals, then match the outputs. Form edit groups by replacing the one
changing word, not by using the factor indices; pair the assignments by
dropping the assigned letters while retaining row order. Match original
controls, all-address gains, losses and interaction distributions, the
four-order sets, fixed exchanges, origin counts and 4×4 transitions by
layout. Verify full native first vectors, score and prefix identities.
An alternate shifted exponential sum is a numerical sensitivity check only;
the sealed sequential log-add-exp definition remains authoritative. Later
choices are checked against the logged prefixes, maxima, EOS, ties and
digests. Later full vectors were not saved or recomputed.

## Table guide

- In [ADDRESS](analysis/ADDRESS.json), `I_to_W` is W-trained minus
  I-trained at fixed read path. `O_to_I` and `O_to_W` compare to O.
  `gain` and `loss` are counts on the same logical keys, not a difference
  of independent samples. Interaction is Workspace change minus inline
  change. Its distribution ranges from −2 to +2 per common comparison.
- `edits.composed.bare.joint` is the primary eight-answer event;
  `double` requires both assignments. `original_24` and `original_48`
  split by the original constituent controls; `1` is the fixed eligible
  set. `coverage` is descriptive. `exchanges.fixed_eligible` freezes
  523 *single-question* assignment edges; these are neither 256 edits
  nor 128 repeats of a single question. `decisions.*.all_four` requires
  a single query correct under every visitor-order × fact-order layout.
- [PROTECTED](analysis/PROTECTED.jsonl) is a detail ledger, not the
  denominator: events where the edited target pair changed correctness
  and all six stable answers were bare-correct on both compared bodies.
  It includes all eight samples for each side of the assignment swap.
  `key` identifies the body comparison and the fixed read path; each
  answer includes its native key and paired literal, IDs and stop.
- In [ORDINAL](analysis/ORDINAL.json), layout bits are **name row then
  fact row**, upper 0, lower 1. Response bits are **first word then
  second word**; `01 → 11` repairs Q1 while Q2 stays right. The weaker
  margin is the lesser of the two log-summed spelling margins against
  the other slot of the same booth. Positive is not a full-vocabulary win.
- [FORMS](analysis/FORMS.json) separates lookups, direct and composed
  answers. `first` is the requested first ID in either case; `exact_first`
  is printed case; `bare` requires the word alone in either case and EOS;
  `exact` also requires printed case; `canonical` requires the exact printed
  ID and EOS. `after_target_immediate` uses the actual correct first ID
  as its condition. `layout_ordinal` appends the zero-based slot bit.
- [WITHIN](analysis/WITHIN.json) compares read paths inside a given
  body. Its `secondary.assignments.matched_components` is a fresh coverage
  description for that body; only the fixed O rows in ADDRESS are used
  for across-body controlled comparisons. For factor meanings see the
  [O dictionary](../v27_booth01_original_20261226/REPLAY.md#data-dictionary).

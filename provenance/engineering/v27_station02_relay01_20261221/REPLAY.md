# Replaying Station-02 RELAY01 offline

[Fixed plan](PLAN.md) · [Groups](GROUPS.jsonl) · [Fields](FIELDS.md) ·
[Terminal](FINISHED.json) · [Native receipt audit](READBACK.json) ·
[Evidence](EVIDENCE.json) · [Results](README.md)

## Lineage

The [BOUNDARY01](../v27_station02_boundary01_20261221/README.md) record,
not a fresh performance sample, supplies 320 prompts, their first-vector
hashes and their complete replies. We observe new internal projections and
counterfactual first decisions on those exact prompts. The original replies
must reproduce. The other 3,776 prior prompts were not rerun.

- Report checkout with frozen selection and plan:
  `738f57c6c4d44925e0ffc833e555e35722b0580f`. Plan and group hashes are
  recorded in the execution source. Only input IDs, opaque keys and
  equality targets went into the runner; the group labels stayed local.
- Separate execution commit `644ee6eecf0b9a4bebdeefda751591a0531d50f3`,
  tree `4e613d68fb0885d11502d4e1c626c117efaefc52`, 955 files in the
  materialized source checked before import. Seal SHA-256
  `d38ea920d15c1bc63ebc4c71db8d2c37bc09e370a036ae938f07afc4f00c0b64`.
- Original Mistral-7B-Instruct-v0.3, revision
  `c170c708c41dac9275d15a8fff4eca08d52bab71`. Input tokenizer SHA-256
  `e553af6fff7d7ad76e830608b218c5c0b0822998d5a1a96099a74cd3c1cb1a49`.
  Native Workspace cut 4, eager BF16, no cache, greedy policy seed 47,
  EOS 2, 24 tokens including the initial one. No parameter update, model
  save, judge request or inline comparison run.
- The [selection export](../../../scripts/v27_station_relay_inputs.py)
  reproduced the two input files. 49 CPU tests on each host, native
  tokenizer checks on all 320 prompts and five passing admission samples
  preceded the single launch. Disk floor 50 GiB, host 100/24 GiB and GPU
  31/0.75 GiB free at admission/during execution, allocator limit 30.5 GiB.

## What can be verified

One launch, exit 0, no retries. The eleven closed files matched on
Furnace, locally and again on Furnace. Before/after body SHA-256:
`9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189`.
The native audit verifies 12,480 first decisions and 1,397 subsequent
steps for 625 distinct recipient tails, 13,877 guarded generation forwards
in total. The 10,560 lens views are additional head projections from the
320 clean forwards. There were 238 tied initial maxima and 16 tied
continuation decisions (counting owners only for continuations). Final
guard at 779.62 s; minima in GiB: 71.58 disk free, 108.11 host available,
17.04 GPU free. No missing row or safety violation.

The native reader checks the exact source tree, input hashes, clean
endpoints, pre/post body hashes, self and complementary hybrid parity,
the tail references, allocator and physical samples. The separate parser
without project imports checked all 320 historical 32,768-way vectors,
13,632 fields across 576 aggregate rows, and 2,880 decoded case answers.

At the report checkout set `V27_TOKENIZER` to the original tokenizer.json.
Verification is offline and does not require model weights. Keep the
terminal and execution pins below; they identify this run only.

```sh
RELAY_SOURCE=644ee6eecf0b9a4bebdeefda751591a0531d50f3
RELAY_TERMINAL=b17de12b894febe2ee098f73f823c99f584a043336b262178e880f22ebcb8db9
python -I -B scripts/analyze_v27_station_relay.py --tokenizer "$V27_TOKENIZER" --source "$RELAY_SOURCE" --terminal "$RELAY_TERMINAL" --verify-only
python -I -B scripts/v27_station_relay_context.py --tokenizer "$V27_TOKENIZER" --verify-only
python -I -B scripts/v27_station_relay_paths.py --tokenizer "$V27_TOKENIZER" --verify-only
```

The compact reader re-derives the selected 80 blocks from the original
released observation tables, checks the 320 baseline replies and their
paired metrics, all projected self/complement identities, lens endpoints
and tail references, and rebuilds the tables and their hashes. It does
**not** reconstruct the other 32,757 logits from eleven numbers, nor
certify the GPU, state hashes or launch by itself.

For full provenance use the original private folders `BOUNDARY` and
`RELAY` as absolute paths. Rebuild the frozen inputs at the report checkout:

```sh
python -I -B scripts/v27_station_relay_inputs.py --tokenizer "$V27_TOKENIZER" --parent "$BOUNDARY" --out "$RELAY/proposal" --verify-only
```

At the clean, materialized execution checkout (source above):

```sh
python -I -B scripts/read_v27_station_relay.py --folder "$RELAY/furnace" --parent "$RELAY/proposal" --tokenizer "$V27_TOKENIZER" --window "$RELAY/admit.json" --report "$RELAY/READBACK.json" --source "$RELAY_SOURCE" --terminal "$RELAY_TERMINAL" --verify-only
```

At the report checkout, re-extract the compact data and check the
independent tallies:

```sh
python -I -B scripts/analyze_v27_station_relay.py --tokenizer "$V27_TOKENIZER" --source "$RELAY_SOURCE" --terminal "$RELAY_TERMINAL" --raw "$RELAY/furnace" --verify-only
python -I -B "$RELAY/audit_relay.py" "$BOUNDARY" "provenance/engineering/v27_station02_relay01_20261221" "$V27_TOKENIZER"
```

Full state and vector **digests**, resource and operator receipts remain
private. The runner did not save hidden tensors or full hybrid vectors.
No command above starts inference or training.

The last two compact commands reproduce the **post-hoc** comparisons:
the historical inline match, paired upper/lower checks and ending support
([CONTEXT](CONTEXT.json), [TAILS](TAILS.tsv)), then the individual
transfer paths and tie sensitivity ([PATHS](PATHS.json),
[READING](READING.md)). They require the same tokenizer and prior report.
The end-to-end CPU fixtures additionally expect `RELAY_PROMPTS` to point
at the private `proposal` directory. 191 selected local regression tests
and Ruff lint and format checks on nine files passed. This is not a
repository-wide CI result. The historical [unrelated card suite
setup issues](../v27_station02_boundary01_20261221/REPLAY.md) were not
addressed here.

# Booth-01 · how to read and verify the records

[Design and denominators](PLAN.md) · [Exploratory exchange notes](SECONDARY.md)
· [Report](README.md)

## Boundaries

One original-only run, no sample split, cache, forced ID, replacement,
training or judge. The old B hold is unchanged and C/D were not used.
The same native graph uses a no-memory bypass for inline, or encodes
memory and query separately through four blocks, packs the states, then
continues through the remaining blocks. This compares two **input paths**
on the same body: formatting, position and access to the other segment
before the join also differ. It is not a cut-only intervention.

| Item | ID |
|---|---|
| Integrated main through #53 | `2c0d497d4ac815fbb6977fa523d2ea96f9fbd27c` |
| Prospective [lock](../../../configs/v27/FT_READINESS_01.json) | `9d99adccdd040c6cf1cf0fe8531caf3a11c5655c7a7b36405b5e5f0cc09c3ab7` |
| Original-only execution | `cb8d515a97f2e45987534dd887539341caf4209b` |
| Tree | `277e3ef7a987b84ddd906954c878ab3c8d905c39` |
| Pre-import manifest SHA-256 (1,318 files) | `d4f54ebbe74e17ac4325bcf72aadccd44fc625fb089599d8c495da041e175b4f` |
| Native inline task bytes | `e6807db6c96a4ae8b43b85e900a6f051f6ae2fe1f740787d89fa7883855c778e` |
| Native Workspace task bytes | `00447c666e2cbede23a86f62f3ff244fd977b9db813b8b42dc654e86fb32051b` |
| Matched tables implementation | `031e3004dd09e7512b643b252f4eb7be0933561f` |
| Secondary note, then implementation | `0f9cca3dfe972edf634ca40983b88fb22028c98b`, `13dd7f294e6ac26fc7d0dab09beafb10fdfe44c4` |

At that execution source, the [exporter](../../../scripts/prepare_v27_booth_original.py)
rebuilt the two task files, two offline answer files and the fixed edge
graph. The operator received the opaque inputs only, not the offline
files. Both source checks and all 10,240 HF template and memory round trips
preceded the original run. Preflight: 110 tests on the Mac and the same
110 CPU tests on Furnace (GPU hidden, oneDNN off on Linux); no 7B training
or CUDA learner qualification. Four tiny original-architecture test
sequences were compared with and without the witness, including every
logit digest at every native suffix position.

## Compact replay · report checkout

Use the project's Python environment and an absolute path to the pinned
tokenizer JSON. This command reads the projection; it never loads a model,
imports prompts into a previous forward pass or issues a new request.

```sh
python -I -B scripts/verify_v27_booth_original.py --tokenizer "$V27_TOKENIZER"
```

The verifier pins [evidence](EVIDENCE.json), rebuilds actual prompts, the
label map and edges, joins by native key, checks literal token decoding,
stops, candidate scores and all recorded first ties, and reproduces the
joint units, eligibility, gains, losses, ordinal and exchange tables.
It can **bound** the addressed probability from the named logits and
maximum outside the candidate set. It cannot independently recover the
full normalizer, the whole 32,768-vector or later logits from this compact
record. A matching compact replay is not a new model measurement.

The [post hoc position check](position.py) runs the same compact
verification first. From the root, compare its output byte-for-byte
to [POSITION.json](POSITION.json):

```sh
python -I -B provenance/engineering/v27_booth01_original_20261226/position.py --tokenizer "$V27_TOKENIZER" | diff -u provenance/engineering/v27_booth01_original_20261226/POSITION.json -
```

The position report uses zero-based name row, fact row and ordinal
(e.g. `100` is lower name, upper fact, first word). In `resolved_origins`
the first ID outside the four words is decoded literally relative to
that visitor. Slashes in origin transitions mean inline / Workspace.
Within each route the three-entry counts are lookup / direct / composed
first origins. `link_by_row_name` refers to visitor order, not fact order.
These are observed subgroups, not additional pre-registered endpoints.

## Private operator replay · execution checkout

Use a separate clean checkout at the execution commit above. `BOOTH` is
the absolute path to the closed Mac bundle containing `furnace/`,
`inputs/`, `admit.json`, `replay/`, `scores/` and `PREIMPORT.json`.
The report and private bundles are intentionally different.

```sh
python -I -B scripts/run_source_sealed.py --seal "$BOOTH/PREIMPORT.json" --entry scripts/run_v27_booth_original.py --check-only
python -I -B scripts/prepare_v27_booth_original.py --tokenizer "$V27_TOKENIZER" --out "$BOOTH/inputs" --verify-only
python -I -B scripts/score_v27_booth_original.py \
  --source cb8d515a97f2e45987534dd887539341caf4209b \
  --terminal 7dcf07de939895623e05f4c10ac64b71ef4eb194da9e2c1e984ec0572e8e2165 \
  --tokenizer "$V27_TOKENIZER" --prompts "$BOOTH/inputs/prompts" \
  --admit "$BOOTH/admit.json" --receipts "$BOOTH/furnace" \
  --out "$BOOTH/replay" --scores "$BOOTH/scores" --verify-only
```

The last command invokes the native receipt reader first. It checks the
physical window, pre/post body identity, runtime, digests, allocator and
resource guard ordering, actual suffix IDs, whole prefix signatures and
full first vectors. The actual unmasked argmax at every step was compared
with native generation in-process. Later positions retain prefix and
vector hashes, token, tie count, peak and EOS, not full vectors. The
exact projection includes floating-point reductions. For byte comparisons
use the original scoring environment; tiny host-dependent last-bit
differences in reductions must not be silently rewritten.

An independent local check parsed the literal prompts without project
imports, rebuilt the answer and counterpart sets, traversed the 26,332
steps and compared 335,544,320 first-vector elements against the recorded
digests, with 73,728 named scores checked individually. Its initial
alternative probability check stopped on a difference greater than
1e-12. We kept the source and measured the discrepancy on the full set:
max-shifted exponentiation and summation differed from the locked
sequential float64 log-add-exp reduction by more than 1e-12 on 2,833
of 10,240 probabilities (maximum absolute difference 4.433e-12).
Reproducing the **locked** reduction matched all 10,240 stored masses
exactly. No score, threshold, tie, model output or label was changed.
See `operator.independent` in [EVIDENCE.json](EVIDENCE.json).

The single dispatch exited 0. Its 11 closed files matched by SHA-256 on
Furnace before transfer, on the Mac and on Furnace after transfer. The
run reported 1,432.80 seconds. Minimum sampled free GPU / available host /
free disk in GiB: 17.055 / 99.681 / 51.522. The 100 GiB host requirement
was for entry; the on-run floor was 24 GiB. Weights were rehashed before
and after; neither they nor the 833,234,315-byte pulse log are in Git.

## Data dictionary

- [Suffixes](REPLIES.jsonl): acquisition order (inline then Workspace,
  ascending opaque key per route). EOS is in `token_ids` when observed,
  not in the decoded literal. `length` means the limit, not a normal
  stop. [Readback](READBACK.json) pins this file.
- [Decisions](DECISIONS.jsonl): one per suffix. `factors` in order:
  vocabulary group, assignment, letter-to-pair map, name order, fact
  order, edited slot, bystander order, edit side, title case. `question_id`
  is family, subject index, zero-based ordinal (null for lookup).
  Pair routes by these two tuples, **not** by native key or row number.
  See the [literal generator](../../../scripts/v27_booth_panel.py).
- `first` accepts either target case at the first free ID. `bare` needs
  either spelling alone at EOS. `exact` requires the printed case and
  `canonical` the precise printed ID followed by 2. `margin` pools both
  spellings with log-sum-exp and subtracts the counterpart (other ordinal
  on the same row, or the opposite booth letter for lookup). `pair_mass`
  uses the unrestricted vocabulary. `best_vs_outside` compares the best
  target spelling with the best ID outside **all** named candidates.
  `winner_set` is sorted. `step2_eos_deficit` is maximum logit minus
  EOS after the first observed ID, null when there was no second step.
- [Edit cells](EDIT_CELLS.jsonl) and [original controls](STRATUM.jsonl):
  256 units per route, question family and metric. `target` needs both
  edited answers, `protected` all six unchanged answers. `opposite` is
  the joint state under the other assignment. The control stratum is
  fixed once on 24 original replies and cannot be revised using FT.
- [Score totals](SCORES.json), [matched contrasts](CONTRASTS.json) and
  [ordinal pairs](ORDINALS.jsonl): routes are inline → Workspace; other
  contrasts are named explicitly. Gains are wrong → right, losses the
  reverse. For `link_and_direct`, the first bit refers to the visitor
  lookup and the second to its actual direct counterpart. For
  `controls_inline_workspace`, each bit requires both controls on its
  named route. Position cells are zero-based. `all_four` requires all
  visitor-order × fact-order layouts, keeping every other factor fixed.
- [Exchange diagnostics](EXCHANGE.json): assignment pairs run from
  matching name/fact row to opposite rows. `constant_ordinal_aligned`
  means both first IDs name the aligned endpoint's correct word, allowing
  case; the crossed endpoint is wrong. `matched_components` requires the
  two lookups and corresponding two direct words on **each** route. A
  subset with no first-step ties is a sensitivity check only.

No file in this projection is a model weight or a held-out answer bank.

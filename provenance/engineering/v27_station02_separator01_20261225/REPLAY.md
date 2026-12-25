# Replaying the Station-02 separator probe

[Protocol](PLAN.md) · [Preflight and prior controls](PREFLIGHT.md) · [Secondary questions](SECONDARY.md)

This is an exposed development probe, not a held-out benchmark. The source of
the one model acquisition and the report checkout are deliberately different.
The first has no access to the prior suffix outcomes. The second can compare
conditional outcomes with the historical panel without loading a model.

## Inputs and closure

| Record | Identifier |
|---|---|
| TAIL01 report | `cab1b061b3d24571c93bc732654bd28a53732dee` |
| TAIL01 terminal | `99413e23737cd2805c88e7c04fed3fc51825d257d95b3474b5e6fbda2b5a9769` |
| SEP01 execution | `06c07a5a7a8da97811aff05c430e7e4d52595e08` |
| Execution tree | `15e2a3001608bced84bfd1d134abedd052bebde9` |
| Source envelope, 963 files | `cecd981121720194544999f2a977ca9498f75597ff899faec944cbd264b9a2ba` |
| Frozen cell commit | `19d639a9a590d4d0fa4b33f33c66aa7b0d0b4956` |
| [Cell manifest](CELLS.jsonl) | `d74d95acb18d9dba2f1bd90ecce6cbbadff39221a11f2cd5c60b203a0502ca9a` |
| Secondary note during acquisition, before reading outcomes | `b674d4d66e0fc663364b319d443b4e49e8673db5` |
| [Terminal](FINISHED.json) | `96ac8141499aaaa244e49d00f50a483a30a6d9c44c86a17a0ef7827f0962382b` |

The operator used an isolated checkout. Thirty-two transformer blocks, original
Mistral-7B-Instruct-v0.3, native cut 4, BF16 eager, greedy, no cache. Exact
original model-state digest before and after: `9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189`. The five-point
admission window spans 60.242 s, followed by the immediate admission check.
The sealed role checks body identity and resource floors throughout; the
dispatch receipt and project files were closed before transfer. All 11 closed
file hashes agreed before and after transport and on the Mac. Model weights,
private operational records and the full first-free vectors are not included
in this report tree.

## Report checkout, without weights

Use the repository Python environment and the pinned tokenizer JSON. The parent
prompt directory contains the **original** RELAY01 `rows.jsonl`. Use an empty
output path only for separately authorized reconstruction (requires both
`--folder` and `--historical-scores` pointing at the archived SCORES.json); these
commands verify existing files and do not run the model.

```sh
SEP_TERMINAL=96ac8141499aaaa244e49d00f50a483a30a6d9c44c86a17a0ef7827f0962382b
python -I -B scripts/v27_station_separator_panel.py --tokenizer "$V27_TOKENIZER" --parent "$RELAY_PROMPTS" --verify-only
python -I -B scripts/analyze_v27_station_separator.py --tokenizer "$V27_TOKENIZER" --terminal "$SEP_TERMINAL" --verify-only
python -I -B scripts/v27_station_separator_followthrough.py --verify-only
```

The first command requires the private parent inputs. The second needs only
the tokenizer and the tracked files. It checks that token IDs decode to the
literal replies, the prior suffixes match, the ranks are consistent with the
recorded top, and the tables and evidence reproduce. It **cannot** remeasure
all 32,768 logits from the report projection. For that add
`--folder "$SEP_DIR/furnace"` to the second command. The third needs
the sealed report projection and the previous report files, not a tokenizer.

Review hardening pins the terminal, readback, compact responses, evidence
manifest and comma heads outside the report files. Primary and secondary
readers consume the same bytes they check. Known logits, maximum ties and
the other word's best spelling constrain competition ranks. These are
necessary checks, not recovery of the unobserved logits. Both projections
were also regenerated from the sealed raw log in verify-only mode. No
historical observation, answer or score changed.

### Cross-host rounding

The original reader used system exp/log1p. On Linux we observed 20
floating-point differences in SCORES.json. The portable reader uses a
64-digit local decimal context with binary64 stage boundaries, and compares
two exact SHA-256 values, not an epsilon:

- Original [SCORES.json](SCORES.json), still in [EVIDENCE.json](EVIDENCE.json):
  `8ace1c56a8ddbaf58de6c21855fc0c73000deff6a2f9f8d44408b8e602314ea5`.
- Independent recomputation from the projection or raw log:
  `09da25c968ed590be18af3d0cb75b9ffae5e7bc6e1edb42391a89c6c45ed5ff6`.

| Field | Original | Portable |
| --- | ---: | ---: |
| addresses/newline/Q2/mass/mean | 4.6197702493129247e-7 | 4.619770249312925e-7 |
| swaps/newline/Q2/mass/mean | 4.6197702493129247e-7 | 4.619770249312925e-7 |
| cells/comma_Q2/all/mass/mean | 0.6090355760946251 | 0.609035576094625 |
| cells/comma_Q2/all/mass/median | 0.7665636620881482 | 0.7665636620881481 |
| cells/paren_Q2/all/mass/median | 0.0001006655376941849 | 0.00010066553769418488 |

Each pair must be adjacent floats. All other fields, every published table
and all native evidence must match exactly. The historical JSON is retained,
not re-created by adjusting the computed values. These are two numerical
representations of the same observations, never additional outcomes.

For the raw replay in a clean checkout at the execution commit (no weights),
set the private operator directory `SEP_DIR`, the tokenizer and parent
variables above, and run:

```sh
python -I -B scripts/read_v27_station_separator.py --folder "$SEP_DIR/furnace" --parent "$RELAY_PROMPTS" --tokenizer "$V27_TOKENIZER" --window "$SEP_DIR/admit.json" --report "$SEP_DIR/READBACK.json" --source "06c07a5a7a8da97811aff05c430e7e4d52595e08" --terminal "$SEP_TERMINAL" --verify-only
```

## Reading the files

All indices are zero-based unless specified. TSVs use literal tabs, **no CSV
quoting**. Decode the `reply` and `fixed` fields with a JSON parser. Newlines
and trailing spaces in literal replies matter. Layout numbers are inherited,
16–79 inclusive. A/B changes one blank line. Upper/lower are positions of a
fact, not spelling. ND is the pair of train-number and platform-letter
positions in the two train lines; see the [original definitions](../v27_station02_relay01_20261221/FIELDS.md).

- [Responses](RESPONSES.jsonl): two supplied IDs, then the full sequence of
  greedy decisions. Each stores the native score digest, top ID, number
  tied, log normalizer and named logits. EOS ID 2 is included when chosen,
  not printed. Capped outputs remain censored even if they end in a period.
- [Paths](PATHS.tsv): `rank` is 1 + number of vocabulary scores strictly above
  the better spelling. `mass` sums the four space-prefixed candidate probabilities
  (IDs 8774, 23552, 8021, 12543). `h` is log P(stone) minus log P(fish),
  `d` is the log ratio oriented toward the addressed line's second word.
  These use natural logs and sum spellings before taking logs. `mentions` is
  a whole-word match anywhere in the observed suffix, including its start.
  `n_free` excludes both forced IDs and EOS.
- [Swaps](SWAPS.tsv) and [address comparisons](ADDRESSES.tsv) regroup the
  same cells. `separates` requires both H signs. `separation` is H on the
  stone side minus H on the fish side. `follows` requires that **both**
  first free IDs choose their own line's second word. `chosen` counts the
  two cases where TAIL01 had already selected this boundary. [Scores](SCORES.json)
  includes both transition directions, spelling, gap, row, platform, tie
  exclusions, background concentration and the matched separator contrasts.
  [Evidence](EVIDENCE.json) pins the primary products.
- [Ordinal pairs](ORDINAL.tsv) compare the two questions with the very
  same memory, address and two supplied IDs. `first_divergence` is one-based
  among free decisions (zero if none observed). Letter pairs read Q1 then Q2.
  [Squares](SQUARES.tsv) order the four cells by upper fish, upper stone,
  lower fish, lower stone (the second word of the **addressed** line).
  F/S correspond to fish/stone, E to EOS and a dash to neither word.
  FSFS follows all four lines, FSSF always takes the upper line, SFFS the
  lower. `literal` checks the first whole word directly after the prefix
  allowing initial whitespace only. [Secondary counts](SECONDARY.json)
  are descriptive, not independent tests.

### Post hoc comma competition

The [projected competition](COMMA_HEAD.jsonl) keeps the best rival outside
the four candidate IDs, its tie count, the unprefixed target score, the best
score outside all six single-ID words and the score of the space-prefixed
`as` (1158). The [clean join](COMMA.tsv) uses the historical
[RELAY01 clean rows](../v27_station02_relay01_20261221/CASES.tsv), blocks 8–39
in both gaps. Compare the larger of the target's two space-prefixed logits
to the largest logit outside the four candidates. This is not the same as
comparing pooled probabilities. For a sensitivity check admit unprefixed
lowercase `fish` and `stone` (17251, 10734); unprefixed title case is not a
single token. Neither is a new decoding rule. The raw vectors are needed to
extract the rivals; the committed projection suffices for the derived
[statistics](COMPETITION.json). The latter also pins the clean cases and
the raw first-step source via their digests.

```sh
python -I -B scripts/v27_station_separator_competition.py --verify-only
python -I -B scripts/v27_station_separator_competition.py --verify-only --folder "$SEP_DIR/furnace"
```

No training, no provider calls, no inline run, no retries. All comparisons
are conditional and descriptive. Old FAIL · winner: none ·
non_regression: NOT_ESTABLISHED.

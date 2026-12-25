# TAIL01 · evidence and offline replay

[Results](README.md) · [Frozen plan](PLAN.md) · [Terminal](FINISHED.json) ·
[Native audit](READBACK.json) · [Provenance and hashes](EVIDENCE.json) ·
[Post-hoc comparisons](NEXT.md)

## Lineage and limits of replay

**Portability note.** The original secondary follow-through reader produced
four one-ULP mean differences on x86 Linux (Python 3.12 and 3.14). The
two-spelling log-sum-exp correction now computes exp and log1p in a local
64-digit decimal context, rounding each result to binary64. This reproduces
the original Mac summary and downstream swaps without changing the archive
or allowing numerical tolerance. Replay still checks the complete digest.

- Selection/plan checkout `1ff2b041a9b8841612f25b35c3f46daeaef3191f` and
  isolated execution commit `109056bb933f9ff60bfd6c6787bf385dd2c0716e`,
  tree `a9a61146e3a74ca90971945303fe481bac92a13d`. 959 files verified
  before import. Pre-import seal SHA-256
  `5e3d060ff0597ddaed99447bc00e7612b4fe82de88c8bf55cf3f334db32599e9`.
- [RELAY01](../v27_station02_relay01_20261221/REPLAY.md) supplies 320 prompts
  with the same input and group hashes as the [plan](PLAN.md).
  Mistral-7B-Instruct-v0.3 at `c170c708c41dac9275d15a8fff4eca08d52bab71`.
  No inline, update, new saved weights or judge. Original BF16 eager
  Workspace, cut 4, no cache, temperature zero, seed 47, top_p 1,
  EOS 2. Supplied ID counts toward the 24-token cap.
- Before acquisition: 52 CPU checks on each host, original tokenizer
  check on all prompts and five passing resource samples spanning a
  minute. One launch; exit 0, no retry. All eleven closed files matched
  before and after transfer and locally. Before/after body SHA-256
  `9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189`.
- 1,280 conditional generations, 3,792 guarded free decisions, no
  missing rows. 1,236 through EOS, 44 through length. Ten first free
  choices had tied maxima. They remain in the primary results. Last
  guard at 229.50 s. Minima: disk 71.46 GiB, host available 108.34 GiB,
  GPU free 17.05 GiB. The [reader](../../../scripts/read_v27_station_tail.py)
  checks manifest, lineage, body, policy, allocator and resource records.
- 625 prior recipient/ID tails with 1,397 subsequent decisions matched
  exactly, including hashes of every step, token IDs, stops and text.
  320 are prior clean starts, 305 were reached only via a pulse; 655
  starts were new. All TAIL01 suffixes were computed cleanly. A second
  parser independent of the project checked the 1,280 complete 32,768-way
  vectors at the first free step, all prompt and output matches, 640
  comparisons and 36 strata. A separate cross-check verified 10,240
  printed-word logits directly against these vectors, the 168 paths,
  640 motion rows, 64 address and 64 fact pairs and 336 common steps.

## How to read the tables

All indices start at zero unless stated otherwise. A and B move a
single blank line; they do not change the target. ND gives the positions
of the platform's original train number and its platform letter on
the two train lines (0 first, 1 second). Upper/lower refers to the fact
line, never spelling. See the [old definitions](../v27_station02_relay01_20261221/FIELDS.md).

- [SUPPORT](SUPPORT.jsonl): each layout has two key hashes, four
  forced IDs and eight historical owner references, null when absent.
  Layout = 2 × block + gap (A=0, B=1). Within each layout order by
  printed word one/two, lowercase/title, then requested first/second.
- [RESPONSES](RESPONSES.jsonl) contains token IDs including the forced
  start and EOS if present. Tail entry zero predicts the **first free**
  ID. It contains the full vocabulary log normalizer `z`, named logits,
  max, top ID, number tied for max and vector hash. The extra named
  scores describe the first free decision only. Compute probabilities
  with exp(logit − z). This projection does not contain the full vectors.
- [PAIRS](PAIRS.tsv) and all other TSV files: split on literal tabs
  without CSV quoting, JSON-decode the reply fields. `slot` (1 or 2)
  denotes the **supplied** word, not the question. Suffixes 1/2 identify
  Q1/Q2. `n` excludes the supplied token and EOS. `eos` means no suffix,
  `period` a single period then EOS, `extra` a longer suffix then EOS,
  `cap` no EOS at the limit. `old_match` is specific to token and
  spelling, `covered` requires some matched spelling per word.
  [SCORES](SCORES.json) includes the old-form control and complete
  summaries. `rest` excludes EOS, period, newline and both opens.
- Post-hoc: [FOLLOWUP](FOLLOWUP.json) binds [address match keys](CONTEXT.jsonl),
  [later mentions](CONTINUATIONS.tsv), [candidate contrasts](MOTION.tsv)
  and [fixed-memory address pairs](ADDRESSES.tsv). `brighter_fish` and
  `brighter_stone` denote strengthening the respective log preference
  on Q2 vs Q1 at the appropriate location. [SWAPS](SWAPS.json) binds
  [masked keys](SWAP_KEYS.jsonl), [fixed-address swaps](SWAPS.tsv) and
  [common steps](COMMON.tsv). First difference zero means none observed,
  not a stop. Free decisions here are **one-based**. See [the definitions
  and caveats](NEXT.md). [RANKS](RANKS.json) is the separate native
  vector audit; rank = 1 + number of strictly higher logits than the
  better of the two space-prefixed forms. It needs the private vectors.

## Offline commands

Use the original tokenizer (digest in FINISHED). From the report checkout:

```sh
TAIL_TERMINAL=99413e23737cd2805c88e7c04fed3fc51825d257d95b3474b5e6fbda2b5a9769
TAIL_SOURCE=109056bb933f9ff60bfd6c6787bf385dd2c0716e
python -I -B scripts/analyze_v27_station_tail.py --tokenizer "$V27_TOKENIZER" --terminal "$TAIL_TERMINAL" --verify-only
python -I -B scripts/v27_station_tail_followthrough.py --verify-only
python -I -B scripts/v27_station_tail_swaps.py --verify-only
```

The last two checks need only the standard library and committed files.
Compact verification reproduces the saved tables and joins; it cannot
authenticate hardware, recompute omitted vocabulary values, or establish
the private prompt mappings independently. For full checks use absolute
paths `RELAY` and `TAIL` to the respective private folders. At the
clean materialized **execution source** run:

```sh
python -I -B scripts/read_v27_station_tail.py --folder "$TAIL/furnace" --parent "$RELAY/proposal" --tokenizer "$V27_TOKENIZER" --window "$TAIL/admit.json" --report "$TAIL/READBACK.json" --source "$TAIL_SOURCE" --terminal "$TAIL_TERMINAL" --verify-only
```

At the **report checkout**:

```sh
REPORT=provenance/engineering/v27_station02_tail01_20261221
python -I -B scripts/v27_station_tail_panel.py --tokenizer "$V27_TOKENIZER" --parent "$RELAY/proposal" --verify-only
python -I -B scripts/analyze_v27_station_tail.py --tokenizer "$V27_TOKENIZER" --terminal "$TAIL_TERMINAL" --folder "$TAIL/furnace" --previous "$RELAY" --verify-only
python -I -B scripts/v27_station_tail_followthrough.py --parent "$RELAY/proposal" --verify-only
python -I -B scripts/v27_station_tail_swaps.py --parent "$RELAY/proposal" --verify-only
python -I -B "$TAIL/audit_tail.py" "$RELAY" provenance/engineering/v27_station02_relay01_20261221 "$REPORT" "$V27_TOKENIZER"
python -I -B "$TAIL/audit_post.py" "$REPORT" "$RELAY/proposal" "$V27_TOKENIZER"
```

These commands do not start inference. Native traces, full vectors
and operator files remain private. 210 selected local CPU tests passed
with `RELAY_PROMPTS` set to the original proposal, plus Ruff lint and
format checks on nine TAIL01 files. This is not repository-wide CI.

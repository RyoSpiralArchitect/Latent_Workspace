# V26 depth sweep 01 — natural passages as native latent memory (frozen host)

2026-12-01. **COMPLETE: branch B is cut 8.** Design:
[DEPTH_BRANCHES.md](../../../docs/v26/DEPTH_BRANCHES.md); plan:
[DEPTH_SWEEP_01.json](../../../configs/v26/DEPTH_SWEEP_01.json). Status
`V26_DEPTH_SWEEP_COMPLETE_NOT_TRAINING_OR_RELEASE`; the ceiling **FAIL /
winner:none / non_regression NOT_ESTABLISHED** is unchanged. This is a
frozen-host measurement, not a training result or a release.

- **What it recorded:** every cell of 3,270 BoolQ and 1,000 SQuAD questions:
  closed book, the passage inline, the latent prompt without memory, and at
  cuts 0, 2, 4, 6, 8, 12 and 16 the item's own and a partner's passage as
  latent memory. That is 55,590 BoolQ cells and 17,000 SQuAD generations
  (329,787 generated tokens).
- **What it decided:** the sealed summary applied the frozen rule
  (`natural_memory.choose_branch`): cuts 6 and 8 are eligible, and the deepest
  eligible cut, **8**, is branch B. Branch A stays cut 4.
- **No update, checkpoint, judge call or weight deletion.** The original
  host's weights hashed equal before and after every role.

## Results (all 3,270 / 1,000 items, frozen original Mistral)

BoolQ accuracy and SQuAD v1.1 F1 (official normalization); "contains" is the
share of answers containing a gold answer as whole words.

| Condition | BoolQ | SQuAD F1 | SQuAD contains |
|---|---:|---:|---:|
| closed book | 0.6685 | 0.161 | 0.205 |
| inline | 0.8502 | 0.506 | 0.920 |
| latent prompt, no memory | 0.6657 | 0.126 | 0.200 |
| right passage @0 | 0.8431 | 0.540 | 0.911 |
| @2 | 0.8404 | 0.414 | 0.905 |
| **@4 (branch A)** | **0.8303** | **0.408** | **0.900** |
| @6 | 0.8352 | 0.402 | 0.889 |
| **@8 (branch B)** | **0.7872** | **0.359** | **0.797** |
| @12 | 0.7055 | 0.242 | 0.496 |
| @16 | 0.6627 | 0.143 | 0.242 |
| wrong passage @4 | 0.5920 | 0.059 | 0.069 |
| wrong passage @8 | 0.6468 | 0.102 | 0.149 |

Readability, the smaller of (right − zero) / (inline − zero) over the zero
points closed book and latent prompt without memory:

| Cut | 0 | 2 | 4 | 6 | **8** | 12 | 16 |
|---|---:|---:|---:|---:|---:|---:|---:|
| BoolQ | 0.961 | 0.946 | 0.891 | 0.918 | **0.653** | 0.204 | −0.032 |
| SQuAD F1 | 1.090 | 0.733 | 0.715 | 0.699 | **0.574** | 0.233 | −0.051 |

- **The rule:** the deepest of 6, 8, 12 and 16 with BoolQ readability ≥ 0.5 and
  SQuAD readability ≥ 0.25. Cut 8 qualifies (0.653 and 0.574); cut 12 misses
  both (0.204 and 0.233). The cut-2 fallback was not needed; its paired detail
  test would have failed anyway (SQuAD F1 at cut 2 minus cut 4: mean 0.006,
  95% interval −0.002 to 0.015).
- **Depth has a cliff between 8 and 12.** Readability holds near cut 4's level
  through cut 6, drops at 8, collapses at 12 and is gone at 16.
- **The wrong passage misleads less at depth.** BoolQ accuracy with a
  partner's passage rises from 0.592 at cut 4 to 0.647 at cut 8, toward closed
  book (0.669): the deeper cut reads less of either passage.
- **Cut 0 beats inline on SQuAD F1** (0.540 against 0.506) but not on
  containment (0.911 against 0.920): the latent prompt's answers are more
  concise, which F1 rewards.
- **Cut 4 against the β bench:** 0.8303 here against the bench's 0.8315. The
  bench used SDPA attention and this run the training plan's eager attention,
  so agreement was expected, not bitwise.
- **Passages of at most 128 tokens** (1,685 BoolQ, 178 SQuAD) give the same
  picture: readability at cut 8 is 0.604 (BoolQ) and 0.569 (SQuAD), at cut 4
  0.876 and 0.721.

## Phase B power pre-check

[POWER.json](POWER.json), computed from these records alone by
`scripts/analyze_v26_phase_b_power.py` under the frozen
[criterion](../../../configs/v26/PHASE_B_CRITERION_01.json): the frozen-host
analogues of Phase B's statistics at b = 8 have 95% half-widths (in units of
G) of 0.064 (BoolQ endpoint), 0.095 (BoolQ content), 0.037 (SQuAD endpoint)
and 0.043 (SQuAD content), all below the 0.10 margin: **not underpowered**.
The frozen gaps branch B starts from are −0.24 G (BoolQ endpoint), −0.54 G
(BoolQ content), −0.14 G (SQuAD endpoint) and −0.27 G (SQuAD content).

## Execution

- Dispatched 2026-12-01 11:14 UTC at `fc3a977e` after Ryō retired V22's
  duplicate step-32 body; finished 14:45 UTC (12,567 s).
- Qualification: 203 cases on CPU and on CUDA, no failure, error or skip.
- Roles: `boolq` 1,541 s, `squad_right` 5,937 s, `squad_wrong` 5,082 s; peak
  CUDA reserved 14.8 GiB; no other GPU client.
- [furnace/](furnace/) holds every file of the run directory.
  [PULLED_FILES.json](furnace/PULLED_FILES.json) lists each file's bytes and
  SHA-256 on Furnace; `.jsonl` files over 1 MB are published gzip-compressed
  (mtime 0), and decompress to the hashed bytes. All 45 pulled files matched
  Furnace's hashes.

## Inputs (prepared 2026-12-01 on Furnace, tokenizer only)

- **Bundle:** `latent-v26-depth-inputs01-20261201/INPUTS.json.gz`, 1,545,046 B,
  SHA-256 `1d3ed93b…659ee30f`. Its manifest is committed as
  [MANIFEST.json](../../../configs/v26/depth_sweep_20261201/MANIFEST.json),
  prepared at `cedde5b5` with Furnace's Python 3.12.14 and transformers
  5.15.0.
- **BoolQ:** 3,270 items, 2,938 distinct passages, 2,033 labelled yes. Every
  item's closed, inline and latent prompts and its memory equal the β bench's.
- **SQuAD:** 1,000 items from 48 articles.
- **Lengths:** the longest memory is 1,313 tokens and the longest query 1,350,
  within the frozen bounds, so nothing is truncated.

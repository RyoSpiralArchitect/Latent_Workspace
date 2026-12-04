# Card order: 85 new replies; the neighbor errors repeat in the same slot

The original Mistral answered **85/85 previously unentered queries**. Of the 21 new
questions asking for slot two on the **first printed card**, it returned that card's
slot-one color as a bare answer **5 times**; it did so **0 times in the other 64**.
Across the two acquisitions this is **12/32 versus 0/95**. In all 12 matched cases,
moving the queried card to the second line, without changing its contents, the question
or the gold answer, produced the **strictly correct** reply. This describes the base
model reading visible text. No workspace or learner was active.

[All 128 slots and exact replies](LITERALS.md) · [Combined counts](COMBINED.json) ·
[All 64 line-order pairs, oriented to the queried card](ADDRESS_WITNESSES.json) ·
[Prospective plan](PLAN.md) · [Unchanged original failure](../v27_card_slot_order01_20261204/RESULTS.md).

## One matched example from the new data only

Ask **“What is the second code on Mivra's permit?”** Keep the current pass
fixed at `blue, black`. Each entry below is the actual generated suffix, not a logit
or a judge label.

| Permit contents | Gold | Permit printed first | Same permit printed second |
| --- | --- | --- | --- |
| `red, black` | `black` | `red` | `black` |
| `black, red` | `red` | `black` | `red` |

These four replies are [`g4.l{0,1}p{0,1}c1.p2`](furnace/ROWS.jsonl).
Flipping the two permit values flipped the output in either layout: it tracked the
*wrong slot* in one and the *right slot* in the other. Neither a fixed color preference
nor “always say the shared color” explains this example. Across all 12 neighbor
replies, 5 named a color shared with the other card; 7 named one unique to the queried card.

## Denominators: strict correctness, neighbor choice and text form

“Neighbor” below is a **bare** palette word, lowercase or initial-capital, that names the
other slot on the queried card. Strict credit still requires the exact lowercase gold
and EOS. A sentence never counts as a bare color. No missing reply is scored as wrong.

| Acquisition | Recorded / eligible | Strict exact | Neighbor on slot 2 of first-printed card | Neighbor at all other addresses |
| --- | ---: | ---: | ---: | ---: |
| Original, stopped | 42/128 original | 34/42 | 7/11 | 0/31 |
| Continuation, unchanged suffix | 85/85 selected | 67/85 | 5/21 | 0/64 |
| Combined, **incomplete** | **127/128 design** | **101/127** | **12/32** | **0/95** |

The 127 replies comprise **101 exact**, **11 wrong lowercase palette words**, **9
initial-capital words** (8 target, 1 neighbor), and **6 sentences**. The 85 new replies
contributed 67, 4, 9 and 5 respectively. No length caps, invalid decodes, bare
other-card-only colors or bare absent colors. By color role, the full design has
109 bare targets, 12 bare neighbors, 6 non-bare replies and 1 missing.
Five sentences mention just the gold palette color; one says
`The second code on Anrel's permit is "black".` when the gold is `green`.
This last case is an additional *qualitative* slot-one substitution, not a thirteenth
bare neighbor or a reason to change the scoring rule.

The concentration is not uniform across card names. Conditional on **slot two on the
first printed card**, bare-neighbor counts were **11/16 for permit and 1/16 for current
pass** (new data alone: **5/9 and 0/12**). The four groups contributed 5, 2, 1 and 4
neighbors respectively, among 8 such addresses each. Strict exact by group was
26/32 Veslin, 27/31 observed Torvek (one missing), 22/32 Anrel and 26/32 Mivra.
The owner, words and color assignments are fixed together within groups: this design
does not isolate a causal effect of the word “permit” or estimate an error rate for
unseen worlds.

## Matched changes, with acquisition boundaries visible

| Single edit | Complete pairs / design | Original only | Continuation only | Cross-acquisition | Strict exact at both ends | Bare neighbor at both ends |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Queried card's slots (gold changes) | 63/64 | 20 | 41 | 2 | 42/63 | 4/63 |
| Other card's slots (gold stays) | 63/64 | 18 | 40 | 5 | 48/63 | 5/63 |
| Card-line order (gold stays) | 63/64 | 16 | 37 | 10 | 40/63 | 0/63 |

One pair per contrast touches the same missing endpoint. The three rows reuse replies;
they are not 189 independent observations. In the other-card control, 57/58 pairs
with two bare colors returned the same color; this includes stable wrong answers.
For line order, all 12 neighbor-to-exact cases oriented **queried card first → later**
comprise 5 original-only, 5 continuation-only and 2 cross-acquisition pairs.
In the frozen absolute direction **permit first → current pass first**, the bare-role
transitions were instead 11 neighbor→target and 1 target→neighbor. Both descriptions
refer to the same rows; the direction is relative to a different card.

## What was and was not recovered

- **Original:** source `0f00f2b14403612c432df2a3a81de4025084c2ea`; 42 closed replies
  (98 output token IDs) followed by a disk-floor stop. The interrupted cell has no saved
  reply or intermediate token; the run has no post-body digest. Its [failure
  receipt](../v27_card_slot_order01_20261204/furnace/FAILED.json), original 42 replies,
  report and input bank remain unchanged. Slot 43, `g2.l0p1c0.c1`, stays missing;
  it was **never retried**.
- **Continuation:** source `89d9b30ba8242296fb0bf3766f9e1ec6c2925e1d`, [672-file
  pre-import seal](preflight/PREIMPORT.json). Original lines 44–128 are [copied
  byte-for-byte](SELECTED_INPUTS.jsonl), with [per-line provenance](SELECTION.json).
  Seed 47, greedy, cap 24, EOS 2; all 85 HF chat-template input sequences matched. The
  [eight-file remote manifest](preflight/RAW_SHA256SUMS) and [terminal](furnace/FINISHED.json)
  replayed. Both [tensor digests](furnace/BODY.json) matched the pinned original.
  85 closed replies, 232 output tokens/allocator guards, 320 resource guards,
  zero updates. Minimum monitored free disk **54.11 GiB** (hard floor 50 GiB);
  last guard at **46.51 s**. Independent whole-source and literal replay verified on Mac.
- **Preflight:** [Mac CPU tests](preflight/MAC_CPU.log) passed 57/57. The [first
  GPU-hidden Furnace run](preflight/CPU.log) passed 32 tests and had 25 setup errors:
  an older test suite needed two fixtures deliberately absent from the scientific
  checkout. In a separate CPU-only checkout of the **same commit**, the [two pinned
  inputs](preflight/CPU_FIXTURES.log) gave [57/57 passes](preflight/CPU_WITH_FIXTURES.log).
  [Tokenizer-only check](preflight/TOKENIZER_ONLY.log), [60-second disk/GPU window](preflight/PHYSICAL_WINDOW.json)
  and [immediate pre-launch check](preflight/JUST_BEFORE.json) preceded the only dispatch.
  [Storage custody](../../inventory/v27_glyphprobe_transfer_20261204/README.md) retained
  exact reconstruction of the **one** earlier transfer tar; no model shards were removed.

For an offline replay, use [the two-acquisition verifier](../../../scripts/read_v27_card_slot_continuation.py)
with the pinned tokenizer, this folder's `furnace` and `preflight` directories, the
continuation source above and terminal SHA-256
`dd5d38148d0799a683cedd6c28afbfad23471cae2200e98c5938497bea4c883f`.
Without `--write` it checks the published counts and literal panel byte-for-byte.
The separate [address follow-up](address_followup.py) takes only `--tokenizer` and
verifies its published output. Neither verifier loads a model.

## Next decision, not a new run

Before full FT, cross **card name** with **card contents** on fresh records while
retaining the same first/second-line and first/second-slot contrasts. A small 2×2
counterbalance can distinguish an error that follows the name from one that follows
the contents or position. Keep two separate observations: (1) target versus neighbor at
the first answer decision; (2) the literal final suffix, including case, EOS and
explanatory prose. Keep strict exact as the original endpoint. Only after measuring
that visible-input baseline would the same matched questions, with facts delivered
through the workspace, identify an *additional* workspace readout cost. This run
did not localize an internal circuit, demonstrate a trained improvement, or test
base capability retention. **Old gate: FAIL; winner: none; non_regression:
NOT_ESTABLISHED.** No training, judge, protected D or release action.

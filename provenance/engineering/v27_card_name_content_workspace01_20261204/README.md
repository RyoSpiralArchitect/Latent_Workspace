# Workspace changes which card loses its second code

All **256/256** previously frozen questions were answered once on the original
Mistral-7B-Instruct-v0.3 body through native Workspace (cut 4) and joined to
their already-recorded inline answers. For **slot two of a first-line permit**,
the neighboring color fell from **20/32 inline to 5/32 Workspace**. All 15
departures from that error were the correct color as a single word; none was
displaced into prose or a different error. All 15 new answers were capitalized,
not strict lowercase matches. At the same address on a **current pass**, the
neighbor instead **rose from 4/32 to 17/32**. This is a change in the pattern
of binding errors, not a general improvement in copying or instruction following.

[All 256 literal answer pairs](LITERALS.md) · [Machine-readable per-ID results](PAIRED_ROWS.jsonl)
· [All strata, transitions and logits](PAIRED_REPORT.json) · [Raw recount of selected figures](CROSSCHECK.json)
· [Frozen plan](PLAN.md) · [Original inline results](../v27_card_name_content01_20261204/README.md).

## The first decision and the literal reply

The predeclared stratum has 32 IDs: 16 from each content bank and eight
per owner. A **bare target/neighbor** is that color alone, lowercase or
initial-capital, followed by EOS. **Strict** requires the original lowercase
gold token followed by EOS. The decoder was free to output any vocabulary item;
the two-color comparison below is a measurement on the actual first forward,
not a forced choice.

| First-line permit, requested slot two | Inline | Workspace |
| --- | ---: | ---: |
| Mean first-step logit, lowercase gold minus lowercase neighbor | −2.5830 | +5.5449 |
| Lowercase gold strictly above neighbor | 11/32 | 27/32 |
| Actual full-vocabulary first token: target / neighbor / non-palette | 11 / 20 / 1 | 27 / 5 / 0 |
| Reply: bare target / bare neighbor / neither | 11 / 20 / 1 | 27 / 5 / 0 |
| Reply: exact lowercase gold + EOS | 11/32 | 0/32 |

The lowercase margin moved toward the target on **32/32** matched IDs
(mean change **+8.1279**, median **+7.4375**). Sixteen went from neighbor
above gold to gold above neighbor; five stayed negative and eleven stayed
positive, with no tied margins. Taking each color's best of lower/initial-cap
logits gives the same signs and improves on 32/32 as well (mean change
+8.5166). Full-vocabulary maxima were tied on one inline row and no Workspace
rows in this stratum; the recorded greedy token, not an invented tie-break, is used.

At the reply level, five IDs gave the neighbor on both routes, 15 only on
inline, zero only on Workspace, and 12 on neither. Of the 27 Workspace target
words, 15 replaced neighbors, 11 replaced already exact target words, and one
replaced a sentence that already named the target. **All 32 Workspace replies
were initial-capital color words**, so zero strict repairs and eleven strict
losses are compatible with sixteen more target-color replies. The result is
visible for both content banks: neighboring replies went **8→2/16** for X and
**12→3/16** for Y.

## A name swap reverses the effect on the very same two lists

Keep the two lines' color contents fixed: first `green, blue`, second
`black, blue`. Ask for slot two of whichever named card is on line one.
The answer stays `blue`; its same-card neighbor stays `green`.

| First card / question refers to | ID | Inline reply | Workspace reply | First lowercase gold−neighbor, inline → Workspace |
| --- | --- | --- | --- | ---: |
| Kelvar's permit | `nc2.x0y0.n0b0l0s1` | `green` | `Blue` | −11.6875 → +5.4375 |
| Kelvar's current pass | `nc2.x0y0.n1b0l0s1` | `blue` | `Green` | +3.375 → −1.0 |

Seven of the 32 matched name swaps show this particular two-way crossover in
actual replies (permit neighbor→target **and** current pass target→neighbor).
It is not inevitable: on Darsen's `nc1.x0y0.n0b1l0s1`, the target was
`red` and **both** routes chose the neighbor: `green` → `Green`. Its margin
did move toward the target, but only from −10.875 to −9.0.

## What happens away from the primary stratum?

| Questions | n | Bare neighbor, inline → Workspace | Bare target, inline → Workspace | Strict exact, inline → Workspace |
| --- | ---: | ---: | ---: | ---: |
| Permit, first line, slot two | 32 | 20 → 5 | 11 → 27 | 11 → 0 |
| Current pass, first line, slot two | 32 | 4 → 17 | 28 → 15 | 28 → 0 |
| Permit, second line, slot two | 32 | 0 → 1 | 32 → 31 | 32 → 1 |
| Either name, second line, slot one | 64 | 2 → 10 | 55 → 53 | 55 → 2 |
| All except the primary 32 | 224 | 6 → 28 | 207 → 195 | 193 → 7 |
| Entire panel | 256 | 26 → 33 | 218 → 222 | 204 → 7 |

The rows in this table overlap. Pooling the two first-line, slot-two names,
the bare neighbor count moved just **24→22/64**. Under inline, only permit gave
the neighbor for 18 matched name pairs versus two only-current-pass pairs; under
Workspace this was zero only-permit versus 12 only-current-pass (five both, 15
neither). Across the full 256, six were bare neighbors on both routes, 20
inline-only and 27 Workspace-only. The lowercase margin **decreased on 154**,
increased on 100 and tied on two across the entire panel (mean change −0.6450).
The 32 local improvements are not representative of the other 224.

The second line's slot one is where Workspace added the most new neighbor
errors outside the first line: **2 → 10/64**, all ten Workspace-only (the two
inline neighbors are the Nerith exceptions in the base readout, and both left
the neighbor under Workspace). These are 10 of the 33 Workspace neighbor
replies. Strict exact at this address fell from 55 to 2, mostly by
capitalization.

All 256 Workspace replies were one color word followed by EOS: **248
initial-capital, 8 lowercase**. Of the eight lowercase words, seven were exact.
Inline had 15 initial-capital palette words, 229 lowercase palette words and
12 EOS-terminated texts that were not bare colors. There were no missing,
invalid or capped replies on either route. Strict paired credit over 256:
6 both, 198 inline-only, 1 Workspace-only, 51 neither. Among those 198 losses,
172 still gave the target color, 25 changed to the neighbor, and one gave a
color unique to the other card. Capitalization explains much of the strict
drop, but not the opposite-direction binding errors.

An additional **descriptive, post-run** [spelling readback](SPELLING_READBACK.json)
compares the capital and lowercase logits **for the same gold color** on the
saved first forward. On the primary 32, capital beat lowercase on 0/32 inline
and 32/32 Workspace (median capital-minus-lowercase −1.546875 → +2.25).
Thus output form is already different at the first token; case does not explain
away the within-lowercase target-versus-neighbor shift. No score or threshold was
changed, and this description does not establish independent internal mechanisms.

## What was held fixed

- The [frozen Workspace token streams](../v27_card_name_content01_20261204/WORKSPACE_PAIRS.jsonl)
  fix all 256 IDs, questions, records, target/neighbor roles and order. Inline got
  the record in the user message; Workspace got the question-only user message
  and the two-line record through nonempty memory. On every one of the **512
  emitted tokens**, the observer checked the query prefix, actual memory and masks;
  it made no additional forward. The inline comparator has **673 emitted tokens**.
- Same [native graph and tensor digest](furnace/BODY_BEFORE.json) on both routes:
  `9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189` before
  and after. Frozen BF16, eager, no KV cache; seed 47, unrestricted greedy,
  24-token cap. No adapter, training, new inline inference, judge, retry, or
  protected qualification data. The comparison includes record placement,
  token positions and the native encoding path; it cannot localize a reader layer.
- [Inline terminal](../v27_card_name_content01_20261204/furnace/FINISHED.json):
  `786fbc010d9a9df76adb7a7d3c9c6ec125500b4c400b35686641dab65fa7a09b` (source
  `95080940910e388febe06eb361a03982ad433e35`). [Workspace terminal](furnace/FINISHED.json):
  `9b66e5c3558d66c79d3537911cacd6b4be2701656894b570b900bbc7b1b294af` (source
  `541302fe96e3682376c4cb6cc5314b2dcd1463be`, 665 sealed files).
- [Closed raw observations](furnace/ROWS.jsonl), [raw hashes](preflight/RAW_SHA256SUMS)
  and [operator hashes](preflight/OPERATOR_SHA256SUMS) were independently verified
  after transfer. The CPU checks passed 63/63 on each host; the tokenizer matched
  the 256 pre-frozen input pairs without loading a model. A 60-second stable
  physical window and just-before check preceded the single acquisition. Replay
  checked all 771 step/resource samples and 512 allocator records; minimum sampled
  free disk/GPU and available host memory during the run were 53.20/17.05/117.22 GiB.
  The original inline bundle, including its then-unfilled Workspace handoff, is unchanged.
- The CPU-check receipts record the pass count only, not the command or the test
  selection.
- [CROSSCHECK.json](CROSSCHECK.json) recounts 433 of PAIRED_REPORT.json's 4,872
  numeric leaves, in 19 of its 37 sections. It supports 20→5/32, 204→7, the
  margin deltas and the first-token roles. It does not check the margin levels
  (−2.5830/+5.5449), the change from 11/32 to 27/32, the transitions, the
  destinations or the 319 matched contrasts; those rest on the reader's replay.

These are matched manipulations on **four owners, 64 records and 16 question
strings**, not 256 independent generalization trials. Historical gate: **FAIL**;
**winner: none**; **non_regression: NOT_ESTABLISHED**. A useful next diagnostic
would keep these crossed name pairs and separately track name/slot binding
and same-color spelling at successive reader layers. The read-only
[layer readout](../v27_card_crossover_layers01_20261204/README.md) later did this
for the seven crossed pairs; no intervention was run.

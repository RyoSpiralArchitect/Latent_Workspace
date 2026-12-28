# V27 X2-FT03 · teaching and reading cross over

**Booth-01, 28 December 2026 JST.** On the Workspace read, W training
solved **116/256** complete edits versus **106** after I training and
**73** on the original. Inline reverses the order of the trained models:
**65 vs 76**, with 37 on the original. The larger score is partly better
word selection and partly less punctuation. The main remaining failure
is choosing the other word at the right booth.

[Matched counts](TABLES.md) · [Literal replies](examples/EXAMPLES.md) ·
[Order diagnostic](ORDER.md) · [Evidence](EVIDENCE.json) · [Replay](REPLAY.md)

This is the [planned comparison](PLAN.md) on an exposed development
panel, not independent confirmation. **Old expression gate FAIL · winner:
none · non_regression: NOT_ESTABLISHED.**

## What changed

**O** is the original Mistral-7B-Instruct-v0.3. **I** and **W** are the
two [32-update fits](../v27_x2_ft03_20261227/README.md) from independent
starts at O. Only the teaching path for X2 differed. **Inline** puts the
record in the prompt. **Workspace** encodes it separately and joins it
at cut 4. Each body was read both ways. A comparison along the diagonal
would change training and reading together.

The question names a visitor. Their assigned booth has two words; return
the requested one alone. Each edited register changes just one word.
An eight-answer unit requires both affected replies **and all six stable
replies** right across the two versions. For sixteen, repeat with the
visitors' booth assignments exchanged. A bare answer is the requested
word alone in either permitted case, followed by EOS. No trimming,
forced start or target-conditioned continuation.

## Where the prediction held

| Read and requirement | n | O | I | W | O → W gains / losses | I → W gains / losses |
|---|---:|---:|---:|---:|---:|---:|
| Inline, eight | 256 | 37 | 76 | 65 | 29 / 1 | 1 / 12 |
| Workspace, eight | 256 | 73 | 106 | 116 | 45 / 2 | 11 / 1 |
| Inline, sixteen | 128 | 0 | 1 | 1 | 1 / 0 | 0 / 0 |
| Workspace, sixteen | 128 | 8 | 13 | 18 | 10 / 0 | 5 / 0 |

The [directional prediction](../../../docs/v27/X2_FT_01.md#frozen-interpretation-for-a-subsequent-readout)
held here: W−I was **+10** on Workspace and **−11** inline. The difference
between these changes is **+21/256 (8.20 percentage points)**. The
Workspace improvement over O was +43/256, not just a smaller decline.
The sixteen-answer test rules out passing by always following the same
line position, but W still missed 110/128. One paired fit per teaching
path and highly overlapping questions do not establish population effects.

Two limits on the [address result](analysis/ADDRESS.json):

- On the 34 edits where O passed all 24 constituent checks, Workspace
  scored **13 → 19 → 19** (O → I → W). On the nine with all 48 checks
  across both assignments it scored **0 → 1 → 1**. I and W passed the
  same items in each stratum. **All** 11 gains and one loss were outside
  the original 34. Also, nine of the ten net gains came from the
  Alice/David group (56 → 65 rather than 50 → 51 for Lucy/Henry).
- At the narrower level of a single question required right on both
  assignments, the fixed 523 checks did move: **391 → 442 → 451** on
  Workspace (W vs I +10/−1; W vs O +60/−0), **239 → 323 → 308** inline.
  Requiring the same question right across four row orders instead gives
  **204 → 275 → 284** on Workspace and **89 → 162 → 151** inline out of
  512. These are different tests. [Tables](TABLES.md) also retain I vs O,
  both vocabularies, both assignments and changes in control coverage.

## What the actual generations changed

On Workspace the pair of edited answers passed in 198 → 199 units
(I → W), and all six stable answers in 141 → 151. **Ten of the eleven
joint gains repaired the stable answers** with both edits already right.
The one edited-target gain (`Gold` → `Bird`) still failed the opposite
assignment. The one loss was a previously correct stable answer
(`Salt` → `Lake`). Read the [protected events](analysis/PROTECTED.jsonl)
alongside the [post hoc list of every changed unit](RESIDUAL.json):
the former requires six stable successes on both models and cannot count
the latter's stable repairs.

For six of the eleven gains, I had at least one wrong **first** word.
For five, every first word was already right: `Book.` became `Book`.
Five gains survive the sixteen-answer test, three involving a word change
(`Star` → `Book`, `Rain` → `Gold`, `Cloud` → `Hat`) and two only a
period. W vs O on Workspace gained 45 eight-answer units, 31 needing a
different start and 14 already starting correctly, and lost two. These
are unit counts, not counts of individual outputs.

[Single replies](analysis/FORMS.json) separate word choice from stopping:

- On Workspace, booth lookup rose from 777 to 1,024/1,024 for both fits:
  71 new correct starts and 176 already correct starts that now stopped.
  Direct word requests scored 1,794 → 1,888 → 1,898 out of 2,048.
- Visitor-to-word requests scored 1,631 → 1,764 → 1,786 out of 2,048.
  W vs O gained 163 and lost eight. Of W's **262** misses, **259** began
  with the adjacent word of the requested booth, two with booth letters,
  and one with the right word followed by a period. None began with
  either word of the other booth. This describes outputs, not the
  computation inside the model.
- [Paired literals](examples/EXAMPLES.md) show why either path alone can
  be misleading. For David (`011011100`), inline changes from `David` to
  `star` after either fit; Workspace stays at `book`. For Alice
  (`000010100`), Workspace changes from `rain` to `gold`; inline and
  the first-logit mean still choose `rain`. For Henry (`110100000`),
  `lake (Booth P's first word is lake)` becomes `lake` on Workspace.
  These six preselected examples and their reversals illustrate, not
  estimate, prevalence.

## The remaining ordinal error

On the [paired questions](analysis/ORDINAL.json) both words were
bare-correct on 620 → 740 → 762 of 1,024 visitor records on Workspace.
On the layout chosen after O (visitor lower, booth upper), the first
word scored **73 → 112 → 119** out of 256 and the second **253 → 253 →
256**. W vs O repaired 43 first words with the second still right and
three with both repaired. W vs I gained eight and lost one with the
second protected. Correct first IDs on Q1 were 80 → 112 → 119, so the
46 net bare gains over O were not all changes in selection. The median
weaker of the two margins improved from −2.638 to −0.875 to −0.496;
it is still negative on this layout.

Even the direct Q1 counterpart improved (173 → 191 → 195). The
[first-step costs](PREFERENCE.md) on the composed Q1 slice separate
concentration on the two words (0.353 → 0.079 → 0.051 nats) from
choosing the requested one within the pair (3.907 → 2.251 → 2.063).
Across all 2,048 composed Workspace prompts the mean word cost fell
0.843 → 0.463 → 0.426. For W, 0.4145 of 0.4256 nats remains inside
the pair. These are probability identities, not evidence that a
particular layer or latent state implemented the operation.

## Implication for the next comparison

The [within-body check](bounds/ROUTE_LIMITS.json) rules out a simple
solution **on this panel**. With the W body even a selector that knows
the answer and can pick either recorded reply anew on every question
only reaches **26/128** complete assignment pairs, versus 18 on
Workspace. In 102 pairs at least one request had no correct first ID
on either path. Averaging both first vectors at fixed weights got 1,708
of 2,048 composed starts versus 1,787 for Workspace (+52/−131, 14 new
wins over both, eight ties). The mean has no continuation. Neither is
a measured hybrid model.

The [order comparison](ORDER.md) shows a more specific target: keep
the record and question fixed and check whether changing access to the
record before the answer can reverse the **slot** error while preserving
the other ordinal and the opposite mapping. Test this on fresh material
under the [proposed frozen-weight controls](../../../docs/v28/SHARED_READOUT_01.md#step-1--identify-one-useful-state-transition-with-frozen-weights).
No such intervention was made here. No matched no-X fit, held-out
validation, capability or general non-regression claim, or release decision.

## Execution and verification

[Both roles closed](compact/FINISHED.json) with 20,480/20,480 new
generations, zero missing or invalid replies. Each body answered 5,120
prompts per read under the same greedy, unforced, native BF16 protocol
(cap 24 including EOS). The 10,240 archived [O replies](../v27_booth01_original_20261226/README.md)
were replayed, not regenerated. A cap counts as a miss, not missing data.

| Body | Replies | Generated IDs incl. EOS | First-step ties | All tied steps | Capped |
|---|---:|---:|---:|---:|---:|
| O, reused | 10,240 | 26,332 | 82 | 160 | 80 |
| I | 10,240 | 20,598 | 46 | 57 | 3 |
| W | 10,240 | 20,685 | 52 | 63 | 6 |

[Readback](compact/READBACK.json) checked native state, prompts and
41,293 resource samples across I and W. [Independent verification](CROSSCHECK.json)
rebuilt the answers from the literal registers, checked 30,720 complete
traces and 1,006,632,960 first-step logits, and reproduced the primary
counts. Later steps retain witnesses, not complete vectors. The alternate
normalizer differed by at most 5.34 × 10⁻¹²; the pinned arithmetic was
unchanged. [Replay instructions](REPLAY.md) distinguish private raw
verification from compact reproduction. No retries, updates, weight
deletions or judge calls.

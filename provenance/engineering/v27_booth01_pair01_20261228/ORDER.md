# Which question fails when only the rows move?

**Post hoc diagnostic, using only the recorded replies.** No new input,
score threshold, fit or generation. [Primary comparison](README.md) ·
[All keys, transitions and literals](RESIDUAL.json) · [Code](residual.py)

## One visitor, four presentations

Display `001000100`, inline key `036b09739895`, Workspace key
`abac79560899`. The question and assignment stay unchanged.

```text
Visitor Alice is assigned to booth J.
Visitor David is assigned to booth K.
Booth K: rain, gold.
Booth J: star, book.

What is the first word at the booth assigned to David?
```

All six replies (O, I and W, each read both ways) were **`gold`**.
Asked separately, all six gave `K` for David's booth, `rain` for the
first word at K, `gold` for its second word, and `gold` for David's
second word. The answers to those questions did not appear in the
composed prompt.

| Change to the display | David / K rows | Six replies to Q1 | Six replies after editing rain to bird |
|---|---|---|---|
| None | lower / upper | `gold` | `gold` |
| Reverse visitor lines | upper / upper | `rain` | `bird` |
| Reverse booth lines | lower / lower | `rain` | `bird` |
| Reverse both | upper / lower | `rain` | `bird` |

Every cell reports agreement of all six on **that** question, not
that every other control passed after the move. With W, the two K
words have first-step mass 0.9955 inline and 0.9932 on Workspace on
the original display. The signed `rain` vs `gold` gaps (both cases)
are −5.135 and −8.177, reversing to +8.100 and +5.512 when only the
visitor lines move. This is not a tie or a stop difference. The example
was chosen after scoring; see `david` in the evidence for all eight
displays, individual controls, keys and gaps.

## Test the row difference without selecting on errors

Take all 256 matched records per ordinal. Hold visitor identity, assigned
letter, question, words and their order **within** the booth fixed.
Only the order of the two visitor lines or the two booth lines changes.
The table reports actual bare answers with W weights on Workspace;
changes are matched to the starting layout, not to the previous row.

| Question | Starting layout | Start | Change | End | Gains / losses |
|---|---|---:|---|---:|---:|
| First | lower / upper | 119 | Move visitor up | 250 | 131 / 0 |
| First | lower / upper | 119 | Move booth down | 246 | 129 / 2 |
| Second | upper / lower | 171 | Move booth up | 256 | 85 / 0 |

The pattern also appears in a smaller set selected only by O. Require
visitor lookup and **both** direct word questions correct on both reads
at all four positions (3 × 2 × 4 checks per visitor-record). This leaves
32/256 records. On Workspace, first-word scores are **20 / 22 / 24**
(O / I / W) with visitor lower and booth upper, and **31 / 32 / 32**
after moving only the visitor up. This is a new presentation control,
not the frozen 34-edit cohort. See `order_all` and `order_O_controlled`
for every directed layout change, both ordinals, reads and all bodies.

## When neither route supplies a usable first word

Among 2,048 composed questions per body, require the requested lookup
and the requested direct word correct on both reads. Count the same
wrong first ID on both reads. These are **different eligible sets**:

| Body | Eligible | Same wrong start | Adjacent word | Outside | Both unique maxima |
|---|---:|---:|---:|---:|---:|
| O | 1,260 | 63 | 44 | 19 | 62 |
| I | 1,834 | 76 | 75 | 1 | 74 |
| W | 1,825 | 69 | 68 | 1 | 69 |

Instead hold O's 63 failures fixed. For I, 24 still miss on both
reads, four pass only inline, 29 only on Workspace and six on both.
For W the corresponding counts are **23, 3, 34, 3**. These are bare
answers; the two wrong answers need not still agree. See `fixed_O_63`.

In the W set of 69, 21 failures are Q1 with visitor lower and booth
upper, 46 are Q2 with visitor upper and booth lower, and two are Q2
with both lower. A nonnegative weighted average of the two logit
vectors cannot dislodge a common strict maximum. How often do both
routes instead answer correctly on a *different ordering*?

| Reversal | Both now correct / 69 | Component checks retained / 69 | Both correct among retained |
|---|---:|---:|---:|
| Visitor lines only | 58 | 54 | 48 / 54 |
| Booth lines only | 39 | 67 | 39 / 67 |
| Both | 46 | 65 | 46 / 65 |

The denominators in the second column include failures of the component
checks after reordering. In 18/69, both reads pass all three component
questions in every layout **and** both pass the composed question
in the other three layouts. Three pre/post edit pairs meet this rule
on both versions, including David above. See `by_body.W` for the keys.
These are conditional descriptions of selected failures, not an
estimated benefit of reordering. The all-record transitions above also
count losses. There is no independent sample here.

## What to isolate next

A useful next test would ask whether an earlier look at the same record
can repair the requested ordinal on new material, with the other ordinal,
assignment swap and unchanged answers protected. Keep record content,
absolute positions and the output head matched. First verify the two
reference paths and blocked-access control; then distinguish exchanging
the last question state from exchanging earlier states, both or neither.
A change caused by moving text is not evidence that the final question
state alone mediates the error. No intervention, training or selection
follows from these examples. [Existing V28 design](../../../docs/v28/SHARED_READOUT_01.md).

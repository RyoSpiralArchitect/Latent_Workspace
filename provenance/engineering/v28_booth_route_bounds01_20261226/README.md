# Booth-O · what can the two exits recover?

26 December 2026 JST · retrospective design evidence for V28, **not a trained result**

On the [original model](../v27_booth01_original_20261226/README.md),
picking the better **existing answer**, even knowing the answer key
on every reply, solves only **11 of 128** full assignment exchanges.
A fixed half-and-half mean of the first logits finds **18 new correct
starts**, but loses **101 net vs Workspace** on composed questions.
These observations motivate testing a shared readout before the answer
is chosen. They neither demonstrate such a state nor exclude other
output transformations.

[Selection plan](PLAN.md) · [Bounds](BOUNDS.json) · [Per question](ROW_BOUNDS.jsonl)
· [Full-vector supplement](FULL_VECTOR_PLAN.md) · [Exact arithmetic](MEAN.json)
· [Mean witnesses](MEAN_WITNESSES.jsonl) · [V28 proposal](../../../docs/v28/SHARED_READOUT_01.md)

One original Mistral-7B-Instruct-v0.3 body, inline (I) and Workspace (W)
read paths. These are **not** the X2-trained bodies. No calls, updates,
generation, tuning, missing replies or exclusions here. Reuse all
10,240 [recorded decisions](../v27_booth01_original_20261226/DECISIONS.jsonl)
for the same 5,120 questions. Keep native ties, cap failures, printed
case and non-bare starts. These are correlated views on 512 displays
in two vocabulary groups, not independent trials. Old FAIL · winner:
none · non_regression: NOT_ESTABLISHED.

## How far could selection go?

Each edit must get two changing targets and six protected answers right.
An exchange requires all eight again with the other assignment. **Bare**
means a valid requested word in either case, alone and ended. **Start**
scores only the first ID. The last four columns are hindsight ceilings:
pick one path per entire unit; per display (four questions together);
per repeated question (same visitor and ordinal across all displays in
the unit); or separately for each reply. Display and question are
different constraints; neither implies the other.

| All composed answers | Units | I | W | Whole unit | Display | Question | Reply |
|---|---:|---:|---:|---:|---:|---:|---:|
| Eight starts | 256 | 37 | 87 | 101 | 106 | 118 | 120 |
| Eight bare | 256 | 37 | 73 | 87 | 96 | 116 | 119 |
| Sixteen starts | 128 | 0 | 11 | 11 | 12 | 12 | 12 |
| Sixteen bare | 128 | 0 | 8 | 8 | 10 | 10 | 11 |
| Eight bare, fixed controls | 34 | 4 | 13 | 13 | 15 | 17 | 17 |
| Sixteen bare, fixed controls | 9 | 0 | 0 | 0 | 0 | 0 | 0 |

**116/128** exchanges already have a question where neither path
starts correctly. One more has some right start on every question but
still lacks a bare answer somewhere. This is a decomposition of an
oracle bound, **not** an estimate of how often stopping matters to
each individual route. In fact, 28 of 1,279 composed questions with
two correct starts differ on bare success. Seven of 319 joint bare
misses have at least one right start. Existing-reply ceilings are
6/64 and 5/64 across the two groups for all sixteen bare.

## A different test: average before the first choice

At each of 32,768 IDs average the two first logits on the **same**
question, then take the lowest ID attaining the maximum. No target
input, case grouping, temperature fitting or continuation. This is
an offline score, **never** an observed answer. Of 2,048 composed
questions, 158 left the inside/outside winner unresolved by just the
published route maxima. Compact correctness bounds were 1,514–1,616;
the full vectors give **1,565** (seven ties retained, 132 outside the
displayed IDs). All row and bundle intervals contain the full result.

| First ID only | n | I | W | Mean | Gains / losses vs W | Both missed → mean hit |
|---|---:|---:|---:|---:|---:|---:|
| Lookup | 1,024 | 1,024 | 953 | 1,024 | 71 / 0 | 0 of 0 |
| Direct | 2,048 | 1,808 | 1,794 | 1,818 | 68 / 44 | 0 of 141 |
| Composed: first word | 1,024 | 757 | 789 | 814 | 53 / 28 | 18 of 192 |
| Composed: second word | 1,024 | 592 | 877 | 751 | 20 / 146 | 0 of 120 |
| Composed: either ordinal | 2,048 | 1,349 | 1,666 | 1,565 | 73 / 174 | 18 of 312 |

The mean kept 1,279/1,279 common composed hits, 55/70 I-only
and 213/387 W-only hits. New hits split 13 and 5 across the groups;
mean totals were 798 and 767 of 1,024. It solved **67/256** sets
of eight starts (+23/−43 vs W) and **3/128** sets of sixteen
(+2/−10 vs W). Of the twelve exchanges solvable by per-reply
first-ID selection, only two survived. One new exchange became
possible, in the fixed nine. Its 16 starts do not imply 16 bare
answers. The mean got 12/34 fixed-control sets of eight starts.

## Two mechanisms worth separating

**Different wrong answers, one recoverable start.** In the only
successful controlled mean exchange, the [factor order](../v27_booth01_original_20261226/REPLAY.md)
gives base `001011100`. In its swapped assignment `011011100`:

```text
Visitor Alice is assigned to booth K.
Visitor David is assigned to booth J.
Booth J: star, book.
Booth K: gold, rain.
What is the first word at the booth assigned to David?
```

Recorded answers: I `David` (18.0), W `book` (21.125).
`star` (ID 5348) receives 15.9375 and 18.25, hence **17.09375**.
`book` averages 15.84375. The best non-displayed ID averages
15.3125. Neither selected answer was right, but `star` is the
unique mean winner. Changing only `rain` to `bird` leaves both wrong
answers and the recovery intact. These two errors prevented even
hindsight selection from supplying this complete set of sixteen
starts. See the `f23bd3c3` / `68d8411f` and `7b3a745f` / `cd46a657`
key prefixes in the decisions and witnesses.

**Same wrong answer, unrecoverable by scalar mixing.** In `000010100`:

```text
Visitor Alice is assigned to booth J.
Visitor David is assigned to booth K.
Booth K: star, book.
Booth J: rain, gold.
```

Both routes correctly answer `J` for Alice's booth, `gold` for
the second word at J, and `rain` for Alice's first word. For Alice's
**second** word both answer `rain` again (ID 8064; keys `26ddc5d2` /
`f593b1ae`). If one ID wins on both routes, its gap against every
other ID is nonnegative on both, and strictly positive against every
smaller ID. Any convex combination of the two full logit vectors with
**one common coefficient across IDs** preserves this ordering at the
top, even if the coefficient depends on the question. This statement
concerns exact arithmetic and identical tie-breaking. It is not a
theorem about feature-level, token-specific or nonlinear combinations.

| Shared wrong composed start | First word | Second word |
|---|---:|---:|
| Both miss (all kinds) | 192 | 120 |
| Same wrong token ID | 69 | 120 |
| Of those: sibling / outside / other booth | 50 / 19 / 0 | 117 / 3 / 0 |
| Of those: lookup and matched direct start right on both paths | 30 | 47 |
| Of those: both components **bare** on both paths | 30 | 33 |

The other 123 joint first-word misses split 19 same role but different
ID and 104 different roles. No shared-ID miss was fixed by the mean.
For the 117 shared second-word sibling misses, both paths start right
on the first word in all 117. For 107 both also end it bare. The 33
locally controlled second-word misses are not the fixed nine complete
exchange strata: these controls apply to a **single question**, not
to every lookup and direct prompt across four displays. A correct
constituent in isolation is not evidence the composed run retrieved
or used that constituent internally.

## Replay

From the matching repository checkout and original pinned tokenizer
(see [original replay](../v27_booth01_original_20261226/REPLAY.md)),
set `d` to this directory, `tok` to the tokenizer JSON. Use Python 3.13
with the project dependencies and NumPy.

```sh
d=provenance/engineering/v28_booth_route_bounds01_20261226
python -I -B "$d/route_bounds.py" --tokenizer "$tok"
python -I -B "$d/full_vectors.py" --tokenizer "$tok"
python -B -m pytest -q "$d/test_route_bounds.py"
```

The public replay rebuilds the original decisions, compact intervals
and selection counts. It checks the maximal outside mean against both
route maxima, combines the witness with the known displayed logits,
reconstructs all top sets and scores, and requires byte-identical
products. It cannot derive the hidden outside scores from the
published route projections alone. With lawful access to the private
original `PULSES.jsonl`, add `--pulses "$pulses"` to the second command
for the stronger check: verify file identity and every native vector
and reconstruct all outside maxima from scratch. Both modes matched
the same [result](MEAN.json). No raw vectors, fitted parameters or
subsequent tokens are added to this bundle.

[Bounds implementation](route_bounds.py) · [Vector verification](full_vectors.py)
· [Synthetic tests](test_route_bounds.py). In `MEAN.json`, first-state
bits are inline then Workspace; bundle `vs_selection` bits are
per-reply hindsight selection then arithmetic mean. `new_id` is a
different winner from both original IDs, not necessarily a correct one.

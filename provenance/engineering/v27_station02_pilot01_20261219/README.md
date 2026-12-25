# Station-02 · perfect link answers but uneven ordinal selection

**Dec 19, 2026 · 640/640 separately prompted replies · no training.** The train-to-platform
questions were easy in both views. Naming the platform directly did **not**
guarantee the requested word. Keep X2 as a candidate, not an admitted learner.
The next discriminating test is the [same question after a fact-line reversal](NEXT.md).
Old gate **FAIL** · winner **none** · non_regression **NOT_ESTABLISHED**.

See [all literal answers](READING.md), [original plan](PLAN.md),
[frozen definitions](../v27_x2_design01_20261219/STATION.md),
[score tables](SCORES.json), [pair diagnostics](PROFILE.json) and [replay](REPLAY.md).

### What changed with the input route?

**Review qualification.** A table fitted to the modal answer for each
literal question on this panel gets 64/64 links without seeing the log:
each train maps to only one platform here. Its ceilings are 80/128
direct and 80/128 composed per route. These are in-sample lookup bounds,
not observed strategies. Both routes get all 16 links per ID set; this
does not establish link use. In ID-set order 0–3, bare first/second
counts (out of 16 each) are:

| Task | Inline | Workspace |
|---|---|---|
| Direct | 16/13, 14/16, 15/15, 14/13 | 16/11, 11/14, 15/12, 9/9 |
| Composed | 15/8, 8/11, 14/14, 13/10 | 16/9, 7/13, 11/14, 11/10 |

After the [public material build](REPLAY.md), use
`python -I -B scripts/v27_station_pilot_ceiling.py --tokenizer "$V27_TOKENIZER" --labels "$PANEL/offline_only/rows.jsonl"`.
Require a fixed-question assignment reversal for a link-use test.

Same unmodified Mistral-7B-Instruct-v0.3, independent full-vocabulary greedy
answers, no cross-question history. Inline puts the log in the user message.
Workspace encodes the record separately and joins at cut 4. This changes the
input presentation and native computation, not the model weights.

| Question | Per view | Inline first / bare / exact | Workspace first / bare / exact | Bare gains / losses I → W |
|---|---:|---:|---:|---:|
| Train → platform | 64 | 64 / 64 / 64 | 64 / 64 / 64 | 0 / 0 |
| Platform + ordinal → word | 128 | 116 / 116 / 104 | 97 / 97 / 56 | 3 / 22 |
| Train + ordinal → word | 128 | 93 / 93 / 81 | 91 / 91 / 44 | 10 / 12 |

First accepts either of two token spellings. Bare requires exactly that
decoded answer with EOS. Exact requires the canonical token and EOS.
First and bare agreed **item by item**. All 640 stopped at EOS, zero caps
or missing replies. 635 used two tokens including EOS; five used six.
There were 13 two-way ties at the vocabulary maximum (I 2, W 11);
the original first-index rule stands. For composed questions the 37-answer
exact deficit is a 2-answer bare deficit plus 35 more correct noncanonical
spellings. For direct questions the 48-answer deficit splits into 19 + 29.

| Composed, identical questions | n | I right | W right | Both | Gains | Losses | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|
| All | 128 | 93 | 91 | 81 | 10 | 12 | 25 |
| Both controls correct in both views | 94 | 79 | 84 | 75 | 9 | 4 | 6 |
| Complement | 34 | 14 | 7 | 6 | 1 | 8 | 19 |

All three responses were bare correct on 90/128 inline and 86/128 Workspace.
On 3 and 5 questions respectively the composed answer was correct despite a
wrong direct answer. The shared-control subset conditions on outputs; it is
not a causal route comparison. Its W − I differences by ID set are +4, +1,
−3, +3. Of its 94 questions, 60 point to the inner and 34 to the outer
positions defined below. The excluded 34 contain 30 outer questions.

### A position split that total accuracy hides

This is an **exploratory** split noticed after examining the four physical
cells. For `Platform X: a, b.` then `Platform Y: c, d.`, outer = a,d and
inner = b,c. These are positions among the four **words**, not distances
between consecutive input tokens. Each displayed cell below has 32 questions.

| View | First line: 1st, 2nd | Second line: 1st, 2nd | Outer /64 | Inner /64 |
|---|---:|---:|---:|---:|
| Direct I | 29, 30 | 30, 27 | 56 | 60 |
| Direct W | 20, 32 | 31, 14 | 34 | 63 |
| Composed I | 23, 25 | 27, 18 | 41 | 52 |
| Composed W | 16, 30 | 29, 16 | 32 | 59 |

All 22 direct losses were outer, all three gains inner. The composed
difference hides 2 gains / 11 losses outside and 8 gains / 1 loss inside.
When asked both ordinals for each platform, W returned the inner word twice
on 30/64 direct pairs (I 8), the outer word twice on 1/64 (I 4), and both
correct words on 33/64 (I 52). Composed W returned the inner word twice on
27/64 (I 17), and both correct on 27/64 (I 30). A pair uses two independent
prompts. Equality with a cell is not evidence of attending to it.

- The direct outer losses split 3, 6, 3, 10 across the four ID sets.
  `stone` is the outer target 28 times and inner just four. Removing outer
  targets of `stone` leaves 9 losses and 0 gains on 36 direct outer questions.
  Four-distinct-word records still show 5 losses / 0 gains on 16 direct outer
  questions. Composed outer results on that smaller slice go **the other way**
  (2 gains / 1 loss).
- The first listed train **ID** in the design is always served by the first
  printed fact row in this pilot; it is not always the first printed train.
  Identities, words, layouts and ordinal are not independently crossed here.
  Four ID sets, 32 related logs, 16 edits. No independent sample or general
  positional-bias claim follows.

### The ordinal can move the score without changing the word

Example [s2.2.01101001](READING.md), all words distinct:

```text
Train 364 stops at platform F.
Train 541 stops at platform G.
Platform F: fish, tree.
Platform G: moon, stone.
```

| Question about G | I reply | W reply | I: moon − stone | W: moon − stone |
|---|---|---|---:|---:|
| First, by platform | `moon` | `moon` | +16.40625 | +14.65625 |
| Second, by platform | `stone` | `moon` | −5.375 | +1.375 |
| First, by train 541 | `moon` | `Moon` | +13.3125 | +12.5 |
| Second, by train 541 | `stone` | `stone` | −2.875 | −0.5 |

For the same two words define d(q) = score(inner) − score(outer), each
score the better of the two spellings at the actual first forward.
Let B = (d(inner question) + d(outer question))/2 and
C = (d(inner question) − d(outer question))/2. Thus d(outer question) = B − C.
Positive C says changing the question moves the comparison in the expected
direction. It does **not** imply a correct full-vocabulary winner.
B and C are descriptive contrasts, not a model decomposition.

| 64 ordinal pairs per cell | Mean B | Mean C | C > 0 |
|---|---:|---:|---:|
| Direct I | 0.65 | 9.64 | 64 |
| Direct W | 4.45 | 6.34 | 61 |
| Composed I | 0.45 | 6.43 | 63 |
| Composed W | 4.56 | 5.89 | 59 |

On direct pairs, B increased on 55/64 and C decreased on 57/64 in W.
For the **22 lost outer answers**, C remained positive in W on 21.
This count is unchanged pooling the two spellings by log-sum-exp instead.
On the failed question, the inner word strictly led on 19; three tied.
The exception to the positive movement is platform W in
`s2.3.11011101`: `stone, tree` elicited `Tree` twice, C = −0.40625.
This is evidence against a universal loss of ordinal sensitivity. It does
not locate a hidden state or distinguish attention from input serialization.

### Selectivity under edits

Each pair requires a correct bare answer on **both** sides. Stable pairs
ask about the other slot of the edited train (N), the other train at the
same slot (O), or the other train's other slot (D). A wrong answer on both
sides is not newly inflicted damage.

| Question | Changed /16 | Stable /48 | Stable outer /24 | Stable inner /24 | Whole /16 |
|---|---:|---:|---:|---:|---:|
| Direct I | 14 | 38 | 16 | 22 | 7 |
| Direct W | 13 | 29 | 5 | 24 | 0 |
| Composed I | 11 | 28 | 11 | 17 | 0 |
| Composed W | 12 | 24 | 3 | 21 | 0 |

For composed stable N / O / D: I 10 / 11 / 7 and W 7 / 9 / 8, each
out of 16. W outer stable pairs split into 3 both correct, 6 actual losses,
7 gains and 8 wrong twice. W inner: 21 both correct, 3 losses.
Neither view had an edit with all eight composed answers correct, or one
passing those plus all the component questions. Whole-edit performance
is at floor here. Retain the component scores.

### Strata and ambiguities

Bare correct counts below are inline → Workspace, **32** per row and task
except the last two rows (**64**). All link questions passed in each stratum.
Echo bits denote repeat-new, stable-echo, in that order. These are overlapping
views of the same answers.

| Frame | Direct | Composed |
|---|---:|---:|
| 602 / 158 | 29 → 27 | 23 → 25 |
| 637 / 213 | 30 → 25 | 19 → 20 |
| 364 / 541 | 30 → 27 | 28 → 25 |
| 587 / 326 | 27 → 18 | 23 → 21 |
| Echo 00 | 30 → 23 | 23 → 23 |
| Echo 01 | 26 → 24 | 23 → 23 |
| Echo 10 | 30 → 27 | 21 → 23 |
| Echo 11 | 30 → 23 | 26 → 22 |
| First word | 59 → 51 | 50 → 45 |
| Second word | 57 → 46 | 43 → 46 |

For composed errors retain all possible word matches. Of 35 inline errors:
19 matched only N, 8 matched both N and O, 8 were other/format. Of 37
Workspace errors: 21 matched only N, 8 matched N and O, 2 matched N and D,
1 matched only O, 5 were other/format. Correct answers can also be
ambiguous. The [full tables](SCORES.json) distinguish each alias shape,
including T=D and T=O; they do not designate a mechanism.

**Decision:** readable enough for a matched fact-order check, not a clean
test of composition alone. Do not retrain, tune prompts, reward one position,
or count case-only changes as address repairs on this evidence.

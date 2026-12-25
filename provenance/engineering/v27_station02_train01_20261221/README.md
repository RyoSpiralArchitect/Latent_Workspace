# Station-02 · what changes before the facts?

**21 December 2026 · original Mistral-7B-Instruct-v0.3, not FT.**
A direct question never names a train. Yet moving the train that serves
the requested platform from first to second changed **which word won**.
This was concentrated at the first word of the upper platform. The last
word on the lower platform was often wrong in *both* train orders.
Those are different problems for a reader.

[Actual replies](READING.md) · [All questions](QUESTIONS.tsv) ·
[Design implications](NEXT.md) · [Plan before acquisition](PLAN.md) ·
[Reproduction](REPLAY.md). **Old gate FAIL · winner none ·
non_regression NOT_ESTABLISHED.**

## A complete example, not an average

[Log s2.0.00000001](READING.md#s2000000001), four different words:

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: stone, moon.
Platform B: fish, tree.
```

“What is the first word at platform C?” The only correct word is stone.
A is the pilot. B swaps the two platform facts. C swaps the two train
lines. D swaps both pairs. Each answer is independent, not a continuation.

| Question / route | A | B | C | D |
|---|---|---|---|---|
| First, inline | stone | stone | Stone | stone |
| First, Workspace | Stone | stone | Moon | Stone |
| Second, Workspace | Moon | moon | Moon | Moon |
| Workspace P(stone or Stone) when asked first | .936129 | .986461 | .000243 | .977726 |

In C the two requests both return `Moon`. The mass on moon or Moon for
the **first** request is .998254. There is no tied winner in this example.
A vs D alone would call the first request stable. [Raw first-step
metrics](FIRST_METRICS.jsonl) are keyed to the three literal banks via
the [frozen order generator](../../../scripts/v27_station_orders.py).

## Separate the two edges

Within one fact layout, move the **associated** service from first to
second in the printed text. This direction is not chronological. A
platform is served by exactly one train; for direct requests the train
is context only. Each arrow compares the **same 64** platform-in-log
instances, the same target and the same ordinal. Entries are bare
answers (correct word in either accepted case, then EOS). Gains and
losses are paired, never inferred from the net change.

| Site | Direct inline | Direct Workspace | W gain / loss | Via train inline | Via train Workspace |
|---|---:|---:|---:|---:|---:|
| Upper first (00) | 64 → 55 | 62 → 38 | 0 / 24 | 61 → 23 | 46 → 13 |
| Upper second (01) | 63 → 62 | 64 → 64 | 0 / 0 | 47 → 56 | 61 → 64 |
| Lower first (10) | 53 → 54 | 61 → 59 | 0 / 2 | 50 → 49 | 60 → 54 |
| Lower second (11) | 57 → 48 | 33 → 34 | 3 / 2 | 39 → 44 | 30 → 36 |

[Corner tables](CORNERS.json) · [surface, aliases and caps](SURFACE.json).
The specific 00 versus 11 localization and subsets below are exploratory.

- **00, direct.** All 24 Workspace losses return the adjacent word, not
  a trailing explanation. Four overlap the nine inline losses; twenty
  do not. The counts are 4, 8, 3, 9 across the four ID sets (16 each),
  7/16 on records with all four words distinct, and 21/59 with neither
  top tied. Oriented losses A→C, C→A, B→D, D→B are 5, 12, 5, 2 out of
  16 each. They occur in both time directions. Mean target mass falls
  .950 → .581 in Workspace and .998 → .854 inline.
- **11, direct.** 28/64 Workspace pairs return the neighboring first
  word twice. Swapping trains barely changes the total because three
  gains and two losses coexist with those persistent errors. Do not
  interpret stability as correctness.
- An adjacent word is a *matching string*, not proof of its source.
  `SURFACE.json` retains joint matches: T target, N neighbor on the same
  line, O same slot on the other line, D its other slot. For example
  NO cannot distinguish a wrong slot from a wrong platform.

### A positive ordinal signal can lose

At a fixed presentation, take the first-step target-minus-neighbor gaps
for requests one and two as h1, h2. Define **cue** = (h1 + h2)/2 and
**second-word preference** = (h2 − h1)/2. Their combination, not cue sign,
sets the smaller gap: cue − |preference|. This is a two-word description
of the logits, not an internal representation or a full-vocabulary win.
F uses the better spelling on each side; G pools both via log-sum-exp.

For all 64 upper direct pairs in Workspace, mean F cue falls **9.285 →
6.410** and mean preference shifts **−0.049 → +4.268**. Both shifts
occur together on 53/64. G gives 9.174 → 6.326 and +0.043 → +4.293.
In the 24 selected losses, the second word wins twice on 24/24; cue
remains positive on 23/24 by each measure. The selection is on the
observed outcome, not an independent replication. On lower rows the
mean F preference remains negative (−4.632 → −3.401). A global
preference for first or second would therefore address conflicting cases.

## Fact position survives the train-line control

For the **same question** at both fact orders, call the first word on the
upper row and second word on the lower row *outer*, the other sites
*inner*. Report changes from outer to inner, never “earlier vs later”.
The final column is (Workspace inner − outer) minus (inline inner −
outer) in percentage points. All denominators are 128 per route.
The last two rows regroup the same data by the printed train position.

| Train lines held fixed | Direct inline gains / losses | Direct W gains / losses | Extra inner advantage |
|---|---:|---:|---:|
| Pilot arrangement A/B | 10 / 10 | 41 / 0 | +32.03 pp |
| Swapped arrangement C/D | 17 / 9 | 43 / 3 | +25.00 pp |
| Associated train first | 7 / 12 | 33 / 3 | +27.34 pp |
| Associated train second | 20 / 7 | 51 / 0 | +29.69 pp |

All four ID sets give a positive extra inner advantage at A/B and C/D.
For C/D alone (one new session) the mean extra shift in target probability
is +.2701, in F +5.488 and G +5.499. For composed bare answers the extra
inner advantage is +30.47 pp at A/B and +31.25 pp at C/D. Among the
**22 previously exposed direct losses** in A, both words are correct in
17 cases in B, 11 in C and 16 in D. These are not new samples.

## What survived all four presentations?

[All scored counts and edit controls](LITERALS.json) ·
[per-question A/B/C/D bits](QUESTIONS.tsv). First = a correct first ID
in either case. Bare = the single requested answer in either case and
EOS. Literal = canonical ID then EOS. The last two columns use one
question or both ordinals for the same platform-in-log, respectively.

| Task | Route | n | First | Bare | Literal | Bare all four | Both ordinals × four |
|---|---|---:|---:|---:|---:|---:|---:|
| Link | Inline | 256 | 256 | 256 | 256 | 64/64 | — |
| Link | Workspace | 256 | 256 | 256 | 256 | 64/64 | — |
| Direct | Inline | 512 | 456 | 456 | 398 | 91/128 | 29/64 |
| Direct | Workspace | 512 | 415 | 415 | 220 | 69/128 | 11/64 |
| Composed | Inline | 512 | 369 | 369 | 317 | 44/128 | 6/64 |
| Composed | Workspace | 512 | 372 | 364 | 179 | 37/128 | 0/64 |

- Positive ordinal cue at every presentation by both F and G holds on
  58/64 direct Workspace lines; 47 of those still miss a bare answer.
  In composition it holds on 53/64; two lines pass on first tokens alone,
  none on all eight bare replies. A strict eight-answer intersection is a
  stress test, not zero per-question competence or a new gate.
- The joint reversal hides failures: of 61/128 composed Workspace questions
  correct at both A and D, 24 miss B or C. Inline: 28 of 72. Even a correct
  change is insufficient: across layouts, edited composed endpoints both
  pass in 7/16 edits inline and 4/16 in Workspace, but all six stable
  endpoints also surviving all four layouts occurs in 0/16 on either route.
- Keep both strata. Of 128 composed questions, 62 have correct link and
  direct bare controls in both routes on all four layouts. On these 62,
  all-four first success is 31 inline versus 37 Workspace; bare 31 vs 32.
  On the other 66, bare is 13 vs 5. These selected strata do not establish
  mediation. Across all 128, nine are uniquely stable in Workspace,
  sixteen uniquely stable inline, 28 in both and 75 in neither.
- All eight correct starts with extra text are Workspace B, upper first
  (five fish, three moon). With train lines swapped at fixed facts (D)
  five become bare and three start with a wrong word; this is not eight
  stopping repairs. There are four capped replies inline and five in
  Workspace, all composed. First-step ties: 19 and 25 respectively across
  all tasks. None filtered. The train-only contrast changes 75/256 direct
  Workspace replies; 40 are correct-to-correct changes of case only,
  31 change bare correctness and four remain wrong.

**Scope.** 32 exposed logs, 4 ID sets, 16 related edits. The 640
[pilot](../v27_station02_pilot01_20261219/README.md), 640 [fact
reversals](../v27_station02_fact01_20261220/README.md) and 1,280 new
replies give complete coverage of this order panel, not the full Station
grid. A, B and C+D are three sessions. Train-only comparisons span
sessions, names and destinations move together and the last train can
repeat the next label. Exact source/weight checks do not remove those
confounds. These data do not identify a circuit, establish semantic
growth, compare trained bodies or clear the old FT hold.

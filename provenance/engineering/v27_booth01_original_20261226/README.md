# Booth-01 · the second word accounts for the gain

26 December 2026 JST · Original Mistral-7B-Instruct-v0.3 · 0 updates

**On the same 2,048 questions asking for a word via a visitor, Workspace
gained 282 bare answers over inline.** It gained 285 on “second” and
lost three net on “first”. Only **8/128** Workspace cases solved the
entire 16-answer exchange (inline 0/128). None of the eight also passed
every constituent check on both routes. This is evidence for studying
which word wins, not evidence that the addressing problem is solved.

[Plan](PLAN.md) · [Inputs and hypotheses](../../../docs/v27/FT_READINESS_01.md)
· [Replay and dictionary](REPLAY.md) · [Terminal](FINISHED.json)
· [Counts](SCORES.json) · [Matching](CONTRASTS.json) · [Exchanges](EXCHANGE.json)
· [Position breakdown](POSITION.json) · [Literal decisions](DECISIONS.jsonl)

**Scope.** Development only. One unchanged body, two input paths:
record in the prompt (I) vs separate record through native cut 4 (W).
These are not two trained arms. Format, positions and pre-join access
also differ. No forced start, vocabulary restriction, judge, substitution,
training, retry or checkpoint. Prior B remains on hold, C/D closed.
**Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.**

## What was measured

Two visitor names point to two booths, each with two distinct words.
For each of 512 displays ask two lookup questions (person → booth),
four direct questions (booth + ordinal → word) and four composed
questions (person + ordinal → word). Each answer starts fresh. The
record can change by one word or by reassigning both people **without
changing the question or the facts**. These are repeated, correlated
displays in just two vocabulary groups, not 512 independent tasks.

The [readback](READBACK.json) covers all **5,120 + 5,120** free answers;
0 missing, 0 invalid. Bare means the requested word alone, in one of two
allowed cases, then EOS. No trimming. “First” is the first free ID in
either case, even if the answer continues. “Printed” is exact text at
EOS; here its counts equal those for the printed ID then EOS, checked
separately. Gains / losses compare the same questions I → W.

| Question | n per route | First I → W | Bare I → W | Bare gains / losses | Printed I → W |
|---|---:|---:|---:|---:|---:|
| Lookup | 1,024 | 1,024 → 953 | 1,024 → 777 | 0 / 247 | 1,024 → 777 |
| Direct | 2,048 | 1,808 → 1,794 | 1,808 → 1,794 | 99 / 113 | 1,716 → 1,638 |
| Composed | 2,048 | 1,349 → 1,666 | 1,349 → 1,631 | 380 / 98 | 1,325 → 1,604 |

The composed net is not a uniform accuracy shift. Both routes were
right on 1,251 and wrong on 319. Of 380 bare gains, 206 replaced a
sibling start and 174 replaced a start outside the four words. Of 98
losses, 70 were sibling starts and 28 were continuations after a correct
first ID. On the 2,019 questions with a unique first winner on both
routes, bare was 1,333 → 1,609 (+371 / −95). No ties were removed from
the primary counts.

## Does the answer survive an edit and a reassignment?

The primary unit is the **eight** composed answers around one word edit:
both changed targets and six unchanged answers. The exchange diagnostic
requires the full eight again with the opposite assignment. The rows
below regroup the same [edit cells](EDIT_CELLS.jsonl). They do not add n.

| Bare requirement | n | Inline | Workspace | Gained | Lost | Both | Neither |
|---|---:|---:|---:|---:|---:|---:|---:|
| Composed: both changed targets | 256 | 156 | 171 | 41 | 26 | 130 | 59 |
| Composed: all six protected | 256 | 54 | 104 | 69 | 19 | 35 | 133 |
| **Composed: all eight** | **256** | **37** | **73** | **50** | **14** | **23** | **169** |
| **Composed: both assignments, all 16** | **128** | **0** | **8** | **8** | **0** | **0** | **120** |
| Direct: all eight | 256 | 105 | 115 | 43 | 33 | 72 | 108 |
| Direct: both assignments, all 16 | 128 | 30 | 37 | 18 | 11 | 19 | 80 |

First-ID-only composed totals were 37 → 87 and 0 → 11. Requiring
printed case and EOS gave 36 → 67 and 0 → 7. A deterministic same-row
rule without reading booth letters gets **128/256 but 0/128** on these
requirements. This counterexample is not a probabilistic baseline.

- Under assignment A then B, inline had 17 A-only, 20 B-only, 0 both
  and 91 neither. Workspace had 33 A-only, 24 B-only, 8 both and 63
  neither. The eight are split 6/64 and 2/64 by vocabulary group.
- Only five of the 50 gains repaired the changed pair while all six
  protected answers stayed right on **both** routes. One of the 14
  losses was the reverse. The opposite eight-answer set failed on both
  routes for **each** of these six cases. See `protected_gains` and
  `protected_losses` under `joins.composed.bare` in the matched table.
- The [fixed stratum](STRATUM.jsonl) requires every lookup and direct
  answer on both sides of an edit on both routes (24 checks). Just
  34/256 qualify: joint bare 4 → 13 (+9 / −0); the other 222 give
  33 → 60 (+41 / −14). Only **9/128** qualify under **both** assignments:
  joint 16-answer success 0 → 0. The remaining 119 give 0 → 8. Keep the
  34 fixed before any new body, and the full census alongside.

## Which first decision changed?

The pooled sibling error count barely conveys the trade. Composed
starts on the wrong word of the right booth fell 381 → 349, but
**rose 82 → 205 on first-word questions** and fell 299 → 144 on
second-word questions. No first winner was one of the other booth's
two words on either route. That observation does not reveal which
intermediate state was used.

| Composed, per 1,024 | First correct I → W | Sibling I → W | Outside I → W | Correct then continued I → W | Bare I → W | Bare gains / losses |
|---|---:|---:|---:|---:|---:|---:|
| First word | 757 → 789 | 82 → 205 | 185 → 30 | 0 → 35 | 757 → 754 | 68 / 71 |
| Second word | 592 → 877 | 299 → 144 | 133 → 3 | 0 → 0 | 592 → 877 | 312 / 27 |

Both vocabulary groups show the second-word gain (323 → 466 and
269 → 411, each /512), but the first-word net changes sign (370 → 373
and 387 → 381). Direct first-word answers were 885 → 874 and second-word
923 → 920, each /1,024. Direct misses all started on the same row's
other word.

### Layout matters more than the pooled count suggests

Each cell has 256 composed questions. “Name” is the queried visitor's
position among the two assignments, “fact” the position of their actual
booth among the two word rows. Each right-hand cell holds the lookup
and matching direct word bare-correct on both routes for that one
question. The denominators vary; this is **not** the 24-control stratum.

| Name | Fact | Asked | First I → W | Bare I → W | Gained / lost | Bare with shared controls I → W (n) |
|---|---|---|---:|---:|---:|---:|
| Upper | Upper | First | 246 → 245 | 246 → 230 | 8 / 24 | 117 → 112 (117) |
| Upper | Upper | Second | 184 → 255 | 184 → 255 | 71 / 0 | 94 → 127 (128) |
| Upper | Lower | First | 253 → 251 | 253 → 238 | 2 / 17 | 125 → 123 (125) |
| Upper | Lower | Second | 93 → 136 | 93 → 136 | 58 / 15 | 49 → 69 (110) |
| Lower | Upper | First | 28 → 80 | 28 → 73 | 47 / 2 | 25 → 65 (160) |
| Lower | Upper | Second | 122 → 253 | 122 → 253 | 131 / 0 | 119 → 235 (235) |
| Lower | Lower | First | 230 → 213 | 230 → 213 | 11 / 28 | 205 → 191 (208) |
| Lower | Lower | Second | 193 → 233 | 193 → 233 | 52 / 12 | 155 → 175 (177) |

**Post hoc, from the [position cross-check](position.py):** every
outside start in the composed questions occurred with a lower name
and upper fact. Inline began with the actual queried name 153 times
and the assigned letter 165 times. Workspace began with that letter
33 times and the name zero times. Of 185 such inline starts on “first”,
Workspace selected the sibling 104 times, the target 51 times and a
letter 30 times. Of 133 on “second”, the counts were 0, 130 and 3.
Thus leaving the name or letter behind is different from resolving
the ordinal. These are classifications of the native first ID, not
inferences that the model planned a particular answer.

Within the 1,260 questions with both shared controls, bare was
889 → 1,097 (+243 / −35): first 472 → 491 of 610, second 417 → 606 of
650. These strata depend on observed answers, not randomized assignment.
Demanding one question survive all four visitor-order × fact-order
presentations gave composed 89 → 204 of 512 (+128 / −13), but direct
365 → 343 (+31 / −53). No single layout stands in for the whole test.

### Paired ordinals, margins and unrestricted choices

On the same display for the same visitor, the number answering both
ordinals correctly rose **455 → 620 / 1,024** bare (455 → 645 first ID).
The median of the *weaker* signed target-vs-sibling margins rose
0.375 → 1.397; both margins were positive in 538 → 665 pairs.
Of those, 83 → 22 still missed at least one first ID. The two questions
picked the identical first ID 488 → 346 times. Direct pairs moved
784 → 770 bare, with median weaker margin 3.934 → 2.972.
See [each pair](ORDINALS.jsonl), including both mass values.

On all composed **individual questions**, median target-vs-sibling
margin fell 6.580 → 5.374 and median addressed-row probability fell
0.999126 → 0.998188 even as accuracy rose. Positive margin without a
first-token win occurred 213 → 25 times. The best target spelling
strictly beat the best outside ID 1,607 → 1,945 times. Median printed
minus alternate case gap was 5.500 → 6.375. A two-word comparison does
not determine a full-vocabulary winner; a median need not track the
weaker of two questions.

### One reassigned question is easier than the 16-answer test

With the question and facts fixed, exchange the two assignment letters.
Each row requires the same question bare-correct on **both** endpoints;
for direct questions the correct word stays fixed. The counts compare
routes; they are not differences between the two assignments.

| Both endpoints right | n | Inline | Workspace |
|---|---:|---:|---:|
| Lookup | 512 | 512 | 384 |
| Direct | 1,024 | 840 | 816 |
| Composed | 1,024 | 426 | 651 |
| Composed, shared controls at both ends | 523 | 239 | 391 |

The first composed ID changed on **every** exchange on both routes.
That alone would overstate success. The 651 vs 426 bare score reflects
275 gains and 50 losses. Orienting each edge from name and fact on
matching rows to opposite rows, bare changed 853 → 496 inline and
931 → 700 on Workspace. On the 523 exchanges with both constituent
questions right on each endpoint and route, 164 were gained and 12
lost. Requiring just the first IDs gives 239 → 404. Among these 523,
a target start on the aligned side and an outside start on the crossed
side occurred 178 → 18 times; target to sibling rose 59 → 90. See the
[secondary scope](SECONDARY.md). A diagnostic subset cannot replace
the original 128 exchange pairs.

## Stopping and the cost of the lookup

No initial EOS. Immediate EOS after the actual first ID occurred
1,024 → 777 / 1,024 for lookup, 2,046 → 2,048 / 2,048 for direct,
and 1,865 → 1,995 / 2,048 for composed. Among 953 correct Workspace
lookup starts, 176 continued (170 eventually stopped, six reached
the cap). The other 71 lookup losses started outside the two letters,
68 with `The`. For composed, 35 of 1,666 correct Workspace starts
continued (32 eventually stopped, three capped), all on “first”.
Among 1,279 composed questions starting correctly on both routes,
28 lost bare success. No inline target start lost bare success.

Post hoc: **all 247** Workspace lookup misses occurred on the upper
name. Alice and Henry each had 128/128 upper bare hits, David 9/128
(118 correct starts), Lucy 0/128 (67 correct starts). All four had
128/128 on the lower line. This is a name-by-position pattern in two
frames, not a general property of names or people. In particular, it
does not occur in the same position as the outside composed starts.

Across 26,332 generated IDs including EOS, inline used 12,324 and
Workspace 14,008. By family: lookup 2,048 → 5,152, direct 4,129 → 4,096,
composed 6,147 → 4,760. Of 10,240 replies, 10,160 reached EOS and 80
hit 24 IDs: inline 0 / 1 / 29 and Workspace 47 / 0 / 3 respectively.
Each cap is an observed non-bare result; eventual stop is unknown.
There were 82 tied first maxima and 160 tied steps overall.

## Four literal checks

Keys are the nine [factor bits](REPLAY.md) in display order. The
lookup and corresponding direct controls are bare-correct for these
individual questions on both assignments and both routes. Each displayed
first winner is unique. Cases were picked after scoring to illustrate
contrasts, not as an independent validation set.

| Key · visitor · ordinal | Required | Inline | Workspace |
|---|---|---|---|
| `010000010` · Alice · second | `star` | `book` | `star` |
| `011111110` · Alice · first | `gold` | `gold` | `bird` |
| `110100000` · Henry · first | `lake` | `lake` | `lake (Booth P's first word is lake)` |
| `100101001` · Lucy · first | `Salt` | `Lucy` | `P` |

For Alice in the first example, J has `bird, gold` and K has `book, star`.
Both answer `gold` when Alice is assigned J. With Alice assigned K,
her second-word margin is −0.115 inline and +1.881 on Workspace, with
row mass 0.997 and 0.984. In the last example Lucy is assigned P,
whose first word is `Salt`. Even a +0.999 margin on Workspace does not
beat the letter `P`; row mass is only 0.513. The first case changes
which **word** wins, the last which **name or booth label** wins.

## Decision for V27

**Mixed baseline. Keep X2 as the one candidate, not a launch.** This
new development instrument is informative despite the weak lookup
surface. The exchanged cases are not at ceiling, and the composed
difference survives some, not all, constituent controls. The aligned
and crossed counts do not justify calling this general reasoning,
locating a layer, or claiming that adding X works.

1. A useful next comparison should repair the first word on lower-name,
   upper-fact displays while preserving the second word on exactly the
   same display. Track sibling starts, visitor/letter starts, weaker
   margin and both-ordinal bare success together. Keep the other three
   layouts and both vocabularies. Do not train on this panel.
2. Distinguish learning the letter, emitting **only** the letter and
   selecting the word. For instance, a shorter answer on upper David
   or Lucy alone is not evidence of better composition. Preserve lookup
   and direct losses, the six protected answers, the opposite assignment,
   and the fixed stratum. Do not select a new denominator after training.
3. If separately authorized, compare X2-W to X2-I at **each fixed
   evaluation route**, against this same original on compatible keys;
   report the interaction and both changes from original. A matched
   no-X arm is needed to attribute an effect to adding X itself. None
   was run. Follow the existing [engineering and retention requirements](../../../docs/v27/FT_READINESS_01.md#matched-full-parameter-candidate-not-a-launch-manifest)
   before any qualification. No new threshold, release or general
   non-regression claim follows from this experiment.

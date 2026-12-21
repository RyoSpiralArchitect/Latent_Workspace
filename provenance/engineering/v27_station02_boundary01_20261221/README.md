# Station-02 BOUNDARY01 · Moving one blank line

**21 December 2026 · original Mistral-7B-Instruct-v0.3 only · exposed development panel.**
[Plan](PLAN.md) · [Native answers](READING.md) · [Pairs](PAIRS.tsv) ·
[Scores](SCORES.json) · [Controls](CONTROLS.json) · [Record pairs](RECORDS.json) ·
[Replay](REPLAY.md) · [Implications for X2](NEXT.md)

**The upper first word improved even when the distance to its repeated
letter did not change.** Workspace gained 7/128 when the letter was in
the first train line and 6/128 when it was in the second. The penalty for
the second line remained. The two settings each returned the right bare
word 839/1,024 times overall, but **31 answers were repaired and 31
were lost**. These are paired observations on the same weights, not
a trained-model comparison or a proposed prompt fix.

## The comparison

We moved one LF (token 781) from **between the trains (A)** to **before
the facts (B)**. Both are one token longer than the earlier panel; every
observation here is new. Each pair preserves the tokens, total length,
fact and query offsets, and answer. The second train moves one token
earlier. The layout and grouping of the trains also change. This is not
a pure distance intervention.

The 32 logs contain 16 before/after edits in four ID families. The
128 direct questions × two fact orders × four prefixes × two routes ×
two gap positions give **4,096/4,096** native replies, 2,048 A/B pairs,
zero missing, zero retries. These related rows are not independent
samples. No composed question was scored. Both routes use the same
original model, either with the record in the prompt or through native
Workspace at cut 4. [Execution and checks](REPLAY.md).

Read **ND** as the physical positions of the original train **number**
serving the requested platform and the requested **destination letter**:
0 first, 1 second. Their pairing can change. **Site** is a separate
two-bit address: printed fact row and requested slot. At D=0 the train
letter to fact letter distance stays at 17 tokens above and 25 below.
At D=1 it goes from 4 to 5 above and from 12 to 13 below.

**First** counts either candidate spelling at the first token; **bare**
requires the entire answer to be that word, lowercase or title case,
with EOS. **Literal** requires the canonical lowercase token followed
by EOS. P(target) sums both forms over the full 32,768-token softmax.
F compares the best logit of each word across the two forms. G is the
log ratio of the two pooled masses. The competitor is the other word
on the same line. Neither margin restricts decoding to those words.

## Upper first: the planned contrast

Each cell contains the same 64 platform-in-log instances per route.
Changes are B minus A. Parentheses show bare gains/losses, not net counts.

| ND | Workspace bare A→B | Inline bare A→B | Workspace ΔP(target) | Workspace ΔG |
|---|---:|---:|---:|---:|
| 00 | 60→63 (+3/−0) | 64→63 (+0/−1) | +0.02226 | +0.82671 |
| 01 | 43→45 (+4/−2) | 50→47 (+0/−3) | +0.05820 | +1.09370 |
| 10 | 58→62 (+4/−0) | 62→63 (+2/−1) | +0.02721 | +0.86811 |
| 11 | 42→46 (+5/−1) | 55→53 (+1/−3) | +0.02729 | +0.74373 |

At fixed N, subtract the A→B change at D=0 from that at D=1.
The mean weights N equally. For rates the units below are percentage
points. All values use the same 64 observations, including ties.

| D interaction on upper first | Workspace N=0 | Workspace N=1 | Workspace mean | Inline mean | Workspace − inline |
|---|---:|---:|---:|---:|---:|
| First (pp) | −3.13 | −1.56 | −2.34 | −3.91 | +1.56 |
| Bare (pp) | −1.56 | 0.00 | −0.78 | −3.91 | +3.13 |
| Literal (pp) | −1.56 | +1.56 | 0.00 | +7.03 | −7.03 |
| P(target) | +0.03594 | +0.00009 | +0.01801 | −0.05017 | +0.06818 |
| P(neighbor) | −0.02621 | +0.01130 | −0.00746 | +0.04645 | −0.05391 |
| F | +0.29102 | −0.08301 | +0.10400 | +1.03064 | −0.92664 |
| G | +0.26698 | −0.12439 | +0.07130 | +1.07097 | −0.99967 |

Bare accuracy in Workspace was 118→125/128 at D=0 and 85→91/128 at
D=1. The deficit was 33, then 34. A positive route contrast does **not**
mean a selective rescue in Workspace: the inline differential was more
negative. Target mass did move, but the extra movement at D=1 was almost
absent at N=1 and the two G interactions have opposite signs. A simple
“one more token of distance fixes the second train” account is not
supported. This does not establish that distance is irrelevant.

The mean also hides heterogeneity. The bare D interaction on upper
first was positive for 8, negative for 8 and zero for 48 of the 64
Workspace items. Of the 16 with four distinct words, D=0 was 32→32/32
and D=1 was 21→23/32. Those already-perfect D=0 scores leave no room for
improvement. In the 50 with unique top tokens on **both routes in all
eight layouts**, D=0 was 91→97/100, D=1 70→77/100. Across all ND the
four ID families contributed +0, +6, +6 and +1 net correct out of 64
each. These subsets are checks, not replacement denominators.

## The words that changed

Counts per physical site are out of 256 per route and layout. Only the
two rightmost columns are restricted to lowercase. Keep changes in
sentence endings separate from identifying the word.

| Site | Workspace first | Workspace bare (gains/losses) | Inline bare (gains/losses) | Workspace literal | Inline literal |
|---|---:|---:|---:|---:|---:|
| Upper first | 205→216 | 203→216 (16/3) | 231→226 (3/8) | 134→152 | 205→214 |
| Upper second | 256→255 | 256→255 (0/1) | 252→251 (0/1) | 134→157 | 225→249 |
| Lower first | 251→231 | 251→231 (0/20) | 213→214 (1/0) | 92→81 | 134→187 |
| Lower second | 139→137 | 129→137 (15/7) | 199→205 (15/9) | 46→56 | 151→194 |
| **All /1,024** | **851→839** | **839→839 (31/31)** | **895→896 (19/18)** | **406→446** | **715→844** |

All 4,096 replies reached EOS; no caps. Inline first equals inline bare
here. Only 15 answers contained more than one non-EOS token: 14 in
Workspace A and one in inline B. There were 67 two-way native top ties
(Workspace 23→21, inline 18→5), none discarded. Text changed in 147/1,024
Workspace and 192/1,024 inline pairs. Among items bare-correct in both
conditions, literal gains/losses were 56/15 and 128/0 respectively.
The increase in literal accuracy is not evidence of better retrieval.

**Lower second is a particularly misleading aggregate.** Of 15 Workspace
bare repairs, 10 were `Tree.` → `Tree` with the right word already first.
There were only five newly correct starts against seven lost starts. At
D=1 the net bare improvement was +11, but only +1 at the first token;
D=0 lost three by both measures. Lower first, meanwhile, lost 2, 8, 2
and 8 bare answers across ND, with no repairs. Upper first had 15 newly
correct starts, four losses, and one repair that only removed an
explanation. One more right start with extra text in A became a wrong
word in B. The overall 20 first-token gains and 32 losses therefore
tell a different story from 31 bare gains and 31 losses.

### What happened on the same record?

With the same record, ask both ordinals of a platform. On the upper
line, both were right in 203→215/256 Workspace pairs (16 gains, 4
losses). All 16 first-word repairs kept the second right. On the lower
line, both were right in 124→112/256 (13 gains, 25 losses). Two more
second-word repairs lost the first. In total **327/512** pairs had both
words correct in either layout considered separately; 29 improved and
29 worsened. Inline: upper 227→221/256, lower 156→165/256.

For pooled margins, the mean weaker gap min(G₁,G₂) improved above
(4.250→4.738) and declined below (−0.430→−1.481). The lower mean cue
(G₁+G₂)/2 stayed positive (5.714→5.118); its mean preference for word
two (G₂−G₁)/2 went from −3.734 to −3.066. A positive cue pooled over
ordinals does not imply two usable answers.

**All 20 lower-first losses returned the second word of that same line.**
Each of those second words occurs at only one of the four word positions
in its record. Both first-step tops were unique on all 20 pairs. The
second question was correct in B in all 20 cases (18 already correct,
two shed the period). Repeating the second word on both questions went
from 3 to 25/256 on the lower line. On these 20 selected losses, inline
consistently returned the second word in 13 and consistently the first
in seven. They span only eight logs and three ID families (0/6/8/6 by
family); only three have four distinct words. This localizes the returned
string, not which representation or causal path produced it.

The additional [four-question analysis](RECORDS.json) uses hashes of
the exact A and B records. When querying the other platform, **both ND
bits reverse**. Grouping on equal query-relative ND instead would compare
different records. Each of the 256 pairs has four separately asked
questions. Counts below refer to changes in correctness, not text.

| Route / measure | No change | Gains only | Losses only | Both | All four right A→B | All four in both |
|---|---:|---:|---:|---:|---:|---:|
| Workspace bare | 199 | 26 | 26 | 5 | 89→93 | 71 |
| Workspace first | 207 | 17 | 29 | 3 | 100→93 | 80 |
| Inline bare or first | 220 | 18 | 17 | 1 | 141→148 | 132 |

Only **five** Workspace record pairs have a bare gain and loss together.
Three gained upper first and lost lower first; all three have `moon` at
both first slots. Two gained lower second and lost lower first, but in
both the second-word gain was punctuation only. Thus the zero aggregate
is mostly cancellation **between** records, not a fixed exchange on
each record. The count of complete records even changes direction
depending on whether we require just the first token or a bare answer.

### Stronger intersections

A slash separates A, B and their intersection. Each test requires every
prefix and both row placements; a platform requires both ordinals.
An edit or bystander must also be right before **and** after the edit.

| Unit | N | Workspace bare A / B / both | Inline bare A / B / both |
|---|---:|---:|---:|
| Question | 128 | 64 / 70 / 60 | 88 / 89 / 84 |
| Platform in a log | 64 | 8 / 11 / 6 | 26 / 28 / 24 |
| Edited slot | 16 | 6 / 6 / 6 | 10 / 10 / 9 |
| Unchanged slots | 48 | 15 / 17 / 14 | 22 / 24 / 21 |
| Of those: same-platform sibling | 16 | 2 / 4 / 2 | 6 / 5 / 5 |

On lower second, 25/64 Workspace items missed every prefix in A, 26/64
in B, 25/64 in both. Reprint those last 25 platforms above and **24/25**
are right on all eight combinations. None of this identifies an
invariant “second-word ability” or an independent test set.

## Inspect the actual replies

All three examples are flip 1, ND 01. Probabilities below use both
spellings at the first token. Examples were selected after scoring.

- [R, upper first](READING.md#s2110110010), target `tree`: Workspace
  `stone` → `tree` (0.403748→0.871983), inline `tree` → `stone`
  (0.759977→0.105315). Both still answered `stone` on the second question.
- [W, lower first](READING.md#s2311011010), target `fish`: Workspace
  `Fish` → `Moon` (0.971009→0.232475) while lower second stayed `Moon`.
  Inline `Fish` → `fish` is only a change of case.
- [W, lower pair](READING.md#s2311011101), targets `stone` and `tree`:
  Workspace `Stone` → `Tree` (0.627584→0.399889) and `Tree.` → `Tree`
  (0.996666→0.995362). One bare loss and one bare gain obscure the
  loss of the distinction between ordinals.

No training, checkpoint, judge, promotion or changed threshold.
**Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.**

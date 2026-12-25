# Single-owner diagnostic: look at the slot before training the reader

**64/64 original-inline replies, one attempt, 4 source groups.** In the current-revision
questions the exact answer followed the numeric edit in both groups and both layouts.
On the shared-color question all five strict misses were an initial capital, not
another color. The four replies that actually named a different color were all
to **direct card-position questions**, not to either composed question.

[All 64 questions, golds and literal replies](LITERAL_PANEL.md) ·
[Preregistered interpretation](README.md) · [Frozen census and joins](REPORT.json) ·
[Raw generated IDs](furnace/ROWS.jsonl) · [Terminal](furnace/FINISHED.json).

## Registered readout

| Family / role | Exact at EOS | Wrong lowercase palette | Other bare word at EOS | Other EOS text | Length / invalid / missing |
| --- | ---: | ---: | ---: | ---: | ---: |
| Revisions: explicitly addressed | 10/16 | 0 | 2 | 4 | 0 / 0 / 0 |
| Revisions: current code | 8/8 | 0 | 0 | 0 | 0 / 0 / 0 |
| Two cards: explicitly addressed | 19/32 | 3 | 8 | 2 | 0 / 0 / 0 |
| Two cards: shared color | 3/8 | 0 | 5 | 0 | 0 / 0 / 0 |
| Total | **40/64** | **3** | **15** | **6** | **0 / 0 / 0** |

One unit is the **same record, world and layout** with all its direct questions and
its one composed question. There are eight units per family, not eight independent
source groups. Each cell below includes every planned unit; none were unavailable.

| Strict status on a unit | Revisions | Two cards |
| --- | ---: | ---: |
| All direct exact; composed exact | 4/8 | 0/8 |
| All direct exact; composed not exact | 0/8 | 1/8 |
| At least one direct miss; composed exact | 4/8 | 3/8 |
| At least one direct miss; composed not exact | 0/8 | 4/8 |

For each group/layout the edit changes the correct color. Both composed
endpoints were exact on 4/4 revision edit pairs and 1/4 card edit pairs.
All direct controls at both endpoints were exact on 2/4 revision pairs
(layout 1 of each group) and **0/4** card pairs. In the single card unit where
all direct controls were exact (`int-1.w1.l1`), the composed reply was `Blue`
for `blue`. The contrast does not identify a composition-specific failure.

## What the words add without changing any score

Of the 24 strict misses, 14 were just the target color with an initial capital
and six were sentences naming only the target color. Four named the wrong
color: three are in the wrong-lowercase-palette column, **one is `Red` for
`blue`**, formally an other bare word. Thus neither "any single word is a
color-selection failure" nor "any capitalization is harmless" fits these
responses. These are after-the-fact descriptions of the actual strings, not
an alternative accuracy score.

For example, on `rev-1.w0.l0`, asking for revision 3 gave
`The code for revision 3 of Nellor is "red".`; asking for revision 8 gave
`Blue`. On the same record, “What is Nellor's current code?” gave exactly
`blue`. The direct prompts need not be easier to answer in the required format.
For intersections the five nonexact composed replies were `Red` twice,
`Blue` twice and `Black` once; every one was the initial-cap form of its gold.

Here is the entire set of wrong-color replies, alongside the same question
after **only the order of the two card lines** changes. Card-internal slot
order and gold are identical across the two columns.

| Group / world | Direct address | Gold | Permit line first (layout 0) | Current-pass line first (layout 1) |
| --- | --- | --- | --- | --- |
| Tavrin / 1 | permit, second | `blue` | `Red` | `blue` |
| Ostel / 0 | permit, second | `red` | `green` | `red` |
| Ostel / 0 | current pass, first | `black` | `green` | `Black` |
| Ostel / 1 | permit, second | `black` | `blue` | `black` |

All four wrong colors were the **other slot on the requested card**. On these
four matched questions, reversing card-line order produced the target-color
word in each case; the `Black` reply still fails exact match. The card direct
totals by layout were 7/16 versus 12/16 strict exact. These are paired
observations on two card groups, not a general first-line bias or proof of a
specific attention/reader circuit.

## Next discriminating test, not a training decision

1. Keep the original body and the same strict readout. On fresh one-person
   cards, vary **card-line order and within-card slot order independently**
   while holding the question, word multiset and card membership fixed.
   Swapping the queried card's slots must change the addressed answer;
   swapping the other card's slots should leave it stable. Freeze those
   changed/stable pairs and the neighbor-color labels before generation.
   Track exactness, initial case, prose and actual neighbor substitutions
   separately, with no retrospective credit. This tests a concrete readout
   weakness without adding a loss for an unobserved composition error.
2. If address tracking holds, add a second owner on a new matched panel, with
   a non-target repeat so global color frequency cannot solve every shared-color
   question. Retain single-owner controls; use revision edits as a positive
   control. Today's two-card intersection is also its only repeated color.
   Neither its success nor a raw subtraction from the old two-person score
   establishes binding or an internal implementation.

## Execution boundary

The acquisition source was `c04985427880cc4c3fac08d503c4ef92c33bc828`,
with [664 sealed files](preflight/PREIMPORT.json). Both local and
[GPU-hidden Furnace tests](preflight/CPU.log) passed 52/52, and the
[tokenizer preflight](preflight/TOKENIZER_ONLY.log) matched all 64 actual
chat inputs. Local replay reproduced all 208 token steps and their allocator
checks, 275 runtime guards, unchanged [before/after original tensor hash](furnace/BODY.json),
and the terminal SHA-256 independently obtained from Furnace:
`a9e46da338cdf88b4386e688df20797c61e775985073ee6d36789a48c888c21a`.
Minima across runtime guard samples: 17.04 GiB free GPU, 117.58 GiB
available host memory, 50.54 GiB disk. No cache or weight was deleted.

No Workspace, training, judge, retry or held-back D access. The historical
A result is unchanged; B remains on hold. **Old gate: FAIL; winner: none;
non-regression: NOT_ESTABLISHED.** This does not qualify V27 or a release.

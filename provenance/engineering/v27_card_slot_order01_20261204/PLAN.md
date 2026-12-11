# Card-slot order 01: prospective original-inline diagnostic

The previous [single-owner diagnostic](../v27_single_inline01_20261204/RESULTS.md)
found four wrong-color replies to explicit card addresses. All four named the
other slot on the requested card. Reversing the order of the two card lines
eliminated those four wrong-color words, but did not independently reverse
slots. This study tests that distinction on **new** records. No old score changes.

## What varies, and what must not

Four new owners each have one permit and one current pass. Each card contains
two distinct colors. The two cards share one color; across groups every palette
word is shared once and absent once. Cross **three independent binary switches**:
which card line is printed first, the permit's internal order, and the pass's
internal order. Ask all four direct addresses on each record: first/second
code on the permit/pass. No revision or composition prompts; no second owner,
prompt variants, examples, free-text judge or Workspace.

Four source groups × eight orders × four addresses = **128 unique replies** on
32 records. Freeze full input/target IDs, all four role labels (target, same-card
neighbor, other-card-only, absent color), and the 192 edge IDs **before outputs**.
Each edge keeps the literal question and both card memberships fixed. The
complete token-ID multisets must match across endpoints, not just the printed
colors. Every reply belongs to exactly one pair per contrast:

| Contrast (bit 0 → 1) | Only change | What happens to gold? | Pairs |
| --- | --- | --- | ---: |
| Queried-card swap | Reverse the two slots of the named card | Target and neighbor trade places | 64 |
| Other-card swap | Reverse only the unqueried card | Target and neighbor stay fixed | 64 |
| Card-line swap | Permit-first becomes pass-first | Target and neighbor stay fixed | 64 |

These are repeated measurements on four authored groups, not 192 independent
trials. Do not subtract accuracy from the older bank or infer an anatomical
reader defect. The engine is the pinned original Mistral-7B-Instruct-v0.3,
fresh full-prefix greedy per cell, empty memory, EOS 2, cap 24, seed 47,
no update, retry, resumed cell or checkpoint. The resource floors and pre/post
body digest are unchanged. Never read or dispatch the reserved D panel.

## Readout fixed before acquisition

1. **Primary:** exact decoded lowercase target at EOS. Decode the suffix,
   dropping only terminal EOS. No stripping, case folding or prose extraction
   for credit. Keep wrong lowercase palette, other bare word, other EOS string,
   length, invalid and missing distinct for every planned slot.
2. **Descriptive color and surface form are separate.** Map *only* exact
   lowercase or exactly initial-cap palette words, at EOS, to the four
   prelisted record roles. Sentence/other-format, other word, cap, invalid and
   missing stay outside that bare-color view. Count cases and formatting
   separately. Disclose whether a neighbor is also present on the other card;
   a label match is not proof of which text was read. Never count a color
   mentioned in prose as a correct answer. Keep the literal outputs available.
3. **Matched edges:** report both-endpoint strict exact on all 64 per contrast.
   Separately report target-word at both endpoints (lower/initial-cap only),
   neighbor at both, target→neighbor and neighbor→target. Within pairs with
   two identifiable bare colors, report same vs different word: on a queried
   swap a *correct* change must track both golds, and on a stable control a
   constant *wrong* color is not success. Report unavailable/non-color pairs,
   full transition tables and group/card/slot/line-order breakdowns. Keep
   all 128 denominator slots after a partial failure.

If changed endpoints track the target while both stable edits preserve it,
plan a separately funded second-owner add-back. If irrelevant swaps change
the chosen color or the model follows the neighbor, first separate ordinal
addressing from card selection on a fresh version. If strict misses mainly
reflect case/prose but bare colors track, examine output format separately.
Mixed outcomes remain mixed: no pass threshold, automatic FT, B or release.
Historical FAIL, winner: none, non-regression: NOT_ESTABLISHED remain unchanged.

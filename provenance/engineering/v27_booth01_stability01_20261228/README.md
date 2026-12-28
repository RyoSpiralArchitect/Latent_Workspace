# Which answers did the edit leave intact?

**28 December 2026 · exploratory recount of [Booth-01 Pair-01](../v27_booth01_pair01_20261228/README.md).**
Both models **read through Workspace**. I learned the X2 examples inline;
W learned them through Workspace. These are the same 256 edits, not a
replication. No new generations, threshold, model choice or training.

## The improvement moves when we change what counts

Each edit has one changed word, its neighbor at the same booth, and
two words at the other booth. Ask all four visitor questions before and
after. For a unit to pass, **all eight** answers must pass. A first hit
requires a permitted spelling at token one; a bare hit also requires
the word alone and EOS. Gains and losses are paired, not net differences.

| Units | n | I → W bare | + / − | I → W first | + / − |
|---|---:|---:|---:|---:|---:|
| All | 256 | 106 → 116 | 11 / 1 | 112 → 117 | 6 / 1 |
| Both already get the edited word right before and after (bare) | 198 | 106 → 115 | 10 / 1 | 112 → 116 | 5 / 1 |
| All, unique first maxima throughout both bodies | 236 | 103 → 110 | 7 / 0 | 109 → 111 | 2 / 0 |
| Both restrictions | 184 | 103 → 110 | 7 / 0 | 109 → 111 | 2 / 0 |

The last three rows are **post-outcome selections**, not balanced
treatment groups. The strict screen excludes the entire unit if *any*
of its 16 first vectors has a tie, even on an unrelated correct answer.
It says nothing about ties at later tokens. Keep the native tie rule and
the first row as the original observation.

In the second row, five gains needed a different first word and five
only changed `Book.` to `Book`. The one loss was `Salt` to `Lake`.
One gain repaired **both** the neighbor and the other booth. Count it
once. The remaining gain outside this row changed the edited word
(`Gold` to `Bird`). [Every transition](SUMMARY.json) gives the base
factors, edit side, question, answer key, text and ties. See also the
[opposite assignments](../v27_booth01_pair01_20261228/RESIDUAL.json).

## Do unchanged questions become insensitive to the edit?

There are three protected questions per edit. Below, count each once
and require it right on **both** versions for a hit. A switch compares
the two versions **within** the named model. Equal wrong first IDs
are not successes. Different IDs can also be two permitted spellings.

| Scope | n | Both bare I → W | Both first | Same wrong first ID | ID switches | Text switches |
|---|---:|---:|---:|---:|---:|---:|
| All protected | 768 | 635 → 650 | 642 → 651 | 54 → 54 | 72 → 63 | 78 → 64 |
| Both edited hits | 594 | 484 → 498 | 490 → 499 | 42 → 41 | 62 → 54 | 68 → 55 |
| Of those: neighbor | 198 | 154 → 157 | 154 → 157 | 0 → 0 | 44 → 41 | 44 → 41 |
| Of those: other booth | 396 | 330 → 341 | 336 → 342 | 42 → 41 | 18 → 13 | 24 → 14 |

Example `101101100`: Henry's second word changes from `lake` to
`glass`; I and W follow it. Lucy still needs `hat`. I answers `hat`
then `cloud`, W answers `hat` twice. For Lucy the requested vs adjacent
word gap is +0.810 → −0.002 in I and +1.284 → +0.567 in W. Both gaps
move. Neither answer alone tells us where that movement originated.

Across all 768 protected questions the **mean absolute change** of
that gap is 1.549 → 1.586, median 1.002 → 1.010. On the 594 it is
1.441 → 1.483 (mean). This is a difference of two log-sum-exp scores
over spelling variants, **not** the greedy top-two gap. For the
neighbor the competitor itself changes, so this is not a fixed-axis
measure of spill. At the other booth the two word identities stay
fixed. Fewer switches do not show globally weaker propagation. No
internal states were observed here; starting margins and stopping are
alternative explanations. Records overlap, and only one fit per path
was run. Historical **FAIL / winner: none / non_regression: NOT_ESTABLISHED**.

## Reproduce from the published decisions

From this directory, `python3 stability.py` checks the pinned
[CROSSCHECK](../v27_booth01_pair01_20261228/CROSSCHECK.json) and its I/W
decision digests, requires the full shared panel, and compares the
recount byte for byte to [SUMMARY.json](SUMMARY.json). Use Python 3.11+
and `--print` to inspect it. `python3 -m pytest -q test_stability.py`
covers malformed panels and the distinction between a constant error
and a correct answer. This trusts the existing first-vector audit; see
[the original replay boundary](../v27_booth01_pair01_20261228/REPLAY.md)
for what requires separately retained raw artifacts.

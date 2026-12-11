# V27 binding: can a reader update one answer without changing its neighbour?

**Input design and offline checks only.** The 16 primary groups and four separate
calibration groups are fixed before building the proposed 32 training groups.
No model answered these questions. This is an exposed development bank, not a
training source, a release holdout or a launch manifest.

## Two ways to bind an answer

Each example contains two equally answerable questions about the **same full record**.
Swap two values on one subject's evidence. The right answers should go a→b for
that subject and c→c for the other. The latter must name a known value; refusing
to answer is wrong. Only the instruction, question and (route-dependent) record
reach the model. The side, role, ordering bits, gold, group and split stay outside.

| Family | Example on the two record sides | Two independent changes to presentation (within every group) |
| --- | --- | --- |
| [Revisions](revisions.py) | Ash uses log J. Its revision 3 changes red→blue as revision 1 swaps blue→red. Elm's latest revision still says green. Select the largest revision number **in the named log**, not the last code in the text. | Reverse the two subject→log assignments; independently reverse the display order of the four revision statements. The latter moves several facts together, not four independent position interventions. |
| [Intersections](intersections.py) | Iris's permit allows green/blue and her current pass changes green/black→blue/black. Her spare absorbs the displaced code. Otto's permit and current pass still intersect at red. | Reverse the two permits; independently reverse the order of the two subjects' pass blocks. Current/spare order inside a block is not a third crossed factor. |

The facts are English and the four output words are shared. These are distinct
predicates, **not** independent language domains. Revisions is close to the
training worksheet's named lookup, with an added version choice; matching the
same word across two lists is a legitimate solution to intersections. Success
would not distinguish internal algorithms. Conversely a failure on revisions
alone could be number selection, not necessarily a reader deficit.

## What was fixed and checked

- [Primary inputs](PRIMARY.jsonl): 2 families × 8 groups × 2 record sides × 2
  questions × 2 source orders × 2 evidence orders = **256 cells**. There are
  **16 source groups**, not 256 independent observations. Both questions see
  the identical record within a side/layout. Questions do not change across
  sides/layouts. The two sides have identical word and punctuation multisets
  (not necessarily identical ordered token streams). Within each family's
  side × question role, each code is correct in 8/32 cells.
- [Calibration inputs](CALIBRATION.jsonl): 2 separately named groups per family,
  **64 cells**, with no group ID, literal question or record shared with primary.
  Calibration uses the same predicates/templates; it can establish elicitation,
  not transfer to another family. Keep these generators and their groups,
  aliases and paraphrases out of the planned training bank and release reserve.
- [Input receipt](PREFLIGHT.json): two literal parsers reconstruct every label.
  The pinned Mistral tokenizer gives red/blue/green/black as 3528/5813/6112/3455;
  both actual chat boundaries give the same one-word target plus EOS (2).
  In primary, Workspace memory is 57–74 tokens and the largest inline prompt
  has 109; all views fit their bounds with a further 24 tokens for decoding.
  The JSONL carries the exact literals and separate SHA-256s of the inline
  query, Workspace query and Workspace memory ID lists. Never truncate to fit.

## A shortcut that passes 75% of individual answers

These are [deterministic checks of the score](CONTROLS.json), **not predictions
from base or FT**. The first three strategies use the authored keys deliberately.

| Strategy, on the 256 primary cells | Edited exact /128 | Stable exact /128 | Groups with both on every layout /16 |
| --- | ---: | ---: | ---: |
| Return the gold for the requested subject and record side | 128 | 128 | 16 |
| Always return the requested subject's **pre-edit** answer | 64 | 128 | 0 |
| Always return the **edited subject's current** answer | 128 | 0 | 0 |
| Resolve the named subject; then use the last listed revision code / first code on that subject's current pass | 64 | 64 | 0 |

The third strategy captures the other subject in **128/128** stable replies.
On intersections the position strategy even passes the edited half of 4/8
groups and the stable half of a *different* 4/8; none solves both. With a
perfect lookup table for the questions but **no record**, the maximum on this
fixed panel is 192/256, because the stable gold repeats and one side of each
edit can be guessed. This is an in-sample ceiling, not an expected base score.

## How to read a future comparison

1. **First, calibrate the meter.** In a separately admitted, no-update run,
   decode pinned original **inline** on all 64 calibration cells (greedy,
   EOS or 24 new tokens). If a family never gets the two sides and both
   questions right together in any layout, its failures cannot motivate FT;
   return to its wording/operation using fresh calibration identities. A
   single successful layout is evidence of solvability, not a validated
   instrument; inspect whether it repeats across the two groups and orders.
   If inline is interpretable, compare the same original at the reference
   Workspace cut 4 on the same 64. Maximum **128 separate calibration replies**;
   no calibration reply counts toward the primary. Do not drop primary groups
   after seeing the calibration. A revision of the assay gets a new version.
2. **Choose one lever.** A reproducible edited/stable split between inline
   and Workspace across the two families supports preparing the matched
   [I/W training contrast](../../../docs/v27/BINDING_TRAINING_WORKSHEET.md).
   If both routes bind already, investigate the remaining spelling, stopping
   or missing-evidence failure instead. If both fail, or only one family
   separates routes, inspect the failing group and position control before
   spending on FT. A mixed result warrants a smaller test, not a permanent veto.
3. **Only after a separately admitted FT:** 3 bodies (original/I/W) × 2 read
   routes × 256 cells = **1,536 primary replies**. Compare W vs I on the
   *same* read route; separately show each vs original, per family and
   layout. Keep the raw generated IDs/text, stop, cell key, body and route
   receipts. Score the decoded continuation excluding terminal EOS, with no
   trimming or answer extraction. Meaningful but non-exact strings stay
   available for case reading. A recorded cap is observed but not exact;
   invalid or missing receipts stay in the census and never create a paired
   gain/loss. If strict all-layout counts hit the floor, retain the zeros
   and report the planned per-layout edited/stable results and captures.

The [scorer](scoring.py) computes endpoints; it does not verify a future
dispatcher, authenticate a model or prove route provenance. A future runner
must bind the complete split digest, both read routes, exact checkpoint and
generation settings before joining outputs. The bank says nothing yet about
general non-regression, natural writing or long-name copy. The old FAIL,
winner: none, and untouched v1.0 reserve are unchanged.

Offline replay with a local copy of the pinned tokenizer:

```sh
python provenance/engineering/v27_binding_dev_bank_20261204/prepare.py --tokenizer /path/to/tokenizer.json verify
python -m pytest -q tests/test_v27_binding_development.py
```

# V27: decide whether binding supervision is the next FT experiment

**Pre-acquisition design. No run or FT is admitted by this note.** The intervention
we could justify is narrow: give identical gold supervision inline (I) or through
Workspace (W), with the original body, fixed cut, banks, optimizer and dose in
the [training worksheet](BINDING_TRAINING_WORKSHEET.md). Before buying that
comparison we need a solvable task and a *repeatable error on a named subject*.
Getting the code right does not tell us which fact the reader used.

## What the frozen bank can and cannot decide

The [original bank](../../provenance/engineering/v27_binding_dev_bank_20261204/README.md)
remains the exact-response development measure. Each family has eight primary
groups and two separate calibration groups. Layout variants of the same group
are not independent. Post-hoc rules on the printable inputs reveal a stronger
limitation than the 75% pre-edit baseline:

| Family | Rule that omits evidence the question ostensibly needs | Old calibration | Old primary |
| --- | --- | ---: | ---: |
| Revisions | In the **other log**, find which of its two printed entries has the larger revision number; take the code at the opposite position in the target log. Never compare the target's numbers. | 32/32 | 128/128 |
| Intersections | Return the only code in the target's permit but **not its spare pass**. Never read the current pass. | 32/32 | 128/128 |
| Intersections | From the target's current pass remove the **other person's permit**. Never read the target's permit. | 32/32 | 128/128 |

These are counterexamples to *identifiability*, not evidence that Mistral uses
any of the rules. Neither a perfect primary score nor another reordering of
the same worlds resolves this. Keep the v1 inputs, score and denominators;
do not repair an exposed example and report it as prospective confirmation.

## Smallest informative addition

The [offline witness](../../provenance/engineering/v27_binding_evidence_audit_20261204/audit.py)
uses one exposed four-world example per family, with two questions on each
world (16 example cells in all). Compare **the same literal question** under
two settings of each factor. These examples are software fixtures only: no
model calls, no training, and no inclusion in future scored groups.

- **Revisions.** Cross who is assigned to which log with which of the two
  numbers is printed beside each code in log J. Keep the printed sequence of
  codes and every entry in the other log fixed across the numeric edit. When
  the assignments switch, the question whose answer must follow the numeric
  edit switches too. This separates reading the target log from using the
  orientation of the other one.
- **Intersections.** Cross two possible permits with two possible current
  passes for one subject; keep the other subject and the spare records fixed.
  For permits {red,green}/{red,blue} and current passes {red,black}/{green,blue},
  the correct matrix is **red/green; red/blue**, and the other answer stays black.
  Changing a permit sometimes *should not* flip an answer. Thus “any change
  means switch” also fails. An altered code histogram is not itself a failure;
  test insufficient views on actual future inputs, not an assumption of balance.

**The worked example itself has another shortcut.** On intersections, answer
black for Quill; for Vale answer red if red occurs four times in the record,
else green if green occurs four times, else blue: **8/8**. This outside-review
counterexample does not read a permit or pass. The [balanced witnesses](../../provenance/engineering/v27_binding_evidence_audit_20261204/balance.py)
therefore add a distinct requirement: at least one pair per new group with
the same question and printed word multiset (including identical color counts),
but a different correct answer because the facts are assigned differently.
Use actual serialized inputs to check this; marginal balance is insufficient.
For example a question/name plus global color histogram must return the same
output on both sides, so it cannot get that edge right. This is **in addition**
to the field-omission tests below, not a substitute for them.

**Prospective version (not built or funded).** Before seeing any new outputs,
author two fresh groups per family. A revisions group has four crossed worlds;
an intersections group has the four crossed worlds **plus one bag-matched twin**
of a prespecified corner. Ask both people in all worlds. Assign
the edited subject and code roles in advance; vary local code order, spare
membership and the orientation of each log independently where applicable.
No edits may reference a calibration answer, the published witness identities,
or future primary failures. Keep all siblings together; record subject/label/
layout counts and disclose imbalances. A name/color permutation of these
examples is not an independent generator or a new reasoning domain.

Require a literal solver and predeclared *matched collisions*: in each fresh
group show two equal **restricted inputs** with different golds. Check the
target-number-blind view for revisions, and the current-pass-blind and
target-permit-blind views separately for intersections. A restricted input
includes the complete question and all remaining visible text in order, not
just a bag or the output of one hand-built rule. Also show an edit with a
correctly stable answer on the same worlds. Freeze hashes of splits, rows,
target/token streams and these edge IDs **before** calibration acquisition.
If a view has no such collision, redesign before inference. Collisions rule
out a perfect deterministic rule of that restricted input on that group;
they do not identify the model's internal computation. For intersections
with the other cards fixed, the only color repeated across the queried
person's two relevant cards *is the intersection*: changing it necessarily
changes the complete color histogram. That is why the fifth world is budgeted.
For a worked construction, at the {red,blue} permit × {red,black} current
corner, swap red from the current with blue from the spare. The current
becomes {blue,black} and the spare {red,black}; the named gold changes red→blue,
the other remains black, and the complete word bag is unchanged. The spare is
a compensating field; do **not** call this a current-only intervention. The
original four corners separately establish current-only and permit-only
collisions. Revisions already has a same-bag numeric swap. Verify all three
claims on the actual new groups; stop before inference if they do not hold.

**Direct-reading control on exactly the same record.** Before inference list
the addresses of *all* operands, never just a position where the desired
answer sits. In revisions ask four independent direct color questions/world:
the color beside each of the two printed revision numbers of each log, naming
the log and revision explicitly. In intersections ask eight direct
questions/world: both code positions on each person's permit and current pass.
Use the same record bytes, route, instruction, four-word palette, EOS and cap
as the corresponding binding item. The direct question supplies an address
but not a color; across the bank verify that no constant color can pass the
required controls. Freeze the world/endpoint→address join before generation.
Direct success establishes that these literals can be retrieved in this
format, not that a composed question uses the same circuit.

## Acquisition order and reading rules (proposal, not thresholds for release)

| Stage | What would be read | Maximum additional replies |
| --- | --- | ---: |
| A | Original Mistral inline, old calibration only. Screen each family and both groups separately. | 64 |
| B | Same original through Workspace cut 4, same entire old calibration. Only when A is interpretable for both families. | 64 |
| C | Fresh groups on the same original, at both routes. Per route: 36 binding questions (18 worlds × 2 people) + 32 direct revision questions (8 worlds × 4) + 80 direct intersection questions (10 worlds × 8). | 148 + 148 |

Maximum proposed before FT: **424** replies, none executed here. All
worked-witness cells cost zero replies. Decide prospectively whether to run
C on both routes; never select cells because one answer looked interesting.
If both routes pass old calibration, C can still reveal a deficit hidden by
the old shortcuts. Direct controls are part of C even if a record or question
recurs; do not silently collapse repeated evaluation slots.

1. **Is the instrument usable?** On A, look for at least one layout in
   *each* of the two groups per family where both subjects are right on both
   sides. This is a conservative scheduling rule for B, not a discovery
   threshold. One group only, position-specific success or repeated formatting
   failure leads to smaller diagnosis; no native claim from a failed inline
   control. Do not discard a hard old group or rename it and rerun.
2. **What did the route actually lose?** On C prelist, per group and per
   required view, its changed-answer edge(s) and the accompanying stable
   controls. Show the full group census first. Separately mark an edge eligible
   for a binding interpretation only if both endpoints' required direct colors
   were exact for **both** routes: for revisions both entries in the referenced
   log, for intersections all four slots in the target's permit/current pass;
   apply the same rule to the stable question used as a control. Publish the
   numerator/denominator with direct-pass, direct-fail and unavailable counts;
   no failed or missing group disappears from the original score. Report
   paired successes and reversals on the same edge. Keep exact answers,
   other-subject's present color, target's pre-edit color, their overlap,
   another in-palette color, vocabulary-external words (e.g. `unknown`),
   formatting, cap and missing/invalid distinct. A direction-neutral/reverse
   edge has no “old” value unless registered explicitly. Never diagnose
   binding from a cleanly terminated color error alone. For instance a
   constant-red reader can hit the other subject's value by coincidence.
3. **Which intervention is justified?** A small I/W pilot is worth preparing
   when inline repeatedly resolves these edges and preserves the bystander,
   while Workspace makes clean selection errors on the matched rows in
   **both** families. Default planning rule: in both fresh groups per family
   find at least one prespecified direct-qualified edge on which inline gets
   both answers and stable control right and Workspace emits a wrong color.
   For that group count reverse-direction edges using the same definition
   with route roles exchanged; require more supporting than reverse edges.
   A one-group result, split direction, direct-control failures or mostly
   caps/formatting leads to a smaller diagnostic, not a permanent stop.
   In particular, if simple retrieval works but one predicate still fails,
   try that operation with one subject and no competing owner, on a fresh
   version, before naming a binding-specific impairment. If both routes bind,
   pursue spelling/stopping/insufficient evidence only if independent failures
   point there. If both fail, work on the task or elicitation first. No branch
   certifies a cut, a Q-only defect, general non-regression, or a model release.

## What would establish a post-FT improvement?

**D is a separate, untouched development comparison, not a reuse of C.**
Before A, commit the recipe, seal separate group/role IDs and literal/token
hashes for both C and D, then keep D out of case reading, teaching and
pilot selection. D uses new subjects/worlds, the same four/five-world design,
direct controls and matched-edge checks; it tests the registered explanation,
not transfer to an independent natural domain. Do not tune after unblinding D.

| After a separately admitted FT | Cells per body/read route | Body/read combinations | Replies |
| --- | ---: | ---: | ---: |
| D: disambiguated binding + direct controls, with fresh identities | 36 + 112 | original, I, W × inline, Workspace | 888 |
| Historical development bank: strict exact responses on the old items | 256 | same six | 1,536 |
| Proposed post-FT total, no retries or other panels | | | **2,424** |

On D compare **W vs I on the same read route**, with original on that route
as a separate anchor. Report both directions, observed paired gains/losses and
captures, plus whole-group joint success for each family. Publish unconditional
results and direct-read coverage for every body; use a common all-compared-bodies
direct-pass subset only for the explanatory comparison (and show its size).
If gains are confined to the old bank, the only supported conclusion is
improved exact responses on those items. If they disappear after accounting
for direct reading, report any *observed* direct-reading improvement separately;
a binding improvement remains unestablished, especially on a small common
subset. If D is not affordable, leave the latter question open.
Positive D warrants another development iteration, not a v1.0 claim:
ordinary reasoning/writing and base-correct losses still need their own
separately admitted comparisons.

## Before the first real reply

Use a dedicated no-update, no-resume dispatcher, not the older diagnostic
launcher. Bind the complete input split and expected cell IDs; hash the
original body before and after; attest the actual query/memory IDs per route.
Start each cell with fresh state, full-prefix greedy, no sampling or cross-cell
cache, at most 24 generated IDs. Score the **decoded generated suffix**:
remove only a literal final EOS, preserve other special tokens, use no cleanup
or trimming. Different tokenizations of the same exact word are equally
text-correct. Keep the raw IDs, stop, route and provenance next to each score;
capture on a stable question counts only an exact wrong current code at EOS.
Incomplete runs retain the intended denominator; do not rerun missing cells
without a new decision. No model loading, weight changes or Furnace inspection
belong to this design step. The historical FAIL and winner: none are unchanged.
The [offline adapter for A/B](../../provenance/engineering/v27_binding_evidence_audit_20261204/receipt_contract.py)
checks recorded IDs and source constants, not physical execution. C/D still
need their own manifests, grouping, scoring and independent replay; the
old 16-cell factorial scorer must not be applied to four/five-world groups.

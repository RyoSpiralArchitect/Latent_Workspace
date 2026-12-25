# V27 X2 · Which address survives a competing word?

**Decision: keep X2 as the single candidate for a matched development
comparison. Do not start FT yet.** X1 stays archived; no race between banks.
The earlier joint calibration hold (one of four groups with any successful
joint layout) is not reversed. No protected data, judge, learner generation,
new 7B update or release decision is part of this design.
Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.

**Next decision:** [X2 readiness, hypotheses and the Booth-01 input lock](FT_READINESS_01.md).
The independent link control must change the assignment with the question
fixed. All intended keys, including failures of direct reading, stay in
the primary denominator; post-training outcomes cannot redefine it.

**Station-02 update.** After the [four presentations](../../provenance/engineering/v27_station02_train01_20261221/README.md),
the [independent prefix swaps](../../provenance/engineering/v27_station02_prefix01_20261221/README.md)
completed on the original only. They add 1,024 direct answers and reuse
1,024; the reused answers are not new trials. On upper first, moving the
platform letter to the second train line costs 27/64 and 24/64 Workspace
answers at the two fixed number orders. Moving the numbers alone gives
net changes of 0 and +3. This is not a global first-word deficit: the
25/64 persistent lower-second failures become correct at every prefix
when the same platform is printed above. This exposed result changes
[the measurement design](../../provenance/engineering/v27_station02_prefix01_20261221/NEXT.md),
not the training schedule or calibration hold.

**Moving one blank line.** The [follow-up comparison](../../provenance/engineering/v27_station02_boundary01_20261221/README.md)
added 4,096 new original-model replies. Upper first improved in Workspace
whether the queried letter was on the first train (+7/128) or the second
(+6/128). Across all sites the bare total stayed 839/1,024: 31 gains,
31 losses. Every new lower-first loss (20) gave the same line's second
word; ten of 15 lower-second gains only dropped a period. The next
comparison must distinguish slot selection from stopping and case.
Keep [the crossed position and mass checks](../../provenance/engineering/v27_station02_boundary01_20261221/NEXT.md)
descriptive, including cases in which the two words compete more
favorably for the target even as their combined mass falls.

**From Workspace to the first generated word.** [RELAY01](../../provenance/engineering/v27_station02_relay01_20261221/README.md)
reproduced 320 original-model prompts and exchanged aligned states on
the first decision only. Of 20 selected lower-first losses, transferring
the entire question repaired 15 after block 16; the final position alone
repaired one. By block 28 the final position repaired all 20 but cost four
correct upper answers under the same operation. Reversing the ordinal
response in log space did not guarantee that the chosen word changed.
Record the weaker paired margin, actual bare answer and matched upper
losses alongside the question response. Keep [continuation after a fixed
first ID](../../provenance/engineering/v27_station02_relay01_20261221/NEXT.md)
separate from first-token selection: forced prefixes are diagnostics, not
answer credit. No layer choice, loss change or training permission follows.

**After a fixed start.** [TAIL01](../../provenance/engineering/v27_station02_tail01_20261221/README.md)
completed the 69 previously unmatched layouts as part of the full 160.
After the first printed word, asking for the second instead of the first
changed immediate stops into extensions in 168/320 case-specific pairs.
After word two, neither question produced anything beyond a period. No
natural prefix on this panel produced a long reply. In the [matched
fact swaps](../../provenance/engineering/v27_station02_tail01_20261221/NEXT.md),
the question changed relative preference for the addressed word even
when the two relevant tokens together had at most 0.00102% next-step
probability. Track full-vocabulary mass and the actual free choice as
well as relative movement. These are exposed conditional probes, not
answer credit or a reason to train a punctuation or stopping rule.

**After a fixed boundary.** [SEP01](../../provenance/engineering/v27_station02_separator01_20261225/README.md)
crossed the same assignments, platforms and questions after a second
supplied ID. After `moon,`, the first free ID followed the addressed
second word in all four assignment × platform cells on 16/16 backgrounds
for Q2 and 0/16 for Q1. After `Moon,` it did so on 0/16 for either.
Both remaining boundaries had zero immediate word hits. At the comma,
all 256 relative two-word preferences favored the addressed line; the
other vocabulary (usually `as`) often won instead. Unforced Q2 already
gave the requested bare word on 64/64 layouts; Q1 did on 35/64. Measure
the first decision, competition against the full vocabulary, and stopping
separately. Neither the comma nor a case match is an answer strategy.
Keep X2 on hold pending fresh, spelling-balanced inline/Workspace controls.

We want to know whether using Workspace on an otherwise identical teaching
unit improves access to **the requested object and the requested ordinal**.
Changing the spelling of a word, being more likely to answer with one token,
and reading the right word for the right reason are different outcomes.

## 1. What would break the address story?

Consider the exposed [path panel](../../provenance/engineering/v27_x2_path01_20261219/PLAN.md).
The requested line always contains `red, blue` in this example.
Changing the unqueried line from `black, green` to `black, blue` makes both
second words blue. An answer of red now cannot be explained by choosing
the other line and then faithfully taking its second word. Conversely,
blue need not identify which line was used. This motivates a training
contrast for the address and separate checks for the ordinal. It does
not label a hidden variable or justify losses on Mistral block numbers.

Read family selection F (best correct case minus best adjacent case),
log-sum-exp case pooling G, and title-minus-lower gap S beside the full
first token, bare reply, canonical case + EOS, ties and caps. The path
interventions apply only to the last prompt token; the rest is unpatched.
Two matched experiments move a block-20 **write**, not the entire reader:

| Question | Reference | One part | Complement | Both |
|---|---|---|---|---|
| Is the effect of an earlier final-position state carried through the attention output at 20? | clean | Kd: earlier Rd, but force A20 back to recipient | Id: graft only the A20 produced under Rd | Rd |
| Which inputs determine the donor A20 write? | clean | I19: donor last input with recipient prefix | V19: recipient last input with donor prefix | A20 |

Here d is 16, 17 or 19. V19 is shorthand for a context counterfactual,
not value-only attention. The last input contains its own key and value
as well as a query. Scores include later nonlinear interactions. All
comparisons are at the output, not a decomposition into internal heads.

### Result → design decision

The [measured Path-01 contrasts and limits](../../provenance/engineering/v27_x2_design01_20261219/READOUT.md)
now support **preserving the requested object and ordinal through the last
prompt position** as the first X2 hypothesis. A post-17 state transfer
repairs 7/17 Workspace current-pass losses and 15/21 inline permit losses,
versus 0/17 and 1/21 at 16. The final-input contribution is closer than the
earlier-context contribution to the full attention-20 color effect on
61/64 and 64/64 directions respectively. The spelling contrast behaves
differently. The final input already contains context: neither a pure
query intervention nor an instruction to tune blocks 17 or 20 follows.

Keep the reader model-independent. Do not add a layer loss. On the fixed
body, first ask whether train → platform and platform → word are readable.
If those work, require a comparison of the changed train/ordinal with its
other ordinal and both positions of the unchanged train. A repaired word
with collateral changes is a mixed outcome; a change in spelling alone is
not a repaired address. No update is authorized by this readout.

## 2. Keep the dose fixed

Use the [X2 generator](../../scripts/v27_crossed_bank.py),
[frozen inputs](../../provenance/engineering/v27_ft_address02_20261218/X_MANIFEST.json)
and [binding bridge](../../scripts/v27_ft_bridge.py) **explicitly with
material x2**. The historical CLI defaulted to X1; the review branch
requires an explicit selector. Reject any other bank at learner admission.

Example, first group, first layout (the reverse order is also present):

```text
Cargo 520 uses locker 930.
Cargo 521 uses locker 931.
Locker 930: east, north.
Locker 931: north, south.
```

Ask for the first direction for each cargo on the two sides of a one-word
edit to locker 930. Cargo 520 should go from `east` to `south`; cargo 521
must stay `north`. On both sides, the adjacent word of the edited locker
is also the other locker's first word. Do **not** diagnose an answer of
north to the edited query as uniquely a wrong slot or a wrong address.
After the edit, `south` also occurs at the other locker's **second**
position. Thus both a correct and an incorrect word have two possible
sources in that record. The [four-cell census](../../provenance/engineering/v27_x2_design01_20261219/STATION.md#what-word-could-have-come-from-which-cell)
finds 64/256 training rows with all four words distinct. Report
`matching_cells` beside first-choice scores; it is an equality check, not
a claim about attention. Keep all 256 rows for the matched comparison.
In other windows the same subjects trade assignments, the locker labels
trade places independently, and reference records get the other ordinal.

- Two independent starts from pinned original Mistral-7B-Instruct-v0.3,
  seed 47, native cut 4. Use the existing full-parameter owner, not an
  inference-time donor or a new learned adapter. I and W denote the training
  route for X **only**. Keep the other examples, labels, teacher, optimizer,
  precision, order and guards identical. Do not continue an earlier FT.
- 32 windows per arm. After each old window's rows append exactly one
  fixed eight-row trailer: two cargos × two record sides × two layouts.
  2,259 old rows + 256 X = 2,515. X has exactly 256 word and 256 EOS
  targets; no auxiliary KL on X. Four ID sets, not 32 independent worlds.

- One global clip and one optimizer step per window. Use
  `(sum CE_C + sum CE_X)/N_C + sum KL_P/N_P + sum KL_D/N_D`, where N_C
  excludes X. Across the run C/P/D = 20,860/16,763/5,755. Never divide
  by a count inferred from another batch, apply a second binding update,
  or substitute a slot reward for ordinary loss. Use the original CPU
  transfer barriers and independent restore qualification.

### Two limits of the curriculum

1. [Echo direction](../../provenance/engineering/v27_x2_design01_20261219/INPUTS.json).
   Across 128 individual record/layout instances, all four combinations of
   edited-answer repetition and stable-answer repetition occur 32 times.
   But inspect the 64 oriented edit pairs: `0111` occurs 32 times,
   `1000` occurs 32 times and the other combinations do not occur.
   Bits mean edited-before, edited-after, stable-before, stable-after;
   each 1 means that answer appears somewhere in the other locker.
   A new repetition occurs only on east ↔ south edits and always with a
   repeated stable answer. A removed repetition occurs only on north ↔
   west edits and always with a unique stable answer. Never identify
   the independent effect of repetition from these training pairs.
2. [Time of exposure](../../provenance/engineering/v27_x2_design01_20261219/TIME.md).
   Swapping the queried cargo, the edit and both presentation orders
   happens at fixed weights. Link swaps are 16 updates apart; locker-tag
   swaps 8; ordinal swaps in reference records 4. The edited half has no
   ordinal-only twin. The 50% bank ceiling without links becomes 100% if
   a lookup can change between the first and second halves. A time-only
   illustration reduces the link gap but weakens the ordinal contrast.
   Retain the frozen schedule. Measure address and ordinal on **one
   fixed body**, not by subtracting observations across training steps.

## 3. Passive measurement on the actual update, not another forward

The [offline witness](../../scripts/v27_x2_witness.py) accepts the existing
owner's eight binding receipts, with `observe_ids=alternatives(groups)` and
`book=PaletteBook(tokenizer,"x2")`. A future driver must retain them
**before** collapsing to hashes. No hook may read a future answer or modify
the forward, gradient, RNG, checkpoint identity or optimizer. The historical
scratch cost hashes are not per-answer observations. Watch the same seed's
receipt/state identity with and without the meter.

For one layout let L(w) = logsumexp of the lower/title logits of word w.
Let m = L(new) − L(old) on either cargo question. Record

- target move = m(edited query, after) − m(edited query, before);
- bystander move = m(stable query, after) − m(stable query, before);
- selectivity = target move − bystander move.

These compare two input records **within a window**, not before/after the
optimizer. A positive difference alone may be caused by bystander drift.
Show both terms, both old/new first choices, and both stable choices.
Require both changed endpoints correct for a successful change; score
the two stable endpoints separately; retain raw damage, incorrect switches
and the rate of following the edited value. Require both presentations
for the all-eight diagnostic; show each first. Keep the full-vocabulary
winner, label aliases, balanced case margins, off-palette cost, and
canonical word + teacher-forced EOS distinct. This is **not free generation**.

Input-only replay from repository root (no CUDA or learner):

```sh
CUDA_VISIBLE_DEVICES="" python -I -B scripts/v27_x2_witness.py --tokenizer "$V27_TOKENIZER"
```

The default compares the pinned original tokenizer, X2 material and
[archived operator ledger](../../provenance/engineering/v27_x2_design01_20261219/LEDGER_X2.json).
It cannot check the operator's private prepared V22/V26 data. On the
operator require `--verify-prepared` to reproduce the exact ledger.
For a later run pass `--log`, `--route` and a fresh `--out`. The log is one
JSON line per completed window: one-based `step`, `route` and the ordered
eight receipts under `binding`. An unfinished prefix remains INCOMPLETE;
preserve separate failed or partial rows. This reader is not source
admission, checkpoint validation or success certification.

## 4. Readiness and decision order

1. **Before spending on FT**: path replay and the exposed [Station-02
   order panel](../../provenance/engineering/v27_station02_train01_20261221/README.md)
   are complete. They do not resolve calibration. The matched X2 trailers
   still reverse both sets of lines together. Use them for training-time
   observations only. In independent fixed-body evaluation, vary the
   two orders separately. Keep the upper first-word loss, persistent
   lower second-word errors, both protected inner words and unaffected
   addresses visible, as well as the two-ordinal by four-layout stress test.
   Report both the ordinal cue and preference for one word, not only a
   positive cue. Distinguish ordinal failure on a direct question from a
   failure specific to composition. Do not label diagonal agreement as
   four-layout success. The completed [number/destination control](../../provenance/engineering/v27_station02_prefix01_20261221/README.md)
   motivates two diagnostics: at each number order, count upper first
   losses and repairs with the second word protected; at each prefix,
   relocate the same platform and check lower second with the first
   word protected. Retain the weaker of the two signed gaps, both native
   replies and bystanders. The [spacing control](../../provenance/engineering/v27_station02_boundary01_20261221/README.md)
   moved the second train as well as the gap; it does not isolate pure
   distance. On fresh material keep ND fixed when relocating a named
   platform, and complement both bits when querying the other platform
   on the same record. Record the two-word mass, within-pair gap,
   unrestricted first token and full reply separately. Count protected
   repairs and new errors at each row and ordinal. Do not apply old
   composed labels to changed service assignments.
2. **Interpret the failure first**. Link or direct reading already fails:
   isolate elicitation/comprehension. Both work but composition fails:
   X2 is a candidate to test binding. Good composition with wrong links:
   do not attribute a latent mechanism. Only one ID set or one order
   carries the effect: no generalization claim. No available repairs at
   ceiling or indiscriminate collapse: redesign the instrument in a
   separately frozen protocol. None of these outcomes removes the old hold.
   Do not retune prompts on observed failures and count them as new evidence.
3. **Before a learner can start**: resolve the prior hold explicitly;
   confirm a usable independent evaluation including the four-order
   comparisons and slot controls. Freeze the candidate, route comparison,
   budgets and admission decision. Check fresh disk/host/GPU capacity
   for retained bodies and resume artifacts, original weights, sealed
   sources, actual CPU/CUDA driver, equal initial state, legacy prefix and
   uninterrupted vs fresh-process resume. No skipped preflights, deletion,
   lowering limits or assumption that a 7B diagnostic fits training.
   The witness and tiny scratch history do not qualify a 7B driver.

4. **Matched interpretation**: if separately admitted, compare original,
   X2-I and X2-W on **both** evaluation routes. Put all intended items and
   missingness first. On common inputs let Y be the binary per-case
   indicator, or a signed margin with a declared direction. Report
   `W_train − I_train` at each fixed evaluation route and the difference
   of these two differences. Also compare each body against the original.
   Do not treat the two native diagonals as a route-isolated contrast.
   An extra no-X comparison is necessary to attribute the addition of X
   itself; none is scheduled here.
5. **Decide whether to iterate, not whether to deploy**. Look for replicated
   target repairs across more than one ID set/order with stable bystanders,
   and retain losses, aliases, old errors, exact spelling and termination.
   A mixed result can guide another development iteration; it is neither
   a new numerical gate nor an automatic pass. More link accuracy with
   ordinal spill points to slot supervision or order design in a *later*
   study; title-only changes are formatting, not an address gain. Only
   later, independently held-out evaluation can speak to broader reasoning,
   same-seed writing, long copy, calibration on missing evidence or
   non-regression. Preserve the old thresholds and all negative evidence.

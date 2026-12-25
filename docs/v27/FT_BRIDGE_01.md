# V27 FT bridge · a word can be correct for the wrong address

**Engineering and exposed development diagnostics.** No original-model
training or deployment approval. The [old decision](BINDING_CALIBRATION_DECISION.md)
and [calibration hold](../../provenance/engineering/v27_binding_calibration01_20261204/README.md)
stand: only 1/4 calibration groups had any joint-correct layout. This
note adds a way to teach address selection without treating an easier or
more forgiving grade as evidence of success.

Follow-up: [X2 address design and pre-FT checks](X2_ADDRESS_01.md).
The frozen bank is unchanged. Its link, tag and ordinal twins occur in
different optimizer windows; an independent fixed-body check is needed.

## The diagnostic that changes the proposal

At fixed original weights the same one-word retrieval task can fail on
opposite names depending on route. In 1,152 paired prompts per route,
inline and Workspace got 1,052 and 1,034 bare words right. Of 954 jointly
correct items, 779 differed only in case. Exact lowercase success was 1,052
and 177. But repeating the requested color on a different card changed
first-line bare accuracy from 94/96 to 29/96 on inline permit, and 85/96
to 33/96 on Workspace current pass.

An especially informative control: give **both** cards the same second
color, and ask for the second color. Simply choosing the wrong card and
then reading its second slot would still return the right word. On first-line
Workspace current pass, 25/48 replies instead give the first color of the
requested card. On inline permit 30/48 do this; one more is non-bare.
Train and score ordinal selection as well as object identity.

In a second paired analysis, reverse just the two colors on the **other**
card, leaving all words and their counts, the queried card and question
unchanged. On moving the target from first to second there, its log odds
against its within-card neighbor increase on 345/384 comparisons. Moving
the neighbor there decreases them on 379/384. Moving neither produces 197
increases and 187 decreases. Sum title/lower probability before taking
the ratio. These are post-hoc paired descriptions across both lines,
both names and both routes on the same 48 layouts. They are not independent
observations. Neither this contrast nor a projected logit lens localizes
an attention head. [Overlap input contract](../../provenance/engineering/v27_card_overlap01_20261217/PLAN.md)
and [constrained order mirror](../../scripts/v27_address_mirror.py).

### The next *causal* test, not a training penalty

The [reciprocal residual intervention](../../provenance/engineering/v27_matched_swap01_20261217/PLAN.md)
showed 4/6, 5/6 and 6/6 repairs at post-block 18, 20 and 22 in each focal
group on eight selected layouts. That entire state can carry an answer;
it does not follow that block 22 computed it. The [precommitted next
intervention](../../provenance/engineering/v27_writes01_20261218/PLAN.md) compares earlier states,
attention writes, MLP writes alone or with attention, and a clean MLP
clamp through 18–22 and 31–32. Preserve self and wrong-layout controls
and the originally correct pairs. No such new 7B result here.

- Early residual transfer: prioritize evidence/address contrasts, not a
  late-layer target. No transfer is not proof of no earlier representation.
- Attention effects that survive clamping the MLP distinguish a different
  path from effects that require the recipient MLP response. Check the
  single and joint writes, both directions and both layout panels. None
  alone assigns unique causal credit.
- A late change confined to spelling or EOS is not evidence of binding.
  Preserve exact and case-tolerant grades separately. Do not use donors
  during training or privilege a depth because it rescues a few examples.

## Two candidates at identical dose, not two approved runs

[X1](../../provenance/engineering/v27_ft_bridge01_20261218/DESIGN.md) has 32 disjoint identifier sets.
[X2](../../provenance/engineering/v27_ft_address02_20261218/DESIGN.md) trades diversity for contrast:
four clusters, each spanning eight update windows. Cross the assignment
of cargos to lockers with the assignment of locker labels to directions.
Keep the questions unchanged when exchanging those links. Also use two
questions per record, a one-word edit, the unchanged cargo, and mirrored
layout. The reference side asks both ordinals about the same record.
No ID, color-pair output or edited example from the exposed panel is a
target in either bank.

| Lookup view (not measured model performance) | X1 max / 256 | X2 max / 256 |
|---|---:|---:|
| Full input | 256 | 256 |
| Question only | 192 | 128 |
| Question and unordered native tokens, either route | 256 | 128 |
| Without both cargo-to-locker links | 256 | 128 |
| Without locker labels in the facts | 256 | 128 |
| Without the queried cargo | 128 | 128 |
| Without first/second | 256 | 192 |
| Without the directions in the facts | 192 | 192 |

For each view, group actual inputs by visible equality and sum the largest
answer count within each group. [Rebuild both tables](../../scripts/v27_crossed_bank.py)
and [inspect the manifest](../../provenance/engineering/v27_ft_address02_20261218/X_MANIFEST.json).
This is a ceiling on exact lookup from that view on this bank only.
The 128 edited-side rows lack an identical-record opposite-ordinal twin.
X2 also repeats the target more often (128 vs 64 rows), and fixed
absolute positions fit 96 vs 80 rows. Neither bank blocks all shortcuts.
If pursuing the address hypothesis, prefer X2 **for a small comparison**,
with X1 kept as an unrun alternative. They are not a single-factor causal
contrast. Do not expand the schedule or choose one by post-FT results.

## Wiring and stopping point

[Bank construction](../../scripts/v27_binding_bank.py) ·
[owner contract](../../src/latent_workspace/binding_objective.py) ·
[paired schedule](../../scripts/v27_ft_bridge.py) ·
[passive palette](../../src/latent_workspace/palette_cost.py) ·
[literal scratch test](../../tests/v27_literal_x_scratch.py).

Use the original body at cut 4 independently in I and W. Append eight
X rows to each of the 32 old windows, no extra optimizer steps. Each X
row contributes exactly one direction word and EOS; one spill per row,
one global clip. Both materials replay the same 2,259 legacy rows and
the same 20,860 C positions, 16,763 P and 5,755 D. X adds 256 rows,
512 positions; divide its summed CE by **old** N_C only. No teacher target
or P/D term on X, and no CE on D. A fresh branch owns route, target IDs,
both views, ordered windows, counters and restart contract. A fourth-mode
checkpoint is not interchangeable with a legacy checkpoint or another bank.

In the qualified CPU environment, with the pinned tokenizer available as a
file, use explicit material selectors; these commands do **not** load a
pretrained model. Scratch requires a fresh, absolute path outside the repo.

```sh
CUDA_VISIBLE_DEVICES="" python -I -B scripts/v27_ft_bridge.py --tokenizer "$V27_TOKENIZER" --material x2
CUDA_VISIBLE_DEVICES="" LTWS_TEST_DEVICE=cpu python -I -B tests/v27_literal_x_scratch.py --tokenizer "$V27_TOKENIZER" --material x2 --meter-width 8 --out "$FRESH_SCRATCH_PATH"
```

At the actual pre-word prediction record four lowercase/title pairs.
Separate the conditional cost of casing, choice within the requested
locker, the rest of the palette, and mass outside it. The last term is
unknown for saved logits that lack the full-vocabulary loss. EOS has its
own target. On 128/256 X2 rows the other locker's requested word equals
the adjacent word in the target locker. Keep a shared-wrong label there;
do not attribute an ambiguous mistake to a single mechanism. None of
these diagnostics changes the objective; costs are not gradient norms.

**Before production:** require the planned mechanism controls, a solvable
independently authored instrument and the appropriate interpretation of the
prior joint-calibration hold. Freeze a separate direct/composed panel with
both queried-slot reversals and bystander-only permutations. Require
changed pairs to follow the edit and stable pairs not to switch. Then
choose a bank *before* training. Qualify the actual 7B driver, canary,
fresh-process restore, storage and both matched bodies. A scratch pass
does not qualify 7B. After training compare common evaluation routes
against the original and each other. Report losses as well as repairs,
exact spelling, bare behavior and caps, direct vs reasoning, long copy,
writing and calibrated non-answering. A no-X arm is needed for a causal
claim about adding supervision itself.

No new release claim, opening of protected panels or threshold changes.
**Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.**

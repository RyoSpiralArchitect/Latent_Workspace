# ORDER-28 · can a request be moved without moving its answer?

[Overview](EDIT_SCOPE_01.md) · [V27 observations](../../provenance/engineering/v27_booth01_pair01_20261228/ORDER.md)
· [display constructor](../../scripts/v27_booth_panel.py).
Design only. Start on the frozen W-trained body, Workspace read, then
repeat the fixed comparison separately on O and I. Use each body's own
donors. Keep real inline reads on the identical semantic panel as a
behavioral reference. Never transplant hidden states between bodies
or align inline tokens with packed Workspace by offset.

## The diagnostic card

`001000100` (A) vs `001100100` (B) exchanges visitor **line order** only:

| A | B |
|---|---|
| Alice → J, David → K | David → K, Alice → J |
| K: rain, gold · J: star, book | K: rain, gold · J: star, book |
| David first: **gold** (wrong) | David first: **rain** |
| After rain → bird: **gold** (wrong) | After rain → bird: **bird** |

The literal question is “What is the first word at the booth assigned
to David?” The six ordinary body/read combinations agree on these four
answers. In A, W/Workspace also misses Alice second (`star` for `book`)
on **both** versions. Repairing David alone cannot solve this edit.

Keep all four orders, including failures at the reversed assignment.
Here and below the **archived** W/Workspace bare counts require a word
alone in an allowed case, then EOS. Each column is out of eight
**individual answers**, not eight successful edits.

| Visitor and booth lists reversed? | Original assignment | Opposite assignment |
|---|---:|---:|
| Neither | 4 | 8 |
| Visitor only | 8 | 5 |
| Booth only | 8 | 6 |
| Both | 6 | 8 |

The frame is `(0,link,1,names,facts,0,1,edit,0)`, four independent bits
in [panel order](../../scripts/v27_booth_panel.py). Six component
prompts (two links, four direct) plus four composed per display give
96 + 64 prompts per body/read. W/Workspace passed **95/96**, not 96:
direct J second failed at `011000100`. Keep that row, both answers to
second and every opposite-direction loss. With just two names and
four words this is a debugging frame, not evidence of transfer.

**Minimum first card, after separate approval.** Begin with A/B visitor
order, both assignments and edit sides, booth order unchanged. That is
8 displays × (4 composed + 6 component) = 80 native S prompts on W.
Stop on replay mismatch. On all 32 composed prompts, compare early
visibility and the same-question visitor reversal separately. The latter
has 32 × 4 = 128 first-choice conditions at depth 5 including references.
Keep the other two layouts in the expansion regardless of first results.
These are design cells, not an execution cap; paired baselines, sham
controls, duplicate checks and continuations cost additional forwards.

## Two questions that need different boundaries

`M` is the actual Workspace record and `Q` the wrapped query. On these
composed inputs there are 38 record and 32 query IDs. Zero-based last
packed column **69** is the template terminator (ID 4), not the name
or ordinal. Earlier means **all 31** preceding valid query columns,
including the beginning and instructions. Separate wrapper-only (local
0–18) from literal-question-only (19–30, ordinal 22, name 29), leaving
the end untouched, as predeclared follow-ups on the same frame. Audit
these offsets per renderer. A gain on the full earlier set by itself
does not locate the effect in the question. The direct question has 29
IDs: keep it as a component, not an aligned donor. Derive masks and
positions from the IDs and lengths; never port
[Station offsets](../../provenance/engineering/v27_station02_relay01_20261221/README.md).
Depth counts completed blocks, before any terminal normalization.

**A. What does earlier access buy?** Use the
[native cut 4](../../src/latent_workspace/native_memory.py) and the
[same-layout proposal](SHARED_READOUT_01.md), holding receiver R fixed.

| Condition | Through block 4 | Continue through native blocks 5–32 |
|---|---|---|
| S, native | independently `R=E(M), U=E(Q)` | `[R,U]` |
| B4, blocked | packed positions, block Q attention to M only; take query B | `[R,B]` |
| J4, open | same positions and implementation; permit Q attention to M; take query V | `[R,V]` |
| Packed reference | identical open run, keep its own prefix | actual joint result, checked against J4 |

B4 → J4 changes early visibility **without transplant between
displays**. S → B4 checks positional origin and execution differences.
Compare S to J4 too, but do not call it access alone. Preserve causal
and padding masks; audit the effective allowed edges in every early
block. Verify blocked Q is independent of changes to M of the same
length. Check the packed prefix against R. If the backend cannot
isolate the mask, or prefix arithmetic differs, preserve measured
discrepancies and withhold the affected attribution. The existing
[host](../../src/latent_workspace/host.py) and
[cuts](../../src/latent_workspace/cuts.py) are not that new mask API.

On one input select V instead of U at **neither / last / earlier /
both**. The endpoints must reproduce S and J4. Repeat B instead of U
as the positional control, and V instead of B to isolate visibility.
Do not silently replace B by U. Report the four outcomes and, on a
fixed scalar axis, `both − last − earlier + neither`. Nonadditivity
does not identify a unique circuit.

**B. What travels from the successful native display?** With S, A
and B have identical Q. A cut-4 same-Q transplant must be a bitwise
no-op; a difference is a failed check. Instead, make the primary
transfer **after block 5**, the first common reader block. Move
neither / last / earlier / both query subsets, keeping the recipient's
entire memory stream there. Continue once from that boundary. Pair
each display with its visitor-line reversal for the **same question**,
holding assignment, edit and booth order fixed. Execute both directions
without selecting successes. This is 64 × 4 = 256 composed first-choice
conditions per body, before identity checks. The donor is a particular
state, not an oracle chosen per item. One fixed later point (16) is a
secondary timing comparison, not a sweep or an opportunity to pick a
winner. If a reverse control also swaps the complementary memory
stream it can duplicate a hybrid exactly. Ordinary reverse question
swaps keep their own memory and are not presumed duplicates.

## C. Can one frozen donor survive receiving a different answer?

Use the S states after block 5. In the ordinary W/Workspace archive
these eight donors have correct, unique starts and bare endings.
They are **not** selected on any future J4 or transplant success.

| Composed request | `rain` display / key prefix | `bird` display / key prefix |
|---|---|---|
| David first | `001100100` / `c5ca8a98f8d3` | `001100110` / `0988e8fe2db3` |
| Alice first | `011000100` / `616bc895d34e` | `011000110` / `f4ea95bec885` |
| David second | `001101100` / `faddc0e78d84` | `001101110` / `f2c7c4699385` |
| Alice second | `011001100` / `25bf9c77a02a` | `011001110` / `0c494aa2e6df` |

Keep each donor **byte-identical** across recipients. First cross
the eight with the 16 composed prompts at the original order
(2 assignments × 2 edits × 4 questions), using the four selectors:
512 scheduled comparisons, not 512 independent samples. Log equal
references and full-overwrite duplicates. Run all four questions on
each donor display too: a same-answer change of person also changes
the register, and changing ordinal also swaps the K slots. With
four distinct words there is **no** same-record, different composed
question with the same correct answer. Cross these donor records with
all four donor questions as the fixed-record controls: 32 donors in
total, including the eight above, not 32 additional. The original-order
cross is 2,048 comparisons including the initial 512. Also reverse the
recipient booth and visitor lists independently. The expanded design is
32 donors × 64 recipients × 4 selectors = **8,192** first-choice
comparisons per body inclusive, before QA. Enumerate duplicates and
cost before launch. A smaller named pilot cannot support the full claim.
Never describe a joint transformation as isolating a question alone.

- **Receiver challenge.** Freeze David-first `rain`. The four queries
  (David first, David second, Alice first, Alice second) require
  `rain/gold/star/book`, then `bird/gold/star/book`. Exchange assignments:
  `star/book/rain/gold`, then `star/book/bird/gold`. Repeat with a
  `bird` donor, and compare the same-word donors above. A successful
  answer on `rain` alone is consistent with copying. In particular
  require sensitivity to recipient edits for an identical question
  **and** to different questions about an identical recipient record.
- **Competing predictions.** Separate actual unpatched donor first ID
  from donor gold. Score copying that word, reusing the donor booth and
  slot, reusing its physical fact row and slot, asking the donor's
  question on the recipient record, and asking the recipient's question.
  A David-first rain donor at upper K1 into David second on
  `011010110` predicts `rain / bird / star / star / book` respectively.
  Pair with `011000110`: the physical-row prediction now becomes
  `bird`, but the donor's question still requires `star`. A K1 pointer
  could pass rain → bird under one assignment without following David.
  For this fixed David-first rain donor, every pair of the five ideal
  word predictions disagrees on 32–56 of the 64 recipient prompts
  ([offline check](check_design.py), indices 0–4 in the order above).
  This distinguishes those pure rules on paper; it does not identify
  arbitrary mixtures or the actual mechanism.
  Publish the exact coincidence sets; only disagreements distinguish
  predictions. For different questions, partial overwrites are conflict
  probes, not ordinary accuracy trials. A fixed donor replacing **all**
  question columns erases the recipient request. Holding the same memory
  states and positions, all four first vectors must then agree. At most
  one of the four distinct **starts** can be right. This is an identity
  check, not a failed reasoning task. If whole-query replacement transfers
  the donor request and follows recipient facts, that is weaker than
  retaining the receiver's question.
- **Fixed word axis.** Let `z(r,d)` be log-sum-exp over both spellings of
  rain minus that for bird, even when a word is absent. Report the two
  recipient differences `z(0,d)−z(1,d)` and the two donor differences
  `z(r,0)−z(r,1)`, their interaction and all actual winners. No ratio
  or threshold fitted to David. This requires future full vectors; the
  compact tables often omit the absent word. Use the original other
  vocabulary (lake/glass) as a separate exposed replication, not a
  cross-body or differently shaped transplant. New vocabulary and
  genuinely unseen relations belong to the [next panel](SCOPE_MATRIX_01.md).

## Measurement contract

Keep tensors unpadded, batch one, native dtype, device and head shape;
log pre/post-cast identity, actual ID ranges, masks, prefix digests,
sites and selected columns. Take exact columns, not a weighted sum.
Use an isolated diagnostic adapter: [state_factorial](../../src/latent_workspace/state_factorial.py)
requires one intact query stream. Do not relax that contract. Replay
self, no-hook, no-write and complete-source endpoints, and the actual
native logit vector, not just the winning ID. A terminal last-column
cross must give the donor vector; it cannot locate a mechanism.
Failed parity, misaligned prompts or unintended changes block that arm.

Separate **first choice** (all 32,768 logits, rival identities, ties,
both spellings) from **generation**. The primary swap affects the first
choice only. Continue from its actual ID on the unmodified receiver S,
no cache, greedy, EOS or the original 24-token cap. A complete J4
rollout or repeated write is a separate condition with its own prefix
trace, never a continuation supplied by a teacher. Compare native,
first-only and persistent policies separately; include whether the
continuation changed despite the same first ID. Under the first-only
policy that should be impossible with deterministic replay.

Publish prompt-level transitions, protected seconds, components,
complete eight and sixteen for well-defined tasks, case and stop failures,
missing rows and reverse losses. Preserve the full frame before showing
the selected shared failures. A change after a swap is evidence of
sufficiency in that context, not of a unique or necessary mechanism.

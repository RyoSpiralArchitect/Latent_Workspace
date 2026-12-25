# Candidate X2: force address witnesses without changing the dose

This is a **training-only alternative**, not a calibration pack or an
invitation to train. Keep the original [X1](../v27_ft_bridge01_20261218/DESIGN.md)
exactly as frozen. Re-use neither calibration data nor any learner output.
Seal decisions before learning; do not run both banks and pick the better one.

## Constraints

Keep V26 C/P/D, every denominator, old order, one clip and one update per
window. Each of 32 windows appends one order-paired 8-row X group with one
literal field edit on the indicated slot and a stable bystander. Use exactly
one lower direction token and EOS. Training routes differ only on X.

## Why a second candidate?

For a projection of the visible input, group identical projected inputs
and sum the largest target count in each class. This is an empirical
**lookup ceiling**, not a baseline that a model actually attained. A
constant response within a class cannot solve two incompatible labels.
Run the same projections on X1. Use full token bags, not just a few
selected words. Deliberately inspect even projections that fail to rule out
memorization. In particular both assignment sentences can be dropped from
X1 without any collisions.

## Fixed intervention

Four disjoint training clusters only. In each, cross which locker each
cargo uses (two labels exchanged in the links), which locker label goes
with each line of facts (two labels exchanged there instead), and requested
ordinal. Each crossing is one 8-row update unit. Its two layouts reverse
both lists together. Rows within a side differ only in the queried cargo.
Facts in the reference side are shared across the two ordinals; the edited
side changes only the requested slot of the first logical fact. All other
words stay fixed. Thus for either ordinal and each address assignment one
subject changes answer while the other's answer stays known. A different
location is not the same as a different ordinal.

Every row must have a different-answer twin with exactly the link swap,
one with exactly the locker-ID swap, and one with exactly the cargo name
in the question changed. The **reference** half additionally requires a
different-answer ordinal twin with a byte-identical record. Require actual
native tokens to confirm these interventions. Audit positional, label,
wording and repetition counts. Require each role to have 64 repeated and 64
non-repeated targets, including all four directions. Interleave clusters so
a fixed four-step block uses all four; keep siblings in training only.

Limits: 32 windows share four ID sets, not 32 independent worlds. The edited
half has no exact ordinal twin. The short names, intentional repetitions,
two-entity bijections, and alternate spelling convention remain learnable.
A matched projection test does not establish that the model used the intended
algorithm. Do not choose X2 by apparent improvement on the exposed panel or
pass it off as an independent test. Leave unrelated tasks and old holds intact.

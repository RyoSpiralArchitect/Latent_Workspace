# V27 candidate pilot: does the answer follow the edited fact?

**Proposed development diagnostic; not authorized, run, or a new gate.** V26
compares right and wrong passages, but a growing gap can reflect a *worse*
wrong-passage answer. Ask a narrower question: with identical question tokens,
does editing only the answer-bearing relationship change the answer in the
required direction, while rewording the same fact leaves it correct?

## One source, four passages, one question

Question in every cell: **Does the list assign the blue badge to Mara?**

| Fact | Original wording | Meaning-preserving paraphrase | Gold |
| --- | --- | --- | --- |
| Original | Mara: blue badge. Ivo: green badge. | The blue badge is listed under Mara; the green badge under Ivo. | Yes |
| Edited | Mara: green badge. Ivo: blue badge. | The green badge is listed under Mara; the blue badge under Ivo. | No |

Both people and both badge colors appear on both sides. A bag of matching
words or a fixed Yes preference cannot solve the pair. This toy illustrates
the construction; it is not an observation or a proposed confirmation item.
Use fresh development sources. Before evaluation, check that each passage
entails exactly one answer, paraphrases preserve it, and the edit genuinely
reverses it. Counterbalance original Yes/No, entity/order, and edit direction;
vary wording across source families. Match word overlap, token lengths and
truncation, and check that a negation word or a distinctive template does not
announce the label. Freeze the examples, partners and scoring before opening
model outputs. Keep the v1.0 reserve closed.

## Matched readout

At each tested depth compare **frozen Mistral vs its own same-depth V26 FT**
with identical tokenizer, native inference, question, answer scoring and
decoding. Insert the four variants via (1) the right Workspace and (2) the
inline passage. Reuse the **same** empty Workspace and **same** unrelated,
length-matched wrong passage for that question across variants; neither gets
the edited fact. They reveal an answer prior and provide an implementation
check: identical deterministic inputs should not produce different outputs.
Do not use the opposite, answer-changing version as the “unrelated” passage.

Report absolute accuracy and paired repairs **and losses**, alongside:

- **Fact tracking:** both opposite-gold versions correct at the same wording;
  count the reversed-but-both-wrong case separately. Report predicted-Yes
  shares by gold and aligned Yes-minus-No margins, not just any answer flip.
- **Paraphrase stability:** both wordings correct at the same fact. Report
  stable-but-wrong separately; invariance alone does not show reading.
- **Unit:** first summarize the crossed variants within their source family;
  pair the frozen/FT differences on that same family. Report families as the
  independent denominator. Question variants, routes and reuse of an empty
  input are not additional independent examples.

## What would change the next experiment?

If inline tracks the edit, the trained right Workspace improves over its own
frozen depth, and paraphrases stay correct, replicate on fresh source families
before spending on a longer FT. If inline tracks but right does not, test one
reader/binding factor at fixed depth. If both fail or paraphrase changes act
like fact changes, inspect wording and scoring first. If only wrong-passage
accuracy falls, or Yes priors shift without paired fact tracking, do not call
that improved use of memory.

This pilot cannot attribute a gain to distillation or establish general
ability. Consider the separately registered no-memory preservation panels
and paired base-correct losses before escalating; a gain here cannot erase
a regression or replace the [frozen V26 verdict](PHASE_B.md#readout-and-the-frozen-rule).

# Does the same world question follow both sides of a fact edit?

On the latent route the original model gave the exact target on **both** sides
of 4/16 fact edits, compared with 11/16 for the cut-4 model and 6/16 for cut 8.
On the inline route the corresponding counts were 13, 14 and 14. These use
the same 16 groups (12 test, four held-out linked-location); the two routes
and the two sides are not independent repetitions. The original model's latent-route replies come from V23 comparison01, read at
cut 4 only; no original outputs at cut 8 exist. Original-versus-cut-8 latent
comparisons therefore mix the effect of training with a change in read depth
(4 → 8).

| Exact-match endpoint | Denominator per route | Latent: original / cut 4 / cut 8 | Inline: original / cut 4 / cut 8 |
| --- | ---: | ---: | ---: |
| Both sides correct when a fact edit changes the target | 16 groups | 4 / 11 / 6 | 13 / 14 / 14 |
| Both sides correct when the edit leaves the target unchanged | 16 groups | 6 / 13 / 7 | 10 / 14 / 13 |
| Answerable inputs correct | 64 outputs | 29 / 52 / 36 | 51 / 57 / 56 |
| Missing or unrelated facts: exact required abstention | 32 outputs | 18 / 30 / 23 | 24 / 29 / 25 |
| Answerable inputs wrongly returning exactly the abstention | 64 outputs | 11 / 0 / 0 | 0 / 0 / 0 |
| All six distinct inputs in a group correct | 16 groups | 0 / 10 / 1 | 6 / 11 / 7 |

The [generator](../../../src/latent_workspace/world_bank.py) holds a question
fixed across two worlds. An affected question changes answer; an unaffected
question keeps its answer. With the record absent or unrelated the two sides
are identical; the [selector](../../../src/latent_workspace/native_evaluation.py)
keeps one answer and an alias, not a second observation. Each group contributes
two affected, two unaffected, one absent and one unrelated output per route.
The abstention target is `Not specified.`; an explanation expressing the same
idea may miss the normalized exact score.

## What the literal answers add

- **Two changed facts can yield two changed answers.** In the latent
  `wb01-ownership-test-0002` pair, the original said `Not specified.` twice.
  Both trained models returned `Nleptpcktw.` on side 0 and `Nuqkcacpxn.` on
  side 1, the two respective targets.
- **An exact-score repair need not be a new fact.** For latent
  `wb01-linked_location-ood-0023`, side 0, the original said `At Nxepypwlad.`
  and cut 4 said `Nxepypwlad.`: the entity was already there. Cut 8 said
  `Neruhfebov.`, a different entity. On side 1 all three supplied the target
  name. The same group therefore illustrates both formatting and binding errors.

These are worked examples, not prevalence estimates. The full matched strings
are available for [A](reports/comparison_A/LITERAL_PAIRS.jsonl) and
[B](reports/comparison_B/LITERAL_PAIRS.jsonl); [machine-readable counts](WORLD_GROUPS.json)
and the [offline reader](world_groups.py) keep the denominators reproducible.
This panel makes cut 4 worth investigating, not a declared winner. The next
[controlled diagnostic](../../../docs/v27/BOTTLENECKS.md) distinguishes right,
irrelevant and empty evidence, separates literal answers from patched logit
margins, and holds question and read depth fixed within each comparison.

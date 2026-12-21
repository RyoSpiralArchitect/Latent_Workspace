# V27 X2 · keep the intended word when the prefix changes

[Observed evidence](README.md) · [X2 design](../../../docs/v27/X2_ADDRESS_01.md) ·
[Existing FT hold](../../../docs/v27/FT_BRIDGE_01.md)

**Change the reader evaluation, not the learner on these results.**
The original model responds to an ordinal request yet can choose the
same word twice. The setting where it prefers the second word is not
the setting where it prefers the first. A uniform bonus on either
ordinal, a stop rule or a case correction would not target both errors.

## What a useful repair would look like

Use independently fixed records, not the observed 24 or 25 examples as
training data. Evaluate the original, X2-I and X2-W on **both** routes
at fixed weights if separately admitted. Never subtract adjacent training
updates to measure a positional effect.

| Fixed unit | Improvement to look for | Cost to count alongside it |
|---|---|---|
| Upper first, same fact rows and numbers | Fewer correct → wrong transitions as the queried destination moves later, at each number order. | Loss of the formerly correct early case, or a newly wrong second word. |
| Lower second, same prefix and platform | Correct when the platform is printed below as well as above. | New first-word error or a loss above. Keep persistent misses separate from switches. |
| Identity | Preserve the answer at both number orders; show gains and losses, not only net change. | Hiding an ID-specific effect in a mean. |
| Edited word | Correct before and after the edit across layouts. | Damage to its sibling ordinal or to either word at the unchanged platform. |
| Composition | Correct direct and link controls, then improved word via train with the current assignment. | Stale labels, ambiguous duplicates, casing or continuation changes counted as binding. |

For each query keep the first unrestricted choice, both case logits,
target mass, F/G, exact text, EOS and cap. For the two ordinal requests
keep both target margins h1 and h2. Record cue, preference and
`min(h1,h2) = cue − |preference|`, then compare those movements with
actual paired correctness. The minimum is descriptive and is not a new
loss, score threshold or full-vocabulary guarantee. Even a smaller
destination effect is unhelpful if it follows from damaging the early
case. Report each transition and the all-layout intersection, including
denominators and missingness. On this diagnostic the intersection for
a whole platform was only 8/64 Workspace, 28/64 inline; keep individual
axes visible rather than gating FT on one sparse intersection.

## Next question: service position or the nearby repeated letter?

The second train line can end in `platform C.` immediately before
`Platform C: stone, moon.` The destination and that short repeated-letter
context are still coupled. An [input-only comparison](BOUNDARY_SPLIT.json)
moves **one** line break. Here D is second; both queries and all
nonempty lines remain identical:

```text
Train 602 stops at platform B.

Train 158 stops at platform C.
Platform C: stone, moon.
Platform B: fish, tree.
```

```text
Train 602 stops at platform B.
Train 158 stops at platform C.

Platform C: stone, moon.
Platform B: fish, tree.
```

The [builder](../../../scripts/v27_station_boundary_split.py) checks
the exact parent key, printed answer, one inserted LF (ID 781), unchanged
answer paths, equal token inventory, and identical absolute locations of
both facts and the question **within each new pair**. Both variants are
one token longer than their parent. In the order shown the second train
moves one token earlier. The first train stays fixed. For the upper
platform the distance between letter token indices changes 4 → 5
when D is second versus 17 → 17 when D is first. Below it changes
12 → 13 versus 25 → 25. Workspace uses query 29 and memory 41 tokens;
inline uses 72 and 0.

**Budget only.** 128 direct questions × two fact orders × two routes ×
four physical ND cells × two gap placements = 4,096 new keys; 0 acquired,
no dispatch or retry. Keep every prefix and both gap placements together
in a separately authorized, freshly balanced session. No old keys are
needed as observations for this contrast.

At fixed N, row, ordinal and route let Δgap(D) = score with gap before
facts minus score with gap between trains. Compare **Δgap(second) −
Δgap(first)** on upper first, retaining each component. Check actual
paired gains/losses, P(target), F/G, cue, preference and the weaker margin.
Compare inline and Workspace at fixed keys and repeat separately at both
N levels. Protect upper second and lower first, and report lower second
regardless of result.

- Relief specifically at D second, without damage at D first or the other
  ordinal, would prioritize sensitivity to the local boundary. A similar
  shift at both D levels would point to wider layout sensitivity.
- Persistence across this one-token change does not rule out a distance
  effect at other scales. Movement of the second train also changes the
  spacing between trains and how the text is grouped. This comparison
  cannot isolate pure distance, a particular attention path or semantic
  mediation. Preserve a mixed result.
- Resolve the calibration hold separately before any training. Keep the
  128 X2 joint-reversal pairs, 32 windows per arm, two independent starts,
  optimizer, loss and safety criteria unchanged. No gate change, winner,
  protected evaluation or release follows from this panel.

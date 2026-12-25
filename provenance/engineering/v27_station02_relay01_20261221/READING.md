# The twenty lower-first losses, one block at a time

[Results](README.md) · [Every score](CASES.tsv) · [Per-case sensitivity](PATHS.json) · [Fields](FIELDS.md)

Each entry in A, B and end28 gives the **actual first / second replies**,
preserving case and punctuation (all ended with EOS). A and B are
unaltered; end28 borrows just A's final prompt state for B at depth 28.
A dagger marks a first word also printed on the other platform. The
second word is always unique to this platform. Block numbers start at 0.

S/F gives success after the service slice alone, then the facts slice
alone at depth 4. The remaining bit strings show **both answers bare**
for B receiving A's states after **4, 12, 16, 20, 24, 28** blocks,
in that order. A 1 in memory and a 1 in query at the same column need
not concern the same hybrid: their complementary matches are in the
opposite direction. See [the control design](FIELDS.md).

| Block | Log · platform · ND | Printed pair | A | B | S/F | Memory | Query | End | end28 |
|---:|---|---|---|---|---|---|---|---|---|
| `7` | `s2.1.10110010 · T · 11` | `moon, fish` | `Moon / Fish` | `Fish / fish` | `00` | `100000` | `011111` | `000001` | `Moon / Fish` |
| `11` | `s2.1.10110101 · R · 01` | `moon†, fish` | `moon / fish` | `fish / fish` | `10` | `110000` | `011111` | `000111` | `moon / fish` |
| `15` | `s2.1.10110101 · R · 11` | `moon†, fish` | `moon / fish` | `fish / fish` | `11` | `111000` | `011111` | `001111` | `moon / fish` |
| `23` | `s2.1.10110101 · T · 11` | `moon†, stone` | `moon / Stone` | `Stone / Stone` | `11` | `100000` | `011111` | `000111` | `moon / Stone` |
| `27` | `s2.1.10110110 · R · 01` | `moon†, stone` | `moon / Stone` | `stone / stone` | `11` | `111000` | `011111` | `000111` | `moon / Stone` |
| `35` | `s2.1.10110110 · T · 01` | `moon†, fish` | `moon / Fish` | `fish / fish` | `00` | `100000` | `011111` | `000011` | `moon / fish` |
| `41` | `s2.2.01101000 · G · 00` | `fish†, stone` | `fish / Stone` | `Stone / Stone` | `00` | `110000` | `000111` | `000011` | `fish / Stone` |
| `43` | `s2.2.01101000 · G · 01` | `fish†, stone` | `Fish / Stone` | `Stone / Stone` | `00` | `110000` | `001111` | `000011` | `fish / Stone` |
| `45` | `s2.2.01101000 · G · 10` | `fish†, stone` | `fish / Stone` | `Stone / Stone` | `10` | `110000` | `000111` | `000011` | `fish / Stone` |
| `47` | `s2.2.01101000 · G · 11` | `fish†, stone` | `fish / Stone` | `Stone / Stone` | `10` | `110000` | `001111` | `000111` | `fish / Stone` |
| `49` | `s2.2.01101011 · G · 00` | `moon†, stone` | `moon / stone` | `Stone / stone` | `10` | `111000` | `001111` | `000111` | `moon / stone` |
| `51` | `s2.2.01101011 · G · 01` | `moon†, stone` | `Moon / Stone` | `Stone / stone` | `00` | `100000` | `011111` | `000111` | `Moon / Stone` |
| `53` | `s2.2.01101011 · G · 10` | `moon†, stone` | `moon / stone` | `Stone / stone` | `10` | `111000` | `001111` | `000111` | `moon / stone` |
| `55` | `s2.2.01101011 · G · 11` | `moon†, stone` | `moon / Stone` | `Stone / stone` | `11` | `111000` | `011111` | `000111` | `Moon / Stone` |
| `59` | `s2.3.11011010 · W · 01` | `fish, moon` | `Fish / Moon` | `Moon / Moon` | `10` | `111000` | `001111` | `000111` | `Fish / Moon` |
| `63` | `s2.3.11011010 · W · 11` | `fish, moon` | `Fish / Moon` | `Moon / Moon` | `10` | `111000` | `001111` | `000111` | `Fish / Moon` |
| `67` | `s2.3.11011101 · W · 01` | `stone†, tree` | `Stone / Tree.` | `Tree / Tree` | `10` | `110000` | `000011` | `000001` | `Stone / Tree` |
| `71` | `s2.3.11011101 · W · 11` | `stone†, tree` | `Stone / Tree.` | `Tree / Tree` | `10` | `111000` | `000001` | `000001` | `Stone / Tree` |
| `75` | `s2.3.11011110 · W · 01` | `stone†, moon` | `Stone / Moon` | `Moon / Moon` | `10` | `110000` | `001111` | `000111` | `Stone / Moon` |
| `79` | `s2.3.11011110 · W · 11` | `stone†, moon` | `Stone / Moon` | `Moon / Moon` | `10` | `110000` | `000111` | `000111` | `Stone / Moon` |

[PATHS](PATHS.json) reports the first sampled success for query vs
end. Bare is the planned measure. Additional checks require both forms
pooled in favor of each answer (pooled), no top tie on either answer
(untied), both safeguards (strict), or exact lowercase answers (literal).
Missing means no observed success on this grid; it is not a later layer.
The gap/overlap classification applies only to the observed bare curves:
at least one sampled depth with neither region sufficient between their
successes, or at least one with both sufficient separately. Adjacent means
neither happens on this grid. Nothing is interpolated between probes.

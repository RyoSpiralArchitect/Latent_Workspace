# Same weights, same questions, different read boundary

An offline contrast of the two read boundaries actually evaluated on one
frozen model and one **cut-4-trained model**, not a comparison of two
training runs. The [replay](replay.py) verifies the full original and
closed cut-4 stream hashes, unique IDs, labels, query and passage token
counts, and reconstructs the paired 2×2 tables. A question contributes once.

| Passage and body (each n=3,270) | Both correct | Only read at 4 correct | Only read at 8 correct | Neither correct |
| --- | ---: | ---: | ---: | ---: |
| Right, original | 2,455 | 260 | 119 | 436 |
| Right, cut-4 FT | 2,465 | 293 | 108 | 404 |
| Wrong, original | 1,767 | 169 | 348 | 986 |
| Wrong, cut-4 FT | 1,521 | 131 | 371 | 1,247 |

On the right passage the shallow-minus-deep net count rose from 141 to 185,
**+44**. On the wrong passage it fell from −179 to −240, **−61**.
So making the passage available at the earlier boundary changes the answer,
and can increase both help and harm. For right passages, 293 FT questions
are correct exclusively at 4 but **108 exclusively at 8**: a mean ordering
is not a universal per-question law. This intervention changes the whole
memory route after the boundary; it cannot name a failing layer, prove an
Unknown representation, or select a training depth. No checkpoint or source
was changed. Use the [matched residual swaps](../../../docs/v27/MECHANISM.md)
and the independent cut-8-trained arm for those distinct questions.

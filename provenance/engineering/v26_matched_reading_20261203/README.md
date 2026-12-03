# V26 matched reading sheet: held question, changed evidence

Read the [combined cut-4 and cut-8 sheet](READING_AB.md) or its
[literal JSON](READING_AB.json): 8 frozen questions × 2 passage conditions
× 4 model/boundary combinations = 64 recorded continuations. Both complete
SQuAD main streams passed offline replay. This does not certify the remaining
evaluations or select a winning cut. Compare trained to original **at the same
read boundary**: original Mistral itself can answer differently at 4 and 8.
The earlier [cut-4 sheet](READING_A.md) and [its JSON](READING_A.json)
(32 continuations) remain unchanged.

**Selection.** Before inspecting the selected answers we recorded
[SELECTION.json](SELECTION.json), SHA-256
`7e23550f9d1c5b07a4ce2b7e3b22485db686fb822fd1343e751f9e85ea5a0d2a`.
The [selector](select_questions.py) reads only the pinned Phase A prepared
validation data. Rank the 48 article IDs by SHA-256 of a compact JSON array
of a fixed salt, “article”, and the article ID. Keep the first eight; within
each, choose the lowest hash using “question”, the article and question ID.
No stratification by success, length, answer type or transition. This ordering
was fixed after aggregate cut-4 findings were known; it is **not** a claim of
prospective preregistration or a representative effect estimate. For examples
deliberately chosen from a positive or negative transition class, use the
[separate transition-based reading](../v26_generation_delta_20261203/README.md).

**Verification.** The [sheet generator](sheet.py) rechecks the selected IDs
and their digest, the 10,570-row original SQuAD export hash, article titles,
reference lists and cross-article partner indices against the prepared 1,000
question panel. It runs the existing [full score replay](../v26_generation_delta_20261203/replay.py)
for every included trained arm before matching any of its example responses.
That verifies original streams against the frozen Phase A terminal, the
step-32 training identity, all 5,000 matched generated answers per body per
arm and all 30,000 official scalar values. The readable questions come from
the original evaluation export with the pinned SHA-256, not from a model or
an approximate tokenizer. The JSON retains exact `text`, scored `answer`,
tokens, stop reason and scores; the Markdown prints each whole `text` as a
JSON string so whitespace, quotes and newlines are visible. A wrong article
is a fixed different source, not necessarily an explicit contradiction.
No article passage text is redistributed; the sheet adds no new grading.

Offline replay from this directory (the JSONL is the original one prepared
by [the repository's exporter](../../../scripts/export_v26_squad.py)):

```text
python3 -B select_questions.py
python3 -B sheet.py A --squad-jsonl /path/to/squad_v1_validation.jsonl
python3 -B sheet.py AB --squad-jsonl /path/to/squad_v1_validation.jsonl
```

**Dataset attribution:** Rajpurkar et al., *SQuAD v1.1*, validation split,
`rajpurkar/squad` revision `7b6d24c440a36b6815f21b70d25016731768db1f`.
Questions, titles and reference answers are from the original dataset,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), with the
fixed [dataset and sampling specification](../../../configs/v26/DEPTH_SWEEP_01.json).
Literal continuations are from the repository's matched original/FT runs.

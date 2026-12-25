# Selective evidence: a crossed **input preflight**, not a model result

[PR #37](https://github.com/RyoSpiralArchitect/Latent_Workspace/pull/37)
identified a missing comparison in the first intervention matrix. That
experiment can measure the effect of swapping assignments in a relevant
record and the effect of switching record relevance at fixed assignment.
It cannot measure how the *same assignment swap* transfers in the wrong
record. This follow-up prepares the inputs for that comparison without
modifying or rerunning the sealed experiment.

The [worked example](EXPLICIT_NEGATION_FOLLOWUP.md) asks whether a named
beacon was lit in a named trial. Both records contain “not”; it is the
assignment of the negative clause to the queried beacon that determines
Yes or No. A different trial can mention exactly the same beacons and still
leave the asked question unanswered. This makes an explicit No different
from an intended No inferred only by assuming exclusive assignments.

## What would warrant using a GPU?

1. Inspect the existing preservation and diagnostic results first. Did
   the native reader fail a fact flip that inline passes, or did a
   wrong-record lure influence the answer despite ordinary ability holding
   up? Keep missing/failed runs distinct from a measured null.
2. If the next learner decision actually needs a relevance-selective
   causal comparison, freeze independent families and a new execution
   budget before any forward. Keep both assignment-swap directions within
   each relevance level. Use the same body, cut, question and intervention
   site within each contrast; show untreated donor–recipient margins as
   well as patch shifts. Do not select a layer from the largest shift.
3. On the free-answer side keep Yes, No, Unknown and unparsed outcomes
   separate. Controlled absence of evidence is not gold No. A blanket
   increase in abstention is not success if answerable trials are lost.

This preflight is **one authored family**, not independent replications,
and contains no evidence about general intelligence or the quality of
writing. Token checks alone cannot show whether any model will use the
record. No V27 training, blind judge, release, or held reserve is involved.

## What was checked on the Mac

The [input receipt](../../configs/v27/selectivity_followup_02.json) contains
eight counterbalanced blocks (trial 7/9 × north/south queried × affirmative
or negative sentence first), four conditions per block. Across 32 cells the
intended labels are 8 Yes, 8 No, and 16 Unknown. There are four distinct
questions and eight distinct records. The native/empty question has 51
tokens, inline has 75, and each record has 22. Within each trial the
assignment changes but the record-token multiset is identical; between
trials at fixed assignment a single trial-ID token changes. The two
wrong-record assignment directions are **planned**, not executed.

Reproduce on CPU using the pinned original tokenizer (SHA-256
`e553af6fff7d7ad76e830608b218c5c0b0822998d5a1a96099a74cd3c1cb1a49`):

```sh
python3 -B scripts/prepare_v27_selectivity_inputs.py --tokenizer /path/to/tokenizer.json
python3 -B -m pytest -q tests/test_v27_selectivity_inputs.py
```

The [preparer](../../scripts/prepare_v27_selectivity_inputs.py) reproduced
receipt SHA-256 `ae591b56058b7c121ed5061165e1d4779edb078c6786ba9d5ccd69287ee2f0a6`.
The [seven tests](../../tests/test_v27_selectivity_inputs.py) passed. The
literal/token hashes concern the stimulus, not the model response; there
were **zero** generated answers and **zero** interventions for this new panel.

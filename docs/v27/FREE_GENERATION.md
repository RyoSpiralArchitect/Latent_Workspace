# Matched free-generation development bank

**Question:** Does V26 help the model follow an answer-changing piece of evidence
without treating missing evidence as a contradiction? What changes when it writes,
reasons, or explains with no passage at all? These are development diagnostics;
neither a win nor release qualification follows from a changed answer. The
[corpus](../../configs/v27/free_generation_01.json) and
[kernel / offline reader](../../scripts/v27_free_readout.py) are pinned before generation.

| Panel | Distinct source units | Decoding | New sequences: base / cut-4 FT / cut-8 FT |
| --- | --- | --- | ---: |
| Ordinary direct chat | 24 new English prompts: six each of writing, numerical reasoning, instructions and explanations | 3 shared seeds, at most 112 tokens | 72 / 72 / 72 |
| Edited record, paraphrase, neutral or absent evidence | 8 authored question families, positive and negative facts in two wordings | 2 shared seeds, at most 40 tokens | 256 / 176 / 176 |
| **Total** | **32 sources, not 824 independent examples** | Full vocabulary, temperature 0.7, top-p 0.9, EOS or cap | **328 / 248 / 248** |

For each fact family the question is unchanged. Four records (Yes/No × two
wordings) plus one nearby but uninformative record are given inline and via
the native Workspace; one empty condition has no record. The question-only
tokens in the latent and empty conditions are identical. The model can answer
**Unknown** and generate its own explanation. Neutral and explicit No are not
interchangeable. Ordinary prompts use the pinned chat template. In all cases
the next tokens are sampled freely with the existing fresh-per-answer CPU
generator. No generation is forced to start with a label; off-format answers,
EOS and cap stops stay visible. These full strings include the model's text
without cleanup; the token IDs retain special tokens too.

The original host reads each nonempty latent cell at cuts 4 **and** 8.
Each trained body reads at its own cut only. Inline, empty, and ordinary
inputs use the native no-memory bypass and are generated **once per body**;
the same base result can appear on both comparison sheets. Source instances
are deliberately synthetic, not a sample of natural language; matched words,
order counterbalancing and paraphrases are partial controls, not proof of semantics.

## Execution and offline comparison

The kernel cannot launch a model. The enclosing isolated runner owns the
qualification, source/checkpoint binding, admission and memory floors, strict
owner restore, protected no-retry role and model immutability check. The
kernel uses the existing full-prefix native generator with fresh matched
seeds, per-step inactive CUDA-cache release and unchanged resource guards.
It records the exact query/memory tokens, generated tokens, literal output,
seed and stop reason in each role's exclusive `free/free.jsonl`. Do not infer
a trained effect from a partial prefix or repeat an interrupted cell.

After verifying both role manifests, pair each trained `free/` directory with
its matching base observations; no GPU, network, model or judge is used here:

```text
python3 -B scripts/v27_free_readout.py --base RAW/base/free --arm RAW/arm_A/free --role arm_A --out NEW_A
python3 -B scripts/v27_free_readout.py --base RAW/base/free --arm RAW/arm_B/free --role arm_B --out NEW_B
```

The comparison verifies closed kernel hashes, quota, seed and exact tokenized
inputs. It writes all **248 literal answer pairs** per trained arm,
a `READING.txt` with **48 preselected pairs** (all 24 ordinary prompts plus
positive, negative and neutral native records for all eight families at seed
173), and paired numerical results. Integers and Yes/No/Unknown are parsed
only at the start; no answer-repair or judge substitution. Open writing and
explanations have **no automated quality score**. Token length, text changes
and EOS describe behavior, not quality; read literal pairs before interpreting
them. Count correct answers on *both* opposite facts and *both* paraphrases;
unparsed and confidently incorrect neutral/empty answers stay in the
denominator. Report by source family: seeds and perturbations are repeated
measures. Even a positive result on all eight families warrants independent
development replication rather than a release or an immediate longer FT.

# V26 generated-answer pairs: both trained bodies, complete main SQuAD

## Cut 8: not just a shorter way to say the original answer

Comparing original@8 with step-32 B@8 on the same 1,000 questions, the
correct-passage answer newly contained a full reference on **128** questions
and lost it on **25** (797 → 900 total). Of the 65 new exact matches, **53**
were already embedded in longer base answers and **12** had no reference span
in the original answer. Eight exact matches were lost; all eight still contained
a gold span after FT. For example, on one right-passage question the output
changed from `Sprawling (or vast)` to `Suburban`, a reference match.
At cut 4 all new exact matches already contained the span; that explanation
does not cover cut 8. A reference span matching the output is not on its
own a causal or semantic diagnosis.

| Cut 8, n=1,000 each | Exact, base → FT | Contains, base → FT | F1, base → FT | Mean answer words, base → FT | Cap without EOS, base → FT |
| --- | ---: | ---: | ---: | ---: | ---: |
| Correct passage | 25 → 82 | 797 → 900 | .3588 → .4477 | 11.62 → 10.20 | 81 → 31 |
| Wrong passage | 3 → 1 | 149 → 30 | .1024 → .0443 | 13.73 → 14.04 | 126 → 79 |
| Empty Workspace | 3 → 6 | 200 → 201 | .1259 → .1386 | 12.80 → 10.69 | 164 → 14 |
| Closed book | 22 → 59 | 205 → 197 | .1610 → .2002 | 10.49 → 7.58 | 83 → 11 |
| Inline passage | 146 → 230 | 920 → 931 | .5058 → .5622 | 9.25 → 8.35 | 35 → 18 |

Right mean F1 improved in 43/48 articles; 452 questions improved, 163
declined and 385 tied. The endpoint was nearly the same as A (.4477 vs
.4458) despite B's larger gain. On wrong articles, wording that says
information is missing rose from 263 to 658, but [literal copying of the
wrong article](../v26_passage_copy_audit_20261203/README.md) also increased.
Unlike the right route, mean answer length on this route did **not** fall.
On right passages, 818 B answers still contain a reference without matching
exactly; scanning other lines or stripping “Answer:” adds no exact matches.

[Full numbers and selection-defined examples](RESULT_B.json) ·
[span replay](SPAN_B.json) · [closed bytes](TRANSFER_B.json) ·
[paired article intervals for both arms](../v26_paired_squad_20261203/README.md) ·
[outcome-independent literal reading sheet](../v26_matched_reading_20261203/README.md).
Each body has 5,000 trained continuations (1,000 questions × five conditions).
This is the full **main** stream, not the completion of replication,
ordinary-capability checks or the V27 mechanism/free-writing run.

## Cut 4

On the **same 1,000 questions**, correct-passage Workspace answers contained
a reference span 900 times before FT and 914 after FT. They became exact
matches 49 → 70 times. **All 33 newly exact answers already contained the
gold span in the base output; all 12 losses of exact match still contained
it after FT.** This distinguishes more precise phrasing from acquiring
previously absent answer text. Containment also changed separately: 38
questions gained a span and 24 lost one. No heuristic regrading is used.

| Route, n=1,000 each | Exact, base → FT | Contains, base → FT | F1, base → FT | Mean answer words, base → FT | At 32-token cap without EOS, base → FT |
|---|---:|---:|---:|---:|---:|
| Right passage in Workspace | 49 → 70 | 900 → 914 | .4075 → .4458 | 11.64 → 10.22 | 76 → 29 |
| Wrong passage in Workspace | 1 → 0 | 69 → 13 | .0593 → .0333 | 15.14 → 14.03 | 161 → 50 |
| Empty Workspace | 3 → 2 | 200 → 204 | .1259 → .1402 | 12.80 → 10.81 | 164 → 38 |
| Closed book | 22 → 42 | 205 → 198 | .1610 → .1880 | 10.49 → 8.38 | 83 → 19 |
| Inline passage | 146 → 195 | 920 → 919 | .5058 → .5364 | 9.25 → 8.64 | 35 → 15 |

SQuAD scoring uses the first nonempty decoded line. *Exact* is the official
normalized score (articles, ASCII punctuation, case and whitespace removed);
*contains* means an entire normalized reference occurred as whole words,
not that the response was semantically correct. Only **46/1,000** FT right
answers literally equal a reference string without normalization (base: 34);
**844/1,000** contain the span but do not satisfy normalized exact match.
Of the 1,000 right answers, 438 had byte-identical decoded text and 562
differed; F1 improved on 347, fell on 121 and was unchanged on 532. Mean F1
increased within 41/48 articles and fell within 7/48; this is a descriptive
breakdown, not a confidence interval. No route produced an empty first line.

Where is the reference in those **844 embedded, nonexact right answers**?
In 257 it starts the normalized line, in 394 it ends the line, in 3 different
occurrences/aliases touch the two boundaries, and in 190 it is interior only.
Looking at every generated line instead of only the scored first one recovered
**zero** additional exact or containment successes across both models' five
routes. Removing a literal leading `Answer:` recovered zero exact successes
too. The remaining gap is not a first-line parser bug or a single removable
prefix. These are **gold-assisted** boundary counts: at inference the model
does not know which substring to choose. [Span breakdown](SPAN_A.json),
replay with `python3 -B span_location.py A`.

## What the changes do and do not support

- Absolute right F1 rose .0383, compared with .0143 for empty and .0306
  for inline. FT also shortened answers and reduced cap hits on **all five**
  routes. Improved formatting therefore cannot all be attributed to the
  Workspace. The right–wrong F1 gap grew by .0643; its two components here
  are a higher right score and a lower wrong score.
- With a fixed passage from a *different article*, an unrelated answer is
  still evaluated against the original question's gold. A narrow, published
  [lexical matcher](replay.py) for phrases like “does not provide” fired on
  **553 → 874** wrong answers, compared with **4 → 5** right answers and
  **35 → 56** empty. On 54/58 wrong-route containment losses the FT sentence
  includes such a phrase. This describes the words emitted; it does **not**
  prove that the passage lacked the answer, the model correctly knew that,
  or that responses without a matched phrase answered the question.
- For V27, separate (i) selecting the correct entity/span when evidence is
  present, (ii) returning only that span when asked to copy, and (iii)
  distinguishing unsupported from explicitly contradicted. In particular a
  larger right–wrong gap is not, by itself, a reason to train longer or force
  a more affirmative model. When asking for prose or reasoning, reward neither
  universal terseness nor automatic refusal merely because they help short QA.

## Literal generation pairs

Objectively selected: one lowest salted-ID-hash example per declared transition
class, with the complete literals (including whitespace), gold alternatives,
stop reasons and bucket sizes in [RESULT_A.json](RESULT_A.json). Two planned
classes, no-gold → exact and exact → no-gold on the right route, had **zero**
members; they are preserved. These examples illustrate counts, not frequency
estimates or human/LLM quality judgments.

- Right, *Doctor Who*, reference “Colin Baker and Sylvester McCoy”: base
  `Answer: Colin Baker and Sylvester McCoy were in Project: Lazarus.` → FT
  `Colin Baker and Sylvester McCoy`. Both stopped on EOS.
- Wrong, *Fresno, California*, reference “3.07”: base
  `The average household size in Scotland was 2.4 persons. (From the passage: "The average household size in Scotland was 2.4 persons.")`
  (token cap) → FT
  `The passage does not provide information about the average household size.`
  (EOS). Both fail the original reference comparison. This pair differentiates
  two kinds of miss even when a scalar score does not.

## Source and verification

This is **5,000** scored continuations from the cut-4-trained original
checkpoint compared with **5,000** existing same-cut base continuations,
not 5,000 independent questions, new judge ratings, or an open-ended chat
bank. No new inference was required. The readout used the same tokenized
questions, partner map and five route-specific prompts; the registered greedy
settings were seed 20261201, temperature 0, top-p 1, cap 32 including EOS.
Replication, broad free generation, cut-8 comparisons and G0 are not part
of this result; the historical FAIL and no-winner boundary are unaffected.

Sources: [locked sweep](../../../configs/v26/DEPTH_SWEEP_01.json), [trained
readout](../../../configs/v26/PASSAGE_EVAL_01.json), [original Phase A
terminal](../../pilots/v26_depth_sweep01_20261201/furnace/raw/FINISHED.json),
[trained transfer](TRANSFER_A.json), [unmodified trained outputs](MAIN_A.jsonl.gz).
Questions/reference answers are from Rajpurkar et al., **SQuAD v1.1**,
validation, fixed revision and dataset attribution/license (CC BY-SA 4.0)
in the locked sweep. The original prepared input bundle stays on the Mac and
Furnace, outside Git.

1. The primary dispatcher closes `main_squad.jsonl` before opening
   `replication_boolq.jsonl`. [collect.py](collect.py) checked that
   transition, sealed source, role, cut, original checkpoint SHA and exact
   32-step restore; required equal file hashes on both sides of the transfer
   and on the Mac before lossless compression. This is a **closed-substream**
   receipt and does not replace the later whole-role terminal.
2. Run `python3 -B replay.py A` in this directory for an offline replay.
   On another Mac without the input bundle, `python3 -B collect.py inputs`
   pulls the frozen prepared validation inputs from Furnace (no evaluation).
   The [input seal](../../../configs/v26/depth_sweep_20261201/MANIFEST.json)
   binds the original compressed bytes; the Phase A terminal binds the complete
   two original base raw streams (17,000 cells across all cuts).
3. Replay requires all 1,000 × 5 matched IDs and route/cut keys, prompt/memory
   lengths including the fixed partner, every greedy setting, token count,
   stopping reason, text-to-answer extraction and **all 30,000 gold score
   values** (exact, F1, contains × 2 models × 5,000). It reproduces the
   recorded result byte-for-byte. Neither input stream nor frozen scorer is
   edited. The additional lexical buckets are descriptive post-hoc diagnostics.

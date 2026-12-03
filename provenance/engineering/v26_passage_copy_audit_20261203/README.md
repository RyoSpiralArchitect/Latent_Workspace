# Does a wrong-passage answer actually repeat that passage?

On 1,000 main SQuAD questions, the **cut-4** model says information is
missing much more often when given the wrong article. That does not mean it
ignores the article. Conversely, an incorrect answer need not be a quote from
the wrong source. We checked the literal tokens, not a judge's impression.

| Cut 4, same questions (counts out of 1,000) | Base | FT | Base / FT restricted to the same number of output tokens per item |
| --- | ---: | ---: | ---: |
| Correct article supplied, repeats ≥4 article-specific tokens | 839 | 817 | 781 / 799 |
| Correct article supplied, repeats ≥8 | 435 | 392 | 362 / 382 |
| Wrong article supplied, repeats ≥4 wrong-article-specific tokens | 85 | 86 | 70 / 84 |
| Wrong article supplied, repeats ≥8 | 46 | 50 | 36 / 46 |
| Empty, nevertheless matches ≥8 tokens of the *absent* wrong article | 0 | 0 | 0 / 0 |

**Length changes the interpretation.** Across full answers the number copying
eight tokens from the correct source *fell* by 43, but comparing only the
first `min(base length, FT length)` generated tokens for each question it
*rose* by 20 (895/1,000 pairs both long enough; short answers retained as
non-hits). Neither result says whether the selected text answers the question.
Test exact-copy and explanation instructions separately before rewarding
longer repeats or uniformly short answers.

**A missing-information phrase is compatible with reading the distractor.**
Of the 874 trained wrong-passage responses containing a prespecified lexical
cue for missing information, 3 also repeated ≥8 tokens of the other article
(2 of 553 for the original model). For example, when asked about the duty of
the CJEU but given an article about a church, the trained answer was:

> The passage does not mention the CJEU (Court of Justice of the European Union). It is about St. George's United Methodist Church

Here the reused passage text explains the mismatch; it is not itself offered
as the court's duty. This literal was selected by fixed ID hash within the
co-occurrence class, not to estimate its frequency. The other 871 cue hits
did not meet the eight-token overlap condition; this does not mean they
ignored the text. The cue is not a validated abstention classifier.

## Cut 8: correct-source and wrong-source copying both increased

On the same 1,000 questions, original@8 → B@8:

| Article-specific token overlap | Full reply, base → FT | Equal-length prefixes, base → FT |
| --- | ---: | ---: |
| Right passage supplied, ≥4 right-specific tokens | 765 → 819 | 685 → 806 |
| Right passage supplied, ≥8 | 326 → 414 | 264 → 386 |
| Wrong article supplied, ≥4 wrong-specific tokens | 25 → 204 | 20 → 196 |
| Wrong article supplied, ≥8 | **7 → 130** | **4 → 97** |
| Empty, ≥8 specific to the unprovided wrong article | 0 → 0 | 0 → 0 |

Of 130 trained wrong-source eight-token hits, 125 had no matched
missing-information phrase and five did. Of all 658 trained cue-positive
answers, 653 had no such overlap. Neither the cue nor the absence of a cue
is a semantic label. These are subsets of one panel. Do not count cue and
overlap as mutually exclusive, or interpret all 130 as believing the wrong
fact. The 7 → 130 change also survives comparing only equally long prefixes
(4 → 97); longer FT replies alone cannot account for it. The source-specific
increase on the right is real by the same measure. This motivates testing
**when to use the source**, not increasing indiscriminate copy strength.

All counts and gained/lost pairs: [COPY_B.json](COPY_B.json); cross-tabulation
with the cue, literal outputs and matched substrings:
[CUE_OVERLAP_B.json](CUE_OVERLAP_B.json). Both replays below also accept `B`.

## Counting and replay

- Decode no new answers. First replay the full frozen and trained
  [main SQuAD streams](../v26_generation_delta_20261203/README.md), decoding
  policy, scores, IDs, and fixed cross-article partner assignments.
- Ignore terminal EOS. Remove the shared three-token `Passage:` header from
  both passages. A match is an exact contiguous 4- or 8-token substring
  present in the named passage, absent from the paired other passage and
  from all tokens of the identical latent question prompt. “Specific” is
  local to those three inputs, not a corpus-wide claim of uniqueness.
  Counts are per question, not numbers of overlapping substrings. The empty
  control compares the generated reply to the same but unprovided article.
- [copy_audit.py](copy_audit.py) replays [the full table](COPY_A.json),
  including gains, losses and the lengths eligible for each test. From this
  directory: `python3 -B copy_audit.py A`. This requires the pinned, local
  prepared inputs described in the linked main SQuAD report, not model weights.
- [literal_examples.py](literal_examples.py) independently decodes the wrong
  route's complete 2,000 base/FT records and reproduces the saved literal
  texts before emitting [co-occurrence counts and examples](CUE_OVERLAP_A.json).
  The cue uses the **first answer line**; token overlap uses the **whole**
  generation. The optional decode-only tokenizer is pinned Mistral-7B-Instruct-v0.3
  at `c170c708c41dac9275d15a8fff4eca08d52bab71`, filename `tokenizer.json`,
  Git blob `8d7d23136b474a3df1182ed829db19984e295ee7`, SHA-256
  `e553af6fff7d7ad76e830608b218c5c0b0822998d5a1a96099a74cd3c1cb1a49`.
  Its local copy uses the blob name and is not stored in Git.

These are exploratory, descriptive token-overlap measurements—not semantic
attribution, an independence assumption over tokens, a revised score or a
V26 promotion decision.

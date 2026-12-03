# V27 free answers: is an Unknown selective?

**Offline post-hoc cross-tabulation; no 7B results are claimed here.** This
supplements the [frozen free-generation panel](../../../docs/v27/FREE_GENERATION.md).
A gain on neutral records might reflect general abstention rather than better
evidence use. The official two-facts-both-correct score already penalizes
false Unknowns, but does not separate them from reversed facts or unparsed
answers. Keep its original scores and denominator intact.

For each FT body and its original model at the same read depth, this
reader builds base→FT 4×4 transition matrices (Yes, No, Unknown, unparsed)
for each route and each authored gold. Compare:

- Neutral records: **No→Unknown vs Unknown→No**. This specifically asks
  whether missing evidence was read as a negative. Yes→Unknown and unparsed
  transitions remain separate; count changes in format as such.
- Answerable records: **correct Yes→Unknown** and **correct No→Unknown**,
  and the opposite repairs. A gain in neutral Unknowns alongside losses here
  is a tradeoff, not uniformly better use of the Workspace.
- Report absolute counts and each of **eight source families**, not 176
  independent samples. Per trained arm, inline and native Workspace each
  contribute 32 gold-Yes + 32 gold-No + 16 neutral (gold-Unknown) cases.
  The 16 shared empty controls are counted **once per arm, not once per
  route**. The original-model empty outputs are also reused across arms.
  One family supplies 2 wordings × 2 seeds per answerable polarity and 2
  seeds per unanswerable route. The unit index contains every family,
  variant, route and seed for literal lookup in the original free JSONL.

Interpret gold-No as **a swapped assignment under the authored convention**.
For example, f06 says copper opens the shed and silver opens the loft; it
does not literally say that silver *cannot* open the shed. Do not silently
regrade an Unknown explanation that mentions non-exclusivity. Also do not
join individual free prompt families to the mechanistic panel: those stimuli
are different and its retained answer logits cover Yes/No, not Unknown.

## Replay once the registered run is successful

From this folder, using the Mac research environment:

`python3 -B transitions.py --raw /path/to/recovered/raw --terminal-sha256 INDEPENDENTLY_VERIFIED_SHA256`

This reads only, prints JSON, and never contacts a model, provider or
the network. It rejects a missing or unsuccessful dispatcher/role terminal,
the wrong source or plan, different terminal SHA, a mismatched consumed file,
and incomplete/duplicate matched cells. An independently verified global
terminal digest is required, not one computed from an untrusted copy itself.
Required subset: raw STARTED/FINISHED and, for **all three** roles,
STARTED/FINISHED plus free/FREE.json and free/free.jsonl. Both global and role
manifests must match the consumed bytes. The sealed parser and
`v27_free_readout.compare` replay labels, frozen corpus, source order,
decode policy, hashes and matched input IDs. Synthetic tests exercise the
four outcomes (including unparsed), shared controls, eligibility and tamper
refusal; they are not examples of model behavior.

## Five ordinary writing/instruction prompts: what the text literally satisfies

Use `python3 -B writing_checks.py --raw /path/to/recovered/raw --terminal-sha256 INDEPENDENTLY_VERIFIED_SHA256`.
This uses the same completed-run byte checks, frozen prompts/seeds and input
pairing. Each trained body is compared with its original model on **five
distinct prompts × three shared seeds = 15 matched pairs**. Each row below
represents **one** prompt, not a sample of three independent writing tasks.
The report preserves every literal, EOS/cap reason, and token count. Each
observable has its own paired met/not-met/unassessed table; there is **no
composite style, instruction-following, or quality score**.

| Prompt | Observable | Not assessed |
| --- | --- | --- |
| w02 (museum notice) | Under 55 words means at most 54. | Warmth, honesty, an appropriate alternative. |
| s01 (zipper) | Contains the standalone word “teeth”; separately, avoids the word “metal”; case-insensitive, no stemming. | Two-sentence count, clarity or age-appropriateness. |
| s02 (picnic) | Recognizably three bullet markers; separately, each recognized bullet has 1–7 words. | Safety, suitability of the food, or whether every item is sensible. No markers means unassessed bullet lengths. |
| s03 (cyclist) | At most 14 words, inclusive. | Being one sentence, correctly explaining the mechanism. |
| s05 (umbrella workshop) | Recognized numbered lines have markers 1,2,3 in order; separately, the first nonblank line starts with marker 1. | Whether those lines function as concise or useful headings. |

Word counts use Unicode alphanumeric runs, keeping internal hyphens and
straight/curly apostrophes together. Punctuation-only or empty outputs are
unassessed rather than credited for brevity. Counts cover the whole returned
text including any prefatory wording. Literal keyword matching treats hyphens
as boundaries (“metal-coated” mentions *metal*, “metallic” does not).
Bullet markers are line-initial `-`, `+`, `*` or `•` plus whitespace;
subsequent unmarked lines extend the prior item (a trailing aside may thus
be counted). Number markers require a line-initial digit string followed by
`.` or `)`, whitespace and visible content. Inline lists and some Markdown
or stylistic variants will therefore be missed; use the literals and stop
reasons to interpret differences. A shorter response or a cap-truncated
response meeting an upper bound is not evidence of better writing.

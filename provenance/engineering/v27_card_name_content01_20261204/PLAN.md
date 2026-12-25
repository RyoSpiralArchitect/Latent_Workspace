# Name, contents or line? Prospective original-model diagnostic

One **new** panel on the pinned, original Mistral-7B-Instruct-v0.3. The previous
127 observations motivate the design; never pool them with this panel or fill the
previously interrupted slot. No training, workspace inference, judge, protected D,
weight operations or automatic retries.

Four new owners reuse four specified pairs of color sets for continuity. X is the
formerly permit-associated pair, Y the formerly current-pass-associated pair for the
corresponding template. Neither X nor Y is named to the model. Independently cross
queried name (permit/current pass), queried ordered contents (X/Y), queried card's
position (printed first/second), and requested slot (first/second). Both color pairs
also take both internal orders independently. Thus 4 owners × 2^6 = 256 unique
record/question cells, 16 per name × contents × line × slot. Frozen deterministic
ordering, no result-driven subsampling.

For the name contrast, relabel both lines and the query while leaving both ordered
color lists at their physical lines. For the content contrast, keep both labels,
question and line positions but exchange the two complete ordered lists; report
whether gold changes because the lists share a color. For the line contrast, reverse
the two whole lines and keep the question and gold fixed. A slot control changes
only the requested position in the same record. Each contrast has 128 matched pairs.
These are finite, repeated measurements, not independent Bernoulli trials.

Primary record: exact lowercase gold then EOS under unchanged full-vocabulary greedy
generation (seed 47, cap 24, EOS 2). Primary error to localize: a bare lowercase or
initial-capital same-card neighbor when asking for slot two on the first printed
card. Report all four name × contents cells there, their later-line counterparts,
all other addresses, discordant matched counts in both directions, per-owner counts,
and exact examples including counterexamples. Separate invalid/missing, sentence or
length, capitalization, other-card and absent colors. No threshold for a winner.

At the same first forward (no extra model call), passively capture the full-vocabulary
greedy winner and the eight frozen one-token palette spellings. Report the lowercase
gold-minus-neighbor raw logit margin, plus a capitalization sensitivity analysis
(max of the two spellings for each color). Neither measure gives strict generation
credit. A margin is not a probability or evidence of an internal circuit.

Both routes share ID, literal question, record, instruction, gold and target IDs.
Inline: record visible to the question, empty memory. Future workspace: query has
no record or colors; memory is exactly `Record: {record}`, without the question,
gold metadata or experimental labels. The numeric inputs are frozen now; no body or
cut has been selected for that future comparison.

Keep the previous operational admission window (≥52 GiB, spread ≤0.5 GiB over ≥60 s,
GPU idle) and the unchanged 50 GiB hard floor and other physical guards. One exclusive
acquisition and offline replay. On stop preserve the prefix and missingness; do not
retry. Old FAIL, winner none, non_regression NOT_ESTABLISHED.

# V28 design aid · bounds on the original Booth routes

**Exploratory, original only.** Written after seeing the existing
[Booth baseline](../v27_booth01_original_20261226/README.md), before
computing the bounds below, during the X2-FT01 inline file check. No
trained X2 output is an input. No model calls, training, new probes,
quality gate, fitted mixture or selector. This does not amend the
[V27 comparison](../../../docs/v27/X2_FT_01.md).

## Can just picking an existing answer suffice?

On all original replies, keep native ties, misses, caps, and the exact
meaning of bare. For composed questions count how often *neither*
path gives the right first ID; split both-miss into the same wrong ID,
different IDs in the same role, and conflicting roles. Also separate
common first successes with opposite stopping behavior. Repeat for
lookup and direct. Report both vocabularies and both ordinals separately.

Across 256 eight-answer edit units and 128 sixteen-answer assignment
pairs, count how many units could be entirely correct if a hindsight
oracle could take one of the two recorded answers:

- use the same path for the entire unit;
- choose independently per display, keeping all four questions together;
- choose per visitor-and-ordinal question, sharing the decision over
  the edit and, for sixteen, the opposite assignment;
- choose independently for each reply.

The two middle constraints are **not nested**. Report both first and
bare. Include the fixed original 34/256 and 9/128 constituent strata,
not new eligibility definitions. Separate units with an unavoidable
first error from those blocked by the available continuations. A
ceiling is a bound on reusing existing answers, never a learned result.

## Can an untrained symmetric logit average recover more first IDs?

As a separate arithmetic diagnostic, use the equal mean of the two first
logits per token ID. No tuning, sampling, later tokens, sum over cases or
selection by proposed answer. For a four-word task we know both logits
for each of the eight displayed lowercase/title IDs (four letter IDs
for lookup); the projection retains one largest outside logit per path.
The mean of those outside maxima is an **upper bound** on the maximum
outside mean. Use exact native lowest-ID tie order. If the same outside
ID is maximal on both paths, its score is known; otherwise keep genuine
uncertainty. Bound first correctness rather than inventing missing scores.
Count potential new first hits when both originals miss, and losses when
both were right or one was right. No claim about the second token or a
free answer. Run no interpolation search and exclude no ties.

If a large residual persists for both mechanisms, investigate a common
internal state rather than treating an output gate as sufficient. Keep
the opposing outcome as well. Frozen-body transfer to I and W would need
separate authority and compatible first projections. No V28 launch.

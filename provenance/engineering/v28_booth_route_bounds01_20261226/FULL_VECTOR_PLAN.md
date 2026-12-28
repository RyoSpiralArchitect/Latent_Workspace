# Supplement · exact first-token arithmetic on original Booth

**Timing and scope.** The [compact bounds](PLAN.md) have already been
computed. This supplement is written after seeing them and locating
the *existing* original first vectors in the private recovery, before
computing the full-vocabulary means. No X2 training outputs, decoding,
new instructions, learned parameters, new controls or cutoffs.

- Keep [BOUNDS.json](BOUNDS.json) as obtained (SHA-256
  `02c6cee81a6bb03216679d170b31fdbcc40034974b4cee4be2e9b15f0554fd3b`).
  Rebuild the identifiers, columns, controls and intervals. Check the
  10,240 original vectors against the [terminal manifest](../v27_booth01_original_20261226/FINISHED.json)
  (PULSES SHA-256 `ac7f6eea209e828f1a07ae9b333f76bdca29b34e957ea9db16224ad81326aaf7`)
  and every first-vector hash, score projection, winner and tie set.
  Keep raw vectors off Git. Publish sufficient per-pair witnesses to
  replay the mean decision given the already-published displayed logits
  and the extra maximal outside mean. Independent verification of
  that outside maximum itself requires the original private vectors.
- Same displayed question, both routes, all 32,768 token IDs; add the
  two native values in binary64, verify exact orders at the maxima,
  divide by two, apply lowest-ID tie breaking. Score only after deciding.
  No temperature fitting, alias summation or mixing of continuations.
  Require each decision to lie inside the published compact interval.
  Count both new hits and lost hits per original first state, ties and
  outside winners; keep both vocabularies, each ordinal, the eight-
  and sixteen-answer denominators and fixed original control strata.
- For the observed common errors (notably the 120 identical misses
  on the second composed word), show which correspond to a sibling,
  another row, or neither; score matching visitor lookup and direct
  booth questions, including the joint cases where both components
  have correct starts or bare answers on both paths. Check both
  ordinals for every shared error. Describe individual exceptions,
  including any fully controlled sixteen-start mean success that
  neither route nor the per-reply selector could have supplied.

A successful mean **first ID** has no observed continuation. It is not
a bare answer. A failure of this specific symmetric mixture does not
exclude all output-level transforms or identify an internal mechanism.

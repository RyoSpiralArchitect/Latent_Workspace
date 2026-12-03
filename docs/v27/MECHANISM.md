# Does the native reader transmit the edited fact or just the presence of a passage?

Prospective **development diagnostic**, not a release criterion, new training
run or replication of the corpus result. The [fixed stimuli](../../configs/v27/mech_01.json)
and [measurement](../../scripts/v27_mech_readout.py) are separate from the
sealed runner's predecessor/weight identity, safety and qualification gates.
There are eight synthetic item families with one identical question per family;
all share an assignment template, not eight independent real-world domains.

## Experimental contrast

For example: “In record 1, is Mara assigned the blue badge?” Swap blue and
green between Mara and Ivo while keeping everything else fixed. Change only
the record number to obtain a similar-looking passage that cannot answer
the question. Cross these factors: **relevant Yes, relevant No, wrong record
Yes-like and wrong record No-like**. Each family shares *actual* query tokens
and equal packed length across all four variants. The system fails rather
than silently truncating, padding or dropping a family. Half of the families
ask about the second person. Other controls: a clearly unrelated calendar
sentence, an empty Workspace (native bypass), and both facts inline. For
irrelevant / empty passages the Yes-minus-No margin is descriptive: neither
forced choice is assigned a correct label.

Measure the original Mistral at cuts 4 and 8; measure each V26 step-32 FT
at its own cut. Take within-family, same-cut FT-minus-base differences. Each
of the four model/cut combinations has 8 × 54 = 432 native forwards;
**1,728 total, no new sequences or updates**. The native final head provides
the actual behavioral endpoint. All comparisons are fresh no-cache forwards
with the same frozen temperature-free candidate logits; ties predict No.

## Measurement and intervention

- **Read-only track:** capture the residual of the *last question token* at
  the cut and after every remaining decoder block. Decode each intermediate
  vector through **this model's** final RMSNorm and native full-vocabulary
  head, then retain the Yes-minus-No margin. Record the final lens minus the
  actual native margin, since GEMM shapes can differ. A logit lens is a
  projection; a weak early lens is not proof that information is absent.
- **Positive/negative interventions:** at four prespecified post-join
  boundaries (cut 4: 5,18,31,32; cut 8: 9,20,31,32), replace just the recipient's
  final-question residual with the donor's at that same site. All memory
  positions and earlier question positions remain recipient-native. Measure
  both fact-swap directions and both relevance-swap directions at each of
  the two plausible facts. Save unnormalized margin shifts and donor–recipient
  gaps rather than dividing by a possibly near-zero difference.
- **Identity checks:** observational hooks must reproduce the complete native
  vocabulary exactly; the nonempty latent queries must agree bit-for-bit
  **before the first reader block**. Self-patches at every tested site must
  reproduce the full logits exactly. A final-block cross-patch must produce
  the donor's entire original final-logit vector. All hooks are removed,
  including on exceptions. A terminal cross-patch is an instrumentation
  control, not evidence for final-block localization. An early intervention
  only shows sufficiency of that single position in the recipient context;
  later attention can overwrite it. It does not prove necessity or identify
  an attention head, a unique mediator, or an architectural optimum.

Each role writes literal inputs/token IDs, per-family untreated logits
(candidate values plus full-vector digest), all layer margins, per-patch
shifts and exact-control counts. Summaries count families, not conditions
or layers. After all three authenticated role directories close,
`v27_mech_readout.paired(raw)` recomputes same-depth paired changes (full
family deltas and means) from the records and checks identical input hashes.
This helper expects the enclosing frozen dispatcher/reader to verify the
terminal source and file manifests; it is not a stand-alone custody verifier.

## Conditional V27 engineering decision

The [six directed patch pairs](../../scripts/v27_mech_readout.py) do not
include `wrong_yeslike → wrong_nolike` or its reverse. The difference
between those two **unpatched** margins is available, but it is not a
transplant. A switch between right and wrong records with the assignment
held fixed answers a different question. In particular, this run cannot
establish that transfer at a specific layer is stronger for an assignment
edit in a relevant record than for the same edit in an irrelevant one.

1. If inline fails to track both opposite facts, start with the question,
   rendering and labels before changing the model. Unanswerable is not No.
2. If inline tracks but the latent endpoint does not, inspect right-record
   assignment and fixed-assignment relevance patches separately. If the
   next learning change depends on a fact-selective location, preregister a
   fresh matched assay with **both directions** of assignment swap at **both
   relevance levels**, paired across families and read cuts. Keep unpatched
   donor–recipient gaps and nonterminal shifts; terminal donor equality is
   an identity check. Do not amend the running 1,728-forward protocol.
3. If relevant facts track but wrong-record words still drive a similar
   Yes/No separation, the next comparison is **evidence relevance** at fixed
   depth, not stronger memory injection. Compare free explanations under
   irrelevant vs explicitly contradictory evidence before increasing FT.
4. If results depend on one template family, keep the observation and vary
   templates on fresh development data. Preserve ordinary generation and
   retention checks before promotion. Keep the release reserve closed.

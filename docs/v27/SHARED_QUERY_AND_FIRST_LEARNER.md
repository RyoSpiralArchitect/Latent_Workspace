# V27 design note: change the fact, then change which fact is asked for

**Development design, 2026-12-04 JST.** No change to the running V26/V27
sequence, frozen acceptance rules, or release reserve. The token checks below
were run on the Mac, not on a model.

## Which V26 gains actually need an explanation?

The [literal replay](../../provenance/engineering/v27_world_edit_attribution_20261204/ATTRIBUTION.json)
uses 32 affected world answers per route (two sides of each of 16 groups).
A repair means originally nonexact → trained exact; a loss is the reverse.
Split repairs by whether the original literal already mentioned the correct
standalone name/number. For losses inspect the trained nonexact literal.
The original model's latent-route replies come from V23 comparison01, read at
cut 4 only; no original outputs at cut 8 exist. Original-versus-cut-8 latent
comparisons therefore mix the effect of training with a change in read depth
(4 → 8).

| Route and trained body | Repairs: previously mentioned / not mentioned | Losses: still mentioned / no longer mentioned | Whole edit groups gained / lost |
| --- | ---: | ---: | ---: |
| Workspace cut 4 | 6 / 6 | 0 / 1 | 7 / 0 |
| Workspace cut 8 | 4 / 3 | 0 / 2 | 2 / 0 |
| Inline, each body separately | 0 / 1 | 0 / 0 | 1 / 0 |

Of cut 4's six repairs without a prior mention, four originals said exactly
`Not specified.` after normalization. Of its seven gained groups, two had
the target in every previously failing endpoint, four in none, and one was
mixed. Removing extra words cannot by itself produce a previously absent
name, but this does **not** establish how the model selected it. Conversely,
mentioning a name is not the same as asserting it. Read the [two contrasting
examples and all group denominators](../../provenance/engineering/v26_preservation_outcomes_20261203/WORLD_GROUPS.md).

Lack of negative examples is not a good default explanation either. In each
arm's [32 closed training windows](../../provenance/engineering/v26_phase_b_training_terminal_20261203/TERMINAL_RECEIPTS.json.gz),
filter `raw/arm_{A,B}/step{1..32}.json:rows` to CE keys starting with
`wb01-`. There were 217 affected + 207 unaffected + 100 absent + 112 unrelated
rows. The last two targeted `Not specified.`: **212/636 exposures**, but only
**848/4,097 supervised world-token positions**, because their targets are short.
These are training exposures, not 636 independent edits. This is not evidence
that the term should be upweighted. On the [closed world tests](../../provenance/engineering/v26_preservation_outcomes_20261203/WORLD_GROUPS.md),
cut 4 already produced the required exact abstention on 30/32 latent inputs
and falsely gave that exact answer on 0/64 answerable inputs.

## A question-sensitive edit using the *same two records*

In both records all three queried times and gates appear, including the gate
whose state is unknown. No record is identified as globally relevant or
irrelevant. Swap just the two assertions about being open:

| Time and gate whose state is asked for | Record 1 | Record 2 | Required change |
| --- | --- | --- | --- |
| 09:00, A | was open | was not open | Yes → No |
| 09:00, B | was not open | was open | No → Yes |
| 11:00, A | was inspected | was inspected | Unknown → Unknown |

Inspection does not establish whether a gate was open. An all-Unknown model
passes the third row and fails the other two; a generic shift toward No cannot
solve the two opposite changes. This addresses a shortcut in the [beacon
preflight](SELECTIVITY_INPUT_PREFLIGHT_02.md): a trial-ID mismatch by itself
could signal Unknown there. We retain that original test for its own question.

The [authoring fixture](../../provenance/engineering/v27_shared_query_design_20261204/assay.py)
crosses six assignments, six sentence orders and three questions: **36 records,
108 cells, one exposed family**, not 108 independent examples. Within every
question the three labels occur equally often; for every record the three
queries have different labels. All records have the same memory-token multiset.
No padding or truncation: 43 memory tokens, 52 workspace query tokens, 97
inline query tokens. The [receipt](../../provenance/engineering/v27_shared_query_design_20261204/INPUT_PREFLIGHT.json)
binds the ordered literals and token IDs.

From the repository root, replay the closed counts and verify the design receipt
without any network or model:

```sh
attr=provenance/engineering/v27_world_edit_attribution_20261204
fixture=provenance/engineering/v27_shared_query_design_20261204
python3 -B "$attr/replay.py" | cmp - "$attr/ATTRIBUTION.json"
python3 -B "$fixture/assay.py" --tokenizer /path/to/pinned/tokenizer.json --check "$fixture/INPUT_PREFLIGHT.json"
```

- Primary: 18 distinct record pairs exchange Yes and No; report success on
  **both** changed questions (each correct before and after), plus the
  unchanged third question, separately and jointly. Keep signed repairs/losses,
  literal replies and all unparsed cases.
- Secondary, no additional cells: 18 pairs each exchange Yes↔Unknown or
  No↔Unknown. The unchanged question must now stay **No** or **Yes**,
  respectively. Distinguish learning when to abstain from indiscriminate
  insensitivity to edits. These pairs reuse endpoints; do not pool them as
  additional replications. Empty/no-record answers are a separate bypass
  control, reusable once per identical question/seed/body if run.
- Limit: there are three of four time/gate combinations and exactly one of
  each state per record. Elimination or one field alone can answer some
  questions. A new family with all four combinations, repeated states,
  varied predicates and held-out phrasings is needed before claiming general
  binding. Do not train on this example or call its variants fresh replication.

## Connect a margin to an actual reply, if the queued run leaves a disagreement

The sealed [free study](FREE_GENERATION.md) and [mechanistic study](MECHANISM.md)
use different questions, renderings and source families. Agreement is
corroboration, not same-item mediation. Do not join their rows by position.

1. For a fresh shared-input comparison, take the *same* serialized
   query/memory IDs, original body vs trained body at its matched cut, decode
   policy and seed. Bind the input hashes for both readers; verify the
   untreated first-step full-logit identity under parity-matched kernels.
   If that check fails, keep the discrepancy and withhold the bridge claim.
   Inline is a capability control, not a same-input substitute for Workspace.
2. Use first-label parsing **and the verbatim continuation** on free outputs.
   Keep correct abstentions, false abstentions, unparsed strings, contradictory
   continuations, cap/EOS and lengths distinct. In particular, the V26 target
   `Not specified.` does not start with the V27 parser's `Unknown`: tag the
   literal separately; never change the old score. The pinned tokenizer
   appends ` Yes` as [6360], ` No` as [2538], and ` Unknown` as
   **[1703, 5485]** at these actual chat boundaries. The first token is not the
   full Unknown label. An optional teacher-forced sum of conditional log
   probabilities scores a particular surface string, with a length effect;
   it is neither semantic abstention probability nor free generation.
3. Only if needed to choose a learner change: preselect a **nonterminal**
   boundary before inspecting the new outcomes. For each question keep donor
   and recipient questions identical and swap only the final-question
   residual, in both record directions. Repeat on the third unaffected
   question. Include untreated, exact self/no-op and terminal donor-recovery
   controls. To ask about *generated replies*, perturb at first answer
   prediction only, then recompute subsequent steps unpatched on the literal
   generated prefix, with matched random draws; check a self-patch reproduces
   the complete unpatched generation. A difference then supports an effect of
   that intervention under this decode policy, not necessity of a layer or
   a persistent edited memory. The existing margin-only protocol does not
   run this test.

## How this changes the first learner experiment

Read the six-role V26 preservation result and sealed V27 free/mechanistic
observations first. Choose **one reversible development comparison** on a
repeatable pattern, not a universal numeric pass mark:

| Observed on the same development inputs | Next action |
| --- | --- |
| Inline fails both sides too, labels are ambiguous, or a cue/format explains the apparent failure | Fix/replace the assay on fresh families. Do not train around the question. |
| Inline binds the new facts but native misses identities; unchanged answers hold | Test where identical fact supervision is delivered (recipe below). More abstention examples are not the first lever. |
| Both bind answerable edits, but native is confidently wrong on insufficient evidence | Prioritize evidence-sufficiency at fixed depth on a fresh, matched family; score explicit No, true Unknown **and false Unknown**. Do not combine this change with a reader or copy change. |
| Names are mostly already there but instruction-dependent output boundaries fail | Try extract-only vs explain on the same facts and preserve ordinary writing. Do not globally shorten responses. |
| Ordinary reasoning/writing shows a recurring loss or directions disagree across families | Inspect the lost cases and literal matched outputs first; allow a smaller independent development check. Missing roles are missing, not negative evidence. |

The [binding training worksheet](BINDING_TRAINING_WORKSHEET.md) gives the
two-case W/Q/R evidence, a proposed window-level dose and held-out endpoints.
The [reviewed decision plan](BINDING_CALIBRATION_DECISION.md) specifies the
direct-read controls, shortcut-breaking pairs and untouched post-FT groups
needed to interpret those endpoints. Neither document is a launch plan.

**Concrete comparison for the binding branch only.** Both arms start from
the same original Mistral and one justified, fixed cut; use the same data
splits, seed, row order, optimizer, updates, answer strings/EOS and per-window
target counts. Preserve the V26 CE, preservation KL and distillation KL banks,
coefficients and their **separate** denominators. On new train-only, balanced
edit groups add the same gold-answer supervision budget to both arms:
control applies it inline, treatment through Workspace. Prepare both views
for every row; only the chosen view contributes this term. Check that memory
and question lengths fit on both routes, and report actual resource use,
per-term norms/clipping, ordinary P-KL and base-correct losses. This estimates
the **route of extra supervision**, not “additional data helps”, a unique reader
parameter, or relevance in general. It does not equate FLOPs or gradient norms.

Keep all twins/aliases/paraphrases of a group on one side of a split; author
the replication with distinct generators/predicates, not a rename of the
worked example. Read paired same-cut changes on Workspace **and** inline,
explanation quality and ordinary tasks before scaling. A coherent pattern on
fresh development families can justify a small FT; a mixed or null result
chooses the next diagnostic, not an automatic larger run. The [V26 frozen
rule](../v26/V27_BRANCHES.md), old FAIL, winner:none and unestablished general
non-regression are unchanged. The v1.0 reserve stays closed.

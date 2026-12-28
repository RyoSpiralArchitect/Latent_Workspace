# V28 · what would justify another read?

[Decision note](EDIT_SCOPE_01.md) · [V23 revival](../v23/WORKSPACE_REVIVAL.md)
· [prior development roadmap](../v23/ROADMAP_TO_1_0.md).
Design only. A branch can be worth another debugging iteration without
qualifying a learner, much less a release.

## Pick the next factor from the failure

| Observation on the frozen body | Next bounded comparison |
|---|---|
| Only the end state repairs choice and protects the rest, tracking the receiver | One temporary request update vs native S, earlier access and matched control. |
| Earlier positions matter, or only J4 works | Test wrapper vs literal request and the earliest supported contact. Do not prescribe a last-column reader. |
| A donor word, booth or row wins the conflict tests | Change binding, not update strength. Revisit assignment × ordinal supervision on disjoint worlds. |
| Only EOS, case or explanatory tails improve | A separate output-form factor; leave the mechanism question open. |
| Same target success but protected errors grow, or controls lose sensitivity | Inspect interaction and preservation; do not reward a blanket “ignore edits” rule. |
| A native or one-read control matches the improvement | Prefer it. Return to feedback only on a fresh task with a specific remaining dependency. |

Never select an answer, route, site or donor from correctness at inference.
Triage uses **development** data only. A new hypothesis gets a new card;
do not promote an exploratory correction into confirmation on its source.

## The V9 bridge: move the set of affected questions

Booth has **four distinct questions** asked twice. V9's
[relation criterion](../../configs/v9_reference/MATRIX.json) used **eight
distinct questions** per pair. Do not equate two changed *answers* in
Booth with two changed *questions*.

Use four subjects, two attributes, two records. Two subjects reference
each record. Ask each subject about both attributes. Editing one
attribute changes two answers through two distinct links; two same-record
siblings and four other-record answers must stay right. Require all
16 answers across old and new. Exchange one subject from each side:
the edited fact and eight questions stay the same but **membership**
of the affected pair moves. Require both assignments together too
(32 answers). Match lengths, vary order, and hold out entire name,
value and relation families. Include:

- A shared-value collision followed by a disambiguating edit. Separate
  structural dependence from an answer that happens not to change.
- An unseen rule graph, e.g. project → team → policy, where an explicit
  project override masks an inherited change. Derive the affected set
  by an independent literal solver. Do not impose a two-flip target
  where the rule says otherwise.
- Identity and irrelevant edits, removal, absent facts, contradiction
  and abstention, exact multi-token copy, distractors and longer gaps.
  Register explicit response conventions and a score per task beforehand.

Encode R once per canonical world side for the reuse test. Cache by
model, code, cut, dtype, position policy and complete record identity,
never by question or answer. Verify equality with fresh recomputation,
ask in both orders, and restore the first question after an intervening
one. Edits invalidate R; no question state survives. No raw record,
answer labels, donor key, fact offsets, row index or alternate answer
may bypass R on this test. J4 sees the raw record early: it is an
access control, **not** proof of deferred use. Training recomputes the
record under current weights, not a cached or detached past encoder.

## V4 bridge: make one read change the next

An earlier [D1 pilot](../../provenance/pilots/v20_deliberation_pilot_20261016/README.md)
gained over base yet truncating the K4 arm to its first steps changed
accuracy by at most 0.0005. This is the negative control to remember:
a powerful first read is not evidence for multi-step work.

If the last-position result warrants it, start with a frozen host and
a small versioned reader. A proposal at the **pre-normalization** cut:

~~~text
R = encode(record)                 # unchanged for all questions
U = encode(request)                # no gold, no other question
s0 = U[last_prompt]
for t = 1..K:
    h = s[t-1]   (feedback)   or   s0   (nonfeedback)
    delta[t] = gated_read_theta(h, U[earlier], R, phase[t])
    s[t] = s[t-1] + delta[t]
write s[K] once at the original prompt position; continue the native host
~~~

Share θ across steps; both variants get the same fixed nontrainable
phase schedule (first phase zero), scale policy, parameter shapes,
reads and one final write. The nonfeedback arm can make four
**different** reads; only feedback can condition the next one on the
previous result. Give both a real optimization budget and log measured
costs. Equal call counts alone do not establish equal useful compute
or speed. No normalized final state is fed back as an arbitrary cut
residual. Keep packing, masks, numerical operations and the full
vocabulary head in the host adapter.

Train matched K1, feedback K4 and nonfeedback K4 **separately**.
Train a fourth, query-only K4 with the same shapes and operations:
replace R **inside the update only** with a fixed content-independent
input (no access to any record-dependent summary). Leave the true R
available to the ordinary upper decoder. Keep native S and true bypass.
On the same trained K4 run truncations 1/2/3, disable feedback, and bypass the
write. Log post-cast state movement, rank, retained information,
correction scale and clipping. Use a matched amplitude control; an
accumulated larger vector is not itself an advantage from feedback.
Start with one zero factor, verify exact bypass and a finite nonzero
first gradient on a tiny nontrivial case. A double-zero gate can
disconnect the reader.

### Did the new state, rather than just the old decoder, use the edit?

The native S assay alone cannot identify the learned state. On the
same trained body with identical U, let the update read R from world
a, but give the upper decoder the ordinary prefix from world b:
`Yab = decode([R_b, U_earlier, s_K(U,R_a)])`. Cross 00/10/01/11.
Reproduce the coherent diagonals exactly. Use the two within-b
contrasts, both reciprocal directions and the interaction on fixed
word axes, as in the [scope assay](SCOPE_MATRIX_01.md). Hold the
prefix fixed when asking whether the write changes. Measure whether
the signal moves with reassignment, protecting N and O. Off-diagonal
hybrids are preference probes, not tasks with a gold answer. Without
this test a gain might come from reformulating U while **only the
existing decoder** consults the record.

Evidence for useful record-conditioned feedback needs a **joint**
advantage on fresh scope and reassignment over native S, query-only K4,
K1 and nonfeedback K4, the crossed-state evidence above and no
unacceptable protected/base losses. Require loss of the incremental
advantage when feedback is disabled at fixed weights, four phases and
matched work. Report truncation separately: removing three reads is
not isolating feedback. Bypass on a frozen host recovering
the baseline is necessary QA, not sufficient evidence. Record gains and
losses per seed; use at least three matched seeds for a confirmation
proposal, not a magic sample-size guarantee. No feedback advantage
means report the simpler access result, not “deliberation.”

## Engineering and full-update boundary

1. **First offline work.** Build a separate tiny diagnostic fixture:
   no-edit and self identity, true prefix lengths, causal mask edges,
   donor-column digests, endpoint equality, detached probes with no
   gradients, unmodified native head, exact pre/post-hook cleanup even
   on failure. Synthetic tests must catch a future answer in the query,
   an overwritten protected slot, a dead gradient, stale R and an
   always-copy donor. Keep diagnostic swaps out of training.
2. **Own the implementation.** The current [native owner](../../src/latent_workspace/native_owner.py)
   requires the exact native graph and owns host parameters; adding
   side weights to a wrapper does not register them. A learned route
   needs its own versioned graph, ownership, aliases, optimizer state,
   objective and checkpoint schema. The [X objective](../../src/latent_workspace/binding_objective.py)
   expects one word + EOS. Derive the **last prompt** site from the
   target mask (third from the end for this unpadded X layout), never
   from the end of teacher-forced text. A future answer must not
   influence any earlier read, including through the new path.
   Multi-token targets need a separately validated contract.
   Predeclare active roles by row: only rows with a qualified record
   and prompt boundary invoke the reader. On [empty-record rows](../../src/latent_workspace/preservation_bank.py)
   keep the same-body native bypass exact. The [existing gradient check](../../src/latent_workspace/native_audit.py)
   rejects any missing native gradient. Keep all host checks; distinguish
   explicitly inactive reader rows from a missing gradient on an active
   row (stop). Verify window accumulation, clipping, master and optimizer
   state, including fully inactive windows. Never fabricate a gradient.
3. **New comparison only after qualification.** Choose one factor:
   e.g. feedback vs productive nonfeedback at the same K. Start both
   from the same pinned original and matched reader initialization,
   not the better V27 checkpoint. Fix C/P/D/X row order, exposure,
   objective weights, token normalization, precision, clipping, seeds,
   costs and checkpoint choice. Keep native controls and O; compare
   each body on both read paths and with no record. Bypass the new write
   on **the same updated weights** with [R,U] intact as well: neither
   no-record nor O is this control. Compare an update
   that persists in the prompt to a first-choice-only probe separately.
   Freeze the continuation policy before training.
4. **Demonstrate control.** Require small CPU then CUDA parity and
   separate-process restart at the real boundary for **each** arm
   (payload, cursor, objective, numerical state, next update). Fresh
   snapshots, capacity and time forecasts, on-host monitoring through
   saves and hash verification are mandatory. [FT03](../v27/X2_FT_03.md)
   required 123.75 GiB free during checks, 119 GiB before training and
   50 GiB residual; do not lower these floors or assume they suffice.
   [Save-window swap on W](../../provenance/engineering/v27_x2_ft03_20261227/README.md)
   was unknown. No available capacity, backup, permission to delete or
   launch is inferred here. One owner, no retry; keep a failed arm and
   all missing observations rather than substituting a different run.

## What 1.0 would still need

Separate evidence of **use** (edits and protected answers), **holding**
(state persists when it should), **deliberation** (the feedback test)
and **consequence** (what changed in the host). In multi-turn tests
begin with the same teacher-forced history, then fixed turns and only
then same-seed free replies. Reset R and request state independently;
an early sampled-token difference is not proof of latent persistence.

Before final evaluation seal independent benchmark and generation
families, primary checkpoint, base-floor margins per task, uncertainty
and multiplicity rules. Require paired base-correct losses **as well
as** new correct answers, rationale consistency independent of final
choice, exact copying, calibrated abstention, instruction, reasoning,
writing, code and multi-turn behavior. Keep failed and truncated
outputs. Any blind review needs its own order controls, calibration,
repeats and approval. Exposed benchmarks are development evidence.
A public 1.0 would additionally require provenance, licenses, reproducible
packaging and inference checks. None is decided by Booth or this plan.

# Path 01 → X2 · the state at the word boundary matters

**Review replay.** The archived [evidence index](EVIDENCE.json) pins the
original report, recurrence and terminal. Before scoring, the reader now
checks their identities, each ordered operation (including self-copies)
and binary grades. All four tables and the table receipt reproduced byte
for byte after these checks. The [public loss panel](../v27_x2_path01_20261219/README.md)
is a subset; it cannot replay the full private acquisition. The separate
X2 witness also rejects a claimed winning palette token with probability
below 1/32,768 (up to numerical tolerance). No new acquisition or update.

**Frozen original only.** [Protocol](../v27_x2_path01_20261219/PLAN.md)
· [X2 decision](../../../docs/v27/X2_ADDRESS_01.md). Mistral-7B-Instruct-v0.3,
cut 4, BF16 eager, no cache. Intervene only at the last prompt position.
Greedy continuations are unpatched. No X2 training or Station responses.

A asks for the second word on the first line. B repeats that correct
word on the *other* line; the requested answer stays fixed. W is
Workspace current pass, I is inline permit. Each has eight ordered color
layouts × two owner choices × two bystander orders (32 pairs). They
are **different questions**, so neither their absolute scores nor their
repair counts rank the two routes.

| Final-position intervention B←A | W fixes /17 | I fixes /21 |
|---|---:|---:|
| R16: entire post-16 state |0|1|
| R17: entire post-17 state |7|15|
| A17: only attention at 17, recompute MLP |6|9|
| M17: only the MLP write at 17 |0|1|
| K17: R17, restore the receiver's attention output at 20 |2|2|
| I17: only the attention output at 20 induced by R17 |3|7|
| R19: entire post-19 state |11|16|
| A20: donor attention output at 20 |9|10|

These are **newly wrong** B replies after a correct A. Accept a bare
correct color in either case ending in EOS. Of the R17 fixes, 4 W and
8 I do not occur under either I17 or K17 alone. On 4 and 6 of those,
the sum of the two individual changes already puts the correct color
above the adjacent one. A joint-only repair need not mean special
synergy; that scalar margin does not determine the full-vocabulary token.

### What is stable beyond those errors?

On *all* pairs let F be best correct case minus best adjacent case, S
correct title minus lower. Average the two directions after reversing
the sign for B←A. R17 minus R16 changes F by −2.420 W and −6.527 I
(negative on 31/32, 32/32). Leaving out one correct color at a time:
[−2.554, −2.290] W and [−7.928, −5.787] I. The same step changes S by
+0.038 W and +0.254 I. Inline already moves at 16. The tested sites
do not establish a first onset, shared or otherwise.

For each intervention direction compare absolute endpoint distances to
the joint intervention. Count the strictly closer component below;
equal distances stay in the denominator. Each denominator of 64 is
**32 pairs in two directions**, not independent examples.

| Comparison | W | I |
|---|---:|---:|
| I17 closer than K17 to R17 on F |44/64|60/64|
| K17 closer than I17 to R17 on S |42/64|36/64|
| I19 closer than V19 to A20 on F |61/64|64/64|

I19 inserts the write obtained with the donor's final input and the
recipient's earlier positions. V19 uses the complementary combination.
W mean absolute distance to A20 on F: 0.611 vs 2.216. I: 0.867 vs
5.606. The final position includes its own key and value, plus a
question state that has already seen the context. The comparison does
not isolate Q, imply that prefix memory is dispensable or identify
a particular head. On W, I19 reproduces only 10/17 first-token changes
under A20; I sees 23/28. Closer margins are not identical answers.

The old clean records matter: of 128 identical target-repeat questions
across both lines and labels, 122 are initially correct on both routes.
82 retain both, 16 lose only inline, 18 lose only W, six lose both.
For all 128 × 2 endpoints on B←A, R17 repairs 29 but breaks 4, A20 repairs
26 and breaks 0; the latter breaks 2 on neighbor repetition. Line 2
retains all 64 target-repeat answers on both routes despite 27 W
case-only changes. This is why bystander damage, bare choice and
canonical spelling cannot be merged into a single training score.

### What to change in the design, not the model

Test whether the final position can carry a **context-conditioned
object and ordinal choice** into the next word. Use only supervised
records, never donor states or a loss on numbered Mistral layers.
The key readout is a change on the edited question **with** stability
on a different question about the same record. At a single frozen
weight state, separate failures of link lookup, direct word lookup and
composition, and use both ordinals. In particular [four-cell matches](STATION.md#what-word-could-have-come-from-which-cell)
must include the opposite object *and* opposite ordinal. Repetition can
make both wrong produce the right word. Keep the registered dose and
earlier hold. The [pilot](STATION.md) is a proposed readability check,
not an experiment conducted here.

### Local evidence index

- Execution source `fa9a4cf1ccc472846cbe010be765603cefe6d5dc`;
  terminal SHA-256 `08f341d05ae392f7f3604eb4b32c9eb45f9371cba5b0aaf46f4eb2f9376a3439`.
  One closed run, 72,448/72,448 decisions, 74,068 forwards, 15,360
  exact self checks, 4,480 historical matches, zero updates. All top
  ties retained (1,212 across the entire ledger); no cap stops.
- Offline reader revision `ef9134ccd53d41b6287c168d4319298629335235`.
  Local artifact directory `v27_x2_path01_20261219`, not included in
  this checkout. The manifest below pins selected evidence, not a
  portable model archive. Twelve official files reproduced byte-for-byte.
- 119/119 selected Mac checks pass. Wider V27 sweep: 343 pass, 25
  setup errors from pre-existing exact-history guards (11 old owner
  source, 14 older bundle tree after README revision). Unchanged test
  files pass 26/26 on the compatible `85d7f2b9` checkout. Do not add
  the two totals or bypass the guards. No 7B trainer qualification.

[Local file hashes](EVIDENCE.json). Old FAIL · winner: none · non_regression:
NOT_ESTABLISHED. No model selection, new generation bank, judge or
release claim.

# Edit scope · one question, four possible changes

[Overview](EDIT_SCOPE_01.md) · [ORDER interventions](ORDER_BRIDGE_01.md)
· [Learning decisions](READER_01.md). Proposed design. Anonymous counts
below are combinatorics, **not** an acquired sample or an approved budget.

## Match the counterfactual, not just its difficulty

[Booth-01](../../scripts/v27_booth_panel.py) never puts `gold` or `salt`
in the edited role. A word-specific suppression rule could look like
locality. Worse, in the archived W/Workspace data there are **0/256**
edits where all four pre-edit questions have unique top IDs, the same
sign of greedy safety and a safety range ≤0.5 logits. This is an
exploratory overlap check, **not** a recommended caliper. Matching I
to W on the same prompt is also not matching roles within a body.

Instead, start with **one unedited record**. Independently replace each
slot by the same fifth, absent word. Never accumulate the four edits.
Ask the same four questions in the original and each modified world.
Below, P is assigned to A, Q to B. Columns are edits; rows are questions.

| Asked | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| P first  | T | N | O1 | O2 |
| P second | N | T | O1 | O2 |
| Q first  | O1 | O2 | T | N |
| Q second | O1 | O2 | N | T |

T must change. N is the other slot at the same booth. O1/O2 are
the first/second slots at the other booth. Exchange P and Q's
assignments and **permute the dependency map, not the questions**.
Compare in both directions:

- Along a row, the same baseline prompt, state, target and margin are
  reused for every edit site within a body and policy. The replacement
  word also stays fixed. This is the primary matched contrast.
- Down a column, the same old/new records face four questions. Only the
  appropriate answer should change. Query margins here are **not**
  identical. Always retain raw baselines and losses. Between bodies,
  report paired changes on the identical prompts without selecting on
  a post-training margin.

This costs 5 × 4 = 20 composed answers per assignment per starting
board, 40 with reassignment. Each column yields eight required answers,
six protected; reassignment makes sixteen. Require original and edited
answers correct, not merely identical. A correct new target without
the old one is not a directional flip. Include the other orderings,
component questions, case, EOS, overflows, missingness and transitions
for both directions. Show unconditional scores before any selection
on baseline success.

### Exact balance without repeated baselines

For a new vocabulary family, use all `5! = 120` permutations of
`(A1,A2,B1,B2,reserve)`. The reserve is never printed. Editing slot j
swaps it with the reserve. The reverse is in the same set; every
ordered pair of distinct old/new words occurs six times at each site.
Require one-token replacements, constant lengths and literal ID-diff
checks at the intended site. Disjoint vocabularies, names, templates
and seeds belong to separately sealed development and confirmation
families. Freeze membership from inputs alone, including failures of
construction. Do not search for a vocabulary that flatters W.

| Per family × body × read policy, one case and template | Count |
|---|---:|
| Distinct displays: 120 boards × 2 assignments × 4 row orders | 960 |
| Composed prompts, or all prompts with six components per display | 3,840 / 9,600 |
| Directed question–edit contrasts, reusing outputs | 15,360 |
| Unique unordered edges before crossing factors | 240 |
| Eight-answer / sixteen-answer units across orders | 1,920 / 960 |

Store each unique answer once. A reverse edge, new question, spelling,
role or layout is not an independent family. Run a small **development**
star first. The full orbit is for balanced behavioral readout, not a
mandate to patch every tensor. Predeclare an input-balanced subset for
expensive traces and count all of its intended cells, including failed
or unavailable ones. Do not select that subset on correctness.

## Fixed quantities and moving decisions

Use the same unrestricted first-vector head and decoding rule as
[the original scorer](../../scripts/v27_booth_endpoints.py). If `A(w)`
contains both accepted first IDs, define:

- `F(w) = logsumexp(logits[A(w)])`. Track `F(new)−F(old)` on **every**
  question, freezing word identities and orientation across the entire
  edge. Also track the actual required word against the sibling, the two
  other words, EOS and the strongest outside competitor. The sibling
  can itself change; a moving rival is not a stable influence axis.
- `g(w) = max logits[A(w)] − max logits[outside A(w)]`. “Outside”
  here is **every invalid ID**, including the other displayed words;
  it is not the archived `best_vs_outside` field by itself. On protected
  rows measure pressure `g_before−g_after` for the same answer, along
  with changes of rival, unique maximum, tie set, actual chosen ID and
  bare result. On T keep both old and new scores on both sides.
- Report fixed-word log probability and full-vocabulary total variation
  (`½ Σ |p_after − p_before|`), separately from exact string and second
  token EOS. Compact rows can reconstruct the requested log probability
  as `log(pair_mass) − softplus(−margin)`, not arbitrary absent-word
  scores or full TV. Those require new vector capture.

Do **not** average signed protected pressure or signed change in a
fixed answer's log probability over the reversible orbit: each value
has its exact negative. Use `|Δg|`, TV and separate rates of adverse
pressure, reinforcement and errors, stratified by role and clamp.
Report directional events with their matched reverse, not two pieces
of independent evidence. For edit tracking use
`Δ[F(new)−F(old)]`, reversing both endpoints and word labels together.

## Locate spread without assuming an absence

Run first on frozen S, both directions, holding the prompt fixed. At
each split produce the **same final output measures**. Trace actual
native column changes as well. Log exact IDs, causal opportunities,
per-column RMS difference relative to the corresponding native state
and precision, not a sum of norms or a comparison of raw scales across
depths. Require the [identity checks](ORDER_BRIDGE_01.md) for the
shared S reference and the particular intervention, not an unrelated arm.

1. **After block 4, before contact.** Independent Q must be identical
   across the edit. In R partition the changed ID's column E from
   unchanged downstream columns D. Earlier columns are causal structural
   zeros, not evidence of locality; an empty D is unavailable. Cross
   old/new E × old/new D, with old Q. Include direct queries about each
   untouched word. Stratify by edit site and observable downstream spans;
   D can encode the edited fact redundantly, not a second changed fact.
2. **After block 5, first contact.** Trace the edit effect on the
   reader's write: `(Q5 − Q4)_edited − (Q5 − Q4)_original`.
   Identical causal prefixes must agree across questions; a common
   change there cannot identify scope. Test the aligned suffix after
   both name and ordinal are available. Hold the physical edit fixed:
   does selectivity follow the affected question under reassignment?
   Cross old/new **entire** Q5 × old/new R5.
   Compare a transferred first write with memory fixed old **and** fixed
   new. At 16 repeat the split to detect later reading or cancellation.
   If a contact claim depends on an intermediate effect being absent,
   qualify a path control that blocks later Q-to-R attention identically
   on both sides, preserves within-stream attention and tests a positive
   target response. For fixed Q5 and different R5 the blocked suffix
   must produce identical first vectors. A disabled reader that also
   destroys task competence
   cannot be evidence of filtering. Without this control restrict the
   claim to the observed pattern, not its precise timing.
3. **Before choice and at output.** Check the final residual, normalized
   state, native full vector, first ID, free suffix and EOS separately.
   A final replacement reproducing the donor's vector is instrumentation
   QA. A lens on an intermediate state does not establish native use.

At each binary split let `Yab` denote a scalar on the common axis with
the first and second streams from side a and b. Untouched endpoints
`Y00,Y11` must reproduce native vectors. Report `Y10−Y00`, `Y11−Y01`,
`Y01−Y00`, `Y11−Y10` and interaction `Y11−Y10−Y01+Y00`. For TV use
paired distributions, not subtraction of unsigned path lengths.
Complementary swaps can be identical hybrids. A null in a single
hybrid can reflect redundancy, an incompatible state or subsequent
rereading. It does not prove no information arrived. Inconsistent
world hybrids are first-choice preference probes with no unique gold;
only coherent world paths enter the eight and sixteen.

| Compatible pattern | What would support it | What rules out the stronger reading |
|---|---|---|
| ① Limited spread | The target follows the edit; exposed non-target spans and their controlled downstream effects are practically small already in R. | Structural zeros, no downstream opportunity, failed positive, or material early spread. |
| ② Narrowing at contact | Downstream R carries a consequential change, yet the write and its effects are selective for T under both memory clamps and the qualified later-read control. | The signal returns at 16, the clamps disagree, or the reader can no longer do the task. |
| ③ Pressure absorbed | A protected answer has measurable pressure `g_before−g_after > δ` with `g_after > 0`, both top IDs unique, both bare answers correct and the affected pair correct. Report the eight and sixteen alongside. | Mere equal wrong IDs, a tie (even between allowed spellings), an EOS failure, off-axis TV alone or larger positive safety. Report reinforcement separately. |

**③ is a useful outcome**, not a failed ①. Localize only as far as
the data permit: a top-choice boundary can absorb pressure even if
the circuit that generated it is unknown. Report each protected role,
mixed cases, spill causing errors, wrong-but-stable and unresolved
cases. The three patterns are not mutually exclusive architectural
classes. An early change in activations alone does not imply a
behaviorally harmful edit.

### Evidence standard

Before any confirmation labels are opened, set separate tolerances
per metric from independent engineering calibration: numerical floor
from self and sham replay, a justified practical equivalence band and
a positive transfer control with sensitivity above the floor. In the
table δ denotes a predeclared meaningful pressure in logit units, not
a multiple of the David observation. No calibrated band means
descriptive curves only. No numerical tolerance excuses a required
exact identity failure.

For confirmation, lock one contrast table, family count, seed count
and error budget in advance. Use paired differences within each
independently drawn family, equal family weighting, and intervals
resampling families with all directions/questions/layouts intact.
Report each fit seed separately; do not turn seeds × prompts into
independent worlds. Require the simultaneous interval entirely inside
the equivalence band for “small”, entirely beyond it in the stated
direction for “material”; otherwise unresolved. Keep worst layouts
and raw denominators, no missing-as-success and no conclusions from
a single vocabulary family. A hard failure is recorded, not silently
replaced by a smaller or easier panel.

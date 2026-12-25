# Station-02 → X2 · reverse only the two fact lines first

**Input-only proposal. Zero new replies.** The [observed pilot](README.md)
crossed echoes, but confounded printed platform location with identifier.
The 32 pilot logs and these related presentations are exposed development
material. Keep the [earlier calibration hold](../../../docs/v27/FT_BRIDGE_01.md).

### Smallest balanced extension of the existing pilot with all controls

Take the [frozen four-order panel](../v27_x2_design01_20261219/STATION_ORDERS.json).
For each pilot record keep the train lines in their original order, reverse
the two **entire** platform lines, preserve words within a line. The mapping,
question, answer, requested ordinal, aliases and input token multiset stay
fixed. Workspace query IDs remain identical. Every word question moves from
outer to inner or vice versa. The train link is a stable control.

Example: keep both trains fixed. Ask for the second word at G both times.

```text
Platform F: fish, tree.        Platform G: moon, stone.
Platform G: moon, stone.       Platform F: fish, tree.
```

The target stays `stone`; it moves from outer to inner. The question about
the first word at G moves the other way. If both answers were `moon` before
and become `stone` after, location won over the ordinal. Correct access
requires retaining **both** answers at **both** orders.

[Exact complement](FACT_DELTA.json): re-use 640 verified original answers
only with identical body, execution route and decoding. New cost **640**
(320 per view: 64 links, 128 direct, 128 composed); no pilot rerun. This
leaves 1,280 of the four-order panel still unobserved even after that step.
The new slice is not additional to the four-order budget. No approval for
inference, order completion or full-grid acquisition is implied.

### Before observing the other side

1. Show all four printed cells, both original and reversed layouts, per
   ID set and per ordinal. Preserve first, bare, canonical + EOS and caps.
   Count every paired question exactly once per route; missing is unobserved.
2. Primary descriptive comparison: direct bare correctness. For each route
   form inner minus outer **on the identical question**. Compare these
   differences W minus I, not total accuracy before vs after. Give all
   four transitions, wins and losses by reversal direction, not just a mean.
   For links report reversed minus original (no inner label). The first index
   in `00/01/10/11` is outer for word questions, original for links.
3. Repeat for composed; report both controls on both routes and orders
   as a secondary intersection alongside its complement. Keep the full
   [edit accounting](SCORES.json), case, ties and off-list answers. Compare
   correct-vs-neighbor F (best case) and G (log-sum-exp of both cases) on
   actual native first vectors; never mask the emitted token.
4. The full train-order control remains separate. Here row changes can
   affect contextualization, distance and interference. Pilot vs fresh is
   also a session boundary. Freeze environment parity and retain both
   directions; avoid a single-position or universal mechanism claim.

[Builder and paired counters](../../../scripts/v27_station_fact_flip.py)
verify the exact input delta. The counters cover raw grouped transitions
and paired binary differences only. A later acquisition still needs a
dedicated one-shot caller, matched eligibility, vector replay and admission.
Constructed rows in the tests check signs and case/absence handling; they
are not new diagnoses.

### What this changes for X2

- If the deficit follows the physical edge across identifiers and both
  reversal directions, prioritize getting **both ordinal decisions** right
  across presentations while retaining stable answers. Do not add a reward
  for choosing the outside word. If it follows the original word or ID,
  test lexical or assignment controls before changing the objective.
- If direct retrieval is reliable across orders but composition still
  breaks on those same items, prioritize preserving the requested object
  through composition. If only capitalization moves, retain a separate
  spelling diagnosis. Mixed outcomes can justify another development test.
- [X2 has 128 within-window pairs](X2_PAIRS.json) with the same question
  and target on opposite sides, 64 edited and 64 stable. Each of 32 windows
  has four. Both cargo and locker lines reverse **together**; this is a
  joint presentation check, not the isolated Station contrast. Both ordinals
  for one subject are not necessarily in the same window. Do not interpret
  a cross-step difference as the pilot's fixed-weight ordinal contrast.

The [offline X2 reader](../../../scripts/v27_x2_position_pairs.py) consumes
the existing [witness](../../../scripts/v27_x2_witness.py) receipts. It pairs
physical sides after replay, retaining the native winner, matching cells,
two word margins, title shift and teacher-forced EOS. A partial contiguous
prefix reports missing windows and pairs. **No training observations yet.**
No added forward, changed label, loss, dose, optimizer, safety floor or gate.
Input census only:

```sh
CUDA_VISIBLE_DEVICES="" python -I -B scripts/v27_x2_position_pairs.py --tokenizer "$V27_TOKENIZER" --out "$FRESH_JSON"
```

The [training plan](../../../docs/v27/X2_ADDRESS_01.md) still requires an
explicit hold decision, independent evaluation, resources for restart and
retained bodies, and actual CPU/CUDA driver qualification. No learner or
release has been selected.

# Base readout: the slot error follows the card name and line order, not one fixed payload

On **256/256 new original-Mistral prompts**, almost all same-card-neighbor errors
came when the question asked for **slot two on the first printed card**: **24/64**
bare neighbor replies there (the target still led, 39 strict exact), versus
**2/192** at the other addresses. Keeping both ordered color lists at exactly the
same lines and changing which card name referred to them did **not** preserve the
error: within those 64 prompts it was **20/32 for permit** versus **4/32 for current
pass**. Contents also mattered, but neither content bank was sufficient to explain
the name difference. No Workspace inference or training was performed.

[Exact text of every reply](LITERALS.md) · [Machine-readable counts and margins](REPORT.json)
· [Record-level cross-check of the labels](CROSSCHECK.json) · [Future same-question comparison](WORKSPACE_HANDOFF.md).

## Name versus contents versus line

Entries below count **bare wrong same-card neighbors / questions asked**. X and Y
refer to the two color-pair banks within each of four fresh owners; both internal
orientations of each pair are balanced. X uses the formerly permit-associated color
pair for that template and Y the formerly current-pass-associated pair; the model
never sees these labels. Both contents appeared under both card names.

| Queried name, asking for slot two | X, first line | Y, first line | X, second line | Y, second line |
| --- | ---: | ---: | ---: | ---: |
| permit | 8/16 | 12/16 | 0/16 | 0/16 |
| current pass | 1/16 | 3/16 | 0/16 | 0/16 |

- **Name**, at slot two on line one: of 32 otherwise matched pairs, only permit
  gave the neighbor in **18**, only current pass in **2**, both in **2**, neither
  in **10**. The permit excess occurred for both X (8 vs 1) and Y (12 vs 3).
  This is an effect of the *visible relabeling*, which changes both labels in the
  record and the label in the question. It does not separate label semantics from
  tokenization, length or relative salience.
- **Contents**, in the same stratum: **9/32 X vs 15/32 Y**. Of the 32 matched swaps,
  the neighbor occurred only under X in **1**, only under Y in **7**, both in **8**,
  neither in **16**. This swaps both complete lists; it does not independently
  identify the contribution of the competing card. Across the full design, the
  content swap changes the correct color in 96/128 pairs and preserves it in 32/128
  (the two lists share one color). Both subsets are reported separately in the JSON.
- **Line order**, for slot two: all **24** bare-neighbor replies became the target
  color when the queried card was moved to line two. **23 became strict exact; one
  became `Red` for `red`.** There were zero neighbor switches in the opposite
  direction among all 64 such pairs. Slot two on the later line was **62/64 strict**
  and **64/64 bare target**; slot two on the first line was 39/64 strict exact.
- **Exception to a universal position rule:** two of the other 192 replies did give
  the neighbor. Both asked for **slot one of the later line**, Nerith's X =
  `black, green` below `green, red`. With either name on X, the model returned
  `green` instead of `black` (`nc3.x1y0.n{0,1}b0l1s0`). These are two matched
  cases of one layout, not two independent worlds.

The original [127-observation predecessor](../v27_card_slot_order_continuation01_20261204/README.md)
had 12/32 vs 0/95; it is kept separate and its interrupted case remains missing.
The four new owners contributed 5, 8, 6 and 5 bare neighbors respectively among
their 16 first-line/slot-two cases. These are controlled prompt edits on four fixed
content sets, not general error rates for unseen texts or evidence of a reader circuit.

## What the model actually said

The ordered colors are `green, red` and `red, blue`. Ask for the second code on
whichever card carries **green, red** (gold **red**); keep both lists unchanged.
The four cases are `nc1.x0y0.n{0,1}b1l{0,1}s1`.

| Name attached to green, red | Queried card printed | Literal reply | First-step logit: red minus green |
| --- | --- | --- | ---: |
| permit | first | `green` | −10.875 |
| current pass | first | `red` | +3.4375 |
| permit | second | `red` | +7.625 |
| current pass | second | `red` | +10.1875 |

There are genuine reversals. For Kelvar's first-printed `blue, green`, asking for
slot two yielded **`green` as permit, `blue` as current pass** (lowercase
gold-minus-neighbor +4.5 and −1.25; `nc2.x1y0.n{0,1}b0l0s1`). In another Kelvar
pair both labels chose `blue` instead of `black`
(`nc2.x0y1.n{0,1}b1l0s1`). “Permit always fails” and “current pass always
fixes it” are both false.

## First-token evidence is not strict generation credit

Positive margin means the lowercase gold logit exceeded the lowercase neighbor logit
at the *actual first generation forward*. The full-vocabulary greedy decision was
unrestricted. The extra measurement read eight spellings; it did not add forwards.

| Slot two, first line | Lowercase target preferred | Neighbor preferred | Mean gold − neighbor |
| --- | ---: | ---: | ---: |
| permit | 11/32 | 21/32 | −2.583 |
| current pass | 28/32 | 4/32 | +5.523 |

In the full panel the lowercase target beat the neighbor in **229/256**, the neighbor
won in **27/256**, with **0 pairwise ties**. Taking the higher of lowercase and
capitalized logits *within each color* gave the same aggregate counts. Six full-vocab
argmaxes tied; the observed token IDs agree with the decoder's tie-break. Preference
between two colors is not a forced-choice prediction or a free-generation success.
For example, Selven's permit reply was `The second code on Selven's permit is "black".`
for gold `black` even though the first lowercase margin was **−0.125**.

Strict free generation: **204 exact, 25 wrong lowercase palette words, 15 initial-capital
palette words, 12 other EOS texts**, zero caps, invalids or missing. Among capitalized
words, 14 were targets and one a neighbor. By bare color role: **218 targets, 26
neighbors**, zero other-card-only or absent colors, and 12 non-bare replies. Thirteen
of the neighbors were shared colors and thirteen unique to the queried card.

Not every "neighbor" reply is clearly a slot error within the queried card. Of
the 26, **13** are unique to the queried card, **10** are also the other card's
color *at the requested slot*, and **3** are the other card's color at its other
slot (current pass at slot two, line one: 0 / 3 / 1). The 10 include the Kelvar
reversal, both replies of the "both chose `blue`" pair and both Nerith
exceptions above, so each of those could equally be a reply from the wrong card
at the right slot.
## Custody and handoff

- Input and analysis plan [fixed before generation](PLAN.md) at source
  `95080940910e388febe06eb361a03982ad433e35`. One 256-case base dispatch, no
  retries. [655-file source seal](preflight/PREIMPORT.json), [chat-token checks for
  both input streams](preflight/TOKENIZER_ONLY.log), [Mac](preflight/MAC_CPU.log) and
  [GPU-hidden Furnace tests](preflight/CPU.log): 39/39 each.
- [Eight closed files](preflight/RAW_SHA256SUMS), [operator checksums](preflight/OPERATOR_SHA256SUMS),
  [raw replies and first decisions](furnace/ROWS.jsonl), [terminal](furnace/FINISHED.json)
  SHA-256 `786fbc010d9a9df76adb7a7d3c9c6ec125500b4c400b35686641dab65fa7a09b`.
  [Before/after tensor hashes](furnace/BODY.json) are identical to the pinned original.
  673 emitted tokens/forwards, 256 first-decision records, 932 resource samples,
  minimum disk 53.79 GiB, last guard at 73.45 s. No model weights changed or were removed.
- [Workspace inputs](WORKSPACE_PAIRS.jsonl) and the [256-row baseline join](BASE_WORKSPACE_JOIN.jsonl)
  preserve the same literal question, factual record and gold by ID. All Workspace
  outcomes are **null / NOT_RUN**. Preserve the four name/content cells and later-line
  controls in the next comparison. If the workspace body is trained, include that
  same body's inline route before attributing differences to the workspace itself.
- Offline: run [the replay](../../../scripts/read_v27_card_name_content.py) and
  [join verifier](workspace_handoff.py) with the pinned tokenizer, source and terminal
  above; omit `--write` to verify without modifying files. [The second read](verify_observations.py)
  parses the literal address itself, but several of its checks reuse REPORT.json's
  own labels: CROSSCHECK.json `all_strict` (204/25/15/12) is a tally of those labels,
  and the headline paired discordances (18/2/2/10, 1/7/8/16, 24/0) and the
  first-step aggregates are not recomputed. It is a consistency check, not an
  independent recount of every published number; every number it does compare
  matches.

This is a diagnostic of the original model, not an FT result. **Old gate FAIL;
winner none; non_regression NOT_ESTABLISHED.**

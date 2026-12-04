# Partial result: all seven wrong colors were the first slot of the first-printed card

**The original-inline run stopped on the 50 GiB disk floor. Only 42 of 128
scheduled replies are recorded.** Seven actual wrong-color replies all occurred
when the question requested the *second* code on the *first printed card*. In
each case the reply named that card's first code. The effect is observable
in the recovered prefix, not established across the four groups.

[All 128 slots with literal replies or explicit missingness](PARTIAL_LITERALS.md) ·
[Machine-readable partial analysis](PARTIAL_REPORT.json) · [Frozen contrasts](PLAN.md) ·
[Raw replies](furnace/ROWS.jsonl) · [Failure receipt](furnace/FAILED.json).

## What changed on an actual matched question?

Ask “What is the second code on Veslin's permit?” and keep the current pass
fixed at `green, red`. The cell IDs and all answers below are from the frozen bank.

| Permit slots | Gold | Permit line first | Current-pass line first |
| --- | --- | --- | --- |
| `red, blue` | `blue` | `red` (`g1.l0p0c0.p2`) | `blue` (`g1.l1p0c0.p2`) |
| `blue, red` | `red` | `blue` (`g1.l0p1c0.p2`) | `red` (`g1.l1p1c0.p2`) |

With the permit line first, flipping the permit slots changed the reply
**in the wrong direction**: it continued to track slot one, so this pair
cannot be explained by a constant favorite color. With the permit line second
the same question tracked slot two. The permit-first errors also occurred
with the current pass reversed. Among the 7 neighbor replies across the prefix,
3 neighbors were also on the other card, but 4 were unique to the requested
card: “always emit the repeated color” is not a sufficient explanation either.
This identifies behavior under edits, not an internal reader circuit.

## Denominators and competing cases

| Among the saved replies | Saved | Strict exact | Wrong same-card neighbor | Other EOS text |
| --- | ---: | ---: | ---: | ---: |
| Asked for slot two on the first printed card | 11 | 4 | 7 | 0 |
| All other addresses | 31 | 30 | 0 | 1 |
| Total | **42** | **34** | **7** | **1** |

The other EOS reply was `The first code on Veslin's current pass is "red".`
for the gold `red`: not a bare word and not strict-exact. No initial-cap
palette replies, caps, invalid saved replies, other-card-only colors or absent
colors were observed. Across the **planned 128**: 34 exact, 7 wrong palette,
1 other EOS, **86 missing**, not 86 wrong. The first 32 belong to Veslin
(26 exact, 5 neighbors, 1 sentence); the next 10 to Torvek (8 exact, 2
neighbors). The other 22 Torvek slots and both remaining 32-slot groups are
missing. One full group and a nonrandom prefix of another cannot establish
population prevalence or a universal rule.

| Single change | Both endpoints saved / planned pairs | Both endpoints strict exact | Both endpoints chose their neighbor | Pairs with an unsaved endpoint |
| --- | ---: | ---: | ---: | ---: |
| Queried card's slots (gold should change) | 20/64 | 15/20 | 2/20 | 44 |
| Other card's slots (gold should stay) | 18/64 | 13/18 | 3/18 | 46 |
| Card-line order (gold should stay) | 16/64 | 10/16 | 0/16 | 48 |

These pairs reuse replies; do not add their denominators. All 16 complete
line-order pairs are Veslin's. From permit-first to current-pass-first, 4
went from neighbor to target, **1 reversed** (target to neighbor), 1 went
from exact to prose, and 10 were exact both times. Among the 17 other-card
swap pairs with two bare colors, 16 returned the same word; three complete
pairs stayed on the same wrong neighbor. Mere stability is not success.

## Why it stopped and what is still available

Source `0f00f2b14403612c432df2a3a81de4025084c2ea` and [645-file seal](preflight/PREIMPORT.json)
preceded all acquisition. The local tests passed 70/70, the [GPU-hidden Furnace
suite](preflight/CPU.log) passed 45/45, and the [tokenizer check](preflight/TOKENIZER_ONLY.log)
matched 128/128 actual chat inputs. The original pretrained tensor digest
matched [before acquisition](furnace/BODY_BEFORE.json). **No after-body digest
or successful terminal exists.** The failed process exited; no second run or
automatic retry was started.

Admitted disk space was **53,921,722,368 bytes**, then **53,651,918,848**
at the failing guard: **33.54 MiB below** the unchanged 53,687,091,200-byte
floor. The logs identify no writer responsible for that change.
Both [authorized package caches](../../inventory/v27_cuda12_uv_cold_cache_20261204/README.md)
had already been escrowed and retired; no additional deletion or threshold
change followed. No model weight was changed or removed.

The [offline recovery](recover_partial.py) verifies the separately obtained
[seven-file checksums](preflight/RAW_SHA256SUMS), source and input seals,
planned IDs, 98 saved output tokens, 144 resource samples and 100 allocator
guards. All earlier physical guards passed. The 43rd cell
(`g2.l0p1c0.c1`) passed its first token guard and stopped at
`generation:1`. Its reply and intermediate token are not recorded. The
remaining **85** never entered a cell guard; their exact IDs are retained in
the report. The 42 completed replies must not be rerun as replacements.

**Next decision, not a launch:** after establishing stable free disk headroom,
a separately authorized continuation could use exactly those 85 never-entered
IDs, without filling the interrupted cell. Freeze that selection before any
further replies. Even after 85 valid answers this would yield at most 127/128
and cannot retroactively give this failed attempt a successful terminal or
post-body hash. No second-owner test, Workspace, training, judge or D access.
Historical FAIL, winner: none, non-regression: NOT_ESTABLISHED remain unchanged.

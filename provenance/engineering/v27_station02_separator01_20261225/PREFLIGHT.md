# SEP01 preflight · assigned separators

[Plan](PLAN.md) · [Frozen 768-cell ledger](CELLS.jsonl) ·
[Prior motivation](../v27_station02_tail01_20261221/NEXT.md)

**This is a pre-acquisition record. It contains no SEP01 inference results.**
Neither prior controls nor synthetic tests count toward new completions.

## What can be established before running

The previous [TAIL01 support](../v27_station02_tail01_20261221/SUPPORT.jsonl)
contains 16 exactly crossed memory backgrounds. On those, the old
`moon`/`Moon` subset has 256 conditional completions. Only the first
token was supplied in that run. All 128 Q1 controls stopped immediately;
on Q2, 24 stopped and 104 continued. These **old, self-selected** choices
are a replay check. There is no old Q1 continuation to match.

| Previously chosen Q2 boundary | Paths | Backgrounds | Next free ID follows printed word 2 | Mention anywhere after boundary | Capped |
|---|---:|---:|---:|---:|---:|
| Comma | 10 | 7 | 8 | 9 | 3 |
| Space + open parenthesis | 86 | 16 | 0 | 5 | 13 |
| Newline | 8 | 5 | 0 | 0 | 8 |

Counts overlap by background. The 12 commas in the [whole earlier
panel](../v27_station02_tail01_20261221/README.md) are not the ten
on this crossed subset. The 104 paths contain **1,513 decisions after
the separator**. SEP01 must actually decode those paths anew and match
every observed ID, decision record, stop and literal reply. Of the 768
planned completions, 664 start from combinations not previously tested.
A supplied boundary is not evidence of any preference for producing it.

## Source and inputs

- Isolated execution source `06c07a5a7a8da97811aff05c430e7e4d52595e08`,
  tree `15e2a3001608bced84bfd1d134abedd052bebde9`. The 959 files of
  the TAIL01 execution seal are byte-identical; four new materialized
  files make 963. The derived analysis and prior replies are separate.
- Frozen selection commit `19d639a9a590d4d0fa4b33f33c66aa7b0d0b4956`,
  SHA-256 of [CELLS](CELLS.jsonl):
  `d74d95acb18d9dba2f1bd90ecce6cbbadff39221a11f2cd5c60b203a0502ca9a`.
- The [panel builder](../../../scripts/v27_station_separator_panel.py)
  joins the original 320 prompts by key, rechecks masked memory and
  query identities, and verifies actual tokenizer IDs. The
  [runner](../../../scripts/run_v27_station_separator.py) receives
  only that original prompt ledger. Use the unchanged body, native
  graph, source guard, tokenizer and resource checks from TAIL01.
- No acquisition if the five-sample window fails. It requires ≥52 GiB
  disk free (≤0.5 GiB spread), ≥100 GiB host available, ≥31 GiB GPU
  free with no compute clients, over at least 60 seconds, then a
  passing just-before check. Disk must stay ≥50 GiB during the run.
  Never treat a preflight as a terminal or substitute a partial output.

## Verification without a model

Set `V27_TOKENIZER` to the original tokenizer JSON and `RELAY_PROMPTS`
to the private RELAY01 proposal directory. At the report checkout:

```sh
python -I -B scripts/v27_station_separator_panel.py --tokenizer "$V27_TOKENIZER" --parent "$RELAY_PROMPTS" --verify-only
python -B -m pytest -q -p no:cacheprovider tests/test_v27_station_separator.py tests/test_v27_station_separator_analysis.py
```

The tests use an untrained miniature CPU fixture, previous controls,
and synthetic outcomes. They check the two-ID cap, question and fact
pairing, tamper rejection, and that a preference shift without a top
choice does not count as following the exchange. After successful
acquisition, verify the native folder at the isolated execution source
before using the [report analysis](../../../scripts/analyze_v27_station_separator.py).
Only interpret results on exact replay. X2 calibration and full FT
remain on hold. Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.

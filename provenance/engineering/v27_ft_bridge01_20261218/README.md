# X2 bridge: does observing more alternatives change the update?

[Design and rationale](../../../docs/v27/FT_BRIDGE_01.md) · [X1](DESIGN.md) · [X2](../v27_ft_address02_20261218/DESIGN.md) · [Meter check](compare_meters.py)

**Small CPU fixture only.** The literal X2 bank contributes 256 training
rows / 512 targets per route. This test uses 176 synthetic legacy rows
and a random six-block Mistral fixture (width 16, BF16, vocabulary 32,768,
cut 4). It does not use the 2,259 real legacy rows or pretrained weights.

A fresh review found that a four-ID observation could swap a title and an
adjacent word without changing the first ID. At
`b6dfd07c18892e7930ccad59a07aba3125b55604` both widths validate the
literal alternatives against the verified book before opening the window.
The owner uses a snapshot even if a guard mutates the supplied mapping.
Only tiny synthetic vocabularies below the first compass ID may omit the
book when observing. The material selector is required explicitly.

- Mac: 61 focused CPU tests passed. Both literal 32k scratch attempts
  stopped at the existing teacher normalization check (2e-6). No tolerance
  change, no student result on Mac.
- Linux x86 CPU: separate processes for [four](scratch4/FINISHED.json)
  and [eight](scratch8/FINISHED.json) observed tokens. Each ran inline and
  Workspace from the same initial model, 32 updates per route. Across widths,
  core row, step and native hashes agree on 64/64 records; measurement
  hashes differ as intended. Actual payload digests agree at 16 and 32.
  Within each process the step-16 in-memory restore reproduced step 17
  with the meter off. This is **not** a new-process disk resume.
- All four step journals match their pre-hardening counterparts at
  `f623555203e178531522f7c4ac16b89256ba89f7` byte for byte.
  The terminal files do not: only the deliberately unseeded
  `initial_streams_only_counterfactual` differs within each arm.

Recount with `python -I -B provenance/engineering/v27_ft_bridge01_20261218/compare_meters.py`.
The pins cover this run only. For a new scratch run, use the commands in
the design, once per width and with different fresh output paths.
No CUDA training, original-model update or calibration override.
Historical FAIL · winner: none · non_regression: NOT_ESTABLISHED.

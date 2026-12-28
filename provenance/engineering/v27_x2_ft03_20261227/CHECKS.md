# V27 X2-FT03 · paired 7B check results

[Device qualification](QUALIFICATION.md) · [Furnace audit](CHECKS_VERIFICATION.json) ·
[Portable records](CHECKS_RECEIPTS.json.gz) · [Offline replay](CHECKS_REPLAY.json) ·
[Descriptive timers](CHECKS_TIMES.json)

**Two exact separate-process replays, six engineering updates, zero scientific
updates in this phase.** This is not a quality comparison. Original expression
gate FAIL · winner: none · non_regression: NOT_ESTABLISHED.

## Numerical identity

- Same original Mistral-7B-Instruct-v0.3. Both identity schemes match. Fresh
  teacher P: 89 rows / 18,727 targets. D: 1,796 rows / 6,769 targets. All 1,885
  same-weight checks were bitwise; both prior bank identities were recovered.
- Inline starts with exactly the FT01 initial state, execution and numerical
  step-one file, including the 69 per-row cumulative gradient hashes. Same
  initial state and execution on Workspace. The 61 legacy rows before the first
  X trailer agree exactly. Only the eight X teaching inputs change route.
- Within each route the first checkpoint was read by a different process.
  It produced the same 74 second-window row receipts, state and payload digest
  as continuing in memory. The two check files were separately streamed for
  full SHA-256 verification. Check bodies are not scientific starts or backups.

## Memory and time

| Role | Entry RAM GiB | Minimum journal RAM GiB | Minimum free GPU GiB | Minimum disk after reserve GiB | Elapsed s |
| --- | ---: | ---: | ---: | ---: | ---: |
| teacher | 115.74 | 111.13 | 16.08 | 50.77 | 308.9 |
| canary_I | 114.67 | 58.43 | 16.94 | 52.40 | 1140.4 |
| replay_I | 117.86 | 59.30 | 16.94 | 53.39 | 660.4 |
| canary_W | 117.73 | 58.70 | 16.94 | 53.39 | 1144.8 |
| replay_W | 117.90 | 59.63 | 16.94 | 58.37 | 649.2 |

RAM is sampled available system memory. Disk subtracts each recorded forecast;
neither represents a continuous guarantee. The first inline update ended at
**87.46 GiB** available versus **40.72 GiB** for FT01.
The adjacent pre-write journal read was
87.46 GiB. The actual 56.00 GiB admission
was a separate successful read. Each update returned unused pinned memory after
taking the gradients, then across 14 conversion groups. The group target is not
a bound on a single tensor. Do not equate allocator bytes with OS availability.

| Matched first inline step (s) | FT01 | FT03 |
| --- | ---: | ---: |
| Rows including spill, excluding hash interval | 188.64 | 187.75 |
| Per-row hash intervals | 506.96 | 222.49 |
| Update and state check | 104.90 | 62.63 |
| Row + update, excluding hash intervals | 293.54 | 250.38 |

No save IO is included in this table. Available memory and host load changed too;
this comparison cannot isolate the effect of the engineering patch. Only the
prespecified second-window row times and the slower of each arm's first two
updates feed the launch forecast. Including 600 s overhead, I:
9436.7 s; W: 9397.5 s.
Both are below 11,520 s per arm; the hard per-role limit remains 14,400 s.

## Separate host observations, not a gate

[Samples](HOST_SAMPLES.json) · [Window definitions and file timestamps](HOST_OBSERVATIONS.json)

The external series began during the teacher phase. An approximate save
window runs from the first timing file's modification second to the end of
the checkpoint receipt's modification second. This includes other work.
All values are host-wide, not attributable to a particular process.

| Window | Samples | Min available GiB | Min swap free GiB | Samples with no free swap |
| --- | ---: | ---: | ---: | ---: |
| I | 27 | 61.67 | 0.00 | 9 |
| W | 29 | 62.68 | 2.82 | 0 |

The brief zero-free-swap observations on I were not replicated in the W
window. They do not establish paging cost, an OOM, or a route effect.
The [offline timer calculation](elapsed.py) and the resource journals retain
their distinct denominators. External samples do not replace the source,
replay, timing, file-integrity, retirement and resource gates.

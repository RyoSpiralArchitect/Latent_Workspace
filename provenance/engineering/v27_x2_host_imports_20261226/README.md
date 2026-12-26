# V27 · returning the validation process before the learner starts

26 December 2026 JST · engineering candidate only · **not a launch**.
[FT02 stopped at 99.90117 GiB available](../v27_x2_ft02_20261226/README.md).
The first time we could have returned idle staging buffers is *after* an
entire window. It cannot help an earlier failure at the 100 GiB entry gate.

## Matched cost of a waiting parent

On Furnace, we compared the same frozen plan, qualified metadata, historical
teacher manifest and argv vectors in six fresh CPU processes. In one condition
the parent imports and validates directly. In the other it waits for a
short-lived, GPU-masked validator to exit, then holds the equivalent JSON.
Both read the same closed records. No 7B forward, teacher, learner creation,
qualification, dispatch or checkpoint access. Both conditions use
[the same candidate](profile_wait.py), commit
`331008042bbe9bf0749644f57e56f10153b68cae`. This keeps the worktree and paths
fixed. The old import-only sample [in FT02](../v27_x2_ft02_20261226/PARENT_BASELINE.json)
did *not* include this packet and is not the control for the comparison.

| Holding the validated context | n | Anonymous PSS, MiB (min / median / max) | torch in waiting parent |
|---|---:|---:|---|
| Same process | 3 | 292.785 / 292.813 / 292.828 | yes |
| Separate process, after exit | 3 | 7.824 / 7.824 / 7.824 | no |

Median difference **284.988 MiB**; even min(same) minus max(separate)
was 284.961 MiB. All six packets had the same SHA-256. Only `Pss_Anon`
from `/proc/self/smaps_rollup` is used for the difference; RSS and file-backed
PSS are separate. [All samples in order](WAIT_SAMPLES.json) ·
[offline calculation](verify_wait.py).

The measured difference exceeds the [FT02 deficit](../v27_x2_ft02_20261226/STOP_VERIFICATION.json)
by 183.789 MiB **arithmetically**. It does not measure how much system
`MemAvailable` would improve during a real admission. The trigger was a
machine-wide observation, not a proven attribution. The validator still
needs memory while alive; this change shortens overlap with the learner.
These are end-of-validation observations, not peak or continuous measures.

## Change and checks

The [sealed entry](../../../scripts/run_v27_x2_ft.py) enters the
[light supervisor](../../../scripts/v27_x2_supervisor.py) before importing
the engine. Admission and per-role receipt review run synchronously as
separately sealed, masked readers. The original parent owns the PID,
exclusive dispatch files, and job order. It checks the returned command
against the existing launcher contract. The admission path still calls
the original preflight, qualification and retirement checks. Only after
the last worker exits does the parent import the original closure logic,
including revalidation of inputs, manifests and physical checkpoint digests.
No shared package import rewrite, model, learner arithmetic, data, holdout
or threshold change.

- Mac CPU: 1,431 passed in 153.17 s (the FT02 list plus [20 parent tests](../../../tests/test_v27_host_imports.py)).
- [Inert process tests](test_control_pipe.py): two additional cases used the
  actual source-seal launcher, supervisor and role-command formatter, but
  **synthetic** runner, plan, Git fixture, files and processes. A non-zero
  second job prevented a third launch. No production authorization or actual
  model qualification is inferred. The masked Linux measurement used one
  CPU thread at nice 19; the unrelated GPU job was not changed.

Replay this artifact (CPU only, no remote calls):

```sh
python -I -B provenance/engineering/v27_x2_host_imports_20261226/verify_wait.py
python -I -B -m pytest -q -p no:cacheprovider provenance/engineering/v27_x2_host_imports_20261226/test_control_pipe.py
```

## Handoff

This branch is not a replacement execution seal. FT02's archived source
and output locations stay closed. Do not run another role under that ID.
An authorized FT03 would need distinct paths, a new freeze including the
additional tests, actual CPU and CUDA qualification, and a clear Furnace
lease. Keep the same 100 GiB role and 56 GiB snapshot gates, the FT01 byte
comparison, both release checks, and both exact route replays before any
canary retirement. The timing and disk gates still apply. Do not count
an unrelated job exiting or removing its data as part of the effect.
No weight deletion, fresh model evidence, winner or release here.

# V27 diagnostic sequence 01: Furnace execution handoff

A single finite operator process was started on **2026-12-03 at 13:57 UTC**.
Its [initial receipt](STARTED.json) is **a wait state, not an inference result**.
It observes only the already-running V26 primary. After a successful terminal
it admits V26 preservation first and the new V27 development diagnostics
second. It does not restart a prior stage, open a reserve, train, delete or
call a judge. Any failed gate or missing primary process stops this sequence.

- Sealed code for the two following stages: `0a1ae6cc3d50de08c039a658f41ad4c83e0d7748`
  on the Mac and Furnace (`refs/ltws/source/v27-diagnostic-01-20261203` on
  Furnace, not GitHub). Both entries passed pre-import verification with 871
  files. All 845 training source files and all 853 primary source files match.
- Shared read-only checkout on Furnace, relative to
  `/home/ryospiralarchitect/spiralreality/SpiralReality`:
  `worktrees/latent-v26-preservation-readout01-20261203`. Necessary source,
  tests, and historical panels are materialized via sparse checkout to conserve
  disk. Qualification still requires the complete code seal.
- Existing primary: `latent-v26-passage-readout01-20261203`. Finite chain
  journal: `latent-v27-sequence01-20261203`. Future independent output
  directories: `latent-v26-preservation-readout01-20261203`,
  `latent-v27-diagnostic01-20261203`. No directory or successful receipt
  for either new stage is implied by the STARTED receipt.
- The normal 31 GiB free GPU, 100 GiB available host RAM and 50 GiB free
  disk admission checks remain. Separate CPU/GPU qualifications for each
  stage must pass on the target host. The matching local sparse checkout
  passed **328/328** preservation and **116/116** diagnostics tests under
  the project's existing Mac environment. In a preliminary test with the
  system Python, three isolated child tests failed before model code because
  `typing_extensions` was outside that environment. No tests or guards
  were dropped. The Furnace interpreter has that dependency in isolated mode.
- Bounded workloads: preservation 488 sequences; [matched diagnostics](../../../docs/v27/BOTTLENECKS.md)
  824 free sequences + 1,728 read-only mechanistic forward evaluations of the
  three already-existing model bodies. Exact checkpoint restore and native
  immutability remain required. Compare the *same* seed, input and read cut.
  The literal answer pairs and paired patch summaries are written in
  `latent-v27-diagnostic01-20261203/raw/analysis` only after all roles close.

Use the existing process and terminal records; do not relaunch this script.
The original expression gate is FAIL, winner none, general non-regression not
established. [Closed cut-4 generated QA pairs](../v26_generation_delta_20261203/README.md)
are already available; they are not the new free-writing panel.

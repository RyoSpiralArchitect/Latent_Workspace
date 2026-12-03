# V26 Phase B: cut 4 against branch B through native full FT

2026-12-01. **Design. Only the decision rule is frozen; nothing here has run on
Furnace.** The cut-independent code is implemented and committed; see
[Status](#status).
This fills in the shape fixed in [DEPTH_BRANCHES.md](DEPTH_BRANCHES.md) and is
parametric in branch B's cut `b ∈ {2, 6, 8, 12, 16}`, which Phase A's sealed
summary names. **Phase A named b = 8** (2026-12-01,
[record](../../provenance/pilots/v26_depth_sweep01_20261201/README.md)); its
power pre-check is not underpowered (half-widths 0.037–0.095 G). The historical ceiling **FAIL / winner:none / non_regression
NOT_ESTABLISHED** is unchanged. Ryō decided every open point on 2026-12-01
("全部推奨どおりでいこう、L1で進めよう"); each is marked **Ryō (decided)**.

The design came from four read-only readers (V23 recipe, memory rows and data,
V22–V25 lessons, Furnace resources), three independent designs, an adversarial
critique and a synthesis. Claims below were checked against code, configs,
provenance or a read-only Furnace command unless marked *(inferred)*.

## What Phase B decides, and what it cannot

- **It decides** which cut the v1.0 full FT reads memory at, and whether the
  added objective moves natural-text reading at all. **No native full FT has
  ever read natural text:** no V22–V25 arm was scored on BoolQ or SQuAD.
- **It is development evidence.** It is judged on validation items Phase A
  already exposed, with one training trajectory per arm, and its intervals
  cover item sampling only. A winner or non-regression claim needs the sealed
  v1.0 reserve (below) and a margin frozen in advance
  ([ROADMAP_TO_1_0](../v23/ROADMAP_TO_1_0.md)).
- **The bodies are measurement artifacts.** v1.0 restarts from the original
  host at the chosen cut; a 32-step, lr 2e-7 body has little worth inheriting.

## Arms

- **A at cut 4, B at `b`.** Start (original Mistral), seed, optimizer, rows,
  windows, target banks, coefficients and guards are identical.
- **No branch B:** Phase B does not run and returns to Ryō.
- **The cut is a constructor argument** (`NativeMemoryCausalLM(model, cut=…)`,
  [native_memory.py:83-89](../../src/latent_workspace/native_memory.py)). It
  enters the owner's execution fingerprint, and restore rejects a mismatch. The
  V23 runner inherits cut 4 from the hash-pinned V22 training plan, so Phase B
  has its own plan `configs/v26/PHASE_B_FT_01.json` with
  `arms: {A: {cut: 4}, B: {cut: b}}`; a test asserts the arms differ only in
  the cut and checkpoint names.
- **What follows from the cut is reported, not equalized:** `b` encoder layers
  and `32 − b` joint layers; V22's synthetic world rows (memory ≤78 tokens) are
  read at `b` in arm B. A row costs about 2.1 s at any length because the
  gradient spill dominates (V23 host receipts), so `b` should not change wall
  time *(inferred)*.
- **No 7B update, save or replay has run at any cut but 4.** Arm B gets a
  saved canary and an exact fresh-process replay before training.

## Objective

V23's P-on objective plus one term, as a new owner schema
`ltws-native-ce-preservation-distillation-kl-v1`. For window `w`:

```text
J_w = Σ_{C} CE / N_w                       V22's rows; N_w as in V23
    + λ_P · Σ_{P} KL(original ‖ student) / Np_w      V23's 89 eligible rows; λ_P = 1
    + λ_D · Σ_{D} KL(inline teacher ‖ latent student) / Nd_w   new; λ_D = 1
```

- **D rows are KL-only,** as the frozen shape says ("KL on the answer tokens").
  Their gold NLL is computed (the graph needs a label) and recorded but not
  added, and D rows are excluded from `N_w`. V23's CE and P terms stay
  identical in definition, and gold benchmark labels never enter CE. Today
  `accumulate` always adds `loss_sum / Σ plan tokens`
  ([native_owner.py:347](../../src/latent_workspace/native_owner.py)), so the
  new schema needs its own path. **Ryō (decided):** KL-only, not CE + KL on
  the gold answer.
- **KL** is `objective_audit.full_vocab_kl_sum`: full 32,768-token vocabulary,
  FP32, T = 1, teacher → student. Top-k targets are not admissible under the
  [owner contract](../v23/OBJECTIVE_OWNER_CONTRACT.md) ("No top-k or
  dtype-compressed substitute"). Student answer position k maps to teacher
  position `len(teacher_prefix) − 1 + k`; a test asserts the answer IDs are
  identical in both layouts.
- **Optimizer unchanged:** CPU FP32-master Adafactor, lr 2e-7 constant, global
  clip 1.0, seed 47, BF16 eager attention, all 7,248,023,552 parameters, one
  backward and spill per row, one step per window. V23's pre-clip norm was
  51.6–347 in every window, so clipping always bound; adding D rescales the
  effective CE and P steps. Per-window pre-clip norms and per-row gradient
  norms are recorded so this is measured.

## Data

- **Sources, train splits only:** BoolQ `google/boolq@35b264d0` (9,427 rows,
  CC BY-SA 3.0) and SQuAD v1.1 `rajpurkar/squad@7b6d24c4` (87,599 rows, CC BY-SA
  4.0), the revisions Phase A uses. Both are in the Mac's HF cache, neither on
  Furnace. A new `scripts/export_v26_train.py` writes sha-pinned JSONL;
  `export_v26_squad.py` stays untouched because Phase A's seal covers it.
- **Ryō (decided): policy.** This is the first public-benchmark data in native
  weights, train splits only. V22's data policy excluded public benchmark
  examples from training ([FULL_FT_01.md:28](../v22/FULL_FT_01.md)); Phase B
  departs from it by Ryō's decision, with the contamination guard below.
- **Rendering:** Phase A's exactly (memory `Passage: {passage}`, the latent
  prompt for the student, the inline prompt for the teacher), promoted into the
  engine with a parity test against the frozen Phase A preparation. BoolQ
  answers are `[" yes" | " no", EOS]` (2 KL positions); SQuAD answers are the
  gold span, at most 15 tokens, plus EOS, teacher-forced. Training on the
  evaluation template is controlled in the criterion (content contrast, anchor
  drift, replication panel).
- **Contamination guard,** frozen with its list hash before any teacher
  forward: whole passage groups are excluded on an exact, normalized or shared
  normalized 13-word-gram match against BoolQ validation, all SQuAD validation
  contexts, the other dataset, and the MMLU-570 and MMLU-Pro-280 items. BoolQ
  has no title field, so same-article leakage across paragraphs cannot be
  excluded; this is disclosed.
- **Partition** of guarded groups by
  `sha256("v26-phaseb-part:" + dataset + ":" + group)`. A SQuAD group is an
  article component: titles joined when any of their contexts are
  normalized-equal or share a 13-gram (442 train titles become 406 groups,
  26 of them joining 62 titles), so no linked text straddles the buckets. A
  BoolQ group is a 13-gram passage component. Then: the lowest 10% are a
  **sealed v1.0 confirmation reserve** Phase B never reads; the next 10% are
  Phase B's **replication panel**; the rest is the train pool. Article-fresh
  SQuAD items exist only in train: Phase A's 1,000 validation items already
  cover all 48 validation articles.
- **Selection:** memory ≤128 tokens (the proven backward envelope), student
  and teacher rows ≤256 tokens, one question per passage, exactly one SQuAD
  gold answer (every SQuAD train question has one; preparation requires it),
  hash-ranked: 768 BoolQ and 768 SQuAD D-train rows,
  128 + 128 D-dev rows, 2 + 2 canary rows. Expected guarded yield at ≤128
  tokens is about 3,900 BoolQ and 17,900 SQuAD questions, counted before the
  partition *(recount at preparation)*.

## Teacher role (one bank pair for both arms)

- The pinned original Mistral, BF16 eager, eval, `no_grad`, no memory (the
  native bypass), as V23's teacher role, promoted into the engine.
- **P bank:** V23's 89 rows and 18,727 positions, regenerated under Phase B's
  source commit (the owner binds it). Equality with V23's tensor hash is a
  diagnostic only.
- **D bank:** about 6,850 answer positions × 131,072 B ≈ 0.84 GiB
  *(inferred)*, built by composition on V23's `PreservationTargets` with a
  student registry that binds both row hashes and position maps.
- **Same-weight sentinels** on every teacher row must be bitwise equal, or the
  role stops: the targets come from eval mode and the student trains in train
  mode, so a mismatch would make the KL targets inconsistent (V23 recorded
  89/89 without gating).
- **CUDA only:** on CPU, FP32 log-softmax over 32,768 entries can miss the
  bank's normalization tolerance, and the bank refuses such a body.
- **Per-cut gap:** student D-KL at the original weights on the 256 D-dev rows
  at every Phase A cut, by position type. This measures the prompt-to-latent
  gap by depth on training-distribution data.

## Schedule and scale

- Each of V22's 32 windows, unchanged and in order, followed by 24 BoolQ and
  24 SQuAD D rows, alternating. `v22_data.py` stays untouched (its digest is in
  the V22 data seal); `phase_b_schedule.extend_windows` extends the windows.
- Only D-train rows enter training windows; D-dev and canary rows never do.
  The runner asserts it, and the owner refuses any key that neither bank
  registers.
- **Per arm:** 32 updates, 2,259 rows, CE 20,860, P 16,763, D about 5,840
  positions. The scale (1,536 D rows, about 58% of the role time limit) is the
  design's recommendation, covered by Ryō's "all as recommended".
- **New receipts:** per row the CE, P-KL and D-KL sums and scaled terms and
  the native gradient norm before spill; per window the pre-clip norm and clip
  coefficient.
- **Gradient shares (frozen in the plan's `world_gradient_share` before the
  seal):** per arm over its 32 windows, the sum of squared row gradient norms
  over V22's world rows divided by the same sum over all 2,259 rows (world,
  P-eligible CE and KL-only D). World rows are the CE rows without a P term,
  because every instruction, prose and code row is P-eligible; on V23's P-on
  receipts over the same windows that is exactly V22's 636 world rows (4,097
  tokens). The training summary computes it after both arms finish, checks
  the row and token census, and reports every role's share. This is the
  rule's WORLD_DOMINANCE input, fixed before any arm's receipts exist: on the
  same receipts the sum of plain norms, or a CE-only denominator, can land on
  the other side of the 2× ratio.

## Sealed run: one seal, two gated phases

`scripts/run_v26_phase_b.py`, a `SealedRun` with isolated qualification and
the V24 FT04 `dispatch-checks` / `dispatch-training` phase gate, ported from
`SpiralReality/v25-1-register-ft`. One commit binds the banks and the training
contract. The CPU qualification uses FT03/FT04's external observer
(`qualification_isolation_v2`, ported verbatim from `09addc85`): V24 FT02's v1
monitor sampled `ps` and `nvidia-smi` inside the pytest process, and a sample
that landed while `test_v22_recovery01` had `subprocess.Popen` mocked failed
an all-passing qualification (about 3% per run).

- **Checks** (stop at first failure, no retry): `teacher` (both banks,
  sentinels, per-cut gap); `canary_A` (2 updates at cut 4, no save);
  `canary_B` (2 updates at `b`, saves step 1); `replay_B` (fresh process,
  restores step 1, redoes step 2; rows, gradients, state and the whole payload
  must match exactly). Then fail closed on peak CUDA reserved ≤ 30.5 GiB at
  both cuts and on time: `2,259 × row_s(cut) + 32 × step_s + 600 ≤ 11,520 s`
  per arm from the measured canary timings. The canary under-measures a
  training row by about 0.4 s: the owner rehashes the P bank once per D row in
  the window (2 D rows per canary window, 48 per training window), and a
  window's first row, which has no merge, weighs more in a canary step. That
  is about 1,000 s per arm; an admitted forecast of at most 11,520 s still
  leaves about 2,900 s to the 14,400-s role limit.
- **Gate:** a published ledger, and Ryō retires the B canary.
- **Training:** `arm_A`, then `arm_B` (the proven cut first, so A survives a B
  failure). Each: load the original, record its initial state and dev panels,
  32 updates, assert the cursors, save `{arm}_step32.pt` with its receipts,
  record dev panels again. Cross-arm checks: initial states equal except the
  graph boundary in `execution`; matched exposure.
- **Disk admission** uses FT04's snapshot semantics (a 32-GiB write reserve
  only before real writes; hashing and reads forecast 0) plus a new
  `contention_reserve_bytes` of 7 GiB on every role admission, because other
  projects move tens of GiB.
- **Qualification:** V23's 19 files plus the natural-memory, evaluation,
  snapshot-admission, external-observer and new Phase B tests (34 files,
  1,282 cases at the runner commit), CPU then CUDA, no skips; the exact case
  count is frozen into the plan at the seal. Must-pass, all now in
  `tests/test_distillation_owner.py`: a 17-layer tiny Mistral updating, saving
  and restoring with D rows at cuts {2, 4, 6, 8, 12, 16}, in process and in a
  fresh process; λ_D = 0 with D rows equals no D rows (`torch.equal`); D rows
  add no CE gradient; v1 and v2 payloads still restore and cross-mode restores
  are refused.

## Readout and the frozen rule

A separate `EvaluationRun`, sealed after the training receipts are published:

- **Per arm at its own cut:** Phase A's BoolQ cells (closed, inline,
  latent_empty, right and wrong at its own cut and at the other arm's) and
  SQuAD cells (closed, inline, latent_empty, right and wrong at its own cut),
  scored exactly as Phase A does; the replication panel (right and wrong);
  preservation (V23's MMLU-570, world and free-generation panels, MMLU-Pro-280,
  matched final P-bank KL, D-dev KL, weight change by layer group).
- **Base:** a sentinel re-scores 256 BoolQ and 64 SQuAD Phase A cells and
  compares them bitwise. A mismatch is recorded and disables the gain path.
- **The rule** is [depth_decision.py](../../src/latent_workspace/depth_decision.py)
  with [PHASE_B_CRITERION_01.json](../../configs/v26/PHASE_B_CRITERION_01.json),
  committed **before Phase A's records were opened**, after two adversarial
  reviews (26 findings with 13 confirmed, then 8 with 4 confirmed; all
  addressed):
  - **Scale** `G = inline − max(closed, latent_empty)` from Phase A's frozen
    host, so a trained arm's own anchors never move the yardstick.
  - **Statistics** over all of Phase A's items (BoolQ accuracy, SQuAD F1;
    3,270 and 1,000 items bound by id), each divided by `G`: **endpoint**
    (B − A, right passage), **content** (B's right − wrong minus A's),
    **gain** (each arm against the frozen host at its own cut, B's minus A's)
    and **content gain** (each arm's right − wrong change against the frozen
    host at its own cut, B's minus A's). The frozen host's own endpoint and
    content gaps are reported beside them.
  - **Uncertainty:** a cluster bootstrap (10,000 resamples, seed 20261202;
    BoolQ passages, SQuAD articles; one set of draws per task) with fixed
    order-statistic bounds. **The replication panel's clusters (decided
    before training):** its partition components, the `group` each panel item
    carries (`contamination.passage_groups` for BoolQ, `article_groups` for
    SQuAD). Linked texts are not independent, and each component contains
    whole passages and titles (round-1 dry run: 685 passages in 667 BoolQ
    components, 42 titles in 37 SQuAD components), so the panel bootstrap is
    the conservative one. The readout plan uses these labels and states it.
  - **Admissible arm:** G0, complete (every training role finished with the
    planned cursors, replay exact, readout complete; computed by the readout
    from receipts; an incomplete arm needs nothing else); G1, content lower
    bound above zero on both tasks; G2, no degenerate output (one BoolQ label
    on > 95% of items, > 5% empty SQuAD answers, or one SQuAD answer on > 5%).
  - **Verdict:** no admissible arm, NEITHER (back to Ryō); one, that arm. Both,
    with `b` deeper: **B** if non-inferior on both tasks (endpoint and content
    lower bounds above −0.10); else **B by gain** if, on both tasks, B gained
    more than A, its passage dependence grew more than A's (content-gain lower
    bound above 0), and its endpoint lower bound stays above −0.25; else **A**.
    Both, with `b = 2`: B only if superior on SQuAD (endpoint and content lower
    bounds above 0) both on Phase A's items, which selected cut 2, and on the
    replication panel, and non-inferior on BoolQ (endpoint and content lower
    bounds above −0.10); else A. A deeper B wins a tie; cut 2 loses one.
  - **Flags** never flip the verdict and need Ryō's confirmation before the
    next phase: UNSCALED; NOT_REPLICATED (the panel contradicts the verdict:
    under B non-inferior, a panel endpoint or content upper bound below −0.10;
    under B by gain, a panel endpoint upper bound below −0.25, the only gain
    condition a panel without frozen records can test; under cut 2's B, a
    panel BoolQ upper bound below −0.10; under A, the panel passes the step B
    needed. The panel is smaller, so failing to re-prove is not a
    contradiction); FORMAT_SENSITIVE
    (SQuAD containment instead of F1 changes the winner or code);
    WORLD_DOMINANCE (B's world-row gradient share above twice A's, the
    share as frozen in the plan and computed by the training summary);
    ANCHOR_DRIFT (an arm's own latent_empty rises above 0.25 G);
    PHASE_B_RESTATES_PHASE_A (no detectable gain for any arm);
    PRESERVATION_REGRESSION; SENTINEL_MISMATCH; UNDERPOWERED (computed from
    Phase A's frozen records: a half-width above the 0.10 G margin, where
    non-inferiority would need a point estimate of about zero; the reviews
    expect about 0.05–0.09 G).
- **Why the gain path exists, and what it means.** Phase A admits a deeper
  `b` at readability 0.5 (BoolQ) and 0.25 (SQuAD) while cut 4 reads BoolQ near
  0.9, so equal training would almost always leave a deeper B behind at the
  endpoint. B by gain names a deeper B that ends within a quarter of the
  passage's benefit, closed more of its frozen gap than A, and did so by
  reading more (not by drifting toward question priors, which raises right and
  wrong together). **Ryō (decided):** keep it (frozen as enabled), and keep
  preservation a flag rather than a veto (frozen as a flag).
- **A known limit:** on BoolQ, content counts any rise of wrong-passage
  accuracy toward closed book as lost passage dependence, so it cannot tell
  robustness to irrelevant passages from answering by priors. Each arm's
  wrong-passage and label shares are reported.

## Resources

- **GPU:** exclusive RTX 5090, after Phase A finishes. Training peaks near
  27.8 GiB allocated, 30.2 GiB reserved (V23); the readout about 16 GiB.
- **Host:** arm RSS about 87 GiB; admission needs 100 GiB available and each
  save 56 GiB (V23 saw 59.2).
- **Time:** checks about 0.5 h, training about 4.6 h, readout about 4.8 h:
  about 10 GPU-hours in three dispatches *(inferred from V23 and Phase A
  rates; the canary measures it)*.
- **Disk** (GiB = 2^30 B; a body is 27.01 GiB; floor 50; write reserve 32;
  contention reserve 7): the checks need about 93.5 GiB free and the training
  phase about **120.1 GiB** before it starts (113.1 without the contention
  reserve). Furnace had 75.5 GiB. **Ryō (decided): L1**, by ledger
  ([V24 FT04 finals](../../provenance/inventory/v26_v24_ft04_finals_20261201/README.md)):
  - **L1:** retire V24 FT04's `inline_step32.pt` and `workspace_step32.pt`
    (54.02 GiB). Their only loader is the completed V24 recruitment readout,
    but the 2026-11-14 capacity note protected them "for this decision".
    Leaves about 129.5 GiB, a 9.4-GiB margin.
  - **L2 (not chosen):** one body at a time (checks → arm A → readout A → retire A → arm B
    → readout B), needing about 93.5 GiB: retiring the re-downloadable Qwen
    2.5-32B GGUF teacher (21.66 GiB, its inspection finished) gives about
    97.2 GiB. Costs an extra gate.
  - Smaller candidates: A5 dev features (4.10, a development artifact), the
    llama.cpp runtime (1.75), V23 state-factorial cut states (6.30), A4
    mismatch features (1.73); the V10 worktree needs an audit (about 21).

## Status

Implemented and committed on `SpiralReality/v26-depth-branches`, each piece
adversarially reviewed and fixed with regression tests:

| What | Where | Commit |
|---|---|---|
| The frozen decision rule | `depth_decision.py`, `PHASE_B_CRITERION_01.json` | `6a744079` |
| Phase A records into the rule's input; power pre-check | `phase_b_evidence.py`, `scripts/analyze_v26_phase_b_power.py` | `970613c4` |
| Window extension | `phase_b_schedule.py` | `666e0123` |
| Rendering and row layouts; contamination guard and partition; teacher targets; distillation bank; train export; FT04 snapshot admission | `natural_rows.py`, `contamination.py`, `teacher_targets.py`, `distillation_targets.py`, `scripts/export_v26_train.py`, `scripts/native_snapshot_admission.py` | `eee4676f` |
| Owner v3 (CE + P KL + KL-only D) | `native_owner.py`, `distillation_objective.py` | `ea4feab5` |
| The sealed Phase B run: plan (`arms.B.cut = 8` bound to Phase A's terminal receipt), row preparation, gated runner, launchers, external-observer qualification | `configs/v26/PHASE_B_FT_01.json`, `scripts/prepare_v26_phase_b_rows.py`, `scripts/run_v26_phase_b.py`, `scripts/launch_v26_phase_b_{checks,training}.sh`, `scripts/qualification_isolation_v2.py` | `c570f275` |

The runner had two review rounds (training numerics, teacher, gate and
failure modes, design conformance; every finding verified independently).
Three defects were confirmed and fixed with regression tests: the train
exporter pin named an uncommitted pre-fix exporter; the CPU qualification used
V24 FT02's in-process monitor; the world gradient share had no frozen formula.
A non-binding Mac dry run of the preparation (a stand-in tokenizer) selected
1,796 D rows with 6,769 target positions, and the runner's own teacher role
ran end to end on it with a tiny 17-layer host. The full suite at `c570f275`
passed except the three failures already present on `main`.

Next, at `c570f275`: the tokenizer-only preparation on Furnace into
`latent-v26-phase-b-rows01-20261202`, its manifest committed as
`configs/v26/phase_b_rows_20261202/MANIFEST.json`, and `prepared` and
`qualification_cases` filled (the seal commit). Then `dispatch-checks`, the
canary ledger and Ryō's retirement of the canary, `dispatch-training`, and the
readout plan, pinned to the checkpoint receipts and the rule's byte hashes.

**Waiting (2026-12-02 04:16 JST):** one launch owner (Ryō), a 10-hour GPU
window, and disk. Phase A finished with 129.51 GiB free; other projects'
downloads and temporary builds have since taken Furnace to **76.53 GiB**,
below the checks phase's first admission (93.75 GiB) and the whole flow's
120.1 GiB.

## Not adopted here (candidate v1.0 factors)

Held-out paraphrase templates; BoolQ evidence-sentence targets;
teacher-generated (greedy) D targets; mismatched-passage D rows; memory beyond
128 tokens (an off-path forward-only envelope probe at 256–1,024 tokens needs no
checkpoint space); top-k targets (the teacher's mass in its top 16/64/256 is
measured as input to a later contract).

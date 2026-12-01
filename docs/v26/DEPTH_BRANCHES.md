# V26: two depth branches for native full FT, chosen by natural text

2026-12-01. **Frozen design; Phase A not yet run, Phase B not yet designed in
detail.** Ryō's direction ("両方の枝を試して有望な方で行ってみよう"): try both
branches and continue with the more promising one. The historical ceiling
**FAIL / winner:none / non_regression NOT_ESTABLISHED** is unchanged.

## Why depth, and why natural text

- **Every native full FT so far used cut 4.** V22, V23 and V24 wrote memory
  below layer 4 and read it above. [FULL_FT.md](../v1_0/FULL_FT.md) calls
  cut 4 "the first proposed 7B condition", carried over from the β, not a
  claim of optimality. No run has varied it.
- **No full FT has read natural text from memory.** Their memories are
  synthetic world facts. Natural English appears only as ordinary no-memory
  prose, instruction and code rows ([V22 FT](../v22/FULL_FT_01.md)), and in V23
  as preservation KL targets ([V23 preservation](../v23/PRESERVATION_FT_01.md)).
- **What frozen Mistral already shows at cut 4.** A natural passage held as
  latent memory is read almost as well as inline for the verdict (BoolQ 0.831
  against 0.850 and 0.668 closed book). Three LLM judges prefer its free
  answers to closed book's (163–166 of 200) but prefer the inline passage's
  on detail (114–116 against 34–43)
  ([record](../../provenance/beta/ltws_beta_generation_20261018/README.md)).
  The gist survives at layer 4; the details less so.
- **Depth for synthetic facts** (the V20 A2 ladder, frozen host with a route):
  read at layer 4, not from layer 8 on. Natural text has never been swept.

## The two branches

- **Branch A: cut 4**, as in every native full FT so far.
- **Branch B: chosen by Phase A**, a frozen-host sweep over natural text, by a
  rule fixed below before any input is prepared or scored.

Both branches are then trained the same way (Phase B), and the more promising
one continues toward v1.0.

## Phase A: natural-text depth sweep (frozen, no training)

**Result (2026-12-01): branch B is cut 8.** Cuts 6 and 8 are eligible; 8 is
the deepest (BoolQ readability 0.653, SQuAD 0.574; cut 4: 0.891 and 0.715;
cut 12: 0.204 and 0.233). [Record](../../provenance/pilots/v26_depth_sweep01_20261201/README.md).

[Plan](../../configs/v26/DEPTH_SWEEP_01.json),
[runner](../../scripts/run_v26_depth_sweep.py),
[inputs](../../scripts/prepare_v26_depth_sweep.py),
[engine module](../../src/latent_workspace/natural_memory.py),
[tests](../../tests/test_natural_memory.py).

- **Model:** original Mistral-7B-Instruct-v0.3 (pinned), loaded through the
  V22 comparison's identity-checked path, read through `NativeMemoryCausalLM`,
  the graph native full FT trains. No update, save or judge.
- **Cuts:** 0, 2, 4, 6, 8, 12, 16. At cut 0 the memory tokens enter as
  embeddings ahead of the query, which puts the passage text before BOS and
  `[INST]` under the latent prompt. It is not the inline condition, where the
  passage sits inside `[INST]` after its own instruction.
- **Tasks:**
  - **BoolQ** validation, all 3,270 questions, one token (" no" / " yes"), with
    exactly the β bench's prompts. The inputs check, item by item, that the
    closed, inline and latent prompts and the memory equal what the bench's
    own constants and code produce.
  - **SQuAD v1.1** validation, a fixed 1,000 of 10,570 (lowest SHA-256 rank),
    greedy free answers of at most 32 tokens, scored by the official exact
    match and F1. This measures detail.
- **Conditions per item:**
  - closed book;
  - the passage inline;
  - the latent prompt with no memory (`latent_empty`), which separates what
    the latent prompt's wording does from what the memory holds;
  - at every cut, the item's own passage as latent memory (right) and a
    partner's passage from another passage or article (wrong).
- **Readability** at a cut: (right − zero) / (inline − zero), on BoolQ
  accuracy and on SQuAD mean F1, against two zero points, closed book and
  `latent_empty`. It is undefined when inline does not beat the zero point.
  The rule uses the smaller of the two, so a change in instruction alone
  cannot make a cut look readable.

### The frozen rule for branch B

> Branch B is the **deepest** cut among 6, 8, 12 and 16 whose BoolQ
> readability is at least **0.5** and whose SQuAD readability is at least
> **0.25**, both the smaller value over the two zero points. If none
> qualifies, branch B is cut **2**, but only if cut 2 keeps more detail than
> cut 4: per-item SQuAD F1 at cut 2 minus at cut 4 must average at least
> **0.02**, with the lower bound of its paired 95% interval above zero.
> Otherwise there is **no branch B**, and Phase B comes back to Ryō.

- **Why deeper first:** a deeper entry is a more latent workspace, and cheaper
  to read: fewer layers process memory and query together. If frozen Mistral
  still recovers half the passage's verdict benefit and a quarter of its detail
  benefit there, full FT has something to build on.
- **Why the fallback is shallower and conditional:** if no deeper cut is
  readable, the open question becomes whether a shallower entry keeps the
  details that cut 4 loses. If cut 2 keeps no more detail, the two arms would
  be near-duplicates, and two full fine-tunes (about 110 GiB of checkpoints)
  would teach little.
- The rule is code (`natural_memory.choose_branch`), unit-tested, and applied
  by the sealed run's own summary.

### Reported alongside, not used by the rule

- Readability restricted to passages of at most 128 tokens, the length native
  backward is proven for.
- Readability relative to cut 0 (the same prompt and placement, with the text
  itself), which isolates depth from placement and wording.
- Wrong-passage accuracy and F1 against both zero points at every cut.
- SQuAD containment (a gold answer appears in the answer) and answer length
  per cut. F1 penalizes long answers, so these show whether a deep cut loses
  detail or only conciseness.
- Cut 4 against the β bench's 0.8315. This run uses the training plan's
  attention implementation, the bench used SDPA, so agreement is expected but
  not bitwise.

## Phase B: both branches through native full FT (after Phase A)

The detailed design is [PHASE_B.md](PHASE_B.md); its decision rule was frozen
before Phase A's records were opened. The shape fixed here:

- **Two arms, identical except the cut:** A at cut 4, B at Phase A's cut.
- **Recipe:** V23's P-on native full FT (all parameters, CPU-master owner,
  original-host preservation KL), at V23's bounded scale.
- **Added objective:** *prompt-to-latent distillation* on natural passages
  from training splits only (BoolQ and SQuAD train). The student reads the
  passage as latent memory at the arm's cut, the teacher is original Mistral
  with the passage inline, and the loss is KL on the answer tokens. This
  targets the detail the judges found missing.
- **Passages:** at most 128 memory tokens, the proven backward envelope,
  unless a new resource qualification extends it.
- **"More promising":** judged on Phase A's suite (BoolQ and SQuAD,
  validation, never trained on), relative to inline, with preservation and
  ordinary benchmarks reported unchanged, and the criterion frozen before
  Phase B runs.

## Order of execution

1. Commit this design, the plan, the code and its tests.
2. On Furnace, at that commit: place the SQuAD file
   ([export](../../scripts/export_v26_squad.py)), then prepare the input
   bundle, tokenizer only. The bundle's `MANIFEST.json` is committed as
   `configs/v26/depth_sweep_20261201/MANIFEST.json`.
3. Seal at that second commit. Qualify on CPU and CUDA (203 cases each), then
   dispatch once. The launcher refuses to start without the committed
   manifest.

## Blockers and decisions

- **Disk (resolved 2026-12-01):** Furnace had 48.53 GiB free against the
  50-GiB floor that every guard call checks. Ryō retired V22's
  `training_step32.pt` (29,004,418,636 B), whose complete owner state equals
  V23 P-off's `off_step32.pt`, through a published
  [ledger](../../provenance/inventory/v26_v22_duplicate_20261201/README.md).
  Free disk rose to 75.54 GiB and Phase A was dispatched at `fc3a977e`. For
  Phase B, Ryō then retired V24 FT04's two finals
  ([ledger](../../provenance/inventory/v26_v24_ft04_finals_20261201/README.md));
  free disk is 129.51 GiB.
- **Phase B** needs about 110 GiB free for two final checkpoints, about 33 GiB
  more after that retirement. This is decided when Phase B is designed.
- **Unmerged work:** V24 and V25 live on local branches up to
  `SpiralReality/v25-1-register-ft` (2026-11-28). Phase A builds on `main`
  and touches nothing there.

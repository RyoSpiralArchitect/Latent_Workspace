# Closed-role preservation readout: same-input repairs, losses and literal answers

**Two real comparison roles recovered, 2026-12-04 JST.** The [cut-4](reports/comparison_A/REPORT.json)
and [cut-8](reports/comparison_B/REPORT.json) roles have each closed. The Mac
verified their full 13-entry manifests plus the independent terminal digests
([A receipt](furnace/receipts/comparison_A.json), [B receipt](furnace/receipts/comparison_B.json)).
The [paired results](MATCHED_READING.md) and [72 literal ordinary answers](matched_reading/READING_SHEET.md)
use these two roles and the unchanged original. The [paired-world analysis](WORLD_GROUPS.md)
checks whether the same question follows both sides of a fact edit. The input questions, seeds and
scorers are matched. This is not the six-role terminal or a non-regression verdict.
The 14 recovered raw files per trained role are kept out of Git (`/furnace/raw/` in
[.gitignore](.gitignore)), so their per-item outputs are withheld: MMLU 354/570 and
355/570 appear here only as aggregates in the role reports and DESCRIPTIVE.json,
and the raw-to-LITERAL_PAIRS step and the `read_triplets.py` rebuild cannot be rerun
from this repository alone.
The original comparator values below were already available at preparation;
synthetic tests are not observations on the trained models.

| Historical comparator, rehashed against its pinned role terminal | Result |
| --- | ---: |
| MMLU direct correct | 356/570 |
| World generated exact (96 questions on two routes) | 122/192 |
| Ordinary generation stopped on EOS | 14/24 (12 prompts × 2 seeds; eight each writing/reasoning/code; 4,887 generated tokens) |
| MMLU-Pro direct correct | 92/280 |
| MMLU-Pro correct on the reasoning subset | 12/28 direct; 11/28 generated reasoning; 9/28 reasoning responses unparsed |

The previous collector is specific to the primary passage evaluation. The
[existing full assembler](../../../scripts/assemble_v26_readout.py) verifies the
completed primary and all six preservation roles before replaying the scientific
rule; it does not provide literal interim answer pairs from an individual
closed role. [read_role.py](read_role.py) fills that narrow gap, reusing the
assembler's byte/hash/length checks and the existing paired-scoring function.
It does not access the network, start a model or produce a winner.

## Collect only after a role has closed

For complete Mac custody use [recover_closed.py](recover_closed.py) with the
appropriate closed role and its separately obtained terminal SHA-256:

```sh
python3 -B provenance/engineering/v26_preservation_outcomes_20261203/recover_closed.py \
  comparison_A --out "$custody" --terminal-sha256 "$role_pin"
```

It verifies the full role manifest before and after transfer. Raw resource
traces stay local; receipts are kept separately. Only after all six roles
are recovered can its `terminal` operation bind them to the dispatcher.
For the smaller selected-file, per-role readout, follow the instructions below.

Pin the Furnace primary raw terminal and the selected preservation **role**
terminal SHA-256 from the canonical output host; do not derive the reference
pin solely from the transferred copy. Each role must have its own successful
FINISHED.json; a complete-looking JSONL while the role is running is not
eligible. Use the already configured transport to copy the small fixed files
below to a new Mac directory named exactly for the role. The raw
preservation tree on Furnace is
`/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-preservation-readout01-20261203/raw`.

| Roles | Copy in addition to shared files |
| --- | --- |
| comparison_A, comparison_B | INPUT_MANIFEST.json, mmlu.jsonl, worlds.jsonl, free.jsonl |
| mmlu_pro_A, mmlu_pro_B | INPUT_MANIFEST.json, direct.jsonl, reasoning.jsonl |
| audit_A, audit_B | P_BANK.json, DDEV_FINAL.json, DDEV_SOURCE.json, LAYER_CHANGES.json |

Shared files: FINISHED.json, STARTED.json, RESTORE.json, WEIGHT_IDENTITY.json,
PRIMARY_CHAIN.json. No checkpoint, teacher bank, resource journals, complete
source checkout, or data fetch is needed for this interim report. This checks
every selected file against the externally pinned successful role's manifest;
it is **not** a rehash of files not copied or of the full-stage dispatcher.
Validate transport pin consistency before labeling the results.

Example from the repository root, once `role_pin` and `primary_pin` have
been independently obtained and the directory has been copied:

```sh
python3 -B provenance/engineering/v26_preservation_outcomes_20261203/read_role.py \
  mmlu_pro_A "$local_raw/mmlu_pro_A" --role-sha256 "$role_pin" \
  --primary-sha256 "$primary_pin" --out "$local_reports/mmlu_pro_A"
```

Each exclusive output contains REPORT.json. Generation roles additionally
emit every literal original/V26 pair (including original text/whitespace, token
IDs, stopping and length) to LITERAL_PAIRS.jsonl: 216 per comparison arm
and 28 per Pro arm. Unparsed, capped and unchanged outputs remain visible.
The Pro report separates direct-only, generated-only, both correct and both
wrong on the **same 28 IDs**. EOS and length are descriptions, not judgements
of writing quality. P-bank KL uses 18,727 positions on 89 registry rows and
D-dev is the archived step-32 record, not a fresh holdout. Inspect the linked
[preservation protocol](../../../docs/v26/SECONDARY_PRESERVATION_01.md) for more.

Local checks: `python3 -B -m pytest -q provenance/engineering/v26_preservation_outcomes_20261203/test_read_role.py`.
Five tests pass: real pinned original-vs-self comparisons for both panels;
changed seed/prompt rejection; absent/altered terminal rejection; and synthetic
end-to-end Pro receipt/byte tamper rejection. None runs real-model inference.

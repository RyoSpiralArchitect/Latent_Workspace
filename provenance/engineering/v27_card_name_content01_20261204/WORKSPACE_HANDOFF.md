# Deferred same-question comparison — inputs ready, Workspace not run

Use the acquisition's [input seal](INPUT_SEAL.json) and its two **pre-generation**
streams: [original inline inputs](INLINE_INPUTS.jsonl) and [deferred workspace
inputs](WORKSPACE_PAIRS.jsonl). Each has the same 256 case IDs. The [joined
base replies](BASE_WORKSPACE_JOIN.jsonl) are an operator/readout artifact; never feed
its answers, target IDs or condition labels into the model.

| Component | Observed original-inline run | Future Workspace run |
| --- | --- | --- |
| ID and semantic identity | Same `id` and `join_sha256` | Must match, even if execution order changes |
| Instruction and question | Same literal strings | Same literal strings |
| Record and answer key | Fixed for the ID | Same record, same gold, neighbor, target and EOS |
| Query input | Original Mistral chat template, record plus question | Original template with question, no record |
| Memory input | Empty | Exact frozen token IDs of `Record: {record}` |
| Decoder | Full vocabulary, greedy, seed 47, cap 24, EOS 2 | Use the same policy; no allowed-color restriction |
| Measured outcomes | Exact suffix/IDs, stop, strict class, first-token role and margin | **Not run**; missing outcomes are null, never zero or incorrect |

For an authorized future run, feed **only** `query_ids` and `memory_ids` from the
workspace input file. Join *after* confirming a separate terminal, immutable model
identity, matching token hashes, and one outcome per case. Incomplete output must
remain explicitly missing; do not silently inner-join. Gold is metadata for scoring
and for reading logits *after* unrestricted decoding, never a decoding constraint.

Report base-only exact / Workspace-only exact / both / neither, paired changes in bare
neighbor selection and first-step margins for each name × contents × line × slot.
Retain dissenting examples and actual suffixes. If the future body is trained rather
than the original, **also run that same trained body inline** before attributing a
difference to the route: original inline vs trained Workspace changes both body and route.
This document does not pick a checkpoint or authorize either run.

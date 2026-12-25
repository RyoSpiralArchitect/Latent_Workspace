# Single authorized role and recovery

Freeze and commit [inputs](INPUTS.jsonl), [paired edges](EDGES.jsonl),
[input seal](INPUT_SEAL.json), [rules](PLAN.md), tests and source before any model
reply. Make the pre-import JSON outside the checkout with `source_seal.py
--commit FULL_SHA --write NEW_FILE` and transfer it and a verified Git bundle
to the dedicated Furnace worktree. Its sparse scope is src, scripts, tests,
configs/v27, this input directory, pyproject.toml and uv.lock. Neither the
old raw replies nor the sealed C/D data belongs in that checkout.

First run the source check, GPU-hidden CPU tests and the checked
`scripts/run_v27_card_slot_order.py --source-commit SHA tokenizer-only`
entry (Mistral chat IDs must match all 128 inputs). At admission require an
empty GPU, >=31 GiB GPU free, >=100 GiB host available, >=50 GiB disk free.
Invoke the same pre-import launcher and entry a single time with
`acquire-once`. Only this entry's distinct, exclusive output directory is
eligible. If incomplete: keep the files and denominators; do not retry.

After closure independently read the Furnace SHA-256 of FINISHED.json, then
transfer the closed metadata (no weights). Verify and produce report and
literal panel with `scripts/read_v27_card_slot_order.py --folder RECOVERED
--source SHA --terminal-sha256 REMOTE_HASH --tokenizer PINNED_JSON
--write-report NEW_REPORT --write-literals NEW_MARKDOWN`. Repeating this
offline read does not perform model inference or regrade an older experiment.

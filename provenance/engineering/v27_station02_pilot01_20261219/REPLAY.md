# Offline replay and evidence boundary

Only the original development pilot was acquired. Source
`5f44569b6e871fb0705eff7715c9ada280502898`,
tree `c76c1083404fa5af593aff624e9991b777380d7b`; pre-import verification covered
930 checked-out files. The pinned tokenizer and all HF template/memory IDs
matched before the run. Mac and Furnace CPU: 89 tests each before dispatch.
The run used the original local snapshot
`mistralai/Mistral-7B-Instruct-v0.3@c170c708c41dac9275d15a8fff4eca08d52bab71`,
cut 4, BF16 eager, no cache, greedy seed 47, EOS 2, cap 24. No training
updates, extra counterfactual forwards or retries. Dispatcher exit 0.

[Terminal](FINISHED.json) SHA-256
`18b00e93f4470bd56dea0f231da07e95ddbf46505ff60269c397bd97dd0b7d87`.
[Replay](READBACK.json): 320 + 320 keys, 1,300 native generation steps,
95.06 seconds through final resource check. Minimum free GPU 17.04 GiB,
available host 101.93 GiB, free disk 58.73 GiB. Before/after body digest
`9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189`.
No body or large score matrix in Git. The complete closed output and three
operator files matched on Furnace before transfer, on Mac and on Furnace
after transfer. See [evidence index](EVIDENCE.json).

## Replay the answers without the model

At the report commit, use a pinned tokenizer, a fresh export path and
a fresh score filename. This checks the literal scores; token IDs and
stops alone cannot verify vector margins or model provenance.

```sh
python -I -B scripts/v27_station_rectangle.py --pilot --tokenizer "$V27_TOKENIZER" --export "$PANEL"
python -I -B scripts/score_v27_station.py --pilot --tokenizer "$V27_TOKENIZER" --labels "$PANEL/offline_only/rows.jsonl" --answers "provenance/engineering/v27_station02_pilot01_20261219/REPLIES.jsonl" --answers-sha256 f92c900eb589d75010925ded783143ed87d378246f6b53277e4df598fec69b9b --out "$FRESH_JSON"
cmp "$FRESH_JSON" "provenance/engineering/v27_station02_pilot01_20261219/SCORES.json"
```

## Operator replay with the original private evidence

`RUN` is the absolute local run directory named `v27_station02_pilot01_20261219`.
`PANEL` must also be absolute. In a **clean checkout at the execution
commit above**, verify the manifest, original body, preflight window,
guard phases, allocation checks, actual token sequences and all 640 first
vectors. No model or GPU is loaded.

```sh
python -I -B scripts/read_v27_station_pilot.py --receipts "$RUN/furnace" --prompts "$PANEL/prompts" --labels "$PANEL/offline_only/rows.jsonl" --tokenizer "$V27_TOKENIZER" --admit "$RUN/admit.json" --source 5f44569b6e871fb0705eff7715c9ada280502898 --terminal 18b00e93f4470bd56dea0f231da07e95ddbf46505ff60269c397bd97dd0b7d87 --out "$RUN/replay" --verify-only
```

Back at the report commit:

```sh
python -I -B scripts/analyze_v27_station_pilot.py --root "$RUN" --panel "$PANEL" --tokenizer "$V27_TOKENIZER" --out "$RUN/diagnostics" --verify-only
python -I -B scripts/v27_station_fact_flip.py --tokenizer "$V27_TOKENIZER" --replies "$RUN/replay/REPLIES.jsonl" --out "$RUN/fact_flip_proposal" --verify-only
```

For a fresh independent offline rebuild, omit `--verify-only` and use
previously absent output directories with the same layout. The diagnostics
reader expects the earlier native replay under `RUN/replay`.
`diagnostics/REPORT.json` is the full stratified output. The local
`analysis/` directory is the earlier exploratory pass, superseded by
`diagnostics/`. Both use the same native replies. The reversal exporter
does not run an evaluation. Never send the offline match table to a model.

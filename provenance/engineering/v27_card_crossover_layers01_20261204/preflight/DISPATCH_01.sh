#!/bin/bash
# V27 card crossover layers 01: first and only dispatch, after HOLD_01 (0 forwards) and the
# 2026-12-08 cleanup/reboot. Literal command chain recorded here because no Dec-4 argv exists.
# Model route A: the default hub cache was deleted at 2026-12-08 06:07:03Z, so HF_HUB_CACHE points
# at the v12 alias whose symlinks resolve to the byte-identical pinned revision c170c708 (proven
# lease-free by TOKENIZER_ONLY_02.log). The run itself re-checks body hash 9db998af... after loading.
set -u -o noclobber
umask 077
unset CUDA_VISIBLE_DEVICES
SR=/home/ryospiralarchitect/spiralreality/SpiralReality
W=$SR/worktrees/latent-v27-card-crossover-layers01-20261204
OP=$SR/latent-v27-card-crossover-layers-operator01-20261204
PY=$SR/worktrees/aether-cuda-pretrain-20260822/.venv/bin/python
WIN=$W/provenance/engineering/v27_card_name_content_workspace01_20261204/window.py
MC=$SR/worktrees/latent-workspace-ft-v12-calibrated-route/runs/v12/calibrated_route/model_cache
SHA=0220a5f319e08d5705d712b0cfaed9766d91f97c
date -u +"dispatch script start %Y-%m-%dT%H:%M:%S.%NZ"
"$PY" -I -B "$WIN" capture "$OP/PHYSICAL_WINDOW.json" \
  && "$PY" -I -B "$WIN" admit "$OP/PHYSICAL_WINDOW.json" > "$OP/JUST_BEFORE.json" \
  && cd "$W" \
  && HF_HUB_CACHE="$MC" "$PY" -I -B scripts/run_source_sealed.py --seal "$OP/PREIMPORT.json" \
       --entry scripts/run_v27_crossover_layers.py -- --source-commit "$SHA" acquire-once \
       > "$OP/ACQUIRE.log" 2>&1
rc=$?
date -u +"dispatch script end %Y-%m-%dT%H:%M:%S.%NZ rc=$rc"
echo "$rc" > "$OP/DISPATCH_01.exit"
exit $rc

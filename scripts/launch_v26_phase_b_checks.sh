#!/usr/bin/env bash
# V26 Phase B checks: tiny CPU/CUDA qualification, then teacher, canary_A, canary_B, replay_B. No retry, no auto-delete.
set -euo pipefail
task_root=/home/ryospiralarchitect/spiralreality/SpiralReality
task_work="$task_root/worktrees/latent-v26-phase-b01-20261202"
task_out="$task_root/latent-v26-phase-b01-20261202"
task_python="$task_root/worktrees/aether-cuda-pretrain-20260822/.venv/bin/python"
task_entry=scripts/run_v26_phase_b.py
test "$#" -eq 1
[[ "$1" =~ ^[0-9a-f]{40}$ ]]
test "$(git -C "$task_work" rev-parse HEAD)" = "$1"
test -z "$(git -C "$task_work" status --porcelain --untracked-files=all)"
test -f "$task_work/configs/v26/phase_b_rows_20261202/MANIFEST.json"
test ! -e "$task_out"
cd "$task_work"
mkdir "$task_out"
cp "$task_work/scripts/launch_v26_phase_b_checks.sh" "$task_out/CHECKS_DISPATCH_SCRIPT.sh"
exec > "$task_out/CHECKS_LAUNCH.log" 2>&1
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false
"$task_python" -I -B "$task_entry" prepare-seal --output "$task_out/SOURCE_SEAL.json"
env CUDA_VISIBLE_DEVICES= "$task_python" -I scripts/run_source_sealed.py \
  --seal "$task_out/SOURCE_SEAL.json" --entry "$task_entry" -- \
  qualify --device cpu --seal "$task_out/SOURCE_SEAL.json" --output "$task_out/qualification/cpu"
"$task_python" -I scripts/run_source_sealed.py \
  --seal "$task_out/SOURCE_SEAL.json" --entry "$task_entry" -- \
  qualify --device cuda --seal "$task_out/SOURCE_SEAL.json" --output "$task_out/qualification/cuda"
"$task_python" -I scripts/run_source_sealed.py \
  --seal "$task_out/SOURCE_SEAL.json" --entry "$task_entry" -- \
  dispatch-checks --seal "$task_out/SOURCE_SEAL.json" --output "$task_out/raw" \
  --checkpoints "$task_out/checkpoints" --qualification "$task_out/qualification"

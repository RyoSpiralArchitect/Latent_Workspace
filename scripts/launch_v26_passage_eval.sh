#!/usr/bin/env bash
# One readout on immutable bodies, never a role resume, no automatic deletion.
set -euo pipefail
task_work=/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/latent-v26-passage-readout01-20261203
task_out=/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-passage-readout01-20261203
task_python=/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/aether-cuda-pretrain-20260822/.venv/bin/python
task_entry=scripts/run_v26_passage_eval.py
[[ $# == 1 && $1 =~ ^[0-9a-f]{40}$ ]]
cd "$task_work"
test "$(git rev-parse HEAD)" = "$1"
test -z "$(git status --porcelain --untracked-files=all)"
export CUBLAS_WORKSPACE_CONFIG=:4096:8 LTWS_CPU_SDPA_BACKEND=math
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export TOKENIZERS_PARALLELISM=false
test ! -e "$task_out"
test ! -L "$task_out"
"$task_python" -I -B - <<'PY'
import json, os, pathlib, subprocess
p=json.loads(pathlib.Path("configs/v26/PASSAGE_EVAL_01.json").read_bytes())["resources"]
fs=os.statvfs(".")
assert fs.f_bavail*fs.f_frsize >= p["disk_free_gib"]*2**30, "disk below immutable floor"
host=int(next(x.split()[1] for x in pathlib.Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
assert host>=p["host_admission_available_gib"]*2**30, "host RAM"
def smi(query):
    return subprocess.check_output(["nvidia-smi",query,"--format=csv,noheader,nounits"],text=True).strip()
assert not smi("--query-compute-apps=pid") and int(smi("--query-gpu=memory.free"))>=p["admission_free_gib"]*1024, "unavailable GPU"
PY
mkdir "$task_out"
mkdir "$task_out/qualification"
exec > "$task_out/LAUNCH.log" 2>&1
"$task_python" -I -B "$task_entry" prepare-seal --output "$task_out/SOURCE_SEAL.json"
for task_device in cpu cuda; do
  task_prefix=()
  if [[ "$task_device" == cpu ]]; then task_prefix=(env CUDA_VISIBLE_DEVICES=); fi
  "${task_prefix[@]}" "$task_python" -I scripts/run_source_sealed.py --seal "$task_out/SOURCE_SEAL.json" --entry "$task_entry" -- \
    qualify --device "$task_device" --seal "$task_out/SOURCE_SEAL.json" --output "$task_out/qualification/$task_device" > "$task_out/qualify_$task_device.log" 2>&1
done
exec "$task_python" -I scripts/run_source_sealed.py --seal "$task_out/SOURCE_SEAL.json" --entry "$task_entry" -- \
  dispatch --seal "$task_out/SOURCE_SEAL.json" --output "$task_out/raw" --checkpoints "$task_out/no-checkpoint-writes" \
  --qualification "$task_out/qualification"

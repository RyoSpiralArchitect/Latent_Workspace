#!/usr/bin/env bash
# Separate operator decision, after primary success; no periodic runner, resumption or retry.
set -euo pipefail
base=/home/ryospiralarchitect/spiralreality/SpiralReality
src="$base/worktrees/latent-v26-preservation-readout01-20261203"
out="$base/latent-v26-preservation-readout01-20261203"
py="$base/worktrees/aether-cuda-pretrain-20260822/.venv/bin/python"
entry=scripts/run_v26_preservation_stage.py
[[ $# == 1 && $1 =~ ^[0-9a-f]{40}$ ]]
cd "$src"
test "$(git rev-parse HEAD)" = "$1"
test -z "$(git status --porcelain --untracked-files=all)"
test ! -e "$out"
test ! -L "$out"
export CUBLAS_WORKSPACE_CONFIG=:4096:8 LTWS_CPU_SDPA_BACKEND=math
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1 TOKENIZERS_PARALLELISM=false
# Never reserve a phase directory while the primary is absent or resource floors unmet.
"$py" -I -B - <<'PY'
import os, pathlib, subprocess, sys
sys.path.insert(0,str(pathlib.Path("scripts").resolve()))
import run_v26_preservation_stage as stage
p=stage.ex.read(stage.ROOT/stage.PLAN)
stage.validate(p)
stage.bound_primary(p)
r=p["resources"]
v=os.statvfs(".")
stage.ex.require(v.f_bavail*v.f_frsize>=r["disk_free_gib"]*2**30,"disk")
m=int(next(x.split()[1] for x in pathlib.Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
stage.ex.require(m>=r["host_admission_available_gib"]*2**30,"host RAM")
def smi(query):
    return subprocess.check_output(["nvidia-smi",query,"--format=csv,noheader,nounits"],text=True).strip()
free=smi("--query-gpu=memory.free").splitlines()
stage.ex.require(len(free)==1 and int(free[0])>=r["admission_free_gib"]*1024 and not smi("--query-compute-apps=pid"),"GPU")
PY
mkdir "$out"
mkdir "$out/qualification"
exec > "$out/LAUNCH.log" 2>&1
"$py" -I -B "$entry" prepare-seal --output "$out/SOURCE_SEAL.json"
for dev in cpu cuda; do
    cmd=()
    if [[ "$dev" == cpu ]]; then cmd=(env CUDA_VISIBLE_DEVICES=); fi
    "${cmd[@]}" "$py" -I scripts/run_source_sealed.py --seal "$out/SOURCE_SEAL.json" --entry "$entry" -- \
        qualify --device "$dev" --seal "$out/SOURCE_SEAL.json" --output "$out/qualification/$dev" > "$out/qualify_$dev.log" 2>&1
done
exec "$py" -I scripts/run_source_sealed.py --seal "$out/SOURCE_SEAL.json" --entry "$entry" -- \
    dispatch --seal "$out/SOURCE_SEAL.json" --output "$out/raw" --checkpoints "$out/no-checkpoint-writes" --qualification "$out/qualification"

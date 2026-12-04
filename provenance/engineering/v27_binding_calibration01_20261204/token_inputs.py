"""Check all 64 old calibration inputs with Furnace's actual HF tokenizer (no model/GPU)."""

import argparse
import json
import subprocess
from pathlib import Path

from observe import BASE

BANK = Path(__file__).resolve().parent.parent / "v27_binding_dev_bank_20261204/CALIBRATION.jsonl"
PY = BASE + "/worktrees/aether-cuda-pretrain-20260822/.venv/bin/python"
REMOTE = r"""
import hashlib, json, sys
from pathlib import Path
from transformers import AutoTokenizer
from tokenizers import Tokenizer
def sha(b): return hashlib.sha256(b).hexdigest()
def id_sha(ids): return sha(json.dumps(ids, separators=(",",":")).encode())
raw = sys.stdin.buffer.read()
if sha(raw) != "9c850f8663021b121da1f05c24691d01d64c2a36b9cbda8e29ddb567a0c49d9f":
    raise ValueError("wrong calibration input bytes")
rev = "c170c708c41dac9275d15a8fff4eca08d52bab71"
hub = Path.home()/".cache/huggingface/hub"
snap = hub/"models--mistralai--Mistral-7B-Instruct-v0.3"/"snapshots"/rev
hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
blob = (snap/"tokenizer.json").read_bytes()
tok = Tokenizer.from_buffer(blob)
tpl = sha(hf.get_chat_template().encode())
if (sha(blob)!="e553af6fff7d7ad76e830608b218c5c0b0822998d5a1a96099a74cd3c1cb1a49"
    or tpl!="e16746b40344d6c5b5265988e0328a0bf7277be86f1c335156eae07e29c82826"
    or hf.eos_token_id!=2):
    raise ValueError("unrecognized tokenizer")
counts = {"inline":0,"workspace":0}
for row in map(json.loads, raw.splitlines()):
    for route in counts:
        content = "Use only the record. Answer with the code word alone."
        if route=="inline": content += "\n\nRecord: "+row["record"]
        content += "\n\nQuestion: "+row["question"]
        q = hf.apply_chat_template([{"role":"user","content":content}], tokenize=True,
                                   add_generation_prompt=True,return_dict=False)
        s = hf.apply_chat_template([{"role":"user","content":content}], tokenize=False,
                                   add_generation_prompt=True)
        full = tok.encode(s+" "+row["gold"]+"</s>",add_special_tokens=False).ids
        h = row["input_ids_sha256"]
        if id_sha(q)!=h[route+"_query"] or full!=list(q)+row["target_ids"]:
            raise ValueError("query/answer/EOS mismatch")
        mem = hf.encode("Record: "+row["record"],add_special_tokens=False)
        if route=="workspace" and id_sha(mem)!=h["workspace_memory"]:
            raise ValueError("memory mismatch")
        counts[route]+=1
if counts!={"inline":64,"workspace":64}: raise ValueError("census")
print(json.dumps(dict(status="FURNACE_TOKENIZER_ONLY_INPUT_PARITY",calibration_sha256=sha(raw),
    repository_revision=rev,tokenizer_sha256=sha(blob),template_sha256=tpl,rows_by_route=counts,
    scientific_replies=0,model_loads=0)))
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-new", type=Path)
    args = p.parse_args()
    command = [
        "spiral",
        "run",
        "--dir",
        BASE,
        "--",
        "env",
        "CUDA_VISIBLE_DEVICES=",
        "HF_HUB_OFFLINE=1",
        "TRANSFORMERS_OFFLINE=1",
        "TOKENIZERS_PARALLELISM=false",
        PY,
        "-I",
        "-B",
        "-c",
        REMOTE,
    ]
    result = subprocess.run(
        command, input=BANK.read_bytes(), stdout=subprocess.PIPE, check=True, timeout=90
    )
    data = json.dumps(json.loads(result.stdout), sort_keys=True, indent=2) + "\n"
    if args.write_new:
        with args.write_new.open("x") as f:
            f.write(data)
    print(data, end="")


if __name__ == "__main__":
    main()

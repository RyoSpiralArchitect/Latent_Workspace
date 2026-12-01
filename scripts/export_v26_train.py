#!/usr/bin/env python3
"""Export the BoolQ and SQuAD v1.1 TRAIN splits as V26 Phase B's sha-pinned JSONL.

The train-split counterpart of scripts/export_v26_squad.py, which stays untouched
because Phase A's seal covers it (docs/v26/PHASE_B.md, Data). Run it on a Mac whose
HF hub cache holds both pinned parquets and where ``datasets`` has prepared both
splits once: the hub is forced offline, so nothing downloads, and offline
``datasets`` reads only its prepared Arrow cache. One JSONL per dataset, one row per
line, keys sorted, ensure_ascii=False:

- BoolQ (google/boolq): the beta bench's keys (question, passage, and answer as a
  JSON bool) plus index, the row's position in the train split.
- SQuAD (rajpurkar/squad, plain_text): id, title, context, question, and answers as
  the config's answers.text list in order, as the validation exporter writes them.

Before anything is written, each parquet's SHA-256 and row count must equal the pins,
and the bytes built from the rows ``datasets`` loads must equal those built from the
parquet's own rows, because that Arrow cache is chosen without checking the revision.
Both outputs must be new. Both are created exclusively before either is written, so a
path that exists, or that names the other output's file (as two names differing only
in case or Unicode normalization do on a default macOS volume), stops the run. A run
that fails after creating them removes them, unless the process is killed outright.
The script prints their rows, bytes and SHA-256 with the verified sources, as JSON.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import platform
from pathlib import Path

OFFLINE = {"HF_HUB_OFFLINE": "1", "HF_DATASETS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}
BOOLQ = dict(
    dataset="google/boolq",
    config="default",
    split="train",
    revision="35b264d03638db9f4ce671b711558bf7ff0f80d5",
    parquet="data/train-00000-of-00001.parquet",
    parquet_sha256="4f028e992c0bd4df30b9f056f4946b64f5c23028034ff0ed5ea467d8538cc623",
    rows=9427,
    license="cc-by-sa-3.0",
)
SQUAD = dict(
    dataset="rajpurkar/squad",
    config="plain_text",
    split="train",
    revision="7b6d24c440a36b6815f21b70d25016731768db1f",
    parquet="plain_text/train-00000-of-00001.parquet",
    parquet_sha256="ea7f52bac024f6b1bdc7aaa2a4ee302cba8c2fdc8d4a235cf18a9a5196b6175b",
    rows=87599,
    license="cc-by-sa-4.0",
)


def require(ok, message):
    if not ok:
        raise SystemExit(f"export_v26_train: {message}")


def sha256_file(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def boolq_records(rows):
    """The beta bench's BoolQ keys, answer kept a bool, plus the row's train-split index."""
    require(all(type(r["answer"]) is bool for r in rows), "BoolQ answers are bools")
    return [
        dict(index=i, question=r["question"], passage=r["passage"], answer=r["answer"])
        for i, r in enumerate(rows)
    ]


def squad_records(rows):
    """scripts/export_v26_squad.py's record: answers is answers.text, in order."""
    return [
        dict(
            id=r["id"],
            title=r["title"],
            context=r["context"],
            question=r["question"],
            answers=list(r["answers"]["text"]),
        )
        for r in rows
    ]


def jsonl(records):
    """One record per line, keys sorted, ensure_ascii=False, as UTF-8 bytes."""
    text = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in records)
    require(
        len(text.splitlines()) == len(records), "Every record is one line under str.splitlines()"
    )
    return text.encode("utf-8")


def verified_export(spec, records):
    """The JSONL bytes of a pinned split, after its parquet's bytes and rows are verified."""
    import datasets
    import pyarrow.parquet as pq
    from huggingface_hub import constants, try_to_load_from_cache

    name = spec["dataset"]
    require(
        constants.HF_HUB_OFFLINE and datasets.config.HF_HUB_OFFLINE,
        "The hub is offline (set before datasets and huggingface_hub are imported)",
    )
    path = try_to_load_from_cache(
        name, spec["parquet"], revision=spec["revision"], repo_type="dataset"
    )
    require(isinstance(path, str) and Path(path).is_file(), f"{name}: parquet in the HF cache")
    require(sha256_file(path) == spec["parquet_sha256"], f"{name}: parquet SHA-256")
    require(pq.ParquetFile(path).metadata.num_rows == spec["rows"], f"{name}: parquet rows")
    rows = datasets.load_dataset(name, split=spec["split"], revision=spec["revision"]).to_list()
    require(len(rows) == spec["rows"], f"{name}: rows loaded")
    data = jsonl(records(rows))
    require(
        data == jsonl(records(pq.read_table(path).to_pylist())),
        f"{name}: the loaded rows are the verified parquet's",
    )
    return data


def write_new_files(outputs, payloads):
    """Write each payload to its new output; return the SHA-256s read back from disk.

    Every output is created exclusively before any is written. If anything fails, the
    files this run created are removed, each only while its path still names that file.
    """
    created = []
    try:
        for output in outputs:
            try:
                stream = output.open("xb")
            except FileExistsError:
                stream = None
            require(
                stream is not None,
                f"Two distinct outputs: {output} exists or names another output's file",
            )
            created.append((output, stream))
        digests = []
        for (output, stream), payload in zip(created, payloads, strict=True):
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
            digests.append(sha256_file(output))
            require(
                digests[-1] == hashlib.sha256(payload).hexdigest(),
                f"{output} reads back as written",
            )
    except BaseException:
        for output, stream in created:
            with contextlib.suppress(OSError):
                if os.path.samestat(os.fstat(stream.fileno()), os.lstat(output)):
                    output.unlink()
            with contextlib.suppress(OSError):
                stream.close()
        raise
    for _, stream in created:
        stream.close()
    return digests


def main():
    p = argparse.ArgumentParser(description="Export V26 Phase B's BoolQ and SQuAD train JSONL.")
    p.add_argument("--boolq-output", required=True, type=Path)
    p.add_argument("--squad-output", required=True, type=Path)
    args = p.parse_args()
    exports = [(BOOLQ, boolq_records, args.boolq_output), (SQUAD, squad_records, args.squad_output)]
    require(args.boolq_output.resolve() != args.squad_output.resolve(), "Two distinct outputs")
    for _, _, output in exports:
        require(output.parent.is_dir(), f"Output directory exists: {output.parent}")
        require(not os.path.lexists(output), f"Refusing to overwrite {output}")
    os.environ.update(OFFLINE)
    data = [verified_export(spec, records) for spec, records, _ in exports]

    import datasets
    import huggingface_hub
    import pyarrow

    summary = dict(
        runtime=dict(
            python=platform.python_version(),
            datasets=datasets.__version__,
            huggingface_hub=huggingface_hub.__version__,
            pyarrow=pyarrow.__version__,
        )
    )
    digests = write_new_files([output for _, _, output in exports], data)
    for (spec, _, output), payload, sha256 in zip(exports, data, digests, strict=True):
        summary[spec["dataset"].split("/")[1]] = dict(
            spec,
            path=str(output),
            rows=payload.count(b"\n"),
            bytes=output.stat().st_size,
            sha256=sha256,
        )
    print(json.dumps(summary, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()

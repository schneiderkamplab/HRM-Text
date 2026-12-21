"""Blind, independent Faroese review packets from pinned DFM12 exports."""

import gzip
import hashlib
import json
import random
from pathlib import Path

from huggingface_hub import hf_hub_download

REV = "0c9da7b490aa9f050920af62a7707d94eaa0ce4b"


def fetch(name):
    return Path(
        hf_hub_download(
            "schneiderkamplab/dfm12-multilingual-synthetic-fo",
            name,
            repo_type="dataset",
            revision=REV,
        )
    )


def packets(full=False):
    manifest = json.loads(fetch("metadata/manifest.json").read_text())
    for task, size in manifest["families"].items():
        indices = set(
            random.Random("dfm17-v1:" + task).sample(range(size), min(size, 100))
        )
        paths = []
        for prefix in ("data/train", "metadata/audits"):
            name = f"{prefix}-{task}.jsonl.gz"
            path = fetch(name)
            with path.open("rb") as f:
                if (
                    hashlib.file_digest(f, "sha256").hexdigest()
                    != manifest["files"][name]["sha256"]
                ):
                    raise ValueError(name)
            paths.append(path)
        with gzip.open(paths[0]) as data, gzip.open(paths[1]) as audit:
            for i, (line, meta) in enumerate(zip(data, audit, strict=True)):
                if full or i in indices:
                    row, origin = json.loads(line), json.loads(meta)
                    if row["id"] != origin["id"]:
                        raise ValueError(row["id"])
                    yield {
                        "task": task,
                        "index": i,
                        "revision": REV,
                        "id": row["id"],
                        "messages": row["messages"],
                        "tools": row["tools"],
                        "provenance": origin["provenance"],
                    }
            if i + 1 != size:
                raise ValueError(task)


if __name__ == "__main__":
    for packet in packets():
        print(json.dumps(packet, ensure_ascii=False), flush=True)

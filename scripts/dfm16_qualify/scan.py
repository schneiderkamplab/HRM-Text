"""Case-folded whole-field sweep of DFM16 additions and suffix, indexed by frozen registry."""

import hashlib
import json
import os
import re
import struct
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from tokenizers import Tokenizer

from scripts.dfm15_audit.manifest import TOKENIZER, digest
from scripts.dfm15_audit.removal_impact import AUDIT
from scripts.dfm16_qualify.resolve import Q
from scripts.dfm16_v5.build import DEST


def norm(x):
    return "".join(x.casefold().split()).encode()


def put(f, b):
    f.write(struct.pack("<I", len(b)))
    f.write(b)


def inventory():
    t = Tokenizer.from_file(str(TOKENIZER))
    with (Q / "vocab.bin").open("wb") as f:
        for i, (s, j) in enumerate(sorted(t.get_vocab().items(), key=lambda z: z[1])):
            if i != j:
                raise ValueError(i)
            if re.fullmatch(r"<0x[0-9A-Fa-f]{2}>", s):
                b = bytes.fromhex(s[3:5])
                b = b.lower() if not b.isspace() else b""
            else:
                b = norm(s.replace("▁", " "))
            put(f, b)
    queries = {}
    counts = Counter()

    def add(text, kind, source, idx):
        b = norm(text)
        if len(b) < 31 or len(set(b)) < 8:
            counts["short_or_low_diversity"] += 1
            return
        words = re.findall(r"[^\W_]+", text.casefold())
        important = (
            kind in ["passage", "context", "hle"]
            or len(words) >= 20
            and len(set(words)) >= 8
        )
        if b not in queries:
            queries[b] = [len(queries), important, source, idx, kind]
        if important:
            queries[b][1] = True

    with (AUDIT / "items.jsonl").open() as f:
        for i, row in enumerate(map(json.loads, f)):
            counts["registry"] += 1
            for key, s in row["fields"].items():
                add(s, key, row["suite"] + "/" + row["task"], i)
    edition = json.loads((AUDIT / "hle-text-only/edition.json").read_text())
    set_ids = set(edition["query_ids"])
    path = next(
        (
            Path.home()
            / ".cache/huggingface/hub/datasets--cais--hle/snapshots"
            / edition["revision"]
        ).glob("data/*.parquet")
    )
    if digest(path) != edition["parquet_sha256"]:
        raise ValueError(path)
    for r in pq.read_table(
        path, columns=["id", "question", "rationale", "answer_type"]
    ).to_pylist():
        if r["id"] not in set_ids:
            continue
        counts["hle"] += 1
        add(r["question"], "hle", "hle", r["id"])
        if r["answer_type"] == "multipleChoice":
            add(
                re.split(r"(?i)\n\s*answer choices\s*:", r["question"], maxsplit=1)[0],
                "hle",
                "hle",
                r["id"],
            )
        if r["rationale"] and len(norm(r["rationale"])) >= 64:
            add(r["rationale"], "hle", "hle", r["id"])
    if counts["registry"] != 492871 or counts["hle"] != 2158:
        raise ValueError(counts)
    with (Q / "queries.bin").open("wb") as f, (Q / "queries.jsonl").open("w") as ids:
        for b, row in queries.items():
            put(f, b)
            print(json.dumps([*row, len(b), hashlib.sha256(b).hexdigest()]), file=ids)
    counts["queries"] = len(queries)
    (Q / "scan-inputs.json").write_text(json.dumps(counts, indent=2))
    print(counts, flush=True)


def main():
    binary = Q / "scan"
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-O3",
            "-fopenmp",
            Path(__file__).with_suffix(".cc"),
            "-o",
            binary,
        ],
        check=True,
    )
    inventory()
    for part, first in [("suffix", 0), ("base", 264134952845)]:
        path = DEST / f"tokens.{part}.npy"
        a = np.load(path, "r")
        if a.dtype != np.int32:
            raise ValueError("dtype")
        subprocess.run(
            [
                binary,
                Q / "vocab.bin",
                Q / "queries.bin",
                path,
                str(a.offset),
                str(len(a)),
                Q / f"{part}.tsv",
                str(first),
            ],
            check=True,
            env={**os.environ, "OMP_NUM_THREADS": "48"},
        )


if __name__ == "__main__":
    main()

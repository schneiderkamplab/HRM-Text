"""Decode all indexed answers once, preserving mapped epoch positions and findings."""

import multiprocessing as mp
from collections import Counter
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import digest, file_hash, load
from scripts.dfm15_audit.manifest import TOKENIZER
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v13.expansion import equations
from scripts.dfm16_v13.expansion.index import DEST, OUT

SIZE = 20000


def decode(start, n):
    if start < len(base):
        a = base
    else:
        a = suffix
        start -= len(base)
    if start < 0 or n <= 0 or start + n > len(a):
        raise ValueError("range")
    return tok.decode(a[start : start + n].tolist(), skip_special_tokens=False)


def process(job):
    j, start = job
    path = OUT / "shards" / f"{j}-{start}.json"
    if path.exists():
        r = load(path)
        if r["version"] != version:
            raise ValueError("stale")
        return job
    counts = Counter()
    hits = []
    chunk = tables[j][start : start + SIZE]
    for i, (a, b, x, y) in enumerate(chunk.tolist(), start):
        answer = decode(x, y)

        def question(a=a, b=b):
            return decode(a, b)

        checked, issues = equations.inspect(answer, j != 0, question)
        counts.update(checked)
        if checked:
            counts["checked_rows"] += 1
        if issues:
            hits.append(
                {
                    "part": j,
                    "row": i,
                    "coord": [a, b, x, y],
                    "epochs": [int(v[i]) for v in positions[j]],
                    "issues": issues,
                    "packet": digest([question(), answer]),
                }
            )
    immutable(
        path, {"version": version, "rows": len(chunk), "counts": counts, "hits": hits}
    )
    return job


def setup():
    global tok, tables, positions, base, suffix, version
    manifest = load(OUT / "index.json")
    if any(file_hash(OUT / k) != v for k, v in manifest["files"].items()):
        raise ValueError("index")
    version = digest(
        [
            manifest,
            file_hash(TOKENIZER),
            file_hash(Path(equations.__file__)),
            file_hash(Path(__file__)),
        ]
    )
    tok = Tokenizer.from_file(str(TOKENIZER))
    base, suffix = (
        np.load(DEST / f"tokens.{k}.npy", mmap_mode="r") for k in ("base", "suffix")
    )
    tables = [np.load(OUT / f"part-{j}.npy", mmap_mode="r") for j in range(3)]
    positions = [
        [np.load(OUT / f"part-{j}-epoch-{e}.npy", mmap_mode="r") for e in range(3)]
        for j in range(3)
    ]


def main():
    setup()
    (OUT / "shards").mkdir(exist_ok=True)
    jobs = [
        (j, start) for j, t in enumerate(tables) for start in range(0, len(t), SIZE)
    ]
    with mp.get_context("fork").Pool(64) as pool:
        for i, _ in enumerate(pool.imap_unordered(process, jobs), 1):
            if i % 50 == 0:
                print(i, len(jobs), flush=True)
    counts = [Counter() for _ in tables]
    hits = []
    for j, start in jobs:
        r = load(OUT / "shards" / f"{j}-{start}.json")
        if r["rows"] != min(SIZE, len(tables[j]) - start) or r["version"] != version:
            raise ValueError("coverage")
        counts[j].update(r["counts"])
        counts[j]["rows"] += r["rows"]
        hits.extend(r["hits"])
    immutable_rows(OUT / "findings.jsonl", hits)
    print(counts, len(hits))
    immutable(
        OUT / "report.json",
        {
            "training_ready": False,
            "version": version,
            "counts": counts,
            "findings": file_hash(OUT / "findings.jsonl"),
            "hits": len(hits),
        },
    )


if __name__ == "__main__":
    main()

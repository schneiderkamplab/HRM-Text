"""Private supplement sweep. Retain offsets and aggregate counts only."""

import json
import os
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from scripts.dfm15_audit.manifest import PLAN, digest, ipc
from scripts.dfm16_qualify.scan import DEST, Q, norm, put


def prepare():
    groups = {}
    c = Counter()

    def add(family, text):
        if not isinstance(text, str) or not text.strip():
            return
        c[family] += 1
        b = norm(text)
        if len(b) >= 31 and len(set(b)) >= 8:
            groups[b] = family
        else:
            c[family + "_short"] += 1

    for entry in json.loads(
        Path("config/european_knowledge_inventory.json").read_text()
    ).values():
        path = Path("data/european_knowledge_evals") / entry["path"]
        if digest(path) != entry["sha256"]:
            raise ValueError("edition mismatch")
        if entry["family"] == "eu_mmlu":
            for question in pq.read_table(path, columns=["Question"])[
                "Question"
            ].to_pylist():
                add("eu_mmlu", question)
        else:
            for r in map(json.loads, path.open()):
                add("first_facts", r["question"])
    for entry in json.loads(Path("data/dfm16/dala-v2-holdout/result.json").read_text())[
        "files"
    ]:
        path = next(
            (
                Path.home()
                / ".cache/huggingface/hub"
                / ("datasets--danish-foundation-models--" + entry["dataset"])
                / "snapshots"
                / entry["revision"]
                / "data"
            ).glob(entry["split"] + "-*.parquet")
        )
        if digest(path) != entry["sha256"]:
            raise ValueError("DaLA revision")
        for r in pq.read_table(path).to_pylist():
            for field in ("text", "original", "corrupted"):
                add("refresh", r.get(field))
    for group in json.loads((Q.parent / "replay/items.json").read_text()):
        for r in group:
            add("replay", r["prompt"])
            add("replay_text", r["ref"].get("text"))
    for name, i, split in [("sentinews", 174, "val"), ("multi-ifeval-hu", 328, "test")]:
        p = next((PLAN / "rows").glob("*euro-" + name + "-inference"))
        path = next(p.glob("cache/*/*/*/*/*-" + split + ".arrow"))
        text = ipc.open_stream(str(path)).read_all().slice(i, 1).to_pylist()[0]["text"]
        if name == "sentinews" and text.strip():
            raise ValueError("nonblank")
        add("registry_gap", text)
    if c["eu_mmlu"] != 21118 or c["first_facts"] != 33000 or c["replay"] != 1791:
        raise ValueError(c)
    return groups, c


def main():
    os.umask(0o077)
    groups, c = prepare()
    print(c, len(groups), flush=True)
    with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
        path = Path(tmp) / "supplement.bin"
        with path.open("wb") as f:
            for b in groups:
                put(f, b)
        names = list(groups.values())
        for part in ("suffix", "base"):
            base = DEST / f"tokens.{part}.npy"
            a = np.load(base, "r")
            hits = Path(tmp) / "hits"
            subprocess.run(
                [
                    Q / "scan",
                    Q / "vocab.bin",
                    path,
                    base,
                    str(a.offset),
                    str(len(a)),
                    hits,
                    "0",
                ],
                env={**os.environ, "OMP_NUM_THREADS": "96"},
                check=True,
            )
            with hits.open() as f, (Q / f"supplement-{part}.tsv").open("w") as out:
                for line in f:
                    j, l, h = map(int, line.split())
                    c[part + "_" + names[j] + "_hits"] += 1
                    print(l, h, sep="\t", file=out)
    (Q / "supplement.json").write_text(json.dumps(c, indent=2))


if __name__ == "__main__":
    main()

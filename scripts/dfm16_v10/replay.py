"""Reproduce the v10 sample from pinned reviews in isolated directories."""

import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.dfm16_v7.finish import sha
from scripts.dfm16_v10.admit import OUT
from scripts.dfm16_v10.triage import TAG, P, Q


def verify(directory):
    pins = {
        Path(p): h
        for h, p in (
            s.split("  ", 1)
            for s in (directory / "SHA256SUMS").read_text().splitlines()
        )
    }
    with ThreadPoolExecutor(12) as pool:
        if list(pool.map(sha, pins)) != list(pins.values()):
            raise ValueError("checksum")


def run(step):
    name, *args = step.split()
    with (Q / (step.replace(" ", "-") + ".log")).open("w") as log:
        subprocess.run(
            [sys.executable, "-m", "scripts.dfm16_v10." + name, *args],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )


def build():
    run("admit")
    run("build assemble")
    with ThreadPoolExecutor(5) as pool:
        futures = [pool.submit(run, f"build {i}") for i in range(3)]
        for f in futures:
            f.result()
        list(pool.map(run, ["build loader", "build verify"]))
    run("finish")
    verify(Q)


if __name__ == "__main__":
    if not TAG or Q.exists() or OUT.exists():
        raise ValueError("set an unused DFM16_V10_REPLAY")
    os.environ.update(
        CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1"
    )
    root = P.parent / "v10-audit"
    verify(P)
    verify(root)
    Q.mkdir()
    for name in ["pair-review.jsonl", "semantic.jsonl"]:
        shutil.copyfile(root / name, Q / name)
    for step in ["triage", "toolmind", "icelandic", "prepare", "duplicates"]:
        run(step)
    for name in [
        "holds.jsonl",
        "flag-states.jsonl",
        "structured-pins.jsonl",
        "structured.jsonl",
        "pairs.jsonl",
        "prepared.jsonl",
        "duplicates.json",
    ]:
        if sha(Q / name) != sha(root / name):
            raise ValueError(name)
    build()

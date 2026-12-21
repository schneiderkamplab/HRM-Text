"""Reproduce the v11 policy and sample in fresh directories from authenticated journals."""

import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from scripts.dfm16_v7.finish import sha
from scripts.dfm16_v10.replay import verify
from scripts.dfm16_v11.screen import OUT, TAG, P, Q


def run(step):
    name, *args = step.split()
    with (Q / (step.replace(" ", "-") + ".log")).open("w") as log:
        subprocess.run(
            [sys.executable, "-m", "scripts.dfm16_v11." + name, *args],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )


def sample():
    run("admit")
    run("build assemble")
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(run, ["build 0", "build 1", "build 2"]))
        list(pool.map(run, ["build verify", "build loader"]))
    run("finish")
    verify(Q)


def reproduce():
    if not TAG or Q.exists() or OUT.exists():
        raise ValueError("use fresh DFM16_V11_REPLAY")
    root = P.parent / "v11"
    verify(P)
    verify(root)
    Q.mkdir()
    for name in ["pair-review.jsonl", "controls.jsonl", "semantic.jsonl"]:
        shutil.copyfile(root / name, Q / name)
    for step in [
        "screen",
        "prepare",
        "duplicates",
        "provenance",
        "lineage",
        "markup",
        "boundaries",
    ]:
        run(step)
    for name in [
        "screen.jsonl",
        "candidates.jsonl",
        "prepared.jsonl",
        "duplicates.json",
        "lineage.json",
        "provenance.json",
        "think-targets.npy",
        "boundaries.jsonl",
    ]:
        if sha(Q / name) != sha(root / name):
            raise ValueError(name)
    shutil.copyfile(root / "calibration.json", Q / "calibration.json")
    sample()
    parent = OUT.parent / "sampled_dfm16_v11"
    for path in OUT.glob("epoch_*/*.npy"):
        if sha(path) != sha(parent / path.relative_to(OUT)):
            raise ValueError(path)


if __name__ == "__main__":
    os.environ.update(
        CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1"
    )
    reproduce()

"""Reproduce the candidate from authenticated review journals in isolated directories."""

import hashlib
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from scripts.dfm16_v9.judge import TAG, Q
from scripts.dfm16_v9.prepare import OUT, V8


def run(step):
    name, *args = step.split()
    subprocess.run(
        [sys.executable, "-m", "scripts.dfm16_v9." + name, *args], check=True
    )


def main():
    if not TAG or Q.exists() or OUT.exists():
        raise ValueError("set DFM16_V9_REPLAY to an unused tag")
    root = Q.parent / "v9"
    pins = {
        path: pin
        for pin, path in (
            line.split("  ", 1)
            for line in (root / "SHA256SUMS").read_text().splitlines()
        )
    }
    os.environ.update(
        CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1"
    )
    subprocess.run(["sha256sum", "-c", "--quiet", str(V8 / "SHA256SUMS")], check=True)
    Q.mkdir()
    for name in ["control", "repeated", "anchored", "pilot", "semantic"]:
        src = root / (name + ".jsonl")
        if hashlib.sha256(src.read_bytes()).hexdigest() != pins[str(src)]:
            raise ValueError(name)
        shutil.copyfile(src, Q / src.name)
    for step in ["screen", "prepare", "admit", "loader", "build assemble"]:
        run(step)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run, ["build 0", "build 1", "build 2"]))
    for step in ["build verify", "build loader", "finish"]:
        run(step)


if __name__ == "__main__":
    main()

"""Reproduce the v8 candidate in fresh directories using the fixed v7 parent."""

import hashlib
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from scripts.dfm16_v7.census import V
from scripts.dfm16_v8.recover import OUT, TAG, Q


def run(step):
    name, *args = step.split()
    subprocess.run(
        [sys.executable, "-m", "scripts.dfm16_v8." + name, *args], check=True
    )


if __name__ == "__main__":
    if not TAG or Q.exists() or OUT.exists():
        raise ValueError("set DFM16_V8_REPLAY to a fresh tag")
    snapshot = (Q.parent / "v8/flags.jsonl").read_bytes()
    if (
        hashlib.sha256(snapshot).hexdigest()
        != "f5bed3fd9dda0421e668a000c2849ca96ca9aeb4aa66cd667968887e7bad3735"
    ):
        raise ValueError("snapshot")
    os.environ.update(
        CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1"
    )
    subprocess.run(["sha256sum", "-c", "--quiet", str(V / "SHA256SUMS")], check=True)
    Q.mkdir()
    (Q / "flags.jsonl").write_bytes(snapshot)
    for step in ("recover", "bundles", "icelandic", "build assemble", "verify inspect"):
        run(step)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run, ["build 0", "build 1", "build 2"]))
    for step in ("verify epochs", "loader", "finish"):
        run(step)

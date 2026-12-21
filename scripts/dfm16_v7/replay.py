"""Reproduce the audited release in new directories using the frozen converter snapshot."""

import hashlib
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from scripts.dfm16_v7.census import BASE, OUT, TAG, V

PIN = "dd30dabb1c20543bc0c60876ace1f59da02ba4c9039b343d8d8363233b3504d0"


def run(step):
    name, *args = step.split()
    print(step, flush=True)
    subprocess.run(
        [sys.executable, "-m", "scripts.dfm16_v7." + name, *args], check=True
    )


def main():
    if not TAG or V.exists() or OUT.exists():
        raise ValueError("set DFM16_V7_REPLAY to an unused tag")
    snapshot = (BASE.parent / "v7/flags.jsonl").read_bytes()
    if hashlib.sha256(snapshot).hexdigest() != PIN:
        raise ValueError("conversion snapshot")
    V.mkdir()
    (V / "flags.jsonl").write_bytes(snapshot)
    os.environ.update(
        CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1"
    )
    for step in (
        "census",
        "index",
        "boundaries",
        "join",
        "dolci",
        "structured",
        "trace",
        "validate_calls",
        "recover",
        "decide",
        "icelandic",
        "reencode",
        "extend",
        "integrity",
        "schemas",
        "schema_detail",
        "schema_patch",
        "residual",
        "endings",
        "build setup",
        "compare",
    ):
        run(step)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run, ["build 0", "build 1", "build 2"]))
    run("verify")
    run("finish")


if __name__ == "__main__":
    main()

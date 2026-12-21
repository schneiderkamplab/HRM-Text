"""Recompute intervals from a local read-only snapshot of the pinned evidence."""

import json
import shutil
import tempfile
from pathlib import Path

import numpy as np

from scripts.dfm15_audit import removal_impact as impact
from scripts.dfm15_audit.manifest import digest
from scripts.dfm16_qualify.resolve import Q


def main():
    source = impact.AUDIT.resolve()
    with tempfile.TemporaryDirectory(dir="/var/tmp", prefix="v5-bounds-") as name:
        work = Path(name)
        for key in ["editions.json", "decontamination-baseline-intervals.npy"]:
            (work / key).symlink_to(source / key)
        for key in ["evidence.sqlite", "evidence.sqlite-wal"]:
            path = source / key
            stamp = path.stat().st_mtime_ns
            shutil.copyfile(path, work / key)
            if path.stat().st_mtime_ns != stamp:
                raise ValueError("source changed")
        print("snapshot ready", flush=True)
        impact.AUDIT = work
        b = impact.removal_bounds()[0]["combined_20"]
        path = Q / "combined20.npy"
        np.save(path, b)
        expected = json.loads(
            (source / "superseded-combined20-receipt.json").read_text()
        )["intervals_sha256"]
        if digest(path) != expected:
            raise ValueError("interval checksum")
        print(len(b), expected)


if __name__ == "__main__":
    main()

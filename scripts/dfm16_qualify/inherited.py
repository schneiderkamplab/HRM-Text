"""Recompute the original combined-20 intervals without changing the full-parent source policy."""

import json

import numpy as np

from scripts.dfm15_audit.manifest import digest
from scripts.dfm15_audit.removal_impact import AUDIT, removal_bounds
from scripts.dfm16_qualify.resolve import Q

if __name__ == "__main__":
    b = removal_bounds()[0]["combined_20"]
    path = Q / "inherited.npy"
    np.save(path, b)
    receipt = json.loads((AUDIT / "superseded-combined20-receipt.json").read_text())
    print(len(b), digest(path), flush=True)
    if digest(path) != receipt["intervals_sha256"]:
        raise ValueError("interval checksum")

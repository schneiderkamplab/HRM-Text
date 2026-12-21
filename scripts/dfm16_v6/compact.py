"""Combine the two exclusion floors and physically compact the entire DFM16 backing."""

import json
import os
import re
from pathlib import Path

import numpy as np

from scripts.dfm15_audit import build_decontaminated as builder
from scripts.dfm15_audit.removal_impact import merge
from scripts.dfm16_qualify.build import OUT as V5
from scripts.dfm16_qualify.build import Q, digest, load
from scripts.dfm16_quality_candidate import BASE

SUFFIX = os.environ.get("DFM16_V6_SUFFIX", "")
if SUFFIX and not re.fullmatch(r"-[a-zA-Z0-9_-]+", SUFFIX):
    raise ValueError("bad replay suffix")
V = Q.parent / ("v6" + SUFFIX)
OUT = Q.parent / ("sampled_dfm16_v6" + SUFFIX)
FLOOR = Path("data/sampled_dfm15_decontaminated")
PIN = "7c9f4bbba08778e220a9cd9e1a1caeb03b5bb174aafe76ca1a2b0e2b429d99c6"


def policy():
    meta = json.loads((V5 / "metadata.json").read_text())
    if (
        digest(FLOOR / "removal-intervals.npy") != PIN
        or digest(Q / "bounds.npy") != meta["bounds_sha256"]
    ):
        raise ValueError("input policy")
    return merge(load(FLOOR, "removal-intervals").tolist() + load(Q, "bounds").tolist())


def guard():
    if (V / "SHA256SUMS").exists() or (OUT / "validated.json").exists():
        raise ValueError("Frozen v6. Set DFM16_V6_SUFFIX to a fresh replay name.")
    V.mkdir(exist_ok=True, parents=True)


def main():
    OUT.mkdir(exist_ok=True)
    V.mkdir(exist_ok=True)
    if (OUT / "tokens.npy").exists() or (OUT / "tokens.base.npy").exists():
        raise ValueError("existing backing")
    np.save(OUT / "removal-intervals.npy", policy())
    coords = builder.Coordinates(OUT / "removal-intervals.npy")
    if not (BASE / "tokens.npy").samefile(V5 / "tokens.base.npy"):
        raise ValueError("backing")
    print(len(coords.starts), int(coords.prefix[-1]), flush=True)
    builder.CORPUS = BASE
    builder.STAGE = OUT
    builder.copy_backing(coords)


if __name__ == "__main__":
    guard()
    main()

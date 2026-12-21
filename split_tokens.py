"""Read contiguous spans from an immutable base plus a separate token suffix."""

import hashlib
import json
from pathlib import Path

import numpy as np


class SplitTokens:
    def __init__(self, directory):
        root = Path(directory)
        manifest = json.loads((root / "tokens.parts.json").read_text())
        if manifest["format"] != "base-suffix-v1" or (root / "tokens.npy").exists():
            raise ValueError("Ambiguous or unsupported token storage")
        self.base = np.load(root / "tokens.base.npy", mmap_mode="r")
        self.suffix = np.load(root / "tokens.suffix.npy", mmap_mode="r")
        if (
            self.base.ndim != 1
            or self.suffix.ndim != 1
            or self.base.dtype != self.suffix.dtype
            or self.base.dtype.kind not in "ui"
            or self.base.dtype.str != manifest["dtype"]
            or len(self.base) != manifest["base_length"]
            or len(self.suffix) != manifest["suffix_length"]
            or hashlib.sha256(self.suffix).hexdigest() != manifest["suffix_sha256"]
        ):
            raise ValueError("Inconsistent token parts")

    def __getitem__(self, key):
        if not isinstance(key, slice) or key.step not in (None, 1):
            raise TypeError("Expected a contiguous token span")
        start, stop = int(key.start), int(key.stop)
        boundary = len(self.base)
        if (
            start < 0
            or stop < start
            or stop > boundary + len(self.suffix)
            or start < boundary < stop
        ):
            raise IndexError("Invalid token span")
        if start >= boundary:
            return self.suffix[start - boundary : stop - boundary]
        return self.base[start:stop]

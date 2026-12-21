"""Report post-snapshot converter flags independently, without changing frozen decisions."""

import json
from collections import Counter

import numpy as np

from scripts.dfm16_v7.census import LOG, V, load
from scripts.dfm16_v7.source import S


def report():
    prior = {tuple(r) for r in map(json.loads, (V / "flags.jsonl").open())}
    live = {
        tuple(r)
        for r in map(json.loads, (LOG / "store-v1/required-errors.jsonl").open())
    }
    if not prior <= live:
        raise ValueError("ledger diverged")
    delta = sorted(live - prior)
    keys = np.array([k for i, u, k in delta], np.int64)
    t = load(V, "targets")
    found = np.isin(t[:, 0], keys)
    return {
        "snapshot": len(prior),
        "observed": len(live),
        "additional": len(delta),
        "additional_sources": dict(Counter(S[i]["source"] for i, u, k in delta)),
        "native_tool_keys": t[found, 0].tolist(),
        "already_held": int(np.isin(keys, load(V, "holds")["k"]).sum()),
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))

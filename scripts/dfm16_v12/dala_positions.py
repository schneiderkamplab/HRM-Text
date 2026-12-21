"""Verify both targets of every sampled DaLA pair in the three actual v11 epochs."""

from collections import Counter

import numpy as np
from tokenizers import Tokenizer

from dfm12.io import file_hash, rows
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_pairs.index import ROOT
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v6.compact import V, load
from scripts.dfm16_v12.residual_positions import BASE, OUT, match, project
from scripts.dfm16_v12.retained import TOKENIZER


def expected(first, old, new):
    if old and new:
        raise ValueError("ambiguous rotation")
    return (first == 0 and not old) or new


def main():
    files = [OUT / f"{name}.jsonl" for name in ("dala", "rotated")]
    data = [p for f in files for p in rows(f)]
    ids = np.array([[int(k) for k in p["id"].split("/")] for p in data], dtype=np.int64)
    if ids.shape != (25507, 2) or len(np.unique(ids)) != ids.size or ids.min() < 0:
        raise ValueError("pair identity")
    a, b = ids.T
    peers = load(ROOT, "peers")
    features = load(ROOT, "features")
    if (
        not np.array_equal(peers[a], b)
        or not np.array_equal(peers[b], a)
        or not np.array_equal(
            features["label"][a], [int(p["acceptable"]) for p in data]
        )
        or not np.all(features["label"][b] == 2)
    ):
        raise ValueError("pair labels")
    records = load(ROOT, "targets")[ids.ravel()]
    targets, intact = project(records, Coordinates(BASE / "removal-intervals.npy"))
    if not intact.all() or len(np.unique(targets, axis=0)) != len(targets):
        raise ValueError("projected identity")
    tok = Tokenizer.from_file(str(TOKENIZER))
    tokens = load(BASE, "tokens.base")
    entries = []
    for i, p in enumerate(data):
        start, length = map(int, targets[2 * i, :2])
        x, y = map(int, targets[2 * i + 1, 2:])
        source = tokens[start + int(features["prefix"][a[i]]) : start + length - 5]
        dest = tokens[x : x + y - 2]
        if (
            tok.decode(source.tolist()) != p["source"]
            or tok.decode(dest.tolist()) != p["correction"]
            or len(dest) - len(source) != p["delta"]
        ):
            raise ValueError("review content drift")
        entries.append(
            {"id": p["id"], "first": p.get("first_epoch", 0), "positions": []}
        )
    patterns = Counter()
    for e in range(3):
        which = np.full(len(targets), -1, dtype=np.int64)
        for i, j in match(BASE / f"epoch_{e}", targets):
            if which[i] != -1:
                raise ValueError("duplicate draw")
            which[i] = j
        old = new = np.zeros(len(data), dtype=bool)
        if e:
            swap = load(V, f"rotation-{e}")
            old, new = [np.isin(a, col, kind="sort") for col in swap.T]
        for i, r in enumerate(entries):
            present = expected(r["first"], old[i], new[i])
            pair = which[2 * i : 2 * i + 2]
            if (
                not np.all((pair >= 0) == present)
                or (present and e < r["first"])
                or (e == r["first"] and not present)
            ):
                raise ValueError(f"rotation mismatch {e} {r['id']} {pair}")
            r["positions"].append(pair.tolist() if present else [])
        print(e, np.count_nonzero(which >= 0), flush=True)
    for r in entries:
        patterns["".join(str(int(bool(p))) for p in r["positions"])] += 1
    path = OUT / "dala-positions-01.jsonl"
    immutable_rows(path, entries)
    immutable(
        OUT / "dala-positions-01.json",
        {
            "training_ready": False,
            "patterns": patterns,
            "sha256": {f.name: file_hash(f) for f in [*files, path]},
        },
    )
    print(patterns)


if __name__ == "__main__":
    main()

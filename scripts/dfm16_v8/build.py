"""Append accepted repairs, then replay the original three draws through v7 projection."""

import json
import sys
from collections import Counter

import numpy as np

from scripts.dfm16_v6 import admit
from scripts.dfm16_v7 import build
from scripts.dfm16_v7.census import BASE, V, load
from scripts.dfm16_v7.census import OUT as PARENT
from scripts.dfm16_v8.recover import OUT, Q


def assemble():
    if (OUT / "metadata.json").exists():
        raise ValueError("existing")
    OUT.mkdir(exist_ok=True)
    prior = load(PARENT, "tokens.suffix")
    old = load(V, "holds")
    previous = load(V, "changes")
    indices = list(range(len(json.loads((Q / "jobs.json").read_text())))) + [
        100000 + i for i in json.loads((Q / "is-jobs.json").read_text())
    ]
    candidates = []
    stats = Counter()
    for idx in indices:
        for record in map(json.loads, (Q / "parts" / f"{idx}.jsonl").open()):
            k, i, u, row, j, status, z, pos, n, y = record
            stats[i, status] += 1
            if idx != z:
                raise ValueError("shard")
            if status in ("typed", "unchanged"):
                candidates.append((k, i, u, row, j, z, pos, n, y))
    records = np.array(candidates, np.int64)
    del candidates
    order = old["k"].argsort()
    ix = order[old["k"][order].searchsorted(records[:, 0])]
    if len(np.unique(ix)) != len(ix):
        raise ValueError("duplicate")
    for col, name in enumerate(("k", "i", "u", "row", "turn")):
        if not np.array_equal(old[name][ix], records[:, col]):
            raise ValueError(name)
    admit.OUT = OUT
    start = len(load(BASE, "tokens.base"))
    rejected = []
    while True:
        off = len(prior)
        fresh = records[records[:, 6] >= 0]
        size = off + int(fresh[:, 7:].sum())
        a = np.lib.format.open_memmap(
            OUT / "tokens.suffix.npy", mode="w+", dtype="<i4", shape=(size,)
        )
        a[:off] = prior
        added = np.empty_like(fresh)
        last = None
        for z, (k, i, u, row, j, idx, pos, n, y) in enumerate(fresh):
            if last != idx:
                part = np.fromfile(Q / "parts" / f"{idx}.bin", dtype="<i4")
                last = idx
            a[off : off + n + y] = part[pos : pos + n + y]
            added[z] = k, i, u, row, j, start + off, n, start + off + n, y
            off += n + y
        del a
        if off != size:
            raise ValueError("size")
        hits = admit.scan()
        print(len(records), len(added), size, len(hits), flush=True)
        if not hits:
            break
        ends = added[:, 7] + added[:, 8] - start
        cut = {}
        for lo, hi in hits:
            for z in range(
                ends.searchsorted(lo, "right"),
                min(len(added), ends.searchsorted(hi) + 1),
            ):
                _, i, u, row, j = added[z, :5]
                cut[i, row] = min(j, cut.get((i, row), j))
        drop = np.array(
            [j >= cut.get((i, row), j + 1) for _, i, u, row, j in records[:, :5]]
        )
        if not drop.any():
            raise ValueError("inherited overlap")
        rejected.extend(records[drop, 0].tolist())
        records = records[~drop]
    np.save(Q / "recovered.npy", records)
    np.save(Q / "changes.npy", np.vstack([previous, added]))
    np.save(Q / "holds.npy", old[~np.isin(old["k"], records[:, 0])])
    (Q / "admission.json").write_text(
        json.dumps(
            {
                "overlap_holds": rejected,
                "attempts": [[i, s, v] for (i, s), v in sorted(stats.items())],
            },
            indent=2,
        )
    )
    build.setup()


if __name__ == "__main__":
    build.V = Q
    build.OUT = OUT
    if sys.argv[1] == "assemble":
        assemble()
    else:
        build.epoch(int(sys.argv[1]))

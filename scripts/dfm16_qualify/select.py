"""Close physical exclusions over supervision units and rebalance within family."""

import json
from collections import Counter, defaultdict

import numpy as np

from scripts.dfm16_pairs.pairs import by_language
from scripts.dfm16_qualify.bounds import Q, finalize
from scripts.dfm16_quality_candidate import intersects
from scripts.dfm16_v5.build import ROOT, D
from scripts.dfm16_v5.patches import read


class Lookup:
    def __init__(self, bounds, end):
        self.bounds = bounds.T.copy()
        self.blocks = np.zeros(1 + (end >> 13), bool)
        for a, b in bounds.tolist():
            self.blocks[max(0, a - 4096) >> 13 : 1 + ((b - 1) >> 13)] = True

    def hits(self, a, b):
        if b.max(initial=0) > 4097:
            raise ValueError("unsupported span")
        i = np.flatnonzero(self.blocks[a >> 13])
        return i[intersects(a[i], b[i], self.bounds)]


def main():
    finalize()
    old = np.load(D / "policy.npy", "r") != 0
    z = np.load(ROOT / "targets.npy", "r")
    flags = np.zeros(len(z), np.uint8)
    lookup = Lookup(np.load(Q / "bounds.npy"), 296679337414 + 559842)
    for i in range(0, len(z), 1000000):
        part = z[i : i + 1000000]
        for a, b in [("a", "b"), ("x", "y")]:
            flags[i + lookup.hits(part[a], part[b])] |= 1
    flags[old] = 0
    for r in map(json.loads, (Q / "decisions.jsonl").open()):
        if r["was_live"]:
            flags[r["start"] : r["end"]] |= 2
    coverage = Counter()
    for r in read("conversation-map"):
        a, b = r["start"], r["end"]
        if old[a]:
            continue
        if b > a + 1 and flags[a:b].any():
            flags[a:b] |= 4
        if not flags[a]:
            coverage[r["language"]] += 1
    peers = np.load(ROOT / "peers.npy", "r")
    labels = np.load(ROOT / "features.npy", "r")["label"]
    ids = np.flatnonzero(flags)
    partners = peers[ids]
    flags[partners[partners >= 0]] |= 8
    groups = defaultdict(list)
    for shards in by_language().values():
        for family, s in shards:
            sl = slice(s["left"], s["right"])
            groups[family].append(
                s["left"] + np.flatnonzero(~old[sl] & (flags[sl] == 0))
            )
    counts = {}
    rng = np.random.default_rng(161205)
    for family, parts in sorted(groups.items()):
        ids = np.concatenate(parts)
        label = labels[ids]
        d = int((label == 1).sum()) - int((label == 0).sum())
        if d:
            drop = rng.choice(ids[label == int(d > 0)], abs(d), replace=False)
            flags[drop] |= 16
            flags[peers[drop]] |= 16
    for family, parts in sorted(groups.items()):
        ids = np.concatenate(parts)
        ids = ids[flags[ids] == 0]
        p = peers[ids]
        if np.any(p < 0) or np.any(old[p] | (flags[p] != 0)) or np.any(peers[p] != ids):
            raise ValueError(family)
        no, yes, co = np.bincount(labels[ids], minlength=3).tolist()
        if not no or no != yes or co != 2 * yes:
            raise ValueError(family)
        counts[family] = [no, yes, co]
    if len(counts) != 73 or len(coverage) != 18 or np.any(old & (flags != 0)):
        raise ValueError("coverage")
    np.save(Q / "withdraw.npy", flags)
    stats = {
        "families": counts,
        "conversations": coverage,
        "reasons": {
            str(bit): int(np.count_nonzero(flags & bit)) for bit in (1, 2, 4, 8, 16)
        },
    }
    (Q / "selection.json").write_text(json.dumps(stats, indent=2))
    print(
        stats["reasons"],
        sum(coverage.values()),
        np.sum(list(counts.values()), axis=0),
        flush=True,
    )


if __name__ == "__main__":
    main()

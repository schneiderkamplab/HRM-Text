"""Rotate only valid surplus negative pairs, preserving family and category."""

import json
from collections import defaultdict

import numpy as np

from scripts.dfm16_qualify.build import RANGES, ROOT, D
from scripts.dfm16_qualify.select import Lookup, by_language
from scripts.dfm16_v6.compact import Q, V, guard, load, policy


def draw(live, pool, rng):
    # Cycle a shuffled list, maximizing unique examples before any repeat.
    live = rng.permutation(live)
    cycle = np.concatenate((live, rng.permutation(pool)))
    for e in (1, 2):
        new = cycle[np.arange(e * len(live), (e + 1) * len(live)) % len(cycle)]
        old = live[~np.isin(live, new)]
        add = new[~np.isin(new, live)]
        if len(old) != len(add) or len(np.unique(new)) != len(live):
            raise ValueError("cycle")
        yield old, add


def main():
    data = load(ROOT, "targets")
    lookup = Lookup(policy(), 296679337414)
    overlap = np.zeros(len(data), bool)
    for i in range(0, len(data), 1000000):
        part = data[i : i + 1000000]
        for s, n in [("a", "b"), ("x", "y")]:
            overlap[i + lookup.hits(part[s], part[n])] = True
    np.save(V / "overlap.npy", overlap)
    overlap |= load(V, "strict-targets")
    p = load(ROOT, "peers")
    f = load(ROOT, "features")
    m = load(D, "policy")
    w = load(Q, "withdraw").copy()
    w[load(V, "strict-drop")] = 1
    dmg = load(ROOT, "corruption")
    cat = np.array([r["category"] for r in json.loads(RANGES.read_text())["ranges"]])
    groups = defaultdict(list)
    for shards in by_language().values():
        for family, s in shards:
            sl = slice(s["left"], s["right"])
            ids = s["left"] + np.flatnonzero(f["label"][sl] == 0).astype(np.int32)
            groups[family].append(ids)
    rng = np.random.default_rng(160006)
    report = {}
    changes = [[], []]
    for family, parts in sorted(groups.items()):
        ids = np.concatenate(parts)
        live = ids[(m[ids] == 0) & (w[ids] == 0)]
        pool = ids[(m[ids] == 512) & ~overlap[ids]]
        pool = pool[(m[p[pool]] == 512) & ~overlap[p[pool]] & (dmg[p[pool]] == 0)]
        if (
            np.any(overlap[live] | overlap[p[live]])
            or np.any(p[pool] < 0)
            or np.any(p[p[pool]] != pool)
            or np.any(f["label"][p[pool]] != 2)
            or np.any(f["src"][pool] != f["src"][p[pool]])
            or np.any(f["src"][pool] == f["dst"][p[pool]])
        ):
            raise ValueError(family)
        switches = []
        for e, (old, new) in enumerate(draw(live, pool, rng)):
            for a, b in [(old, new), (p[old], p[new])]:
                if not np.array_equal(cat[data["rid"][a]], cat[data["rid"][b]]):
                    raise ValueError("category")
            changes[e].append(np.column_stack([old, new]))
            switches.append(len(old))
        report[family] = {
            "live": len(live),
            "eligible_extra": len(pool),
            "unique_extra": min(2 * len(live), len(pool)),
            "swaps": switches,
        }
    for e, parts in enumerate(changes, 1):
        a = np.concatenate(parts)
        np.save(V / f"rotation-{e}.npy", a)
        print(e, a.shape, flush=True)
    (V / "rotation.json").write_text(json.dumps(report, indent=2))
    print(sum(r["unique_extra"] for r in report.values()))


if __name__ == "__main__":
    guard()
    main()

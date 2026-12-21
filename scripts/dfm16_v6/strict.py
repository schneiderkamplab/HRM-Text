"""Close the additional DaLA registry exclusions over whole conversations and paired tasks."""

from collections import defaultdict

import numpy as np

from scripts.dfm16_qualify.bounds import expand, merge
from scripts.dfm16_qualify.build import ROOT, D
from scripts.dfm16_qualify.select import Lookup, by_language
from scripts.dfm16_v6.compact import Q, V, guard, load
from scripts.dfm16_v6.generate import rows


def main():
    bounds = merge(list(expand(load(V, "extra-dala"))))
    np.save(V / "strict.npy", bounds)
    lookup = Lookup(bounds, 296679337414)
    a = load(ROOT, "targets")
    hit = np.zeros(len(a), bool)
    for i in range(0, len(a), 1000000):
        part = a[i : i + 1000000]
        for s, n in [("a", "b"), ("x", "y")]:
            hit[i + lookup.hits(part[s], part[n])] = True
    for r in rows(ROOT / "conversation-map.jsonl"):
        j, h = r["start"], r["end"]
        if h > j + 1 and hit[j:h].any():
            hit[j:h] = True
    p = load(ROOT, "peers")
    ids = np.flatnonzero(hit & (p >= 0))
    hit[p[ids]] = True
    np.save(V / "strict-targets.npy", hit)
    live = (load(D, "policy") == 0) & (load(Q, "withdraw") == 0)
    z = load(ROOT, "features")["label"]
    groups = defaultdict(list)
    for shards in by_language().values():
        for family, s in shards:
            sl = slice(s["left"], s["right"])
            groups[family].append(s["left"] + np.flatnonzero(live[sl] & ~hit[sl]))
    rng = np.random.default_rng(6007)
    removed = live & hit
    print(len(bounds), int(hit.sum()), int(removed.sum()), flush=True)
    for family, parts in sorted(groups.items()):
        ids = np.concatenate(parts)
        labels = z[ids]
        d = int((labels == 1).sum()) - int((labels == 0).sum())
        if d:
            drop = rng.choice(ids[labels == int(d > 0)], abs(d), replace=False)
            removed[drop] = True
            removed[p[drop]] = True
        a, b, c = np.bincount(z[ids[~removed[ids]]], minlength=3)
        if not a or a != b or c != 2 * a:
            raise ValueError(family)
    np.save(V / "strict-drop.npy", np.flatnonzero(removed).astype(np.int32))
    print(int(removed.sum()))


if __name__ == "__main__":
    guard()
    main()

"""Extract differing-result bundles for conditional synthetic binding review."""

import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

from scripts.dfm16_v11 import screen
from scripts.dfm16_v12.unique import LEGACY, V8, P, Q, V, rows


def invariant(functions, results):
    return (
        len(results) == len(functions) >= 2
        and len({json.dumps(y, sort_keys=True) for y in results}) == 1
    )


def main():
    screen.groups = defaultdict(lambda: defaultdict(list))
    for (i, row, j, k, u), reason in rows(P / "screen.jsonl"):
        if reason == "ambiguous":
            screen.groups[i][row].append((k, u, j))
    screen.denied = screen.rejected = screen.existing = set()
    screen.pins = json.loads((V / "is-sources.json").read_text())
    screen.anchor = lambda f, y: True
    jobs = [
        (i, g, off)
        for i, start, g, off in json.loads((V8 / "jobs.json").read_text())
        if i in LEGACY
    ] + [(i, 0, 0) for i in sorted(screen.groups) if i not in LEGACY]
    counts = defaultdict(Counter)
    with ProcessPoolExecutor(20) as pool, (Q / "orders.jsonl").open("w") as out:
        for records in pool.map(screen.shard, jobs):
            for key, reason, *extra in records:
                counts["dolci" if key[0] in LEGACY else "is"][reason] += 1
                if extra:
                    if all(invariant(f, y) for f, y in extra[-1]):
                        continue
                    print(json.dumps([key, *extra]), file=out)
    if sum(map(sum, [r.values() for r in counts.values()])) != 345483:
        raise ValueError("coverage")
    print(counts)
    (Q / "orders.json").write_text(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()

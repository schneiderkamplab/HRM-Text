"""Check all replayable Icelandic splits against v9 native Icelandic draws."""

import json
from collections import defaultdict

from scripts.dfm16_v10.admit import BASE, PARENT
from scripts.dfm16_v10.review import items
from scripts.dfm16_v10.toolmind import digest
from scripts.dfm16_v10.triage import LOG, P, Q, V, load, rows, writable


def check():
    target = defaultdict(set)
    for i, u, j, s, k, _, p, t, ms, tools in items():
        target[len(p), len(t)].add(digest(p, t))
    held = set(load(P, "holds")["k"].tolist())
    edits = {
        k: (a, n, x, y) for k, i, u, row, j, a, n, x, y in load(P, "changes").tolist()
    }
    keys = load(LOG / "eligibility", "keys")
    base = load(BASE, "tokens.base")
    suffix = load(PARENT, "tokens.suffix")
    duplicates = []
    total = 0
    for k, i, u, j, c, r in rows(V / "is.jsonl"):
        if k in held:
            continue
        total += 1
        a, n, x, y = edits.get(k, keys[k])
        if (n, y) not in target:
            continue
        if a >= len(base):
            a -= len(base)
            x -= len(base)
            data = suffix
        else:
            data = base
        h = digest(data[a : a + n], data[x : x + y])
        if h in target[n, y]:
            duplicates.append([k, h.hex()])
    if total != 882588 - 361377:
        raise ValueError("coverage")
    return {"checked": total, "matches": duplicates}


if __name__ == "__main__":
    writable()
    result = check()
    print(result)
    (Q / "duplicates.json").write_text(json.dumps(result))

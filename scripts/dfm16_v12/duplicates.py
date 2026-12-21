"""Check all candidate prompt and label pairs against retained native tool draws."""

import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_v7.census import BASE, LOG
from scripts.dfm16_v10.toolmind import digest
from scripts.dfm16_v12.unique import OUT as PARENT
from scripts.dfm16_v12.unique import P, Q, V, load, rows


def block(ids):
    coords = keys[ids].copy()
    pos = edited_ids.searchsorted(ids)
    selected = np.flatnonzero(edited_ids[pos.clip(max=len(edited_ids) - 1)] == ids)
    coords[selected] = edited[pos[selected], 5:]
    match = np.flatnonzero(np.isin(coords[:, 1] * 8192 + coords[:, 3], lengths))
    out = []
    for z in match:
        a, n, x, y = coords[z]
        if a >= len(base):
            a -= len(base)
            x -= len(base)
            data = suffix
        else:
            data = base
        h = digest(data[a : a + n], data[x : x + y])
        if h in candidates:
            out.append([int(ids[z]), h.hex()])
    return out


def audit(source="pilot.jsonl", report="duplicates.json"):
    global keys, edited, edited_ids, base, suffix, candidates, lengths
    candidates = {
        digest(r[6], r[7]): len(r[6]) * 8192 + len(r[7]) for r in rows(Q / source)
    }
    lengths = np.unique(list(candidates.values()))
    keys = load(LOG / "eligibility", "keys")
    base = load(BASE, "tokens.base")
    suffix = load(PARENT, "tokens.suffix")
    edited = load(P, "changes")
    edited = edited[np.argsort(edited[:, 0])]
    edited_ids = edited[:, 0]
    targets = load(V, "targets")[:, 0]
    ids = targets[~np.isin(targets, load(P, "holds")["k"])]
    with ThreadPoolExecutor(12) as pool:
        matches = [
            r for part in pool.map(block, np.array_split(ids, 128)) for r in part
        ]
    print(len(ids), len(candidates), len(matches))
    (Q / report).write_text(
        json.dumps(
            {"checked": len(ids), "distinct": len(candidates), "matches": matches},
            indent=2,
        )
    )


if __name__ == "__main__":
    audit()

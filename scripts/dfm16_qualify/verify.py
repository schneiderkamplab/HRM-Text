"""Read back every surviving field and independently test both spans for overlap."""

import csv
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from scripts.dfm16_qualify.build import (
    DEST,
    FIELDS,
    KEYS,
    OUT,
    ROOT,
    D,
    Q,
    batches,
    load,
)
from scripts.dfm16_v5.patches import read
from split_tokens import SplitTokens


def verify_epoch(e):
    folder = OUT / f"epoch_{e}"
    parent = DEST / folder.name
    info = json.loads((folder / "review.json").read_text())
    removed = load(folder, "excluded_parent_rows")
    if (
        removed[0] < 0
        or np.any(np.diff(removed) <= 0)
        or removed[-1] >= len(load(parent, "inst_len"))
    ):
        raise ValueError("exclusions")
    counts = [info[k] for k in ["rows", "tokens", "response_tokens"]]
    with (folder / "inventory.csv").open() as f:
        rows = list(csv.DictReader(f))
    if counts != [sum(int(r[k]) for r in rows) for k in KEYS]:
        raise ValueError("inventory")
    names = list(FIELDS) + (
        ["category_id"] if (parent / "category_id.npy").exists() else []
    )
    source = [load(parent, k) for k in names]
    arrays = [load(folder, k) for k in names]
    if any(len(v) != counts[0] for v in arrays):
        raise ValueError("rows")
    tokens = SplitTokens(OUT)
    end = len(tokens.base) + len(tokens.suffix)
    lo, hi = load(Q, "bounds").T.copy()
    # Coarse test on both endpoints. A shifted row spans at most two 16K pages.
    marked = np.zeros(1 + (end >> 14), bool)
    for l, h in zip(lo.tolist(), hi.tolist(), strict=True):
        marked[l >> 14 : 1 + ((h - 1) >> 14)] = True
    cursor = 0
    total = 0
    resp = 0
    maximum = 0
    suffix = []
    for sl, keep in batches(len(source[0]), removed):
        stop = cursor + int(keep.sum())
        for orig, out in zip(source, arrays, strict=True):
            if not np.array_equal(orig[sl][keep], out[cursor:stop]):
                raise ValueError((e, cursor))
        a, b, x, y = [v[cursor:stop] for v in arrays[:4]]
        if not b.all() or not y.all() or (b + y).max() > 4097:
            raise ValueError("length")
        maximum = max(maximum, int((b + y).max()))
        for s, n in [(a, b), (x, y)]:
            if (
                np.any(s >= end)
                or np.any(s + n > end)
                or np.any((s < len(tokens.base)) & (s + n > len(tokens.base)))
            ):
                raise ValueError("storage")
            ids = np.flatnonzero(marked[s >> 14] | marked[(s + n - 1) >> 14])
            if np.any(
                lo.searchsorted((s + n)[ids]) != hi.searchsorted(s[ids], "right")
            ):
                raise ValueError("benchmark overlap")
            suffix.extend((cursor + np.flatnonzero(s >= len(tokens.base))).tolist())
        total += int((b + y).sum())
        resp += int(y.sum())
        cursor = stop
    if counts != [cursor, total, resp]:
        raise ValueError("totals")
    ids = np.array(sorted(map(int, json.loads((OUT / "edits.json").read_text()))))
    pos = load(ROOT, f"epoch-{e}")[ids]
    pos = pos - load(parent, "excluded_parent_rows").searchsorted(pos)
    pos = pos - removed.searchsorted(pos.astype(removed.dtype))
    if sorted(set(suffix)) != sorted(pos.tolist()):
        raise ValueError("suffix coverage")
    np.save(Q / f"edited-{e}.npy", pos)
    return dict(**info, max_raw=maximum, edited_rows=len(pos), edited_spans=len(suffix))


def main():
    withdrawn = load(Q, "withdraw")
    held = (load(D, "policy") != 0) | (withdrawn != 0)
    for name in ["decisions", "dialogues"]:
        for r in map(json.loads, (Q / (name + ".jsonl")).open()):
            if not held[r["start"] : r["end"]].all():
                raise ValueError(r["id"])
    counts = json.loads((Q / "selection.json").read_text())
    live = 0
    for r in read("conversation-map"):
        a, b = r["start"], r["end"]
        if b > a + 1 and np.any(held[a:b] != held[a]):
            raise ValueError("partial conversation")
        live += int(not held[a])
    if live != sum(counts["conversations"].values()):
        raise ValueError("coverage")
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(verify_epoch, range(3)))
    (Q / "verified.json").write_text(json.dumps(results, indent=2))
    print(results, flush=True)


if __name__ == "__main__":
    main()

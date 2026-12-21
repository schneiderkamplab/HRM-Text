import csv
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from scripts.dfm16_european import BASE, OUT, ULTRA

P = Path("data/dfm16/european-story5-v1")


def ranges():
    with open(
        "data/dfm16/quality-revision/inherited-scale-01/source-ranges.jsonl"
    ) as f:
        return list(map(json.loads, f))


def caps(e):
    with (OUT / f"caps-{e}.csv").open() as f:
        return list(csv.DictReader(f))


def index(e):
    rows = caps(e)
    ids = {
        (r["stage"], r["response_source"]): i
        for i, r in enumerate(rows)
        if r["posttrain"] != r["parent_rows"] or r["response_source"] == ULTRA
    }
    ends = []
    codes = []
    for r in ranges():
        c = ids.get((r["stage"], r["source"]), -1)
        if codes and c == codes[-1]:
            ends[-1] = r["mapped_end"]
        else:
            codes.append(c)
            ends.append(r["mapped_end"])
    base = ends[-1]
    ends = np.array(ends, dtype=np.uint64)
    codes = np.array([*codes, -1], dtype=np.int32)
    src = BASE / f"epoch_{e}"
    a, b = [np.load(src / f"{k}_start.npy", "r") for k in ("inst", "resp")]
    indices = []
    labels = []
    for start in range(0, len(b), 2000000):
        u = b[start : start + 2000000].copy()
        mask = u >= base
        u[mask] = a[start : start + 2000000][mask]
        c = codes[ends.searchsorted(u, "right")]
        ix = np.flatnonzero(c >= 0)
        indices.append(ix + start)
        labels.append(c[ix])
    ix = np.concatenate(indices)
    labels = np.concatenate(labels)
    np.save(P / f"ix-{e}.npy", ix)
    np.save(P / f"labels-{e}.npy", labels)
    counts = np.bincount(labels, minlength=len(rows))
    mismatch = (
        [
            (i, r["response_source"], int(counts[i]) - int(r["parent_rows"]))
            for i, r in enumerate(rows)
            if i in set_ids and counts[i] != int(r["parent_rows"])
        ]
        if (set_ids := set(ids.values()))
        else []
    )
    print(
        e,
        len(ix),
        len(mismatch),
        sum(abs(r[-1]) for r in mismatch),
        str(mismatch[:3])[:350],
        flush=True,
    )
    (P / f"mismatch-{e}.json").write_text(json.dumps(mismatch))


if __name__ == "__main__":
    P.mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(index, range(3)))

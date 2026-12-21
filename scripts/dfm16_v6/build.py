"""Preserve surviving row order with in-place paired substitutions and seeded interleaving."""

import csv
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from numba import njit

from scripts.dfm16_qualify.build import FIELDS, KEYS, RANGES, ROOT
from scripts.dfm16_v6.compact import FLOOR, OUT, V5, V, digest, guard, load, policy
from scripts.dfm16_v6.generate import rows


@njit(nogil=True)
def project(starts, lengths, lo, hi, prefix, page):
    out = np.empty_like(starts)
    for i in range(len(starts)):
        a = starts[i]
        j = page[a >> 16]
        while j < len(hi) and hi[j] <= a:
            j += 1
        if j < len(hi) and lo[j] < a + lengths[i]:
            raise ValueError("excluded span")
        out[i] = a - prefix[j]
    return out


def lookup(bounds, end=296681000000):
    lo, hi = bounds.T.copy()
    prefix = np.r_[np.uint64(0), (hi - lo).cumsum()]
    page = hi.searchsorted(np.arange(0, end, 65536, dtype=np.uint64), "right").astype(
        np.int32
    )
    return lo, hi, prefix, page


def inventory(folder, src, arrays, removed, swaps, records, add, extra, ranges):
    with (src / "inventory.csv").open() as f:
        table = list(csv.DictReader(f))
    keyed = {(r["stage"], r["response_source"]): r for r in table}
    totals = np.zeros((len(ranges), 3), dtype=np.int64)

    def adjust(ids, b, y, sign):
        for j, w in enumerate((None, b + y, y)):
            totals[:, j] += sign * np.bincount(
                ids, weights=w, minlength=len(ranges)
            ).astype(np.int64)

    ends = np.array([r["end"] for r in ranges], dtype="uint64")
    adjust(
        ends.searchsorted(arrays[2][removed], "right"),
        arrays[1][removed],
        arrays[3][removed],
        -1,
    )
    for col, sign in [(1, -1), (2, 1)]:
        for i in range(0, len(swaps), 1000000):
            r = records[swaps[i : i + 1000000, col]]
            adjust(r["rid"], r["b"], r["y"], sign)
    adjust(records["rid"][add], extra[:, 1], extra[:, 3], 1)
    for i in np.flatnonzero(totals.any(axis=1)):
        source = ranges[i]
        row = keyed[source["stage"], source["source"]]
        for k, change in zip(KEYS, totals[i], strict=True):
            row[k] = int(row[k]) + int(change)
            if row[k] < 0:
                raise ValueError(row)
    for r in json.loads((FLOOR / "agreement-caps.json").read_text())[
        "excluded_original_source_ranges"
    ]:
        row = keyed.get((r["stage"], r["source"]))
        if row and any(int(row[k]) for k in KEYS):
            raise ValueError("source cap")
    with (folder / "inventory.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=table[0])
        writer.writeheader()
        writer.writerows(table)
    return [sum(int(r[k]) for r in table) for k in KEYS]


def epoch(e, coords, ranges, admitted):
    src = V5 / f"epoch_{e}"
    folder = OUT / src.name
    folder.mkdir(exist_ok=True)
    names = list(FIELDS) + (["category_id"] if e == 0 else [])
    arrays = [load(src, k) for k in names]
    removed = load(V, f"removed-{e}")
    swaps = load(V, f"swaps-{e}")
    records = load(ROOT, "targets")
    n = len(arrays[0])
    count = n - len(removed) + len(admitted)
    rng = np.random.default_rng(16600 + e)
    positions = np.sort(rng.choice(count, len(admitted), replace=False))
    order = rng.permutation(len(admitted))
    extra = np.array([admitted[i]["fields"] for i in order], dtype=np.uint64)
    add = np.array([admitted[i]["start"] for i in order])
    np.save(folder / "insertions.npy", np.column_stack([positions, add]))
    category = np.array([r["category"] for r in ranges])
    extra = np.column_stack([extra, category[records["rid"][add]].astype(np.uint64)])
    expected = inventory(
        folder, src, arrays, removed, swaps, records, add, extra, ranges
    )
    print(e, expected, flush=True)
    if count != expected[0]:
        raise ValueError("inventory count")
    outputs = [
        np.lib.format.open_memmap(
            folder / (k + ".npy"), mode="w+", dtype=a.dtype, shape=(count,)
        )
        for k, a in zip(names, arrays, strict=True)
    ]
    original = 0
    insertion = 0
    swap = 0
    drop = 0
    for start in range(0, count, 1000000):
        stop = min(count, start + 1000000)
        end = positions.searchsorted(stop)
        slots = positions[insertion:end] - start
        take = stop - start - len(slots)
        last = original + take
        while True:
            d = removed.searchsorted(np.int32(last))
            adjusted = original + take + d - drop
            if adjusted == last:
                break
            last = adjusted
        keep = np.ones(last - original, bool)
        keep[removed[drop:d] - original] = False
        ix = swaps[:, 0].searchsorted(np.int32(last))
        delta = swaps[swap:ix]
        rr = records[delta[:, 2]]
        values = []
        for j, a in enumerate(arrays):
            value = a[original:last].copy()
            if j < 4:
                value[delta[:, 0] - original] = rr["abxy"[j]]
            elif len(delta):
                raise ValueError("epoch zero rotation")
            values.append(value[keep])
        for j in [0, 2]:
            values[j] = project(values[j], values[j + 1], *coords)
        base = np.ones(stop - start, bool)
        base[slots] = False
        for j, out in enumerate(outputs):
            out[start:stop][base] = values[j]
            out[start:stop][slots] = extra[insertion:end, j]
        insertion, original, swap, drop = end, last, ix, d
        if stop % 50000000 == 0:
            print(e, stop, flush=True)
    if (
        original != n
        or insertion != len(extra)
        or swap != len(swaps)
        or drop != len(removed)
    ):
        raise ValueError("cursor")
    for out in outputs:
        out.flush()
    info = {
        "epoch": e,
        "rows": count,
        "tokens": expected[1],
        "response_tokens": expected[2],
        "removed": len(removed),
        "paired_substitutions": len(swaps) // 2,
        "inserted": len(add),
    }
    (folder / "review.json").write_text(json.dumps(info, indent=2))
    print(info, flush=True)
    return info


def main():
    if (OUT / "validated.json").exists():
        raise ValueError("frozen")
    if not (V / "admission.json").exists():
        raise ValueError("admission")
    if not np.array_equal(policy(), load(OUT, "removal-intervals")):
        raise ValueError("policy")
    coords = lookup(policy())
    meta = json.loads((V5 / "metadata.json").read_text())
    meta["v5_qualification_sha256"] = meta.pop("qualification_sha256")
    meta.update(
        review_parent=str(V5),
        index_parent=str(V5),
        training_ready=False,
        qualification_required=True,
        removal_sha256=digest(OUT / "removal-intervals.npy"),
        source_caps={"lexdk": 0, "dbc": 0, "dbc_repaired": 0},
    )
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2))
    ranges = json.loads(RANGES.read_text())["ranges"]
    admitted = list(rows(V / "admitted.jsonl"))
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(lambda e: epoch(e, coords, ranges, admitted), range(3)))
    meta["total_length"] = round(sum(r["tokens"] for r in results) / 3)
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    guard()
    main()

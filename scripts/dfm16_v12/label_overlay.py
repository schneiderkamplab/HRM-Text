"""Append only allowed boxed-label repairs and retain the original epoch ranks."""

import hashlib

import numpy as np

from scripts.dfm16_v6 import admit
from scripts.dfm16_v7.finish import read, sha, write
from scripts.dfm16_v12.retained import BASE, OUT, load


def inputs(base, version):
    union = OUT / f"boxed-union-{base}-{version}.json"
    report = read(union)
    exclusions = OUT / f"exclusions-{version}.json"
    if report["exclusions"] != sha(exclusions) or report["training_ready"]:
        raise ValueError("unverified union")
    held = {tuple(r["coord"]) for r in read(exclusions)["targets"]}
    rows = []
    parts = []
    removed = []
    offset = 0
    suffixes = ["", "-expanded"]
    if "contracts_sha256" in read(exclusions):
        suffixes.append("-contracts")
    if set(report["readbacks"]) != {
        f"boxed-patch-{base}{suffix}" for suffix in suffixes
    }:
        raise ValueError("incomplete union")
    for suffix in suffixes:
        path = OUT / f"boxed-patch-{base}{suffix}"
        check = read(path / "readback.json")
        receipt = read(path / "receipt.json")
        if (
            sha(path / "readback.json") != report["readbacks"][path.name]
            or sha(path / "receipt.json") != check["receipt"]
            or receipt["overlaps"]
        ):
            raise ValueError("label receipt")
        for f in ("tokens.suffix.npy", "rows.npy"):
            if sha(path / f) != receipt["hashes"][f]:
                raise ValueError("label drift")
        tokens = load(path, "tokens.suffix")
        for r in load(path, "rows"):
            key = tuple(map(int, r[:4]))
            if key in held:
                removed.append(list(key))
                continue
            start, n, y = map(int, r[4:7])
            if (
                start < 0
                or min(n, y) <= 0
                or n != key[1]
                or start + n + y > len(tokens)
            ):
                raise ValueError("label bounds")
            parts.append(tokens[start : start + n + y])
            rows.append([*key, offset, n, y, *r[7:]])
            offset += n + y
    data = np.array(rows, dtype=np.int64)
    if (
        len(data) != report["repairable"]
        or removed != report["removed"]
        or len(np.unique(data[:, :4], axis=0)) != len(data)
        or int((data[:, 6] - data[:, 3]).sum()) != report["label_delta"]
    ):
        raise ValueError("label coverage")
    return data, np.concatenate(parts), sha(union)


def append(out, audit, old, base, version):
    rows, tokens, pin = inputs(base, version)
    combined = np.lib.format.open_memmap(
        out / "tokens.suffix.npy",
        mode="w+",
        dtype=old.dtype,
        shape=(len(old) + len(tokens),),
    )
    combined[: len(old)] = old
    combined[len(old) :] = tokens
    combined.flush()
    info = read(out / "tokens.parts.json")
    info.update(
        suffix_length=len(combined), suffix_sha256=hashlib.sha256(combined).hexdigest()
    )
    write(out / "tokens.parts.json", info)
    admit.OUT = out
    if admit.scan():
        raise ValueError("combined benchmark hit")
    rows[:, 4] += len(old) + len(load(BASE, "tokens.base"))
    np.save(audit / "labels.npy", rows)
    write(
        audit / "labels.json",
        {
            "training_ready": False,
            "union": pin,
            "count": len(rows),
            "indices": sha(audit / "labels.npy"),
            "tokens": sha(out / "tokens.suffix.npy"),
        },
    )
    return rows


def positions(rows, e, original):
    order = np.argsort(rows[:, 7 + e])
    ids = rows[order, 7 + e]
    if (
        np.any(ids < 0)
        or np.any(ids[1:] <= ids[:-1])
        or not np.array_equal(
            np.column_stack([v[ids] for v in original[:4]]), rows[order, :4]
        )
    ):
        raise ValueError("label coordinates")
    a, b, y = rows[order, 4:7].T
    return ids, np.column_stack([a, b, a + b, y])

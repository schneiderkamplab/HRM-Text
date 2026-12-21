"""Fingerprint actual DaLA source sentences and outputs, preserving all original offsets."""

import json

import numpy as np
from numba import njit

from scripts.dfm16_pairs.index import BASE, ROOT

FEATURE = np.dtype(
    [
        ("src", "u8"),
        ("dst", "u8"),
        ("label", "i1"),
        ("prefix", "u2"),
        ("template", "u8"),
    ]
)


@njit
def digest(tokens, start, end):
    value = np.uint64(14695981039346656037)
    for i in range(start, end):
        value = (value ^ np.uint64(tokens[i])) * np.uint64(1099511628211)
    return value


@njit
def parse(rows, tokens, legacy, task):
    out = np.zeros(len(rows), dtype=FEATURE)
    for i, r in enumerate(rows):
        a = np.int64(r["a"])
        b = np.int64(r["b"])
        x = np.int64(r["x"])
        y = np.int64(r["y"])
        last = a + b - 5
        if not (
            tokens[last] == 106
            and tokens[last + 1] == 107
            and tokens[last + 2] == 105
            and tokens[last + 3] == 4368
            and tokens[last + 4] == 107
            and tokens[x + y - 2] == 106
            and tokens[x + y - 1] == 107
        ):
            out[i]["label"] = -4
            continue
        p = a + 4
        skip = 2 if legacy and task == 2 else 1
        while p < last and skip:
            if tokens[p] == 108:
                skip -= 1
            p += 1
        if skip or p >= last:
            out[i]["label"] = -3
            continue
        out[i]["prefix"] = p - a
        out[i]["template"] = digest(tokens, a, p)
        out[i]["src"] = digest(tokens, p, last)
        out[i]["dst"] = digest(tokens, x, x + y - 2)
        if task == 2 or (task == 0 and y != 3):
            out[i]["label"] = 2
        elif y == 3 and tokens[x] == (2489 if legacy else 4443):
            out[i]["label"] = 1
        elif y == 3 and tokens[x] == (14338 if legacy else 1904):
            out[i]["label"] = 0
        else:
            out[i]["label"] = -2
    return out


def group(name):
    if name.startswith("giannor_"):
        return "dfm11_da", 2 if "gec" in name else 1
    key = name.split("__")[0].replace("-", "_")
    for ending, task in (("_acceptability", 1), ("_correction", 2)):
        if key.endswith(ending):
            return key.removesuffix(ending), task
    if key in ("dfm12_dala_en", "dfm12_dala_nl"):
        return key, 0
    raise ValueError(name)


def main():
    records = np.load(ROOT / "targets.npy", "r")
    tokens = np.load(BASE / "tokens.npy", "r")
    features = np.lib.format.open_memmap(
        ROOT / "features.npy", mode="w+", dtype=FEATURE, shape=(len(records),)
    )
    for j, s in enumerate(json.loads((ROOT / "shards.json").read_text())):
        if "multilingual-synthetic" in s["name"]:
            continue
        family, task = group(s["name"])
        sl = slice(s["left"], s["right"])
        z = parse(records[sl], tokens, family == "dfm11_da", task)
        features[sl] = z
        if j % 100 == 0 or np.any(z["label"] < 0):
            print(j, s["name"], np.unique(z["label"], return_counts=True), flush=True)
    features.flush()
    print("complete", flush=True)


if __name__ == "__main__":
    main()

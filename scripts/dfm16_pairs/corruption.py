"""Audit correction transformations against their sampled inputs, independently of label frequency."""

import json
from collections import Counter

import numpy as np
from numba import njit
from tokenizers import Tokenizer

from scripts.dfm16_pairs.features import group
from scripts.dfm16_pairs.index import BASE, ROOT


@njit
def scan(a, z, v, digits, invalid):
    out = np.zeros(len(a), dtype=np.uint8)
    for i, r in enumerate(a):
        if z[i]["label"] != 2:
            continue
        left = np.int64(r["a"]) + np.int64(z[i]["prefix"])
        right = np.int64(r["a"]) + np.int64(r["b"]) - 5
        x = np.int64(r["x"])
        y = x + np.int64(r["y"]) - 2
        if y <= x or right <= left:
            out[i] = 8
            continue
        j = x
        for k in range(left, right):
            if invalid[v[k]]:
                out[i] = out[i] | 2
            if digits[v[k]]:
                while j < y and not digits[v[j]]:
                    j += 1
                if j >= y or v[k] != v[j]:
                    out[i] = out[i] | 1
                j += 1
        while j < y:
            if digits[v[j]]:
                out[i] = out[i] | 1
            j += 1
        for k in range(x, y):
            if invalid[v[k]]:
                out[i] = out[i] | 2
        if (
            max(y - x, right - left) > 2 * min(y - x, right - left)
            and abs((y - x) - (right - left)) >= 6
        ):
            out[i] = out[i] | 4
    return out


def main():
    a = np.load(ROOT / "targets.npy", "r")
    z = np.load(ROOT / "features.npy", "r")
    v = np.load(BASE / "tokens.npy", "r")
    tok = Tokenizer.from_file(
        json.loads((BASE / "metadata.json").read_text())["tokenizer_info"][
            "tokenizer_path"
        ]
    )
    digits = np.zeros(tok.get_vocab_size(), dtype=np.bool_)
    invalid = np.zeros_like(digits)
    for text, i in tok.get_vocab().items():
        digits[i] = text.isdecimal()
        invalid[i] = "\ufffd" in text or any(0xE000 <= ord(c) <= 0xF8FF for c in text)
    flags = np.zeros(len(a), dtype=np.uint8)
    counts = Counter()
    for shard in json.loads((ROOT / "shards.json").read_text()):
        if "multilingual-synthetic" in shard["name"]:
            continue
        _family, task = group(shard["name"])
        sl = slice(shard["left"], shard["right"])
        if task != 1:
            flags[sl] = scan(a[sl], z[sl], v, digits, invalid)
            counts.update(
                {
                    int(k): int(n)
                    for k, n in zip(
                        *np.unique(flags[sl], return_counts=True), strict=True
                    )
                }
            )
    np.save(ROOT / "corruption.npy", flags)
    print(counts, flush=True)
    with (ROOT / "transforms.jsonl").open("w") as f:
        for i in np.flatnonzero(flags):
            r = a[i]
            left = int(r["a"]) + int(z[i]["prefix"])
            right = int(r["a"]) + int(r["b"]) - 5
            x = int(r["x"])
            y = x + int(r["y"]) - 2
            print(
                json.dumps(
                    {
                        "id": int(i),
                        "flags": int(flags[i]),
                        "text": tok.decode(v[left:right].tolist()),
                        "correction": tok.decode(v[x:y].tolist()),
                    },
                    ensure_ascii=False,
                ),
                file=f,
            )


if __name__ == "__main__":
    main()

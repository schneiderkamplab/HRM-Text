"""Reconcile training tasks across versions. A positive must copy and a negative must change."""

import csv
import json
from collections import defaultdict

import numpy as np
from numba import njit

from scripts.dfm16_pairs.features import ROOT, group


def language(name):
    if name == "dfm11_da":
        return "da"
    return (
        name.split("_compact_")[-1]
        .removeprefix("dfm12_dala_")
        .removesuffix("_baseline")
        .removesuffix("_recovery")
        .lower()
    )


def by_language():
    groups = defaultdict(list)
    for s in json.loads((ROOT / "shards.json").read_text()):
        if "multilingual-synthetic" in s["name"]:
            continue
        family, _task = group(s["name"])
        groups[language(family)].append((family, s))
    return groups


@njit
def inspect(src, dst, label, mask):
    # Rows for one language, sorted by input hash, newest version first.
    peer = np.full(len(src), -1, dtype=np.int64)
    i = 0
    while i < len(src):
        j = i
        ac = -1
        co = -1
        conflict = False
        while j < len(src) and src[j] == src[i]:
            if mask[j] == 0:
                if label[j] == 2:
                    if co == -1:
                        co = j
                    elif dst[co] != dst[j]:
                        conflict = True
                    else:
                        mask[j] = 4
                elif label[j] >= 0:
                    if ac == -1:
                        ac = j
                    elif label[ac] != label[j]:
                        conflict = True
                    else:
                        mask[j] = 4
                else:
                    mask[j] = 1
            j += 1
        if ac != -1 and co != -1:
            if (label[ac] == 1) != (src[co] == dst[co]):
                conflict = True
            peer[ac] = co
            peer[co] = ac
        if conflict:
            for k in range(i, j):
                mask[k] = mask[k] | 2
        i = j
    return peer


def main():
    z = np.load(ROOT / "features.npy", "r")
    np.load(ROOT / "targets.npy", "r")
    reasons = np.zeros(len(z), dtype=np.uint8)
    peers = np.full(len(z), -1, dtype=np.int32)
    results = []
    for lang, shards in sorted(by_language().items()):
        # Preserve source order within version and prefer newer supervision in exact duplicates.
        blocks = defaultdict(list)
        for family, s in sorted(shards, key=lambda x: x[0], reverse=True):
            ids = np.arange(s["left"], s["right"], dtype=np.int32)
            if family == "dfm11_da" and not s["name"].endswith("__train.jsonl"):
                reasons[ids] = 8
            blocks[family].append(ids)
        pools = {k: np.concatenate(v) for k, v in blocks.items()}
        ids = np.concatenate(list(pools.values()))
        ids = ids[np.argsort(z["src"][ids], kind="stable")]
        part = z[ids]
        mask = reasons[ids]
        pair = inspect(part["src"], part["dst"], part["label"], mask)
        valid = pair >= 0
        peers[ids[valid]] = ids[pair[valid]]
        reasons[ids] = mask
        # A sentence explicitly supervised as wrong must not simultaneously be a correction target.
        negative = part["src"][(part["label"] == 0) & (mask == 0)]
        co = np.flatnonzero((part["label"] == 2) & (mask == 0))
        ix = negative.searchsorted(part["dst"][co])
        hit = co[ix < len(negative)]
        hit = hit[negative[ix[ix < len(negative)]] == part["dst"][hit]]
        disputed = np.unique(np.r_[part["dst"][hit], part["src"][hit]])
        if len(disputed):
            reasons[ids[np.isin(part["src"], disputed, kind="sort")]] |= 16
        for family, pool in pools.items():
            f = z[pool]
            r = reasons[pool]
            ell = f["label"]
            row = {
                "language": lang,
                "family": family,
                "targets": len(pool),
                "malformed": int((ell < 0).sum()),
                "held_split": int(((r & 8) > 0).sum()),
                "conflict": int(((r & 2) > 0).sum()),
                "duplicate": int(((r & 4) > 0).sum()),
                "negative_as_reference": int(((r & 16) > 0).sum()),
                "unpaired_retained": int(((peers[pool] < 0) & (r == 0)).sum()),
            }
            for code, name in enumerate(("no", "yes", "correction")):
                row[name] = int((ell == code).sum())
                row[name + "_remaining"] = int(((ell == code) & (r == 0)).sum())
            row["removed"] = int((r != 0).sum())
            results.append(row)
        print(lang, len(ids), len(hit), int((reasons[ids] != 0).sum()), flush=True)
    np.save(ROOT / "reasons.npy", reasons)
    np.save(ROOT / "peers.npy", peers)
    with (ROOT / "pairs.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    main()

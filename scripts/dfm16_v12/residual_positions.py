"""Join sampled conversations to every exact, uncut v11 coordinate across three epochs."""

from collections import Counter, defaultdict

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm15_audit.build_decontaminated import Coordinates
from scripts.dfm16_pairs.policy import ROOT, read
from scripts.dfm16_story_calibration import immutable, immutable_rows
from scripts.dfm16_v12.retained import BASE, OUT

FIELDS = ("inst_start", "inst_len", "resp_start", "resp_len")


def project(records, coords):
    a, b, x, y = [records[k].astype(np.uint64) for k in "abxy"]
    aa, xx = coords.project(a), coords.project(x)
    intact = (coords.project(a + b) - aa == b) & (coords.project(x + y) - xx == y)
    return np.column_stack((aa, b, xx, y)), intact


def match(folder, targets):
    a, b, x, y = (np.load(folder / (k + ".npy"), "r") for k in FIELDS)
    if len({len(a), len(b), len(x), len(y)}) != 1:
        raise ValueError("coverage")
    wanted = np.unique(targets[:, 2])
    if not len(wanted):
        return
    by_response = defaultdict(list)
    for i, r in enumerate(targets):
        by_response[int(r[2])].append(i)
    for start in range(0, len(x), 1000000):
        part = x[start : start + 1000000]
        ids = np.flatnonzero((part >= wanted[0]) & (part <= wanted[-1]))
        matches = ids[np.isin(part[ids], wanted, kind="sort")] + start
        for j in matches:
            coord = (int(a[j]), int(b[j]), int(x[j]), int(y[j]))
            for i in by_response[coord[2]]:
                if tuple(targets[i]) == coord:
                    yield i, int(j)


def main():
    pins = load(OUT / "intake.json")["outputs"]
    sampled = {}
    for name in ("fresh", "held"):
        path = OUT / (name + ".jsonl")
        if file_hash(path) != pins[path.name]:
            raise ValueError("sample pin")
        for p in rows(path):
            if p["id"] in sampled:
                raise ValueError("duplicate")
            sampled[p["id"]] = p
    records = np.load(ROOT / "targets.npy", "r")
    mapping = []
    for r in read("conversation-map"):
        p = sampled.pop(r["id"], None)
        if p is None:
            continue
        if any(p[k] != r[k] for k in ("language", "task", "index")) or not 0 <= r[
            "start"
        ] < r["end"] <= len(records):
            raise ValueError("identity")
        mapping.append(
            {k: r[k] for k in ("id", "language", "task", "start", "end")}
            | {"group": p["group"]}
        )
    if sampled or len(mapping) != 12122:
        raise ValueError("missing")
    ids = [i for r in mapping for i in range(r["start"], r["end"])]
    if len(ids) != len(set(ids)):
        raise ValueError("overlap")
    projected, intact = project(
        records[ids], Coordinates(BASE / "removal-intervals.npy")
    )
    indexes = np.flatnonzero(intact)
    targets = projected[indexes]
    if len(np.unique(targets, axis=0)) != len(targets):
        raise ValueError("ambiguous retained identity")
    positions = defaultdict(list)
    for e in range(3):
        for i, j in match(BASE / f"epoch_{e}", targets):
            positions[e, ids[indexes[i]]].append(j)
    counts = Counter()
    for r in mapping:
        r["positions"] = [
            [positions[e, i] for i in range(r["start"], r["end"])] for e in range(3)
        ]
        for e, epoch in enumerate(r["positions"]):
            status = "full" if all(epoch) else "partial" if any(epoch) else "absent"
            counts[f"{r['group']}/{e}/{status}"] += 1
    path = OUT / "v11-positions.jsonl"
    immutable_rows(path, mapping)
    immutable(
        OUT / "v11-positions.json",
        {
            "counts": counts,
            "targets": len(ids),
            "intact": len(targets),
            "sha256": file_hash(path),
            "v11": file_hash(BASE / "validated.json"),
            "training_ready": False,
        },
    )
    print(counts)


if __name__ == "__main__":
    main()

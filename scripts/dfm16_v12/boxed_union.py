"""Reconcile both label-repair sets with the current removal list."""

import argparse
from collections import Counter

import numpy as np

from dfm12.io import digest, file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.silo_boxed import OUT


def main(base, latest):
    exclusions = OUT / f"exclusions-{latest}.json"
    proposal = load(exclusions)
    if digest(proposal)[:16] != latest:
        raise ValueError("removal version")
    dropped = {tuple(r["coord"]) for r in proposal["targets"]}
    original = OUT / "silo-boxed-01.jsonl"
    extra = OUT / "silo-boxed-01-expanded.jsonl"
    source = {tuple(r["coord"]): r["status"] for r in rows(original) if r["epoch"] == 0}
    revised = {tuple(r["coord"]): r["status"] for r in rows(extra) if r["epoch"] == 0}
    if revised.keys() != {k for k, v in source.items() if v == "inspect"}:
        raise ValueError("supplement")
    source.update(revised)
    covered = set()
    pins = {}
    total = 0
    removed = []
    suffixes = ["", "-expanded"]
    if "contracts_sha256" in proposal:
        path = OUT / "silo-contracts-02.jsonl"
        if file_hash(path) != proposal["contracts_sha256"] or load(
            OUT / "silo-boxed-01-contracts.json"
        )["parent"] != file_hash(path):
            raise ValueError("contract identity")
        supplement = {
            tuple(r["coord"]): r["status"]
            for r in rows(OUT / "silo-boxed-01-contracts.jsonl")
            if r["epoch"] == 0
        }
        if source.keys() & supplement.keys() or not supplement:
            raise ValueError("overlapping supplement")
        source.update(supplement)
        suffixes.append("-contracts")
    for suffix in suffixes:
        path = OUT / f"boxed-patch-{base}{suffix}"
        receipt = load(path / "receipt.json")
        check = load(path / "readback.json")
        if (
            receipt["overlaps"]
            or check["receipt"] != file_hash(path / "receipt.json")
            or receipt["history_holds"]
        ):
            raise ValueError("unverified")
        for f, h in receipt["hashes"].items():
            if file_hash((path if f.endswith(".npy") else OUT) / f) != h:
                raise ValueError("changed input")
        pins[path.name] = file_hash(path / "readback.json")
        data = np.load(path / "rows.npy", "r")
        if check["loader"]["checked"] != len(data):
            raise ValueError("loader")
        for row in data:
            key = tuple(map(int, row[:4]))
            if key in covered or source[key] != "translated":
                raise ValueError("duplicate or unexpected repair")
            covered.add(key)
            if key in dropped:
                removed.append(key)
            else:
                total += int(row[6]) - key[3]
    if covered != {k for k, v in source.items() if v == "translated"}:
        raise ValueError("uncovered")
    result = {
        "training_ready": False,
        "counts": Counter(source.values()),
        "repairable": len(covered) - len(removed),
        "removed": removed,
        "label_delta": total,
        "readbacks": pins,
        "exclusions": file_hash(exclusions),
    }
    immutable(OUT / f"boxed-union-{base}-{latest}.json", result)
    print(result["counts"], result["repairable"], total)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    parser.add_argument("latest")
    args = parser.parse_args()
    main(args.base, args.latest)

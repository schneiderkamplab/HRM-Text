"""Trace inspected answer spans through all v11 prompts and labels. Proposal only."""

from pathlib import Path

import numpy as np

from dfm12.io import file_hash, load, rows
from scripts.dfm16_story_calibration import immutable
from scripts.dfm16_v12.residual_positions import FIELDS
from scripts.dfm16_v12.retained import BASE, OUT


def overlaps(starts, lengths, left, right):
    # Enumerate every intersection of half-open spans, including multiple hits.
    valid = np.flatnonzero(
        (starts < right[-1]) & (starts + lengths > left[0]) & (lengths > 0)
    )
    a = starts[valid]
    b = a + lengths[valid]
    lo = np.searchsorted(right, a, side="right")
    hi = np.searchsorted(left, b, side="left")
    for j in np.flatnonzero(lo < hi):
        for k in range(lo[j], hi[j]):
            yield int(valid[j]), k


def scan(selected):
    spans = sorted((r["coord"][2], sum(r["coord"][2:]), r["id"]) for r in selected)
    left, right = np.array([v[:2] for v in spans], dtype=np.uint64).T
    if np.any(left >= right) or np.any(left[1:] < right[:-1]):
        raise ValueError("ambiguous response spans")
    hits = {r["id"]: [[], [], []] for r in selected}
    for epoch in range(3):
        folder = BASE / f"epoch_{epoch}"
        a, b, x, y = [np.load(folder / (k + ".npy"), "r") for k in FIELDS]
        if len({len(v) for v in (a, b, x, y)}) != 1:
            raise ValueError("epoch size")
        for start in range(0, len(a), 1000000):
            sl = slice(start, start + 1000000)
            for role, u, v in [("prompt", a, b), ("response", x, y)]:
                for j, k in overlaps(u[sl].astype(np.uint64), v[sl], left, right):
                    hits[spans[k][2]][epoch].append([start + j, role])
        for r in selected:
            if not all(
                [j, "response"] in hits[r["id"]][epoch] for j in r["epochs"][epoch]
            ):
                raise ValueError("lost reviewed position")
        print(epoch, sum(len(v[epoch]) for v in hits.values()), flush=True)
    return hits


def main():
    proof = OUT / "retained-map.json"
    manifest = load(proof)
    for name, h in manifest["outputs"].items():
        if file_hash(OUT / name) != h:
            raise ValueError("map drift")
    positions = {r["id"]: r for r in rows(OUT / "retained-positions.jsonl")}
    selected = [positions[k["id"]] for k in rows(OUT / "retained-key.jsonl")]
    cache = OUT / ("retained-spans-" + file_hash(proof)[:16] + ".json")
    if not cache.exists():
        immutable(cache, scan(selected))
    hits = load(cache)
    notes = Path(__file__).with_name("retained_inspection.tsv")
    receipt = OUT / f"retained-inspection-{file_hash(notes)[:16]}.json"
    audit = load(receipt)
    if audit["map_sha256"] != file_hash(proof) or audit["notes_sha256"] != file_hash(
        notes
    ):
        raise ValueError("inspection drift")
    defects = {
        r["id"]: hits[r["id"]] for r in audit["reviewed"] if r["decision"] == "defect"
    }
    proposed = [
        sorted({i for groups in defects.values() for i, _ in groups[e]})
        for e in range(3)
    ]
    result = {
        "training_ready": False,
        "inspection": file_hash(receipt),
        "spans": file_hash(cache),
        "pending": len(audit["pending"]),
        "defects": defects,
        "proposed_v11_positions": proposed,
    }
    immutable(OUT / f"retained-holds-{file_hash(receipt)[:16]}.json", result)
    print(len(defects), list(map(len, proposed)))


if __name__ == "__main__":
    main()

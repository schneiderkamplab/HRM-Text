"""Compile exact, reversible exclusion ranks and independent replacement links for Trial 02."""

from collections import Counter

import numpy as np

from dfm12.io import digest, file_hash, rows
from scripts.dfm16_scale.backing import BASE, OUT
from scripts.dfm16_scale.inventory import arrays, sources
from scripts.dfm16_scale.repairs import DEST, inputs
from scripts.dfm16_scale.sentinel import text
from scripts.dfm16_story_calibration import immutable, immutable_rows


def exclusions():
    source, ends = sources()
    decode = text()
    seen = set()
    for name in ("empty-candidates", "opus", "manual"):
        for r in inputs(name):
            coord = tuple(r["coord"])
            a, b, x, y = coord
            idx = r["range"]
            if (
                coord in seen
                or int(ends.searchsorted(x, side="right")) != idx
                or source[idx]["source"] != r["source"]
            ):
                raise ValueError("identity")
            seen.add(coord)
            answer = decode(x, y)
            if name == "empty-candidates":
                if answer != "<turn|>\n" or y != 2:
                    raise ValueError("not empty")
            elif (
                answer != r["answer"]
                or decode(a, b) != r["prompt"]
                or (name == "opus" and "�" not in r["prompt"] + answer)
            ):
                raise ValueError("mismatch")
            yield {
                "id": digest(coord),
                "stage": source[idx]["stage"],
                "source": r["source"],
                "coord": list(coord),
                "reason": r["reason"],
                "epochs": r["epochs"],
            }


def main():
    data = list(exclusions())
    immutable_rows(OUT / "exclusions.jsonl", data)
    report = []
    for e in range(3):
        expected = sorted((i, r) for r in data for i in r["epochs"][e])
        pos = np.asarray([i for i, _ in expected], dtype="i8")
        coords = np.asarray([r["coord"] for i, r in expected], dtype="i8")
        if np.any(np.diff(pos) <= 0) or not np.array_equal(
            np.column_stack([v[pos] for v in arrays(e)]), coords
        ):
            raise ValueError("epoch")
        path = OUT / f"excluded-{e}.npy"
        if not path.exists():
            np.save(path, pos)
        if not np.array_equal(np.load(path), pos):
            raise ValueError("position drift")
        report.append(
            {
                "epoch": e,
                "draws": len(pos),
                "reasons": Counter(r["reason"] for _, r in expected),
                "tokens": int(coords[:, [1, 3]].sum()),
                "labels": int(coords[:, 3].sum()),
                "ranks": file_hash(path),
            }
        )
    original = {tuple(r["coord"]): r["id"] for r in data}
    repaired = [
        r
        for p in (
            DEST / "repair-packets.jsonl",
            OUT / "blank-repair/answer-packets.jsonl",
        )
        for r in rows(p)
    ]
    links = {r["id"]: original[tuple(r["coord"])] for r in repaired}
    if len(links) != len(repaired) or len(set(links.values())) != len(links):
        raise ValueError("repair")
    receipt = {
        "training_ready": False,
        "distribution_ready": False,
        "trial": file_hash(BASE / "v13/trial-02/checked.json"),
        "unique": len(data),
        "epochs": report,
        "ledger": file_hash(OUT / "exclusions.jsonl"),
        "replacements": links,
    }
    immutable(OUT / "exclusions.json", receipt)
    print(len(data), len(links), report[0])


if __name__ == "__main__":
    main()

"""Count reviewed multi-turn families only. Never count generation or model-only passes."""

from collections import Counter
from pathlib import Path

from dfm12.io import file_hash
from scripts.dfm16_cut.finish import PREV, ROOT, old, read, verify

TARGET = 10000


def count(data):
    ids = set()
    seen = set()
    tally = Counter()
    for p in data:
        if p["id"] in ids or p["family"] in seen:
            raise ValueError("duplicate")
        ids.add(p["id"])
        seen.add(p["family"])
        turns = p["messages"]
        if len(turns) < 4:
            continue
        if (
            p["language"] not in ("da", "en")
            or len(turns) % 2
            or any(
                m["role"] != ("user", "assistant")[i % 2] or not m["content"].strip()
                for i, m in enumerate(turns)
            )
        ):
            raise ValueError("dialogue")
        tally[p["language"]] += 1
    return tally


def baseline():
    verify()
    path = ROOT / "manifest.jsonl"
    if (
        file_hash(path)
        != "1c3b20046db5c19bc9ab89340167df9440e4b1f23f9caf199a6e883559fc4d2d"
    ):
        raise ValueError("cuts")
    for r in read(path):
        if file_hash(Path(r["path"])) != r["sha256"]:
            raise ValueError(r)
    return old.reference() + [
        p
        for folder in (old.variety.FOLDER, PREV, ROOT)
        for p in read(folder / "selected/edition-packets.jsonl")
    ]


if __name__ == "__main__":
    data = baseline()
    n = count(data)
    for lang in ("da", "en"):
        print(
            lang,
            "qualified v2",
            count(data[:395])[lang],
            "with local supplements",
            n[lang],
            "remaining",
            TARGET - n[lang],
        )

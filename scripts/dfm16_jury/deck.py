"""Blind review order for the remaining families, alternating languages.

No score, source, route, generator, or prior verdict in the display.
The key allows paired comparisons against multiple future policies.
"""

import hashlib
import sys

from scripts.dfm16_jury.sample import OUT, read, write
from scripts.dfm16_jury.view import show


def build(rows, source, previous):
    groups = []
    for lang in ("da", "en"):
        pool = [
            p
            for p in rows
            if p["language"] == lang
            and p["route"] not in {"sample-dev", "sample-test", "prior-hold"}
            and p["id"] not in previous
        ]
        pool.sort(
            key=lambda p: hashlib.sha256(("next-01/" + p["family"]).encode()).digest()
        )
        groups.append(pool)
    order = [p for pair in zip(*groups, strict=False) for p in pair]
    order.extend(p for group in groups for p in group[min(map(len, groups)) :])
    if len({r["family"] for r in order}) != sum(map(len, groups)):
        raise ValueError("duplicate")
    blind = []
    for p in order:
        original = source[p["line"] - 1]
        if original["id"] != p["id"]:
            raise ValueError("source drift")
        blind.append([m["content"] for m in original["messages"]])
    write(OUT / "next-blind.jsonl", blind)
    write(
        OUT / "next-key.jsonl",
        [{"i": i, "id": p["id"], "line": p["line"]} for i, p in enumerate(order, 1)],
    )


if __name__ == "__main__":
    start, n = map(int, sys.argv[1:])
    for i, r in enumerate(
        read(OUT / "next-blind.jsonl")[start - 1 : start + n - 1], start
    ):
        print(i, show(r))

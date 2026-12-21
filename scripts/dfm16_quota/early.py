"""Validate blind notes before reconciling against both completed review axes."""

import json
import sys
from pathlib import Path

from scripts.dfm16_jury.repairs import apply
from scripts.dfm16_quota.view import ROOT, pending, read

HERE = Path("scripts/dfm16_quota")


def parse(lines, deck, start):
    rows = {}
    for line in lines:
        head, *parts = line.split("|")
        index, label, _ = head.split(maxsplit=2)
        i = int(index)
        if (
            i != start + len(rows)
            or i >= start + 256
            or label not in ("pass", "hold", "edit")
        ):
            raise ValueError(head)
        if bool(parts) != (label == "edit"):
            raise ValueError(head)
        if parts:
            changes = list(zip(parts[::2], parts[1::2], strict=True))
            if any(not old or old == new for old, new in changes):
                raise ValueError(head)
            if apply(deck[i], changes) == deck[i]["messages"]:
                raise ValueError(head)
        rows[i] = line
    return rows


def ready(lang, start):
    deck = read(ROOT / f"{lang}.jsonl")
    rows = parse(
        (HERE / f"early-{lang}-{start:05}.txt").read_text().splitlines(), deck, start
    )
    existing = {
        int(i)
        for l, i, *_ in (
            line.split() for line in (HERE / "notes.tsv").read_text().splitlines()
        )
        if l == lang
    }
    # A missing vote never authorizes a repair. Final shard admission replays
    # the complete journals, independent of this provisional work queue.
    return [rows[i] for i, _ in pending(lang, start) if i in rows and i not in existing]


if __name__ == "__main__":
    print(json.dumps(ready(sys.argv[1], int(sys.argv[2])), ensure_ascii=False))

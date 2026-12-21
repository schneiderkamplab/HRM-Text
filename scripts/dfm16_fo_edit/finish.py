"""Resolve disagreements with hand-picked reserves or another manual correction."""

import asyncio
import json
import sys
from collections import Counter

from scripts.dfm16_fo_edit.build import (
    CHECK,
    DIR,
    OUT,
    apply,
    build,
    export,
    immutable_rows,
    normalized,
    reserve,
    review,
)


def revise():
    data, trace = build()
    bad = set(json.loads((OUT / "disagreements.json").read_text()))
    pool = reserve()
    for line in (DIR / "second.txt").read_text().splitlines():
        n, op = line.split(" ", 1)
        n = int(n)
        old = data[n - 1]
        rec = trace[n - 1]
        bad.discard(n)
        if op.startswith("#"):
            p = pool[int(op[1:])]
            assert p["head"] == old["head"]
            r = apply(p, "keep")
            action = "replace"
        else:
            r = apply(old, op)
            action = "repair"
        data[n - 1] = {
            **r,
            "editorial": action,
            "parent": old["parent"],
            "replaces": old["replaces"],
        }
        rec.update(
            intermediate=old["id"],
            resolution=op,
            final=r["id"],
            initial_action=rec["action"],
            action=action,
        )
    assert not bad
    for f in (
        lambda p: p["family"],
        lambda p: p["source_id"],
        lambda p: normalized(p["messages"][0]["content"]),
        lambda p: p["id"],
    ):
        assert len({f(p) for p in data}) == 1940
    return data, trace


async def main():
    data, trace = revise()
    changed = [p for p, t in zip(data, trace, strict=True) if "resolution" in t]
    items = [
        (
            p["id"],
            None,
            json.dumps(
                [p["reference"], *[m["content"] for m in p["messages"]]],
                ensure_ascii=False,
            ),
        )
        for p in changed
    ]
    votes = await review(OUT / "resolution", items, CHECK)
    print(Counter(r["action"] for r in trace))
    print(
        [
            (i, p["reference"])
            for i, p in enumerate(data, 1)
            if p["id"] in votes and votes[p["id"]] != ["accept"] * 2
        ]
    )
    if "export" in sys.argv:
        assert all(v == ["accept"] * 2 for v in votes.values())
        immutable_rows(OUT / "decisions.jsonl", trace)
        export(data, OUT / "final")


if __name__ == "__main__":
    asyncio.run(main())

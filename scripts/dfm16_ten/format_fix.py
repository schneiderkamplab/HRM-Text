"""Repair a formatting mismatch only if the question explicitly supplies one output key."""

import asyncio
import json
import re
from collections import Counter

from dfm12.io import rows
from scripts.dfm16_ten.judge import ROOT, immutable_rows, review
from scripts.dfm16_ten.practical import c, gaps


def fixed(p):
    q, a, f, b = [m["content"] for m in p["messages"]]
    keys = re.findall(r"""(?i)(?:nøglen|feltet|key|field)\s+["'`“]([\w-]+)["'`”]""", q)
    if (
        p["group"] not in ("calendar", "time")
        or "json" not in q.lower()
        or len(keys) != 1
    ):
        return

    def encode(v):
        return json.dumps({keys[0]: v}, ensure_ascii=False)

    return c.record(
        p["language"],
        p["group"],
        p["family"],
        p["task"],
        [q, encode(a), f, encode(b)],
        author=p["author"],
        spec=p["spec"],
        repaired_from=p["id"],
    )


async def main():
    data = [r for p in rows(ROOT / "practical/drafts.jsonl") if (r := fixed(p))]
    out = ROOT / "format-fix"
    votes = await review(
        out,
        c.batch(data),
        gaps.PROMPT
        + " Independently check end times, revised dates and the exact requested JSON key.",
    )
    keep = [p for p in data if votes[p["id"]] == ["accept"] * 2]
    print(len(data), Counter((p["group"], p["language"]) for p in keep))
    immutable_rows(out / "kept.jsonl", keep)


if __name__ == "__main__":
    asyncio.run(main())

"""Re-review exact Danish corrections separately from the original draft."""

import asyncio

from dfm12.io import digest
from scripts.dfm16_jury.repairs import apply
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.patch01 import PATCH

ROOT = s.ROOT / "editorial-01"


def data():
    source = s.read(s.ROOT / "da.jsonl")
    for i, changes in PATCH.items():
        p = source[i]
        try:
            m = apply(p, changes)
        except ValueError as exc:
            raise ValueError((i, str(exc))) from exc
        q = {
            **p,
            "messages": m,
            "review_index": i,
            "parent": p["id"],
            "author": "assistant-editor",
            "draft_author": p["author"],
            "id": digest([p["id"], m]),
        }
        if set(s.flags(q)) - {"compound", "possible-cliffhanger"}:
            raise ValueError(i)
        yield q


async def main():
    batch = list(data())
    ROOT.mkdir(exist_ok=True)
    s.write(ROOT / "drafts.jsonl", batch)
    for axis, items, prompt in s.jobs(ROOT, batch, "da"):
        axis.mkdir(exist_ok=True)
        votes = await s.review(axis, items, prompt)
        s.write(axis / "votes.jsonl", [{"id": k, "votes": r} for k, r in votes.items()])
        s.old.build.verify_votes(axis, items, prompt)


if __name__ == "__main__":
    asyncio.run(main())

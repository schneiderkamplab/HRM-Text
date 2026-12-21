"""Re-review exact turn edits, preserving parent identity and split."""

import asyncio

from dfm12.io import digest
from scripts.dfm16_jury.repairs import apply
from scripts.dfm16_quota import edition
from scripts.dfm16_quota import screen as s
from scripts.dfm16_quota.patch03 import FIX

ROOT = s.ROOT / "editorial-03"


def candidates(lang):
    source = s.read(s.ROOT / f"{lang}.jsonl")
    for i, c in FIX[lang].items():
        p = source[i]
        if p["task"] != "title":
            raise ValueError(i)
        m = apply(p, c)
        if p["messages"][2] != m[2] or p["messages"] == m:
            raise ValueError(i)
        yield {
            **p,
            "messages": m,
            "review_index": i,
            "parent": p["id"],
            "author": "assistant-editor",
            "draft_author": p["author"],
            "id": digest([p["id"], m]),
        }


async def main():
    seen = {p["family"] for p in edition.replay()[0]}
    for lang in FIX:
        batch = list(candidates(lang))
        if seen & {p["family"] for p in batch}:
            raise ValueError("family")
        folder = ROOT / lang
        folder.mkdir(parents=True, exist_ok=True)
        s.write(folder / "drafts.jsonl", batch)
        for axis, items, prompt in s.jobs(folder, batch, lang):
            axis.mkdir(exist_ok=True)
            votes = await s.review(axis, items, prompt)
            s.write(
                axis / "votes.jsonl", [{"id": k, "votes": r} for k, r in votes.items()]
            )
            s.old.build.verify_votes(axis, items, prompt)


if __name__ == "__main__":
    asyncio.run(main())

import asyncio
import json

from scripts.dfm16_rescue.audit import PROMPT, ROOT, review, write
from scripts.dfm16_rescue.edits import edited


def batch():
    return [
        (
            p["id"],
            None,
            json.dumps([m["content"] for m in p["messages"]], ensure_ascii=False),
        )
        for p in edited()
    ]


async def main():
    folder = ROOT / "recheck"
    folder.mkdir(exist_ok=True)
    votes = await review(folder, batch(), PROMPT)
    write(folder / "votes.jsonl", [{"id": k, "votes": v} for k, v in votes.items()])


if __name__ == "__main__":
    asyncio.run(main())

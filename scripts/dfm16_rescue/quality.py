import asyncio

from dfm12.io import digest
from scripts.dfm16_rescue.audit import OUT, ROOT, D, read, review, write
from scripts.dfm16_rescue.edits import edited
from scripts.dfm16_ten.editor import CHECK, checks_for


def candidates():
    ids = {
        r["id"]
        for r in read(OUT / "reviewed.jsonl")
        if r["fold"] == "dev" and r["label"] == "clean"
    }
    clean = [r for r in read(D / "selection.jsonl") if r["id"] in ids]
    repairs = [
        {
            **p,
            "parent": p["id"],
            "id": digest([p["id"], p["messages"]]),
            "author": "assistant-editor",
            "draft_author": p["author"],
        }
        for p in edited()
    ]
    return clean + repairs


def jobs(data):
    for lang in ("da", "en"):
        items = [
            (p["id"], None, [m["content"] for m in p["messages"]])
            for p in data
            if p["language"] == lang
        ]
        for tag, v in checks_for(lang, CHECK).items():
            yield ROOT / "quality" / lang / tag, items, v[lang]


async def main():
    for folder, items, prompt in jobs(candidates()):
        folder.mkdir(parents=True, exist_ok=True)
        votes = await review(folder, items, prompt)
        write(folder / "votes.jsonl", [{"id": k, "votes": v} for k, v in votes.items()])


if __name__ == "__main__":
    asyncio.run(main())
